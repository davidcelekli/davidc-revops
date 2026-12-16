import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { makeDocument, price } from "./lib/pipeline.ts";
import { legalEntry, readyQuote, SAMPLES, scratch, writeJson, writeText } from "./test_helpers.ts";

/**
 * The wiki-backed fixes, and the four definitions shared with revops-deal-desk: a discount at a limit stays in its
 * tier; uplift never absorbs discount; special terms and custom lines need a recorded approval; usage lines carry
 * their overage rate and what happens to unused commitment.
 */

type Pending = { year: string; sku: string; discount_percent: string; basis: string; approver?: string };

function runner(rules = join(SAMPLES, "price_rules.csv")) {
  const dir = scratch();
  let n = 0;
  // With legal, the wording a special term brings is approved too: these tests are about the commercial side.
  const once = (quote: Record<string, unknown>) => {
    n += 1;
    const out = join(dir, `out${n}`);
    const result = price({ catalogue: join(SAMPLES, "products.csv"), rules, quote: writeJson(dir, `quote${n}.json`, quote), out });
    return { result, out, pending: result["approvals_pending"] as Pending[], report: readFileSync(join(out, "quote_report.md"), "utf8") };
  };
  return (quote: Record<string, unknown>, legal = false) => {
    const first = once(quote);
    return legal ? once({ ...quote, approved: [...((quote["approved"] ?? []) as unknown[]), legalEntry(first.pending)] }) : first;
  };
}

test("a special term waits for approval, and the document is refused until it is approved", () => {
  const run = runner();
  const term = { heading: "Most favoured customer", text: "The customer gets any lower price offered to a similar customer." };
  const first = run(readyQuote({ special_terms: [term] }));
  assert.equal(first.result["status"], "needs_approval");
  // Its text is wording as well, so legal is asked beside the deal desk.
  assert.deepEqual(first.pending.map((one) => one.basis), ["special_term", "legal_wording"]);
  const need = first.pending[0]!;
  assert.equal(need.basis, "special_term");
  assert.match(need.sku, /^special_term:[0-9a-f]{12}$/);
  assert.match(first.report, /special term/i);
  assert.throws(() => makeDocument({ quote: join(first.out, "priced_quote.json"), out: join(first.out, "doc") }), /refused/);
  const approved = run(readyQuote({ special_terms: [term], approved: [{ year: need.year, sku: need.sku, discount_percent: need.discount_percent, by: "Deal desk" }] }), true);
  assert.equal(approved.result["status"], "ready");
  // The approval is for that text: a changed term waits again.
  const changed = run(readyQuote({ special_terms: [{ ...term, text: `${term.text} For three years.` }], approved: [{ year: need.year, sku: need.sku, discount_percent: need.discount_percent, by: "Deal desk" }] }));
  assert.equal(changed.result["status"], "needs_approval");
});

test("a custom (non-catalogue) line waits for approval when discount limits exist", () => {
  const run = runner();
  const line = { sku: "CUSTOM-FEED", description: "Custom data feed, weekly", quantity: "1", unit_price: "12000" };
  const first = run(readyQuote({ lines: [{ sku: "PLAT-CORE", quantity: "1" }, line] }));
  assert.equal(first.result["status"], "needs_approval");
  const need = first.pending.find((one) => one.basis === "custom_line")!;
  assert.ok(need, JSON.stringify(first.pending));
  assert.equal(need.sku, "CUSTOM-FEED");
  assert.match(first.report, /feasibility/);
  const approved = run(readyQuote({ lines: [{ sku: "PLAT-CORE", quantity: "1" }, line], approved: [{ year: need.year, sku: need.sku, discount_percent: need.discount_percent, by: "Deal desk", terms_hash: need.terms_hash }] }));
  assert.equal(approved.result["status"], "ready");
});

test("a discount exactly at the limit needs no approval; just above it does (shared with revops-deal-desk)", () => {
  const run = runner();
  assert.equal(run(readyQuote({ lines: [{ sku: "PLAT-CORE", quantity: "1", discount_percent: "20" }] })).result["status"], "ready");
  assert.equal(run(readyQuote({ lines: [{ sku: "PLAT-CORE", quantity: "1", discount_percent: "20.01" }] })).result["status"], "needs_approval");
});

