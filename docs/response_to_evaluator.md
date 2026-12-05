# Response to the midterm feedback

All numbers below are from `eval/outputs/` (simulated, Kigali-based network, test days). They show feasibility under Kigali-like conditions, not a test on WASAC's live network.

| Feedback point | What we did | Where to see it |
|---|---|---|
| **How close is this to Kigali?** | Replaced L-Town with a network built from the JICA Ntora–Remera survey (reservoirs, trunks, 24 blocks, 22 meter spots, real heights). It matches JICA's pressures to within 0.2–0.8 bar. We list what we simplified. | `docs/kigali_network.md`, `docs/kigali_network.png`, `docs/kigali_simulation.md` |
| **More and more varied bursts** | Dataset A has 155 test bursts (dataset B 100): small (0.05–1 cm²) and large (3–12 cm²), in all four zones, at any hour. Bursts can end before midnight. | `table_small_vs_large.md`; RF finds 85% small and 100% large leaks (steady) |
| **Test on a different rationing week** | Dataset B uses another WASAC rationing week, for testing only. RF F1 is 0.76 steady and 0.46 rationing, 0.72 counting only bursts whose zone had water (A: 0.79, 0.48 and 0.73). | `table_main.md` (B_ rows) |
| **Simpler AI models** | Added logistic regression and a single decision tree. Steady F1: logistic 0.61, tree 0.68, RF 0.79. Rationing F1: 0.48, 0.52, 0.48. The tree and the RF are close under rationing, but the RF has fewer false alarms (0.58 vs 1.82 h/day: tree, and 3.89: logistic). | `table_main.md`, `fig_model_comparison.png` |
| **More metrics** (precision, recall, F1, false alarms, time to detect, zone accuracy) | All six, for every model and condition. | `table_main.md`, `metrics.csv` |
| **Results per zone** | One row per model, zone and condition. | `table_per_zone.md`, `fig_per_zone.png` |
| **Rationing and a burst at the same time** | Split by situation: zone just switched on, zone off, zone on while another is off. A burst in a switched-off zone leaves no signal (RF alarm share 3%); right after switch-on it is 83%. About 37% of rationing bursts happen while their zone is off, so we report both: RF F1 0.48 on all bursts and 0.73 on bursts whose zone had water (threshold 0.35 and 0.23). | `table_rationing_and_burst.md`, `fig_steady_vs_rationing.png` |
| **Bursts at places never seen in training** | Event recall at unseen nodes: 93% against 87% at seen nodes (steady). | `table_unseen_locations.md` |
| **Threshold numbers (17% to 25%, 43% to 30%)** | These came from an earlier version of our code and are out of date. Current threshold results (Part 1 to Part 2): false alarms 17% to 36.3% (steady) and 46% to 42.2% (rationing); detection 55% to 38% and 65% to 44%. The Random Forest: false alarms 0.4% to 4.9% and 2.0% to 3.3%; detection 91% to 74% and 85% to 34%. | `table_part1_vs_part2.md` |
| **Demo** | Streamlit replay on the Kigali network. Each alert shows the event, zone, confidence and the sensor readings behind it. The technician confirms or dismisses, and the tally is kept. | `demo/app.py`; start with `.venv/bin/streamlit run demo/app.py` |
| **WASAC operational data** | We used the WASAC data we have (rationing schedules and leak records) together with JICA network data. Testing on WASAC's live sensor data is future work. | `data/wasac/README.md` (private data; totals only), `docs/kigali_simulation.md` |
| **Compare with WASAC's current response** | Median detection is 0.9–1.1 h in the simulation, against WASAC's 6.2 h median from report to repair. Different quantities, so only a rough yardstick. | `table_hours_vs_wasac.md` |
