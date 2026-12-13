import type { ReactNode } from "react";

/** Designed empty state: Display-md title, one sentence, one action (UI spec 10). */
export function EmptyState({ title, body, action }: { title: string; body: string; action?: ReactNode }) {
  return (
    <div className="flex flex-col items-center gap-3 px-6 py-16 text-center">
      <h2 className="t-display-md">{title}</h2>
      <p className="max-w-[44ch] text-text-2">{body}</p>
      {action}
    </div>
  );
}
