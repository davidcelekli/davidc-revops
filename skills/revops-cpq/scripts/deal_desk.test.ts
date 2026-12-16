import { test } from "node:test";
import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { cli, readyQuote, scratch, writeJson, writeText } from "./test_helpers.ts";
import { textWidth } from "./lib/pdf.ts";
import { addDays } from "./lib/dates.ts";
import { readCatalogue } from "./lib/inputs.ts";
import { productsCsv } from "./lib/catalogue_edit.ts";

/**
 * What a deal desk checks on an order form before it goes out: the contract total, dates at month end, invoices, the
 * currency, free items, and a PDF in which no amount, label, name or email is broken.
 */

const products = (currency: string, rows: string[], columns = "") => [`sku,name,family,description,list_price,unit,billing,active,currency${columns}`, ...rows.map((row) => row.replace("CUR", currency))].join("\n");
const BASE = ["DOCK,Dock scheduling,platform,,24000,year,recurring,true,CUR", "BAY,Loading bay,bays,,730,bay,recurring,true,CUR", "KICK,Kick-off,services,,3500,project,one_time,true,CUR"];
const RULES = "name,kind,skus,families,priority,active,starts_on,ends_on,config";
const line = (sku: string, quantity = "1", more: Record<string, unknown> = {}) => ({ sku, quantity, ...more });

interface Priced {
  code: number; error: string; status: string; problems: string[]; warnings: string[]; approvals: { sku: string }[]; totals: Record<string, string>; dir: string;
  years: { net: string; net_minor: string; period?: string; lines: { total_minor: string }[] }[]; schedule: { invoice_on: string; covers_from: string; covers_to: string; amount_minor: string }[];
}
function priced(quote: Record<string, unknown>, options: { products?: string; rules?: string[] } = {}): Priced {
  const dir = scratch();
  const result = cli("price.ts", [
    "--catalogue", writeText(dir, "p.csv", options.products ?? products("USD", BASE)), "--rules", writeText(dir, "r.csv", [RULES, ...(options.rules ?? [])].join("\n")),
    "--quote", writeJson(dir, "q.json", quote), "--out", join(dir, "out"),
  ]);
  const out = { code: result.code, error: String(result.json["error"] ?? ""), dir } as Priced;
  if (!existsSync(join(dir, "out", "priced_quote.json"))) return out;
  const file = JSON.parse(readFileSync(join(dir, "out", "priced_quote.json"), "utf8"));
  return { ...out, status: file.status, problems: file.problems, warnings: file.priced.warnings, approvals: file.approvals_pending, totals: file.priced.totals, years: file.priced.years, schedule: file.invoice_schedule };
}
/** What the PDF shows on one line of one cell: runs that start where the one before them on that line ends, joined. */
function cellLines(pdf: Buffer): string[] {
  const lines: { text: string; x: number; y: string }[] = [];
  for (const [, face, size, x, y, hex] of pdf.toString("latin1").matchAll(/BT \/F([123]) ([\d.]+) Tf [^B]*? rg ([\d.]+) ([\d.]+) Td <([0-9a-f]+)> Tj/g)) {
    const text = Buffer.from(hex!, "hex").toString("latin1");
    const last = lines.at(-1);
    const end = Number(x) + textWidth(text, (["R", "B", "I"] as const)[Number(face) - 1]!, Number(size));
    if (last !== undefined && last.y === y && Math.abs(last.x - Number(x)) < 0.5) Object.assign(last, { text: last.text + text, x: end });
    else lines.push({ text, x: end, y: y! });
  }
  return lines.map((each) => each.text.trim());
}
/** The document of a priced quote: its Markdown, HTML and the PDF's lines of text. */
function documentOf(out: Priced): { markdown: string; html: string; runs: string[] } {
  assert.equal(out.status, "ready", JSON.stringify([out.error, out.problems, out.approvals]));
  const result = cli("document.ts", ["--quote", join(out.dir, "out", "priced_quote.json"), "--out", join(out.dir, "doc")]);
  assert.equal(result.code, 0, JSON.stringify(result.json));
  const read = (name: string) => readFileSync(join(out.dir, "doc", name));
  return { markdown: read("document.md").toString("utf8"), html: read("document.html").toString("utf8"), runs: cellLines(read("document.pdf")) };
}
const quote = (lines: unknown[], more: Record<string, unknown> = {}) => readyQuote({ lines, ...more });
function billed(body: Record<string, unknown>, billing: unknown): Record<string, unknown> {
  const { payment_terms: _terms, billing_frequency: _frequency, ...values } = body["values"] as Record<string, string>;
  return { ...body, billing, values };
}
const total = (amounts: { amount_minor: string }[]) => amounts.reduce((sum, each) => sum + BigInt(each.amount_minor), 0n);

// ------------------------------------------------------------------- the contract total

