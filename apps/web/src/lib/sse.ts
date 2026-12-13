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

export interface LiveDeps {
  ES: typeof EventSource;
  fetchFn: typeof fetch;
  /** SSE failures in a row before switching to polling. */
  failuresBeforePolling: number;
  pollMs: number;
  /** Silence (no event and no heartbeat) after which a stream counts as dropped. The API heartbeats well inside this window. */
  stallMs: number;
}
const defaults = (): LiveDeps => ({ ES: EventSource, fetchFn: fetch.bind(globalThis), failuresBeforePolling: 3, pollMs: 2000, stallMs: 15000 });
const TERMINAL = new Set(["job_finished", "job_failed"]);

/**
 * Live stream: SSE with exponential backoff, resuming from the last event seen; after repeated failures it falls back to polling
 * the same events as JSON (UI spec 10). Events carry a `seq`, so replays after a reconnect are de-duplicated.
 */
export function live(docId: string, onEvent: (e: ProcessingEvent) => void, onState?: (s: ConnState) => void, d: LiveDeps = defaults()): () => void {
  const url = `/api/v1/documents/${docId}/events`;
  let es: EventSource | null = null, finished = false, failures = 0, cursor = 0, timer: ReturnType<typeof setTimeout> | undefined, watchdog: ReturnType<typeof setTimeout> | undefined;

  const finish = () => { finished = true; es?.close(); clearTimeout(timer); clearTimeout(watchdog); onState?.("closed"); };
  const deliver = (ev: ProcessingEvent) => {
    if (ev.seq != null) { if (ev.seq <= cursor) return; cursor = ev.seq; }
    onEvent(ev);
    if (TERMINAL.has(ev.type)) finish();
  };

  const poll = async () => {
    if (finished) return;
    try {
      const r = await d.fetchFn(`${url}?after=${cursor}`, { headers: { Accept: "application/json" } });
      if (r.status === 204) return finish();                        // the document has no job: nothing will ever arrive
      if (!r.ok) throw new Error(String(r.status));
      onState?.("connected");
      for (const ev of (await r.json()) as ProcessingEvent[]) { deliver(ev); if (finished) return; }
    } catch { onState?.("reconnecting"); }
    if (!finished) timer = setTimeout(poll, d.pollMs);
  };

  const lost = () => {
    clearTimeout(watchdog);
    es?.close();
    if (finished) return;
    onState?.("reconnecting");
    if (++failures >= d.failuresBeforePolling) { void poll(); return; }
    timer = setTimeout(open, Math.min(1000 * 2 ** (failures - 1), 15000));
  };
  // Some proxies keep the browser's stream open after the API behind them dies, so silence is treated as a drop too.
  const arm = () => { clearTimeout(watchdog); watchdog = setTimeout(lost, d.stallMs); };

  const open = () => {
    es = new d.ES(`${url}?after=${cursor}`);
    es.onopen = () => { failures = 0; onState?.("connected"); arm(); };
    es.onmessage = (m) => { arm(); deliver(JSON.parse(m.data) as ProcessingEvent); };
    es.addEventListener("heartbeat", arm);
    es.onerror = lost;
  };
  open();
  return () => { finished = true; es?.close(); clearTimeout(timer); clearTimeout(watchdog); };
}
