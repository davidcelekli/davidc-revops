import { existsSync, mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import type { Product, Rule } from "./types.ts";
import { array, date, decimal, fail, InputError, object, oneOf, optionalText, text } from "./check.ts";
import { PRODUCT_COLUMNS, readCatalogue, readJsonFile, readProductRow, readRuleRow, readRules, RULE_COLUMNS } from "./inputs.ts";
import { checkCatalogue, skusNamed } from "./hygiene.ts";
import { ChangeError } from "./quote.ts";
import { toCsv } from "./csv.ts";
import { catalogueCheck, refuseStarters } from "./pipeline.ts";

/**
 * Typed changes to the catalogue and the pricing rules, applied in order to a copy, all or nothing: products added,
 * changed or removed, rules added, changed or removed, and discount limits set by name. The result is written as the
 * two CSVs (header of templates/*.csv, stable order) and checked by the hygiene check. No cell may start like a
 * spreadsheet formula.
 */

export const CATALOGUE_ACTIONS = ["add_product", "update_product", "remove_product", "add_rule", "update_rule", "remove_rule", "set_discount_limit"] as const;

export type CatalogueChange =
  | { action: "add_product"; product: Record<string, unknown> }
  | { action: "update_product"; sku: string; currency?: string; set: Record<string, unknown> }
  | { action: "remove_product"; sku: string; currency?: string }
  | { action: "add_rule"; rule: Record<string, unknown> }
  | { action: "update_rule"; name: string; set: Record<string, unknown> }
  | { action: "remove_rule"; name: string }
  | { action: "set_discount_limit"; name: string; max_percent: string; skus?: string; families?: string };

export interface CatalogueState { products: Product[]; rules: Rule[] }

/** A list of SKUs or families as one cell: from a list (no item may hold a separator) or a cell as written. */
function listCell(value: unknown, path: string): string {
  if (value === undefined || value === null) return "";
  if (!Array.isArray(value)) return text(value, path, { max: 2000 });
  return array(value, path, 0, 50).map((one, index) => {
    const item = text(one, `${path}[${index + 1}]`, { min: 1, max: 100 }).trim();
    if (/[,;|]/.test(item)) fail(`${path}[${index + 1}]`, `"${item}" may not hold , ; or | (they separate the items of a list)`);
    return item;
  }).join(",");
}

/** Fields that take a list, read as one cell. */
function withLists(raw: Record<string, unknown>, path: string): Record<string, unknown> {
  const out = { ...raw };
  for (const key of ["skus", "families"]) if (key in out) out[key] = listCell(out[key], `${path}.${key}`);
  return out;
}

export function readCatalogueChange(value: unknown, path: string): CatalogueChange {
  const action = oneOf(object(value, path)["action"], `${path}.action`, CATALOGUE_ACTIONS);
  const key = (raw: Record<string, unknown>, name: string, max = 200) => text(raw[name], `${path}.${name}`, { min: 1, max }).trim();
  // Which row is meant, for a SKU with a price per currency.
  const currency = (raw: Record<string, unknown>) => (raw["currency"] === undefined ? {} : { currency: text(raw["currency"], `${path}.currency`, { pattern: /^[A-Z]{3}$/, hint: "must be a three-letter currency code" }) });
  switch (action) {
    case "add_product": {
      const raw = object(value, path, ["action", "product"]);
      return { action, product: object(raw["product"], `${path}.product`, PRODUCT_COLUMNS) };
    }
    case "update_product": {
      const raw = object(value, path, ["action", "sku", "currency", "set"]);
      const set = object(raw["set"], `${path}.set`, PRODUCT_COLUMNS);
      if ("sku" in set) fail(`${path}.set.sku`, "a SKU is not renamed: add the new product with add_product, move the rules to it, then remove the old one");
      return { action, sku: key(raw, "sku", 60), ...currency(raw), set };
    }
    case "remove_product": {
      const raw = object(value, path, ["action", "sku", "currency"]);
      return { action, sku: key(raw, "sku", 60), ...currency(raw) };
    }
    case "add_rule": {
      const raw = object(value, path, ["action", "rule"]);
      return { action, rule: withLists(object(raw["rule"], `${path}.rule`, RULE_COLUMNS), `${path}.rule`) };
    }
    case "update_rule": {
      const raw = object(value, path, ["action", "name", "set"]);
      return { action, name: key(raw, "name"), set: withLists(object(raw["set"], `${path}.set`, RULE_COLUMNS), `${path}.set`) };
    }
    case "remove_rule":
      return { action, name: key(object(value, path, ["action", "name"]), "name") };
    case "set_discount_limit": {
      const raw = object(value, path, ["action", "max_percent", "skus", "families", "name"]);
      const name = optionalText(raw["name"], `${path}.name`, { min: 1, max: 200 });
      return {
        action, name: name?.trim() ?? "Discount limit", max_percent: decimal(raw["max_percent"], `${path}.max_percent`, { min: 0n, max: 100n }),
        ...(raw["skus"] === undefined ? {} : { skus: listCell(raw["skus"], `${path}.skus`) }), ...(raw["families"] === undefined ? {} : { families: listCell(raw["families"], `${path}.families`) }),
      };
    }
  }
}

export const readCatalogueChanges = (value: unknown, path = "changes"): CatalogueChange[] => {
  const raw = Array.isArray(value) ? value : object(value, path, ["changes"])["changes"];
  return array(raw, path, 1, 200).map((one, index) => readCatalogueChange(one, `${path}[${index + 1}]`));
};

// ------------------------------------------------------------------- cells

const productCells = (product: Product): string[] => [
  product.sku, product.name, product.family ?? "", product.description, product.list_price ?? "", product.unit, product.billing ?? "recurring", String(product.active), product.currency ?? "", product.cost ?? "", product.free_item === true ? "true" : "",
];
/** The columns a catalogue is written with: `cost` and `free_item` only when some product has one, so a file without them stays as it was. */
const columnsFor = (products: readonly Product[]) => PRODUCT_COLUMNS.filter((name) => (name !== "cost" && name !== "free_item") || products.some((one) => one[name] !== undefined));
const ruleCells = (rule: Rule): string[] => [
  rule.name, rule.kind, rule.skus.join(","), rule.families.join(","), String(rule.priority), String(rule.active), rule.starts_on ?? "", rule.ends_on ?? "", JSON.stringify(rule.config),
];
const rawOf = (columns: readonly string[], cells: readonly string[]): Record<string, unknown> => Object.fromEntries(columns.map((column, index) => [column, cells[index]]));

/**
 * Why a cell would run as a formula when the CSV is opened in a spreadsheet, or null: a leading =, +, @, tab or CR,
 * or a leading - on anything that is not a number.
 */
export function formulaProblem(value: string): string | null {
  const first = value[0];
  if (first === undefined) return null;
  if ("=+@\t\r".includes(first) || (first === "-" && !/^-\d+(\.\d+)?$/.test(value))) return `starts with ${JSON.stringify(first)}, and a spreadsheet would read it as a formula`;
  return null;
}

function cellProblems(file: string, columns: readonly string[], rows: readonly (readonly string[])[], subject: (row: readonly string[]) => string): string[] {
  const out: string[] = [];
  for (const row of rows) {
    row.forEach((value, index) => {
      // A list cell is checked item by item: each one is what a spreadsheet user may paste elsewhere.
      for (const part of columns[index] === "skus" || columns[index] === "families" ? value.split(",") : [value]) {
        const problem = formulaProblem(part);
        if (problem !== null) out.push(`${file} row for ${subject(row)}: ${columns[index]} ${JSON.stringify(part)} ${problem}`);
      }
    });
  }
  return out;
}

const byText = (a: string, b: string) => (a < b ? -1 : a > b ? 1 : 0);
const sortedProducts = (products: readonly Product[]) => [...products].sort((a, b) => byText(a.sku, b.sku) || byText(a.currency ?? "", b.currency ?? ""));
const sortedRules = (rules: readonly Rule[]) => [...rules].sort((a, b) => b.priority - a.priority || byText(a.name, b.name));

export const productsCsv = (products: readonly Product[]): string => {
  const columns = columnsFor(products);
  return toCsv([columns, ...sortedProducts(products).map((one) => {
    const cells = rawOf(PRODUCT_COLUMNS, productCells(one));
    return columns.map((name) => String(cells[name]));
  })]);
};
export const rulesCsv = (rules: readonly Rule[]): string => toCsv([[...RULE_COLUMNS], ...sortedRules(rules).map(ruleCells)]);

// ------------------------------------------------------------------- applying

export function applyCatalogueChanges(start: CatalogueState, changes: readonly CatalogueChange[]): CatalogueState {
  const state: CatalogueState = structuredClone({ products: [...start.products], rules: [...start.rules] });
  changes.forEach((change, number) => {
    const no = (message: string): never => {
      throw new ChangeError(`change ${number + 1} (${change.action}) does not apply: ${message}; no change was applied`);
    };
    const checked = <T>(read: () => T): T => {
      try {
        return read();
      } catch (thrown) {
        if (thrown instanceof InputError) no(thrown.message);
        throw thrown;
      }
    };
    const productAt = (sku: string, currency?: string) => {
      const found = state.products.flatMap((one, at) => (one.sku === sku && (currency === undefined || one.currency === currency) ? [at] : []));
      if (found.length > 1) no(`${sku} has a price in ${found.map((at) => state.products[at]!.currency).join(", ")}; say which with "currency"`);
      return found.length === 0 ? no(`there is no product ${sku}${currency === undefined ? "" : ` in ${currency}`}`) : found[0]!;
    };
    const ruleAt = (name: string) => {
      const found = state.rules.flatMap((one, at) => (one.name === name ? [at] : []));
      if (found.length > 1) no(`${found.length} rules are named ${name}; rename them in the file first`);
      return found.length === 0 ? no(`there is no rule named ${name}`) : found[0]!;
    };
    const putProduct = (at: number, product: Product) => {
      const problems = cellProblems("product", PRODUCT_COLUMNS, [productCells(product)], (row) => row[0]!);
      if (problems.length > 0) no(problems.join("; "));
      if (at < 0) state.products.push(product);
      else state.products[at] = product;
    };
    const putRule = (at: number, rule: Rule) => {
      if (state.rules.some((one, index) => index !== at && one.name === rule.name)) no(`a rule named ${rule.name} already exists`);
      const problems = cellProblems("rule", RULE_COLUMNS, [ruleCells(rule)], (row) => row[0]!);
      if (problems.length > 0) no(problems.join("; "));
      if (at < 0) state.rules.push(rule);
      else state.rules[at] = rule;
    };
    const merged = (base: Record<string, unknown>, set: Record<string, unknown>) => ({ ...base, ...Object.fromEntries(Object.entries(set).map(([key, value]) => [key, value === null ? "" : value])) });
    switch (change.action) {
      case "add_product": {
        const product = checked(() => readProductRow(change.product, "product"));
        // A second row for a SKU is a price in another currency: both rows must say which.
        if (state.products.some((one) => one.sku === product.sku && (one.currency === null || product.currency === null || one.currency === product.currency))) no(`the catalogue already has ${product.sku}; change it with update_product`);
        putProduct(-1, product);
        break;
      }
      case "update_product": {
        const at = productAt(change.sku, change.currency);
        putProduct(at, checked(() => readProductRow(merged(rawOf(PRODUCT_COLUMNS, productCells(state.products[at]!)), change.set), `product ${change.sku}`)));
        break;
      }
      case "remove_product": {
        const at = productAt(change.sku, change.currency);
        const last = state.products.filter((one) => one.sku === change.sku).length === 1;
        const naming = !last ? [] : [...new Set(state.rules.filter((rule) => skusNamed(rule).includes(change.sku)).map((rule) => rule.name))].sort(byText);
        if (naming.length > 0) no(`${change.sku} is named by the rule${naming.length > 1 ? "s" : ""} ${naming.join(", ")}; change or remove them first, or keep the product and set {"active": false} with update_product`);
        state.products.splice(at, 1);
        break;
      }
      case "add_rule":
        putRule(-1, checked(() => readRuleRow(change.rule, "rule")));
        break;
      case "update_rule": {
        const at = ruleAt(change.name);
        const base = { ...rawOf(RULE_COLUMNS, ruleCells(state.rules[at]!)), config: state.rules[at]!.config };
        putRule(at, checked(() => readRuleRow(merged(base, change.set), `rule ${change.name}`)));
        break;
      }
      case "remove_rule":
        state.rules.splice(ruleAt(change.name), 1);
        break;
      case "set_discount_limit": {
        const found = state.rules.findIndex((one) => one.name === change.name);
        const current = found < 0 ? undefined : state.rules[ruleAt(change.name)]!;
        if (current !== undefined && current.kind !== "discount_limit") no(`${change.name} is a ${current.kind} rule, not a discount limit; give another name`);
        const base = current === undefined
          ? { name: change.name, kind: "discount_limit", skus: "", families: "", priority: 0, active: true, starts_on: "", ends_on: "" }
          : rawOf(RULE_COLUMNS, ruleCells(current));
        // A limit's approver bands stay when only its percentage changes (and must still sit above it).
        const approvers = current?.config["approvers"];
        const when = current?.config["applies_when"];
        const raw = { ...base, ...(change.skus === undefined ? {} : { skus: change.skus }), ...(change.families === undefined ? {} : { families: change.families }), config: { max_percent: change.max_percent, ...(approvers === undefined ? {} : { approvers }), ...(when === undefined ? {} : { applies_when: when }) } };
        putRule(found, checked(() => readRuleRow(raw, `rule ${change.name}`)));
        break;
      }
    }
  });
  return state;
}

// ------------------------------------------------------------------- the job

export function catalogueEdit(options: { catalogue: string; rules: string; changes: string; out: string; asOf?: string; force?: boolean }): Record<string, unknown> {
  const asOf = options.asOf === undefined ? new Date().toISOString().slice(0, 10) : date(options.asOf, "--as-of");
  const targets = ["products.csv", "price_rules.csv"].map((name) => join(options.out, name));
  refuseStarters([options.out, ...[...targets, ...["catalogue_report.md", "catalogue_check.json"].map((name) => join(options.out, name))]]);
  if (options.force !== true) for (const target of targets) if (existsSync(target)) throw new InputError(`${target} already exists; pass --force to overwrite it`);
  const catalogue = readCatalogue(options.catalogue);
  if (catalogue.duplicates.length > 0) throw new InputError(`the catalogue lists ${[...new Set(catalogue.duplicates)].join(", ")} more than once; editing would drop rows, so fix the file first (catalogue_check.ts lists the rows)`);
  const ruleSet = readRules(options.rules);
  if (ruleSet.problems.length > 0) throw new InputError(`the rules file has rules that do not read: ${ruleSet.problems.map((one) => `row ${one.row} ${one.name} (${one.reason})`).join("; ")}; fix or delete them by hand first, so editing does not drop them`);
  // Every cell written, the ones carried over from the inputs too: those are checked before any change.
  const formulas = (state: CatalogueState) => [
    ...cellProblems("products.csv", PRODUCT_COLUMNS, state.products.map(productCells), (row) => row[0]!),
    ...cellProblems("price_rules.csv", RULE_COLUMNS, state.rules.map(ruleCells), (row) => row[0]!),
  ];
  const start: CatalogueState = { products: catalogue.rows.map((one) => one.product), rules: ruleSet.rules };
  const carried = formulas(start);
  if (carried.length > 0) throw new InputError(`nothing was written; the inputs hold cells a spreadsheet would run as formulas: ${carried.join("; ")}`);
  const changes = readCatalogueChanges(readJsonFile(options.changes, "changes"));
  const result = applyCatalogueChanges(start, changes);
  const problems = formulas(result);
  if (problems.length > 0) throw new InputError(`nothing was written: ${problems.join("; ")}`);
  const before = checkCatalogue(catalogue, ruleSet, asOf).findings;
  mkdirSync(options.out, { recursive: true });
  writeFileSync(targets[0]!, productsCsv(result.products));
  writeFileSync(targets[1]!, rulesCsv(result.rules));
  const check = catalogueCheck({ catalogue: targets[0]!, rules: targets[1]!, asOf, out: options.out });
  const after = checkCatalogue(readCatalogue(targets[0]!), readRules(targets[1]!), asOf).findings;
  const key = (one: { check: string; subject: string }) => `${one.check}|${one.subject}`;
  const brief = (one: { check: string; severity: string; subject: string }) => ({ check: one.check, severity: one.severity, subject: one.subject });
  return {
    ok: true, out: options.out, files: ["products.csv", "price_rules.csv", "catalogue_report.md", "catalogue_check.json"], applied: changes.length,
    products: result.products.length, rules: result.rules.length, as_of: asOf,
    hygiene: {
      findings: check["findings"], counts: check["counts"], recommendations: check["recommendations"],
      new_findings: after.filter((one) => !before.some((old) => key(old) === key(one))).map(brief),
      resolved: before.filter((old) => !after.some((one) => key(one) === key(old))).map(brief),
    },
  };
}
