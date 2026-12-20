/** Lyrics workshop + search API (Wave5). */

import { getToken, getWorkspaceId } from "./client";

const API_BASE = import.meta.env.VITE_API_BASE ?? "http://127.0.0.1:8082";

export type LyricSection = {
  section: string;
  text: string;
  start_ms?: number | null;
  end_ms?: number | null;
};

export type SearchHit = {
  project_id: number;
  project_name: string;
  section: string;
  section_index: number;
  snippet: string;
  track_id: number | null;
};

async function lyRequest<T>(path: string, init: RequestInit = {}): Promise<T> {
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

export async function getLyrics(projectId: number) {
  return lyRequest<{ sections: LyricSection[] }>(`/projects/${projectId}/lyrics`);
}

export async function putLyrics(projectId: number, sections: LyricSection[]) {
  return lyRequest<{ ok: boolean }>(`/projects/${projectId}/lyrics`, {
    method: "PUT",
    body: JSON.stringify({ sections }),
  });
}

export async function searchLyrics(opts: {
  q: string;
  scope?: "workspace" | "project";
  project_id?: number;
  page?: number;
  limit?: number;
}) {
  const ws = getWorkspaceId();
  if (!ws) throw new Error("PROJECT_REQUIRED");
  const qs = new URLSearchParams({
    workspace_id: String(ws),
    q: opts.q,
    scope: opts.scope || "workspace",
    page: String(opts.page || 1),
    limit: String(opts.limit || 20),
  });
  if (opts.project_id) qs.set("project_id", String(opts.project_id));
  return lyRequest<{
    items: SearchHit[];
    total: number;
    page: number;
    limit: number;
  }>(`/lyrics/search?${qs}`);
}
