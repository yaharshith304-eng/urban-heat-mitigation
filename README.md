# 🌍 GreenShield AI — Urban Heat Mitigation

<p align="center">
  <img src="docs/banner.svg" alt="GreenShield AI Urban Heat Mitigation" width="100%">
</p>

<h1 align="center">GreenShield AI</h1>

<p align="center">
  <strong>AI-powered urban heat intelligence and cooling-intervention simulation for 20 Indian cities.</strong><br>
  Explore urban heat patterns, understand their potential drivers, and evaluate cooling strategies.
</p>

<p align="center">
  <a href="https://urban-heat-mitigation-mu.vercel.app/">Live Demo</a> ·
  <a href="https://urban-heat-api.onrender.com/docs">API Documentation</a>
</p>

![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=black)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.x-3776AB?logo=python&logoColor=white)
![XGBoost](https://img.shields.io/badge/ML-XGBoost-orange)
![License](https://img.shields.io/badge/license-MIT-green)

---

## 1. Overview

GreenShield AI is an AI-powered urban heat intelligence platform that combines machine learning, geospatial analysis, explainable AI, and interactive visualization.

The platform explores urban temperature patterns across **20 Indian cities**, identifies potential heat hotspots, analyzes environmental and urban heat drivers, and simulates possible cooling interventions.

A shared **XGBoost regression model** is used for temperature estimation, while **SHAP** provides feature-importance explanations.

The scenario simulation engine allows users to explore how different urban cooling interventions may influence model predictions.

**Current status:** V1.6 — actively being improved.

## 2. Problem Statement

Urban areas can experience elevated temperatures due to several interacting factors:

- Dense construction and building development.
- High proportions of impervious surfaces.
- Reduced vegetation and tree cover.
- Limited green spaces.
- Changes in surface properties and urban land use.

Understanding these patterns is important for developing more climate-resilient cities.

GreenShield AI aims to provide an interactive platform for exploring urban heat patterns and evaluating potential mitigation strategies.

## 3. Proposed Solution

GreenShield AI combines:

- Geospatial urban feature analysis.
- Machine-learning-based temperature estimation.
- Heat hotspot visualization.
- SHAP-based model explanations.
- Interactive cooling-intervention simulations.
- Satellite-derived temperature comparison.

The application provides an integrated workflow from heat exploration to intervention scenario analysis.

## 4. Architecture

<p align="center">
  <img src="docs/architecture.svg" alt="GreenShield AI system architecture" width="100%">
</p>

### End-to-end workflow

```text
City and spatial datasets
          ↓
Feature engineering
          ↓
GeoParquet / processed grid data
          ↓
Shared XGBoost model
          ↓
Temperature estimation
          ↓
SHAP feature explanations
          ↓
FastAPI backend
          ↓
React frontend
          ↓
Interactive maps and visualizations
          ↓
Heat analysis and mitigation simulations
```

## 5. Core Capabilities

### 5.1 Urban Heat Mapping

Interactive spatial grids visualize estimated land surface temperature and heat hotspot categories.

Users can explore supported cities and investigate spatial differences in urban heat patterns.

### 5.2 Heat Hotspot Identification

The platform highlights grid cells categorized by heat severity, helping users identify areas that may require further investigation.

### 5.3 AI-Based Temperature Estimation

A shared XGBoost regression model estimates land surface temperature using engineered urban and environmental features.

### 5.4 Explainable AI — SHAP

SHAP-based feature attribution helps explain how input features influence model predictions.

The Heat Drivers section provides insights into the model's learned relationships with urban and environmental variables.

### 5.5 Cooling Scenario Builder

Users can explore different urban cooling interventions and compare baseline predictions with simulated outcomes.

### 5.6 Interactive Spatial Visualization

The application uses Deck.gl and MapLibre GL for interactive geospatial visualization and Recharts for analytical comparisons.

### 5.7 Temperature Context

The platform distinguishes land surface temperature (LST) from ambient air temperature.

These are different measurements and should not be interpreted interchangeably.

## 6. Mitigation Scenario Simulation

The scenario engine explores five potential urban cooling interventions:

| Intervention | Description |
|---|---|
| Tree Cover | Simulates increased vegetation and tree coverage |
| Cool Roofs | Explores changes associated with reflective roofing |
| Green Roofs | Simulates additional rooftop vegetation |
| Water Bodies | Explores changes in water coverage |
| Albedo Improvement | Simulates changes in surface reflectivity |

### Simulation workflow

1. Select a city and mitigation intervention.
2. Adjust the intervention intensity.
3. Identify the grid cells affected by the scenario.
4. Recalculate relevant engineered features.
5. Generate modified temperature predictions using the trained model.
6. Compare baseline and simulated outputs.
7. Calculate scenario-level cooling estimates, hotspot changes, and illustrative costs.

### Scenario outputs

- Mean predicted temperature change.
- Maximum predicted cooling.
- Hotspot count before and after simulation.
- Estimated hotspot reduction percentage.
- Illustrative intervention cost.
- Cell-level scenario results.

**Important:** These are model-based simulation estimates, not measured real-world cooling outcomes. They depend on the model, input assumptions, intervention formulas, and synthetic demonstration dataset. Cost estimates are illustrative and are not verified project budgets.

## 7. Model and Evaluation

The platform uses a shared XGBoost regression model rather than maintaining separate models for each city.

The model processes engineered urban and environmental features to estimate land surface temperature.

SHAP is used to investigate feature contributions and improve prediction interpretability.

### Evaluation considerations

Model performance should be interpreted in the context of the dataset and evaluation procedure.

The current demonstration dataset contains synthetic engineered features. Therefore, internal cross-validation results should not be treated as independently verified real-world accuracy.

Independent evaluation using real satellite-derived observations and suitable held-out datasets remains an important future improvement.

## 8. Landsat Satellite Data Comparison

GreenShield AI includes a diagnostic comparison against **Landsat Collection 2 Level-2 Surface Temperature** data accessed through Microsoft's Planetary Computer STAC API.

### Data processing workflow

1. Search for suitable Landsat scenes covering the selected city.
2. Retrieve the thermal surface-temperature asset.
3. Convert raw temperature values using the documented Landsat scale and offset.
4. Convert temperature values from Kelvin to Celsius.
5. Transform the urban grid into the satellite raster coordinate system.
6. Calculate mean satellite-derived surface temperature for individual grid cells.
7. Match the satellite observations with corresponding synthetic feature records.
8. Calculate diagnostic comparison metrics.

### Comparison metrics

- Root Mean Square Error (RMSE).
- Mean Absolute Error (MAE).
- Pearson spatial correlation.
- Number of grid cells compared.
- Satellite scene date and cloud coverage.
- Grid coverage.

### Understanding the results

The current satellite comparison evaluates the agreement between satellite-derived temperature measurements and the synthetic `lst_mean` feature values.

For example, the Bengaluru diagnostic comparison produced:

| Metric | Result |
|---|---:|
| RMSE | 8.06°C |
| MAE | 7.15°C |
| Correlation | -0.338 |
| Compared grid cells | 4,225 |

These results indicate that the synthetic spatial temperature pattern did not closely match the selected Landsat scene.

**Scientific limitation:** This is a diagnostic comparison against synthetic temperature features. It is not independent validation of the XGBoost model and does not establish real-world prediction accuracy.

A single satellite overpass also cannot represent all daily, seasonal, or weather-related temperature variations.

## 9. Technology Stack

| Layer | Technology |
|---|---|
| Programming | Python, JavaScript |
| Machine Learning | XGBoost, SHAP |
| Data Processing | Pandas, NumPy |
| Geospatial | GeoPandas, GeoParquet |
| Raster Processing | Rasterio, Rasterstats |
| Backend | FastAPI |
| Frontend | React, Vite |
| Maps | Deck.gl, MapLibre GL |
| Charts | Recharts |
| Satellite Data | Landsat Collection 2, Planetary Computer STAC |
| Deployment | Vercel, Render |

## 10. Project Structure

```text
urban-heat-mitigation/
│
├── api/
│   └── main.py
│
├── data/
│   ├── raw/
│   ├── processed/
│   └── scenarios/
│
├── models/
│   ├── artifacts/
│   └── simulate.py
│
├── pipeline/
│   ├── config.py
│   ├── generate_synthetic.py
│   └── fetch_real_lst.py
│
├── frontend/
│   ├── src/
│   ├── public/
│   └── package.json
│
├── docs/
│   ├── banner.svg
│   └── architecture.svg
│
├── requirements.txt
└── README.md
```

## 11. Run Locally

### Prerequisites

- Python 3.13
- Node.js and npm
- Git

### Step 1: Clone the repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd urban-heat-mitigation
```

### Step 2: Create a Python environment

```bash
python -m venv .venv
```

Activate on Windows CMD:

```cmd
.venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

### Step 3: Start the backend

```bash
uvicorn api.main:app --reload --port 8000
```

Backend:

`http://127.0.0.1:8000`

API documentation:

`http://127.0.0.1:8000/docs`

### Step 4: Start the frontend

Open another terminal:

```bash
cd frontend
npm install
npm run dev
```

Frontend:

`http://localhost:5173`

Select a city from the application to explore its available heat analysis and scenario features.

## 12. Deployment

The application is deployed using:

- **Frontend:** Vercel
- **Backend:** Render
- **Data and model artifacts:** Repository-hosted processed data and trained artifacts

### Live application

- [Open GreenShield AI](https://urban-heat-mitigation-mu.vercel.app/)
- [Explore API documentation](https://urban-heat-api.onrender.com/docs)

## 13. Limitations

The current version is an academic demonstration and has the following limitations:

- The multi-city demonstration feature dataset is synthetic.
- Some urban and environmental relationships are generated using simplified assumptions.
- The synthetic dataset is not a substitute for independently collected real-world observations.
- Satellite comparisons are diagnostic and do not independently validate XGBoost predictions.
- Scenario outputs are model predictions, not measured cooling outcomes.
- Intervention cost estimates are illustrative.
- More extensive real-world data and independent validation are required before practical planning use.

## 14. Future Scope

Potential future improvements include:

- Integrating real satellite-derived training datasets.
- Using real vegetation, building, road, and water-body information.
- Improving model evaluation with independent observations.
- Developing more detailed urban cooling cost models.
- Adding temporal and seasonal temperature analysis.
- Expanding the platform with additional cities.
- Supporting location-specific urban heat mitigation planning.

## 15. License

This project is licensed under the MIT License.

---

<p align="center">
  <strong>GreenShield AI — Exploring AI-driven approaches to urban heat mitigation.</strong>
</p>

<p align="center">
  <a href="https://urban-heat-mitigation-mu.vercel.app/">Live Demo</a> ·
  <a href="https://urban-heat-api.onrender.com/docs">API Documentation</a>
</p>