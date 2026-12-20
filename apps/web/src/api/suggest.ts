/** Theory line API — form + midi (Wave6). */

import { getToken } from "./client";

const API_BASE = import.meta.env.VITE_API_BASE ?? "http://127.0.0.1:8082";

export type FormSection = {
  label: string;
  bars?: number;
  start_ms?: number | null;
  end_ms?: number | null;
  note?: string;
};

export type ChordRow = {
  symbol: string;
  start_bar?: number;
  duration_bars?: number;
};

export type NoteRow = {
  pitch: string | number;
  start_tick?: number;
  start_ms?: number;
  duration?: number;
  velocity?: number;
};

async function sgRequest<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  const token = getToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (!headers.has("Content-Type")) headers.set("Content-Type", "application/json");
  const res = await fetch(`${API_BASE}${path}`, { ...init, headers });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = (await res.json()) as {
        detail?: string | { code?: string; message?: string };
      };
      if (typeof body.detail === "string") detail = body.detail;
      else if (body.detail && typeof body.detail === "object") {
        detail = body.detail.code || body.detail.message || JSON.stringify(body.detail);
      }
    } catch {
      /* */
    }
    throw new Error(typeof detail === "string" ? detail : JSON.stringify(detail));
  }
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

export async function getForm(projectId: number) {
  return sgRequest<{ sections: FormSection[] }>(`/projects/${projectId}/form`);
}

export async function putForm(projectId: number, sections: FormSection[]) {
  return sgRequest<{ ok: boolean }>(`/projects/${projectId}/form`, {
    method: "PUT",
    body: JSON.stringify({ sections }),
  });
}

export async function getMidi(projectId: number, kind: "harmony" | "melody") {
  return sgRequest<{ kind: string; format: string; content: Record<string, unknown> }>(
    `/projects/${projectId}/midi/${kind}`,
  );
}

export async function putMidi(
  projectId: number,
  kind: "harmony" | "melody",
  content: Record<string, unknown>,
) {
  return sgRequest<{ ok: boolean; kind: string }>(`/projects/${projectId}/midi/${kind}`, {
    method: "PUT",
    body: JSON.stringify({ content }),
  });
}

export function midiExportUrl(projectId: number, kind: "harmony" | "melody") {
  return `${API_BASE}/projects/${projectId}/midi/${kind}/export.mid`;
}
