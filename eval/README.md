# VERIX evaluation harness

`make eval-pilot` runs Systems A, B and C on 30 clean and 30 faulted documents of the **dev** split. `make eval-full` runs the **test** split.
`make figures` draws figures from the latest saved run. Every run saves `eval/results/<run_id>/` (manifest, per-case observations, metrics, tables).
Numbers in docs, figures and the UI come only from those files (CLAUDE.md rule 5).

## What is evaluated
- **Data:** synthetic invoices rendered from a seed, so the ground truth is what the page prints (ASSUMPTIONS A11). Only the manifest
  (`eval/datasets/manifests/`) is committed; pages are re-rendered and checked against a hash. Split by document, stratified by fault and severity.
- **Faults:** F1 image faults on a severity grid (blur, motion blur, JPEG, downscale, rotation, low contrast, noise, occlusion). F2 to F5 are not in the grid yet.
- **Systems** (TRD 8.3): A single pass. B blind retry (same step, same settings, same attempt budget as C). C VERIX (diagnosis, rule policy, independent gate).
  All three share extraction code, OCR engines, validators and configuration; only the healing differs. The harness refuses to run if B's and C's budgets differ.

## Definitions (the code is `eval/metrics/definitions.py`; tests work them out by hand)
Per output *slot* (a header field, or a line-item cell). *truth* is the value the page prints, or none (currency and discount are not printed).
Line-item rows are matched to printed rows by content, so one dropped row does not make later rows wrong.

| Term | Meaning |
|---|---|
| output | the value the system presents for the slot (for A and B the last reading; for C the gate's current value, none when unresolved) |
| correct / wrong | output equals truth after normalisation / output differs from truth, or the page prints nothing there |
| accepted | A and B: every output (validators log only). C: only `verified` and `recovered` fields |
| silent failure | accepted and wrong |

| Metric | Definition |
|---|---|
| **Silent failure rate** | silent failures / all outputs |
| Field F1 | micro F1 over slots: 2TP / (2TP + FP + FN); FN counts wrong and missing values |
| Total exact match | documents whose total output equals the printed total / documents that print a total |
| Detection recall (documents) | faulted documents whose first reading had at least one error and that the first-pass gate raised a flag on / faulted documents whose first reading had an error. This is the PRD's "injected failures flagged / injected failures" |
| Detection recall (slots) | faulted documents: slots whose first reading was wrong or missing and that the first-pass gate did not verify / slots whose first reading was wrong or missing |
| False-alarm rate | first pass: correct first readings the gate did not verify / correct first readings. Final: correct outputs not accepted / correct outputs |
| Diagnosis accuracy | C only: first diagnosis of a failing slot equals the injected fault category / diagnosed failing slots |
| Recovery success rate | slots whose first reading was wrong or missing (the page prints a value) and that had at least one recovery attempt, that end correct and accepted / such slots. A slot that was already right and merely flagged is not a recovery. |
| **Verified-recovery precision** | C only: `recovered` slots that are correct / `recovered` slots |
| Cost, latency | recovery cost per document (USD; 0 while no model is called); wall-clock seconds per document, and the difference from A |
| Risk-coverage | accuracy of the top-k outputs ranked by extraction confidence, against k / outputs; a second curve for C starts with the gate's accepted outputs |

A metric whose denominator is zero is reported as `n/a`, never as 0. Metrics that need a gate decision are `n/a` for A and B.

## Statistics
95% percentile bootstrap, 10,000 seeded resamples of **documents** (fields in a document are not independent), paired across systems.
Exact McNemar for binary per-document outcomes, Wilcoxon signed-rank for per-document values, Holm correction within each comparison table.
Implemented in `eval/metrics/stats.py` and tested against published values.

## Rules
- The pilot runs only on `dev` and the full run only on `test`; thresholds are tuned on `dev` and never on `test`.
- A run saves the commit (and a hash of any uncommitted diff), the config hash, tool versions, seeds, the dataset hash and an outcome hash that excludes wall-clock time.
- Latency is measured under parallel workers and is noisy; read it as an order of magnitude.

## System D: learned diagnosis and policy (P9, optional)
`make episodes` logs recovery episodes on the train and dev splits (never test); `make learn` trains the diagnosis classifier and the LinUCB policy on train, checks them on the dev log, and writes `eval/models/*.json` plus a report in `eval/results/learn-*`. `make eval-pilot` with `--systems A,B,C,D` then runs D end to end through the same harness, gate and metrics as the others. The design, the labels and the limits are in `docs/ASSUMPTIONS.md` A13. A saved run manifest lists the hashes of the model files it used. Training labels and rewards use the ground truth; inference never does.
