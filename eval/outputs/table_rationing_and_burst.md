# Rationing and a burst together

Simulated Kigali-based network, test days only. Feasibility under Kigali-like conditions, not validation on WASAC's live network. Share of hours with an alarm, and with the right zone, by situation. In rationing runs the schedule switches at 00:00.

| model | condition | situation | n_hours | alarm_share | right_zone_share |
|---|---|---|---|---|---|
| Fixed threshold | A_rationing | burst zone just switched on (first 3 h) | 58 | 0.466 | 0.086 |
| Fixed threshold | A_rationing | burst zone off (invisible) | 698 | 0.444 | 0.074 |
| Fixed threshold | A_rationing | burst zone on, another zone off | 569 | 0.439 | 0.19 |
| Fixed threshold | A_rationing | no burst (false-alarm rate) | 3475 | 0.422 |  |
| Fixed threshold | B_rationing | burst zone just switched on (first 3 h) | 28 | 0.179 | 0.0 |
| Fixed threshold | B_rationing | burst zone off (invisible) | 359 | 0.354 | 0.075 |
| Fixed threshold | B_rationing | burst zone on, all zones on | 252 | 0.464 | 0.131 |
| Fixed threshold | B_rationing | burst zone on, another zone off | 45 | 0.511 | 0.289 |
| Fixed threshold | B_rationing | no burst (false-alarm rate) | 2196 | 0.387 |  |
| Logistic regression | A_rationing | burst zone just switched on (first 3 h) | 58 | 0.897 | 0.724 |
| Logistic regression | A_rationing | burst zone off (invisible) | 698 | 0.216 | 0.001 |
| Logistic regression | A_rationing | burst zone on, another zone off | 569 | 0.8 | 0.719 |
| Logistic regression | A_rationing | no burst (false-alarm rate) | 3475 | 0.224 |  |
| Logistic regression | B_rationing | burst zone just switched on (first 3 h) | 28 | 1.0 | 0.429 |
| Logistic regression | B_rationing | burst zone off (invisible) | 359 | 0.329 | 0.078 |
| Logistic regression | B_rationing | burst zone on, all zones on | 252 | 0.952 | 0.409 |
| Logistic regression | B_rationing | burst zone on, another zone off | 45 | 0.911 | 0.911 |
| Logistic regression | B_rationing | no burst (false-alarm rate) | 2196 | 0.513 |  |
| Decision tree | A_rationing | burst zone just switched on (first 3 h) | 58 | 0.776 | 0.724 |
| Decision tree | A_rationing | burst zone off (invisible) | 698 | 0.148 | 0.0 |
| Decision tree | A_rationing | burst zone on, another zone off | 569 | 0.77 | 0.71 |
| Decision tree | A_rationing | no burst (false-alarm rate) | 3475 | 0.105 |  |
| Decision tree | B_rationing | burst zone just switched on (first 3 h) | 28 | 0.893 | 0.75 |
| Decision tree | B_rationing | burst zone off (invisible) | 359 | 0.092 | 0.0 |
| Decision tree | B_rationing | burst zone on, all zones on | 252 | 0.714 | 0.516 |
| Decision tree | B_rationing | burst zone on, another zone off | 45 | 0.844 | 0.844 |
| Decision tree | B_rationing | no burst (false-alarm rate) | 2196 | 0.133 |  |
| Random Forest | A_rationing | burst zone just switched on (first 3 h) | 58 | 0.828 | 0.776 |
| Random Forest | A_rationing | burst zone off (invisible) | 698 | 0.034 | 0.0 |
| Random Forest | A_rationing | burst zone on, another zone off | 569 | 0.671 | 0.633 |
| Random Forest | A_rationing | no burst (false-alarm rate) | 3475 | 0.033 |  |
| Random Forest | B_rationing | burst zone just switched on (first 3 h) | 28 | 0.893 | 0.786 |
| Random Forest | B_rationing | burst zone off (invisible) | 359 | 0.019 | 0.0 |
| Random Forest | B_rationing | burst zone on, all zones on | 252 | 0.643 | 0.567 |
| Random Forest | B_rationing | burst zone on, another zone off | 45 | 0.622 | 0.622 |
| Random Forest | B_rationing | no burst (false-alarm rate) | 2196 | 0.026 |  |
