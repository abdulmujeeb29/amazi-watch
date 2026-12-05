"""
Generate sensor data on the Kigali network (sim/kigali_network.inp).

What it does (everything is controlled by sim/kigali_sim_config.json and a seed):
  1. Rationing: each of the 4 zones is switched on/off by day with the WASAC schedule (zone inlet pipes are
     closed/opened with WNTR controls). A "steady" run with no rationing uses the same bursts.
  2. Bursts: leaks placed by zone (weights from WASAC leak counts), small and large, random start time over the
     whole day, random duration (some end before midnight), some deliberately spanning a rationing switch-over.
  3. Background leakage: 260 L/day/connection (JICA), a flat demand at every block node (stops when the zone is off).
  4. Sensor noise on every reading, sampled every 15 minutes (JICA flow-meter spots + block pressure).
  5. Dataset A (train / val / test, 200 test days) and dataset B (a different WASAC week, test only).
  6. Some burst nodes are held out of train/val and only appear in test ("unseen locations").
  7. Ground truth per event (start, end, zone, node, size) and each run's config + seed are saved.

Run:  .venv/bin/python sim/run_kigali_sim.py [--config sim/kigali_sim_config.json] [--out data/simulated]
      [--quick]   (tiny smoke test: 10 days per split, written to a temp folder)
Needs: sim/kigali_network.inp, kigali_zones.csv, kigali_sensors.csv (Section 2),
       data/processed/rationing_area_by_date.csv and data/jica/area_to_zone.csv (Section 1).
Outputs: data/simulated/<dataset>_<mode>/{observations.csv.gz, events.csv, supply_state.csv, run_config.json}
         plus data/simulated/{heldout_nodes.csv, days.csv, summary.csv}.
"""
import os

# one thread per process: the runs are parallel already, extra BLAS threads only slow them down
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import copy
import gzip
import io
import json
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import wntr
from wntr.network.controls import Control, ControlAction, SimTimeCondition
from wntr.network.model import LinkStatus

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]
SIM = ROOT / "sim"
DAY = 86400
M3H = 3600.0  # m3/s -> m3/h


# --------------------------------------------------------------------------------------
# Inputs
# --------------------------------------------------------------------------------------
def load_inputs():
    zones = pd.read_csv(SIM / "kigali_zones.csv")
    sensors = pd.read_csv(SIM / "kigali_sensors.csv")
    sched = pd.read_csv(ROOT / "data" / "processed" / "rationing_area_by_date.csv", index_col=0)
    a2z = pd.read_csv(ROOT / "data" / "jica" / "area_to_zone.csv")
    return zones, sensors, sched, a2z


def rng_for(cfg, *keys):
    """Independent, reproducible random stream for each purpose (master seed + names)."""
    return np.random.default_rng([cfg["master_seed"]] + [sum(map(ord, str(k))) * 7 + i for i, k in enumerate(keys)])


# --------------------------------------------------------------------------------------
# Rationing schedules per zone
# --------------------------------------------------------------------------------------
def zone_areas(cfg, zone_names, sched, a2z):
    """Which WASAC area's schedule each zone follows. [assumed] mapping, see config."""
    r = cfg["rationing"]
    pool = sorted(a2z[(a2z.found_in.str.contains("rationing")) & (a2z.sim_zone_hint == "none")].area)
    pool = [a for a in pool if a in sched.index and 0.3 <= sched.loc[a].mean() <= 0.7]  # on and off days both occur
    rng = rng_for(cfg, "borrow")
    out, note = {}, {}
    for z in zone_names:
        if z in r["zone_area"]:
            out[z], note[z] = r["zone_area"][z], "mapped (area_to_zone sim_zone_hint, assumed)"
        else:
            out[z], note[z] = str(rng.choice(pool)), "borrowed from a random unmapped area (assumed, seeded)"
    return out, note


def week_columns(sched, week_ids):
    cols = list(sched.columns)
    out = []
    for w in week_ids:
        out += cols[7 * w: 7 * w + 7]
    return out  # list of date strings, in cycle order


def day_states(ds, cfg, zone_area, sched, mode, n_days, warmup):
    """supply_on[zone] = array over day index -warmup .. n_days-1 (index i -> i+warmup)."""
    cycle = week_columns(sched, ds["wasac_weeks"])
    st = {}
    for z, area in zone_area.items():
        if mode == "steady":
            st[z] = np.ones(n_days + warmup, dtype=int)
        else:
            vals = sched.loc[area, cycle].astype(int).to_numpy()
            st[z] = np.array([vals[d % len(cycle)] for d in range(-warmup, n_days)])
    return st, cycle


