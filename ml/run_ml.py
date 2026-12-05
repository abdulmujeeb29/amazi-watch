"""Part 2, Steps 4-5: features, models, metrics. Reads data/simulated/ (never re-simulates). Fast (about a minute).

Everything is SIMULATED (Kigali-based network). Results are feasibility under Kigali-like conditions, not
validation on WASAC's live network. Test days are used once, for the final numbers. Settings are picked on val.
"""
import sys
import warnings
from pathlib import Path

import joblib
import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from features.build_features import ZONES, SZONE, SENSORS, build_all  # noqa: E402

warnings.filterwarnings("ignore")
SEED = 20260
OUT = ROOT / "eval" / "outputs"
OUT.mkdir(parents=True, exist_ok=True)
(ROOT / "models").mkdir(exist_ok=True)
FEAT = ROOT / "data" / "features"
FEAT.mkdir(parents=True, exist_ok=True)
WASAC_MEDIAN_H = 6.2  # aggregate only: median report-to-repair time (WASAC, observed)
np.random.seed(SEED)

# ---------------------------------------------------------------- 1-3. features, labels, splits
data, evw, evs, base = build_all()
for r, X in data.items():
    sup = np.column_stack([X[f"sup_{z}"] for z in ZONES])
    zi = X.label.map({z: i for i, z in enumerate(ZONES)})
    on = np.where(zi.isna(), 1, sup[np.arange(len(X)), zi.fillna(0).astype(int)])
    X["visible"] = on.astype(bool)  # burst zone supplied in that window (otherwise a burst leaves no signal)
    X.to_csv(FEAT / f"windows_{r}.csv.gz")  # feature tables (git-ignored)
NONFEAT = ["date", "split", "event_id", "label", "visible"]
FEATS = [c for c in data["A_steady"].columns if c not in NONFEAT]
CLASSES = ["none"] + ZONES

tr = pd.concat([data[r][data[r].split == "train"] for r in ("A_steady", "A_rationing")])
va = pd.concat([data[r][data[r].split == "val"] for r in ("A_steady", "A_rationing")])
tr = tr[tr.visible]  # [assumed] train only on bursts that can be seen; unseeable ones are label noise
va = va[va.visible]
print(f"train windows {len(tr)}, val windows {len(va)}")

# ---------------------------------------------------------------- 4. models (settings picked on val only)
def det_f1(y, p):
    return f1_score(y != "none", p != "none", zero_division=0)


def macro_f1(y, p):
    return f1_score(y, p, labels=CLASSES, average="macro", zero_division=0)


# fixed-threshold alarm: alarm if the biggest one-hour pressure drop exceeds thr; zone = zone of that sensor
PCOLS = [f"d1_{s}" for s in SENSORS if s.startswith("P_")]
PZONE = np.array([SZONE[c[3:]] for c in PCOLS])


def thr_predict(X, thr):
    drop = -X[PCOLS].values
    j = drop.argmax(axis=1)
    return np.where(drop.max(axis=1) > thr, PZONE[j], "none")


grid = np.unique(np.quantile(-va[PCOLS].min(axis=1).values, np.linspace(0.5, 0.999, 40)))
best_thr = max(grid, key=lambda t: det_f1(va.label, thr_predict(va, t)))
print("threshold (m of pressure drop per hour):", round(float(best_thr), 3))


def pick(make, params, name):
    best, bs = None, -1
    for p in params:
        m = make(p).fit(tr[FEATS], tr.label)
        s = macro_f1(va.label, m.predict(va[FEATS]))
        print(f"  {name} {p}: val macro-F1 {s:.3f}")
        if s > bs:
            best, bs, bp = m, s, p
    print(f"  -> {name} picks {bp}")
    return best, bp


lr, lr_p = pick(lambda C: make_pipeline(StandardScaler(), LogisticRegression(C=C, max_iter=2000, class_weight="balanced")),
                [0.01, 0.1, 1.0], "logreg C")
