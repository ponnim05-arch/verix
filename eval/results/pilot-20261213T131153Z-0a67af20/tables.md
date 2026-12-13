# pilot-20261213T131153Z-0a67af20

60 documents. Intervals are 95% bootstrap (10,000 resamples of documents, seed 20260101). `n/a` means undefined (no cases for the denominator) or not applicable to that system.

## all (60 documents)

| Metric | A | B | C |
|---|---|---|---|
| Field F1 | 0.857 [0.781, 0.921] | 0.857 [0.781, 0.921] | 0.867 [0.796, 0.925] |
| Field precision | 95.0% [89.7%, 98.3%] | 95.0% [89.7%, 98.3%] | 95.4% [90.4%, 98.5%] |
| Field recall | 78.1% [67.9%, 87.4%] | 78.1% [67.9%, 87.4%] | 79.4% [69.7%, 88.1%] |
| Total exact match | 81.7% [71.7%, 91.7%] | 81.7% [71.7%, 91.7%] | 86.7% [78.3%, 95.0%] |
| **Silent failure rate** (wrong accepted / all outputs) | 5.0% [1.7%, 10.3%] | 5.0% [1.7%, 10.3%] | 1.2% [0.3%, 2.5%] |
| Silent errors among accepted outputs | 5.0% [1.7%, 10.3%] | 5.0% [1.7%, 10.3%] | 1.3% [0.3%, 2.7%] |
| Coverage (accepted / outputs) | 100.0% [100.0%, 100.0%] | 100.0% [100.0%, 100.0%] | 92.8% [87.8%, 96.6%] |
| Accuracy of accepted outputs | 95.0% [89.7%, 98.3%] | 95.0% [89.7%, 98.3%] | 98.7% [97.3%, 99.7%] |
| Detection recall (documents) | 86.4% [70.6%, 100.0%] | 86.4% [70.6%, 100.0%] | 86.4% [70.6%, 100.0%] |
| Detection recall (slots; dropped rows are invisible) | 40.9% [29.2%, 55.7%] | 40.9% [29.2%, 55.7%] | 40.9% [29.2%, 55.7%] |
| False-alarm rate (first pass) | 5.5% [3.1%, 8.9%] | 5.5% [3.1%, 8.9%] | 5.5% [3.1%, 8.9%] |
| False-alarm rate (final) | 0.0% [0.0%, 0.0%] | 0.0% [0.0%, 0.0%] | 4.0% [1.8%, 7.1%] |
| Diagnosis accuracy | n/a | n/a | 100.0% [100.0%, 100.0%] |
| Recovery success rate | n/a | 29.3% [18.2%, 44.6%] | 25.5% [15.4%, 36.8%] |
| **Verified-recovery precision** | n/a | n/a | 89.7% [76.7%, 100.0%] |
| First-pass verified precision | n/a | n/a | 99.0% [98.0%, 99.7%] |
| Cost per document (USD) | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] |
| Latency per document (s) | 4.59 [2.89, 7.32] | 10.36 [8.64, 12.81] | 9.98 [7.43, 13.05] |
| Outputs / silent failures (counts) | 884 / 44 | 884 / 44 | 895 / 11 |
| Jobs that ended in an error (tool failure) | 2 | 2 | 2 |

## clean (30 documents)

