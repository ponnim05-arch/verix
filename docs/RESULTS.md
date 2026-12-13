# VERIX results (P10)

**Synthetic data, image faults of category F1 only, rule-based extraction, no language model called.** 328 test documents (160 clean, 168 faulted) from `synth-v1`. These results do not describe real invoices. Read the limitations before quoting any number.

Every number below is read from a saved run in `eval/results/` by `eval/reports/results_md.py`; none is typed in. Intervals are 95% bootstrap intervals that resample documents (10,000 resamples, seed 20260101). Differences are second system minus first, on the same documents.

## 1. Hypotheses

Decision rules were written and committed before the test split was run (`docs/ASSUMPTIONS.md` A14).

| Hypothesis | Priority | Verdict | Evidence |
|---|---|---|---|
| H1 | MUST | **supported** | Silent failure rate, all test documents (C minus A: -4.7% [-6.5%, -3.2%]; C minus B: -4.7% [-6.5%, -3.2%]). |
| H2 | MUST | **supported** | Recoverable failures resolved per recovery second, C minus B: 0.030 [0.018, 0.048]; recovery success rate, C minus B: 10.8% [7.1%, 14.7%]. Cost is recovery time because no model is called (USD cost is 0). |
| H3 | SHOULD | **untested** | An LLM-judge-only verifier needs a language model. None is called in this build, so the comparison was not built or run, and nothing was simulated in its place. |
| H4 | COULD | **not supported** | D minus C, all test documents: field F1 -0.003 [-0.006, -0.001]; silent failure rate -0.0% [-0.1%, 0.0%] (a loss is shown on field F1). Latency per document -4.54 [-6.07, -3.15] (reported, does not decide H4). |

H2 counts (deterministic; the per-second metrics divide these by wall-clock recovery time, which varies a little between runs):

| System | Recoverable failures a retry ran for | Resolved | Seconds in recovery |
|---|---|---|---|
| B blind retry | 594 | 0 | 1834 |
| C VERIX (rules) | 518 | 56 | 1850 |
| D VERIX (learned) | 244 | 33 | 360 |

- **H1** VERIX lowers the silent failure rate against a baseline and a blind-retry agent.
- **H2** Targeted recovery resolves more failures per unit cost than blind retry.
- **H3** Independent verifiers give fewer false "verified" outcomes than an LLM-judge-only verifier.
- **H4** A learned diagnosis and policy matches or beats the rules on held-out documents.

### What the numbers say

- **The gain is the gate holding values back, not recovery.** Silent failure rate falls from 6.0% [4.4%, 8.0%] (A) to 1.3% [0.9%, 1.8%] (C); on faulted pages 13.4% [9.7%, 17.8%] to 2.4% [1.4%, 3.5%]. On clean pages A and C are the same (0.5% [0.3%, 0.8%] against 0.5% [0.3%, 0.8%]): the gate does not catch the clean-page leaks (the glyph-ambiguity cases in limitation 6). The price is coverage: C stands behind 92.0% [89.7%, 94.1%] of outputs (83.3% [78.2%, 87.8%] on faulted pages) and holds back 4.0% [2.8%, 5.3%] of correct values.
- **Recovery rescues few fields.** C ran a retry for 518 recoverable failures and resolved 56 (10.8% [7.1%, 14.7%]). Field F1 rises by 0.007 [0.004, 0.011] over A. Most of what is wrong stays held for review rather than being fixed.
- **H2 is won against a baseline that cannot win.** Blind retry resolved 0 of 594: with deterministic OCR a retry re-reads the same pixels and returns the same value, so B is identical to A on every accuracy metric while spending 5.59 [4.11, 7.29] s per document in recovery. The H2 verdict is true, and it is also a weak test: it would not separate targeted recovery from a smarter blind retry (for example one that varies the engine settings each time).
- **D is faster and not better.** D ran 244 retries against C's 518 and spent 1.10 [0.73, 1.57] s per document in recovery against 5.64 [4.23, 7.19] s. Its field F1 is -0.003 [-0.006, -0.001] against C, and silent failure rate -0.0% [-0.1%, 0.0%]. C stays the product; D is an option when time matters more than the last few correct fields.
- **Targeting beats chance, a little.** Against a random valid action, C's recovery success rate differs by 2.5% [0.6%, 4.8%] and its time in recovery per document differs by -3.63 [-4.78, -2.57] s (C minus C-random). Silent failure rate is the same, because the gate decides every value whichever action produced it.
- **The learned policy, not the learned diagnosis, costs the small F1 loss.** Learned diagnosis with the rule policy (D-diag) against C: field F1 -0.000 [-0.001, 0.000]. Rules diagnosis with the learned policy (D-pol) against C: field F1 -0.003 [-0.005, -0.001]. The bandit declines retries that the rules would have made, which saves time and loses a few correct values.

