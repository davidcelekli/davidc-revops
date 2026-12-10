import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { readQuote } from "./lib/inputs.ts";
import { makeDocument, price, sign, verify } from "./lib/pipeline.ts";
import { pdfStrings, readyQuote, SAMPLES, scratch, writeJson } from "./test_helpers.ts";

/** Approvals bound to the priced quote they saw (quote_hash) and to a date (expires_on): a stale one releases nothing. */

const LINES = [{ sku: "PLAT-CORE", quantity: "1", discount_percent: "25" }];
const APPROVAL = { year: "Year 1", sku: "PLAT-CORE", discount_percent: "25", by: "Finance lead" };

function runner() {
  const dir = scratch();
  let n = 0;
  return (quote: Record<string, unknown>, changes?: unknown) => {
    n += 1;
    const quotePath = writeJson(dir, `quote${n}.json`, quote);
    const changesPath = changes === undefined ? undefined : writeJson(dir, `changes${n}.json`, changes);
    const out = join(dir, `out${n}`);
    const result = price({ catalogue: join(SAMPLES, "products.csv"), rules: join(SAMPLES, "price_rules.csv"), quote: quotePath, ...(changesPath === undefined ? {} : { changes: changesPath }), out });
    return { result, out, report: readFileSync(join(out, "quote_report.md"), "utf8"), file: JSON.parse(readFileSync(join(out, "priced_quote.json"), "utf8")) as Record<string, unknown> };
  };
}

test("price.ts prints the quote's content hash, which does not depend on its approvals or signatories", () => {
  const run = runner();
  const first = run(readyQuote({ lines: LINES }));
  const hash = first.result["quote_hash"];
  assert.match(String(hash), /^[0-9a-f]{64}$/);
  assert.equal(first.file["quote_hash"], hash);
  assert.match(first.report, new RegExp(`Quote hash: \`${hash}\``));
  const approved = run(readyQuote({ lines: LINES, approved: [APPROVAL], signatories: [{ role: "client", name: "Other", email: "o@example.com" }] }));
  assert.equal(approved.result["quote_hash"], hash);
  const changed = run(readyQuote({ lines: [{ sku: "PLAT-CORE", quantity: "2", discount_percent: "25" }] }));
  assert.notEqual(changed.result["quote_hash"], hash);
});

test("an approval bound to the quote's hash releases it; the same approval after the quote changed is refused with the reason", () => {
  const run = runner();
  const hash = String(run(readyQuote({ lines: LINES }))["result"]["quote_hash"]);
  const bound = run(readyQuote({ lines: LINES, approved: [{ ...APPROVAL, at: "2026-12-01", quote_hash: hash }] }));
  assert.equal(bound.result["status"], "ready");
  assert.deepEqual(bound.result["approvals_refused"], []);
  assert.match(bound.report, /approved by Finance lead on 2026-12-01/);
  assert.doesNotMatch(bound.report, /approval not bound to this quote/);
  // The seat count moves; the discount on the approved line does not, so only the hash tells the approval is stale.
  const moved = run(readyQuote({ lines: LINES, approved: [{ ...APPROVAL, quote_hash: hash }] }), [{ action: "add_lines", lines: [{ sku: "SEAT", quantity: "5" }] }]);
  assert.equal(moved.result["status"], "needs_approval");
  const refused = moved.result["approvals_refused"] as { sku: string; by: string; reason: string }[];
  assert.equal(refused.length, 1);
  assert.equal(refused[0]!.by, "Finance lead");
  assert.match(refused[0]!.reason, /the priced quote changed since it was approved/);
  assert.match(moved.report, /the approval by Finance lead was refused: it was given for quote\\_hash [0-9a-f]{12}.*the priced quote changed since it was approved/);
  // The refused approval stays on the quote, so the record says what was tried.
  assert.equal((JSON.parse(readFileSync(join(moved.out, "quote.json"), "utf8")).approved as unknown[]).length, 1);
  assert.throws(() => makeDocument({ quote: join(moved.out, "priced_quote.json"), out: join(moved.out, "doc") }), (error: unknown) => {
    const details = (error as { details?: Record<string, unknown> }).details ?? {};
    return /refused/.test(String((error as Error).message)) && (details["approvals_refused"] as unknown[]).length === 1;
  });
});

