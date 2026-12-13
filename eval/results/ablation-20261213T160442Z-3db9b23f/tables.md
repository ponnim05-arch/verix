# ablation-20261213T160442Z-3db9b23f

328 documents. Intervals are 95% bootstrap (10,000 resamples of documents, seed 20260101). `n/a` means undefined (no cases for the denominator) or not applicable to that system.

## all (328 documents)

| Metric | C | D | C_random | D_diag | D_pol |
|---|---|---|---|---|---|
| Field F1 | 0.864 [0.835, 0.890] | 0.860 [0.831, 0.886] | 0.862 [0.833, 0.888] | 0.863 [0.835, 0.889] | 0.861 [0.831, 0.887] |
| Field precision | 94.5% [92.6%, 96.0%] | 94.2% [92.2%, 95.8%] | 94.4% [92.5%, 96.0%] | 94.5% [92.5%, 96.0%] | 94.2% [92.2%, 95.8%] |
| Field recall | 79.5% [75.7%, 83.2%] | 79.1% [75.3%, 82.8%] | 79.3% [75.4%, 83.0%] | 79.5% [75.6%, 83.1%] | 79.2% [75.3%, 82.9%] |
| Total exact match | 84.5% [80.5%, 88.1%] | 84.5% [80.5%, 88.1%] | 83.2% [79.3%, 87.2%] | 84.5% [80.5%, 88.1%] | 84.5% [80.5%, 88.1%] |
| **Silent failure rate** (wrong accepted / all outputs) | 1.3% [0.9%, 1.8%] | 1.3% [0.9%, 1.8%] | 1.3% [0.9%, 1.8%] | 1.3% [0.9%, 1.8%] | 1.3% [0.9%, 1.8%] |
| Silent errors among accepted outputs | 1.4% [0.9%, 2.0%] | 1.4% [0.9%, 2.0%] | 1.4% [0.9%, 2.0%] | 1.4% [0.9%, 2.0%] | 1.4% [0.9%, 2.0%] |
| Coverage (accepted / outputs) | 92.0% [89.7%, 94.1%] | 91.3% [88.9%, 93.4%] | 91.9% [89.6%, 94.0%] | 91.8% [89.5%, 93.9%] | 91.4% [89.0%, 93.5%] |
| Accuracy of accepted outputs | 98.6% [98.0%, 99.1%] | 98.6% [98.0%, 99.1%] | 98.6% [98.0%, 99.1%] | 98.6% [98.0%, 99.1%] | 98.6% [98.0%, 99.1%] |
| Detection recall (documents) | 92.8% [87.8%, 96.9%] | 92.8% [87.8%, 96.9%] | 92.8% [87.8%, 96.9%] | 92.8% [87.8%, 96.9%] | 92.8% [87.8%, 96.9%] |
| Detection recall (slots; dropped rows are invisible) | 46.0% [40.6%, 51.9%] | 46.0% [40.6%, 51.9%] | 46.0% [40.6%, 51.9%] | 46.0% [40.6%, 51.9%] | 46.0% [40.6%, 51.9%] |
| False-alarm rate (first pass) | 4.8% [3.5%, 6.3%] | 4.8% [3.5%, 6.3%] | 4.8% [3.5%, 6.3%] | 4.8% [3.5%, 6.3%] | 4.8% [3.5%, 6.3%] |
| False-alarm rate (final) | 4.0% [2.8%, 5.3%] | 4.5% [3.2%, 5.9%] | 4.1% [2.8%, 5.5%] | 4.2% [3.0%, 5.6%] | 4.4% [3.2%, 5.8%] |
| Diagnosis accuracy | 100.0% [100.0%, 100.0%] | 100.0% [100.0%, 100.0%] | 100.0% [100.0%, 100.0%] | 100.0% [100.0%, 100.0%] | 100.0% [100.0%, 100.0%] |
| Recovery success rate | 10.8% [7.1%, 14.7%] | 13.5% [7.2%, 20.0%] | 8.3% [5.7%, 11.0%] | 11.4% [7.4%, 15.7%] | 13.3% [7.6%, 19.1%] |
| **Verified-recovery precision** | 95.8% [91.0%, 99.1%] | 93.9% [84.4%, 100.0%] | 94.9% [89.4%, 98.9%] | 95.1% [89.3%, 98.9%] | 94.6% [86.7%, 100.0%] |
| First-pass verified precision | 98.6% [98.0%, 99.1%] | 98.6% [98.0%, 99.1%] | 98.6% [98.0%, 99.1%] | 98.6% [98.0%, 99.1%] | 98.6% [98.0%, 99.1%] |
| Cost per document (USD) | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] |
| Latency per document (s) | 8.48 [6.40, 10.79] | 4.05 [3.22, 4.97] | 12.10 [9.16, 15.26] | 7.36 [5.28, 9.64] | 4.60 [3.71, 5.58] |
| Time in recovery per document (s) | 5.47 [4.09, 6.99] | 1.05 [0.69, 1.51] | 9.10 [6.76, 11.61] | 4.37 [2.96, 5.85] | 1.60 [1.13, 2.17] |
| Failures resolved per recovery second | 0.031 [0.018, 0.049] | 0.096 [0.043, 0.168] | 0.014 [0.009, 0.022] | 0.037 [0.021, 0.063] | 0.071 [0.035, 0.118] |
| Outputs / silent failures (counts) | 4924 / 65 | 4914 / 64 | 4913 / 65 | 4921 / 65 | 4917 / 64 |
| Jobs that ended in an error (tool failure) | 0 | 0 | 0 | 0 | 0 |

