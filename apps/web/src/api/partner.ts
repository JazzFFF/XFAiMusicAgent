/** Wave8 partner open-platform API. */

import { getToken, getWorkspaceId } from "./client";

const API_BASE = import.meta.env.VITE_API_BASE ?? "http://127.0.0.1:8082";

export type PartnerCapabilities = {
  provider_id: string;
  healthy: boolean;
  mode?: string;
  lib_search: "enabled" | "disabled" | string;
  lyric_search: "enabled" | "disabled" | string;
  offline_drm?: "supported" | "unsupported" | string;
  last_error_code?: string;
};

export type PartnerSearchHit = {
  partner_track_id: string;
  title: string;
  artist?: string;
  duration_ms?: number;
  provider_id: string;
  preview_available: boolean;
};

export type PartnerLyricHit = {
  partner_lyric_id: string;
  title: string;
  artist?: string;
  snippet: string;
  provider_id: string;
  full_text_available?: boolean;
  sections?: { section: string; text: string }[];
};

async function partnerRequest<T>(path: string, init: RequestInit = {}): Promise<T> {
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
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

export async function getPartnerCapabilities(): Promise<PartnerCapabilities> {
  const ws = getWorkspaceId();
  return partnerRequest(`/workspaces/${ws}/partner/capabilities`);
}

export async function getPartnerConfig() {
  const ws = getWorkspaceId();
  return partnerRequest<{
    provider_id: string;
    endpoint: string;
    api_key: string;
    lib_search: boolean;
    lyric_search: boolean;
    healthy: boolean;
    last_error_code: string;
  }>(`/workspaces/${ws}/partner/config`);
}

export async function putPartnerConfig(body: {
  provider_id?: string;
  endpoint?: string;
  api_key?: string;
  lib_search?: boolean;
  lyric_search?: boolean;
}) {
  const ws = getWorkspaceId();
  return partnerRequest(`/workspaces/${ws}/partner/config`, {
    method: "PUT",
    body: JSON.stringify(body),
  });
}

export async function probePartner() {
  const ws = getWorkspaceId();
  return partnerRequest<{ ok: boolean; latency_ms?: number; source?: string }>(
    `/workspaces/${ws}/partner/probe`,
    { method: "POST" },
  );
}

export async function partnerLibSearch(q: string, page = 1) {
  const ws = getWorkspaceId();
  const qs = new URLSearchParams({
    workspace_id: String(ws),
    q,
    page: String(page),
    limit: "20",
  });
  return partnerRequest<{ items: PartnerSearchHit[]; total: number }>(
    `/library/partner/search?${qs}`,
  );
}

export async function partnerPreview(partnerTrackId: string) {
  const ws = getWorkspaceId();
  return partnerRequest<{ url: string; expires_at: string }>(
    `/library/partner/preview?workspace_id=${ws}`,
    {
      method: "POST",
      body: JSON.stringify({ partner_track_id: partnerTrackId }),
    },
  );
}

export async function fromPartner(body: {
  partner_track_id: string;
  title?: string;
  artist?: string;
  duration_ms?: number;
}) {
  const ws = getWorkspaceId();
  return partnerRequest(`/library/from-partner?workspace_id=${ws}`, {
    method: "POST",
    body: JSON.stringify(body),
  });
}

export async function partnerLyricSearch(q: string) {
  const ws = getWorkspaceId();
  const qs = new URLSearchParams({ workspace_id: String(ws), q, page: "1", limit: "20" });
  return partnerRequest<{ items: PartnerLyricHit[]; total: number }>(
    `/lyrics/partner/search?${qs}`,
  );
}

export async function partnerLyricImportDraft(body: {
  project_id: number;
  partner_lyric_id?: string;
  title?: string;
  sections?: { section: string; text: string }[];
  snippet?: string;
}) {
  const ws = getWorkspaceId();
  return partnerRequest<{
    ok: boolean;
    draft: boolean;
    sections: { section: string; text: string }[];
    message: string;
  }>(`/lyrics/partner/import-draft?workspace_id=${ws}`, {
    method: "POST",
    body: JSON.stringify(body),
  });
}

export { API_BASE as PARTNER_API_BASE };
