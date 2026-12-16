import { readFileSync } from "node:fs";
import { extname } from "node:path";
import type { Approved, Product, Quote, QuoteLine, QuoteYear, Rule, RuleKind, Signatory, SpecialTerm } from "./types.ts";
import { RULE_KINDS } from "./types.ts";
import { csvObjects } from "./csv.ts";
import { array, bool, date, decimal, fail, InputError, integer, KEY, object, VALUE_KEY_PATTERN, oneOf, optionalDate, optionalDecimal, optionalText, readStamp, text, textRecord, valueKeyProblem } from "./check.ts";
import { decimalText, parseDecimal, TOTAL_DIGITS } from "./money.ts";
import { readSections } from "./sections.ts";
import { FREQUENCIES, readBilling, TIMINGS } from "./billing.ts";
import { BLANK_KINDS } from "./wording.ts";

/**
 * Reading the catalogue, the pricing rules and a quote, from CSV or JSON. The catalogue and the rules are CSV so RevOps
 * people can edit them in a spreadsheet; JSON (a list of objects with the same keys) works too.
 */

function readFile(path: string, what: string): string {
  try {
    return readFileSync(path, "utf8");
  } catch {
    throw new InputError(`cannot read the ${what} file ${path}`);
  }
}

function rowsOf(path: string, what: string): { header: string[] | null; rows: Record<string, unknown>[] } {
  const raw = readFile(path, what);
  if (extname(path).toLowerCase() === ".json") {
    let parsed: unknown;
    try {
      parsed = JSON.parse(raw);
    } catch {
      throw new InputError(`the ${what} file is not valid JSON`);
    }
    return { header: null, rows: array(parsed, what).map((row, index) => object(row, `${what} item ${index + 1}`)) };
  }
  return csvObjects(raw);
}

export const PRODUCT_COLUMNS = ["sku", "name", "family", "description", "list_price", "unit", "billing", "active", "currency", "cost", "free_item"] as const;
export const RULE_COLUMNS = ["name", "kind", "skus", "families", "priority", "active", "starts_on", "ends_on", "config"] as const;
const BILLING = ["recurring", "one_time", "usage"] as const;
const cellText = (value: unknown) => (value === undefined || value === null ? "" : typeof value === "string" ? value.trim() : String(value));

export interface ProductRow { row: number; product: Product }
/** `price_books`: the SKUs listed once per currency, each row with its own currency; not duplicates. */
export interface Catalogue { products: Map<string, Product>; rows: ProductRow[]; duplicates: string[]; price_books: Map<string, Map<string, Product>> }

/** The catalogue as a quote in `currency` sees it: for a SKU with a price per currency, that currency's row. */
export function productsIn(catalogue: Catalogue, currency: string): Map<string, Product> {
  if (catalogue.price_books.size === 0) return catalogue.products;
  return new Map([...catalogue.products].map(([sku, first]) => [sku, catalogue.price_books.get(sku)?.get(currency) ?? first]));
}

/** One catalogue row (CSV cells or a JSON object), checked and defaults filled; throws an InputError naming `where`. */
export function readProductRow(raw: Record<string, unknown>, where: string): Product {
  const sku = text(cellText(raw["sku"]), `${where} sku`, { min: 1, max: 60 });
  const price = cellText(raw["list_price"]);
  const billing = cellText(raw["billing"]).toLowerCase().replace(/[\s-]+/g, "_");
  const currency = cellText(raw["currency"]).toUpperCase();
  const cost = cellText(raw["cost"]);
  return {
    sku, name: text(cellText(raw["name"]) || sku, `${where} name`, { max: 200 }),
    family: cellText(raw["family"]) === "" ? null : text(cellText(raw["family"]), `${where} family`, { max: 100 }),
    description: text(cellText(raw["description"]), `${where} description`, { max: 4000 }),
    list_price: price === "" ? null : decimal(price, `${where} list_price`, { min: 0n }),
    unit: cellText(raw["unit"]) || "unit",
    billing: billing === "" ? "recurring" : oneOf(billing, `${where} billing`, BILLING),
    active: bool(raw["active"], `${where} active`, true),
    currency: currency === "" ? null : text(currency, `${where} currency`, { pattern: /^[A-Z]{3}$/, hint: "must be a three-letter currency code" }),
    ...(cost === "" ? {} : { cost: decimal(cost, `${where} cost`, { min: 0n }) }),
    ...(bool(raw["free_item"], `${where} free_item`, false) ? { free_item: true as const } : {}),
  };
}

