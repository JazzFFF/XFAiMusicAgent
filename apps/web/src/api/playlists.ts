/** Wave12 playlists API. */

import { getToken, getWorkspaceId } from "./client";
import type { TrackRow } from "./library";

const API_BASE = import.meta.env.VITE_API_BASE ?? "http://127.0.0.1:8082";

export type PlaylistRow = {
  id: number;
  workspace_id: number;
  owner_user_id: number;
  name: string;
  visibility: "private" | "workspace" | string;
  collab_mode: "owner_edit" | "editors_edit" | string;
  item_count?: number;
};

export type PlaylistItemRow = {
  id: number;
  playlist_id: number;
  track_id: number;
  position: number;
  track: TrackRow | null;
};

async function plRequest<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  const token = getToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (!headers.has("Content-Type")) headers.set("Content-Type", "application/json");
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

export async function listPlaylists(): Promise<PlaylistRow[]> {
  const ws = getWorkspaceId();
  return plRequest(`/workspaces/${ws}/playlists`);
}

export async function createPlaylist(body: {
  name: string;
  visibility?: string;
  collab_mode?: string;
}): Promise<PlaylistRow> {
  const ws = getWorkspaceId();
  return plRequest(`/workspaces/${ws}/playlists`, {
    method: "POST",
    body: JSON.stringify(body),
  });
}

export async function getPlaylist(id: number): Promise<PlaylistRow> {
  const ws = getWorkspaceId();
  return plRequest(`/workspaces/${ws}/playlists/${id}`);
}

export async function patchPlaylist(
  id: number,
  body: { name?: string; visibility?: string; collab_mode?: string },
): Promise<PlaylistRow> {
  const ws = getWorkspaceId();
  return plRequest(`/workspaces/${ws}/playlists/${id}`, {
    method: "PATCH",
    body: JSON.stringify(body),
  });
}

export async function deletePlaylist(id: number): Promise<void> {
  const ws = getWorkspaceId();
  await plRequest(`/workspaces/${ws}/playlists/${id}`, { method: "DELETE" });
}

export async function listPlaylistItems(id: number): Promise<PlaylistItemRow[]> {
  const ws = getWorkspaceId();
  return plRequest(`/workspaces/${ws}/playlists/${id}/items`);
}

export async function addPlaylistItem(id: number, trackId: number): Promise<PlaylistItemRow> {
  const ws = getWorkspaceId();
  return plRequest(`/workspaces/${ws}/playlists/${id}/items`, {
    method: "POST",
    body: JSON.stringify({ track_id: trackId }),
  });
}

export async function reorderPlaylistItems(id: number, itemIds: number[]): Promise<PlaylistItemRow[]> {
  const ws = getWorkspaceId();
  return plRequest(`/workspaces/${ws}/playlists/${id}/items/reorder`, {
    method: "PATCH",
    body: JSON.stringify({ item_ids: itemIds }),
  });
}

export async function deletePlaylistItem(playlistId: number, itemId: number): Promise<void> {
  const ws = getWorkspaceId();
  await plRequest(`/workspaces/${ws}/playlists/${playlistId}/items/${itemId}`, {
    method: "DELETE",
  });
}

export async function playPlaylist(
  id: number,
  mode: "replace" | "insert_next" = "replace",
): Promise<{ mode: string; queue: TrackRow[]; started: boolean; count: number }> {
  const ws = getWorkspaceId();
  return plRequest(`/workspaces/${ws}/playlists/${id}/play`, {
    method: "POST",
    body: JSON.stringify({ mode }),
  });
}