test("uplift never absorbs discount: a year-1 price carried into year 2 is measured against the uplifted list", () => {
  const run = runner();
  // 288 is 20% off 360 (at the limit); the 7% uplift makes year 2's list 385.20, so 288 there is 25.23% off.
  const quote = readyQuote({
    term_months: 24,
    lines: undefined,
    years: [
      { key: "year_1", label: "Year 1", lines: [{ sku: "SEAT", quantity: "20", unit_price: "288" }] },
      { key: "year_2", label: "Year 2", lines: [{ sku: "SEAT", quantity: "20", unit_price: "288" }] },
    ],
  });
  delete (quote as Record<string, unknown>)["lines"];
  const priced = run(quote);
  assert.deepEqual(priced.pending.map((one) => one.year), ["Year 2"]);
  assert.equal(priced.pending[0]!.basis, "net_vs_list");
  assert.match(priced.pending[0]!.discount_percent, /^25\.23/);
});

function tieredRules(): string {
  const dir = scratch();
  const base = readFileSync(join(SAMPLES, "price_rules.csv"), "utf8").split("\n").filter((row) => !row.startsWith("Rep discount limit"));
  base.push(`Rep discount limit,discount_limit,,,0,true,,,"{""max_percent"": ""20"", ""approvers"": [{""up_to"": ""30"", ""approver"": ""VP Sales""}, {""up_to"": ""100"", ""approver"": ""CFO""}]}"`);
  return writeText(dir, "rules.csv", `${base.filter(Boolean).join("\n")}\n`);
}

test("approver tiers: the approval names who must approve, and an approver ranked too low releases nothing", () => {
  const run = runner(tieredRules());
  const lines = [{ sku: "PLAT-CORE", quantity: "1", discount_percent: "25" }];
  const first = run(readyQuote({ lines }));
  assert.equal(first.pending[0]!.approver, "VP Sales");
  assert.match(first.report, /VP Sales/);
  const approval = { year: "Year 1", sku: "PLAT-CORE", discount_percent: "25" };
  const low = run(readyQuote({ lines, approved: [{ ...approval, by: "Sam Lee", role: "Sales Manager" }] }));
  assert.equal(low.result["status"], "needs_approval");
  const refused = low.result["approvals_refused"] as { reason: string }[];
  assert.match(refused[0]!.reason, /needs VP Sales/);
  const unknown = run(readyQuote({ lines, approved: [{ ...approval, by: "Sam Lee" }] }));
  assert.equal(unknown.result["status"], "needs_approval");
  assert.match((unknown.result["approvals_refused"] as { reason: string }[])[0]!.reason, /not recognised/);
  assert.equal(run(readyQuote({ lines, approved: [{ ...approval, by: "Ana Ruiz", role: "VP Sales" }] })).result["status"], "ready");
  assert.equal(run(readyQuote({ lines, approved: [{ ...approval, by: "Ana Ruiz (CFO)" }] })).result["status"], "ready");
  // At exactly 30% the VP tier still applies; above it the CFO is needed.
  assert.equal(run(readyQuote({ lines: [{ sku: "PLAT-CORE", quantity: "1", discount_percent: "30" }] })).pending[0]!.approver, "VP Sales");
  const deep = [{ sku: "PLAT-CORE", quantity: "1", discount_percent: "35" }];
  assert.equal(run(readyQuote({ lines: deep, approved: [{ year: "Year 1", sku: "PLAT-CORE", discount_percent: "35", by: "Ana Ruiz", role: "VP Sales" }] })).result["status"], "needs_approval");
});

test("a usage line needs its overage rate and what happens to unused commitment before the document", () => {
  const run = runner();
  const usage = { sku: "API-CALLS", quantity: "1000000" };
  const bare = run(readyQuote({ lines: [{ sku: "PLAT-CORE", quantity: "1" }, usage] }));
  assert.equal(bare.result["status"], "missing_values");
  const missing = (bare.result["missing_values"] as string[]).join(" | ");
  assert.match(missing, /API-CALLS.*overage_unit_price/);
  assert.match(missing, /API-CALLS.*unused_commitment/);
  const full = run(readyQuote({ lines: [{ sku: "PLAT-CORE", quantity: "1" }, { ...usage, overage_unit_price: "0.003", unused_commitment: "expires at the end of each year" }] }));
  assert.equal(full.result["status"], "ready");
  const doc = makeDocument({ quote: join(full.out, "priced_quote.json"), out: join(full.out, "doc") });
  assert.ok(doc);
  const md = readFileSync(join(full.out, "doc", "document.md"), "utf8");
  assert.match(md, /0\.003/);
  assert.match(md, /expires at the end of each year/);
});

