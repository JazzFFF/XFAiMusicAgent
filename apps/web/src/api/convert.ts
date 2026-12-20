/** Wave10 convert + DRM helpers for library. */

import { getToken, getWorkspaceId } from "./client";
import type { TrackRow } from "./library";

const API_BASE = import.meta.env.VITE_API_BASE ?? "http://127.0.0.1:8082";

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  const token = getToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (!headers.has("Content-Type") && init.body) headers.set("Content-Type", "application/json");
  const res = await fetch(`${API_BASE}${path}`, { ...init, headers });
  if (!res.ok) {
    let detail = res.statusText;
    let code = "";
    try {
      const body = (await res.json()) as {
        detail?: string | { code?: string; message?: string };
      };
      if (typeof body.detail === "string") detail = body.detail;
      else if (body.detail && typeof body.detail === "object") {
        code = body.detail.code || "";
        detail = body.detail.message || body.detail.code || JSON.stringify(body.detail);
      }
    } catch {
      /* */
    }
    const err = new Error(typeof detail === "string" ? detail : JSON.stringify(detail)) as Error & {
      code?: string;
      status?: number;
    };
    err.code = code;
    err.status = res.status;
    throw err;
  }
  return (await res.json()) as T;
}

export type CodecsStatus = {
  ffmpeg: boolean;
  path: string;
  mp3_encode: boolean;
  mp3_decode: boolean;
  flac_encode?: boolean;
  flac_decode?: boolean;
  bitrates_mp3?: string[];
};

export async function getCodecs(): Promise<CodecsStatus> {
  return request("/system/codecs");
}

export async function convertTrack(sourceId: number, targetFormat: "mp3" | "wav" | "flac") {
  const ws = getWorkspaceId();
  return request<{
    track_id: number;
    format: string;
    bytes: number;
    track: TrackRow;
  }>(`/workspaces/${ws}/convert`, {
    method: "POST",
    body: JSON.stringify({
      source_type: "track",
      source_id: sourceId,
      target_format: targetFormat,
    }),
  });
}

export type DrmStatus = {
  track_id: number;
  supported: boolean;
  state: string;
  code: string;
  expires_at: string;
};

export async function getDrmStatus(trackId: number): Promise<DrmStatus> {
  return request(`/library/tracks/${trackId}/drm`);
}

export async function downloadDrm(trackId: number) {
  return request<{ ok: boolean; track_id: number; state: string; expires_at: string }>(
    `/library/tracks/${trackId}/drm/download`,
    { method: "POST" },
  );
}