/** The catalogue: every row checked; a SKU used twice keeps its first row and is said. */
export function readCatalogue(path: string): Catalogue {
  const { header, rows } = rowsOf(path, "catalogue");
  if (header !== null) {
    const missing = ["sku", "name", "list_price"].filter((name) => !header.includes(name));
    if (missing.length > 0) throw new InputError(`the catalogue needs the column${missing.length > 1 ? "s" : ""} ${missing.join(", ")} (header: ${PRODUCT_COLUMNS.join(",")})`);
  }
  const products = new Map<string, Product>();
  const out: ProductRow[] = [];
  const duplicates: string[] = [];
  rows.forEach((raw, index) => {
    const where = `catalogue row ${index + (header === null ? 1 : 2)}`;
    if (header === null) object(raw, where, PRODUCT_COLUMNS);
    const product = readProductRow(raw, where);
    const sku = product.sku;
    out.push({ row: index + (header === null ? 1 : 2), product });
    if (!products.has(sku)) products.set(sku, product);
  });
  // A SKU on several rows is a price book when every row names its own currency; otherwise it is a duplicate.
  const price_books = new Map<string, Map<string, Product>>();
  const bySku = new Map<string, Product[]>();
  for (const { product } of out) bySku.set(product.sku, [...(bySku.get(product.sku) ?? []), product]);
  for (const [sku, own] of bySku) {
    if (own.length < 2) continue;
    const book = new Map(own.flatMap((one) => (one.currency === null ? [] : [[one.currency, one] as const])));
    if (book.size === own.length) price_books.set(sku, book);
  }
  const seen = new Set<string>();
  for (const { product } of out) {
    if (seen.has(product.sku) && !price_books.has(product.sku)) duplicates.push(product.sku);
    seen.add(product.sku);
  }
  return { products, rows: out, duplicates, price_books };
}

const list = (value: unknown) => cellText(value).split(/[,;|]/).map((one) => one.trim()).filter(Boolean);

