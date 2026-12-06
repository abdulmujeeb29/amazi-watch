"""BattLeDIM (L-Town) preprocessing: raw SCADA + leak files -> clean, labelled, split tables.

BattLeDIM is a public SIMULATED benchmark (KIOS, University of Cyprus) on the L-Town network, with continuous
supply (no rationing). We use it as an external benchmark next to our Kigali simulation. It is not Kigali data
and not real WASAC data.

Inputs (git-ignored, see data/battledim/README.md):
  data/battledim/raw/{2018,2019}_SCADA_{Pressures,Flows,Levels,Demands}.csv, {2018,2019}_Leakages.csv
  data/battledim/raw/kios/dataset_configuration.yalm    official leak ground truth (2018 + 2019)
  data/battledim/raw/kios/L-TOWN_v2_Model.inp           network, used only for the A/B/C areas
  (python data_prep/battledim.py --download-kios fetches the two KIOS files from a pinned commit.)

Outputs in data/battledim/:
  committed : events.csv, sensors.csv, days.csv, manifest.json
  git-ignored (big, rerun this script): observations.csv.gz, hourly.csv.gz, leak_flows.csv.gz

What it does, in order:
  1. Checks the raw files against the checksums in manifest.json (stops if they changed, unless --accept-new-raw).
  2. Reads the KIOS config (33 leaks) and the network (areas A, B, C from topology).
  3. Reads and validates the SCADA files (time grid, duplicates, gaps, NaN, negatives, stuck values).
  4. Reads the leak-flow files and checks every column against the KIOS ground truth. The 2019 file in our copy
     carries the 2018 header and only 14 of the 23 columns; it is remapped and the remap is verified.
  5. Writes events, sensors, 5-min long observations (DATA.md schema), hourly windows with labels, and splits.
  6. Leakage check: no event crosses splits, except the 4 leaks that are never repaired in the benchmark.
No randomness: every rerun gives the same bytes.
"""
import argparse
import gzip
import hashlib
import io
import json
import re
import sys
import urllib.request
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "battledim"
RAW = OUT / "raw"

SOURCE = "battledim_kios"
NETWORK = "L-TOWN_v2"
SCEN = {"2018": "2018_historical", "2019": "2019_evaluation"}
STEP = pd.Timedelta("5min")
DATA_END = pd.Timestamp("2019-12-31 23:55")

KIOS_COMMIT = "ea81f544debb21587e09c32801ce605f8305720a"  # KIOS-Research/BattLeDIM master, 2022-07-14
KIOS_FILES = {
    "dataset_configuration.yalm":
        f"https://raw.githubusercontent.com/KIOS-Research/BattLeDIM/{KIOS_COMMIT}/Dataset%20Generator/dataset_configuration.yalm",
    "L-TOWN_v2_Model.inp":
        f"https://media.githubusercontent.com/media/KIOS-Research/BattLeDIM/{KIOS_COMMIT}/Dataset%20Generator/L-TOWN_v2_Model.inp",
}

# signal kind -> (unit, file stem). Units as documented by BattLeDIM (Vrachimis et al., 2020).
SIGNALS = {
    "pressure": ("m", "Pressures"),
    "flow": ("m3/h", "Flows"),
    "level": ("m", "Levels"),
    "demand": ("L/h", "Demands"),  # AMR readings at 82 consumer nodes
}
LEAK_UNIT = "m3/h"
INFLOW = ["p227", "p235"]  # the two mains from the reservoirs (through PRV-1 and PRV-2)

# Splits by whole days, in time order. 2019 is BattLeDIM's own evaluation year -> test.
# The train/val boundary is the first day that no 2018 leak (other than the never-repaired ones) crosses.
SPLITS = [("train", "2018-01-01", "2018-09-01"), ("val", "2018-09-02", "2018-12-31"), ("test", "2019-01-01", "2019-12-31")]
MIN_OVERLAP_MIN = 30  # same label rule as features/build_features.py
STUCK_SAMPLES = 36    # flag a sensor that repeats one value for >= 3 h


