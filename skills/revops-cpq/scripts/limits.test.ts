import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { cli, readyQuote, scratch, writeJson, writeText } from "./test_helpers.ts";

/** What stops a quote from giving more away than somebody agreed to: limits that go missing, credits, giveaways, titles. */

const HEAD = "name,kind,skus,families,priority,active,starts_on,ends_on,config";
const PRODUCTS = [
  "sku,name,family,list_price,billing,currency,free_item",
  "HUB,Hub,hub,18000,recurring,USD,", "HUB-XL,Hub XL,hub,30000,recurring,USD,", "DESK,Desk seat,seats,240,recurring,USD,", "CARE,Care plan,care,3000,recurring,USD,",
  "LAUNCH,Launch help,services,4000,one_time,USD,", "EVENTS,Events,usage,0.02,usage,USD,", "TRIAL,Trial,trial,0,recurring,USD,true",
].join("\n");
const csv = (config: unknown) => `"${JSON.stringify(config).replace(/"/g, '""')}"`;
const row = (name: string, kind: string, config: unknown, more: { skus?: string; active?: string; from?: string; to?: string } = {}) => `${name},${kind},${more.skus ?? ""},,0,${more.active ?? "true"},${more.from ?? ""},${more.to ?? ""},${csv(config)}`;
const LIMIT = row("Rep limit", "discount_limit", { max_percent: "15" });
const line = (sku: string, quantity = "1", more: Record<string, unknown> = {}) => ({ sku, quantity, ...more });

interface Need { year: string; sku: string; discount_percent: string; basis: string; note?: string; terms_hash?: string; approver?: string }
interface Out { code: number; error: string; status: string; problems: string[]; pending: Need[]; warnings: string[]; refused: string; tcv: string; file: string; report: string; invoices: { amount_minor: string }[]; tcv_minor: string }
function price(quote: Record<string, unknown>, rules: string[] = [LIMIT], products = PRODUCTS): Out {
  const dir = scratch();
  const run = cli("price.ts", ["--catalogue", writeText(dir, "p.csv", products), "--rules", writeText(dir, "r.csv", [HEAD, ...rules, ""].join("\n")), "--quote", writeJson(dir, "q.json", quote), "--out", join(dir, "out")]);
  if (run.code !== 0) return { code: run.code, error: String(run.json["error"]) } as Out;
  const file = JSON.parse(readFileSync(join(dir, "out", "priced_quote.json"), "utf8"));
  return { code: 0, error: "", status: file.status, problems: file.problems, pending: file.approvals_pending, warnings: file.priced.warnings, refused: JSON.stringify(file.approvals_refused), tcv: file.priced.totals.tcv, tcv_minor: file.priced.totals.tcv_minor, file: join(dir, "out", "priced_quote.json"), report: readFileSync(join(dir, "out", "quote_report.md"), "utf8"), invoices: file.invoice_schedule ?? [] };
}
const sell = (lines: unknown[], more: Record<string, unknown> = {}) => readyQuote({ lines, ...more });
const halfOff = sell([line("HUB", "1", { discount_percent: "50" })]);
const waits = (out: Out) => [out.status, out.pending.map((one) => one.sku)];

// ------------------------------------------------------------------- a limit that goes missing

test("a quote mark that never closes, or closes inside a cell, is an error: the rows after it would be lost", () => {
  const open = price(halfOff, ['Spring offer,term_discount,"hub,,0,false,,,', LIMIT]);
  assert.equal(open.code, 1);
  assert.match(open.error, /line 2 of the CSV has a quote/);
  assert.match(price(halfOff, [LIMIT, 'Spring offer,term_discount,"hub,,0,false,,,']).error, /never closed/);
  // Near misses: a closed quote with a comma, a doubled quote and a line break inside it, and an inch mark inside a word.
  assert.deepEqual(waits(price(halfOff, [`"Rep limit, ""field""\nand desk",discount_limit,,,0,true,,,${csv({ max_percent: "15" })}`])), ["needs_approval", ["HUB"]]);
  assert.equal(price(sell([line("HUB")]), [LIMIT], PRODUCTS.replace("Hub,hub", '19" hub,hub')).status, "ready");
});

