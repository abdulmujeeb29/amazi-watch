"""Hourly window features and labels for the simulated Kigali data (Part 2, Step 4).

Everything here is SIMULATED data. A window = one hour [t, t+1h) of 15-minute readings. The decision is made at the
END of the window, so a feature may only use readings up to t+1h (we only look back one hour more, never forward).

Features (only information available at prediction time):
  mean_/min_   hour mean and minimum of each sensor
  d1_          change of the hour mean from the previous hour
  dev_         hour mean minus the training-day median for the same hour of day (and same supply state)
  nb_          sensor deviation minus the mean deviation of its zone's sensors of the same kind (neighbour difference)
  zdev_        mean deviation per zone and kind
  inflow, inflow_dev   total trunk inflow and its deviation
  hour, sup_<zone>, n_on   hour of day and the rationing schedule (a published schedule, known in advance) [assumed available]
Labels (ground truth): see label_windows().
"""
import numpy as np
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SIM = ROOT / "data" / "simulated"
ZONES = ["Gisozi", "Kagugu/Fawe", "Gacuriro", "Nyarutarama"]
_s = pd.read_csv(ROOT / "sim" / "kigali_sensors.csv")
SENSORS = list(_s.sensor_id)
KIND = dict(zip(_s.sensor_id, _s.kind))
SZONE = {r.sensor_id: (r.zone if r.zone in ZONES else "trunk") for r in _s.itertuples()}
TRUNK = [s for s in SENSORS if SZONE[s] == "trunk"]
INFLOW = ["F_LineA_out", "F_LineB_out", "F_Kibagabaga"]
MIN_OVERLAP_MIN = 30  # label rule: see label_windows


def load_wide(run):
    o = pd.read_csv(SIM / run / "observations.csv.gz", usecols=["timestamp", "sensor_id", "value", "quality_flag"])
    o.loc[o.quality_flag == "missing", "value"] = np.nan
    w = o.pivot(index="timestamp", columns="sensor_id", values="value")
    w.index = pd.to_datetime(w.index)
    return w.sort_index()[SENSORS]


def hourly(wide):
    """15-min readings -> hourly mean and min (windows start on the hour). Gaps are filled from the PAST only."""
    mean = wide.resample("1h").mean().ffill(limit=3)
    mn = wide.resample("1h").min().ffill(limit=3)
    return mean, mn


def supply_flags(run, index):
    d = pd.read_csv(SIM / "days.csv", parse_dates=["date"])
    d = d[d.scenario_id == run].set_index("date")
    f = pd.DataFrame({z: d[f"supply_on_{z}"].reindex(index.normalize()).values for z in ZONES}, index=index)
    return f.fillna(1).astype(int)


def _key_flag(flags, s):
    z = SZONE[s]
    return flags[z] if z in ZONES else flags.sum(axis=1)


def fit_baseline(mean, flags, train_mask):
    """Median hour-of-day profile per sensor and supply state, from TRAINING windows only."""
    base = {}
    hr = mean.index.hour
    for s in SENSORS:
        d = pd.DataFrame({"v": mean[s].values, "h": hr, "f": _key_flag(flags, s).values})[train_mask]
        base[s] = (d.groupby(["h", "f"]).v.median(), d.groupby("h").v.median())
    return base


def make_features(mean, mn, flags, base):
    cols = {}
    hr = mean.index.hour
    dev = {}
    for s in SENSORS:
        keys = pd.MultiIndex.from_arrays([hr, _key_flag(flags, s).values])
        med = pd.Series(base[s][0].reindex(keys).values, index=mean.index)
        med = med.fillna(pd.Series(base[s][1].reindex(hr).values, index=mean.index))
        dev[s] = mean[s] - med
        cols[f"mean_{s}"] = mean[s]
        cols[f"min_{s}"] = mn[s]
        cols[f"d1_{s}"] = mean[s].diff()
        cols[f"dev_{s}"] = dev[s]
    dev = pd.DataFrame(dev)
    for z in ZONES:
        for kind in ("flow", "pressure"):
            ss = [s for s in SENSORS if SZONE[s] == z and KIND[s] == kind]
            zm = dev[ss].mean(axis=1)
            cols[f"zdev_{kind}_{z}"] = zm
            for s in ss:
                cols[f"nb_{s}"] = dev[s] - zm
    inflow = mean[INFLOW].sum(axis=1)
    cols["inflow"] = inflow
    cols["inflow_dev"] = inflow - _inflow_median(base, flags, hr)  # training-day baseline only
    X = pd.DataFrame(cols)
    X["hour"] = hr
    for z in ZONES:
        X[f"sup_{z}"] = flags[z].values
    X["n_on"] = flags.sum(axis=1).values
    return X