## clean (160 documents)

| Metric | C | D | C_random | D_diag | D_pol |
|---|---|---|---|---|---|
| Field F1 | 0.984 [0.980, 0.987] | 0.984 [0.980, 0.987] | 0.984 [0.980, 0.987] | 0.984 [0.980, 0.987] | 0.984 [0.980, 0.987] |
| Field precision | 99.5% [99.2%, 99.7%] | 99.5% [99.2%, 99.7%] | 99.5% [99.2%, 99.7%] | 99.5% [99.2%, 99.7%] | 99.5% [99.2%, 99.7%] |
| Field recall | 97.3% [96.8%, 97.8%] | 97.3% [96.8%, 97.8%] | 97.3% [96.8%, 97.8%] | 97.3% [96.8%, 97.8%] | 97.3% [96.8%, 97.8%] |
| Total exact match | 100.0% [100.0%, 100.0%] | 100.0% [100.0%, 100.0%] | 100.0% [100.0%, 100.0%] | 100.0% [100.0%, 100.0%] | 100.0% [100.0%, 100.0%] |
| **Silent failure rate** (wrong accepted / all outputs) | 0.5% [0.3%, 0.8%] | 0.5% [0.3%, 0.8%] | 0.5% [0.3%, 0.8%] | 0.5% [0.3%, 0.8%] | 0.5% [0.3%, 0.8%] |
| Silent errors among accepted outputs | 0.5% [0.3%, 0.8%] | 0.5% [0.3%, 0.8%] | 0.5% [0.3%, 0.8%] | 0.5% [0.3%, 0.8%] | 0.5% [0.3%, 0.8%] |
| Coverage (accepted / outputs) | 98.6% [98.2%, 99.0%] | 98.4% [97.9%, 98.8%] | 98.6% [98.2%, 99.0%] | 98.4% [97.9%, 98.8%] | 98.4% [97.9%, 98.8%] |
| Accuracy of accepted outputs | 99.5% [99.2%, 99.7%] | 99.5% [99.2%, 99.7%] | 99.5% [99.2%, 99.7%] | 99.5% [99.2%, 99.7%] | 99.5% [99.2%, 99.7%] |
| Detection recall (documents) | n/a | n/a | n/a | n/a | n/a |
| Detection recall (slots; dropped rows are invisible) | n/a | n/a | n/a | n/a | n/a |
| False-alarm rate (first pass) | 1.7% [1.2%, 2.1%] | 1.7% [1.2%, 2.1%] | 1.7% [1.2%, 2.1%] | 1.7% [1.2%, 2.1%] | 1.7% [1.2%, 2.1%] |
| False-alarm rate (final) | 1.4% [1.0%, 1.8%] | 1.7% [1.2%, 2.1%] | 1.4% [1.0%, 1.8%] | 1.7% [1.2%, 2.1%] | 1.7% [1.2%, 2.1%] |
| Diagnosis accuracy | n/a | n/a | n/a | n/a | n/a |
| Recovery success rate | n/a | n/a | n/a | n/a | n/a |
| **Verified-recovery precision** | 100.0% [100.0%, 100.0%] | n/a | 100.0% [100.0%, 100.0%] | n/a | n/a |
| First-pass verified precision | 99.5% [99.2%, 99.7%] | 99.5% [99.2%, 99.7%] | 99.5% [99.2%, 99.7%] | 99.5% [99.2%, 99.7%] | 99.5% [99.2%, 99.7%] |
| Cost per document (USD) | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] |
| Latency per document (s) | 2.05 [1.89, 2.23] | 1.52 [1.51, 1.54] | 2.06 [1.89, 2.24] | 1.52 [1.50, 1.53] | 1.52 [1.50, 1.54] |
| Time in recovery per document (s) | 0.52 [0.36, 0.69] | 0.00 [0.00, 0.00] | 0.54 [0.37, 0.72] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] |
| Failures resolved per recovery second | 0.000 [0.000, 0.000] | n/a | 0.000 [0.000, 0.000] | n/a | n/a |
| Outputs / silent failures (counts) | 2800 / 14 | 2800 / 14 | 2800 / 14 | 2800 / 14 | 2800 / 14 |
| Jobs that ended in an error (tool failure) | 0 | 0 | 0 | 0 | 0 |

## faulted (168 documents)