# --------------------------------------------------------------------------------------
# Background leakage: 260 L/day/connection (JICA), on top of 490 L/day/connection use
# --------------------------------------------------------------------------------------
def prepare_network(cfg, zones):
    """Load the .inp and turn the flat "leakage" demand into connection-based figures.
    Returns a table with n_conn, consumption and leakage per block node. Total demand per node stays equal to
    Section 2 (so the JICA flow checks still hold); only the split consumption/leakage is now per connection."""
    wn = wntr.network.WaterNetworkModel(str(SIM / "kigali_network.inp"))
    bl = cfg["background_leakage"]
    rows = []
    for n in zones[zones.node_type == "demand"].node:
        j = wn.get_node(n)
        total = sum(d.base_value for d in j.demand_timeseries_list)  # m3/s (consumption + old leakage)
        n_conn = total * DAY * 1000 / (bl["use_L_per_day_per_connection"] + bl["leak_L_per_day_per_connection"])
        rows.append(dict(node=n, n_conn=n_conn,
                         use_m3s=n_conn * bl["use_L_per_day_per_connection"] / 1000 / DAY,
                         leak_m3s=n_conn * bl["leak_L_per_day_per_connection"] / 1000 / DAY))
    return pd.DataFrame(rows).set_index("node")


def apply_demands(wn, conn, cfg):
    """consumption = connections x 490 L/day (diurnal pattern); background leakage = connections x 260 L/day, flat.
    Both are pressure-dependent demands (PDD): when a zone is switched off, its leakage stops too."""
    for n, r in conn.iterrows():
        j = wn.get_node(n)
        j.demand_timeseries_list.clear()
        j.add_demand(r.use_m3s, "diurnal", "consumption")
        j.add_demand(r.leak_m3s, "flat", "leakage")


# --------------------------------------------------------------------------------------
# Bursts
# --------------------------------------------------------------------------------------
def pick_heldout(cfg, zones):
    b = cfg["bursts"]
    rng = rng_for(cfg, "heldout")
    rows = []
    for z, g in zones[zones.node_type == "demand"].groupby("zone"):
        nodes = sorted(g.node)
        k = max(b["heldout_min_per_zone"], int(round(b["heldout_node_share"] * len(nodes))))
        for n in rng.choice(nodes, size=k, replace=False):
            rows.append(dict(node=n, zone=z, block=g.set_index("node").loc[n, "block"]))
    return pd.DataFrame(rows).sort_values("node").reset_index(drop=True)


def trunc_lognormal(rng, d):
    mu = np.log(d["median"])
    sigma = (np.log(d["p75"]) - np.log(d["p25"])) / (2 * 0.6745)
    while True:
        x = float(np.exp(rng.normal(mu, sigma)))
        if d["min"] <= x <= d["max"]:
            return x


def weighted_choice(rng, counts):
    keys = list(counts)
    w = np.array([counts[k] for k in keys], float)
    return keys[rng.choice(len(keys), p=w / w.sum())]