## 2. Main results (test split)

Source: `eval/results/full-20261213T145019Z-71939f12` (`metrics.json`, subsets `all`, `clean`, `faulted`).

### All documents (328)

| Metric | A single pass | B blind retry | C VERIX (rules) | D VERIX (learned) |
|---|---|---|---|---|
| **Silent failure rate** (wrong accepted / all outputs) | 6.0% [4.4%, 8.0%] | 6.0% [4.4%, 8.0%] | 1.3% [0.9%, 1.8%] | 1.3% [0.9%, 1.8%] |
| Silent errors among accepted outputs | 6.0% [4.4%, 8.0%] | 6.0% [4.4%, 8.0%] | 1.4% [0.9%, 2.0%] | 1.4% [0.9%, 2.0%] |
| Field F1 | 0.856 [0.826, 0.883] | 0.856 [0.826, 0.883] | 0.864 [0.835, 0.890] | 0.860 [0.831, 0.886] |
| Total exact match | 83.2% [79.3%, 87.2%] | 83.2% [79.3%, 87.2%] | 84.5% [80.5%, 88.1%] | 84.5% [80.5%, 88.1%] |
| Coverage (accepted / outputs) | 100.0% [100.0%, 100.0%] | 100.0% [100.0%, 100.0%] | 92.0% [89.7%, 94.1%] | 91.3% [88.9%, 93.4%] |
| Accuracy of accepted outputs | 94.0% [92.0%, 95.6%] | 94.0% [92.0%, 95.6%] | 98.6% [98.0%, 99.1%] | 98.6% [98.0%, 99.1%] |
| Detection recall (documents) | 92.8% [87.8%, 96.9%] | 92.8% [87.8%, 96.9%] | 92.8% [87.8%, 96.9%] | 92.8% [87.8%, 96.9%] |
| False-alarm rate (final) | 0.0% [0.0%, 0.0%] | 0.0% [0.0%, 0.0%] | 4.0% [2.8%, 5.3%] | 4.5% [3.2%, 5.9%] |
| Recovery success rate | n/a | 0.0% [0.0%, 0.0%] | 10.8% [7.1%, 14.7%] | 13.5% [7.2%, 20.0%] |
| **Verified-recovery precision** | n/a | n/a | 95.8% [91.0%, 99.1%] | 93.9% [84.4%, 100.0%] |
| Time in recovery per document (s) | 0.00 [0.00, 0.00] | 5.59 [4.11, 7.29] | 5.64 [4.23, 7.19] | 1.10 [0.73, 1.57] |
| Failures resolved per recovery second | n/a | 0.000 [0.000, 0.000] | 0.030 [0.018, 0.048] | 0.091 [0.041, 0.160] |
| Latency per document (s) | 2.90 [2.17, 3.74] | 8.69 [6.48, 11.23] | 8.74 [6.62, 11.08] | 4.20 [3.36, 5.15] |

### Faulted documents (168)

| Metric | A single pass | B blind retry | C VERIX (rules) | D VERIX (learned) |
|---|---|---|---|---|
| **Silent failure rate** (wrong accepted / all outputs) | 13.4% [9.7%, 17.8%] | 13.4% [9.7%, 17.8%] | 2.4% [1.4%, 3.5%] | 2.4% [1.4%, 3.5%] |
| Silent errors among accepted outputs | 13.4% [9.7%, 17.8%] | 13.4% [9.7%, 17.8%] | 2.9% [1.7%, 4.3%] | 2.9% [1.7%, 4.3%] |
| Field F1 | 0.714 [0.657, 0.766] | 0.714 [0.657, 0.766] | 0.730 [0.677, 0.780] | 0.723 [0.668, 0.774] |
| Total exact match | 67.3% [60.1%, 74.4%] | 67.3% [60.1%, 74.4%] | 69.6% [62.5%, 76.2%] | 69.6% [62.5%, 76.2%] |
| Coverage (accepted / outputs) | 100.0% [100.0%, 100.0%] | 100.0% [100.0%, 100.0%] | 83.3% [78.2%, 87.8%] | 81.9% [76.7%, 86.5%] |
| Accuracy of accepted outputs | 86.6% [82.2%, 90.3%] | 86.6% [82.2%, 90.3%] | 97.1% [95.7%, 98.3%] | 97.1% [95.7%, 98.3%] |
| Detection recall (documents) | 92.8% [88.0%, 96.9%] | 92.8% [88.0%, 96.9%] | 92.8% [88.0%, 96.9%] | 92.8% [88.0%, 96.9%] |
| False-alarm rate (final) | 0.0% [0.0%, 0.0%] | 0.0% [0.0%, 0.0%] | 7.8% [5.1%, 11.2%] | 8.7% [5.9%, 12.1%] |
| Recovery success rate | n/a | 0.0% [0.0%, 0.0%] | 10.8% [7.3%, 14.8%] | 13.5% [7.2%, 19.9%] |
| **Verified-recovery precision** | n/a | n/a | 95.4% [90.3%, 99.0%] | 93.9% [84.6%, 100.0%] |
| Time in recovery per document (s) | 0.00 [0.00, 0.00] | 8.46 [5.68, 11.71] | 10.52 [7.88, 13.34] | 2.15 [1.44, 3.03] |
| Failures resolved per recovery second | n/a | 0.000 [0.000, 0.000] | 0.032 [0.018, 0.050] | 0.091 [0.042, 0.160] |
| Latency per document (s) | 4.33 [2.94, 5.94] | 13.01 [8.84, 17.87] | 15.08 [11.16, 19.42] | 6.72 [5.12, 8.49] |

