import { test } from "node:test";
import assert from "node:assert/strict";
import { join } from "node:path";
import type { Product, Quote, QuoteLine, Rule } from "./lib/types.ts";
import { pendingApprovals, priceQuote } from "./lib/engine.ts";
import { parseDecimal } from "./lib/money.ts";
import { decimal } from "./lib/check.ts";
import { readQuote } from "./lib/inputs.ts";
import { cli, SAMPLES, scratch, writeText } from "./test_helpers.ts";

/** Findings from the independent review: approvals keyed exactly, wide totals, uplift past the limit, commas, calc dates. */

const product = (sku: string, list_price: string): Product => ({ sku, name: sku, family: "f", description: "", list_price, unit: "unit", billing: "recurring", active: true, currency: null });
const rule = (name: string, kind: Rule["kind"], config: Record<string, unknown>, dates: { starts_on?: string } = {}): Rule =>
  ({ name, kind, skus: [], families: [], priority: 0, active: true, starts_on: dates.starts_on ?? null, ends_on: null, config });
const quoteOf = (years: QuoteLine[][], approved: Quote["approved"] = []): Quote => ({
  template: "order_form", currency: "USD", term_months: 12 * years.length, start_on: null, values: {}, customer: {}, special_terms: [], sections: null, approved, signatories: [],
  years: years.map((lines, i) => ({ key: `year_${i + 1}`, label: `Year ${i + 1}`, lines })),
});
const LIMIT = [rule("Limit", "discount_limit", { max_percent: "20" })];

test("(a) a net-vs-list approval is keyed on the exact percentage (to millionths), shown rounded; it does not cover a nearby lower total", () => {
  const catalogue = new Map([["PLAT", product("PLAT", "24000")]]);
  // 17,999.00 against 24,000 is 25.004166...% off; 17,999.99 is 25.000041...%. Both show as 25.00%.
  const first = priceQuote(quoteOf([[{ sku: "PLAT", quantity: "1", unit_price: "17999" }]]), catalogue, LIMIT);
  assert.deepEqual(first.approvals.map((one) => [one.discount_percent, one.shown_percent, one.basis]), [["25.004167", "25.00", "net_vs_list"]]);
  const approved = [{ year: "Year 1", sku: "PLAT", discount_percent: first.approvals[0]!.discount_percent, by: "CFO" }];
  assert.deepEqual(pendingApprovals(priceQuote(quoteOf([[{ sku: "PLAT", quantity: "1", unit_price: "17999" }]], approved), catalogue, LIMIT), approved), []);
  // A lower total (more off) is not covered by the approval of the higher one.
  const lower = priceQuote(quoteOf([[{ sku: "PLAT", quantity: "1", unit_price: "17998.5" }]], approved), catalogue, LIMIT);
  assert.equal(pendingApprovals(lower, approved).length, 1);
  // The old two-decimal key no longer covers anything it did not see.
  assert.equal(pendingApprovals(first, [{ ...approved[0]!, discount_percent: "25.00" }]).length, 1);
  // A percentage that is exactly what is off list keeps its own text.
  const exact = priceQuote(quoteOf([[{ sku: "PLAT", quantity: "1", discount_percent: "25" }]]), catalogue, LIMIT);
  assert.deepEqual(exact.approvals.map((one) => [one.discount_percent, one.shown_percent, one.basis]), [["25", "25.00", "discount"]]);
});

test("(b) a price uplifted past the 12-digit limit is a blocker, never a silent $0.00", () => {
  const catalogue = new Map([["BIG", product("BIG", "900000000000")]]);
  const priced = priceQuote(quoteOf([[{ sku: "BIG", quantity: "1" }], [{ sku: "BIG", quantity: "1" }]]), catalogue, [rule("Uplift", "year_uplift", { percent: "20" })]);
  assert.ok(priced.blockers.some((one) => /Year 2: BIG.*uplift.*12 digits/.test(one)), JSON.stringify(priced.blockers));
});

