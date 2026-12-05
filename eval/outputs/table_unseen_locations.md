# Unseen burst locations

Simulated Kigali-based network, test days only. Feasibility under Kigali-like conditions, not validation on WASAC's live network. Unseen = nodes that never burst in train or val.

| model | condition | location | n_events | event_recall | median_hours_to_detect | zone_correct_at_first_alarm |
|---|---|---|---|---|---|---|
| Fixed threshold | A_steady | seen in training | 112 | 0.848 | 0.867 | 0.453 |
| Fixed threshold | A_steady | unseen location | 43 | 0.884 | 0.858 | 0.5 |
| Fixed threshold | A_rationing | seen in training | 112 | 0.911 | 1.217 | 0.314 |
| Fixed threshold | A_rationing | unseen location | 43 | 0.953 | 0.917 | 0.293 |
| Fixed threshold | B_steady | seen in training | 66 | 0.879 | 0.783 | 0.517 |
| Fixed threshold | B_steady | unseen location | 34 | 0.912 | 0.983 | 0.323 |
| Fixed threshold | B_rationing | seen in training | 66 | 0.894 | 0.983 | 0.39 |
| Fixed threshold | B_rationing | unseen location | 34 | 0.941 | 1.058 | 0.375 |
| Fixed threshold | A_rationing_visible | seen in training | 66 | 0.833 | 1.383 | 0.345 |
| Fixed threshold | A_rationing_visible | unseen location | 32 | 0.969 | 1.35 | 0.29 |
| Fixed threshold | B_rationing_visible | seen in training | 45 | 0.778 | 0.983 | 0.486 |
| Fixed threshold | B_rationing_visible | unseen location | 24 | 0.875 | 1.25 | 0.381 |
| Logistic regression | A_steady | seen in training | 112 | 0.964 | 0.717 | 0.667 |
| Logistic regression | A_steady | unseen location | 43 | 1.0 | 0.65 | 0.674 |
| Logistic regression | A_rationing | seen in training | 112 | 0.848 | 1.25 | 0.442 |
| Logistic regression | A_rationing | unseen location | 43 | 0.907 | 0.9 | 0.462 |
| Logistic regression | B_steady | seen in training | 66 | 0.939 | 0.908 | 0.694 |
| Logistic regression | B_steady | unseen location | 34 | 0.912 | 0.967 | 0.645 |
| Logistic regression | B_rationing | seen in training | 66 | 0.879 | 0.892 | 0.431 |
| Logistic regression | B_rationing | unseen location | 34 | 0.824 | 0.733 | 0.357 |
| Logistic regression | A_rationing_visible | seen in training | 66 | 0.955 | 0.983 | 0.81 |
| Logistic regression | A_rationing_visible | unseen location | 32 | 0.969 | 1.35 | 0.677 |
| Logistic regression | B_rationing_visible | seen in training | 45 | 0.978 | 0.892 | 0.545 |
| Logistic regression | B_rationing_visible | unseen location | 24 | 1.0 | 0.733 | 0.458 |
| Decision tree | A_steady | seen in training | 112 | 0.92 | 0.817 | 0.709 |
| Decision tree | A_steady | unseen location | 43 | 0.93 | 0.867 | 0.775 |
| Decision tree | A_rationing | seen in training | 112 | 0.795 | 1.2 | 0.461 |
| Decision tree | A_rationing | unseen location | 43 | 0.814 | 0.917 | 0.6 |
| Decision tree | B_steady | seen in training | 66 | 0.97 | 0.667 | 0.734 |
| Decision tree | B_steady | unseen location | 34 | 0.941 | 0.983 | 0.625 |
| Decision tree | B_rationing | seen in training | 66 | 0.803 | 0.933 | 0.585 |
| Decision tree | B_rationing | unseen location | 34 | 0.706 | 1.433 | 0.5 |
| Decision tree | A_rationing_visible | seen in training | 66 | 0.924 | 0.983 | 0.803 |
| Decision tree | A_rationing_visible | unseen location | 32 | 0.875 | 1.125 | 0.786 |
| Decision tree | B_rationing_visible | seen in training | 45 | 0.956 | 0.933 | 0.884 |
| Decision tree | B_rationing_visible | unseen location | 24 | 0.875 | 1.517 | 0.667 |
| Random Forest | A_steady | seen in training | 112 | 0.866 | 0.867 | 0.825 |
| Random Forest | A_steady | unseen location | 43 | 0.93 | 0.883 | 0.7 |
| Random Forest | A_rationing | seen in training | 112 | 0.562 | 1.05 | 0.73 |
| Random Forest | A_rationing | unseen location | 43 | 0.651 | 1.133 | 0.714 |
| Random Forest | B_steady | seen in training | 66 | 0.924 | 0.9 | 0.82 |
| Random Forest | B_steady | unseen location | 34 | 0.882 | 0.975 | 0.7 |
| Random Forest | B_rationing | seen in training | 66 | 0.667 | 1.283 | 0.841 |
| Random Forest | B_rationing | unseen location | 34 | 0.5 | 1.35 | 0.765 |
| Random Forest | A_rationing_visible | seen in training | 66 | 0.833 | 0.983 | 0.873 |
| Random Forest | A_rationing_visible | unseen location | 32 | 0.781 | 1.483 | 0.8 |
| Random Forest | B_rationing_visible | seen in training | 45 | 0.911 | 1.25 | 0.902 |
| Random Forest | B_rationing_visible | unseen location | 24 | 0.667 | 1.433 | 0.875 |
