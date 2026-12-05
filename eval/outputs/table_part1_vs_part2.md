# Part 1 (L-Town) vs Part 2 (Kigali-based)

Part 1: README Part 1, 50 test days, 4 made-up zones, bursts of 4-15 L/s. Part 2: 200 test days, dataset A, bursts include small leaks. Detection = share of burst hours with an alarm. False alarms = share of no-burst hours with an alarm (Part 1 may have defined this slightly differently). Part 2 hours = median per event; Part 1 definition may differ. The two are different networks and tests, so compare the pattern, not the exact numbers. Part 2 rationing numbers include bursts hidden by a switched-off zone.

| model | supply | Part 1 detection | Part 2 detection | Part 1 false alarms | Part 2 false alarms | Part 1 zone accuracy | Part 2 zone accuracy | Part 1 hours to detect | Part 2 hours to detect |
|---|---|---|---|---|---|---|---|---|---|
| Fixed threshold | steady | 55% | 38% | 17% | 36.3% | 47% | 34% | 3.1 | 0.9 |
| Fixed threshold | rationing | 65% | 44% | 46% | 42.2% | 22% | 28% | 2.0 | 1.0 |
| Random Forest | steady | 91% | 74% | 0.4% | 4.9% | 86% | 91% | 0.5 | 0.9 |
| Random Forest | rationing | 85% | 34% | 2.0% | 3.3% | 86% | 89% | 0.7 | 1.0 |
