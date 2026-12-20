import { useState } from "react";
import { Link } from "react-router-dom";
import { getProject, resolveSync, syncProject } from "../api/client";
import { getProjectId } from "../state/session";

type Conflict = { key: string; local: unknown; cloud: unknown; type: string };

export function ConflictPage() {
  const pid = getProjectId();
  const [conflicts, setConflicts] = useState<Conflict[]>([]);
  const [choices, setChoices] = useState<Record<string, string>>({});
  const [err, setErr] = useState("");
  const [msg, setMsg] = useState("");

  async function simulate() {
    if (!pid) return setErr("请先打开工程");
    try {
      const p = await getProject(pid);
      const res = await syncProject(pid, p.revision - 1, {
        name: `${p.name}_local`,
        bpm: p.bpm + 2,
      });
      if (res.status === "conflict" && res.conflicts) {
        setConflicts(res.conflicts);
        setMsg("已阻止盲目同步，请逐项选择");
      } else {
        setMsg("无冲突，已同步");
      }
    } catch (e) {
      setErr(e instanceof Error ? e.message : "失败");
    }
  }

  async function submit() {
    if (!pid) return;
    if (conflicts.some((c) => !choices[c.key])) {
      setErr("存在未选择项");
      return;
    }
    try {
      await resolveSync(
        pid,
        conflicts.map((c) => ({
          key: c.key,
          choice: choices[c.key],
          value: choices[c.key] === "local" ? c.local : c.cloud,
        })),
      );
      setMsg("已提交解决并同步");
      setConflicts([]);
      setErr("");
    } catch (e) {
      setErr(e instanceof Error ? e.message : "失败");
    }
  }

  return (
    <div className="panel">
      <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
        <Link to="/studio" className="btn">
          ← 制作台
        </Link>
        <h1 style={{ margin: 0 }}>同步冲突</h1>
      </div>
      <p className="sub">字段/片段级逐项选择 · 取消保留本地草稿</p>
      <button type="button" className="btn" onClick={() => void simulate()}>
        模拟冲突（用旧 revision 同步）
      </button>
      {msg ? <p className="tag ok">{msg}</p> : null}
      {err ? <p style={{ color: "var(--danger)" }}>{err}</p> : null}
      {conflicts.map((c) => (
        <div
          key={c.key}
          style={{
            marginTop: 12,
            padding: 12,
            border: "1px solid var(--line)",
            borderRadius: 6,
            display: "grid",
            gridTemplateColumns: "1fr 1fr",
            gap: 8,
          }}
        >
          <div>
            <strong>
              {c.type === "field" ? "字段" : "片段"}：{c.key}
            </strong>
            <p className="sub">
              本地 {String(c.local)} · 云端 {String(c.cloud)}
            </p>
            {!choices[c.key] ? (
              <span style={{ color: "var(--danger)" }}>未选择</span>
            ) : null}
          </div>
          <div>
            <label>
              <input
                type="radio"
                name={c.key}
                onChange={() => setChoices({ ...choices, [c.key]: "local" })}
              />{" "}
              本地
            </label>{" "}
            <label>
              <input
                type="radio"
                name={c.key}
                onChange={() => setChoices({ ...choices, [c.key]: "cloud" })}
              />{" "}
              云端
            </label>
          </div>
        </div>
      ))}
      {conflicts.length ? (
        <div style={{ marginTop: 12, display: "flex", gap: 8 }}>
          <button type="button" className="btn primary" onClick={() => void submit()}>
            提交解决并同步
          </button>
          <button
            type="button"
            className="btn"
            onClick={() => {
              setConflicts([]);
              setMsg("已取消，保留本地草稿");
            }}
          >
            取消
          </button>
        </div>
      ) : null}
    </div>
  );
}