dt, dt_p = pick(lambda d: DecisionTreeClassifier(max_depth=d, min_samples_leaf=5, class_weight="balanced", random_state=SEED),
                [3, 5, 8, 12], "tree depth")
rf, rf_p = pick(lambda m: RandomForestClassifier(n_estimators=200, min_samples_leaf=m, max_features="sqrt",
                                                 class_weight="balanced_subsample", n_jobs=-1, random_state=SEED),
                [3, 10, 30], "forest min_samples_leaf")
joblib.dump({"model": rf, "feature_cols": FEATS, "baseline": base, "zones": ZONES, "seed": SEED,
             "note": "trained on simulated Kigali-based data (train days of dataset A, steady + rationing)"},
            ROOT / "models" / "rf_burst_zone.joblib", compress=3)

MODELS = {
    "Fixed threshold": lambda X: thr_predict(X, best_thr),
    "Logistic regression": lambda X: lr.predict(X[FEATS]),
    "Decision tree": lambda X: dt.predict(X[FEATS]),
    "Random Forest": lambda X: rf.predict(X[FEATS]),
}
settings = pd.DataFrame([
    ("Fixed threshold", "pressure drop per hour (m)", round(float(best_thr), 3)), ("Logistic regression", "C", lr_p),
    ("Decision tree", "max_depth", dt_p), ("Random Forest", "min_samples_leaf (200 trees, balanced_subsample)", rf_p)],
    columns=["model", "setting picked on validation", "value"])

# ---------------------------------------------------------------- 5. evaluation on TEST days
RUNS = ["A_steady", "A_rationing", "B_steady", "B_rationing"]
TEST = {r: data[r][data[r].split == "test"] for r in RUNS}
PRED = {(m, r): pd.Series(f(TEST[r]), index=TEST[r].index) for m, f in MODELS.items() for r in RUNS}
CONDS = [(r, False) for r in RUNS] + [(r, True) for r in ("A_rationing", "B_rationing")]
cname = lambda r, v: r + ("_visible" if v else "")


def event_table(r, pred, visible_only=False):
    """One row per test event: detected? hours from burst start to the first alarm, zone right at first alarm."""
    T = TEST[r]
    ev = evs[r][evs[r].split == "test"]
    w = evw[r]
    w = w[w.event_id.isin(ev.event_id) & w.window.isin(T.index)]
    rows = []
    for e in ev.itertuples():
        ww = w[w.event_id == e.event_id].window
        if visible_only:
            ww = ww[T.loc[ww, f"sup_{e.zone}"].values == 1]
        if len(ww) == 0:
            continue
        al = pred.loc[ww]
        al = al[al != "none"]
        det = len(al) > 0
        hrs = ((al.index[0] + pd.Timedelta("1h")) - pd.Timestamp(e.start_time)).total_seconds() / 3600 if det else np.nan
        rows.append(dict(event_id=e.event_id, zone=e.zone, size_class=e.size_class, unseen=bool(e.unseen_location),
                         overlaps_switch=bool(e.overlaps_switch), never_supplied=e.hours_zone_supplied == 0,
                         leak_flow=e.mean_leak_flow_m3h, duration_h=e.duration_h, detected=det, hours=hrs,
                         zone_ok=bool(det and al.iloc[0] == e.zone)))
    return pd.DataFrame(rows)


def win_metrics(T, p):
    yb, pb = T.label != "none", p != "none"
    tp, fp = int((yb & pb).sum()), int((~yb & pb).sum())
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / yb.sum() if yb.sum() else np.nan
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    det = yb & pb
    return dict(precision=prec, recall=rec, f1=f1, false_alarms_per_day=fp / T.date.nunique(),
                false_alarm_rate=fp / (~yb).sum(), zone_accuracy=(p[det] == T.label[det]).mean() if det.any() else np.nan,
                zone_accuracy_all_burst_windows=(p[yb] == T.label[yb]).mean())


