use crate::models::{PANEL_H, PANEL_W, PILL_H, PILL_TUCK, PILL_W, REMINDER_H, REMINDER_W};
use tauri::{AppHandle, LogicalPosition, LogicalSize, Manager, WebviewWindow};

fn monitor_logical_bounds(win: &WebviewWindow) -> (f64, f64) {
    if let Ok(Some(monitor)) = win.current_monitor().or_else(|_| win.primary_monitor()) {
        let scale = monitor.scale_factor();
        let size = monitor.size();
        return (size.width as f64 / scale, size.height as f64 / scale);
    }
    (1920.0, 1080.0)
}

pub fn clamp_top_y(win: &WebviewWindow, top_y: f64) -> f64 {
    let (_, sh) = monitor_logical_bounds(win);
    top_y.clamp(8.0, (sh - PILL_H - 48.0).max(8.0))
}

pub fn apply_pill_geometry(app: &AppHandle, top_y: f64, pinned: bool) -> Result<(), String> {
    let win = app
        .get_webview_window("main")
        .ok_or_else(|| "Main window not found".to_string())?;
    let (sw, _) = monitor_logical_bounds(&win);
    let y = clamp_top_y(&win, top_y);
    let x = sw - PILL_W + PILL_TUCK;

    let _ = win.set_always_on_top(pinned);
    win.set_size(LogicalSize::new(PILL_W, PILL_H))
        .map_err(|e| e.to_string())?;
    win.set_position(LogicalPosition::new(x, y))
        .map_err(|e| e.to_string())?;
    Ok(())
}

pub fn apply_panel_geometry(app: &AppHandle, top_y: f64, pinned: bool) -> Result<(), String> {
    let win = app
        .get_webview_window("main")
        .ok_or_else(|| "Main window not found".to_string())?;
    let (sw, sh) = monitor_logical_bounds(&win);
    let margin = 12.0;
    let x = (sw - PANEL_W - margin).max(margin);
    let y = top_y.clamp(margin, (sh - PANEL_H - 48.0).max(margin));

    let _ = win.set_always_on_top(pinned);
    win.set_size(LogicalSize::new(PANEL_W, PANEL_H))
        .map_err(|e| e.to_string())?;
    win.set_position(LogicalPosition::new(x, y))
        .map_err(|e| e.to_string())?;
    let _ = win.set_focus();
    Ok(())
}

pub fn position_reminder_window(app: &AppHandle, top_y: f64) -> Result<(), String> {
    let win = app
        .get_webview_window("reminder")
        .ok_or_else(|| "Reminder window not found".to_string())?;
    let (sw, sh) = monitor_logical_bounds(&win);
    let x = (sw - REMINDER_W - 18.0).max(12.0);
    let y = (top_y + PILL_H + 12.0).clamp(16.0, (sh - REMINDER_H - 56.0).max(16.0));
    win.set_size(LogicalSize::new(REMINDER_W, REMINDER_H))
        .map_err(|e| e.to_string())?;
    win.set_position(LogicalPosition::new(x, y))
        .map_err(|e| e.to_string())?;
    win.show().map_err(|e| e.to_string())?;
    let _ = win.set_focus();
    Ok(())
}
