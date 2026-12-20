import { useState } from "react";
import type { FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { login, setToken, setWorkspaceId, setWorkspaceRole } from "../api/client";

export function LoginPage() {
  const navigate = useNavigate();
  const [email, setEmail] = useState("demo@example.com");
  const [password, setPassword] = useState("demo1234");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    if (!email.includes("@")) {
      setError("请输入有效邮箱地址");
      return;
    }
    setLoading(true);
    setError("");
    try {
      const res = await login(email, password);
      setToken(res.access_token);
      if (res.workspaces[0]) {
        setWorkspaceId(res.workspaces[0].id);
        setWorkspaceRole(res.workspaces[0].role || "owner");
      }
      navigate("/projects");
    } catch (err) {
      setError(err instanceof Error ? err.message : "登录失败");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div
      style={{
        minHeight: "100vh",
        display: "grid",
        placeItems: "center",
        background: "var(--bg-0)",
        color: "var(--text)",
        fontFamily: "var(--font)",
      }}
    >
      <form className="panel" style={{ width: 380 }} onSubmit={onSubmit}>
        <h1>登录</h1>
        <p className="sub">演示账号 demo@example.com / demo1234</p>
        <label style={{ display: "block", color: "var(--text-dim)", marginBottom: 4 }}>
          邮箱
        </label>
        <input
          value={email}
          onChange={(ev) => setEmail(ev.target.value)}
          style={{
            width: "100%",
            marginBottom: 8,
            padding: "8px 10px",
            borderRadius: 6,
            border: error ? "1px solid var(--danger)" : "1px solid var(--line)",
            background: "var(--bg-0)",
            color: "var(--text)",
          }}
        />
        <label style={{ display: "block", color: "var(--text-dim)", marginBottom: 4 }}>
          密码
        </label>
        <input
          type="password"
          value={password}
          onChange={(ev) => setPassword(ev.target.value)}
          style={{
            width: "100%",
            marginBottom: 8,
            padding: "8px 10px",
            borderRadius: 6,
            border: "1px solid var(--line)",
            background: "var(--bg-0)",
            color: "var(--text)",
          }}
        />
        {error ? (
          <p style={{ color: "var(--danger)", margin: "0 0 8px", fontSize: 12 }}>{error}</p>
        ) : null}
        <button type="submit" className="btn primary" disabled={loading}>
          {loading ? "登录中…" : "登录"}
        </button>
      </form>
    </div>
  );
}
