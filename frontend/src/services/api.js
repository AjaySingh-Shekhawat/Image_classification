import axios from "axios";

const API = axios.create({
  baseURL: process.env.REACT_APP_API_URL || "http://localhost:8000",
  withCredentials: false
});

API.interceptors.request.use(config => {
  const token = localStorage.getItem("access_token");
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

// LOGIN - accepts object { username, password }
export const login = async ({ username, password }) => {
  const res = await fetch("http://127.0.0.1:8000/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password })  // keys must match backend schema
  });

  if (!res.ok) throw new Error("Login failed");
  return await res.json();
};

// REGISTER - accepts object { username, password }
export const register = async ({ username, password }) => {
  const res = await fetch("http://127.0.0.1:8000/auth/register", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password })  // keys must match backend schema
  });

  if (!res.ok) throw new Error("Registration failed");
  return await res.json();
};

export default API;

// convenience functions for ML endpoints
export const analyzeDataset = (formData) => API.post("/train/analyze", formData);
export const trainModel = (formData) => API.post("/train/upload-and-train", formData);
export const getModels = (user_uuid) => API.get(`/dashboard/models/${user_uuid}`);
// export const testModel = (formData) => API.post("/predict/", formData);
export const testModel = (formData) =>
  API.post("/predict/", formData, {
    headers: {
      "Content-Type": "multipart/form-data",
    },
  });