rows, EVT = [], {}
for m in MODELS:
    for r, v in CONDS:
        T, p = TEST[r], PRED[(m, r)]
        if v:
            keep = T.visible.values
            T, p = T[keep], p[keep]
        d = win_metrics(T, p)
        et = event_table(r, PRED[(m, r)], v)
        EVT[(m, cname(r, v))] = et
        d.update(n_test_days=T.date.nunique(), n_events=len(et), n_burst_windows=int((T.label != "none").sum()),
                 event_recall=et.detected.mean(), median_hours_to_detect=et.hours.median(),
                 zone_correct_at_first_alarm=et.zone_ok.sum() / max(et.detected.sum(), 1))
        for k, val in d.items():
            rows.append((m, cname(r, v), k, val))
metrics = pd.DataFrame(rows, columns=["model", "condition", "metric", "value"])
metrics.to_csv(OUT / "metrics.csv", index=False)
M = metrics.pivot_table(index=["model", "condition"], columns="metric", values="value", sort=False)


def md(df, path, title, note="", floatfmt=3):
    df = df.copy()
    for c in df.columns:
        if df[c].dtype.kind == "f":
            df[c] = df[c].round(floatfmt)
    head = "| " + " | ".join(map(str, df.columns)) + " |\n|" + "---|" * len(df.columns) + "\n"
    body = "".join("| " + " | ".join("" if (isinstance(x, float) and np.isnan(x)) else str(x) for x in r) + " |\n"
                   for r in df.itertuples(index=False))
    Path(path).write_text(f"# {title}\n\n{note}\n\n{head}{body}")


def save(df, name, title, note="", floatfmt=3):
    df.to_csv(OUT / f"{name}.csv", index=False)
    md(df, OUT / f"{name}.md", title, note, floatfmt)


SIMNOTE = "Simulated Kigali-based network, test days only. Feasibility under Kigali-like conditions, not validation on WASAC's live network."
Mf = M.reset_index()
main_cols = ["model", "condition", "precision", "recall", "f1", "false_alarms_per_day", "zone_accuracy", "median_hours_to_detect",
             "event_recall", "n_test_days", "n_events"]
save(Mf[main_cols], "table_main", "Main results (test days)",
     SIMNOTE + " Window metrics: one window = one hour. `false_alarms_per_day` = alarm hours with no burst active, per day. "
     "`zone_accuracy` = right zone among burst hours that raised an alarm. `event_recall` = bursts with at least one alarm hour; "
     "`median_hours_to_detect` = hours from burst start to the end of the first alarm hour. "
     "`_visible` rows leave out burst hours where the burst's zone was switched off (no signal possible).")
save(settings, "table_settings", "Settings picked on validation days only")

# --- per zone
zr = []
for m in MODELS:
    for r, v in CONDS:
        c = cname(r, v)
        T, p, et = TEST[r], PRED[(m, r)], EVT[(m, c)]
        if v:
            keep = T.visible.values
            T, p = T[keep], p[keep]
        for z in ZONES:
            e = et[et.zone == z]
            bz = T.label == z
            pz = p == z
            zr.append((m, c, z, len(e), e.detected.mean(), (p[bz] != "none").mean(), (p[bz] == z).mean(),
                       (T.label[pz] == z).mean() if pz.any() else np.nan, e.hours.median()))
zone_t = pd.DataFrame(zr, columns=["model", "condition", "zone", "n_events", "event_recall", "window_recall",
                                   "window_zone_recall", "zone_precision", "median_hours_to_detect"])
save(zone_t, "table_per_zone", "Per zone", SIMNOTE + " `window_zone_recall` = burst hours given exactly the right zone; `zone_precision` = of hours flagged as this zone, share that really were.")

