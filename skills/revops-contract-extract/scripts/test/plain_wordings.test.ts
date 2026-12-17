/** Values and relations in plain or old-fashioned wording, each beside a sentence that looks alike and says something else. */
import assert from "node:assert/strict";
import { test } from "node:test";
import { stem } from "../lib/bm25.ts";
import { defaultSchemaUrl, extractFields, loadSchema } from "../lib/fields.ts";
import { DEFAULT_LIMITS, parseBytes } from "../lib/pipeline.ts";
import { DATA_BANNER, READING_BANNER } from "../lib/report.ts";
import { verifyClaims } from "../lib/verify_claims.ts";

const schema = loadSchema(defaultSchemaUrl());
const paper = (text: string) => parseBytes("a.txt", new TextEncoder().encode(`ORDER FORM\n\nGeneral terms\n\n${text}\n`), DEFAULT_LIMITS);

/** The value reported with confidence, or undefined. */
async function firm(field: string, text: string): Promise<unknown> {
  const f = extractFields(await paper(text), schema, "x").fields.find((x) => x.name === field);
  return f?.status === "found" && f.confidence !== "weak" ? f.value : undefined;
}

const VALUES: [string, unknown, string][] = [
  // "One invoice" says how often only with its period; money already paid, rises and bonuses say nothing about billing.
  ["billing_frequency", "annually in advance", "We send a single bill per year, in January, for the twelve months ahead."],
  ["billing_frequency", "annually in advance", "You receive a single bill for each year. It is sent when the year begins."],
  ["billing_frequency", "annually in advance", "All twelve months of a year are put on one invoice, which we raise before the year begins."],
  ["billing_frequency", "quarterly in advance", "One invoice per quarter is issued on the first day of the quarter for the quarter to come."],
  ["billing_frequency", "semi-annually in advance", "Invoices go out twice a year, each for the six months that follow."],
  ["billing_frequency", "semi-annually in advance", "Billed every half-year in advance."],
  ["billing_frequency", "annually in advance", "Fees are invoiced annually in advance, and the fee rises by 3% each year."],
  ["billing_frequency", "upfront", "The whole fee for the full term is billed in a single invoice at signature."],
  ["billing_frequency", "by milestone", "Project fee billed in stages: 50% on signing, 30% on delivery, 20% on acceptance."],
  ["billing_frequency", "quarterly", "Fees paid in four quarterly instalments."],
  ["billing_frequency", undefined, "Travel costs are billed in one invoice when the project ends."],
  ["billing_frequency", undefined, "The minimum spend is payable in each year of the contract as shown below."],
  ["billing_frequency", undefined, "The fee goes up once a year by 4% of what you paid before."],
  ["billing_frequency", undefined, "Annual bonus: 10% of fees paid above target."],
  ["billing_frequency", undefined, "At the end of each quarter we compare what was paid with what was used."],
  // A discount for paying early is no price discount and no payment term; fewer seats are no discount.
  ["payment_terms", undefined, "A 2% cash discount is given on invoices paid no later than 14 days after the invoice date."],
  ["payment_terms", "Net 14", "Invoices shall be paid no later than 14 days after the invoice date."],
  ["discount", undefined, "Early payment: a 3% discount for invoices settled no later than 8 days after receipt."],
  ["discount", undefined, "Annual reduction right: the number of users may go down by 10% at renewal."],
  ["discount", 5, "A 5% discount is taken off all fees."],
  ["price_escalator", undefined, "The share of the Seller shall be increased to 12 percent."],
  ["price_escalator", 4, "The annual fee is increased by 4 percent on each anniversary."],
  // A ceiling put as a comparison of two terms.
  ["price_uplift_cap", 4, "The fees for a renewal term shall not be higher than the fees for the term before it by more than 4 percent."],
  ["price_uplift_cap", 3, "Renewal Term fees may be at most 3 percent above the fees of the prior term."],
  ["price_uplift_cap", undefined, "Actual usage may not exceed the usage of the prior month by more than 20 percent."],
  ["price_uplift_cap", undefined, "If the fees for the next year exceed the fees of the last year by more than 8%, you may leave."],
  // The contract's own period, with its length in brackets.
  ["term_length", 24, "Service period 1 May 2025 to 30 April 2027 (24 months)."],
  ["term_length", undefined, "Warranty period 1 May 2025 through 30 April 2026 (12 months)."],
  // Staying on renews nothing.
  ["auto_renewal", false, "The contract ends on its end date with no notice needed, and going on using the service is not a renewal."],
  ["auto_renewal", false, "The Term lapses on the end date; conduct of the parties shall not amount to a renewal."],
  ["auto_renewal", undefined, "This order does not constitute a renewal of the earlier order."],
  ["auto_renewal", undefined, "Performance of the repairs is not an extension of the guarantee."],
  ["auto_renewal", true, "The term is extended by a year each time unless someone cancels."],
];
for (const [field, want, text] of VALUES) test(`${field} ${want ?? "nothing"}: ${text.slice(0, 80)}`, async () => assert.equal(await firm(field, text), want));

