/** Calendar dates as YYYY-MM-DD text, in UTC, with no time of day. */

const DAY = 86_400_000;
const parts = (date: string) => date.split("-").map(Number) as [number, number, number];
const iso = (ms: number) => new Date(ms).toISOString().slice(0, 10);
export const dayNumber = (date: string): number => { const [y, m, d] = parts(date); return Date.UTC(y, m - 1, d) / DAY; };
export const addDays = (date: string, days: number): string => iso((dayNumber(date) + days) * DAY);
/** Days from `from` to `to`, both counted. */
export const daysInclusive = (from: string, to: string): number => dayNumber(to) - dayNumber(from) + 1;

/** The day `months` months after `start`; a day the month lacks rolls into the next month. Contract years start this way. */
export function addMonths(start: string, months: number): string {
  const [y, m, d] = parts(start);
  return iso(Date.UTC(y, m - 1 + months, d));
}
/** The last day of a term that starts on `start`: start + months, less a day. */
export const endOf = (start: string, months: number): string => addDays(addMonths(start, months), -1);

/** The same day `months` months later, or the month's last day when it has no such day (31 January, 28 February, 31 March). */
export function monthlyAnniversary(start: string, months: number): string {
  const [y, m, d] = parts(start);
  const last = new Date(Date.UTC(y, m + months, 0)).getUTCDate();
  return iso(Date.UTC(y, m - 1 + months, Math.min(d, last)));
}

/** The first and last day of contract year `index`, covering `months` months, or null with no start date. */
export function yearDates(startOn: string | null, index: number, months: number): { from: string; to: string } | null {
  if (startOn === null || months <= 0) return null;
  const from = addMonths(startOn, 12 * index);
  return { from, to: endOf(from, months) };
}
