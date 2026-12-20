import { useEffect, useState } from "react";
import { getWorkspaceId, listMembers } from "../api/client";

export function MembersPage() {
  const [rows, setRows] = useState<
    Awaited<ReturnType<typeof listMembers>>
  >([]);
  const [err, setErr] = useState("");

  useEffect(() => {
    void listMembers(getWorkspaceId())
      .then(setRows)
      .catch((e: Error) => setErr(e.message));
  }, []);

  return (
    <div className="panel">
      <h1>成员</h1>
      <p className="sub">Owner / Editor / Viewer</p>
      {err ? <p style={{ color: "var(--danger)" }}>{err}</p> : null}
      <table style={{ width: "100%", borderCollapse: "collapse" }}>
        <thead>
          <tr style={{ color: "var(--text-dim)", textAlign: "left" }}>
            <th>#</th>
            <th>成员</th>
            <th>邮箱</th>
            <th>角色</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.user_id} style={{ borderTop: "1px solid var(--line)" }}>
              <td>{r.index}</td>
              <td>{r.display_name}</td>
              <td>{r.email}</td>
              <td>{r.role}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
