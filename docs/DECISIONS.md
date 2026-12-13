# Decisions

| # | Decision | Status | Notes |
|---|---|---|---|
| D1 | Monorepo per TRD Section 3 | Decided | |
| D2 | Pin TypeScript to ~5.9 | Decided | typescript-eslint peer range excludes 6.1+ |
| D3 | Tailwind v3 | Decided | v4 config model differs; revisit later |
| D4 | Default provider is `fake` until a hosted model is benchmarked | Open | PRD open question 2 |
| D5 | Datasets and licences | Open | PRD open question 1; needs the owner |
| D6 | VERIX acronym | Open | Do not print an expansion |
| D7 | GST validators | SHOULD, behind config flag | PRD open question 5 |
| D8 | Demo hosting and spend cap | Open | PRD open question 4 |
| D9 | Native `<select>` styled with tokens instead of Radix Select | Decided | Keyboard and screen-reader behaviour for free |
| D10 | Playwright uses the pre-installed Chromium via `PW_CHROMIUM`/default path; never `playwright install` | Decided | Sandbox has no browser download |
| D11 | Results/Recovery tablet layout uses the Document/Fields segmented control (<1024px) instead of a slide-over drawer | Decided | Simpler; revisit in P11 polish |
| D12 | Mock-mode SSE is a client-side replay of fixture events; live mode uses EventSource | Decided | MSW cannot stream EventSource reliably |
| D13 | Mock PDF report is unavailable (explained via toast); JSON and CSV work in mock mode | Decided | PDF needs the real backend (P11) |
