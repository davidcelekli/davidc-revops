import type { Product, Quote, QuoteLine, QuoteYear, Rule } from "./types.ts";
import { decimalText, formatQuantity, ONE, parseDecimal } from "./money.ts";

/**
 * Which products may be sold together, and in what quantities: the `requires`, `excludes` and `quantity_rule` rules,
 * checked on each year of the quote. A rule at level "block" (the default) is a problem that stops the quote; "warn"
 * is a warning. A product the customer already owns (the quote's `owned_skus`) counts as present, and so does one a
 * bundle includes free. Also here: when a conditional rule applies to a quote (`applies_when`).
 */

const dec = (text: string | undefined) => (text === undefined ? null : parseDecimal(text));
const names = (rule: Rule, sku: string, products: ReadonlyMap<string, Product>) => {
  const family = products.get(sku)?.family;
  return rule.skus.includes(sku) || (family != null && rule.families.includes(family));
};

export interface ConfigurationResult { blockers: string[]; warnings: string[] }

/** The quantity of each SKU bought on a year, over all its lines. Lines with no quantity are left out. */
export function quantitiesOf(lines: readonly QuoteLine[]): Map<string, bigint> {
  const out = new Map<string, bigint>();
  for (const line of lines) {
    const quantity = dec(line.quantity) ?? 0n;
    if (quantity > 0n) out.set(line.sku, (out.get(line.sku) ?? 0n) + quantity);
  }
  return out;
}

export function checkConfiguration(year: QuoteYear, owned: readonly string[], included: readonly string[], rules: readonly Rule[], products: ReadonlyMap<string, Product>): ConfigurationResult {
  const out: ConfigurationResult = { blockers: [], warnings: [] };
  const bought = quantitiesOf(year.lines);
  const present = new Set([...bought.keys(), ...owned, ...included]);
  for (const rule of rules) {
    const say = (message: string) => {
      const reason = rule.config["reason"] as string | undefined;
      out[rule.config["level"] === "warn" ? "warnings" : "blockers"].push(`${year.label}: ${message} (${rule.name}${reason === undefined ? "" : `: ${reason}`})`);
    };
    const triggers = [...bought.keys()].filter((sku) => names(rule, sku, products));
    if (triggers.length === 0) continue;
    if (rule.kind === "requires") {
      const all = (rule.config["all_of"] as string[] | undefined) ?? [];
      const any = (rule.config["any_of"] as string[] | undefined) ?? [];
      const missing = all.filter((sku) => !present.has(sku));
      if (missing.length > 0) say(`${triggers.join(", ")} needs ${missing.join(" and ")}, which ${missing.length === 1 ? "is" : "are"} not on the quote or owned`);
      if (any.length > 0 && !any.some((sku) => present.has(sku))) say(`${triggers.join(", ")} needs one of ${any.join(", ")}, and none is on the quote or owned`);
    } else if (rule.kind === "excludes") {
      const clash = (rule.config["skus"] as string[]).filter((sku) => present.has(sku));
      for (const trigger of triggers) {
        const others = clash.filter((sku) => sku !== trigger);
        if (others.length > 0) say(`${trigger} cannot be sold with ${others.join(", ")}`);
      }
    } else if (rule.kind === "quantity_rule") {
      const show = (value: bigint) => formatQuantity(decimalText(value));
      const least = dec(rule.config["min"] as string | undefined);
      const most = dec(rule.config["max"] as string | undefined);
      const step = dec(rule.config["multiple_of"] as string | undefined);
      const match = rule.config["match_sku"] as string | undefined;
      for (const sku of triggers) {
        const quantity = bought.get(sku)!;
        if (least !== null && quantity < least) say(`${sku} has a quantity of ${show(quantity)}, below the least allowed, ${show(least)}`);
        if (most !== null && quantity > most) say(`${sku} has a quantity of ${show(quantity)}, above the most allowed, ${show(most)}`);
        if (step !== null && quantity % step !== 0n) say(`${sku} is sold in multiples of ${show(step)}, and the quantity is ${show(quantity)}`);
        if (match !== undefined && match !== sku && quantity !== (bought.get(match) ?? 0n)) say(`${sku} must have the same quantity as ${match}: ${show(quantity)} against ${show(bought.get(match) ?? 0n)}`);
      }
    }
  }
  return out;
}

/**
 * Does a rule with `applies_when` apply to this quote? `true`, `false`, or `null` when the quote does not say (no
 * billing terms, or no such customer value). A limit that cannot be ruled out applies; a discount that cannot be
 * confirmed is not given. So a missing fact never loosens a price.
 */
export function conditionHolds(rule: Rule, quote: Pick<Quote, "billing" | "customer">): boolean | null {
  const when = rule.config["applies_when"] as { billing_frequency?: string[]; customer?: Record<string, string[]> } | undefined;
  if (when === undefined) return true;
  const results: (boolean | null)[] = [];
  if (when.billing_frequency !== undefined) results.push(quote.billing === undefined ? null : when.billing_frequency.includes(quote.billing.frequency));
  for (const [key, allowed] of Object.entries(when.customer ?? {})) {
    const value = quote.customer[key]?.trim().toLowerCase();
    results.push(value === undefined || value === "" ? null : allowed.some((one) => one.trim().toLowerCase() === value));
  }
  return results.includes(false) ? false : results.includes(null) ? null : true;
}

export interface SpendTier { name: string; from: string; percent: bigint; spend: bigint }
/**
 * The spend discount a year reaches: the covered recurring and usage lines at catalogue list price for a full year,
 * before any discount, against the rule's tiers.
 */
export function spendTier(rule: Rule, year: QuoteYear, products: ReadonlyMap<string, Product>, covers: (rule: Rule, product: Product | undefined, sku: string) => boolean): SpendTier | null {
  let spend = 0n;
  for (const line of year.lines) {
    const product = products.get(line.sku);
    if (product === undefined || line.one_time === true || product.billing === "one_time" || !covers(rule, product, line.sku)) continue;
    spend += ((dec(line.quantity) ?? 0n) * (dec(product.list_price ?? undefined) ?? 0n)) / ONE;
  }
  const tiers = (rule.config["tiers"] as { from: string; discount_percent: string }[]).map((one) => ({ at: dec(one.from) ?? 0n, percent: dec(one.discount_percent) ?? 0n }));
  const hit = tiers.filter((one) => spend >= one.at).sort((a, b) => (a.at < b.at ? 1 : -1))[0];
  return hit === undefined ? null : { name: rule.name, from: decimalText(hit.at), percent: hit.percent, spend };
}
