export const EVENT_TYPES = [
  { value: "wedding", label: "Wedding" },
  { value: "pre_wedding", label: "Pre-wedding" },
  { value: "engagement", label: "Engagement" },
  { value: "reception", label: "Reception" },
  { value: "birthday", label: "Birthday" },
  { value: "corporate", label: "Corporate" },
  { value: "conference", label: "Conference" },
  { value: "concert", label: "Concert" },
  { value: "other", label: "Other" },
] as const;

export type EventTypeValue = (typeof EVENT_TYPES)[number]["value"];

export function formatEventType(value: string) {
  const match = EVENT_TYPES.find((item) => item.value === value);
  return match?.label ?? value.replaceAll("_", " ");
}

export function formatEventDate(iso: string) {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "Date TBD";
  return new Intl.DateTimeFormat(undefined, {
    month: "short",
    day: "numeric",
    year: "numeric",
  }).format(date);
}

/** YYYY-MM-DD for `<input type="date" />`. */
export function toDateInputValue(iso: string) {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "";
  return date.toISOString().slice(0, 10);
}

export function fromDateInputValue(date: string, endOfDay = false) {
  const suffix = endOfDay ? "T23:59:59.000Z" : "T00:00:00.000Z";
  return new Date(`${date}${suffix}`).toISOString();
}

export const selectFieldClassName =
  "h-8 w-full min-w-0 rounded-lg border border-input bg-transparent px-2.5 py-1 text-base outline-none transition-colors focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/50 disabled:cursor-not-allowed disabled:opacity-50 aria-invalid:border-destructive aria-invalid:ring-3 aria-invalid:ring-destructive/20 md:text-sm dark:bg-input/30";
