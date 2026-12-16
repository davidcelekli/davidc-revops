/**
 * Terms written the way real paper writes them (no label, changed "from X to Y", right-aligned amounts), and
 * amendments: the value in the original stays the field's value, the amended one sits beside it and is never lost.
 */
import assert from "node:assert/strict";
import { test } from "node:test";
import type { FieldResult } from "../lib/fields.ts";
import { defaultSchemaUrl, extractFields, loadSchema } from "../lib/fields.ts";
import { layoutPages, protoPage } from "../lib/layout.ts";
import type { RawItem } from "../lib/pdf_read.ts";
import { DEFAULT_LIMITS, parseBytes } from "../lib/pipeline.ts";
import { buildChunks } from "../lib/chunk.ts";
import { renderReport } from "../lib/report.ts";
import { buildTree } from "../lib/tree.ts";
import { findPaymentTerms, findText } from "../lib/values.ts";
import { verifyClaims } from "../lib/verify_claims.ts";

const schema = loadSchema(defaultSchemaUrl());

async function fieldsOf(markdown: string) {
  const doc = await parseBytes("t.md", new TextEncoder().encode(markdown), DEFAULT_LIMITS);
  const out = extractFields(doc, schema, "default");
  return { get: (name: string): FieldResult | undefined => out.fields.find((f) => f.name === name), doc, out };
}

// ---------------------------------------------------------------- terms with no label

test("notice written as a renewal sentence, with no 'non-renewal' label", async () => {
  for (const [text, value, unit] of [
    ["It then renews automatically for successive one-year terms unless a party gives the other written notice at least 90 days before the term ends.", 90, "days"],
    ["This Order renews for successive 12-month terms unless either party gives sixty (60) days' prior written notice.", 60, "days"],
    ["The term will automatically renew at the then-current fees unless Customer notifies Provider no less than three (3) months prior to the renewal date.", 3, "months"],
    ["Either party may elect not to renew by providing written notice thirty (30) days before expiration.", 30, "days"],
  ] as const) {
    const f = (await fieldsOf(`ORDER FORM\n\n${text}\n`)).get("notice_period");
    assert.deepEqual([f?.value, f?.unit, f?.confidence], [value, unit, "pattern"], text);
    assert.equal(f?.conflicts, undefined, text);
  }
});

test("other notices are never read as the renewal notice", async () => {
  for (const text of [
    "Customer may terminate for convenience after month 12 on sixty days' written notice, with a pro rata refund.",
    "Provider will give written notice of price changes at least 60 days before the renewal date.",
    "This order renews unless Provider gives notice of a price increase at least 60 days before renewal.",
    "The agreement does not renew automatically. The parties will meet 120 days before the End Date to discuss renewal.",
    "Either party may terminate for material breach unless cured within 30 days of written notice.",
  ]) {
    const f = (await fieldsOf(`ORDER FORM\n\n${text}\n`)).get("notice_period");
    assert.equal(f?.status, "not found", `${text} -> ${JSON.stringify(f?.value)}`);
  }
});

test("a cap worded 'may increase the fees by no more than' is found, and an index-linked one is weak", async () => {
  const plain = (await fieldsOf("ORDER FORM\n\nOn each renewal, Provider may increase the fees by no more than 5%.\n")).get("price_uplift_cap");
  assert.deepEqual([plain?.value, plain?.flags], [5, undefined]);
  const cpi = (await fieldsOf("ORDER FORM\n\nOn each renewal, Provider may increase the fees by no more than the greater of 4% and the change in CPI.\n")).get("price_uplift_cap");
  assert.deepEqual([cpi?.value, cpi?.confidence], [4, "weak"]);
  assert.match(String(cpi?.flags), /index_linked/);
});

test("payment within N days of invoice or receipt reads as Net N; refunds, disputes and late fees do not", () => {
  const read = (t: string) => findPaymentTerms(t).map((m) => m.value);
  assert.deepEqual(read("Invoices are issued annually in advance and are payable within forty-five days of receipt."), ["Net 45"]);
  assert.deepEqual(read("Customer shall pay each invoice within thirty (30) days after the invoice date."), ["Net 30"]);
  assert.deepEqual(read("All amounts are due within 60 days of the date of the invoice."), ["Net 60"]);
  assert.deepEqual(read("Provider will pay the refund within 30 days of receipt of the request."), []);
  assert.deepEqual(read("Customer must dispute an invoice it has not paid within 15 days of receipt."), []);
  assert.deepEqual(read("Invoices are payable within 10 business days of receipt."), []);
  assert.deepEqual(read("Delivery is made within 30 days of receipt of the order."), []);
});