# --- rationing + burst together (A and B rationing runs)
cat_rows = []
for m in MODELS:
    for r in ("A_rationing", "B_rationing"):
        T, p = TEST[r], PRED[(m, r)]
        zi = T.label.map({z: i for i, z in enumerate(ZONES)})
        yest = T.copy()
        # state of the burst zone today and yesterday (schedule switches at 00:00)
        today = np.array([T[f"sup_{z}"].iloc[i] if isinstance(z, str) and z in ZONES else 1 for i, z in enumerate(T.label)])
        allsup = T[[f"sup_{z}" for z in ZONES]]
        prev = {z: T[f"sup_{z}"].shift(24).fillna(1).values for z in ZONES}
        prevz = np.array([prev[z][i] if z in ZONES else 1 for i, z in enumerate(T.label)])
        other_off = np.array([(allsup.iloc[i].drop(f"sup_{z}") == 0).any() if z in ZONES else False for i, z in enumerate(T.label)])
        hr = T.hour.values
        cat = np.select([T.label == "none", today == 0, (today == 1) & (prevz == 0) & (hr < 3), other_off],
                        ["no burst", "burst zone off (invisible)", "burst zone just switched on (first 3 h)",
                         "burst zone on, another zone off"], "burst zone on, all zones on")
        for c in sorted(set(cat) - {"no burst"}):
            k = cat == c
            cat_rows.append((m, r, c, int(k.sum()), (p[k] != "none").mean(), (p[k] == T.label[k]).mean()))
        k = cat == "no burst"
        cat_rows.append((m, r, "no burst (false-alarm rate)", int(k.sum()), (p[k] != "none").mean(), np.nan))
cat_t = pd.DataFrame(cat_rows, columns=["model", "condition", "situation", "n_hours", "alarm_share", "right_zone_share"])
save(cat_t, "table_rationing_and_burst", "Rationing and a burst together",
     SIMNOTE + " Share of hours with an alarm, and with the right zone, by situation. In rationing runs the schedule switches at 00:00.")

# --- unseen vs seen locations, small vs large leaks (event level)
def by_event(col, name, labels):
    out = []
    for (m, c), et in EVT.items():
        for key, g in et.groupby(col):
            out.append((m, c, labels[key], len(g), g.detected.mean(), g.hours.median(), g.zone_ok.sum() / max(g.detected.sum(), 1)))
    return pd.DataFrame(out, columns=["model", "condition", name, "n_events", "event_recall", "median_hours_to_detect",
                                      "zone_correct_at_first_alarm"])


save(by_event("unseen", "location", {False: "seen in training", True: "unseen location"}), "table_unseen_locations",
     "Unseen burst locations", SIMNOTE + " Unseen = nodes that never burst in train or val.")
size_t = by_event("size_class", "size", {"small": "small leak (0.05-1 cm2)", "large": "large leak (3-12 cm2)"})
save(size_t, "table_small_vs_large", "Small vs large leaks", SIMNOTE + " Taken from the existing test events, no new simulation.")

# --- hours to detect vs WASAC median
hrs = []
for (m, c), et in EVT.items():
    d = et[et.detected]
    hrs.append((m, c, len(et), et.detected.mean(), d.hours.median(), (d.hours <= 1).mean() if len(d) else np.nan,
                (et.detected & (et.hours <= WASAC_MEDIAN_H)).mean(), WASAC_MEDIAN_H))
hrs_t = pd.DataFrame(hrs, columns=["model", "condition", "n_events", "event_recall", "median_hours_to_detect",
                                   "share_of_detected_within_1h", "share_of_all_events_detected_within_6.2h", "wasac_median_report_to_repair_h"])
save(hrs_t, "table_hours_vs_wasac", "Hours to detect vs WASAC report-to-repair time",
     SIMNOTE + " WASAC's 6.2 h is the median time from a leak report to its repair (observed, aggregate only). It is not the time from burst to report, "
     "so this is a rough yardstick, not a like-for-like comparison.")

