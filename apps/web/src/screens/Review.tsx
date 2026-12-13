import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useEffect, useRef, useState } from "react";
import { ReviewCard } from "@/components/domain/ReviewCard";
import { PageHeader } from "@/components/layout/PageHeader";
import { EmptyState, Select, Skeleton } from "@/components/primitives";
import { api } from "@/lib/api";
import { useReview } from "@/lib/hooks";
import type { ReviewDecision, ReviewItem } from "@/lib/types";

interface Decided { item: ReviewItem; decision: ReviewDecision; value?: string; time: string; expires: number }
const hhmm = () => new Date().toTimeString().slice(0, 5);

export function Review() {
  const qc = useQueryClient();
  const { data, isLoading } = useReview();
  const [decided, setDecided] = useState<Record<string, Decided>>({});
  const [focus, setFocus] = useState(0);
  const [type, setType] = useState("");
  const root = useRef<HTMLDivElement>(null);

  const decide = useMutation({ mutationFn: ({ item, d, v }: { item: ReviewItem; d: ReviewDecision; v?: string }) => api.decide(item.id, d, v) });
  const undo = useMutation({ mutationFn: (id: string) => api.undoDecision(id), onSuccess: () => void qc.invalidateQueries() });

  // Decided cards stay for 10 s with Undo, then leave the queue (UI spec 6.8).
  useEffect(() => {
    const t = setInterval(() => {
      const now = Date.now();
      setDecided((cur) => {
        const left = Object.fromEntries(Object.entries(cur).filter(([, d]) => d.expires > now));
        if (Object.keys(left).length !== Object.keys(cur).length) void qc.invalidateQueries();
        return left;
      });
    }, 1000);
    return () => clearInterval(t);
  }, [qc]);

  const live = (data ?? []).filter((i) => !type || (i.filename.match(/receipt/) ? "receipt" : "invoice") === type);
  const rows = [...live, ...Object.values(decided).map((d) => d.item).filter((i) => !live.some((l) => l.id === i.id))].sort((a, b) => b.risk - a.risk);
  const pending = rows.filter((r) => !decided[r.id]);

  function onDecide(item: ReviewItem, decision: ReviewDecision, value?: string) {
    decide.mutate({ item, d: decision, v: value }, { onSuccess: () => setDecided((c) => ({ ...c, [item.id]: { item, decision, value, time: hhmm(), expires: Date.now() + 10_000 } })) });
  }

  function onKeyDown(e: React.KeyboardEvent) {
    if ((e.target as HTMLElement).tagName === "INPUT" && (e.target as HTMLInputElement).type === "text") return;
    if (e.key === "j") setFocus((f) => Math.min(f + 1, pending.length - 1));
    else if (e.key === "k") setFocus((f) => Math.max(f - 1, 0));
    else if (/^[1-9]$/.test(e.key)) {
      const card = root.current?.querySelectorAll("section[data-review-id]")[focus];
      card?.querySelectorAll<HTMLInputElement>('input[type="radio"]')[Number(e.key) - 1]?.click();
    } else if (e.key === "Enter" && (e.target as HTMLElement).tagName !== "BUTTON") {
      const item = pending[focus];
      const card = root.current?.querySelector(`section[data-review-id="${item?.id}"]`);
      card?.querySelector<HTMLButtonElement>("button.bg-blue-600")?.click();
    }
  }

  return (
    <div ref={root} onKeyDown={onKeyDown}>
      <PageHeader title="Review queue" subtitle={<span className="num">{pending.length} pending</span>} />
      <div className="mb-4 flex items-center gap-3">
        <span className="t-caption">Sort: Highest risk</span>
        <Select aria-label="Filter by type" value={type} onChange={(e) => setType(e.target.value)}><option value="">All types</option><option value="invoice">Invoice</option><option value="receipt">Receipt</option></Select>
        <span className="t-caption ml-auto hidden md:inline">j / k move · 1 2 3 pick a reading · Enter accept</span>
      </div>
      {isLoading ? <Skeleton className="h-48 w-full" /> : rows.length === 0 ? (
        <EmptyState title="Review queue" body="Nothing to review. Every field was verified or recovered." />
      ) : (
        <div className="space-y-4" aria-live="polite">
          {rows.map((item) => {
            const d = decided[item.id];
            return <ReviewCard key={item.id} item={item} focused={!d && pending[focus]?.id === item.id}
              decided={d ? { decision: d.decision, value: d.value, reviewer: "you", time: d.time } : null}
              onDecide={(dec, v) => onDecide(item, dec, v)} onUndo={() => { undo.mutate(item.id); setDecided((c) => { const n = { ...c }; delete n[item.id]; return n; }); }} />;
          })}
        </div>
      )}
    </div>
  );
}
