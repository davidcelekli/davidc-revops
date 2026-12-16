import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { cli, readyQuote, scratch, writeJson, writeText } from "./test_helpers.ts";

/** Configuration rules, part years and ramps, prices per currency, spend discounts, margin floors and billing terms. */

const PRODUCTS = [
  "sku,name,family,description,list_price,unit,billing,active,currency,cost",
  "CORE,Core,platform,,12000,year,recurring,true,USD,3000",
  "SEAT,Seat,seats,,360,user,recurring,true,USD,90",
  "ADDON,Add-on,addons,,1200,year,recurring,true,USD,300",
  "RIVAL,Old module,addons,,1000,year,recurring,true,USD,100",
  "SETUP,Setup,services,,5000,project,one_time,true,USD,4000",
  "CALLS,Calls,usage,,0.01,call,usage,true,USD,",
].join("\n");
type Rule = [name: string, kind: string, skus: string, config: unknown];
const rulesCsv = (rules: Rule[]) => ["name,kind,skus,families,priority,active,starts_on,ends_on,config", ...rules.map(([name, kind, skus, config]) => `${name},${kind},"${skus}",,0,true,,,"${JSON.stringify(config).replace(/"/g, '""')}"`)].join("\n");

interface Line { line: { sku: string; description: string; unit_price: string; discount_percent?: string }; total: string; total_minor: string; starts_on?: string }
interface Out {
  code: number; status: string; problems: string[]; missing: string[]; warnings: string[]; skipped: { name: string; reason: string }[]; years: { net: string; net_minor: string; lines: Line[]; notes: string[] }[];
  approvals: { year: string; sku: string; discount_percent: string; basis: string; approver?: string; note?: string }[];
  totals: Record<string, string>; margin?: { margin_percent: string; lines_without_cost: string[] }; schedule?: { invoice_on: string; due_on: string; covers_from: string; covers_to: string; amount_minor: string }[];
  hash: string; dir: string; error?: string;
}
function priced(quote: Record<string, unknown>, rules: Rule[] = [], products = PRODUCTS, more: string[] = []): Out {
  const dir = scratch();
  const result = cli("price.ts", ["--catalogue", writeText(dir, "p.csv", products), "--rules", writeText(dir, "r.csv", rulesCsv(rules)), "--quote", writeJson(dir, "q.json", quote), ...more, "--out", join(dir, "out")]);
  if (result.code !== 0) return { code: result.code, error: String(result.json["error"]), dir } as Out;
  const file = JSON.parse(readFileSync(join(dir, "out", "priced_quote.json"), "utf8"));
  return {
    code: 0, status: file.status, problems: file.problems, missing: file.missing_values, warnings: file.priced.warnings, skipped: file.priced.skipped_rules, years: file.priced.years, approvals: file.approvals_pending,
    totals: file.priced.totals, margin: file.priced.margin, schedule: file.invoice_schedule, hash: file.quote_hash, dir: join(dir, "out"),
  };
}
const ready = (lines: unknown[], more: Record<string, unknown> = {}) => readyQuote({ lines, ...more });
/** The ready quote with billing fields in place of the two free-text values. */
const billed = (lines: unknown[], billing: unknown, more: Record<string, unknown> = {}) => {
  const quote = ready(lines, { billing, ...more });
  const values = { ...(quote["values"] as Record<string, string>) };
  delete values["payment_terms"];
  delete values["billing_frequency"];
  return { ...quote, values };
};
const one = (sku: string, quantity = "1", more: Record<string, unknown> = {}) => ({ sku, quantity, ...more });

// ------------------------------------------------------------------- what may be sold together

test("a product that needs another is a problem without it, and fine once it is bought or owned", () => {
  const rules: Rule[] = [["Add-on base", "requires", "ADDON", { any_of: ["CORE"], reason: "it runs inside Core" }]];
  const without = priced(ready([one("ADDON")]), rules);
  assert.equal(without.status, "problems");
  assert.match(without.problems.join(), /ADDON needs one of CORE.*it runs inside Core/);
  assert.equal(priced(ready([one("ADDON"), one("CORE")]), rules).status, "ready");
  assert.equal(priced(ready([one("ADDON")], { owned_skus: ["CORE"] }), rules).status, "ready");
  // A line of zero does not meet the need.
  assert.equal(priced(ready([one("ADDON"), one("CORE", "0")]), rules).status, "problems");
});

