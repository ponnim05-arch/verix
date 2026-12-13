import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { live, type LiveDeps } from "./sse";
import type { ProcessingEvent } from "./types";

const ev = (seq: number, type: ProcessingEvent["type"] = "stage_changed"): ProcessingEvent => ({ seq, ts: "2026-12-13T00:00:00Z", document_id: "d", type });

class FakeES {
  static all: FakeES[] = [];
  onopen: (() => void) | null = null;
  onmessage: ((m: { data: string }) => void) | null = null;
  onerror: (() => void) | null = null;
  closed = false;
  constructor(public url: string) { FakeES.all.push(this); }
  close() { this.closed = true; }
  listeners: Record<string, () => void> = {};
  addEventListener(name: string, fn: () => void) { this.listeners[name] = fn; }
  push(e: ProcessingEvent) { this.onmessage?.({ data: JSON.stringify(e) }); }
}

const deps = (fetchFn: LiveDeps["fetchFn"] = vi.fn() as unknown as LiveDeps["fetchFn"]): LiveDeps =>
  ({ ES: FakeES as unknown as typeof EventSource, fetchFn, failuresBeforePolling: 3, pollMs: 1000, stallMs: 10000 });

beforeEach(() => { FakeES.all = []; vi.useFakeTimers(); });
afterEach(() => vi.useRealTimers());

describe("live event stream", () => {
  it("delivers events once and closes on the terminal event", () => {
    const got: number[] = [], states: string[] = [];
    live("d", (e) => got.push(e.seq!), (s) => states.push(s), deps());
    const es = FakeES.all[0]!;
    es.onopen?.(); es.push(ev(1)); es.push(ev(2)); es.push(ev(2)); es.push(ev(3, "job_finished"));
    expect(got).toEqual([1, 2, 3]);
    expect(states).toEqual(["connected", "closed"]);
    expect(es.closed).toBe(true);
  });

  it("reconnects with backoff and resumes after the last event seen", () => {
    const got: number[] = [], states: string[] = [];
    live("d", (e) => got.push(e.seq!), (s) => states.push(s), deps());
    FakeES.all[0]!.push(ev(1)); FakeES.all[0]!.push(ev(2));
    FakeES.all[0]!.onerror?.();
    expect(states.at(-1)).toBe("reconnecting");
    vi.advanceTimersByTime(1000);
    expect(FakeES.all).toHaveLength(2);
    expect(FakeES.all[1]!.url).toContain("after=2");
    FakeES.all[1]!.onopen?.(); FakeES.all[1]!.push(ev(2)); FakeES.all[1]!.push(ev(3));
    expect(got).toEqual([1, 2, 3]);
    expect(states.at(-1)).toBe("connected");
  });

  it("falls back to polling after repeated failures and finishes there", async () => {
    const got: number[] = [], states: string[] = [];
    const fetchFn = vi.fn()
      .mockRejectedValueOnce(new Error("offline"))
      .mockResolvedValueOnce({ status: 200, ok: true, json: async () => [ev(1), ev(2)] })
      .mockResolvedValueOnce({ status: 200, ok: true, json: async () => [ev(2), ev(3, "job_finished")] });
    live("d", (e) => got.push(e.seq!), (s) => states.push(s), deps(fetchFn as unknown as LiveDeps["fetchFn"]));
    FakeES.all.at(-1)!.onerror?.(); await vi.advanceTimersByTimeAsync(1000);   // backoff 1s, retry
    FakeES.all.at(-1)!.onerror?.(); await vi.advanceTimersByTimeAsync(2000);   // backoff 2s, retry
    expect(FakeES.all).toHaveLength(3);
    FakeES.all.at(-1)!.onerror?.();                                            // third failure: switch to polling
    await vi.advanceTimersByTimeAsync(0);                                      // first poll: network error
    expect(states.at(-1)).toBe("reconnecting");
    await vi.advanceTimersByTimeAsync(1000);                  // second poll: events 1-2
    await vi.advanceTimersByTimeAsync(1000);                  // third poll: 2 (duplicate) and 3
    expect(got).toEqual([1, 2, 3]);
    expect(states.at(-1)).toBe("closed");
    expect(String(fetchFn.mock.calls[1]![0])).toContain("after=0");
    expect(String(fetchFn.mock.calls[2]![0])).toContain("after=2");
    expect(fetchFn.mock.calls[1]![1]).toMatchObject({ headers: { Accept: "application/json" } });
  });

  it("stops quietly when the document has no job (204)", async () => {
    const states: string[] = [];
    const fetchFn = vi.fn().mockResolvedValue({ status: 204, ok: true });
    live("d", () => undefined, (s) => states.push(s), deps(fetchFn as unknown as LiveDeps["fetchFn"]));
    FakeES.all.at(-1)!.onerror?.(); await vi.advanceTimersByTimeAsync(1000);
    FakeES.all.at(-1)!.onerror?.(); await vi.advanceTimersByTimeAsync(2000);
    FakeES.all.at(-1)!.onerror?.();
    await vi.advanceTimersByTimeAsync(0);
    expect(states.at(-1)).toBe("closed");
    expect(fetchFn).toHaveBeenCalledTimes(1);
  });

  it("unsubscribe stops everything", () => {
    const stop = live("d", () => undefined, undefined, deps());
    stop();
    expect(FakeES.all[0]!.closed).toBe(true);
  });

  it("treats a silent stream as dropped, but not one that keeps heartbeating", () => {
    const states: string[] = [];
    live("d", () => undefined, (st) => states.push(st), deps());
    const es = FakeES.all[0]!;
    es.onopen?.();
    vi.advanceTimersByTime(8000); es.listeners["heartbeat"]!();
    vi.advanceTimersByTime(8000); es.listeners["heartbeat"]!();
    expect(states).toEqual(["connected"]);
    vi.advanceTimersByTime(10000);
    expect(states.at(-1)).toBe("reconnecting");
    expect(es.closed).toBe(true);
  });
});