# ----------------------------------------------------------------------------- helpers
def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write_csv_gz(df, path):
    """Same bytes on every run (mtime=0), like sim/run_kigali_sim.py."""
    with open(path, "wb") as raw, gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0, compresslevel=6) as gz:
        df.to_csv(io.TextIOWrapper(gz, encoding="utf-8", newline=""), index=False, lineterminator="\n")


def pipe_num(p):
    return int(re.sub(r"\D", "", p))


def download_kios():
    (RAW / "kios").mkdir(parents=True, exist_ok=True)
    for name, url in KIOS_FILES.items():
        print(f"downloading {name} (KIOS commit {KIOS_COMMIT[:7]})")
        urllib.request.urlretrieve(url, RAW / "kios" / name)


# ----------------------------------------------------------------------------- 1. KIOS ground truth + network
def read_kios_config(path):
    """Leak list from dataset_configuration.yalm: '- linkID, startTime, endTime, leakDiameter (m), leakType, peakTime'.
    Parsed by hand (format is fixed) so the project needs no YAML package. Also returns the sensor lists."""
    leaks, sensors, sec = [], defaultdict(list), None
    for ln in Path(path).read_text(encoding="utf-8").splitlines():
        s = ln.strip()
        if re.match(r"^[a-z_]+:\s*$", s):
            sec = s[:-1]
            continue
        if not s.startswith("- ") or s.startswith("- #"):
            continue
        parts = [x.strip() for x in s[2:].split(",")]
        if sec == "leakages" and len(parts) == 6:
            leaks.append(dict(link_id=parts[0], start_time=pd.Timestamp(parts[1]), end_time=pd.Timestamp(parts[2]),
                              leak_diameter_m=float(parts[3]), leak_type=parts[4], peak_time=pd.Timestamp(parts[5])))
        elif sec in ("pressure_sensors", "flow_sensors", "level_sensors", "amrs") and len(parts) == 1:
            sensors[sec].append(parts[0])
    return pd.DataFrame(leaks), dict(sensors)


def read_areas(inp_path):
    """Areas from topology: remove the pump and the 3 PRVs; the connected parts are
    A (main, fed from R1/R2 through PRV-1/2), B (below PRV-3) and C (fed by tank T1)."""
    sec, rows = None, defaultdict(list)
    for ln in Path(inp_path).read_text(encoding="utf-8", errors="replace").splitlines():
        s = ln.split(";")[0].strip()
        if ln.strip().startswith("["):
            sec = ln.strip().strip("[]")
            continue
        if s:
            rows[sec].append(s.split())
    pipes = {r[0]: (r[1], r[2]) for r in rows["PIPES"] if not (len(r) > 7 and r[7].lower() == "closed")}
    adj = defaultdict(set)
    for a, b in pipes.values():
        adj[a].add(b)
        adj[b].add(a)
    comp, comps = {}, []
    for start in sorted(adj):
        if start in comp:
            continue
        stack, members = [start], set()
        while stack:
            n = stack.pop()
            if n in comp:
                continue
            comp[n] = len(comps)
            members.add(n)
            stack.extend(adj[n] - members)
        comps.append(members)
    valves = {r[0]: (r[1], r[2]) for r in rows["VALVES"]}
    name = {}
    for i, m in enumerate(comps):
        if "T1" in m:
            name[i] = "C"
        elif valves["PRV-3"][1] in m:
            name[i] = "B"
        elif valves["PRV-1"][1] in m and valves["PRV-2"][1] in m:
            name[i] = "A"
        else:
            name[i] = "source"  # the short reservoir stubs upstream of PRV-1/2
    node_area = {n: name[i] for n, i in comp.items()}
    pipe_area = {p: node_area[a] for p, (a, b) in pipes.items()}
    assert all(node_area[a] == node_area[b] for a, b in pipes.values())
    pumps = {r[0]: (r[1], r[2]) for r in rows["PUMPS"]}
    sizes = {name[i]: len(m) for i, m in enumerate(comps)}
    return node_area, pipe_area, pumps, sizes


