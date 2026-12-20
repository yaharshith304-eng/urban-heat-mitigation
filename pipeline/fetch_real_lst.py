
"""
Fetch real Land Surface Temperature from Landsat Collection 2 Level-2
through Microsoft's Planetary Computer STAC API.

This script compares Landsat observations with the project's synthetic
temperature estimates. This is a diagnostic comparison, NOT independent
validation of the XGBoost model.
"""

import json
import sys
import time
from datetime import datetime, timedelta

import numpy as np
import pandas as pd
import geopandas as gpd
import rasterio

from rasterio.windows import from_bounds, Window
from rasterio.warp import transform_bounds
from rasterio.transform import rowcol

from pipeline.config import (
    CITIES,
    PROCESSED_DIR,
    LANDSAT_SCALE_FACTOR,
    LANDSAT_OFFSET,
)

STAC_URL = "https://planetarycomputer.microsoft.com/api/stac/v1"


class FetchError(Exception):
    """Raised when a city's satellite fetch fails."""
    pass


def _search_best_scene(catalog, bbox_list, cloud_cover_max=30):
    """Find a low-cloud Landsat 8/9 scene covering the requested city."""

    today = datetime.utcnow().date()

    windows = [
        (f"{today.year}-04-01", today.isoformat()),
        ((today - timedelta(days=730)).isoformat(), today.isoformat()),
    ]

    for start, end in windows:
        search = catalog.search(
            collections=["landsat-c2-l2"],
            bbox=bbox_list,
            datetime=f"{start}/{end}",
            query={
                "eo:cloud_cover": {"lt": cloud_cover_max},
                "platform": {"in": ["landsat-8", "landsat-9"]},
            },
        )

        items = list(search.item_collection())

        if items:
            return min(
                items,
                key=lambda item: item.properties.get(
                    "eo:cloud_cover", 100
                ),
            )

    return None


