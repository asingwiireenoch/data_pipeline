import { JOB_STAGES } from "../utils/constants.js";

const LABELS = {
  queued: "Queued",
  ingestion: "Ingestion (S3 read)",
  map_transform: "Map / transform",
  shuffle_reduce: "Shuffle & reduce",
  aggregation: "Aggregation",
  write_bigquery: "Write to BigQuery",
  completed: "Complete",
  failed: "Failed",
  stopped: "Stopped",
};

export default function PipelineStatus({ status }) {
  if (!status) return null;
  const stage = status.current_stage || "queued";
  const idx = JOB_STAGES.indexOf(stage);
  const pct =
    stage === "completed"
      ? 100
      : stage === "failed" || stage === "stopped"
        ? 0
        : idx >= 0
          ? Math.min(95, Math.round(((idx + 1) / JOB_STAGES.length) * 100))
          : 10;

  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <p className="text-xs uppercase tracking-wide text-slate-500">Job</p>
          <p className="font-mono text-sm text-white">{status.job_id}</p>
        </div>
        <div className="text-right">
          <p className="text-xs uppercase tracking-wide text-slate-500">Status</p>
          <p className="text-sm font-semibold capitalize text-brand-400">{status.status}</p>
        </div>
      </div>
      <p className="mt-3 text-sm text-slate-300">
        Stage: <span className="text-white">{LABELS[stage] || stage}</span>
      </p>
      {status.error_message && (
        <p className="mt-2 rounded-md bg-red-950/50 p-2 text-xs text-red-200">{status.error_message}</p>
      )}
      <div className="mt-4 h-2 w-full overflow-hidden rounded-full bg-slate-800">
        <div
          className="h-full rounded-full bg-gradient-to-r from-brand-600 to-emerald-500 transition-all"
          style={{ width: `${pct}%` }}
        />
      </div>
      <ul className="mt-4 grid gap-1 text-xs text-slate-500 sm:grid-cols-2">
        {JOB_STAGES.map((s) => (
          <li key={s} className={s === stage ? "text-brand-400" : ""}>
            • {LABELS[s] || s}
          </li>
        ))}
      </ul>
    </div>
  );
}
