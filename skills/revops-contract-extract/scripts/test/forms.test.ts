/** Order-form shapes: two-column PDF pages, "Label: value" grid cells, worded payment terms, more currencies. */
import assert from "node:assert/strict";
import { test } from "node:test";
import { defaultSchemaUrl, extractFields, loadSchema } from "../lib/fields.ts";
import { findGutter, rowsOf } from "../lib/layout.ts";
import type { RawItem } from "../lib/pdf_read.ts";
import { buildAll, DEFAULT_LIMITS, parseBytes } from "../lib/pipeline.ts";
import type { PageSpec } from "../lib/pdf_writer.ts";
import { writePdf } from "../lib/pdf_writer.ts";
import { findMoney } from "../lib/values.ts";
import { verifyClaims } from "../lib/verify_claims.ts";

const schema = loadSchema(defaultSchemaUrl());

async function pdfFields(pages: PageSpec[]) {
  const doc = await parseBytes("t.pdf", writePdf({ pages }), DEFAULT_LIMITS);
  const built = buildAll(doc, schema, "test");
  return { doc, built, get: (name: string) => built.fields.fields.find((f) => f.name === name) };
}

async function mdFields(markdown: string) {
  const doc = await parseBytes("t.md", new TextEncoder().encode(markdown), DEFAULT_LIMITS);
  const fields = extractFields(doc, schema, "default").fields;
  return { doc, get: (name: string) => fields.find((f) => f.name === name) };
}

// Page 1: a grid of "Label: value" lines in two columns on shared baselines.
const gridPage: PageSpec = {
  runs: [
    { x: 72, y: 740, text: "Order Form", size: 18, bold: true },
    { x: 72, y: 716, text: "Customer: Acme Ltd", size: 10 },
    { x: 330, y: 716, text: "List Price: GBP 96,300.00", size: 10 },
    { x: 72, y: 702, text: "Order Date: 3 July 2026", size: 10 },
    { x: 330, y: 702, text: "Net Price: GBP 90,000.00", size: 10 },
    { x: 72, y: 688, text: "Subscription Start Date: 1 July 2026", size: 10 },
    { x: 330, y: 688, text: "Annual Subscription Fee: GBP 90,000.00", size: 10 },
    { x: 72, y: 674, text: "Subscription End Date: 30 June 2029", size: 10 },
    { x: 330, y: 674, text: "Total Contract Value: GBP 270,000.00", size: 10 },
  ],
};

// Page 2: a heading, then two columns of prose whose lines sit on different baselines.
const prosePage: PageSpec = {
  runs: [
    { x: 72, y: 740, text: "2. Term and Renewal", size: 12, bold: true },
    { x: 72, y: 716, text: "The Subscription Term is thirty-six (36)", size: 10 },
    { x: 330, y: 716, text: "3. Payment", size: 11, bold: true },
    { x: 72, y: 702, text: "months.", size: 10 },
    { x: 330, y: 698, text: "Payment Terms: Annual upfront.", size: 10 },
    { x: 72, y: 688, text: "This order form does not automatically", size: 10 },
    { x: 72, y: 674, text: "renew; renewal needs a new order form.", size: 10 },
  ],
};

test("a two-column page whose columns sit on different baselines is read left column, then right", async () => {
  const { get, doc } = await pdfFields([gridPage, prosePage]);
  assert.equal(doc.pages[1]?.columns, 2);
  assert.equal(get("term_length")?.value, 36);
  assert.equal(get("auto_renewal")?.value, false);
  assert.equal(get("payment_terms")?.value, "Annual upfront");
});

test("a grid of 'Label: value' cells reads each value from its own cell, never from the next cell", async () => {
  const { get, doc, built } = await pdfFields([gridPage, prosePage]);
  assert.equal(get("customer_name")?.value, "Acme Ltd");
  assert.equal(get("customer_name")?.confidence, "exact-label");
  assert.equal(get("order_date")?.value, "2026-07-03");
  assert.equal(get("start_date")?.value, "2026-07-01");
  assert.equal(get("end_date")?.value, "2029-06-30");
  assert.equal(get("list_price")?.value, "96300.00");
  assert.equal(get("net_price")?.value, "90000.00");
  assert.equal(get("arr")?.value, "90000.00");
  assert.equal(get("total_contract_value")?.value, "270000.00");
  const tcv = get("total_contract_value");
  const [r] = verifyClaims(doc, [{ id: "t", field: "total_contract_value", value: "270000.00", page: 1, quote: tcv?.text ?? "" }], built.fields.schema);
  assert.equal(r?.pass, true, r?.reason);
});

test("the same grid in a Markdown table: the cell's own value wins over the neighbouring cell", async () => {
  const { get } = await mdFields("| Customer: Acme Ltd | List Price: USD 1,000.00 |\n|---|---|\n| Order Date: 3 July 2026 | Net Price: USD 900.00 |\n| Subscription Term: 12 months | Discount: 10% |");
  assert.equal(get("customer_name")?.value, "Acme Ltd");
  assert.equal(get("list_price")?.value, "1000.00");
  assert.equal(get("net_price")?.value, "900.00");
  assert.equal(get("term_length")?.value, 12);
  assert.equal(get("discount")?.value, 10);
  // A short label inside a longer one ("list" in "List Price:", "customer" in "Customer ID:") never reads the next cell.
  const first = await mdFields("| List Price: USD 1,000.00 | Net Price: USD 900.00 |\n|---|---|\n| Customer Name: Acme | Customer ID: 5 |");
  assert.equal(first.get("list_price")?.value, "1000.00");
  assert.equal(first.get("list_price")?.conflicts, undefined);
  assert.equal(first.get("customer_name")?.value, "Acme");
  assert.equal(first.get("customer_name")?.conflicts, undefined);
  // A plain label cell still takes its value from the next cell.
  const plain = await mdFields("| Field | Value |\n|---|---|\n| Customer | Acme Ltd |\n| Discount | 12% |");
  assert.equal(plain.get("customer_name")?.value, "Acme Ltd");
  assert.equal(plain.get("discount")?.value, 12);
});

