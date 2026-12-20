import { useEffect, useState, type ReactNode } from "react";
import { desktopGetStatus, isTauriShell } from "../api/desktop";

/**
 * Tauri: block until API OK. Browser: xf_desktop_force_api_fail=1.
 * Visual 1:1 · Wave13 mocks fail / boot.
 */
export function DesktopApiGate({ children }: { children: ReactNode }) {
  const [fail, setFail] = useState(false);
  const [checking, setChecking] = useState(true);

  async function probe() {
    setChecking(true);
    const force =
      typeof localStorage !== "undefined" && localStorage.getItem("xf_desktop_force_api_fail") === "1";
    const needGate = isTauriShell() || force;
    if (!needGate) {
      setFail(false);
      setChecking(false);
      return;
    }
    const st = await desktopGetStatus();
    setFail(!(st.api_ok && !force));
    setChecking(false);
  }

  useEffect(() => {
    void probe();
  }, []);

  if (checking) {
    return (
      <div className="w13-fail" data-testid="desktop-boot">
        <div className="w13-spin" aria-hidden />
        <p className="w13-eyebrow">SHELL · 冷启动</p>
        <h1 className="w13-title">正在连接本机服务…</h1>
        <p className="w13-lede" style={{ margin: "0 auto" }}>
          探测 <span className="w13-mono">localhost:18082/health</span>
        </p>
        <div className="w13-actions" style={{ justifyContent: "center" }}>
          <button type="button" className="w13-btn" disabled>
            进入工作室
          </button>
        </div>
      </div>
    );
  }

  if (fail) {
    return (
      <div className="w13-fail" data-testid="desktop-api-fail">
        <div className="mark">!</div>
        <h1 className="w13-title">还连不上本机服务</h1>
        <p className="code" data-testid="desktop-api-fail-code">
          DESKTOP_API_UNREACHABLE
        </p>
        <p className="w13-lede" style={{ margin: "8px auto 0" }}>
          不会静默进空壳冒充「已就绪」。请确认 API 已启动或端口未被占用。
        </p>
        <div className="w13-actions" style={{ justifyContent: "center" }}>
          <button type="button" className="w13-btn primary" onClick={() => void probe()}>
            再试一次
          </button>
        </div>
      </div>
    );
  }

  return <>{children}</>;
}
