/** Saves a file from the browser. In production prefer a signed, audited download endpoint. */
export function saveBlob(name: string, data: BlobPart, type: string) {
  const url = URL.createObjectURL(new Blob([data], { type }));
  const a = document.createElement("a");
  a.href = url; a.download = name; document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
const guard = (v: unknown) => { const s = String(v ?? ""); return `"${(/^[=+\-@\t\r]/.test(s) ? "'" + s : s).replace(/"/g, '""')}"`; }; // blocks CSV formula injection
export const toCsv = (head: string[], rows: unknown[][]) => [head, ...rows].map((r) => r.map(guard).join(",")).join("\n");
export const saveCsv = (name: string, head: string[], rows: unknown[][]) => saveBlob(name, toCsv(head, rows), "text/csv;charset=utf-8");
