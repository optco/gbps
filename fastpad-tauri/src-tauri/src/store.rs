use crate::models::{now_iso, Store, BACKUP_FILENAME};
use chrono::Local;
use std::fs;
use std::path::{Path, PathBuf};
use std::sync::Mutex;

pub struct AppState {
    pub store: Mutex<Store>,
    pub expanded: Mutex<bool>,
    pub dialog_open: Mutex<bool>,
}

pub fn get_data_dir() -> PathBuf {
    #[cfg(target_os = "windows")]
    {
        if let Ok(appdata) = std::env::var("APPDATA") {
            return PathBuf::from(appdata).join("gbps").join("Fastpad");
        }
    }
    if let Ok(home) = std::env::var("HOME") {
        return PathBuf::from(home).join(".config").join("gbps").join("Fastpad");
    }
    PathBuf::from(".").join("Fastpad")
}

pub fn get_data_file() -> PathBuf {
    get_data_dir().join("data.json")
}

fn atomic_write_json(folder: &Path, target: &Path, store: &Store, prefix: &str) -> Result<(), String> {
    fs::create_dir_all(folder).map_err(|e| format!("Failed to create directory: {e}"))?;
    let json = serde_json::to_string_pretty(store)
        .map_err(|e| format!("Failed to serialize store: {e}"))?;
    let tmp_name = format!("{prefix}{}.tmp", std::process::id());
    let tmp_path = folder.join(tmp_name);
    fs::write(&tmp_path, json.as_bytes()).map_err(|e| format!("Failed to write temp file: {e}"))?;
    fs::rename(&tmp_path, target).map_err(|e| {
        let _ = fs::remove_file(&tmp_path);
        format!("Failed to replace target file: {e}")
    })?;
    Ok(())
}

pub fn load_store() -> Store {
    let path = get_data_file();
    if !path.exists() {
        let initial = Store::default();
        let _ = save_store(&initial, false);
        return initial;
    }

    match fs::read_to_string(&path).and_then(|s| {
        serde_json::from_str::<Store>(&s)
            .map_err(|e| std::io::Error::new(std::io::ErrorKind::InvalidData, e))
    }) {
        Ok(mut store) => {
            store
                .settings
                .completed_collapsed
                .entry("notes".to_string())
                .or_insert(false);
            store
                .settings
                .completed_collapsed
                .entry("tasks".to_string())
                .or_insert(false);
            if store.settings.active_tab != "notes" && store.settings.active_tab != "tasks" {
                store.settings.active_tab = "tasks".to_string();
            }
            if !matches!(store.settings.theme.as_str(), "system" | "light" | "dark") {
                store.settings.theme = "system".to_string();
            }
            store
        }
        Err(_) => {
            // Preserve unreadable data.json before resetting
            let stamp = Local::now().format("%Y%m%d%H%M%S").to_string();
            let backup_name = format!("data.backup-{stamp}.json");
            let backup_path = path.with_file_name(backup_name);
            let _ = fs::rename(&path, backup_path);
            let fresh = Store::default();
            let _ = save_store(&fresh, false);
            fresh
        }
    }
}

pub fn write_backup_copy(store: &Store) -> bool {
    let dir_str = store.settings.backup_dir.trim();
    if dir_str.is_empty() {
        return false;
    }
    let folder = PathBuf::from(dir_str);
    if !folder.exists() || !folder.is_dir() {
        return false;
    }
    let target = folder.join(BACKUP_FILENAME);
    atomic_write_json(&folder, &target, store, "fastpad_bak_").is_ok()
}

pub fn save_store(store: &Store, sync_backup: bool) -> Result<(), String> {
    let dir = get_data_dir();
    let target = get_data_file();
    atomic_write_json(&dir, &target, store, "fastpad_")?;
    if sync_backup && !store.settings.backup_dir.trim().is_empty() {
        let _ = write_backup_copy(store);
    }
    Ok(())
}

pub fn touch_and_write_backup(store: &mut Store) -> Result<bool, String> {
    let ok = write_backup_copy(store);
    if ok {
        store.settings.last_backup_at = Some(now_iso());
        let _ = save_store(store, false);
    }
    Ok(ok)
}
