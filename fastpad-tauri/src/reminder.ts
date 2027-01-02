import { listen } from "@tauri-apps/api/event";
import { api } from "./api";
import { formatDue } from "./dueParser";
import type { ReminderPayload } from "./types";

const root = document.getElementById("reminder-root") as HTMLElement;
let activePayload: ReminderPayload | null = null;

function render(payload: ReminderPayload | null): void {
  root.replaceChildren();
  if (!payload) return;

  const card = document.createElement("div");
  card.className = "reminder-card";

  const top = document.createElement("div");
  const kicker = document.createElement("div");
  kicker.className = "reminder-kicker";
  kicker.textContent = "Task reminder";

  const text = document.createElement("p");
  text.className = "reminder-text";
  text.textContent = payload.text;

  const due = formatDue(payload.due_at);
  const meta = document.createElement("div");
  meta.className = "reminder-meta";
  meta.textContent = due ? due.label : "Due now";

  top.append(kicker, text, meta);

  const actions = document.createElement("div");
  actions.className = "reminder-actions";

  const dismiss = document.createElement("button");
  dismiss.type = "button";
  dismiss.className = "btn btn-ghost";
  dismiss.textContent = "Dismiss";
  dismiss.addEventListener("click", () => {
    if (activePayload) void api.reminderAction(activePayload.task_id, "dismiss");
  });

  const snooze = document.createElement("button");
  snooze.type = "button";
  snooze.className = "btn btn-ghost";
  snooze.textContent = "Snooze 15m";
  snooze.addEventListener("click", () => {
    if (activePayload) void api.reminderAction(activePayload.task_id, "snooze15");
  });

  const done = document.createElement("button");
  done.type = "button";
  done.className = "btn btn-primary";
  done.textContent = "Mark done";
  done.addEventListener("click", () => {
    if (activePayload) void api.reminderAction(activePayload.task_id, "done");
  });

  actions.append(dismiss, snooze, done);
  card.append(top, actions);
  root.append(card);
}

async function init(): Promise<void> {
  const effective = await api.getEffectiveTheme().catch(() => "light");
  document.documentElement.setAttribute("data-theme", effective);

  await listen<ReminderPayload>("reminder-show", async (ev) => {
    const theme = await api.getEffectiveTheme().catch(() => "light");
    document.documentElement.setAttribute("data-theme", theme);
    activePayload = ev.payload;
    render(activePayload);
  });
}

void init();
