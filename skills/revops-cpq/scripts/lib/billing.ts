import type { BillingTerms, Quote, Rule } from "./types.ts";
import type { Priced } from "./engine.ts";
import { billingFrequency, paymentDays } from "./choices.ts";
import { integer, object, oneOf } from "./check.ts";
import { addDays, addMonths, daysInclusive, endOf, yearDates } from "./dates.ts";
import { formatMoney } from "./money.ts";

/**
 * Billing terms as fields, and the invoices they lead to. The schedule splits what the engine priced: its amounts add
 * up to the quote's total exactly, each contract year's recurring total spread over its invoices, each invoice cut once
 * to the minor unit and the remainder on the year's last one. Usage above the commitment is billed as used and is not on it, and neither are taxes.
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
    if (paymentDays(terms) !== billing.net_days) {
      out.push(`values.payment_terms says "${terms}", and billing says ${paymentTermsText(billing)}; leave payment_terms out to use the billing terms`);
    }
  }
  const words = quote.values["billing_frequency"];
  if (words !== undefined) {
    const said = billingFrequency(words);
    // Words that name no side of the period say nothing against billing in advance, the usual one.
    if (said === null || said.frequency !== billing.frequency || (said.timing ?? "advance") !== billing.timing) {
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
        const months = Math.min(every, year.months - at);
        periods.push({ from: addMonths(quote.start_on!, 12 * index + at), to: endOf(quote.start_on!, 12 * index + at + months), months });
      }
    }
    // The year's recurring total, by the day its lines start: what starts together is spread together.
    const starting = new Map<string, bigint>();
    for (const line of year.lines) {
      const total = BigInt(line.total_minor);
      if (total === 0n) continue;
      const from = line.starts_on ?? span.from;
      // With one invoice for the whole term, a credit comes off it, whichever year it is given in.
      if (line.line.one_time === true && !(billing.frequency === "upfront" && total < 0n)) {
        parts.push({ invoice_on: from, covers_from: from, covers_to: from, minor: total });
        continue;
      }
      if (every === undefined) {
        // Everything recurring is billed at the start, whichever year it is for.
        parts.push({ invoice_on: quote.start_on!, covers_from: quote.start_on!, covers_to: termEnd, minor: total });
        continue;
      }
      starting.set(from, (starting.get(from) ?? 0n) + total);
    }
    // Each period's share by months, and by days in the period a line starts inside, kept as exact fractions until
    // everything on one invoice is added up.
    const invoices = new Map<string, { from: string; to: string; num: bigint; den: bigint }>();
    for (const [from, total] of starting) {
      const covered = periods.filter((one) => one.to >= from);
      const first = covered[0]!;
      const days = BigInt(daysInclusive(first.from < from ? from : first.from, first.to));
      const whole = BigInt(daysInclusive(first.from, first.to));
      const weights = covered.map((one, at) => BigInt(one.months) * (at === 0 ? days : whole));
      const den = weights.reduce((sum, one) => sum + one, 0n);
      covered.forEach((one, at) => {
        const start = one.from < from ? from : one.from;
        const day = billing.timing === "advance" ? start : one.to;
        const share = total * weights[at]!;
        const same = invoices.get(day);
        if (same === undefined) invoices.set(day, { from: start, to: one.to, num: share, den });
        else invoices.set(day, { from: start < same.from ? start : same.from, to: one.to > same.to ? one.to : same.to, num: same.num * den + share * same.den, den: same.den * den });
      });
    }
    let left = [...starting.values()].reduce((sum, one) => sum + one, 0n);
    const days = [...invoices.keys()].sort();
    days.forEach((day, at) => {
      const one = invoices.get(day)!;
      const minor = at === days.length - 1 ? left : one.num / one.den;
      left -= minor;
      parts.push({ invoice_on: day, covers_from: one.from, covers_to: one.to, minor });
    });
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
  // What no later invoice could take comes off the last ones, back from the end: the invoices add up to the total.
  for (let at = invoices.length - 1; at >= 0 && credit < 0n; at -= 1) {
    const taken = -credit < invoices[at]!.minor ? -credit : invoices[at]!.minor;
    invoices[at]!.minor -= taken;
    credit += taken;
  }
  return invoices.filter((one) => one.minor > 0n).map((one, index) => ({
    number: index + 1, invoice_on: one.invoice_on, due_on: addDays(one.invoice_on, billing.net_days), covers_from: one.covers_from, covers_to: one.covers_to,
    amount: formatMoney(one.minor, quote.currency), amount_minor: one.minor.toString(),
  }));
}

/** Why the invoices cannot go out, or null: they must add up to the contract total, to the minor unit. */
export function scheduleProblem(invoices: readonly Instalment[] | null, tcvMinor: string, currency: string): string | null {
  if (invoices === null) return null;
  const billed = invoices.reduce((sum, one) => sum + BigInt(one.amount_minor), 0n);
  return billed === BigInt(tcvMinor) ? null : `the invoices add up to ${formatMoney(billed, currency)} and the contract total is ${formatMoney(BigInt(tcvMinor), currency)}; change the billing terms or the credit so they agree`;
}