| Metric | C | D | C_random | D_diag | D_pol |
|---|---|---|---|---|---|
| Field F1 | 0.730 [0.677, 0.780] | 0.723 [0.668, 0.774] | 0.727 [0.673, 0.777] | 0.729 [0.676, 0.779] | 0.724 [0.669, 0.775] |
| Field precision | 87.8% [83.7%, 91.3%] | 87.1% [82.8%, 90.8%] | 87.6% [83.5%, 91.2%] | 87.8% [83.7%, 91.3%] | 87.2% [82.9%, 90.8%] |
| Field recall | 62.5% [56.3%, 68.6%] | 61.7% [55.5%, 67.9%] | 62.1% [55.8%, 68.2%] | 62.4% [56.2%, 68.5%] | 61.9% [55.6%, 68.1%] |
| Total exact match | 69.6% [62.5%, 76.2%] | 69.6% [62.5%, 76.2%] | 67.3% [60.1%, 74.4%] | 69.6% [62.5%, 76.2%] | 69.6% [62.5%, 76.2%] |
| **Silent failure rate** (wrong accepted / all outputs) | 2.4% [1.4%, 3.5%] | 2.4% [1.4%, 3.5%] | 2.4% [1.4%, 3.5%] | 2.4% [1.4%, 3.5%] | 2.4% [1.4%, 3.5%] |
| Silent errors among accepted outputs | 2.9% [1.7%, 4.3%] | 2.9% [1.7%, 4.3%] | 2.9% [1.7%, 4.3%] | 2.9% [1.7%, 4.3%] | 2.9% [1.7%, 4.3%] |
| Coverage (accepted / outputs) | 83.3% [78.2%, 87.8%] | 81.9% [76.7%, 86.5%] | 83.0% [77.9%, 87.4%] | 83.2% [78.1%, 87.6%] | 82.1% [77.0%, 86.7%] |
| Accuracy of accepted outputs | 97.1% [95.7%, 98.3%] | 97.1% [95.7%, 98.3%] | 97.1% [95.7%, 98.3%] | 97.1% [95.7%, 98.3%] | 97.1% [95.7%, 98.3%] |
| Detection recall (documents) | 92.8% [88.0%, 96.9%] | 92.8% [88.0%, 96.9%] | 92.8% [88.0%, 96.9%] | 92.8% [88.0%, 96.9%] | 92.8% [88.0%, 96.9%] |
| Detection recall (slots; dropped rows are invisible) | 46.0% [40.6%, 51.9%] | 46.0% [40.6%, 51.9%] | 46.0% [40.6%, 51.9%] | 46.0% [40.6%, 51.9%] | 46.0% [40.6%, 51.9%] |
| False-alarm rate (first pass) | 9.7% [6.7%, 13.2%] | 9.7% [6.7%, 13.2%] | 9.7% [6.7%, 13.2%] | 9.7% [6.7%, 13.2%] | 9.7% [6.7%, 13.2%] |
| False-alarm rate (final) | 7.8% [5.1%, 11.2%] | 8.7% [5.9%, 12.1%] | 8.1% [5.3%, 11.5%] | 8.0% [5.2%, 11.4%] | 8.5% [5.7%, 11.9%] |
| Diagnosis accuracy | 100.0% [100.0%, 100.0%] | 100.0% [100.0%, 100.0%] | 100.0% [100.0%, 100.0%] | 100.0% [100.0%, 100.0%] | 100.0% [100.0%, 100.0%] |
| Recovery success rate | 10.8% [7.3%, 14.8%] | 13.5% [7.2%, 19.9%] | 8.3% [5.8%, 11.0%] | 11.4% [7.5%, 15.7%] | 13.3% [7.6%, 19.0%] |
| **Verified-recovery precision** | 95.4% [90.3%, 99.0%] | 93.9% [84.6%, 100.0%] | 94.3% [88.3%, 98.7%] | 95.1% [89.5%, 98.9%] | 94.6% [86.8%, 100.0%] |
| First-pass verified precision | 97.2% [95.7%, 98.4%] | 97.2% [95.7%, 98.4%] | 97.2% [95.7%, 98.4%] | 97.2% [95.7%, 98.4%] | 97.2% [95.7%, 98.4%] |
| Cost per document (USD) | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] |
| Latency per document (s) | 14.60 [10.74, 18.89] | 6.46 [4.90, 8.20] | 21.66 [16.31, 27.48] | 12.92 [9.02, 17.21] | 7.54 [5.91, 9.34] |
| Time in recovery per document (s) | 10.19 [7.60, 12.98] | 2.05 [1.37, 2.92] | 17.25 [13.04, 21.76] | 8.52 [5.90, 11.36] | 3.12 [2.22, 4.19] |
| Failures resolved per recovery second | 0.033 [0.019, 0.052] | 0.096 [0.044, 0.169] | 0.015 [0.009, 0.023] | 0.037 [0.021, 0.062] | 0.071 [0.035, 0.118] |
| Outputs / silent failures (counts) | 2124 / 51 | 2114 / 50 | 2113 / 51 | 2121 / 51 | 2117 / 50 |
| Jobs that ended in an error (tool failure) | 0 | 0 | 0 | 0 | 0 |

