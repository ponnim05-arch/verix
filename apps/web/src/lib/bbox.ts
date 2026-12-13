import type { Bbox } from "./types";

export interface Rect { x: number; y: number; width: number; height: number }

/** Convert a normalised 0..1 box into pixel space for a rendered image of the given size. */
export function bboxToRect(bbox: Bbox | number[], width: number, height: number): Rect {
  const [x0, y0, x1, y1] = bbox;
  return { x: x0 * width, y: y0 * height, width: (x1 - x0) * width, height: (y1 - y0) * height };
}

export function rectCenterLeft(r: Rect): { x: number; y: number } {
  return { x: r.x, y: r.y + r.height / 2 };
}

export function rectCenterRight(r: Rect): { x: number; y: number } {
  return { x: r.x + r.width, y: r.y + r.height / 2 };
}

export function pointInBbox(px: number, py: number, bbox: Bbox | number[]): boolean {
  return px >= bbox[0] && px <= bbox[2] && py >= bbox[1] && py <= bbox[3];
}

export function isValidBbox(b: unknown): b is Bbox {
  return Array.isArray(b) && b.length === 4 && b.every((v) => typeof v === "number" && v >= 0 && v <= 1) && b[2] > b[0] && b[3] > b[1];
}
