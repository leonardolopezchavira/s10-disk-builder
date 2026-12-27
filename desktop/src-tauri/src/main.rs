// Desktop shell for the S-10 Disk Builder. It shows app/index.html (the same file as the web
// version) in a native macOS window that uses the WebKit engine of the system.
// The page saves files through the `save_download` command, which writes them to ~/Downloads.
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use std::path::{Path, PathBuf};
use tauri::ipc::{InvokeBody, Request};
use tauri::menu::{MenuBuilder, MenuItemBuilder, SubmenuBuilder};
use tauri::Manager;

const GITHUB: &str = "https://github.com/leonardolopezchavira/s10-disk-builder";
const NOTES: &str = "https://github.com/leonardolopezchavira/s10-disk-builder/blob/main/docs/disk-builder.md";

/// Decodes the percent-encoded file name that the page sends in the `x-name` header.
fn percent_decode(s: &str) -> String {
    let b = s.as_bytes();
    let mut out = Vec::with_capacity(b.len());
    let mut i = 0;
    while i < b.len() {
        if b[i] == b'%' && i + 2 < b.len() {
            if let Ok(v) = u8::from_str_radix(&s[i + 1..i + 3], 16) {
                out.push(v);
                i += 3;
                continue;
            }
        }
        out.push(b[i]);
        i += 1;
    }
    String::from_utf8_lossy(&out).into_owned()
}

/// Keeps only a plain file name: no folders, no characters that macOS Finder rejects.
fn safe_name(name: &str) -> String {
    let base = name.rsplit(|c| c == '/' || c == '\\').next().unwrap_or("");
    let clean: String = base
        .chars()
        .map(|c| if c == ':' || c.is_control() { '_' } else { c })
        .collect();
    let clean = clean.trim().trim_start_matches('.').to_string();
    if clean.is_empty() { "download".into() } else { clean }
}

/// "DSKA0000.QD" -> "DSKA0000 (1).QD" etc., when the name is already in use.
fn unique_path(dir: &Path, name: &str) -> PathBuf {
    let p = dir.join(name);
    if !p.exists() {
        return p;
    }
    let (stem, ext) = match name.rfind('.') {
        Some(i) if i > 0 => (&name[..i], &name[i..]),
        _ => (name, ""),
    };
    (1..)
        .map(|n| dir.join(format!("{stem} ({n}){ext}")))
        .find(|p| !p.exists())
        .unwrap()
}

/// The Downloads folder (~/Downloads if the system does not name one).
fn downloads(app: &tauri::AppHandle) -> Result<PathBuf, String> {
    app.path()
        .download_dir()
        .or_else(|_| app.path().home_dir().map(|h| h.join("Downloads")))
        .map_err(|e| e.to_string())
}

#[tauri::command]
fn save_download(app: tauri::AppHandle, request: Request<'_>) -> Result<String, String> {
    let InvokeBody::Raw(data) = request.body() else {
        return Err("no file data".into());
    };
    let name = request
        .headers()
        .get("x-name")
        .and_then(|v| v.to_str().ok())
        .map(percent_decode)
        .unwrap_or_else(|| "download".into());
    let dir = downloads(&app)?;
    std::fs::create_dir_all(&dir).map_err(|e| e.to_string())?;
    let path = unique_path(&dir, &safe_name(&name));
    std::fs::write(&path, data).map_err(|e| format!("{}: {e}", path.display()))?;
    Ok(path.to_string_lossy().into_owned())
}

/// Opens a URL or a folder with the default app, or shows a file in Finder.
fn open_with_system(target: &str, reveal: bool) {
    #[cfg(target_os = "macos")]
    let mut cmd = {
        let mut c = std::process::Command::new("open");
        if reveal { c.arg("-R"); }
        c
    };
    #[cfg(not(target_os = "macos"))]
    let mut cmd = {
        let _ = reveal;
        std::process::Command::new("xdg-open")
    };
    let _ = cmd.arg(target).spawn();
}

#[tauri::command]
fn reveal_download(path: String) {
    open_with_system(&path, true);
}

fn main() {
    tauri::Builder::default()
        .invoke_handler(tauri::generate_handler![save_download, reveal_download])
        .setup(|app| {
            let h = app.handle();
            let app_menu = SubmenuBuilder::new(h, "S-10 Disk Builder")
                .about(None)
                .separator()
                .services()
                .separator()
                .hide()
                .hide_others()
                .show_all()
                .separator()
                .quit()
                .build()?;
            let file = SubmenuBuilder::new(h, "File").close_window().build()?;
            let edit = SubmenuBuilder::new(h, "Edit")
                .undo()
                .redo()
                .separator()
                .cut()
                .copy()
                .paste()
                .select_all()
                .build()?;
            let view = SubmenuBuilder::new(h, "View").fullscreen().build()?;
            let window = SubmenuBuilder::new(h, "Window").minimize().maximize().build()?;
            let help = SubmenuBuilder::new(h, "Help")
                .item(&MenuItemBuilder::with_id("downloads", "Show Downloads Folder").build(h)?)
                .separator()
                .item(&MenuItemBuilder::with_id("github", "Project on GitHub").build(h)?)
                .item(&MenuItemBuilder::with_id("notes", "App Notes").build(h)?)
                .build()?;
            let menu = MenuBuilder::new(h)
                .items(&[&app_menu, &file, &edit, &view, &window, &help])
                .build()?;
            app.set_menu(menu)?;
            app.on_menu_event(|app, ev| match ev.id().as_ref() {
                "downloads" => {
                    if let Ok(d) = downloads(app) {
                        open_with_system(&d.to_string_lossy(), false);
                    }
                }
                "github" => open_with_system(GITHUB, false),
                "notes" => open_with_system(NOTES, false),
                _ => {}
            });
            // Debug builds only: S10_SELFTEST=<file.js> runs a test script in the window.
            #[cfg(debug_assertions)]
            if let Ok(f) = std::env::var("S10_SELFTEST") {
                if let (Ok(js), Some(w)) = (std::fs::read_to_string(f), app.get_webview_window("main")) {
                    std::thread::spawn(move || {
                        std::thread::sleep(std::time::Duration::from_secs(3));
                        let _ = w.eval(&js);
                    });
                }
            }
            Ok(())
        })
        .run(tauri::generate_context!())
        .expect("error while running the S-10 Disk Builder");
}