| Metric | A | B | C |
|---|---|---|---|
| Field F1 | 0.990 [0.983, 0.995] | 0.990 [0.983, 0.995] | 0.990 [0.983, 0.995] |
| Field precision | 99.8% [99.4%, 100.0%] | 99.8% [99.4%, 100.0%] | 99.8% [99.4%, 100.0%] |
| Field recall | 98.1% [97.1%, 99.1%] | 98.1% [97.1%, 99.1%] | 98.1% [97.1%, 99.1%] |
| Total exact match | 100.0% [100.0%, 100.0%] | 100.0% [100.0%, 100.0%] | 100.0% [100.0%, 100.0%] |
| **Silent failure rate** (wrong accepted / all outputs) | 0.2% [0.0%, 0.6%] | 0.2% [0.0%, 0.6%] | 0.2% [0.0%, 0.6%] |
| Silent errors among accepted outputs | 0.2% [0.0%, 0.6%] | 0.2% [0.0%, 0.6%] | 0.2% [0.0%, 0.6%] |
| Coverage (accepted / outputs) | 100.0% [100.0%, 100.0%] | 100.0% [100.0%, 100.0%] | 98.5% [97.4%, 99.4%] |
| Accuracy of accepted outputs | 99.8% [99.4%, 100.0%] | 99.8% [99.4%, 100.0%] | 99.8% [99.4%, 100.0%] |
| Detection recall (documents) | n/a | n/a | n/a |
| Detection recall (slots; dropped rows are invisible) | n/a | n/a | n/a |
| False-alarm rate (first pass) | 1.9% [0.9%, 3.1%] | 1.9% [0.9%, 3.1%] | 1.9% [0.9%, 3.1%] |
| False-alarm rate (final) | 0.0% [0.0%, 0.0%] | 0.0% [0.0%, 0.0%] | 1.5% [0.6%, 2.7%] |
| Diagnosis accuracy | n/a | n/a | n/a |
| Recovery success rate | n/a | 52.6% [29.4%, 76.2%] | 33.3% [0.0%, 77.8%] |
| **Verified-recovery precision** | n/a | n/a | 100.0% [100.0%, 100.0%] |
| First-pass verified precision | n/a | n/a | 99.8% [99.4%, 100.0%] |
| Cost per document (USD) | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] |
| Latency per document (s) | 2.85 [2.74, 2.97] | 8.42 [8.12, 8.71] | 4.35 [3.65, 5.18] |
| Outputs / silent failures (counts) | 527 / 1 | 527 / 1 | 527 / 1 |
| Jobs that ended in an error (tool failure) | 0 | 0 | 0 |

## faulted (30 documents)

| Metric | A | B | C |
|---|---|---|---|
| Field F1 | 0.700 [0.551, 0.826] | 0.700 [0.551, 0.826] | 0.722 [0.587, 0.838] |
| Field precision | 88.0% [75.2%, 95.9%] | 88.0% [75.2%, 95.9%] | 89.1% [77.7%, 96.4%] |
| Field recall | 58.1% [42.4%, 73.7%] | 58.1% [42.4%, 73.7%] | 60.7% [45.7%, 75.6%] |
| Total exact match | 63.3% [46.7%, 80.0%] | 63.3% [46.7%, 80.0%] | 73.3% [56.7%, 86.7%] |
| **Silent failure rate** (wrong accepted / all outputs) | 12.0% [4.1%, 24.8%] | 12.0% [4.1%, 24.8%] | 2.7% [0.6%, 5.5%] |
| Silent errors among accepted outputs | 12.0% [4.1%, 24.8%] | 12.0% [4.1%, 24.8%] | 3.2% [0.7%, 7.0%] |
| Coverage (accepted / outputs) | 100.0% [100.0%, 100.0%] | 100.0% [100.0%, 100.0%] | 84.8% [73.4%, 93.3%] |
| Accuracy of accepted outputs | 88.0% [75.2%, 95.9%] | 88.0% [75.2%, 95.9%] | 96.8% [93.0%, 99.3%] |
| Detection recall (documents) | 86.4% [70.6%, 100.0%] | 86.4% [70.6%, 100.0%] | 86.4% [70.6%, 100.0%] |
| Detection recall (slots; dropped rows are invisible) | 40.9% [29.2%, 55.3%] | 40.9% [29.2%, 55.3%] | 40.9% [29.2%, 55.3%] |
| False-alarm rate (first pass) | 11.5% [5.9%, 19.9%] | 11.5% [5.9%, 19.9%] | 11.5% [5.9%, 19.9%] |
| False-alarm rate (final) | 0.0% [0.0%, 0.0%] | 0.0% [0.0%, 0.0%] | 7.9% [2.8%, 15.7%] |
| Diagnosis accuracy | n/a | n/a | 100.0% [100.0%, 100.0%] |
| Recovery success rate | n/a | 25.0% [13.6%, 41.2%] | 25.0% [14.0%, 36.1%] |
| **Verified-recovery precision** | n/a | n/a | 88.9% [75.0%, 100.0%] |
| First-pass verified precision | n/a | n/a | 97.5% [94.6%, 99.4%] |
| Cost per document (USD) | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] |
| Latency per document (s) | 6.33 [2.95, 11.65] | 12.31 [8.99, 17.01] | 15.61 [11.35, 20.90] |
| Outputs / silent failures (counts) | 357 / 43 | 357 / 43 | 368 / 10 |
| Jobs that ended in an error (tool failure) | 2 | 2 | 2 |

## By fault type

