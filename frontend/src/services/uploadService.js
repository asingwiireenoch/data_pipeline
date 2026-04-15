import api from "./api.js";

export async function uploadFile(file, onProgress) {
  const form = new FormData();
  form.append("file", file);
  const { data } = await api.post("/api/upload/file", form, {
    headers: { "Content-Type": "multipart/form-data" },
    onUploadProgress: (e) => {
      if (onProgress && e.total) {
        onProgress(Math.round((e.loaded / e.total) * 100));
      }
    },
  });
  return data;
}

export async function listFiles() {
  const { data } = await api.get("/api/upload/files");
  return data.files || [];
}

export async function deleteFile(name) {
  await api.delete(`/api/upload/file/${encodeURIComponent(name)}`);
}