/** A rule's settings for its kind, defaults filled; throws an InputError naming what does not read. */
export function readRuleConfig(kind: RuleKind, value: unknown, path: string): Record<string, unknown> {
  const pct = (one: unknown, where: string) => decimal(one, where, { min: 0n, max: 100n });
  const sku = (one: unknown, where: string) => text(one, where, { min: 1, max: 60 });
  const item = (one: unknown, where: string) => {
    const raw = object(one, where, ["sku", "quantity"]);
    return { sku: sku(raw["sku"], `${where}.sku`), quantity: raw["quantity"] === undefined ? "1" : decimal(raw["quantity"], `${where}.quantity`, { min: 0n }) };
  };
  const skus = (one: unknown, where: string) => array(one, where, 1, 50).map((each, index) => sku(each, `${where}[${index + 1}]`));
  const currencyOf = (raw: Record<string, unknown>) => (raw["currency"] === undefined ? {} : { currency: text(raw["currency"], `${path}.currency`, { pattern: /^[A-Z]{3}$/, hint: "must be a three-letter currency code" }) });
  // How much a broken rule matters, and the words a person reads beside it.
  const levelOf = (raw: Record<string, unknown>) => ({
    level: raw["level"] === undefined ? "block" : oneOf(raw["level"], `${path}.level`, ["block", "warn"] as const),
    ...(raw["reason"] === undefined ? {} : { reason: text(raw["reason"], `${path}.reason`, { min: 1, max: 300 }) }),
  });
  const approverOf = (raw: Record<string, unknown>) => (raw["approver"] === undefined ? {} : { approver: text(raw["approver"], `${path}.approver`, { min: 1, max: 100 }) });
  const whenOf = (raw: Record<string, unknown>) => {
    if (raw["applies_when"] === undefined) return {};
    const where = `${path}.applies_when`;
    const when = object(raw["applies_when"], where, ["billing_frequency", "customer"]);
    if (Object.keys(when).length === 0) fail(where, "needs billing_frequency or customer");
    const customer = when["customer"] === undefined ? undefined : Object.fromEntries(Object.entries(object(when["customer"], `${where}.customer`)).map(([key, allowed]) =>
      [key, array(allowed, `${where}.customer.${key}`, 1, 50).map((one, index) => text(one, `${where}.customer.${key}[${index + 1}]`, { min: 1, max: 200 }))]));
    return { applies_when: {
      ...(when["billing_frequency"] === undefined ? {} : { billing_frequency: array(when["billing_frequency"], `${where}.billing_frequency`, 1, 5).map((one, index) => oneOf(one, `${where}.billing_frequency[${index + 1}]`, FREQUENCIES)) }),
      ...(customer === undefined ? {} : { customer }),
    } };
  };
  switch (kind) {
    case "requires": {
      const raw = object(value, path, ["all_of", "any_of", "level", "reason"]);
      if (raw["all_of"] === undefined && raw["any_of"] === undefined) fail(path, "needs all_of or any_of");
      return { ...(raw["all_of"] === undefined ? {} : { all_of: skus(raw["all_of"], `${path}.all_of`) }), ...(raw["any_of"] === undefined ? {} : { any_of: skus(raw["any_of"], `${path}.any_of`) }), ...levelOf(raw) };
    }
    case "excludes": {
      const raw = object(value, path, ["skus", "level", "reason"]);
      return { skus: skus(raw["skus"], `${path}.skus`), ...levelOf(raw) };
    }
    case "quantity_rule": {
      const raw = object(value, path, ["min", "max", "multiple_of", "match_sku", "level", "reason"]);
      const number = (key: string) => (raw[key] === undefined ? {} : { [key]: decimal(raw[key], `${path}.${key}`, { min: 0n }) });
      const out: Record<string, unknown> = { ...number("min"), ...number("max"), ...number("multiple_of"), ...(raw["match_sku"] === undefined ? {} : { match_sku: sku(raw["match_sku"], `${path}.match_sku`) }) };
      if (Object.keys(out).length === 0) fail(path, "needs min, max, multiple_of or match_sku");
      if (out["multiple_of"] !== undefined && parseDecimal(out["multiple_of"] as string) === 0n) fail(`${path}.multiple_of`, "must be above 0");
      if (out["min"] !== undefined && out["max"] !== undefined && parseDecimal(out["min"] as string)! > parseDecimal(out["max"] as string)!) fail(`${path}.max`, "is below min");
      return { ...out, ...levelOf(raw) };
    }
    case "spend_discount": {
      const raw = object(value, path, ["tiers", "currency", "applies_when"]);
      return { tiers: array(raw["tiers"], `${path}.tiers`, 1, 20).map((one, index) => {
        const where = `${path}.tiers[${index + 1}]`;
        const tier = object(one, where, ["from", "discount_percent"]);
        return { from: decimal(tier["from"], `${where}.from`, { min: 0n }), discount_percent: pct(tier["discount_percent"], `${where}.discount_percent`) };
      }), ...currencyOf(raw), ...whenOf(raw) };
    }
    case "margin_floor": {
      const raw = object(value, path, ["min_percent", "approver"]);
      return { min_percent: pct(raw["min_percent"], `${path}.min_percent`), ...approverOf(raw) };
    }
    case "legal_wording": {
      const raw = object(value, path, ["approver", "special_terms_approver", "custom_lines_approver", "approved_templates", "standard_values"]);
      const one = (given: unknown, where: string) => text(given, where, { min: 1, max: 100 });
      const each = <T>(given: unknown, where: string, read: (item: unknown, at: string) => T) => Object.fromEntries(Object.entries(object(given, where)).map(([key, item]) => [key, read(item, `${where}.${key}`)]));
      const titles = (key: "approver" | "special_terms_approver" | "custom_lines_approver") => (raw[key] === undefined ? {} : { [key]: Array.isArray(raw[key]) ? array(raw[key], `${path}.${key}`, 1, 10).map((item, index) => one(item, `${path}.${key}[${index + 1}]`)) : [one(raw[key], `${path}.${key}`)] });
      return {
        ...titles("approver"), ...titles("special_terms_approver"), ...titles("custom_lines_approver"),
        ...(raw["approved_templates"] === undefined ? {} : { approved_templates: each(raw["approved_templates"], `${path}.approved_templates`, (item, at) => array(item, at, 0, 50).map((hash, index) => text(hash, `${at}[${index + 1}]`, { pattern: /^[0-9a-f]{64}$/, hint: "must be the 64-character wording_hash template.ts show prints" }))) }),
        ...(raw["standard_values"] === undefined ? {} : { standard_values: each(raw["standard_values"], `${path}.standard_values`, (item, at) => (typeof item === "string" ? oneOf(item, at, BLANK_KINDS) : array(item, at, 1, 100).map((value, index) => text(value, `${at}[${index + 1}]`, { min: 1, max: 4000 })))) }),
      };
    }
    case "payment_terms": {
      const raw = object(value, path, ["max_net_days", "frequencies", "timing", "approver"]);
      const out = {
        ...(raw["max_net_days"] === undefined ? {} : { max_net_days: integer(raw["max_net_days"], `${path}.max_net_days`, 0, 365) }),
        ...(raw["frequencies"] === undefined ? {} : { frequencies: array(raw["frequencies"], `${path}.frequencies`, 1, 5).map((one, index) => oneOf(one, `${path}.frequencies[${index + 1}]`, FREQUENCIES)) }),
        ...(raw["timing"] === undefined ? {} : { timing: array(raw["timing"], `${path}.timing`, 1, 2).map((one, index) => oneOf(one, `${path}.timing[${index + 1}]`, TIMINGS)) }),
      };
      if (Object.keys(out).length === 0) fail(path, "needs max_net_days, frequencies or timing");
      return { ...out, ...approverOf(raw) };
    }
    case "volume_tier": {
      const raw = object(value, path, ["mode", "tiers", "currency"]);
      const tiers = array(raw["tiers"], `${path}.tiers`, 1, 20).map((one, index) => {
        const where = `${path}.tiers[${index + 1}]`;
        const tier = object(one, where, ["from", "unit_price", "discount_percent"]);
        const unitPrice = optionalDecimal(tier["unit_price"], `${where}.unit_price`, { min: 0n });
        const discount = tier["discount_percent"] === undefined ? undefined : pct(tier["discount_percent"], `${where}.discount_percent`);
        if (unitPrice === undefined && discount === undefined) fail(where, "needs a unit_price or a discount_percent");
        return { from: decimal(tier["from"], `${where}.from`, { min: 0n }), ...(unitPrice === undefined ? {} : { unit_price: unitPrice }), ...(discount === undefined ? {} : { discount_percent: discount }) };
      });
      return { mode: raw["mode"] === undefined ? "volume" : oneOf(raw["mode"], `${path}.mode`, ["volume", "graduated"] as const), tiers, ...currencyOf(raw) };
    }
    case "term_discount": {
      const raw = object(value, path, ["min_months", "discount_percent", "applies_when"]);
      return { min_months: integer(raw["min_months"], `${path}.min_months`, 1, 120), discount_percent: pct(raw["discount_percent"], `${path}.discount_percent`), ...whenOf(raw) };
    }
    case "bundle": {
      const raw = object(value, path, ["skus", "discount_percent", "includes", "min_quantity"]);
      return {
        ...(raw["min_quantity"] === undefined ? {} : { min_quantity: decimal(raw["min_quantity"], `${path}.min_quantity`, { min: 0n }) }),
        skus: array(raw["skus"], `${path}.skus`, 2, 20).map((one, index) => sku(one, `${path}.skus[${index + 1}]`)),
        discount_percent: raw["discount_percent"] === undefined ? "0" : pct(raw["discount_percent"], `${path}.discount_percent`),
        includes: raw["includes"] === undefined ? [] : array(raw["includes"], `${path}.includes`, 0, 20).map((one, index) => item(one, `${path}.includes[${index + 1}]`)),
      };
    }
    case "package": {
      const raw = object(value, path, ["items", "discount_percent"]);
      return {
        items: array(raw["items"], `${path}.items`, 1, 30).map((one, index) => item(one, `${path}.items[${index + 1}]`)),
        ...(raw["discount_percent"] === undefined ? {} : { discount_percent: pct(raw["discount_percent"], `${path}.discount_percent`) }),
      };
    }
    case "upgrade": {
      const raw = object(value, path, ["from_sku", "to_sku", "credit_percent"]);
      return { from_sku: sku(raw["from_sku"], `${path}.from_sku`), to_sku: sku(raw["to_sku"], `${path}.to_sku`), credit_percent: raw["credit_percent"] === undefined ? "100" : pct(raw["credit_percent"], `${path}.credit_percent`) };
    }
    case "discount_limit": {
      const raw = object(value, path, ["max_percent", "approvers", "applies_when"]);
      const max_percent = pct(raw["max_percent"], `${path}.max_percent`);
      if (raw["approvers"] === undefined) return { max_percent, ...whenOf(raw) };
      // Who approves above the limit, band by band: each up_to is inclusive ("up to 30%"), ascending, the last at 100.
      let floor = parseDecimal(max_percent)!;
      const approvers = array(raw["approvers"], `${path}.approvers`, 1, 10).map((one, index) => {
        const where = `${path}.approvers[${index + 1}]`;
        const band = object(one, where, ["up_to", "approver"]);
        const upTo = pct(band["up_to"], `${where}.up_to`);
        if (parseDecimal(upTo)! <= floor) fail(`${where}.up_to`, `must be above ${decimalText(floor)} (the limit, or the band before)`);
        floor = parseDecimal(upTo)!;
        // An approver title the rank scale can't read keeps the limit in force (a skipped limit would fail open);
        // every approval against it is then refused, with the reason (approvals.ts).
        return { up_to: upTo, approver: text(band["approver"], `${where}.approver`, { min: 1, max: 100 }) };
      });
      if (floor !== 100n * 1_000_000n) fail(`${path}.approvers`, "the last band must go up to 100");
      return { max_percent, approvers, ...whenOf(raw) };
    }
    case "minimum": {
      const raw = object(value, path, ["min_quantity"]);
      return { min_quantity: decimal(raw["min_quantity"], `${path}.min_quantity`, { min: 0n }) };
    }
    case "year_uplift": {
      const raw = object(value, path, ["percent"]);
      return { percent: decimal(raw["percent"], `${path}.percent`, { min: -100n, max: 100n }) };
    }
  }
}

