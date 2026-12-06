import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import type { Product, Quote, QuoteLine, Rule } from "./lib/types.ts";
import { priceQuote } from "./lib/engine.ts";
import { readQuote } from "./lib/inputs.ts";
import { applyChanges, readChanges } from "./lib/quote.ts";
import { loadTemplate, price } from "./lib/pipeline.ts";
import { cli, readyQuote, SAMPLES, scratch } from "./test_helpers.ts";

/** The pricing calculator: an agreed total on a line, the discount derived by the engine; and calc.ts for one-off sums. */

const product = (sku: string, list_price: string, billing = "recurring"): Product => ({ sku, name: sku, family: "f", description: "", list_price, unit: "unit", billing, active: true, currency: null });
const rule = (name: string, kind: Rule["kind"], config: Record<string, unknown>, skus: string[] = []): Rule => ({ name, kind, skus, families: [], priority: 0, active: true, starts_on: null, ends_on: null, config });
const quoteOf = (lines: QuoteLine[], currency = "USD", term = 12): Quote => ({ template: "order_form", currency, term_months: term, start_on: null, years: Array.from({ length: Math.ceil(term / 12) }, (_, i) => ({ key: `year_${i + 1}`, label: `Year ${i + 1}`, lines: lines.map((one) => ({ ...one })) })), values: {}, customer: {}, special_terms: [], sections: null, approved: [], signatories: [] });
const one = (catalogue: Product[], line: QuoteLine, rules: Rule[] = [], currency = "USD") => {
  const priced = priceQuote(quoteOf([line], currency), new Map(catalogue.map((p) => [p.sku, p])), rules);
  const lines = priced.years[0]!.lines;
  return { priced, lines, net: lines.reduce((sum, l) => sum + BigInt(l.total_minor), 0n), percent: lines[0]?.line.discount_percent ?? "0" };
};

test("a total derives the discount: 40 seats at 360 to 12,000.00 is 16.6667%, cents exact, and the note says so", () => {
  const { priced, net, percent, lines } = one([product("SEAT", "360")], { sku: "SEAT", quantity: "40", total: "12000" });
  assert.deepEqual([percent, net, priced.warnings, priced.blockers], ["16.6667", 1200000n, [], []]);
  assert.deepEqual([lines[0]!.gross, lines[0]!.discount, lines[0]!.total], ["$14,400.00", "$2,400.00", "$12,000.00"]);
  assert.ok(priced.years[0]!.notes.includes("SEAT: discount derived from the agreed total $12,000.00"));
});

test("round trip: percent -> total -> percent gives the same net every time, and the same percent where only one hits", () => {
  let state = 20261206;
  const next = () => (state = (Math.imul(state, 1_664_525) + 1_013_904_223) >>> 0) / 2 ** 32;
  for (let run = 0; run < 300; run += 1) {
    const price = (Math.floor(next() * 500_000) / 100 + 0.01).toFixed(2);
    const quantity = String(1 + Math.floor(next() * 300));
    const pct = (Math.floor(next() * 1_000_000) / 10_000).toFixed(4);
    const forward = one([product("P", price)], { sku: "P", quantity, discount_percent: pct });
    const target = (Number(forward.net) / 100).toFixed(2);
    const back = one([product("P", price)], { sku: "P", quantity, total: target });
    assert.equal(back.net, forward.net, `run ${run}: ${quantity} x ${price} at ${pct}% -> ${target} came back as ${back.net}`);
    assert.deepEqual(back.priced.warnings, [], `run ${run}`);
    const again = one([product("P", price)], { sku: "P", quantity, total: target });
    assert.equal(again.percent, back.percent);
  }
  // One percent hits: 150 seats at 360 to 47,250.00 is exactly 12.5%.
  assert.equal(one([product("SEAT", "360")], { sku: "SEAT", quantity: "150", total: "47250" }).percent, "12.5");
});

test("the fewest decimals that hit: 47,250.00 to 40,000.00 is exactly 15.34392% (no whole, 1- to 4-decimal percent lands on the cent)", () => {
  const { percent, net, priced } = one([product("SEAT", "315")], { sku: "SEAT", quantity: "150", total: "40000" });
  assert.deepEqual([percent, net, priced.warnings], ["15.34392", 4000000n, []]);
  // 40 seats at 360 to 12,000.00: 16.6667% (16.667% gives 11,999.95), never more decimals than needed.
  assert.equal(one([product("SEAT", "360")], { sku: "SEAT", quantity: "40", total: "12000" }).percent, "16.6667");
});

