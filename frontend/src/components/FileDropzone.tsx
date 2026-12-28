import { useRef, useState, type DragEvent } from "react";
import { UploadCloud } from "lucide-react";
import { cx } from "../utils/format";

export const MAX_MB = 5;
const OK = [".pdf", ".docx"];

export function validateResumeFile(f: File): string | null {
  const ext = f.name.slice(f.name.lastIndexOf(".")).toLowerCase();
  if (!OK.includes(ext)) return "Only PDF and DOCX files are supported.";
  if (f.size === 0) return "This file is empty.";
  if (f.size > MAX_MB * 1024 * 1024) return `File is larger than ${MAX_MB} MB.`;
  return null;
}

export function FileDropzone({ onFile, disabled }: { onFile: (f: File) => void; disabled?: boolean }) {
  const [drag, setDrag] = useState(false);
  const input = useRef<HTMLInputElement>(null);
  const handle = (files: FileList | null) => { if (files?.[0]) onFile(files[0]); };
  const onDrop = (e: DragEvent) => { e.preventDefault(); setDrag(false); if (!disabled) handle(e.dataTransfer.files); };
  return (
    <div
      onDragOver={(e) => { e.preventDefault(); setDrag(true); }} onDragLeave={() => setDrag(false)} onDrop={onDrop}
      onClick={() => !disabled && input.current?.click()}
      onKeyDown={(e) => (e.key === "Enter" || e.key === " ") && !disabled && input.current?.click()}
      role="button" tabIndex={0} aria-label="Upload resume: drag and drop or click to browse"
      className={cx("flex cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed px-6 py-10 text-center transition-colors",
        drag ? "border-brand-500 bg-brand-50" : "border-ink-200 bg-ink-50/50 hover:border-ink-300 hover:bg-ink-50", disabled && "pointer-events-none opacity-60")}>
      <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-2xl bg-white text-brand-600 shadow-card"><UploadCloud className="h-6 w-6" /></div>
      <p className="text-sm font-medium text-ink-800">Drop your resume here, or <span className="text-brand-700 underline underline-offset-2">browse</span></p>
      <p className="mt-1 text-xs text-ink-500">PDF or DOCX · up to {MAX_MB} MB · text-based PDFs only (no OCR)</p>
      <input ref={input} type="file" accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        className="hidden" data-testid="file-input" onChange={(e) => { handle(e.target.files); e.target.value = ""; }} />
    </div>
  );
}
