import { useEffect, useState } from "react";
import AlertBanner from "../components/AlertBanner.jsx";
import PipelineStatus from "../components/PipelineStatus.jsx";
import { usePipeline } from "../context/PipelineContext.jsx";
import * as pipelineService from "../services/pipelineService.js";
import * as uploadService from "../services/uploadService.js";
import { formatDate } from "../utils/formatters.js";

const STATUS_COLORS = {
  completed: "text-emerald-400",
  failed: "text-red-400",
  stopped: "text-amber-400",
  running: "text-blue-400",
  pending: "text-slate-400",
};

function Spinner() {
  return (
    <div className="flex items-center gap-2 text-slate-500 text-sm">
      <svg className="animate-spin h-4 w-4" viewBox="0 0 24 24" fill="none">
        <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
        <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z" />
      </svg>
      Loading…
    </div>
  );
}

export default function Pipeline() {
  const { activeJobId, setActiveJobId, setLastStatus } = usePipeline();
  const [files, setFiles] = useState([]);
  const [s3Key, setS3Key] = useState("");
  const [jobType, setJobType] = useState("aggregate");
  const [groupCol, setGroupCol] = useState("brand");
  const [valueCol, setValueCol] = useState("price_usd");
  const [status, setStatus] = useState(null);
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  // Initial data load
  useEffect(() => {
    (async () => {
      try {
        const [f, h] = await Promise.all([
          uploadService.listFiles(),
          pipelineService.getPipelineHistory(),
        ]);
        setFiles(f);
        setHistory(h);
      } catch {
        setError("Failed to load initial data.");
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  // Subscribe to SSE stream when a job is active
  useEffect(() => {
    if (!activeJobId) return;
    const unsubscribe = pipelineService.subscribeToJob(
      activeJobId,
      (s) => {
        setStatus(s);
        setLastStatus(s);
        setError((prev) =>
          prev === "Job stream interrupted. Attempting to reconnect…" ? "" : prev
        );
      },
      () => setError("Job stream interrupted. Attempting to reconnect…"),
    );
    return unsubscribe;
  }, [activeJobId, setLastStatus]);

  const run = async () => {
    setError("");
    if (!s3Key) { setError("Select a file key from the list."); return; }
    setSubmitting(true);
    try {
      const res = await pipelineService.runPipeline({
        s3_key: s3Key,
        job_type: jobType,
        group_col: groupCol,
        value_col: valueCol,
      });
      setActiveJobId(res.job_id);
      setStatus(null);
      const h = await pipelineService.getPipelineHistory();
      setHistory(h);
    } catch (e) {
      setError(e.response?.data?.detail || e.message);
    } finally {
      setSubmitting(false);
    }
  };

  const stop = async () => {
    if (!activeJobId) return;
    try {
      await pipelineService.stopPipeline(activeJobId);
    } catch (e) {
      setError(e.response?.data?.detail || e.message);
    }
  };

  return (
    <div>
      <h1 className="text-2xl font-bold text-white">Pipeline</h1>
      <p className="mt-1 text-sm text-slate-400">
        Trigger PySpark processing (subprocess/EMR) and monitor real-time stage progress via SSE.
      </p>
      <AlertBanner message={error} onClose={() => setError("")} />

      {loading ? (
        <div className="mt-10 flex justify-center"><Spinner /></div>
      ) : (
        <>
          <div className="mt-6 grid gap-6 lg:grid-cols-2">
            <div className="space-y-4 rounded-xl border border-slate-800 bg-slate-900/50 p-4">
              {/* File select */}
              <div>
                <label className="text-xs font-medium text-slate-400">
                  Input file{" "}
                  <span className="text-slate-600">(S3 key under raw/)</span>
                </label>
                <select
                  className="mt-1 w-full rounded-md border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-white"
                  value={s3Key}
                  onChange={(e) => setS3Key(e.target.value)}
                >
                  <option value="">Select uploaded file…</option>
                  {files.map((f) => (
                    <option key={f.key} value={f.key}>
                      {f.key}
                    </option>
                  ))}
                </select>
                {!files.length && (
                  <p className="mt-1 text-xs text-amber-400">
                    No files found — upload a dataset first.
                  </p>
                )}
              </div>

              {/* Job type */}
              <div>
                <label className="text-xs font-medium text-slate-400">Job type</label>
                <select
                  className="mt-1 w-full rounded-md border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-white"
                  value={jobType}
                  onChange={(e) => setJobType(e.target.value)}
                >
                  <option value="aggregate">aggregate</option>
                  <option value="filter">filter (drop null group key)</option>
                  <option value="wordcount">wordcount (distinct tokens)</option>
                </select>
              </div>

              {/* Columns */}
              <div className="grid gap-3 sm:grid-cols-2">
                <div>
                  <label className="text-xs font-medium text-slate-400">Group column</label>
                  <input
                    className="mt-1 w-full rounded-md border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-white"
                    value={groupCol}
                    onChange={(e) => setGroupCol(e.target.value)}
                  />
                </div>
                <div>
                  <label className="text-xs font-medium text-slate-400">Value column (avg)</label>
                  <input
                    className="mt-1 w-full rounded-md border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-white"
                    value={valueCol}
                    onChange={(e) => setValueCol(e.target.value)}
                  />
                </div>
              </div>

              {/* Actions */}
              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  onClick={run}
                  disabled={submitting || !s3Key}
                  className="rounded-md bg-brand-600 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-500 disabled:opacity-50"
                >
                  {submitting ? "Scheduling…" : "Run pipeline"}
                </button>
                <button
                  type="button"
                  onClick={stop}
                  disabled={!activeJobId}
                  className="rounded-md bg-slate-800 px-4 py-2 text-sm text-slate-200 hover:bg-slate-700 disabled:opacity-40"
                >
                  Stop job
                </button>
              </div>
            </div>

            <PipelineStatus status={status} />
          </div>

          {/* History table */}
          <h2 className="mt-10 text-sm font-semibold text-white">Job history</h2>
          <div className="mt-3 overflow-hidden rounded-xl border border-slate-800">
            <table className="min-w-full text-sm">
              <thead className="bg-slate-900/80 text-left text-xs text-slate-500">
                <tr>
                  <th className="px-4 py-2">Job ID</th>
                  <th className="px-4 py-2">Status</th>
                  <th className="px-4 py-2">Stage</th>
                  <th className="px-4 py-2">Input</th>
                  <th className="px-4 py-2">Created</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800 text-slate-300">
                {history.map((j) => (
                  <tr
                    key={j.job_id}
                    className="cursor-pointer hover:bg-slate-800/40 transition-colors"
                    onClick={() => setActiveJobId(j.job_id)}
                    title="Click to watch this job"
                  >
                    <td className="px-4 py-2 font-mono text-xs">{j.job_id}</td>
                    <td className={`px-4 py-2 capitalize font-medium ${STATUS_COLORS[j.status] || "text-slate-400"}`}>
                      {j.status}
                    </td>
                    <td className="px-4 py-2 text-xs">{j.current_stage}</td>
                    <td className="max-w-xs truncate px-4 py-2 text-xs">{j.s3_input_key}</td>
                    <td className="px-4 py-2 text-xs text-slate-500">{formatDate(j.created_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            {!history.length && <p className="p-4 text-sm text-slate-500">No history.</p>}
          </div>
        </>
      )}
    </div>
  );
}