### Clean documents (160)

| Metric | A single pass | B blind retry | C VERIX (rules) | D VERIX (learned) |
|---|---|---|---|---|
| **Silent failure rate** (wrong accepted / all outputs) | 0.5% [0.3%, 0.8%] | 0.5% [0.3%, 0.8%] | 0.5% [0.3%, 0.8%] | 0.5% [0.3%, 0.8%] |
| Silent errors among accepted outputs | 0.5% [0.3%, 0.8%] | 0.5% [0.3%, 0.8%] | 0.5% [0.3%, 0.8%] | 0.5% [0.3%, 0.8%] |
| Field F1 | 0.984 [0.980, 0.987] | 0.984 [0.980, 0.987] | 0.984 [0.980, 0.987] | 0.984 [0.980, 0.987] |
| Total exact match | 100.0% [100.0%, 100.0%] | 100.0% [100.0%, 100.0%] | 100.0% [100.0%, 100.0%] | 100.0% [100.0%, 100.0%] |
| Coverage (accepted / outputs) | 100.0% [100.0%, 100.0%] | 100.0% [100.0%, 100.0%] | 98.6% [98.2%, 99.0%] | 98.4% [97.9%, 98.8%] |
| Accuracy of accepted outputs | 99.5% [99.2%, 99.7%] | 99.5% [99.2%, 99.7%] | 99.5% [99.2%, 99.7%] | 99.5% [99.2%, 99.7%] |
| Detection recall (documents) | n/a | n/a | n/a | n/a |
| False-alarm rate (final) | 0.0% [0.0%, 0.0%] | 0.0% [0.0%, 0.0%] | 1.4% [1.0%, 1.8%] | 1.7% [1.2%, 2.1%] |
| Recovery success rate | n/a | 0.0% [0.0%, 0.0%] | n/a | n/a |
| **Verified-recovery precision** | n/a | n/a | 100.0% [100.0%, 100.0%] | n/a |
| Time in recovery per document (s) | 0.00 [0.00, 0.00] | 2.58 [2.54, 2.61] | 0.53 [0.37, 0.70] | 0.00 [0.00, 0.00] |
| Failures resolved per recovery second | n/a | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | n/a |
| Latency per document (s) | 1.40 [1.38, 1.42] | 4.15 [4.10, 4.20] | 2.09 [1.92, 2.26] | 1.56 [1.54, 1.59] |

Counts behind the silent failure rate (all documents):

| System | Field outputs | Wrong and accepted | Accepted | Jobs ended in a tool error |
|---|---|---|---|---|
| A single pass | 4891 | 294 | 4891 | 0 |
| B blind retry | 4891 | 294 | 4891 | 0 |
| C VERIX (rules) | 4924 | 65 | 4532 | 0 |
| D VERIX (learned) | 4914 | 64 | 4486 | 0 |

Reading the table: A and B accept every output, so for them "accepted" means "returned". C and D accept only what passes the verification gate, and the gate is the only path to verified or recovered. Coverage is the price of that: the share of outputs C and D are willing to stand behind.

## 3. Paired comparisons

Intervals are paired bootstrap; p-values are exact McNemar (binary outcomes) or Wilcoxon signed-rank (per-document values), Holm-corrected within the subset.

