import { createHash } from "node:crypto";
import type { PriceLine, Product, Quote, QuoteLine, Rule, RuleKind, SpecialTerm } from "./types.ts";
import { billingId, billingProblems, outsidePolicy } from "./billing.ts";
import { checkConfiguration, conditionHolds, quantitiesOf, spendTier } from "./configuration.ts";
import { addMonths, daysInclusive, yearDates } from "./dates.ts";
import { decimalText, divideRounded, formatMoney, formatQuantity, HUNDRED, lineAmount, minorDigits, ONE, parseDecimal, percentOf, priceLines, roundTo, TOTAL_DIGITS, times, WHOLE_DIGITS } from "./money.ts";

/**
 * The price engine: a quote's lines, the catalogue and the pricing rules in; each year's priced lines out, with why
 * each price is what it is, what the catalogue or rules warn about, which discounts need approval, and what blocks the
 * quote. Pure: the same inputs always price the same. Order per line (references/method.md): product, base price
 * (agreed, list, volume tier or graduated bands), yearly uplift, the part of the year it covers (proration), automatic
 * discounts (tier, term, bundle, package, spend; an agreed discount replaces them; capped at 100%), the discount limit
 * (net against catalogue list), the margin floor, then an upgrade credit. Before the lines of a year, the
 * configuration rules (configuration.ts); after them all, the special terms and the payment terms.
 */

const dec = (text: string | undefined | null): bigint | null => (text === undefined || text === null ? null : parseDecimal(text));
const appliesTo = (rule: Rule, product: Product | undefined, sku: string) =>
  (rule.skus.length === 0 && rule.families.length === 0) || rule.skus.includes(sku) || (product?.family != null && rule.families.includes(product.family));
const byPriority = (a: Rule, b: Rule) => b.priority - a.priority || (a.name < b.name ? -1 : a.name > b.name ? 1 : 0);
const min = (a: bigint, b: bigint) => (a < b ? a : b);
const max = (a: bigint, b: bigint) => (a > b ? a : b);

/** `list_minor`/`gross`: quantity × unit price; `discount_minor`/`discount`: what the discount takes off; `total`: the net. */
export interface LineOut { line: PriceLine; list_minor: string; gross: string; discount_minor: string; discount: string; total_minor: string; total: string; /** Its first day, when it starts inside the year. */ starts_on?: string }
export interface PricedYear { key: string; label: string; period: string | undefined; months: number; lines: LineOut[]; notes: string[]; net: string; net_minor: string }
/**
 * `basis`: "discount" when the percentage on the line is what is over the limit, "net_vs_list" when the line's net is
 * measured against catalogue list. `discount_percent` is the key an approval must match: the line's own percentage, or
 * the measured one to millionths of a percent, so an approval holds for exactly what it saw. `shown_percent` is the
 * same to two decimals, for people to read.
 */
export interface Approval {
  year: string; sku: string; discount_percent: string; shown_percent: string; max_percent: string; rule: string;
  basis: "discount" | "net_vs_list" | "special_term" | "custom_line" | "margin" | "payment_terms" | "legal_wording" | "upgrade_credit" | "giveaway";
  /** Who must approve: the limit's approver band for a discount (ranked, see approvals.ts), or the desk for a term or custom line. */
  approver?: string;
  /** Why the limit it goes over was not in force itself: it still applied, because no other covers the line. */
  lapsed?: string;
  /** For a special term: its heading or the start of its text; for margin or payment terms, what is off. For people to read. */
  note?: string;
}

/** The id an approval of a special term names: the first 12 hex characters of the SHA-256 of its heading and text. */
export const specialTermId = (term: SpecialTerm): string => createHash("sha256").update(`${term.heading ?? ""}\n${term.text}`).digest("hex").slice(0, 12);
export const SPECIAL_TERM_APPROVER = "deal desk and finance (legal for a legal clause)";
export const CUSTOM_LINE_APPROVER = "deal desk, after a product or engineering feasibility check";

/** The desk for what no percentage measures: a credit past the rule's plain case, a year for nothing. */
export const DEAL_DESK_APPROVER = "deal desk";
/** These say too little in their own key to be held to it: an approval must name the quote (terms_hash or quote_hash) it saw. */
export const BOUND_BASES: ReadonlySet<Approval["basis"]> = new Set<Approval["basis"]>(["custom_line", "upgrade_credit", "giveaway"]);
export const CREDIT_PREFIX = "credit:";
export const OVERAGE_PREFIX = "overage:";

/** The approver band a measured discount falls in: the first whose up_to it does not pass (an up_to is inclusive). */
function approverFor(rule: Rule, measured: bigint): string | undefined {
  const bands = rule.config["approvers"] as { up_to: string; approver: string }[] | undefined;
  return bands?.find((band) => measured <= (parseDecimal(band.up_to) ?? HUNDRED))?.approver;
}
export const PAYMENT_TERMS_APPROVER = "finance";
/**
 * An approval's SKU for a line under its margin floor. It names the shortfall in points (`discount_percent`), so a
 * changed price or cost waits again. Internal: these never go into the signing audit or the certificate.
 */
export const MARGIN_PREFIX = "margin:";
/** Over the lines with a known cost: what they bring in and what they cost. Internal, never on a document. */
export interface Margin { net: string; net_minor: string; cost: string; cost_minor: string; margin_percent: string | null; lines_without_cost: string[] }
export interface SkippedRule { name: string; kind: string; reason: string }
export interface Totals {
  list: string; list_minor: string; discount: string; discount_minor: string; one_time: string; one_time_minor: string;
  net: string; net_minor: string; tcv: string; tcv_minor: string; acv: string; acv_minor: string;
  catalogue_list: string; catalogue_list_minor: string; effective_discount_percent: string | null;
}
/** `blockers`: what makes the quote wrong to send (status "problems"); `warnings` are for a person to read. */
export interface Priced { years: PricedYear[]; warnings: string[]; blockers: string[]; approvals: Approval[]; skipped_rules: SkippedRule[]; totals: Totals; margin?: Margin }

/** The kinds that limit what a quote may give away. One that has run out still holds until another takes its place. */
const LIMITS: ReadonlySet<RuleKind> = new Set<RuleKind>(["discount_limit", "margin_floor", "payment_terms"]);
/** A limit that is active and not in force on this quote, with why. */
export interface Lapsed { rule: Rule; reason: string }

