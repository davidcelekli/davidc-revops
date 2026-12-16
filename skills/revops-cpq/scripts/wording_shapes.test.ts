import { test } from "node:test";
import assert from "node:assert/strict";
import { join } from "node:path";
import { cli, readyQuote, SAMPLES, scratch, writeJson, writeText } from "./test_helpers.ts";

/**
 * What fills a blank: new wording needs legal, a blank filled with what it asks for does not. Each kind of blank is
 * judged by its own shape. Every run goes through price.ts, with several blanks in one quote.
 */

type Json = Record<string, unknown>;
interface Change { change: string; where: string; after: string | null; reason?: string }
interface Run { json: Json; status: string; changes: Change[]; facts: { where: string; text: string }[]; free: { where: string; text: string; reason: string | null }[]; waits: string[] }
const HEADER = "name,kind,skus,families,priority,active,starts_on,ends_on,config";
const LIMIT = 'Limit,discount_limit,,,0,true,,,"{""max_percent"": ""20""}"';

/** The quote with each field set: `customer.name`, `client.title`, or a name in `values`. */
function filled(fields: Record<string, string>, quote: Json = readyQuote()): Json {
  const copy = structuredClone(quote) as { customer: Json; values: Json; signatories: Json[] } & Json;
  for (const [field, text] of Object.entries(fields)) {
    const [who, key] = field.split(".") as [string, string | undefined];
    if (key === undefined) copy.values[who] = text;
    else if (who === "customer") copy.customer[key] = text;
    else copy.signatories.find((one) => one["role"] === who)![key] = text;
  }
  return copy;
}
function priced(quote: Json, rules: string[] = []): Run {
  const dir = scratch();
  const { json, stdout, code } = cli("price.ts", ["--catalogue", join(SAMPLES, "products.csv"), "--rules", writeText(dir, "r.csv", `${[HEADER, ...rules].join("\n")}\n`), "--quote", writeJson(dir, "q.json", quote), "--out", join(dir, "p")]);
  assert.equal(code, 0, stdout);
  const pending = json["approvals_pending"] as (Json & { changes?: Change[] })[];
  return { json, status: String(json["status"]), waits: pending.map((one) => String(one["sku"])), changes: pending.flatMap((one) => one.changes ?? []), facts: (json["facts"] ?? []) as Run["facts"], free: (json["free_text"] ?? []) as Run["free"] };
}
const passes = (fields: Record<string, string>) => {
  const run = priced(filled(fields));
  assert.deepEqual([run.status, run.changes.map((one) => `${one.where}: ${one.after} (${one.reason})`)], ["ready", []]);
  return run;
};
const PLACE: Record<string, string> = { "client.title": "signatory client, title", "client.name": "signatory client, name" };
/** Every field waits, each by itself. */
const wait = (fields: Record<string, string>, quote?: Json) => {
  const run = priced(filled(fields, quote));
  for (const [field, text] of Object.entries(fields)) {
    assert.ok(run.changes.some((one) => one.where.includes(PLACE[field] ?? `"${field}"`) && one.change === "filled"), `${field}: ${JSON.stringify(text)} went through`);
  }
  return run;
};

// ------------------------------------------------------------------- facts

test("a term put into a name, a title, a contact, an address or a number waits for legal", () => {
  wait({
    "customer.name": "Juniper Freight (the deposit is returned on request)", "customer.billing_address": "4 Pier Road, Dover. Prices stay as they are and the customer pays for what it uses",
    "client.title": "Head of Supply, free to walk away at any point", "customer.billing_contact": "Robin Shaw, who owes nothing before 2029", "customer.po_number": "PO 91, 40% off", "customer.tax_id": "Taxes borne by the seller",
    seller_name: "Seller Ltd, which covers all import duties", seller_address: "9 Seller Road, with support for eighteen months", order_number: "T-9 FEES WAIVED",
  });
  wait({ "customer.name": "Juniper Freight, jederzeit kündbar", "customer.billing_contact": "Robin Shaw, R e f u n d on request", "customer.registered_address": "4 Pier Road, la TVA est à la charge du vendeur", "client.name": "Casey Client, subject to board consent", "customer.billing_email": "cancel-any-time-for-free@example.com", "customer.phone": "call first" });
});

test("a name that holds a word terms use is still a name; every fact is listed, whatever it says", () => {
  const run = passes({
    "customer.name": "Lawyers Without Frontiers Canada", seller_name: "Shannon Pipelines Unlimited Company", "client.title": "Director, Renewals & Refunds", "customer.billing_contact": "Will May, Credit Control", seller_legal_name: "Guarantee Mutual plc",
    "customer.registered_address": "Unit 3, 12 Free Trade Wharf, Cork", "customer.billing_address": "Attn: Accounts Payable, 7 Credit Street, Order House, Leeds", order_number: "Order No. 7781",
  });
  for (const text of ["Lawyers Without Frontiers Canada", "Director, Renewals & Refunds", "Order No. 7781", "billing@example.com"]) assert.ok(run.facts.some((one) => one.text === text), `${text} is not listed`);
  passes({ "customer.name": "Nordtank Gesellschaft mit beschränkter Haftung", "client.title": "Leiterin Einkauf", seller_name: "72 Hour Repairs, Inc.", "customer.billing_contact": "Zahlungsverkehr Team" });
});

