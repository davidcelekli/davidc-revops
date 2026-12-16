import { test } from "node:test";
import assert from "node:assert/strict";
import type { Product, Quote, Rule } from "./lib/types.ts";
import { expandPackage, graduatedBands, pendingApprovals, priceQuote } from "./lib/engine.ts";
import { decimalText, ONE, parseDecimal, priceLines } from "./lib/money.ts";

/** The price engine alone: every rule kind, with simulated products. Expected amounts are worked by hand. */

const product = (sku: string, name: string, list_price: string | null, family: string | null = "platform", billing = "recurring"): Product =>
  ({ sku, name, family, description: "", list_price, unit: "unit", billing, active: true, currency: null });
const CATALOGUE = new Map([
  product("PLAT", "Platform", "12000"),
  product("SEAT", "User seat", "120", "seats"),
  product("API", "API calls", "0.01", "usage", "usage"),
  product("ONB", "Onboarding", "5000", "services", "one_time"),
  product("SUP-P", "Premium support", "3000", "support"),
  product("PLAT-PRO", "Platform Pro", "24000"),
].map((one) => [one.sku, one]));
const rule = (name: string, kind: Rule["kind"], config: Record<string, unknown>, scope: { skus?: string[]; families?: string[] } = {}): Rule =>
  ({ name, kind, skus: scope.skus ?? [], families: scope.families ?? [], priority: 0, active: true, starts_on: null, ends_on: null, config });
const RULES: Rule[] = [
  rule("Seat volume", "volume_tier", { mode: "volume", tiers: [{ from: "1", unit_price: "120" }, { from: "100", unit_price: "100" }] }, { skus: ["SEAT"] }),
  rule("API bands", "volume_tier", { mode: "graduated", tiers: [{ from: "1", unit_price: "0.01" }, { from: "100001", unit_price: "0.005" }] }, { skus: ["API"] }),
  rule("Two-year term", "term_discount", { min_months: 24, discount_percent: "5" }, { families: ["platform"] }),
  rule("Platform with support", "bundle", { skus: ["PLAT", "SUP-P"], discount_percent: "10", includes: [{ sku: "ONB", quantity: "1" }] }),
  rule("Starter", "package", { items: [{ sku: "PLAT", quantity: "1" }, { sku: "SEAT", quantity: "10" }], discount_percent: "2" }),
  rule("Pro upgrade", "upgrade", { from_sku: "PLAT", to_sku: "PLAT-PRO", credit_percent: "100" }),
  rule("Rep limit", "discount_limit", { max_percent: "20" }),
  rule("Seat minimum", "minimum", { min_quantity: "5" }, { skus: ["SEAT"] }),
  rule("Uplift", "year_uplift", { percent: "10" }),
];
const quote = (years: Quote["years"], term_months = 12, currency = "USD"): Quote =>
  ({ template: "order_form", currency, term_months, start_on: null, years, values: {}, customer: {}, special_terms: [], sections: null, approved: [], signatories: [] });

test("volume and graduated tiers, a long-term discount and a yearly uplift", () => {
  const priced = priceQuote(quote([
    { key: "year_1", label: "Year 1", lines: [{ sku: "SEAT", quantity: "150" }, { sku: "API", quantity: "150000" }, { sku: "PLAT", quantity: "1" }] },
    { key: "year_2", label: "Year 2", lines: [{ sku: "PLAT", quantity: "1" }] },
  ], 24), CATALOGUE, RULES);
  const [one, two] = priced.years;
  assert.deepEqual(one!.lines.map((line) => line.line), [
    { sku: "SEAT", description: "User seat", quantity: "150", unit_price: "100" },
    { sku: "API", description: "API calls (1-100,000)", quantity: "100000", unit_price: "0.01" },
    { sku: "API", description: "API calls (100,001+)", quantity: "50000", unit_price: "0.005" },
    { sku: "PLAT", description: "Platform", quantity: "1", unit_price: "12000", discount_percent: "5" },
  ]);
  // 15,000 + 1,000 + 250 + 11,400.
  assert.equal(one!.net, "$27,650.00");
  assert.equal(one!.net_minor, "2765000");
  assert.deepEqual([two!.lines[0]!.line.unit_price, two!.lines[0]!.line.discount_percent], ["13200", "5"]);
  assert.equal(priced.totals.net, "$40,190.00");
  assert.ok(one!.notes.includes("SEAT: volume tier from 100 (Seat volume)"));
});

