const EN_MONTHS_SHORT = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const EN_MONTHS = [
  "January",
  "February",
  "March",
  "April",
  "May",
  "June",
  "July",
  "August",
  "September",
  "October",
  "November",
  "December",
];
const RW_MONTHS = [
  "Mutarama",
  "Gashyantare",
  "Werurwe",
  "Mata",
  "Gicurasi",
  "Kamena",
  "Nyakanga",
  "Kanama",
  "Nzeri",
  "Ukwakira",
  "Ugushyingo",
  "Ukuboza",
];
const EN_DAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];
const RW_DAYS = ["Ku cyumweru", "Kuwa mbere", "Kuwa kabiri", "Kuwa gatatu", "Kuwa kane", "Kuwa gatanu", "Kuwa gatandatu"];

export type DateLang = "en" | "rw";

export function formatRwf(amount: number | null | undefined): string {
  if (amount === null || amount === undefined || Number.isNaN(amount)) return "RWF 0";
  return `RWF ${Math.round(amount).toLocaleString("en-US")}`;
}

export function formatNumber(amount: number | null | undefined): string {
  if (amount === null || amount === undefined || Number.isNaN(amount)) return "0";
  return Math.round(amount).toLocaleString("en-US");
}

export function formatRwfCompact(amount: number | null | undefined): string {
  if (amount === null || amount === undefined || Number.isNaN(amount)) return "RWF 0";
  if (Math.abs(amount) >= 1_000_000) {
    const value = amount / 1_000_000;
    return `RWF ${value.toFixed(value >= 10 ? 1 : 2).replace(/\.0+$/, "").replace(/(\.\d*[1-9])0+$/, "$1")}M`;
  }
  if (Math.abs(amount) >= 10_000) {
    const value = amount / 1_000;
    return `RWF ${Math.round(value).toLocaleString("en-US")}k`;
  }
  return formatRwf(amount);
}

export function parseDateOnly(value: string | null | undefined): Date | null {
  if (!value) return null;
  if (/^\d{4}-\d{2}-\d{2}$/.test(value)) {
    const [year, month, day] = value.split("-").map(Number);
    return new Date(year, month - 1, day, 12, 0, 0);
  }
  const parsed = new Date(value);
  return Number.isNaN(parsed.getTime()) ? null : parsed;
}

export function formatDate(
  value: string | null | undefined,
  lang: DateLang = "en",
  options: { weekday?: boolean; longMonth?: boolean; year?: boolean } = {},
): string {
  const date = parseDateOnly(value);
  if (!date) return "—";
  const day = date.getDate();
  const monthIndex = date.getMonth();
  const month =
    lang === "rw"
      ? RW_MONTHS[monthIndex]
      : options.longMonth
        ? EN_MONTHS[monthIndex]
        : EN_MONTHS_SHORT[monthIndex];
  const year = options.year === false ? "" : ` ${date.getFullYear()}`;
  const prefix = options.weekday ? `${lang === "rw" ? RW_DAYS[date.getDay()] : EN_DAYS[date.getDay()]}, ` : "";
  return `${prefix}${day} ${month}${year}`;
}

export function formatDateTime(value: string | null | undefined, lang: DateLang = "en"): string {
  const date = parseDateOnly(value);
  if (!date) return "—";
  const hours = date.getHours().toString().padStart(2, "0");
  const minutes = date.getMinutes().toString().padStart(2, "0");
  return `${formatDate(value, lang)} · ${hours}:${minutes}`;
}

export function formatRelativeDue(dueDate: string | null | undefined, daysUntil?: number): string {
  if (!dueDate) return "No due date";
  let days = daysUntil;
  if (days === undefined) {
    const due = parseDateOnly(dueDate);
    if (!due) return "—";
    const today = new Date();
    const start = new Date(today.getFullYear(), today.getMonth(), today.getDate(), 12, 0, 0);
    days = Math.round((due.getTime() - start.getTime()) / 86_400_000);
  }
  if (days === 0) return "Due today";
  if (days === 1) return "Due tomorrow";
  if (days > 1) return `Due in ${days} days`;
  if (days === -1) return "1 day overdue";
  return `${Math.abs(days)} days overdue`;
}

export function formatPhone(phone: string | null | undefined): string {
  if (!phone) return "—";
  const digits = phone.replace(/\D/g, "");
  const local = digits.startsWith("250") ? `0${digits.slice(3)}` : digits;
  if (local.length === 10) return `${local.slice(0, 4)} ${local.slice(4, 7)} ${local.slice(7)}`;
  return phone;
}

export function initials(name: string | null | undefined): string {
  if (!name) return "K";
  return name
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase() ?? "")
    .join("");
}

export function firstName(name: string | null | undefined): string {
  return name?.trim().split(/\s+/)[0] ?? "there";
}

export function percent(value: number, digits = 0): string {
  return `${value.toFixed(digits)}%`;
}

export function safeNextPath(value: string | null | undefined, fallback: string): string {
  if (!value || !value.startsWith("/") || value.startsWith("//")) return fallback;
  return value;
}
