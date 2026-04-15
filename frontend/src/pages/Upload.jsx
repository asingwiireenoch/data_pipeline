import { useEffect, useState } from "react";
import AlertBanner from "../components/AlertBanner.jsx";
import FileUploader from "../components/FileUploader.jsx";
import * as uploadService from "../services/uploadService.js";
import { formatBytes, formatDate } from "../utils/formatters.js";

export default function Upload() {
  const [files, setFiles] = useState([]);
  const [progress, setProgress] = useState(0);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState({ type: "", text: "" });

  const refresh = async () => {
    const list = await uploadService.listFiles();
    setFiles(list);
  };

  useEffect(() => {
    refresh().catch(() => {});
  }, []);

  const onUpload = async (file) => {
    setBusy(true);
    setMsg({ type: "", text: "" });
    setProgress(0);
    try {
      await uploadService.uploadFile(file, setProgress);
      setMsg({ type: "success", text: `Uploaded ${file.name}` });
      await refresh();
    } catch (e) {
      setMsg({ type: "error", text: e.response?.data?.detail || e.message });
    } finally {
      setBusy(false);
      setProgress(0);
    }
  };

  const onDelete = async (key) => {
    if (!window.confirm(`Delete ${key}?`)) return;
    try {
      await uploadService.deleteFile(key);
      await refresh();
    } catch (e) {
      setMsg({ type: "error", text: e.response?.data?.detail || e.message });
    }
  };

  return (
    <div>
      <h1 className="text-2xl font-bold text-white">Upload dataset</h1>
      <p className="mt-1 text-sm text-slate-400">
        Files land in your configured S3 raw prefix (server-side credentials).
      </p>
      <AlertBanner
        type={msg.type === "success" ? "success" : "error"}
        message={msg.text}
        onClose={() => setMsg({ type: "", text: "" })}
      />
      <FileUploader onFileSelected={onUpload} disabled={busy} />
      {busy && (
        <div className="mt-4">
          <div className="h-2 w-full overflow-hidden rounded-full bg-slate-800">
            <div
              className="h-full bg-brand-500 transition-all"
              style={{ width: `${progress}%` }}
            />
          </div>
          <p className="mt-1 text-xs text-slate-500">{progress}%</p>
        </div>
      )}

      <h2 className="mt-10 text-sm font-semibold text-white">Objects in bucket</h2>
      <div className="mt-3 overflow-hidden rounded-xl border border-slate-800">
        <table className="min-w-full text-sm">
          <thead className="bg-slate-900/80 text-left text-xs text-slate-500">
            <tr>
              <th className="px-4 py-2">Key</th>
              <th className="px-4 py-2">Size</th>
              <th className="px-4 py-2">Modified</th>
              <th className="px-4 py-2" />
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800">
            {files.map((f) => (
              <tr key={f.key} className="text-slate-300">
                <td className="px-4 py-2 font-mono text-xs">{f.key}</td>
                <td className="px-4 py-2">{formatBytes(f.size)}</td>
                <td className="px-4 py-2 text-xs text-slate-500">{formatDate(f.last_modified)}</td>
                <td className="px-4 py-2 text-right">
                  <button
                    type="button"
                    className="text-red-400 hover:underline"
                    onClick={() => onDelete(f.key)}
                  >
                    Delete
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {!files.length && <p className="p-4 text-sm text-slate-500">No files yet.</p>}
      </div>
    </div>
  );
}
