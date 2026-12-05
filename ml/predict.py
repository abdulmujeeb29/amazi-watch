"""Demo helper: load the saved Random Forest and predict from a window of readings.

    from ml.predict import load_model, predict_window
    model = load_model()
    out = predict_window(model, readings, supply={"Gisozi": 1, "Kagugu/Fawe": 1, "Gacuriro": 0, "Nyarutarama": 1})
    # {'zone': 'Gacuriro' or 'none', 'confidence': 0.87, 'burst_probability': 0.91, 'probabilities': {...}}

`readings`: DataFrame with columns timestamp, sensor_id, value (long format, like observations.csv.gz), covering the
PREVIOUS hour and the CURRENT hour (8 readings per sensor; the prediction is for the last full hour).
`supply`: zone -> 1/0 for the day of the last hour (the published rationing schedule). Default: all on.
Trained on simulated Kigali-based data. It shows feasibility, not validated on WASAC's live network.
"""
import joblib
import numpy as np
import pandas as pd
from pathlib import Path
from features.build_features import SENSORS, ZONES, hourly, make_features

MODEL_PATH = Path(__file__).resolve().parent.parent / "models" / "rf_burst_zone.joblib"


def load_model(path=MODEL_PATH):
    return joblib.load(path)


def predict_window(bundle, readings, supply=None):
    r = readings.copy()
    r["timestamp"] = pd.to_datetime(r["timestamp"])
    wide = r.pivot_table(index="timestamp", columns="sensor_id", values="value").reindex(columns=SENSORS)
    wide = wide.sort_index()
    mean, mn = hourly(wide)
    if len(mean) < 2:
        raise ValueError("need the previous hour and the current hour")
    mean, mn = mean.iloc[-2:], mn.iloc[-2:]
    supply = supply or {z: 1 for z in ZONES}
    flags = pd.DataFrame({z: [int(supply[z])] * len(mean) for z in ZONES}, index=mean.index)
    X = make_features(mean, mn, flags, bundle["baseline"]).iloc[[-1]]
    X = X.reindex(columns=bundle["feature_cols"]).fillna(0.0)
    p = bundle["model"].predict_proba(X)[0]
    probs = dict(zip(bundle["model"].classes_, p.round(4)))
    best = max(probs, key=probs.get)
    return {"zone": best, "confidence": float(probs[best]), "burst_probability": float(1 - probs.get("none", 0)),
            "probabilities": {k: float(v) for k, v in probs.items()}, "window_start": str(mean.index[-1])}
