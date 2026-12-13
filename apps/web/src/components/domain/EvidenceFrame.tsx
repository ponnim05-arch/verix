import clsx from "clsx";
import { ChevronLeft, ChevronRight, Minus, Plus } from "lucide-react";
import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { bboxToRect } from "@/lib/bbox";
import type { Bbox } from "@/lib/types";
import { Button } from "../primitives/Button";

export interface Region {
  key: string; label: string; text: string; bbox: Bbox | null; page: number;
  tags?: { before: string; after: string };
}
interface Props {
  imageUrl: string; imageAlt: string; page: number; pageCount: number; onPage: (p: number) => void;
  regions: Region[]; selected: string | null; hovered: string | null;
  onSelect: (key: string) => void; onHover: (key: string | null) => void;
}

const reduced = () => window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;

/** Page image with SVG-free overlay rectangles computed from normalised boxes via bbox.ts (stays correct under zoom/resize). */
export function EvidenceFrame({ imageUrl, imageAlt, page, pageCount, onPage, regions, selected, hovered, onSelect, onHover }: Props) {
  const [zoom, setZoom] = useState(1);
  const [size, setSize] = useState({ w: 0, h: 0 });
  const wrap = useRef<HTMLDivElement>(null);
  const scroller = useRef<HTMLDivElement>(null);

  useLayoutEffect(() => {
    const el = wrap.current;
    if (!el) return;
    const ro = new ResizeObserver(() => setSize({ w: el.clientWidth, h: el.clientHeight }));
    ro.observe(el);
    setSize({ w: el.clientWidth, h: el.clientHeight });
    return () => ro.disconnect();
  }, [imageUrl]);

  const active = selected ?? hovered;
  useEffect(() => {
    if (!active) return;
    scroller.current?.querySelector(`[data-region="${CSS.escape(active)}"]`)?.scrollIntoView({ block: "nearest", inline: "nearest", behavior: reduced() ? "auto" : "smooth" });
  }, [active]);

  const sel = regions.find((r) => r.key === selected);
  const pageLevel = sel && !sel.bbox && sel.page === page;

  return (
    <div className="flex h-full min-h-0 flex-col" data-testid="evidence-frame">
      <div className="mb-3 flex items-center gap-2">
        <Button variant="ghost" compact aria-label="Previous page" disabled={page <= 1} onClick={() => onPage(page - 1)}><ChevronLeft size={16} strokeWidth={1.5} /></Button>
        <span className="num text-[13px]">{page} / {pageCount}</span>
        <Button variant="ghost" compact aria-label="Next page" disabled={page >= pageCount} onClick={() => onPage(page + 1)}><ChevronRight size={16} strokeWidth={1.5} /></Button>
        <span className="mx-2 h-4 w-px bg-line" aria-hidden="true" />
        <Button variant="ghost" compact aria-label="Zoom out" onClick={() => setZoom((z) => Math.max(0.5, +(z - 0.25).toFixed(2)))}><Minus size={16} strokeWidth={1.5} /></Button>
        <span className="num w-12 text-center text-[13px]">{Math.round(zoom * 100)}%</span>
        <Button variant="ghost" compact aria-label="Zoom in" onClick={() => setZoom((z) => Math.min(3, +(z + 0.25).toFixed(2)))}><Plus size={16} strokeWidth={1.5} /></Button>
        <Button variant="ghost" compact onClick={() => setZoom(1)}>Fit</Button>
      </div>
      <div ref={scroller} data-pane="document" className="min-h-0 flex-1 overflow-auto rounded-md border border-line bg-sunk p-4">
        <div ref={wrap} className="relative mx-auto bg-surface shadow-e1" style={{ width: `${zoom * 100}%` }}>
          <img src={imageUrl} alt={imageAlt} className="block w-full select-none" draggable={false} />
          {pageLevel && <div data-testid="page-outline" className="pointer-events-none absolute inset-0 border-2 border-blue-600" />}
          {size.w > 0 && regions.filter((r) => r.bbox && r.page === page).map((r) => {
            const rect = bboxToRect(r.bbox!, size.w, size.h);
            const isSel = selected === r.key, isHot = isSel || hovered === r.key;
            return (
              <button key={r.key} type="button" tabIndex={-1} data-region={r.key} data-active={isHot || undefined} data-selected={isSel || undefined}
                aria-label={`${r.label}, ${r.text}, page ${r.page}`} onClick={() => onSelect(r.key)} onMouseEnter={() => onHover(r.key)} onMouseLeave={() => onHover(null)}
                className={clsx("absolute rounded-[2px] border transition-colors duration-fast", isHot ? "border-[1.5px] border-blue-600 bg-blue-600/[0.18]" : "border-transparent hover:border-blue-600/40", isSel && "region-pulse")}
                style={{ left: rect.x, top: rect.y, width: rect.width, height: rect.height }}>
                {isSel && r.tags && (
                  <span className={clsx("pointer-events-none absolute top-full z-10 mt-1 flex w-max gap-1 text-[11px] font-semibold", r.bbox![2] > 0.7 ? "right-0" : "left-0")} data-testid="before-after-tags">
                    <span className="rounded-sm bg-surface px-1.5 py-0.5 text-ink-500 shadow-e1">Before {r.tags.before}</span>
                    <span className="rounded-sm bg-green-50 px-1.5 py-0.5 text-green-700 shadow-e1">✓ After {r.tags.after}</span>
                  </span>
                )}
              </button>
            );
          })}
        </div>
      </div>
      {pageLevel && <p role="status" className="m-0 mt-2 text-[13px] text-text-2">Exact region unavailable. Shown at page level.</p>}
    </div>
  );
}