## By fault type

| Subset | n | C silent failure | D silent failure | C_random silent failure | D_diag silent failure | D_pol silent failure | C field F1 | D field F1 | C_random field F1 | D_diag field F1 | D_pol field F1 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| blur | 21 | 2.2% [0.0%, 4.7%] | 2.2% [0.0%, 4.7%] | 2.3% [0.0%, 5.1%] | 2.2% [0.0%, 4.7%] | 2.2% [0.0%, 4.7%] | 0.540 [0.355, 0.702] | 0.538 [0.352, 0.700] | 0.511 [0.313, 0.685] | 0.538 [0.352, 0.700] | 0.540 [0.355, 0.702] |
| downscale | 21 | 0.9% [0.0%, 2.3%] | 0.9% [0.0%, 2.3%] | 0.9% [0.0%, 2.3%] | 0.9% [0.0%, 2.3%] | 0.9% [0.0%, 2.3%] | 0.949 [0.917, 0.974] | 0.949 [0.917, 0.973] | 0.949 [0.917, 0.974] | 0.946 [0.914, 0.970] | 0.952 [0.920, 0.976] |
| jpeg | 21 | 0.3% [0.0%, 0.8%] | 0.3% [0.0%, 0.8%] | 0.3% [0.0%, 0.8%] | 0.3% [0.0%, 0.8%] | 0.3% [0.0%, 0.8%] | 0.984 [0.975, 0.992] | 0.984 [0.975, 0.992] | 0.984 [0.975, 0.992] | 0.984 [0.975, 0.992] | 0.984 [0.975, 0.992] |
| low_contrast | 21 | 0.6% [0.0%, 1.6%] | 0.6% [0.0%, 1.6%] | 0.6% [0.0%, 1.6%] | 0.6% [0.0%, 1.6%] | 0.6% [0.0%, 1.6%] | 0.987 [0.975, 0.996] | 0.987 [0.975, 0.996] | 0.987 [0.975, 0.996] | 0.987 [0.975, 0.996] | 0.987 [0.975, 0.996] |
| motion_blur | 21 | 1.6% [0.0%, 4.6%] | 1.6% [0.0%, 4.6%] | 1.6% [0.0%, 4.6%] | 1.6% [0.0%, 4.6%] | 1.6% [0.0%, 4.6%] | 0.164 [0.079, 0.241] | 0.164 [0.079, 0.241] | 0.164 [0.079, 0.241] | 0.164 [0.079, 0.241] | 0.164 [0.079, 0.241] |
| noise | 21 | 0.0% [0.0%, 0.0%] | 0.0% [0.0%, 0.0%] | 0.0% [0.0%, 0.0%] | 0.0% [0.0%, 0.0%] | 0.0% [0.0%, 0.0%] | 0.615 [0.444, 0.759] | 0.602 [0.435, 0.740] | 0.608 [0.440, 0.750] | 0.615 [0.444, 0.759] | 0.605 [0.437, 0.744] |
| occlusion | 21 | 2.2% [0.3%, 4.6%] | 2.2% [0.3%, 4.6%] | 2.2% [0.3%, 4.6%] | 2.2% [0.3%, 4.6%] | 2.2% [0.3%, 4.6%] | 0.913 [0.856, 0.961] | 0.913 [0.856, 0.961] | 0.913 [0.856, 0.961] | 0.913 [0.856, 0.961] | 0.913 [0.856, 0.961] |
| rotation | 21 | 15.7% [9.6%, 21.7%] | 15.7% [9.5%, 21.6%] | 15.7% [9.6%, 21.7%] | 15.7% [9.6%, 21.7%] | 15.7% [9.5%, 21.6%] | 0.433 [0.342, 0.520] | 0.377 [0.261, 0.490] | 0.433 [0.342, 0.520] | 0.433 [0.342, 0.520] | 0.377 [0.261, 0.490] |

## By severity

| Subset | n | C silent failure | D silent failure | C_random silent failure | D_diag silent failure | D_pol silent failure | C field F1 | D field F1 | C_random field F1 | D_diag field F1 | D_pol field F1 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| high | 56 | 4.1% [2.0%, 6.5%] | 4.0% [2.0%, 6.4%] | 4.1% [2.0%, 6.5%] | 4.1% [2.0%, 6.6%] | 4.0% [2.0%, 6.3%] | 0.591 [0.475, 0.698] | 0.574 [0.452, 0.686] | 0.591 [0.475, 0.698] | 0.590 [0.474, 0.697] | 0.574 [0.453, 0.687] |
| low | 56 | 0.6% [0.1%, 1.3%] | 0.6% [0.1%, 1.3%] | 0.6% [0.1%, 1.3%] | 0.6% [0.1%, 1.3%] | 0.6% [0.1%, 1.3%] | 0.849 [0.778, 0.910] | 0.843 [0.773, 0.904] | 0.846 [0.776, 0.907] | 0.847 [0.777, 0.908] | 0.845 [0.775, 0.906] |
| medium | 56 | 3.1% [1.1%, 5.9%] | 3.1% [1.1%, 5.9%] | 3.2% [1.1%, 6.0%] | 3.1% [1.1%, 5.9%] | 3.1% [1.1%, 5.9%] | 0.730 [0.642, 0.807] | 0.728 [0.639, 0.806] | 0.722 [0.630, 0.803] | 0.730 [0.642, 0.807] | 0.728 [0.639, 0.806] |