/** `inactive`: the row says it is switched off, so nobody relies on it. */
export interface RuleProblem { row: number; name: string; kind: string; reason: string; inactive?: true }
/** The kinds that send a quote to an approver. */
const APPROVES: ReadonlySet<string> = new Set<RuleKind>(["discount_limit", "margin_floor", "payment_terms", "legal_wording"]);
/** Does a row that does not read hold quotes back? One that asks for approval does, and so does one whose kind is unknown: it may be one. */
export const holdsBack = (problem: RuleProblem): boolean => problem.inactive !== true && (APPROVES.has(problem.kind) || !(RULE_KINDS as readonly string[]).includes(problem.kind));
export interface RuleSet { rules: Rule[]; rows: { row: number; rule: Rule }[]; problems: RuleProblem[] }

/** One rule row (CSV cells or a JSON object), checked and its settings read for its kind; throws an InputError naming `where`. */
export function readRuleRow(raw: Record<string, unknown>, where: string): Rule {
  const name = text(cellText(raw["name"]), `${where} name`, { min: 1, max: 200 });
  const kind = oneOf(cellText(raw["kind"]), `${where} kind`, RULE_KINDS);
  let config: unknown = raw["config"];
  if (typeof config === "string") {
    const trimmed = config.trim();
    try {
      config = trimmed === "" ? {} : JSON.parse(trimmed);
    } catch {
      fail(`${where} config`, "is not valid JSON");
    }
  }
  const skus = list(raw["skus"]);
  const families = list(raw["families"]);
  // These say something about the products they name; one that names none would hit every quote.
  if ((kind === "requires" || kind === "excludes" || kind === "quantity_rule") && skus.length + families.length === 0) fail(`${where} skus`, `a ${kind} rule must name the SKUs or families it is about`);
  return {
    name, kind, skus, families,
    priority: cellText(raw["priority"]) === "" ? 0 : integer(raw["priority"], `${where} priority`, -1_000_000, 1_000_000),
    active: bool(raw["active"], `${where} active`, true),
    starts_on: optionalDate(cellText(raw["starts_on"]), `${where} starts_on`), ends_on: optionalDate(cellText(raw["ends_on"]), `${where} ends_on`),
    config: readRuleConfig(kind, config ?? {}, `${where} config`),
  };
}

