/** Desktop shell bridge (Tauri) + browser fallback for S3-Auto UI. */

export type DesktopStatus = {
  api_ok: boolean;
  api_url: string;
  close_to_tray: boolean;
};

const LS_PREFS = "xf_desktop_close_to_tray";
const FORCE_FAIL = "xf_desktop_force_api_fail";

export function isTauriShell(): boolean {
  return typeof window !== "undefined" && "__TAURI_INTERNALS__" in window;
}

function readCloseToTrayLocal(): boolean {
  const v = localStorage.getItem(LS_PREFS);
  if (v === null) return true;
  return v === "1" || v === "true";
}

function writeCloseToTrayLocal(v: boolean) {
  localStorage.setItem(LS_PREFS, v ? "1" : "0");
}

async function invokeTauri<T>(cmd: string, args?: Record<string, unknown>): Promise<T> {
  const mod = await import("@tauri-apps/api/core");
  return mod.invoke<T>(cmd, args);
}

export async function desktopGetStatus(): Promise<DesktopStatus> {
  if (isTauriShell()) {
    return invokeTauri<DesktopStatus>("desktop_get_status");
  }
  const forceFail = localStorage.getItem(FORCE_FAIL) === "1";
  let api_ok = !forceFail;
  if (!forceFail) {
    try {
      const base = (import.meta as ImportMeta & { env?: { VITE_API_BASE?: string } }).env
        ?.VITE_API_BASE;
      const url = base ? `${base.replace(/\/$/, "")}/about` : "/about";
      const r = await fetch(url, { method: "GET" });
      api_ok = r.ok;
    } catch {
      api_ok = false;
    }
  }
  return {
    api_ok,
    api_url: "http://127.0.0.1:18082",
    close_to_tray: readCloseToTrayLocal(),
  };
}

export async function desktopSetCloseToTray(close_to_tray: boolean): Promise<void> {
  writeCloseToTrayLocal(close_to_tray);
  if (isTauriShell()) {
    await invokeTauri("desktop_set_prefs", { prefs: { close_to_tray } });
  }
}

export async function desktopEmitMedia(type: "playpause" | "next" | "prev"): Promise<void> {
  if (isTauriShell()) {
    await invokeTauri("desktop_emit_media", { media_type: type });
  } else {
    window.dispatchEvent(new CustomEvent("desktop_media_event", { detail: { type } }));
  }
}

/** Subscribe to shell media events (Tauri emit or browser CustomEvent). */
export async function onDesktopMediaEvent(
  handler: (type: string) => void,
): Promise<() => void> {
  if (isTauriShell()) {
    const { listen } = await import("@tauri-apps/api/event");
    const un = await listen<{ type: string }>("desktop_media_event", (e) => {
      handler(e.payload?.type || "");
    });
    return () => {
      void un();
    };
  }
  const fn = (ev: Event) => {
    const d = (ev as CustomEvent<{ type: string }>).detail;
    handler(d?.type || "");
  };
  window.addEventListener("desktop_media_event", fn);
  return () => window.removeEventListener("desktop_media_event", fn);
}