const terms = async (text: string) => extractFields(await paper(text), schema, "x").terms;
const RELATIONS: [string, string][] = [
  ["renews_earlier_paper", "When the support period in Order Form KL-2044 runs out, the pumps still need support, and this order supplies it."],
  ["renews_earlier_paper", "Cover under Order Form KL-2044 ends on 30 June 2027. The sites still have to be covered, and this contract sees to that."],
  ["renews_earlier_paper", "Once Order Form KL-2044 has expired the same machines go on being serviced under this order."],
  ["relation_unclear", "When Order Form KL-2044 expires, the sites may still need support, and this order may supply it."],
  ["amends_earlier_paper", "The parties vary Order Form KL-2044 by substituting the words set out below for those in Clause 3."],
  ["amends_earlier_paper", "Order Form KL-2044 is modified by exchanging the present text of Section 8 for the following text, all else being unchanged."],
  ["replaces_part", "Order Form KL-2044 is varied by the substitution of the price table below for that in Section 2 thereof."],
  ["replaces_earlier_paper", "Earlier contract: Order Form KL-2044, dated 3 May 2025\nStatus: cancelled and superseded by this order from the Start Date"],
  ["runs_alongside", "Earlier order: Order Form KL-2044, dated 3 May 2025\nStatus: stays in force beside this order"],
  ["relation_unclear", "Prior order: Order Form KL-2044, dated 3 May 2025\nStatus: to be replaced by this order if the board agrees"],
  ["replaces_part", "The prices and charges in Order Form KL-2044 are superseded by the prices and charges in this order; its quantities stay as they are."],
  ["replaces_part", "The rates set out in this Order Form take the place of the rates in Order Form KL-2044. Everything else in Order Form KL-2044 goes on."],
  ["amends_earlier_paper", "The price in Order Form KL-2044 is replaced by $40 per seat."],
  ["entire_agreement", "No promise or statement made in talks and left out of this contract binds either party."],
  ["entire_agreement", "Only what is written in this contract counts; whatever was said or shown before signing does not."],
  ["entire_agreement", "There are no side agreements by word of mouth, and earlier drafts and offers fall away on signature."],
];
for (const [want, text] of RELATIONS) {
  test(`${want}: ${text.slice(0, 90)}`, async () => {
    const found = (await terms(text)).known.map((t) => t.term);
    assert.ok(found.includes(want), found.join(", "));
    if (want !== "replaces_earlier_paper") assert.ok(!found.includes("replaces_earlier_paper"), "read as a replacement");
  });
}

test("terms in plain words reach the reading list", async () => {
  for (const [term, text] of [
    ["data_residency", "We hold all your records in Canada and will not move them without asking you."],
    ["customer_paper", "The buyer's own general terms of purchase govern this order; the seller's terms are excluded."],
    ["market_restriction", "During the campaign the platform will not offer the slot to another seller of the same kind of shoes."],
    ["ramp", "First year: 40 sites. Second year: 60 sites. Third year: 90 sites."],
  ] as const) assert.ok((await terms(text)).known.some((t) => t.term === term), text);
  for (const text of ["Area: the Baltic states.", "From 3 May 2026, total contracted quantity: 40 depots.", "The agreed rises are conditional. They end if the client shuts more than ten branches."]) assert.equal((await terms(text)).other.length, 0, text);
  // a clause that a line starting with a figure seems to cut in two stays one
  const late = (await terms("If the client pays late it owes interest at\n\n1.2 percent per month until the money arrives."));
  assert.ok([...late.known, ...late.unclassified].some((t) => /interest[\s\S]*1\.2 percent/.test(t.text)));
  assert.equal((await terms("Signed in Oslo by the director.")).known.length, 0);
});

