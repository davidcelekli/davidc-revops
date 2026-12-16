import assert from "node:assert/strict";
import { test } from "node:test";
import { buildIndex, idf, MIN_RATIO, searchIndex, tokenize } from "../lib/bm25.ts";
import type { Chunk } from "../lib/model.ts";

const chunk = (id: string, text: string, path: string[] = []): Chunk => ({ id, page: 1, start: 0, end: text.length, doc_start: 0, doc_end: text.length, kind: "text", node_id: "n0001", node_path: path, tokens: 1, text });

test("tokenizer keeps amounts, percentages and ISO dates", () => {
  const t = tokenize("Fee $56,000.00, uplift 5%, starts 2026-04-01; non-renewal notice");
  for (const want of ["usd", "56000.00", "56000", "5", "5%", "2026-04-01", "non-renewal", "renew", "notic"]) assert.ok(t.includes(want), want);
});

test("BM25 ranks the chunk with the terms, and lists matched terms", () => {
  const index = buildIndex([
    chunk("c1", "Payment terms: Net 45 from the invoice date.", ["3. Payment"]),
    chunk("c2", "The Subscription Term is thirty-six (36) months.", ["2. Term"]),
    chunk("c3", "Signed for Northwind by Dana Whitfield."),
  ]);
  const out = searchIndex(index, "payment terms net 45", 3);
  assert.equal(out.abstained, false);
  assert.equal(out.scored[0]?.id, "c1");
  assert.ok((out.scored[0]?.matched ?? []).includes("45"));
  assert.ok(out.best_ratio <= 1 && out.best_ratio > MIN_RATIO);
});

test("abstains when the query's terms are not in the document", () => {
  const index = buildIndex([chunk("c1", "Payment terms: Net 45."), chunk("c2", "Term is 36 months.")]);
  const out = searchIndex(index, "indemnification liability cap", 5);
  assert.equal(out.abstained, true);
  assert.equal(searchIndex(index, "the and of", 5).abstained, true, "stop words only");
});

// Hand-computed BM25 (k1 1.2, b 0.75, idf ln(1 + (N - df + 0.5) / (df + 0.5))), so a changed constant fails.
test("BM25 score, idf and bound equal the hand-computed values", () => {
  const index = buildIndex([chunk("a", "renewal renewal fee"), chunk("b", "fee schedule"), chunk("c", "payment schedule net terms invoice")]);
  // N 3; df(renew) 1, df(fee) 2. Lengths 3, 2, 5 tokens: avgdl 10/3.
  const len = (id: string): number => index.docs.find((d) => d.id === id)?.len ?? 0;
  assert.deepEqual([len("a"), len("b"), len("c")], [3, 2, 5]);
  const idfRenew = Math.log(1 + (3 - 1 + 0.5) / (1 + 0.5));
  const idfFee = Math.log(1 + (3 - 2 + 0.5) / (2 + 0.5));
  assert.ok(Math.abs(idf(index, "renew") - idfRenew) < 1e-12);
  assert.ok(Math.abs(idf(index, "fee") - idfFee) < 1e-12);
  const term = (idfT: number, f: number, dl: number): number => (idfT * f * 2.2) / (f + 1.2 * (1 - 0.75 + (0.75 * dl) / (10 / 3)));
  const out = searchIndex(index, "renewal fee", 3);
  assert.ok(Math.abs(out.max_possible - (idfRenew + idfFee) * 2.2) < 1e-12, "bound is sum of idf * (k1 + 1)");
  const a = out.scored.find((s) => s.id === "a");
  const b = out.scored.find((s) => s.id === "b");
  assert.ok(Math.abs((a?.score ?? 0) - (term(idfRenew, 2, 3) + term(idfFee, 1, 3))) < 1e-12);
  assert.ok(Math.abs((b?.score ?? 0) - term(idfFee, 1, 2)) < 1e-12, "length normalisation uses b");
  assert.deepEqual(out.scored.map((s) => s.id), ["a", "b"], "highest score first");
});

test("absent extra query terms do not cause abstention; the bound covers present terms only", () => {
  const index = buildIndex([chunk("c1", "Payment terms: Net 45 from the invoice date."), chunk("c2", "The Subscription Term is thirty-six (36) months.")]);
  const out = searchIndex(index, "payment terms net 45 indemnification escrow arbitration", 3);
  assert.deepEqual(out.missing_terms, tokenize("indemnification escrow arbitration"));
  assert.equal(out.abstained, false);
  assert.equal(out.scored[0]?.id, "c1");
});

test("abstains when the best score is below the bound ratio", () => {
  // One hit in a chunk about 8 times the average length: 1 / (1 + 1.2 * (0.25 + 0.75 * 8.2)) is about 0.115 of the
  // bound, under the 0.2 threshold. Without length normalisation it would be 1 / 2.2, about 0.45.
  const long = Array.from({ length: 60 }, (_, i) => `word${i}`).join(" ");
  const shorts = Array.from({ length: 10 }, (_, i) => chunk(`s${i}`, `fee note${i}`));
  const index = buildIndex([chunk("x", `${long} renewal`), ...shorts]);
  const weak = searchIndex(index, "renewal", 3);
  assert.ok(weak.best_ratio < MIN_RATIO && weak.best_ratio > 0.1, `ratio ${weak.best_ratio}`);
  assert.equal(weak.abstained, true);
  const strong = searchIndex(index, "fee", 3);
  assert.ok(strong.best_ratio > MIN_RATIO);
  assert.equal(strong.abstained, false);
});

test("a query for exclusivity finds a clause that says exclusive, and the other way round", () => {
  assert.deepEqual(tokenize("exclusivity"), tokenize("exclusive"));
  assert.notDeepEqual(tokenize("university"), tokenize("universe"));
});
