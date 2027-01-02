use crate::models::{now_iso, short_id, Note, Store, Task};
use crate::store::{save_store, touch_and_write_backup, AppState};
use crate::theme::resolve_theme;
use crate::window::{apply_panel_geometry, apply_pill_geometry, clamp_top_y};
use chrono::{Duration, Local};
use tauri::{AppHandle, Emitter, Manager, State};

#[tauri::command]
pub fn get_store(state: State<'_, AppState>) -> Result<Store, String> {
    let store = state.store.lock().map_err(|e| e.to_string())?;
    Ok(store.clone())
}

#[tauri::command]
pub fn get_effective_theme(state: State<'_, AppState>) -> Result<String, String> {
    let store = state.store.lock().map_err(|e| e.to_string())?;
    Ok(resolve_theme(&store.settings.theme).to_string())
}

#[tauri::command]
pub fn save_store_cmd(
    app: AppHandle,
    state: State<'_, AppState>,
    next_store: Store,
) -> Result<(), String> {
    {
        let mut guard = state.store.lock().map_err(|e| e.to_string())?;
        *guard = next_store;
        save_store(&guard, true)?;
    }
    let _ = app.emit("store-updated", ());
    Ok(())
}

#[tauri::command]
pub fn add_note(
    app: AppHandle,
    state: State<'_, AppState>,
    title: String,
    text: String,
    priority: String,
) -> Result<Store, String> {
    let snapshot = {
        let mut store = state.store.lock().map_err(|e| e.to_string())?;
        store.notes.insert(
            0,
            Note {
                id: short_id(),
                title: title.trim().to_string(),
                text: text.trim().to_string(),
                priority,
                pinned: false,
                created_at: now_iso(),
            },
        );
        save_store(&store, true)?;
        store.clone()
    };
    let _ = app.emit("store-updated", ());
    Ok(snapshot)
}

#[tauri::command]
pub fn add_task(
    app: AppHandle,
    state: State<'_, AppState>,
    text: String,
    priority: String,
    due_at: Option<String>,
) -> Result<Store, String> {
    let snapshot = {
        let mut store = state.store.lock().map_err(|e| e.to_string())?;
        store.tasks.insert(
            0,
            Task {
                id: short_id(),
                text: text.trim().to_string(),
                priority,
                pinned: false,
                due_at,
                reminded: false,
                created_at: now_iso(),
                completed: false,
                completed_at: None,
            },
        );
        save_store(&store, true)?;
        store.clone()
    };
    let _ = app.emit("store-updated", ());
    Ok(snapshot)
}

#[tauri::command]
pub fn set_expanded(
    app: AppHandle,
    state: State<'_, AppState>,
    expanded: bool,
) -> Result<(), String> {
    let (top_y, pinned) = {
        let mut exp = state.expanded.lock().map_err(|e| e.to_string())?;
        *exp = expanded;
        let store = state.store.lock().map_err(|e| e.to_string())?;
        (store.settings.top_y, store.settings.pinned)
    };
    if expanded {
        apply_panel_geometry(&app, top_y, pinned)?;
    } else {
        apply_pill_geometry(&app, top_y, pinned)?;
    }
    let _ = app.emit_to("main", "expanded-changed", expanded);
    Ok(())
}

#[tauri::command]
pub fn set_dialog_open(state: State<'_, AppState>, open: bool) -> Result<(), String> {
    let mut guard = state.dialog_open.lock().map_err(|e| e.to_string())?;
    *guard = open;
    Ok(())
}

#[tauri::command]
pub fn set_top_y(
    app: AppHandle,
    state: State<'_, AppState>,
    top_y: f64,
    persist: bool,
) -> Result<f64, String> {
    let main = app
        .get_webview_window("main")
        .ok_or_else(|| "Main window not found".to_string())?;
    let clamped = clamp_top_y(&main, top_y);
    let (pinned, expanded) = {
        let mut store = state.store.lock().map_err(|e| e.to_string())?;
        store.settings.top_y = clamped;
        if persist {
            save_store(&store, false)?;
        }
        let exp = *state.expanded.lock().map_err(|e| e.to_string())?;
        (store.settings.pinned, exp)
    };
    if !expanded {
        apply_pill_geometry(&app, clamped, pinned)?;
    }
    Ok(clamped)
}

#[tauri::command]
pub fn set_pinned(
    app: AppHandle,
    state: State<'_, AppState>,
    pinned: bool,
) -> Result<(), String> {
    {
        let mut store = state.store.lock().map_err(|e| e.to_string())?;
        store.settings.pinned = pinned;
        save_store(&store, true)?;
    }
    if let Some(main) = app.get_webview_window("main") {
        let _ = main.set_always_on_top(pinned);
    }
    Ok(())
}

#[tauri::command]
pub fn set_backup_dir(state: State<'_, AppState>, backup_dir: String) -> Result<Store, String> {
    let mut store = state.store.lock().map_err(|e| e.to_string())?;
    store.settings.backup_dir = backup_dir.trim().to_string();
    if !store.settings.backup_dir.is_empty() {
        let _ = touch_and_write_backup(&mut store)?;
    } else {
        save_store(&store, false)?;
    }
    Ok(store.clone())
}

#[tauri::command]
pub fn run_backup_now(state: State<'_, AppState>) -> Result<Store, String> {
    let mut store = state.store.lock().map_err(|e| e.to_string())?;
    let ok = touch_and_write_backup(&mut store)?;
    if !ok {
        return Err("Backup folder is missing or not writable.".to_string());
    }
    Ok(store.clone())
}

#[tauri::command]
pub fn reminder_action(
    app: AppHandle,
    state: State<'_, AppState>,
    task_id: String,
    action: String,
) -> Result<(), String> {
    {
        let mut store = state.store.lock().map_err(|e| e.to_string())?;
        if let Some(task) = store.tasks.iter_mut().find(|t| t.id == task_id) {
            match action.as_str() {
                "done" => {
                    task.completed = true;
                    task.completed_at = Some(now_iso());
                    task.reminded = true;
                }
                "snooze15" => {
                    let next = (Local::now() + Duration::minutes(15))
                        .format("%Y-%m-%dT%H:%M:%S")
                        .to_string();
                    task.due_at = Some(next);
                    task.reminded = false;
                }
                _ => {
                    task.reminded = true;
                }
            }
            save_store(&store, true)?;
        }
    }
    if let Some(win) = app.get_webview_window("reminder") {
        let _ = win.hide();
    }
    let _ = app.emit("store-updated", ());
    Ok(())
}