def label_windows(index, events):
    """Label rule (one rule, ground truth): a window is 'burst in zone Z' if a burst in Z is active for at least
    MIN_OVERLAP_MIN (30) of its 60 minutes. A burst that only overlaps the window for less (just starting or just
    ending) leaves the window as 'none'. If two bursts qualify, the one with the longer overlap wins.
    Also returns, per event, the windows it touches at all (used for hours-to-detect)."""
    lab = pd.Series("none", index=index)
    best = pd.Series(0.0, index=index)
    evid = pd.Series("", index=index)
    evw = []
    for e in events.itertuples():
        s, t = pd.Timestamp(e.start_time), pd.Timestamp(e.end_time)
        for w in pd.date_range(s.floor("1h"), t.floor("1h"), freq="1h"):
            if w not in lab.index:
                continue
            ov = (min(t, w + pd.Timedelta("1h")) - max(s, w)).total_seconds() / 60
            if ov <= 0:
                continue
            evw.append((e.event_id, w, ov))
            if ov >= MIN_OVERLAP_MIN and ov > best[w]:
                lab[w], best[w], evid[w] = e.zone, ov, e.event_id
    return lab, evid, pd.DataFrame(evw, columns=["event_id", "window", "overlap_min"])


def build_all(save=True):
    """Build features for the 4 runs. Baseline: ONE profile fitted on dataset A training days of both supply modes."""
    runs = ["A_steady", "A_rationing", "B_steady", "B_rationing"]
    days = pd.read_csv(SIM / "days.csv", parse_dates=["date"])
    hourlies, flg = {}, {}
    for r in runs:
        hourlies[r] = hourly(load_wide(r))
        flg[r] = supply_flags(r, hourlies[r][0].index)
    # --- baseline from A train days only (never val/test, never B)
    parts_m, parts_f = [], []
    for r in ["A_steady", "A_rationing"]:
        sp = days[days.scenario_id == r].set_index("date").split
        tr = sp.reindex(hourlies[r][0].index.normalize()).values == "train"
        parts_m.append(hourlies[r][0][tr]); parts_f.append(flg[r][tr])
    base = fit_baseline(pd.concat(parts_m), pd.concat(parts_f), np.ones(sum(len(p) for p in parts_m), bool))
    out, evws, evs = {}, {}, {}
    for r in runs:
        mean, mn = hourlies[r]
        X = make_features(mean, mn, flg[r], base)
        sp = days[days.scenario_id == r].set_index("date").split
        events = pd.read_csv(SIM / r / "events.csv")
        lab, evid, evw = label_windows(X.index, events)
        X.insert(0, "label", lab.values)
        X.insert(0, "event_id", evid.values)
        X.insert(0, "split", sp.reindex(X.index.normalize()).values)
        X.insert(0, "date", X.index.normalize())
        X = X.fillna(0.0)
        X.index.name = "window_start"
        out[r], evws[r], evs[r] = X, evw, events
    return out, evws, evs, base


def _inflow_median(base, flags, hr):
    """Median inflow by (hour, n_on) from the training windows stored in base (see build_all)."""
    s = sum(base[x][0] for x in INFLOW)  # sum of per-(hour, flag) medians; trunk flag = n_on
    # base[x][0] is indexed by (hour, n_on) for trunk sensors, so the sum is the typical inflow
    keys = pd.MultiIndex.from_arrays([hr, flags.sum(axis=1).values])
    fb = sum(base[x][1] for x in INFLOW)
    v = pd.Series(s.reindex(keys).values, index=flags.index)
    return v.fillna(pd.Series(fb.reindex(hr).values, index=flags.index))