| Pair | Difference in | Estimate [95% interval] |
|---|---|---|
| A vs C | **Silent failure rate** (wrong accepted / all outputs) | -4.7% [-6.5%, -3.2%] |
| A vs C | Field F1 | 0.007 [0.004, 0.011] |
| A vs C | Coverage (accepted / outputs) | -8.0% [-10.3%, -5.9%] |
| A vs C | Accuracy of accepted outputs | 4.6% [3.1%, 6.3%] |
| A vs C | Recovery success rate | n/a |
| A vs C | Failures resolved per recovery second | n/a |
| A vs C | Time in recovery per document (s) | 5.64 [4.23, 7.19] |
| A vs C | Latency per document (s) | 5.84 [4.42, 7.39] |
| B vs C | **Silent failure rate** (wrong accepted / all outputs) | -4.7% [-6.5%, -3.2%] |
| B vs C | Field F1 | 0.007 [0.004, 0.011] |
| B vs C | Coverage (accepted / outputs) | -8.0% [-10.3%, -5.9%] |
| B vs C | Accuracy of accepted outputs | 4.6% [3.1%, 6.3%] |
| B vs C | Recovery success rate | 10.8% [7.1%, 14.7%] |
| B vs C | Failures resolved per recovery second | 0.030 [0.018, 0.048] |
| B vs C | Time in recovery per document (s) | 0.05 [-0.74, 0.87] |
| B vs C | Latency per document (s) | 0.05 [-0.74, 0.86] |
| A vs B | **Silent failure rate** (wrong accepted / all outputs) | 0.0% [0.0%, 0.0%] |
| A vs B | Field F1 | 0.000 [0.000, 0.000] |
| A vs B | Coverage (accepted / outputs) | 0.0% [0.0%, 0.0%] |
| A vs B | Accuracy of accepted outputs | 0.0% [0.0%, 0.0%] |
| A vs B | Recovery success rate | n/a |
| A vs B | Failures resolved per recovery second | n/a |
| A vs B | Time in recovery per document (s) | 5.59 [4.11, 7.29] |
| A vs B | Latency per document (s) | 5.79 [4.31, 7.49] |
| C vs D | **Silent failure rate** (wrong accepted / all outputs) | -0.0% [-0.1%, 0.0%] |
| C vs D | Field F1 | -0.003 [-0.006, -0.001] |
| C vs D | Coverage (accepted / outputs) | -0.7% [-1.1%, -0.4%] |
| C vs D | Accuracy of accepted outputs | 0.0% [-0.0%, 0.1%] |
| C vs D | Recovery success rate | 2.7% [-1.4%, 6.8%] |
| C vs D | Failures resolved per recovery second | 0.061 [0.018, 0.120] |
| C vs D | Time in recovery per document (s) | -4.54 [-6.08, -3.16] |
| C vs D | Latency per document (s) | -4.54 [-6.07, -3.15] |

| Pair | Test | n changed | p | p (Holm) |
|---|---|---|---|---|
| A vs C | case_has_silent_failure (McNemar) | 51 | 0.0000 | 0.0000 |
| A vs C | per_case_field_f1 (Wilcoxon) | 30 | 0.0000 | 0.0000 |
| A vs C | per_case_latency_s (Wilcoxon) | 328 | 0.0000 | 0.0000 |
| A vs C | per_case_silent_rate (Wilcoxon) | 64 | 0.0000 | 0.0000 |
| A vs C | total_exact_match (McNemar) | 4 | 0.1250 | 1.0000 |
| B vs C | case_has_silent_failure (McNemar) | 51 | 0.0000 | 0.0000 |
| B vs C | per_case_field_f1 (Wilcoxon) | 30 | 0.0000 | 0.0000 |
| B vs C | per_case_latency_s (Wilcoxon) | 328 | 0.1525 | 1.0000 |
| B vs C | per_case_silent_rate (Wilcoxon) | 64 | 0.0000 | 0.0000 |
| B vs C | total_exact_match (McNemar) | 4 | 0.1250 | 1.0000 |
| A vs B | case_has_silent_failure (McNemar) | 0 | 1.0000 | 1.0000 |
| A vs B | per_case_field_f1 (Wilcoxon) | 0 | 1.0000 | 1.0000 |
| A vs B | per_case_latency_s (Wilcoxon) | 328 | 0.0000 | 0.0000 |
| A vs B | per_case_silent_rate (Wilcoxon) | 0 | 1.0000 | 1.0000 |
| A vs B | total_exact_match (McNemar) | 0 | 1.0000 | 1.0000 |
| C vs D | case_has_silent_failure (McNemar) | 0 | 1.0000 | 1.0000 |
| C vs D | per_case_field_f1 (Wilcoxon) | 15 | 0.0012 | 0.0128 |
| C vs D | per_case_latency_s (Wilcoxon) | 327 | 0.0000 | 0.0000 |
| C vs D | per_case_silent_rate (Wilcoxon) | 4 | 0.8750 | 1.0000 |
| C vs D | total_exact_match (McNemar) | 0 | 1.0000 | 1.0000 |

