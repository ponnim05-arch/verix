import * as D from "@radix-ui/react-dialog";
import { X } from "lucide-react";
import type { ReactNode } from "react";

interface Props { open: boolean; onOpenChange: (o: boolean) => void; title: string; children: ReactNode; side?: "center" | "right" }

/** Dialog and right-hand drawer (Reports detail). Focus is trapped and returned by Radix. */
export function Dialog({ open, onOpenChange, title, children, side = "center" }: Props) {
  return (
    <D.Root open={open} onOpenChange={onOpenChange}>
      <D.Portal>
        <D.Overlay className="fixed inset-0 z-40 bg-ink-950/50" />
        <D.Content
          aria-describedby={undefined}
          className={
            side === "right"
              ? "fixed right-0 top-0 z-50 h-full w-full max-w-[480px] overflow-y-auto border-l border-line bg-surface p-6 shadow-e2"
              : "fixed left-1/2 top-1/2 z-50 w-full max-w-[520px] -translate-x-1/2 -translate-y-1/2 rounded-md border border-line bg-surface p-6 shadow-e2"
          }
        >
          <div className="mb-4 flex items-center justify-between">
            <D.Title className="t-title">{title}</D.Title>
            <D.Close aria-label="Close" className="rounded-sm p-1 text-text-3 hover:bg-sunk"><X size={20} strokeWidth={1.5} /></D.Close>
          </div>
          {children}
        </D.Content>
      </D.Portal>
    </D.Root>
  );
}