test("all_of wants every product; products that exclude each other are caught from either side", () => {
  assert.match(priced(ready([one("ADDON"), one("CORE")]), [["Needs both", "requires", "ADDON", { all_of: ["CORE", "SEAT"] }]]).problems.join(), /ADDON needs SEAT/);
  const rules: Rule[] = [["Old and new", "excludes", "ADDON", { skus: ["RIVAL"] }]];
  assert.match(priced(ready([one("ADDON"), one("RIVAL")]), rules).problems.join(), /ADDON cannot be sold with RIVAL/);
  assert.match(priced(ready([one("ADDON")], { owned_skus: ["RIVAL"] }), rules).problems.join(), /ADDON cannot be sold with RIVAL/);
  assert.equal(priced(ready([one("RIVAL")]), rules).status, "ready");
});

test("quantity rules: least, most, multiples and matching, over all of a product's lines", () => {
  const says = (config: unknown, lines: unknown[]) => priced(ready(lines), [["Q", "quantity_rule", "SEAT", config]]).problems.join();
  assert.match(says({ min: "10" }, [one("SEAT", "9")]), /below the least allowed, 10/);
  assert.equal(says({ min: "10" }, [one("SEAT", "4"), one("SEAT", "6")]), "");
  assert.match(says({ max: "10" }, [one("SEAT", "11")]), /above the most allowed, 10/);
  assert.match(says({ multiple_of: "5" }, [one("SEAT", "12")]), /multiples of 5/);
  assert.match(says({ match_sku: "ADDON" }, [one("SEAT", "12"), one("ADDON", "2")]), /same quantity as ADDON: 12 against 2/);
});

test("a rule set to warn says so and does not stop the quote", () => {
  const out = priced(ready([one("SEAT", "9")]), [["Q", "quantity_rule", "SEAT", { min: "10", level: "warn" }]]);
  assert.equal(out.status, "ready");
  assert.match(out.warnings.join(), /below the least allowed/);
});

test("a configuration rule that names no product is not read, rather than hitting every quote", () => {
  const out = priced(ready([one("CORE")]), [["Everything", "requires", "", { any_of: ["SEAT"] }]]);
  assert.equal(out.status, "ready");
  assert.match(out.skipped.map((each) => each.reason).join(), /must name the SKUs or families/);
});

// ------------------------------------------------------------------- part of a year

test("an 18-month quote at list price prices the half year, with no discount and no approval even at a 0% limit", () => {
  const limit: Rule[] = [["None", "discount_limit", "", { max_percent: "0" }]];
  const quote = ready([one("CORE"), one("SEAT", "7")], { term_months: 18, proration: "monthly" });
  const out = priced(quote, limit);
  assert.equal(out.status, "ready");
  assert.equal(out.years[1]!.lines[0]!.line.unit_price, "6000");
  assert.equal(out.years[1]!.net, "$7,260.00");
  assert.equal(out.totals["effective_discount_percent"], "0.00");
  // By days the half year is 182 of 366 (2028 is a leap year), and still 0% off: both sides are the same rounded price.
  const daily = priced({ ...quote, proration: "daily" }, limit);
  assert.equal(daily.status, "ready");
  assert.equal(daily.years[1]!.lines[0]!.line.unit_price, "5967.2131");
  assert.match(daily.years[1]!.notes.join(), /182 of 366 days/);
});

test("a part year with no proration still asks for an agreed price", () => {
  assert.match(priced(ready([one("CORE")], { term_months: 18 })).problems.join(), /billed a full year at list price/);
});

test("a discount on a prorated line is measured against the prorated list price", () => {
  const limit: Rule[] = [["Rep", "discount_limit", "", { max_percent: "10" }]];
  const at = (discount: string) => priced(ready([one("CORE", "1", { discount_percent: discount })], { term_months: 6, proration: "monthly" }), limit);
  assert.equal(at("10").approvals.length, 0);
  assert.equal(at("11").approvals[0]!.discount_percent, "11");
});

