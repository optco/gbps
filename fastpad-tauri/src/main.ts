import { listen } from "@tauri-apps/api/event";
import { api } from "./api";
import { formatDue, formatStamp, nowLocalIso, parseDueInput } from "./dueParser";
import { ICONS } from "./icons";
import type { ActiveTab, Note, Priority, Store, Task, ThemePref } from "./types";

const root = document.getElementById("app") as HTMLElement;

interface UndoSnapshot {
  kind: "note" | "task";
  item: Note | Task;
  index: number;
}

let store: Store | null = null;
let expanded = false;
let view: "list" | "settings" = "list";
let composerOpen = false;
let autostartOn = false;
let undoItem: UndoSnapshot | null = null;
let toastText = "";
let toastTimer: number | null = null;

function el<K extends keyof HTMLElementTagNameMap>(
  tag: K,
  className?: string,
  text?: string
): HTMLElementTagNameMap[K] {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function iconBtn(svg: string, title: string, onClick: () => void, cls = "icon-btn"): HTMLButtonElement {
  const b = el("button", cls);
  b.type = "button";
  b.title = title;
  b.setAttribute("aria-label", title);
  b.innerHTML = svg;
  b.addEventListener("click", (ev) => {
    ev.stopPropagation();
    onClick();
  });
  return b;
}

function showToast(msg: string, withUndo = false): void {
  toastText = msg;
  if (!withUndo) undoItem = null;
  if (toastTimer) window.clearTimeout(toastTimer);
  render();
  toastTimer = window.setTimeout(() => {
    toastText = "";
    undoItem = null;
    toastTimer = null;
    render();
  }, withUndo ? 5000 : 2200);
}

async function applyTheme(): Promise<void> {
  const effective = await api.getEffectiveTheme().catch(() => "light");
  document.documentElement.setAttribute("data-theme", effective);
}

async function persist(): Promise<void> {
  if (!store) return;
  await api.saveStore(store);
}

function openTaskCount(s: Store): number {
  return s.tasks.filter((t) => !t.completed).length;
}

function sortByPinned<T extends { pinned: boolean; created_at: string }>(items: T[]): T[] {
  return [...items].sort((a, b) => {
    if (a.pinned !== b.pinned) return a.pinned ? -1 : 1;
    return b.created_at.localeCompare(a.created_at);
  });
}

function priorityLabel(p: Priority): string {
  if (p === "high") return "High";
  if (p === "low") return "Low";
  return "Medium";
}

function renderPill(s: Store): HTMLElement {
  const btn = el("button", "edge-pill");
  btn.type = "button";
  btn.title = "Open Fastpad (drag vertically to reposition)";
  btn.setAttribute("aria-label", "Open Fastpad");

  const mark = el("span", "pill-mark");
  mark.innerHTML = ICONS.mark;
  const count = el("span", "pill-count", String(openTaskCount(s)));
  btn.append(mark, count);

  let startScreenY = 0;
  let startTopY = s.settings.top_y;
  let dragged = false;
  let pointerActive = false;

  btn.addEventListener("pointerdown", (ev) => {
    pointerActive = true;
    dragged = false;
    startScreenY = ev.screenY;
    startTopY = store?.settings.top_y ?? 28;
    btn.setPointerCapture(ev.pointerId);
  });

  btn.addEventListener("pointermove", (ev) => {
    if (!pointerActive) return;
    const dy = ev.screenY - startScreenY;
    if (Math.abs(dy) > 4) dragged = true;
    if (dragged && store) {
      void api.setTopY(startTopY + dy, false).then((clamped) => {
        if (store) store.settings.top_y = clamped;
      });
    }
  });

  btn.addEventListener("pointerup", async (ev) => {
    if (!pointerActive) return;
    pointerActive = false;
    try {
      btn.releasePointerCapture(ev.pointerId);
    } catch {
      // ignore if already released
    }
    if (dragged && store) {
      const clamped = await api.setTopY(store.settings.top_y, true);
      store.settings.top_y = clamped;
      return;
    }
    expanded = true;
    view = "list";
    composerOpen = false;
    await api.setExpanded(true);
    render();
  });

  return btn;
}

function renderNoteCard(note: Note): HTMLElement {
  const card = el("article", `item-card${note.pinned ? " is-pinned" : ""}`);
  const head = el("div", "item-head");
  const title = el("h3", "item-title", note.title || "Untitled note");

  const actions = el("div", "item-actions");
  actions.append(
    iconBtn(
      ICONS.copy,
      "Copy note",
      async () => {
        const text = [note.title, note.text].filter(Boolean).join("\n");
        await api.copyText(text);
        showToast("Copied note");
      },
      "row-act"
    ),
    iconBtn(
      ICONS.pin,
      note.pinned ? "Unpin note" : "Pin note to top",
      async () => {
        note.pinned = !note.pinned;
        await persist();
        render();
      },
      "row-act"
    ),
    iconBtn(
      ICONS.minus,
      "Delete note",
      async () => {
        if (!store) return;
        const idx = store.notes.findIndex((n) => n.id === note.id);
        if (idx < 0) return;
        const [removed] = store.notes.splice(idx, 1);
        undoItem = { kind: "note", item: removed, index: idx };
        await persist();
        showToast("Note deleted", true);
      },
      "row-act danger"
    )
  );

  head.append(title, actions);
  card.append(head);

  if (note.text) {
    card.append(el("p", "item-body", note.text));
  }

  const meta = el("div", "item-meta");
  if (note.pinned) {
    meta.append(el("span", "meta-pinned", "Pinned"));
    meta.append(el("span", "", "·"));
  }
  meta.append(el("span", "", priorityLabel(note.priority)));
  const stamp = formatStamp(note.created_at);
  if (stamp) {
    meta.append(el("span", "", "·"));
    meta.append(el("span", "", stamp));
  }
  card.append(meta);
  return card;
}

function renderTaskCard(task: Task): HTMLElement {
  const card = el(
    "article",
    `item-card${task.pinned && !task.completed ? " is-pinned" : ""}${task.completed ? " is-done" : ""}`
  );
  const layout = el("div", "task-layout");

  const check = el("button", "task-check");
  check.type = "button";
  check.setAttribute("role", "checkbox");
  check.setAttribute("aria-checked", String(task.completed));
  check.setAttribute("aria-label", task.completed ? "Mark incomplete" : "Mark complete");
  if (task.completed) check.innerHTML = ICONS.check;
  check.addEventListener("click", async () => {
    task.completed = !task.completed;
    task.completed_at = task.completed ? nowLocalIso() : null;
    if (task.completed) task.reminded = true;
    await persist();
    render();
  });

  const main = el("div", "task-main");
  const head = el("div", "item-head");
  const text = el("p", "task-text", task.text);

  const actions = el("div", "item-actions");
  actions.append(
    iconBtn(
      ICONS.copy,
      "Copy task",
      async () => {
        await api.copyText(task.text);
        showToast("Copied task");
      },
      "row-act"
    ),
    iconBtn(
      ICONS.pin,
      task.pinned ? "Unpin task" : "Pin task to top",
      async () => {
        task.pinned = !task.pinned;
        await persist();
        render();
      },
      "row-act"
    ),
    iconBtn(
      ICONS.minus,
      "Delete task",
      async () => {
        if (!store) return;
        const idx = store.tasks.findIndex((t) => t.id === task.id);
        if (idx < 0) return;
        const [removed] = store.tasks.splice(idx, 1);
        undoItem = { kind: "task", item: removed, index: idx };
        await persist();
        showToast("Task deleted", true);
      },
      "row-act danger"
    )
  );

  head.append(text, actions);
  main.append(head);

  const meta = el("div", "item-meta");
  const parts: HTMLElement[] = [];
  if (task.pinned && !task.completed) parts.push(el("span", "meta-pinned", "Pinned"));
  parts.push(el("span", "", priorityLabel(task.priority)));

  if (task.completed) {
    const doneStamp = formatStamp(task.completed_at);
    if (doneStamp) parts.push(el("span", "", `Completed ${doneStamp}`));
  } else {
    const due = formatDue(task.due_at);
    if (due) parts.push(el("span", due.overdue ? "meta-overdue" : "", due.label));
  }

  parts.forEach((p, idx) => {
    if (idx > 0) meta.append(el("span", "", "·"));
    meta.append(p);
  });

  main.append(meta);
  layout.append(check, main);
  card.append(layout);
  return card;
}

function renderComposer(activeTab: ActiveTab): HTMLElement {
  const backdrop = el("div", "modal-backdrop");
  backdrop.addEventListener("click", (ev) => {
    if (ev.target === backdrop) {
      composerOpen = false;
      render();
    }
  });

  const card = el("form", "modal-card");
  card.append(el("h2", "modal-title", activeTab === "notes" ? "New note" : "New task"));

  let titleInput: HTMLInputElement | null = null;
  if (activeTab === "notes") {
    const lbl = el("label", "field-label", "Title");
    titleInput = el("input", "field-input");
    titleInput.placeholder = "Short heading";
    lbl.append(titleInput);
    card.append(lbl);
  }

  const bodyLbl = el("label", "field-label", activeTab === "notes" ? "Note" : "Task");
  const bodyInput = el("textarea", "field-textarea");
  bodyInput.placeholder = activeTab === "notes" ? "Write your note..." : "What needs to get done?";
  bodyLbl.append(bodyInput);
  card.append(bodyLbl);

  const row = el("div", "field-row");
  const prioLbl = el("label", "field-label", "Priority");
  const prioSelect = el("select", "field-select");
  (["low", "medium", "high"] as Priority[]).forEach((p) => {
    const opt = el("option", "", priorityLabel(p));
    opt.value = p;
    if (p === "medium") opt.selected = true;
    prioSelect.append(opt);
  });
  prioLbl.append(prioSelect);
  row.append(prioLbl);

  let dueInput: HTMLInputElement | null = null;
  if (activeTab === "tasks") {
    const dueLbl = el("label", "field-label", "Due (optional)");
    dueInput = el("input", "field-input");
    dueInput.placeholder = "Today 18:00 or +1h";
    dueLbl.append(dueInput);
    row.append(dueLbl);
  } else {
    row.append(el("div"));
  }
  card.append(row);

  const errMsg = el("p", "field-error");
  errMsg.hidden = true;
  card.append(errMsg);

  const actions = el("div", "modal-actions");
  const cancelBtn = el("button", "btn btn-ghost", "Cancel");
  cancelBtn.type = "button";
  cancelBtn.addEventListener("click", () => {
    composerOpen = false;
    render();
  });
  const saveBtn = el("button", "btn btn-primary", activeTab === "notes" ? "Save note" : "Add task");
  saveBtn.type = "submit";
  actions.append(cancelBtn, saveBtn);
  card.append(actions);

  card.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const body = bodyInput.value.trim();
    const title = titleInput?.value.trim() ?? "";
    const priority = prioSelect.value as Priority;

    if (activeTab === "notes") {
      if (!title && !body) {
        errMsg.textContent = "Enter a title or note text.";
        errMsg.hidden = false;
        return;
      }
      store = await api.addNote(title, body, priority);
    } else {
      if (!body) {
        errMsg.textContent = "Enter a task description.";
        errMsg.hidden = false;
        return;
      }
      const rawDue = dueInput?.value.trim() ?? "";
      const dueAt = rawDue ? parseDueInput(rawDue) : null;
      if (rawDue && !dueAt) {
        errMsg.textContent = "Use +30m, +2h, Today 18:00, Tomorrow 09:00, or YYYY-MM-DD HH:MM.";
        errMsg.hidden = false;
        return;
      }
      store = await api.addTask(body, priority, dueAt);
    }

    composerOpen = false;
    render();
  });

  backdrop.append(card);
  window.setTimeout(() => (titleInput ?? bodyInput).focus(), 20);
  return backdrop;
}