## Paired comparisons on `all`

Differences are second minus first, with 95% paired-bootstrap intervals. p-values are exact McNemar (binary outcomes) or Wilcoxon signed-rank (per-document values); `p (Holm)` corrects for every test in this table.

| Pair | Test | n changed | p | p (Holm) |
|---|---|---|---|---|
| C vs D | case_has_silent_failure (McNemar) | 0 | 1.0000 | 1.0000 |
| C vs D | total_exact_match (McNemar) | 0 | 1.0000 | 1.0000 |
| C vs D | per_case_field_f1 (Wilcoxon) | 15 | 0.0012 | 0.0290 |
| C vs D | per_case_silent_rate (Wilcoxon) | 4 | 0.8750 | 1.0000 |
| C vs D | per_case_latency_s (Wilcoxon) | 328 | 0.0000 | 0.0000 |
| C_random vs C | case_has_silent_failure (McNemar) | 0 | 1.0000 | 1.0000 |
| C_random vs C | total_exact_match (McNemar) | 4 | 0.1250 | 1.0000 |
| C_random vs C | per_case_field_f1 (Wilcoxon) | 5 | 0.0625 | 1.0000 |
| C_random vs C | per_case_silent_rate (Wilcoxon) | 1 | 1.0000 | 1.0000 |
| C_random vs C | per_case_latency_s (Wilcoxon) | 328 | 0.0000 | 0.0000 |
| D_diag vs D | case_has_silent_failure (McNemar) | 0 | 1.0000 | 1.0000 |
| D_diag vs D | total_exact_match (McNemar) | 0 | 1.0000 | 1.0000 |
| D_diag vs D | per_case_field_f1 (Wilcoxon) | 12 | 0.0034 | 0.0786 |
| D_diag vs D | per_case_silent_rate (Wilcoxon) | 4 | 0.8750 | 1.0000 |
| D_diag vs D | per_case_latency_s (Wilcoxon) | 328 | 0.0000 | 0.0006 |
| D_pol vs D | case_has_silent_failure (McNemar) | 0 | 1.0000 | 1.0000 |
| D_pol vs D | total_exact_match (McNemar) | 0 | 1.0000 | 1.0000 |
| D_pol vs D | per_case_field_f1 (Wilcoxon) | 4 | 0.1250 | 1.0000 |
| D_pol vs D | per_case_silent_rate (Wilcoxon) | 0 | 1.0000 | 1.0000 |
| D_pol vs D | per_case_latency_s (Wilcoxon) | 327 | 0.0021 | 0.0495 |
| C vs D_diag | case_has_silent_failure (McNemar) | 0 | 1.0000 | 1.0000 |
| C vs D_diag | total_exact_match (McNemar) | 0 | 1.0000 | 1.0000 |
| C vs D_diag | per_case_field_f1 (Wilcoxon) | 3 | 0.2500 | 1.0000 |
| C vs D_diag | per_case_silent_rate (Wilcoxon) | 0 | 1.0000 | 1.0000 |
| C vs D_diag | per_case_latency_s (Wilcoxon) | 328 | 0.0000 | 0.0000 |
| C vs D_pol | case_has_silent_failure (McNemar) | 0 | 1.0000 | 1.0000 |
| C vs D_pol | total_exact_match (McNemar) | 0 | 1.0000 | 1.0000 |
| C vs D_pol | per_case_field_f1 (Wilcoxon) | 11 | 0.0049 | 0.1074 |
| C vs D_pol | per_case_silent_rate (Wilcoxon) | 4 | 0.8750 | 1.0000 |
| C vs D_pol | per_case_latency_s (Wilcoxon) | 327 | 0.0000 | 0.0000 |

