# Random Forest: top 10 features

Impurity importance on the training data. Prefix: mean_/min_ = hour mean/min, d1_ = change from the previous hour, dev_ = difference from the training-day median for that hour, nb_ = difference from the zone's other sensors, zdev_ = zone average deviation.

| rank | feature | importance |
|---|---|---|
| 1 | zdev_flow_Nyarutarama | 0.056 |
| 2 | zdev_flow_Gacuriro | 0.054 |
| 3 | zdev_flow_Gisozi | 0.052 |
| 4 | zdev_flow_Kagugu/Fawe | 0.044 |
| 5 | nb_F_M11 | 0.029 |
| 6 | dev_F_M18 | 0.029 |
| 7 | nb_F_M12 | 0.028 |
| 8 | nb_F_M15 | 0.022 |
| 9 | nb_F_M1 | 0.021 |
| 10 | nb_F_M18 | 0.021 |
