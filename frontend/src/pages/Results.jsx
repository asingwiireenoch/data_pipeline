import { useEffect, useMemo, useState } from "react";
import AlertBanner from "../components/AlertBanner.jsx";
import BarChart from "../components/Charts/BarChart.jsx";
import PieChart from "../components/Charts/PieChart.jsx";
import ResultsTable from "../components/ResultsTable.jsx";
import { usePipeline } from "../context/PipelineContext.jsx";
import * as pipelineService from "../services/pipelineService.js";
import * as resultsService from "../services/resultsService.js";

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

export default function Results() {
  const { activeJobId } = usePipeline();

  const [completedJobs, setCompletedJobs] = useState([]);
  const [jobId, setJobId] = useState(activeJobId || "");
  const [summary, setSummary] = useState(null);
  const [table, setTable] = useState(null);
  const [page, setPage] = useState(1);
  const [historyLoading, setHistoryLoading] = useState(true);
  const [resultsLoading, setResultsLoading] = useState(false);
  const [error, setError] = useState("");

  // Sync active job from pipeline context
  useEffect(() => {
    if (activeJobId) setJobId(activeJobId);
  }, [activeJobId]);

  // Load completed-job list for the dropdown
  useEffect(() => {
    (async () => {
      try {
        const all = await pipelineService.getPipelineHistory();
        setCompletedJobs(all.filter((j) => j.status === "completed"));
      } catch {
        // non-fatal — fall back to manual input
      } finally {
        setHistoryLoading(false);
      }
    })();
  }, []);

  const barData = useMemo(() => {
    const s = summary?.chart_series?.by_dimension || [];
    return s.map((r) => ({ name: r.name || r.bucket, count: r.count, avg: r.avg }));
  }, [summary]);

  const pieData = useMemo(
    () => barData.slice(0, 8).map((r) => ({ name: r.name, value: r.count })),
    [barData],
  );

  const load = async (p = 1) => {
    setError("");
    if (!jobId) { setError("Select or enter a completed job ID."); return; }
    setResultsLoading(true);
    try {
      const [sum, tab] = await Promise.all([
        resultsService.getSummary(jobId),
        resultsService.getTable(jobId, p, 25),
      ]);
      setSummary(sum);
      setTable(tab);
      setPage(p);
    } catch (e) {
      setSummary(null);
      setTable(null);
      setError(e.response?.data?.detail || e.message);
    } finally {
      setResultsLoading(false);
    }
  };

  const exportCsv = async () => {
    if (!jobId) return;
    try {
      await resultsService.downloadExport(jobId);
    } catch (e) {
      setError(e.response?.data?.detail || e.message);
    }
  };

  return (
    <div>
      <h1 className="text-2xl font-bold text-white">Results</h1>
      <p className="mt-1 text-sm text-slate-400">Aggregated metrics served from BigQuery.</p>
      <AlertBanner message={error} onClose={() => setError("")} />

      {/* Job selector */}
      <div className="mt-6 flex flex-wrap items-end gap-3">
        <div className="flex flex-col gap-1">
          <label className="text-xs text-slate-400">Completed job</label>
          {historyLoading ? (
            <Spinner />
          ) : completedJobs.length > 0 ? (
            <select
              className="w-80 max-w-full rounded-md border border-slate-700 bg-slate-900 px-3 py-2 font-mono text-sm text-white"
              value={jobId}
              onChange={(e) => {
                setJobId(e.target.value);
                setSummary(null);
                setTable(null);
              }}
            >
              <option value="">Select a completed job…</option>
              {completedJobs.map((j) => (
                <option key={j.job_id} value={j.job_id}>
                  {j.job_id.slice(0, 8)}… — {j.job_type} — {j.s3_input_key}
                </option>
              ))}
            </select>
          ) : (
            /* Fallback: no completed jobs yet — let user paste UUID manually */
            <input
              className="w-80 max-w-full rounded-md border border-slate-700 bg-slate-900 px-3 py-2 font-mono text-sm text-white"
              value={jobId}
              onChange={(e) => setJobId(e.target.value)}
              placeholder="No completed jobs — paste uuid"
            />
          )}
        </div>

        <button
          type="button"
          onClick={() => load(1)}
          disabled={!jobId || resultsLoading}
          className="rounded-md bg-brand-600 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-500 disabled:opacity-50"
        >
          {resultsLoading ? "Loading…" : "Load results"}
        </button>
        <button
          type="button"
          onClick={exportCsv}
          disabled={!jobId || !summary}
          className="rounded-md bg-slate-800 px-4 py-2 text-sm text-slate-200 hover:bg-slate-700 disabled:opacity-40"
        >
          Export CSV
        </button>
      </div>

      {/* Metric cards */}
      {summary && summary.metrics?.length > 0 && (
        <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {summary.metrics.map((m) => (
            <div key={m.name} className="rounded-xl border border-slate-800 bg-slate-900/50 p-4">
              <p className="text-xs uppercase text-slate-500">{m.name}</p>
              <p className="mt-1 text-2xl font-semibold text-white">
                {m.value.toLocaleString()} {m.unit || ""}
              </p>
            </div>
          ))}
        </div>
      )}

      {/* Charts */}
      {summary && (
        <div className="mt-10 grid gap-6 lg:grid-cols-2">
          <div className="rounded-xl border border-slate-800 bg-slate-900/40 p-4">
            <h2 className="text-sm font-semibold text-white">Counts by bucket</h2>
            <BarChart data={barData} xKey="name" yKey="count" />
          </div>
          <div className="rounded-xl border border-slate-800 bg-slate-900/40 p-4">
            <h2 className="text-sm font-semibold text-white">Top distribution</h2>
            <PieChart data={pieData} nameKey="name" valueKey="value" />
          </div>
        </div>
      )}

      {/* Detail table */}
      {table && (
        <div className="mt-10">
          <h2 className="text-sm font-semibold text-white">Detail rows</h2>
          <div className="mt-3">
            <ResultsTable
              columns={table.columns}
              rows={table.rows}
              page={table.page}
              totalRows={table.total_rows}
              pageSize={table.page_size}
              onPageChange={(p) => load(p)}
            />
          </div>
        </div>
      )}
    </div>
  );
}