test("a bundle's discount and free product, a package's discount, and an agreed price over the rules", () => {
  const priced = priceQuote(quote([{ key: "year_1", label: "Year 1", lines: [
    ...expandPackage(RULES.find((one) => one.name === "Starter")!, 1_000_000n),
    { sku: "SUP-P", quantity: "1" },
    { sku: "SEAT", quantity: "3", unit_price: "90", description: "Extra seats" },
  ] }]), CATALOGUE, RULES);
  const lines = priced.years[0]!.lines.map((one) => one.line);
  assert.equal(lines.find((one) => one.sku === "PLAT")!.discount_percent, "12");
  assert.equal(lines.find((one) => one.description === "Extra seats")!.unit_price, "90");
  const onboarding = lines.find((one) => one.sku === "ONB")!;
  assert.deepEqual([onboarding.description, onboarding.discount_percent], ["Onboarding (included with Platform with support)", "100"]);
  assert.deepEqual(priced.warnings, ["Year 1: SEAT is below its minimum quantity of 5 (Seat minimum)"]);
});

test("a bundle's free one-time product comes with the first year only", () => {
  const year = (key: string, label: string) => ({ key, label, lines: [{ sku: "PLAT", quantity: "1" }, { sku: "SUP-P", quantity: "1" }] });
  const priced = priceQuote(quote([year("year_1", "Year 1"), year("year_2", "Year 2")], 24), CATALOGUE, RULES);
  assert.deepEqual(priced.years.map((one) => one.lines.some((line) => line.line.sku === "ONB")), [true, false]);
});

test("an upgrade credits what is left, and a discount above the limit waits for approval", () => {
  const priced = priceQuote(quote([{ key: "year_1", label: "Year 1", lines: [
    { sku: "PLAT-PRO", quantity: "1", discount_percent: "25", upgrade_from: { sku: "PLAT", remaining_months: 6 } },
    { sku: "NOPE", quantity: "1" },
    { sku: "CUSTOM", quantity: "1", unit_price: "500", description: "Custom report" },
  ] }]), CATALOGUE, RULES);
  const credit = priced.years[0]!.lines.find((one) => one.line.unit_price.startsWith("-"))!.line;
  assert.deepEqual(credit, { sku: "PLAT", description: "Credit for 6 unused months of Platform", quantity: "1", unit_price: "-6000", one_time: true });
  // The custom line waits for approval too (no catalogue product, and the rules set a discount limit).
  assert.deepEqual(priced.approvals, [
    { year: "Year 1", sku: "PLAT-PRO", discount_percent: "25", shown_percent: "25.00", max_percent: "20", rule: "Rep limit", basis: "discount" },
    { year: "Year 1", sku: "CUSTOM", discount_percent: "0", shown_percent: "0.00", max_percent: "0", rule: "custom lines need approval", basis: "custom_line", approver: "deal desk, after a product or engineering feasibility check", note: "Custom report: 1 x 500 USD" },
  ]);
  assert.deepEqual(priced.blockers, ["Year 1: there is no product with the SKU NOPE, so the line is not priced; give a description and unit price to quote it as a custom line"]);
  // 18,000 - 6,000 + 500.
  assert.equal(priced.totals.net, "$12,500.00");
});

test("each line rounds half away from zero to the currency's minor unit, and totals sum the rounded lines", () => {
  const catalogue = new Map([["TINY", product("TINY", "Tiny", "0.005")]]);
  // USD: 0.005 -> 0.01 per line; three lines -> 0.03, never 0.015 -> 0.02.
  const usd = priceQuote(quote([{ key: "year_1", label: "Year 1", lines: [{ sku: "TINY", quantity: "1" }, { sku: "TINY", quantity: "1" }, { sku: "TINY", quantity: "1" }] }]), catalogue, []);
  assert.equal(usd.totals.net_minor, "3");
  // JPY has no minor digits: 1,234.5 rounds to 1,235. KWD has three: 1.2345 rounds to 1.235 (1235 fils).
  const jpyCatalogue = new Map([["X", product("X", "X", "1234.5")]]);
  assert.equal(priceQuote(quote([{ key: "year_1", label: "Year 1", lines: [{ sku: "X", quantity: "1" }] }], 12, "JPY"), jpyCatalogue, []).totals.net, "¥1,235");
  const kwdCatalogue = new Map([["X", product("X", "X", "1.2345")]]);
  const kwd = priceQuote(quote([{ key: "year_1", label: "Year 1", lines: [{ sku: "X", quantity: "1" }] }], 12, "KWD"), kwdCatalogue, []);
  assert.deepEqual([kwd.totals.net_minor, kwd.totals.net], ["1235", "1.235 KWD"]);
  // A credit rounds away from zero too: -0.005 -> -0.01.
  assert.equal(priceLines([{ description: "Credit", quantity: "1", unit_price: "-0.005", one_time: true }], "USD").totals.net, -1n);
});

