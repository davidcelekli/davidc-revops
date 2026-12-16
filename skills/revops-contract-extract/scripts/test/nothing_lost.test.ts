/** No sentence disappears, relations between papers, rate tables, and families whose amendment says it in other words. */
import assert from "node:assert/strict";
import { test } from "node:test";
import { readFamily } from "../lib/family.ts";
import type { FamilyJson } from "../lib/family.ts";
import { defaultSchemaUrl, extractFields, loadSchema } from "../lib/fields.ts";
import type { DocumentJson } from "../lib/model.ts";
import { DEFAULT_LIMITS, parseBytes } from "../lib/pipeline.ts";
import { isNewParty, relationsOf, type Relation } from "../lib/relations.ts";
import { READ_THE_SECTION, sectionSwap } from "../lib/section_swap.ts";
import { piecesOf, PLACES, reviewTerms } from "../lib/terms.ts";

const schema = loadSchema(defaultSchemaUrl());
const docOf = (text: string, name = "t.md"): Promise<DocumentJson> => parseBytes(name, new TextEncoder().encode(text), DEFAULT_LIMITS);

// ---------------------------------------------------------------- the safety net

const BODY = `# Order Form

Customer: Larkfield Mills Ltd
Term: 24 months

## 2. Fees

| Item | Quantity | Annual fee |
|---|---|---|
| Looms module | 12 | $24,000.00 |
| Total |  | $24,000.00 |

Invoices are payable within 35 days of the invoice date.

## 7. Special Terms

7.1 The Provider keeps the spare parts in the depot at Hull.

7.2 One tenth of each invoice is held back until the line has run for a month.

## 8. General

8.1 The parties wish each other well. Notices go by post to the address above.

8.2 Larkfield's own purchase conditions rank above this paper.
`;

test("every piece of body text is counted in exactly one place, and the pieces hold every word", async () => {
  for (const name of ["t.md", "t.txt"]) {
    const doc = await docOf(BODY, name);
    const out = extractFields(doc, schema, "default");
    const { accounting } = out.terms;
    const total = PLACES.reduce((n, p) => n + accounting[p], 0);
    // The same partition with nothing covered: the pieces do not depend on what the fields found.
    const bare = reviewTerms(doc);
    assert.equal(total, PLACES.reduce((n, p) => n + bare.accounting[p], 0));
    assert.deepEqual(Object.keys(accounting), [...PLACES]);
    const squeeze = (t: string): string => t.replace(/\s+/g, "");
    assert.equal(squeeze([...piecesOf(doc.pages)].map((p) => p.text).join("")), squeeze(doc.pages.map((p) => p.text).join("")));
    const inLists = new Set([...out.terms.known, ...out.terms.unclassified, ...out.terms.other].map((t) => `${t.page}:${t.start}`));
    assert.equal(inLists.size, accounting.known + accounting.unclassified + accounting.other);
    assert.equal(out.terms.sentences, accounting.known + accounting.unclassified + accounting.other + accounting.field + accounting.table_row);
  }
});

const shown = async (text: string): Promise<string> => {
  const { terms } = extractFields(await docOf(text), schema, "default");
  return [...terms.known, ...terms.unclassified].map((t) => t.text).join("\n");
};

test("a special terms section is listed whole, whatever its sentences say", async () => {
  const text = await shown(BODY);
  assert.match(text, /spare parts in the depot/);
  assert.match(text, /One tenth of each invoice/);
  assert.match(text, /purchase conditions rank above/);
  // the near-miss: a courtesy outside that section stays out of the list
  assert.doesNotMatch(text, /wish each other well/);
});

test("restrictions and conditions are shown outside a special terms section too", async () => {
  for (const sentence of [
    "The data of Larkfield must not leave the European Union.",
    "The Provider shall not sell the looms service to any competitor of Larkfield.",
    "A copy of the source code is deposited with a neutral third party.",
    "The service counts as accepted ten working days after it goes live unless Larkfield rejects it in writing.",
    "Larkfield may order the renewal early and keep today's price.",
    "No one may publish speed comparisons of the service without consent.",
    "Larkfield may withhold 8% of each invoice until go-live.",
    "The amount is due once the target is met; nothing is owed for a part of it.",
    "Break clause: Larkfield can exit up to and including 15 May 2028.",
    "Mid-year step: quantity moves to 45 machines on 1 May 2028.",
    "Objections have to be raised within 12 days of receipt of the invoice; the rest of the invoice is to be paid by the due date.",
    "Invoice currency: GBP.",
    "The scope does not yet include the night shift planner.",
  ]) assert.ok((await shown(`# Agreement\n\n## 9. General\n\n9.1 ${sentence}\n`)).includes(sentence), sentence);
});