def chunks_touched(cfg, warmup, s_h, e_h):
    """Indices of the run chunks an event touches. Chunk k simulates days [k*chunk_days - warmup, (k+1)*chunk_days)
    (the first `warmup` days are a pre-roll that is thrown away)."""
    cd = cfg["chunk_days"]
    return set(range(int(s_h / 24 // cd), int(np.ceil((e_h / 24 + warmup) / cd))))


def gen_events(cfg, name, ds, zones, heldout, state_by_zone, warmup):
    """Random bursts for one dataset. Times are hours from the start of day 0. Same events for all supply modes.
    state_by_zone: rationing schedule (used only to place switch-over events)."""
    b = cfg["bursts"]
    rng = rng_for(cfg, "events", name)
    dem = zones[zones.node_type == "demand"].copy()
    zl = sorted(dem.zone.unique())
    counts = dict(b["zone_leak_counts"])
    mean_c = np.mean(list(counts.values()))
    zw = {z: counts.get(z, mean_c) for z in zl}
    held = set(heldout.node)
    events, start_day = [], 0
    for split, n_days in ds["splits"]:
        t0, t1 = start_day * 24.0, (start_day + n_days) * 24.0
        unseen_ok = split in ds["unseen_nodes_allowed_in"]
        n_ev = rng.poisson(b["events_per_day"] * n_days)
        # switch-over days (state of the zone differs from the previous day) inside this split
        for _ in range(n_ev):
            for _try in range(100):
                z = weighted_choice(rng, zw)
                use_held = unseen_ok and rng.random() < b["unseen_share_in_test"]
                cand = sorted(n for n in dem[dem.zone == z].node if (n in held) == use_held)
                if not cand:
                    continue
                node = str(rng.choice(cand))
                st = state_by_zone[z]
                days_ch = [d for d in range(start_day + 1, start_day + n_days)
                           if st[d + warmup] != st[d + warmup - 1]]
                overlap = bool(days_ch) and rng.random() < b["share_overlap_switch"]
                if overlap:
                    sw = 24.0 * days_ch[rng.integers(len(days_ch))]
                    s = sw - rng.uniform(*b["switch_overlap_before_h"])
                    e = sw + rng.uniform(*b["switch_overlap_after_h"])
                else:
                    dur = trunc_lognormal(rng, b["duration_h"])
                    s = rng.uniform(t0, t1)
                    e = s + dur
                s, e = max(s, t0), min(e, t1)
                s, e = round(s * 60) / 60, round(e * 60) / 60  # whole minutes
                if e - s < 0.25:
                    continue
                # WNTR allows one leak per node per run chunk, so an event's node must be free in its chunks
                span = chunks_touched(cfg, warmup, s, e)
                if any(x["node"] == node and span & chunks_touched(cfg, warmup, x["start_h"], x["end_h"])
                       for x in events):
                    continue
                large = rng.random() < b["share_large"]
                lo, hi = b["large_area_cm2" if large else "small_area_cm2"]
                area = float(np.exp(rng.uniform(np.log(lo), np.log(hi))))  # log-uniform
                dn = int(weighted_choice(rng, b["large_pipe_dn_counts" if large else "small_pipe_dn_counts"]))
                events.append(dict(split=split, zone=z, node=node, block=dem.set_index("node").loc[node, "block"],
                                   start_h=s, end_h=e, area_cm2=round(area, 3), size_class="large" if large else "small",
                                   pipe_dn_mm=dn, overlaps_switch=overlap, unseen_location=node in held))
                break
        start_day += n_days
    ev = pd.DataFrame(events).sort_values("start_h").reset_index(drop=True)
    ev.insert(0, "event_id", [f"{name}-E{i + 1:04d}" for i in range(len(ev))])
    return ev


# --------------------------------------------------------------------------------------
# Running WNTR in 7-day chunks (tank levels carried over)
# --------------------------------------------------------------------------------------
def meter_links_by_zone(sensors, zones):
    m = sensors[sensors.jica_meter.astype(str).str.fullmatch(r"M\d+") & (sensors.kind == "flow")]
    return {z: sorted(g.element) for z, g in m.groupby("zone") if z in set(zones[zones.node_type == "demand"].zone)}


def run_chunk(args):
    """Simulate days [d - warmup, d1) in one WNTR run and keep only days d..d1-1.
    Chunks are independent (tanks start half full and settle during the pre-roll), so they run in parallel."""
    cfg, conn, zone_links, flow_s, pres_s, states, events, d, d1, warm = args
    t_start = time.time()
    step = cfg["step_seconds"]
    d0 = d - warm
    wn = wntr.network.WaterNetworkModel(str(SIM / "kigali_network.inp"))
    apply_demands(wn, conn, cfg)
    wn.options.time.duration = (d1 - d0) * DAY
    # [assumed] bigger tanks: with a closed zone a normal-size tank fills up and the solver then chatters at the
    # full level (about 15x slower). Larger tank area keeps the levels moving slowly instead of hitting the top.
    for t in wn.tank_name_list:
        wn.get_node(t).diameter *= cfg["tank_diameter_factor"]
    # rationing: zone inlet pipes (closed pipe = closed isolation valve): initial state, then a control at each switch-over
    for z, links in zone_links.items():
        st = states[z]
        for L in links:
            wn.get_link(L).initial_status = LinkStatus.Open if st[d0 + warm] else LinkStatus.Closed
        for day in range(d0 + 1, d1):
            if st[day + warm] != st[day + warm - 1]:
                act = LinkStatus.Open if st[day + warm] else LinkStatus.Closed
                for L in links:
                    cond = SimTimeCondition(wn, "=", (day - d0) * DAY + cfg["rationing"]["switch_hour"] * 3600)
                    wn.add_control(f"sw_{L}_{day}", Control(cond, ControlAction(wn.get_link(L), "status", act)))
    # bursts that overlap this chunk
    lo, hi = d0 * 24.0, d1 * 24.0
    for _, e in events[(events.start_h < hi) & (events.end_h > lo)].iterrows():
        s, en = max(e.start_h, lo) - lo, min(e.end_h, hi) - lo
        wn.get_node(e.node).add_leak(wn, area=e.area_cm2 * 1e-4, discharge_coeff=cfg["bursts"]["discharge_coeff"],
                                     start_time=int(round(s * 3600)), end_time=int(round(en * 3600)))
    res = wntr.sim.WNTRSimulator(wn).run_sim()
    grid = [t for t in res.node["pressure"].index if t % step == 0 and warm * DAY <= t < (d1 - d0) * DAY]
    t_abs = [d * DAY + t - warm * DAY for t in grid]
    f = pd.DataFrame(res.link["flowrate"].loc[grid, list(flow_s.element)].to_numpy() * M3H,
                     index=t_abs, columns=list(flow_s.sensor_id))
    p = pd.DataFrame(res.node["pressure"].loc[grid, list(pres_s.element)].to_numpy(),
                     index=t_abs, columns=list(pres_s.sensor_id))
    ld = res.node["leak_demand"]
    leak_nodes = [n for n in ld.columns if ld[n].abs().max() > 0]
    lf = pd.DataFrame(ld.loc[grid, leak_nodes].to_numpy() * M3H, index=t_abs, columns=leak_nodes)
    print(f"  chunk days {d}-{d1 - 1}: {time.time() - t_start:.0f} s", flush=True)
    return f, p, lf


def run_mode(pool, cfg, zones, sensors, conn, events, states, n_days, warm):
    zone_links = meter_links_by_zone(sensors, zones)
    flow_s = sensors[sensors.kind == "flow"]
    pres_s = sensors[sensors.kind == "pressure"]
    jobs = [(cfg, conn, zone_links, flow_s, pres_s, states, events, d, min(d + cfg["chunk_days"], n_days), warm)
            for d in range(0, n_days, cfg["chunk_days"])]
    out = list(pool.map(run_chunk, jobs))
    f, p = pd.concat([o[0] for o in out]), pd.concat([o[1] for o in out])
    lf = pd.concat([o[2] for o in out]).fillna(0.0)
    return f, p, lf


def add_noise(cfg, name, mode, f, p, sensors):
    sc = cfg["sensors"]
    rng = rng_for(cfg, "noise", name, mode)
    f_noisy = f * (1 + rng.normal(0, sc["flow_rel_sigma"], f.shape)) + rng.normal(0, sc["flow_abs_sigma_m3h"], f.shape)
    f_noisy = f_noisy.clip(lower=0.0)  # [assumed] a meter never reports negative flow here
    bias = rng.normal(0, sc["pressure_bias_sigma_m"], p.shape[1])
    p_noisy = p + bias + rng.normal(0, sc["pressure_sigma_m"], p.shape)
    out = {}
    for df, unit, kind in [(f_noisy, "m3/h", "flow"), (p_noisy, "m", "pressure")]:
        miss = rng.random(df.shape) < sc["dropout_prob"]
        out[kind] = (df.mask(miss), miss, unit)
    return out


def write_observations(path, name, mode, cfg, start, noisy):
    frames = []
    for kind, (df, miss, unit) in noisy.items():
        ts = start + pd.to_timedelta(df.index, unit="s")
        long = df.round(4).set_axis(ts).rename_axis("timestamp").reset_index()
        long = long.melt(id_vars="timestamp", var_name="sensor_id", value_name="value")
        mflag = pd.DataFrame(miss, index=ts, columns=df.columns).rename_axis("timestamp").reset_index()
        mflag = mflag.melt(id_vars="timestamp", var_name="sensor_id", value_name="m")["m"].to_numpy()
        long["signal_type"], long["unit"] = kind, unit
        long["quality_flag"] = np.where(mflag, "missing", "ok")
        frames.append(long)
    obs = pd.concat(frames, ignore_index=True)
    obs.insert(0, "scenario_id", f"{name}_{mode}")
    obs.insert(0, "network_id", cfg["network_id"])
    obs.insert(0, "source", cfg["source"])
    obs = obs[["source", "network_id", "scenario_id", "timestamp", "sensor_id", "signal_type", "value", "unit",
               "quality_flag"]].sort_values(["timestamp", "sensor_id"])
    with gzip.GzipFile(filename="", fileobj=open(path, "wb"), mode="wb", mtime=0) as gz:  # mtime=0: same bytes every run
        obs.to_csv(io.TextIOWrapper(gz, encoding="utf-8", newline=""), index=False)
    return len(obs)


# --------------------------------------------------------------------------------------
# One run = one dataset x one supply mode (runs are independent, so they run in parallel)
# --------------------------------------------------------------------------------------
def do_run(task):
    (pool, cfg, out, name, ds, mode, zones, sensors, conn, events, zone_area, area_note, sched, heldout, zone_names) = task
    n_days = sum(n for _, n in ds["splits"])
    warm = cfg["warmup_days"]
    start = pd.Timestamp(ds["start_date"])
    split_of_day = np.concatenate([[s] * n for s, n in ds["splits"]])
    run_id = f"{name}_{mode}"
    rdir = out / run_id
    rdir.mkdir(exist_ok=True)
    states, cycle = day_states(ds, cfg, zone_area, sched, mode, n_days, warm)
    f, p, lf = run_mode(pool, cfg, zones, sensors, conn, events, states, n_days, warm)
    noisy = add_noise(cfg, name, mode, f, p, sensors)
    n_rows = write_observations(rdir / "observations.csv.gz", name, mode, cfg, start, noisy)

    # ground truth: exact times + measured leak flow from the hydraulic run (noise-free)
    ev = events.copy()
    ev.insert(1, "scenario_id", run_id)
    ev.insert(0, "network_id", cfg["network_id"])
    ev.insert(0, "source", cfg["source"])
    ev["start_time"] = (start + pd.to_timedelta(ev.start_h, unit="h")).dt.round("s")
    ev["end_time"] = (start + pd.to_timedelta(ev.end_h, unit="h")).dt.round("s")
    ev["duration_h"] = (ev.end_h - ev.start_h).round(3)
    ev["location_id"], ev["location_type"] = ev.node, "junction"
    ev["leak_size"], ev["size_unit"] = ev.area_cm2, "cm2"
    ev["label_provenance"] = "simulated ground truth (exact times and node)"
    ev["ends_same_day"] = np.floor(ev.start_h / 24) == np.floor((ev.end_h - 1e-9) / 24)
    obs_h, mean_q, peak_q = [], [], []
    for _, e in ev.iterrows():
        hrs = np.arange(np.floor(e.start_h * 4) / 4, e.end_h, 0.25)  # 15-min slots
        obs_h.append(0.25 * sum(states[e.zone][int(h // 24) + warm] for h in hrs))
        t_idx = (hrs * 3600).astype(int)
        q = lf.loc[lf.index.isin(t_idx), e.node] if e.node in lf.columns else pd.Series([0.0])
        mean_q.append(float(q.mean()) if len(q) else 0.0)
        peak_q.append(float(q.max()) if len(q) else 0.0)
    ev["hours_zone_supplied"] = obs_h
    ev["mean_leak_flow_m3h"] = np.round(mean_q, 3)
    ev["peak_leak_flow_m3h"] = np.round(peak_q, 3)
    cols = ["source", "network_id", "scenario_id", "event_id", "start_time", "end_time", "location_id",
            "location_type", "leak_size", "size_unit", "label_provenance", "split", "zone", "block",
            "size_class", "pipe_dn_mm", "duration_h", "overlaps_switch", "unseen_location", "ends_same_day",
            "hours_zone_supplied", "mean_leak_flow_m3h", "peak_leak_flow_m3h"]
    ev[cols].to_csv(rdir / "events.csv", index=False)

    # supply state (daily, per zone)
    rows = []
    for z in zone_names:
        for i in range(n_days):
            src = ("steady supply (assumed)" if mode == "steady" else
                   f"WASAC week of {cycle[(i // 7 * 7) % len(cycle)]} via area '{zone_area[z]}' ({area_note[z]})")
            rows.append(dict(timestamp=start + pd.Timedelta(days=i), area_or_zone=z,
                             supply_on=int(states[z][i + warm]), schedule_source=src))
    pd.DataFrame(rows).to_csv(rdir / "supply_state.csv", index=False)

    # run config + seed (provenance)
    rc = copy.deepcopy(cfg)
    rc["this_run"] = dict(run_id=run_id, dataset=name, supply_mode=mode, master_seed=cfg["master_seed"],
                          zone_to_wasac_area=zone_area, zone_area_note=area_note, n_days=n_days,
                          start_date=str(start.date()), heldout_nodes=sorted(heldout.node),
                          wasac_schedule_days=cycle, network_file="sim/kigali_network.inp")
    json.dump(rc, open(rdir / "run_config.json", "w"), indent=2, default=str)

    # per-day table + summary
    day_rows = []
    for i in range(n_days):
        s_h, e_h = 24.0 * i, 24.0 * (i + 1)
        day_rows.append(dict(scenario_id=run_id, date=(start + pd.Timedelta(days=i)).date(), split=split_of_day[i],
                             n_bursts_starting=int(((events.start_h >= s_h) & (events.start_h < e_h)).sum()),
                             n_bursts_active=int(((events.start_h < e_h) & (events.end_h > s_h)).sum()),
                             **{f"supply_on_{z}": int(states[z][i + warm]) for z in zone_names}))
    dd_all = pd.DataFrame(day_rows)
    summary = []
    for split, g in ev.groupby("split"):
        dd = dd_all[dd_all.split == split]
        summary.append(dict(scenario_id=run_id, split=split, days=len(dd), events=len(g),
                            burst_days_onset=int((dd.n_bursts_starting > 0).sum()),
                            burst_days_active=int((dd.n_bursts_active > 0).sum()),
                            unseen_location_events=int(g.unseen_location.sum()),
                            overlap_switch_events=int(g.overlaps_switch.sum()),
                            ends_same_day_events=int(g.ends_same_day.sum()),
                            large_events=int((g.size_class == "large").sum()),
                            median_duration_h=round(g.duration_h.median(), 2),
                            events_never_supplied=int((g.hours_zone_supplied == 0).sum()),
                            sensor_rows=n_rows))
    print(f"{run_id}: {n_days} days, {len(ev)} events, {n_rows} observation rows", flush=True)
    return day_rows, summary


# --------------------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=str(SIM / "kigali_sim_config.json"))
    ap.add_argument("--out", default=str(ROOT / "data" / "simulated"))
    ap.add_argument("--quick", action="store_true", help="tiny smoke test (writes to the folder given by --out)")
    ap.add_argument("--workers", type=int, default=8, help="parallel processes (results do not depend on this)")
    args = ap.parse_args()
    cfg = json.load(open(args.config))
    if args.quick:
        for ds in cfg["datasets"].values():
            ds["splits"] = [[s, 3] for s, _ in ds["splits"]]
        cfg["chunk_days"] = 4
        cfg["bursts"]["events_per_day"] = 1.5
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    zones, sensors, sched, a2z = load_inputs()
    zone_names = sorted(zones[zones.node_type == "demand"].zone.unique())
    zone_area, area_note = zone_areas(cfg, zone_names, sched, a2z)
    conn = prepare_network(cfg, zones)
    heldout = pick_heldout(cfg, zones)
    heldout.to_csv(out / "heldout_nodes.csv", index=False)
    print("zone -> WASAC area:", zone_area, flush=True)

    from concurrent.futures import ProcessPoolExecutor
    results = []
    with ProcessPoolExecutor(max_workers=args.workers) as pool:  # chunks of one run are simulated in parallel
        for name, ds in cfg["datasets"].items():
            n_days = sum(n for _, n in ds["splits"])
            assert pd.Timestamp(ds["start_date"]).dayofweek == 0, "start_date must be a Monday (WASAC weeks start Monday)"
            # events are placed using the rationing schedule, then reused for every supply mode
            rat_states, _ = day_states(ds, cfg, zone_area, sched, "rationing", n_days, cfg["warmup_days"])
            events = gen_events(cfg, name, ds, zones, heldout, rat_states, cfg["warmup_days"])
            for mode in ds["supply_modes"]:
                results.append(do_run((pool, cfg, out, name, ds, mode, zones, sensors, conn, events, zone_area,
                                       area_note, sched, heldout, zone_names)))

    pd.DataFrame([r for d, _ in results for r in d]).to_csv(out / "days.csv", index=False)
    pd.DataFrame([r for _, s in results for r in s]).to_csv(out / "summary.csv", index=False)
    conn.round(6).to_csv(out / "background_leakage_nodes.csv")
    print("done")


if __name__ == "__main__":
    main()