test("a ramp: seats added in month seven are charged for six months and reach the tier of all the seats", () => {
  const tiers: Rule[] = [["Volume", "volume_tier", "SEAT", { tiers: [{ from: "1", unit_price: "360" }, { from: "100", unit_price: "300" }] }]];
  const out = priced(ready([one("SEAT", "60"), one("SEAT", "40", { starts_on: "2027-07-01" })], { proration: "monthly" }), tiers);
  assert.equal(out.status, "ready");
  const [first, added] = out.years[0]!.lines;
  assert.equal(first!.line.unit_price, "360");
  assert.equal(added!.line.unit_price, "150");
  assert.equal(added!.starts_on, "2027-07-01");
  assert.match(added!.line.description, /from 2027-07-01/);
  assert.equal(added!.total, "$6,000.00");
});

test("a start date needs proration, must be inside its year, and by months must be a month's first day", () => {
  const start = (starts_on: string, more: Record<string, unknown>) => priced(ready([one("SEAT", "5", { starts_on })], more)).problems.join();
  assert.match(start("2027-07-01", {}), /set proration/);
  assert.match(start("2028-07-01", { proration: "monthly" }), /outside its contract year \(2027-01-01 to 2027-12-31\)/);
  assert.match(start("2027-07-10", { proration: "monthly" }), /not the first day of a month/);
  assert.equal(start("2027-07-10", { proration: "daily" }), "");
});

test("a part-year price rises with the yearly uplift before it is cut to the part", () => {
  const out = priced(ready([one("CORE")], { term_months: 18, proration: "monthly" }), [["Up", "year_uplift", "", { percent: "10" }]]);
  assert.equal(out.years[1]!.lines[0]!.line.unit_price, "6600");
});

// ------------------------------------------------------------------- prices per currency

const BOOK = `${PRODUCTS}\nCORE,Core,platform,,11000,year,recurring,true,EUR,2800`;

test("a product with a price per currency uses the quote's own, and is not a duplicate", () => {
  const out = priced(ready([one("CORE")], { currency: "EUR" }), [], BOOK);
  assert.equal(out.years[0]!.net, "€11,000.00");
  assert.equal(out.warnings.length, 0);
  assert.equal(priced(ready([one("CORE")]), [], BOOK).years[0]!.net, "$12,000.00");
});

test("a price book with no price in the quote's currency blocks it, instead of using another currency's number", () => {
  const out = priced(ready([one("CORE")], { currency: "GBP" }), [], BOOK);
  assert.equal(out.status, "problems");
  assert.match(out.problems.join(), /CORE has no list price in GBP/);
});

test("the same currency twice is still a duplicate, and so is a row with no currency", () => {
  assert.match(priced(ready([one("CORE")]), [], `${PRODUCTS}\nCORE,Core,platform,,9000,year,recurring,true,USD,`).warnings.join(), /lists CORE more than once/);
  assert.match(priced(ready([one("CORE")]), [], `${PRODUCTS}\nCORE,Core,platform,,9000,year,recurring,true,,`).warnings.join(), /lists CORE more than once/);
});

test("tier prices on a price book must say their currency, and a rule for another currency is left out", () => {
  const tier = (currency?: string): Rule => [`Tier ${currency ?? "any"}`, "volume_tier", "CORE", { tiers: [{ from: "1", unit_price: "10000" }], ...(currency === undefined ? {} : { currency }) }];
  assert.match(priced(ready([one("CORE")], { currency: "EUR" }), [tier()], BOOK).problems.join(), /tier prices without a currency/);
  const out = priced(ready([one("CORE")], { currency: "EUR" }), [tier("USD")], BOOK);
  assert.equal(out.years[0]!.net, "€11,000.00");
  assert.match(out.skipped.map((each) => each.reason).join(), /is for USD/);
});

// ------------------------------------------------------------------- spend discounts and conditions

test("a spend discount reads the year's recurring list value, not one-time items, and goes on each covered line", () => {
  const ladder: Rule[] = [["Spend", "spend_discount", "", { tiers: [{ from: "10000", discount_percent: "5" }, { from: "15000", discount_percent: "8" }] }]];
  assert.equal(priced(ready([one("CORE"), one("SETUP")]), ladder).years[0]!.lines[0]!.line.discount_percent, "5");
  const out = priced(ready([one("CORE"), one("SEAT", "10"), one("SETUP")]), ladder);
  assert.deepEqual(out.years[0]!.lines.map((each) => each.line.discount_percent), ["8", "8", undefined]);
  assert.match(out.years[0]!.notes.join(), /spend of 15,600 USD a year at list/);
});