/** The rules: a rule whose settings do not read is listed with its problem and never applied. */
export function readRules(path: string): RuleSet {
  const { header, rows } = rowsOf(path, "rules");
  if (header !== null) {
    const missing = ["name", "kind", "config"].filter((name) => !header.includes(name));
    if (missing.length > 0) throw new InputError(`the rules file needs the column${missing.length > 1 ? "s" : ""} ${missing.join(", ")} (header: ${RULE_COLUMNS.join(",")})`);
  }
  const rules: Rule[] = [];
  const kept: { row: number; rule: Rule }[] = [];
  const problems: RuleProblem[] = [];
  rows.forEach((raw, index) => {
    const row = index + (header === null ? 1 : 2);
    const where = `rules row ${row}`;
    if (header === null) object(raw, where, RULE_COLUMNS);
    const name = text(cellText(raw["name"]), `${where} name`, { min: 1, max: 200 });
    try {
      const rule = readRuleRow(raw, where);
      rules.push(rule);
      kept.push({ row, rule });
    } catch (thrown) {
      if (!(thrown instanceof InputError)) throw thrown;
      problems.push({ row, name, kind: cellText(raw["kind"]), reason: thrown.message, ...(/^(?:false|no|0|n)$/i.test(cellText(raw["active"])) ? { inactive: true as const } : {}) });
    }
  });
  return { rules, rows: kept, problems };
}

// ------------------------------------------------------------------- the quote