/** Rules in force on the quote's start date; the rest with why they are skipped, and the limits among them. */
export function rulesInForce(rules: readonly Rule[], startOn: string | null): { rules: Rule[]; skipped: SkippedRule[]; lapsed: Lapsed[] } {
  const lapsed: Lapsed[] = [];
  const kept: Rule[] = [];
  const skipped: SkippedRule[] = [];
  for (const rule of rules) {
    const skip = (reason: string) => {
      skipped.push({ name: rule.name, kind: rule.kind, reason });
      if (rule.active && LIMITS.has(rule.kind)) lapsed.push({ rule, reason });
    };
    if (!rule.active) skip("inactive");
    else if ((rule.starts_on !== null || rule.ends_on !== null) && startOn === null) skip("dated, and the quote has no start_on to check it against");
    else if (rule.starts_on !== null && startOn !== null && startOn < rule.starts_on) skip(`starts ${rule.starts_on}, after the quote's start ${startOn}`);
    else if (rule.ends_on !== null && startOn !== null && startOn > rule.ends_on) skip(`ended ${rule.ends_on}, before the quote's start ${startOn}`);
    else kept.push(rule);
  }
  return { rules: kept, skipped, lapsed };
}

/** Months a year of the quote covers: 12, except a last year that the term cuts short (an 18-month term: 12, then 6). */
export const monthsOf = (termMonths: number, index: number): number => Math.max(0, Math.min(12, termMonths - 12 * index));

/** What is wrong with a quote's shape before any price: nothing on it, or years that do not match the term. */
export function shapeBlockers(quote: Pick<Quote, "term_months" | "years">): string[] {
  const expected = Math.max(1, Math.ceil(quote.term_months / 12));
  const lines = quote.years.flatMap((year) => year.lines);
  const empty = lines.length === 0 ? ["the quote has no lines, so there is nothing to sell; give lines, or years with lines"]
    : lines.every((line) => dec(line.quantity) === 0n) ? ["every line has a quantity of 0, so there is nothing to sell"] : [];
  return quote.years.length === expected ? empty : [...empty, `the quote has ${quote.years.length} year${quote.years.length === 1 ? "" : "s"} of lines but a ${quote.term_months}-month term needs ${expected}; change term_months or the years (set_years sets both)`];
}

interface Tier { from: string; unit_price?: string; discount_percent?: string; at: bigint }
interface Band { quantity: bigint; price: bigint; label: string }

/**
 * The discount that takes a line's bands to an agreed total (`target`, millionths of the currency), each band rounded
 * as the engine rounds it. It uses the fewest decimals that hit the total exactly (a whole percent, then one decimal,
 * up to six: the engine's millionths), and of those the one nearest the exact ratio (gross - total) ÷ gross. When no
 * millionth of a percent hits (bands each rounded to the cent can skip it), the closest, with `exact` false.
 */
export function discountForTotal(bands: readonly { quantity: bigint; price: bigint }[], target: bigint, targetText: string, currency: string):
  { percent: bigint; net: bigint; target: bigint; exact: boolean } | { problem: string } {
  const scale = 10n ** BigInt(6 - minorDigits(currency));
  if (target % scale !== 0n) return { problem: `the total ${targetText} has more decimals than ${currency} allows` };
  if (target < 0n) return { problem: `the total ${targetText} is below zero` };
  const wanted = target / scale;
  const netAt = (percent: bigint) => priceLines(bands.map((band) => ({ description: "", quantity: decimalText(band.quantity), unit_price: decimalText(band.price), discount_percent: decimalText(percent) })), currency).totals.net;
  const gross = netAt(0n);
  if (wanted > gross) return { problem: `the total ${targetText} is above the list total ${formatMoney(gross, currency)}; set unit_price instead` };
  if (wanted === gross) return { percent: 0n, net: gross, target: wanted, exact: true };
  let closest: { percent: bigint; net: bigint } | null = null;
  for (let decimals = 0; decimals <= 6; decimals += 1) {
    const step = 10n ** BigInt(6 - decimals);
    const steps = HUNDRED / step;
    const net = (k: bigint) => netAt(k * step);
    // The net falls as the discount rises: the first step at or below the total, and the last step at or above it.
    let lo = 0n;
    let hi = steps;
    while (lo < hi) {
      const mid = (lo + hi) / 2n;
      if (net(mid) <= wanted) hi = mid;
      else lo = mid + 1n;
    }
    const first = lo;
    if (net(first) === wanted) {
      lo = first;
      hi = steps;
      while (lo < hi) {
        const mid = (lo + hi + 1n) / 2n;
        if (net(mid) >= wanted) lo = mid;
        else hi = mid - 1n;
      }
      // The exact ratio, in steps, rounded half up, then kept inside the steps that hit.
      const ratio = ((gross - wanted) * steps * 2n + gross) / (2n * gross);
      const k = ratio < first ? first : ratio > lo ? lo : ratio;
      return { percent: k * step, net: wanted, target: wanted, exact: true };
    }
    if (decimals === 6) {
      const below = net(first);
      const above = net(first - 1n);
      // Closest; on a tie, the smaller discount.
      closest = wanted - below < above - wanted ? { percent: first * step, net: below } : { percent: (first - 1n) * step, net: above };
    }
  }
  return { ...closest!, target: wanted, exact: false };
}

/**
 * Graduated bands: each tier's `from` is the first unit of its band, so band i covers the units after (from_i - 1) up
 * to (from_{i+1} - 1). The first band also takes every unit below its `from` (a first band from 10 prices units 1-9 at
 * its price, said in a warning); a first band from 0 reads as from 1. The bands' quantities always add up to the line's.
 */
export function graduatedBands(tiers: readonly Tier[], quantity: bigint, fallback: bigint, description: string): { bands: Band[]; below: bigint | null } {
  const sorted = [...tiers].sort((a, b) => (a.at < b.at ? -1 : a.at > b.at ? 1 : 0));
  // Units already priced before each band starts.
  const before = sorted.map((tier, index) => (index === 0 ? 0n : max(tier.at - ONE, 0n)));
  const bands: Band[] = [];
  sorted.forEach((tier, index) => {
    const lower = before[index]!;
    const next = before[index + 1];
    const upper = next === undefined ? quantity : min(quantity, next);
    const count = upper - lower;
    if (count <= 0n) return;
    const first = lower + ONE;
    bands.push({ quantity: count, price: dec(tier.unit_price) ?? fallback, label: `${description} (${formatQuantity(decimalText(first))}${next === undefined ? "+" : `-${formatQuantity(decimalText(next))}`})` });
  });
  const lowest = sorted[0]?.at ?? ONE;
  return { bands, below: lowest > ONE && quantity > 0n ? min(quantity, lowest - ONE) : null };
}

