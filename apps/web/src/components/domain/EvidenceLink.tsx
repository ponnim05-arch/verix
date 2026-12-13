import { useEffect, useRef, useState } from "react";

interface Props { container: React.RefObject<HTMLElement>; selected: string | null }
interface Line { key: string; x1: number; y1: number; x2: number; y2: number }

/** The signature connector: a 1px line from the selected row's left edge to its region (UI spec 7).
 *  Positioned from DOM rects so it stays correct under zoom, pan, scroll and resize. */
export function EvidenceLink({ container, selected }: Props) {
  const [line, setLine] = useState<Line | null>(null);
  const raf = useRef(0);

  useEffect(() => {
    const el = container.current;
    if (!el || !selected) return;
    const compute = () => {
      cancelAnimationFrame(raf.current);
      raf.current = requestAnimationFrame(() => {
        const base = el.getBoundingClientRect();
        const row = el.querySelector<HTMLElement>(`[data-field-key="${CSS.escape(selected)}"] button, [data-cell-key="${CSS.escape(selected)}"]`);
        const reg = el.querySelector<HTMLElement>(`[data-region="${CSS.escape(selected)}"]`);
        const docPane = el.querySelector<HTMLElement>('[data-pane="document"]');
        const listPane = el.querySelector<HTMLElement>('[data-pane="fields"]');
        if (!row || !reg || !docPane || !listPane) { setLine(null); return; }
        const r = row.getBoundingClientRect(), g = reg.getBoundingClientRect(), dp = docPane.getBoundingClientRect(), lp = listPane.getBoundingClientRect();
        const inside = (b: DOMRect, p: DOMRect) => b.bottom > p.top && b.top < p.bottom;
        if (!inside(r, lp) || !inside(g, dp)) { setLine(null); return; }
        setLine({ key: selected, x1: r.left - base.left, y1: r.top + r.height / 2 - base.top, x2: g.right - base.left, y2: g.top + g.height / 2 - base.top });
      });
    };
    compute();
    const ro = new ResizeObserver(compute);
    ro.observe(el);
    // Regions move when the page image loads or zoom changes: watch their inline styles and image loads.
    const mo = new MutationObserver(compute);
    mo.observe(el, { subtree: true, attributes: true, attributeFilter: ["style"] });
    el.addEventListener("load", compute, true);
    el.addEventListener("scroll", compute, true);
    window.addEventListener("resize", compute);
    return () => { cancelAnimationFrame(raf.current); ro.disconnect(); mo.disconnect(); el.removeEventListener("load", compute, true); el.removeEventListener("scroll", compute, true); window.removeEventListener("resize", compute); };
  }, [container, selected]);

  if (!selected || !line || line.key !== selected) return null;
  const mx = (line.x1 + line.x2) / 2;
  return (
    <svg aria-hidden="true" data-testid="evidence-link" className="pointer-events-none absolute inset-0 z-20 h-full w-full overflow-visible">
      <path key={selected} className="link-draw" pathLength={1} d={`M ${line.x1} ${line.y1} C ${mx} ${line.y1}, ${mx} ${line.y2}, ${line.x2} ${line.y2}`} fill="none" stroke="var(--blue-600)" strokeWidth={1} />
    </svg>
  );
}