test("two-column baselines: staggered prose is columns; a table with wrapped cells is not", () => {
  const item = (x: number, y: number, s: string, size = 10, bold = false): RawItem => ({ s, x, y, w: s.length * size * 0.5, size, bold });
  const prose = [item(72, 716, "The Subscription Term is twelve (12) months."), item(330, 716, "3. Payment", 11, true), item(72, 702, "This order form does not automatically"), item(330, 698, "Payment Terms: Net 30."), item(72, 688, "renew; renewal needs a new order form.")];
  assert.notEqual(findGutter(rowsOf(prose), 612), null);
  // Rows on one pitch, wrapped cells on either side: still a table.
  const table = [item(72, 700, "Platform subscription"), item(330, 700, "USD 1,000.00"), item(72, 688, "annual plan"), item(72, 676, "Support"), item(330, 676, "USD 200.00"), item(330, 664, "per year")];
  assert.equal(findGutter(rowsOf(table), 612), null);
  // An amount centred on a two-line description is off the grid but is not prose: still a table.
  const centred = [item(72, 700, "Platform subscription annual plan for"), item(72, 688, "all named users in the company"), item(330, 694, "USD 30,000.00"), item(72, 676, "Support and onboarding services"), item(330, 676, "USD 2,000.00"), item(72, 664, "Total"), item(330, 664, "USD 32,000.00")];
  assert.equal(findGutter(rowsOf(centred), 612), null);
});

test("worded payment terms after a 'Payment terms:' label, as written; never from a heading or late-fee line", async () => {
  for (const [line, want] of [["Payment Terms: Annual upfront.", "Annual upfront"], ["Payment terms: quarterly in advance", "quarterly in advance"], ["Payment Terms: Monthly in arrears.", "Monthly in arrears"]] as const) {
    const { get, doc } = await mdFields(`# Order Form\n\n## 3. Payment\n\n${line}\n\nLate payments accrue a fee of 1.5% per month.`);
    const f = get("payment_terms");
    assert.equal(f?.value, want, line);
    assert.equal(f?.confidence, "exact-label", line);
    assert.equal(f?.rule, "payment_terms.label_text", line);
    const [r] = verifyClaims(doc, [{ id: "p", field: "payment_terms", value: want, page: 1, quote: line }], schema);
    assert.equal(r?.pass, true, r?.reason);
    const [bad] = verifyClaims(doc, [{ id: "q", field: "payment_terms", value: "Net 30", page: 1, quote: line }], schema);
    assert.equal(bad?.pass, false);
  }
  // Net N still wins, and words that are not a payment schedule are not taken.
  assert.equal((await mdFields("Payment Terms: Net 30, invoiced annually in advance.")).get("payment_terms")?.value, "Net 30");
  assert.equal((await mdFields("Payment Terms: see the Master Agreement.")).get("payment_terms")?.status, "not found");
  assert.equal((await mdFields("## 3. Payment\n\nLate payments accrue a fee of 1.5% per month.")).get("payment_terms")?.status, "not found");
});

test("more currency codes and prefixed dollars keep the right currency", () => {
  assert.deepEqual(findMoney("List Price: PLN 129,129.88").map((m) => [m.value, m.currency]), [["129129.88", "PLN"]]);
  assert.deepEqual(findMoney("1 250,00 CZK and KRW 1,500,000").map((m) => [m.value, m.currency]), [["1250.00", "CZK"], ["1500000", "KRW"]]);
  assert.deepEqual(findMoney("CA$29,440.80; A$100.00; NZ$5.00; HK$7.00").map((m) => [m.value, m.currency]), [["29440.80", "CAD"], ["100.00", "AUD"], ["5.00", "NZD"], ["7.00", "HKD"]]);
  assert.deepEqual(findMoney("MX$338,333.33; R$10.00; SG$2.00; AUD 3.00").map((m) => [m.value, m.currency]), [["338333.33", "MXN"], ["10.00", "BRL"], ["2.00", "SGD"], ["3.00", "AUD"]]);
  assert.deepEqual(findMoney("₩2,000 and ₹3,500.00").map((m) => [m.value, m.currency]), [["2000", "KRW"], ["3500.00", "INR"]]);
  // Words and product names that look like codes are not currencies.
  assert.equal(findMoney("PHP 8.2 and ALL 3 users; TRY 14 DAYS FREE").length, 0);
});

test("a PLN order form in Markdown gives its prices", async () => {
  const { get } = await mdFields("# Order Form\n\nList Price: PLN 100,869.91\n\nNet Price: PLN 91,489.01\n\nAnnual Subscription Fee: PLN 91,489.01\n\nTotal Contract Value: PLN 91,489.01");
  assert.equal(get("list_price")?.value, "100869.91");
  assert.equal(get("list_price")?.currency, "PLN");
  assert.equal(get("net_price")?.value, "91489.01");
  assert.equal(get("arr")?.value, "91489.01");
  assert.equal(get("total_contract_value")?.value, "91489.01");
});
