export const API_BASE =
  import.meta.env.VITE_API_URL?.replace(/\/$/, "") || "";

export const JOB_STAGES = [
  "ingestion",
  "map_transform",
  "shuffle_reduce",
  "aggregation",
  "write_bigquery",
  "completed",
];