test("F1: an order form over more than one year prints each year's net and the total contract value", () => {
  const out = priced(quote([line("DOCK"), line("BAY", "12")], { term_months: 30, proration: "monthly" }));
  const { markdown, html, runs } = documentOf(out);
  assert.equal(out.totals["tcv"], "$81,900.00");
  assert.match(markdown, /Total contract value\*{0,2} *\| *\*{0,2}\$81,900\.00/);
  for (const year of out.years) assert.ok(markdown.split("Contract total")[1]!.includes(year.net), year.net);
  assert.match(html, /Total contract value[\s\S]{0,80}\$81,900\.00/);
  assert.ok(runs.includes("Total contract value") && runs.includes("$81,900.00"));
});

test("F1 near miss: one year prints its net total once, with no second total to disagree with", () => {
  const { markdown } = documentOf(priced(quote([line("DOCK")])));
  assert.doesNotMatch(markdown, /Total contract value|Contract total/);
});

// ------------------------------------------------------------------- dates

test("F8: a term from a month's last day ends by the calendar, and its years and invoices leave no day out", () => {
  const out = priced(billed(quote([line("DOCK")], { start_on: "2026-10-31", term_months: 16, proration: "monthly" }), { frequency: "monthly", timing: "advance", net_days: 30 }));
  const { markdown } = documentOf(out);
  // February 2028 has no 31st: the term is up on its last day, the 29th, so the 28th is the last day covered.
  assert.match(markdown, /End date\*\* \| 2028-02-28/);
  assert.match(markdown, /2026-10-31 to 2027-10-30/);
  assert.match(markdown, /2027-10-31 to 2028-02-28/);
  assert.equal(out.schedule.length, 16);
  out.schedule.slice(1).forEach((each, index) => assert.equal(each.covers_from, addDays(out.schedule[index]!.covers_to, 1)));
  assert.deepEqual([out.schedule[0]!.covers_from, out.schedule.at(-1)!.covers_to], ["2026-10-31", "2028-02-28"]);
  // Counted from the start, not from the invoice before: a short February does not pull later months to the 28th.
  assert.deepEqual(out.schedule.slice(3, 6).map((each) => each.invoice_on), ["2027-01-31", "2027-02-28", "2027-03-31"]);
});

test("F8: five years from 29 February are contiguous, and a date in mid-month is as before", () => {
  const leap = documentOf(priced(quote([line("DOCK")], { start_on: "2028-02-29", term_months: 60 }))).markdown;
  for (const period of ["2028-02-29 to 2029-02-27", "2029-02-28 to 2030-02-27", "2031-02-28 to 2032-02-28", "2032-02-29 to 2033-02-27"]) assert.ok(leap.includes(period), period);
  assert.match(documentOf(priced(quote([line("DOCK")], { start_on: "2027-04-15", term_months: 18, proration: "monthly" }))).markdown, /End date\*\* \| 2028-10-14/);
});

// ------------------------------------------------------------------- invoices

test("F7: an invoice is its period's share of the year's total, cut once, not a sum of lines each cut", () => {
  // Three lines of 100.00 a year: a month of all three is 25.00, and a month of each alone is 8.33.
  const rows = ["P1,One,core,,100,year,recurring,true,CUR", "P2,Two,core,,100,year,recurring,true,CUR", "P3,Three,core,,100,year,recurring,true,CUR"];
  const monthly = { frequency: "monthly", timing: "advance", net_days: 30 };
  const out = priced(billed(quote([line("P1"), line("P2"), line("P3")]), monthly), { products: products("USD", rows) });
  assert.deepEqual(out.schedule.map((each) => each.amount_minor), Array(12).fill("2500"));
  // A total that does not divide: the remainder is on the year's last invoice, and the sum is the total.
  const uneven = priced(billed(quote([line("P1")]), monthly), { products: products("USD", rows) });
  assert.deepEqual([uneven.schedule[0]!.amount_minor, uneven.schedule.at(-1)!.amount_minor, total(uneven.schedule)], ["833", "837", 10000n]);
});

// ------------------------------------------------------------------- nothing to sell, no currency

test("F4: a quote with no lines, or only lines of zero, is a problem; one real line is enough", () => {
  for (const lines of [[], [line("DOCK", "0"), line("BAY", "0")]]) {
    const out = priced(quote(lines));
    assert.notEqual(out.status, "ready");
    assert.match([out.error, ...(out.problems ?? [])].join(), /no lines|quantity 0|nothing to sell/);
  }
  assert.equal(priced(quote([line("DOCK"), line("BAY", "0")])).status, "ready");
});

test("F4: a multi-year quote with one empty year is priced, with a warning", () => {
  const out = priced(readyQuote({ lines: undefined, term_months: 24, years: [{ lines: [line("DOCK")] }, { lines: [] }] }));
  assert.equal(out.status, "ready");
  assert.match(out.warnings.join(), /Year 2/);
});