test("a spend ladder with no currency is not given on a product with a price per currency", () => {
  const book = `${PRODUCTS}\nCORE,Core,platform,,1500000,year,recurring,true,JPY,`;
  const rules = (more: object): Rule[] => [["Ladder", "spend_discount", "CORE", { tiers: [{ from: "20000", discount_percent: "10" }], ...more }]];
  const out = priced(ready([one("CORE")], { currency: "JPY" }), rules({}), book);
  assert.equal(out.years[0]!.net_minor, "1500000");
  assert.match(out.warnings.join(), /spend tiers without a currency/);
  assert.equal(priced(ready([one("CORE")], { currency: "JPY" }), rules({ currency: "JPY" }), book).years[0]!.net_minor, "1350000");
});

test("a limit for monthly billing applies to monthly quotes, and to a quote that does not say", () => {
  const rules: Rule[] = [["No discount monthly", "discount_limit", "", { max_percent: "0", applies_when: { billing_frequency: ["monthly"] } }], ["Rep", "discount_limit", "", { max_percent: "20" }]];
  const line = [one("CORE", "1", { discount_percent: "10" })];
  assert.equal(priced(billed(line, { frequency: "monthly", net_days: 30 }), rules).approvals.length, 1);
  assert.equal(priced(billed(line, { frequency: "annual", net_days: 30 }), rules).approvals.length, 0);
  assert.equal(priced(ready(line), rules).approvals.length, 1);
});

test("a discount with a condition is not given when the quote does not meet it or does not say", () => {
  const rules: Rule[] = [["Small firms", "term_discount", "", { min_months: 12, discount_percent: "10", applies_when: { customer: { segment: ["SMB"] } } }]];
  const quote = ready([one("CORE")]);
  const as = (segment?: string) => priced({ ...quote, customer: { ...(quote["customer"] as object), ...(segment === undefined ? {} : { segment }) } }, rules);
  assert.equal(as("smb").years[0]!.net, "$10,800.00");
  assert.equal(as("enterprise").years[0]!.net, "$12,000.00");
  const silent = as();
  assert.equal(silent.years[0]!.net, "$12,000.00");
  assert.match(silent.skipped.map((each) => each.reason).join(), /does not say/);
});

// ------------------------------------------------------------------- margin

const FLOOR: Rule[] = [["Floor", "margin_floor", "", { min_percent: "70", approver: "CFO" }]];

test("a margin exactly at the floor passes; below it needs the named approver, for exactly that shortfall", () => {
  const at = priced(ready([one("CORE", "1", { total: "10000" })]), FLOOR);
  assert.equal(at.status, "ready");
  assert.equal(at.margin!.margin_percent, "70.00");
  const below = priced(ready([one("CORE", "1", { total: "9000" })]), FLOOR);
  assert.equal(below.status, "needs_approval");
  assert.deepEqual([below.approvals[0]!.sku, below.approvals[0]!.discount_percent, below.approvals[0]!.approver], ["margin:CORE", "3.333333", "CFO"]);
  const approve = (role: string) => priced(ready([one("CORE", "1", { total: "9000" })], { approved: [{ year: "Year 1", sku: "margin:CORE", discount_percent: "3.333333", by: "A. Person", role }] }), FLOOR).status;
  assert.equal(approve("CFO"), "ready");
  assert.equal(approve("VP Sales"), "needs_approval");
});

test("a margin approval does not approve the discount on the same line, nor the other way round", () => {
  const rules: Rule[] = [...FLOOR, ["Rep", "discount_limit", "", { max_percent: "10" }]];
  const out = priced(ready([one("CORE", "1", { discount_percent: "25" })], { approved: [{ year: "Year 1", sku: "CORE", discount_percent: "25", by: "CFO" }] }), rules);
  assert.deepEqual(out.approvals.map((each) => each.basis), ["margin"]);
});

test("a product with no cost is said, not passed in silence; a line given away is below any floor", () => {
  const out = priced(ready([one("CALLS", "100", { overage_unit_price: "0.02", unused_commitment: "expires" })]), FLOOR);
  assert.match(out.warnings.join(), /CALLS has no cost in USD/);
  assert.deepEqual(out.margin!.lines_without_cost, ["CALLS"]);
  assert.equal(priced(ready([one("CORE", "1", { discount_percent: "100" })]), FLOOR).approvals[0]!.discount_percent, "100");
});

