import { getWorkspaceId } from "./client";

const API_BASE = import.meta.env.VITE_API_BASE ?? "http://127.0.0.1:8082";
const TOKEN_KEY = "xfmusic_token";

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  headers.set("Content-Type", "application/json");
  const token = localStorage.getItem(TOKEN_KEY);
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const res = await fetch(`${API_BASE}${path}`, { ...init, headers });
  if (!res.ok) {
    let detail: unknown = res.statusText;
    try {
      const body = (await res.json()) as { detail?: unknown };
      detail = body.detail ?? detail;
    } catch {
      /* ignore */
    }
    const err = new Error(
      typeof detail === "string"
        ? detail
        : detail && typeof detail === "object" && "message" in (detail as object)
          ? String((detail as { message?: string }).message || (detail as { code?: string }).code)
          : JSON.stringify(detail),
    ) as Error & { detail?: unknown; status?: number };
    err.detail = detail;
    err.status = res.status;
    throw err;
  }
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

void getWorkspaceId;

export type PipelineStatus = {
  pipeline_id: number;
  status: string;
  progress: number;
  steps: { name: string; status: string; detail?: string }[];
  master_asset_id?: number | null;
  vocal_asset_id?: number | null;
  track_id?: number | null;
  output_duration_ms?: number;
  error_code?: string | null;
  error_message?: string | null;
  goal_duration_sec?: number;
  input_echo?: {
    want_vocals?: boolean;
    constraint_snapshot_id?: string | null;
    goal_duration_sec?: number;
    has_constraints?: boolean;
    duration_mode?: string;
    duration_enforce?: boolean;
  };
};

export async function startPipeline(
  workspaceId: number,
  body: {
    project_id: number;
    brief: string;
    goal_duration_sec?: number | null;
    duration_mode?: "auto" | "explicit";
    want_lyrics?: boolean;
    skip_lyrics_if_unavailable?: boolean;
    want_vocals?: boolean;
    constraints?: Record<string, unknown>;
    key?: string;
    bpm?: number;
    groove?: string;
  },
) {
  return request<{ pipeline_id: number; status: string }>(
    `/workspaces/${workspaceId}/create/pipelines`,
    { method: "POST", body: JSON.stringify(body) },
  );
}

export async function getPipeline(id: number) {
  return request<PipelineStatus>(`/create/pipelines/${id}`);
}

export async function cancelPipeline(id: number) {
  return request<{ ok: boolean; status: string }>(`/create/pipelines/${id}/cancel`, {
    method: "POST",
  });
}

export async function suggestTitle(workspaceId: number, brief: string) {
  return request<{
    title: string;
    theme_line: string;
    candidates: { title: string; theme_line: string }[];
  }>(`/workspaces/${workspaceId}/create/title/suggest`, {
    method: "POST",
    body: JSON.stringify({ brief }),
  });
}

export async function adoptTitle(
  workspaceId: number,
  body: { project_id: number; title: string; theme_line?: string },
) {
  return request<{ id: number; name: string }>(`/workspaces/${workspaceId}/create/title/adopt`, {
    method: "POST",
    body: JSON.stringify(body),
  });
}

export async function patchCreative(
  projectId: number,
  body: { key?: string; bpm?: number; groove_id?: string },
) {
  return request<{ id: number; key: string; bpm: number; groove?: unknown }>(
    `/projects/${projectId}/creative`,
    { method: "PATCH", body: JSON.stringify(body) },
  );
}

export async function listGrooves() {
  return request<{ id: string; label: string; bpm_hint: number }[]>(`/create/grooves`);
}

export function groovePadUrl(grooveId: string) {
  return `${API_BASE}/create/grooves/${encodeURIComponent(grooveId)}/pad`;
}

export async function driveSnapshot(
  workspaceId: number,
  body: {
    project_id: number;
    include_form?: boolean;
    include_harmony?: boolean;
    include_melody?: boolean;
    key?: string;
    bpm?: number;
    groove?: string;
  },
) {
  return request<Record<string, unknown>>(`/workspaces/${workspaceId}/create/drive/snapshot`, {
    method: "POST",
    body: JSON.stringify(body),
  });
}

export async function putAlign(projectId: number, mappings: Record<string, unknown>[]) {
  return request<{ align_id: number; mappings: unknown[] }>(`/projects/${projectId}/create/align`, {
    method: "POST",
    body: JSON.stringify({ mappings }),
  });
}

export async function getAlign(projectId: number) {
  return request<{
    align_id: number | null;
    mappings: { lyric_section_id: string; form_section_id: string; start_ms?: number }[];
  }>(`/projects/${projectId}/create/align`);
}

export async function runArrange(
  workspaceId: number,
  body: {
    project_id: number;
    layers: string[];
    brief: string;
    constraints?: Record<string, unknown>;
  },
) {
  return request<{
    layers: { role: string; asset_id: number | null; status: string; error_code?: string | null }[];
  }>(`/workspaces/${workspaceId}/create/arrange`, {
    method: "POST",
    body: JSON.stringify(body),
  });
}

export async function vocalProbe(workspaceId: number) {
  return request<{ available: boolean; provider?: string | null; code?: string | null }>(
    `/workspaces/${workspaceId}/create/vocal/probe`,
  );
}

export async function startVocal(workspaceId: number, body: { project_id: number; brief?: string }) {
  return request<Record<string, unknown>>(`/workspaces/${workspaceId}/create/vocal`, {
    method: "POST",
    body: JSON.stringify(body),
  });
}
