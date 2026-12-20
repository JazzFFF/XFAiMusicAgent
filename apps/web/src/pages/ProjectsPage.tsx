import { useEffect, useState } from "react";
import type { CSSProperties } from "react";
import { useNavigate } from "react-router-dom";
import {
  createProject,
  getWorkspaceId,
  listProjects,
} from "../api/client";
import {
  cacheProjects,
  isOnline,
  readCachedProjects,
} from "../offline/idb";
import { setProjectId } from "../state/session";

type Row = Awaited<ReturnType<typeof listProjects>>[number];

export function ProjectsPage() {
  const nav = useNavigate();
  const ws = getWorkspaceId();
  const [rows, setRows] = useState<Row[]>([]);
  const [q, setQ] = useState("");
  const [name, setName] = useState("");
  const [err, setErr] = useState("");
  const [selected, setSelected] = useState<number[]>([]);
  const [offlineHint, setOfflineHint] = useState("");

  async function reload(query = q) {
    try {
      const data = await listProjects(ws, query);
      setRows(data);
      if (!query) await cacheProjects(ws, data);
      setErr("");
      setOfflineHint("");
    } catch (e) {
      const cached = await readCachedProjects(ws);
      if (cached?.length) {
        setRows(cached as Row[]);
        setOfflineHint(
          isOnline()
            ? "网络请求失败，已显示本地缓存"
            : "离线模式：显示本地缓存工程",
        );
        setErr("");
      } else {
        setErr(e instanceof Error ? e.message : "加载失败");
      }
    }
  }

  useEffect(() => {
    void reload();
  }, []);

  async function onCreate() {
    if (!name.trim()) {
      setErr("名称不能为空");
      return;
    }
    try {
      const p = await createProject(ws, {
        name: name.trim(),
        bpm: 128,
        key: "Am",
        style: "电子/暗波",
      });
      setName("");
      setProjectId(p.id);
      await reload();
      nav("/studio");
    } catch (e) {
      setErr(e instanceof Error ? e.message : "创建失败");
    }
  }

  if (!err && rows.length === 0 && !q) {
    return (
      <div className="panel">
        <h1>工程</h1>
        <p className="sub">空态：还没有工程</p>
        <div style={{ display: "flex", gap: 8 }}>
          <input
            placeholder="新工程名称"
            value={name}
            onChange={(e) => setName(e.target.value)}
            style={inputStyle}
          />
          <button type="button" className="btn primary" onClick={() => void onCreate()}>
            新建工程
          </button>
        </div>
        {err ? <p style={{ color: "var(--danger)" }}>{err}</p> : null}
      </div>
    );
  }

  return (
    <div className="panel">
      <h1>工程</h1>
      <p className="sub">
        工作区 #{ws} · 表视图
        {offlineHint ? ` · ${offlineHint}` : ""}
      </p>
      <div style={{ display: "flex", gap: 8, marginBottom: 12, flexWrap: "wrap" }}>
        <input
          placeholder="搜索…"
          value={q}
          onChange={(e) => setQ(e.target.value)}
          style={{ ...inputStyle, flex: 1 }}
        />
        <button type="button" className="btn" onClick={() => void reload(q)}>
          搜索
        </button>
        <input
          placeholder="新工程名称"
          value={name}
          onChange={(e) => setName(e.target.value)}
          style={inputStyle}
        />
        <button type="button" className="btn primary" onClick={() => void onCreate()}>
          新建
        </button>
        <button
          type="button"
          className="btn"
          disabled={!selected.length}
          onClick={() => setSelected([])}
        >
          清除选择 ({selected.length})
        </button>
      </div>
      {err ? <p style={{ color: "var(--danger)" }}>{err}</p> : null}
      <table style={{ width: "100%", borderCollapse: "collapse" }}>
        <thead>
          <tr style={{ color: "var(--text-dim)", textAlign: "left" }}>
            <th />
            <th>#</th>
            <th>工程名</th>
            <th>BPM</th>
            <th>调性</th>
            <th>风格</th>
            <th>变体</th>
            <th />
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.id} style={{ borderTop: "1px solid var(--line)" }}>
              <td>
                <input
                  type="checkbox"
                  checked={selected.includes(r.id)}
                  onChange={(e) =>
                    setSelected((prev) =>
                      e.target.checked
                        ? [...prev, r.id]
                        : prev.filter((x) => x !== r.id),
                    )
                  }
                />
              </td>
              <td>{r.index}</td>
              <td>{r.name}</td>
              <td>{r.bpm}</td>
              <td>{r.key}</td>
              <td>{r.style}</td>
              <td>{r.variant_count}</td>
              <td>
                <button
                  type="button"
                  className="btn primary"
                  onClick={() => {
                    setProjectId(r.id);
                    nav("/studio");
                  }}
                >
                  打开
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

const inputStyle: CSSProperties = {
  padding: "7px 10px",
  borderRadius: 6,
  border: "1px solid var(--line)",
  background: "var(--bg-0)",
  color: "var(--text)",
};