test("uplift never absorbs discount on a usage line either", () => {
  const run = runner();
  const line = (price: string) => ({ sku: "API-CALLS", quantity: "1000000", unit_price: price, overage_unit_price: "0.003", unused_commitment: "expires" });
  const products = readFileSync(join(SAMPLES, "products.csv"), "utf8");
  const list = Number(products.split("\n").find((row) => row.startsWith("API-CALLS,"))!.split(",").find((cell, index, all) => index > 3 && /^[0-9.]+$/.test(cell) && all)!);
  const price = String(list * 0.8);
  const quote = readyQuote({ term_months: 24, lines: undefined, years: [
    { key: "year_1", label: "Year 1", lines: [{ sku: "PLAT-CORE", quantity: "1" }, line(price)] },
    { key: "year_2", label: "Year 2", lines: [{ sku: "PLAT-CORE", quantity: "1" }, line(price)] },
  ] });
  delete (quote as Record<string, unknown>)["lines"];
  const priced = run(quote);
  assert.deepEqual(priced.pending.filter((one) => one.sku === "API-CALLS").map((one) => one.year), ["Year 2"], JSON.stringify(priced.pending));
});

test("a limit naming an approver title with no rank keeps the limit and refuses every approval (fails closed)", () => {
  const dir = scratch();
  const base = readFileSync(join(SAMPLES, "price_rules.csv"), "utf8").split("\n").filter((row) => !row.startsWith("Rep discount limit"));
  base.push(`Rep discount limit,discount_limit,,,0,true,,,"{""max_percent"": ""20"", ""approvers"": [{""up_to"": ""100"", ""approver"": ""RVP""}]}"`);
  const rules = writeText(dir, "rules.csv", `${base.filter(Boolean).join("\n")}\n`);
  const result = runner(rules)(readyQuote({ lines: [{ sku: "PLAT-CORE", quantity: "1", discount_percent: "25" }], approved: [{ year: "Year 1", sku: "PLAT-CORE", discount_percent: "25", by: "Anyone" }] })).result;
  assert.equal(result["status"], "needs_approval");
  assert.match((result["approvals_refused"] as { reason: string }[])[0]!.reason, /"RVP", which has no rank/);
});

test("the renewal uplift is a structured field with its own clause, not a special term, and is in the quote hash", () => {
  const run = runner();
  const plain = run(readyQuote());
  const uplift = run(readyQuote({ renewal_uplift_percent: "5" }));
  assert.equal(uplift.result["status"], "ready");
  assert.notEqual(uplift.result["quote_hash"], plain.result["quote_hash"]);
  makeDocument({ quote: join(uplift.out, "priced_quote.json"), out: join(uplift.out, "doc") });
  const md = readFileSync(join(uplift.out, "doc", "document.md"), "utf8");
  assert.match(md, /Renewal uplift/);
  assert.match(md, /up to 5% over/);
  assert.match(md, /renewal uplift stated in this order form/);
});

test("set_discount_limit keeps a limit's approver bands", async () => {
  const { applyCatalogueChanges, readCatalogueChanges } = await import("./lib/catalogue_edit.ts");
  const { readCatalogue, readRules } = await import("./lib/inputs.ts");
  const rules = readRules(tieredRules()).rules;
  const state = applyCatalogueChanges({ products: readCatalogue(join(SAMPLES, "products.csv")).products, rules }, readCatalogueChanges([{ action: "set_discount_limit", name: "Rep discount limit", max_percent: "15" }]));
  const limit = state.rules.find((one) => one.name === "Rep discount limit")!;
  assert.equal(String(limit.config["max_percent"]), "15");
  assert.deepEqual((limit.config["approvers"] as { approver: string }[]).map((one) => one.approver), ["VP Sales", "CFO"]);
});

test("a one-time line at list price in a later year shows no discount (the uplifted list follows its price)", () => {
  const run = runner();
  const quote = readyQuote({ term_months: 24, lines: undefined, years: [
    { key: "year_1", label: "Year 1", lines: [{ sku: "PLAT-CORE", quantity: "1" }] },
    { key: "year_2", label: "Year 2", lines: [{ sku: "PLAT-CORE", quantity: "1" }, { sku: "TRAIN", quantity: "1" }] },
  ] });
  delete (quote as Record<string, unknown>)["lines"];
  const priced = run(quote);
  assert.deepEqual(priced.pending, [], JSON.stringify(priced.pending));
  assert.equal(priced.result["status"], "ready");
});