test("of the percentages that hit the total, the one nearest the exact ratio: 10 x 0.05 to 0.30 is 40%, not the first hit 39.0001%", () => {
  const { percent, net } = one([product("TINY", "0.05")], { sku: "TINY", quantity: "10", total: "0.30" });
  assert.deepEqual([percent, net], ["40", 30n]);
});

test("currencies: JPY has no minor digits and KWD three; the derived net hits the target in each", () => {
  const jpy = one([product("X", "9800")], { sku: "X", quantity: "3", total: "25000" }, [], "JPY");
  assert.deepEqual([jpy.net, jpy.priced.warnings], [25000n, []]);
  const kwd = one([product("X", "12.345")], { sku: "X", quantity: "7", total: "80" }, [], "KWD");
  assert.deepEqual([kwd.net, kwd.priced.warnings], [80000n, []]);
  // A target finer than the currency's minor unit is a problem, not rounded silently.
  assert.match(one([product("X", "100")], { sku: "X", quantity: "1", total: "50.5" }, [], "JPY").priced.blockers.join(), /has more decimals than JPY allows/);
});

test("graduated bands: the closest total is used when no 4-decimal percent reaches the target, with the difference said", () => {
  const bands = rule("Bands", "volume_tier", { mode: "graduated", tiers: [{ from: "1", unit_price: "0.002" }, { from: "1001", unit_price: "0.002" }] }, ["API"]);
  // Two equal bands, each rounded to the cent on its own: the net is always an even number of cents, so 2.01 is never hit.
  const { priced, net, lines } = one([product("API", "0.002", "usage")], { sku: "API", quantity: "2000", total: "2.01" }, [bands]);
  assert.equal(lines.length, 2);
  assert.notEqual(net, 201n);
  assert.match(priced.warnings.join("\n"), /Year 1: API: no discount with at most 6 decimals gives exactly \$2\.01; .*% gives \$2\.0[0-2], \$0\.01 (above|below)/);
  assert.deepEqual(priced.blockers, []);
});

test("refused as problems: a total above the list total, a negative total, and a total with a discount; a total of 0 is 100% off", () => {
  const cat = [product("SEAT", "360")];
  assert.deepEqual(one(cat, { sku: "SEAT", quantity: "10", total: "3600.01" }).priced.blockers, ["Year 1: SEAT: the total 3600.01 is above the list total $3,600.00; set unit_price instead"]);
  assert.match(one(cat, { sku: "SEAT", quantity: "10", total: "-1" }).priced.blockers.join(), /SEAT: the total -1 is below zero/);
  assert.match(one(cat, { sku: "SEAT", quantity: "10", total: "100", discount_percent: "5" }).priced.blockers.join(), /SEAT has both total and discount_percent; give one/);
  const free = one(cat, { sku: "SEAT", quantity: "10", total: "0" });
  assert.deepEqual([free.percent, free.net], ["100", 0n]);
  const full = one(cat, { sku: "SEAT", quantity: "10", total: "3600" });
  assert.deepEqual([full.percent, full.net], ["0", 360000n]);
});

test("a derived percent goes through the discount limit like any discount: 24,000 to 18,000 is 25%, above a 20% limit", () => {
  const { priced } = one([product("PLAT", "24000")], { sku: "PLAT", quantity: "1", total: "18000" }, [rule("Limit", "discount_limit", { max_percent: "20" })]);
  assert.deepEqual(priced.approvals, [{ year: "Year 1", sku: "PLAT", discount_percent: "25", shown_percent: "25.00", max_percent: "20", rule: "Limit", basis: "discount" }]);
  // The total replaces the rules' automatic discounts, as an agreed discount does.
  const term = one([product("PLAT", "24000")], { sku: "PLAT", quantity: "1", total: "21600" }, [rule("Term", "term_discount", { min_months: 1, discount_percent: "5" })]);
  assert.equal(term.percent, "10");
});