test("a sentence set as two paragraphs is one sentence; a list after a colon is not joined", async () => {
  const text = await shown("# Agreement\n\n## 3. Fees\n\nThe annual fee rises each year by the lesser of\n\n(a) the change in the index and (b) 3 percent.\n");
  assert.match(text, /lesser of\s+\(a\) the change in the index/);
  const list = await shown("# Agreement\n\n## 3. Fees\n\nThe fee covers:\n\n(a) hosting for 12 months.\n");
  assert.doesNotMatch(list, /covers:\s+\(a\)/);
});

test("a sentence that sets talks aside and keeps signed orders says both", async () => {
  const { terms } = extractFields(await docOf("# Order Form\n\nAll prior talks and quotes for this order are set aside by it; existing signed orders are left as they are.\n"), schema, "default");
  assert.deepEqual(terms.known.map((t) => t.term).filter((t) => ["entire_agreement", "runs_alongside", "replaces_earlier_paper"].includes(t)).sort(), ["entire_agreement", "runs_alongside"]);
});

const SWAPS: ["replaces_part" | "amends_earlier_paper", boolean, string][] = [
  // the name says what the section holds
  ["replaces_part", false, "Section 4 (Fees) of the Agreement is hereby deleted in its entirety and replaced with the text below."],
  ["replaces_part", false, "Article 5 - Products and Pricing is deleted and replaced with the following."],
  ["replaces_part", false, "Clause 3, Services Ordered, of Order Form QT-31 is revoked and the clause below is substituted for it."],
  ["replaces_part", false, "The Order Details section of Order Form QT-31 is replaced by the following."],
  ["replaces_part", false, "Section 2 headed \"Subscription Fees and Payment\" shall be amended and restated as follows."],
  ["replaces_part", false, "The parties delete Section 4 (Quantities) and replace it with the text below."],
  ["replaces_part", false, "The following replaces Section 4 (Fees) of Order Form QT-31."],
  ["replaces_part", false, "Sections 9 (Notices) and 4 (Fees) are deleted and replaced with the text below."],
  ["amends_earlier_paper", false, "Section 6 (Payment Terms) of Order Form QT-31 is deleted and replaced with the text below."],
  ["amends_earlier_paper", false, "Section 7 (Price Increases) is deleted and replaced with the following."],
  ["amends_earlier_paper", false, "Section 7 (Fee and Price Adjustments) is deleted and replaced with the following."],
  ["amends_earlier_paper", false, "Section 7 (Late Fees) is deleted and replaced with the following."],
  ["amends_earlier_paper", false, "Clause 11 (Limitation of Liability) is deleted and replaced with the following."],
  ["amends_earlier_paper", false, "The confidentiality section of Order Form QT-31 is deleted and replaced with the text below."],
  // only a number, and no text
  ["amends_earlier_paper", true, "Section 6 of Order Form QT-31 is deleted and replaced with the text agreed by the parties."],
  ["amends_earlier_paper", true, "Section 6 of the Master Services Agreement dated 4 May 2026 (the \"Agreement\") is deleted and replaced."],
  ["replaces_part", false, "The section on fees is replaced by the text below."],
  ["amends_earlier_paper", false, "In Section 4 (Fees), \"$10\" is replaced with \"$12\"."],
  ["amends_earlier_paper", true, "Section 6 (Services) is deleted and replaced with the text below."],
  // the new text says it
  ["replaces_part", false, "Section 6 of Order Form QT-31 is deleted and replaced with the following:\n\n| Product | Quantity | Unit price |\n|---|---|---|\n| Looms module | 12 | $2,000.00 |\n"],
  ["replaces_part", false, "Section 6 of Order Form QT-31 is deleted and replaced with the following:\n\nLarkfield buys 40 seats of the Looms module at $12 per seat per month.\n"],
  ["replaces_part", false, "Section 6 is deleted and replaced with the following:\n\n## 6. Fees\n\nThe sums are in the portal.\n"],
  ["replaces_part", false, "The table in Section 6 of the Order Form is replaced by this one:\n\nProduct | Seats | Fee\nLooms module | 80 | $40,000\nDye module | 20 | $9,000\n"],
  ["amends_earlier_paper", false, "The table in Section 6 of the Order Form is replaced by this one:\n\nSeverity | Response\nHigh | 2 hours\nLow | 2 days\n"],
  ["amends_earlier_paper", true, "Section 6 is deleted and replaced with the following:\n\nLarkfield may transfer up to 10 seats a year. A handling fee of $30 per seat applies after that.\n"],
  ["amends_earlier_paper", false, "Clause 6 (Payment) of the Order Form shall read as follows: \"Larkfield pays each invoice within 45 days.\"\n"],
  ["amends_earlier_paper", false, "Section 6 is deleted and replaced with the following:\n\n## 6. Payment Terms\n\nInvoices are payable within 45 days.\n"],
  ["amends_earlier_paper", true, "Section 6 of Order Form QT-31 is deleted and replaced with the following:\n\nOverdue sums bear interest at 1% per month, and liability is capped at $500,000 for all users.\n"],
  // the amendment's own next clause is not the new text
  ["amends_earlier_paper", true, "1. Section 6 of Order Form QT-31 is deleted and replaced with the following text.\n\n2. Larkfield also buys 40 seats at $12 per seat.\n"],
  // in place: a figure or a sentence of the section, not the section
  ["amends_earlier_paper", false, "The pricing in Section 4 is changed from 10 to 12."],
  ["amends_earlier_paper", false, "The first sentence of Section 4 (Fees) is deleted and replaced with the text below."],
];
for (const [want, read, text] of SWAPS) test(`a section replaced: ${want}${read ? ", to be read" : ""}: ${text.slice(0, 190).replace(/\s+/g, " ")}`, async () => {
  const { terms } = extractFields(await docOf(`# Amendment\n\n${text}\n`), schema, "default");
  const hits = terms.known.filter((t) => ["replaces_part", "amends_earlier_paper", "replaces_earlier_paper", "relation_unclear"].includes(t.term));
  assert.deepEqual([...new Set(hits.map((t) => t.term))], [want]);
  assert.equal(hits.some((t) => t.ask === READ_THE_SECTION), read);
});

