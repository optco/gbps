function pad(n: number): string {
  return String(n).padStart(2, "0");
}

function toLocalIso(d: Date): string {
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`;
}

export function nowLocalIso(): string {
  return toLocalIso(new Date());
}

/**
 * Supports:
 * - "+30m", "+2h", "+1d"
 * - "Today 18:00" / "Tomorrow 09:00"
 * - "YYYY-MM-DD HH:MM" or "YYYY-MM-DDTHH:MM"
 */
export function parseDueInput(raw: string): string | null {
  const s = raw.trim();
  if (!s) return null;

  const rel = s.match(/^\+(\d+)\s*([mhd])$/i);
  if (rel) {
    const amount = Number(rel[1]);
    const unit = rel[2].toLowerCase();
    const d = new Date();
    if (unit === "m") d.setMinutes(d.getMinutes() + amount);
    if (unit === "h") d.setHours(d.getHours() + amount);
    if (unit === "d") d.setDate(d.getDate() + amount);
    return toLocalIso(d);
  }

  const word = s.match(/^(today|tomorrow)(?:\s+(\d{1,2})(?::(\d{2}))?)?$/i);
  if (word) {
    const d = new Date();
    if (word[1].toLowerCase() === "tomorrow") d.setDate(d.getDate() + 1);
    const hh = word[2] ? Number(word[2]) : 9;
    const mm = word[3] ? Number(word[3]) : 0;
    if (hh > 23 || mm > 59) return null;
    d.setHours(hh, mm, 0, 0);
    return toLocalIso(d);
  }

  const abs = s.match(/^(\d{4})-(\d{2})-(\d{2})(?:[ T](\d{1,2}):(\d{2}))?$/);
  if (abs) {
    const [, y, m, day, hh = "09", mm = "00"] = abs;
    const d = new Date(Number(y), Number(m) - 1, Number(day), Number(hh), Number(mm), 0, 0);
    if (Number.isNaN(d.getTime())) return null;
    return toLocalIso(d);
  }

  return null;
}

export function formatDue(iso: string | null): { label: string; overdue: boolean } | null {
  if (!iso) return null;
  const parsed = new Date(iso);
  if (Number.isNaN(parsed.getTime())) return null;

  const now = new Date();
  const overdue = parsed.getTime() < now.getTime();
  const sameDay =
    parsed.getFullYear() === now.getFullYear() &&
    parsed.getMonth() === now.getMonth() &&
    parsed.getDate() === now.getDate();

  const tomorrow = new Date(now);
  tomorrow.setDate(now.getDate() + 1);
  const isTomorrow =
    parsed.getFullYear() === tomorrow.getFullYear() &&
    parsed.getMonth() === tomorrow.getMonth() &&
    parsed.getDate() === tomorrow.getDate();

  const time = `${pad(parsed.getHours())}:${pad(parsed.getMinutes())}`;
  if (sameDay) return { label: overdue ? `Overdue · Today ${time}` : `Today ${time}`, overdue };
  if (isTomorrow) return { label: `Tomorrow ${time}`, overdue };

  const month = parsed.toLocaleString("en-US", { month: "short" });
  const prefix = overdue ? "Overdue · " : "";
  return { label: `${prefix}${month} ${parsed.getDate()} ${time}`, overdue };
}

export function formatStamp(iso: string | null): string {
  if (!iso) return "";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "";
  const month = d.toLocaleString("en-US", { month: "short" });
  return `${month} ${d.getDate()} ${pad(d.getHours())}:${pad(d.getMinutes())}`;
}
