/** Apply listen-shell theme (CAP-PLAYER-SKIN). */

export type ListenTheme = "studio-dark" | "listen-glow";

const KEY = "xf_listen_theme";

export function applyListenTheme(theme: string) {
  const id = theme === "listen-glow" ? "listen-glow" : "studio-dark";
  document.documentElement.setAttribute("data-listen-theme", id);
  try {
    localStorage.setItem(KEY, id);
  } catch {
    /* */
  }
}

export function readCachedListenTheme(): ListenTheme {
  try {
    const v = localStorage.getItem(KEY);
    if (v === "listen-glow") return "listen-glow";
  } catch {
    /* */
  }
  return "studio-dark";
}