test("ACV, TCV and the effective discount against catalogue list prices", () => {
  const priced = priceQuote(quote([
    { key: "year_1", label: "Year 1", lines: [{ sku: "SEAT", quantity: "150" }, { sku: "ONB", quantity: "1" }] },
    { key: "year_2", label: "Year 2", lines: [{ sku: "SEAT", quantity: "150" }] },
  ], 24), CATALOGUE, RULES.filter((one) => one.name === "Seat volume"));
  // 150 seats at the 100 tier against a 120 list: 15,000 a year, 18,000 at list. Onboarding is one-time: in TCV, not ACV.
  assert.equal(priced.totals.tcv, "$35,000.00");
  assert.equal(priced.totals.acv, "$15,000.00");
  assert.equal(priced.totals.effective_discount_percent, "16.67");
});

test("rules out of date on the quote's start, inactive or dated on an undated quote are skipped and said", () => {
  const dated = [
    { ...rule("Old promo", "term_discount", { min_months: 1, discount_percent: "15" }), ends_on: "2026-06-30" },
    { ...rule("Next year", "term_discount", { min_months: 1, discount_percent: "15" }), starts_on: "2028-01-01" },
    { ...rule("Switched off", "term_discount", { min_months: 1, discount_percent: "15" }), active: false },
  ];
  const lines = [{ key: "year_1", label: "Year 1", lines: [{ sku: "PLAT", quantity: "1" }] }];
  const priced = priceQuote({ ...quote(lines), start_on: "2027-01-01" }, CATALOGUE, dated);
  assert.equal(priced.totals.net, "$12,000.00");
  assert.deepEqual(priced.skipped_rules.map((one) => one.reason), ["ended 2026-06-30, before the quote's start 2027-01-01", "starts 2028-01-01, after the quote's start 2027-01-01", "inactive"]);
  const undated = priceQuote(quote(lines), CATALOGUE, dated.slice(0, 1));
  assert.deepEqual(undated.skipped_rules.map((one) => one.reason), ["dated, and the quote has no start_on to check it against"]);
  // A product priced in another currency is used as is and said.
  const euro = new Map([["PLAT", { ...CATALOGUE.get("PLAT")!, currency: "EUR" }]]);
  assert.deepEqual(priceQuote(quote(lines), euro, []).warnings, ["PLAT has a EUR list price and the quote is in USD; the number is used as is, not converted"]);
});

// ------------------------------------------------------------------- boundaries (each kills a mutant the review found alive)

test("boundaries: a quantity exactly at a volume tier's from takes that tier", () => {
  const priced = priceQuote(quote([{ key: "year_1", label: "Year 1", lines: [{ sku: "SEAT", quantity: "100" }, { sku: "SEAT", quantity: "99" }] }]), CATALOGUE, RULES.filter((one) => one.name === "Seat volume"));
  assert.deepEqual(priced.years[0]!.lines.map((one) => one.line.unit_price), ["100", "120"]);
});

test("boundaries: a discount exactly at the limit needs no approval; a hundredth more does", () => {
  const limit = RULES.filter((one) => one.name === "Rep limit");
  const at = priceQuote(quote([{ key: "year_1", label: "Year 1", lines: [{ sku: "PLAT", quantity: "1", discount_percent: "20" }] }]), CATALOGUE, limit);
  assert.deepEqual(at.approvals, []);
  const over = priceQuote(quote([{ key: "year_1", label: "Year 1", lines: [{ sku: "PLAT", quantity: "1", discount_percent: "20.01" }] }]), CATALOGUE, limit);
  assert.equal(over.approvals.length, 1);
  // A custom line has no catalogue list, so its percentage is what the limit measures; the same boundary holds. It
  // always waits for its own approval as a custom line as well.
  const custom = (pct: string) => priceQuote(quote([{ key: "year_1", label: "Year 1", lines: [{ sku: "CUSTOM", quantity: "1", unit_price: "500", description: "Custom report", discount_percent: pct }] }]), CATALOGUE, limit).approvals.map((one) => one.basis);
  assert.deepEqual([custom("20"), custom("20.01")], [["custom_line"], ["custom_line", "discount"]]);
});

