/** Calendar dates as YYYY-MM-DD text, in UTC, with no time of day. */

const DAY = 86_400_000;
const parts = (date: string) => date.split("-").map(Number) as [number, number, number];
const iso = (ms: number) => new Date(ms).toISOString().slice(0, 10);
export const dayNumber = (date: string): number => { const [y, m, d] = parts(date); return Date.UTC(y, m - 1, d) / DAY; };
export const addDays = (date: string, days: number): string => iso((dayNumber(date) + days) * DAY);
/** Days from `from` to `to`, both counted. */
export const daysInclusive = (from: string, to: string): number => dayNumber(to) - dayNumber(from) + 1;

/**
 * The day `months` months after `start`: the same day of the month, or the month's last day when it has no such day
 * (18 months after 31 August 2027 is 28 February 2029). Every boundary of a term counts from its start date this way,
 * never from another boundary, so a start on the 29th to 31st comes back to its own day and no day is skipped or
 * counted twice.
 */
export function addMonths(start: string, months: number): string {
  const [y, m, d] = parts(start);
  const last = new Date(Date.UTC(y, m + months, 0)).getUTCDate();
  return iso(Date.UTC(y, m - 1 + months, Math.min(d, last)));
}
/** The last day of a term that starts on `start`: the day before start + months. */
export const endOf = (start: string, months: number): string => addDays(addMonths(start, months), -1);

/** The first and last day of contract year `index`, covering `months` months, or null with no start date. */
export function yearDates(startOn: string | null, index: number, months: number): { from: string; to: string } | null {
  if (startOn === null || months <= 0) return null;
  return { from: addMonths(startOn, 12 * index), to: endOf(startOn, 12 * index + months) };
}