# --- Random Forest: top features, confusion matrices, misses
imp = pd.Series(rf.feature_importances_, index=FEATS).sort_values(ascending=False).head(10)
top = pd.DataFrame({"rank": range(1, 11), "feature": imp.index, "importance": imp.values})
save(top, "table_rf_top10_features", "Random Forest: top 10 features",
     "Impurity importance on the training data. Prefix: mean_/min_ = hour mean/min, d1_ = change from the previous hour, "
     "dev_ = difference from the training-day median for that hour, nb_ = difference from the zone's other sensors, zdev_ = zone average deviation.")
conf = {}
for r in ("A_steady", "A_rationing"):
    T, p = TEST[r], PRED[("Random Forest", r)]
    conf[r] = pd.crosstab(T.label, p).reindex(index=CLASSES, columns=CLASSES, fill_value=0)
    conf[r].reset_index().rename(columns={"label": "true \\ predicted"}).to_csv(OUT / f"confusion_rf_{r}.csv", index=False)

# --- Part 1 vs Part 2 table (Part 1 numbers copied from README Part 1; 50 test days, L-Town)
p1 = {("Fixed threshold", "A_steady"): (55, 17, 47, 3.1), ("Fixed threshold", "A_rationing"): (65, 46, 22, 2.0),
      ("Random Forest", "A_steady"): (91, 0.4, 86, 0.5), ("Random Forest", "A_rationing"): (85, 2.0, 86, 0.7)}
pr = []
for (m, c), (d1, f1_, z1, h1) in p1.items():
    g = M.loc[(m, c)]
    pr.append((m, "steady" if "steady" in c else "rationing", f"{d1}%", f"{100*g.recall:.0f}%", f"{f1_}%", f"{100*g.false_alarm_rate:.1f}%",
               f"{z1}%", f"{100*g.zone_accuracy:.0f}%", h1, round(g.median_hours_to_detect, 1)))
p12 = pd.DataFrame(pr, columns=["model", "supply", "Part 1 detection", "Part 2 detection", "Part 1 false alarms",
                                "Part 2 false alarms", "Part 1 zone accuracy", "Part 2 zone accuracy", "Part 1 hours to detect",
                                "Part 2 hours to detect"])
save(p12, "table_part1_vs_part2", "Part 1 (L-Town) vs Part 2 (Kigali-based)",
     "Part 1: README Part 1, 50 test days, 4 made-up zones, bursts of 4-15 L/s. Part 2: 200 test days, dataset A, bursts include small leaks. "
     "Detection = share of burst hours with an alarm. False alarms = share of no-burst hours with an alarm (Part 1 may have defined this slightly differently). "
     "Part 2 hours = median per event; Part 1 definition may differ. The two are different networks and tests, so compare the pattern, not the exact numbers. "
     "Part 2 rationing numbers include bursts hidden by a switched-off zone.")

# --- what the Random Forest misses and why
rfs, rfr = EVT[("Random Forest", "A_steady")], EVT[("Random Forest", "A_rationing")]
rfrv = EVT[("Random Forest", "A_rationing_visible")]
miss = rfs[~rfs.detected]
lines = []
lines.append(f"Steady supply: the Random Forest finds {rfs.detected.mean():.0%} of the {len(rfs)} test bursts. "
             f"It finds {rfs[rfs.size_class=='large'].detected.mean():.0%} of large leaks but {rfs[rfs.size_class=='small'].detected.mean():.0%} of small ones.")
if len(miss):
    lines.append(f"The {len(miss)} missed bursts have a median leak flow of {miss.leak_flow.median():.1f} m3/h against "
                 f"{rfs[rfs.detected].leak_flow.median():.1f} m3/h for the found ones, and last {miss.duration_h.median():.1f} h against "
                 f"{rfs[rfs.detected].duration_h.median():.1f} h. Small and short leaks sit inside the normal hour-to-hour noise of the block meters.")
lines.append(f"Rationing: {rfr.detected.mean():.0%} of bursts are found overall, but {rfr.never_supplied.mean():.0%} of events happen in a zone that was off "
             f"for their whole life and leave no signal, so nobody could find them from sensors. Among bursts that were visible at some hour, the Random Forest finds {rfrv.detected.mean():.0%}.")
