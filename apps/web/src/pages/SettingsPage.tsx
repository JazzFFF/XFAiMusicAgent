import { Link } from "react-router-dom";
import { useEffect, useState } from "react";
import {
  getAbout,
  getPreferences,
  getSettings,
  patchPreferences,
  putSettings,
} from "../api/client";
import { desktopGetStatus, desktopSetCloseToTray } from "../api/desktop";
import { applyListenTheme, type ListenTheme } from "../theme/listenTheme";

export function SettingsPage() {
  const [format, setFormat] = useState("wav_mp3");
  const [bitrate, setBitrate] = useState("192k");
  const [volume, setVolume] = useState(72);
  const [listenTheme, setListenTheme] = useState<ListenTheme>("studio-dark");
  const [closeToTray, setCloseToTray] = useState(true);
  const [tab, setTab] = useState<"win" | "off" | "about">("win");
  const [about, setAbout] = useState<Awaited<ReturnType<typeof getAbout>> | null>(null);
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  useEffect(() => {
    void getSettings().then((s) => {
      setFormat(s.export_format);
      setBitrate(s.export_bitrate || "192k");
      setVolume(s.volume);
      if (s.listen_theme === "listen-glow" || s.listen_theme === "studio-dark") {
        setListenTheme(s.listen_theme);
        applyListenTheme(s.listen_theme);
      }
    });
    void getPreferences()
      .then((p) => {
        const t = p.listen_theme === "listen-glow" ? "listen-glow" : "studio-dark";
        setListenTheme(t);
        applyListenTheme(t);
      })
      .catch(() => {
        /* */
      });
    void getAbout().then(setAbout);
    void desktopGetStatus().then((st) => setCloseToTray(st.close_to_tray));
  }, []);

  async function saveTheme(theme: ListenTheme) {
    setErr("");
    setMsg("");
    try {
      const r = await patchPreferences({ listen_theme: theme });
      const t = r.listen_theme === "listen-glow" ? "listen-glow" : "studio-dark";
      setListenTheme(t);
      applyListenTheme(t);
      setMsg(`听歌外观已切换为 ${t === "studio-dark" ? "听音室" : t}`);
    } catch (e) {
      setErr((e as Error).message);
    }
  }

  async function saveCloseToTray(v: boolean) {
    setErr("");
    setMsg("");
    try {
      await desktopSetCloseToTray(v);
      setCloseToTray(v);
      setMsg(v ? "关窗将到托盘" : "关窗将退出应用");
    } catch (e) {
      setErr((e as Error).message);
    }
  }

  return (
    <div className="w13-page">
      <p className="w13-eyebrow">桌面设置</p>
      <h1 className="w13-title">关窗、托盘与启动偏好</h1>
      <p className="w13-lede">对齐 Wave13 mocks · Tabs · 关窗到托盘 · 听音室主题。</p>
      {msg ? <div className="w13-banner ok">{msg}</div> : null}
      {err ? <div className="w13-banner err">{err}</div> : null}

      <div style={{ display: "flex", gap: 4, borderBottom: "1px solid var(--line)", marginBottom: 14 }}>
        {(
          [
            ["win", "窗口与托盘"],
            ["off", "离线"],
            ["about", "关于"],
          ] as const
        ).map(([id, lab]) => (
          <button
            key={id}
            type="button"
            className="w13-btn ghost"
            style={{
              border: 0,
              borderRadius: 0,
              borderBottom: tab === id ? "2px solid var(--accent)" : "2px solid transparent",
              color: tab === id ? "var(--text)" : "var(--text-dim)",
              fontWeight: tab === id ? 600 : 500,
            }}
            onClick={() => setTab(id)}
          >
            {lab}
          </button>
        ))}
      </div>

      {tab === "win" ? (
        <div className="w13-card" data-testid="desktop-settings">
          <h2>窗口与托盘</h2>
          <div className="w13-switch" data-testid="desktop-close-to-tray-row">
            <div>
              <strong>关闭窗口到托盘</strong>
              <p className="sub">关窗隐藏主窗，保留进程</p>
            </div>
            <input
              type="checkbox"
              data-testid="desktop-close-to-tray"
              checked={closeToTray}
              onChange={(e) => void saveCloseToTray(e.target.checked)}
            />
          </div>
          <div className="w13-switch">
            <div>
              <strong>听音室外观（studio-dark）</strong>
              <p className="sub">Wave13 默认暖墨琥珀</p>
            </div>
            <button
              type="button"
              className="w13-btn"
              data-testid="theme-studio-dark"
              onClick={() => void saveTheme("studio-dark")}
              style={{ borderColor: listenTheme === "studio-dark" ? "var(--accent)" : undefined }}
            >
              听音室
            </button>
          </div>
          <div className="w13-switch">
            <div>
              <strong>listen-glow</strong>
              <p className="sub">青绿听歌主题</p>
            </div>
            <button
              type="button"
              className="w13-btn"
              data-testid="theme-listen-glow"
              onClick={() => void saveTheme("listen-glow")}
              style={{ borderColor: listenTheme === "listen-glow" ? "var(--accent)" : undefined }}
            >
              Glow
            </button>
          </div>
          <p className="sub" data-testid="listen-theme-current" style={{ marginTop: 8 }}>
            当前 · {listenTheme === "studio-dark" ? "听音室" : listenTheme}
          </p>
        </div>
      ) : null}

      {tab === "off" ? (
        <div className="w13-card">
          <h2>离线配额</h2>
          <div className="w13-switch" style={{ borderTop: 0, paddingTop: 0 }}>
            <div>
              <strong>默认配额上限</strong>
              <p className="sub">满额策略：拒绝新缓存 · OFFLINE_QUOTA_EXCEEDED</p>
            </div>
            <span className="w13-mono">2.00 GB</span>
          </div>
          <div className="w13-actions">
            <Link className="w13-btn primary" to="/offline" style={{ display: "inline-grid", placeItems: "center", textDecoration: "none" }}>
              打开缓存管理
            </Link>
          </div>
        </div>
      ) : null}

      {tab === "about" ? (
        <div className="w13-card" data-testid="about-panel">
          <h2>关于</h2>
          {about ? (
            <>
              <p>
                {about.name}{" "}
                <span className="w13-badge ok" data-testid="about-version">
                  {about.version}
                </span>
              </p>
              {about.build ? (
                <p className="sub" data-testid="about-build">
                  build · <code>{about.build}</code>
                </p>
              ) : null}
              <p className="sub">{about.commercial_notice}</p>
              <p className="sub">{about.repro_notice}</p>
            </>
          ) : null}
        </div>
      ) : null}

      <div className="w13-card" style={{ marginTop: 12 }} data-testid="export-settings">
        <h2>导出与试听</h2>
        <label className="sub">默认导出</label>
        <select
          value={format}
          data-testid="export-format"
          onChange={(e) => setFormat(e.target.value)}
          style={{
            display: "block",
            margin: "6px 0 12px",
            padding: "10px 12px",
            background: "var(--bg-2)",
            color: "var(--text)",
            border: "1px solid var(--line)",
            borderRadius: 8,
          }}
        >
          <option value="wav_mp3">WAV + MP3</option>
          <option value="wav_flac">WAV + FLAC</option>
          <option value="wav">仅 WAV</option>
          <option value="mp3">仅 MP3</option>
          <option value="flac">仅 FLAC</option>
        </select>
        <label className="sub">MP3 码率</label>
        <select
          value={bitrate}
          data-testid="export-bitrate"
          onChange={(e) => setBitrate(e.target.value)}
          style={{
            display: "block",
            margin: "6px 0 12px",
            padding: "10px 12px",
            background: "var(--bg-2)",
            color: "var(--text)",
            border: "1px solid var(--line)",
            borderRadius: 8,
          }}
        >
          <option value="192k">192k</option>
          <option value="320k">320k</option>
        </select>
        <label className="sub">试听音量 {volume}</label>
        <input
          type="range"
          min={0}
          max={100}
          value={volume}
          onChange={(e) => setVolume(Number(e.target.value))}
          style={{ width: "100%", marginBottom: 12 }}
        />
        <div className="w13-actions">
          <button
            type="button"
            className="w13-btn primary"
            data-testid="export-settings-save"
            onClick={() =>
              void putSettings({ export_format: format, export_bitrate: bitrate, volume })
                .then(() => setMsg("已保存"))
                .catch((e: Error) => setErr(e.message))
            }
          >
            保存
          </button>
        </div>
      </div>
    </div>
  );
}
