import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { listTracks, type TrackRow } from "../api/library";
import {
  addPlaylistItem,
  createPlaylist,
  deletePlaylist,
  deletePlaylistItem,
  getPlaylist,
  listPlaylistItems,
  listPlaylists,
  patchPlaylist,
  playPlaylist,
  reorderPlaylistItems,
  type PlaylistItemRow,
  type PlaylistRow,
} from "../api/playlists";
import { getPlayerEngine } from "../audio/PlayerEngine";

/**
 * 对齐清单 · W12 Playlists
 * - 布局：列表 + 详情双栏（mock 歌单有曲/空/分享）
 * - 控件：新建、播放全部、排序、分享、可见性 chip
 * - tokens：data-listen-theme 听歌壳
 * - 禁止：仅 toast 假 CRUD / 假播放
 */

export function PlaylistsPage() {
  const { playlistId } = useParams();
  const nav = useNavigate();
  const [list, setList] = useState<PlaylistRow[]>([]);
  const [detail, setDetail] = useState<PlaylistRow | null>(null);
  const [items, setItems] = useState<PlaylistItemRow[]>([]);
  const [tracks, setTracks] = useState<TrackRow[]>([]);
  const [name, setName] = useState("");
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);

  const id = playlistId ? Number(playlistId) : null;

  async function refreshList() {
    const rows = await listPlaylists();
    setList(rows);
  }

  async function refreshDetail(pid: number) {
    const p = await getPlaylist(pid);
    setDetail(p);
    setItems(await listPlaylistItems(pid));
  }

  useEffect(() => {
    void refreshList().catch((e: Error) => setErr(e.message));
    void listTracks({ limit: 100 }).then((r) => setTracks(r.items));
  }, []);

  useEffect(() => {
    if (id && Number.isFinite(id)) {
      void refreshDetail(id).catch((e: Error & { code?: string }) => {
        setErr(e.code ? `${e.code}: ${e.message}` : e.message);
        setDetail(null);
        setItems([]);
      });
    } else {
      setDetail(null);
      setItems([]);
    }
  }, [id]);

  async function onCreate() {
    setErr("");
    setMsg("");
    if (!name.trim()) return;
    setBusy(true);
    try {
      const p = await createPlaylist({ name: name.trim() });
      setName("");
      await refreshList();
      setMsg(`已创建（默认 private）#${p.id}`);
      nav(`/playlists/${p.id}`);
    } catch (e) {
      setErr((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function onPlayAll() {
    if (!id) return;
    setErr("");
    setMsg("");
    try {
      const res = await playPlaylist(id, "replace");
      const { assertOfflineQueueOrThrow } = await import("../offline/offlineQueue");
      const queue = await assertOfflineQueueOrThrow(res.queue);
      if (!queue.length) {
        setErr("OFFLINE_QUEUE_BLOCKED · 无可播曲目");
        return;
      }
      const eng = getPlayerEngine();
      await eng.playTrack(queue[0], queue);
      setMsg(`已播放全部 · 队列 ${queue.length} 首`);
    } catch (e) {
      const err = e as Error & { code?: string };
      const msg = err.code ? `${err.code}: ${err.message}` : err.message;
      setErr(msg.includes("OFFLINE_QUEUE_BLOCKED") ? "OFFLINE_QUEUE_BLOCKED · 含未缓存曲目" : msg);
    }
  }

  async function move(itemId: number, dir: -1 | 1) {
    if (!id) return;
    const ids = items.map((i) => i.id);
    const ix = ids.indexOf(itemId);
    const j = ix + dir;
    if (ix < 0 || j < 0 || j >= ids.length) return;
    [ids[ix], ids[j]] = [ids[j], ids[ix]];
    const next = await reorderPlaylistItems(id, ids);
    setItems(next);
  }

  return (
    <div data-testid="playlists-page" style={{ display: "grid", gap: 16, gridTemplateColumns: "280px 1fr" }}>
      <div className="panel">
        <h1>歌单</h1>
        <p className="sub">自有歌单 · 默认 private</p>
        <div style={{ display: "flex", gap: 8, marginBottom: 12 }}>
          <input
            data-testid="playlist-name-input"
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="新歌单名"
            style={{ flex: 1, padding: 8, background: "var(--bg-0)", color: "var(--text)", border: "1px solid var(--line)" }}
          />
          <button type="button" className="btn primary" data-testid="playlist-create" disabled={busy} onClick={() => void onCreate()}>
            新建
          </button>
        </div>
        <ul style={{ listStyle: "none", padding: 0, margin: 0 }}>
          {list.map((p) => (
            <li key={p.id} style={{ marginBottom: 6 }}>
              <Link
                to={`/playlists/${p.id}`}
                data-testid={`playlist-link-${p.id}`}
                style={{
                  display: "block",
                  padding: "8px 10px",
                  borderRadius: 8,
                  background: id === p.id ? "rgba(34,211,238,0.12)" : "var(--bg-2)",
                  color: "var(--text)",
                  textDecoration: "none",
                }}
              >
                {p.name}{" "}
                <span className="sub">
                  · {p.visibility} · {p.item_count ?? 0}
                </span>
              </Link>
            </li>
          ))}
        </ul>
      </div>

      <div className="panel">
        {!detail ? (
          <div className="empty" data-testid="playlist-empty-select">
            <p className="sub">选择或新建歌单</p>
          </div>
        ) : (
          <>
            <div style={{ display: "flex", gap: 8, alignItems: "center", flexWrap: "wrap" }}>
              <h1 style={{ margin: 0 }} data-testid="playlist-title">
                {detail.name}
              </h1>
              <span data-testid="playlist-visibility" className="tag">
                {detail.visibility}
              </span>
              <span className="sub">深链 /playlists/{detail.id}</span>
            </div>
            {msg ? (
              <p className="tag ok" data-testid="playlist-msg">
                {msg}
              </p>
            ) : null}
            {err ? (
              <p style={{ color: "var(--danger)" }} data-testid="playlist-error">
                {err}
              </p>
            ) : null}

            <div style={{ display: "flex", gap: 8, flexWrap: "wrap", margin: "12px 0" }}>
              <button
                type="button"
                className="btn primary"
                data-testid="play-all"
                disabled={!items.length}
                onClick={() => void onPlayAll()}
              >
                播放全部
              </button>
              <button
                type="button"
                className="btn"
                data-testid="share-workspace"
                onClick={() =>
                  void patchPlaylist(detail.id, { visibility: "workspace" })
                    .then((p) => {
                      setDetail(p);
                      setMsg("已分享到工作区");
                      return refreshList();
                    })
                    .catch((e: Error) => setErr(e.message))
                }
              >
                分享到工作区
              </button>
              <button
                type="button"
                className="btn"
                data-testid="unshare-private"
                onClick={() =>
                  void patchPlaylist(detail.id, { visibility: "private" })
                    .then((p) => {
                      setDetail(p);
                      setMsg("已设为 private");
                      return refreshList();
                    })
                    .catch((e: Error) => setErr(e.message))
                }
              >
                取消分享
              </button>
              <button
                type="button"
                className="btn"
                onClick={() =>
                  void deletePlaylist(detail.id)
                    .then(() => {
                      setMsg("已删除");
                      nav("/playlists");
                      return refreshList();
                    })
                    .catch((e: Error) => setErr(e.message))
                }
              >
                删除
              </button>
            </div>

            {!items.length ? (
              <div className="empty" data-testid="playlist-items-empty">
                <p>还没有曲目</p>
              </div>
            ) : (
              <table data-testid="playlist-items" style={{ width: "100%", borderCollapse: "collapse" }}>
                <thead>
                  <tr>
                    <th style={{ textAlign: "left", color: "var(--text-dim)" }}>#</th>
                    <th style={{ textAlign: "left", color: "var(--text-dim)" }}>曲目</th>
                    <th />
                  </tr>
                </thead>
                <tbody>
                  {items.map((it, i) => (
                    <tr key={it.id}>
                      <td>{i + 1}</td>
                      <td>{it.track?.title || `#${it.track_id}`}</td>
                      <td>
                        <button type="button" className="btn" data-testid={`item-up-${it.id}`} onClick={() => void move(it.id, -1)}>
                          ↑
                        </button>{" "}
                        <button type="button" className="btn" data-testid={`item-down-${it.id}`} onClick={() => void move(it.id, 1)}>
                          ↓
                        </button>{" "}
                        <button
                          type="button"
                          className="btn"
                          onClick={() =>
                            void deletePlaylistItem(detail.id, it.id)
                              .then(() => refreshDetail(detail.id))
                              .catch((e: Error) => setErr(e.message))
                          }
                        >
                          移除
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}

            <div style={{ marginTop: 16 }}>
              <h3>从曲库添加</h3>
              <select
                data-testid="add-track-select"
                defaultValue=""
                onChange={(e) => {
                  const tid = Number(e.target.value);
                  e.target.value = "";
                  if (!tid) return;
                  void addPlaylistItem(detail.id, tid)
                    .then(() => refreshDetail(detail.id))
                    .catch((er: Error) => setErr(er.message));
                }}
                style={{ padding: 8, background: "var(--bg-0)", color: "var(--text)", minWidth: 240 }}
              >
                <option value="">选择曲目…</option>
                {tracks.map((t) => (
                  <option key={t.id} value={t.id}>
                    {t.title} {t.ready ? "" : "(未就绪)"}
                  </option>
                ))}
              </select>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
