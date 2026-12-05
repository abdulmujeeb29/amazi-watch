"""Check the simulated data against the Section 3 "Done when" line. Exits non-zero if a check fails.
Run: .venv/bin/python sim/check_kigali_sim.py --out data/simulated"""
import argparse
import json
import sys
from pathlib import Path

import pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument("--out", default="data/simulated")
out = Path(ap.parse_args().out)
cfg = json.load(open(Path(__file__).with_name("kigali_sim_config.json")))
bad = []


def check(ok, msg):
    print(("ok   " if ok else "FAIL ") + msg)
    if not ok:
        bad.append(msg)


held = set(pd.read_csv(out / "heldout_nodes.csv").node)
summ = pd.read_csv(out / "summary.csv")
need = ["event_id", "start_time", "end_time", "location_id", "zone", "leak_size", "size_unit", "split"]
weeks = {}
for run in ["A_rationing", "A_steady", "B_rationing", "B_steady"]:
    ev = pd.read_csv(out / run / "events.csv", parse_dates=["start_time", "end_time"])
    cfg_run = json.load(open(out / run / "run_config.json"))["this_run"]
    obs = pd.read_csv(out / run / "observations.csv.gz", usecols=["timestamp", "value", "quality_flag", "sensor_id"])
    check(ev[need].notna().all().all(), f"{run}: every event has start, end, zone, node, size")
    check((ev.end_time > ev.start_time).all() and ev.event_id.is_unique, f"{run}: end after start, unique ids")
    check(cfg_run["master_seed"] == cfg["master_seed"], f"{run}: run_config.json stores the seed")
    ts = pd.to_datetime(obs.timestamp)
    check(((ts.dt.minute % 15 == 0) & (ts.dt.second == 0)).all(), f"{run}: readings on a 15-minute grid")
    check(obs.quality_flag.isin(["ok", "missing"]).all() and (obs.quality_flag == "missing").mean() < 0.02,
          f"{run}: quality flags present, dropouts < 2%")
    n_days = (ts.max() - ts.min()).days + 1
    check(len(obs) == n_days * 96 * obs.sensor_id.nunique(), f"{run}: no missing timestamps ({n_days} days)")
    tv = ev[ev.split.isin(["train", "val"])]
    check(not tv.location_id.isin(held).any(), f"{run}: held-out nodes never burst in train/val")
    test = ev[ev.split == "test"]
    check(test.unseen_location.sum() > 0 and test[test.unseen_location].location_id.isin(held).all(),
          f"{run}: test has unseen-location bursts ({int(test.unseen_location.sum())})")
    check(ev.ends_same_day.any() and ev.overlaps_switch.any() and (ev.size_class == "large").any()
          and (ev.size_class == "small").any(), f"{run}: bursts end before midnight, overlap switch-overs, small + large")
    check(set(ev.zone) == set(pd.read_csv(out / run / "supply_state.csv").area_or_zone), f"{run}: bursts in every zone")
    for split in ev.split.unique():  # no event crosses a split boundary
        days = pd.read_csv(out / "days.csv")
        d = days[(days.scenario_id == run) & (days.split == split)]
        lo, hi = pd.Timestamp(d.date.min()), pd.Timestamp(d.date.max()) + pd.Timedelta(days=1)
        e = ev[ev.split == split]
        check((e.start_time >= lo).all() and (e.end_time <= hi).all(), f"{run}/{split}: events stay inside the split")
    weeks[run] = cfg_run["wasac_schedule_days"][0]

a = summ[(summ.scenario_id == "A_rationing") & (summ.split == "test")].iloc[0]
check(a.burst_days_onset >= 100, f"A test split has {a.burst_days_onset} burst days (onset), {a.burst_days_active} (active) >= 100")
check(weeks["A_rationing"] != weeks["B_rationing"], "B uses a different WASAC week than A")
print(summ.to_string(index=False))
sys.exit(1 if bad else 0)
