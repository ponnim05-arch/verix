# learn-20261213T141325Z-eed983fd

Synthetic data, dev split, F1 faults only. A check on the dev log, not a result.

## Diagnosis (held fields, dev)

Labels: {'F5': 313, 'NONE': 56, 'F1': 321}

| | Rules | Classifier |
|---|---|---|
| Macro-F1 | 0.589 | 0.642 |
| Accuracy | 0.739 | 0.706 |
| F1 score, F1 | 0.801 | 0.849 |
| F1 score, F5 | 0.714 | 0.620 |
| F1 score, NONE | 0.254 | 0.457 |

Macro-F1, classifier minus rules: 95% interval [-0.002, +0.107] (documents resampled).

Classifier calibration: expected calibration error 0.042.

Confusion (rows true, columns predicted):

**rules**

```
{"F1": {"F1": 311, "F5": 4, "NONE": 6}, "F5": {"F1": 123, "F5": 190, "NONE": 0}, "NONE": {"F1": 22, "F5": 25, "NONE": 9}}
```

**classifier**

```
{"F1": {"F1": 283, "F5": 26, "NONE": 12}, "F5": {"F1": 63, "F5": 156, "NONE": 94}, "NONE": {"F1": 0, "F5": 8, "NONE": 48}}
```

## Recovery policy (offline replay, dev)

| Policy | Reward / field | Correct | Wrong accepted | Seconds | Attempts |
|---|---|---|---|---|---|
| rules policy with rules diagnosis | 0.057 | 0.110 | 0.011 | 1.535 | 1.925 |
| rules policy with classifier | 0.066 | 0.124 | 0.014 | 1.462 | 1.905 |
| bandit with classifier | 0.083 | 0.090 | 0.000 | 0.310 | 0.679 |
| random with classifier | 0.067 | 0.124 | 0.014 | 1.441 | 1.925 |

Oracle (best logged action per field, first attempt): reward 0.116.
