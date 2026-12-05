"""AmaziWatch demo: replay simulated TEST data hour by hour and show Random Forest burst alerts.

Run:  .venv/bin/streamlit run demo/app.py

Everything shown is SIMULATED (Kigali-based network, dataset A_rationing, test days). It shows feasibility under
Kigali-like conditions, not validation on WASAC's live network. No WASAC records are used here.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np
import pandas as pd
import streamlit as st

from features.build_features import SENSORS, SZONE, ZONES, SIM
from ml.predict import load_model, predict_window

# ---- replay settings (our choice, not tuned on anything) ----
RUN = "A_rationing"
START = pd.Timestamp("2027-06-25")  # test days; 3 days with 4 visible bursts, zones switching on/off (rationing)
HOURS = 72
MIN_PROB = 0.5  # the RF's top class must be a zone (not "none"); its probability is the confidence
EVAL = ROOT / "eval" / "outputs"

st.set_page_config(page_title="AmaziWatch demo", layout="wide")


@st.cache_resource(show_spinner="Loading data and model (once)...")
def load_all():
    bundle = load_model()
    end = START + pd.Timedelta(hours=HOURS)
    lo = START - pd.Timedelta(hours=1)
    o = pd.read_csv(SIM / RUN / "observations.csv.gz", usecols=["timestamp", "sensor_id", "value", "quality_flag"])
    o["timestamp"] = pd.to_datetime(o["timestamp"])
    o = o[(o.timestamp >= lo) & (o.timestamp < end)].copy()
    o.loc[o.quality_flag == "missing", "value"] = np.nan
    o = o.dropna(subset=["value"])
    wide = o.pivot_table(index="timestamp", columns="sensor_id", values="value").reindex(columns=SENSORS).sort_index()

    days = pd.read_csv(SIM / "days.csv", parse_dates=["date"])
    days = days[(days.scenario_id == RUN)].set_index("date")
    ev = pd.read_csv(SIM / RUN / "events.csv", parse_dates=["start_time", "end_time"])
    ev = ev[(ev.end_time > START) & (ev.start_time < end)].reset_index(drop=True)

    rows = []
    for i in range(HOURS):
        t0 = START + pd.Timedelta(hours=i)  # window = [t0, t0+1h); shown at its end
        w = o[(o.timestamp >= t0 - pd.Timedelta(hours=1)) & (o.timestamp < t0 + pd.Timedelta(hours=1))]
        supply = {z: int(days.loc[t0.normalize(), f"supply_on_{z}"]) for z in ZONES}
        p = predict_window(bundle, w[["timestamp", "sensor_id", "value"]], supply)
        # ground truth for this hour: a burst active in that zone at any time in the hour
        act = ev[(ev.start_time < t0 + pd.Timedelta(hours=1)) & (ev.end_time > t0)]
        rows.append({"i": i, "t0": t0, "zone": p["zone"], "conf": p["confidence"], "probs": p["probabilities"],
                     "alert": p["zone"] != "none" and p["confidence"] >= MIN_PROB, "supply": supply,
                     "true_zones": sorted(set(act.zone)), "true_ids": list(act.event_id)})
    pred = pd.DataFrame(rows)
    # an "alert" = a run of consecutive alarm hours for the same zone; only its first hour asks the technician
    pred["new_alert"] = False
    for i in range(HOURS):
        if pred.alert[i] and not (i > 0 and pred.alert[i - 1] and pred.zone[i - 1] == pred.zone[i]):
            pred.loc[i, "new_alert"] = True
    return bundle, wide, pred, ev


bundle, wide, pred, ev = load_all()
base = bundle["baseline"]
burst_hours = [int(max(0, (s - START).total_seconds() // 3600)) for s in sorted(ev.start_time) if s >= START]
alert_hours = [int(i) for i in pred.index[pred.new_alert]]

ss = st.session_state
ss.setdefault("i", 0)  # index of the hour being shown (0 .. HOURS-1)
ss.setdefault("playing", False)
ss.setdefault("decisions", {})  # alert hour -> "Confirm" / "Dismiss"


def is_right(row, decision):
    """Ground truth check. Confirm is right if a real burst was active in the alert zone in that hour."""
    real = row.zone in row.true_zones
    return real if decision == "Confirm" else (not real)


def zone_card(z, row, alert_zone):
    on = row.supply[z] == 1
    bg = "#d9f2e3" if on else "#e3e3e3"
    border = "4px solid #d62728" if z == alert_zone else "1px solid #888"
    label = "SUPPLY ON" if on else "SUPPLY OFF"
    extra = "<br><b style='color:#d62728'>ALERT: possible burst</b>" if z == alert_zone else "<br>&nbsp;"
    return (f"<div style='background:{bg};border:{border};border-radius:8px;padding:14px;text-align:center'>"
            f"<div style='font-size:20px;font-weight:600'>{z}</div><div>{label}</div>{extra}</div>")


def sensor_chart(sensor, t_end, hours=6):
    """Last few hours of one sensor (hourly mean) vs the normal profile learned on training days."""
    idx = pd.date_range(t_end - pd.Timedelta(hours=hours - 1), t_end, freq="1h")
    hm = wide[sensor].resample("1h").mean()
    z = SZONE[sensor]
    out = []
    for t in idx:
        f = (pred.supply[min(max(int((t - START) / pd.Timedelta(hours=1)), 0), HOURS - 1)].get(z, 1)
             if z in ZONES else None)
        prof, prof_h = base[sensor]
        key = (t.hour, f if f is not None else 0)
        out.append(prof.get(key, prof_h.get(t.hour, np.nan)))
    return pd.DataFrame({"reading": hm.reindex(idx).values, "normal": out}, index=idx)


def alert_panel(i):
    row = pred.iloc[i]
    st.error(f"ALERT: possible burst in **{row.zone}** (confidence {row.conf:.0%})")
    c1, c2 = st.columns([1, 2])
    with c1:
        st.write(f"**Event:** burst  \n**Zone:** {row.zone}  \n**Confidence:** {row.conf:.0%}  \n"
                 f"**Time:** {row.t0 + pd.Timedelta(hours=1):%a %d %b %H:%M}")
        others = {k: v for k, v in row.probs.items() if k != row.zone and v >= 0.05}
        if others:
            st.caption("Other options: " + ", ".join(f"{k} {v:.0%}" for k, v in others.items()))
    with c2:
        # pick the 2 pressure sensors of the zone that deviate most from normal in this hour
        cand = [s for s in SENSORS if SZONE[s] == row.zone and s.startswith("P_")]
        t_end = row.t0
        dev = {}
        for s in cand:
            d = sensor_chart(s, t_end, 1)
            dev[s] = abs(d.reading.iloc[-1] - d.normal.iloc[-1])
        top = sorted(dev, key=lambda s: -(dev[s] if np.isfinite(dev[s]) else 0))[:2]
        cols = st.columns(len(top) or 1)
        for col, s in zip(cols, top):
            col.caption(f"{s} (pressure): reading vs normal, last 6 h")
            col.line_chart(sensor_chart(s, t_end), height=180)
    if i in alert_hours and i not in ss.decisions:
        b1, b2, _ = st.columns([1, 1, 3])
        if b1.button("Confirm burst", type="primary", key=f"c{i}"):
            ss.decisions[i] = "Confirm"
            st.rerun()
        if b2.button("Dismiss", key=f"d{i}"):
            ss.decisions[i] = "Dismiss"
            st.rerun()
    elif i in ss.decisions:
        d = ss.decisions[i]
        (st.success if is_right(row, d) else st.warning)(
            f"You chose **{d}**: {'correct' if is_right(row, d) else 'wrong'} "
            f"(ground truth: {'real burst in ' + row.zone if row.zone in row.true_zones else 'no burst in ' + row.zone + ' this hour'})")


@st.fragment(run_every=1.0)
def replay():
    speed = ss.get("speed", 1)
    i = ss.i
    row = pred.iloc[i]
    pending = i in alert_hours and i not in ss.decisions
    # advance one hour per tick (speed = hours per second); pause automatically at each new alert awaiting a decision
    if ss.playing and not pending and i < HOURS - 1:
        ss.i = i = min(HOURS - 1, i + int(speed))
        row = pred.iloc[i]
        pending = i in alert_hours and i not in ss.decisions
        if pending:
            ss.playing = False
            st.rerun(scope="fragment")
    if i >= HOURS - 1:
        ss.playing = False

    t_show = row.t0 + pd.Timedelta(hours=1)
    st.subheader(f"Replay time: {t_show:%A %d %b %Y, %H:%M}  (hour {i + 1} of {HOURS})")
    st.progress((i + 1) / HOURS)

    alert_zone = row.zone if row.alert else None
    cols = st.columns(4)
    for c, z in zip(cols, ZONES):
        c.markdown(zone_card(z, row, alert_zone), unsafe_allow_html=True)
    st.write("")
    if row.alert:
        alert_panel(i)
    else:
        st.info("No alert this hour: all zones look normal." if i not in alert_hours else "")


def controls():
    c1, c2, c3, c4, c5 = st.columns([1, 1, 1, 1, 2])
    if c1.button("⏸ Pause" if ss.playing else "▶ Play", width='stretch'):
        ss.playing = not ss.playing
        st.rerun()
    if c2.button("⏭ Next burst", width='stretch'):
        nxt = [h for h in burst_hours if h > ss.i - 0]
        ss.i = nxt[0] if nxt else ss.i
        ss.playing = False
        st.rerun()
    if c3.button("⏭ Next alert", width='stretch'):
        nxt = [h for h in alert_hours if h > ss.i]
        ss.i = nxt[0] if nxt else ss.i
        ss.playing = False
        st.rerun()
    if c4.button("⟲ Restart", width='stretch'):
        ss.i, ss.playing, ss.decisions = 0, False, {}
        st.rerun()
    c5.select_slider("Speed (hours per second)", options=[1, 2, 4, 8], key="speed")


def tally():
    st.subheader("Technician decisions")
    if not ss.decisions:
        st.caption("No decisions yet. Confirm or dismiss an alert to start the log.")
        return
    log = []
    for h in sorted(ss.decisions):
        r = pred.iloc[h]
        d = ss.decisions[h]
        log.append({"time": f"{r.t0 + pd.Timedelta(hours=1):%d %b %H:%M}", "zone": r.zone,
                    "confidence": f"{r.conf:.0%}", "decision": d,
                    "real burst?": "yes" if r.zone in r.true_zones else "no",
                    "result": "right" if is_right(r, d) else "wrong"})
    df = pd.DataFrame(log)
    n_right = int((df.result == "right").sum())
    a, b, c = st.columns(3)
    a.metric("Decisions", len(df))
    b.metric("Right", n_right)
    c.metric("Accuracy", f"{n_right / len(df):.0%}")
    st.dataframe(df, hide_index=True, width='stretch')


def results_tab():
    st.caption("Read from eval/outputs/ (Section 4). Simulated Kigali-based network, test days only: "
               "feasibility under Kigali-like conditions, not validation on WASAC's live network.")
    m = pd.read_csv(EVAL / "table_main.csv")
    rf = m[m.model.str.contains("Random Forest")].set_index("condition")
    th = m[m.model.str.contains("threshold")].set_index("condition")
    for cond, title in [("A_steady", "Steady supply"), ("A_rationing", "Rationing (all bursts)"),
                        ("A_rationing_visible", "Rationing (only bursts whose zone had water)")]:
        if cond in rf.index:
            st.markdown(f"**{title}**")
            c = st.columns(5)
            c[0].metric("RF F1", f"{rf.loc[cond, 'f1']:.2f}", f"threshold alarm {th.loc[cond, 'f1']:.2f}", delta_color="off")
            c[1].metric("RF recall", f"{rf.loc[cond, 'recall']:.0%}")
            c[2].metric("RF precision", f"{rf.loc[cond, 'precision']:.0%}")
            c[3].metric("False-alarm h/day", f"{rf.loc[cond, 'false_alarms_per_day']:.2f}",
                        f"threshold alarm {th.loc[cond, 'false_alarms_per_day']:.2f}", delta_color="off")
            c[4].metric("Median h to detect", f"{rf.loc[cond, 'median_hours_to_detect']:.1f}")
    st.caption("About 37% of rationing bursts happen while their zone is switched off and leave no signal, "
               "so we show both rationing numbers (see the README in eval/outputs).")
    st.dataframe(m.round(2), hide_index=True, width='stretch')
    for f, cap in [("fig_model_comparison.png", "Model comparison"), ("fig_steady_vs_rationing.png", "Steady vs rationing")]:
        if (EVAL / f).exists():
            st.image(str(EVAL / f), caption=cap)


st.title("AmaziWatch: burst alerts for Kigali zones")
st.caption("Simulated Kigali-based network (replay of test days, rationing schedule on). "
           "Random Forest from Section 4. Feasibility under Kigali-like conditions, not validated on WASAC's live network.")
tab1, tab2 = st.tabs(["Live replay", "Results"])
with tab1:
    controls()
    replay()
    tally()
with tab2:
    results_tab()
