import { invoke } from "@tauri-apps/api/core";
import { writeText } from "@tauri-apps/plugin-clipboard-manager";
import { open } from "@tauri-apps/plugin-dialog";
import { openPath } from "@tauri-apps/plugin-opener";
import { disable as disableAutostart, enable as enableAutostart, isEnabled as isAutostartEnabled } from "@tauri-apps/plugin-autostart";
import type { Priority, Store } from "./types";

export const api = {
  getStore: (): Promise<Store> => invoke("get_store"),
  getEffectiveTheme: (): Promise<"light" | "dark"> => invoke("get_effective_theme"),
  saveStore: (nextStore: Store): Promise<void> => invoke("save_store_cmd", { nextStore }),
  addNote: (title: string, text: string, priority: Priority): Promise<Store> =>
    invoke("add_note", { title, text, priority }),
  addTask: (text: string, priority: Priority, dueAt: string | null): Promise<Store> =>
    invoke("add_task", { text, priority, dueAt }),
  setExpanded: (expanded: boolean): Promise<void> => invoke("set_expanded", { expanded }),
  setDialogOpen: (openState: boolean): Promise<void> => invoke("set_dialog_open", { open: openState }),
  setTopY: (topY: number, persist: boolean): Promise<number> =>
    invoke("set_top_y", { topY, persist }),
  setPinned: (pinned: boolean): Promise<void> => invoke("set_pinned", { pinned }),
  setBackupDir: (backupDir: string): Promise<Store> => invoke("set_backup_dir", { backupDir }),
  runBackupNow: (): Promise<Store> => invoke("run_backup_now"),
  reminderAction: (taskId: string, action: "done" | "snooze15" | "dismiss"): Promise<void> =>
    invoke("reminder_action", { taskId, action }),
  copyText: (text: string): Promise<void> => writeText(text),
  pickBackupFolder: async (): Promise<string | null> => {
    const selected = await open({ directory: true, multiple: false, title: "Choose Fastpad backup folder" });
    return typeof selected === "string" ? selected : null;
  },
  openFolder: (path: string): Promise<void> => openPath(path),
  autostartStatus: (): Promise<boolean> => isAutostartEnabled(),
  setAutostart: (enabled: boolean): Promise<void> => (enabled ? enableAutostart() : disableAutostart()),
};
