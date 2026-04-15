import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import AlertBanner from "../components/AlertBanner.jsx";
import * as healthService from "../services/healthService.js";
import * as pipelineService from "../services/pipelineService.js";
import * as uploadService from "../services/uploadService.js";
import { formatBytes } from "../utils/formatters.js";

export default function Dashboard() {
  const [files, setFiles] = useState([]);
  const [history, setHistory] = useState([]);
  const [health, setHealth] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    (async () => {
      try {
        const [f, h, sys] = await Promise.all([
          uploadService.listFiles(),
          pipelineService.getPipelineHistory(),
          healthService.getSystemHealth(),
        ]);
        setFiles(f);
        setHistory(h);
        setHealth(sys);
      } catch (e) {
        setError(e.response?.data?.detail || e.message);
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  const completed = history.filter((j) => j.status === "completed").length;
  const totalBytes = files.reduce((a, f) => a + (f.size || 0), 0);

  return (
    <div>
      <h1 className="text-2xl font-bold text-white">Dashboard</h1>
      <p className="mt-1 text-sm text-slate-400">Overview of storage, jobs, and platform health.</p>
      <AlertBanner message={error} onClose={() => setError("")} />

      {loading ? (
        <div className="mt-10 flex items-center gap-2 text-slate-500 text-sm">
          <svg className="animate-spin h-5 w-5" viewBox="0 0 24 24" fill="none">
            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
            <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z" />
          </svg>
          Loading dashboard…
        </div>
      ) : (<>

      <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-4">
          <p className="text-xs uppercase text-slate-500">Files in S3</p>
          <p className="mt-1 text-2xl font-semibold text-white">{files.length}</p>
          <p className="text-xs text-slate-500">{formatBytes(totalBytes)} total</p>
        </div>
        <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-4">
          <p className="text-xs uppercase text-slate-500">Pipeline runs</p>
          <p className="mt-1 text-2xl font-semibold text-white">{history.length}</p>
          <p className="text-xs text-slate-500">{completed} completed</p>
        </div>
        <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-4">
          <p className="text-xs uppercase text-slate-500">System</p>
          <p className="mt-1 text-lg font-semibold capitalize text-brand-400">
            {health?.status || "—"}
          </p>
          <p className="text-xs text-slate-500">S3 / BigQuery checks</p>
        </div>
        <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-4">
          <p className="text-xs uppercase text-slate-500">Quick actions</p>
          <div className="mt-2 flex flex-col gap-2 text-sm">
            <Link className="text-brand-400 hover:underline" to="/upload">
              Upload data
            </Link>
            <Link className="text-brand-400 hover:underline" to="/pipeline">
              Run pipeline
            </Link>
            <Link className="text-brand-400 hover:underline" to="/results">
              View results
            </Link>
          </div>
        </div>
      </div>

      <div className="mt-8 grid gap-6 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-800 bg-slate-900/40 p-4">
          <h2 className="text-sm font-semibold text-white">Recent jobs</h2>
          <ul className="mt-3 max-h-64 space-y-2 overflow-auto text-sm">
            {history.slice(0, 8).map((j) => (
              <li key={j.job_id} className="flex justify-between gap-2 text-slate-300">
                <span className="truncate font-mono text-xs">{j.job_id}</span>
                <span className="shrink-0 capitalize text-slate-500">{j.status}</span>
              </li>
            ))}
            {!history.length && <li className="text-slate-500">No jobs yet.</li>}
          </ul>
        </div>
        <div className="rounded-xl border border-slate-800 bg-slate-900/40 p-4">
          <h2 className="text-sm font-semibold text-white">Health snapshot</h2>
          <pre className="mt-3 max-h-64 overflow-auto rounded-lg bg-slate-950 p-3 text-xs text-slate-400">
            {JSON.stringify(health, null, 2)}
          </pre>
        </div>
      </div>
      </>)}
    </div>
  );
}