test("a total on a later year applies after the uplift and the tier price", () => {
  const rules = [rule("Uplift", "year_uplift", { percent: "10" }), rule("Seat tiers", "volume_tier", { tiers: [{ from: "1", unit_price: "360" }, { from: "100", unit_price: "300" }] }, ["SEAT"])];
  const priced = priceQuote(quoteOf([{ sku: "SEAT", quantity: "100", total: "29700" }], "USD", 24), new Map([["SEAT", product("SEAT", "360")]]), rules);
  // Year 1: 100 x 300 = 30,000 -> 1% off. Year 2: 100 x 330 = 33,000 -> 10% off.
  assert.deepEqual(priced.years.map((year) => year.lines[0]!.line.discount_percent), ["1", "10"]);
});

// ------------------------------------------------------------------- changes and the report

test("changes: update_line takes total, set_line_total sets or clears it, and a total and a discount clear each other", () => {
  const start = (): Quote => ({ ...readQuote(readyQuote({ lines: [{ sku: "SEAT", quantity: "40", discount_percent: "5" }, { sku: "PLAT-CORE", quantity: "1" }] })), sections: structuredClone(loadTemplate("order_form").sections) });
  const seat = (quote: Quote) => quote.years[0]!.lines.find((line) => line.sku === "SEAT")!;
  const a = applyChanges(start(), readChanges([{ action: "update_line", sku: "SEAT", set: { total: "12000" } }]), []);
  assert.deepEqual([seat(a).total, seat(a).discount_percent], ["12000", undefined]);
  const b = applyChanges(a, readChanges([{ action: "set_discount", sku: "SEAT", discount_percent: "7" }]), []);
  assert.deepEqual([seat(b).total, seat(b).discount_percent], [undefined, "7"]);
  const c = applyChanges(b, readChanges([{ action: "set_line_total", year: "Year 1", sku: "SEAT", total: "11000" }]), []);
  assert.deepEqual([seat(c).total, seat(c).discount_percent], ["11000", undefined]);
  const d = applyChanges(c, readChanges([{ action: "set_line_total", sku: "SEAT", total: null }]), []);
  assert.deepEqual([seat(d).total, seat(d).discount_percent], [undefined, undefined]);
  assert.throws(() => applyChanges(start(), readChanges([{ action: "set_line_total", sku: "NOPE", total: "1" }]), []), /change 1 \(set_line_total\) does not apply: no line has the SKU NOPE/);
  assert.throws(() => readChanges([{ action: "set_line_total", sku: "SEAT" }]), /needs total/);
});

test("price.ts with a target total: the example quote prices, and the report shows gross and discount amount per line", () => {
  const dir = scratch();
  const result = price({ catalogue: join(SAMPLES, "products.csv"), rules: join(SAMPLES, "price_rules.csv"), quote: join(SAMPLES, "quote_target_total.json"), out: dir });
  assert.equal(result["status"], "ready");
  assert.deepEqual(result["problems"], []);
  const report = readFileSync(join(dir, "quote_report.md"), "utf8");
  assert.match(report, /\| SKU \| Item \| Quantity \| Unit price \| Gross \| Discount \| Discount amount \| Total \|/);
  assert.match(report, /discount derived from the agreed total \$12,000\.00/);
});

// ------------------------------------------------------------------- calc.ts

