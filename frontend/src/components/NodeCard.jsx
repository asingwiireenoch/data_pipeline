export default function NodeCard({ node }) {
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-4">
      <div className="flex items-center justify-between">
        <h3 className="font-mono text-sm text-white">{node.node_id}</h3>
        <span className="rounded-full bg-emerald-500/20 px-2 py-0.5 text-xs text-emerald-300">
          {node.status}
        </span>
      </div>
      <p className="mt-1 text-xs text-slate-500">
        {node.role} · {node.ip}
      </p>
      <div className="mt-3 space-y-2 text-xs">
        <div>
          <div className="flex justify-between text-slate-400">
            <span>CPU</span>
            <span>{node.cpu_percent}%</span>
          </div>
          <div className="mt-1 h-1.5 overflow-hidden rounded-full bg-slate-800">
            <div className="h-full bg-brand-500" style={{ width: `${node.cpu_percent}%` }} />
          </div>
        </div>
        <div>
          <div className="flex justify-between text-slate-400">
            <span>Memory</span>
            <span>{node.memory_percent}%</span>
          </div>
          <div className="mt-1 h-1.5 overflow-hidden rounded-full bg-slate-800">
            <div className="h-full bg-emerald-500" style={{ width: `${node.memory_percent}%` }} />
          </div>
        </div>
        <p className="text-slate-400">Tasks running: {node.tasks_running}</p>
      </div>
    </div>
  );
}