test("boundaries: the yearly uplift compounds (315 at 7% is 337.05, then 360.6435)", () => {
  const catalogue = new Map([["SUP", product("SUP", "Support", "315")]]);
  const year = (n: number) => ({ key: `year_${n}`, label: `Year ${n}`, lines: [{ sku: "SUP", quantity: "1" }] });
  const priced = priceQuote(quote([year(1), year(2), year(3)], 36), catalogue, [rule("Uplift 7", "year_uplift", { percent: "7" })]);
  assert.deepEqual(priced.years.map((one) => one.lines[0]!.line.unit_price), ["315", "337.05", "360.6435"]);
});

test("boundaries: stacked automatic discounts are capped at 100%, so no line goes below zero", () => {
  const rules = [rule("Big bundle", "bundle", { skus: ["PLAT", "SUP-P"], discount_percent: "60", includes: [] }), rule("Long term", "term_discount", { min_months: 12, discount_percent: "50" })];
  const priced = priceQuote(quote([{ key: "year_1", label: "Year 1", lines: [{ sku: "PLAT", quantity: "1" }, { sku: "SUP-P", quantity: "1" }] }]), CATALOGUE, rules);
  assert.deepEqual(priced.years[0]!.lines.map((one) => [one.line.discount_percent, one.total_minor]), [["100", "0"], ["100", "0"]]);
});

test("boundaries: a line total ending in half a cent rounds away from zero, and unit × quantity × (1 - discount) = total", () => {
  const catalogue = new Map([["X", product("X", "X", "10.05")]]);
  const priced = priceQuote(quote([{ key: "year_1", label: "Year 1", lines: [{ sku: "X", quantity: "1", discount_percent: "50" }] }]), catalogue, []);
  // 10.05 at 50% off is 5.025, rounded once to 5.03; the discount shown is what separates it from the 10.05 list amount.
  assert.deepEqual([priced.years[0]!.lines[0]!.total_minor, priced.years[0]!.lines[0]!.discount_minor], ["503", "502"]);
});

// ------------------------------------------------------------------- review regressions (P0 and P1)

const graduated = (name: string, sku: string, tiers: { from: string; unit_price: string }[]) => rule(name, "volume_tier", { mode: "graduated", tiers }, { skus: [sku] });

test("P0-1: graduated bands starting at 0 bill exactly the quantity (5 units of 0@10, 11@5 come to 50, not 60)", () => {
  const catalogue = new Map([["G0", product("G0", "Graduated from zero", "10", "g")]]);
  const priced = priceQuote(quote([{ key: "year_1", label: "Year 1", lines: [{ sku: "G0", quantity: "5" }] }]), catalogue, [graduated("G0 bands", "G0", [{ from: "0", unit_price: "10" }, { from: "11", unit_price: "5" }])]);
  assert.deepEqual(priced.years[0]!.lines.map((one) => [one.line.description, one.line.quantity, one.total]), [["Graduated from zero (1-10)", "5", "$50.00"]]);
  assert.equal(priced.totals.effective_discount_percent, "0.00");
});

test("P0-2: units below a first band that starts above 1 are priced at its price and said, never dropped", () => {
  const catalogue = new Map([["G10", product("G10", "Graduated from ten", "10", "g")]]);
  const rules = [graduated("G10 bands", "G10", [{ from: "10", unit_price: "8" }])];
  const fifteen = priceQuote(quote([{ key: "year_1", label: "Year 1", lines: [{ sku: "G10", quantity: "15" }] }]), catalogue, rules);
  assert.equal(fifteen.totals.net, "$120.00");
  assert.deepEqual(fifteen.warnings, ["Year 1: G10 has 9 units below the first band of G10 bands; they are priced at the first band's price"]);
  const five = priceQuote(quote([{ key: "year_1", label: "Year 1", lines: [{ sku: "G10", quantity: "5" }] }]), catalogue, rules);
  assert.deepEqual([five.years[0]!.lines.length, five.totals.net], [1, "$40.00"]);
});

/** A seeded generator, so a failing case can be replayed. */
function random(seed: number): () => number {
  let state = seed >>> 0;
  return () => {
    state = (Math.imul(state, 1_664_525) + 1_013_904_223) >>> 0;
    return state / 2 ** 32;
  };
}

