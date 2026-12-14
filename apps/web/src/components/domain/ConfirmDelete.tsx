import type { ReactNode } from "react";
import { Button, Dialog } from "@/components/primitives";

interface Props {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  title: string;
  body: ReactNode;
  confirmLabel: string;
  busy?: boolean;
  onConfirm: () => void;
}

/** Destructive actions name what they do in words, say what is lost, and cannot be sent twice (UI spec 2). */
export function ConfirmDelete({ open, onOpenChange, title, body, confirmLabel, busy = false, onConfirm }: Props) {
  return (
    <Dialog open={open} onOpenChange={onOpenChange} title={title}>
      <p className="m-0 mb-6 text-text-2">{body}</p>
      <div className="flex justify-end gap-2">
        <Button onClick={() => onOpenChange(false)} disabled={busy}>Cancel</Button>
        <Button variant="destructive" onClick={onConfirm} disabled={busy}>{confirmLabel}</Button>
      </div>
    </Dialog>
  );
}