export const PRORATIONS = ["monthly", "daily"] as const;
const LINE_KEYS = ["sku", "quantity", "unit_price", "discount_percent", "total", "description", "one_time", "package", "upgrade_from", "overage_unit_price", "unused_commitment", "starts_on"] as const;
export function readLine(value: unknown, path: string, partial = false): Partial<QuoteLine> {
  const raw = object(value, path, LINE_KEYS);
  const out: Partial<QuoteLine> = {};
  if (raw["sku"] !== undefined || !partial) out.sku = text(raw["sku"], `${path}.sku`, { min: 1, max: 60 });
  // No negative quantity or price on a quote line: the only credits are the ones the engine makes (upgrade_from).
  if (raw["quantity"] !== undefined) out.quantity = decimal(raw["quantity"], `${path}.quantity`, { min: 0n });
  else if (!partial) out.quantity = "1";
  const unitPrice = optionalDecimal(raw["unit_price"], `${path}.unit_price`, { min: 0n });
  if (unitPrice !== undefined) out.unit_price = unitPrice;
  const discount = optionalDecimal(raw["discount_percent"], `${path}.discount_percent`, { min: 0n, max: 100n });
  if (discount !== undefined) out.discount_percent = discount;
  // A total below zero or above the line's gross is the engine's problem to say, with the amounts; here it must be a number.
  const total = optionalDecimal(raw["total"], `${path}.total`, { whole: TOTAL_DIGITS });
  if (total !== undefined) out.total = total;
  const description = optionalText(raw["description"], `${path}.description`, { max: 500 });
  if (description !== undefined) out.description = description;
  if (raw["one_time"] !== undefined) out.one_time = bool(raw["one_time"], `${path}.one_time`, false);
  const pack = optionalText(raw["package"], `${path}.package`, { max: 200 });
  if (pack !== undefined) out.package = pack;
  const overage = optionalDecimal(raw["overage_unit_price"], `${path}.overage_unit_price`, { min: 0n });
  if (overage !== undefined) out.overage_unit_price = overage;
  const unused = optionalText(raw["unused_commitment"], `${path}.unused_commitment`, { max: 500 });
  if (unused !== undefined) out.unused_commitment = unused;
  if (raw["starts_on"] !== undefined) out.starts_on = date(raw["starts_on"], `${path}.starts_on`);
  if (raw["upgrade_from"] !== undefined) {
    const up = object(raw["upgrade_from"], `${path}.upgrade_from`, ["sku", "quantity", "remaining_months", "unit_price"]);
    const quantity = optionalDecimal(up["quantity"], `${path}.upgrade_from.quantity`, { min: 0n });
    const paid = optionalDecimal(up["unit_price"], `${path}.upgrade_from.unit_price`, { min: 0n });
    out.upgrade_from = { ...(paid === undefined ? {} : { unit_price: paid }), sku: text(up["sku"], `${path}.upgrade_from.sku`, { min: 1, max: 60 }), ...(quantity === undefined ? {} : { quantity }), remaining_months: integer(up["remaining_months"], `${path}.upgrade_from.remaining_months`, 0, 120) };
  }
  return out;
}

export const SPECIAL_TERM = (value: unknown, path: string): SpecialTerm => {
  const raw = object(value, path, ["heading", "text"]);
  const heading = optionalText(raw["heading"], `${path}.heading`, { max: 200 });
  return { ...(heading === undefined ? {} : { heading }), text: text(raw["text"], `${path}.text`, { min: 1, max: 10_000 }) };
};
export const SIGNATORY = (value: unknown, path: string): Signatory => {
  const raw = object(value, path, ["role", "name", "email", "title", "label"]);
  const title = optionalText(raw["title"], `${path}.title`, { max: 200 });
  const label = optionalText(raw["label"], `${path}.label`, { max: 200 });
  return {
    role: text(raw["role"], `${path}.role`, { pattern: KEY, hint: "must be a role slug such as client" }),
    name: text(raw["name"], `${path}.name`, { min: 1, max: 200 }),
    email: text(raw["email"], `${path}.email`, { max: 320, pattern: /^[^\s@]+@[^\s@]+\.[^\s@]+$/, hint: "must be an email address" }),
    ...(title === undefined ? {} : { title }), ...(label === undefined ? {} : { label }),
  };
};

const QUOTE_KEYS = ["template", "currency", "term_months", "start_on", "years", "lines", "customer", "values", "special_terms", "sections", "approved", "approved_free_text", "signatories", "name", "renewal_uplift_percent", "opportunity_id", "opportunity_stage", "billing", "proration", "owned_skus"] as const;

