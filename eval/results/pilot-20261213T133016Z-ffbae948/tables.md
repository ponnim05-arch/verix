# pilot-20261213T133016Z-ffbae948

60 documents. Intervals are 95% bootstrap (10,000 resamples of documents, seed 20260101). `n/a` means undefined (no cases for the denominator) or not applicable to that system.

## all (60 documents)

| Metric | A | B | C |
|---|---|---|---|
| Field F1 | 0.858 [0.781, 0.921] | 0.858 [0.781, 0.921] | 0.869 [0.798, 0.927] |
| Field precision | 95.1% [89.8%, 98.4%] | 95.1% [89.8%, 98.4%] | 95.6% [90.7%, 98.7%] |
| Field recall | 78.1% [67.9%, 87.4%] | 78.1% [67.9%, 87.4%] | 79.6% [69.9%, 88.2%] |
| Total exact match | 81.7% [71.7%, 91.7%] | 81.7% [71.7%, 91.7%] | 86.7% [78.3%, 95.0%] |
| **Silent failure rate** (wrong accepted / all outputs) | 4.9% [1.6%, 10.2%] | 4.9% [1.6%, 10.2%] | 0.9% [0.2%, 1.7%] |
| Silent errors among accepted outputs | 4.9% [1.6%, 10.2%] | 4.9% [1.6%, 10.2%] | 1.0% [0.2%, 1.9%] |
| Coverage (accepted / outputs) | 100.0% [100.0%, 100.0%] | 100.0% [100.0%, 100.0%] | 92.7% [87.7%, 96.5%] |
| Accuracy of accepted outputs | 95.1% [89.8%, 98.4%] | 95.1% [89.8%, 98.4%] | 99.0% [98.1%, 99.8%] |
| Detection recall (documents) | 86.4% [70.6%, 100.0%] | 86.4% [70.6%, 100.0%] | 86.4% [70.6%, 100.0%] |
| Detection recall (slots; dropped rows are invisible) | 40.9% [29.2%, 55.7%] | 40.9% [29.2%, 55.7%] | 40.9% [29.2%, 55.7%] |
| False-alarm rate (first pass) | 5.4% [3.1%, 8.5%] | 5.4% [3.1%, 8.5%] | 5.4% [3.1%, 8.5%] |
| False-alarm rate (final) | 0.0% [0.0%, 0.0%] | 0.0% [0.0%, 0.0%] | 4.0% [1.9%, 6.9%] |
| Diagnosis accuracy | n/a | n/a | 100.0% [100.0%, 100.0%] |
| Recovery success rate | n/a | 31.7% [19.0%, 47.6%] | 22.3% [12.7%, 33.3%] |
| **Verified-recovery precision** | n/a | n/a | 100.0% [100.0%, 100.0%] |
| First-pass verified precision | n/a | n/a | 99.0% [98.0%, 99.7%] |
| Cost per document (USD) | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] |
| Latency per document (s) | 2.92 [1.56, 5.07] | 8.77 [4.68, 15.22] | 8.31 [4.09, 14.08] |
| Outputs / silent failures (counts) | 883 / 43 | 883 / 43 | 895 / 8 |
| Jobs that ended in an error (tool failure) | 0 | 0 | 0 |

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
| Latency per document (s) | 1.55 [1.48, 1.62] | 4.56 [4.40, 4.71] | 2.28 [1.89, 2.74] |
| Outputs / silent failures (counts) | 527 / 1 | 527 / 1 | 527 / 1 |
| Jobs that ended in an error (tool failure) | 0 | 0 | 0 |

## faulted (30 documents)

