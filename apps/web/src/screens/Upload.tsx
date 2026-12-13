import { useMutation, useQueryClient } from "@tanstack/react-query";
import { FileText, X } from "lucide-react";
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { DropZone } from "@/components/domain/DropZone";
import { PageHeader } from "@/components/layout/PageHeader";
import { Button, Select } from "@/components/primitives";
import { api } from "@/lib/api";
import { IS_MOCK } from "@/lib/mode";
import { formatSize, validateFile, type FileKind } from "@/lib/files";
import { safeFilename } from "@/lib/format";

interface Item { id: number; file: File; error?: string; kind?: FileKind; preview?: string }
type Choice = "auto" | "invoice" | "receipt";
const FAULTS: { value: string; label: string }[] = [
  { value: "blur", label: "Blurred" }, { value: "motion_blur", label: "Motion blur" }, { value: "jpeg", label: "Compressed" },
  { value: "downscale", label: "Low resolution" }, { value: "rotation", label: "Rotated" }, { value: "low_contrast", label: "Low contrast" },
  { value: "noise", label: "Noisy" }, { value: "occlusion", label: "Covered" },
];
const CHOICES: { value: Choice; label: string }[] = [{ value: "auto", label: "Automatic" }, { value: "invoice", label: "Invoice" }, { value: "receipt", label: "Receipt" }];
let seq = 1;

export function Upload() {
  const nav = useNavigate();
  const qc = useQueryClient();
  const [items, setItems] = useState<Item[]>([]);
  const [choice, setChoice] = useState<Choice>("auto");
  const ready = items.filter((i) => !i.error);

  useEffect(() => () => items.forEach((i) => i.preview && URL.revokeObjectURL(i.preview)), []); // eslint-disable-line react-hooks/exhaustive-deps

  async function add(files: File[]) {
    const next: Item[] = [];
    for (const file of files) {
      const v = await validateFile(file);
      next.push({ id: seq++, file, error: v.ok ? undefined : v.error, kind: v.ok ? v.kind : undefined, preview: v.ok && v.kind !== "pdf" ? URL.createObjectURL(file) : undefined });
    }
    setItems((cur) => [...cur, ...next]);
  }

  const submit = useMutation({
    mutationFn: async () => {
      const docs = await api.upload(ready.map((i) => i.file), choice === "auto" ? undefined : choice);
      return docs;
    },
    onSuccess: (docs) => {
      void qc.invalidateQueries();
      if (docs.length === 1) nav(`/documents/${docs[0]!.id}/processing`);
      else nav("/documents");
    },
  });

  const [fault, setFault] = useState("blur");
  const damaged = useMutation({
    mutationFn: () => api.injectFault({ fault, severity: "medium" }),
    onSuccess: (d) => { void qc.invalidateQueries(); nav(`/documents/${d.id}/processing`); },
  });

  return (
    <>
      <PageHeader title="Upload documents" subtitle="PDF, JPG, JPEG or PNG. Up to 20 MB and 20 pages each." />
      <div className="max-w-[760px]">
        <DropZone onFiles={(f) => void add(f)} disabled={submit.isPending} />
        <fieldset className="mt-6 flex items-center gap-6 border-0 p-0">
          <legend className="t-caption mb-2 float-left mr-6 pt-0.5">Document type</legend>
          {CHOICES.map((c) => (
            <label key={c.value} className="flex cursor-pointer items-center gap-2">
              <input type="radio" name="doctype" checked={choice === c.value} onChange={() => setChoice(c.value)} />{c.label}
            </label>
          ))}
        </fieldset>
        {items.length > 0 && (
          <ul className="m-0 mt-6 list-none divide-y divide-line p-0" aria-label="Selected files">
            {items.map((i) => (
              <li key={i.id} className="flex items-center gap-4 py-3" data-error={i.error ? "true" : undefined}>
                {i.preview ? <img src={i.preview} alt="" className="h-10 w-10 rounded-sm border border-line object-cover" />
                  : <span className="flex h-10 w-10 items-center justify-center rounded-sm bg-sunk text-ink-500"><FileText size={18} strokeWidth={1.5} aria-hidden="true" /></span>}
                <div className="min-w-0 flex-1">
                  <div className="t-body-strong truncate">{safeFilename(i.file.name)}</div>
                  {i.error ? <div role="alert" className="text-red-700">{i.error}</div> : <div className="t-caption num">{formatSize(i.file.size)} · Ready</div>}
                </div>
                <Button variant="ghost" compact aria-label={`Remove ${safeFilename(i.file.name)}`} onClick={() => setItems((c) => c.filter((x) => x.id !== i.id))}><X size={14} strokeWidth={1.5} />Remove</Button>
              </li>
            ))}
          </ul>
        )}
        {!IS_MOCK && (
          <section className="mt-10 border-t border-line pt-6" aria-labelledby="damaged-h">
            <h2 id="damaged-h" className="t-body-strong m-0">Try a damaged sample</h2>
            <p className="t-caption mt-1">Creates a labelled sample invoice, adds one fault on purpose, and runs it through VERIX.</p>
            <div className="mt-3 flex items-center gap-3">
              <Select aria-label="Fault to add" value={fault} onChange={(e) => setFault(e.target.value)}>
                {FAULTS.map((f) => <option key={f.value} value={f.value}>{f.label}</option>)}
              </Select>
              <Button disabled={damaged.isPending} onClick={() => damaged.mutate()}>Process damaged sample</Button>
            </div>
            {damaged.isError && <p role="alert" className="mt-3 text-red-700">{(damaged.error as Error).message}</p>}
          </section>
        )}
        {submit.isError && <p role="alert" className="mt-4 text-red-700">{(submit.error as Error).message}</p>}
        <div className="mt-6 flex justify-end">
          <Button variant="primary" disabled={ready.length === 0 || submit.isPending} onClick={() => submit.mutate()}>Process document</Button>
        </div>
      </div>
    </>
  );
}
