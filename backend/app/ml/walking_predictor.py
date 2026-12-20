"""Runtime walking-time predictor backed by trained scikit-learn Random Forest model."""

import json
import logging
from typing import Dict, Tuple
import warnings

import joblib
import pandas as pd

from .train_walking_model import METRICS_PATH, MODEL_PATH, train_and_evaluate

logger = logging.getLogger(__name__)


class WalkingTimePredictor:
    def __init__(self) -> None:
        self.model = None
        self.metrics: Dict = {}

        if MODEL_PATH.exists() and METRICS_PATH.exists():
            try:
                with warnings.catch_warnings(record=True) as caught:
                    warnings.simplefilter("always")
                    loaded = joblib.load(MODEL_PATH)
                skew = [w for w in caught if "InconsistentVersionWarning" in type(w.message).__name__]
                if not skew:
                    self.model = loaded
                    self.metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
                else:
                    logger.warning("ML model version skew detected; regenerating pipeline cleanly in memory.")
            except Exception as exc:
                logger.warning("Failed to load walking ML artifact (%s); regenerating cleanly in memory.", type(exc).__name__)

        if self.model is None:
            self.model, self.metrics = train_and_evaluate(save=False)

        self._cache: Dict[Tuple[int, str, int, str, str], float] = {}

    def predict_edge_seconds(
        self,
        distance_m: float,
        pathway_type: str,
        congestion: float = 0.0,
        weather: str = "clear",
        time_slot: str = "offpeak",
    ) -> float:
        d_key = int(round(distance_m))
        c_key = int(round(max(0.0, min(100.0, congestion))))
        pt = pathway_type if pathway_type in ("ave", "r", "f") else "r"
        wt = weather if weather in ("clear", "rain", "hot") else "clear"
        ts = time_slot if time_slot in ("offpeak", "morning", "lunch") else "offpeak"

        cache_key = (d_key, pt, c_key, wt, ts)
        if cache_key in self._cache:
            return self._cache[cache_key]

        row = pd.DataFrame(
            [
                {
                    "distance_m": float(distance_m),
                    "congestion": float(c_key),
                    "pathway_type": pt,
                    "weather": wt,
                    "time_slot": ts,
                }
            ]
        )
        pred = float(self.model.predict(row)[0])
        pred = max(2.0, round(pred, 2))
        self._cache[cache_key] = pred
        return pred

    def get_benchmark_summary(self) -> Dict:
        return self.metrics
