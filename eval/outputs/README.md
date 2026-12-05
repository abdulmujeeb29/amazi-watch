# Section 4 results: headline numbers

**All numbers come from a simulated, Kigali-based network and 200 test days (dataset A) or 120 test days (dataset B). They show feasibility under Kigali-like conditions, not validation on WASAC's live network.**

Observed (WASAC/JICA): rationing days, leak counts, report-to-repair time. Assumed (ours): burst sizes and rate, sensor noise, which schedule drives which zone, simplified pipes. See `docs/kigali_simulation.md`.

## In plain English
- **Steady supply:** the Random Forest raises an alarm in 74% of burst hours (precision 85%, F1 0.79), with 0.86 false-alarm hours per day. It names the right zone in 91% of detected burst hours. The fixed-threshold alarm gets F1 0.33 with 6.31 false-alarm hours per day.
- **Rationing:** the Random Forest keeps F1 0.48 (recall 34%) and 0.57 false-alarm hours per day. The fixed threshold goes to F1 0.35 with 7.33 false-alarm hours per day, because zones switching on and off look like bursts to it.
- **Hidden bursts:** a burst in a zone that is switched off leaves no signal. If we count only hours when the burst's zone had water, Random Forest recall under rationing is 69% (F1 0.73).
- **Time to detect:** median 0.9 h after the burst starts (steady) and 1.1 h (rationing), for found bursts. WASAC's median from report to repair is 6.2 h (aggregate; not like-for-like, see `table_hours_vs_wasac.md`).
- **Unseen locations:** event recall 93% on nodes that never burst in training (steady), against 87% on seen ones.
- **Second rationing week (dataset B):** Random Forest F1 0.46 (recall 32%, 0.47 false-alarm hours per day), tested on a schedule week it never saw.
- **Small vs large leaks (steady):** the Random Forest finds 85% of small and 100% of large leaks.

## How it was done
- 1-hour windows of the 15-minute readings, features from the past only (see `features/build_features.py`). A window is labelled with a burst's zone if the burst is active for at least 30 of its 60 minutes, otherwise `none`.
- Train / validation / test = the day blocks set in Section 3 (120 / 30 / 200 days). `features/check_splits.py` checks there is no leakage (passes).
- One model per type, trained on dataset A train days of both supply modes (the rationing schedule is a feature). Settings picked on validation days only (`table_settings.md`). Training leaves out burst hours whose zone was switched off (no signal). Test hours keep every burst.
- The test set was used once, for these numbers.

## Files
`metrics.csv` (model x condition x metric); tables as CSV + Markdown: `table_main`, `table_per_zone`, `table_rationing_and_burst`, `table_unseen_locations`, `table_small_vs_large`, `table_hours_vs_wasac`, `table_rf_top10_features`, `table_part1_vs_part2`, `table_settings`; `rf_misses.md`; confusion matrices `confusion_rf_*.csv`; figures `fig_model_comparison.png`, `fig_steady_vs_rationing.png`, `fig_per_zone.png`, `fig_confusion_rf.png`.
Conditions: `A_steady`, `A_rationing` (all bursts), `A_rationing_visible` (burst zone on), `B_*` (second rationing week, dataset B).
