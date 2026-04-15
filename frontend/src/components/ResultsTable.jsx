export default function ResultsTable({ columns, rows, page, totalRows, pageSize, onPageChange }) {
  const totalPages = Math.max(1, Math.ceil(totalRows / pageSize));
  return (
    <div className="overflow-hidden rounded-xl border border-slate-800">
      <div className="overflow-x-auto">
        <table className="min-w-full divide-y divide-slate-800 text-sm">
          <thead className="bg-slate-900/80">
            <tr>
              {columns.map((c) => (
                <th key={c} className="px-4 py-2 text-left font-medium text-slate-400">
                  {c}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800">
            {rows.map((r, i) => (
              <tr key={i} className="hover:bg-slate-900/40">
                {columns.map((c) => (
                  <td key={c} className="px-4 py-2 text-slate-200">
                    {r[c] == null ? "—" : String(r[c])}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="flex items-center justify-between border-t border-slate-800 bg-slate-950/50 px-4 py-2 text-xs text-slate-400">
        <span>
          Page {page} / {totalPages} — {totalRows} rows
        </span>
        <div className="flex gap-2">
          <button
            type="button"
            disabled={page <= 1}
            className="rounded bg-slate-800 px-2 py-1 disabled:opacity-40"
            onClick={() => onPageChange(page - 1)}
          >
            Prev
          </button>
          <button
            type="button"
            disabled={page >= totalPages}
            className="rounded bg-slate-800 px-2 py-1 disabled:opacity-40"
            onClick={() => onPageChange(page + 1)}
          >
            Next
          </button>
        </div>
      </div>
    </div>
  );
}
