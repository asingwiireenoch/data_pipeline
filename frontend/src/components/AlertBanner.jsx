export default function AlertBanner({ type = "error", message, onClose }) {
  if (!message) return null;
  const bg =
    type === "error"
      ? "bg-red-950/80 border-red-800 text-red-100"
      : type === "success"
        ? "bg-emerald-950/80 border-emerald-800 text-emerald-100"
        : "bg-amber-950/80 border-amber-800 text-amber-100";
  return (
    <div className={`mb-4 rounded-lg border px-4 py-3 text-sm ${bg} flex justify-between gap-3`}>
      <span>{message}</span>
      {onClose && (
        <button type="button" className="opacity-70 hover:opacity-100" onClick={onClose}>
          ✕
        </button>
      )}
    </div>
  );
}