test("a section that may be replaced later, or this paper's own, is no change", () => {
  for (const t of ["The Provider may delete Section 4 (Fees) and replace it on 30 days' notice.", "This Section 4 (Fees) replaces nothing.", "Under Section 4 (Fees), the hardware will be replaced within 5 days by new units.", "Section headings are replaced for convenience."]) assert.notEqual(relationsOf([t])[0], "replaces_part", t);
  assert.equal(sectionSwap("Clause 1: Fresh start This contract supersedes the laundry contract made in May 2021."), null);
});

test("nothing of an earlier order carrying on beside this one says nothing about renewal", async () => {
  const { fields } = extractFields(await docOf("# Order Form\n\nNothing that Larkfield holds under Order Form QT-31 carries on alongside this order.\n"), schema, "default");
  assert.notEqual(fields.find((f) => f.name === "auto_renewal")?.status, "found");
});

// ---------------------------------------------------------------- relations

const RELATIONS: [Relation | null, string][] = [
  ["replaces_part", "The price list annexed to Order Form QT-31 is hereby revoked and the list below is substituted for it; Order Form QT-31 otherwise stands."],
  ["replaces_part", "Schedule 2 to the contract dated 4 May 2026 is withdrawn and the attached schedule is substituted for it."],
  ["amends_earlier_paper", "The unit price in Schedule 2 to the contract dated 4 May 2026 is changed from $10 to $12."],
  ["amends_earlier_paper", "Section 6 of Order Form QT-31 is deleted and replaced with the text below."],
  ["replaces_earlier_paper", "As of the Effective Date, Order Form QT-31 is terminated and the parties are governed solely by this Order Form."],
  ["renews_earlier_paper", "Order Form QT-31 is coming to the end of its term and you have decided to stay."],
  ["runs_alongside", "The added seats end on the same day as Order Form QT-31 so that both expire together."],
  ["runs_alongside", "It would be wrong to conclude that this order supersedes Order Form QT-31."],
  ["replaces_earlier_paper", "Nothing that Larkfield holds under Order Form QT-31 carries on alongside this order."],
  ["runs_alongside", "Nothing in this order ends Order Form QT-31, which carries on."],
  ["amends_earlier_paper", "Order Form QT-31 is not replaced by this supplement, but goes on with one changed clause."],
  ["amends_earlier_paper", "The rates agreed in Order Form QT-31 give way to the rates below."],
  ["amends_earlier_paper", "Section 4 is given the following wording."],
  ["replaces_part", "This order takes over part of what you bought under Order Form QT-31."],
  [null, "After the first term the order goes year to year until one of us stops it."],
  [null, "The trial ends on 1 May 2027 and the subscription starts on 1 June 2027."],
  ["replaces_earlier_paper", "The first subscription order stops when this one starts."],
  ["renews_earlier_paper", "Order Form QT-31 expired on 30 April 2027 and this order continues it."],
  ["runs_alongside", "This plan takes the place of nothing: your current plan carries on."],
  ["runs_alongside", "Nobody may terminate the existing agreement before its end."],
  ["runs_alongside", "This order supplements Order Form QT-31."],
  ["runs_alongside", "The earlier order is a separate matter and is paid for there."],
  ["relation_unclear", "If Larkfield cancels the earlier order, this order ends too."],
  [null, "Replacement parts under the maintenance contract are free."],
  ["replaces_earlier_paper", "This order is a replacement for Order Form QT-31."],
  [null, "Cyclists give way to fork lifts in the yard."],
  [null, "Earlier quote QT-30: lapsed on 4 March 2027, not accepted."],
  [null, "From 400 units the second price applies in place of the first price."],
  [null, "For each extra seat the Provider charges $4, without any prior order being needed."],
];
for (const [want, text] of RELATIONS) test(`relation ${want ?? "none"}: ${text.slice(0, 60)}`, () => assert.equal(relationsOf([text])[0], want));

