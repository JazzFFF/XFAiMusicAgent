import { NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import { setToken } from "../api/client";
import { MiniPlayer } from "./MiniPlayer";
import "./AppShell.css";

type NavItem = { to: string; label: string; ico: string };

const workspaceNav: NavItem[] = [
  { to: "/projects", label: "工程", ico: "曲" },
  { to: "/lexicon", label: "词库", ico: "库" },
  { to: "/members", label: "成员", ico: "员" },
];

const createNav: NavItem[] = [
  { to: "/studio", label: "制作台", ico: "台" },
  { to: "/library", label: "音乐", ico: "听" },
  { to: "/offline", label: "离线缓存", ico: "缓" },
  { to: "/playlists", label: "歌单", ico: "单" },
  { to: "/now-playing", label: "正在播放", ico: "播" },
  { to: "/generate", label: "生成", ico: "生" },
  { to: "/create", label: "创作", ico: "创" },
  { to: "/lyrics", label: "歌词", ico: "词" },
  { to: "/suggest", label: "乐理", ico: "理" },
  { to: "/versions", label: "版本", ico: "版" },
  { to: "/export", label: "导出", ico: "出" },
];

const systemNav: NavItem[] = [
  { to: "/models", label: "模型", ico: "模" },
  { to: "/settings", label: "设置", ico: "设" },
];

const CRUMB: Record<string, string> = {
  "/projects": "工程",
  "/lexicon": "词库",
  "/members": "成员",
  "/studio": "制作台",
  "/library": "音乐",
  "/offline": "离线缓存",
  "/playlists": "歌单",
  "/now-playing": "正在播放",
  "/generate": "生成",
  "/create": "创作",
  "/lyrics": "歌词",
  "/suggest": "乐理",
  "/versions": "版本",
  "/export": "导出",
  "/models": "模型",
  "/settings": "设置",
  "/conflict": "同步冲突",
};

function NavGroup({ title, items }: { title: string; items: NavItem[] }) {
  return (
    <div className="nav-group">
      <div className="nav-group-title">{title}</div>
      {items.map((item) => (
        <NavLink
          key={item.to}
          to={item.to}
          className={({ isActive }) =>
            isActive ? "nav-item active" : "nav-item"
          }
        >
          <span className="ico">{item.ico}</span>
          {item.label}
        </NavLink>
      ))}
    </div>
  );
}

export function AppShell() {
  const nav = useNavigate();
  const loc = useLocation();
  const path = loc.pathname.split("?")[0];
  const crumb =
    CRUMB[path] ||
    (path.startsWith("/playlists/")
      ? "歌单"
      : path.startsWith("/generate")
        ? "生成"
        : path.replace(/^\//, "") || "工程");

  return (
    <div className="app-shell">
      <aside className="nav">
        <div className="brand">
          XF<span>Ai</span>Music
        </div>
        <div className="ws-chip">
          <span className="label">工作区</span>
          <span className="name">星火工作室</span>
        </div>
        <NavGroup title="工作区" items={workspaceNav} />
        <NavGroup title="创作" items={createNav} />
        <NavGroup title="系统" items={systemNav} />
        <NavGroup
          title="工具"
          items={[{ to: "/conflict", label: "同步冲突", ico: "冲" }]}
        />
      </aside>
      <div className="main">
        <header className="topbar">
          <div className="crumb">
            星火工作室 / <strong>{crumb}</strong>
          </div>
          <div className="spacer" />
          <span className="tag ok">已连接 API</span>
          <button
            type="button"
            className="btn"
            onClick={() => {
              setToken(null);
              nav("/login");
            }}
          >
            退出
          </button>
        </header>
        <div className="content">
          <Outlet />
          <MiniPlayer />
        </div>
      </div>
    </div>
  );
}