test("an approval past its expires_on on the quote's start date is refused; on the day itself it holds", () => {
  const run = runner();
  const quote = (expires_on: string) => readyQuote({ lines: LINES, start_on: "2027-01-01", approved: [{ ...APPROVAL, at: "2026-11-20", expires_on }] });
  const expired = run(quote("2026-12-31"));
  assert.equal(expired.result["status"], "needs_approval");
  assert.match((expired.result["approvals_refused"] as { reason: string }[])[0]!.reason, /expired on 2026-12-31, before the quote's start date 2027-01-01/);
  assert.equal(run(quote("2027-01-01")).result["status"], "ready");
  // An expiry cannot be checked on an undated quote: refused, not assumed.
  const undated = run(readyQuote({ lines: LINES, start_on: null, approved: [{ ...APPROVAL, expires_on: "2030-01-01" }] }));
  assert.match((undated.result["approvals_refused"] as { reason: string }[])[0]!.reason, /no start date/);
});

test("an approval without the new fields still releases the quote, and the report says it is not bound", () => {
  const run = runner();
  const plain = run(readyQuote({ lines: LINES, approved: [APPROVAL] }));
  assert.equal(plain.result["status"], "ready");
  assert.match(plain.report, /approved by Finance lead \(approval not bound to this quote: it names no quote_hash\)/);
  // quote.json keeps the entry as given: no new key appears on an old approval.
  assert.deepEqual(JSON.parse(readFileSync(join(plain.out, "quote.json"), "utf8")).approved, [APPROVAL]);
});

test("the new approval fields are read and checked", () => {
  const base = readyQuote({ lines: LINES });
  const read = (one: Record<string, unknown>) => readQuote({ ...base, approved: [one] }).approved[0];
  assert.deepEqual(read({ ...APPROVAL, at: "2026-12-01", expires_on: "2027-01-31", quote_hash: "A".repeat(64) }), { ...APPROVAL, at: "2026-12-01", expires_on: "2027-01-31", quote_hash: "a".repeat(64) });
  assert.throws(() => read({ ...APPROVAL, quote_hash: "abc" }), /quote_hash/);
  assert.throws(() => read({ ...APPROVAL, at: "2027-02-01", expires_on: "2027-01-01" }), /expires_on.*before/);
  assert.throws(() => read({ ...APPROVAL, at: "yesterday" }), /at/);
});

test("the audit's created event and the signing certificate name who approved which discount, and when", () => {
  const run = runner();
  const hash = String(run(readyQuote({ lines: LINES }))["result"]["quote_hash"]);
  const bound = run(readyQuote({ lines: LINES, approved: [{ ...APPROVAL, at: "2026-12-01", quote_hash: hash }] }));
  const doc = join(bound.out, "doc");
  makeDocument({ quote: join(bound.out, "priced_quote.json"), out: doc });
  const created = JSON.parse(readFileSync(join(doc, "audit.json"), "utf8")).events[0];
  assert.deepEqual(created.approvals, [{ year: "Year 1", sku: "PLAT-CORE", discount_percent: "25", by: "Finance lead", at: "2026-12-01", quote_hash: hash }]);
  const signed = join(bound.out, "signed");
  sign({ document: doc, role: "client", name: "Casey Client", email: "casey@example.com", now: "2027-01-02T09:00:00Z", out: signed });
  sign({ document: doc, role: "provider", name: "Pat Provider", email: "pat@example.org", now: "2027-01-02T10:00:00Z", out: signed });
  assert.equal(verify({ signed })["ok"], true);
  const text = pdfStrings(readFileSync(join(signed, "signed.pdf"))).join(" ");
  assert.match(text, /Discount approvals/);
  assert.match(text, /Finance lead/);
});

test("a document from a quote with no approvals keeps the created event as before (no approvals key)", () => {
  const run = runner();
  const plain = run(readyQuote());
  const doc = join(plain.out, "doc");
  makeDocument({ quote: join(plain.out, "priced_quote.json"), out: doc });
  assert.equal("approvals" in JSON.parse(readFileSync(join(doc, "audit.json"), "utf8")).events[0], false);
});