## 4. Per fault type and severity

Only category F1 (image degradation) is injected. The other categories in the PRD (F2 to F4) are not covered, so there is no breakdown for them; fields the page never prints (currency, discount) are the only F5 cases and appear in the clean-page rows.

**Fault: **Silent failure rate** (wrong accepted / all outputs)**

| Fault | n | A single pass | B blind retry | C VERIX (rules) | D VERIX (learned) |
|---|---|---|---|---|---|
| blur | 21 | 22.4% [9.7%, 44.6%] | 22.4% [9.7%, 44.6%] | 2.2% [0.0%, 4.7%] | 2.2% [0.0%, 4.7%] |
| downscale | 21 | 2.4% [0.3%, 5.1%] | 2.4% [0.3%, 5.1%] | 0.9% [0.0%, 2.3%] | 0.9% [0.0%, 2.3%] |
| jpeg | 21 | 0.5% [0.0%, 1.3%] | 0.5% [0.0%, 1.3%] | 0.3% [0.0%, 0.8%] | 0.3% [0.0%, 0.8%] |
| low_contrast | 21 | 0.9% [0.0%, 2.0%] | 0.9% [0.0%, 2.0%] | 0.6% [0.0%, 1.6%] | 0.6% [0.0%, 1.6%] |
| motion_blur | 21 | 66.4% [57.8%, 75.8%] | 66.4% [57.8%, 75.8%] | 1.6% [0.0%, 4.6%] | 1.6% [0.0%, 4.6%] |
| noise | 21 | 19.9% [12.6%, 30.4%] | 19.9% [12.6%, 30.4%] | 0.0% [0.0%, 0.0%] | 0.0% [0.0%, 0.0%] |
| occlusion | 21 | 2.5% [0.6%, 5.0%] | 2.5% [0.6%, 5.0%] | 2.2% [0.3%, 4.6%] | 2.2% [0.3%, 4.6%] |
| rotation | 21 | 46.7% [27.2%, 64.9%] | 46.7% [27.2%, 64.9%] | 15.7% [9.6%, 21.7%] | 15.7% [9.5%, 21.6%] |

**Fault: Field F1**

| Fault | n | A single pass | B blind retry | C VERIX (rules) | D VERIX (learned) |
|---|---|---|---|---|---|
| blur | 21 | 0.466 [0.244, 0.660] | 0.466 [0.244, 0.660] | 0.540 [0.355, 0.702] | 0.538 [0.352, 0.700] |
| downscale | 21 | 0.938 [0.899, 0.967] | 0.938 [0.899, 0.967] | 0.949 [0.917, 0.974] | 0.949 [0.917, 0.973] |
| jpeg | 21 | 0.984 [0.975, 0.992] | 0.984 [0.975, 0.992] | 0.984 [0.975, 0.992] | 0.984 [0.975, 0.992] |
| low_contrast | 21 | 0.987 [0.975, 0.996] | 0.987 [0.975, 0.996] | 0.987 [0.975, 0.996] | 0.987 [0.975, 0.996] |
| motion_blur | 21 | 0.160 [0.078, 0.237] | 0.160 [0.078, 0.237] | 0.164 [0.079, 0.241] | 0.164 [0.079, 0.241] |
| noise | 21 | 0.602 [0.435, 0.740] | 0.602 [0.435, 0.740] | 0.615 [0.444, 0.759] | 0.602 [0.435, 0.740] |
| occlusion | 21 | 0.913 [0.856, 0.961] | 0.913 [0.856, 0.961] | 0.913 [0.856, 0.961] | 0.913 [0.856, 0.961] |
| rotation | 21 | 0.377 [0.261, 0.490] | 0.377 [0.261, 0.490] | 0.433 [0.342, 0.520] | 0.377 [0.261, 0.490] |

**Severity: **Silent failure rate** (wrong accepted / all outputs)**

