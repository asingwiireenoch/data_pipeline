import api from "./api.js";
import { API_BASE } from "../utils/constants.js";

export async function runPipeline(payload) {
  const { data } = await api.post("/api/pipeline/run", payload);
  return data;
}

export async function getPipelineStatus(jobId) {
  const { data } = await api.get("/api/pipeline/status", { params: { job_id: jobId } });
  return data;
}

export async function getPipelineHistory() {
  const { data } = await api.get("/api/pipeline/history");
  return data;
}

export async function stopPipeline(jobId) {
  const { data } = await api.post("/api/pipeline/stop", { job_id: jobId });
  return data;
}

/**
 * Subscribe to live job-status events via Server-Sent Events.
 * Returns a cleanup function — call it to close the connection.
 *
 * @param {string} jobId
 * @param {(status: object) => void} onMessage
 * @param {(err: Event) => void}     onError
 */
export function subscribeToJob(jobId, onMessage, onError) {
  const token = localStorage.getItem("token") || "";
  const base = (API_BASE || "").replace(/\/$/, "");
  const url = `${base}/api/pipeline/stream?job_id=${encodeURIComponent(jobId)}&token=${encodeURIComponent(token)}`;
  const es = new EventSource(url);
  let notifiedDisconnect = false;
  let lastStatus = "";
  const TERMINAL = new Set(["completed", "failed", "stopped"]);

  es.onopen = () => {
    notifiedDisconnect = false;
  };

  es.onmessage = (e) => {
    try {
      const parsed = JSON.parse(e.data);
      lastStatus = parsed?.status || "";
      onMessage(parsed);
    } catch {
      /* ignore parse errors */
    }
  };
  es.onerror = (e) => {
    // Server closes the SSE stream after terminal job states; do not treat as an error.
    if (TERMINAL.has(lastStatus)) {
      es.close();
      return;
    }
    // Let EventSource auto-reconnect; surface disconnect only once per interruption.
    if (!notifiedDisconnect && onError) {
      notifiedDisconnect = true;
      onError(e);
    }
  };
  return () => es.close();
}

