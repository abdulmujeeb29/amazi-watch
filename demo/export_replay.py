"""Export a short replay of SIMULATED test days for the animated web demo (demo/web/index.html).

    .venv/bin/python demo/export_replay.py                       # default window
    .venv/bin/python demo/export_replay.py --start 2027-06-25 --hours 96 --scan   # list alerts, write nothing

Writes demo/web/replay.js (window.REPLAY = {...}) so the page also works when opened straight from disk.
Everything is simulated (Kigali-based network, dataset A_rationing, test days). No WASAC records are used.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np
import pandas as pd

from features.build_features import SENSORS, SZONE, ZONES, KIND, SIM
from ml.predict import load_model, predict_window

RUN = "A_rationing"
MIN_PROB = 0.5  # same rule as the Streamlit demo: top class is a zone with probability >= 0.5
OUT = ROOT / "demo" / "web" / "replay.js"


def read_inp_sections(path):
    sec, out = None, {}
    for line in Path(path).read_text().splitlines():
        line = line.split(";")[0].strip()
        if not line:
            continue
        if line.startswith("["):
            sec = line.strip("[]").upper()
            out.setdefault(sec, [])
            continue
        out.setdefault(sec, []).append(line.split())
    return out


def geometry():
    inp = read_inp_sections(ROOT / "sim" / "kigali_network.inp")
    xy = {r[0]: (float(r[1]), float(r[2])) for r in inp.get("COORDINATES", [])}
    zones = pd.read_csv(ROOT / "sim" / "kigali_zones.csv").set_index("node")["zone"].to_dict()
    links = {}
    for sec in ("PIPES", "VALVES", "PUMPS"):
        for r in inp.get(sec, []):
            links[r[0]] = (r[1], r[2])
    nodes = [{"id": n, "x": x, "y": y, "zone": zones.get(n, "trunk"),
              "kind": ("reservoir" if n.startswith("R_") else "tank" if n.startswith("T_") else "junction")}
             for n, (x, y) in xy.items()]
    pipes = [{"a": a, "b": b, "zone": zones.get(b, zones.get(a, "trunk"))}
             for a, b in links.values() if a in xy and b in xy]
    sens = pd.read_csv(ROOT / "sim" / "kigali_sensors.csv")
    sensors = []
    for r in sens.itertuples():
        if r.element_type == "node" and r.element in xy:
            x, y = xy[r.element]
        elif r.element in links and all(e in xy for e in links[r.element]):
            (x1, y1), (x2, y2) = (xy[e] for e in links[r.element])
            x, y = (x1 + x2) / 2, (y1 + y2) / 2
        else:
            continue
        sensors.append({"id": r.sensor_id, "kind": r.kind, "zone": SZONE[r.sensor_id], "x": x, "y": y})
    return nodes, pipes, sensors, xy


def replay(start, hours, scan=False):
    bundle = load_model()
    base = bundle["baseline"]
    end = start + pd.Timedelta(hours=hours)
    lo = start - pd.Timedelta(hours=12)  # history for the first charts
    o = pd.read_csv(SIM / RUN / "observations.csv.gz", usecols=["timestamp", "sensor_id", "value", "quality_flag"])
    o["timestamp"] = pd.to_datetime(o["timestamp"])
    o = o[(o.timestamp >= lo) & (o.timestamp < end)].copy()
    o.loc[o.quality_flag == "missing", "value"] = np.nan
    o = o.dropna(subset=["value"])

    days = pd.read_csv(SIM / "days.csv", parse_dates=["date"])
    days = days[days.scenario_id == RUN].set_index("date")
    ev = pd.read_csv(SIM / RUN / "events.csv", parse_dates=["start_time", "end_time"])
    ev = ev[(ev.end_time > lo) & (ev.start_time < end)].reset_index(drop=True)

    def supply_at(t):
        d = t.normalize()
        return {z: int(days.loc[d, f"supply_on_{z}"]) if d in days.index else 1 for z in ZONES}

    rows = []
    for i in range(hours):
        t0 = start + pd.Timedelta(hours=i)  # window [t0, t0+1h), decided at its end
        w = o[(o.timestamp >= t0 - pd.Timedelta(hours=1)) & (o.timestamp < t0 + pd.Timedelta(hours=1))]
        sup = supply_at(t0)
        p = predict_window(bundle, w[["timestamp", "sensor_id", "value"]], sup)
        act = ev[(ev.start_time < t0 + pd.Timedelta(hours=1)) & (ev.end_time > t0)]
        rows.append({"t": (t0 + pd.Timedelta(hours=1)).strftime("%Y-%m-%d %H:%M"), "supply": sup,
                     "zone": p["zone"], "conf": round(p["confidence"], 3),
                     "probs": {k: round(v, 3) for k, v in p["probabilities"].items()},
                     "alert": bool(p["zone"] != "none" and p["confidence"] >= MIN_PROB),
                     "truth": sorted(set(act.zone)), "truth_ids": list(act.event_id)})
    for i, r in enumerate(rows):  # an alert = run of alarm hours for one zone; its first hour asks the technician
        prev = rows[i - 1] if i else None
        r["new"] = r["alert"] and not (prev and prev["alert"] and prev["zone"] == r["zone"])

    if scan:
        for i, r in enumerate(rows):
            if r["new"] or (i and r["supply"] != rows[i - 1]["supply"]):
                tag = ("ALERT " + r["zone"] + f" {r['conf']:.0%} " + ("REAL" if r["zone"] in r["truth"] else "FALSE")
                       if r["new"] else "switch " + str(r["supply"]))
                print(f"h{i:3d} {r['t']}  {tag}")
        for e in ev.itertuples():
            print(f"burst {e.event_id} {e.zone:12s} {e.start_time} -> {e.end_time} {e.size_class} "
                  f"supplied {e.hours_zone_supplied}h")
        return None

    # hourly mean per sensor and its normal (training-day median for that hour and supply state)
    hm = o.set_index("timestamp").groupby("sensor_id")["value"].resample("1h").mean().unstack(0)
    idx = pd.date_range(lo, end - pd.Timedelta(hours=1), freq="1h")
    hm = hm.reindex(idx)
    series = {}
    for s in SENSORS:
        prof, prof_h = base[s]
        z = SZONE[s]
        normal = []
        for t in idx:
            f = supply_at(t).get(z, 1) if z in ZONES else 0
            normal.append(prof.get((t.hour, f), prof_h.get(t.hour, np.nan)))
        series[s] = {"r": [None if pd.isna(v) else round(float(v), 2) for v in hm[s].values] if s in hm else [],
                     "n": [None if pd.isna(v) else round(float(v), 2) for v in normal]}

    nodes, pipes, sensors, xy = geometry()
    events = []
    for e in ev.itertuples():
        x, y = xy.get(e.location_id, (None, None))
        events.append({"id": e.event_id, "zone": e.zone, "node": e.location_id, "x": x, "y": y,
                       "size": e.size_class, "start": e.start_time.strftime("%Y-%m-%d %H:%M"),
                       "end": e.end_time.strftime("%Y-%m-%d %H:%M"),
                       "h0": (e.start_time - start) / pd.Timedelta(hours=1),
                       "h1": (e.end_time - start) / pd.Timedelta(hours=1)})

    m = pd.read_csv(ROOT / "eval" / "outputs" / "table_main.csv")
    keep = m[m.model.isin(["Random Forest", "Fixed threshold", "Decision tree", "Logistic regression"])
             & m.condition.isin(["A_steady", "A_rationing", "A_rationing_visible"])]
    metrics = [{k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()}
               for r in keep[["model", "condition", "precision", "recall", "f1", "false_alarms_per_day",
                              "zone_accuracy", "median_hours_to_detect"]].to_dict("records")]

    return {"run": RUN, "start": start.strftime("%Y-%m-%d %H:%M"), "hours": hours, "history_hours": 12,
            "zones": ZONES, "hours_data": rows, "series_start": idx[0].strftime("%Y-%m-%d %H:%M"),
            "series": series, "sensor_kind": KIND, "nodes": nodes, "pipes": pipes, "sensors": sensors,
            "events": events, "metrics": metrics, "min_prob": MIN_PROB,
            "note": "Simulated Kigali-based network (JICA North-Central Kigali survey + WASAC rationing schedules). "
                    "Feasibility under Kigali-like conditions, not validation on WASAC's live network."}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2027-06-25")
    ap.add_argument("--hours", type=int, default=72)
    ap.add_argument("--scan", action="store_true")
    a = ap.parse_args()
    data = replay(pd.Timestamp(a.start), a.hours, a.scan)
    if data:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text("window.REPLAY = " + json.dumps(data, separators=(",", ":")) + ";\n")
        print(f"wrote {OUT.relative_to(ROOT)} ({OUT.stat().st_size / 1024:.0f} KB): {a.hours} h from {a.start}, "
              f"{sum(r['new'] for r in data['hours_data'])} alerts, {len(data['events'])} bursts")
