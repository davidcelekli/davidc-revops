import type { BillingTerms, Quote, Rule } from "./types.ts";
import type { Priced } from "./engine.ts";
import { integer, object, oneOf } from "./check.ts";
import { addDays, daysInclusive, monthlyAnniversary, yearDates } from "./dates.ts";
import { formatMoney } from "./money.ts";

/**
 * Billing terms as fields, and the invoices they lead to. The schedule splits what the engine priced: its amounts add
 * up to the quote's total exactly, each instalment cut to the minor unit and the remainder on the last one. Usage above
 * the commitment is billed as used and is not on it, and neither are taxes.
 */

export const FREQUENCIES = ["monthly", "quarterly", "semiannual", "annual", "upfront"] as const;
export const TIMINGS = ["advance", "arrears"] as const;
const PERIOD_MONTHS: Record<string, number> = { monthly: 1, quarterly: 3, semiannual: 6, annual: 12 };
const WORDS: Record<string, string> = { monthly: "Monthly", quarterly: "Quarterly", semiannual: "Every six months", annual: "Annually", upfront: "Once, for the whole term" };

export function readBilling(value: unknown, path: string): BillingTerms {
  const raw = object(value, path, ["frequency", "timing", "net_days"]);
  const frequency = oneOf(raw["frequency"], `${path}.frequency`, FREQUENCIES);
  // An upfront bill is in advance by definition.
  const timing = raw["timing"] === undefined ? "advance" : oneOf(raw["timing"], `${path}.timing`, frequency === "upfront" ? ["advance"] as const : TIMINGS);
  return { frequency, timing, net_days: integer(raw["net_days"], `${path}.net_days`, 0, 365) };
}

export const paymentTermsText = (billing: BillingTerms): string => (billing.net_days === 0 ? "Due on receipt" : `Net ${billing.net_days}`);
export const frequencyText = (billing: BillingTerms): string => `${WORDS[billing.frequency]!}, in ${billing.timing === "advance" ? "advance" : "arrears"}`;
/** What an approval of payment terms names: it holds for exactly these terms. */
export const billingId = (billing: BillingTerms): string => `payment_terms:${billing.frequency}-${billing.timing}-net${billing.net_days}`;

/** Where the quote's own words (`values`) say something other than its billing fields. */
export function billingProblems(quote: Quote): string[] {
  const billing = quote.billing;
  if (billing === undefined) return [];
  const out: string[] = [];
  const terms = quote.values["payment_terms"];
  if (terms !== undefined) {
    const days = /\bnet\s*-?\s*(\d{1,3})\b/i.exec(terms)?.[1];
    if (days === undefined ? terms.trim().toLowerCase() !== paymentTermsText(billing).toLowerCase() : Number(days) !== billing.net_days) {
      out.push(`values.payment_terms says "${terms}", and billing says ${paymentTermsText(billing)}; leave payment_terms out to use the billing terms`);
    }
  }
  const words = quote.values["billing_frequency"];
  if (words !== undefined) {
    const text = words.toLowerCase();
    const said = [["monthly", /\bmonthly\b|each month|every month/], ["quarterly", /quarter/], ["semiannual", /semi-?annual|half-?year|six months|twice a year/], ["annual", /(?<!semi-?)\bannual|yearly|each year|every year/], ["upfront", /up-?front|\bonce\b|whole term|prepaid/]] as const;
    const found = said.filter(([, pattern]) => pattern.test(text)).map(([name]) => name);
    if (found.length !== 1 || found[0] !== billing.frequency || (billing.timing === "arrears") !== /arrears/.test(text) && /arrears|advance/.test(text)) {
      out.push(`values.billing_frequency says "${words}", and billing says ${frequencyText(billing)}; leave billing_frequency out to use the billing terms`);
    }
  }
  return out;
}

/** What in the billing terms is outside a payment terms rule, in words; empty when nothing is. */
export function outsidePolicy(rule: Rule, billing: BillingTerms): string[] {
  const out: string[] = [];
  const most = rule.config["max_net_days"] as number | undefined;
  const frequencies = rule.config["frequencies"] as string[] | undefined;
  const timings = rule.config["timing"] as string[] | undefined;
  if (most !== undefined && billing.net_days > most) out.push(`${paymentTermsText(billing)} is past the standard Net ${most}`);
  if (frequencies !== undefined && !frequencies.includes(billing.frequency)) out.push(`${billing.frequency} billing is not standard (${frequencies.join(", ")})`);
  if (timings !== undefined && !timings.includes(billing.timing)) out.push(`billing in ${billing.timing} is not standard (${timings.join(", ")})`);
  return out;
}

