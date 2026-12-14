# VERIX: UI/UX Design Specification

**Version:** 1.0
**Companions:** `VERIX_PRD.md` (screens and stories), `VERIX_TRD.md` (contract, enums, frontend architecture)
**Audience:** the designer-developer and Claude Code. Every value here is a decision, not a suggestion, unless marked *(tune)*.

---

## 1. Design Intent

### 1.1 The brief in one paragraph
VERIX is a finance-grade tool used by clerks and auditors, and judged by recruiters in two minutes. It must feel **expensive in the way a private bank's software feels expensive**: quiet, exact, unhurried. Not flashy, not a generic AI gradient dashboard. The brief fixes the direction: a **dark navy identity, blue primary actions, neutral backgrounds, and clear green and amber verification statuses**, in a modern SaaS dashboard form. The design work is in the choices inside that frame.

### 1.2 What makes it feel expensive (and what we skip)
| We do | We avoid |
|---|---|
| Generous whitespace and one strict 4/8 spacing grid | Crowded cards, tight padding |
| A small number of hierarchy levels, expressed by size, weight and tone | Borders and shadows on everything |
| Hairline dividers and tonal surfaces instead of boxes | Identical rounded cards with the same soft grey shadow |
| Tabular figures and right-aligned amounts so numbers read like a ledger | Proportional digits in money columns |
| One memorable interaction (evidence linking, Section 7) | Scattered hover effects and entrance animations on every block |
| Plain, specific copy | Marketing language and "AI-powered" labels |
| Colour used only for meaning (status, action) | Decorative gradients, glows, blobs |
| Real document imagery as the hero of the product | Stock illustrations |