| Subset | n | A silent failure | B silent failure | C silent failure | A field F1 | B field F1 | C field F1 |
|---|---|---|---|---|---|---|---|
| blur | 5 | 21.2% [2.7%, 88.9%] | 21.2% [2.7%, 88.9%] | 0.0% [0.0%, 0.0%] | 0.403 [0.018, 0.816] | 0.403 [0.018, 0.816] | 0.551 [0.210, 0.859] |
| downscale | 3 | 4.2% [0.0%, 15.4%] | 4.2% [0.0%, 15.4%] | 4.2% [0.0%, 15.4%] | 0.920 [0.759, 1.000] | 0.920 [0.759, 1.000] | 0.900 [0.690, 1.000] |
| jpeg | 5 | 2.4% [0.0%, 5.6%] | 2.4% [0.0%, 5.6%] | 2.4% [0.0%, 5.6%] | 0.964 [0.937, 0.983] | 0.964 [0.937, 0.983] | 0.964 [0.937, 0.983] |
| low_contrast | 3 | 0.0% [0.0%, 0.0%] | 0.0% [0.0%, 0.0%] | 0.0% [0.0%, 0.0%] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] |
| motion_blur | 3 | 80.0% [66.7%, 100.0%] | 80.0% [66.7%, 100.0%] | 0.0% [0.0%, 0.0%] | 0.029 [0.000, 0.074] | 0.029 [0.000, 0.074] | 0.029 [0.000, 0.074] |
| noise | 3 | 16.7% [0.0%, 100.0%] | 16.7% [0.0%, 100.0%] | 0.0% [0.0%, 0.0%] | 0.652 [0.000, 0.909] | 0.652 [0.000, 0.909] | 0.652 [0.000, 0.909] |
| occlusion | 5 | 0.0% [0.0%, 0.0%] | 0.0% [0.0%, 0.0%] | 0.0% [0.0%, 0.0%] | 0.919 [0.769, 0.993] | 0.919 [0.769, 0.993] | 0.926 [0.779, 1.000] |
| rotation | 3 | 66.7% [0.0%, 100.0%] | 66.7% [0.0%, 100.0%] | 17.6% [0.0%, 42.9%] | 0.247 [0.000, 0.452] | 0.247 [0.000, 0.452] | 0.289 [0.111, 0.452] |

## By severity

| Subset | n | A silent failure | B silent failure | C silent failure | A field F1 | B field F1 | C field F1 |
|---|---|---|---|---|---|---|---|
| high | 9 | 34.5% [7.9%, 70.7%] | 34.5% [7.9%, 70.7%] | 8.1% [2.6%, 12.4%] | 0.458 [0.177, 0.743] | 0.458 [0.177, 0.743] | 0.479 [0.214, 0.747] |
| low | 8 | 0.0% [0.0%, 0.0%] | 0.0% [0.0%, 0.0%] | 0.0% [0.0%, 0.0%] | 0.925 [0.806, 0.994] | 0.925 [0.806, 0.994] | 0.925 [0.806, 0.994] |
| medium | 13 | 11.2% [3.7%, 26.1%] | 11.2% [3.7%, 26.1%] | 2.2% [0.0%, 8.1%] | 0.659 [0.400, 0.853] | 0.659 [0.400, 0.853] | 0.705 [0.487, 0.875] |

## Paired comparisons on `all`

Differences are second minus first, with 95% paired-bootstrap intervals. p-values are exact McNemar (binary outcomes) or Wilcoxon signed-rank (per-document values); `p (Holm)` corrects for every test in this table.

| Pair | Test | n changed | p | p (Holm) |
|---|---|---|---|---|
| A vs C | case_has_silent_failure (McNemar) | 9 | 0.0039 | 0.0430 |
| A vs C | total_exact_match (McNemar) | 3 | 0.2500 | 1.0000 |
| A vs C | per_case_field_f1 (Wilcoxon) | 7 | 0.0469 | 0.4219 |
| A vs C | per_case_silent_rate (Wilcoxon) | 10 | 0.0020 | 0.0254 |
| A vs C | per_case_latency_s (Wilcoxon) | 60 | 0.0000 | 0.0000 |
| B vs C | case_has_silent_failure (McNemar) | 9 | 0.0039 | 0.0430 |
| B vs C | total_exact_match (McNemar) | 3 | 0.2500 | 1.0000 |
| B vs C | per_case_field_f1 (Wilcoxon) | 7 | 0.0469 | 0.4219 |
| B vs C | per_case_silent_rate (Wilcoxon) | 10 | 0.0020 | 0.0254 |
| B vs C | per_case_latency_s (Wilcoxon) | 60 | 0.5633 | 1.0000 |
| A vs B | case_has_silent_failure (McNemar) | 0 | 1.0000 | 1.0000 |
| A vs B | total_exact_match (McNemar) | 0 | 1.0000 | 1.0000 |
| A vs B | per_case_field_f1 (Wilcoxon) | 0 | 1.0000 | 1.0000 |
| A vs B | per_case_silent_rate (Wilcoxon) | 0 | 1.0000 | 1.0000 |
| A vs B | per_case_latency_s (Wilcoxon) | 60 | 0.0000 | 0.0000 |

