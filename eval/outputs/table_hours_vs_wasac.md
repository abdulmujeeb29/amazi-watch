# Hours to detect vs WASAC report-to-repair time

Simulated Kigali-based network, test days only. Feasibility under Kigali-like conditions, not validation on WASAC's live network. WASAC's 6.2 h is the median time from a leak report to its repair (observed, aggregate only). It is not the time from burst to report, so this is a rough yardstick, not a like-for-like comparison.

| model | condition | n_events | event_recall | median_hours_to_detect | share_of_detected_within_1h | share_of_all_events_detected_within_6.2h | wasac_median_report_to_repair_h |
|---|---|---|---|---|---|---|---|
| Fixed threshold | A_steady | 155 | 0.858 | 0.867 | 0.609 | 0.806 | 6.2 |
| Fixed threshold | A_rationing | 155 | 0.923 | 0.95 | 0.51 | 0.897 | 6.2 |
| Fixed threshold | B_steady | 100 | 0.89 | 0.85 | 0.629 | 0.86 | 6.2 |
| Fixed threshold | B_rationing | 100 | 0.91 | 0.983 | 0.538 | 0.88 | 6.2 |
| Fixed threshold | A_rationing_visible | 98 | 0.878 | 1.383 | 0.43 | 0.724 | 6.2 |
| Fixed threshold | B_rationing_visible | 69 | 0.812 | 1.058 | 0.5 | 0.623 | 6.2 |
| Logistic regression | A_steady | 155 | 0.974 | 0.7 | 0.768 | 0.974 | 6.2 |
| Logistic regression | A_rationing | 155 | 0.865 | 1.192 | 0.478 | 0.761 | 6.2 |
| Logistic regression | B_steady | 100 | 0.93 | 0.933 | 0.613 | 0.91 | 6.2 |
| Logistic regression | B_rationing | 100 | 0.86 | 0.85 | 0.64 | 0.85 | 6.2 |
| Logistic regression | A_rationing_visible | 98 | 0.959 | 1.142 | 0.489 | 0.827 | 6.2 |
| Logistic regression | B_rationing_visible | 69 | 0.986 | 0.867 | 0.647 | 0.812 | 6.2 |
| Decision tree | A_steady | 155 | 0.923 | 0.833 | 0.678 | 0.91 | 6.2 |
| Decision tree | A_rationing | 155 | 0.8 | 1.092 | 0.484 | 0.723 | 6.2 |
| Decision tree | B_steady | 100 | 0.96 | 0.825 | 0.677 | 0.94 | 6.2 |
| Decision tree | B_rationing | 100 | 0.77 | 1.117 | 0.481 | 0.73 | 6.2 |
| Decision tree | A_rationing_visible | 98 | 0.908 | 0.983 | 0.506 | 0.786 | 6.2 |
| Decision tree | B_rationing_visible | 69 | 0.928 | 1.117 | 0.484 | 0.768 | 6.2 |
| Random Forest | A_steady | 155 | 0.884 | 0.867 | 0.628 | 0.858 | 6.2 |
| Random Forest | A_rationing | 155 | 0.587 | 1.05 | 0.495 | 0.484 | 6.2 |
| Random Forest | B_steady | 100 | 0.91 | 0.933 | 0.626 | 0.87 | 6.2 |
| Random Forest | B_rationing | 100 | 0.61 | 1.317 | 0.41 | 0.49 | 6.2 |
| Random Forest | A_rationing_visible | 98 | 0.816 | 1.167 | 0.488 | 0.694 | 6.2 |
| Random Forest | B_rationing_visible | 69 | 0.826 | 1.317 | 0.404 | 0.667 | 6.2 |
