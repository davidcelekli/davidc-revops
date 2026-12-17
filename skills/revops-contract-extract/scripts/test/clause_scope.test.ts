/**
 * Whose value is it? A figure belongs to the subject of its clause. Each wrong reading here sits beside a near-miss
 * that must still be read.
 */
import assert from "node:assert/strict";
import { test } from "node:test";
import type { FieldsJson } from "../lib/fields.ts";
import { defaultSchemaUrl, extractFields, loadSchema } from "../lib/fields.ts";
import { DEFAULT_LIMITS, parseBytes } from "../lib/pipeline.ts";
import { writePdf } from "../lib/pdf_writer.ts";

const schema = loadSchema(defaultSchemaUrl());
async function read(text: string, name = "t.md"): Promise<FieldsJson> {
  return extractFields(await parseBytes(name, new TextEncoder().encode(`# Order Form\n\n${text}\n`), DEFAULT_LIMITS), schema, "default");
}
/** The value when it is read with confidence; a weak one is shown to the reader as doubtful and counts as not read. */
const firm = (out: FieldsJson, name: string): unknown => {
  const f = out.fields.find((x) => x.name === name);
  return f?.status === "found" && f.confidence !== "weak" ? f.value : undefined;
};

const CASES: [string, Record<string, unknown>][] = [
  // the renewal's length, free months and the first term
  ["Term: 30 months. The Agreement shall be extended for a further term of 6 months on each such expiry.", { term_length: 30 }],
  ["The Agreement shall be extended for a further term of 6 months on each such expiry.", { term_length: undefined }],
  ["At the start of the Initial Term, the rent is waived for 4 months.", { term_length: undefined, free_months: 4 }],
  ["The Initial Term is extended from 20 months to 32 months.", { term_length: 32 }],
  // an early payer's discount is neither the price discount nor the payment term
  ["Invoices are payable within 35 days of the invoice date, with a discount of 3% if paid within 8 days of the invoice date.", { payment_terms: "Net 35", discount: undefined }],
  ["If Customer pays an invoice in full within 8 days of the invoice date, Customer may deduct 3%.", { payment_terms: undefined, discount: undefined, billing_frequency: undefined }],
  ["Discount: 12%", { discount: 12 }],
  ["Payment Terms: Net 35", { payment_terms: "Net 35" }],
  // a service credit
  ["If availability falls below 99.5% in any month, Customer receives a credit of 5% of that month's fee.", { discount: undefined }],
  // the tail of a longer label
  ["Early termination by Customer: permitted on 50 days' written notice.", { customer_name: undefined }],
  ["1.1 Customer: Larkfield Mills Ltd", { customer_name: "Larkfield Mills Ltd" }],
  // another subject in the clause, or a value taken back
  ["The warranty term is 20 months from delivery.", { term_length: undefined }],
  ["Each party shall keep this confidential for a term of 5 years after termination.", { term_length: undefined }],
  ["The subscription term is 20 months.", { term_length: 20 }],
  ["Our standard discount of 10% does not apply to this order.", { discount: undefined }],
  ["A discount of 10% applies to this order.", { discount: 10 }],
  ["Total fees paid in the previous year were $40,000.", { total_contract_value: undefined }],
  ["Total fees for the Initial Term are $40,000.", { total_contract_value: "40000.00" }],
  ["Ashdown Ltd becomes the customer from 1 May 2027.", { start_date: undefined }],
  ["The term runs from 1 May 2027.", { start_date: "2027-05-01" }],
  ["The pilot runs for 3 months and is free.", { free_months: undefined, term_length: undefined }],
  ["The maximum term of any extension is 20 months.", { term_length: undefined }],
  ["Customer: see signature page", { customer_name: undefined }],
  ["Customer: Seeger Mills Ltd", { customer_name: "Seeger Mills Ltd" }],
  // a name keeps its own punctuation, and only that
  ["Customer: Larkfield Inc.", { customer_name: "Larkfield Inc." }],
  ["| Customer (legal name) | Larkfield & Co. |\n|---|---|\n| Payment terms | Net 35 |", { customer_name: "Larkfield & Co." }],
  ["Customer: Larkfield Tejidos S.A. de C.V.", { customer_name: "Larkfield Tejidos S.A. de C.V." }],
  ["Customer: Larkfield Co., Ltd.;", { customer_name: "Larkfield Co., Ltd." }],
  ["Customer: Larkfield Inc. Provider: Ashdown Ltd", { customer_name: "Larkfield Inc." }],
  ["Customer: Larkfield Tejidos Ltda.", { customer_name: "Larkfield Tejidos Ltda." }],
  ["Customer: Larkfield Mills.", { customer_name: "Larkfield Mills" }],
  ["Customer: Larkfield Tobacco.", { customer_name: "Larkfield Tobacco" }],
  // thresholds and earlier paper
  ["If the total contract value exceeds $90,000, Vendor shall give a rebate of 5%.", { total_contract_value: undefined, discount: undefined }],
  ["Total contract value: $90,000", { total_contract_value: "90000.00" }],
  ["As of the Effective Date, Order Form K-7, entered into on 9 June 2023, ends.", { start_date: undefined }],
  ["Effective Date: 9 June 2027", { start_date: "2027-06-09" }],
  ["Signed On: 4 May 2027", { order_date: "2027-05-04" }],
  // renewal, refused or wished for
  ["Nothing continues after the end date unless you sign a new order.", { auto_renewal: false }],
  ["If you would like to renew the subscription we will send a new proposal.", { auto_renewal: undefined }],
  ["This licence renews by itself for further one-year terms.", { auto_renewal: true }],
  ["No licence renews by itself for further one-year terms.", { auto_renewal: false }],
  // what is left unused
  ["This Order Form expires at the end of the Term.", { unused_commitment_rollover: undefined }],
  ["Unused message credits expire at the end of each year.", { unused_commitment_rollover: false }],
  // billing
  ["Billing: Once, for the whole term, in advance", { billing_frequency: "upfront in advance" }],
  ["Fees are invoiced annually in advance, and every later invoice is issued in full.", { billing_frequency: "annually in advance" }],
  ["Fees are no longer invoiced annually in advance.", { billing_frequency: undefined }],
  ["The fee falls by 5% for each year paid up front.", { billing_frequency: undefined }],
  ["This plan takes the place of nothing: your current plan carries on.", { auto_renewal: undefined }],
  ["Interest on late amounts is charged monthly.", { billing_frequency: undefined }],
  ["The price is payable by stages, (a) 40 percent on signature of this order; (b) 40 percent on delivery; and (c) 20 percent on acceptance.", { billing_frequency: "by milestone" }],
  ["Free months: 3", { free_months: 3 }],
  ["Free seats: 3", { free_months: undefined }],
  // bold labels and tables written in Markdown
  ["| **Net total** | **$48,000.00** |\n|---|---|\n| **Payment terms** | **Net 35** |", { net_price: "48000.00", payment_terms: "Net 35" }],
  ["**Net total:** $48,000.00", { net_price: "48000.00" }],
];
for (const [text, want] of CASES) {
  test(`${Object.entries(want).map(([k, v]) => `${k} ${v === undefined ? "not read" : `= ${String(v)}`}`).join(", ")}: ${text.replace(/\n/g, " ").slice(0, 70)}`, async () => {
    const out = await read(text);
    for (const [name, value] of Object.entries(want)) assert.equal(firm(out, name), value, name);
  });
}

