"use client";
import { useEffect, useMemo, useRef, useState } from "react";
import clsx from "clsx";
import Link from "next/link";
import { PageHeader } from "@/components/layout/PageHeader";
import { EmptyState } from "@/components/ui/EmptyState";
import { Modal } from "@/components/ui/Modal";
import { Status } from "@/components/ui/Status";
import { api, isMock } from "@/lib/api";
import { saveBlob, saveCsv } from "@/lib/download";
import {
  FIELDS,
  OUT_HEAD,
  fhirBundle,
  guessMap,
  maskCell,
  outRows,
  parseFile,
  profile,
  sampleRows,
  validateDatasetForIngestion,
  type Dataset,
  type FieldKey,
  type Row,
  type ValidationOutcome,
} from "@/lib/ingest";
import { useStore } from "@/lib/store";
import { useWork } from "@/lib/work";

const INSPECT_TABS = ["Preview", "Profile", "Map fields"] as const;
const kb = (n: number) => (n ? `${Math.max(1, Math.round(n / 1024))} KB` : "—");
let seq = 0;

interface StagedFile {
  dataset: Dataset;
  file: File | null;
}

export default function IngestionPage() {
  const { addDataset, removeDataset, datasets } = useWork();
  const { revealed, stepUp, addAudit, notify } = useStore();

  const [hospital, setHospital] = useState("Hospital A");
  const [err, setErr] = useState("");
  const [processError, setProcessError] = useState("");
  const [reading, setReading] = useState(false);
  const [over, setOver] = useState(false);

  // Staged file state: selecting/dropping a file ONLY stages it locally; never auto-uploads.
  const [staged, setStaged] = useState<StagedFile | null>(null);
  const [inspectTab, setInspectTab] = useState<number>(0);
  const [validation, setValidation] = useState<ValidationOutcome | null>(null);

  // Processing state
  const [busy, setBusy] = useState(false);
  const [pr, setPr] = useState(0);
  const submittingRef = useRef(false);
  const timer = useRef<ReturnType<typeof setInterval>>();
  const replaceInputRef = useRef<HTMLInputElement>(null);

  // Persisted/session dataset selection for viewing results & exports
  const [sel, setSel] = useState<string | null>(null);
  const [ask, setAsk] = useState<string | null>(null);

  useEffect(() => () => clearInterval(timer.current), []);
  const selectedDataset = datasets.find((x) => x.id === sel) ?? null;
  useEffect(() => {
    if (sel && !datasets.some((x) => x.id === sel)) setSel(null);
  }, [datasets, sel]);

  const makeDataset = (
    name: string,
    rows: Row[],
    format: Dataset["format"],
    size: number,
    targetHospital = hospital
  ): Dataset => {
    const cols = [...new Set(rows.slice(0, 200).flatMap((r) => Object.keys(r)))];
    return {
      id: `ds${++seq}`,
      name,
      format,
      size,
      hospital: targetHospital,
      rows,
      cols,
      map: guessMap(cols),
      addedAt: new Date().toTimeString().slice(0, 5),
      status: "Uploaded",
    };
  };

  const handleSelectFile = async (f?: File) => {
    if (!f || busy) return;
    setErr("");
    setProcessError("");
    setReading(true);
    try {
      const { rows, format } = await parseFile(f);
      if (!rows.length) throw new Error("The file has no data rows.");
      const ds = makeDataset(f.name, rows, format, f.size, hospital);
      setStaged({ dataset: ds, file: f });
      setValidation(null);
      setInspectTab(0);
    } catch (e) {
      setErr(e instanceof Error ? e.message : "Could not read this file.");
    } finally {
      setReading(false);
    }
  };

  const handleUseSample = () => {
    if (busy) return;
    setErr("");
    setProcessError("");
    const ds = makeDataset("sample_hospital_a_adt.csv", sampleRows(), "CSV", 0, hospital);
    setStaged({ dataset: ds, file: null });
    setValidation(null);
    setInspectTab(0);
  };

  const handleRemoveStaged = () => {
    if (busy) return;
    setStaged(null);
    setValidation(null);
    setProcessError("");
    setErr("");
  };

  const handleHospitalChange = (nextHospital: string) => {
    setHospital(nextHospital);
    if (staged && !busy) {
      setStaged({ ...staged, dataset: { ...staged.dataset, hospital: nextHospital } });
      setValidation(null);
      setProcessError("");
    }
  };

  const handleRemap = (k: FieldKey, v: string) => {
    if (!staged || busy) return;
    setStaged({
      ...staged,
      dataset: {
        ...staged.dataset,
        map: { ...staged.dataset.map, [k]: v },
        status: "Uploaded",
        result: undefined,
        backendResult: undefined,
      },
    });
    setValidation(null);
    setProcessError("");
  };

  const handleAddDataset = async () => {
    if (!staged || busy || submittingRef.current) return;

    submittingRef.current = true;
    setProcessError("");

    const outcome = validateDatasetForIngestion(staged.dataset);
    setValidation(outcome);

    if (!outcome.passed) {
      submittingRef.current = false;
      return;
    }

    if (!staged.file) {
      setProcessError(
        "Sample data is a browser-only preview. Upload a Hospital A CSV or Hospital B JSON file to persist records."
      );
      submittingRef.current = false;
      return;
    }

    setBusy(true);
    setPr(0);
    clearInterval(timer.current);

    let progress = 0;
    timer.current = setInterval(() => {
      progress = Math.min(progress + 10, 90);
      setPr(progress);
    }, 500);

    try {
      const backendResult = await api.ingestDataset(staged.file, staged.dataset.hospital);
      clearInterval(timer.current);
      setPr(100);

      const processedDataset: Dataset = {
        ...staged.dataset,
        status: "Processed",
        backendResult,
        result: outcome.result ?? undefined,
      };
      addDataset(processedDataset);
      setSel(processedDataset.id);
      setStaged(null);
      setValidation(null);

      addAudit(
        "Dataset ingested",
        `${processedDataset.hospital}: ${backendResult.processed_records} accepted, ${backendResult.rejected_records} rejected`,
        "Transformation"
      );
      notify(
        `Ingested ${backendResult.processed_records} records for ${processedDataset.hospital}${
          backendResult.rejected_records ? ` (${backendResult.rejected_records} rejected)` : ""
        }.`
      );

      // Refresh live overview/topbar statistics after successful ingestion
      if (!isMock) {
        window.dispatchEvent(new Event("concord:reviews-updated"));
        void api.getDashboardSummary().catch(() => undefined);
      }
    } catch (e) {
      const msg = e instanceof Error ? e.message : "Backend ingestion failed.";
      setProcessError(msg);
      notify(msg);
    } finally {
      clearInterval(timer.current);
      setBusy(false);
      submittingRef.current = false;
    }
  };

  const stagedProfile = useMemo(
    () => (staged ? staged.dataset.profile ?? profile(staged.dataset) : null),
    [staged]
  );

  const dl = (kind: "csv" | "xlsx" | "json" | "fhir" | "issues") => {
    if (!selectedDataset?.result) return;
    const r = selectedDataset.result;
    const base = selectedDataset.name.replace(/\.[^.]+$/, "");
    stepUp("download patient data", async () => {
      addAudit("Dataset exported", `${selectedDataset.hospital} (${kind})`, "Access");
      if (kind === "csv") saveCsv(`${base}_normalized.csv`, OUT_HEAD, outRows(r));
      else if (kind === "json") saveBlob(`${base}_normalized.json`, JSON.stringify(r.ok, null, 2), "application/json");
      else if (kind === "fhir")
        saveBlob(`${base}_fhir_patients.json`, JSON.stringify(fhirBundle(r), null, 2), "application/fhir+json");
      else if (kind === "issues")
        saveCsv(`${base}_issues.csv`, ["record", "issue"], r.bad.map((b) => [b.rec, b.msg]));
      else {
        try {
          const { default: wx } = await import("write-excel-file");
          const cell = (v: string) => ({ value: v, type: String });
          const blob = await wx([OUT_HEAD.map(cell), ...outRows(r).map((x) => x.map(cell))], {
            sheet: "Normalized",
          });
          saveBlob(
            `${base}_normalized.xlsx`,
            blob,
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
          );
        } catch {
          notify("Excel export failed. Use CSV or JSON instead.");
        }
      }
    }, true);
  };

  const renderStagedInspector = () => {
    if (!staged) return null;
    const d = staged.dataset;

    if (inspectTab === 0) {
      const C = d.cols.slice(0, 8);
      return (
        <>
          <div className="bg-infobg p-3 text-info">
            Showing {Math.min(5, d.rows.length)} of {d.rows.length.toLocaleString()} records
            {d.cols.length > 8 ? ` · ${d.cols.length - 8} more columns not shown` : ""}
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-[13px]">
              <thead>
                <tr>
                  {C.map((c) => (
                    <th key={c} scope="col" className="th">
                      {c}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {d.rows.slice(0, 5).map((r, i) => (
                  <tr key={i}>
                    {C.map((c) => (
                      <td key={c} className="td">
                        {maskCell(c, r[c] ?? "", revealed)}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      );
    }

    if (inspectTab === 1 && stagedProfile) {
      const pii = stagedProfile.cols.filter((x) => x.pii).map((x) => x.col);
      return (
        <>
          <dl className="grid grid-cols-2 border-b border-line sm:grid-cols-4">
            {[
              [stagedProfile.n.toLocaleString(), "records"],
              [String(d.cols.length), "columns"],
              [String(stagedProfile.dup), "duplicate rows"],
              [String(stagedProfile.cols.filter((x) => x.pct > 20).length), "columns over 20% missing"],
            ].map(([v, l]) => (
              <div key={l} className="p-3">
                <dd className="text-xl font-semibold">{v}</dd>
                <dt className="text-xs text-mute">{l}</dt>
              </div>
            ))}
          </dl>
          {pii.length > 0 && (
            <div role="status" className="bg-infobg p-3 text-info">
              Likely personal identifiers: {pii.join(", ")}. Handle this dataset as sensitive.
            </div>
          )}
          <div className="max-h-[45vh] overflow-auto">
            <table className="w-full text-[13px]">
              <thead>
                <tr>
                  {["Column", "Type", "Missing", "Distinct", "Range or top values", "Issues"].map((h) => (
                    <th key={h} scope="col" className="th sticky top-0 bg-surf">
                      {h}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {stagedProfile.cols.map((x) => (
                  <tr key={x.col}>
                    <td className="td">{x.col}</td>
                    <td className="td">{x.type}</td>
                    <td className="td">
                      {x.missing} ({x.pct}%)
                      <div aria-hidden className="mt-1 h-1.5 w-16 rounded bg-line">
                        <i className="block h-full rounded bg-warn" style={{ width: `${x.pct}%` }} />
                      </div>
                    </td>
                    <td className="td">{x.distinct}</td>
                    <td className="td">
                      {x.pii && !revealed
                        ? "Hidden while masked"
                        : x.min !== null && ["date", "number"].includes(x.type)
                          ? `${x.min} to ${x.max}`
                          : x.top
                              .map((t) => `${t[0]} (${t[1]})`)
                              .join(", ")
                              .slice(0, 90)}
                    </td>
                    <td className="td">
                      {x.issues.length
                        ? x.issues.map((i) => (
                            <div key={i} className="mb-1">
                              <Status tone="warn">{i}</Status>
                            </div>
                          ))
                        : "None found"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {stagedProfile.more > 0 && (
            <p className="p-3 text-xs text-mute">{stagedProfile.more} more columns not profiled.</p>
          )}
          <div className="flex items-center gap-3 border-t border-line p-3">
            <button
              type="button"
              className="btn"
              onClick={() =>
                saveCsv(
                  `${d.name.replace(/\.[^.]+$/, "")}_profile.csv`,
                  ["column", "type", "missing", "missing_pct", "distinct", "issues"],
                  stagedProfile.cols.map((x) => [x.col, x.type, x.missing, x.pct, x.distinct, x.issues.join("; ")])
                )
              }
            >
              Download profile (CSV)
            </button>
            <span className="text-xs text-mute">Missing values include empty, N/A, null, none and similar.</span>
          </div>
        </>
      );
    }

    return (
      <>
        <div className="bg-infobg p-3 text-info">
          Map columns for validation and exports. Server ingestion uses the Hospital A CSV or Hospital B JSON format.
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-[13px]">
            <thead>
              <tr>
                <th className="th">CONCORD field</th>
                <th className="th">Source column</th>
                <th className="th">Example</th>
              </tr>
            </thead>
            <tbody>
              {FIELDS.map((f) => (
                <tr key={f.key}>
                  <td className="td">
                    {f.label}
                    {f.required ? " (required)" : ""}
                  </td>
                  <td className="td">
                    <select
                      className="rounded border border-line bg-surf px-2 py-1"
                      aria-label={`Source column for ${f.label}`}
                      value={d.map[f.key]}
                      disabled={busy}
                      onChange={(e) => handleRemap(f.key, e.target.value)}
                    >
                      <option value="">Not mapped</option>
                      {d.cols.map((c) => (
                        <option key={c}>{c}</option>
                      ))}
                    </select>
                  </td>
                  <td className="td">
                    {d.map[f.key] ? maskCell(d.map[f.key], d.rows[0]?.[d.map[f.key]] ?? "", revealed) : ""}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </>
    );
  };

  return (
    <>
      <PageHeader
        title="Data Ingestion"
        description="Select a CSV, Excel (.xlsx), or JSON file, validate it locally, and click Add Dataset to ingest into PostgreSQL."
      />

      {/* Step 1: File Selection */}
      <section className="panel mb-4">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-line p-3.5">
          <h2 className="font-semibold">1. Select Dataset File</h2>
          <label className="flex items-center gap-2 text-xs text-mute">
            Hospital source
            <select
              aria-label="Hospital source"
              className="rounded border border-line bg-surf px-2 py-1 text-sm text-ink"
              value={hospital}
              disabled={busy}
              onChange={(e) => handleHospitalChange(e.target.value)}
            >
              {["Hospital A", "Hospital B", "Hospital C"].map((h) => (
                <option key={h}>{h}</option>
              ))}
            </select>
          </label>
        </div>

        {err && (
          <div role="alert" className="bg-errbg p-3 text-err">
            {err}
          </div>
        )}

        <input
          ref={replaceInputRef}
          type="file"
          accept=".csv,.xlsx,.json"
          className="sr-only"
          aria-label="Replace selected dataset file"
          onChange={(e) => {
            void handleSelectFile(e.target.files?.[0]);
            e.target.value = "";
          }}
        />

        {reading ? (
          <div role="status" className="p-8 text-center text-mute">
            Reading file…
          </div>
        ) : (
          <label
            onDragOver={(e) => {
              e.preventDefault();
              setOver(true);
            }}
            onDragLeave={() => setOver(false)}
            onDrop={(e) => {
              e.preventDefault();
              setOver(false);
              void handleSelectFile(e.dataTransfer.files[0]);
            }}
            className={clsx(
              "m-4 block cursor-pointer rounded-lg border-2 border-dashed p-7 text-center text-mute transition-colors duration-150 focus-within:border-action hover:border-action",
              over ? "border-action bg-infobg" : "border-line"
            )}
          >
            <input
              type="file"
              accept=".csv,.xlsx,.json"
              className="sr-only"
              disabled={busy}
              onChange={(e) => {
                void handleSelectFile(e.target.files?.[0]);
                e.target.value = "";
              }}
            />
            <b className="text-ink">Choose a file or drop it here</b>
            <br />
            CSV, Excel (.xlsx) or JSON · up to 5 MB · Selecting a file does not upload it automatically
          </label>
        )}

        <div className="flex flex-wrap items-center justify-between gap-2 p-4 pt-0 text-xs text-mute">
          <span>
            {isMock
              ? "Demo mode: files are read in your browser only and are not sent to a server."
              : "Persisted backend ingestion supports Hospital A CSV and Hospital B JSON. Validate locally first, then click Add Dataset."}
          </span>
          <button type="button" className="btn shrink-0" disabled={busy} onClick={handleUseSample}>
            Use sample data
          </button>
        </div>
      </section>

      {/* Step 2 & 3: Staged File Details, Validation & Explicit Confirmation */}
      {staged && (
        <section className="panel animate-fade-in mb-4">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-line p-3.5">
            <div>
              <h2 className="font-semibold">2. Validate & Confirm Ingestion</h2>
              <p className="mt-0.5 text-xs text-mute">
                Review the selected file, run validation, and confirm with <b>Add Dataset</b>.
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <button
                type="button"
                className="btn"
                disabled={busy}
                onClick={() => replaceInputRef.current?.click()}
              >
                Replace
              </button>
              <button type="button" className="btn btn-danger" disabled={busy} onClick={handleRemoveStaged}>
                Remove
              </button>
            </div>
          </div>

          {/* Selected File Summary */}
          <dl className="grid grid-cols-2 border-b border-line sm:grid-cols-4">
            <div className="border-b border-r border-line p-3 sm:border-b-0">
              <dt className="text-xs text-mute">Filename</dt>
              <dd className="mt-0.5 truncate font-semibold" title={staged.dataset.name}>
                {staged.dataset.name}
              </dd>
            </div>
            <div className="border-b border-line p-3 sm:border-b-0 sm:border-r">
              <dt className="text-xs text-mute">File size</dt>
              <dd className="mt-0.5 font-semibold">
                {kb(staged.dataset.size)} ({staged.dataset.format})
              </dd>
            </div>
            <div className="border-r border-line p-3">
              <dt className="text-xs text-mute">Selected hospital</dt>
              <dd className="mt-0.5 font-semibold">{staged.dataset.hospital}</dd>
            </div>
            <div className="p-3">
              <dt className="text-xs text-mute">Parsed records</dt>
              <dd className="mt-0.5 font-semibold">{staged.dataset.rows.length.toLocaleString()}</dd>
            </div>
          </dl>

          {/* Inspector Tabs (Preview / Profile / Map fields) */}
          <div className="flex gap-1 border-b border-line px-4 pt-2" role="tablist" aria-label="File inspection">
            {INSPECT_TABS.map((label, idx) => (
              <button
                key={label}
                type="button"
                role="tab"
                aria-selected={inspectTab === idx}
                disabled={busy}
                onClick={() => setInspectTab(idx)}
                className={clsx(
                  "border-b-2 px-3 py-2 text-xs font-medium transition-colors",
                  inspectTab === idx ? "border-action text-ink" : "border-transparent text-mute hover:text-ink"
                )}
              >
                {label}
              </button>
            ))}
          </div>
          {renderStagedInspector()}

          {/* Validation & Confirmation */}
          <div className="border-t border-line p-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <button
                type="button"
                className="btn btn-primary"
                disabled={busy}
                onClick={() => void handleAddDataset()}
              >
                {busy ? "Validating & Processing..." : "Add Dataset"}
              </button>
              <div className="text-xs text-mute">
                {!validation
                  ? "Clicking Add Dataset validates the file locally, then ingests it."
                  : validation.passed
                    ? "Validation passed."
                    : "Validation failed. Fix errors or replace the file, then click Add Dataset again."}
              </div>
            </div>

            {validation && (
              <div className="mt-4 rounded-lg border border-line bg-canvas p-3.5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <Status
                      tone={
                        validation.status === "passed"
                          ? "ok"
                          : validation.status === "passed_with_warnings"
                            ? "warn"
                            : "err"
                      }
                    >
                      {validation.status === "passed"
                        ? "Valid"
                        : validation.status === "passed_with_warnings"
                          ? "Valid with warnings"
                          : "Validation failed"}
                    </Status>
                    <span className="text-xs text-mute">
                      {validation.validCount.toLocaleString()} valid · {validation.warningCount} warning
                      {validation.warningCount === 1 ? "" : "s"} · {validation.errorCount} error
                      {validation.errorCount === 1 ? "" : "s"}
                    </span>
                  </div>
                </div>

                {validation.errors.length > 0 && (
                  <ul className="mt-3 space-y-1.5">
                    {validation.errors.slice(0, 8).map((x, idx) => (
                      <li key={`err-${x.rec}-${idx}`} className="flex items-start gap-2 text-xs text-err">
                        <Status tone="err">Error</Status>
                        <span>
                          {x.rec > 0 ? `Record ${x.rec}: ` : ""}
                          {x.msg}
                        </span>
                      </li>
                    ))}
                    {validation.errors.length > 8 && (
                      <li className="text-xs text-mute">
                        {validation.errors.length - 8} more errors not shown.
                      </li>
                    )}
                  </ul>
                )}

                {validation.warnings.length > 0 && (
                  <ul className="mt-3 space-y-1.5">
                    {validation.warnings.slice(0, 4).map((x, idx) => (
                      <li key={`warn-${x.rec}-${idx}`} className="flex items-start gap-2 text-xs text-warn">
                        <Status tone="warn">Warning</Status>
                        <span>
                          Record {x.rec}: {x.msg}
                        </span>
                      </li>
                    ))}
                    {validation.warnings.length > 4 && (
                      <li className="text-xs text-mute">
                        {validation.warnings.length - 4} more warnings not shown.
                      </li>
                    )}
                  </ul>
                )}
              </div>
            )}

            {busy && (
              <div role="status" className="mt-4 rounded-lg border border-line bg-canvas p-4 text-center">
                <h3 className="text-sm font-semibold">Uploading and processing {staged.dataset.name}…</h3>
                <div
                  role="progressbar"
                  aria-label="Backend ingestion progress"
                  aria-valuenow={pr}
                  aria-valuemin={0}
                  aria-valuemax={100}
                  className="mx-auto my-3 h-2 max-w-sm rounded bg-line"
                >
                  <i className="block h-full rounded bg-action transition-[width]" style={{ width: `${pr}%` }} />
                </div>
                <p className="text-xs text-mute">{pr}%</p>
              </div>
            )}

            {processError && (
              <div role="alert" className="mt-4 rounded bg-errbg p-3 text-sm text-err">
                {processError}
              </div>
            )}
          </div>
        </section>
      )}

      {/* Session / Persisted Datasets List */}
      <section className="panel mb-4">
        <div className="flex justify-between border-b border-line p-3.5">
          <h2 className="font-semibold">Ingested Datasets</h2>
          <span className="text-xs text-mute">{datasets.length} in this session</span>
        </div>
        {datasets.length === 0 ? (
          <EmptyState
            title="No datasets ingested in this session yet."
            hint="Select a file, click Validate File, and confirm with Add Dataset to ingest."
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-[13px]">
              <thead>
                <tr>
                  {["Name", "Hospital", "Format", "Size", "Records", "Imported", "Added", "Status", ""].map((h) => (
                    <th key={h} scope="col" className="th">
                      {h}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {datasets.map((x) => (
                  <tr key={x.id} className={clsx(x.id === sel && "bg-infobg")}>
                    <td className="td">{x.name}</td>
                    <td className="td">{x.hospital}</td>
                    <td className="td">{x.format}</td>
                    <td className="td">{kb(x.size)}</td>
                    <td className="td">{x.rows.length.toLocaleString()}</td>
                    <td className="td">{x.backendResult ? x.backendResult.processed_records : "—"}</td>
                    <td className="td">{x.addedAt}</td>
                    <td className="td">
                      <Status tone={x.status === "Processed" ? "ok" : "info"}>{x.status}</Status>
                    </td>
                    <td className="td whitespace-nowrap">
                      <button type="button" className="btn mr-2" onClick={() => setSel(x.id)}>
                        View results
                      </button>
                      <button type="button" className="btn btn-danger" onClick={() => setAsk(x.id)}>
                        Remove
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {/* Selected Processed Dataset Results */}
      {selectedDataset?.backendResult && (
        <section className="panel animate-fade-in">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-line p-3.5">
            <div>
              <h2 className="font-semibold">{selectedDataset.name} — Ingestion Results</h2>
              <span className="text-xs text-mute">
                {selectedDataset.format} · {selectedDataset.hospital}
              </span>
            </div>
            <Status tone={selectedDataset.backendResult.rejected_records ? "warn" : "ok"}>
              Backend ingestion complete
            </Status>
          </div>

          <div role="status" className="p-6 text-center">
            <h3 className="text-base font-semibold">Database processing results</h3>
            <p className="mt-1 text-mute">
              {selectedDataset.backendResult.processed_records} accepted ·{" "}
              {selectedDataset.backendResult.rejected_records} rejected ·{" "}
              {selectedDataset.backendResult.total_records_received} patient records from{" "}
              {selectedDataset.backendResult.source_rows_received} source rows.
            </p>
          </div>

          <div className="border-t border-line p-3">
            <h3 className="mb-2 font-semibold">Generated source mappings</h3>
            <div className="overflow-x-auto">
              <table className="w-full text-[13px]">
                <thead>
                  <tr>
                    {["Source patient ID", "Concord patient ID", "Source record ID"].map((x) => (
                      <th key={x} className="th">
                        {x}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {selectedDataset.backendResult.records.slice(0, 20).map((x) => (
                    <tr key={x.source_record_id}>
                      <td className="td">{x.source_patient_id}</td>
                      <td className="td">{x.concord_patient_id}</td>
                      <td className="td break-all">{x.source_record_id}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {selectedDataset.backendResult.records.length > 20 && (
              <p className="mt-2 text-xs text-mute">
                {selectedDataset.backendResult.records.length - 20} more mappings are available in the API response.
              </p>
            )}
          </div>

          {(selectedDataset.backendResult.errors.length > 0 ||
            selectedDataset.backendResult.validation_warnings.length > 0) && (
            <div className="border-t border-line p-3">
              <h3 className="mb-2 font-semibold">Backend validation issues</h3>
              <ul className="space-y-2">
                {[...selectedDataset.backendResult.errors, ...selectedDataset.backendResult.validation_warnings]
                  .slice(0, 20)
                  .map((issue, i) => (
                    <li key={`${issue.record_number}-${issue.field}-${i}`} className="text-sm">
                      <Status tone={i < selectedDataset.backendResult!.errors.length ? "err" : "warn"}>
                        {i < selectedDataset.backendResult!.errors.length ? "Error" : "Warning"}
                      </Status>{" "}
                      Record {issue.record_number} · {issue.field}: {issue.message}
                    </li>
                  ))}
              </ul>
            </div>
          )}

          <div className="flex flex-wrap items-center gap-2 border-t border-line p-3.5">
            <Link href="/patients" className="btn btn-primary">
              View patients
            </Link>
            <Link href="/resolution" className="btn">
              Run identity resolution
            </Link>
            <Link href="/overview" className="btn">
              View Overview
            </Link>
          </div>

          {selectedDataset.result && (
            <div className="flex flex-wrap items-center gap-2 border-t border-line p-3.5">
              <b className="mr-2">Preview exports</b>
              <button type="button" className="btn btn-primary" onClick={() => dl("csv")}>
                CSV
              </button>
              <button type="button" className="btn" onClick={() => dl("xlsx")}>
                Excel
              </button>
              <button type="button" className="btn" onClick={() => dl("json")}>
                JSON
              </button>
              <button type="button" className="btn" onClick={() => dl("fhir")}>
                FHIR Patient bundle
              </button>
              {selectedDataset.result.bad.length > 0 && (
                <button type="button" className="btn" onClick={() => dl("issues")}>
                  Issues report (CSV)
                </button>
              )}
            </div>
          )}
        </section>
      )}

      <Modal
        open={!!ask}
        title="Remove dataset?"
        onClose={() => setAsk(null)}
        footer={
          <>
            <button type="button" className="btn" onClick={() => setAsk(null)}>
              Cancel
            </button>
            <button
              type="button"
              className="btn btn-primary"
              onClick={() => {
                const id = ask!;
                setAsk(null);
                stepUp("remove this dataset", () => removeDataset(id), true);
              }}
            >
              Remove dataset
            </button>
          </>
        }
      >
        <p className="text-mute">
          {datasets.find((x) => x.id === ask)?.name} and its normalized output will be removed from this session.
        </p>
      </Modal>
    </>
  );
}
