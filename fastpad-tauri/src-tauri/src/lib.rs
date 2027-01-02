mod commands;
mod models;
mod reminders;
mod store;
mod theme;
mod window;

use std::sync::Mutex;
use store::{load_store, AppState};
use tauri::{Manager, WindowEvent};
use window::apply_pill_geometry;

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    let initial_store = load_store();
    let initial_top_y = initial_store.settings.top_y;
    let initial_pinned = initial_store.settings.pinned;

    tauri::Builder::default()
        .plugin(tauri_plugin_single_instance::init(|app, _args, _cwd| {
            if let Some(main) = app.get_webview_window("main") {
                let _ = main.show();
                let _ = main.set_focus();
            }
        }))
        .plugin(tauri_plugin_autostart::init(
            tauri_plugin_autostart::MacosLauncher::LaunchAgent,
            None,
        ))
        .plugin(tauri_plugin_clipboard_manager::init())
        .plugin(tauri_plugin_dialog::init())
        .plugin(tauri_plugin_opener::init())
        .manage(AppState {
            store: Mutex::new(initial_store),
            expanded: Mutex::new(false),
            dialog_open: Mutex::new(false),
        })
        .setup(move |app| {
            let handle = app.handle().clone();
            let _ = apply_pill_geometry(&handle, initial_top_y, initial_pinned);
            reminders::start_reminder_loop(handle);
            Ok(())
        })
        .on_window_event(|win, event| {
            if win.label() == "main" {
                if let WindowEvent::Focused(false) = event {
                    let app = win.app_handle();
                    let state = app.state::<AppState>();
                    let should_collapse = {
                        let exp = state.expanded.lock().map(|g| *g).unwrap_or(false);
                        let dlg = state.dialog_open.lock().map(|g| *g).unwrap_or(false);
                        let pinned = state
                            .store
                            .lock()
                            .map(|g| g.settings.pinned)
                            .unwrap_or(false);
                        exp && !dlg && !pinned
                    };
                    if should_collapse {
                        if let Ok(mut exp) = state.expanded.lock() {
                            *exp = false;
                        }
                        if let Ok(store) = state.store.lock() {
                            let _ = apply_pill_geometry(
                                app,
                                store.settings.top_y,
                                store.settings.pinned,
                            );
                        }
                        let _ = tauri::Emitter::emit_to(app, "main", "expanded-changed", false);
                    }
                }
            }
        })
        .invoke_handler(tauri::generate_handler![
            commands::get_store,
            commands::get_effective_theme,
            commands::save_store_cmd,
            commands::add_note,
            commands::add_task,
            commands::set_expanded,
            commands::set_dialog_open,
            commands::set_top_y,
            commands::set_pinned,
            commands::set_backup_dir,
            commands::run_backup_now,
            commands::reminder_action,
        ])
        .run(tauri::generate_context!())
        .expect("error while running Fastpad");
}