test("a name stops at the next label on the line", () => {
  assert.equal(findText("Larkmoor Systems Inc. Provider: Fernway Software Ltd.")[0]?.value, "Larkmoor Systems Inc.");
  assert.equal(findText("Northwind Analytics Ltd")[0]?.value, "Northwind Analytics Ltd");
  assert.equal(findText("Provider Group Holdings")[0]?.value, "Provider Group Holdings");
});

test("a partial rollover is read, and flagged as partial", async () => {
  const f = (await fieldsOf("ORDER FORM\n\nUp to 20% of unused commitment carries into the next contract year; the rest expires.\n")).get("unused_commitment_rollover");
  assert.equal(f?.value, true);
  assert.match(String(f?.flags), /partial: .*20%/);
  const all = (await fieldsOf("ORDER FORM\n\nUnused credits roll over to the next contract year.\n")).get("unused_commitment_rollover");
  assert.equal(all?.flags, undefined);
});

// ---------------------------------------------------------------- table columns

test("right-aligned amounts go to the column they line up with", () => {
  const item = (x: number, y: number, s: string): RawItem => ({ s, x, y, w: s.length * 5, size: 10, bold: false });
  const right = (edge: number, y: number, s: string): RawItem => item(edge - s.length * 5, y, s);
  const rows: RawItem[] = [item(72, 700, "Product"), right(300, 700, "List"), right(400, 700, "Discount"), right(520, 700, "Net")];
  [["Core", "$60,000", "10%", "$54,000"], ["Total", "$72,000", "", "$66,000"]].forEach((r, i) => {
    const y = 680 - i * 16;
    rows.push(item(72, y, r[0] as string));
    [300, 400, 520].forEach((edge, k) => { if (r[k + 1] !== "") rows.push(right(edge, y, r[k + 1] as string)); });
  });
  const { pages } = layoutPages([protoPage({ n: 1, width: 612, height: 792, items: rows, images: 0 })]);
  assert.deepEqual(pages[0]?.lines.map((l) => l.cells?.map((c) => c.col)), [[0, 1, 2, 3], [0, 1, 2, 3], [0, 1, 3]]);
});

// ---------------------------------------------------------------- amendments

const AMENDED = [
  "# Order Form OF-118",
  "Start date: 01 January 2026. Subscription term: 24 months.",
  "Payment terms: Net 30. Non-renewal notice: 30 days. Annual uplift shall not exceed 7%.",
  "# Amendment No. 1 to Order Form OF-118",
  "Effective 1 July 2026, the parties agree:",
  "1. Section 3 (Payment terms) is deleted and replaced with: Payment terms: Net 60.",
  "2. The subscription term is extended to 36 months from the original start date.",
  "3. The notice period for non-renewal is changed from 30 days to 90 days.",
  "4. The cap on annual uplift is reduced from 7% to 3%.",
].join("\n\n");

test("an amendment's values sit beside the original's, with its title and effective date", async () => {
  const { get, out } = await fieldsOf(AMENDED);
  for (const [name, was, now] of [["payment_terms", "Net 30", "Net 60"], ["term_length", 24, 36], ["notice_period", 30, 90], ["price_uplift_cap", 7, 3]] as const) {
    const f = get(name);
    assert.equal(f?.value, was, `${name}: the original stays the value`);
    assert.equal(f?.amended?.value, now, name);
    assert.equal(f?.amended?.effective, "2026-07-01", name);
    assert.match(f?.amended?.amendment ?? "", /Amendment No\. 1/, name);
    assert.ok(f?.conflicts?.some((c) => c.value === now), `${name}: also listed as a conflict`);
    assert.match(String(f?.flags), /amended: /, name);
  }
  assert.equal(get("start_date")?.amended, undefined);
  const derived = Object.fromEntries(out.derived.map((d) => [d.name, d]));
  // The plain names keep the original terms; other skills read them, and nothing here says the amendment is signed.
  assert.equal(derived["end_date"]?.value, "2027-12-31");
  assert.match(derived["end_date"]?.method ?? "", /original terms/);
  assert.equal(derived["notice_deadline"]?.value, "2027-12-01");
  assert.equal(derived["end_date_as_amended"]?.value, "2028-12-31");
  assert.equal(derived["notice_deadline_as_amended"]?.value, "2028-10-02");
  assert.match(derived["notice_deadline_as_amended"]?.method ?? "", /if it is signed/);
});

test("the amendment's own effective date is not a new start date", async () => {
  const { get } = await fieldsOf("# Order Form\n\nStart date: 1 January 2026\n\n# Amendment No. 1\n\nEffective Date: 1 July 2026\n\nPayment terms: Net 60\n");
  assert.equal(get("start_date")?.value, "2026-01-01");
  assert.equal(get("start_date")?.amended, undefined);
  assert.equal(get("start_date")?.conflicts, undefined);
});

