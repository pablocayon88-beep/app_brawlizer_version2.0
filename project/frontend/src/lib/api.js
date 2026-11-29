import axios from "axios";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
export const API = `${BACKEND_URL}/api`;

const http = axios.create({ baseURL: API, timeout: 15000 });

export const api = {
  brawlers: () => http.get("/brawlers").then((r) => r.data),
  maps: () => http.get("/maps").then((r) => r.data),
  recommend: (payload) => http.post("/draft/recommend", payload).then((r) => r.data),
  evaluate: (payload) => http.post("/draft/evaluate", payload).then((r) => r.data),
  player: (tag) => http.get(`/player/${encodeURIComponent(tag)}`).then((r) => r.data),
  battlelog: (tag) => http.get(`/player/${encodeURIComponent(tag)}/battlelog`).then((r) => r.data),
  saveDraft: (record) => http.post("/drafts/save", record).then((r) => r.data),
  listDrafts: (tag) => http.get(`/drafts${tag ? `?tag=${encodeURIComponent(tag)}` : ""}`).then((r) => r.data),
  deleteDraft: (id) => http.delete(`/drafts/${id}`).then((r) => r.data),
};
