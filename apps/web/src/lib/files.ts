export const MAX_BYTES = 20 * 1024 * 1024;
export type FileKind = "pdf" | "jpeg" | "png";

/** Detect type from content, not extension (FR-ING-1). */
export async function sniffKind(file: File): Promise<FileKind | null> {
  const b = new Uint8Array(await file.slice(0, 8).arrayBuffer());
  if (b[0] === 0x25 && b[1] === 0x50 && b[2] === 0x44 && b[3] === 0x46) return "pdf";
  if (b[0] === 0xff && b[1] === 0xd8 && b[2] === 0xff) return "jpeg";
  if (b[0] === 0x89 && b[1] === 0x50 && b[2] === 0x4e && b[3] === 0x47) return "png";
  return null;
}

export const ERR_TYPE = "This file type is not supported. Upload a PDF, JPG, JPEG or PNG.";
export const ERR_SIZE = "This file is larger than 20 MB. Compress it or split it, then upload again.";

export async function validateFile(file: File): Promise<{ ok: true; kind: FileKind } | { ok: false; error: string }> {
  if (file.size > MAX_BYTES) return { ok: false, error: ERR_SIZE };
  const kind = await sniffKind(file);
  return kind ? { ok: true, kind } : { ok: false, error: ERR_TYPE };
}

export function formatSize(bytes: number): string {
  return bytes >= 1024 * 1024 ? `${(bytes / 1024 / 1024).toFixed(1)} MB` : `${Math.max(1, Math.round(bytes / 1024))} KB`;
}