def fetch_real_lst(city_id="new_delhi", cloud_cover_max=30):

    try:
        import pystac_client
        import planetary_computer
        from rasterstats import zonal_stats

    except ImportError as exc:
        raise FetchError(
            "Missing packages. Install pystac-client, "
            "planetary-computer and rasterstats."
        ) from exc

    if city_id not in CITIES:
        raise FetchError(f"Unknown city: {city_id}")

    city = CITIES[city_id]

    bbox = city["bbox"]

    bbox_list = [
        bbox["west"],
        bbox["south"],
        bbox["east"],
        bbox["north"],
    ]

    city_dir = PROCESSED_DIR / city_id

    grid_path = city_dir / "grid.geojson"
    features_path = city_dir / "features.parquet"

    if not grid_path.exists():
        raise FetchError(f"Grid not found: {grid_path}")

    print(f"\nSearching Landsat data for {city['name']}...")

    catalog = pystac_client.Client.open(
        STAC_URL,
        modifier=planetary_computer.sign_inplace,
    )

    item = _search_best_scene(
        catalog,
        bbox_list,
        cloud_cover_max,
    )

    if item is None:
        raise FetchError("No suitable Landsat scene found.")

    print(f"Scene: {item.id}")
    print(f"Date: {item.properties['datetime']}")
    print(f"Cloud cover: {item.properties.get('eo:cloud_cover')}%")

    asset = item.assets.get("lwir11") or item.assets.get("ST_B10")

    if asset is None:
        raise FetchError("Landsat thermal band not found.")

    print("Reading Landsat thermal band...")

    with rasterio.open(asset.href) as src:

        raster_crs = src.crs

        if raster_crs is None:
            raise FetchError("Raster CRS is missing.")

        west, south, east, north = transform_bounds(
            "EPSG:4326",
            raster_crs,
            *bbox_list,
        )

        raw_window = from_bounds(
            west,
            south,
            east,
            north,
            transform=src.transform,
        )

        # Round outward to whole pixels and clip to raster bounds.
        col_start = max(0, int(np.floor(raw_window.col_off)))
        row_start = max(0, int(np.floor(raw_window.row_off)))

        col_end = min(
            src.width,
            int(np.ceil(raw_window.col_off + raw_window.width)),
        )

        row_end = min(
            src.height,
            int(np.ceil(raw_window.row_off + raw_window.height)),
        )

        if col_end <= col_start or row_end <= row_start:
            raise FetchError("City bounding box does not overlap raster.")

        window = Window(
            col_start,
            row_start,
            col_end - col_start,
            row_end - row_start,
        )

        dn = src.read(
            1,
            window=window,
            masked=True,
        ).astype(np.float32)

        win_transform = src.window_transform(window)

        raster_nodata = src.nodata

    if dn.size == 0:
        raise FetchError("Empty Landsat raster window.")

    # Convert digital numbers to temperature.
    # USGS Collection 2 Level-2 surface temperature calibration.
    dn_data = dn.filled(np.nan)

    invalid = (
        np.ma.getmaskarray(dn)
        | ~np.isfinite(dn_data)
        | (dn_data == 0)
    )

    lst_kelvin = (
        dn_data * LANDSAT_SCALE_FACTOR + LANDSAT_OFFSET
    )

    lst_celsius = lst_kelvin - 273.15

    invalid |= (
        (lst_celsius < -20)
        | (lst_celsius > 70)
    )

    lst_celsius[invalid] = np.nan

    valid_count = int(np.sum(np.isfinite(lst_celsius)))

    if valid_count == 0:
        raise FetchError("No valid Landsat temperature pixels.")

    valid_pct = 100 * valid_count / lst_celsius.size

    print(
        f"Landsat temperature range: "
        f"{np.nanmin(lst_celsius):.2f} to "
        f"{np.nanmax(lst_celsius):.2f} C"
    )

    print(f"Valid pixels: {valid_pct:.2f}%")

    # City-centre diagnostic.
    import pyproj

    to_raster_crs = pyproj.Transformer.from_crs(
        "EPSG:4326",
        raster_crs,
        always_xy=True,
    )

    center_lon, center_lat = city["center"]

    cx, cy = to_raster_crs.transform(
        center_lon,
        center_lat,
    )

    r, c = rowcol(win_transform, cx, cy)

    if 0 <= r < lst_celsius.shape[0] and 0 <= c < lst_celsius.shape[1]:
        center_val = lst_celsius[r, c]

        print(
            f"City-centre pixel temperature: "
            f"{center_val:.2f} C"
        )
    else:
        print("City centre is outside the raster window.")

    # Read grid and transform to raster CRS.
    grid = gpd.read_file(grid_path)

    if grid.crs is None:
        raise FetchError("Grid CRS is missing.")

    grid_in_raster_crs = grid.to_crs(raster_crs)

    # Calculate mean satellite temperature per grid cell.
    stats = zonal_stats(
        grid_in_raster_crs.geometry,
        lst_celsius,
        affine=win_transform,
        stats=["mean", "count"],
        nodata=np.nan,
        all_touched=False,
    )

    grid["lst_satellite_c"] = [
        s["mean"] for s in stats
    ]

    cells_covered = int(
        sum(s["mean"] is not None for s in stats)
    )

    print(
        f"Grid cells with valid observations: "
        f"{cells_covered}/{len(grid)}"
    )

    # City-centre grid-cell cross-check.
    try:
        from shapely.geometry import Point

        center_point = Point(
            center_lon,
            center_lat,
        )

        center_point_raster = gpd.GeoSeries(
            [center_point],
            crs="EPSG:4326",
        ).to_crs(raster_crs).iloc[0]

        containing = grid_in_raster_crs[
            grid_in_raster_crs.geometry.contains(
                center_point_raster
            )
        ]

        if len(containing) > 0:

            center_grid_value = grid.loc[
                containing.index[0],
                "lst_satellite_c",
            ]

            print(
                "City-centre grid-cell mean: "
                f"{center_grid_value} C"
            )

    except Exception as exc:
        print(f"Grid cross-check skipped: {exc}")

    # Compare with synthetic feature data.
    validation = None
    comparison_note = (
        "Diagnostic comparison against synthetic lst_mean; "
        "not independent XGBoost validation."
    )

    if features_path.exists():

        features = pd.read_parquet(features_path)

        required = {"grid_id", "lst_mean"}

        if required.issubset(features.columns):

            merged = (
                grid[["grid_id", "lst_satellite_c"]]
                .merge(
                    features[["grid_id", "lst_mean"]],
                    on="grid_id",
                    how="inner",
                    validate="one_to_one",
                )
                .dropna()
            )

            merged = merged[
                np.isfinite(merged["lst_satellite_c"])
                & np.isfinite(merged["lst_mean"])
            ]

            if len(merged) >= 10:

                diff = (
                    merged["lst_satellite_c"]
                    - merged["lst_mean"]
                )

                rmse = float(
                    np.sqrt(np.mean(diff ** 2))
                )

                mae = float(
                    np.mean(np.abs(diff))
                )

                corr = float(
                    merged["lst_satellite_c"].corr(
                        merged["lst_mean"]
                    )
                )

                if not np.isfinite(corr):
                    corr = None

                validation = {
                    "rmse_c": round(rmse, 2),
                    "mae_c": round(mae, 2),
                    "correlation": (
                        round(corr, 3)
                        if corr is not None
                        else None
                    ),
                    "comparison_cells": len(merged),
                    "comparison_type": "synthetic_vs_landsat",
                }

                print("\nSynthetic vs Landsat diagnostic:")

                print(f"RMSE: {rmse:.2f} C")
                print(f"MAE: {mae:.2f} C")
                print(f"Correlation: {corr}")

            else:
                print(
                    "Not enough matching valid cells "
                    "for comparison."
                )

        else:
            print("Required feature columns are missing.")

    # Save real satellite per-cell values.
    out_path = city_dir / "landsat_validation.geojson"

    grid[
        ["grid_id", "lst_satellite_c", "geometry"]
    ].to_file(
        out_path,
        driver="GeoJSON",
    )

    meta = {
        "city_id": city_id,
        "source": (
            "Landsat Collection 2 Level-2 Surface Temperature "
            "(USGS/NASA, via Microsoft Planetary Computer)"
        ),
        "scene_id": item.id,
        "scene_datetime": item.properties["datetime"],
        "cloud_cover_pct": item.properties.get("eo:cloud_cover"),
        "platform": item.properties.get("platform"),
        "cells_covered": cells_covered,
        "total_cells": len(grid),
        "valid_pixels": valid_count,
        "total_pixels": int(lst_celsius.size),
        "validation": validation,
        "validation_note": comparison_note,
        "fetched_at": datetime.utcnow().isoformat() + "Z",
    }

    meta_path = city_dir / "landsat_validation_meta.json"

    meta_path.write_text(
        json.dumps(meta, indent=2),
        encoding="utf-8",
    )

    print(f"\nSaved: {out_path}")
    print(f"Saved: {meta_path}")
    print("Landsat fetch completed.\n")

    return meta


