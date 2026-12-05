# Slides outline (11 slides)

Say "feasibility under Kigali-like conditions" throughout, never claim proof on the real network. Figures are in `eval/outputs/`.

1. **Title: AmaziWatch**
   - Finding water-pipe bursts early, and in which zone, in Kigali
   - Team names, course, date
   - Figure: none (logo or `docs/kigali_network.png`)
2. **The problem**
   - Bursts are found when someone reports them, then fixed (WASAC median 6.2 h from report to repair)
   - Rationing makes pressure change all the time, which hides bursts
   - Question: can an alarm find a burst and name the zone?
   - Figure: none (WASAC leak-record chart from Part 1, totals only)
3. **Midterm recap and feedback**
   - Part 1: L-Town, Random Forest beat a fixed threshold
   - Feedback: "How close is this to Kigali?" so we started over
   - Figure: none
4. **A Kigali-based network**
   - Built from the JICA Ntora–Remera survey (Oct 2022): reservoirs, trunks, 24 blocks, 22 meter spots
   - Pressures match JICA's within 0.2–0.8 bar
   - Figure: `docs/kigali_network.png`
5. **The simulation (observed vs assumed)**
   - Observed: WASAC rationing weeks, leak counts, JICA network
   - Assumed: burst sizes, sensor noise, area-to-zone mapping
   - Two datasets: A (200 test days), B (a different rationing week, test only)
   - Figure: none (a small table of the two datasets)
6. **Models**
   - Old way: fixed threshold. New: logistic regression, decision tree, Random Forest
   - Time-ordered split, settings picked on validation days only
   - Figure: `eval/outputs/fig_model_comparison.png`
7. **Main result**
   - Steady: RF F1 0.79 against threshold 0.33; false alarms 0.86 vs 6.31 hours per day
   - Rationing: RF F1 0.48 on all bursts, 0.73 on bursts whose zone had water (threshold 0.35 / 0.23);
     false alarms 0.57 hours per day (threshold 7.33). About 37% of rationing bursts happen in a switched-off
     zone and leave no signal.
   - Figure: `eval/outputs/fig_steady_vs_rationing.png`
8. **Rationing and hidden bursts**
   - A burst in a switched-off zone leaves no signal; recall rises to 69% when the zone has water
   - Alerts are strongest right after a zone switches back on (83%)
   - Figure: `eval/outputs/fig_confusion_rf.png`
9. **Per zone, unseen places, second week**
   - Zone recall 86–91% steady; Nyarutarama (smallest) has lowest zone precision
   - Unseen nodes 93% event recall; second rationing week F1 0.46
   - Figure: `eval/outputs/fig_per_zone.png`
10. **Live demo**
    - Replay of simulated hours: alert with zone, confidence, sensor charts
    - Technician confirms or dismisses; running tally
    - Say the window is hand-picked; start with `.venv/bin/streamlit run demo/app.py`
    - Figure: live app (backup: screenshot)
11. **Part 1 vs Part 2, limitations, next steps**
    - Harder, more honest numbers: RF detection 91% to 74% (steady), 85% to 34% (rationing)
    - Limits: simulated, simplified network, report time is not burst time, area-to-zone is our assumption
    - Next: test on WASAC's live sensor data
    - Figure: `eval/outputs/table_part1_vs_part2.md` (as a table)
