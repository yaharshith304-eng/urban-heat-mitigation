
"""
GreenShield AI - Cooling Scenario Simulation Engine

Applies urban cooling interventions to selected grid cells,
uses the trained XGBoost model to predict modified LST,
and calculates scenario-level cooling estimates.
"""

import json
import numpy as np
import pandas as pd

from pipeline.config import (
    MODEL_FILE,
    SCALER_FILE,
    MODEL_DIR,
    INTERVENTIONS,
    city_features_file,
    city_presets_file,
)


# Feature-specific bounds.
# Do not apply a universal 0-to-1 clamp to every feature.
FEATURE_BOUNDS = {
    "frac_vegetation": (0.0, 0.70),
    "frac_impervious": (0.0, 1.0),
    "tree_canopy_frac": (0.0, 0.50),
    "park_area_frac": (0.0, 0.80),
    "water_area_frac": (0.0, 1.0),
    "ndvi_mean": (-1.0, 1.0),
    "ndbi_mean": (-1.0, 1.0),
    "dist_to_water": (50.0, 10000.0),
    "solar_radiation": (0.0, None),
}


def load_model_and_data(city_id: str):
    """Load the trained model, scaler and city feature data."""
    import xgboost as xgb
    import joblib

    model = xgb.XGBRegressor()
    model.load_model(str(MODEL_FILE))

    scaler = joblib.load(SCALER_FILE)

    features_df = pd.read_parquet(city_features_file(city_id))

    feature_names_file = MODEL_DIR / "feature_names.json"
    with open(feature_names_file) as f:
        feature_names = json.load(f)

    missing = [c for c in feature_names if c not in features_df.columns]
    if missing:
        raise ValueError(f"Missing model features: {missing}")

    return model, scaler, features_df, feature_names


def validate_intensity(intensity: float) -> float:
    """Validate intervention intensity."""
    intensity = float(intensity)

    if not np.isfinite(intensity) or not 0.0 <= intensity <= 1.0:
        raise ValueError(
            f"Intervention intensity must be between 0 and 1. Got {intensity}"
        )

    return intensity


