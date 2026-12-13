"""Generate synthetic sample pages (SVG) and contract fixtures (JSON), validated by the contract models.

Everything produced here is SAMPLE DATA (is_sample=true). Bounding boxes are derived from the same
layout that draws the page, so evidence overlays line up by construction.
Run: python scripts/make_samples.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps" / "api"))

from app.schemas import contract as C  # noqa: E402

FIX = ROOT / "packages" / "contract" / "fixtures"
PUB = ROOT / "apps" / "web" / "public" / "samples"
W, H = 1654, 2339
TOOL = "tesseract 5.3.0"
BASE_TS = "2026-12-13T08:12:0"


# ---------------------------------------------------------------- page layout
class Page:
    def __init__(self, w: int = W, h: int = H, receipt: bool = False) -> None:
        self.w, self.h = w, h
        self.svg: list[str] = []
        self.boxes: dict[str, list[float]] = {}
        bg = "#FBFBF8"
        self.svg.append(f'<rect width="{w}" height="{h}" fill="{bg}"/>')

    def text(self, key: str | None, x: float, y: float, s: str, size: int = 34, weight: int = 400,
             anchor: str = "start", fill: str = "#1d2433", mono: bool = False) -> None:
        cw = size * (0.60 if mono else 0.54)
        width = max(cw * len(s), 1)
        x0 = x - width if anchor == "end" else x
        fam = "Courier New, monospace" if mono else "Helvetica, Arial, sans-serif"
        self.svg.append(
            f'<text x="{x0:.1f}" y="{y:.1f}" font-family="{fam}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill}" textLength="{width:.1f}" lengthAdjust="spacingAndGlyphs">{_esc(s)}</text>'
        )
        if key:
            pad = size * 0.25
            self.boxes[key] = [
                round((x0 - pad) / self.w, 4), round((y - size * 0.95) / self.h, 4),
                round((x0 + width + pad) / self.w, 4), round((y + size * 0.3) / self.h, 4),
            ]

    def line(self, x1: float, y1: float, x2: float, y2: float, w: int = 2, c: str = "#c9ced8") -> None:
        self.svg.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="{w}"/>')

    def render(self) -> str:
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" '
                f'width="{self.w}" height="{self.h}">' + "".join(self.svg) + "</svg>")


def _esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def inr(v: float) -> str:
    """Indian grouping, e.g. 125000.5 -> 1,25,000.50"""
    s = f"{abs(v):.2f}"
    whole, frac = s.split(".")
    if len(whole) > 3:
        head, tail = whole[:-3], whole[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        whole = ",".join(parts + [tail])
    return f"{whole}.{frac}"


def invoice_page(d: dict[str, Any]) -> Page:
    p = Page()
    p.text("vendor", 120, 190, d["vendor"], 58, 700)
    p.text(None, 120, 250, d["address"], 30, 400, fill="#5b6b82")
    p.text(None, 120, 295, d["vendor_gstin_line"], 28, 400, fill="#5b6b82", mono=True)
    p.text(None, W - 120, 190, "TAX INVOICE", 52, 700, anchor="end")
    y = 430
    p.line(120, y - 70, W - 120, y - 70)
    p.text(None, 120, y, "Invoice no.", 28, 400, fill="#5b6b82")
    p.text("invoice_number", 120, y + 52, d["invoice_number"], 38, 600, mono=True)
    p.text(None, 620, y, "Invoice date", 28, 400, fill="#5b6b82")
    p.text("invoice_date", 620, y + 52, d["date"], 38, 600)
    p.text(None, 1000, y, "Currency", 28, 400, fill="#5b6b82")
    p.text("currency", 1000, y + 52, d["currency"], 38, 600)
    y = 640
    p.text(None, 120, y, "Bill to", 28, 400, fill="#5b6b82")
    p.text("customer_name", 120, y + 52, d["customer"], 38, 600)
    p.text(None, 120, y + 120, d["customer_addr"], 30, 400, fill="#5b6b82")
    p.text(None, 1000, y, "Customer GSTIN", 28, 400, fill="#5b6b82")
    if d.get("customer_gstin"):
        p.text("customer_gstin", 1000, y + 52, d["customer_gstin"], 34, 600, mono=True)
    ty = 960
    p.svg.append(f'<rect x="120" y="{ty - 50}" width="{W - 240}" height="76" fill="#EEF1F5"/>')
    p.text(None, 140, ty, "Description", 28, 600)
    p.text(None, 1000, ty, "Qty", 28, 600, anchor="end")
    p.text(None, 1280, ty, "Unit price", 28, 600, anchor="end")
    p.text(None, W - 140, ty, "Amount", 28, 600, anchor="end")
    ry = ty + 90
    for i, it in enumerate(d["items"], start=1):
        p.text(f"item{i}_description", 140, ry, it["description"], 32)
        p.text(f"item{i}_qty", 1000, ry, str(it["qty"]), 32, anchor="end")
        p.text(f"item{i}_unit_price", 1280, ry, inr(it["unit_price"]), 32, anchor="end")
        p.text(f"item{i}_amount", W - 140, ry, inr(it["amount"]), 32, anchor="end")
        p.line(120, ry + 30, W - 120, ry + 30, 1, "#e3e7ed")
        ry += 80
    ry += 40
    for key, label, val, wt in [("subtotal", "Subtotal", d["subtotal"], 400), ("tax", "GST @ 18%", d["tax"], 400),
                                ("discount", "Discount", d.get("discount", 0.0), 400),
                                ("total", "Total", d["total"], 700)]:
        p.text(None, 1280, ry, label, 32, wt, anchor="end", fill="#2a3b55")
        sym = "₹" if key == "total" else ""
        p.text(key, W - 140, ry, f"{sym}{inr(val)}", 36 if key == "total" else 32, wt, anchor="end")
        ry += 70
    p.text(None, 120, H - 160, "Subject to Chennai jurisdiction. This is a computer generated invoice. SAMPLE DOCUMENT.",
           24, 400, fill="#8892a3")
    return p


def receipt_page(d: dict[str, Any]) -> Page:
    p = Page(900, 1500, receipt=True)
    cx = 450
    p.text("vendor", 450 - len(d["vendor"]) * 18 * 0.60 / 1, 140, d["vendor"], 36, 700, mono=True)
    p.text(None, 120, 200, d["address"], 22, 400, fill="#5b6b82", mono=True)
    p.text("invoice_number", 120, 290, d["invoice_number"], 26, 400, mono=True)
    p.text("invoice_date", 600, 290, d["date"], 26, 400, mono=True)
    p.line(100, 330, 800, 330, 2, "#888")
    y = 400
    for i, it in enumerate(d["items"], start=1):
        p.text(f"item{i}_description", 120, y, it["description"], 26, mono=True)
        p.text(f"item{i}_qty", 560, y, str(it["qty"]), 26, anchor="end", mono=True)
        p.text(f"item{i}_amount", 790, y, f"{it['amount']:.2f}", 26, anchor="end", mono=True)
        y += 56
    p.line(100, y, 800, y, 2, "#888")
    y += 60
    for key, label, val in [("subtotal", "SUBTOTAL", d["subtotal"]), ("tax", "TAX", d["tax"]), ("total", "TOTAL", d["total"])]:
        p.text(None, 120, y, label, 28, 700 if key == "total" else 400, mono=True)
        p.text(key, 790, y, f"{val:.2f}", 30 if key == "total" else 28, 700 if key == "total" else 400, anchor="end", mono=True)
        y += 60
    p.text(None, 120, 1400, "THANK YOU. SAMPLE DOCUMENT.", 22, 400, fill="#8892a3", mono=True)
    return p


# ---------------------------------------------------------------- documents
def items(rows: list[tuple[str, int, float]]) -> list[dict[str, Any]]:
    return [{"description": d, "qty": q, "unit_price": u, "amount": round(q * u, 2)} for d, q, u in rows]


APEX_ITEMS = items([("A4 copier paper, 500 sheets", 20, 450.00), ("Ink cartridge, black", 6, 1250.00),
                    ("Heavy duty stapler", 10, 220.00), ("Desk organiser", 4, 621.61)])
KAVERI_ITEMS = items([("Ring binder, A4", 40, 85.00), ("Whiteboard marker, set of 4", 25, 140.00),
                      ("Sticky notes, 3 inch", 60, 32.50)])
DOCS: dict[str, dict[str, Any]] = {
    "doc_8f21": dict(filename="invoice_apex_0412.jpg", kind="invoice", vendor="Apex Office Supplies",
        address="14 Mount Road, Chennai 600002", vendor_gstin_line="GSTIN 33AAACA1234B1Z5", invoice_number="INV-20418",
        date="14/03/2026", currency="INR", customer="Greenleaf Traders", customer_addr="22 Anna Salai, Chennai",
        customer_gstin=None, items=APEX_ITEMS, subtotal=21186.44, tax=3813.56, discount=0.0, total=25000.00),
    "doc_a102": dict(filename="invoice_kaveri_0398.pdf", kind="invoice", vendor="Kaveri Stationers",
        address="7 Gandhi Road, Coimbatore 641001", vendor_gstin_line="GSTIN 33AABCK5678C1Z2", invoice_number="KS/0398",
        date="02/03/2026", currency="INR", customer="Northwind Logistics", customer_addr="9 Race Course Rd, Coimbatore",
        customer_gstin="33AADCN4321D1Z8", items=KAVERI_ITEMS, subtotal=8737.5, tax=1572.75, discount=0.0, total=10310.25),
    "doc_b077": dict(filename="receipt_77.png", kind="receipt", vendor="Madras Cafe", address="Besant Nagar, Chennai",
        invoice_number="R-0077", date="10/03/2026", currency="INR",
        items=items([("Filter coffee", 2, 60.0), ("Masala dosa", 2, 95.0), ("Vada", 1, 45.0)]),
        subtotal=355.0, tax=18.40, total=373.40),
    "doc_c204": dict(filename="statement_scan.pdf", kind="invoice", vendor="Sundaram Hardware",
        address="3 Market Street, Madurai 625001", vendor_gstin_line="GSTIN 33AAFCS9988F1Z1", invoice_number="SH-5521",
        date="21/02/2026", currency="INR", customer="Greenleaf Traders", customer_addr="22 Anna Salai, Chennai",
        customer_gstin="33AAECG1122H1Z4", items=items([("Cement bag, 50 kg", 30, 390.0), ("Steel rod, 12 mm", 15, 780.0)]),
        subtotal=23400.0, tax=4212.0, discount=0.0, total=27612.0),
    "doc_d310": dict(filename="receipt_41.jpg", kind="receipt", vendor="Green Grocer", address="T Nagar, Chennai",
        invoice_number="R-0041", date="12/03/2026", currency="INR",
        items=items([("Basmati rice 5 kg", 1, 520.0), ("Toor dal 1 kg", 2, 165.0)]),
        subtotal=850.0, tax=42.5, total=892.5),
}
STATUS_ORDER = {"verified": 0, "recovered": 0, "needs_review": 1, "unresolved": 2}


def _fv(amount: float) -> dict[str, Any]:
    return {"amount": f"{amount:.2f}", "currency": "INR"}


def make_field(key: str, label: str, group: str, raw: str | None, status: C.FieldStatus, boxes: dict[str, list[float]],
               box_key: str | None = None, conf: float | None = 0.96, norm: dict[str, Any] | None = None,
               validators: list[C.ValidatorResult] | None = None, candidates: list[C.Candidate] | None = None,
               attempts: list[str] | None = None, reason: str | None = None, method: str = "tesseract+extract_v1",
               fid: str | None = None) -> C.ExtractedField:
    bk = box_key or key
    src = None
    if raw is not None and bk in boxes:
        src = C.Source(page_no=1, bbox=boxes[bk], method=method, tool_version=TOOL)
    if raw is None:
        conf = None
    return C.ExtractedField(key=key, label=label, group=group, value_raw=raw, value_norm=norm, status=status,
        heuristic_confidence=conf, source=src, validators=validators or [], candidates=candidates or [],
        attempt_ids=attempts or [], unresolved_reason=reason, id=fid)


def V(name: str, status: C.ValidatorStatus, detail: str | None = None) -> C.ValidatorResult:
    return C.ValidatorResult(name=name, status=status, detail=detail)


def good_validators(extra: str = "") -> list[C.ValidatorResult]:
    return [V("schema", "pass", "valid and in range"), V("grounding", "pass", "match ratio 0.98 in cited region"),
            V("crossengine", "pass", "tesseract and pdf text agree" + extra)]


def build_result(doc_id: str) -> tuple[C.DocumentResult, C.RecoveryHistory, Page]:
    d = DOCS[doc_id]
    page = invoice_page(d) if d["kind"] == "invoice" else receipt_page(d)
    b = page.boxes
    f: list[C.ExtractedField] = []
    hist: list[C.RecoveryAttempt] = []
    unresolved: list[C.UnresolvedEntry] = []
    cur = d["currency"]

    def fid(k: str) -> str:
        return f"{doc_id}:{k}"

    def plain(key: str, label: str, group: str, raw: str, norm: dict[str, Any] | None = None, conf: float = 0.97) -> None:
        f.append(make_field(key, label, group, raw, "verified", b, conf=conf, norm=norm, validators=good_validators(),
                            candidates=[C.Candidate(value_raw=raw, origin="initial_extraction", accepted=True)],
                            fid=fid(key)))

    iso = "-".join(reversed(d["date"].split("/")))
    if doc_id == "doc_c204":  # vendor recovered from a garbled text layer (F2 -> R5)
        garbled = "Sunda ram Hard ware"
        f.append(make_field("vendor", "Vendor", "parties", d["vendor"], "recovered", b, conf=0.91,
            validators=good_validators(), method="render_and_ocr+tesseract",
            candidates=[C.Candidate(value_raw=garbled, origin="initial_extraction", superseded_by_attempt="att_01",
                                    rejected_reason="grounding fail: garbled text layer"),
                        C.Candidate(value_raw=d["vendor"], origin="att_01", accepted=True)],
            attempts=["att_01"], fid=fid("vendor")))
        hist.append(C.RecoveryAttempt(id="att_01", field_key="vendor",
            failure=C.Failure(category="F2", detector="rules", signals={"text_layer": True, "garbage_ratio": 0.31, "chars_per_page": 412}),
            action="R5_render_and_ocr", params={"dpi": 250}, policy="rules",
            before=C.ValueSnapshot(value_raw=garbled, validators=[V("grounding", "fail", "match ratio 0.52 in cited region")]),
            after=C.ValueSnapshot(value_raw=d["vendor"], validators=[V("grounding", "pass"), V("schema", "pass"), V("crossengine", "pass")]),
            outcome="succeeded", cost_usd=0.0, latency_ms=3480, started_at=f"{BASE_TS}7Z", ended_at=f"{BASE_TS}9Z"))
    else:
        plain("vendor", "Vendor", "parties", d["vendor"])
    plain("invoice_number", "Invoice number", "document", d["invoice_number"])
    plain("invoice_date", "Date", "document", d["date"], {"iso": iso})
    plain("currency", "Currency", "document", cur, conf=0.99)
    if d["kind"] == "invoice":
        plain("customer_name", "Customer name", "parties", d["customer"])
        if d.get("customer_gstin"):
            plain("customer_gstin", "Customer GSTIN", "parties", d["customer_gstin"])
        else:
            f.append(make_field("customer_gstin", "Customer GSTIN", "parties", None, "unresolved", b,
                                reason="No supportable value found in the document", fid=fid("customer_gstin")))
            unresolved.append(C.UnresolvedEntry(field_key="customer_gstin", reason="No supportable value found in the document"))
    plain("subtotal", "Subtotal", "totals", inr(d["subtotal"]), _fv(d["subtotal"]))

    # tax
    if doc_id == "doc_8f21":
        f.append(make_field("tax", "Tax", "totals", inr(d["tax"]), "needs_review", b, conf=0.62, norm=_fv(d["tax"]),
            validators=[V("schema", "pass"), V("arithmetic", "fail", "subtotal 21,186.44 + tax 3,813.56 = 25,000.00 only under one reading"),
                        V("grounding", "pass", "match ratio 0.90 in cited region"), V("crossengine", "fail", "tesseract 3,813.56, vision read 3,313.56")],
            candidates=[C.Candidate(value_raw="3,813.56", origin="initial_extraction"),
                        C.Candidate(value_raw="3,313.56", origin="att_02", rejected_reason="crossengine fail")],
            attempts=["att_02"], fid=fid("tax")))
        hist.append(C.RecoveryAttempt(id="att_02", field_key="tax",
            failure=C.Failure(category="F1", detector="rules", signals={"blur_score": 38.2, "ocr_conf": 0.62, "crossengine_agreement": 0.0}),
            action="R3_vlm_region_reinspect", params={"crop_margin": 0.02}, policy="rules",
            before=C.ValueSnapshot(value_raw="3,813.56", validators=[V("crossengine", "fail")]),
            after=C.ValueSnapshot(value_raw="3,313.56", validators=[V("crossengine", "fail"), V("arithmetic", "fail")]),
            outcome="failed", cost_usd=0.004, latency_ms=2210, started_at=f"{BASE_TS}9Z", ended_at=f"{BASE_TS}9Z"))
        unresolved.append(C.UnresolvedEntry(field_key="tax", reason="Retry budget exhausted; readings disagree (3,813.56 vs 3,313.56)",
                                            candidates=["3,813.56", "3,313.56"]))
    elif doc_id == "doc_b077":
        f.append(make_field("tax", "Tax", "totals", "18.40", "needs_review", b, conf=0.55, norm=_fv(18.40),
            validators=[V("arithmetic", "fail", "subtotal 355.00 + tax 18.40 = 373.40 does not match the printed total under the second reading"),
                        V("crossengine", "fail", "engine A reads 18.40, engine B reads 13.40")],
            candidates=[C.Candidate(value_raw="18.40", origin="initial_extraction"), C.Candidate(value_raw="13.40", origin="att_01", rejected_reason="crossengine fail")],
            attempts=["att_01"], fid=fid("tax")))
        hist.append(C.RecoveryAttempt(id="att_01", field_key="tax",
            failure=C.Failure(category="F1", detector="rules", signals={"blur_score": 61.0, "ocr_conf": 0.55}),
            action="R3_vlm_region_reinspect", params={}, policy="rules",
            before=C.ValueSnapshot(value_raw="18.40", validators=[V("crossengine", "fail")]),
            after=C.ValueSnapshot(value_raw="13.40", validators=[V("crossengine", "fail")]),
            outcome="failed", cost_usd=0.004, latency_ms=2050, started_at=f"{BASE_TS}6Z", ended_at=f"{BASE_TS}8Z"))
        unresolved.append(C.UnresolvedEntry(field_key="tax", reason="Budget exhausted; readings disagree (18.40 vs 13.40)", candidates=["18.40", "13.40"]))
    else:
        plain("tax", "Tax", "totals", inr(d["tax"]) if d["kind"] == "invoice" else f"{d['tax']:.2f}", _fv(d["tax"]))
    if d["kind"] == "invoice":
        plain("discount", "Discount", "totals", inr(d.get("discount", 0.0)), _fv(d.get("discount", 0.0)))

    # total
    tot_raw = inr(d["total"]) if d["kind"] == "invoice" else f"{d['total']:.2f}"
    if doc_id in ("doc_8f21", "doc_c204"):
        wrong = "2,500.00" if doc_id == "doc_8f21" else "2,76,12.00"
        att = "att_01" if doc_id == "doc_8f21" else "att_02"
        f.append(make_field("total", "Total amount", "totals", tot_raw, "recovered", b, conf=0.93, norm=_fv(d["total"]),
            validators=[V("arithmetic", "pass", f"subtotal {inr(d['subtotal'])} + tax {inr(d['tax'])} = {tot_raw}"),
                        V("grounding", "pass", "match ratio 0.97 in cited region"), V("crossengine", "pass", "tesseract and pdf render agree")],
            candidates=[C.Candidate(value_raw=wrong, origin="initial_extraction", superseded_by_attempt=att, rejected_reason="arithmetic fail"),
                        C.Candidate(value_raw=tot_raw, origin=att, accepted=True)],
            attempts=[att], method="tesseract+preprocess_v1", fid=fid("total")))
        hist.insert(0 if doc_id == "doc_8f21" else len(hist), C.RecoveryAttempt(id=att, field_key="total",
            failure=C.Failure(category="F1", detector="rules", signals={"blur_score": 38.2, "ocr_conf": 0.58, "crossengine_agreement": 0.0}),
            action="R1_preprocess_reocr", params={"deskew": True, "clahe": True, "upscale": 2}, policy="rules",
            before=C.ValueSnapshot(value_raw=wrong, validators=[V("arithmetic", "fail", "items and tax add up to " + tot_raw)]),
            after=C.ValueSnapshot(value_raw=tot_raw, validators=[V("arithmetic", "pass"), V("grounding", "pass"), V("crossengine", "pass")]),
            outcome="succeeded", cost_usd=0.0, latency_ms=2910, started_at=f"{BASE_TS}6Z", ended_at=f"{BASE_TS}9Z"))
    else:
        plain("total", "Total amount", "totals", tot_raw, _fv(d["total"]))

    if doc_id == "doc_d310":  # date needs review
        f = [x for x in f if x.key != "invoice_date"]
        f.insert(2, make_field("invoice_date", "Date", "document", "12/03/2026", "needs_review", b, conf=0.58, norm=None,
            validators=[V("schema", "pass"), V("crossengine", "fail", "engine A reads 12/03/2026, engine B reads 12/08/2026")],
            candidates=[C.Candidate(value_raw="12/03/2026", origin="initial_extraction"), C.Candidate(value_raw="12/08/2026", origin="att_01", rejected_reason="crossengine fail")],
            attempts=["att_01"], fid=fid("invoice_date")))
        hist.append(C.RecoveryAttempt(id="att_01", field_key="invoice_date",
            failure=C.Failure(category="F1", detector="rules", signals={"ocr_conf": 0.58, "crossengine_agreement": 0.0}),
            action="R2_alt_ocr_engine", params={}, policy="rules",
            before=C.ValueSnapshot(value_raw="12/03/2026", validators=[V("crossengine", "fail")]),
            after=C.ValueSnapshot(value_raw="12/08/2026", validators=[V("crossengine", "fail")]),
            outcome="failed", latency_ms=1650, started_at=f"{BASE_TS}6Z", ended_at=f"{BASE_TS}8Z"))
        unresolved.append(C.UnresolvedEntry(field_key="invoice_date", reason="Readings disagree (12/03/2026 vs 12/08/2026)", candidates=["12/03/2026", "12/08/2026"]))

    # line items
    line_items: list[C.LineItem] = []
    for i, it in enumerate(d["items"], start=1):
        cells: dict[str, C.ExtractedField] = {}
        for k, label, raw in [("description", "Description", it["description"]), ("qty", "Qty", str(it["qty"])),
                              ("unit_price", "Unit price", inr(it["unit_price"]) if d["kind"] == "invoice" else f"{it['unit_price']:.2f}"),
                              ("amount", "Amount", inr(it["amount"]) if d["kind"] == "invoice" else f"{it['amount']:.2f}")]:
            if d["kind"] == "receipt" and k == "unit_price":
                continue
            cells[k] = make_field(k, label, "line_items", raw, "verified", b, box_key=f"item{i}_{k}", conf=0.95,
                                  validators=[V("schema", "pass"), V("arithmetic", "pass", "qty × unit price = amount") if k == "amount" else V("grounding", "pass")],
                                  candidates=[C.Candidate(value_raw=raw, origin="initial_extraction", accepted=True)], fid=f"{doc_id}:item{i}:{k}")
        line_items.append(C.LineItem(row=i, cells=cells))

    all_fields = f + [c for li in line_items for c in li.cells.values()]
    counts = C.FieldCounts(fields=len(all_fields),
        verified=sum(x.status == "verified" for x in all_fields), recovered=sum(x.status == "recovered" for x in all_fields),
        needs_review=sum(x.status == "needs_review" for x in all_fields), unresolved=sum(x.status == "unresolved" for x in all_fields))
    status: C.DocumentStatus = "partially_verified" if counts.needs_review else "verified"
    summary = C.DocumentSummary(id=doc_id, filename=d["filename"], category=d["kind"], category_source="auto", status=status,
        page_count=1, uploaded_at=f"2026-12-13T08:12:00Z", counts=counts, attempts_total=len(hist), is_sample=True)
    pw, ph = (page.w, page.h)
    result = C.DocumentResult(document=summary, pages=[C.PageInfo(page_no=1, image_url=f"/api/v1/documents/{doc_id}/pages/1/image", width=pw, height=ph)],
                              fields=f, line_items=line_items)
    for x in all_fields:  # tie attempts to rows
        pass
    history = C.RecoveryHistory(document_id=doc_id, attempts=hist, unresolved=unresolved,
                                errors_detected=len({a.field_key for a in hist}))
    return result, history, page


def events_for(doc_id: str, result: C.DocumentResult, history: C.RecoveryHistory) -> list[C.ProcessingEvent]:
    ev: list[C.ProcessingEvent] = []
    t = [0]

    def add(type_: C.EventType, delay: int, stage: C.Stage | None = None, state: C.StageState | None = None,
            detail: str | None = None, data: dict[str, Any] | None = None) -> None:
        t[0] += delay
        sec, ms = divmod(t[0], 1000)
        ev.append(C.ProcessingEvent(ts=f"2026-12-13T08:12:{sec:02d}.{ms:03d}Z", document_id=doc_id, type=type_, stage=stage,
                                    state=state, detail=detail, data=data))

    add("job_started", 0, detail="Job started")
    add("stage_changed", 100, "uploaded", "done", "Document uploaded")
    add("stage_changed", 300, "classification", "active", "Reading layout and keywords")
    add("stage_changed", 900, "classification", "done", f"{result.document.category.capitalize()}")
    add("stage_changed", 200, "ocr", "active", "Recognising text")
    add("stage_changed", 1600, "ocr", "done", "Text recognised")
    add("stage_changed", 200, "extraction", "active", "Extracting fields")
    for fl in result.fields:
        if fl.source and fl.source.bbox:
            add("field_extracted", 260, "extraction", "active", fl.label,
                {"key": fl.key, "page_no": fl.source.page_no, "bbox": fl.source.bbox})
    add("stage_changed", 200, "extraction", "done", f"{len(result.fields)} fields")
    add("stage_changed", 200, "error_detection", "active", "Checking arithmetic and source grounding")
    for a in history.attempts:
        add("failure_detected", 600, "error_detection", "active", f"{a.field_key}: {a.failure.category if a.failure else ''}",
            {"attempt_id": a.id, "field_key": a.field_key, "category": a.failure.category if a.failure else None,
             "signals": a.failure.signals if a.failure else {}})
    add("stage_changed", 200, "error_detection", "done", f"{len(history.attempts)} failed checks" if history.attempts else "No errors")
    if history.attempts:
        add("stage_changed", 150, "recovery", "active", "Applying targeted recovery")
        for a in history.attempts:
            add("recovery_started", 300, "recovery", "active", a.action, {"attempt_id": a.id, "field_key": a.field_key, "action": a.action})
            add("recovery_finished", max(a.latency_ms // 2, 800), "recovery", "active", a.outcome,
                {"attempt_id": a.id, "field_key": a.field_key, "outcome": a.outcome,
                 "before": a.before.value_raw if a.before else None, "after": a.after.value_raw if a.after else None})
            add("verification_result", 200, "recovery", "active", a.outcome, {"field_key": a.field_key, "outcome": a.outcome})
        add("stage_changed", 150, "recovery", "done", "Recovery finished")
    else:
        add("stage_changed", 100, "recovery", "skipped", "No recovery needed")
    add("stage_changed", 200, "source_verification", "active", "Confirming values against the source")
    for fl in result.fields:
        if fl.status == "needs_review":
            add("needs_review", 150, "source_verification", "active", fl.label, {"field_key": fl.key})
    add("stage_changed", 500, "source_verification", "done", "Source verified")
    c = result.document.counts
    add("job_finished", 200, detail=f"Processing finished. {c.verified} verified, {c.recovered} recovered, {c.needs_review} needs review.",
        data={"counts": c.model_dump()})
    return ev


def dump(path: Path, obj: Any) -> None:
    data = obj.model_dump(mode="json", exclude_none=False) if hasattr(obj, "model_dump") else obj
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def main() -> None:
    FIX.mkdir(parents=True, exist_ok=True)
    PUB.mkdir(parents=True, exist_ok=True)
    results: dict[str, C.DocumentResult] = {}
    histories: dict[str, C.RecoveryHistory] = {}
    review: list[C.ReviewItem] = []
    for doc_id in DOCS:
        res, hist, page = build_result(doc_id)
        results[doc_id], histories[doc_id] = res, hist
        (PUB / f"{doc_id}.svg").write_text(page.render())
        dump(FIX / f"result.{doc_id}.json", res)
        dump(FIX / f"recovery.{doc_id}.json", hist)
        dump(FIX / f"events.{doc_id}.json", [e.model_dump(mode="json") for e in events_for(doc_id, res, hist)])
        for fl in res.fields:
            if fl.status == "needs_review":
                fa = sum(1 for a in hist.attempts if a.field_key == fl.key and a.outcome == "failed")
                review.append(C.ReviewItem(id=f"rev_{doc_id}_{fl.key}", document_id=doc_id, filename=res.document.filename,
                    field_key=fl.key, field_label=fl.label, reason=f"Readings disagree after {fa} attempt{'s' if fa != 1 else ''}",
                    status="pending", risk=round(1 - (fl.heuristic_confidence or 0), 2), page_no=1,
                    bbox=fl.source.bbox if fl.source else None, image_url=res.pages[0].image_url,
                    page_width=res.pages[0].width, page_height=res.pages[0].height, candidates=fl.candidates, failed_attempts=fa))
    review.sort(key=lambda r: -r.risk)
    docs = [r.document for r in results.values()]
    ov = C.OverviewMetrics(
        totals=C.OverviewTotals(
            processed=len(docs),
            needs_review=sum(d.counts.needs_review > 0 for d in docs),
            recovered=sum(d.counts.needs_review == 0 and d.counts.recovered > 0 for d in docs),
            verified=sum(d.counts.needs_review == 0 and d.counts.recovered == 0 for d in docs)),
        recovery=C.OverviewRecovery(attempts=sum(d.attempts_total for d in docs),
                                    succeeded=sum(a.outcome == "succeeded" for h in histories.values() for a in h.attempts),
                                    failed=sum(a.outcome == "failed" for h in histories.values() for a in h.attempts)),
        recent=docs, is_sample=True)
    dump(FIX / "overview.json", ov)
    dump(FIX / "documents.json", [d.model_dump(mode="json") for d in docs])
    dump(FIX / "review.json", [r.model_dump(mode="json") for r in review])
    print("wrote", len(list(FIX.glob("*.json"))), "fixtures")


if __name__ == "__main__":
    main()
