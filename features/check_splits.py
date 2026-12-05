"""Leakage checks on the saved feature tables (data/features/). Exits non-zero on any problem."""
import sys
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FEAT, SIM = ROOT / "data" / "features", ROOT / "data" / "simulated"
bad = []
META = {"event_id", "label", "split", "date", "window_start", "visible"}


def fail(msg):
    bad.append(msg)
    print("FAIL:", msg)


held = set(pd.read_csv(SIM / "heldout_nodes.csv").iloc[:, 0])
n_ok = 0
for run in ["A_steady", "A_rationing", "B_steady", "B_rationing"]:
    f = FEAT / f"windows_{run}.csv.gz"
    if not f.exists():
        fail(f"missing {f}")
        continue
    X = pd.read_csv(f, parse_dates=["window_start", "date"])
    ev = pd.read_csv(SIM / run / "events.csv", parse_dates=["start_time", "end_time"])
    day_split = X.groupby("date").split.agg(lambda s: set(s))
    if (day_split.map(len) != 1).any():
        fail(f"{run}: a day belongs to more than one split")
    rng = X.groupby("split").date.agg(["min", "max"])
    order = [s for s in ["train", "val", "test"] if s in rng.index]
    for a, b in zip(order, order[1:]):
        if not rng.loc[a, "max"] < rng.loc[b, "min"]:
            fail(f"{run}: {a} and {b} days overlap or are out of time order")
    if run.startswith("B") and set(X.split) != {"test"}:
        fail(f"{run}: dataset B must be test only")
    sp = X.drop_duplicates("date").set_index("date").split
    for e in ev.itertuples():
        s1, s2 = sp.get(e.start_time.normalize()), sp.get((e.end_time - pd.Timedelta("1s")).normalize())
        if not (s1 == s2 == e.split):
            fail(f"{run}: event {e.event_id} spans splits ({s1}, {s2}, listed {e.split})")
        if e.split in ("train", "val") and e.location_id in held:
            fail(f"{run}: event {e.event_id} is on a held-out node but in {e.split}")
    lab = X[X.event_id.notna() & (X.event_id != "")]
    esplit = ev.set_index("event_id").split
    if (lab.split.values != esplit.reindex(lab.event_id).values).any():
        fail(f"{run}: a window carries an event from another split")
    if X.window_start.duplicated().any():
        fail(f"{run}: duplicate windows")
    leak_cols = [c for c in X.columns if c not in META and any(k in c.lower() for k in ("label", "leak", "burst", "event"))]
    if leak_cols:
        fail(f"{run}: suspicious feature columns {leak_cols[:3]}")
    n_ok += 1
# the same events in steady and rationing runs must sit in the same split
a = pd.read_csv(SIM / "A_steady" / "events.csv").set_index("event_id").split
b = pd.read_csv(SIM / "A_rationing" / "events.csv").set_index("event_id").split
if (a.reindex(b.index) != b).any():
    fail("same event ids have different splits in steady and rationing runs")
if bad:
    print(f"{len(bad)} problem(s)")
    sys.exit(1)
print(f"check_splits: OK ({n_ok} runs, no leakage found)")
