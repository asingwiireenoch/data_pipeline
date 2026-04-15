import api from "./api.js";

export async function getSummary(jobId) {
  const { data } = await api.get("/api/results/summary", { params: { job_id: jobId } });
  return data;
}

export async function getTable(jobId, page = 1, pageSize = 25) {
  const { data } = await api.get("/api/results/table", {
    params: { job_id: jobId, page, page_size: pageSize },
  });
  return data;
}

export async function downloadExport(jobId) {
  const res = await api.get("/api/results/export", {
    params: { job_id: jobId },
    responseType: "blob",
  });
  const url = window.URL.createObjectURL(res.data);
  const a = document.createElement("a");
  a.href = url;
  a.download = `results_${jobId}.csv`;
  a.click();
  window.URL.revokeObjectURL(url);
}
