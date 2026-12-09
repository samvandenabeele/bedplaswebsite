const dateFormat = new Intl.DateTimeFormat('nl-BE', {
  day: 'numeric',
  month: 'long',
  year: 'numeric',
})
const weekdayFormat = new Intl.DateTimeFormat('nl-BE', {
  weekday: 'long',
  day: 'numeric',
  month: 'long',
})
const shortWeekday = new Intl.DateTimeFormat('nl-BE', { weekday: 'short' })
const number = new Intl.NumberFormat('nl-BE', { maximumFractionDigits: 1 })

// ISO dates from the API are calendar dates; parse them at local noon to avoid timezone shifts.
const parse = (iso: string) => new Date(`${iso}T12:00:00`)

export const formatDate = (iso: string) => dateFormat.format(parse(iso))
export const formatWeekday = (iso: string) => weekdayFormat.format(parse(iso))
export const formatShortWeekday = (iso: string) => shortWeekday.format(parse(iso)).replace('.', '')
export const formatNumber = (value: number) => number.format(value)
export const formatMl = (value: number | null | undefined) =>
  value == null ? '–' : `${number.format(value)} ml`
export const formatTime = (time: string) => time.slice(0, 5)

export function todayIso(): string {
  const now = new Date()
  const offset = now.getTimezoneOffset() * 60_000
  return new Date(now.getTime() - offset).toISOString().slice(0, 10)
}

export function nowTime(): string {
  const now = new Date()
  return `${String(now.getHours()).padStart(2, '0')}:${String(now.getMinutes()).padStart(2, '0')}`
}

/** The camp day to open by default: today during camp, else the first or last day. */
export function defaultDay(days: string[]): string {
  const today = todayIso()
  if (days.includes(today)) return today
  return today < days[0] ? days[0] : days[days.length - 1]
}
