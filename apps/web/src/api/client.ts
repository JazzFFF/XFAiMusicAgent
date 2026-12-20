const API_BASE = import.meta.env.VITE_API_BASE ?? "http://127.0.0.1:8082";

const TOKEN_KEY = "xfmusic_token";
const WS_KEY = "xfmusic_ws";

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string | null) {
  if (token) localStorage.setItem(TOKEN_KEY, token);
  else localStorage.removeItem(TOKEN_KEY);
}

export function getWorkspaceId(): number {
  const v = localStorage.getItem(WS_KEY);
  return v ? Number(v) : 1;
}

export function setWorkspaceId(id: number) {
  localStorage.setItem(WS_KEY, String(id));
}

const WS_ROLE_KEY = "xfmusic_ws_role";

export function getWorkspaceRole(): string {
  return localStorage.getItem(WS_ROLE_KEY) || "owner";
}

export function setWorkspaceRole(role: string) {
  localStorage.setItem(WS_ROLE_KEY, role);
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  headers.set("Content-Type", "application/json");
  const token = getToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const res = await fetch(`${API_BASE}${path}`, { ...init, headers });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = (await res.json()) as { detail?: string | { code?: string; message?: string } };
      if (typeof body.detail === "string") detail = body.detail;
      else if (body.detail && typeof body.detail === "object") {
        detail = body.detail.message || body.detail.code || JSON.stringify(body.detail);
      }
    } catch {
      /* ignore */
    }
    throw new Error(typeof detail === "string" ? detail : JSON.stringify(detail));
  }
  if (res.status === 204) return undefined as T;
  const ct = res.headers.get("content-type") || "";
  if (ct.includes("application/zip")) {
    return (await res.blob()) as T;
  }
  return (await res.json()) as T;
}

export async function getHealth() {
  return request<{ status: string; service: string }>("/health");
}

