import { IS_MOCK } from "./mode";
import type { ProcessingEvent } from "./types";
import { store } from "@/mocks/data";

export type ConnState = "connected" | "reconnecting" | "closed";

/** Subscribe to processing events. Mock mode replays the scripted fixture stream (still labelled Sample data). */
export function subscribeEvents(docId: string, onEvent: (e: ProcessingEvent) => void, onState?: (s: ConnState) => void, speed = 1): () => void {
  if (IS_MOCK) return replay(docId, onEvent, onState, speed);
  return live(docId, onEvent, onState);
}

function replay(docId: string, onEvent: (e: ProcessingEvent) => void, onState: ((s: ConnState) => void) | undefined, speed: number): () => void {
  const events = store.events.get(docId) ?? [];
  const timers: ReturnType<typeof setTimeout>[] = [];
  onState?.("connected");
  let acc = 0, prev = events[0] ? Date.parse(events[0].ts) : 0;
  events.forEach((e) => {
    const t = Date.parse(e.ts);
    acc += (t - prev) / speed; prev = t;
    timers.push(setTimeout(() => onEvent(e), acc));
  });
  timers.push(setTimeout(() => onState?.("closed"), acc + 10));
  return () => timers.forEach(clearTimeout);
}

/** Live SSE with exponential backoff; polling fallback is added with the real stream in P6. */
function live(docId: string, onEvent: (e: ProcessingEvent) => void, onState?: (s: ConnState) => void): () => void {
  let es: EventSource | null = null, closed = false, attempt = 0, timer: ReturnType<typeof setTimeout> | undefined;
  const open = () => {
    es = new EventSource(`/api/v1/documents/${docId}/events`);
    es.onopen = () => { attempt = 0; onState?.("connected"); };
    es.onmessage = (m) => {
      const ev = JSON.parse(m.data) as ProcessingEvent;
      onEvent(ev);
      if (ev.type === "job_finished" || ev.type === "job_failed") { closed = true; es?.close(); onState?.("closed"); }
    };
    es.onerror = () => {
      es?.close();
      if (closed) return;
      onState?.("reconnecting");
      timer = setTimeout(open, Math.min(1000 * 2 ** attempt++, 15000));
    };
  };
  open();
  return () => { closed = true; es?.close(); clearTimeout(timer); };
}