def recompute_derived_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Recalculate derived features using the original feature-engineering
    formulas and rounding precision.
    """
    modified = df.copy()
    eps = 0.01

    if {"frac_vegetation", "frac_impervious"}.issubset(modified.columns):
        modified["veg_imperv_ratio"] = (
            modified["frac_vegetation"]
            / (modified["frac_impervious"] + eps)
        ).round(4)

    if {"frac_vegetation", "park_area_frac"}.issubset(modified.columns):
        modified["green_deficit"] = (
            1.0
            - modified["frac_vegetation"]
            - modified["park_area_frac"]
        ).clip(lower=0).round(4)

    if {"building_density", "building_height_mean"}.issubset(modified.columns):
        modified["thermal_mass_proxy"] = (
            modified["building_density"]
            * modified["building_height_mean"]
        ).round(1)

    if {"frac_vegetation", "solar_radiation"}.issubset(modified.columns):
        modified["cooling_potential"] = (
            (1.0 - modified["frac_vegetation"])
            * modified["solar_radiation"]
        ).round(1)

    if "building_height_mean" in modified.columns:
        max_height = modified["building_height_mean"].max()

        if max_height > 0:
            modified["sky_view_factor"] = (
                1.0
                - (modified["building_height_mean"] / max_height) * 0.5
            ).round(4)
        else:
            modified["sky_view_factor"] = 1.0

    return modified


def apply_intervention(
    features: pd.DataFrame,
    intervention: str,
    intensity: float,
    target_cells: list[str] = None,
) -> pd.DataFrame:
    """Apply one intervention to the selected grid cells."""

    if intervention not in INTERVENTIONS:
        raise ValueError(f"Unknown intervention: {intervention}")

    intensity = validate_intensity(intensity)

    modified = features.copy()
    config = INTERVENTIONS[intervention]

    if target_cells is not None:
        mask = modified["grid_id"].isin(target_cells)
    else:
        mask = modified["tier"].isin(["critical", "high"])

    if not mask.any() or intensity == 0:
        return modified

    for feature, max_delta in config["feature_mods"].items():
        if feature not in modified.columns:
            continue

        delta = float(max_delta) * intensity

        if feature == "solar_radiation":
            modified.loc[mask, feature] *= (1.0 + delta)

        else:
            modified.loc[mask, feature] += delta

        if feature in FEATURE_BOUNDS:
            lower, upper = FEATURE_BOUNDS[feature]

            if upper is None:
                modified.loc[mask, feature] = (
                    modified.loc[mask, feature].clip(lower=lower)
                )
            else:
                modified.loc[mask, feature] = (
                    modified.loc[mask, feature].clip(
                        lower=lower,
                        upper=upper,
                    )
                )

    return modified


def simulate_scenario(
    city_id: str,
    interventions: dict[str, float],
    target_cells: list[str] = None,
) -> dict:
    """
    Simulate a complete cooling scenario.

    Positive mean_cooling_c means predicted cooling.
    Negative mean_cooling_c means predicted warming.

    Cell-level delta_t retains the convention:
    lst_after - lst_before.
    Therefore, negative cell delta_t means cooling.
    """

    model, scaler, features_df, feature_names = load_model_and_data(city_id)

    grid_ids = features_df["grid_id"].values

    # Validate intervention inputs.
    validated_interventions = {}

    for intervention, intensity in interventions.items():
        if intervention not in INTERVENTIONS:
            raise ValueError(f"Unknown intervention: {intervention}")

        validated_interventions[intervention] = validate_intensity(intensity)

    active_interventions = {
        key: value
        for key, value in validated_interventions.items()
        if value > 0
    }

    # Baseline predictions.
    X_original = features_df[feature_names].fillna(0)
    X_orig_scaled = scaler.transform(X_original)
    lst_original = model.predict(X_orig_scaled)

    mean_lst_orig = lst_original.mean()
    std_lst_orig = lst_original.std()

    def classify(value):
        if value > mean_lst_orig + 2 * std_lst_orig:
            return "critical"
        elif value > mean_lst_orig + std_lst_orig:
            return "high"
        elif value > mean_lst_orig:
            return "moderate"
        elif value > mean_lst_orig - std_lst_orig:
            return "normal"
        return "cool"

    tiers_before = [classify(v) for v in lst_original]

    # Resolve target cells once.
    if not active_interventions:
        resolved_targets = []

    elif target_cells is not None:
        resolved_targets = list(target_cells)

    else:
        resolved_targets = [
            gid
            for gid, tier in zip(grid_ids, tiers_before)
            if tier in ("critical", "high")
        ]

    target_mask = np.isin(grid_ids, resolved_targets)
    n_target = int(target_mask.sum())

    # Apply interventions to the same target cells.
    modified_df = features_df.copy()

    for intervention, intensity in active_interventions.items():
        modified_df = apply_intervention(
            modified_df,
            intervention,
            intensity,
            resolved_targets,
        )

    # Recalculate dependent features only when an intervention is active.
    if active_interventions:
        modified_df = recompute_derived_features(modified_df)

    # Modified predictions.
    X_modified = modified_df[feature_names].fillna(0)
    X_mod_scaled = scaler.transform(X_modified)
    lst_modified = model.predict(X_mod_scaled)

    delta_t = lst_modified - lst_original

    tiers_after = [classify(v) for v in lst_modified]

    hotspots_before = sum(
        tier in ("critical", "high") for tier in tiers_before
    )
    hotspots_after = sum(
        tier in ("critical", "high") for tier in tiers_after
    )

    # Cost estimate.
    area_km2 = n_target * 0.25

    total_cost = sum(
        INTERVENTIONS[key]["cost_per_km2_million"]
        * intensity
        * area_km2
        for key, intensity in active_interventions.items()
    )

    # Cooling is the negative of the model's temperature delta.
    targeted_delta = delta_t[target_mask] if n_target > 0 else np.array([])

    if len(targeted_delta) > 0:
        mean_cooling = -float(targeted_delta.mean())
        max_cooling = float((-targeted_delta).max())
    else:
        mean_cooling = 0.0
        max_cooling = 0.0

    cell_results = [
        {
            "grid_id": gid,
            "lst_before": round(float(before), 2),
            "lst_after": round(float(after), 2),
            "delta_t": round(float(delta), 2),
            "tier_before": tier_before,
            "tier_after": tier_after,
        }
        for gid, before, after, delta, tier_before, tier_after in zip(
            grid_ids,
            lst_original,
            lst_modified,
            delta_t,
            tiers_before,
            tiers_after,
        )
    ]

    return {
        "summary": {
            "cells_modified": n_target,
            "mean_cooling_c": round(mean_cooling, 2),
            "max_cooling_c": round(max_cooling, 2),
            "hotspots_before": hotspots_before,
            "hotspots_after": hotspots_after,
            "hotspot_reduction_pct": round(
                (hotspots_before - hotspots_after)
                / max(hotspots_before, 1)
                * 100,
                1,
            ),
            "cost_estimate_m": round(float(total_cost), 1),
            "cost_efficiency_c_per_m": (
                round(abs(mean_cooling) / max(total_cost, 0.1), 3)
                if total_cost > 0
                else 0.0
            ),
        },
        "cell_results": cell_results,
    }


def load_preset_scenarios(city_id: str):
    """Load pre-computed scenario results for one city."""

    presets_file = city_presets_file(city_id)

    if not presets_file.exists():
        return []

    with open(presets_file) as f:
        return json.load(f)