| Pair | Difference in | Estimate [95% interval] |
|---|---|---|
| C vs D | **Silent failure rate** (wrong accepted / all outputs) | -0.0% [-0.1%, 0.0%] |
| C vs D | Field F1 | -0.003 [-0.006, -0.001] |
| C vs D | Total exact match | 0.0% [0.0%, 0.0%] |
| C vs D | Latency per document (s) | -4.43 [-5.94, -3.07] |
| C vs D | Coverage (accepted / outputs) | -0.7% [-1.1%, -0.4%] |
| C vs D | Accuracy of accepted outputs | 0.0% [-0.0%, 0.1%] |
| C vs D | Recovery success rate | 2.7% [-1.4%, 6.8%] |
| C vs D | Failures resolved per recovery second | 0.065 [0.019, 0.128] |
| C vs D | Time in recovery per document (s) | -4.42 [-5.92, -3.06] |
| C vs D | **Verified-recovery precision** | -1.9% [-7.9%, 1.7%] |
| C_random vs C | **Silent failure rate** (wrong accepted / all outputs) | -0.0% [-0.0%, -0.0%] |
| C_random vs C | Field F1 | 0.002 [0.000, 0.003] |
| C_random vs C | Total exact match | 1.2% [0.3%, 2.4%] |
| C_random vs C | Latency per document (s) | -3.62 [-4.76, -2.56] |
| C_random vs C | Coverage (accepted / outputs) | 0.1% [0.0%, 0.3%] |
| C_random vs C | Accuracy of accepted outputs | 0.0% [0.0%, 0.0%] |
| C_random vs C | Recovery success rate | 2.5% [0.6%, 4.8%] |
| C_random vs C | Failures resolved per recovery second | 0.017 [0.009, 0.029] |
| C_random vs C | Time in recovery per document (s) | -3.63 [-4.78, -2.57] |
| C_random vs C | **Verified-recovery precision** | 0.9% [0.1%, 2.1%] |
| D_diag vs D | **Silent failure rate** (wrong accepted / all outputs) | -0.0% [-0.1%, 0.0%] |
| D_diag vs D | Field F1 | -0.003 [-0.006, -0.001] |
| D_diag vs D | Total exact match | 0.0% [0.0%, 0.0%] |
| D_diag vs D | Latency per document (s) | -3.31 [-4.80, -1.94] |
| D_diag vs D | Coverage (accepted / outputs) | -0.5% [-0.9%, -0.2%] |
| D_diag vs D | Accuracy of accepted outputs | 0.0% [-0.0%, 0.1%] |
| D_diag vs D | Recovery success rate | 2.2% [-1.8%, 6.0%] |
| D_diag vs D | Failures resolved per recovery second | 0.059 [0.014, 0.120] |
| D_diag vs D | Time in recovery per document (s) | -3.32 [-4.81, -1.95] |
| D_diag vs D | **Verified-recovery precision** | -1.2% [-6.4%, 2.4%] |
| D_pol vs D | **Silent failure rate** (wrong accepted / all outputs) | 0.0% [0.0%, 0.0%] |
| D_pol vs D | Field F1 | -0.001 [-0.001, -0.000] |
| D_pol vs D | Total exact match | 0.0% [0.0%, 0.0%] |
| D_pol vs D | Latency per document (s) | -0.55 [-0.93, -0.26] |
| D_pol vs D | Coverage (accepted / outputs) | -0.1% [-0.2%, -0.0%] |
| D_pol vs D | Accuracy of accepted outputs | -0.0% [-0.0%, -0.0%] |
| D_pol vs D | Recovery success rate | 0.3% [-1.5%, 1.9%] |
| D_pol vs D | Failures resolved per recovery second | 0.025 [0.002, 0.065] |
| D_pol vs D | Time in recovery per document (s) | -0.55 [-0.93, -0.26] |
| D_pol vs D | **Verified-recovery precision** | -0.8% [-3.0%, 0.0%] |
| C vs D_diag | **Silent failure rate** (wrong accepted / all outputs) | 0.0% [0.0%, 0.0%] |
| C vs D_diag | Field F1 | -0.000 [-0.001, 0.000] |
| C vs D_diag | Total exact match | 0.0% [0.0%, 0.0%] |
| C vs D_diag | Latency per document (s) | -1.12 [-1.52, -0.80] |
| C vs D_diag | Coverage (accepted / outputs) | -0.2% [-0.4%, -0.1%] |
| C vs D_diag | Accuracy of accepted outputs | -0.0% [-0.0%, -0.0%] |
| C vs D_diag | Recovery success rate | 0.6% [-0.3%, 1.4%] |
| C vs D_diag | Failures resolved per recovery second | 0.006 [0.002, 0.015] |
| C vs D_diag | Time in recovery per document (s) | -1.10 [-1.50, -0.79] |
| C vs D_diag | **Verified-recovery precision** | -0.7% [-2.0%, -0.1%] |
| C vs D_pol | **Silent failure rate** (wrong accepted / all outputs) | -0.0% [-0.1%, 0.0%] |
| C vs D_pol | Field F1 | -0.003 [-0.005, -0.001] |
| C vs D_pol | Total exact match | 0.0% [0.0%, 0.0%] |
| C vs D_pol | Latency per document (s) | -3.88 [-5.35, -2.52] |
| C vs D_pol | Coverage (accepted / outputs) | -0.7% [-1.0%, -0.4%] |
| C vs D_pol | Accuracy of accepted outputs | 0.0% [-0.0%, 0.1%] |
| C vs D_pol | Recovery success rate | 2.5% [-1.0%, 5.8%] |
| C vs D_pol | Failures resolved per recovery second | 0.039 [0.011, 0.078] |
| C vs D_pol | Time in recovery per document (s) | -3.87 [-5.34, -2.52] |
| C vs D_pol | **Verified-recovery precision** | -1.1% [-5.5%, 2.0%] |

