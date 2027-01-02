use chrono::{Duration, Local, Timelike};
use serde::{Deserialize, Serialize};
use std::collections::HashMap;
use uuid::Uuid;

pub const PILL_W: f64 = 88.0;
pub const PILL_H: f64 = 48.0;
pub const PILL_TUCK: f64 = 10.0;
pub const PANEL_W: f64 = 378.0;
pub const PANEL_H: f64 = 564.0;
pub const REMINDER_W: f64 = 324.0;
pub const REMINDER_H: f64 = 152.0;
pub const DEFAULT_TOP_Y: f64 = 28.0;
pub const BACKUP_FILENAME: &str = "fastpad-backup.json";

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(default)]
pub struct Store {
    pub settings: Settings,
    pub notes: Vec<Note>,
    pub tasks: Vec<Task>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(default)]
pub struct Settings {
    pub top_y: f64,
    pub pinned: bool,
    pub active_tab: String,
    pub theme: String,
    pub completed_collapsed: HashMap<String, bool>,
    pub backup_dir: String,
    pub last_backup_at: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(default)]
pub struct Note {
    pub id: String,
    pub title: String,
    pub text: String,
    pub priority: String,
    pub pinned: bool,
    pub created_at: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(default)]
pub struct Task {
    pub id: String,
    pub text: String,
    pub priority: String,
    pub pinned: bool,
    pub due_at: Option<String>,
    pub reminded: bool,
    pub created_at: String,
    pub completed: bool,
    pub completed_at: Option<String>,
}

#[derive(Debug, Clone, Serialize)]
pub struct ReminderPayload {
    pub task_id: String,
    pub text: String,
    pub due_at: String,
    pub priority: String,
}

pub fn now_iso() -> String {
    Local::now().format("%Y-%m-%dT%H:%M:%S").to_string()
}

pub fn short_id() -> String {
    Uuid::new_v4().simple().to_string().chars().take(10).collect()
}

impl Default for Settings {
    fn default() -> Self {
        let mut completed_collapsed = HashMap::new();
        completed_collapsed.insert("notes".to_string(), false);
        completed_collapsed.insert("tasks".to_string(), false);
        Self {
            top_y: DEFAULT_TOP_Y,
            pinned: false,
            active_tab: "tasks".to_string(),
            theme: "system".to_string(),
            completed_collapsed,
            backup_dir: String::new(),
            last_backup_at: None,
        }
    }
}

impl Default for Note {
    fn default() -> Self {
        Self {
            id: short_id(),
            title: String::new(),
            text: String::new(),
            priority: "medium".to_string(),
            pinned: false,
            created_at: now_iso(),
        }
    }
}

impl Default for Task {
    fn default() -> Self {
        Self {
            id: short_id(),
            text: String::new(),
            priority: "medium".to_string(),
            pinned: false,
            due_at: None,
            reminded: false,
            created_at: now_iso(),
            completed: false,
            completed_at: None,
        }
    }
}

impl Default for Store {
    fn default() -> Self {
        let ts = now_iso();
        let due_soon = (Local::now() + Duration::hours(2))
            .with_minute(0)
            .and_then(|dt| dt.with_second(0))
            .map(|dt| dt.format("%Y-%m-%dT%H:%M:%S").to_string());

        Self {
            settings: Settings::default(),
            notes: vec![
                Note {
                    id: short_id(),
                    title: "Welcome to Fastpad".to_string(),
                    text: "Notes have no checkbox — hover any card to Copy, Pin to top, or delete."
                        .to_string(),
                    priority: "medium".to_string(),
                    pinned: true,
                    created_at: ts.clone(),
                },
                Note {
                    id: short_id(),
                    title: "Local storage".to_string(),
                    text: r"Everything lives locally on your PC inside %APPDATA%\gbps\Fastpad\data.json."
                        .to_string(),
                    priority: "low".to_string(),
                    pinned: false,
                    created_at: ts.clone(),
                },
            ],
            tasks: vec![
                Task {
                    id: short_id(),
                    text: "Click + to add a task with optional due date/time and priority."
                        .to_string(),
                    priority: "high".to_string(),
                    pinned: false,
                    due_at: due_soon,
                    reminded: false,
                    created_at: ts.clone(),
                    completed: false,
                    completed_at: None,
                },
                Task {
                    id: short_id(),
                    text: "Hover any task to reveal Copy, Pin, and Delete actions.".to_string(),
                    priority: "medium".to_string(),
                    pinned: false,
                    due_at: None,
                    reminded: false,
                    created_at: ts.clone(),
                    completed: false,
                    completed_at: None,
                },
                Task {
                    id: short_id(),
                    text: "Check off a task to move it under Completed with a timestamp."
                        .to_string(),
                    priority: "low".to_string(),
                    pinned: false,
                    due_at: None,
                    reminded: false,
                    created_at: ts.clone(),
                    completed: true,
                    completed_at: Some(ts),
                },
            ],
        }
    }
}
