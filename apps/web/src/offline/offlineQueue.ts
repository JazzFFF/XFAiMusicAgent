/** Offline queue honesty for listen line (Wave13 OFFLINE-DEEP). */

import type { TrackRow } from "../api/library";
import { isOnline } from "./idb";
import { isTrackCached } from "./trackCache";

export async function filterPlayableOffline(tracks: TrackRow[]): Promise<{
  playable: TrackRow[];
  missing: TrackRow[];
}> {
  const ready = tracks.filter((t) => t.ready);
  if (isOnline()) return { playable: ready, missing: [] };
  const playable: TrackRow[] = [];
  const missing: TrackRow[] = [];
  for (const t of ready) {
    if (await isTrackCached(t.id)) playable.push(t);
    else missing.push(t);
  }
  return { playable, missing };
}

/** Throws OFFLINE_QUEUE_BLOCKED if offline and any ready track lacks cache. */
export async function assertOfflineQueueOrThrow(tracks: TrackRow[]): Promise<TrackRow[]> {
  const { playable, missing } = await filterPlayableOffline(tracks);
  if (!isOnline() && missing.length > 0) {
    throw new Error("OFFLINE_QUEUE_BLOCKED");
  }
  return playable;
}
