/** ₹ with lakh/crore grouping (1,25,000.00); dates as 13 Dec 2026. UI spec 2. */
export function groupIndian(whole: string): string {
  if (whole.length <= 3) return whole;
  const tail = whole.slice(-3);
  let head = whole.slice(0, -3);
  const parts: string[] = [];
  while (head.length > 2) {
    parts.unshift(head.slice(-2));
    head = head.slice(0, -2);
  }
  if (head) parts.unshift(head);
  return [...parts, tail].join(",");
}

export function formatNumber(value: number | string, currency = "INR", fractionDigits = 2): string {
  const n = typeof value === "string" ? Number(value.replace(/,/g, "")) : value;
  if (!Number.isFinite(n)) return String(value);
  const neg = n < 0 ? "-" : "";
  const [whole, frac] = Math.abs(n).toFixed(fractionDigits).split(".");
  const grouped = currency === "INR" ? groupIndian(whole) : whole.replace(/\B(?=(\d{3})+(?!\d))/g, ",");
  return `${neg}${grouped}${frac ? "." + frac : ""}`;
}

export function formatMoney(value: number | string, currency = "INR", withSymbol = true): string {
  const symbols: Record<string, string> = { INR: "₹", USD: "$", EUR: "€", GBP: "£" };
  const num = formatNumber(value, currency);
  return withSymbol ? `${symbols[currency] ?? currency + " "}${num}` : num;
}

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
export function formatDate(input: string | Date): string {
  const d = typeof input === "string" ? new Date(input) : input;
  if (Number.isNaN(d.getTime())) return String(input);
  return `${d.getUTCDate()} ${MONTHS[d.getUTCMonth()]} ${d.getUTCFullYear()}`;
}

/** Parse DD/MM/YYYY into an ISO date string, or null when it is not a valid date. */
export function parseIndianDate(s: string): string | null {
  const m = /^(\d{1,2})[/-](\d{1,2})[/-](\d{4})$/.exec(s.trim());
  if (!m) return null;
  const [, dd, mm, yyyy] = m;
  const d = new Date(Date.UTC(Number(yyyy), Number(mm) - 1, Number(dd)));
  if (d.getUTCDate() !== Number(dd) || d.getUTCMonth() !== Number(mm) - 1) return null;
  return d.toISOString().slice(0, 10);
}

export function formatDuration(ms: number): string {
  const total = Math.round(ms / 1000);
  const m = String(Math.floor(total / 60)).padStart(2, "0");
  const s = String(total % 60).padStart(2, "0");
  return `${m}:${s}`;
}

export function formatLatency(ms: number): string {
  return ms >= 1000 ? `${(ms / 1000).toFixed(1)} s` : `${ms} ms`;
}

export function formatTimeOfDay(iso: string): string {
  const d = new Date(iso);
  const p = (n: number) => String(n).padStart(2, "0");
  return `${p(d.getUTCHours())}:${p(d.getUTCMinutes())}:${p(d.getUTCSeconds())}`;
}

/** Display a field value: amounts get ₹ treatment, everything else is shown as extracted. */
export function displayValue(raw: string | null, norm: Record<string, unknown> | null | undefined, symbol = false): string {
  if (raw === null) return "Not found in document";
  if (norm && typeof norm["amount"] === "string") {
    const cur = norm["currency"];
    // No printed currency: show the text as extracted. Never assume a currency (FR-NI).
    if (typeof cur !== "string" || !cur) return raw;
    return formatMoney(norm["amount"] as string, cur, symbol);
  }
  return raw;
}

/** Strip path separators and control chars so a filename is safe to render (TRD 16). */
export function safeFilename(name: string): string {
  // eslint-disable-next-line no-control-regex
  return name.replace(/[\\/\u0000-\u001f]/g, "_").slice(0, 200);
}
