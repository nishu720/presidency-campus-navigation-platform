"""Train and evaluate Random Forest vs Linear Regression campus walking-time models."""

import json
import math
from pathlib import Path
from typing import Dict, Tuple

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

MODEL_DIR = Path(__file__).resolve().parent
MODEL_PATH = MODEL_DIR / "walking_rf_model.joblib"
METRICS_PATH = MODEL_DIR / "metrics.json"


def _physics_ground_truth_seconds(
    distance_m: float,
    congestion: float,
    pathway_type: str,
    weather: str,
    time_slot: str,
) -> float:
    base_speed = 1.35
    if pathway_type == "ave":
        base_speed *= 1.04
    elif pathway_type == "f":
        base_speed *= 0.90

    cong = max(0.0, min(1.0, congestion / 100.0))
    bottleneck = 1.35 if pathway_type == "f" else (1.0 if pathway_type == "r" else 0.78)
    crowd_penalty = (
        cong * 0.42 * bottleneck
        if cong < 0.6
        else (0.252 + (cong - 0.6) * 1.15) * bottleneck
    )

    weather_penalty = 0.0
    if weather == "rain":
        weather_penalty = 0.28 if pathway_type == "f" else 0.14
    elif weather == "hot":
        weather_penalty = 0.04 if pathway_type == "ave" else 0.10

    slot_penalty = 0.0
    if time_slot == "morning":
        slot_penalty = 0.08
    elif time_slot == "lunch":
        slot_penalty = 0.15

    effective_speed = max(0.45, base_speed / (1.0 + crowd_penalty + weather_penalty + slot_penalty))
    return distance_m / effective_speed


def generate_campus_walking_dataset(n_samples: int = 2400, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    distances = rng.uniform(12.0, 175.0, size=n_samples)
    congestions = rng.uniform(0.0, 100.0, size=n_samples)
    pathway_types = rng.choice(["ave", "r", "f"], size=n_samples, p=[0.20, 0.45, 0.35])
    weathers = rng.choice(["clear", "rain", "hot"], size=n_samples, p=[0.55, 0.25, 0.20])
    time_slots = rng.choice(["offpeak", "morning", "lunch"], size=n_samples, p=[0.45, 0.30, 0.25])

    durations = []
    for d, c, pt, w, ts in zip(distances, congestions, pathway_types, weathers, time_slots):
        clean_sec = _physics_ground_truth_seconds(float(d), float(c), str(pt), str(w), str(ts))
        noise = rng.normal(0.0, max(0.8, 0.035 * clean_sec))
        durations.append(max(2.0, clean_sec + noise))

    return pd.DataFrame(
        {
            "distance_m": np.round(distances, 2),
            "congestion": np.round(congestions, 1),
            "pathway_type": pathway_types,
            "weather": weathers,
            "time_slot": time_slots,
            "duration_sec": np.round(durations, 2),
        }
    )


def train_and_evaluate(save: bool = True) -> Tuple[Pipeline, Dict]:
    df = generate_campus_walking_dataset(n_samples=2400, seed=42)
    feature_cols = ["distance_m", "congestion", "pathway_type", "weather", "time_slot"]
    X = df[feature_cols]
    y = df["duration_sec"]

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.20, random_state=42)

    pre = ColumnTransformer(
        transformers=[
            ("num", "passthrough", ["distance_m", "congestion"]),
            ("cat", OneHotEncoder(handle_unknown="ignore"), ["pathway_type", "weather", "time_slot"]),
        ]
    )

    rf_pipeline = Pipeline(
        steps=[
            ("prep", pre),
            ("reg", RandomForestRegressor(n_estimators=90, max_depth=14, min_samples_leaf=2, random_state=42, n_jobs=-1)),
        ]
    )
    rf_pipeline.fit(X_train, y_train)
    rf_pred = rf_pipeline.predict(X_test)

    lr_pipeline = Pipeline(
        steps=[
            ("prep", pre),
            ("reg", LinearRegression()),
        ]
    )
    lr_pipeline.fit(X_train, y_train)
    lr_pred = lr_pipeline.predict(X_test)

    metrics = {
        "model": "Random Forest Regressor (90 trees)",
        "baseline": "Multiple Linear Regression",
        "dataset_samples": int(len(df)),
        "train_samples": int(len(X_train)),
        "test_samples": int(len(X_test)),
        "rf_mae_sec": round(float(mean_absolute_error(y_test, rf_pred)), 2),
        "rf_rmse_sec": round(float(math.sqrt(mean_squared_error(y_test, rf_pred))), 2),
        "rf_r2": round(float(r2_score(y_test, rf_pred)), 4),
        "lr_mae_sec": round(float(mean_absolute_error(y_test, lr_pred)), 2),
        "lr_rmse_sec": round(float(math.sqrt(mean_squared_error(y_test, lr_pred))), 2),
        "lr_r2": round(float(r2_score(y_test, lr_pred)), 4),
        "features": feature_cols,
        "trained_and_evaluated": True,
    }

    if save:
        MODEL_DIR.mkdir(parents=True, exist_ok=True)
        joblib.dump(rf_pipeline, MODEL_PATH)
        METRICS_PATH.write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    return rf_pipeline, metrics


if __name__ == "__main__":
    _, m = train_and_evaluate(save=True)
    print("Trained and evaluated walking-time model:")
    print(json.dumps(m, indent=2))