test("property: graduated bands always add up to the line's quantity, and each whole unit is priced by the band it falls in", () => {
  const next = random(20261206);
  for (let run = 0; run < 400; run += 1) {
    const count = 1 + Math.floor(next() * 4);
    const froms = Array.from({ length: count }, () => Math.floor(next() * 30));
    if (next() < 0.5) froms[0] = 1;
    const tiers = froms.map((from, index) => ({ from: String(from), unit_price: String(10 - index), at: BigInt(from) * ONE }));
    const whole = Math.floor(next() * 60);
    const fraction = next() < 0.3 ? `.${Math.floor(next() * 999_999) + 1}` : "";
    const quantity = parseDecimal(`${whole}${fraction}`)!;
    const { bands } = graduatedBands(tiers, quantity, 99n * ONE, "X");
    const sum = bands.reduce((total, band) => total + band.quantity, 0n);
    assert.equal(sum, quantity, `run ${run}: tiers ${froms.join(",")} quantity ${decimalText(quantity)} banded as ${decimalText(sum)}`);
    if (fraction !== "") continue;
    // Oracle: unit u costs the price of the tier with the largest from at or below u (a from of 0 reads as 1); units
    // below every tier take the lowest tier's price.
    const sorted = [...tiers].sort((a, b) => Number(a.at - b.at));
    let expected = 0n;
    for (let unit = 1; unit <= whole; unit += 1) {
      const hit = [...sorted].reverse().find((tier) => Math.max(1, Number(tier.from)) <= unit) ?? sorted[0]!;
      expected += parseDecimal(hit.unit_price)!;
    }
    const actual = bands.reduce((total, band) => total + (band.price * band.quantity) / ONE, 0n);
    assert.equal(actual, expected, `run ${run}: tiers ${froms.join(",")} quantity ${whole}`);
  }
});

test("P0-3: a discount written as an agreed price, a tier price or a stack is measured as net against catalogue list", () => {
  const limit = RULES.filter((one) => one.name === "Rep limit");
  const agreed = priceQuote(quote([{ key: "year_1", label: "Year 1", lines: [{ sku: "PLAT", quantity: "1", unit_price: "8400" }] }]), CATALOGUE, limit);
  assert.deepEqual(agreed.approvals, [{ year: "Year 1", sku: "PLAT", discount_percent: "30", shown_percent: "30.00", max_percent: "20", rule: "Rep limit", basis: "net_vs_list" }]);
  // A seat tier price of 100 against a 120 list, and 15% agreed on top: 85 against 120 is 29.17% off.
  const stacked = priceQuote(quote([{ key: "year_1", label: "Year 1", lines: [{ sku: "SEAT", quantity: "150", discount_percent: "15" }] }]), CATALOGUE, [...limit, ...RULES.filter((one) => one.name === "Seat volume")]);
  assert.deepEqual(stacked.approvals.map((one) => [one.discount_percent, one.shown_percent, one.basis]), [["29.166667", "29.17", "net_vs_list"]]);
  // A price of 1 against a list of 120.
  const cut = priceQuote(quote([{ key: "year_1", label: "Year 1", lines: [{ sku: "SEAT", quantity: "40", unit_price: "1" }] }]), CATALOGUE, limit);
  assert.deepEqual(cut.approvals.map((one) => [one.discount_percent, one.shown_percent]), [["99.166667", "99.17"]]);
});