/**
 * What on a quote reads as if it were right and often is not: a year with nothing on it, and something billed once (or a credit) on more than one year, which charges (or gives) it again each year.
 */
export function shapeWarnings(quote: Pick<Quote, "years">, catalogue: ReadonlyMap<string, Product>): string[] {
  const lines = quote.years.flatMap((year) => year.lines.map((line) => ({ year: year.label, line })));
  if (lines.length === 0) return [];
  const out = quote.years.filter((year) => year.lines.length === 0).map((year) => `${year.label} has no lines: the term covers it and nothing is sold or billed for it`);
  const onYears = (found: typeof lines) => {
    const bySku = new Map<string, string[]>();
    for (const { year, line } of found) if (!(bySku.get(line.sku) ?? []).includes(year)) bySku.set(line.sku, [...(bySku.get(line.sku) ?? []), year]);
    return [...bySku].filter(([, years]) => years.length > 1);
  };
  const once = lines.filter(({ line }) => (line.one_time === true || catalogue.get(line.sku)?.billing === "one_time") && dec(line.quantity) !== 0n);
  for (const [sku, years] of onYears(once)) out.push(`${sku} is billed once, and it is on ${years.join(", ")}: the customer pays for it on each; keep it on one year unless that is meant`);
  for (const [sku, years] of onYears(lines.filter(({ line }) => line.upgrade_from !== undefined))) out.push(`${sku} has upgrade_from on ${years.join(", ")}: the credit is given on each; keep it on the first year unless each is a different upgrade`);
  return out;
}

/** The part of a full year a line covers, as a fraction, and how to say it. */
interface Share { num: bigint; den: bigint; say: string }

/** The share of a year a line from `from` covers, or why it cannot be worked out. */
function shareOf(quote: Quote, index: number, months: number, startsOn: string | undefined): Share | { problem: string } {
  if (startsOn === undefined && quote.proration === "monthly") return { num: BigInt(months), den: 12n, say: `${months} of 12 months` };
  const span = yearDates(quote.start_on, index, months);
  if (span === null) return { problem: "the quote needs a start_on to price part of a year" };
  const from = startsOn ?? span.from;
  if (from < span.from || from > span.to) return { problem: `starts on ${from}, outside its contract year (${span.from} to ${span.to})` };
  if (quote.proration === "monthly") {
    const at = Array.from({ length: months }, (_, month) => month).find((month) => addMonths(quote.start_on!, 12 * index + month) === from);
    if (at === undefined) return { problem: `starts on ${from}, which is not the first day of a month of the contract; start it on one, or set proration to daily` };
    return { num: BigInt(months - at), den: 12n, say: `${months - at} of 12 months` };
  }
  const days = daysInclusive(from, span.to);
  const whole = daysInclusive(span.from, addMonths(quote.start_on!, 12 * (index + 1))) - 1;
  return { num: BigInt(days), den: BigInt(whole), say: `${days} of ${whole} days` };
}

/**
 * Price a quote. Lines that cannot be priced are left out and said, as blockers. `priceBooks`: the SKUs with a price
 * per currency; one with no price in the quote's currency is a blocker, where a single price is only warned about.
 */