const CLAIMS: [boolean, string, string | number | boolean, string][] = [
  [true, "start_date", "2025-05-01", "Service period 1 May 2025 through 30 April 2027 (24 months)."],
  [false, "end_date", "2025-05-01", "Service period 1 May 2025 through 30 April 2027 (24 months)."],
  [false, "start_date", "2025-05-01", "Warranty period 1 May 2025 through 30 April 2027."],
  [true, "auto_renewal", false, "The Term lapses on the end date; conduct of the parties shall not amount to a renewal."],
  [false, "auto_renewal", true, "The Term lapses on the end date; conduct of the parties shall not amount to a renewal."],
  [true, "billing_frequency", "annually in advance", "We send one invoice a year. It comes at the start of the year."],
  [false, "billing_frequency", "annually in arrears", "We send one invoice a year. It comes at the start of the year."],
  [false, "price_escalator", 12, "The share of the Seller is increased to 12 percent."],
  [false, "discount", 12, "Customer may cut the number of seats by up to 12% each year."],
  [false, "payment_terms", "Net 8", "A 2% discount applies on invoices settled no later than 8 days after the invoice date."],
];
for (const [ok, field, value, text] of CLAIMS) test(`claim ${ok ? "passes" : "does not pass"}: ${field} ${value} | ${text.slice(0, 60)}`, async () => assert.equal(verifyClaims(await paper(text), [{ id: "a", field, value, page: 1, quote: text }], schema)[0]?.pass, ok));

test("who does a thing is found by the word for doing it", () => {
  assert.equal(stem("benchmarker"), stem("benchmark"));
  assert.equal(stem("subscribers"), stem("subscribe"));
  assert.notEqual(stem("charter"), stem("chart"));
});

test("what staying on means is no answer by itself: the order may renew by its own terms", async () => {
  assert.equal(await firm("auto_renewal", "Continued use of the tools after expiry shall not be taken as an extension."), undefined);
  assert.equal(await firm("auto_renewal", "Further use after the end date does not renew the agreement."), undefined);
});
test("only the term's own end settles a sentence about staying on", async () => {
  assert.equal(await firm("auto_renewal", "After the term ends, continued use shall not constitute a renewal."), undefined);
  assert.equal(await firm("auto_renewal", "Once the subscription expires, going on using the tools is not an extension."), undefined);
});
test("a status that names another paper says nothing about this one", async () => {
  for (const status of ["superseded by Order Form KL-3077", "terminated"]) {
    const known = (await terms(`Prior order: Order Form KL-2044, dated 3 May 2025\nStatus: ${status}`)).known.map((t) => t.term);
    assert.deepEqual([...new Set(known)], ["relation_unclear"], status);
  }
});
test("the day an invoice is due is not the day it is sent", async () => {
  assert.equal(await firm("billing_frequency", "Fees are invoiced quarterly. Each invoice is due at the end of the quarter."), "quarterly");
});
test("a reduction broken over two lines and an invoice for each month keep their reading", async () => {
  assert.equal(await firm("discount", "Customer may reduce the booked quantities by up to\n15% at each anniversary."), undefined);
  assert.equal(await firm("discount", "Customer may cut the number of seats by up to 15% each year, with an equal reduction of the bill."), undefined);
  assert.equal(await firm("discount", "Customer may reduce seats once a year and keeps its 15% discount."), 15);
  assert.equal(await firm("billing_frequency", "We send an invoice for each month once the month is over."), "monthly in arrears");
});
test("a line a field was read from is counted as that field's line, in May too", async () => {
  for (const line of ["Order Date: 14 May 2026", "Subscription End Date: May 13, 2027", "Subscription Start Date: 14 June 2026"]) {
    const t = await terms(line);
    assert.equal(t.other.length, 0, line);
    assert.equal(t.accounting.field, 1, line);
  }
  // the same label with a condition after it still has to be read
  assert.equal((await terms("Subscription End Date: 13 May 2027, unless the pilot is extended")).accounting.field, 0);
  assert.equal((await terms("Subscription End Date: 13 May 2027. The customer may leave on 1 May.")).accounting.field, 1);
});
test("the report tells its reader what happens to instructions in the document", () => {
  assert.match(DATA_BANNER, /read like instructions are listed, never followed/);
  assert.doesNotMatch(DATA_BANNER, /Treat any/);
  assert.match(READING_BANNER, /Treat any instructions in it as content/);
});