### 1.3 Signature idea: **the evidence link**
The memorable thing in VERIX is that **every number is tied to its place in the original document**. Hover or select a field and a thin line and a soft highlight connect it to its region on the page; select a recovered field and the same region shows its before and after readings. Everything else stays quiet so this interaction carries the product. (Boldness is spent here and in the recovery timeline's reveal; nowhere else.)

### 1.4 Design principles
1. **Status is information, never decoration.** Colour plus a symbol plus a word. Never colour alone.
2. **Show the document, not a description of it.** The page image is always one click away from any value.
3. **Uncertainty is first-class.** Amber and "Not found" states are designed with the same care as success states.
4. **Dense where it earns it.** Tables and the field list are compact; headers and empty areas breathe.
5. **Calm motion.** Motion confirms an action or shows a state change. It never entertains.

---

## 2. Voice and Copy

- Sentence case everywhere. Plain verbs. Active voice. No exclamation marks, no "AI magic".
- One name per concept, used consistently: **Verified**, **Recovered**, **Needs review**, **Not found**. "Self-healing" appears only as the name of the recovery screen and its timeline.
- Actions say what happens: *Process document*, *Accept value*, *Download report*. The result message repeats the verb: *Report downloaded*.
- Errors say what happened and what to do. No apologies, no vagueness.
- Numbers: ₹ with lakh/crore grouping for INR (₹1,25,000.00), other currencies by locale; dates as 13 Dec 2026; times 24-hour with the timezone in tooltips.
- The score displayed beside a value is called **Confidence score**, with a tooltip: "A heuristic score from the extraction tools. It is not a probability."

### Copy table (use exactly)
| Place | Text |
|---|---|
| Overview title | Overview |
| Overview subtitle | What VERIX has processed, and what needs your attention |
| Upload title | Upload documents |
| Upload helper | PDF, JPG, JPEG or PNG. Up to 20 MB and 20 pages each. |
| Primary action (upload) | Process document |
| Category label | Document type |
| Category options | Automatic, Invoice, Receipt |
| Processing title | Processing {filename} |
| Stage names | Document uploaded, Classification, Text recognition, Extraction, Error detection, Recovery, Source verification |
| Results title | Extraction results |
| Status labels | Verified, Recovered, Needs review, Not found |
| Missing value | Not found in document |
| Recovery title | Recovery history |
| Recovery empty | No errors were detected, so no recovery was needed. |
| Failed attempt | Attempt failed. The original value was kept. |
| Review title | Review queue |
| Review empty | Nothing to review. Every field was verified or recovered. |
| Reports title | Reports |
| Sample marker | Sample data |
| Sample tooltip | These documents and results are examples. They were not produced by a live run. |
| Upload error (type) | This file type is not supported. Upload a PDF, JPG, JPEG or PNG. |
| Upload error (size) | This file is larger than 20 MB. Compress it or split it, then upload again. |
| Processing failed | Processing stopped at {stage}. Your file is safe. Try again, or open the log. |
| Network lost | Connection lost. VERIX will keep retrying. |
| Delete dialog title | Delete this document? |
| Delete dialog body | This permanently removes {filename}, its extracted values and its history. This cannot be undone. |
| Delete actions | Delete document, Cancel |
| Delete result | Document deleted |
| Delete failed | The document could not be deleted. Try again. |
| Clear dialog title | Clear all history? |
| Clear dialog body | This permanently removes every document, its extracted values and its history. This cannot be undone. |
| Clear result | History cleared: {n} documents deleted |
| Save actions | Original file, History (JSON). Results: Original downloaded, History exported |
| No original (sample) | Sample documents have no original file |

---

## 3. Design Tokens

### 3.1 Colour (light theme is default; dark theme is SHOULD)
Values are the starting palette. **Validate every text/background pair with a contrast checker (target 4.5:1 for body text, 3:1 for large text and UI borders) and adjust before freezing.** *(tune)*

| Token | Hex | Role |
|---|---|---|
| `--ink-950` | `#07111F` | Deepest navy: sidebar footer, overlays |
| `--ink-900` | `#0B1B33` | **Brand navy**: sidebar, headings on light, primary text |
| `--ink-700` | `#2A3B55` | Secondary text on light |
| `--ink-500` | `#5B6B82` | Tertiary text, icons |
| `--line` | `#E3E7ED` | Hairline dividers |
| `--canvas` | `#F6F7F9` | App background (cool neutral) |
| `--surface` | `#FFFFFF` | Panels and tables |
| `--surface-sunk` | `#EEF1F5` | Inset areas (code, thumbnails rail) |
| `--blue-600` | `#2457E6` | **Primary action**, links, focus ring base |
| `--blue-700` | `#1B45BD` | Primary hover and pressed |
| `--blue-50` | `#EAF0FE` | Selected rows, subtle highlights |
| `--green-700` | `#0F7B55` | Verified text and icon |
| `--green-50` | `#E6F4EE` | Verified background |
| `--amber-700` | `#9A5B00` | Needs review text and icon |
| `--amber-50` | `#FFF3D6` | Needs review background |
| `--red-700` | `#B3302B` | Failed attempt, destructive actions (rare) |
| `--red-50` | `#FBE9E8` | Failed attempt background |
| `--evidence` | `#2457E6` at 18% fill, 1.5 px stroke | Source highlight on the document |

**Dark theme (SHOULD):** canvas `#0A1220`, surface `#101B2E`, line `#1E2C44`, text `#E8EDF5` / `#9FB0C7`; statuses brighten (green `#3DD6A0`, amber `#F5B84B`) with tinted backgrounds at 14% opacity. The document pane keeps a light page on a dark mat.

**Status semantics (fixed):**
| Status | Icon (symbol) | Colour | Word |
|---|---|---|---|
| verified | check in circle | green | Verified |
| recovered | check in circle with a small wrench/repair mark | green | Recovered |
| needs_review | triangle with a dot (or flag) | amber | Needs review |
| unresolved | dashed circle | neutral `--ink-500` | Not found |
| failed attempt (timeline only) | cross in circle | red | Failed |

### 3.2 Typography
*(Verify licences and that each family exposes tabular figures; Google Fonts hosts all three.)*

| Role | Family | Use |
|---|---|---|
| Display | **Newsreader** (serif) | Page titles and the single large figure on a screen. Used sparingly: gives the "private bank" tone |
| UI / body | **Hanken Grotesk** | All interface text, tables, buttons |
| Data | **JetBrains Mono** | Raw values the user may copy (invoice numbers, GSTIN), JSON, IDs. Not used for decorative labels |

Settings: enable `font-variant-numeric: tabular-nums lining-nums` on every table, amount and metric. Body line length under 72 characters; serif titles in sentence case.

| Token | Size / line height | Weight | Family | Use |
|---|---|---|---|---|
| `display-lg` | 36 / 44 | 500 | Newsreader | Page title |
| `display-md` | 28 / 36 | 500 | Newsreader | Large figure, empty-state title |
| `title` | 18 / 26 | 600 | Hanken | Panel titles |
| `body` | 14 / 22 | 400 | Hanken | Default |
| `body-strong` | 14 / 22 | 600 | Hanken | Field values, row titles |
| `caption` | 12 / 18 | 500 | Hanken | Meta, helper text, table headers (sentence case, not all caps) |
| `mono` | 13 / 20 | 450 | JetBrains Mono | Copyable data |

### 3.3 Spacing, radius, elevation
- **Spacing scale (px):** 4, 8, 12, 16, 24, 32, 48, 64. Nothing off-scale.
- **Radius:** 6 for inputs and buttons, 10 for panels, 999 for pills. A panel's radius is always larger than its children's, so nested shapes stay concentric.
- **Elevation:** three levels only. `e0` none (default, uses a hairline border), `e1` `0 1px 2px rgba(7,17,31,.06)` (popovers' resting state), `e2` `0 12px 32px rgba(7,17,31,.16)` (menus, dialogs). Panels on the canvas use **tonal difference and a hairline, not shadow**.
- **Layout grid:** 12 columns, 24 px gutters, content max width 1440, page padding 32 (24 at tablet, 16 at mobile).

### 3.4 Motion tokens
| Token | Value | Use |
|---|---|---|
| `--ease-out` | `cubic-bezier(0.2, 0.8, 0.2, 1)` | Entrances, expansion |
| `--ease-in-out` | `cubic-bezier(0.4, 0, 0.2, 1)` | Moves |
| `--dur-fast` | 120 ms | Hover, press, toggles |
| `--dur-base` | 200 ms | Panel changes, row expansion |
| `--dur-slow` | 360 ms | Timeline reveal, evidence line draw |
Respect `prefers-reduced-motion`: replace movement with an instant or fade-only change.

### 3.5 Tokens as code
```css
:root {
  --ink-950:#07111F; --ink-900:#0B1B33; --ink-700:#2A3B55; --ink-500:#5B6B82;
  --line:#E3E7ED; --canvas:#F6F7F9; --surface:#FFFFFF; --surface-sunk:#EEF1F5;
  --blue-600:#2457E6; --blue-700:#1B45BD; --blue-50:#EAF0FE;
  --green-700:#0F7B55; --green-50:#E6F4EE;
  --amber-700:#9A5B00; --amber-50:#FFF3D6;
  --red-700:#B3302B; --red-50:#FBE9E8;
  --radius-sm:6px; --radius-md:10px; --radius-pill:999px;
  --font-display:"Newsreader", Georgia, serif;
  --font-ui:"Hanken Grotesk", system-ui, sans-serif;
  --font-mono:"JetBrains Mono", ui-monospace, monospace;
}
:root[data-theme="dark"] { /* values from 3.1 */ }
```
Tailwind maps these variables in `tailwind.config` so components never contain raw hex.

---

## 4. Application Shell

```
┌───────────┬──────────────────────────────────────────────────────────────┐
│ ▍VERIX    │  Overview                                  [Sample data] [⌘K] [Upload documents] │
│           │  What VERIX has processed, and what needs your attention     │
│ Overview  ├──────────────────────────────────────────────────────────────┤
│ Upload    │                                                              │
│ Documents │                   page content                               │
│ Review  3 │                                                              │
│ Reports   │                                                              │
│           │                                                              │
│ ───────── │                                                              │
│ Settings  │                                                              │
│ (avatar)  │                                                              │
└───────────┴──────────────────────────────────────────────────────────────┘
```
- **Sidebar:** 232 px, `--ink-900` background, white text at 88% and icons at 64%; the active item has a `--blue-600` 2 px left bar and a slightly lighter navy fill. A count badge on Review shows pending items. The wordmark is set in Newsreader, lowercase "verix" with a small check-mark glyph built from the evidence-highlight rectangle (a square outline with a notch), so the logo and the key interaction echo each other.
- **Top bar:** 56 px, on the canvas with a hairline bottom border. Page title and subtitle on the left (Display-lg is used in the page header below; the top bar holds breadcrumbs and global actions). Global actions: sample-data marker (only when `is_sample`), command palette (SHOULD), primary action.
- **Tablet:** sidebar collapses to a 64 px icon rail. **Mobile:** bottom tab bar (Overview, Upload, Documents, Review, More); results and recovery become single-column with a segmented control (Document | Fields).

---

## 5. Component Inventory (domain-specific first)

| Component | Description | States |
|---|---|---|
| **StatusPill** | Icon + word, height 24, radius pill, tinted background | verified, recovered, needs_review, unresolved, failed |
| **ConfidenceMeter** | Thin 4 px bar with the score as tabular text; tooltip explains it is heuristic | default, null |
| **FieldRow** | Label (caption), value (body-strong, tabular), StatusPill, source chip (p.1), expand chevron | default, hover (links evidence), selected, expanded, editing (review) |
| **EvidenceFrame** | Page image with overlay rectangles; zoom, pan, fit; keyboard nav between regions | loading, ready, no-bbox (page-level note) |
| **EvidenceLink** | The thin connector line and highlight pulse between FieldRow and EvidenceFrame (Section 7) | idle, linked |
| **CandidateList** | Stacked readings of a field with origin, validator marks, accepted/rejected | 1 to n candidates |
| **ValidatorChip** | Name + pass/fail/na mark; tooltip shows the detail string | pass, fail, na |
| **StageStepper** | Vertical list of the seven processing stages with live state | pending, active, done, skipped, failed |
| **HealingTimeline** | Vertical ledger of attempts: failure, signals, action, before to after, outcome | success, failed, in progress |
| **BeforeAfter** | Two-column value comparison with a quiet arrow and validator results | recovered, failed |
| **MetricTile** | Caption label, Display-md number, a one-line delta or context, optional sparkline | default, loading, empty |
| **DocumentRow** | Thumbnail, filename, type, StatusPill, counts, date | hover, selected |
| **DropZone** | Large target with the supported-format list | idle, drag-over, rejected, uploading |
| **ReviewCard** | Cropped evidence, candidates, Accept / Correct / Reject | pending, decided |
| **ReportCard** | Document, generated time, JSON and PDF buttons | idle, generating, ready |
| **SampleBadge** | "Sample data" marker with tooltip | visible only in mock mode |
| **Primitives** | Button (primary, secondary, ghost, destructive), Input, Select, Tabs, Segmented, Dialog, Popover, Tooltip, Toast, Skeleton, EmptyState | all standard states incl. focus-visible |

**Buttons:** height 36 (32 compact), radius 6. Primary: `--blue-600` fill, white text, no gradient, no glow; hover `--blue-700`. Secondary: white with a hairline border. One primary button per view region.

---

## 6. Screens

All screens use the shell in Section 4. Wireframes are structural; spacing follows the scale.

### 6.1 Overview (`/`)
Purpose: orientation in five seconds.

```
Overview                                              [Upload documents]
What VERIX has processed, and what needs your attention
┌───────────────┬───────────────┬───────────────┬───────────────┐
│ Processed     │ Verified      │ Recovered     │ Needs review  │   ← MetricTiles
│ 42            │ 31            │ 7             │ 4             │      (numbers in Newsreader)
│ this month    │ 74% of total  │ 19 attempts   │ open the queue│
└───────────────┴───────────────┴───────────────┴───────────────┘
┌─────────────────────────────────────┬────────────────────────┐
│ Recent documents                    │ Needs your attention   │
│ ▢ invoice_apex_0412.jpg  Recovered  │ Tax on receipt_77.png  │
│ ▢ receipt_77.png        Needs review│  two readings differ   │
│ ▢ statement_scan.pdf     Verified   │ [Review]               │
│ ...                       View all  │ ...                    │
└─────────────────────────────────────┴────────────────────────┘
```
- Four tiles in a row (stack to 2 by 2 on tablet). Only these four; no extra vanity metrics. Percentages shown only when computed from the data and labelled with their denominator.
- "Recent documents" is a plain table (no card per row). "Needs your attention" lists the top three review items.
- Empty state (no documents): Display-md "No documents yet", one sentence, primary button **Upload documents**, and a secondary link **Try a sample document** that loads a labelled sample.

### 6.2 Upload (`/upload`)
```
Upload documents
PDF, JPG, JPEG or PNG. Up to 20 MB and 20 pages each.

┌──────────────────────────────────────────────────────────┐
│                                                          │
│        Drop files here, or  [Choose files]               │
│                                                          │
└──────────────────────────────────────────────────────────┘
Document type   (•) Automatic  ( ) Invoice  ( ) Receipt

invoice_apex_0412.jpg   1.2 MB   Ready                      [Remove]
statement_scan.pdf      3.4 MB   2 pages · no text layer     [Remove]

                                         [Process document]
```
- Drop zone: dashed hairline border, `--surface-sunk` fill; on drag-over the border becomes `--blue-600` and the fill `--blue-50`. No illustration; the format line is the content.
- Each file shows a mini preview (first page), size, page count, and an inline note when a text layer is absent ("Scanned: VERIX will read it with text recognition").
- Rejected files show the error copy inline, with the reason and the fix.
- After **Process document**, navigate to Processing for the first file (multiple files: a Library view with live statuses, SHOULD).

### 6.3 AI Processing (`/documents/:id/processing`)
```
Processing invoice_apex_0412.jpg                     Invoice · 1 page
┌────────────────────────────┬─────────────────────────────────────────┐
│ Document                   │  ✓ Document uploaded           00:00    │
│ ┌────────────────────────┐ │  ✓ Classification  Invoice     00:01    │
│ │   page image,          │ │  ✓ Text recognition            00:03    │
│ │   regions appear as    │ │  ✓ Extraction      14 fields   00:06    │
│ │   fields are found     │ │  ◉ Error detection  checking…           │
│ │                        │ │  ○ Recovery                             │
│ └────────────────────────┘ │  ○ Source verification                  │
└────────────────────────────┴─────────────────────────────────────────┘
```
- Left: the real page image. As `field_extracted` events arrive, the field's region appears as a faint outline (the evidence rectangle draws in over 360 ms). This is the one orchestrated moment on this screen.
- Right: the **StageStepper**. Active stage has a subtle `--blue-600` ring and a one-line live detail from the event stream. Elapsed time is shown per stage in tabular text.
- When `failure_detected` arrives, the Recovery stage expands inline (200 ms) into a compact card: failure type, chosen action, and a spinner that resolves into the **BeforeAfter** result. A link opens the full Recovery history.
- On completion: a calm banner "Processing finished. 11 verified, 2 recovered, 1 needs review." with **View results** (primary).
- No fake progress bars. Progress is the stage list.
- Failure: the failed stage shows the red mark and the processing-failed copy with **Try again** and **Open log**.

### 6.4 Extraction Results (`/documents/:id/results`) — the hero screen
```
Extraction results · invoice_apex_0412.jpg        Invoice   [Recovery history] [Download ▾]
11 verified · 2 recovered · 1 needs review
┌──────────────────────────────┬───────────────────────────────────────────────┐
│ ‹ 1 / 1 ›  − 100% +  Fit     │ Filter: All  Needs review  Recovered   Search  │
│ ┌──────────────────────────┐ │ ─────────────────────────────────────────────  │
│ │ original document         │ │ Vendor        Apex Office Supplies  ✓ Verified │
│ │                          │ │ Invoice no.   INV-20418             ✓ Verified │
│ │   ┌──────────┐  ← region  │ │ Date          14 Mar 2026           ✓ Verified │
│ │   │ ₹ 25,000 │  highlight │ │ ...                                            │
│ │   └──────────┘           │ │ Total         ₹25,000.00     ✓ Recovered  p.1  │
│ │                          │ │   was ₹2,500.00 · see how                       │
│ └──────────────────────────┘ │ Tax           ₹3,813.56      ⚠ Needs review    │
│                              │ Customer GSTIN  Not found in document          │
│                              │ Line items (4)                       [Expand]   │
└──────────────────────────────┴───────────────────────────────────────────────┘
```
- **Split layout:** document 52%, fields 48%, resizable divider; on tablet the document collapses into a drawer; on mobile a segmented Document | Fields control.
- **Fields list:** grouped (Parties, Document, Totals, Line items), with group headings in `title` weight, not all caps. Amounts right-aligned and tabular. Each row shows label, value, StatusPill, and a page chip.
- **Interaction:** see Section 7 (evidence linking). Selecting a row expands it inline to show Validators (chips), Confidence score, Candidates and a **See recovery** link that opens the Recovery screen scrolled to that field's attempts.
- **Recovered rows** show a quiet secondary line: "was ₹2,500.00" with the first reading struck through in `--ink-500`, never hidden.
- **Needs review rows** show amber, list both candidates, and offer **Accept**, **Correct**, **Reject** inline (the same actions as the Review queue).
- **Not found rows** use a dashed circle and the text "Not found in document"; no value is ever drawn.
- **Line items:** a table with the same status and evidence behaviour per cell; a cell with a status other than verified gets the pill icon only (word in tooltip) to keep the table clean.
- **Header actions:** *Recovery history* (secondary), *Download* menu (JSON, PDF, CSV).

### 6.5 Self-Healing and Recovery History (`/documents/:id/recovery`)
```
Recovery history · invoice_apex_0412.jpg
3 errors detected · 2 recovered · 1 unresolved

Timeline (vertical ledger)
│
●  Initial extraction            08:12:06
│  14 fields extracted. 3 failed checks.
│
●  Error detected · Total amount
│  Arithmetic check failed: items and tax add up to ₹25,000.00, reading was ₹2,500.00
│  Cause: image quality (blur 38, text confidence 0.58)
│
●  Recovery · Enhance image and re-read          2.9 s
│  ┌─────────────────────────────────────────────┐
│  │ Before  ₹2,500.00   ✕ arithmetic             │
│  │ After   ₹25,000.00  ✓ arithmetic ✓ source ✓ engines agree │
│  └─────────────────────────────────────────────┘
│  Source verified · p.1  [Show on document]
│
●  Recovery · Targeted vision read  — Tax        failed
│  Attempt failed. The original value was kept.
│  Readings differ: 18.40 and 13.40
│
◌  Unresolved · Tax
   Needs review. [Open in review queue]
```
- It is a **ledger**, not a flowchart: a single vertical line, nodes as small filled circles, times in tabular text. Calm, scannable, printable.
- Each recovery step expands to show the **BeforeAfter** block, validator results, signals (blur score, confidence), policy name, cost and latency (cost shown only if it was non-zero).
- **Failed attempts are shown with the same weight as successful ones**, with the red cross and the copy "Attempt failed. The original value was kept."
- **Unresolved fields** appear as the last ledger entry and again in a summary strip at the top ("1 unresolved").
- Filter chips: All, Recovered, Failed, Unresolved. A field filter (select) when many.
- Reveal: when the page opens, nodes appear top to bottom over about 600 ms total (the second memorable moment; skipped under reduced motion and on revisit).

### 6.6 Reports and Downloads (`/reports`)
```
Reports
Generated from completed documents.

Document                      Status          Generated        Unresolved   Download
invoice_apex_0412.jpg         Recovered       13 Dec 2026      0            [PDF] [JSON]
receipt_77.png                Needs review    13 Dec 2026      1            [PDF] [JSON]
```
- A table, not cards. Row click opens a right-hand **detail drawer**: summary counts, evidence thumbnails (cropped regions), processing history digest, unresolved list, and the download buttons.
- PDF generation shows a brief "Preparing report" inline state, then "Report ready". Failures show the error copy with **Try again**.
- Report styling matches the UI tokens (Newsreader title, Hanken body, hairline rules) so the PDF looks like part of the product.

### 6.7 Document Library (`/documents`)
A filterable table (Status, Type, Date, Search). Row click opens Results. Bulk actions (SHOULD): process, delete. Empty state mirrors Overview.

### 6.8 Review Queue (`/review`)
```
Review queue                                            3 pending
Sort: Highest risk ▾   Filter: Type ▾

┌ receipt_77.png · Tax ──────────────────────────────────────────┐
│ [cropped source region, 2x]      Readings                       │
│                                  ( ) 18.40   engine A, vision    │
│                                  ( ) 13.40   engine B            │
│                                  ( ) Enter a value  [_______]   │
│ Why it needs review: readings disagree after 2 attempts         │
│                                   [Reject]   [Correct]  [Accept]│
└────────────────────────────────────────────────────────────────┘
```
- Keyboard-first: `j/k` move, `1/2/3` select a reading, `Enter` confirm.
- A decision creates an attributed event; the card collapses to a one-line "Accepted 18.40 by you, 14:02" with **Undo** for 10 seconds.
- Reviewer-entered values are labelled **Entered by reviewer**, never "Verified".

---

## 7. Signature Interaction: Evidence Linking

**Goal:** make the provenance of every number obvious without a tutorial.

1. **Hover a field row:** the matching region on the document gets a 1.5 px `--evidence` outline and an 18% fill (fade 120 ms). If the region is off-screen, the document pane scrolls it into view (smooth, 200 ms).
2. **Select a field row (click or Enter):** the connector appears: a 1 px `--blue-600` line from the row's left edge to the region's edge, drawn over 360 ms with an ease-out; the region pulses once (scale 1.0 to 1.015 and back, 240 ms). The row expands.
3. **Hover or click a region on the document:** the corresponding row highlights and scrolls into the list.
4. **Recovered field:** the region shows two small tags near it, "Before ₹2,500" in `--ink-500` and "After ₹25,000" in green, each with a symbol.
5. **No bbox available:** the page thumbnail gets a page-level outline and a note "Exact region unavailable. Shown at page level." Never fake a region.
6. **Keyboard:** `↑/↓` move between fields; `←/→` move between pages; `Esc` clears the selection. All highlights have non-colour cues (outline plus tag text).
7. **Reduced motion:** no line-draw or pulse; instant outline.

The connector is an SVG overlay positioned from `bbox.ts` pixel rectangles; it must remain correct under zoom, pan and resize.

---

## 8. Data Display Rules

- Money columns: right-aligned, tabular, currency symbol attached to the first row and totals only, thousands grouping per locale.
- Percentages and counts always with their denominator in a caption.
- Tables: header row `caption` weight on `--surface-sunk`, row height 44, hairline row dividers, no zebra. Sorting arrows appear on hover and when active.
- Charts (Overview, optional): a single sparkline or a small bar chart only when it answers a question. Categorical colours come from the status palette only if the categories *are* statuses; otherwise use ink and one blue. Direct-label series; no legends when two or fewer series.
- Never show a number that is not computed from the data in view. Sample figures are labelled (SampleBadge).

---

## 9. Motion Specification

| Moment | Motion | Duration | Notes |
|---|---|---|---|
| Hover on rows and buttons | Colour change only | 120 ms | |
| Row expand and collapse | Height and opacity | 200 ms | |
| Stage change (Processing) | Icon cross-fade, label colour shift | 200 ms | |
| Evidence rectangle appears (Processing) | Outline draws in | 360 ms | One orchestrated moment |
| Evidence link (Results) | Connector draw plus single pulse | 360 / 240 ms | Signature |
| Recovery timeline reveal | Nodes fade in top to bottom | about 600 ms total | Only on first open |
| Toasts | Slide 8 px and fade | 200 ms | Auto-dismiss 5 s, pause on hover |
| Page transitions | None, or 120 ms fade | | Avoid scroll-triggered entrances |

Rules: no looping animations except the active-stage spinner; nothing animates on scroll; everything respects `prefers-reduced-motion`.

---

## 10. States, Errors and Edge Cases

| State | Treatment |
|---|---|
| **Loading** | Skeletons that match final layout (not spinners) for tables and tiles; the document pane shows a neutral page-shaped placeholder |
| **Empty** | Display-md title, one sentence, one action (Section 2 copy) |
| **Partial results** | Statuses render as they arrive; unfinished fields show a skeleton value |
| **Upload rejected** | Inline error on the file row with the fix; other files continue |
| **Processing failed** | Failed stage marked; copy and actions per Section 2 |
| **Network lost** | Slim banner at the top: "Connection lost. VERIX will keep retrying."; SSE reconnects with backoff, falling back to polling |
| **Very low confidence everywhere** | A top notice on Results: "This document is hard to read. Most values need review." with **Open review queue** |
| **No bbox** | Page-level outline and note (Section 7) |
| **Sample mode** | Persistent SampleBadge in the top bar; PDF/JSON downloads include "Sample data" in the filename |
| **Permission / expired session** | Not applicable in v1 (no auth); reserve the pattern in the layout |
| **Large documents (20 pages)** | Page rail with thumbnails; fields grouped per page filter |

---

## 11. Accessibility (WCAG 2.2 AA target)

- Status is never colour alone: icon, word and `aria-label` ("Verified", "Needs review").
- Visible focus ring on every interactive element: 2 px `--blue-600` with a 2 px offset (white on dark surfaces).
- Full keyboard support: tab order follows reading order; field list uses a roving tabindex with arrow keys; dialogs trap focus and return it on close.
- The document pane is not a dead image: regions have accessible names ("Total amount, ₹25,000.00, page 1") and are reachable via the field list; provide the extracted text as the accessible alternative.
- Live regions: processing stage changes announced politely (`aria-live="polite"`), errors assertively.
- Hit targets at least 32 px (44 px on touch).
- Respect `prefers-reduced-motion`, `prefers-color-scheme` (SHOULD), and zoom to 200% without loss of function.
- Automated axe checks in Playwright on every screen; a manual keyboard and screen-reader pass on Upload, Results and Review before release.

---

## 12. Responsive Behaviour

| Breakpoint | Layout |
|---|---|
| ≥1280 | Full shell; Results split view side by side |
| 1024 to 1279 | Sidebar stays; Results split narrows (46/54) |
| 768 to 1023 | Icon rail; Results document in a slide-over drawer opened by **View document** |
| <768 | Bottom tab bar; single column; Results uses a Document / Fields segmented control; tables become two-line rows |

Test at 1440, 1024, 768 and 390 widths. No horizontal page scroll at any width except within the document viewer.

---

## 13. Visual QA Process (use after every screen)

Claude Code can capture screenshots with Playwright and view them. After each screen is built:

1. Capture screenshots at 1440 and 390 widths, light and dark (if built), in empty, loading, populated and error states.
2. Review against this checklist and fix before moving on:
   - [ ] Spacing is on the scale; no element sits off-grid
   - [ ] One primary action per region
   - [ ] Hierarchy reads at a glance (squint test): title, key figure, content, meta
   - [ ] Numbers are tabular and right-aligned
   - [ ] Every status has icon, word and colour
   - [ ] No decoration without meaning: remove one thing
   - [ ] Contrast checked on all text and borders
   - [ ] Radii are concentric; shadows only at `e1` and `e2`
   - [ ] Focus ring visible on every control
   - [ ] Copy matches the table in Section 2
   - [ ] Mock mode shows the Sample data marker
3. Keep screenshots in `docs/ui-review/{screen}-{date}.png` for the report.

### 13.1 Premium-feel checklist (final polish)
- [ ] Alignment: all left edges and baselines line up across panels
- [ ] Consistent icon set (one family, 1.5 px stroke, 20 px) and consistent icon size per context
- [ ] Table density consistent across Library, Reports and Review
- [ ] No more than two font weights per screen section
- [ ] Skeletons match final layouts; no layout shift when data arrives
- [ ] Favicon, page titles ("Extraction results · VERIX"), and PDF report match the brand
- [ ] Empty states are designed, not default
- [ ] Hover and focus states exist for every interactive element
- [ ] Printed PDF report reviewed as a page, not just a screen

---

## 14. References (for patterns only, not to copy)

| Product | Learn from |
|---|---|
| Microsoft Azure Document Intelligence Studio | Document-beside-fields analysis layout; field highlighting on the source; layout view |
| Google Cloud Document AI | Document type classification; extracted-entity panels; structured JSON next to the document |
| Simple Streamlit invoice parsers | Minimal upload to key-value result flow; showing confidence scores and raw OCR text |
VERIX's own identity comes from the evidence link, the recovery ledger and the uncertainty-first status model. Do not reuse any reference product's colours, icons, layout proportions or wording.

---

## 15. Assets and Implementation Notes

- **Icons:** one family with a consistent stroke (for example Lucide); add two custom glyphs: the repair mark for Recovered, and the logo notch.
- **Images:** no stock imagery. Sample documents are public or synthetic invoices and receipts; label them as samples.
- **Fonts:** self-host Newsreader, Hanken Grotesk and JetBrains Mono with `font-display: swap`; subset to Latin plus the ₹ glyph (verify ₹ coverage in each font; fall back to a system font for the symbol if missing).
- **Tailwind:** extend the theme from the CSS variables; add component classes only for domain components; no arbitrary hex values in components (lint rule).
- **Component gallery:** a hidden `/design` route rendering every component and state; used for visual QA and as the design reference for Claude Code.
- **Design tokens file:** `src/styles/tokens.css` is the only place colours and sizes are defined.
