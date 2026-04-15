import api from "./api.js";

export async function register(email, password) {
  const { data } = await api.post("/api/auth/register", { email, password });
  return data;
}

export async function login(email, password) {
  const { data } = await api.post("/api/auth/login", { email, password });
  return data;
}

export async function fetchMe() {
  const { data } = await api.get("/api/auth/me");
  return data;
}

export async function logout() {
  await api.post("/api/auth/logout");
}
