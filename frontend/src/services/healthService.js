import api from "./api.js";

export async function getSystemHealth() {
  const { data } = await api.get("/api/health/system");
  return data;
}

export async function getNodes() {
  const { data } = await api.get("/api/health/nodes");
  return data.nodes || [];
}

export async function getStorage() {
  const { data } = await api.get("/api/health/storage");
  return data;
}
