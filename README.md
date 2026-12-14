# F1 Strategy & Telemetry Engine

[![Python Version](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/)
[![Database](https://img.shields.io/badge/database-SQLite-green.svg)](https://www.sqlite.org/)
[![Status](https://img.shields.io/badge/status-M0--M8%20Complete-brightgreen.svg)]()

> **Notice:** This is an independent educational motorsport analytics and strategy simulation platform. It is not affiliated with, endorsed by, or sponsored by Formula 1, the FIA, or Formula 1 teams.

---

## 1. Project Overview & Differentiators

The **F1 Strategy & Telemetry Engine** is an end-to-end race-engineering decision-support application. It ingests historical Formula 1 session, lap, tyre stint, pit-stop, weather, telemetry, and race control data into a relational database, performs production SQL analytics, trains race-aware lap-time regressors, and simulates alternative pit-stop strategies under green-flag and safety-car scenarios.

### Key Differentiators
1. **Race-Based Model Validation**: Respects temporal and event boundaries; prevents data leakage by holding out entire sessions/races rather than randomly sampling neighbouring laps.
2. **Contextual Tyre-Age Analytics**: Models pace degradation while accounting for stint duration, an **estimated fuel-load proxy** (`lap_number` progression in ML features and an assumed `-0.035 s/lap` linear fuel-burn pace effect in strategy simulation, since public OpenF1 feeds do not expose true fuel mass), and track context.
3. **Prescriptive Strategy Simulator**: Evaluates multi-scenario candidate pit strategies (one-stop, two-stop) with explicit incremental pit loss accounting to avoid double-counting.
4. **Conditional Safety-Car Dynamics**: Recalculates candidate costs during safety-car windows dynamically rather than relying on naive heuristic rules.
5. **Auditable & Explainable Decision Support**: Discloses empirical uncertainty intervals, sensitivity indicators, and clear plain-language rationales for strategy rankings.

---

## 2. Architecture & Data Flow

```text
 PUBLIC F1 DATA SOURCES
 OpenF1 API / Jolpica API
         |
         v
 INGESTION / API CLIENT (requests, backoff, retries, schemas)
         |
         v
 RAW DATA SNAPSHOTS (JSON / data manifests)
         |
         v
 TRANSFORM / FEATURE LAYER (lap-to-stint mapping, tyre-age logic)
         |
         v
 RELATIONAL DATABASE (SQLite)
 meetings | sessions | drivers | laps | telemetry | tyre_stints | pit_stops | weather | race_events
         |
  +------+------+
  |             |
  v             v
SQL ANALYTICS  MODEL PIPELINE (scikit-learn Pipelines, race-aware split)
  |             |
  +------+------+
         |
         v
 STRATEGY SIMULATOR (candidate search, incremental pit loss, safety-car logic)
         |
         v
 STREAMLIT DASHBOARD (multipage interactive UI, Plotly charts)
```

---

## 3. Repository Structure

```text
f1-strategy-telemetry-engine/
├── .devcontainer/
│   └── devcontainer.json
├── .env.example
├── .gitattributes
├── .gitignore
├── .streamlit/
│   ├── config.toml
│   └── secrets.toml.example
├── app.py                      # Streamlit entry point (Race Overview)
├── conftest.py
├── f1_engine.db                # SQLite database (tracked via Git LFS)
├── pytest.ini
├── README.md
├── requirements.txt
├── config/
│   ├── __init__.py
│   └── settings.py
├── data/
│   ├── raw/
│   ├── processed/
│   └── sample/
├── ingestion/
│   ├── __init__.py
│   ├── api_client.py
│   ├── fetch_sessions.py
│   ├── fetch_session_data.py
│   ├── normalize.py
│   └── validate.py
├── database/
│   ├── __init__.py
│   ├── schema.sql
│   ├── db.py
│   ├── repository.py
│   └── load_data.py
├── sql_queries/
│   ├── driver_pace.sql
│   ├── driver_pace_rank.sql
│   ├── lap_delta.sql
│   ├── outlier_laps.sql
│   ├── pit_stops.sql
│   ├── pre_post_pit.sql
│   ├── sector_bests.sql
│   ├── stint_length.sql
│   └── tyre_compound.sql
├── analysis/
│   ├── __init__.py
│   ├── lap_analysis.py
│   ├── telemetry_analysis.py
│   ├── tyre_analysis.py
│   └── data_quality.py
├── features/
│   ├── __init__.py
│   └── build_features.py
├── models/
│   ├── __init__.py
│   ├── train_lap_time.py
│   ├── train_tyre_model.py
│   ├── predict.py
│   └── evaluate.py
├── strategy/
│   ├── __init__.py
│   ├── cost_model.py
│   ├── candidate_generator.py
│   ├── pit_optimizer.py
│   └── scenario_simulator.py
├── dashboard/
│   ├── __init__.py
│   ├── components.py
│   └── pages/
│       ├── 1_Race_Explorer.py
│       ├── 2_Telemetry.py
│       ├── 3_Tyre_Analytics.py
│       ├── 4_Pit_Strategy.py
│       ├── 5_Scenario_Lab.py
│       └── 6_Model_Evaluation.py
├── tests/
│   ├── __init__.py
│   ├── test_api_client.py
│   ├── test_dashboard.py
│   ├── test_data_validation.py
│   ├── test_database.py
│   ├── test_features.py
│   ├── test_models.py
│   └── test_strategy.py
└── artifacts/
    ├── heldout_evaluation_detailed.json
    ├── lap_time_metrics.json
    ├── lap_time_model.joblib
    ├── tyre_degradation_model.joblib
    └── tyre_metrics.json
```

---

## 4. Setup & Installation

### Windows PowerShell
```powershell
# Create and activate virtual environment
python -m venv .venv
.venv\Scripts\Activate.ps1

# Install project dependencies
python -m pip install -r requirements.txt

# Copy environment configuration
Copy-Item .env.example .env
```

### Linux / macOS
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

---

## 5. Quick Start

```powershell
# From project root
Set-Location "C:\path\to\f1-strategy-telemetry-engine"

# 1. Run all 25 tests
& ".venv\Scripts\python.exe" -m pytest -v

# 2. Ingest a new session (e.g. session 9157 = 2023 Monza Race)
$env:PYTHONPATH = "."
& ".venv\Scripts\python.exe" -m ingestion.fetch_session_data --session_key 9157 --telemetry_drivers 2
& ".venv\Scripts\python.exe" -m database.load_data --session_key 9157

# 3. Retrain lap-time & tyre models
& ".venv\Scripts\python.exe" -m models.train_lap_time
& ".venv\Scripts\python.exe" -m models.train_tyre_model

# 4. Launch dashboard (requires network access)
& ".venv\Scripts\python.exe" -m streamlit run app.py
# → open http://localhost:8501
```

---

## 6. Live Data & Model Results

### Ingested Sessions (`f1_engine.db` — SQLite)
| session_key | Circuit | Type | Laps | Stints | Pit Stops | Selected-Driver Telemetry rows (`--telemetry_drivers 2`) |
|-------------|---------|------|------|--------|-----------|-------------------------------------------------------------|
| 9126 | Silverstone | Race | 974 | 44 | 24 | 67,142 *(2 selected drivers)* |
| 9157 | Monza | Race | 968 | 45 | 25 | 71,962 *(2 selected drivers)* |

> **Telemetry Coverage Scope:** The `139,104` total telemetry rows represent high-frequency sensor logs collected for **2 selected drivers per session** (`TELEMETRY_DRIVER_LIMIT=2`), not full 20-driver grid telemetry coverage, to respect OpenF1 API limits and repository storage size.

### Lap-Time Model Evaluation

#### A. Strict Cross-Session Holdout (`Train: 9126 Silverstone [823 laps] → Test: 9157 Monza [902 laps]`)
All four models are fitted strictly on `X_train`, evaluated on the exact same `902` clean Monza holdout rows predicting `lap_duration`, with zero session overlap and strictly lag-1 features (`previous_lap_time` shifted by 1 within driver):

| Model | MAE (s) | RMSE (s) | vs. Dummy Baseline |
|-------|---------|----------|--------------------|
| Dummy (Median) baseline | 6.012 | 6.120 | — |
| Ridge linear | 5.932 | 6.039 | -0.080s (+1.33%) |
| Random Forest | 5.586 | 5.913 | -0.426s (+7.09%) |
| **HistGBM (selected)** | **5.439** | **5.709** | **-0.574s (+9.55%)** |

> *Why cross-circuit MAE is ~5.4–6.0s:* Training on only 1 circuit (`Silverstone`, clean median `93.112s`) and testing on a structurally faster unseen circuit (`Monza`, clean median `86.989s`) introduces a `6.123s` baseline pace offset. Strict holdout per-driver MAE ranges from `4.825s` (STR) to `6.031s` (VER).
>
> *Within-race generalization check:* On a driver-grouped 2-fold split within Monza (`433` train laps, `469` unseen-driver test laps, zero driver overlap), holdout error drops to `0.768s` (Dummy) → `0.598s` (Ridge) → `0.567s` (HistGBM) → `0.522s` (Random Forest).

#### B. Production Artifact Evaluation (`lap_time_model.joblib` refitted on all `1,725` clean laps)
For live dashboard inference, `models/train_lap_time.py` refits `HistGradientBoostingRegressor` across all clean laps from both ingested sessions (`Silverstone + Monza = 1,725 laps`). Evaluated on the `902` Monza laps (`artifacts/heldout_evaluation_detailed.json`, in-sample fit rather than cross-circuit holdout):
- **Overall MAE:** **0.296s** | **Overall RMSE:** **0.516s**
- **By Compound:** HARD = `0.274s` (`482` laps), MEDIUM = `0.322s` (`420` laps)
- **Per-Driver MAE Range:** `0.199s` (ALO) – `0.385s` (PIA) (`RUS: 0.204s`, `LEC: 0.234s`, `SAI: 0.239s`, `VER: 0.254s`, `HAM: 0.290s`)

### Fuel-Load Modelling Assumption
OpenF1 public historical feeds do not report actual car fuel mass (`kg`). Accordingly, fuel progression is represented using an **estimated fuel-load proxy**:
- In ML feature engineering (`features/build_features.py`), `lap_number` acts as a proxy for fuel burn progression over the race distance.
- In strategy simulation (`strategy/cost_model.py`), pace estimation applies an explicit linear fuel-burn assumption of `-0.035 s/lap` (`fuel_correction_per_lap`).

---

## 7. Development Milestones

- [x] **M0: Foundation & Setup**: Repository structure, configuration module, virtualenv setup, and dependencies.
- [x] **M1: API Discovery & Session Selection**: Dynamic discovery of 2023+ OpenF1 sessions and schema contracts.
- [x] **M2: Data Ingestion & Validation**: Robust data fetcher with retries, exponential backoff, raw storage, and validation.
- [x] **M3: Relational Database & Idempotent Loader**: Normalized SQLite schema, `INSERT OR REPLACE` upsert logic, and integrity tests.
- [x] **M4: SQL Analytics & Python EDA**: 9 portfolio analytical SQL queries with CTEs, window functions, and timing statistics.
- [x] **M5: Feature Engineering & Machine Learning**: Lap-to-stint mapping, tyre degradation baseline vs regressor with race-grouped CV.
- [x] **M6: Pit-Stop Strategy Simulator**: Multi-stop candidate generation, incremental pit loss, and safety-car scenario engine.
- [x] **M7: Streamlit Multipage Dashboard**: Interactive visualization for race pace, telemetry traces, tyre degradation, and strategy simulator.
- [x] **M8: Test Suite, Audit & Release**: 25/25 pytest passing, reproducible pipeline, and final documentation.
