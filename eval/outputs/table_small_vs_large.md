# Small vs large leaks

Simulated Kigali-based network, test days only. Feasibility under Kigali-like conditions, not validation on WASAC's live network. Taken from the existing test events, no new simulation.

| model | condition | size | n_events | event_recall | median_hours_to_detect | zone_correct_at_first_alarm |
|---|---|---|---|---|---|---|
| Fixed threshold | A_steady | large leak (3-12 cm2) | 36 | 1.0 | 0.675 | 0.944 |
| Fixed threshold | A_steady | small leak (0.05-1 cm2) | 119 | 0.815 | 0.917 | 0.289 |
| Fixed threshold | A_rationing | large leak (3-12 cm2) | 36 | 0.972 | 0.9 | 0.514 |
| Fixed threshold | A_rationing | small leak (0.05-1 cm2) | 119 | 0.908 | 1.183 | 0.241 |
| Fixed threshold | B_steady | large leak (3-12 cm2) | 31 | 0.968 | 0.658 | 0.833 |
| Fixed threshold | B_steady | small leak (0.05-1 cm2) | 69 | 0.855 | 1.05 | 0.254 |
| Fixed threshold | B_rationing | large leak (3-12 cm2) | 31 | 0.871 | 0.917 | 0.704 |
| Fixed threshold | B_rationing | small leak (0.05-1 cm2) | 69 | 0.928 | 1.133 | 0.25 |
| Fixed threshold | A_rationing_visible | large leak (3-12 cm2) | 23 | 0.957 | 0.917 | 0.636 |
| Fixed threshold | A_rationing_visible | small leak (0.05-1 cm2) | 75 | 0.853 | 1.525 | 0.219 |
| Fixed threshold | B_rationing_visible | large leak (3-12 cm2) | 19 | 0.947 | 0.925 | 0.833 |
| Fixed threshold | B_rationing_visible | small leak (0.05-1 cm2) | 50 | 0.76 | 1.283 | 0.263 |
| Logistic regression | A_steady | large leak (3-12 cm2) | 36 | 1.0 | 0.558 | 0.833 |
| Logistic regression | A_steady | small leak (0.05-1 cm2) | 119 | 0.966 | 0.783 | 0.617 |
| Logistic regression | A_rationing | large leak (3-12 cm2) | 36 | 0.944 | 0.942 | 0.5 |
| Logistic regression | A_rationing | small leak (0.05-1 cm2) | 119 | 0.84 | 1.283 | 0.43 |
| Logistic regression | B_steady | large leak (3-12 cm2) | 31 | 1.0 | 0.6 | 0.806 |
| Logistic regression | B_steady | small leak (0.05-1 cm2) | 69 | 0.899 | 1.083 | 0.613 |
| Logistic regression | B_rationing | large leak (3-12 cm2) | 31 | 0.903 | 0.875 | 0.607 |
| Logistic regression | B_rationing | small leak (0.05-1 cm2) | 69 | 0.841 | 0.817 | 0.31 |
| Logistic regression | A_rationing_visible | large leak (3-12 cm2) | 23 | 1.0 | 0.9 | 0.826 |
| Logistic regression | A_rationing_visible | small leak (0.05-1 cm2) | 75 | 0.947 | 1.3 | 0.746 |
| Logistic regression | B_rationing_visible | large leak (3-12 cm2) | 19 | 1.0 | 0.9 | 0.789 |
| Logistic regression | B_rationing_visible | small leak (0.05-1 cm2) | 50 | 0.98 | 0.767 | 0.408 |
| Decision tree | A_steady | large leak (3-12 cm2) | 36 | 1.0 | 0.592 | 0.833 |
| Decision tree | A_steady | small leak (0.05-1 cm2) | 119 | 0.899 | 0.9 | 0.692 |
| Decision tree | A_rationing | large leak (3-12 cm2) | 36 | 0.889 | 1.0 | 0.594 |
| Decision tree | A_rationing | small leak (0.05-1 cm2) | 119 | 0.773 | 1.167 | 0.467 |
| Decision tree | B_steady | large leak (3-12 cm2) | 31 | 1.0 | 0.6 | 0.774 |
| Decision tree | B_steady | small leak (0.05-1 cm2) | 69 | 0.942 | 0.967 | 0.662 |
| Decision tree | B_rationing | large leak (3-12 cm2) | 31 | 0.806 | 0.933 | 0.64 |
| Decision tree | B_rationing | small leak (0.05-1 cm2) | 69 | 0.754 | 1.267 | 0.519 |
| Decision tree | A_rationing_visible | large leak (3-12 cm2) | 23 | 1.0 | 0.9 | 0.913 |
| Decision tree | A_rationing_visible | small leak (0.05-1 cm2) | 75 | 0.88 | 1.167 | 0.758 |
| Decision tree | B_rationing_visible | large leak (3-12 cm2) | 19 | 1.0 | 0.917 | 0.947 |
| Decision tree | B_rationing_visible | small leak (0.05-1 cm2) | 50 | 0.9 | 1.517 | 0.756 |
| Random Forest | A_steady | large leak (3-12 cm2) | 36 | 1.0 | 0.617 | 0.972 |
| Random Forest | A_steady | small leak (0.05-1 cm2) | 119 | 0.849 | 0.967 | 0.723 |
| Random Forest | A_rationing | large leak (3-12 cm2) | 36 | 0.694 | 0.9 | 0.84 |
| Random Forest | A_rationing | small leak (0.05-1 cm2) | 119 | 0.555 | 1.292 | 0.682 |
| Random Forest | B_steady | large leak (3-12 cm2) | 31 | 1.0 | 0.65 | 0.871 |
| Random Forest | B_steady | small leak (0.05-1 cm2) | 69 | 0.87 | 1.05 | 0.733 |
| Random Forest | B_rationing | large leak (3-12 cm2) | 31 | 0.71 | 0.925 | 0.773 |
| Random Forest | B_rationing | small leak (0.05-1 cm2) | 69 | 0.565 | 1.583 | 0.846 |
| Random Forest | A_rationing_visible | large leak (3-12 cm2) | 23 | 1.0 | 0.9 | 0.957 |
| Random Forest | A_rationing_visible | small leak (0.05-1 cm2) | 75 | 0.76 | 1.317 | 0.807 |
| Random Forest | B_rationing_visible | large leak (3-12 cm2) | 19 | 1.0 | 0.917 | 0.947 |
| Random Forest | B_rationing_visible | small leak (0.05-1 cm2) | 50 | 0.76 | 1.592 | 0.868 |