tn = TEST["A_rationing"]
fa = (PRED[("Random Forest", "A_rationing")] != "none") & (tn.label == "none")
if fa.sum():
    fw = fa[fa].index
    ew = evw["A_rationing"]
    touch = fw.isin(ew.window)  # first/last hour of a burst, active for under 30 min of the hour
    ends = pd.to_datetime(evs["A_rationing"].end_time)
    after = np.array([((w - ends >= pd.Timedelta(0)) & (w - ends < pd.Timedelta("3h"))).any() for w in fw])
    sw = np.array(tn.loc[fw, "hour"] <= 2)
    lines.append(f"False alarms in rationing runs: {fa.sum()} alarm hours in {tn.date.nunique()} days. {touch.mean():.0%} are in the first or last hour of a burst "
                 f"(burst active for under 30 min, so labelled 'none'), {(after & ~touch).mean():.0%} more are within 3 h after a burst ended, "
                 f"and {sw.mean():.0%} fall in the first 3 hours of a day (zones switching).")
cm = conf["A_steady"].loc[ZONES, CLASSES]
zrf = zone_t[(zone_t.model == "Random Forest") & (zone_t.condition == "A_steady")].set_index("zone")
zw = zrf.window_zone_recall.idxmin()
wrong = cm.loc[zw].drop([zw, "none"])
lines.append(f"Zone mix-ups in steady supply: the weakest zone is {zw} (right zone in {zrf.window_zone_recall.min():.0%} of its burst hours); "
             f"of its {cm.loc[zw].sum()} burst hours, {cm.loc[zw, 'none']} got no alarm and {wrong.max()} were named '{wrong.idxmax()}'.")
lines.append("Caveat: block meters in the simulation see a burst strongly (simplified 3-node blocks). Real networks will be harder.")
(OUT / "rf_misses.md").write_text("# What the Random Forest misses and why\n\n" + SIMNOTE + "\n\n" + "\n".join(f"- {l}" for l in lines) + "\n")

# ---------------------------------------------------------------- 6. figures
plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False})
C1, C2, C3 = "#2a6f97", "#e07a1f", "#8a8a8a"
names = list(MODELS)


def g(m, c, k):
    return M.loc[(m, c), k]


fig, ax = plt.subplots(1, 3, figsize=(13, 4))
for a, (k, t, sc) in zip(ax, [("f1", "Burst detection F1 (higher is better)", 1), ("false_alarms_per_day", "False alarm hours per day (lower is better)", 1),
                              ("zone_accuracy", "Right zone, among detected (higher is better)", 1)]):
    x = np.arange(len(names))
    for i, (c, col, lab) in enumerate([("A_steady", C1, "Steady supply"), ("A_rationing", C2, "Rationing")]):
        v = [g(m, c, k) for m in names]
        b = a.bar(x + (i - .5) * .38, v, .38, color=col, label=lab)
        a.bar_label(b, fmt="%.2f", fontsize=8)
    a.set_xticks(x, [n.replace(" ", "\n") for n in names], fontsize=9)
    a.set_title(t, fontsize=10)
ax[0].legend(frameon=False)
fig.suptitle("Model comparison on 200 test days (simulated Kigali-based network)", y=1.02)
fig.tight_layout(); fig.savefig(OUT / "fig_model_comparison.png", dpi=160, bbox_inches="tight"); plt.close(fig)

fig, ax = plt.subplots(figsize=(8.5, 4))
cs = [("A_steady", "A steady"), ("A_rationing", "A rationing\n(all bursts)"), ("A_rationing_visible", "A rationing\n(zone on)"),
      ("B_rationing", "B rationing\n(other week)"), ("B_rationing_visible", "B rationing\n(zone on)")]
for i, (k, lab, col) in enumerate([("precision", "Precision", C3), ("recall", "Recall", C1), ("f1", "F1", C2)]):
    v = [g("Random Forest", c, k) for c, _ in cs]
    b = ax.bar(np.arange(len(cs)) + (i - 1) * .27, v, .27, color=col, label=lab); ax.bar_label(b, fmt="%.2f", fontsize=8)