test("calc.ts: percent to total, total to percent, discount amount to both, with an engine price and a limit check", () => {
  const forward = cli("calc.ts", ["--unit-price", "360", "--quantity", "150", "--discount", "12"]);
  assert.equal(forward.code, 0, forward.stdout);
  assert.deepEqual([forward.json["gross"], forward.json["discount_percent"], forward.json["discount_amount"], forward.json["net"]], ["$54,000.00", "12", "$6,480.00", "$47,520.00"]);
  const reverse = cli("calc.ts", ["--unit-price", "360", "--quantity", "150", "--total", "47520"]);
  assert.deepEqual([reverse.code, reverse.json["discount_percent"], reverse.json["discount_amount"]], [0, "12", "$6,480.00"]);
  const amount = cli("calc.ts", ["--unit-price", "360", "--quantity", "150", "--discount-amount", "6480"]);
  assert.deepEqual([amount.code, amount.json["discount_percent"], amount.json["net"]], [0, "12", "$47,520.00"]);
  // The engine's price: 150 seats reach the 315 tier; 40,000 is exactly 15.34392% off that. The limit measures the net
  // against catalogue list (150 x 360), 25.93% off, so it waits for approval.
  const sku = cli("calc.ts", ["--sku", "SEAT", "--catalogue", join(SAMPLES, "products.csv"), "--rules", join(SAMPLES, "price_rules.csv"), "--quantity", "150", "--total", "40000"]);
  assert.equal(sku.code, 0, sku.stdout);
  assert.deepEqual([sku.json["unit_price"], sku.json["gross"]], ["315", "$47,250.00"]);
  assert.deepEqual(sku.json["approval"], { needed: true, discount_percent: "25.92593", shown_percent: "25.93", max_percent: "20", rule: "Rep discount limit", basis: "net_vs_list" });
  assert.deepEqual([sku.json["discount_percent"], sku.json["net"], sku.json["warnings"]], ["15.34392", "$40,000.00", []]);
  const over = cli("calc.ts", ["--sku", "PLAT-CORE", "--catalogue", join(SAMPLES, "products.csv"), "--rules", join(SAMPLES, "price_rules.csv"), "--quantity", "1", "--discount", "25"]);
  assert.deepEqual([over.code, (over.json["approval"] as { needed: boolean; max_percent: string }).needed, (over.json["approval"] as { max_percent: string }).max_percent], [0, true, "20"]);
  // Year 3 of a 36-month term: the 7% uplift twice; an agreed 0% replaces the rules' 5% term discount.
  const later = cli("calc.ts", ["--sku", "SEAT", "--catalogue", join(SAMPLES, "products.csv"), "--rules", join(SAMPLES, "price_rules.csv"), "--quantity", "10", "--year", "3", "--term-months", "36", "--discount", "0"]);
  assert.deepEqual([later.code, later.json["unit_price"]], [0, "412.164"]);
});

test("calc.ts lists the rules it skipped, and applies dated rules on --start-on", () => {
  const args = ["--sku", "PLAT-CORE", "--catalogue", join(SAMPLES, "products.csv"), "--rules", join(SAMPLES, "price_rules.csv"), "--quantity", "1", "--discount", "0"];
  const undated = cli("calc.ts", args);
  assert.equal(undated.code, 0, undated.stdout);
  assert.deepEqual(undated.json["rules_skipped"], [{ name: "Autumn promotion", reason: "dated, and the quote has no start_on to check it against" }]);
  const dated = cli("calc.ts", [...args, "--start-on", "2025-10-01"]);
  assert.deepEqual(dated.json["rules_skipped"], []);
  assert.match(String(cli("calc.ts", [...args, "--start-on", "2025-13-01"]).json["error"]), /--start-on/);
});

test("calc.ts exits 1 on contradictions and negative results", () => {
  const cases: [string[], RegExp][] = [
    [["--unit-price", "10", "--quantity", "1"], /exactly one of --discount, --discount-amount or --total/],
    [["--unit-price", "10", "--quantity", "1", "--discount", "5", "--total", "9"], /exactly one of --discount, --discount-amount or --total/],
    [["--unit-price", "10", "--sku", "SEAT", "--quantity", "1", "--discount", "5"], /--unit-price or --sku, not both/],
    [["--sku", "SEAT", "--quantity", "1", "--discount", "5"], /--sku needs --catalogue and --rules/],
    [["--unit-price", "10", "--quantity", "2", "--total", "25"], /above the list total/],
    [["--unit-price", "10", "--quantity", "2", "--discount-amount", "25"], /the discount amount 25 is more than the gross \$20\.00/],
    [["--unit-price", "10", "--quantity", "-2", "--discount", "5"], /--quantity/],
    [["--unit-price", "10", "--quantity", "2", "--discount", "105"], /--discount/],
  ];
  for (const [args, message] of cases) {
    const result = cli("calc.ts", args);
    assert.equal(result.code, 1, args.join(" "));
    assert.match(String(result.json["error"]), message, args.join(" "));
  }
  assert.equal(cli("calc.ts", ["--unit-price", "10", "--quantity", "2", "--discount", "5", "--currency", "usd"]).code, 1);
});
