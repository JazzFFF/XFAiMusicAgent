use serde::{Deserialize, Serialize};
use std::fs;
use std::path::PathBuf;
use std::sync::Mutex;
use tauri::{
    menu::{Menu, MenuItem},
    tray::{MouseButton, MouseButtonState, TrayIconBuilder, TrayIconEvent},
    AppHandle, Emitter, Manager, RunEvent, State,
};

const MAIN_WINDOW_LABEL: &str = "main";
const API_BASE: &str = "http://127.0.0.1:18082";
const PREFS_FILE: &str = "desktop-prefs.json";

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
struct DesktopPrefs {
    #[serde(default = "default_close_to_tray")]
    close_to_tray: bool,
}

fn default_close_to_tray() -> bool {
    true
}

impl Default for DesktopPrefs {
    fn default() -> Self {
        Self {
            close_to_tray: true,
        }
    }
}

#[derive(Debug, Clone, Serialize)]
#[serde(rename_all = "snake_case")]
struct DesktopStatus {
    api_ok: bool,
    api_url: String,
    close_to_tray: bool,
}

#[derive(Debug, Clone, Deserialize)]
#[serde(rename_all = "snake_case")]
struct SetPrefsRequest {
    close_to_tray: bool,
}

#[derive(Debug, Clone, Serialize)]
#[serde(rename_all = "snake_case")]
struct MediaEventPayload {
    r#type: String,
}

struct AppState {
    prefs: Mutex<DesktopPrefs>,
    prefs_path: PathBuf,
}

fn prefs_path(app: &AppHandle) -> tauri::Result<PathBuf> {
    let dir = app.path().app_data_dir()?;
    fs::create_dir_all(&dir).map_err(std::io::Error::other)?;
    Ok(dir.join(PREFS_FILE))
}

fn load_prefs(path: &PathBuf) -> DesktopPrefs {
    fs::read_to_string(path)
        .ok()
        .and_then(|content| serde_json::from_str(&content).ok())
        .unwrap_or_default()
}

fn save_prefs(path: &PathBuf, prefs: &DesktopPrefs) -> tauri::Result<()> {
    let json = serde_json::to_string_pretty(prefs).map_err(std::io::Error::other)?;
    fs::write(path, json).map_err(std::io::Error::other)?;
    Ok(())
}

fn probe_api() -> bool {
    for path in ["/health", "/about"] {
        let url = format!("{API_BASE}{path}");
        if let Ok(response) = ureq::get(&url).call() {
            if (200..300).contains(&response.status()) {
                return true;
            }
        }
    }
    false
}

fn focus_main_window(app: &AppHandle) {
    if let Some(window) = app.get_webview_window(MAIN_WINDOW_LABEL) {
        let _ = window.show();
        let _ = window.unminimize();
        let _ = window.set_focus();
    }
}

fn emit_media_event(app: &AppHandle, media_type: &str) {
    if let Some(window) = app.get_webview_window(MAIN_WINDOW_LABEL) {
        let _ = window.emit(
            "desktop_media_event",
            MediaEventPayload {
                r#type: media_type.to_string(),
            },
        );
    }
}

#[tauri::command]
fn desktop_get_status(state: State<'_, AppState>) -> DesktopStatus {
    let prefs = state.prefs.lock().expect("prefs lock poisoned").clone();
    DesktopStatus {
        api_ok: probe_api(),
        api_url: API_BASE.to_string(),
        close_to_tray: prefs.close_to_tray,
    }
}

#[tauri::command]
fn desktop_set_prefs(state: State<'_, AppState>, prefs: SetPrefsRequest) -> tauri::Result<()> {
    let mut guard = state.prefs.lock().expect("prefs lock poisoned");
    guard.close_to_tray = prefs.close_to_tray;
    save_prefs(&state.prefs_path, &guard)
}

#[tauri::command]
fn desktop_emit_media(app: AppHandle, media_type: String) -> tauri::Result<()> {
    emit_media_event(&app, &media_type);
    Ok(())
}

fn setup_tray(app: &AppHandle) -> tauri::Result<()> {
    let show_item = MenuItem::with_id(app, "show", "显示主窗口", true, None::<&str>)?;
    let quit_item = MenuItem::with_id(app, "quit", "退出", true, None::<&str>)?;
    let menu = Menu::with_items(app, &[&show_item, &quit_item])?;

    let icon = app
        .default_window_icon()
        .cloned()
        .expect("missing default window icon");

    TrayIconBuilder::with_id("main-tray")
        .icon(icon)
        .menu(&menu)
        .show_menu_on_left_click(false)
        .on_menu_event(|app, event| match event.id().as_ref() {
            "show" => focus_main_window(app),
            "quit" => app.exit(0),
            _ => {}
        })
        .on_tray_icon_event(|tray, event| {
            if let TrayIconEvent::Click {
                button: MouseButton::Left,
                button_state: MouseButtonState::Up,
                ..
            } = event
            {
                focus_main_window(tray.app_handle());
            }
        })
        .build(app)?;

    Ok(())
}

#[cfg(desktop)]
fn register_media_shortcuts(app: &AppHandle) {
    use tauri_plugin_global_shortcut::{Code, GlobalShortcutExt, Shortcut, ShortcutState};

    let bindings = [
        (Code::MediaPlayPause, "playpause"),
        (Code::MediaTrackNext, "next"),
        (Code::MediaTrackPrevious, "prev"),
    ];

    for (code, media_type) in bindings {
        let media_type = media_type.to_string();
        let _ = app.global_shortcut().on_shortcut(Shortcut::new(None, code), move |app, _shortcut, event| {
            if event.state() == ShortcutState::Pressed {
                emit_media_event(app, &media_type);
            }
        });
    }
}

#[cfg(not(desktop))]
fn register_media_shortcuts(_app: &AppHandle) {}

pub fn run() {
    let mut builder = tauri::Builder::default();

    #[cfg(desktop)]
    {
        builder = builder.plugin(tauri_plugin_single_instance::init(|app, _args, _cwd| {
            focus_main_window(app);
        }));
        builder = builder.plugin(tauri_plugin_global_shortcut::Builder::new().build());
    }

    let app = builder
        .setup(|app| {
            let path = prefs_path(&app.handle())?;
            let prefs = load_prefs(&path);
            app.manage(AppState {
                prefs: Mutex::new(prefs),
                prefs_path: path,
            });

            setup_tray(&app.handle())?;
            register_media_shortcuts(&app.handle());

            Ok(())
        })
        .invoke_handler(tauri::generate_handler![
            desktop_get_status,
            desktop_set_prefs,
            desktop_emit_media
        ])
        .on_window_event(|window, event| {
            if let tauri::WindowEvent::CloseRequested { api, .. } = event {
                let app = window.app_handle();
                let close_to_tray = app
                    .state::<AppState>()
                    .prefs
                    .lock()
                    .expect("prefs lock poisoned")
                    .close_to_tray;
                if close_to_tray {
                    let _ = window.hide();
                    api.prevent_close();
                }
            }
        })
        .build(tauri::generate_context!())
        .expect("error while building tauri application");

    app.run(|app_handle, event| {
        if let RunEvent::ExitRequested { api, code, .. } = event {
            if code.is_none() {
                let close_to_tray = app_handle
                    .state::<AppState>()
                    .prefs
                    .lock()
                    .expect("prefs lock poisoned")
                    .close_to_tray;
                if close_to_tray {
                    api.prevent_exit();
                }
            }
        }
    });
}