test("a new party in the customer's place is a change of party, not a replaced order", () => {
  assert.equal(isNewParty("Ashdown Weaving Ltd shall be substituted for Customer as a party to Order Form QT-31 and Customer shall be discharged from it."), true);
  assert.equal(isNewParty("This order takes over part of what you bought under Order Form QT-31."), false);
  assert.equal(isNewParty("The Provider may assign this Agreement to an affiliate with written consent."), false);
});

// ---------------------------------------------------------------- tables

const schedules = async (text: string, name?: string) => extractFields(await docOf(text, name), schema, "default").price_schedules ?? [];

test("the amount column of a ramp is found by its money, whatever its header says", async () => {
  for (const header of ["Commitment", "Net", "Charge", "Outlay"]) {
    const [s] = await schedules(`# Order Form\n\n| Contract year | Seats | ${header} |\n|---|---|---|\n| Year 1 | 10 | $11,000.00 |\n| Year 2 | 20 | $22,000.00 |\n| Total |  | $33,000.00 |\n`);
    assert.deepEqual(s?.rows.map((r) => r.amount), ["11000.00", "22000.00"], header);
    assert.equal(s?.check?.matches, true, header);
  }
});

test("a ramp with no total row says so, and its rows are still added up by nobody", async () => {
  const [s] = await schedules("# Order Form\n\n| Contract year | Fee |\n|---|---|\n| Year 1 | $11,000.00 |\n| Year 2 | $22,000.00 |\n");
  assert.match((s?.flags ?? []).join("\n"), /no_total_row/);
  assert.equal(s?.stated_total, undefined);
});

test("commission bands keep their percentages as rates, and a percentage is never an amount", async () => {
  const [s] = await schedules("# Agreement\n\n| Sales in the year | Commission |\n|---|---|\n| Up to $50,000 | 5% |\n| Over $50,000 up to $90,000 | 7.5% |\n| Over $90,000 | 9% |\n");
  assert.deepEqual(s?.rows.map((r) => [r.rate_percent, r.amount]), [["5", undefined], ["7.5", undefined], ["9", undefined]]);
});

// ---------------------------------------------------------------- an order and its amendments in separate files