| Metric | A | B | C |
|---|---|---|---|
| Field F1 | 0.701 [0.552, 0.826] | 0.701 [0.552, 0.826] | 0.727 [0.591, 0.841] |
| Field precision | 88.2% [75.4%, 96.0%] | 88.2% [75.4%, 96.0%] | 89.7% [78.2%, 96.7%] |
| Field recall | 58.1% [42.4%, 73.7%] | 58.1% [42.4%, 73.7%] | 61.1% [46.0%, 76.0%] |
| Total exact match | 63.3% [46.7%, 80.0%] | 63.3% [46.7%, 80.0%] | 73.3% [56.7%, 86.7%] |
| **Silent failure rate** (wrong accepted / all outputs) | 11.8% [4.0%, 24.6%] | 11.8% [4.0%, 24.6%] | 1.9% [0.5%, 3.8%] |
| Silent errors among accepted outputs | 11.8% [4.0%, 24.6%] | 11.8% [4.0%, 24.6%] | 2.3% [0.6%, 4.8%] |
| Coverage (accepted / outputs) | 100.0% [100.0%, 100.0%] | 100.0% [100.0%, 100.0%] | 84.5% [73.0%, 93.1%] |
| Accuracy of accepted outputs | 88.2% [75.4%, 96.0%] | 88.2% [75.4%, 96.0%] | 97.7% [95.2%, 99.4%] |
| Detection recall (documents) | 86.4% [70.6%, 100.0%] | 86.4% [70.6%, 100.0%] | 86.4% [70.6%, 100.0%] |
| Detection recall (slots; dropped rows are invisible) | 40.9% [29.2%, 55.3%] | 40.9% [29.2%, 55.3%] | 40.9% [29.2%, 55.3%] |
| False-alarm rate (first pass) | 11.1% [5.9%, 18.9%] | 11.1% [5.9%, 18.9%] | 11.1% [5.9%, 18.9%] |
| False-alarm rate (final) | 0.0% [0.0%, 0.0%] | 0.0% [0.0%, 0.0%] | 7.9% [2.9%, 15.0%] |
| Diagnosis accuracy | n/a | n/a | 100.0% [100.0%, 100.0%] |
| Recovery success rate | n/a | 28.5% [14.8%, 45.9%] | 21.7% [11.4%, 33.0%] |
| **Verified-recovery precision** | n/a | n/a | 100.0% [100.0%, 100.0%] |
| First-pass verified precision | n/a | n/a | 97.6% [94.6%, 99.4%] |
| Cost per document (USD) | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] |
| Latency per document (s) | 4.30 [1.59, 8.45] | 12.99 [4.86, 25.53] | 14.33 [6.33, 25.11] |
| Outputs / silent failures (counts) | 356 / 42 | 356 / 42 | 368 / 7 |
| Jobs that ended in an error (tool failure) | 0 | 0 | 0 |

## By fault type

| Subset | n | A silent failure | B silent failure | C silent failure | A field F1 | B field F1 | C field F1 |
|---|---|---|---|---|---|---|---|
| blur | 5 | 21.2% [2.7%, 88.9%] | 21.2% [2.7%, 88.9%] | 0.0% [0.0%, 0.0%] | 0.403 [0.018, 0.816] | 0.403 [0.018, 0.816] | 0.551 [0.210, 0.859] |
| downscale | 3 | 4.2% [0.0%, 15.4%] | 4.2% [0.0%, 15.4%] | 2.1% [0.0%, 7.7%] | 0.920 [0.759, 1.000] | 0.920 [0.759, 1.000] | 0.920 [0.759, 1.000] |
| jpeg | 5 | 2.4% [0.0%, 5.6%] | 2.4% [0.0%, 5.6%] | 2.4% [0.0%, 5.6%] | 0.964 [0.937, 0.983] | 0.964 [0.937, 0.983] | 0.964 [0.937, 0.983] |
| low_contrast | 3 | 0.0% [0.0%, 0.0%] | 0.0% [0.0%, 0.0%] | 0.0% [0.0%, 0.0%] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] |
| motion_blur | 3 | 80.0% [66.7%, 100.0%] | 80.0% [66.7%, 100.0%] | 0.0% [0.0%, 0.0%] | 0.029 [0.000, 0.074] | 0.029 [0.000, 0.074] | 0.029 [0.000, 0.074] |
| noise | 3 | 16.7% [0.0%, 100.0%] | 16.7% [0.0%, 100.0%] | 0.0% [0.0%, 0.0%] | 0.652 [0.000, 0.909] | 0.652 [0.000, 0.909] | 0.652 [0.000, 0.909] |
| occlusion | 5 | 0.0% [0.0%, 0.0%] | 0.0% [0.0%, 0.0%] | 0.0% [0.0%, 0.0%] | 0.919 [0.769, 0.993] | 0.919 [0.769, 0.993] | 0.926 [0.779, 1.000] |
| rotation | 3 | 65.6% [0.0%, 100.0%] | 65.6% [0.0%, 100.0%] | 11.8% [0.0%, 28.6%] | 0.250 [0.000, 0.452] | 0.250 [0.000, 0.452] | 0.311 [0.111, 0.452] |