test("a part year carries the same part of its cost", () => {
  assert.equal(priced(ready([one("CORE")], { term_months: 6, proration: "monthly" }), FLOOR).margin!.margin_percent, "75.00");
  assert.equal(priced(ready([one("CORE", "1", { unit_price: "6000" })], { term_months: 6 }), FLOOR).margin!.margin_percent, "75.00");
});

test("cost and margin never reach the document, its audit or the certificate", () => {
  const quote = ready([one("CORE", "1", { total: "9000" })], { approved: [{ year: "Year 1", sku: "margin:CORE", discount_percent: "4.566667", by: "Marta Finch", role: "CFO" }] });
  const out = priced(quote, FLOOR, PRODUCTS.replace("USD,3000", "USD,3111"));
  assert.equal(out.status, "ready");
  const doc = join(out.dir, "doc");
  const signed = join(out.dir, "signed");
  assert.equal(cli("document.ts", ["--quote", join(out.dir, "priced_quote.json"), "--out", doc]).code, 0);
  for (const [role, name, email] of [["client", "Casey Client", "casey@example.com"], ["provider", "Pat Provider", "pat@example.org"]] as const) {
    assert.equal(cli("sign.ts", ["--document", doc, "--role", role, "--name", name, "--email", email, "--now", role === "client" ? "2026-12-02T09:00:00Z" : "2026-12-03T09:00:00Z", "--out", signed]).code, 0);
  }
  for (const path of [join(doc, "document.md"), join(doc, "document.html"), join(doc, "document.json"), join(doc, "audit.json"), join(signed, "audit.json")]) {
    assert.doesNotMatch(readFileSync(path, "utf8"), /margin:CORE|Marta Finch|3,?111/, path);
  }
});

// ------------------------------------------------------------------- billing terms and invoices

const total = (out: Out) => out.schedule!.reduce((sum, each) => sum + BigInt(each.amount_minor), 0n).toString();

test("invoices add up to the total exactly, with the remainder on the last", () => {
  for (const frequency of ["monthly", "quarterly", "semiannual", "annual", "upfront"]) {
    for (const timing of frequency === "upfront" ? ["advance"] : ["advance", "arrears"]) {
      const out = priced(billed([one("CORE", "1", { total: "9999.99" }), one("SEAT", "7"), one("SETUP")], { frequency, timing, net_days: 45 }, { term_months: 18, proration: "monthly", lines: [one("CORE"), one("SEAT", "7"), one("SETUP")] }));
      assert.equal(out.status, "ready", JSON.stringify(out.problems));
      assert.equal(total(out), out.totals["tcv_minor"], `${frequency} ${timing}`);
    }
  }
  const out = priced(billed([one("CORE", "1", { total: "100" })], { frequency: "monthly", net_days: 30 }));
  assert.deepEqual(out.schedule!.map((each) => each.amount_minor), [...Array(11).fill("833"), "837"]);
  assert.deepEqual([out.schedule![0]!.invoice_on, out.schedule![0]!.due_on, out.schedule![0]!.covers_to], ["2027-01-01", "2027-01-31", "2027-01-31"]);
});

test("arrears invoices at the end of each period; a one-time item is billed at the start either way", () => {
  const out = priced(billed([one("CORE"), one("SETUP")], { frequency: "quarterly", timing: "arrears", net_days: 0 }));
  assert.deepEqual(out.schedule!.map((each) => [each.invoice_on, each.amount_minor]), [["2027-01-01", "500000"], ["2027-03-31", "300000"], ["2027-06-30", "300000"], ["2027-09-30", "300000"], ["2027-12-31", "300000"]]);
});

test("a line added mid-year is billed from the day it starts", () => {
  const out = priced(billed([one("CORE"), one("ADDON", "1", { starts_on: "2027-07-01" })], { frequency: "quarterly", net_days: 30 }, { proration: "monthly" }));
  assert.deepEqual(out.schedule!.map((each) => [each.invoice_on, each.amount_minor]), [["2027-01-01", "300000"], ["2027-04-01", "300000"], ["2027-07-01", "330000"], ["2027-10-01", "330000"]]);
  const annual = priced(billed([one("CORE"), one("ADDON", "1", { starts_on: "2027-07-01" })], { frequency: "annual", net_days: 30 }, { proration: "monthly" }));
  assert.deepEqual(annual.schedule!.map((each) => [each.invoice_on, each.amount_minor]), [["2027-01-01", "1200000"], ["2027-07-01", "60000"]]);
});

