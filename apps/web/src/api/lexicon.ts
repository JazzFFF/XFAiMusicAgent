/** Lexicon CORE/EXPAND/APPLY API (Wave7). */

import { getToken, getWorkspaceId } from "./client";

const API_BASE = import.meta.env.VITE_API_BASE ?? "http://127.0.0.1:8082";

export type LexiconKind = "rhyme" | "imagery" | "genre" | "prompt";

export type LexiconEntry = {
  id: number;
  kind: LexiconKind | string;
  term: string;
  body: string;
};

export type LexiconApplyTarget =
  | "lyrics_brief"
  | "lyrics_section"
  | "generate_prompt";

export type LexiconApplyPayload = {
  target: LexiconApplyTarget;
  text: string;
  section_index?: number;
  mode?: "append" | "replace";
  source: "lexicon";
  at: string;
};

export const LEXICON_APPLY_KEY = "xf_lexicon_apply";

async function lexRequest<T>(path: string, init: RequestInit = {}): Promise<T> {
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

export async function listLexicon(opts?: {
  kind?: string;
  q?: string;
  limit?: number;
}): Promise<LexiconEntry[]> {
  const ws = getWorkspaceId();
  const sp = new URLSearchParams();
  if (opts?.kind) sp.set("kind", opts.kind);
  if (opts?.q) sp.set("q", opts.q);
  if (opts?.limit) sp.set("limit", String(opts.limit));
  const q = sp.toString();
  return lexRequest(`/workspaces/${ws}/lexicons${q ? `?${q}` : ""}`);
}

export async function createLexicon(body: {
  kind: LexiconKind;
  term: string;
  body?: string;
}): Promise<LexiconEntry> {
  const ws = getWorkspaceId();
  return lexRequest(`/workspaces/${ws}/lexicons`, {
    method: "POST",
    body: JSON.stringify(body),
  });
}

export async function patchLexicon(
  entryId: number,
  body: { term?: string; body?: string; kind?: LexiconKind },
): Promise<LexiconEntry> {
  const ws = getWorkspaceId();
  return lexRequest(`/workspaces/${ws}/lexicons/${entryId}`, {
    method: "PATCH",
    body: JSON.stringify(body),
  });
}

export async function deleteLexicon(entryId: number): Promise<{ ok: boolean }> {
  const ws = getWorkspaceId();
  return lexRequest(`/workspaces/${ws}/lexicons/${entryId}`, {
    method: "DELETE",
  });
}

export type LexiconImportReport = {
  ok_count: number;
  fail_count: number;
  failures: { line: number; reason: string }[];
};

export async function importLexiconCsv(csvText: string): Promise<LexiconImportReport> {
  const ws = getWorkspaceId();
  return lexRequest(`/workspaces/${ws}/lexicons/import`, {
    method: "POST",
    body: JSON.stringify({ csv_text: csvText }),
  });
}

export function writeLexiconApply(
  target: LexiconApplyTarget,
  text: string,
  sectionIndex?: number,
  mode: "append" | "replace" = "append",
): void {
  const payload: LexiconApplyPayload = {
    target,
    text: text.trim(),
    mode,
    source: "lexicon",
    at: new Date().toISOString(),
  };
  if (sectionIndex != null) payload.section_index = sectionIndex;
  sessionStorage.setItem(LEXICON_APPLY_KEY, JSON.stringify(payload));
}

export function consumeLexiconApply(
  expect?: LexiconApplyTarget | LexiconApplyTarget[],
): LexiconApplyPayload | null {
  const raw = sessionStorage.getItem(LEXICON_APPLY_KEY);
  if (!raw) return null;
  try {
    const parsed = JSON.parse(raw) as LexiconApplyPayload;
    if (!parsed?.text?.trim()) {
      sessionStorage.removeItem(LEXICON_APPLY_KEY);
      return null;
    }
    if (expect) {
      const allowed = Array.isArray(expect) ? expect : [expect];
      if (!allowed.includes(parsed.target)) return null;
    }
    sessionStorage.removeItem(LEXICON_APPLY_KEY);
    return parsed;
  } catch {
    sessionStorage.removeItem(LEXICON_APPLY_KEY);
    return null;
  }
}

export function appendLexiconText(base: string, add: string): string {
  const a = (base || "").trimEnd();
  const b = (add || "").trim();
  if (!b) return a;
  if (!a) return b;
  return `${a} ${b}`;
}