test("a file that is only an amendment keeps its dates and compares nothing", async () => {
  const { get } = await fieldsOf("# Amendment No. 1 to Order Form OF-118\n\nEffective Date: 1 July 2026\n\nNotice period: 90 days\n");
  assert.equal(get("start_date")?.value, "2026-07-01");
  assert.equal(get("notice_period")?.value, 90);
  assert.equal(get("notice_period")?.amended, undefined);
});

test("the report shows original and amended values side by side", async () => {
  const { doc, out } = await fieldsOf(AMENDED);
  const tree = buildTree(doc);
  const report = renderReport(doc, tree, buildChunks(doc, tree, 400), out);
  assert.match(report, /## Changed by an amendment/);
  assert.match(report, /\| notice_period \| 30 days \(page 1\) \| \*\*90 days\*\* \(page 1\) \| 2026-07-01 \|/);
});

test("the latest amendment wins by effective date, in any file order", async () => {
  const base = "# Order Form\n\nNotice period: 30 days\n";
  const one = "# Amendment No. 1\n\nEffective 1 March 2026. Notice period: 60 days\n";
  const two = "# Amendment No. 2\n\nEffective 1 July 2026. Notice period: 90 days\n";
  for (const text of [[base, one, two], [base, two, one]]) {
    const f = (await fieldsOf(text.join("\n"))).get("notice_period");
    assert.equal(f?.amended?.value, 90);
    assert.match(f?.amended?.amendment ?? "", /No\. 2/);
  }
});

test("an added amount, or two readings in one amendment, is left for a person", async () => {
  const added = (await fieldsOf("# Order Form\n\nTotal Contract Value: $100,000.00\n\n# Amendment No. 1\n\nTotal Contract Value: $20,000.00\n")).get("total_contract_value");
  assert.equal(added?.amended, undefined);
  assert.match(String(added?.flags), /amendment_unclear/);
  const restated = (await fieldsOf("# Order Form\n\nTotal Contract Value: $100,000.00\n\n# Amendment No. 1\n\nThe total contract value is increased from $100,000.00 to $120,000.00.\n")).get("total_contract_value");
  assert.equal(restated?.amended?.value, "120000.00");
  // "From" in an earlier sentence is not the old side of a change.
  const far = (await fieldsOf("# Order Form\n\nTotal Contract Value: $100,000.00\n\n# Amendment No. 1\n\nThe scope changed from the first order. In addition to that, Total Contract Value: $20,000.00\n")).get("total_contract_value");
  assert.equal(far?.amended, undefined);
  const two = (await fieldsOf("# Order Form\n\nNotice period: 30 days\n\n# Amendment No. 1\n\nNotice period: 60 days\n\nNotice period: 90 days\n")).get("notice_period");
  assert.equal(two?.amended, undefined);
  assert.match(String(two?.flags), /amendment_unclear/);
});

test("a clause about amendments, or a mention of one, does not start an amendment", async () => {
  const { get } = await fieldsOf("# Order Form\n\nNotice period: 30 days\n\n12. Amendments. This Order may be amended only in writing.\n\nAmendment of this Order needs both signatures.\n\nNotice period: 60 days\n");
  assert.equal(get("notice_period")?.amended, undefined);
  assert.deepEqual(get("notice_period")?.conflicts?.map((c) => c.value), [60]);
});

test("a term the amendment restates unchanged is not reported as amended", async () => {
  const { get } = await fieldsOf("# Order Form\n\nNotice period: 30 days\n\n# Amendment No. 1\n\nNotice period: 30 days\n");
  assert.equal(get("notice_period")?.amended, undefined);
  assert.equal(get("notice_period")?.flags, undefined);
});

test("verify: the old side of 'from X to Y' is not a stated value, even when the quote is cropped", async () => {
  const { doc } = await fieldsOf(AMENDED);
  const claim = (id: string, value: number, quote: string) => ({ id, field: "notice_period", value, page: 1, quote });
  const results = verifyClaims(doc, [
    claim("new", 90, "notice period for non-renewal is changed from 30 days to 90 days"),
    claim("old", 30, "notice period for non-renewal is changed from 30 days to 90 days"),
    claim("cropped", 30, "notice period for non-renewal is changed from 30 days"),
    claim("original", 30, "Non-renewal notice: 30 days"),
  ], schema);
  assert.deepEqual(results.map((r) => [r.id, r.pass]), [["new", true], ["old", false], ["cropped", false], ["original", true]]);
  assert.match(results[1]?.reason ?? "", /replaced/);
});
