type TimeOptions = { timeZone?: string; locale?: string }

const DAY_MS = 86_400_000

// Returns the calendar day a moment falls on, as YYYY-MM-DD.
export function dayKey(date: Date, { timeZone }: TimeOptions = {}): string {
  return new Intl.DateTimeFormat("en-CA", {
    timeZone,
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  }).format(date)
}

// Returns how many calendar days before `now` a moment falls.
function daysAgo(date: Date, now: Date, options: TimeOptions): number {
  const midnight = (moment: Date) =>
    Date.parse(`${dayKey(moment, options)}T00:00:00Z`)
  return Math.round((midnight(now) - midnight(date)) / DAY_MS)
}

// Returns the time of day of a moment, such as 2:05 PM.
export function timeLabel(
  date: Date,
  { timeZone, locale }: TimeOptions = {},
): string {
  return new Intl.DateTimeFormat(locale, {
    timeZone,
    hour: "numeric",
    minute: "2-digit",
  }).format(date)
}

// Returns the full date and time of a moment.
export function fullTime(
  date: Date,
  { timeZone, locale }: TimeOptions = {},
): string {
  return new Intl.DateTimeFormat(locale, {
    timeZone,
    dateStyle: "full",
    timeStyle: "short",
  }).format(date)
}

// Returns the name of the day a moment falls on: Today, Yesterday, or the date.
export function dayLabel(
  date: Date,
  now: Date,
  options: TimeOptions = {},
): string {
  const ago = daysAgo(date, now, options)
  if (ago <= 0) return "Today"
  if (ago === 1) return "Yesterday"
  const sameYear =
    dayKey(date, options).slice(0, 4) === dayKey(now, options).slice(0, 4)
  return new Intl.DateTimeFormat(options.locale, {
    timeZone: options.timeZone,
    weekday: "short",
    month: "short",
    day: "numeric",
    year: sameYear ? undefined : "numeric",
  }).format(date)
}