export interface Instalment { number: number; invoice_on: string; due_on: string; covers_from: string; covers_to: string; amount: string; amount_minor: string }

interface Part { invoice_on: string; covers_from: string; covers_to: string; minor: bigint }

/** The invoices the quote leads to, in date order, or null when it has no billing terms or no start date. */
export function invoiceSchedule(quote: Pick<Quote, "billing" | "start_on" | "currency" | "term_months">, priced: Pick<Priced, "years">): Instalment[] | null {
  const billing = quote.billing;
  if (billing === undefined || quote.start_on === null) return null;
  const parts: Part[] = [];
  const termEnd = priced.years.reduce((last, year, index) => yearDates(quote.start_on, index, year.months)?.to ?? last, quote.start_on);
  priced.years.forEach((year, index) => {
    const span = yearDates(quote.start_on, index, year.months);
    if (span === null) return;
    const every = PERIOD_MONTHS[billing.frequency];
    const periods: { from: string; to: string; months: number }[] = [];
    if (every !== undefined) {
      for (let at = 0; at < year.months; at += every) {
        const last = at + every >= year.months;
        periods.push({ from: monthlyAnniversary(span.from, at), to: last ? span.to : addDays(monthlyAnniversary(span.from, at + every), -1), months: Math.min(every, year.months - at) });
      }
    }
    for (const line of year.lines) {
      const total = BigInt(line.total_minor);
      if (total === 0n) continue;
      const from = line.starts_on ?? span.from;
      if (line.line.one_time === true) {
        parts.push({ invoice_on: from, covers_from: from, covers_to: from, minor: total });
        continue;
      }
      if (every === undefined) {
        // Everything recurring is billed at the start, whichever year it is for.
        parts.push({ invoice_on: quote.start_on!, covers_from: quote.start_on!, covers_to: termEnd, minor: total });
        continue;
      }
      // Each period's share by months, or by days for the period a line starts inside. Scaled so every weight is whole.
      const covered = periods.filter((one) => one.to >= from).map((one) => {
        const start = one.from < from ? from : one.from;
        const whole = daysInclusive(one.from, one.to);
        return { from: start, to: one.to, weight: (BigInt(one.months) * 1_000_000n * BigInt(daysInclusive(start, one.to))) / BigInt(whole) };
      });
      const weights = covered.reduce((sum, one) => sum + one.weight, 0n);
      let left = total;
      covered.forEach((one, at) => {
        const minor = at === covered.length - 1 ? left : (total * one.weight) / weights;
        left -= minor;
        parts.push({ invoice_on: billing.timing === "advance" ? one.from : one.to, covers_from: one.from, covers_to: one.to, minor });
      });
    }
  });
  // One invoice a day: everything that falls due together.
  const byDay = new Map<string, Part>();
  for (const part of [...parts].sort((a, b) => (a.invoice_on < b.invoice_on ? -1 : a.invoice_on > b.invoice_on ? 1 : 0))) {
    const same = byDay.get(part.invoice_on);
    if (same === undefined) byDay.set(part.invoice_on, { ...part });
    else {
      same.minor += part.minor;
      if (part.covers_from < same.covers_from) same.covers_from = part.covers_from;
      if (part.covers_to > same.covers_to) same.covers_to = part.covers_to;
    }
  }
  // A credit larger than its day's invoice is carried to the next ones, so no invoice is below zero.
  const invoices: Part[] = [];
  let credit = 0n;
  for (const part of byDay.values()) {
    const minor = part.minor + credit;
    credit = minor < 0n ? minor : 0n;
    if (minor > 0n) invoices.push({ ...part, minor });
  }
  return invoices.map((one, index) => ({
    number: index + 1, invoice_on: one.invoice_on, due_on: addDays(one.invoice_on, billing.net_days), covers_from: one.covers_from, covers_to: one.covers_to,
    amount: formatMoney(one.minor, quote.currency), amount_minor: one.minor.toString(),
  }));
}