export function priceQuote(quote: Quote, catalogue: ReadonlyMap<string, Product>, allRules: readonly Rule[], priceBooks: ReadonlySet<string> = new Set()): Priced {
  const { rules: started, skipped, lapsed } = rulesInForce(allRules, quote.start_on);
  const inForce = started.filter((rule) => {
    const skip = (reason: string) => {
      skipped.push({ name: rule.name, kind: rule.kind, reason });
      return false;
    };
    const ruleCurrency = rule.config["currency"] as string | undefined;
    if (ruleCurrency !== undefined && ruleCurrency !== quote.currency) return skip(`is for ${ruleCurrency}, and the quote is in ${quote.currency}`);
    const holds = conditionHolds(rule, quote);
    if (holds === false) {
      // A customer value the limit does not name (a new segment, another spelling) proves nothing about who may discount.
      if (LIMITS.has(rule.kind) && conditionHolds({ ...rule, config: { ...rule.config, applies_when: { billing_frequency: (rule.config["applies_when"] as { billing_frequency?: string[] }).billing_frequency } } }, quote) !== false) lapsed.push({ rule, reason: "its applies_when names other customer values than this quote's" });
      return skip("its applies_when does not match this quote");
    }
    // A limit that cannot be ruled out applies; a discount that cannot be confirmed is not given.
    if (holds === null && rule.kind !== "discount_limit") return skip("its applies_when needs something the quote does not say (billing terms or a customer value), so it is not given");
    return true;
  });
  const rules = [...inForce].sort(byPriority);
  const of = (kind: RuleKind) => rules.filter((rule) => rule.kind === kind);
  const limited = allRules.some((rule) => rule.kind === "discount_limit" && rule.active);
  const stood = new Set<Rule>();
  /** The limits of a kind that cover something: those in force, else the ones that would have covered it and are not (said as a warning). */
  const limitsOn = (kind: RuleKind, covers: (rule: Rule) => boolean): { rule: Rule; lapsed?: string }[] => {
    const own = of(kind).filter(covers);
    if (own.length > 0) return own.map((rule) => ({ rule }));
    return lapsed.filter((one) => one.rule.kind === kind && covers(one.rule)).map((one) => ({ rule: one.rule, lapsed: one.reason }));
  };
  const stands = (one: { rule: Rule; lapsed?: string }): { lapsed?: string } => {
    if (one.lapsed === undefined) return {};
    if (!stood.has(one.rule)) warnings.push(`${one.rule.name} is not in force (${one.lapsed}) and no other ${one.rule.kind} covers what it did, so it still applies; renew it, replace it, or set active to false`);
    stood.add(one.rule);
    return { lapsed: one.lapsed };
  };
  /** What a bundle gives away: a price of 0 on it is meant. */
  const includedFree = new Set(of("bundle").flatMap((rule) => ((rule.config["includes"] as { sku: string }[] | undefined) ?? []).map((one) => one.sku)));
  const warnings: string[] = [];
  const blockers: string[] = [...shapeBlockers(quote), ...billingProblems(quote)];
  const approvals: Approval[] = [];
  const currency = quote.currency;
  // An uplifted unit price is rounded to two decimals more than the currency's minor unit, or than the price it
  // started from when that has more (a usage price of 0.0015 keeps 0.001605), at most six. The document shows it as
  // stored, and line totals use it, so every row's arithmetic holds.
  const round = (value: bigint, divisor: bigint, digits: number) => {
    const step = 10n ** BigInt(6 - digits);
    return divideRounded(value, divisor * step) * step;
  };
  /** A yearly price after so many uplifts, rounded once: a line's price and the list it is measured against both come from here. */
  const uplifted = (base: bigint, percent: bigint, years: number) => {
    let next = base;
    for (let step = 0; step < years; step += 1) next = times(next, ONE + percent / 100n);
    return roundTo(next, priceDigits(base));
  };
  const priceDigits = (base: bigint) => Math.min(6, Math.max(minorDigits(currency), (decimalText(base).split(".")[1] ?? "").length) + 2);
  let grand = { list: 0n, discount: 0n, one_time: 0n, net: 0n };
  // What the recurring lines would cost at catalogue list price for the months each year covers, for the effective discount.
  let catalogueList = 0n;
  let recurringNet = 0n;
  const currencyWarned = new Set<string>();
  // Lines measured against what they cost, when a margin floor is in force or the catalogue gives a cost.
  const measured = { net: 0n, cost: 0n, without: new Set<string>() };

  const years = quote.years.map((year, index): PricedYear => {
    const months = monthsOf(quote.term_months, index);
    const notes: string[] = [];
    const out: PriceLine[] = [];
    const reference: bigint[] = [];
    const starts: (string | undefined)[] = [];
    const push = (line: PriceLine, listReference: bigint, startsOn?: string) => {
      // Every line the engine makes must read back as a price: one past the limit (a huge credit) is refused, never zero.
      if (parseDecimal(line.unit_price) === null) {
        blockers.push(`${year.label}: ${line.sku ?? line.description}: a unit price of ${line.unit_price} is past the ${WHOLE_DIGITS} digits a price may have; split the line or give it an agreed unit_price`);
        return;
      }
      out.push(line);
      reference.push(listReference);
      starts.push(startsOn);
    };
    // A bundle unlocks only when every one of its products is bought on the year (quantity above zero).
    const onYear = new Set(year.lines.filter((line) => (dec(line.quantity) ?? 0n) > 0n).map((line) => line.sku));
    // A trace of a product (0.000001 of it) is not the product: at least one of each, or the rule's own min_quantity.
    const amounts = quantitiesOf(year.lines);
    const bundles = of("bundle").filter((rule) => (rule.config["skus"] as string[]).every((sku) => onYear.has(sku) && amounts.get(sku)! >= (dec(rule.config["min_quantity"] as string | undefined) ?? ONE)));
    for (const bundle of bundles) notes.push(`${bundle.name}: all of ${(bundle.config["skus"] as string[]).join(", ")} are on ${year.label}`);
    const free = bundles.flatMap((rule) => ((rule.config["includes"] as { sku: string }[] | undefined) ?? []).map((one) => one.sku));
    const configured = checkConfiguration(year, quote.owned_skus ?? [], free, rules, catalogue);
    blockers.push(...configured.blockers);
    warnings.push(...configured.warnings);
    const spend = new Map(of("spend_discount").map((rule) => {
      // Its thresholds are in some currency: with a price per currency, the rule has to say which, or it is not given.
      const book = rule.config["currency"] === undefined ? year.lines.find((line) => priceBooks.has(line.sku) && appliesTo(rule, catalogue.get(line.sku), line.sku)) : undefined;
      if (book !== undefined) warnings.push(`${year.label}: ${rule.name} gives spend tiers without a currency, and ${book.sku} has a price per currency, so it is not given; add "currency" to the rule`);
      return [rule, book === undefined ? spendTier(rule, year, catalogue, appliesTo) : null] as const;
    }));

    const priceOne = (line: QuoteLine) => {
      const product = catalogue.get(line.sku);
      const custom = product === undefined && line.unit_price !== undefined && line.description !== undefined;
      if (product === undefined && !custom) {
        blockers.push(`${year.label}: there is no product with the SKU ${line.sku}, so the line is not priced; give a description and unit price to quote it as a custom line`);
        return;
      }
      if (product !== undefined && !product.active) warnings.push(`${year.label}: ${line.sku} is not an active product`);
      if (product?.currency != null && product.currency !== currency && !currencyWarned.has(line.sku)) {
        currencyWarned.add(line.sku);
        if (priceBooks.has(line.sku)) {
          blockers.push(`${line.sku} has no list price in ${currency}; add a row for it to the catalogue, or quote in a currency it has`);
        } else warnings.push(`${line.sku} has a ${product.currency} list price and the quote is in ${currency}; the number is used as is, not converted`);
      }
      if (line.total !== undefined && line.discount_percent !== undefined) {
        blockers.push(`${year.label}: ${line.sku} has both total and discount_percent; give one`);
        return;
      }
      const quantity = dec(line.quantity);
      if (quantity === null || quantity < 0n) {
        blockers.push(`${year.label}: ${line.sku} has a quantity that is not a number of zero or more`);
        return;
      }
      for (const rule of of("minimum").filter((one) => appliesTo(one, product, line.sku))) {
        const least = dec(rule.config["min_quantity"] as string);
        if (least !== null && quantity < least) warnings.push(`${year.label}: ${line.sku} is below its minimum quantity of ${decimalText(least)} (${rule.name})`);
      }
      const description = line.description ?? product?.name ?? line.sku;
      const manualPrice = dec(line.unit_price);
      const listPrice = dec(product?.list_price);
      const price = manualPrice ?? listPrice;
      if (price === null) {
        blockers.push(`${year.label}: ${line.sku} has no list price; give it a unit price`);
        return;
      }
      if (price < 0n) {
        blockers.push(`${year.label}: ${line.sku} has a negative price; only the engine makes credit lines (upgrade_from)`);
        return;
      }
      const oneTime = line.one_time === true || product?.billing === "one_time";
      const recurring = !oneTime && product?.billing !== "usage";
      // The part of a year this line covers, when the quote says how to price one. An agreed price is for that part already.
      let share: Share | null = null;
      if (line.starts_on !== undefined || (recurring && months < 12 && quote.proration !== undefined)) {
        if (recurring && quote.proration === undefined) {
          blockers.push(`${year.label}: ${line.sku} starts on ${line.starts_on}, and the quote does not say how to price part of a year; set proration to monthly or daily`);
          return;
        }
        // A one-time or usage line takes its start date for billing only; its price is not for a period.
        const found = shareOf(recurring ? quote : { ...quote, proration: "daily" }, index, months, line.starts_on);
        if ("problem" in found) {
          blockers.push(`${year.label}: ${line.sku} ${found.problem}`);
          return;
        }
        if (recurring && found.num !== found.den) share = found;
      } else if (recurring && months < 12 && manualPrice === null && product !== undefined) {
        blockers.push(`${year.label} covers ${months} months, but ${line.sku} would be billed a full year at list price; give the line an agreed unit_price for the part year`);
      }
      let autoDiscount = 0n;
      const reasons: string[] = [];
      // A line added during the year reaches the volume tier of everything bought of that SKU by then.
      const reached = line.starts_on === undefined ? quantity
        : quantitiesOf(year.lines.filter((one) => one.sku === line.sku && (one.starts_on === undefined || one.starts_on <= line.starts_on!))).get(line.sku) ?? quantity;
      // Graduated tiers become one line per band; a volume tier sets the price (or discount) for the whole quantity.
      let bands: Band[] = [{ quantity, price, label: description }];
      const tier = manualPrice === null ? of("volume_tier").find((rule) => appliesTo(rule, product, line.sku)) : undefined;
      if (tier !== undefined) {
        const tiers = (tier.config["tiers"] as Omit<Tier, "at">[]).map((one) => ({ ...one, at: dec(one.from) ?? 0n }));
        // A tier price is in some currency: with a price per currency, the rule has to say which.
        if (priceBooks.has(line.sku) && tier.config["currency"] === undefined && tiers.some((one) => one.unit_price !== undefined)) {
          blockers.push(`${year.label}: ${line.sku} has a price per currency, and ${tier.name} gives tier prices without a currency; add "currency" to the rule, one rule per currency`);
          return;
        }
        if (tier.config["mode"] === "graduated") {
          if (reached !== quantity) warnings.push(`${year.label}: ${line.sku} from ${line.starts_on} starts again at the first graduated band of ${tier.name}; give it an agreed unit_price if it should carry on from the units already bought`);
          const graduated = graduatedBands(tiers, quantity, price, description);
          bands = graduated.bands;
          if (graduated.below !== null) warnings.push(`${year.label}: ${line.sku} has ${formatQuantity(decimalText(graduated.below))} units below the first band of ${tier.name}; they are priced at the first band's price`);
          reasons.push(`graduated tiers (${tier.name})`);
        } else {
          const hit = [...tiers].sort((a, b) => (a.at < b.at ? -1 : a.at > b.at ? 1 : 0)).reverse().find((one) => reached >= one.at);
          if (hit !== undefined) {
            if (hit.unit_price !== undefined) bands = [{ quantity, price: dec(hit.unit_price) ?? price, label: description }];
            if (hit.discount_percent !== undefined) autoDiscount += dec(hit.discount_percent) ?? 0n;
            reasons.push(`volume tier from ${decimalText(hit.at)} (${tier.name})${reached === quantity ? "" : `, reached with ${formatQuantity(decimalText(reached))} in all`}`);
          }
        }
      }
      if (manualPrice === null && index > 0) {
        const uplift = of("year_uplift").find((rule) => appliesTo(rule, product, line.sku));
        const pct = dec(uplift?.config["percent"] as string | undefined);
        if (uplift !== undefined && pct !== null) {
          bands = bands.map((band) => ({ ...band, price: uplifted(band.price, pct, index) }));
          reasons.push(`${decimalText(pct)}% a year uplift (${uplift.name})`);
          // A price past the limit would not read back as a price (and would price at nothing): refused, never zero.
          const past = bands.find((band) => band.price >= 10n ** BigInt(WHOLE_DIGITS) * ONE);
          if (past !== undefined) {
            blockers.push(`${year.label}: ${line.sku}: the uplift (${uplift.name}) takes its price to ${decimalText(past.price)}, past the ${WHOLE_DIGITS} digits a price may have; give the line an agreed unit_price`);
            return;
          }
        }
      }
      // A year's price cut to the part it covers, rounded like an uplifted price, so the document's arithmetic holds.
      const part = (value: bigint) => (share === null ? value : round(value * share.num, share.den, priceDigits(value)));
      if (share !== null && manualPrice === null) {
        bands = bands.map((band) => ({ ...band, price: part(band.price) }));
        reasons.push(`priced for ${share.say}${line.starts_on === undefined ? "" : `, from ${line.starts_on}`}`);
      }
      if (line.starts_on !== undefined) bands = bands.map((band) => ({ ...band, label: `${band.label} (from ${line.starts_on})` }));
      // The term discount for the longest term the quote reaches; priority, then name, breaks a tie.
      const term = of("term_discount").filter((rule) => appliesTo(rule, product, line.sku) && quote.term_months >= (rule.config["min_months"] as number))
        .sort((a, b) => (b.config["min_months"] as number) - (a.config["min_months"] as number) || byPriority(a, b))[0];
      if (term !== undefined) {
        autoDiscount += dec(term.config["discount_percent"] as string) ?? 0n;
        reasons.push(`term of ${quote.term_months} months (${term.name})`);
      }
      for (const bundle of bundles.filter((rule) => (rule.config["skus"] as string[]).includes(line.sku))) {
        autoDiscount += dec(bundle.config["discount_percent"] as string) ?? 0n;
        reasons.push(`bundle (${bundle.name})`);
      }
      if (line.package !== undefined) {
        const pack = of("package").find((rule) => rule.name === line.package);
        const pct = dec(pack?.config["discount_percent"] as string | undefined);
        if (pack !== undefined && pct !== null) {
          autoDiscount += pct;
          reasons.push(`package (${pack.name})`);
        }
      }
      const spent = !oneTime && product !== undefined ? of("spend_discount").find((rule) => appliesTo(rule, product, line.sku)) : undefined;
      const spendHit = spent === undefined ? null : spend.get(spent) ?? null;
      if (spendHit !== null && spendHit.percent > 0n) {
        autoDiscount += spendHit.percent;
        reasons.push(`spend of ${formatQuantity(decimalText(spendHit.spend))} ${currency} a year at list, tier from ${formatQuantity(spendHit.from)} (${spendHit.name})`);
      }
      const manualDiscount = dec(line.discount_percent);
      let discount = manualDiscount ?? autoDiscount;
      if (discount > HUNDRED) discount = HUNDRED;
      if (manualDiscount !== null) reasons.push("discount agreed on the line");
      // An agreed total: the discount that takes the line's gross (after tiers and uplift) to it, in place of the rules'.
      if (line.total !== undefined) {
        const target = line.total === undefined ? null : parseDecimal(line.total, TOTAL_DIGITS);
        const derived = target === null ? { problem: `the total ${line.total} is not a number` } : discountForTotal(bands, target, line.total, currency);
        if ("problem" in derived) {
          blockers.push(`${year.label}: ${line.sku}: ${derived.problem}`);
          return;
        }
        discount = derived.percent;
        reasons.push(`discount derived from the agreed total ${formatMoney(derived.target, currency)}`);
        if (!derived.exact) {
          const gap = derived.net - derived.target;
          warnings.push(`${year.label}: ${line.sku}: no discount with at most 6 decimals gives exactly ${formatMoney(derived.target, currency)}; ${decimalText(discount)}% gives ${formatMoney(derived.net, currency)}, ${formatMoney(gap < 0n ? -gap : gap, currency)} ${gap > 0n ? "above" : "below"}`);
        }
      }
      if (manualPrice !== null) reasons.push("price agreed on the line");
      if (listPrice === 0n && manualPrice === null && product?.free_item !== true && !includedFree.has(line.sku) && quantity > 0n && bands.every((band) => band.price === 0n)) {
        warnings.push(`${year.label}: ${line.sku} has a list price of 0, so it is given away; set its price, or put true in the catalogue's free_item column if that is meant`);
      }

      // The strictest limit covering the line decides. What it measures is the line's net against its catalogue list
      // for the months the year covers, so a discount written as an agreed price, a tier price or a stack of rules is
      // measured the same way as a percentage. A line with no catalogue list price is measured by its percentage.
      // Uplift never absorbs discount: in a later year the list is the uplifted list, so a year-1 price carried into
      // year 2 (the uplift waived) shows as a discount (shared with revops-deal-desk).
      const limit = limitsOn("discount_limit", (rule) => appliesTo(rule, product, line.sku))
        .map(({ rule, lapsed: why }) => ({ rule, ...(why === undefined ? {} : { lapsed: why }), max: dec(rule.config["max_percent"] as string) ?? HUNDRED }))
        .sort((a, b) => (a.max < b.max ? -1 : a.max > b.max ? 1 : 0))[0];
      // A custom line (no catalogue product) needs a recorded approval and a feasibility check whenever the rules set
      // an approval policy (any discount limit); its price can't be measured against a list.
      if (custom && limited) {
        approvals.push({ year: year.label, sku: line.sku, discount_percent: "0", shown_percent: "0.00", max_percent: "0", rule: "custom lines need approval", basis: "custom_line", approver: CUSTOM_LINE_APPROVER,
          note: `${description}: ${formatQuantity(decimalText(quantity))} x ${decimalText(price)} ${currency}${discount === 0n ? "" : `, ${decimalText(discount)}% off`}` });
      }
      if (limit !== undefined) {
        const upliftRule = index > 0 ? of("year_uplift").find((rule) => appliesTo(rule, product, line.sku)) : undefined;
        const upliftPct = dec(upliftRule?.config["percent"] as string | undefined);
        // The same uplift as a price at list, so a line at list stays at 0% off.
        const listForYear = listPrice !== null && upliftPct !== null ? uplifted(listPrice, upliftPct, index) : listPrice;
        // Prorated, both sides are the same rounded part-year price, so a line at list stays at 0% off.
        const listTotal = listForYear === null ? 0n : share !== null ? part(listForYear) * quantity * HUNDRED * 12n : listForYear * quantity * HUNDRED * BigInt(recurring ? months : 12);
        if (listTotal > 0n) {
          const netTotal = bands.reduce((sum, band) => sum + band.price * band.quantity * (HUNDRED - discount), 0n) * 12n;
          const off = listTotal - netTotal;
          if (off * HUNDRED > limit.max * listTotal) {
            const exact = off * HUNDRED === discount * listTotal;
            const measured = exact ? discount : divideRounded(off * HUNDRED, listTotal);
            const approver = approverFor(limit.rule, measured);
            approvals.push({ year: year.label, sku: line.sku, discount_percent: decimalText(measured), shown_percent: percentOf(measured, HUNDRED)!, max_percent: decimalText(limit.max), rule: limit.rule.name, basis: exact ? "discount" : "net_vs_list", ...(approver === undefined ? {} : { approver }), ...stands(limit) });
          }
        } else if (discount > limit.max) {
          const approver = approverFor(limit.rule, discount);
          approvals.push({ year: year.label, sku: line.sku, discount_percent: decimalText(discount), shown_percent: percentOf(discount, HUNDRED)!, max_percent: decimalText(limit.max), rule: limit.rule.name, basis: "discount", ...(approver === undefined ? {} : { approver }), ...stands(limit) });
        }
      }
      // What is used above the commitment has a price too, held against the same list and the same limit.
      const overage = dec(line.overage_unit_price);
      if (limit !== undefined && product?.billing === "usage" && overage !== null && listPrice !== null && listPrice > 0n && overage < listPrice && (listPrice - overage) * HUNDRED > limit.max * listPrice) {
        const measured = divideRounded((listPrice - overage) * HUNDRED, listPrice);
        const approver = approverFor(limit.rule, measured);
        approvals.push({ year: year.label, sku: `${OVERAGE_PREFIX}${line.sku}`, discount_percent: decimalText(measured), shown_percent: percentOf(measured, HUNDRED)!, max_percent: decimalText(limit.max), rule: limit.rule.name, basis: "net_vs_list", ...(approver === undefined ? {} : { approver }), ...stands(limit),
          note: `use above the commitment at ${decimalText(overage)} ${currency} a unit, where list is ${decimalText(listPrice)}` });
      }
      let lineNet = 0n;
      bands.forEach((band, at) => {
        // The whole line's catalogue value sits on its first band, so graduated bands are not counted twice.
        const listReference = at === 0 && listPrice !== null ? (share !== null ? lineAmount(quantity, part(listPrice), currency) : divideRounded(lineAmount(quantity, listPrice, currency) * BigInt(recurring ? months : 12), 12n)) : at === 0 ? lineAmount(quantity, price, currency) : 0n;
        const priced: PriceLine = { sku: line.sku, description: band.label, quantity: decimalText(band.quantity), unit_price: decimalText(band.price), ...(discount === 0n ? {} : { discount_percent: decimalText(discount) }), ...(oneTime ? { one_time: true } : {}) };
        lineNet += priceLines([priced], currency).totals.net;
        push(priced, listReference, line.starts_on);
      });
      // The margin floor: the line's net against its cost, for the same part of the year. The strictest floor decides.
      const floor = limitsOn("margin_floor", (rule) => appliesTo(rule, product, line.sku))
        .map(({ rule, lapsed: why }) => ({ rule, ...(why === undefined ? {} : { lapsed: why }), min: dec(rule.config["min_percent"] as string) ?? 0n })).sort((a, b) => (a.min > b.min ? -1 : a.min < b.min ? 1 : 0))[0];
      const unitCost = product?.currency != null && product.currency !== currency ? null : dec(product?.cost);
      if (unitCost === null) {
        if (floor !== undefined) warnings.push(`${year.label}: ${line.sku} has no cost in ${currency}, so the margin floor (${floor.rule.name}) was not checked on it`);
        measured.without.add(line.sku);
      } else {
        const cost = share !== null ? lineAmount(quantity, part(unitCost), currency) : divideRounded(lineAmount(quantity, unitCost, currency) * BigInt(recurring ? months : 12), 12n);
        measured.net += lineNet;
        measured.cost += cost;
        // Below the floor when (net - cost) ÷ net < min, kept in whole numbers so nothing is rounded before the test.
        if (floor !== undefined && (lineNet - cost) * HUNDRED < floor.min * lineNet) {
          const margin = lineNet > 0n ? divideRounded((lineNet - cost) * HUNDRED, lineNet) : null;
          const short = margin === null ? HUNDRED : max(1n, min(HUNDRED, floor.min - margin));
          const approver = floor.rule.config["approver"] as string | undefined;
          approvals.push({ year: year.label, sku: `${MARGIN_PREFIX}${line.sku}`, discount_percent: decimalText(short), shown_percent: percentOf(short, HUNDRED)!, max_percent: decimalText(floor.min), rule: floor.rule.name, basis: "margin",
            ...(approver === undefined ? {} : { approver }), ...stands(floor), note: margin === null ? "the line brings in nothing and has a cost" : `the margin is ${percentOf(margin, HUNDRED)}%` });
        }
      }
      if (reasons.length > 0) notes.push(`${line.sku}: ${reasons.join("; ")}`);

      if (line.upgrade_from !== undefined) {
        const from = catalogue.get(line.upgrade_from.sku);
        const path = of("upgrade").find((rule) => rule.config["from_sku"] === line.upgrade_from?.sku && rule.config["to_sku"] === line.sku);
        const paid = dec(line.upgrade_from.unit_price);
        const fromPrice = paid ?? dec(from?.list_price);
        if (path === undefined) blockers.push(`${year.label}: no upgrade rule from ${line.upgrade_from.sku} to ${line.sku}, so no credit is given; add an upgrade rule or remove upgrade_from`);
        // The credit is a share of a yearly price, so there is never more than a year of it to give back.
        else if (line.upgrade_from.remaining_months > 12) blockers.push(`${year.label}: ${line.upgrade_from.sku}: ${line.upgrade_from.remaining_months} unused months cannot be credited against a yearly price; give the months left of the year already paid for, 12 at most`);
        else if (from === undefined || fromPrice === null) blockers.push(`${year.label}: ${line.upgrade_from.sku} has no list price to credit`);
        else {
          const fromQty = dec(line.upgrade_from.quantity) ?? quantity;
          const pct = dec(path.config["credit_percent"] as string | undefined) ?? HUNDRED;
          // What is left of a yearly price: price × quantity × months left ÷ 12 × the rule's credit share, truncated to
          // millionths, and never more than the line it comes with.
          let credit = (times(fromPrice, fromQty) * BigInt(line.upgrade_from.remaining_months) * pct) / (12n * HUNDRED);
          const cap = lineNet * 10n ** BigInt(6 - minorDigits(currency));
          const asked = credit;
          const capped = credit > cap;
          if (paid === null) warnings.push(`${year.label}: the credit for ${from.sku} is taken at its list price, for the quantity and months the quote gives; give upgrade_from.unit_price when the customer pays less, and check all three against the old order`);
          if (capped) {
            warnings.push(`${year.label}: the credit for ${line.upgrade_from.sku} is capped at the ${line.sku} line's net, ${formatMoney(lineNet, currency)}`);
            credit = cap;
          }
          push({ sku: from.sku, description: `Credit for ${line.upgrade_from.remaining_months} unused months of ${from.name}`, quantity: "1", unit_price: decimalText(-credit), one_time: true }, 0n);
          // One for one and within the line it comes with is the rule's own case. More than that is a deal to look at.
          // A list of what the customer owns, or an earlier year of this quote, says whether there is anything to credit.
          const unknown = quote.owned_skus !== undefined && !quote.owned_skus.includes(from.sku) && !quote.years.slice(0, index).some((one) => one.lines.some((other) => other.sku === from.sku));
          if (capped || fromQty > quantity || unknown) {
            const part = cap <= 0n ? HUNDRED : divideRounded(credit * HUNDRED, cap);
            approvals.push({ year: year.label, sku: `${CREDIT_PREFIX}${from.sku}`, discount_percent: decimalText(part), shown_percent: percentOf(part, HUNDRED)!, max_percent: "0", rule: path.name, basis: "upgrade_credit", approver: DEAL_DESK_APPROVER,
              note: `a credit of ${decimalText(credit)} ${currency} for ${formatQuantity(decimalText(fromQty))} x ${from.sku} against ${formatQuantity(decimalText(quantity))} x ${line.sku}${capped ? `, cut from ${decimalText(asked)} to what the line comes to` : ""}${unknown ? `; ${from.sku} is not in owned_skus` : ""}` });
          }
          notes.push(`${line.sku}: upgrade from ${from.sku}, ${line.upgrade_from.remaining_months} months credited (${path.name})`);
        }
      }
    };
    year.lines.forEach(priceOne);
    for (const bundle of bundles) {
      for (const included of (bundle.config["includes"] as { sku: string; quantity: string }[] | undefined) ?? []) {
        if (onYear.has(included.sku)) continue;
        const product = catalogue.get(included.sku);
        // Something billed once (onboarding, setup) comes free with the first year only.
        if (index > 0 && product?.billing === "one_time") continue;
        if (product === undefined) {
          warnings.push(`${bundle.name} includes ${included.sku}, which is not in the catalogue`);
          continue;
        }
        const quantity = included.quantity ?? "1";
        const oneTime = product.billing === "one_time";
        // Given away for the part of the year the quote covers, never for a full one: its list value is cut like a line's.
        let price = dec(product.list_price) ?? 0n;
        if (!oneTime && product.billing !== "usage" && months < 12) {
          const found = quote.proration === undefined ? null : shareOf(quote, index, months, undefined);
          const share = found === null || "problem" in found ? { num: BigInt(months), den: 12n } : found;
          price = round(price * share.num, share.den, priceDigits(price));
        }
        push({ sku: product.sku, description: `${product.name} (included with ${bundle.name})`, quantity, unit_price: decimalText(price), discount_percent: "100", ...(oneTime ? { one_time: true } : {}) },
          lineAmount(dec(quantity) ?? ONE, price, currency));
      }
    }
    const { lines: priced, totals } = priceLines(out, currency);
    priced.forEach((one, at) => {
      if (one.line.one_time === true) return;
      catalogueList += reference[at] ?? 0n;
      recurringNet += one.total;
    });
    grand = { list: grand.list + totals.list, discount: grand.discount + totals.discount, one_time: grand.one_time + totals.one_time, net: grand.net + totals.net };
    return {
      key: year.key, label: year.label, period: year.period, months,
      lines: priced.map((one, at) => ({ line: one.line, list_minor: one.list.toString(), gross: formatMoney(one.list, currency), discount_minor: one.discount.toString(), discount: formatMoney(one.discount, currency), total_minor: one.total.toString(), total: formatMoney(one.total, currency), ...(starts[at] === undefined ? {} : { starts_on: starts[at] }) })),
      notes, net: formatMoney(totals.net, currency), net_minor: totals.net.toString(),
    };
  });
  // With a limit on discounts, nothing is given away without somebody saying so: a year with nothing on it, or an order for nothing.
  if (limited) {
    const sells = quote.years.some((year) => year.lines.some((line) => (dec(line.quantity) ?? 0n) > 0n));
    const give = (year: string, sku: string, note: string) => approvals.push({ year, sku, discount_percent: "100", shown_percent: "100.00", max_percent: "0", rule: "giving it away needs approval", basis: "giveaway", approver: DEAL_DESK_APPROVER, note });
    for (const [index, year] of quote.years.entries()) if (sells && year.lines.every((line) => dec(line.quantity) === 0n) && monthsOf(quote.term_months, index) > 0) give(year.label, "empty_year", `${year.label} is in the term and nothing is charged for it`);
    const meant = quote.years.every((year) => year.lines.every((line) => catalogue.get(line.sku)?.free_item === true));
    if (sells && grand.net === 0n && !meant && approvals.length === 0 && blockers.length === 0) give("all", "zero_total", "the whole quote comes to nothing");
  }
  if (grand.net < 0n) blockers.push(`the quote's total is ${formatMoney(grand.net, currency)}: credits are larger than what is sold`);
  // Every special term is non-standard: it waits for an approval of that exact text (shared with revops-deal-desk).
  for (const term of quote.special_terms) {
    const shown = term.heading ?? (term.text.length > 60 ? `${term.text.slice(0, 57)}...` : term.text);
    approvals.push({ year: "all", sku: `special_term:${specialTermId(term)}`, discount_percent: "0", shown_percent: "0.00", max_percent: "0", rule: "special terms need approval", basis: "special_term", approver: SPECIAL_TERM_APPROVER, note: shown });
  }
  // Payment terms outside the policy wait for approval of exactly those terms; with a policy, the quote must state them.
  const standard = limitsOn("payment_terms", () => true)[0];
  const terms = standard?.rule;
  if (standard !== undefined) stands(standard);
  if (terms !== undefined && quote.billing === undefined) blockers.push(`${terms.name} sets the standard payment terms, and the quote has no billing terms to check; give billing (frequency, timing, net_days)`);
  else if (terms !== undefined && quote.billing !== undefined) {
    const off = outsidePolicy(terms, quote.billing);
    const approver = (terms.config["approver"] as string | undefined) ?? PAYMENT_TERMS_APPROVER;
    if (off.length > 0) approvals.push({ year: "all", sku: billingId(quote.billing), discount_percent: "0", shown_percent: "0.00", max_percent: "0", rule: terms.name, basis: "payment_terms", approver, note: off.join("; ") });
  }
  if (quote.billing !== undefined && quote.start_on === null) warnings.push("the quote has billing terms and no start_on, so there is no invoice schedule");
  // ACV: the recurring net per year of the term (× 12 ÷ term months); TCV: everything, one-time items and credits included.
  const acv = divideRounded(recurringNet * 12n, BigInt(Math.max(1, quote.term_months)));
  const money = (minor: bigint) => formatMoney(minor, currency);
  const totals: Totals = {
    list: money(grand.list), list_minor: grand.list.toString(), discount: money(grand.discount), discount_minor: grand.discount.toString(),
    one_time: money(grand.one_time), one_time_minor: grand.one_time.toString(), net: money(grand.net), net_minor: grand.net.toString(),
    tcv: money(grand.net), tcv_minor: grand.net.toString(), acv: money(acv), acv_minor: acv.toString(),
    catalogue_list: money(catalogueList), catalogue_list_minor: catalogueList.toString(),
    // The recurring lines' net against the same lines at catalogue list price for the months each year covers.
    effective_discount_percent: percentOf(catalogueList - recurringNet, catalogueList),
  };
  const margin: Margin | undefined = measured.cost === 0n && of("margin_floor").length === 0 ? undefined : {
    net: money(measured.net), net_minor: measured.net.toString(), cost: money(measured.cost), cost_minor: measured.cost.toString(),
    margin_percent: percentOf(measured.net - measured.cost, measured.net), lines_without_cost: [...measured.without].sort(),
  };
  return { years, warnings, blockers, approvals, skipped_rules: skipped, totals, ...(margin === undefined ? {} : { margin }) };
}

/** A package's products as quote lines, tagged with the package; `quantity` in millionths. */
export function expandPackage(rule: Rule, quantity: bigint = ONE): QuoteLine[] {
  return (rule.config["items"] as { sku: string; quantity?: string }[]).map((item) => ({ sku: item.sku, quantity: decimalText(times(dec(item.quantity ?? "1") ?? ONE, quantity)), package: rule.name }));
}

/** A percentage as one canonical text, so "25", "25.0" and "25.00" are the same approval. */
const samePercent = (a: string, b: string) => {
  const x = parseDecimal(a);
  return x !== null && x === parseDecimal(b);
};
export const approvalCovers = (given: { year: string; sku: string; discount_percent: string }, need: Approval): boolean =>
  given.year.trim().toLowerCase() === need.year.trim().toLowerCase() && given.sku === need.sku && samePercent(given.discount_percent, need.discount_percent);

/** Discounts the engine asks approval for that no `approved` entry covers (an approval holds for exactly that discount). */
export function pendingApprovals(priced: Priced, approved: Quote["approved"]): Approval[] {
  return priced.approvals.filter((need) => !approved.some((one) => approvalCovers(one, need)));
}
