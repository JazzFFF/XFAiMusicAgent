const DB_NAME = "xfmusic-offline";
const DB_VERSION = 3;

type StoreName =
  | "projects"
  | "projectDetail"
  | "lexicon"
  | "drafts"
  | "audioAssets"
  | "trackCache";

function openDb(): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    const req = indexedDB.open(DB_NAME, DB_VERSION);
    req.onupgradeneeded = () => {
      const db = req.result;
      if (!db.objectStoreNames.contains("projects")) {
        db.createObjectStore("projects", { keyPath: "workspaceId" });
      }
      if (!db.objectStoreNames.contains("projectDetail")) {
        db.createObjectStore("projectDetail", { keyPath: "id" });
      }
      if (!db.objectStoreNames.contains("lexicon")) {
        db.createObjectStore("lexicon", { keyPath: "cacheKey" });
      }
      if (!db.objectStoreNames.contains("drafts")) {
        db.createObjectStore("drafts", { keyPath: "projectId" });
      }
      if (!db.objectStoreNames.contains("audioAssets")) {
        db.createObjectStore("audioAssets", { keyPath: "cacheKey" });
      }
      if (!db.objectStoreNames.contains("trackCache")) {
        db.createObjectStore("trackCache", { keyPath: "trackId" });
      }
    };
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error);
  });
}

async function put<T>(store: StoreName, value: T): Promise<void> {
  const db = await openDb();
  await new Promise<void>((resolve, reject) => {
    const tx = db.transaction(store, "readwrite");
    tx.objectStore(store).put(value);
    tx.oncomplete = () => resolve();
    tx.onerror = () => reject(tx.error);
  });
  db.close();
}

async function get<T>(store: StoreName, key: IDBValidKey): Promise<T | undefined> {
  const db = await openDb();
  const value = await new Promise<T | undefined>((resolve, reject) => {
    const tx = db.transaction(store, "readonly");
    const req = tx.objectStore(store).get(key);
    req.onsuccess = () => resolve(req.result as T | undefined);
    req.onerror = () => reject(req.error);
  });
  db.close();
  return value;
}

export function isOnline(): boolean {
  try {
    if (
      typeof window !== "undefined" &&
      (window as unknown as { __XF_FORCE_OFFLINE?: boolean }).__XF_FORCE_OFFLINE
    ) {
      return false;
    }
  } catch {
    /* */
  }
  return navigator.onLine;
}

export async function cacheProjects(
  workspaceId: number,
  rows: unknown[],
): Promise<void> {
  await put("projects", { workspaceId, rows, cachedAt: Date.now() });
}

export async function readCachedProjects(
  workspaceId: number,
): Promise<unknown[] | null> {
  const hit = await get<{ rows: unknown[] }>("projects", workspaceId);
  return hit?.rows ?? null;
}

export async function cacheProjectDetail(project: {
  id: number;
  [k: string]: unknown;
}): Promise<void> {
  await put("projectDetail", { ...project, cachedAt: Date.now() });
}

export async function readCachedProjectDetail(
  id: number,
): Promise<Record<string, unknown> | null> {
  const hit = await get<Record<string, unknown>>("projectDetail", id);
  return hit ?? null;
}

export async function cacheLexicon(
  workspaceId: number,
  kind: string,
  q: string,
  rows: unknown[],
): Promise<void> {
  await put("lexicon", {
    cacheKey: `${workspaceId}:${kind}:${q}`,
    rows,
    cachedAt: Date.now(),
  });
}

export async function readCachedLexicon(
  workspaceId: number,
  kind: string,
  q: string,
): Promise<unknown[] | null> {
  const hit = await get<{ rows: unknown[] }>(
    "lexicon",
    `${workspaceId}:${kind}:${q}`,
  );
  return hit?.rows ?? null;
}

export async function saveDraft(
  projectId: number,
  changes: Record<string, unknown>,
  baseRevision: number,
): Promise<void> {
  await put("drafts", {
    projectId,
    changes,
    baseRevision,
    updatedAt: Date.now(),
  });
}

export async function readDraft(projectId: number): Promise<{
  changes: Record<string, unknown>;
  baseRevision: number;
} | null> {
  const hit = await get<{
    changes: Record<string, unknown>;
    baseRevision: number;
  }>("drafts", projectId);
  return hit ?? null;
}

function assetKey(projectId: number, assetId: number) {
  return `${projectId}:${assetId}`;
}

export async function cacheAudioAsset(
  projectId: number,
  asset: {
    id: number;
    role: string;
    ready: boolean;
    peaks?: number[];
    checksum?: string;
  },
  bytes: ArrayBuffer,
): Promise<void> {
  await put("audioAssets", {
    cacheKey: assetKey(projectId, asset.id),
    projectId,
    assetId: asset.id,
    role: asset.role,
    ready: asset.ready,
    peaks: asset.peaks || [],
    checksum: asset.checksum || "",
    bytes,
    cachedAt: Date.now(),
  });
}

export async function readCachedAudioAsset(
  projectId: number,
  assetId: number,
): Promise<{ bytes: ArrayBuffer; peaks: number[]; role: string; checksum: string } | null> {
  const hit = await get<{
    bytes: ArrayBuffer;
    peaks: number[];
    role: string;
    checksum: string;
  }>("audioAssets", assetKey(projectId, assetId));
  return hit ?? null;
}

export async function listCachedAudioMeta(
  projectId: number,
): Promise<{ id: number; role: string; ready: boolean; peaks: number[]; checksum: string }[]> {
  const db = await openDb();
  const all = await new Promise<
    {
      projectId: number;
      assetId: number;
      role: string;
      ready: boolean;
      peaks?: number[];
      checksum?: string;
    }[]
  >((resolve, reject) => {
    const tx = db.transaction("audioAssets", "readonly");
    const req = tx.objectStore("audioAssets").getAll();
    req.onsuccess = () => resolve((req.result || []) as typeof all);
    req.onerror = () => reject(req.error);
  });
  db.close();
  return all
    .filter((r) => r.projectId === projectId)
    .map((r) => ({
      id: r.assetId,
      role: r.role,
      ready: r.ready,
      peaks: r.peaks || [],
      checksum: r.checksum || "",
    }));
}