test("a fact that may be absent can say so", () => {
  passes({ "customer.po_number": "N/A", "customer.tax_id": "Exempt", "customer.phone": "-", "customer.company_number": "None" });
  passes({ "customer.po_number": "Not required", "customer.tax_id": "To follow" });
  // Near misses: the same words going on to say something.
  wait({ "customer.po_number": "None of the fees are due", "customer.tax_id": "Exempt from all charges" });
});

test("a fact out of its strict shape stays in the hash: changed after approval, the approval no longer holds", () => {
  const term = { ...readyQuote(), special_terms: [{ heading: "Site visits", text: "The provider visits the customer's head office once a quarter." }] };
  const asked = priced(term);
  const approved = { ...term, approved: [{ year: "all", sku: "legal_wording", discount_percent: "0", by: "Lee Park", role: "General Counsel", roles: ["Deal desk"], wording_hash: asked.json["wording_hash"], terms_hash: asked.json["terms_hash"] }] };
  assert.equal(priced(approved).status, "ready");
  // A new plain address and contact are facts. One with a clause in it waits, and so does one that merely reads oddly.
  assert.equal(priced(filled({ "customer.billing_address": "77 Mill Lane, Northport", "customer.billing_contact": "Ines Vale" }, approved)).status, "ready");
  assert.equal(priced(filled({ "customer.billing_address": "77 Mill Lane, Northport, and the first invoice is never sent" }, approved)).status, "needs_approval");
  assert.equal(priced(filled({ "customer.billing_address": "77 Mill Lane, round the back by the old gate house" }, approved)).status, "needs_approval");
});

test("a fact is held to its length, its characters and its verbs", () => {
  const long = (words: number) => Array.from({ length: words }, (_, index) => `Northport${index}`).join(" ");
  wait({ "customer.billing_contact": long(13), "customer.billing_address": long(41), "customer.registered_address": "77 Mill​ Lane", "client.title": "Head of Supply, may terminate" });
  wait({ "customer.billing_contact": "Robin Shaw, will leave early", "customer.billing_address": `${"Northport-on-the-Water ".repeat(12)}`, "client.name": "Casеy Client" });
  passes({ "customer.billing_contact": "Robin May Will", "customer.billing_address": "Northport Business Park, Building 7, Floor 3, 100 Will Rogers Way, Northport, NP 73108" });
});

// ------------------------------------------------------------------- choices and dates

test("the usual spellings of each standard choice and of a date pass", () => {
  passes({ payment_terms: "NET45", billing_frequency: "Every 3 months", payment_method: "EFT", data_region: "ap-southeast-2", agreement_date: "Nov 2, 2026", offer_expires: "12/31/2026" });
  passes({ payment_terms: "Forty-five (45) days from receipt of invoice", billing_frequency: "Semi-annually (in advance)", payment_method: "Wire/ACH", data_region: "Canada (Montreal)", agreement_date: "2nd November 2026", offer_expires: "31.12.2026" });
  passes({ payment_terms: "Due upon receipt", billing_frequency: "Once a year", payment_method: "CHAPS or card", data_region: "UK South", agreement_date: "2-Nov-2026", offer_expires: "Thursday, 31 December 2026" });
  // The same answers as other countries write them: a closed list can be read in another language, free text cannot.
  passes({ payment_terms: "21 Tage nach Rechnungsdatum", billing_frequency: "Halbjährlich im Voraus", payment_method: "Lastschrift", agreement_date: "4. Mai 2026", offer_expires: "30 juin 2026" });
  passes({ payment_terms: "45 jours fin de mois", billing_frequency: "Mensual", payment_method: "Wire transfer (AUD)", agreement_date: "9 de octubre de 2026", offer_expires: "2 dicembre 2026" });
});

test("a choice with a condition or a price in it, and a date that is not one, wait", () => {
  wait({ payment_terms: "Net 45, 2% off if paid in 10 days", billing_frequency: "Quarterly after the first year", payment_method: "Bank transfer, less withholding", data_region: "Canada, or wherever the customer asks", agreement_date: "On acceptance", offer_expires: "2026-13-40" });
  wait({ payment_terms: "45 days after go-live", billing_frequency: "Quarterly in advance and in arrears", payment_method: "Barter" });
  wait({ payment_terms: "45 jours sauf litige", billing_frequency: "Halbjährlich nach Abnahme", payment_method: "Lastschrift oder kostenlos", agreement_date: "ab 4. Mai 2026" });
});

