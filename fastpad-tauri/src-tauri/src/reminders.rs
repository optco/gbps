use crate::models::ReminderPayload;
use crate::store::{save_store, AppState};
use crate::window::position_reminder_window;
use chrono::{Local, NaiveDateTime};
use std::time::Duration;
use tauri::{AppHandle, Emitter, Manager};

pub fn start_reminder_loop(app: AppHandle) {
    std::thread::spawn(move || loop {
        std::thread::sleep(Duration::from_secs(20));
        check_due_tasks(&app);
    });
}

fn check_due_tasks(app: &AppHandle) {
    let state = app.state::<AppState>();
    let now = Local::now().naive_local();

    let (due_payload, top_y) = {
        let mut store = match state.store.lock() {
            Ok(g) => g,
            Err(_) => return,
        };
        let mut found: Option<ReminderPayload> = None;
        let mut dirty = false;

        for task in store.tasks.iter_mut() {
            if task.completed || task.reminded {
                continue;
            }
            let Some(ref due_str) = task.due_at else {
                continue;
            };
            let parsed = NaiveDateTime::parse_from_str(due_str, "%Y-%m-%dT%H:%M:%S")
                .or_else(|_| NaiveDateTime::parse_from_str(due_str, "%Y-%m-%dT%H:%M"));
            if let Ok(due_dt) = parsed {
                if due_dt <= now {
                    task.reminded = true;
                    dirty = true;
                    found = Some(ReminderPayload {
                        task_id: task.id.clone(),
                        text: task.text.clone(),
                        due_at: due_str.clone(),
                        priority: task.priority.clone(),
                    });
                    break;
                }
            }
        }

        if dirty {
            let _ = save_store(&store, true);
        }
        (found, store.settings.top_y)
    };

    if let Some(payload) = due_payload {
        let _ = app.emit("store-updated", ());
        let _ = app.emit_to("reminder", "reminder-show", &payload);
        let _ = position_reminder_window(app, top_y);
    }
}