ax.set_xticks(range(len(cs)), [l for _, l in cs], fontsize=9); ax.set_ylim(0, 1.1); ax.legend(frameon=False, ncol=3)
ax.set_title("Random Forest: steady supply vs rationing (simulated)")
fig.tight_layout(); fig.savefig(OUT / "fig_steady_vs_rationing.png", dpi=160); plt.close(fig)

fig, ax = plt.subplots(figsize=(8, 4))
for i, (c, col, lab) in enumerate([("A_steady", C1, "Steady supply"), ("A_rationing", C2, "Rationing (all bursts)")]):
    d = zone_t[(zone_t.model == "Random Forest") & (zone_t.condition == c)].set_index("zone").loc[ZONES]
    b = ax.bar(np.arange(4) + (i - .5) * .38, d.event_recall, .38, color=col, label=lab); ax.bar_label(b, fmt="%.2f", fontsize=8)
ax.set_xticks(range(4), ZONES); ax.set_ylim(0, 1.1); ax.set_ylabel("Share of bursts found"); ax.legend(frameon=False)
ax.set_title("Random Forest: bursts found per zone (simulated)")
fig.tight_layout(); fig.savefig(OUT / "fig_per_zone.png", dpi=160); plt.close(fig)

fig, ax = plt.subplots(1, 2, figsize=(11, 4.6))
for a, r, t in zip(ax, ("A_steady", "A_rationing"), ("Steady supply", "Rationing")):
    cm = conf[r].values
    a.imshow(cm / cm.sum(1, keepdims=True), cmap="Blues", vmin=0, vmax=1)
    for i in range(5):
        for j in range(5):
            a.text(j, i, cm[i, j], ha="center", va="center", color="white" if cm[i, j] / cm[i].sum() > .5 else "black", fontsize=9)
    a.set_xticks(range(5), ["no burst"] + [z.split("/")[0] for z in ZONES], rotation=30, fontsize=9)
    a.set_yticks(range(5), ["no burst"] + [z.split("/")[0] for z in ZONES], fontsize=9)
    a.set_xlabel("Predicted"); a.set_ylabel("True (hours)"); a.set_title(f"Random Forest, {t}")
fig.tight_layout(); fig.savefig(OUT / "fig_confusion_rf.png", dpi=160); plt.close(fig)