# ----------------------------------------------------------------------------- 2. raw files
def read_raw(path):
    """BattLeDIM CSV: ';' separator, ',' decimals. 2018 timestamps are 'YYYY-MM-DD HH:MM:SS',
    the 2019 leak file uses 'DD.MM.YYYY HH:MM'. Both are parsed with an explicit format (never guessed)."""
    df = pd.read_csv(path, sep=";", decimal=",")
    ts = df.pop("Timestamp")
    t = pd.to_datetime(ts, format="%Y-%m-%d %H:%M:%S", errors="coerce")
    miss = t.isna()
    if miss.any():
        t[miss] = pd.to_datetime(ts[miss], format="%d.%m.%Y %H:%M", errors="coerce")
    if t.isna().any():
        raise ValueError(f"{path.name}: {int(t.isna().sum())} timestamps in an unknown format")
    df.index = pd.DatetimeIndex(t, name="timestamp")
    return df


def validate(df, year, label, stuck=True):
    """Time-grid and value checks. Returns a dict for the manifest; raises on anything that would corrupt the data."""
    expected = pd.date_range(f"{year}-01-01", f"{year}-12-31 23:55", freq=STEP)
    num = df.apply(pd.to_numeric, errors="coerce")
    longest = {}
    for c in num.columns:
        # longest run of one repeated value (zeros ignored: a pump off or a leak not started is legitimately flat)
        v = num[c].to_numpy()
        change = np.r_[True, v[1:] != v[:-1]]
        lens = np.bincount(np.cumsum(change))[1:]
        nonzero = v[change] != 0
        longest[c] = int(lens[nonzero].max()) if nonzero.any() else 0
    rep = {
        "rows": int(len(df)), "columns": int(df.shape[1]),
        "start": str(df.index.min()), "end": str(df.index.max()),
        "duplicate_timestamps": int(df.index.duplicated().sum()),
        "missing_timestamps": int(len(expected.difference(df.index))),
        "extra_timestamps": int(len(df.index.difference(expected))),
        "non_numeric_values": int((num.isna() & df.notna()).sum().sum()),
        "nan_values": int(num.isna().sum().sum()),
        "negative_values": int((num < 0).sum().sum()),
        "min": float(num.min().min()), "max": float(num.max().max()),
        "sensors_stuck_3h_or_more": {c: n for c, n in longest.items() if n >= STUCK_SAMPLES} if stuck else "not checked (leak flows are flat by design)",
    }
    bad = [k for k in ("duplicate_timestamps", "missing_timestamps", "extra_timestamps", "non_numeric_values",
                       "nan_values", "negative_values") if rep[k]]
    if bad:
        raise ValueError(f"{label}: failed checks {bad}: {rep}")
    return rep


# ----------------------------------------------------------------------------- 3. leak flows vs ground truth
def check_leak_column(series, ev, year, prev_end_value=None):
    """True if a leak-flow column is consistent with one KIOS leak in this year's file.
    abrupt: first flow exactly at start. incipient: grows from 0, so first flow between start and peak.
    end: last flow at end_time, or at the file's end if the leak is still running then.
    carried over from 2018: running at 00:00 and same size as at the end of 2018."""
    nz = series[series > 0]
    if nz.empty:
        return False
    y0, y1 = pd.Timestamp(f"{year}-01-01"), pd.Timestamp(f"{year}-12-31 23:55")
    first, last = nz.index.min(), nz.index.max()
    if ev.start_time < y0:  # carried over
        ok_start = first == y0 and (prev_end_value is None or abs(series.iloc[0] - prev_end_value) <= 0.05)
    elif ev.leak_type == "abrupt":
        ok_start = first == ev.start_time
    else:
        ok_start = ev.start_time <= first <= max(ev.peak_time, ev.start_time)
    ok_end = last == min(ev.end_time, y1)
    return bool(ok_start and ok_end)