function renderSettings(s: Store): HTMLElement {
  const wrap = el("div", "list-scroll");

  // Theme group
  const themeGroup = el("div", "settings-group");
  themeGroup.append(el("div", "settings-label", "Appearance"));
  const themeSeg = el("div", "segmented");
  (["system", "light", "dark"] as ThemePref[]).forEach((pref) => {
    const label = pref.charAt(0).toUpperCase() + pref.slice(1);
    const b = el("button", "seg-btn", label);
    b.type = "button";
    b.setAttribute("aria-pressed", String(s.settings.theme === pref));
    b.addEventListener("click", async () => {
      s.settings.theme = pref;
      await persist();
      await applyTheme();
      render();
    });
    themeSeg.append(b);
  });
  themeGroup.append(themeSeg);
  wrap.append(themeGroup);

  // Autostart group
  const autoGroup = el("div", "settings-group");
  const autoRow = el("div", "settings-row");
  autoRow.append(el("span", "settings-label", "Start with Windows"));
  const autoBtn = el("button", autostartOn ? "btn btn-primary" : "btn btn-ghost", autostartOn ? "Enabled" : "Disabled");
  autoBtn.type = "button";
  autoBtn.addEventListener("click", async () => {
    try {
      await api.setAutostart(!autostartOn);
      autostartOn = await api.autostartStatus();
      render();
    } catch {
      showToast("Could not update startup setting");
    }
  });
  autoRow.append(autoBtn);
  autoGroup.append(autoRow);
  wrap.append(autoGroup);

  // Backup group
  const backupGroup = el("div", "settings-group");
  backupGroup.append(el("div", "settings-label", "Backup mirror"));
  backupGroup.append(
    el(
      "div",
      "settings-hint",
      s.settings.backup_dir
        ? `${s.settings.backup_dir}\\fastpad-backup.json`
        : "Not configured. Mirrors data.json automatically when chosen."
    )
  );
  if (s.settings.last_backup_at) {
    backupGroup.append(el("div", "settings-hint", `Last backup: ${formatStamp(s.settings.last_backup_at)}`));
  }

  const bRow = el("div", "settings-row");
  const pickBtn = el("button", "btn btn-ghost", "Choose folder");
  pickBtn.type = "button";
  pickBtn.addEventListener("click", async () => {
    await api.setDialogOpen(true);
    try {
      const folder = await api.pickBackupFolder();
      if (folder) {
        store = await api.setBackupDir(folder);
        showToast("Backup folder saved");
      }
    } finally {
      await api.setDialogOpen(false);
    }
  });

  const openBtn = el("button", "btn btn-ghost", "Open folder");
  openBtn.type = "button";
  openBtn.disabled = !s.settings.backup_dir;
  openBtn.addEventListener("click", async () => {
    if (s.settings.backup_dir) await api.openFolder(s.settings.backup_dir).catch(() => {});
  });

  const nowBtn = el("button", "btn btn-primary", "Back up now");
  nowBtn.type = "button";
  nowBtn.disabled = !s.settings.backup_dir;
  nowBtn.addEventListener("click", async () => {
    try {
      store = await api.runBackupNow();
      showToast("Backup updated");
    } catch {
      showToast("Could not write backup file");
    }
  });

  bRow.append(pickBtn, openBtn, nowBtn);
  backupGroup.append(bRow);
  wrap.append(backupGroup);

  const storageInfo = el("div", "settings-group");
  storageInfo.append(el("div", "settings-label", "Local storage"));
  storageInfo.append(el("div", "settings-hint", "%APPDATA%\\gbps\\Fastpad\\data.json"));
  wrap.append(storageInfo);

  return wrap;
}

