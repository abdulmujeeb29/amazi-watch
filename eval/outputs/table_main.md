# Main results (test days)

Simulated Kigali-based network, test days only. Feasibility under Kigali-like conditions, not validation on WASAC's live network. Window metrics: one window = one hour. `false_alarms_per_day` = alarm hours with no burst active, per day. `zone_accuracy` = right zone among burst hours that raised an alarm. `event_recall` = bursts with at least one alarm hour; `median_hours_to_detect` = hours from burst start to the end of the first alarm hour. `_visible` rows leave out burst hours where the burst's zone was switched off (no signal possible).

| model | condition | precision | recall | f1 | false_alarms_per_day | zone_accuracy | median_hours_to_detect | event_recall | n_test_days | n_events |
|---|---|---|---|---|---|---|---|---|---|---|
| Fixed threshold | A_steady | 0.287 | 0.383 | 0.328 | 6.31 | 0.335 | 0.867 | 0.858 | 200.0 | 155.0 |
| Fixed threshold | A_rationing | 0.286 | 0.443 | 0.348 | 7.33 | 0.281 | 0.95 | 0.923 | 200.0 | 155.0 |
| Fixed threshold | B_steady | 0.257 | 0.415 | 0.317 | 6.858 | 0.299 | 0.85 | 0.89 | 120.0 | 100.0 |
| Fixed threshold | B_rationing | 0.242 | 0.398 | 0.301 | 7.083 | 0.268 | 0.983 | 0.91 | 120.0 | 100.0 |
| Fixed threshold | A_rationing_visible | 0.159 | 0.442 | 0.234 | 7.33 | 0.408 | 1.383 | 0.878 | 200.0 | 98.0 |
| Fixed threshold | B_rationing_visible | 0.146 | 0.446 | 0.22 | 7.143 | 0.317 | 1.058 | 0.812 | 119.0 | 69.0 |
| Logistic regression | A_steady | 0.476 | 0.827 | 0.605 | 6.025 | 0.822 | 0.7 | 0.974 | 200.0 | 155.0 |
| Logistic regression | A_rationing | 0.458 | 0.497 | 0.477 | 3.89 | 0.687 | 1.192 | 0.865 | 200.0 | 155.0 |
| Logistic regression | B_steady | 0.448 | 0.762 | 0.564 | 5.342 | 0.827 | 0.933 | 0.93 | 120.0 | 100.0 |
| Logistic regression | B_rationing | 0.275 | 0.624 | 0.382 | 9.383 | 0.431 | 0.85 | 0.86 | 120.0 | 100.0 |
| Logistic regression | A_rationing_visible | 0.395 | 0.809 | 0.53 | 3.89 | 0.89 | 1.142 | 0.959 | 200.0 | 98.0 |
| Logistic regression | B_rationing_visible | 0.215 | 0.951 | 0.351 | 9.462 | 0.505 | 0.867 | 0.986 | 119.0 | 69.0 |
| Decision tree | A_steady | 0.597 | 0.781 | 0.677 | 3.49 | 0.853 | 0.833 | 0.923 | 200.0 | 155.0 |
| Decision tree | A_rationing | 0.617 | 0.442 | 0.515 | 1.82 | 0.761 | 1.092 | 0.8 | 200.0 | 155.0 |
| Decision tree | B_steady | 0.573 | 0.76 | 0.654 | 3.225 | 0.819 | 0.825 | 0.96 | 120.0 | 100.0 |
| Decision tree | B_rationing | 0.486 | 0.404 | 0.441 | 2.433 | 0.685 | 1.117 | 0.77 | 120.0 | 100.0 |
| Decision tree | A_rationing_visible | 0.57 | 0.77 | 0.655 | 1.82 | 0.923 | 0.983 | 0.908 | 200.0 | 98.0 |
| Decision tree | B_rationing_visible | 0.454 | 0.748 | 0.565 | 2.454 | 0.778 | 1.117 | 0.928 | 119.0 | 69.0 |
| Random Forest | A_steady | 0.85 | 0.737 | 0.789 | 0.86 | 0.915 | 0.867 | 0.884 | 200.0 | 155.0 |
| Random Forest | A_rationing | 0.798 | 0.343 | 0.479 | 0.575 | 0.892 | 1.05 | 0.587 | 200.0 | 155.0 |
| Random Forest | B_steady | 0.835 | 0.697 | 0.76 | 0.783 | 0.912 | 0.933 | 0.91 | 120.0 | 100.0 |
| Random Forest | B_rationing | 0.796 | 0.325 | 0.461 | 0.475 | 0.869 | 1.317 | 0.61 | 120.0 | 100.0 |
| Random Forest | A_rationing_visible | 0.789 | 0.686 | 0.734 | 0.575 | 0.942 | 1.167 | 0.816 | 200.0 | 98.0 |
| Random Forest | B_rationing_visible | 0.79 | 0.662 | 0.72 | 0.479 | 0.898 | 1.317 | 0.826 | 119.0 | 69.0 |