test("(c) commas are read only as thousands grouping; anything else is refused", () => {
  for (const good of ["12,000", "1,234,567.5", "-1,000", "999", "12000"]) assert.notEqual(parseDecimal(good), null, good);
  assert.equal(parseDecimal("12,000"), 12_000_000_000n);
  for (const bad of ["1,2,0,0,0", "12,00", "1,0000", ",100", "100,", "1,000.5,0", "1.000,5"]) {
    assert.equal(parseDecimal(bad), null, bad);
    assert.throws(() => decimal(bad, "x"), /not a decimal number/, bad);
  }
  assert.throws(() => readQuote({ term_months: 12, lines: [{ sku: "SEAT", quantity: "1,2,0,0,0" }] }), /quantity/);
});

test("P2: a total of 10^12 or more is read, as far as quantity x price can reach", () => {
  const catalogue = new Map([["BIG", product("BIG", "999999999999")]]);
  const total = "1999999999998";
  const priced = priceQuote(quoteOf([[{ sku: "BIG", quantity: "2", total }]]), catalogue, []);
  assert.deepEqual([priced.blockers, priced.years[0]!.lines[0]!.total], [[], "$1,999,999,999,998.00"]);
  assert.equal(readQuote({ currency: "USD", term_months: 12, lines: [{ sku: "BIG", quantity: "2", total }] }).years[0]!.lines[0]!.total, total);
  const calc = cli("calc.ts", ["--unit-price", "999999999999", "--quantity", "2", "--total", total]);
  assert.deepEqual([calc.code, calc.json["net"]], [0, "$1,999,999,999,998.00"], JSON.stringify(calc.json));
  // A discount amount past 12 digits: half of 4 x 999,999,999,999 is exactly 50%.
  const amount = cli("calc.ts", ["--unit-price", "999999999999", "--quantity", "4", "--discount-amount", "1999999999998"]);
  assert.deepEqual([amount.code, amount.json["net"], amount.json["discount_percent"]], [0, "$1,999,999,999,998.00", "50"], JSON.stringify(amount.json));
  // Unit prices and quantities keep their limit.
  assert.equal(cli("calc.ts", ["--unit-price", "1000000000000", "--quantity", "1", "--discount", "0"]).code, 1);
});

test("P2: calc.ts says a dated discount limit was not assessed without --start-on, instead of no approval needed", () => {
  const dir = scratch();
  const rules = writeText(dir, "r.csv", "name,kind,skus,families,priority,active,starts_on,ends_on,config\nDated limit,discount_limit,,,0,true,2026-01-01,,\"{\"\"max_percent\"\": \"\"10\"\"}\"\n");
  const args = ["--sku", "SEAT", "--catalogue", join(SAMPLES, "products.csv"), "--rules", rules, "--quantity", "10", "--discount", "5"];
  const undated = cli("calc.ts", args);
  assert.equal(undated.code, 0, JSON.stringify(undated.json));
  const approval = undated.json["approval"] as { needed: unknown; not_assessed?: string };
  assert.equal(approval.needed, null);
  assert.match(String(approval.not_assessed), /Dated limit.*--start-on/);
  assert.deepEqual(cli("calc.ts", [...args, "--start-on", "2027-01-01"]).json["approval"], { needed: false });
  assert.equal((cli("calc.ts", [...args.slice(0, -1), "15", "--start-on", "2027-01-01"]).json["approval"] as { needed: boolean }).needed, true);
});

test("(b) an upgrade credit past the 12-digit limit is a blocker too, never a silent $0.00 credit", () => {
  const catalogue = new Map([["OLD", product("OLD", "999999999999")], ["NEW", product("NEW", "999999999999")]]);
  const priced = priceQuote(quoteOf([[{ sku: "NEW", quantity: "3", upgrade_from: { sku: "OLD", quantity: "2", remaining_months: 12 } }]]), catalogue, [rule("Up", "upgrade", { from_sku: "OLD", to_sku: "NEW", credit_percent: "100" })]);
  assert.ok(priced.blockers.some((one) => /Year 1: OLD.*12 digits/.test(one)), JSON.stringify(priced.blockers));
});
