export type Priority = "low" | "medium" | "high";
export type ThemePref = "system" | "light" | "dark";
export type ActiveTab = "tasks" | "notes";

export interface Settings {
  top_y: number;
  pinned: boolean;
  active_tab: ActiveTab;
  theme: ThemePref;
  completed_collapsed: Record<string, boolean>;
  backup_dir: string;
  last_backup_at: string | null;
}

export interface Note {
  id: string;
  title: string;
  text: string;
  priority: Priority;
  pinned: boolean;
  created_at: string;
}

export interface Task {
  id: string;
  text: string;
  priority: Priority;
  pinned: boolean;
  due_at: string | null;
  reminded: boolean;
  created_at: string;
  completed: boolean;
  completed_at: string | null;
}

export interface Store {
  settings: Settings;
  notes: Note[];
  tasks: Task[];
}

export interface ReminderPayload {
  task_id: string;
  text: string;
  due_at: string;
  priority: Priority;
}