| Pair | Difference in | Estimate [95% interval] |
|---|---|---|
| A vs C | **Silent failure rate** (wrong accepted / all outputs) | -3.7% [-8.3%, -1.0%] |
| A vs C | Field F1 | 0.009 [0.001, 0.020] |
| A vs C | Total exact match | 5.0% [0.0%, 11.7%] |
| A vs C | Latency per document (s) | 5.39 [3.67, 7.42] |
| B vs C | **Silent failure rate** (wrong accepted / all outputs) | -3.7% [-8.3%, -1.0%] |
| B vs C | Field F1 | 0.009 [0.001, 0.020] |
| B vs C | Total exact match | 5.0% [0.0%, 11.7%] |
| B vs C | Latency per document (s) | -0.38 [-1.82, 1.19] |
| A vs B | **Silent failure rate** (wrong accepted / all outputs) | 0.0% [0.0%, 0.0%] |
| A vs B | Field F1 | 0.000 [0.000, 0.000] |
| A vs B | Total exact match | 0.0% [0.0%, 0.0%] |
| A vs B | Latency per document (s) | 5.77 [5.20, 6.41] |

## Paired comparisons on `faulted`

Differences are second minus first, with 95% paired-bootstrap intervals. p-values are exact McNemar (binary outcomes) or Wilcoxon signed-rank (per-document values); `p (Holm)` corrects for every test in this table.

| Pair | Test | n changed | p | p (Holm) |
|---|---|---|---|---|
| A vs C | case_has_silent_failure (McNemar) | 9 | 0.0039 | 0.0391 |
| A vs C | total_exact_match (McNemar) | 3 | 0.2500 | 1.0000 |
| A vs C | per_case_field_f1 (Wilcoxon) | 7 | 0.0469 | 0.3750 |
| A vs C | per_case_silent_rate (Wilcoxon) | 10 | 0.0020 | 0.0254 |
| A vs C | per_case_latency_s (Wilcoxon) | 30 | 0.0000 | 0.0000 |
| B vs C | case_has_silent_failure (McNemar) | 9 | 0.0039 | 0.0391 |
| B vs C | total_exact_match (McNemar) | 3 | 0.2500 | 1.0000 |
| B vs C | per_case_field_f1 (Wilcoxon) | 7 | 0.0469 | 0.3750 |
| B vs C | per_case_silent_rate (Wilcoxon) | 10 | 0.0020 | 0.0254 |
| B vs C | per_case_latency_s (Wilcoxon) | 30 | 0.0028 | 0.0304 |
| A vs B | case_has_silent_failure (McNemar) | 0 | 1.0000 | 1.0000 |
| A vs B | total_exact_match (McNemar) | 0 | 1.0000 | 1.0000 |
| A vs B | per_case_field_f1 (Wilcoxon) | 0 | 1.0000 | 1.0000 |
| A vs B | per_case_silent_rate (Wilcoxon) | 0 | 1.0000 | 1.0000 |
| A vs B | per_case_latency_s (Wilcoxon) | 30 | 0.0000 | 0.0000 |

| Pair | Difference in | Estimate [95% interval] |
|---|---|---|
| A vs C | **Silent failure rate** (wrong accepted / all outputs) | -9.3% [-20.4%, -2.5%] |
| A vs C | Field F1 | 0.022 [0.003, 0.049] |
| A vs C | Total exact match | 10.0% [0.0%, 20.0%] |
| A vs C | Latency per document (s) | 9.28 [6.46, 12.65] |
| B vs C | **Silent failure rate** (wrong accepted / all outputs) | -9.3% [-20.4%, -2.5%] |
| B vs C | Field F1 | 0.022 [0.003, 0.049] |
| B vs C | Total exact match | 10.0% [0.0%, 20.0%] |
| B vs C | Latency per document (s) | 3.30 [1.22, 5.63] |
| A vs B | **Silent failure rate** (wrong accepted / all outputs) | 0.0% [0.0%, 0.0%] |
| A vs B | Field F1 | 0.000 [0.000, 0.000] |
| A vs B | Total exact match | 0.0% [0.0%, 0.0%] |
| A vs B | Latency per document (s) | 5.98 [4.87, 7.22] |