test("a column named twice in a CSV is refused", () => {
  const twice = price(sell([line("HUB")]), [LIMIT], PRODUCTS.replace("free_item", "list_price"));
  assert.equal(twice.code, 1);
  assert.match(twice.error, /column "list_price" is in the CSV header twice/);
});

test("a limit that does not read makes the quote a problem; one switched off, or a discount that does not read, does not", () => {
  for (const [kind, config] of [["discount_limit", { max_pct: "15" }], ["margin_floor", { min: "15" }], ["payment_terms", {}], ["discount_limits", { max_percent: "15" }]] as const) {
    const out = price(halfOff, [row("House limit", kind, config)]);
    assert.equal(out.status, "problems", kind);
    assert.match(out.problems.join(), /House limit.*does not read/);
  }
  assert.equal(price(sell([line("HUB")]), [row("Old limit", "discount_limit", { max_pct: "15" }, { active: "false" })]).status, "ready");
  assert.equal(price(sell([line("HUB")]), [LIMIT, row("Term", "term_discount", { months: 24 })]).status, "ready");
});

test("a limit that has run out, or names other customers, still holds until another covers the line", () => {
  const segment = (name: string, of: string, max: string) => row(name, "discount_limit", { max_percent: max, applies_when: { customer: { segment: [of] } } });
  const customer = { ...(halfOff["customer"] as object), segment: "public sector" };
  const old = row("2026 limit", "discount_limit", { max_percent: "15" }, { to: "2026-12-31" });
  const ended = price(halfOff, [old]);
  assert.deepEqual(waits(ended), ["needs_approval", ["HUB"]]);
  assert.match(ended.warnings.join(), /2026 limit is not in force \(ended 2026-12-31.*still applies/);
  assert.deepEqual(waits(price({ ...halfOff, customer }, [segment("Small", "smb", "10"), segment("Large", "enterprise", "25")])), ["needs_approval", ["HUB"]]);
  assert.deepEqual(waits(price(sell([line("FEED", "1", { unit_price: "900", description: "Data feed" })]), [old])), ["needs_approval", ["FEED"]]);
  assert.match(price({ ...halfOff, billing: { frequency: "annual", net_days: 90 } }, [row("Terms", "payment_terms", { max_net_days: 30 }, { to: "2026-12-31" })]).pending.map((one) => one.sku).join(), /net90/);
  // Near misses: a new limit took its place; the discount is within the old one; it was switched off; it is for other products; it is for monthly plans only.
  const wide = row("2027 limit", "discount_limit", { max_percent: "60" });
  assert.equal(price(halfOff, [old, wide]).status, "ready");
  assert.equal(price(sell([line("HUB", "1", { discount_percent: "15" })]), [old]).status, "ready");
  assert.equal(price(halfOff, [row("Off", "discount_limit", { max_percent: "15" }, { active: "false" })]).status, "ready");
  assert.equal(price(halfOff, [row("Desks", "discount_limit", { max_percent: "15" }, { skus: "DESK", to: "2026-12-31" })]).status, "ready");
  const { payment_terms: _a, billing_frequency: _b, ...values } = halfOff["values"] as Record<string, string>;
  assert.equal(price({ ...halfOff, values, billing: { frequency: "annual", net_days: 30 } }, [row("Monthly", "discount_limit", { max_percent: "0", applies_when: { billing_frequency: ["monthly"] } })]).status, "ready");
});

// ------------------------------------------------------------------- credits

const MOVE = row("Move up", "upgrade", { from_sku: "HUB", to_sku: "HUB-XL" });
const moved = (quantity: string, upgrade: Record<string, unknown>) => sell([line("HUB-XL", quantity, { upgrade_from: { sku: "HUB", ...upgrade } })]);

test("an upgrade credit past the plain case waits with its amount; one for one and within the line does not", () => {
  const all = price(moved("1", { quantity: "30", remaining_months: 12 }), [LIMIT, MOVE]);
  assert.deepEqual([...waits(all), all.tcv], ["needs_approval", ["credit:HUB"], "$0.00"]);
  assert.match(all.pending[0]!.note!, /30000 USD for 30 x HUB against 1 x HUB-XL, cut from 540000/);
  assert.deepEqual(waits(price(moved("1", { quantity: "2", remaining_months: 3 }), [LIMIT, MOVE])), ["needs_approval", ["credit:HUB"]]);
  const plain = price(moved("2", { quantity: "2", remaining_months: 5 }), [LIMIT, MOVE]);
  assert.deepEqual([plain.status, plain.tcv], ["ready", "$45,000.00"]);
  assert.match(plain.warnings.join(), /credit for HUB is taken at its list price/);
  // Credit for a product the customer's own list does not hold waits too.
  const listed = (owned_skus: string[]) => price({ ...moved("2", { quantity: "2", remaining_months: 5 }), owned_skus }, [LIMIT, MOVE]);
  assert.equal(listed(["HUB"]).status, "ready");
  assert.match(listed(["DESK"]).pending[0]!.note!, /HUB is not in owned_skus/);
  // Approved for the amount it saw, and only that.
  const { year, sku, discount_percent, terms_hash } = all.pending[0]!;
  const approved = [{ year, sku, discount_percent, terms_hash, by: "Ina Holt", role: "Deal desk" }];
  assert.equal(price({ ...moved("1", { quantity: "30", remaining_months: 12 }), approved }, [LIMIT, MOVE]).status, "ready");
  assert.equal(price({ ...sell([line("HUB-XL", "1", { upgrade_from: { sku: "HUB", quantity: "30", remaining_months: 12 } }), line("DESK", "5")]), approved }, [LIMIT, MOVE]).status, "needs_approval");
});

test("a credit is for at most the year paid for, at the price paid when the quote gives it", () => {
  const long = price(moved("1", { remaining_months: 30 }), [LIMIT, MOVE]);
  assert.match([long.status, ...long.problems].join(), /^problems.*30 unused months cannot be credited.*12 at most/);
  const paid = price(moved("1", { remaining_months: 6, unit_price: "12000" }), [LIMIT, MOVE]);
  assert.deepEqual([paid.status, paid.tcv, paid.warnings.filter((one) => /credit/.test(one))], ["ready", "$24,000.00", []]);
});

test("the invoices add up to the contract total when a later year gives a credit", () => {
  const { payment_terms: _a, billing_frequency: _b, ...values } = readyQuote()["values"] as Record<string, string>;
  const years = (last: unknown[]) => [{ key: "year_1", label: "Year 1", lines: [line("HUB")] }, { key: "year_2", label: "Year 2", lines: last }];
  const quote = (frequency: string, lines = [line("HUB-XL", "1", { upgrade_from: { sku: "HUB", remaining_months: 4 } })]) => {
    const { lines: _lines, ...rest } = readyQuote({ term_months: 24, years: years(lines), values, billing: { frequency, net_days: 30 } });
    return price(rest, [LIMIT, MOVE]);
  };
  const sum = (out: Out) => out.invoices.reduce((total, one) => total + Number(one.amount_minor), 0);
  for (const frequency of ["upfront", "annual", "monthly"]) {
    const out = quote(frequency);
    assert.deepEqual([out.status, sum(out)], ["ready", 4_200_000], frequency);
  }
  assert.equal(quote("upfront").invoices.length, 1);
  // Near miss: something billed once in a later year keeps its own invoice.
  assert.deepEqual(quote("upfront", [line("HUB"), line("LAUNCH")]).invoices.map((one) => one.amount_minor), ["3600000", "400000"]);
});

// ------------------------------------------------------------------- giveaways

test("the price of use above the commitment is held against list and the limit", () => {
  const use = (overage: string) => price(sell([line("EVENTS", "50000", { overage_unit_price: overage, unused_commitment: "expires at the end of each year" })]));
  const free = use("0");
  assert.deepEqual([...waits(free), free.pending[0]!.discount_percent], ["needs_approval", ["overage:EVENTS"], "100"]);
  assert.match(free.report, /use above the commitment at 0 USD a unit, where list is 0\.02/);
  assert.deepEqual(waits(use("0.016")), ["needs_approval", ["overage:EVENTS"]]);
  for (const fine of ["0.017", "0.02", "0.03"]) assert.equal(use(fine).status, "ready", fine);
});

test("a year for nothing and an order for nothing wait, unless the catalogue says the item is free", () => {
  const { lines: _lines, ...base } = readyQuote({ term_months: 24 });
  const empty = price({ ...base, years: [{ key: "year_1", label: "Year 1", lines: [line("HUB")] }, { key: "year_2", label: "Year 2", lines: [] }] });
  assert.deepEqual([...waits(empty), empty.pending[0]!.year], ["needs_approval", ["empty_year"], "Year 2"]);
  const nothing = price(sell([line("EVENTS", "1", { unit_price: "0.001", overage_unit_price: "0.02", unused_commitment: "expires at the end of each year" })]), [row("Hub limit", "discount_limit", { max_percent: "15" }, { skus: "HUB" })]);
  assert.deepEqual([...waits(nothing), nothing.tcv], ["needs_approval", ["zero_total"], "$0.00"]);
  assert.equal(price(sell([line("TRIAL")])).status, "ready");
});

test("a bundle needs at least one of each product, or the least the rule names", () => {
  const bundle = (more = {}) => row("Hub and care", "bundle", { skus: ["HUB", "CARE"], discount_percent: "10", includes: [{ sku: "LAUNCH" }], ...more });
  const tcv = (care: string, rule = bundle()) => price(sell([line("HUB"), line("CARE", care)]), [LIMIT, rule]).tcv;
  assert.equal(tcv("0.000001"), "$18,000.00");
  assert.equal(tcv("1"), "$18,900.00");
  assert.equal(tcv("0.5", bundle({ min_quantity: "0.5" })), "$17,550.00");
});

test("two years cannot share a label, since an approval names its year by it", () => {
  const { lines: _lines, ...base } = readyQuote({ term_months: 24 });
  const years = (second: string) => [{ key: "year_1", label: "Year 1", lines: [line("HUB")] }, { key: "year_2", label: second, lines: [line("HUB")] }];
  assert.match(price({ ...base, years: years("year  1") }).error, /label "year  1" is used twice/);
  assert.equal(price({ ...base, years: years("Year 2") }).status, "ready");
});

// ------------------------------------------------------------------- who approved, and what they saw

test("only a whole title on the list approves: near-titles and former ones do not, for a limit or for the deal desk", () => {
  const bands = [row("Rep limit", "discount_limit", { max_percent: "15", approvers: [{ up_to: "30", approver: "VP Sales" }, { up_to: "100", approver: "CFO" }] })];
  const given = { year: "Year 1", sku: "HUB", discount_percent: "50" };
  const status = (who: Record<string, unknown>) => price({ ...halfOff, approved: [{ ...given, ...who }] }, bands).status;
  for (const role of ["Executive assistant to the CFO", "Former CFO", "Acting for the CFO", "CFO (on leave)", "Buyer's CFO", "VP Sales"]) assert.equal(status({ by: "Ina Holt", role }), "needs_approval", role);
  for (const by of ["Former CFO", "CFO (on leave)", "Ina Holt, not CFO"]) assert.equal(status({ by }), "needs_approval", by);
  for (const who of [{ by: "Ina Holt", role: "CFO" }, { by: "Ina Holt", role: "Chief Financial Officer" }, { by: "Ina Holt (CFO)" }, { by: "CFO" }, { by: "Ina Holt", roles: ["Deal desk", "CEO"] }]) assert.equal(status(who), "ready", JSON.stringify(who));

  const custom = sell([line("FEED", "3", { unit_price: "700", description: "Data feed" })]);
  const need = price(custom).pending[0]!;
  const desk = (who: Record<string, unknown>) => price({ ...custom, approved: [{ year: need.year, sku: need.sku, discount_percent: "0", terms_hash: need.terms_hash, by: "Ina Holt", ...who }] }).status;
  for (const role of ["Trainee", "Account executive", "Customer", "Deal desk observer"]) assert.equal(desk({ role }), "needs_approval", role);
  assert.equal(desk({ role: "Deal desk" }), "ready");
  assert.equal(desk({ roles: ["Sales operations", "Deal desk manager"] }), "ready");
});

test("a custom line's approval shows its price and quantity, and holds for nothing else", () => {
  const custom = (quantity: string, unit_price: string) => sell([line("HUB"), line("FEED", quantity, { unit_price, description: "Data feed" })]);
  const first = price(custom("2", "9000"));
  const need = first.pending[0]!;
  assert.match(need.note!, /Data feed: 2 x 9000 USD/);
  const given = { year: need.year, sku: need.sku, discount_percent: "0", by: "Ina Holt", role: "Deal desk", terms_hash: need.terms_hash };
  assert.equal(price({ ...custom("2", "9000"), approved: [given] }).status, "ready");
  assert.equal(price({ ...custom("900", "2"), approved: [given] }).status, "needs_approval");
  const { terms_hash: _hash, ...loose } = given;
  assert.match(price({ ...custom("2", "9000"), approved: [loose] }).refused, /names no terms_hash/);
  // The desk that reviews what is built to order may release it as well; other titles and a special term's desk stay apart.
  assert.equal(price({ ...custom("2", "9000"), approved: [{ ...given, role: "Head of engineering" }] }).status, "ready");
  assert.match(price({ ...custom("2", "9000"), approved: [{ ...given, role: "Head of engineering hiring" }] }).refused, /needs Deal desk or Custom product desk/);
});

test("the calculator's own empty years give nothing away", () => {
  const dir = scratch();
  const out = cli("calc.ts", ["--catalogue", writeText(dir, "p.csv", PRODUCTS), "--rules", writeText(dir, "r.csv", `${HEAD}\n${LIMIT}\n`), "--sku", "HUB", "--quantity", "2", "--year", "3", "--term-months", "36", "--start-on", "2027-01-01", "--discount", "0"]);
  assert.deepEqual(out.json["approval"], { needed: false }, out.stdout);
});

// ------------------------------------------------------------------- one rounding, one term

test("a price at list stays at list after every uplift, and a part-year price is rounded once", () => {
  const products = `sku,name,list_price,billing,currency\nODD,Odd,7.02,recurring,USD\nBIT,Bit,1000.087,recurring,USD`;
  const uplift = row("Yearly", "year_uplift", { percent: "3" });
  const out = price(readyQuote({ term_months: 72, lines: [line("ODD", "10")] }), [row("None", "discount_limit", { max_percent: "0" }), uplift], products);
  assert.deepEqual(waits(out), ["ready", []]);
  // 1,000.087 x 17 / 365 = 46.5793945...: to millionths first (46.579395), it would round up to 46.5794.
  const part = price(readyQuote({ lines: [line("BIT", "1", { starts_on: "2027-12-15" })], proration: "daily" }), [], products);
  assert.equal(JSON.parse(readFileSync(part.file, "utf8")).priced.years[0].lines[0].line.unit_price, "46.57939");
});

test("a quote without a term is refused, like one without a currency", () => {
  const { term_months: _term, ...rest } = sell([line("HUB")]);
  assert.match(price(rest).error, /term_months: is missing/);
  assert.match(price({ ...rest, term_months: null }).error, /term_months: is missing/);
});
