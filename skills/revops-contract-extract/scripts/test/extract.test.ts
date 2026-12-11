/** Extractor paths not covered by the sample documents: negation, conflicts, table rows, next line, value before label. */
import assert from "node:assert/strict";
import { test } from "node:test";
import type { FieldResult } from "../lib/fields.ts";
import { defaultSchemaUrl, extractFields, loadSchema } from "../lib/fields.ts";
import { DEFAULT_LIMITS, parseBytes } from "../lib/pipeline.ts";
import { verifyClaims } from "../lib/verify_claims.ts";

const schema = loadSchema(defaultSchemaUrl());

async function fieldsOf(markdown: string): Promise<{ get: (name: string) => FieldResult | undefined; doc: Awaited<ReturnType<typeof parseBytes>> }> {
  const doc = await parseBytes("t.md", new TextEncoder().encode(markdown), DEFAULT_LIMITS);
  const fields = extractFields(doc, schema, "default").fields;
  return { get: (name) => fields.find((f) => f.name === name), doc };
}

test("negated renewal phrases read as no, and verify refuses a 'yes' claim on them", async () => {
  for (const sentence of ["This Order Form does not renew automatically.", "The term shall not renew automatically at its end.", "It won't automatically renew.", "This agreement will not automatically renew."]) {
    const { get, doc } = await fieldsOf(sentence);
    const f = get("auto_renewal");
    assert.equal(f?.value, false, sentence);
    assert.ok(!(f?.conflicts ?? []).some((c) => c.value === true), `${sentence}: no 'yes' conflict`);
    const [r] = verifyClaims(doc, [{ id: "x", field: "auto_renewal", value: true, page: 1, quote: sentence }], schema);
    assert.equal(r?.pass, false, sentence);
  }
  const { get } = await fieldsOf("Unless either party objects, this Order Form will automatically renew.");
  assert.equal(get("auto_renewal")?.value, true);
});

test("two different values for one field are both reported", async () => {
  const { get } = await fieldsOf("Payment terms: Net 45\n\nAmendment 1. Payment terms: Net 60");
  const f = get("payment_terms");
  assert.equal(f?.value, "Net 45");
  assert.deepEqual(f?.conflicts?.map((c) => c.value), ["Net 60"]);
});

test("label in a table row; label at a line end with the value on the next line; value before its label", async () => {
  const { get } = await fieldsOf("| Item | Value |\n|---|---|\n| Discount | 12% |\n| Payment terms | Net 30 |\n\nSubscription Term:\n\n24 months\n\nCustomer must give sixty (60) days notice of non-renewal.");
  assert.equal(get("discount")?.rule, "discount.table_row");
  assert.equal(get("discount")?.value, 12);
  assert.equal(get("payment_terms")?.rule, "payment_terms.table_row");
  assert.equal(get("term_length")?.rule, "term_length.next_line");
  assert.equal(get("term_length")?.confidence, "weak");
  assert.equal(get("notice_period")?.rule, "notice_period.label_sentence_before");
  assert.equal(get("notice_period")?.value, 60);
});

test("a table with several rows and no Total row gives 'not found' and says why", async () => {
  const { get } = await fieldsOf("| Product | Net Price |\n|---|---|\n| A | $1,000.00 |\n| B | $2,000.00 |");
  const f = get("net_price");
  assert.equal(f?.status, "not found");
  assert.match(f?.note ?? "", /no Total row/);
});