| Severity | n | A single pass | B blind retry | C VERIX (rules) | D VERIX (learned) |
|---|---|---|---|---|---|
| high | 56 | 21.6% [12.2%, 33.1%] | 21.6% [12.2%, 33.1%] | 4.1% [2.0%, 6.5%] | 4.0% [2.0%, 6.4%] |
| low | 56 | 9.0% [3.6%, 15.5%] | 9.0% [3.6%, 15.5%] | 0.6% [0.1%, 1.3%] | 0.6% [0.1%, 1.3%] |
| medium | 56 | 12.2% [7.7%, 18.0%] | 12.2% [7.7%, 18.0%] | 3.1% [1.1%, 5.9%] | 3.1% [1.1%, 5.9%] |

**Severity: Field F1**

| Severity | n | A single pass | B blind retry | C VERIX (rules) | D VERIX (learned) |
|---|---|---|---|---|---|
| high | 56 | 0.566 [0.445, 0.679] | 0.566 [0.445, 0.679] | 0.591 [0.475, 0.698] | 0.574 [0.452, 0.686] |
| low | 56 | 0.842 [0.772, 0.902] | 0.842 [0.772, 0.902] | 0.849 [0.778, 0.910] | 0.843 [0.773, 0.904] |
| medium | 56 | 0.709 [0.610, 0.794] | 0.709 [0.610, 0.794] | 0.730 [0.642, 0.807] | 0.728 [0.639, 0.806] |

## 5. Figures

![Silent failure rate with 95% intervals](../eval/results/full-20261213T145019Z-71939f12/figures/silent_failure.png)
*Silent failure rate with 95% intervals.*

![Risk-coverage curve: silent failure among accepted outputs against coverage](../eval/results/full-20261213T145019Z-71939f12/figures/risk_coverage.png)
*Risk-coverage curve: silent failure among accepted outputs against coverage.*

![Silent failure rate by fault type](../eval/results/full-20261213T145019Z-71939f12/figures/by_fault.png)
*Silent failure rate by fault type.*

## 6. Ablations

Source: `eval/results/ablation-20261213T160442Z-3db9b23f`. Each variant changes one component of C or D and goes through the same gate. Defined before the run in A14.

- **C-random**: rules diagnosis, then a random valid action (is targeting better than chance?).
- **D-diag**: learned diagnosis with the rule policy (rules against trained diagnosis).
- **D-pol**: rules diagnosis with the learned bandit policy.
- The LLM-judge-only verifier ablation was **not run** (no language model; see H3).

| Metric | C VERIX (rules) | D VERIX (learned) | C-random | D-diag | D-pol |
|---|---|---|---|---|---|
| **Silent failure rate** (wrong accepted / all outputs) | 1.3% [0.9%, 1.8%] | 1.3% [0.9%, 1.8%] | 1.3% [0.9%, 1.8%] | 1.3% [0.9%, 1.8%] | 1.3% [0.9%, 1.8%] |
| Silent errors among accepted outputs | 1.4% [0.9%, 2.0%] | 1.4% [0.9%, 2.0%] | 1.4% [0.9%, 2.0%] | 1.4% [0.9%, 2.0%] | 1.4% [0.9%, 2.0%] |
| Field F1 | 0.864 [0.835, 0.890] | 0.860 [0.831, 0.886] | 0.862 [0.833, 0.888] | 0.863 [0.835, 0.889] | 0.861 [0.831, 0.887] |
| Total exact match | 84.5% [80.5%, 88.1%] | 84.5% [80.5%, 88.1%] | 83.2% [79.3%, 87.2%] | 84.5% [80.5%, 88.1%] | 84.5% [80.5%, 88.1%] |
| Coverage (accepted / outputs) | 92.0% [89.7%, 94.1%] | 91.3% [88.9%, 93.4%] | 91.9% [89.6%, 94.0%] | 91.8% [89.5%, 93.9%] | 91.4% [89.0%, 93.5%] |
| Accuracy of accepted outputs | 98.6% [98.0%, 99.1%] | 98.6% [98.0%, 99.1%] | 98.6% [98.0%, 99.1%] | 98.6% [98.0%, 99.1%] | 98.6% [98.0%, 99.1%] |
| Detection recall (documents) | 92.8% [87.8%, 96.9%] | 92.8% [87.8%, 96.9%] | 92.8% [87.8%, 96.9%] | 92.8% [87.8%, 96.9%] | 92.8% [87.8%, 96.9%] |
| False-alarm rate (final) | 4.0% [2.8%, 5.3%] | 4.5% [3.2%, 5.9%] | 4.1% [2.8%, 5.5%] | 4.2% [3.0%, 5.6%] | 4.4% [3.2%, 5.8%] |
| Recovery success rate | 10.8% [7.1%, 14.7%] | 13.5% [7.2%, 20.0%] | 8.3% [5.7%, 11.0%] | 11.4% [7.4%, 15.7%] | 13.3% [7.6%, 19.1%] |
| **Verified-recovery precision** | 95.8% [91.0%, 99.1%] | 93.9% [84.4%, 100.0%] | 94.9% [89.4%, 98.9%] | 95.1% [89.3%, 98.9%] | 94.6% [86.7%, 100.0%] |
| Time in recovery per document (s) | 5.47 [4.09, 6.99] | 1.05 [0.69, 1.51] | 9.10 [6.76, 11.61] | 4.37 [2.96, 5.85] | 1.60 [1.13, 2.17] |
| Failures resolved per recovery second | 0.031 [0.018, 0.049] | 0.096 [0.043, 0.168] | 0.014 [0.009, 0.022] | 0.037 [0.021, 0.063] | 0.071 [0.035, 0.118] |
| Latency per document (s) | 8.48 [6.40, 10.79] | 4.05 [3.22, 4.97] | 12.10 [9.16, 15.26] | 7.36 [5.28, 9.64] | 4.60 [3.71, 5.58] |