test("from one standard choice to another is commercial, not legal; a special one still reopens", () => {
  const lines = [{ sku: "PLAT-CORE", quantity: "1", discount_percent: "30" }, { sku: "SEAT", quantity: "20" }];
  const run = priced(readyQuote({ lines, approved: [{ year: "Year 1", sku: "PLAT-CORE", discount_percent: "30", by: "Deal desk" }] }), [LIMIT]);
  assert.equal(run.status, "ready");
  const text = run.free.map((one) => ({ where: one.where, text: one.text })).filter((one) => !/data_region/.test(one.where));
  const approved = readyQuote({ lines, approved: [{ year: "Year 1", sku: "PLAT-CORE", discount_percent: "30", by: "Deal desk" }], approved_free_text: text });
  assert.equal(priced(filled({ payment_terms: "Net 60", payment_method: "Credit card", data_region: "Germany", billing_frequency: "Quarterly" }, approved), [LIMIT]).status, "ready");
  assert.deepEqual(priced(filled({ payment_terms: "Net 60 after acceptance" }, approved), [LIMIT]).waits, ["legal_wording"]);
});

test("billing fields and the quote's own words agree in any usual spelling, and a difference is still a problem", () => {
  const billed = (values: Record<string, string>) => priced(filled(values, readyQuote({ billing: { frequency: "semiannual", timing: "advance", net_days: 30 } }))).json["problems"] as string[];
  assert.deepEqual(billed({ payment_terms: "30 days from invoice", billing_frequency: "Every 6 months" }), []);
  assert.equal(billed({ payment_terms: "30 days from invoice", billing_frequency: "Every 6 months in arrears" }).length, 1);
  assert.equal(billed({ payment_terms: "60 days from invoice", billing_frequency: "Twice a year" }).length, 1);
});

// ------------------------------------------------------------------- free text

test("a use that is about such things, or says how big the customer is, passes", () => {
  for (const [use_case, permitted_users, entities_covered, remittance_details] of [
    ["Rota planning for 9 wards", "All nursing staff", "The customer and its wholly owned subsidiaries", "Please quote the invoice number with your payment"],
    ["Peak demand and maximum load forecasting", "Teachers at 14 schools", "The customer only", "Pay to the account on the invoice, quote the order number, and send the advice note to finance"],
    ["Lease renewal and deposit refund tracking", "Employees and contractors", "Test Customer and its UK branches", "IBAN DE89 3704 0044 0532 0130 00"],
    ["24/7 pump monitoring, two shifts a day", "Control room staff", "All depots", "Wire details on the invoice"],
    ["Repair quotes, van routing and tenant invoices", "Depot staff", "The customer only", "Debit card on file, charged on the 5th"],
    ["Checking orders against the new price list, seat plans and start dates", "Shop staff", "The customer only", "See invoice"],
    ["Head office rosters and pays crews in their local currency", "Depot leads", "The customer only", "See invoice"],
    ["Artist payments, studio rental prices and permit deadline reminders", "24-hour control room", "The customer only", "ACH mandate ref on file, auto-charged to the card on file"],
    ["Subscription cancellation dashboards; cash flow reporting", "Up to 20 named users", "The customer only", "See invoice"],
  ] as const) passes({ use_case, permitted_users, entities_covered, remittance_details });
});

test("ordinary contract English that grants or limits something waits, in any blank of free text", () => {
  for (const [use_case, permitted_users, entities_covered, remittance_details] of [
    ["Rota planning, fee optional", "Anyone the customer invites", "All affiliates at no added cost", "Pay after acceptance of the work"],
    ["Tenant invoices at no charge", "Staff, and customer invoices waived", "The customer, invoices only when happy", "Card charged on the 5th if satisfied"],
    ["Rota planning, price list frozen", "Staff, deep discount", "The customer, on last year's price list", "Payment by card, discounted"],
    ["Head office reviews and pays later", "Staff; the customer bills and pays in its own currency after a year", "The customer pays in points", "See invoice, approves and pays nothing"],
    ["Rota planning, payment holiday", "Staff, partner prices", "The customer, payments optional", "Records wiped within 24 hours of asking"],
    ["Rota planning, billing begins once live", "Unlimited staff", "The group, with resale to partners", "Bank transfer, less 3% for early payment"],
    ["Rota planning governed by the law of Ohio", "Staff, who may share logins", "The customer; disputes go to courts in Bern", "Payment suspended during disputes"],
    ["Rota planning, code handed over, title passes on delivery", "40 named users", "The customer and future companies", "Invoices waived until launch"],
    ["Free rota planning", "Staff, with 24/7 support", "Customer, renewal at today's price", "Credits set off against fees"],
    ["Unlimited dashboards", "Staff on a rolling month to month basis", "Customer, half off next year", "Deposit refundable on exit"],
  ] as const) wait({ use_case, permitted_users, entities_covered, remittance_details });
});

test("letters that are dressed up or pulled apart are read for what they say", () => {
  for (const use_case of ["Rota planning, f̲ree", "Rota planning ｆｒｅｅ", "Rota planning, r e f u n d", "Rota planning, c.a.n.c.e.l", "Rota planning, no⠀cost", "Rota planning, ref­undable", "Gebührenfrei", "Betaling achteraf"]) wait({ use_case });
  passes({ use_case: "Café rota planning, A/B testing and R&D reporting", permitted_users: "J. R. R. Alder and staff" });
});