function renderPanel(s: Store): HTMLElement {
  const shell = el("section", "panel-shell");

  const header = el("header", "panel-header");
  header.append(el("span", "brand-title", "Fastpad"));

  const actions = el("div", "header-actions");
  if (view === "list") {
    actions.append(
      iconBtn(
        ICONS.plus,
        s.settings.active_tab === "notes" ? "New note" : "New task",
        () => {
          composerOpen = true;
          render();
        },
        "icon-btn primary"
      )
    );
  }

  const pinBtn = iconBtn(ICONS.pin, s.settings.pinned ? "Unpin window" : "Keep window on top", async () => {
    s.settings.pinned = !s.settings.pinned;
    await api.setPinned(s.settings.pinned);
    render();
  });
  pinBtn.setAttribute("aria-pressed", String(s.settings.pinned));

  const setBtn = iconBtn(ICONS.settings, view === "settings" ? "Back to items" : "Settings", () => {
    view = view === "settings" ? "list" : "settings";
    composerOpen = false;
    render();
  });
  setBtn.setAttribute("aria-pressed", String(view === "settings"));

  const closeBtn = iconBtn(ICONS.close, "Collapse to edge pill", async () => {
    expanded = false;
    composerOpen = false;
    await api.setExpanded(false);
    render();
  });

  actions.append(pinBtn, setBtn, closeBtn);
  header.append(actions);
  shell.append(header);

  if (view === "settings") {
    shell.append(renderSettings(s));
  } else {
    const toolbar = el("div", "toolbar-row");
    const seg = el("div", "segmented");
    (["tasks", "notes"] as ActiveTab[]).forEach((tab) => {
      const b = el("button", "seg-btn", tab === "tasks" ? "Tasks" : "Notes");
      b.type = "button";
      b.setAttribute("aria-pressed", String(s.settings.active_tab === tab));
      b.addEventListener("click", async () => {
        s.settings.active_tab = tab;
        await persist();
        render();
      });
      seg.append(b);
    });
    const metaText =
      s.settings.active_tab === "tasks"
        ? `${openTaskCount(s)} open`
        : `${s.notes.length} notes`;
    toolbar.append(seg, el("span", "toolbar-meta", metaText));
    shell.append(toolbar);

    const list = el("div", "list-scroll");
    if (s.settings.active_tab === "notes") {
      const notes = sortByPinned(s.notes);
      if (notes.length === 0) {
        const empty = el("div", "empty-state");
        empty.append(el("p", "", "No notes yet. Save quick snippets or reminders here."));
        const addBtn = el("button", "btn btn-primary", "Add first note");
        addBtn.type = "button";
        addBtn.addEventListener("click", () => {
          composerOpen = true;
          render();
        });
        empty.append(addBtn);
        list.append(empty);
      } else {
        notes.forEach((n) => list.append(renderNoteCard(n)));
      }
    } else {
      const activeTasks = sortByPinned(s.tasks.filter((t) => !t.completed));
      const doneTasks = [...s.tasks.filter((t) => t.completed)].sort((a, b) =>
        (b.completed_at ?? "").localeCompare(a.completed_at ?? "")
      );

      if (activeTasks.length === 0 && doneTasks.length === 0) {
        const empty = el("div", "empty-state");
        empty.append(el("p", "", "No tasks yet. Add one with an optional due time."));
        const addBtn = el("button", "btn btn-primary", "Add first task");
        addBtn.type = "button";
        addBtn.addEventListener("click", () => {
          composerOpen = true;
          render();
        });
        empty.append(addBtn);
        list.append(empty);
      } else {
        activeTasks.forEach((t) => list.append(renderTaskCard(t)));
        if (doneTasks.length > 0) {
          const collapsed = Boolean(s.settings.completed_collapsed.tasks);
          const toggle = el("button", "completed-toggle");
          toggle.type = "button";
          toggle.append(el("span", "", `Completed (${doneTasks.length})`));
          const arrow = el("span", "");
          arrow.innerHTML = collapsed ? ICONS.chevronRight : ICONS.chevronDown;
          toggle.append(arrow);
          toggle.addEventListener("click", async () => {
            s.settings.completed_collapsed.tasks = !collapsed;
            await persist();
            render();
          });
          list.append(toggle);
          if (!collapsed) {
            doneTasks.forEach((t) => list.append(renderTaskCard(t)));
          }
        }
      }
    }
    shell.append(list);
  }

  if (composerOpen && view === "list") {
    shell.append(renderComposer(s.settings.active_tab));
  }

  if (toastText) {
    const bar = el("div", "toast-bar");
    bar.append(el("span", "", toastText));
    if (undoItem) {
      const undo = el("button", "toast-undo", "Undo");
      undo.type = "button";
      undo.addEventListener("click", async () => {
        if (!store || !undoItem) return;
        if (undoItem.kind === "note") {
          store.notes.splice(undoItem.index, 0, undoItem.item as Note);
        } else {
          store.tasks.splice(undoItem.index, 0, undoItem.item as Task);
        }
        undoItem = null;
        toastText = "";
        await persist();
        render();
      });
      bar.append(undo);
    }
    shell.append(bar);
  }

  return shell;
}

function render(): void {
  root.replaceChildren();
  if (!store) return;
  root.className = `app-root ${expanded ? "mode-panel" : "mode-pill"}`;
  root.append(expanded ? renderPanel(store) : renderPill(store));
}

async function init(): Promise<void> {
  store = await api.getStore();
  autostartOn = await api.autostartStatus().catch(() => false);
  await applyTheme();
  render();

  await listen<boolean>("expanded-changed", (ev) => {
    expanded = ev.payload;
    if (!expanded) composerOpen = false;
    render();
  });

  await listen("store-updated", async () => {
    store = await api.getStore();
    await applyTheme();
    render();
  });

  window.addEventListener("keydown", async (ev) => {
    if (ev.key === "Escape") {
      if (composerOpen) {
        composerOpen = false;
        render();
      } else if (expanded && store && !store.settings.pinned) {
        expanded = false;
        await api.setExpanded(false);
        render();
      }
    }
  });
}

void init();