# ---------------------------------------------------------------- README with headline numbers
R = lambda m, c, k: M.loc[(m, c), k]
rf_, th_ = "Random Forest", "Fixed threshold"
H = [
    "# Section 4 results: headline numbers",
    "",
    "**All numbers come from a simulated, Kigali-based network and 200 test days (dataset A) or 120 test days (dataset B). "
    "They show feasibility under Kigali-like conditions, not validation on WASAC's live network.**",
    "",
    "Observed (WASAC/JICA): rationing days, leak counts, report-to-repair time. Assumed (ours): burst sizes and rate, sensor noise, "
    "which schedule drives which zone, simplified pipes. See `docs/kigali_simulation.md`.",
    "",
    "## In plain English",
    f"- **Steady supply:** the Random Forest raises an alarm in {100*R(rf_,'A_steady','recall'):.0f}% of burst hours (precision {100*R(rf_,'A_steady','precision'):.0f}%, "
    f"F1 {R(rf_,'A_steady','f1'):.2f}), with {R(rf_,'A_steady','false_alarms_per_day'):.2f} false-alarm hours per day. It names the right zone in "
    f"{100*R(rf_,'A_steady','zone_accuracy'):.0f}% of detected burst hours. The fixed-threshold alarm gets F1 {R(th_,'A_steady','f1'):.2f} with "
    f"{R(th_,'A_steady','false_alarms_per_day'):.2f} false-alarm hours per day.",
    f"- **Rationing:** the Random Forest keeps F1 {R(rf_,'A_rationing','f1'):.2f} (recall {100*R(rf_,'A_rationing','recall'):.0f}%) and "
    f"{R(rf_,'A_rationing','false_alarms_per_day'):.2f} false-alarm hours per day. The fixed threshold goes to F1 {R(th_,'A_rationing','f1'):.2f} with "
    f"{R(th_,'A_rationing','false_alarms_per_day'):.2f} false-alarm hours per day, because zones switching on and off look like bursts to it.",
    f"- **Hidden bursts:** a burst in a zone that is switched off leaves no signal. If we count only hours when the burst's zone had water, "
    f"Random Forest recall under rationing is {100*R(rf_,'A_rationing_visible','recall'):.0f}% (F1 {R(rf_,'A_rationing_visible','f1'):.2f}).",
    f"- **Time to detect:** median {R(rf_,'A_steady','median_hours_to_detect'):.1f} h after the burst starts (steady) and "
    f"{R(rf_,'A_rationing','median_hours_to_detect'):.1f} h (rationing), for found bursts. WASAC's median from report to repair is {WASAC_MEDIAN_H} h "
    "(aggregate; not like-for-like, see `table_hours_vs_wasac.md`).",
    f"- **Unseen locations:** event recall {100*by_event('unseen','l',{False:0,True:1}).query('model==@rf_ and condition==\"A_steady\" and l==1').event_recall.iloc[0]:.0f}% "
    f"on nodes that never burst in training (steady), against "
    f"{100*by_event('unseen','l',{False:0,True:1}).query('model==@rf_ and condition==\"A_steady\" and l==0').event_recall.iloc[0]:.0f}% on seen ones.",
    f"- **Second rationing week (dataset B):** Random Forest F1 {R(rf_,'B_rationing','f1'):.2f} (recall {100*R(rf_,'B_rationing','recall'):.0f}%, "
    f"{R(rf_,'B_rationing','false_alarms_per_day'):.2f} false-alarm hours per day), tested on a schedule week it never saw.",
    f"- **Small vs large leaks (steady):** the Random Forest finds {100*size_t.query('model==@rf_ and condition==\"A_steady\" and size.str.startswith(\"small\")').event_recall.iloc[0]:.0f}% of small and "
    f"{100*size_t.query('model==@rf_ and condition==\"A_steady\" and size.str.startswith(\"large\")').event_recall.iloc[0]:.0f}% of large leaks.",
    "",
    "## How it was done",
    "- 1-hour windows of the 15-minute readings, features from the past only (see `features/build_features.py`). A window is labelled with a burst's zone if the burst is active for at least 30 of its 60 minutes, otherwise `none`.",
    "- Train / validation / test = the day blocks set in Section 3 (120 / 30 / 200 days). `features/check_splits.py` checks there is no leakage (passes).",
    "- One model per type, trained on dataset A train days of both supply modes (the rationing schedule is a feature). Settings picked on validation days only (`table_settings.md`). "
    "Training leaves out burst hours whose zone was switched off (no signal). Test hours keep every burst.",
    "- The test set was used once, for these numbers.",
    "",
    "## Files",
    "`metrics.csv` (model x condition x metric); tables as CSV + Markdown: `table_main`, `table_per_zone`, `table_rationing_and_burst`, `table_unseen_locations`, "
    "`table_small_vs_large`, `table_hours_vs_wasac`, `table_rf_top10_features`, `table_part1_vs_part2`, `table_settings`; `rf_misses.md`; confusion matrices `confusion_rf_*.csv`; "
    "figures `fig_model_comparison.png`, `fig_steady_vs_rationing.png`, `fig_per_zone.png`, `fig_confusion_rf.png`.",
    "Conditions: `A_steady`, `A_rationing` (all bursts), `A_rationing_visible` (burst zone on), `B_*` (second rationing week, dataset B).",
]
(OUT / "README.md").write_text("\n".join(H) + "\n")
print("done")
