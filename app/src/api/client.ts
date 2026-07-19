import axios from "axios";
import type { ApiSuccessEnvelope } from "@/types/api";

const baseURL = import.meta.env.VITE_API_BASE_URL ?? "http://127.0.0.1:8000";

export const apiClient = axios.create({
  baseURL,
  headers: {
    Accept: "application/json",
    "Content-Type": "application/json",
  },
  timeout: 30000,
});

export function unwrap<T>(payload: ApiSuccessEnvelope<T>): T {
  return payload.data;
}

export const shouldUseMocks = (): boolean =>
  String(import.meta.env.VITE_USE_MOCKS ?? "true").toLowerCase() === "true";
