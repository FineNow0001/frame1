import axios from "axios";

export const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
export const API = `${BACKEND_URL}/api`;

export const api = axios.create({ baseURL: API });

export const streamUrl = (mediaId) => `${API}/media/${mediaId}/stream`;
export const thumbUrl = (mediaId) => `${API}/media/${mediaId}/thumbnail`;
export const downloadUrl = (exportId) => `${API}/exports/${exportId}/download`;
export const srtUrl = (mediaId, preset) => `${API}/media/${mediaId}/captions.srt?preset=${preset}`;
export const vttUrl = (mediaId, preset) => `${API}/media/${mediaId}/captions.vtt?preset=${preset}`;

export const fmtTime = (t) => {
  if (t === null || t === undefined || isNaN(t)) return "00:00";
  const m = Math.floor(t / 60);
  const s = Math.floor(t % 60);
  return `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
};

export const fmtTimeMs = (t) => {
  if (t === null || t === undefined || isNaN(t)) return "00:00.0";
  const m = Math.floor(t / 60);
  const s = (t % 60).toFixed(1).padStart(4, "0");
  return `${String(m).padStart(2, "0")}:${s}`;
};