def map_leak_columns(raw, events, year, prev_end=None):
    """Return {raw_column: pipe}. First try the header as is; if that fails, try the known defect of our copy
    (header copied from 2018, only the first N official columns kept in numeric pipe order). Every mapping is
    verified against the KIOS ground truth; anything unverified stops the script."""
    y0, y1 = pd.Timestamp(f"{year}-01-01"), pd.Timestamp(f"{year}-12-31 23:55")
    active = events[(events.start_time <= y1) & (events.end_time >= y0)].set_index("link_id")
    official = sorted(active.index, key=pipe_num)
    pv = lambda pipe: None if prev_end is None or pipe not in prev_end else prev_end[pipe]

    def ok(mapping):
        return all(check_leak_column(raw[c], active.loc[p], year, pv(p)) for c, p in mapping.items())

    by_header = {c: c for c in raw.columns if c in active.index}
    if len(by_header) == raw.shape[1] and ok(by_header):
        return by_header, "header", official
    positional = dict(zip(raw.columns, official[: raw.shape[1]]))
    if ok(positional):
        return positional, "remapped (2018 header on 2019 data; first columns of the official file, in pipe order)", official
    raise ValueError(f"{year} leak file: columns do not match the KIOS ground truth by header or by position")


# ----------------------------------------------------------------------------- 4. labels
def label_hours(index, events):
    """Hourly label rule (same as features/build_features.py): an event labels a window [t, t+1h) if it is active
    for >= 30 of its 60 minutes. An event is active from start_time up to end_time + 5 min (end_time is the last
    5-min sample with the leak).

    BattLeDIM differs from our Kigali runs: 4 leaks are never repaired, so from 8 Jan 2018 at least one leak is
    active in almost every hour. A Kigali-style 'leak vs none' label would be ~100% 'leak'. So we do NOT write one.
    We write neutral columns the team can turn into a target (DATA.md phase 1 decides which):
      n_leaks_A/B/C   active leaks per area          newest_event_id, newest_area   the most recently started one
      hours_since_newest_onset   at the window END (decision time), e.g. < 24 -> 'a new leak in the last day'."""
    n = len(index)
    t0 = index.to_numpy()
    t_end = t0 + np.timedelta64(1, "h")
    counts = {a: np.zeros(n, int) for a in ("A", "B", "C")}
    newest_id = np.array([""] * n, dtype=object)
    newest_area = np.array(["none"] * n, dtype=object)
    newest_start = np.full(n, np.datetime64("NaT", "ns"))
    for e in events.sort_values(["start_time", "event_id"]).itertuples():
        s = np.datetime64(e.start_time, "ns")
        t = np.datetime64(e.end_time + STEP, "ns")
        ov = (np.minimum(t, t_end) - np.maximum(s, t0)) / np.timedelta64(1, "m")
        q = ov >= MIN_OVERLAP_MIN
        counts[e.area][q] += 1
        newest_id[q], newest_area[q], newest_start[q] = e.event_id, e.area, s  # sorted by start: newest written last
    hours_since = (t_end - newest_start) / np.timedelta64(1, "h")
    return counts, newest_id, newest_area, np.round(hours_since, 4)


def split_of(dates):
    out = pd.Series(pd.NA, index=dates, dtype="object")
    for name, a, b in SPLITS:
        out[(dates >= pd.Timestamp(a)) & (dates <= pd.Timestamp(b))] = name
    if out.isna().any():
        raise ValueError("some days are in no split")
    return out.values


