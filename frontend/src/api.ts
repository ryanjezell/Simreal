import type { AppState, EngineConfig } from "./types";

const API_BASE = import.meta.env.VITE_API_BASE ?? "http://localhost:8000";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
    ...init
  });
  if (!response.ok) {
    throw new Error(`${response.status} ${response.statusText}`);
  }
  return response.json() as Promise<T>;
}

export function fetchState(): Promise<AppState> {
  return request<AppState>("/api/state");
}

export function startSession(config?: Partial<EngineConfig>): Promise<AppState> {
  return request<AppState>("/api/session/start", {
    method: "POST",
    body: config ? JSON.stringify(config) : undefined
  });
}

export function stopSession(): Promise<AppState> {
  return request<AppState>("/api/session/stop", { method: "POST" });
}

export function resetSession(config?: Partial<EngineConfig>): Promise<AppState> {
  return request<AppState>("/api/session/reset", {
    method: "POST",
    body: config ? JSON.stringify(config) : undefined
  });
}

export function patchConfig(config: Partial<EngineConfig>): Promise<AppState> {
  return request<AppState>("/api/config", { method: "PATCH", body: JSON.stringify(config) });
}

export function runBacktest(cycles = 240): Promise<AppState> {
  return request<AppState>("/api/backtest/run", { method: "POST", body: JSON.stringify({ cycles }) });
}
