import type { Bbox } from "@/lib/types";

interface Props { imageUrl: string; bbox: Bbox | number[]; pageWidth: number; pageHeight: number; width?: number; alt: string; pad?: number }

/** Cropped source region (ReviewCard, report thumbnails). Pure CSS: no canvas, scales with the container. */
export function EvidenceCrop({ imageUrl, bbox, pageWidth, pageHeight, width = 300, alt, pad = 0.01 }: Props) {
  const x0 = Math.max(bbox[0] - pad, 0), y0 = Math.max(bbox[1] - pad, 0);
  const x1 = Math.min(bbox[2] + pad, 1), y1 = Math.min(bbox[3] + pad, 1);
  const bw = x1 - x0, bh = y1 - y0;
  const height = (width * bh * pageHeight) / (bw * pageWidth);
  return (
    <div role="img" aria-label={alt} className="relative overflow-hidden rounded-sm border border-line bg-sunk" style={{ width, height }}>
      <img src={imageUrl} alt="" draggable={false} className="absolute max-w-none"
        style={{ width: `${100 / bw}%`, left: `${(-x0 / bw) * 100}%`, top: `${(-y0 / bh) * 100}%` }} />
    </div>
  );
}
