/** Listen-line library API (Wave4). */

import { getToken, getWorkspaceId } from "./client";

const API_BASE = import.meta.env.VITE_API_BASE ?? "http://127.0.0.1:8082";

export type TrackRow = {
  id: number;
  workspace_id: number;
  title: string;
  artist: string;
  duration_ms: number;
  source: string;
  format?: string;
  asset_id: number | null;
  checksum: string;
  ready: boolean;
  lyrics_project_id?: number | null;
  stream_path: string;
  created_at: string;
};

async function libRequest<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  const token = getToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (!(init.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  const res = await fetch(`${API_BASE}${path}`, { ...init, headers });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = (await res.json()) as {
        detail?: string | { code?: string; message?: string };
      };
      if (typeof body.detail === "string") detail = body.detail;
      else if (body.detail && typeof body.detail === "object") {
        detail = body.detail.message || body.detail.code || JSON.stringify(body.detail);
      }
    } catch {
      /* */
    }
    throw new Error(typeof detail === "string" ? detail : JSON.stringify(detail));
  }
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

export async function listTracks(opts?: {
  q?: string;
  source?: string;
  page?: number;
  limit?: number;
}) {
  const ws = getWorkspaceId();
  const qs = new URLSearchParams({
    workspace_id: String(ws),
    q: opts?.q || "",
    source: opts?.source || "",
    page: String(opts?.page || 1),
    limit: String(opts?.limit || 50),
  });
  return libRequest<{ items: TrackRow[]; total: number; page: number; limit: number }>(
    `/library/tracks?${qs}`,
  );
}

export async function addFromAsset(assetId: number, title?: string) {
  const ws = getWorkspaceId();
  return libRequest<TrackRow>(`/library/from-asset?workspace_id=${ws}`, {
    method: "POST",
    body: JSON.stringify({ asset_id: assetId, title: title || "" }),
  });
}

export async function importTrackFile(file: File, ackRights: boolean, title = "") {
  const ws = getWorkspaceId();
  const fd = new FormData();
  fd.append("file", file);
  fd.append("ack_rights", ackRights ? "true" : "false");
  fd.append("title", title);
  return libRequest<TrackRow>(`/library/import?workspace_id=${ws}`, {
    method: "POST",
    body: fd,
  });
}

export async function deleteTrack(trackId: number) {
  return libRequest<{ ok: boolean }>(`/library/tracks/${trackId}`, { method: "DELETE" });
}

export function trackStreamUrl(trackId: number): string {
  return `${API_BASE}/library/tracks/${trackId}/stream`;
}

export async function fetchTrackArrayBuffer(trackId: number): Promise<ArrayBuffer> {
  const token = getToken();
  const res = await fetch(trackStreamUrl(trackId), {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
  if (!res.ok) throw new Error("拉取曲目失败");
  return res.arrayBuffer();
}

export { API_BASE as LIBRARY_API_BASE };
