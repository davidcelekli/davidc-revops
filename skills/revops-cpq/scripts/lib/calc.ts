import type { Product, Quote, QuoteLine, Rule } from "./types.ts";
import { date, decimal, InputError, integer } from "./check.ts";
import { productsIn, readCatalogue, readRules } from "./inputs.ts";
import { priceQuote } from "./engine.ts";
import { decimalText, formatMoney, minorDigits, parseDecimal, TOTAL_DIGITS } from "./money.ts";

/**
 * One line, priced by the engine with no quote file: a unit price (or a catalogue SKU priced with its tiers and
 * uplift), a quantity, and one of a discount, a discount amount or a total. The answer is the engine's own: gross,
 * discount percent and amount, net, warnings, and whether a discount limit would ask for approval.
 */

export interface CalcOptions {
  unitPrice?: string; sku?: string; catalogue?: string; rules?: string; quantity: string; currency?: string;
  year?: string; termMonths?: string; startOn?: string; discount?: string; discountAmount?: string; total?: string;
}

export function calculate(options: CalcOptions): Record<string, unknown> {
  const modes = [options.discount, options.discountAmount, options.total].filter((one) => one !== undefined);
  if (modes.length !== 1) throw new InputError("give exactly one of --discount, --discount-amount or --total");
  if (options.unitPrice !== undefined && options.sku !== undefined) throw new InputError("give --unit-price or --sku, not both");
  if (options.unitPrice === undefined && options.sku === undefined) throw new InputError("give --unit-price, or --sku with --catalogue and --rules");
  if (options.sku !== undefined && (options.catalogue === undefined || options.rules === undefined)) throw new InputError("--sku needs --catalogue and --rules, so the engine can price it");
  const currency = options.currency ?? "USD";
  if (!/^[A-Z]{3}$/.test(currency)) throw new InputError("--currency must be a three-letter code such as USD");
  const quantity = decimal(options.quantity, "--quantity", { min: 0n });
  const year = options.year === undefined ? 1 : integer(options.year, "--year", 1, 10);
  const termMonths = options.termMonths === undefined ? 12 * year : integer(options.termMonths, "--term-months", 1, 120);
  const years = Math.max(1, Math.ceil(termMonths / 12));
  // Dated rules are checked against the start date; with none they are skipped, and said in rules_skipped.
  const startOn = options.startOn === undefined ? null : date(options.startOn, "--start-on");
  if (year > years) throw new InputError(`--year ${year} is past a ${termMonths}-month term (${years} year${years === 1 ? "" : "s"})`);

  const read = options.catalogue === undefined ? null : readCatalogue(options.catalogue);
  const catalogue = read === null ? new Map<string, Product>() : productsIn(read, currency);
  const rules: Rule[] = options.rules === undefined ? [] : readRules(options.rules).rules;
  const base: QuoteLine = options.sku === undefined
    ? { sku: "CALC", description: "Calculation", quantity, unit_price: decimal(options.unitPrice, "--unit-price", { min: 0n }) }
    : { sku: options.sku, quantity };
  const run = (line: QuoteLine) => {
    const quote: Quote = {
      template: "order_form", currency, term_months: termMonths, start_on: startOn, values: {}, customer: {}, special_terms: [], sections: null, approved: [], signatories: [],
      years: Array.from({ length: years }, (_, index) => ({ key: `year_${index + 1}`, label: `Year ${index + 1}`, lines: index === year - 1 ? [line] : [] })),
    };
    const priced = priceQuote(quote, catalogue, rules, new Set(read?.price_books.keys() ?? []));
    if (priced.blockers.length > 0) throw new InputError(priced.blockers.join("; "), { warnings: priced.warnings });
    return { priced, lines: priced.years[year - 1]!.lines };
  };
  const sum = (values: readonly string[]) => values.reduce((total, one) => total + BigInt(one), 0n);

  let line: QuoteLine;
  if (options.discount !== undefined) line = { ...base, discount_percent: decimal(options.discount, "--discount", { min: 0n, max: 100n }) };
  else if (options.total !== undefined) line = { ...base, total: decimal(options.total, "--total", { whole: TOTAL_DIGITS }) };
  else {
    // A discount amount is a total: the gross less the amount, in the currency's minor units.
    const amount = parseDecimal(decimal(options.discountAmount, "--discount-amount", { min: 0n, whole: TOTAL_DIGITS }), TOTAL_DIGITS)!;
    const scale = 10n ** BigInt(6 - minorDigits(currency));
    if (amount % scale !== 0n) throw new InputError(`--discount-amount ${options.discountAmount} has more decimals than ${currency} allows`);
    const gross = sum(run({ ...base, discount_percent: "0" }).lines.map((one) => one.list_minor));
    if (amount / scale > gross) throw new InputError(`the discount amount ${options.discountAmount} is more than the gross ${formatMoney(gross, currency)}`);
    line = { ...base, total: decimalText((gross - amount / scale) * scale) };
  }
  const { priced, lines } = run(line);
  const gross = sum(lines.map((one) => one.list_minor));
  const discount = sum(lines.map((one) => one.discount_minor));
  const net = sum(lines.map((one) => one.total_minor));
  if (net < 0n) throw new InputError(`the net comes to ${formatMoney(net, currency)}, below zero`);
  // The calculator prices one line in one year, so the empty years around it are its own and give nothing away.
  const approval = priced.approvals.find((one) => one.basis !== "giveaway" || one.sku === "zero_total");
  // A dated discount limit skipped for want of a start date may apply: that is not "no approval needed".
  const unchecked = priced.skipped_rules.filter((one) => one.kind === "discount_limit" && /no start_on/.test(one.reason)).map((one) => one.name);
  return {
    ok: true, currency, quantity, year, term_months: termMonths, start_on: startOn,
    unit_price: lines.length === 1 ? lines[0]!.line.unit_price : null,
    ...(lines.length > 1 ? { bands: lines.map((one) => ({ description: one.line.description, quantity: one.line.quantity, unit_price: one.line.unit_price, gross: one.gross, net: one.total })) } : {}),
    gross: formatMoney(gross, currency), gross_minor: gross.toString(),
    discount_percent: lines[0]?.line.discount_percent ?? "0",
    discount_amount: formatMoney(discount, currency), discount_amount_minor: discount.toString(),
    net: formatMoney(net, currency), net_minor: net.toString(),
    notes: priced.years[year - 1]!.notes, warnings: priced.warnings,
    rules_skipped: priced.skipped_rules.map((one) => ({ name: one.name, reason: one.reason })),
    approval: options.rules === undefined ? null
      : approval !== undefined && !/no start_on/.test(approval.lapsed ?? "") ? { needed: true, discount_percent: approval.discount_percent, shown_percent: approval.shown_percent, max_percent: approval.max_percent, rule: approval.rule, basis: approval.basis, ...(approval.approver === undefined ? {} : { approver: approval.approver }) }
      : unchecked.length > 0 ? { needed: null, not_assessed: `the discount limit${unchecked.length === 1 ? "" : "s"} ${unchecked.join(", ")} ${unchecked.length === 1 ? "is" : "are"} dated and was not checked; give --start-on to check ${unchecked.length === 1 ? "it" : "them"}` }
      : { needed: false },
  };
}
