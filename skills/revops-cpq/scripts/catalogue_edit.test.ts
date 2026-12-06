import { test } from "node:test";
import assert from "node:assert/strict";
import { copyFileSync, existsSync, mkdirSync, readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import type { Product, Rule } from "./lib/types.ts";
import { readCatalogue, readRules } from "./lib/inputs.ts";
import { ChangeError } from "./lib/quote.ts";
import { applyCatalogueChanges, productsCsv, readCatalogueChanges, rulesCsv } from "./lib/catalogue_edit.ts";
import { parseCsv } from "./lib/csv.ts";
import { SKILL_DIR } from "./lib/pipeline.ts";
import { cli, SAMPLES, scratch, writeJson, writeText } from "./test_helpers.ts";

/** Catalogue and rule edits: typed changes, all or nothing, written as CSV that reads back the same and holds no formula. */

const sample = () => ({ products: readCatalogue(join(SAMPLES, "products.csv")).rows.map((one) => one.product), rules: readRules(join(SAMPLES, "price_rules.csv")).rules });
const edit = (changes: unknown, start = sample()) => applyCatalogueChanges(start, readCatalogueChanges(changes));
const sku = (products: readonly Product[], key: string) => products.find((one) => one.sku === key);
const named = (rules: readonly Rule[], name: string) => rules.find((one) => one.name === name);

// ------------------------------------------------------------------- writing

test("the CSVs use the header of templates/*.csv, products sorted by SKU and rules by priority then name", () => {
  const { products, rules } = sample();
  const productText = productsCsv(products);
  const ruleText = rulesCsv(rules);
  assert.equal(productText.split("\n")[0], readFileSync(join(SKILL_DIR, "templates", "products.csv"), "utf8").trim());
  assert.equal(ruleText.split("\n")[0], readFileSync(join(SKILL_DIR, "templates", "price_rules.csv"), "utf8").trim());
  const skus = parseCsv(productText).slice(1).map((row) => row[0]!);
  assert.deepEqual(skus, [...skus].sort((a, b) => (a < b ? -1 : a > b ? 1 : 0)));
  assert.deepEqual(parseCsv(ruleText).slice(1, 4).map((row) => [row[0], row[4]]), [["API bands", "10"], ["Seat volume", "10"], ["Autumn promotion", "5"]]);
});

test("round trip: read, write, read gives the same catalogue and rules, and writing again gives the same bytes", () => {
  const dir = scratch();
  const { products, rules } = sample();
  const p = writeText(dir, "products.csv", productsCsv(products));
  const r = writeText(dir, "price_rules.csv", rulesCsv(rules));
  const back = { products: readCatalogue(p).rows.map((one) => one.product), rules: readRules(r).rules };
  const byKey = <T>(list: T[], key: (one: T) => string) => [...list].sort((a, b) => (key(a) < key(b) ? -1 : 1));
  assert.deepEqual(byKey(back.products, (one) => one.sku), byKey(products, (one) => one.sku));
  assert.deepEqual(byKey(back.rules, (one) => one.name), byKey(rules, (one) => one.name));
  assert.equal(productsCsv(back.products), readFileSync(p, "utf8"));
  assert.equal(rulesCsv(back.rules), readFileSync(r, "utf8"));
  // Commas, quotes and newlines in a cell are quoted and come back intact.
  const tricky = edit([{ action: "add_product", product: { sku: "Q-1", name: "Quote \"special\", large", description: "Line one\nline two, with \"quotes\"", list_price: "10" } }]);
  const again = readCatalogue(writeText(dir, "tricky.csv", productsCsv(tricky.products))).products.get("Q-1")!;
  assert.deepEqual([again.name, again.description], ["Quote \"special\", large", "Line one\nline two, with \"quotes\""]);
});

// ------------------------------------------------------------------- product changes

test("products: add, update (active false), remove; each refused when it does not apply", () => {
  const changed = edit([
    { action: "add_product", product: { sku: "AUDIT", name: "Audit log", family: "addons", description: "Exportable audit log", list_price: "1200", unit: "year", billing: "recurring", active: true, currency: "USD" } },
    { action: "update_product", sku: "DATA-EXPORT", set: { active: false, list_price: "1800" } },
    { action: "remove_product", sku: "LEGACY-RPT" },
  ], { ...sample(), rules: sample().rules.filter((rule) => rule.name !== "Reporting pack") });
  assert.deepEqual(sku(changed.products, "AUDIT"), { sku: "AUDIT", name: "Audit log", family: "addons", description: "Exportable audit log", list_price: "1200", unit: "year", billing: "recurring", active: true, currency: "USD" });
  assert.deepEqual([sku(changed.products, "DATA-EXPORT")!.active, sku(changed.products, "DATA-EXPORT")!.list_price], [false, "1800"]);
  assert.equal(sku(changed.products, "LEGACY-RPT"), undefined);
  assert.throws(() => edit([{ action: "add_product", product: { sku: "SEAT", name: "Again" } }]), /change 1 \(add_product\) does not apply: the catalogue already has SEAT; change it with update_product/);
  assert.throws(() => edit([{ action: "update_product", sku: "NOPE", set: { name: "x" } }]), /there is no product NOPE/);
  assert.throws(() => edit([{ action: "update_product", sku: "SEAT", set: { list_price: "-1" } }]), /list_price: must be at least 0/);
  assert.throws(() => readCatalogueChanges([{ action: "update_product", sku: "SEAT", set: { sku: "SEAT2" } }]), /a SKU is not renamed/);
  assert.throws(() => readCatalogueChanges([{ action: "add_product", product: { sku: "X", price: "1" } }]), /unknown key "price"/);
});

test("remove_product is refused while a rule names the SKU, listing the rules and suggesting active false", () => {
  assert.throws(() => edit([{ action: "remove_product", sku: "PLAT-CORE" }]), (error: unknown) => error instanceof ChangeError
    && /change 1 \(remove_product\) does not apply: PLAT-CORE is named by the rules Core to Pro upgrade, Platform with premium support, Reporting pack, Starter pack; change or remove them first, or keep the product and set \{"active": false\} with update_product/.test(error.message));
});

// ------------------------------------------------------------------- rule changes

test("rules: add a volume tier, replace a rule's config, rename, remove; settings are checked for the kind", () => {
  const changed = edit([
    { action: "add_rule", rule: { name: "SSO volume", kind: "volume_tier", skus: ["SSO"], priority: 10, config: { tiers: [{ from: "1", unit_price: "4800" }, { from: "50", unit_price: "4200" }] } } },
    { action: "update_rule", name: "Yearly uplift", set: { config: { percent: "5" }, name: "Uplift five" } },
    { action: "remove_rule", name: "Autumn promotion" },
  ]);
  assert.deepEqual(named(changed.rules, "SSO volume"), { name: "SSO volume", kind: "volume_tier", skus: ["SSO"], families: [], priority: 10, active: true, starts_on: null, ends_on: null, config: { mode: "volume", tiers: [{ from: "1", unit_price: "4800" }, { from: "50", unit_price: "4200" }] } });
  assert.deepEqual(named(changed.rules, "Uplift five")!.config, { percent: "5" });
  assert.equal(named(changed.rules, "Autumn promotion"), undefined);
  assert.throws(() => edit([{ action: "add_rule", rule: { name: "Bad", kind: "discount_limit", config: { max: "10" } } }]), /unknown key "max"/);
  assert.throws(() => edit([{ action: "add_rule", rule: { name: "Seat volume", kind: "minimum", config: { min_quantity: "1" } } }]), /a rule named Seat volume already exists/);
  assert.throws(() => edit([{ action: "update_rule", name: "Seat minimum", set: { kind: "year_uplift" } }]), /change 1 \(update_rule\) does not apply: .*unknown key "min_quantity"/);
  assert.throws(() => edit([{ action: "update_rule", name: "Seat minimum", set: { name: "Seat volume" } }]), /a rule named Seat volume already exists/);
  assert.throws(() => edit([{ action: "remove_rule", name: "Nope" }]), /there is no rule named Nope/);
  assert.throws(() => edit([{ action: "add_rule", rule: { name: "Split", kind: "minimum", skus: ["A,B"], config: { min_quantity: "1" } } }]), /may not hold , ; or \|/);
});

test("set_discount_limit adds a limit by name, then updates it in place; a rule of another kind with that name is refused", () => {
  const added = edit([{ action: "set_discount_limit", max_percent: "15", families: ["addons"], name: "Add-on limit" }]);
  assert.deepEqual(named(added.rules, "Add-on limit"), { name: "Add-on limit", kind: "discount_limit", skus: [], families: ["addons"], priority: 0, active: true, starts_on: null, ends_on: null, config: { max_percent: "15" } });
  const updated = edit([{ action: "set_discount_limit", max_percent: "12.5", name: "Add-on limit" }], added);
  assert.deepEqual([named(updated.rules, "Add-on limit")!.config, named(updated.rules, "Add-on limit")!.families], [{ max_percent: "12.5" }, ["addons"]]);
  assert.equal(updated.rules.length, added.rules.length);
  assert.equal(named(edit([{ action: "set_discount_limit", max_percent: "30" }]).rules, "Discount limit")!.config["max_percent"], "30");
  assert.throws(() => edit([{ action: "set_discount_limit", max_percent: "10", name: "Seat volume" }]), /Seat volume is a volume_tier rule, not a discount limit/);
  assert.throws(() => edit([{ action: "set_discount_limit", max_percent: "101" }]), /at most 100/);
});

// ------------------------------------------------------------------- formula injection

test("text that a spreadsheet would run as a formula is refused; a leading minus only where the value is not a number", () => {
  for (const name of ["=HYPERLINK(\"http://x.example\")", "+1+1", "@SUM(A1)", "-x", " =padded", "\t=tab"]) {
    assert.throws(() => edit([{ action: "add_product", product: { sku: "F1", name, list_price: "1" } }]), /a spreadsheet would read it as a formula/, JSON.stringify(name));
  }
  assert.throws(() => edit([{ action: "add_rule", rule: { name: "=cmd", kind: "minimum", config: { min_quantity: "1" } } }]), /a spreadsheet would read it as a formula/);
  assert.throws(() => edit([{ action: "update_product", sku: "SEAT", set: { description: "-- see notes" } }]), /a spreadsheet would read it as a formula/);
  const fine = edit([{ action: "add_rule", rule: { name: "Low priority", kind: "minimum", priority: -5, config: { min_quantity: "1" } } }, { action: "add_product", product: { sku: "F2", name: "Minus - inside", description: "-12.5", list_price: "1" } }]);
  assert.equal(named(fine.rules, "Low priority")!.priority, -5);
  assert.match(rulesCsv(fine.rules), /^Low priority,minimum,,,-5,/m);
});

// ------------------------------------------------------------------- the CLI

test("catalogue_edit.ts writes both CSVs and the hygiene report for the example changes", () => {
  const out = join(scratch(), "edited");
  const result = cli("catalogue_edit.ts", ["--catalogue", join(SAMPLES, "products.csv"), "--rules", join(SAMPLES, "price_rules.csv"), "--changes", join(SAMPLES, "catalogue_changes.json"), "--as-of", "2026-12-01", "--out", out]);
  assert.equal(result.code, 0, result.stdout);
  assert.deepEqual(readdirSync(out).sort(), ["catalogue_check.json", "catalogue_report.md", "price_rules.csv", "products.csv"]);
  assert.equal(result.json["applied"], 4);
  const products = readCatalogue(join(out, "products.csv")).products;
  const rules = readRules(join(out, "price_rules.csv"));
  assert.ok(products.has("AUDIT-LOG"));
  assert.equal(products.get("DATA-EXPORT")!.active, false);
  assert.ok(rules.rules.some((rule) => rule.name === "SSO volume" && rule.kind === "volume_tier"));
  assert.equal(rules.rules.find((rule) => rule.name === "Add-on discount limit")!.config["max_percent"], "15");
  const hygiene = result.json["hygiene"] as { findings: number; counts: Record<string, number>; new_findings: { check: string }[]; resolved: { check: string }[] };
  assert.equal(hygiene.findings, (JSON.parse(readFileSync(join(out, "catalogue_check.json"), "utf8")).findings as unknown[]).length);
  // Deactivating the product with no list price clears that finding.
  assert.ok(hygiene.resolved.some((one) => one.check === "no_list_price"));
  assert.match(readFileSync(join(out, "catalogue_report.md"), "utf8"), /## Recommendation candidates|No findings/);
});

test("catalogue_edit.ts is all or nothing, refuses to write over its inputs without --force, and refuses messy inputs", () => {
  const dir = scratch();
  const folder = join(dir, "inputs");
  mkdirSync(folder);
  copyFileSync(join(SAMPLES, "products.csv"), join(folder, "products.csv"));
  copyFileSync(join(SAMPLES, "price_rules.csv"), join(folder, "price_rules.csv"));
  const before = readFileSync(join(folder, "products.csv"), "utf8");
  const args = (changes: string, out: string, ...more: string[]) => ["--catalogue", join(folder, "products.csv"), "--rules", join(folder, "price_rules.csv"), "--changes", changes, "--as-of", "2026-12-01", "--out", out, ...more];
  const failing = writeJson(dir, "fail.json", [{ action: "update_product", sku: "SEAT", set: { name: "Renamed" } }, { action: "remove_rule", name: "Nope" }]);
  const refused = cli("catalogue_edit.ts", args(failing, join(dir, "never")));
  assert.equal(refused.code, 1);
  assert.match(String(refused.json["error"]), /^change 2 \(remove_rule\) does not apply: there is no rule named Nope; no change was applied$/);
  assert.ok(!existsSync(join(dir, "never")));
  const good = writeJson(dir, "good.json", [{ action: "update_product", sku: "SEAT", set: { name: "Named user" } }]);
  const over = cli("catalogue_edit.ts", args(good, folder));
  assert.deepEqual([over.code, /already exists; pass --force/.test(String(over.json["error"]))], [1, true]);
  assert.equal(readFileSync(join(folder, "products.csv"), "utf8"), before);
  const forced = cli("catalogue_edit.ts", args(good, folder, "--force"));
  assert.equal(forced.code, 0, forced.stdout);
  assert.equal(readCatalogue(join(folder, "products.csv")).products.get("SEAT")!.name, "Named user");
  // An input with a formula already in it, a duplicate SKU or a rule that does not read is refused, not silently changed.
  const evil = writeText(dir, "evil.csv", "sku,name,list_price\nA,=1+1,10\n");
  const evilRun = cli("catalogue_edit.ts", ["--catalogue", evil, "--rules", join(folder, "price_rules.csv"), "--changes", good, "--out", join(dir, "evil-out")]);
  assert.match(String(evilRun.json["error"]), /products\.csv row for A: name "=1\+1" starts with "=", and a spreadsheet would read it as a formula/);
  const dup = writeText(dir, "dup.csv", "sku,name,list_price\nSEAT,Seat,10\nSEAT,Seat again,20\n");
  assert.match(String(cli("catalogue_edit.ts", ["--catalogue", dup, "--rules", join(folder, "price_rules.csv"), "--changes", good, "--out", join(dir, "dup-out")]).json["error"]), /lists SEAT more than once/);
  const broken = writeText(dir, "broken.csv", "name,kind,skus,families,priority,active,starts_on,ends_on,config\nBroken,discount_limit,,,0,true,,,\"{\"\"max\"\": \"\"10\"\"}\"\n");
  assert.match(String(cli("catalogue_edit.ts", ["--catalogue", join(folder, "products.csv"), "--rules", broken, "--changes", good, "--out", join(dir, "broken-out")]).json["error"]), /rules that do not read.*Broken/);
  assert.ok(!existsSync(join(dir, "evil-out")) && !existsSync(join(dir, "dup-out")) && !existsSync(join(dir, "broken-out")));
});