test("the total of a table of years is not the fee for one year", async () => {
  const out = await read("| Period | Annual fee |\n|---|---|\n| Year 1 | $10,000.00 |\n| Year 2 | $20,000.00 |\n| Year 3 | $30,000.00 |\n| Total | $60,000.00 |");
  assert.notEqual(firm(out, "arr"), "60000.00");
  assert.equal(out.price_schedules?.[0]?.check?.matches, true);
});

test("label and value cells that wrap in our own PDF order form are read whole", async () => {
  const cell = (x: number, y: number, text: string, bold = false): { x: number; y: number; text: string; size: number; bold: boolean } => ({ x, y, text, size: 10, bold });
  const runs = [
    cell(72, 760, "Order Form", true),
    cell(72, 720, "Customer (legal", true), cell(220, 720, "Larkfield Mills and Spinning"),
    cell(72, 708, "name)", true), cell(220, 708, "Company Limited"),
    cell(72, 684, "Payment terms", true), cell(220, 684, "Net 35"),
    cell(72, 660, "Net total", true), cell(220, 660, "48,000.00 USD"),
  ];
  const doc = await parseBytes("o.pdf", writePdf({ pages: [{ runs }] }), DEFAULT_LIMITS);
  const out = extractFields(doc, schema, "default");
  assert.equal(firm(out, "customer_name"), "Larkfield Mills and Spinning Company Limited");
  assert.equal(firm(out, "payment_terms"), "Net 35");
  assert.equal(firm(out, "net_price"), "48000.00");
});
