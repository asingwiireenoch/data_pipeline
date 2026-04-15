import { useEffect, useState } from "react";
import AlertBanner from "../components/AlertBanner.jsx";
import LineChart from "../components/Charts/LineChart.jsx";
import NodeCard from "../components/NodeCard.jsx";
import * as healthService from "../services/healthService.js";

function Spinner() {
  return (
    <div className="flex items-center gap-2 text-slate-500 text-sm">
      <svg className="animate-spin h-4 w-4" viewBox="0 0 24 24" fill="none">
        <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
        <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z" />
      </svg>
      Loading health data…
    </div>
  );
}

export default function SystemHealth() {
  const [system, setSystem] = useState(null);
  const [nodes, setNodes] = useState([]);
  const [storage, setStorage] = useState(null);
  const [series, setSeries] = useState([]);    // real latency measurements
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let mounted = true;

    const load = async () => {
      const t0 = performance.now();
      try {
        const [sys, n, st] = await Promise.all([
          healthService.getSystemHealth(),
          healthService.getNodes(),
          healthService.getStorage(),
        ]);
        const latencyMs = +(performance.now() - t0).toFixed(1);

        if (!mounted) return;
        setSystem(sys);
        setNodes(n);
        setStorage(st);

        // Append a real measured latency point (capped at 60 samples)
        setSeries((prev) => {
          const next = [
            ...prev,
            { x: new Date().toLocaleTimeString(), y: latencyMs },
          ];
          return next.slice(-60);
        });
      } catch (e) {
        if (mounted) setError(e.response?.data?.detail || e.message);
      } finally {
        if (mounted) setLoading(false);
      }
    };

    load();
    const id = setInterval(load, 5000);
    return () => {
      mounted = false;
      clearInterval(id);
    };
  }, []);

  return (
    <div>
      <h1 className="text-2xl font-bold text-white">System health</h1>
      <p className="mt-1 text-sm text-slate-400">
        Dependency checks and representative compute topology (extend with EMR/K8s APIs).
      </p>
      <AlertBanner message={error} onClose={() => setError("")} />

      {loading ? (
        <div className="mt-10"><Spinner /></div>
      ) : (
        <>
          <div className="mt-6 grid gap-4 lg:grid-cols-3">
            {/* Nodes */}
            <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-4 lg:col-span-2">
              <h2 className="text-sm font-semibold text-white">Logical cluster nodes</h2>
              <div className="mt-4 grid gap-3 sm:grid-cols-2">
                {nodes.map((n) => (
                  <NodeCard key={n.node_id} node={n} />
                ))}
              </div>
            </div>

            {/* Storage snapshot */}
            <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-4">
              <h2 className="text-sm font-semibold text-white">Storage</h2>
              <pre className="mt-3 max-h-64 overflow-auto text-xs text-slate-400">
                {JSON.stringify(storage, null, 2)}
              </pre>
              <h3 className="mt-4 text-xs font-semibold uppercase text-slate-500">Overall</h3>
              <pre className="mt-2 max-h-48 overflow-auto text-xs text-slate-400">
                {JSON.stringify(system, null, 2)}
              </pre>
            </div>
          </div>

          {/* Real API latency chart */}
          <div className="mt-8 rounded-xl border border-slate-800 bg-slate-900/40 p-4">
            <div className="flex items-baseline gap-2">
              <h2 className="text-sm font-semibold text-white">API response latency</h2>
              <span className="text-xs text-slate-500">(measured client-side — 5 s polling)</span>
            </div>
            {series.length > 1 ? (
              <LineChart data={series} xKey="x" yKey="y" />
            ) : (
              <p className="mt-4 text-xs text-slate-500">Collecting data — first point in 5 s…</p>
            )}
          </div>
        </>
      )}
    </div>
  );
}