## By severity

| Subset | n | A silent failure | B silent failure | C silent failure | A field F1 | B field F1 | C field F1 |
|---|---|---|---|---|---|---|---|
| high | 9 | 34.5% [7.9%, 70.7%] | 34.5% [7.9%, 70.7%] | 5.8% [2.2%, 8.2%] | 0.458 [0.177, 0.743] | 0.458 [0.177, 0.743] | 0.488 [0.218, 0.757] |
| low | 8 | 0.0% [0.0%, 0.0%] | 0.0% [0.0%, 0.0%] | 0.0% [0.0%, 0.0%] | 0.925 [0.806, 0.994] | 0.925 [0.806, 0.994] | 0.925 [0.806, 0.994] |
| medium | 13 | 10.5% [3.5%, 24.7%] | 10.5% [3.5%, 24.7%] | 1.5% [0.0%, 5.4%] | 0.661 [0.403, 0.855] | 0.661 [0.403, 0.855] | 0.711 [0.495, 0.877] |

## Paired comparisons on `all`

Differences are second minus first, with 95% paired-bootstrap intervals. p-values are exact McNemar (binary outcomes) or Wilcoxon signed-rank (per-document values); `p (Holm)` corrects for every test in this table.

| Pair | Test | n changed | p | p (Holm) |
|---|---|---|---|---|
| A vs C | case_has_silent_failure (McNemar) | 9 | 0.0039 | 0.0430 |
| A vs C | total_exact_match (McNemar) | 3 | 0.2500 | 1.0000 |
| A vs C | per_case_field_f1 (Wilcoxon) | 7 | 0.0156 | 0.1406 |
| A vs C | per_case_silent_rate (Wilcoxon) | 12 | 0.0005 | 0.0063 |
| A vs C | per_case_latency_s (Wilcoxon) | 60 | 0.0000 | 0.0000 |
| B vs C | case_has_silent_failure (McNemar) | 9 | 0.0039 | 0.0430 |
| B vs C | total_exact_match (McNemar) | 3 | 0.2500 | 1.0000 |
| B vs C | per_case_field_f1 (Wilcoxon) | 7 | 0.0156 | 0.1406 |
| B vs C | per_case_silent_rate (Wilcoxon) | 12 | 0.0005 | 0.0063 |
| B vs C | per_case_latency_s (Wilcoxon) | 60 | 0.4775 | 1.0000 |
| A vs B | case_has_silent_failure (McNemar) | 0 | 1.0000 | 1.0000 |
| A vs B | total_exact_match (McNemar) | 0 | 1.0000 | 1.0000 |
| A vs B | per_case_field_f1 (Wilcoxon) | 0 | 1.0000 | 1.0000 |
| A vs B | per_case_silent_rate (Wilcoxon) | 0 | 1.0000 | 1.0000 |
| A vs B | per_case_latency_s (Wilcoxon) | 60 | 0.0000 | 0.0000 |