## Paired comparisons on `faulted`

Differences are second minus first, with 95% paired-bootstrap intervals. p-values are exact McNemar (binary outcomes) or Wilcoxon signed-rank (per-document values); `p (Holm)` corrects for every test in this table.

| Pair | Test | n changed | p | p (Holm) |
|---|---|---|---|---|
| C vs D | case_has_silent_failure (McNemar) | 0 | 1.0000 | 1.0000 |
| C vs D | total_exact_match (McNemar) | 0 | 1.0000 | 1.0000 |
| C vs D | per_case_field_f1 (Wilcoxon) | 15 | 0.0012 | 0.0278 |
| C vs D | per_case_silent_rate (Wilcoxon) | 4 | 0.8750 | 1.0000 |
| C vs D | per_case_latency_s (Wilcoxon) | 168 | 0.0000 | 0.0000 |
| C_random vs C | case_has_silent_failure (McNemar) | 0 | 1.0000 | 1.0000 |
| C_random vs C | total_exact_match (McNemar) | 4 | 0.1250 | 1.0000 |
| C_random vs C | per_case_field_f1 (Wilcoxon) | 5 | 0.0625 | 1.0000 |
| C_random vs C | per_case_silent_rate (Wilcoxon) | 1 | 1.0000 | 1.0000 |
| C_random vs C | per_case_latency_s (Wilcoxon) | 168 | 0.0000 | 0.0000 |
| D_diag vs D | case_has_silent_failure (McNemar) | 0 | 1.0000 | 1.0000 |
| D_diag vs D | total_exact_match (McNemar) | 0 | 1.0000 | 1.0000 |
| D_diag vs D | per_case_field_f1 (Wilcoxon) | 12 | 0.0034 | 0.0786 |
| D_diag vs D | per_case_silent_rate (Wilcoxon) | 4 | 0.8750 | 1.0000 |
| D_diag vs D | per_case_latency_s (Wilcoxon) | 168 | 0.0000 | 0.0000 |
| D_pol vs D | case_has_silent_failure (McNemar) | 0 | 1.0000 | 1.0000 |
| D_pol vs D | total_exact_match (McNemar) | 0 | 1.0000 | 1.0000 |
| D_pol vs D | per_case_field_f1 (Wilcoxon) | 4 | 0.1250 | 1.0000 |
| D_pol vs D | per_case_silent_rate (Wilcoxon) | 0 | 1.0000 | 1.0000 |
| D_pol vs D | per_case_latency_s (Wilcoxon) | 167 | 0.0000 | 0.0005 |
| C vs D_diag | case_has_silent_failure (McNemar) | 0 | 1.0000 | 1.0000 |
| C vs D_diag | total_exact_match (McNemar) | 0 | 1.0000 | 1.0000 |
| C vs D_diag | per_case_field_f1 (Wilcoxon) | 3 | 0.2500 | 1.0000 |
| C vs D_diag | per_case_silent_rate (Wilcoxon) | 0 | 1.0000 | 1.0000 |
| C vs D_diag | per_case_latency_s (Wilcoxon) | 168 | 0.0000 | 0.0000 |
| C vs D_pol | case_has_silent_failure (McNemar) | 0 | 1.0000 | 1.0000 |
| C vs D_pol | total_exact_match (McNemar) | 0 | 1.0000 | 1.0000 |
| C vs D_pol | per_case_field_f1 (Wilcoxon) | 11 | 0.0049 | 0.1074 |
| C vs D_pol | per_case_silent_rate (Wilcoxon) | 4 | 0.8750 | 1.0000 |
| C vs D_pol | per_case_latency_s (Wilcoxon) | 168 | 0.0000 | 0.0000 |

