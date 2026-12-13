import clsx from "clsx";
import { useRef, useState } from "react";
import { Button } from "../primitives/Button";

interface Props { onFiles: (files: File[]) => void; disabled?: boolean }

export function DropZone({ onFiles, disabled }: Props) {
  const [over, setOver] = useState(false);
  const input = useRef<HTMLInputElement>(null);
  return (
    <div
      data-state={over ? "drag-over" : "idle"}
      onDragOver={(e) => { e.preventDefault(); setOver(true); }}
      onDragLeave={() => setOver(false)}
      onDrop={(e) => { e.preventDefault(); setOver(false); if (!disabled) onFiles(Array.from(e.dataTransfer.files)); }}
      className={clsx("flex flex-col items-center justify-center gap-3 rounded-md border border-dashed px-6 py-16 transition-colors duration-fast",
        over ? "border-blue-600 bg-blue-50" : "border-line bg-sunk")}
    >
      <p className="m-0 text-text-2">Drop files here, or</p>
      <Button variant="secondary" disabled={disabled} onClick={() => input.current?.click()}>Choose files</Button>
      <input ref={input} type="file" multiple accept=".pdf,.jpg,.jpeg,.png,application/pdf,image/jpeg,image/png" className="sr-only"
        aria-label="Choose files" tabIndex={-1}
        onChange={(e) => { onFiles(Array.from(e.target.files ?? [])); e.target.value = ""; }} />
    </div>
  );
}