export async function login(email: string, password: string) {
  return request<{
    access_token: string;
    user: { id: number; email: string; display_name: string };
    workspaces: { id: number; name: string; role: string }[];
  }>("/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
}

export async function listProjects(workspaceId: number, q = "") {
  const qs = q ? `?q=${encodeURIComponent(q)}` : "";
  return request<
    {
      index: number;
      id: number;
      name: string;
      bpm: number;
      key: string;
      style: string;
      variant_count: number;
      updated_at: string;
      revision: number;
    }[]
  >(`/workspaces/${workspaceId}/projects${qs}`);
}

export async function createProject(
  workspaceId: number,
  body: { name: string; bpm?: number; key?: string; style?: string },
) {
  return request<{ id: number; name: string }>(
    `/workspaces/${workspaceId}/projects`,
    { method: "POST", body: JSON.stringify(body) },
  );
}

export async function listMembers(workspaceId: number) {
  return request<
    {
      index: number;
      user_id: number;
      email: string;
      display_name: string;
      role: string;
    }[]
  >(`/workspaces/${workspaceId}/members`);
}

export async function getProject(id: number) {
  return request<{
    id: number;
    workspace_id: number;
    name: string;
    bpm: number;
    key: string;
    style: string;
    current_variant_id: number | null;
    revision: number;
  }>(`/projects/${id}`);
}

export async function acquireLock(projectId: number) {
  return request<{ holder: string; expires_at: string; readonly: boolean }>(
    `/projects/${projectId}/lock`,
    { method: "POST" },
  );
}

export async function getLock(projectId: number) {
  return request<{
    locked: boolean;
    readonly: boolean;
    holder?: string;
  }>(`/projects/${projectId}/lock`);
}

export async function listCapabilities() {
  return request<{ id: string; label: string; group: string }[]>(
    "/ai/capabilities",
  );
}

export async function listRuntimes(workspaceId: number) {
  return request<
    {
      runtime: string;
      healthy: boolean;
      last_latency_ms: number;
      config: Record<string, unknown>;
      gate?: string;
      disabled_code?: string | null;
    }[]
  >(`/workspaces/${workspaceId}/ai/runtimes`);
}

export async function healthRuntime(workspaceId: number, runtime: string) {
  return request<{ ok: boolean; latency_ms: number }>(
    `/workspaces/${workspaceId}/ai/runtimes/${runtime}/health`,
    { method: "POST" },
  );
}

export async function putRuntime(
  workspaceId: number,
  runtime: string,
  config: Record<string, unknown>,
) {
  return request<{ ok: boolean }>(
    `/workspaces/${workspaceId}/ai/runtimes/${runtime}`,
    { method: "PUT", body: JSON.stringify({ config }) },
  );
}

export type AudioAssetDto = {
  id: number;
  project_id: number;
  variant_id: number | null;
  role: string;
  format: string;
  duration_ms: number;
  checksum: string;
  ready: boolean;
  revision: number;
  peaks: number[];
  stream_path: string;
};

export async function listProjectAssets(
  projectId: number,
  variantId?: number | null,
) {
  const q =
    variantId === undefined || variantId === null
      ? ""
      : `?variant_id=${variantId}`;
  return request<AudioAssetDto[]>(`/projects/${projectId}/assets${q}`);
}

export async function fetchAssetArrayBuffer(projectId: number, assetId: number) {
  const headers = new Headers();
  const token = getToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const res = await fetch(
    `${API_BASE}/projects/${projectId}/assets/${assetId}/stream`,
    { headers },
  );
  if (!res.ok) {
    throw new Error(`资产流失败 ${res.status}`);
  }
  return res.arrayBuffer();
}

export async function createJob(body: {
  capability_id: string;
  project_id?: number;
  workspace_id?: number;
  runtime?: string;
  model_id?: string;
  input?: Record<string, unknown>;
}) {
  return request<{ job_id: number; status: string }>("/ai/jobs", {
    method: "POST",
    body: JSON.stringify(body),
  });
}

export async function getJob(jobId: number) {
  return request<{
    id: number;
    status: string;
    progress: number;
    result: Record<string, unknown>;
    snapshot: Record<string, unknown>;
    error_code: string;
    runtime: string;
    capability_id: string;
  }>(`/ai/jobs/${jobId}`);
}

export async function cancelJob(jobId: number) {
  return request<{ ok: boolean }>(`/ai/jobs/${jobId}/cancel`, {
    method: "POST",
  });
}

export async function getLyrics(projectId: number) {
  return request<{ sections: { section: string; text: string }[] }>(
    `/projects/${projectId}/lyrics`,
  );
}

export async function putLyrics(
  projectId: number,
  sections: { section: string; text: string }[],
) {
  return request<{ ok: boolean }>(`/projects/${projectId}/lyrics`, {
    method: "PUT",
    body: JSON.stringify({ sections }),
  });
}

export async function listLexicons(workspaceId: number, kind = "", q = "") {
  const params = new URLSearchParams();
  if (kind) params.set("kind", kind);
  if (q) params.set("q", q);
  const qs = params.toString() ? `?${params}` : "";
  return request<{ id: number; kind: string; term: string; body: string }[]>(
    `/workspaces/${workspaceId}/lexicons${qs}`,
  );
}

export async function listVariants(projectId: number) {
  return request<
    {
      index: number;
      id: number;
      name: string;
      starred: boolean;
      is_current: boolean;
    }[]
  >(`/projects/${projectId}/variants`);
}

export async function createVariant(projectId: number, name: string) {
  return request<{ id: number }>(`/projects/${projectId}/variants`, {
    method: "POST",
    body: JSON.stringify({ name }),
  });
}

export async function activateVariant(projectId: number, variantId: number) {
  return request<{ ok: boolean }>(
    `/projects/${projectId}/variants/${variantId}/activate`,
    { method: "POST" },
  );
}

export async function mergeVariants(
  projectId: number,
  body: {
    a_id: number;
    b_id: number;
    picks: { key: string; source: string }[];
    name?: string;
  },
) {
  return request<{ id: number; name: string; snapshot?: unknown }>(
    `/projects/${projectId}/variants/merge`,
    { method: "POST", body: JSON.stringify(body) },
  );
}

export async function getMergeKeys(projectId: number) {
  return request<{ track_roles: string[]; sections: string[] }>(
    `/projects/${projectId}/merge/keys`,
  );
}

export async function syncProject(
  projectId: number,
  base_revision: number,
  changes: Record<string, unknown>,
) {
  return request<{
    status: string;
    conflicts?: {
      key: string;
      local: unknown;
      cloud: unknown;
      type: string;
    }[];
    revision?: number;
  }>(`/projects/${projectId}/sync`, {
    method: "POST",
    body: JSON.stringify({ base_revision, changes }),
  });
}

export async function resolveSync(
  projectId: number,
  resolutions: { key: string; choice: string; value?: unknown }[],
) {
  return request<{ status: string; revision: number }>(
    `/projects/${projectId}/sync/resolve`,
    { method: "POST", body: JSON.stringify({ resolutions }) },
  );
}

export async function previewExport(projectId: number) {
  return request<{
    manifest: {
      file: string;
      status: string;
      note?: string | null;
      checksum?: string;
      role?: string;
    }[];
  }>(`/projects/${projectId}/export/preview`);
}

export async function exportProject(projectId: number) {
  const token = getToken();
  const res = await fetch(`${API_BASE}/projects/${projectId}/export`, {
    method: "POST",
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
  if (!res.ok) throw new Error("导出失败");
  return res.blob();
}

export async function getSettings() {
  return request<{
    export_format: string;
    export_bitrate?: string;
    volume: number;
    theme: string;
    listen_theme?: string;
  }>("/settings/me");
}

export async function putSettings(body: {
  export_format: string;
  export_bitrate?: string;
  volume: number;
}) {
  return request<{ ok: boolean }>("/settings/me", {
    method: "PUT",
    body: JSON.stringify(body),
  });
}

export async function getPreferences() {
  return request<{ listen_theme: string }>("/me/preferences");
}

export async function patchPreferences(body: { listen_theme: string }) {
  return request<{ listen_theme: string }>("/me/preferences", {
    method: "PATCH",
    body: JSON.stringify(body),
  });
}

export async function getAbout() {
  return request<{
    name: string;
    version: string;
    build?: string;
    commercial_notice: string;
    repro_notice: string;
  }>("/about");
}

export { API_BASE };
