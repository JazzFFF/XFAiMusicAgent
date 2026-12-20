/** Offline cache for listen-line tracks (CAP-OFFLINE-PLAY). */

const DB_NAME = "xfmusic-offline";
const DB_VERSION = 3;
const STORE = "trackCache";
/** Soft quota: refuse new caches above this total bytes (2 GiB · Wave13). */
export const TRACK_CACHE_MAX_BYTES = 2 * 1024 * 1024 * 1024;

type TrackCacheRow = {
  trackId: number;
  checksum: string;
  bytes: ArrayBuffer;
  cachedAt: number;
  byteLength: number;
};

function openDb(): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    const req = indexedDB.open(DB_NAME, DB_VERSION);
    req.onupgradeneeded = () => {
      const db = req.result;
      // Ensure prior stores exist when jumping versions
      for (const name of ["projects", "projectDetail", "lexicon", "drafts", "audioAssets"] as const) {
        if (!db.objectStoreNames.contains(name)) {
          const keyPath =
            name === "projects"
              ? "workspaceId"
              : name === "projectDetail"
                ? "id"
                : name === "lexicon" || name === "audioAssets"
                  ? "cacheKey"
                  : "projectId";
          db.createObjectStore(name, { keyPath });
        }
      }
      if (!db.objectStoreNames.contains(STORE)) {
        db.createObjectStore(STORE, { keyPath: "trackId" });
      }
    };
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error);
  });
}

async function allRows(): Promise<TrackCacheRow[]> {
  const db = await openDb();
  const rows = await new Promise<TrackCacheRow[]>((resolve, reject) => {
    const tx = db.transaction(STORE, "readonly");
    const req = tx.objectStore(STORE).getAll();
    req.onsuccess = () => resolve((req.result as TrackCacheRow[]) || []);
    req.onerror = () => reject(req.error);
  });
  db.close();
  return rows;
}

export async function trackCacheTotalBytes(): Promise<number> {
  const rows = await allRows();
  return rows.reduce((s, r) => s + (r.byteLength || 0), 0);
}

export async function isTrackCached(trackId: number): Promise<boolean> {
  const db = await openDb();
  const hit = await new Promise<TrackCacheRow | undefined>((resolve, reject) => {
    const tx = db.transaction(STORE, "readonly");
    const req = tx.objectStore(STORE).get(trackId);
    req.onsuccess = () => resolve(req.result as TrackCacheRow | undefined);
    req.onerror = () => reject(req.error);
  });
  db.close();
  return Boolean(hit?.bytes);
}

export async function readTrackCache(trackId: number): Promise<ArrayBuffer | null> {
  const db = await openDb();
  const hit = await new Promise<TrackCacheRow | undefined>((resolve, reject) => {
    const tx = db.transaction(STORE, "readonly");
    const req = tx.objectStore(STORE).get(trackId);
    req.onsuccess = () => resolve(req.result as TrackCacheRow | undefined);
    req.onerror = () => reject(req.error);
  });
  db.close();
  return hit?.bytes ?? null;
}

export async function cacheTrack(
  trackId: number,
  checksum: string,
  bytes: ArrayBuffer,
): Promise<void> {
  const total = await trackCacheTotalBytes();
  const existing = await isTrackCached(trackId);
  if (!existing && total + bytes.byteLength > TRACK_CACHE_MAX_BYTES) {
    throw new Error("OFFLINE_QUOTA_EXCEEDED");
  }
  const db = await openDb();
  await new Promise<void>((resolve, reject) => {
    const tx = db.transaction(STORE, "readwrite");
    tx.objectStore(STORE).put({
      trackId,
      checksum,
      bytes,
      cachedAt: Date.now(),
      byteLength: bytes.byteLength,
    } satisfies TrackCacheRow);
    tx.oncomplete = () => resolve();
    tx.onerror = () => reject(tx.error);
  });
  db.close();
}

export async function removeTrackCache(trackId: number): Promise<void> {
  const db = await openDb();
  await new Promise<void>((resolve, reject) => {
    const tx = db.transaction(STORE, "readwrite");
    tx.objectStore(STORE).delete(trackId);
    tx.oncomplete = () => resolve();
    tx.onerror = () => reject(tx.error);
  });
  db.close();
}

export async function listCachedTrackIds(): Promise<number[]> {
  const rows = await allRows();
  return rows.map((r) => r.trackId);
}

export type QuotaInfo = {
  used_bytes: number;
  max_bytes: number;
  remaining_bytes: number;
};

export async function getOfflineQuota(): Promise<QuotaInfo> {
  const used = await trackCacheTotalBytes();
  return {
    used_bytes: used,
    max_bytes: TRACK_CACHE_MAX_BYTES,
    remaining_bytes: Math.max(0, TRACK_CACHE_MAX_BYTES - used),
  };
}

export type CacheListItem = {
  trackId: number;
  byteLength: number;
  cachedAt: number;
  checksum: string;
};

export async function listCachedTracks(): Promise<CacheListItem[]> {
  const rows = await allRows();
  return rows.map((r) => ({
    trackId: r.trackId,
    byteLength: r.byteLength || 0,
    cachedAt: r.cachedAt || 0,
    checksum: r.checksum || "",
  }));
}

export async function removeTrackCaches(trackIds: number[]): Promise<void> {
  for (const id of trackIds) {
    await removeTrackCache(id);
  }
}