const ORDER = "# Order Form QT-31\n\nCustomer: Larkfield Mills Ltd\nOrder start date: 1 May 2026\nTerm: 24 months\n\nThe bill for each quarter goes out first and you have until the end of the following month.\n";
const amend = (body: string, effective = "1 August 2026", n = 1): string => `# Amendment No. ${n} to Order Form QT-31\n\nEffective Date: ${effective}\n\n${body}\n`;
async function family(order: string, ...amendments: string[]): Promise<{ out: FamilyJson; field: (n: string) => FamilyJson["fields"][number] | undefined }> {
  const out = readFamily([{ doc: await docOf(order, "order.md"), kind: "original" }, ...await Promise.all(amendments.map(async (text, i) => ({ doc: await docOf(text, `amd${i + 1}.md`), kind: "amendment" as const })))], schema);
  return { out, field: (n) => out.fields.find((f) => f.name === n) };
}

test("a value read only in the amendment is never shown as the original", async () => {
  const { field } = await family(ORDER, amend("Payment Terms: Net 75"));
  const pay = field("payment_terms");
  assert.equal(pay?.original, undefined);
  assert.deepEqual([pay?.amended?.value, pay?.amended?.document, pay?.amended?.effective], ["Net 75", "amd1.md", "2026-08-01"]);
  assert.match((pay?.flags ?? []).join("\n"), /only_in_amendment/);
  // near-miss: the original states it, and both are shown
  const both = (await family(`${ORDER}\nPayment Terms: Net 20\n`, amend("Payment Terms: Net 75"))).field("payment_terms");
  assert.deepEqual([both?.original?.value, both?.amended?.value], ["Net 20", "Net 75"]);
});

test("an amendment's own effective date is never the order's start date", async () => {
  const { field } = await family(ORDER.replace("Order start date: 1 May 2026\n", ""), amend("Payment Terms: Net 75"));
  assert.notEqual(field("start_date")?.original?.value, "2026-08-01");
  assert.notEqual(field("start_date")?.amended?.value, "2026-08-01");
  assert.equal((await family(ORDER, amend("Payment Terms: Net 75"))).field("start_date")?.original?.value, "2026-05-01");
});

test("a later amendment whose words give no value makes the earlier amended value doubtful", async () => {
  const order = `${ORDER}\nPayment Terms: Net 20\n`;
  const later = "The parties agree that an invoice is settled once 80 to 85 days have gone by, as the account manager sees fit; invoices before that are left alone.";
  const { field } = await family(order, amend("Payment Terms: Net 75"), amend(later, "1 March 2027", 2));
  assert.equal(field("payment_terms")?.original?.value, "Net 20");
  assert.equal(field("payment_terms")?.amended, undefined);
  assert.match((field("payment_terms")?.flags ?? []).join("\n"), /amendment_unclear/);
  const longer = (await family(order, amend("The last day you have paid for is 30 April 2030, which makes 48 months in all."))).field("term_length");
  assert.equal(longer?.original?.value, 24);
  assert.match((longer?.flags ?? []).join("\n"), /amendment_unclear/);
  const notice = (await family(`${order}\nNotice of non-renewal: 90 days before the end of the term.\n`, amend("Payment of late invoices bears interest after 12 months."))).field("term_length");
  assert.equal(notice?.flags, undefined);
  // near-miss: a later amendment about something else leaves it alone
  const other = await family(order, amend("Payment Terms: Net 75"), amend("Larkfield may use 4 more looms.", "1 March 2027", 2));
  assert.equal(other.field("payment_terms")?.amended?.value, "Net 75");
});

test("a novation shows the new customer beside the old one", async () => {
  const { field } = await family(ORDER, amend("1.1 Ashdown Weaving Ltd shall be substituted for Customer as a party to Order Form QT-31 made on 26 May 2026, and Customer shall be discharged from it."));
  const titled = (await family(ORDER, `Document No.: Novation Agreement\n\n${amend("New customer: Ashdown Weaving Ltd")}`)).field("customer_name");
  assert.equal(titled?.amended?.value, "Ashdown Weaving Ltd", "the title of a novation is not its content");
  const who = field("customer_name");
  assert.deepEqual([who?.original?.value, who?.amended?.value, who?.amended?.document], ["Larkfield Mills Ltd", "Ashdown Weaving Ltd", "amd1.md"]);
  assert.match((who?.flags ?? []).join("\n"), /party_changed/);
  const plain = (await family(ORDER, amend("Payment Terms: Net 75"))).field("customer_name");
  assert.equal(plain?.amended, undefined);
});