test("a credit larger than its invoice is carried to the next, and no invoice is below zero", () => {
  const rules: Rule[] = [["Move", "upgrade", "", { from_sku: "RIVAL", to_sku: "CORE" }]];
  const out = priced(billed([one("CORE", "1", { upgrade_from: { sku: "RIVAL", quantity: "3", remaining_months: 6 } })], { frequency: "monthly", net_days: 30 }), rules);
  assert.equal(total(out), out.totals["tcv_minor"]);
  assert.deepEqual(out.schedule!.slice(0, 2).map((each) => [each.invoice_on, each.amount_minor]), [["2027-02-01", "50000"], ["2027-03-01", "100000"]]);
});

test("a start on the 31st bills on each month's last day", () => {
  const out = priced(billed([one("CORE")], { frequency: "monthly", net_days: 0 }, { start_on: "2027-01-31" }));
  assert.deepEqual(out.schedule!.slice(0, 4).map((each) => each.invoice_on), ["2027-01-31", "2027-02-28", "2027-03-31", "2027-04-30"]);
});

test("the document shows the terms and the invoices from the fields", () => {
  const out = priced(billed([one("CORE")], { frequency: "quarterly", net_days: 45 }));
  assert.equal(out.status, "ready");
  assert.equal(cli("document.ts", ["--quote", join(out.dir, "priced_quote.json"), "--out", join(out.dir, "doc")]).code, 0);
  const text = readFileSync(join(out.dir, "doc", "document.md"), "utf8");
  assert.match(text, /Net 45/);
  assert.match(text, /Quarterly, in advance/);
  assert.match(text, /## Invoice schedule[\s\S]*2027-04-01[\s\S]*\$3,000\.00/);
  assert.match(readFileSync(join(out.dir, "invoice_schedule.csv"), "utf8"), /^1,2027-01-01,2027-02-15,2027-01-01,2027-03-31,USD,300000/m);
});

test("words that disagree with the billing fields are a problem; words that agree are kept", () => {
  const say = (payment_terms: string, billing_frequency: string) => {
    const quote = ready([one("CORE")], { billing: { frequency: "annual", net_days: 30 } });
    return priced({ ...quote, values: { ...(quote["values"] as object), payment_terms, billing_frequency } });
  };
  assert.equal(say("Net 30 days from the invoice date", "Annually in advance").status, "ready");
  assert.match(say("Net 60", "Annually in advance").problems.join(), /says "Net 60", and billing says Net 30/);
  assert.match(say("Net 30", "Semi-annually").problems.join(), /billing_frequency says/);
  assert.match(say("Net 30", "Annually in arrears").problems.join(), /billing_frequency says/);
});

test("payment terms past the standard wait for approval of exactly those terms; a policy needs terms to check", () => {
  const rules: Rule[] = [["Standard terms", "payment_terms", "", { max_net_days: 45, frequencies: ["annual", "quarterly"], approver: "CFO" }]];
  assert.equal(priced(billed([one("CORE")], { frequency: "annual", net_days: 45 }), rules).status, "ready");
  const late = priced(billed([one("CORE")], { frequency: "monthly", net_days: 60 }), rules);
  assert.deepEqual([late.approvals[0]!.sku, late.approvals[0]!.approver], ["payment_terms:monthly-advance-net60", "CFO"]);
  const approved = [{ year: "all", sku: "payment_terms:monthly-advance-net60", discount_percent: "0", by: "Jo Field", role: "CFO" }];
  assert.equal(priced(billed([one("CORE")], { frequency: "monthly", net_days: 60 }, { approved }), rules).status, "ready");
  assert.equal(priced(billed([one("CORE")], { frequency: "monthly", net_days: 90 }, { approved }), rules).status, "needs_approval");
  assert.match(priced(ready([one("CORE")]), rules).problems.join(), /no billing terms to check/);
});

test("billing terms and a line's start date are part of what an approval is bound to", () => {
  const hash = (net_days: number) => priced(billed([one("CORE")], { frequency: "annual", net_days })).hash;
  assert.notEqual(hash(30), hash(60));
  assert.equal(hash(30), hash(30));
});

test("typed changes set the billing terms and the proration", () => {
  const dir = scratch();
  const changes = writeJson(dir, "c.json", [{ action: "set_billing", billing: { frequency: "quarterly", net_days: 45 } }, { action: "set_term", term_months: 6, proration: "monthly" }]);
  const out = priced(ready([one("CORE")]), [], PRODUCTS, ["--changes", changes]);
  assert.equal(out.status, "ready", JSON.stringify(out.problems));
  assert.equal(out.years[0]!.net, "$6,000.00");
  assert.equal(out.schedule!.length, 2);
});

// ------------------------------------------------------------------- catalogue

test("the catalogue check finds contradicting rules, missing costs, a loss at list price and a tier with no currency", () => {
  const dir = scratch();
  const rules = rulesCsv([["Needs", "requires", "ADDON", { all_of: ["RIVAL"] }], ["Bars", "excludes", "RIVAL", { skus: ["ADDON"] }], ...FLOOR, ["Tier", "volume_tier", "CORE", { tiers: [{ from: "1", unit_price: "1" }] }], ["Typo", "requires", "CORE", { any_of: ["NOPE"] }]]);
  const products = `${BOOK}\nLOSS,Loss,addons,,10,year,recurring,true,USD,11`;
  const out = cli("catalogue_check.ts", ["--catalogue", writeText(dir, "p.csv", products), "--rules", writeText(dir, "r.csv", rules), "--as-of", "2026-12-01", "--out", join(dir, "out")]);
  const found = (JSON.parse(readFileSync(join(dir, "out", "catalogue_check.json"), "utf8")).findings as { check: string; subject: string }[]).map((each) => `${each.check} ${each.subject}`);
  assert.equal(out.code, 0);
  for (const expected of ["rules_contradict ADDON", "no_cost CALLS", "cost_above_list LOSS", "tier_without_currency Tier", "rule_names_unknown_sku Typo"]) assert.ok(found.includes(expected), `${expected} in ${found.join("; ")}`);
  assert.ok(!found.includes("duplicate_sku CORE"));
});

test("catalogue edits keep costs and price books, and ask which currency is meant", () => {
  const dir = scratch();
  const edit = (changes: unknown[]) => cli("catalogue_edit.ts", ["--catalogue", writeText(dir, "p.csv", BOOK), "--rules", writeText(dir, "r.csv", rulesCsv([])), "--changes", writeJson(dir, "c.json", changes), "--as-of", "2026-12-01", "--out", join(dir, "out"), "--force"]);
  assert.match(String(edit([{ action: "update_product", sku: "CORE", set: { list_price: "1" } }]).json["error"]), /price in USD, EUR; say which/);
  assert.equal(edit([{ action: "update_product", sku: "CORE", currency: "EUR", set: { list_price: "11500" } }, { action: "add_product", product: { sku: "CORE", name: "Core", list_price: "9900", currency: "GBP" } }]).code, 0);
  const text = readFileSync(join(dir, "out", "products.csv"), "utf8");
  assert.match(text, /^CORE,.*,11500,.*,EUR,2800\r?$/m);
  assert.match(text, /^CORE,.*,12000,.*,USD,3000\r?$/m);
  assert.match(text, /^CORE,.*,9900,.*,GBP,\r?$/m);
});

test("a policy's holidays are left out of approval turnaround", () => {
  const approved = [{ year: "Year 1", sku: "CORE", discount_percent: "25", by: "CFO", requested_at: "2026-12-24T09:00:00", decided_at: "2026-12-28T10:00:00" }];
  const quote = ready([one("CORE", "1", { discount_percent: "25" })], { approved });
  const rules: Rule[] = [["Rep", "discount_limit", "", { max_percent: "10" }]];
  const hours = (policy: unknown) => {
    const out = priced(quote, rules, PRODUCTS, ["--policy", writeJson(scratch(), "policy.json", policy)]);
    return JSON.parse(readFileSync(join(out.dir, "priced_quote.json"), "utf8")).approval_turnaround[0].business_hours;
  };
  assert.equal(hours({}), 17);
  assert.equal(hours({ holidays: ["2026-12-25"] }), 9);
});