/** A quote from its JSON: years of lines, or `lines` for one year per twelve months of the term. */
export function readQuote(value: unknown, path = "quote"): Quote {
  const raw = object(value, path, QUOTE_KEYS);
  // Never assumed, like the currency: twelve months nobody asked for is a commitment.
  const term_months = raw["term_months"] === undefined || raw["term_months"] === null || raw["term_months"] === "" ? fail(`${path}.term_months`, "is missing; give the term in months, such as 12 (none is assumed)") : integer(raw["term_months"], `${path}.term_months`, 1, 120);
  let years: QuoteYear[];
  const lineList = (one: unknown, where: string) => array(one, where, 0, 50).map((line, index) => readLine(line, `${where}[${index + 1}]`) as QuoteLine);
  if (raw["years"] !== undefined) {
    if (raw["lines"] !== undefined) fail(path, "give years or lines, not both");
    years = array(raw["years"], `${path}.years`, 1, 10).map((one, index) => {
      const where = `${path}.years[${index + 1}]`;
      const year = object(one, where, ["key", "label", "period", "lines"]);
      const period = optionalText(year["period"], `${where}.period`, { max: 200 });
      return {
        key: year["key"] === undefined ? `year_${index + 1}` : text(year["key"], `${where}.key`, { pattern: KEY, hint: "must be a key such as year_1" }),
        label: year["label"] === undefined ? `Year ${index + 1}` : text(year["label"], `${where}.label`, { min: 1, max: 200 }),
        ...(period === undefined ? {} : { period }),
        lines: year["lines"] === undefined ? [] : lineList(year["lines"], `${where}.lines`),
      };
    });
  } else {
    const lines = raw["lines"] === undefined ? [] : lineList(raw["lines"], `${path}.lines`);
    years = Array.from({ length: Math.max(1, Math.ceil(term_months / 12)) }, (_, index) => ({ key: `year_${index + 1}`, label: `Year ${index + 1}`, lines: lines.map((line) => ({ ...line })) }));
  }
  const keys = new Set<string>();
  for (const year of years) {
    if (keys.has(year.key)) fail(`${path}.years`, `the key ${year.key} is used twice`);
    keys.add(year.key);
  }
  // An approval names its year by the label, so two years may not share one.
  const labels = new Set<string>();
  for (const year of years) {
    const label = year.label.trim().replace(/\s+/g, " ").toLowerCase();
    if (labels.has(label)) fail(`${path}.years`, `the label "${year.label}" is used twice; an approval names its year by the label, so each needs its own`);
    labels.add(label);
  }
  const approved: Approved[] = raw["approved"] === undefined ? [] : array(raw["approved"], `${path}.approved`, 0, 200).map((one, index) => {
    const where = `${path}.approved[${index + 1}]`;
    const entry = object(one, where, ["year", "sku", "discount_percent", "by", "role", "roles", "at", "expires_on", "quote_hash", "wording_hash", "free_text_hash", "terms_hash", "requested_at", "decided_at"]);
    const role = optionalText(entry["role"], `${where}.role`, { max: 200 });
    const at = entry["at"] === undefined ? undefined : date(entry["at"], `${where}.at`);
    const expires_on = entry["expires_on"] === undefined ? undefined : date(entry["expires_on"], `${where}.expires_on`);
    if (at !== undefined && expires_on !== undefined && expires_on < at) fail(`${where}.expires_on`, `${expires_on} is before the approval's date (at ${at})`);
    const stamp = (key: string): string | undefined => {
      if (entry[key] === undefined) return undefined;
      const value = text(entry[key], `${where}.${key}`, { max: 40 });
      return readStamp(value) !== null ? value : fail(`${where}.${key}`, "must be an ISO date and time such as 2026-12-07T09:30:00, 2026-12-07T09:30:00Z or 2026-12-07T09:30:00+01:00");
    };
    const requested_at = stamp("requested_at");
    const decided_at = stamp("decided_at");
    const quote_hash = entry["quote_hash"] === undefined ? undefined : text(entry["quote_hash"], `${where}.quote_hash`, { pattern: /^[0-9a-fA-F]{64}$/, hint: "must be the 64-character quote_hash price.ts prints" }).toLowerCase();
    const terms_hash = entry["terms_hash"] === undefined ? undefined : text(entry["terms_hash"], `${where}.terms_hash`, { pattern: /^[0-9a-fA-F]{64}$/, hint: "must be the 64-character terms_hash price.ts prints" }).toLowerCase();
    const wording_hash = entry["wording_hash"] === undefined ? undefined : text(entry["wording_hash"], `${where}.wording_hash`, { pattern: /^[0-9a-fA-F]{64}$/, hint: "must be the 64-character wording_hash price.ts prints" }).toLowerCase();
    return {
      year: text(entry["year"], `${where}.year`, { min: 1 }), sku: text(entry["sku"], `${where}.sku`, { min: 1 }), discount_percent: decimalText(parseDecimal(decimal(entry["discount_percent"], `${where}.discount_percent`, { min: 0n, max: 100n }))!), by: text(entry["by"], `${where}.by`, { min: 1, max: 200 }),
      ...(role === undefined ? {} : { role }), ...(entry["roles"] === undefined ? {} : { roles: array(entry["roles"], `${where}.roles`, 1, 5).map((item, at) => text(item, `${where}.roles[${at + 1}]`, { min: 1, max: 200 })) }), ...(at === undefined ? {} : { at }), ...(expires_on === undefined ? {} : { expires_on }), ...(quote_hash === undefined ? {} : { quote_hash }), ...(wording_hash === undefined ? {} : { wording_hash }), ...(entry["free_text_hash"] === undefined ? {} : { free_text_hash: text(entry["free_text_hash"], `${where}.free_text_hash`, { pattern: /^[0-9a-fA-F]{32}$/, hint: "must be the 32-character free_text_hash price.ts prints" }).toLowerCase() }), ...(terms_hash === undefined ? {} : { terms_hash }),
      ...(requested_at === undefined ? {} : { requested_at }), ...(decided_at === undefined ? {} : { decided_at }),
    };
  });
  const signatories = raw["signatories"] === undefined ? [] : array(raw["signatories"], `${path}.signatories`, 0, 10).map((one, index) => SIGNATORY(one, `${path}.signatories[${index + 1}]`));
  const roles = new Set<string>();
  for (const one of signatories) {
    if (roles.has(one.role)) fail(`${path}.signatories`, `the role ${one.role} is named twice`);
    roles.add(one.role);
  }
  return {
    template: raw["template"] === undefined ? "order_form" : text(raw["template"], `${path}.template`, { min: 1, max: 200 }),
    // Never assumed: a seller with several currencies would send the wrong one without a word.
    currency: raw["currency"] === undefined || raw["currency"] === null || raw["currency"] === "" ? fail(`${path}.currency`, "is missing; give the currency the quote is priced in, such as \"USD\" (none is assumed)") : text(raw["currency"], `${path}.currency`, { pattern: /^[A-Z]{3}$/, hint: "must be a three-letter currency code such as USD" }),
    term_months,
    start_on: raw["start_on"] === undefined || raw["start_on"] === null ? null : date(raw["start_on"], `${path}.start_on`),
    years,
    customer: textRecord(raw["customer"], `${path}.customer`, /^[a-z][a-z0-9_]*$/),
    values: textRecord(raw["values"], `${path}.values`, VALUE_KEY_PATTERN, 2000, valueKeyProblem),
    special_terms: raw["special_terms"] === undefined ? [] : array(raw["special_terms"], `${path}.special_terms`, 0, 30).map((one, index) => SPECIAL_TERM(one, `${path}.special_terms[${index + 1}]`)),
    sections: raw["sections"] === undefined || raw["sections"] === null ? null : readSections(raw["sections"], `${path}.sections`),
    approved, signatories,
    ...(raw["approved_free_text"] === undefined ? {} : { approved_free_text: array(raw["approved_free_text"], `${path}.approved_free_text`, 0, 1000).map((one, index) => {
      const item = object(one, `${path}.approved_free_text[${index + 1}]`, ["where", "text"]);
      return { where: text(item["where"], `${path}.approved_free_text[${index + 1}].where`, { max: 1000 }), text: text(item["text"], `${path}.approved_free_text[${index + 1}].text`, { max: 20_000 }) };
    }) }),
    ...(raw["renewal_uplift_percent"] === undefined ? {} : { renewal_uplift_percent: decimal(raw["renewal_uplift_percent"], `${path}.renewal_uplift_percent`, { min: 0n, max: 100n }) }),
    ...(raw["name"] === undefined ? {} : { name: text(raw["name"], `${path}.name`, { min: 1, max: 300 }) }),
    ...(raw["opportunity_id"] === undefined ? {} : { opportunity_id: text(raw["opportunity_id"], `${path}.opportunity_id`, { min: 1, max: 200 }) }),
    ...(raw["opportunity_stage"] === undefined ? {} : { opportunity_stage: text(raw["opportunity_stage"], `${path}.opportunity_stage`, { min: 1, max: 200 }) }),
    ...(raw["billing"] === undefined ? {} : { billing: readBilling(raw["billing"], `${path}.billing`) }),
    ...(raw["proration"] === undefined ? {} : { proration: oneOf(raw["proration"], `${path}.proration`, PRORATIONS) }),
    ...(raw["owned_skus"] === undefined ? {} : { owned_skus: array(raw["owned_skus"], `${path}.owned_skus`, 0, 200).map((one, index) => text(one, `${path}.owned_skus[${index + 1}]`, { min: 1, max: 60 })) }),
  };
}

export function readJsonFile(path: string, what: string): unknown {
  const raw = readFile(path, what);
  try {
    return JSON.parse(raw);
  } catch {
    throw new InputError(`the ${what} file is not valid JSON`);
  }
}