Paired differences (second minus first):

| Pair | Difference in | Estimate [95% interval] |
|---|---|---|
| C_random vs C | **Silent failure rate** (wrong accepted / all outputs) | -0.0% [-0.0%, -0.0%] |
| C_random vs C | Field F1 | 0.002 [0.000, 0.003] |
| C_random vs C | Recovery success rate | 2.5% [0.6%, 4.8%] |
| C_random vs C | Failures resolved per recovery second | 0.017 [0.009, 0.029] |
| C_random vs C | Time in recovery per document (s) | -3.63 [-4.78, -2.57] |
| C vs D_diag | **Silent failure rate** (wrong accepted / all outputs) | 0.0% [0.0%, 0.0%] |
| C vs D_diag | Field F1 | -0.000 [-0.001, 0.000] |
| C vs D_diag | Recovery success rate | 0.6% [-0.3%, 1.4%] |
| C vs D_diag | Failures resolved per recovery second | 0.006 [0.002, 0.015] |
| C vs D_diag | Time in recovery per document (s) | -1.10 [-1.50, -0.79] |
| C vs D_pol | **Silent failure rate** (wrong accepted / all outputs) | -0.0% [-0.1%, 0.0%] |
| C vs D_pol | Field F1 | -0.003 [-0.005, -0.001] |
| C vs D_pol | Recovery success rate | 2.5% [-1.0%, 5.8%] |
| C vs D_pol | Failures resolved per recovery second | 0.039 [0.011, 0.078] |
| C vs D_pol | Time in recovery per document (s) | -3.87 [-5.34, -2.52] |
| D_diag vs D | **Silent failure rate** (wrong accepted / all outputs) | -0.0% [-0.1%, 0.0%] |
| D_diag vs D | Field F1 | -0.003 [-0.006, -0.001] |
| D_diag vs D | Recovery success rate | 2.2% [-1.8%, 6.0%] |
| D_diag vs D | Failures resolved per recovery second | 0.059 [0.014, 0.120] |
| D_diag vs D | Time in recovery per document (s) | -3.32 [-4.81, -1.95] |
| D_pol vs D | **Silent failure rate** (wrong accepted / all outputs) | 0.0% [0.0%, 0.0%] |
| D_pol vs D | Field F1 | -0.001 [-0.001, -0.000] |
| D_pol vs D | Recovery success rate | 0.3% [-1.5%, 1.9%] |
| D_pol vs D | Failures resolved per recovery second | 0.025 [0.002, 0.065] |
| D_pol vs D | Time in recovery per document (s) | -0.55 [-0.93, -0.26] |
| C vs D | **Silent failure rate** (wrong accepted / all outputs) | -0.0% [-0.1%, 0.0%] |
| C vs D | Field F1 | -0.003 [-0.006, -0.001] |
| C vs D | Recovery success rate | 2.7% [-1.4%, 6.8%] |
| C vs D | Failures resolved per recovery second | 0.065 [0.019, 0.128] |
| C vs D | Time in recovery per document (s) | -4.42 [-5.92, -3.06] |

![Ablation silent failure rate](../eval/results/ablation-20261213T160442Z-3db9b23f/figures/silent_failure.png)
*Silent failure rate, ablation run.*

## 7. Reproducibility

