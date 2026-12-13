# Contrast check (UI spec 3.1)

| Pair | Ratio | Target | Result |
|---|---|---|---|
| ink-900 on canvas | 16.07 | 4.5 | pass |
| ink-900 on surface | 17.23 | 4.5 | pass |
| ink-700 on surface | 11.32 | 4.5 | pass |
| ink-500 on surface (text-3) | 5.43 | 4.5 | pass |
| ink-500 on canvas | 5.06 | 4.5 | pass |
| ink-500 on sunk | 4.79 | 4.5 | pass |
| white on blue-600 | 5.86 | 4.5 | pass |
| white on blue-700 | 7.98 | 4.5 | pass |
| blue-600 on blue-50 | 5.14 | 4.5 | pass |
| blue-700 on blue-50 | 6.99 | 4.5 | pass |
| green-700 on green-50 | 4.65 | 4.5 | pass |
| amber-700 on amber-50 | 4.92 | 4.5 | pass |
| red-700 on red-50 | 5.31 | 4.5 | pass |
| green-700 on surface | 5.27 | 4.5 | pass |
| red-700 on surface | 6.22 | 4.5 | pass |
| line on surface (UI border) | 1.24 | 3.0 | FAIL |

Note: `--line` (1.24:1) is used only for decorative hairline dividers. Interactive control boundaries (inputs, selects, secondary buttons, drop zone) use `--control` (#7f8ca0, 3.4:1 on white) to meet WCAG 1.4.11.
