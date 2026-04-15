import { useCallback, useState } from "react";

export default function FileUploader({ onFileSelected, disabled }) {
  const [drag, setDrag] = useState(false);

  const onDrop = useCallback(
    (e) => {
      e.preventDefault();
      setDrag(false);
      const f = e.dataTransfer.files?.[0];
      if (f) onFileSelected(f);
    },
    [onFileSelected]
  );

  return (
    <div
      onDragOver={(e) => {
        e.preventDefault();
        setDrag(true);
      }}
      onDragLeave={() => setDrag(false)}
      onDrop={onDrop}
      className={`rounded-xl border-2 border-dashed px-6 py-10 text-center transition ${
        drag ? "border-brand-500 bg-brand-500/10" : "border-slate-700 bg-slate-900/50"
      }`}
    >
      <p className="text-sm text-slate-300">Drag and drop CSV, JSON, or Parquet here</p>
      <p className="mt-2 text-xs text-slate-500">or choose a file from your device</p>
      <div className="mt-4">
        <label htmlFor="upload-file-input" className="mb-2 block text-xs text-slate-400">
          Browse files
        </label>
        <input
          id="upload-file-input"
          type="file"
          className="mx-auto block w-full max-w-md rounded-md border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-slate-200 file:mr-3 file:rounded-md file:border-0 file:bg-brand-600 file:px-3 file:py-1.5 file:text-sm file:font-medium file:text-white hover:file:bg-brand-500 disabled:cursor-not-allowed disabled:opacity-60"
          accept=".csv,.json,.parquet,.gz"
          disabled={disabled}
          onChange={(e) => {
            const f = e.target.files?.[0];
            if (f) onFileSelected(f);
          }}
        />
      </div>
    </div>
  );
}
