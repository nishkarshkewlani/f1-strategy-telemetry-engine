"""Model evaluation reports, baseline comparisons, and compound/driver error breakdowns."""

import json
import logging
from typing import Any, Dict
import pandas as pd
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.pipeline import Pipeline

from config import settings
from features.build_features import build_dataset, get_train_test_data
from models.predict import LapTimePredictor
from models.train_lap_time import (
    CATEGORICAL_FEATURES,
    NUMERIC_FEATURES,
    TARGET,
    create_preprocessor,
    evaluate_predictions,
)

logger = logging.getLogger(__name__)


def _breakdown_by_group(df_eval: pd.DataFrame) -> Dict[str, Any]:
    """Compute per-compound and per-driver error breakdowns on an evaluated slice."""
    compound_breakdown = {}
    for comp, grp in df_eval.groupby("compound"):
        compound_breakdown[comp] = {
            "laps": len(grp),
            "mae": round(float(grp["abs_error"].mean()), 3),
            "mean_error": round(float(grp["error_seconds"].mean()), 3),
        }

    driver_breakdown = {}
    for drv, grp in df_eval.groupby("name_acronym"):
        driver_breakdown[drv] = {
            "laps": len(grp),
            "mae": round(float(grp["abs_error"].mean()), 3),
        }

    return {
        "overall_mae": round(float(df_eval["abs_error"].mean()), 3),
        "overall_rmse": round(float((df_eval["error_seconds"] ** 2).mean() ** 0.5), 3),
        "by_compound": compound_breakdown,
        "by_driver": driver_breakdown,
    }


def generate_evaluation_report(holdout_session_key: int = 9157) -> Dict[str, Any]:
    """Evaluate strict cross-session holdout vs. refitted production artifact on Monza."""
    predictor = LapTimePredictor()
    if predictor.model is None:
        raise RuntimeError("No trained model available.")

    df = build_dataset()
    train_df, test_df = get_train_test_data(df, holdout_session_key=holdout_session_key)

    if test_df.empty:
        return {"status": "no_test_data"}

    features = NUMERIC_FEATURES + CATEGORICAL_FEATURES

    # 1. Strict cross-session holdout (trained ONLY on non-holdout sessions)
    strict_holdout: Dict[str, Any] = {}
    if not train_df.empty:
        X_train, y_train = train_df[features], train_df[TARGET].values
        X_test, y_test = test_df[features], test_df[TARGET].values

        dummy = DummyRegressor(strategy="median").fit(X_train, y_train)
        dummy_metrics = evaluate_predictions(y_test, dummy.predict(X_test))

        holdout_gbm = Pipeline([
            ("preprocessor", create_preprocessor()),
            ("regressor", HistGradientBoostingRegressor(max_iter=100, random_state=42)),
        ]).fit(X_train, y_train)
        holdout_preds = holdout_gbm.predict(X_test)
        holdout_metrics = evaluate_predictions(y_test, holdout_preds)

        strict_df = test_df.copy()
        strict_df["error_seconds"] = holdout_preds - y_test
        strict_df["abs_error"] = strict_df["error_seconds"].abs()
        strict_breakdown = _breakdown_by_group(strict_df)

        mae_gain = round(dummy_metrics["mae"] - holdout_metrics["mae"], 3)
        pct_gain = round((mae_gain / dummy_metrics["mae"]) * 100, 2) if dummy_metrics["mae"] else 0.0
        strict_holdout = {
            "evaluation_scope": "strict_cross_session_holdout (train=9126 Silverstone, test=9157 Monza)",
            "train_laps": len(train_df),
            "test_laps": len(test_df),
            "dummy_baseline_mae": round(dummy_metrics["mae"], 3),
            "baseline_mae_improvement_sec": mae_gain,
            "baseline_mae_improvement_pct": pct_gain,
            **strict_breakdown,
        }

    # 2. Refitted production artifact evaluation on Monza slice (fitted on all clean data)
    prod_df = test_df.copy()
    prod_preds = predictor.model.predict(prod_df[features])
    prod_df["predicted_duration"] = prod_preds
    prod_df["error_seconds"] = prod_df["predicted_duration"] - prod_df[TARGET]
    prod_df["abs_error"] = prod_df["error_seconds"].abs()
    prod_breakdown = _breakdown_by_group(prod_df)

    report = {
        "holdout_session_key": holdout_session_key,
        "circuit": test_df["circuit"].iloc[0] if "circuit" in test_df.columns else "Unknown",
        "total_test_laps": len(test_df),
        # Retain top-level production artifact fit metrics (explicitly scoped)
        "production_artifact_scope": "in_sample_monza_slice_of_full_dataset_refit",
        **prod_breakdown,
        "strict_cross_session_holdout": strict_holdout,
    }

    report_path = settings.ARTIFACTS_DIR / "heldout_evaluation_detailed.json"
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    return report


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    rep = generate_evaluation_report(holdout_session_key=9157)
    print("\n--- Detailed Held-out Evaluation Report ---")
    print(json.dumps(rep, indent=2))