| Run | Directory | Outcome hash | Code commit | Dirty tree |
|---|---|---|---|---|
| Full run | `full-20261213T145019Z-71939f12` | `71939f12179f30d7` | `50ba0b0b2a` | True |
| Rerun from scratch | `full-20261213T152743Z-71939f12` | `71939f12179f30d7` | `05d30865cc` | False |
| Ablation run | `ablation-20261213T160442Z-3db9b23f` | `3db9b23f99cc68ce` | `05d30865cc` | False |

The outcome hash covers every returned and accepted value of every field for every system; latency is excluded because it depends on the machine's load. The rerun from scratch **produced the same outcome hash**, and every count behind every metric is identical (all subsets, all systems), so every accuracy, silent-failure, coverage and recovery-success figure is identical. 122 metric cells differ between the two runs, all of them in `latency_per_doc_s`, `recovery_s_per_doc`, `resolved_per_recovery_s`: these divide by wall-clock seconds, which vary with machine load (the H2 verdict is **supported** in the rerun as well). Tables in this file are from the first run. Because outcomes are deterministic, a repeated run carries no new statistical information (`repetitions` is 1 in each manifest); the uncertainty shown comes from resampling documents.

The first full run's manifest says `dirty: True`: it started on the frozen commit `50ba0b0b2a`, and while it was running I edited documentation, `eval/runners/figures.py` and the new `eval/reports/` files, none of which the harness imports. They were committed before the rerun, which is clean. `git diff --name-only` between the two commits lists only those files and saved results.

Release candidate: local git tag `rc1`. The tag could not be pushed from this environment, so the code is identified by the commit above. Configuration hash: `9c45ee88450bc617`; dataset hash: `558eb51b27ce6e7e`; learned models: diagnosis `9bbfaaefdf4a`, policy `c2fa07982835`.

To regenerate: `make eval-full`, `make eval-ablation`, `make figures`, then `python -m eval.reports.results_md --full <run> --repeat <run> --ablation <run>` from `apps/api` with `PYTHONPATH=../..`.

## 8. Limitations

1. **Synthetic data only.** Every document is rendered by a generator (`synth-v1`), with one invoice layout family and one font. Nothing here measures performance on real invoices or receipts, and the faults are applied to clean pages, so a model that learns the generator's habits would look better than it is.
2. **One fault category.** Only F1 (image degradation: blur, motion blur, noise, JPEG, downscale, low contrast, occlusion, rotation, three severities each) is injected. F2 to F4 (layout, structural and semantic faults) are untested, and per-category breakdowns for them do not exist. F5 (field not on the page) arises only from fields the generator never prints.
3. **Deterministic, rule-based extraction.** OCR is Tesseract and extraction is rules. No language or vision model is called, the vision recovery action (R3) is off, and cost in dollars is 0 for every system. Hence H3 (an LLM-judge-only verifier) is untested, and H2 uses recovery time as its cost.
4. **Only two recovery actions exist for images (R1, R2).** Blind retry therefore differs from targeted recovery only in ordering and in stopping, and System B is close to System A because a retry of the same deterministic reading often returns the same value. The rest of the recovery menu (R3 to R6) is not exercised here.
5. **Untuned thresholds.** The detector, validator and gate thresholds in `configs/default.yaml` are placeholders. They were not tuned on the dev split for this run apart from the rule fixes recorded in A12, so the coverage and false-alarm numbers describe those placeholders, not an optimum.
6. **Known leaks of the gate remain.** `Iyer` read as `lyer` passes because the two letters are the same glyph in the font; rotated line-item tables are parsed into shifted columns and phantom rows, and a quantity without row arithmetic can be verified (A12). Silent failures are not zero for C and D.
7. **Detection recall at slot level is low by construction** because most failing slots are line-item cells of rows the extractor never produced, and nothing flags a row that was never read. The document-level recall is the fairer figure; both are reported.
8. **Latency is noisy.** It is wall-clock time with several documents processed in parallel on shared CPUs. Compare orders of magnitude only. It is excluded from the outcome hash.
9. **Recovery success definition changed once.** It originally counted fields that were already correct and merely flagged, which flattered blind retry. It now counts only fields whose first reading was wrong or missing and for which a retry ran. The change was made on dev before the test run (A14), and dev pilots saved before it use the old definition.
10. **Statistics.** The bootstrap resamples documents and treats them as independent. Documents derived from the same generator seed family are not strictly independent, and the 95% intervals do not cover dataset-construction uncertainty. Repetitions add nothing here because outcomes are deterministic.
11. **Figures and report code.** `eval/runners/figures.py` and `eval/reports/results_md.py` only format saved numbers; they were extended after the frozen commit and cannot change an outcome.