def fetch_many(
    city_ids,
    cloud_cover_max=30,
    pause_seconds=1.0,
):

    results = []

    for i, city_id in enumerate(city_ids, 1):

        print("\n" + "=" * 60)
        print(f"[{i}/{len(city_ids)}] {city_id}")
        print("=" * 60)

        try:
            meta = fetch_real_lst(
                city_id,
                cloud_cover_max=cloud_cover_max,
            )

            results.append({
                "city_id": city_id,
                "status": "ok",
                "meta": meta,
            })

        except FetchError as exc:

            print(f"SKIPPED: {exc}")

            results.append({
                "city_id": city_id,
                "status": "skipped",
                "error": str(exc),
            })

        except Exception as exc:

            print(f"FAILED: {exc}")

            results.append({
                "city_id": city_id,
                "status": "failed",
                "error": str(exc),
            })

        if i < len(city_ids):
            time.sleep(pause_seconds)

    print("\nBATCH SUMMARY")

    for result in results:

        if result["status"] == "ok":

            validation = result["meta"].get("validation")

            if validation:
                print(
                    f"{result['city_id']}: "
                    f"RMSE {validation['rmse_c']} C"
                )
            else:
                print(
                    f"{result['city_id']}: "
                    "No comparison data"
                )

        else:
            print(
                f"{result['city_id']}: "
                f"{result['status']} - "
                f"{result['error']}"
            )

    return results


if __name__ == "__main__":

    if len(sys.argv) > 1 and sys.argv[1] == "all":

        fetch_many(list(CITIES.keys()))

    elif len(sys.argv) > 1 and "," in sys.argv[1]:

        fetch_many([
            city.strip()
            for city in sys.argv[1].split(",")
        ])

    else:

        target_city = (
            sys.argv[1]
            if len(sys.argv) > 1
            else "new_delhi"
        )

        try:
            fetch_real_lst(target_city)

        except FetchError as exc:
            print(f"\nFailed: {exc}")
            sys.exit(1)
