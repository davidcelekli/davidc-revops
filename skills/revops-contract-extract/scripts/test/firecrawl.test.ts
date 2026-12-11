/** A saved Firecrawl parse/scrape response (per-page markdown) as input: pages cited, OCR values capped and flagged. */
import assert from "node:assert/strict";
import { test } from "node:test";
import { defaultSchemaUrl, loadSchema } from "../lib/fields.ts";
import { firecrawlResponse } from "../lib/fixtures.ts";
import { buildAll, DEFAULT_LIMITS, parseBytes } from "../lib/pipeline.ts";
import { renderReport } from "../lib/report.ts";
import { verifyClaims } from "../lib/verify_claims.ts";

const schema = loadSchema(defaultSchemaUrl());
const enc = (value: unknown): Uint8Array => new TextEncoder().encode(typeof value === "string" ? value : JSON.stringify(value));

test("pages come from pageNumber; values are flagged ocr_source and never above pattern confidence", async () => {
  const doc = await parseBytes("scan.json", enc(firecrawlResponse()), DEFAULT_LIMITS);
  assert.equal(doc.source.format, "firecrawl_json");
  assert.equal(doc.pages.length, 2);
  assert.equal(doc.title, "Order Form");
  const built = buildAll(doc, schema, "t");
  const found = built.fields.fields.filter((f) => f.status === "found");
  assert.ok(found.length >= 4);
  for (const f of found) {
    assert.notEqual(f.confidence, "exact-label", f.name);
    assert.ok(f.flags?.some((x) => x.startsWith("ocr_source")), f.name);
  }
  assert.equal(built.fields.fields.find((f) => f.name === "payment_terms")?.page, 2);
  const [r] = verifyClaims(doc, [{ id: "p", field: "payment_terms", value: "Net 45", page: 2, quote: "Payment terms: Net 45 from the invoice date." }], built.fields.schema);
  assert.equal(r?.pass, true, r?.reason);
  assert.match(renderReport(doc, built.tree, built.chunks, built.fields), /OCR/);
});

test("a bare Document (no envelope) is accepted, and missing page numbers are not assessed", async () => {
  const doc = await parseBytes("scan.json", enc({ pages: [{ pageNumber: 1, markdown: "Payment terms: Net 30" }, { pageNumber: 3, markdown: "Discount: 10%" }] }), DEFAULT_LIMITS);
  assert.equal(doc.status, "partial");
  assert.equal(doc.pages[1]?.status, "not_assessed");
  assert.match(doc.pages[1]?.reason ?? "", /not in the OCR response/);
  assert.equal(buildAll(doc, schema, "t").fields.fields.find((f) => f.name === "discount")?.page, 3);
});

test("JSON that is not a per-page Firecrawl response is refused with a reason", async () => {
  await assert.rejects(parseBytes("a.json", enc({ success: true, data: { markdown: "# x" } }), DEFAULT_LIMITS), /no per-page text.*pages: true/);
  await assert.rejects(parseBytes("a.json", enc({ hello: 1 }), DEFAULT_LIMITS), /not a Firecrawl/);
  await assert.rejects(parseBytes("a.json", enc("{not json"), DEFAULT_LIMITS), /not valid JSON/);
  await assert.rejects(parseBytes("a.json", enc({ pages: [{ pageNumber: 1, markdown: "a" }, { pageNumber: 1, markdown: "b" }] }), DEFAULT_LIMITS), /page 1 appears twice/);
  await assert.rejects(parseBytes("a.json", enc({ pages: [{ pageNumber: 0, markdown: "a" }] }), DEFAULT_LIMITS), /pageNumber/);
  await assert.rejects(parseBytes("a.json", enc({ pages: [{ pageNumber: 9, markdown: "a" }] }), { ...DEFAULT_LIMITS, maxPages: 5 }), /over the limit of 5/);
});