test("F5: a quote with no currency is refused and never priced in dollars", () => {
  for (const currency of [undefined, null, ""]) {
    const out = priced(quote([line("DOCK")], { currency }));
    assert.equal(out.code === 0, false);
    assert.match(out.error, /currency.*missing/);
  }
  const dir = scratch();
  const change = cli("price.ts", ["--catalogue", writeText(dir, "p.csv", products("USD", BASE)), "--rules", writeText(dir, "r.csv", RULES), "--quote", writeJson(dir, "q.json", quote([line("DOCK")])), "--changes", writeJson(dir, "c.json", [{ action: "set_term", currency: null }]), "--out", join(dir, "out")]);
  assert.notEqual(change.code, 0);
  assert.equal(priced(quote([line("DOCK")], { currency: "EUR" }), { products: products("EUR", BASE) }).years[0]!.net, "€24,000.00");
});

// ------------------------------------------------------------------- products at zero

const FREE = [...BASE.map((row) => `${row},`), "GIFT,Welcome kit,services,,0,kit,one_time,true,CUR,true", "LOST,Route export,addons,,0,year,recurring,true,CUR,", "PART,Yard map,addons,,0,year,recurring,true,CUR,", "GONE,Old export,addons,,0,year,recurring,false,CUR,"];
const BUNDLE = 'Yard set,bundle,"DOCK,BAY",,0,true,,,"{""skus"": [""DOCK"", ""BAY""], ""discount_percent"": ""5"", ""includes"": [{""sku"": ""PART"", ""quantity"": ""1""}]}"';
const findingsOf = (rows: string[], rules: string[], column: string) => {
  const dir = scratch();
  const result = cli("catalogue_check.ts", ["--catalogue", writeText(dir, "p.csv", products("USD", rows, column)), "--rules", writeText(dir, "r.csv", [RULES, ...rules].join("\n")), "--as-of", "2027-01-01", "--out", join(dir, "out")]);
  assert.equal(result.code, 0, JSON.stringify(result.json));
  return (JSON.parse(readFileSync(join(dir, "out", "catalogue_check.json"), "utf8")).findings as { check: string; subject: string }[]).map((each) => `${each.check} ${each.subject}`);
};

test("F6: an active product at price 0 is a finding unless it is marked free or a bundle includes it", () => {
  const found = findingsOf(FREE, [BUNDLE], ",free_item").filter((each) => /zero_list_price/.test(each)).join();
  assert.match(found, /LOST/);
  // A volume tier that prices it: the 0 is never charged.
  assert.equal(findingsOf(FREE, [BUNDLE, 'Route tiers,volume_tier,LOST,,0,true,,,"{""tiers"": [{""from"": ""1"", ""unit_price"": ""90""}]}"'], ",free_item").filter((each) => /zero_list_price/.test(each)).length, 0);
  assert.doesNotMatch(found, /GIFT|PART|GONE|DOCK/);
  assert.match(findingsOf([...BASE.map((row) => `${row},`), "OOPS,Paid thing,addons,,40,year,recurring,true,CUR,true"], [], ",free_item").join(), /free_item_with_price.*OOPS/);
});

test("F6: quoting a product whose list price is 0 warns, unless it is marked free", () => {
  const table = products("USD", FREE, ",free_item");
  assert.match(priced(quote([line("DOCK"), line("LOST")]), { products: table }).warnings.join(), /LOST.*0/);
  assert.doesNotMatch(priced(quote([line("DOCK"), line("GIFT")]), { products: table }).warnings.join(), /GIFT/);
});

test("F6: an edited catalogue keeps the free mark, and one without it gains no column", () => {
  const dir = scratch();
  const read = (text: string) => productsCsv(readCatalogue(writeText(dir, "c.csv", text)).rows.map((each) => each.product));
  assert.match(read(products("USD", FREE, ",free_item")), /GIFT,.*,USD,(0,)?true$/m);
  assert.doesNotMatch(read(products("USD", BASE)), /free_item/);
});

// ------------------------------------------------------------------- the page

const LONG = {
  name: "Northgate Refrigerated Haulage and Storage Holdings Co., Ltd.", email: "purchasing.department.seoul@northgate-refrigerated.example.com", sku: "YARD-MANAGEMENT-ENTERPRISE",
};
function longQuote(currency: string, price: string): Priced {
  const base = readyQuote();
  const body = billed(readyQuote({
    currency, term_months: 60, lines: [line(LONG.sku, "1", { discount_percent: "7.5" }), line("KICK")],
    customer: { ...(base["customer"] as object), name: LONG.name, billing_email: LONG.email, billing_address: "Building 7, 1180 Harbour Logistics Road, Incheon 22332, Republic of Korea" },
    signatories: [{ role: "client", name: "Casey Client", email: LONG.email, title: "Director of Purchasing" }, { role: "provider", name: "Pat Provider", email: "pat@example.org", title: "CRO" }],
  }), { frequency: "quarterly", timing: "advance", net_days: 30 });
  return priced(body, { products: products(currency, [`${LONG.sku},Yard management for enterprise sites,platform,,${price},year,recurring,true,CUR`, `KICK,Kick-off,services,,${price},project,one_time,true,CUR`]), rules: ['Uplift,year_uplift,,,0,true,,,"{""percent"": ""4""}"'] });
}