| Pair | Difference in | Estimate [95% interval] |
|---|---|---|
| C vs D | **Silent failure rate** (wrong accepted / all outputs) | -0.0% [-0.1%, 0.0%] |
| C vs D | Field F1 | -0.008 [-0.013, -0.003] |
| C vs D | Total exact match | 0.0% [0.0%, 0.0%] |
| C vs D | Latency per document (s) | -8.14 [-10.96, -5.59] |
| C vs D | Coverage (accepted / outputs) | -1.4% [-2.2%, -0.7%] |
| C vs D | Accuracy of accepted outputs | -0.0% [-0.1%, 0.1%] |
| C vs D | Recovery success rate | 2.7% [-1.4%, 6.8%] |
| C vs D | Failures resolved per recovery second | 0.063 [0.017, 0.127] |
| C vs D | Time in recovery per document (s) | -8.14 [-10.95, -5.58] |
| C vs D | **Verified-recovery precision** | -1.5% [-6.9%, 2.2%] |
| C_random vs C | **Silent failure rate** (wrong accepted / all outputs) | -0.0% [-0.0%, -0.0%] |
| C_random vs C | Field F1 | 0.004 [0.001, 0.007] |
| C_random vs C | Total exact match | 2.4% [0.6%, 4.8%] |
| C_random vs C | Latency per document (s) | -7.05 [-9.18, -5.16] |
| C_random vs C | Coverage (accepted / outputs) | 0.4% [0.1%, 0.7%] |
| C_random vs C | Accuracy of accepted outputs | 0.0% [0.0%, 0.1%] |
| C_random vs C | Recovery success rate | 2.5% [0.6%, 4.9%] |
| C_random vs C | Failures resolved per recovery second | 0.018 [0.009, 0.030] |
| C_random vs C | Time in recovery per document (s) | -7.07 [-9.20, -5.17] |
| C_random vs C | **Verified-recovery precision** | 1.1% [0.2%, 2.5%] |
| D_diag vs D | **Silent failure rate** (wrong accepted / all outputs) | -0.0% [-0.1%, 0.0%] |
| D_diag vs D | Field F1 | -0.007 [-0.012, -0.003] |
| D_diag vs D | Total exact match | 0.0% [0.0%, 0.0%] |
| D_diag vs D | Latency per document (s) | -6.46 [-9.27, -3.93] |
| D_diag vs D | Coverage (accepted / outputs) | -1.2% [-2.0%, -0.6%] |
| D_diag vs D | Accuracy of accepted outputs | 0.0% [-0.1%, 0.1%] |
| D_diag vs D | Recovery success rate | 2.2% [-1.8%, 6.0%] |
| D_diag vs D | Failures resolved per recovery second | 0.059 [0.013, 0.121] |
| D_diag vs D | Time in recovery per document (s) | -6.47 [-9.29, -3.94] |
| D_diag vs D | **Verified-recovery precision** | -1.2% [-6.2%, 2.4%] |
| D_pol vs D | **Silent failure rate** (wrong accepted / all outputs) | 0.0% [0.0%, 0.0%] |
| D_pol vs D | Field F1 | -0.001 [-0.002, -0.000] |
| D_pol vs D | Total exact match | 0.0% [0.0%, 0.0%] |
| D_pol vs D | Latency per document (s) | -1.08 [-1.81, -0.53] |
| D_pol vs D | Coverage (accepted / outputs) | -0.2% [-0.6%, -0.0%] |
| D_pol vs D | Accuracy of accepted outputs | -0.0% [-0.0%, -0.0%] |
| D_pol vs D | Recovery success rate | 0.3% [-1.5%, 1.9%] |
| D_pol vs D | Failures resolved per recovery second | 0.025 [0.001, 0.065] |
| D_pol vs D | Time in recovery per document (s) | -1.07 [-1.80, -0.53] |
| D_pol vs D | **Verified-recovery precision** | -0.8% [-3.0%, 0.0%] |
| C vs D_diag | **Silent failure rate** (wrong accepted / all outputs) | 0.0% [0.0%, 0.0%] |
| C vs D_diag | Field F1 | -0.001 [-0.002, 0.000] |
| C vs D_diag | Total exact match | 0.0% [0.0%, 0.0%] |
| C vs D_diag | Latency per document (s) | -1.68 [-2.42, -1.09] |
| C vs D_diag | Coverage (accepted / outputs) | -0.2% [-0.4%, -0.0%] |
| C vs D_diag | Accuracy of accepted outputs | -0.0% [-0.0%, -0.0%] |
| C vs D_diag | Recovery success rate | 0.6% [-0.3%, 1.4%] |
| C vs D_diag | Failures resolved per recovery second | 0.004 [0.000, 0.012] |
| C vs D_diag | Time in recovery per document (s) | -1.66 [-2.41, -1.07] |
| C vs D_diag | **Verified-recovery precision** | -0.3% [-1.0%, -0.0%] |
| C vs D_pol | **Silent failure rate** (wrong accepted / all outputs) | -0.0% [-0.1%, 0.0%] |
| C vs D_pol | Field F1 | -0.006 [-0.012, -0.002] |
| C vs D_pol | Total exact match | 0.0% [0.0%, 0.0%] |
| C vs D_pol | Latency per document (s) | -7.06 [-9.87, -4.55] |
| C vs D_pol | Coverage (accepted / outputs) | -1.2% [-1.9%, -0.6%] |
| C vs D_pol | Accuracy of accepted outputs | 0.0% [-0.1%, 0.1%] |
| C vs D_pol | Recovery success rate | 2.5% [-0.9%, 5.8%] |
| C vs D_pol | Failures resolved per recovery second | 0.038 [0.010, 0.076] |
| C vs D_pol | Time in recovery per document (s) | -7.06 [-9.87, -4.55] |
| C vs D_pol | **Verified-recovery precision** | -0.8% [-4.7%, 2.4%] |