| Pair | Difference in | Estimate [95% interval] |
|---|---|---|
| A vs C | **Silent failure rate** (wrong accepted / all outputs) | -4.0% [-8.8%, -1.0%] |
| A vs C | Field F1 | 0.011 [0.003, 0.022] |
| A vs C | Total exact match | 5.0% [0.0%, 11.7%] |
| A vs C | Latency per document (s) | 5.38 [2.53, 9.13] |
| B vs C | **Silent failure rate** (wrong accepted / all outputs) | -4.0% [-8.8%, -1.0%] |
| B vs C | Field F1 | 0.011 [0.003, 0.022] |
| B vs C | Total exact match | 5.0% [0.0%, 11.7%] |
| B vs C | Latency per document (s) | -0.47 [-2.11, 1.13] |
| A vs B | **Silent failure rate** (wrong accepted / all outputs) | 0.0% [0.0%, 0.0%] |
| A vs B | Field F1 | 0.000 [0.000, 0.000] |
| A vs B | Total exact match | 0.0% [0.0%, 0.0%] |
| A vs B | Latency per document (s) | 5.85 [3.12, 10.15] |

## Paired comparisons on `faulted`

Differences are second minus first, with 95% paired-bootstrap intervals. p-values are exact McNemar (binary outcomes) or Wilcoxon signed-rank (per-document values); `p (Holm)` corrects for every test in this table.

| Pair | Test | n changed | p | p (Holm) |
|---|---|---|---|---|
| A vs C | case_has_silent_failure (McNemar) | 9 | 0.0039 | 0.0430 |
| A vs C | total_exact_match (McNemar) | 3 | 0.2500 | 1.0000 |
| A vs C | per_case_field_f1 (Wilcoxon) | 7 | 0.0156 | 0.1250 |
| A vs C | per_case_silent_rate (Wilcoxon) | 12 | 0.0005 | 0.0063 |
| A vs C | per_case_latency_s (Wilcoxon) | 30 | 0.0000 | 0.0000 |
| B vs C | case_has_silent_failure (McNemar) | 9 | 0.0039 | 0.0430 |
| B vs C | total_exact_match (McNemar) | 3 | 0.2500 | 1.0000 |
| B vs C | per_case_field_f1 (Wilcoxon) | 7 | 0.0156 | 0.1250 |
| B vs C | per_case_silent_rate (Wilcoxon) | 12 | 0.0005 | 0.0063 |
| B vs C | per_case_latency_s (Wilcoxon) | 30 | 0.0137 | 0.1230 |
| A vs B | case_has_silent_failure (McNemar) | 0 | 1.0000 | 1.0000 |
| A vs B | total_exact_match (McNemar) | 0 | 1.0000 | 1.0000 |
| A vs B | per_case_field_f1 (Wilcoxon) | 0 | 1.0000 | 1.0000 |
| A vs B | per_case_silent_rate (Wilcoxon) | 0 | 1.0000 | 1.0000 |
| A vs B | per_case_latency_s (Wilcoxon) | 30 | 0.0000 | 0.0000 |

| Pair | Difference in | Estimate [95% interval] |
|---|---|---|
| A vs C | **Silent failure rate** (wrong accepted / all outputs) | -9.9% [-21.5%, -2.7%] |
| A vs C | Field F1 | 0.026 [0.007, 0.052] |
| A vs C | Total exact match | 10.0% [0.0%, 20.0%] |
| A vs C | Latency per document (s) | 10.03 [4.74, 17.01] |
| B vs C | **Silent failure rate** (wrong accepted / all outputs) | -9.9% [-21.5%, -2.7%] |
| B vs C | Field F1 | 0.026 [0.007, 0.052] |
| B vs C | Total exact match | 10.0% [0.0%, 20.0%] |
| B vs C | Latency per document (s) | 1.34 [-1.81, 4.20] |
| A vs B | **Silent failure rate** (wrong accepted / all outputs) | 0.0% [0.0%, 0.0%] |
| A vs B | Field F1 | 0.000 [0.000, 0.000] |
| A vs B | Total exact match | 0.0% [0.0%, 0.0%] |
| A vs B | Latency per document (s) | 8.69 [3.27, 17.06] |