for (const [currency, price] of [["KRW", "4830000000"], ["JPY", "912000000"], ["CHF", "18450000"]] as const) {
  test(`F2/F9: ${currency}: every amount keeps its currency, and no label, name or email is broken, on the PDF`, () => {
    const out = longQuote(currency, price);
    const { runs, markdown } = documentOf(out);
    const amounts = [...markdown.matchAll(/(?<=\| |\*)-?[^\s|*]*\d(?: [A-Z]{3})?(?=\*{0,2} \|)/g)].map((match) => match[0]).filter((each) => each.includes(",") && /[A-Z]{3}$|^-?[¥$€£]/.test(each));
    assert.ok(amounts.length > 20, `only ${amounts.length} amounts`);
    for (const amount of amounts) assert.ok(runs.includes(amount), `${amount} is broken`);
    for (const whole of ["One-time items", "Customer (legal name)", "Purchase order number", LONG.name, LONG.email, "Total contract value", out.totals["tcv"]!]) assert.ok(runs.includes(whole), `${whole} is broken`);
  });
}

test("F2 near miss: a token wider than the page still breaks inside the margins, and nothing is lost", () => {
  const base = readyQuote();
  const token = `${"pallet".repeat(35)}@example.com`;
  const { runs } = documentOf(priced(quote([line("DOCK")], { customer: { ...(base["customer"] as object), billing_address: token } })));
  assert.ok(!runs.includes(token));
  assert.ok(runs.join("").includes(token));
});

// ------------------------------------------------------------------- wording

test("renewal wording says what the percentage is taken on, and 0% says prices stay", () => {
  assert.match(documentOf(priced(quote([line("DOCK")], { renewal_uplift_percent: "4" }))).markdown, /up to 4% over the yearly prices in effect when the term before it ends/);
  const flat = documentOf(priced(quote([line("DOCK")], { renewal_uplift_percent: "0" }))).markdown;
  assert.doesNotMatch(flat, /up to 0%/);
  assert.match(flat, /do not increase/);
});

test("a one-time item on several years is a warning: it would be billed each year", () => {
  assert.match(priced(readyQuote({ lines: [line("DOCK"), line("KICK")], term_months: 24 })).warnings.join(), /KICK/);
  assert.doesNotMatch(priced(readyQuote({ lines: undefined, term_months: 24, years: [{ lines: [line("DOCK"), line("KICK")] }, { lines: [line("DOCK")] }] })).warnings.join(), /KICK/);
});

test("a recurring item a bundle includes is cut to a part year like the rest, so the discount shown is not overstated", () => {
  const rows = ["DOCK,Dock scheduling,platform,,24000,year,recurring,true,CUR", "BAY,Loading bay,bays,,1200,bay,recurring,true,CUR", "MAP,Yard map,addons,,6000,year,recurring,true,CUR"];
  const rules = ['Yard set,bundle,,,0,true,,,"{""skus"": [""DOCK"", ""BAY""], ""includes"": [{""sku"": ""MAP"", ""quantity"": ""1""}]}"'];
  const at = (months: number) => priced(quote([line("DOCK"), line("BAY")], { term_months: months, proration: "monthly" }), { products: products("USD", rows), rules });
  const [year, half] = [at(12), at(6)];
  assert.deepEqual([year.years[0]!.net, half.years[0]!.net], ["$25,200.00", "$12,600.00"]);
  // 6,000 of 31,200 is free either way, whatever part of the year is sold.
  assert.equal(year.totals["effective_discount_percent"], "19.23");
  assert.equal(half.totals["effective_discount_percent"], "19.23");
});

test("the 40th line of a long order reads like the first, and its columns line up with the totals", () => {
  const rows = Array.from({ length: 40 }, (_, index) => `GATE-${index + 1},Gate reader ${index + 1} with weatherproof housing and two years of spare parts,gates,,${1000 + index * 37.5},gate,recurring,true,CUR`);
  const { runs } = documentOf(priced(quote(rows.map((_, index) => line(`GATE-${index + 1}`, "3"))), { products: products("USD", rows) }));
  for (const whole of ["GATE-1", "GATE-40", "$3,000.00", "$7,387.50", "$207,750.00", "Net total"]) assert.ok(runs.includes(whole), whole);
});