test("P0-3: a negative price is refused, a credit needs an upgrade rule and is capped at its line, and TCV cannot go below zero", () => {
  const custom = priceQuote(quote([{ key: "year_1", label: "Year 1", lines: [{ sku: "PLAT", quantity: "1" }, { sku: "GOODWILL", quantity: "1", unit_price: "-14000", description: "Goodwill" }] }]), CATALOGUE, []);
  assert.match(custom.blockers.join("\n"), /GOODWILL has a negative price/);
  const noRule = priceQuote(quote([{ key: "year_1", label: "Year 1", lines: [{ sku: "SEAT", quantity: "40", upgrade_from: { sku: "PLAT", quantity: "5", remaining_months: 120 } }] }]), CATALOGUE, []);
  assert.match(noRule.blockers.join("\n"), /no upgrade rule from PLAT to SEAT/);
  assert.equal(noRule.totals.net, "$4,800.00");
  // With the rule: 5 × 12,000 × 12 months would credit 60,000 against a 24,000 line; the credit stops at the line.
  const capped = priceQuote(quote([{ key: "year_1", label: "Year 1", lines: [{ sku: "PLAT-PRO", quantity: "1", upgrade_from: { sku: "PLAT", quantity: "5", remaining_months: 12 } }] }]), CATALOGUE, RULES.filter((one) => one.name === "Pro upgrade"));
  assert.equal(capped.totals.net, "$0.00");
  assert.match(capped.warnings.join("\n"), /capped at the PLAT-PRO line's net, \$24,000\.00/);
  assert.deepEqual(capped.blockers, []);
});

test("P0-5: a bundle unlocks only when every product in it is bought (quantity above zero)", () => {
  const priced = priceQuote(quote([{ key: "year_1", label: "Year 1", lines: [{ sku: "PLAT", quantity: "1" }, { sku: "SUP-P", quantity: "0" }] }]), CATALOGUE, RULES.filter((one) => one.name === "Platform with support"));
  assert.deepEqual(priced.years[0]!.lines.map((one) => [one.line.sku, one.line.discount_percent ?? "-"]), [["PLAT", "-"], ["SUP-P", "-"]]);
  assert.equal(priced.totals.net, "$12,000.00");
});

test("P1-1: years must match the term, a short last year needs an agreed price, and ACV is the net per year of the term", () => {
  const seats = (n: number) => Array.from({ length: n }, (_, index) => ({ key: `year_${index + 1}`, label: `Year ${index + 1}`, lines: [{ sku: "SEAT", quantity: "10" }] }));
  assert.deepEqual(priceQuote(quote(seats(1), 36), CATALOGUE, []).blockers, ["the quote has 1 year of lines but a 36-month term needs 3; change term_months or the years (set_years sets both)"]);
  const eighteen = priceQuote(quote(seats(2), 18), CATALOGUE, []);
  assert.deepEqual(eighteen.blockers, ["Year 2 covers 6 months, but SEAT would be billed a full year at list price; give the line an agreed unit_price for the part year"]);
  const prorated = priceQuote(quote([...seats(1), { key: "year_2", label: "Year 2", lines: [{ sku: "SEAT", quantity: "10", unit_price: "60" }] }], 18), CATALOGUE, []);
  // 1,200 + 600 over 18 months: ACV 1,200 a year, and no discount against 18 months of list.
  assert.deepEqual([prorated.blockers, prorated.totals.tcv, prorated.totals.acv, prorated.totals.effective_discount_percent], [[], "$1,800.00", "$1,200.00", "0.00"]);
});

test("P2-3: the term discount is the one for the longest term the quote reaches", () => {
  const rules = [rule("T12", "term_discount", { min_months: 12, discount_percent: "5" }), rule("T36", "term_discount", { min_months: 36, discount_percent: "10" })];
  const year = (n: number) => ({ key: `year_${n}`, label: `Year ${n}`, lines: [{ sku: "PLAT", quantity: "1" }] });
  assert.equal(priceQuote(quote([year(1), year(2), year(3)], 36), CATALOGUE, rules).years[0]!.lines[0]!.line.discount_percent, "10");
});

test("an uplifted unit price keeps two decimals more than the currency or its own price, whichever has more", () => {
  const catalogue = new Map([["API", product("API", "API calls", "0.0015", "usage", "usage")], ["SUP", product("SUP", "Support", "315")]]);
  const year = (n: number) => ({ key: `year_${n}`, label: `Year ${n}`, lines: [{ sku: "API", quantity: "1000000" }, { sku: "SUP", quantity: "1" }] });
  const priced = priceQuote(quote([year(1), year(2), year(3)], 36), catalogue, [rule("Uplift 7", "year_uplift", { percent: "7" })]);
  // 0.0015 × 1.07 = 0.001605 (kept, not cut to 0.0016); 315 × 1.07² = 360.6435 (four decimals for USD).
  assert.deepEqual(priced.years.map((one) => one.lines.map((line) => line.line.unit_price)), [["0.0015", "315"], ["0.001605", "337.05"], ["0.001717", "360.6435"]]);
});

test("P2-2: an approval written as 25.0 covers the engine's 25", () => {
  const priced = priceQuote(quote([{ key: "year_1", label: "Year 1", lines: [{ sku: "PLAT", quantity: "1", discount_percent: "25" }] }]), CATALOGUE, RULES.filter((one) => one.name === "Rep limit"));
  assert.deepEqual(pendingApprovals(priced, [{ year: "year 1", sku: "PLAT", discount_percent: "25.0", by: "CFO" }]), []);
  assert.equal(pendingApprovals(priced, [{ year: "Year 1", sku: "PLAT", discount_percent: "25.01", by: "CFO" }]).length, 1);
});