# ----------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--download-kios", action="store_true", help="fetch the KIOS config and network (pinned commit)")
    ap.add_argument("--accept-new-raw", action="store_true", help="raw files differ from manifest.json: use them anyway")
    ap.add_argument("--skip-big", action="store_true", help="only write the small committed tables")
    args = ap.parse_args()
    if args.download_kios:
        download_kios()

    raw_names = [f"{y}_SCADA_{SIGNALS[k][1]}.csv" for y in ("2018", "2019") for k in SIGNALS] + \
                [f"{y}_Leakages.csv" for y in ("2018", "2019")]
    kios_names = [f"kios/{n}" for n in KIOS_FILES]
    missing = [n for n in raw_names + kios_names if not (RAW / n).exists()]
    if missing:
        sys.exit(f"missing raw files in {RAW}: {missing}\nSee data/battledim/README.md (and --download-kios).")

    # --- 1. raw checksums vs the committed manifest
    sums = {n: sha256(RAW / n) for n in raw_names + kios_names}
    man_path = OUT / "manifest.json"
    if man_path.exists():
        old = json.loads(man_path.read_text(encoding="utf-8")).get("raw_files", {})
        changed = [n for n in sums if n in old and old[n]["sha256"] != sums[n]]
        if changed and not args.accept_new_raw:
            sys.exit(f"raw files differ from manifest.json: {changed}. Different copy of BattLeDIM? "
                     "Check it, then rerun with --accept-new-raw.")
    print("raw checksums ok")

    # --- 2. ground truth + areas
    gt, cfg_sensors = read_kios_config(RAW / "kios" / "dataset_configuration.yalm")
    node_area, pipe_area, pumps, area_sizes = read_areas(RAW / "kios" / "L-TOWN_v2_Model.inp")
    gt["area"] = gt.link_id.map(pipe_area)
    if gt.area.isna().any() or not gt.area.isin(["A", "B", "C"]).all():
        raise ValueError(f"leak pipes outside areas A/B/C: {gt[~gt.area.isin(['A', 'B', 'C'])].link_id.tolist()}")
    gt["onset_year"] = gt.start_time.dt.year.astype(str)
    gt["event_id"] = "BD-" + gt.onset_year + "-" + gt.link_id
    print(f"KIOS ground truth: {len(gt)} leaks; areas {area_sizes}")

    # --- 3. SCADA
    validation, frames = {}, {}
    for y in ("2018", "2019"):
        for kind, (unit, stem) in SIGNALS.items():
            df = read_raw(RAW / f"{y}_SCADA_{stem}.csv")
            validation[f"{y}_SCADA_{stem}.csv"] = validate(df, y, f"{y} {stem}")
            frames[(y, kind)] = df
    for kind, key in (("pressure", "pressure_sensors"), ("flow", "flow_sensors"), ("level", "level_sensors"), ("demand", "amrs")):
        for y in ("2018", "2019"):
            if sorted(frames[(y, kind)].columns) != sorted(cfg_sensors[key]):
                raise ValueError(f"{y} {kind}: sensor columns differ from the KIOS config")
    same_demand = float((frames[("2018", "demand")].to_numpy() == frames[("2019", "demand")].to_numpy()).mean())
    print("SCADA validated")

    # --- 4. leak flows, verified against the ground truth
    leak_flow, leak_info, prev_end = {}, {}, None
    for y in ("2018", "2019"):
        raw = read_raw(RAW / f"{y}_Leakages.csv")
        validation[f"{y}_Leakages.csv"] = validate(raw, y, f"{y} leakages", stuck=False)
        mapping, how, official = map_leak_columns(raw, gt, y, prev_end)
        leak_info[y] = {"columns_in_file": int(raw.shape[1]), "leaks_active_in_year": len(official), "mapping": how,
                        "column_to_pipe": mapping,
                        "leaks_without_flow_series": [p for p in official if p not in mapping.values()]}
        leak_flow[y] = raw.rename(columns=mapping)
        prev_end = leak_flow[y].iloc[-1].to_dict()
        print(f"{y} leak file: {how}; {len(mapping)}/{len(official)} leaks have a flow series")
    flows = pd.concat([leak_flow["2018"], leak_flow["2019"]]).reindex(columns=sorted(gt.link_id, key=pipe_num))

    # --- 5a. events (one row per physical leak; DATA.md 'Leak events' columns first)
    ev = gt.copy()
    ev["scenario_id"] = ev.onset_year.map(SCEN)
    ev["scenarios"] = ["+".join(SCEN[str(yy)] for yy in range(s.year, e.year + 1)) for s, e in zip(ev.start_time, ev.end_time)]
    ev["first_flow_time"] = [flows[p][flows[p] > 0].index.min() if flows[p].notna().any() else pd.NaT for p in ev.link_id]
    ev["max_leak_flow_m3h"] = [flows[p].max() if flows[p].notna().any() else np.nan for p in ev.link_id]
    in_file = {y: set(leak_info[y]["column_to_pipe"].values()) for y in leak_info}
    years = lambda s, e: [str(y) for y in range(s.year, e.year + 1)]
    ev["series_missing_years"] = [[y for y in years(s, e) if p not in in_file[y]]
                                  for p, s, e in zip(ev.link_id, ev.start_time, ev.end_time)]
    ev["flow_series"] = ["complete" if not m else "missing in " + "+".join(m) + " file" for m in ev.series_missing_years]
    ev["duration_h"] = ((ev.end_time + STEP - ev.start_time).dt.total_seconds() / 3600).round(2)
    ev["repaired_in_data"] = ev.end_time < DATA_END
    ev["leak_area_cm2"] = (np.pi * (ev.leak_diameter_m * 100 / 2) ** 2).round(4)
    day = lambda t: t.normalize()
    ev["split_start"] = split_of(pd.DatetimeIndex(ev.start_time.map(day)))
    ev["split_end"] = split_of(pd.DatetimeIndex(ev.end_time.map(day)))
    ev["spans_splits"] = ev.split_start != ev.split_end
    events = pd.DataFrame({
        "source": SOURCE, "network_id": NETWORK, "scenario_id": ev.scenario_id, "event_id": ev.event_id,
        "start_time": ev.start_time, "end_time": ev.end_time, "location_id": ev.link_id, "location_type": "pipe",
        "leak_size": ev.leak_diameter_m, "size_unit": "m (leak diameter)",
        "label_provenance": f"KIOS dataset_configuration.yalm @ {KIOS_COMMIT[:7]} (official ground truth, exact)",
        "area": ev.area, "leak_type": ev.leak_type, "peak_time": ev.peak_time, "leak_area_cm2": ev.leak_area_cm2,
        "duration_h": ev.duration_h, "repaired_in_data": ev.repaired_in_data, "scenarios": ev.scenarios,
        "split_start": ev.split_start, "split_end": ev.split_end, "spans_splits": ev.spans_splits,
        "first_flow_time": ev.first_flow_time, "max_leak_flow_m3h": ev.max_leak_flow_m3h, "flow_series": ev.flow_series,
    }).sort_values(["start_time", "location_id"]).reset_index(drop=True)
    for c in ("start_time", "end_time", "peak_time", "first_flow_time"):
        events[c] = pd.to_datetime(events[c]).dt.strftime("%Y-%m-%d %H:%M")

    # --- 6. leakage check: only leaks that start in 2018 and are never repaired may span splits
    #        (they run to the end of the data, so no day boundary can keep them in one split)
    for (_, _, b), (_, a2, _) in zip(SPLITS, SPLITS[1:]):
        assert pd.Timestamp(a2) == pd.Timestamp(b) + pd.Timedelta("1D"), "splits must be contiguous and in time order"
    span = ev[ev.spans_splits]
    allowed = set(ev[~ev.repaired_in_data & (ev.start_time < pd.Timestamp("2019-01-01"))].link_id)
    if set(span.link_id) != allowed:
        raise ValueError(f"events crossing splits: {sorted(span.link_id)} (allowed only {sorted(allowed)})")
    print(f"leakage check ok: only never-repaired 2018 leaks span splits ({sorted(allowed, key=pipe_num)})")

    # --- 5b. sensors
    srows = []
    for kind, key in (("pressure", "pressure_sensors"), ("flow", "flow_sensors"), ("level", "level_sensors"), ("demand", "amrs")):
        for s in cfg_sensors[key]:
            if kind == "flow" and s in pumps:
                el, et, ar = s, "pump", f"{node_area[pumps[s][0]]}->C"
            elif kind == "flow":
                el, et, ar = s, "pipe", pipe_area[s]
            elif kind == "level":
                el, et, ar = s, "tank", "C"
            else:
                el, et, ar = s, "junction", node_area[s]
            srows.append(dict(sensor_id=s, signal_type=kind, unit=SIGNALS[kind][0], element_id=el, element_type=et,
                              area=ar, in_scada=kind != "demand",
                              note="network inflow from reservoirs" if s in INFLOW else
                                   ("AMR consumer meter" if kind == "demand" else "")))
    sensors = pd.DataFrame(srows)

    # --- 5c. days + splits
    dates = pd.date_range("2018-01-01", "2019-12-31", freq="D")
    days = pd.DataFrame({"date": dates.strftime("%Y-%m-%d"), "scenario_id": [SCEN[str(d.year)] for d in dates],
                         "split": split_of(dates)})
    st, en = pd.to_datetime(events.start_time), pd.to_datetime(events.end_time)
    days["n_leaks_active"] = [int(((st < d + pd.Timedelta("1D")) & (en >= d)).sum()) for d in dates]
    days["n_onsets"] = [int((st.dt.normalize() == d).sum()) for d in dates]

    OUT.mkdir(parents=True, exist_ok=True)
    events.to_csv(OUT / "events.csv", index=False, lineterminator="\n")
    sensors.to_csv(OUT / "sensors.csv", index=False, lineterminator="\n")
    days.to_csv(OUT / "days.csv", index=False, lineterminator="\n")

    outputs = {}
    if args.skip_big and man_path.exists():  # keep the big files' row counts from the last full run
        outputs = {k: v for k, v in json.loads(man_path.read_text(encoding="utf-8"))["outputs"].items() if k.endswith(".gz")}
    if not args.skip_big:
        # --- 5d. observations (5-min, long, DATA.md 'Sensor observations' schema)
        parts = []
        for y in ("2018", "2019"):
            for kind, (unit, _) in SIGNALS.items():
                long = frames[(y, kind)].reset_index().melt(id_vars="timestamp", var_name="sensor_id", value_name="value")
                long.insert(0, "scenario_id", SCEN[y])
                long["signal_type"], long["unit"], long["quality_flag"] = kind, unit, "ok"
                parts.append(long)
        obs = pd.concat(parts, ignore_index=True)
        obs.insert(0, "network_id", NETWORK)
        obs.insert(0, "source", SOURCE)
        obs = obs[["source", "network_id", "scenario_id", "timestamp", "sensor_id", "signal_type", "value", "unit",
                   "quality_flag"]].sort_values(["timestamp", "sensor_id"], kind="stable")
        obs["timestamp"] = obs.timestamp.dt.strftime("%Y-%m-%d %H:%M:%S")
        write_csv_gz(obs, OUT / "observations.csv.gz")
        outputs["observations.csv.gz"] = len(obs)
        del obs, parts

        # leak flows (labels, not model inputs): 5-min, one column per leak, empty where the file has no series
        lf = flows.copy()
        lf.insert(0, "timestamp", lf.index.strftime("%Y-%m-%d %H:%M:%S"))
        write_csv_gz(lf, OUT / "leak_flows.csv.gz")
        outputs["leak_flows.csv.gz"] = len(lf)

        # --- 5e. hourly windows: model inputs (mean/min per SCADA sensor, inflow, AMR totals) + labels
        wide = {k: pd.concat([frames[("2018", k)], frames[("2019", k)]]) for k in SIGNALS}
        scada = pd.concat([wide["pressure"], wide["flow"], wide["level"]], axis=1)
        mean, mn = scada.resample("1h").mean(), scada.resample("1h").min()
        H = pd.concat([mean.add_prefix("mean_"), mn.add_prefix("min_")], axis=1)
        H = H[[f"{p}_{s}" for s in scada.columns for p in ("mean", "min")]]
        H["inflow_m3h"] = mean[INFLOW].sum(axis=1)
        dem = wide["demand"].resample("1h").mean()
        H["amr_total_lph"] = dem.sum(axis=1)
        for a in ("A", "B", "C"):
            H[f"amr_{a}_lph"] = dem[[s for s in dem.columns if node_area[s] == a]].sum(axis=1)
        H["hour"] = H.index.hour
        H["dayofweek"] = H.index.day_of_week
        ev_lab = events.assign(start_time=pd.to_datetime(events.start_time), end_time=pd.to_datetime(events.end_time))
        counts, newest_id, newest_area, hours_since = label_hours(H.index, ev_lab)
        for a in ("A", "B", "C"):
            H[f"n_leaks_{a}"] = counts[a]
        H["n_leaks"] = sum(counts.values())
        H["newest_event_id"], H["newest_area"], H["hours_since_newest_onset"] = newest_id, newest_area, hours_since
        H["leak_flow_known_m3h"] = flows.resample("1h").mean().fillna(0).sum(axis=1)
        # False in hours where a leak is active but its year's file has no flow series for it
        gap = np.zeros(len(H), bool)
        hy = H.index.year.astype(str)
        for e in ev.itertuples():
            active = (H.index + pd.Timedelta("1h") > e.start_time) & (H.index <= e.end_time)
            gap |= active & np.isin(hy, e.series_missing_years)
        H["leak_flow_complete"] = ~gap
        H.insert(0, "split", split_of(H.index.normalize()))
        H.insert(0, "date", H.index.strftime("%Y-%m-%d"))
        H.insert(0, "scenario_id", [SCEN[str(y)] for y in H.index.year])
        H.insert(0, "window_start", H.index.strftime("%Y-%m-%d %H:%M"))
        for c in H.select_dtypes("float").columns:
            H[c] = H[c].round(4)
        write_csv_gz(H, OUT / "hourly.csv.gz")
        outputs["hourly.csv.gz"] = len(H)
        # window-level leakage check: every hour a (repairable) leak touches is in one split
        crossing = []
        for e in ev[~ev.spans_splits].itertuples():
            touched = (H.index + pd.Timedelta("1h") > e.start_time) & (H.index <= e.end_time)
            if H.loc[touched, "split"].nunique() != 1:
                crossing.append(e.event_id)
        if crossing:
            raise ValueError(f"windows of one event in several splits: {crossing}")
        print("window-level leakage check ok")

    # --- manifest (provenance + validation), written last so a failed run never updates it
    manifest = {
        "_readme": "Written by data_prep/battledim.py. raw_files are checked on every run.",
        "source": SOURCE, "network_id": NETWORK,
        "dataset": "BattLeDIM 2020 (Vrachimis et al.), L-Town, 2018 historical + 2019 evaluation, 5-min SCADA. "
                   "Simulated benchmark, continuous supply. Not Kigali, not WASAC.",
        "kios_ground_truth": {"repo": "https://github.com/KIOS-Research/BattLeDIM", "commit": KIOS_COMMIT,
                              "files": {n: KIOS_FILES[n.split('/')[-1]] for n in kios_names}, "license": "EUPL v1.2"},
        "raw_files": {n: {"sha256": sums[n], **({k: validation[n][k] for k in ("rows", "start", "end")} if n in validation else {})}
                      for n in raw_names + kios_names},
        "validation": validation,
        "amr_demands_2019_equal_2018_share": round(same_demand, 4),
        "leak_files": leak_info,
        "areas": {"method": "connected parts of the pipe graph after removing PUMP_1 and PRV-1/2/3", "nodes": area_sizes},
        "splits": {n: [a, b] for n, a, b in SPLITS},
        "split_counts": {s: {"days": int((days.split == s).sum()),
                             "onsets": int(days[days.split == s].n_onsets.sum())} for s, _, _ in SPLITS},
        "events_spanning_splits": sorted(span.link_id, key=pipe_num),
        "label_rule": f"a leak counts in window [t, t+1h) if active >= {MIN_OVERLAP_MIN} of 60 min; no leak-vs-none label (see README)",
        "outputs": {"events.csv": len(events), "sensors.csv": len(sensors), "days.csv": len(days), **outputs},
    }
    man_path.write_text(json.dumps(manifest, indent=2, default=str) + "\n", encoding="utf-8")
    print("written:", ", ".join(f"{k} ({v} rows)" for k, v in manifest["outputs"].items()))


if __name__ == "__main__":
    main()
