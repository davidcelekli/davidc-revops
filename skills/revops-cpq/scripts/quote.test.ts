import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import type { Quote, Rule } from "./lib/types.ts";
import { applyChanges, ChangeError, endOf, quoteValues, readChanges } from "./lib/quote.ts";
import { readQuote } from "./lib/inputs.ts";
import { InputError } from "./lib/check.ts";
import { loadTemplate, price } from "./lib/pipeline.ts";
import { readyQuote, SAMPLES, scratch, writeJson } from "./test_helpers.ts";

/** Typed changes: each action, all-or-nothing, and approvals that hold for exactly the discount they saw. */

const PACKAGE: Rule = { name: "Starter pack", kind: "package", skus: [], families: [], priority: 0, active: true, starts_on: null, ends_on: null, config: { items: [{ sku: "PLAT-CORE", quantity: "1" }, { sku: "SEAT", quantity: "25" }] } };
const start = (): Quote => ({ ...readQuote(readyQuote({ term_months: 24 })), sections: structuredClone(loadTemplate("order_form").sections) });

test("line changes: add, add a package, update, remove, set a discount and put the rules' discount back", () => {
  const changed = applyChanges(start(), readChanges([
    { action: "add_lines", year: "year_2", lines: [{ sku: "SSO", quantity: "1" }] },
    { action: "add_package", year: "Year 1", package: "starter pack", quantity: "2" },
    { action: "update_line", sku: "SEAT", set: { quantity: "30" } },
    { action: "remove_line", year: "year_1", sku: "PLAT-CORE" },
    { action: "set_discount", sku: "SEAT", discount_percent: "12" },
    { action: "set_discount", year: "year_2", sku: "SEAT", discount_percent: null },
  ]), [PACKAGE]);
  const [one, two] = changed.years;
  assert.deepEqual(one!.lines, [
    { sku: "SEAT", quantity: "30", discount_percent: "12" },
    { sku: "PLAT-CORE", quantity: "2", package: "Starter pack" },
    // set_discount with a SKU reaches every line with that SKU, the package's too.
    { sku: "SEAT", quantity: "50", package: "Starter pack", discount_percent: "12" },
  ]);
  assert.deepEqual(two!.lines, [{ sku: "PLAT-CORE", quantity: "1" }, { sku: "SEAT", quantity: "30" }, { sku: "SSO", quantity: "1" }]);
});

test("term, years, values, special terms and signatories", () => {
  const changed = applyChanges(start(), readChanges({ changes: [
    { action: "set_years", count: 3 },
    { action: "set_term", start_on: "2027-03-01", currency: "EUR" },
    { action: "set_values", values: { order_number: "T-2", "customer.name": "Renamed Co", payment_terms: null } },
    { action: "add_special_term", heading: "Hold", text: "Prices hold." },
    { action: "add_special_term", text: "Second." },
    { action: "remove_special_term", index: 1 },
    { action: "set_signatories", signatories: [{ role: "client", name: "New Person", email: "new@example.com", title: "CTO", label: "Renamed Co" }] },
  ] }), []);
  assert.deepEqual([changed.years.length, changed.term_months, changed.start_on, changed.currency], [3, 36, "2027-03-01", "EUR"]);
  assert.deepEqual(changed.years[2]!.lines, changed.years[1]!.lines);
  assert.equal(changed.values["payment_terms"], undefined);
  assert.equal(changed.customer["name"], "Renamed Co");
  assert.deepEqual(changed.special_terms, [{ text: "Second." }]);
  const block = changed.sections!.find((section) => section.kind === "signatures");
  assert.deepEqual(block?.kind === "signatures" ? block.parties : null, [{ role: "client", label: "Renamed Co", lines: ["name", "title", "email", "signature", "date"] }]);
  assert.equal(quoteValues(changed)["client.name"], "New Person");
  assert.equal(quoteValues(changed)["end_on"], "2030-02-28");
});

test("section changes: insert before the signatures, replace, update, move, remove", () => {
  const before = start().sections!;
  const changed = applyChanges(start(), readChanges([
    { action: "insert_section", section: { kind: "text", title: "Security", body: "Annual penetration test." } },
    { action: "update_section", index: 2, set: { text: "Order Form (draft)" } },
    { action: "move_section", from: 1, to: 2 },
    { action: "remove_section", index: 3 },
    { action: "replace_section", index: 1, section: { kind: "title", text: "Quote" } },
  ]), []);
  assert.equal(changed.sections!.length, before.length);
  assert.deepEqual(changed.sections![0], { kind: "title", text: "Quote" });
  assert.equal(changed.sections![1]!.kind, "header");
  assert.deepEqual(changed.sections!.at(-2), { kind: "text", title: "Security", body: "Annual penetration test." });
});

test("a change that does not apply fails them all with its reason, and leaves the quote as it was", () => {
  const quote = start();
  const snapshot = structuredClone(quote);
  assert.throws(() => applyChanges(quote, readChanges([
    { action: "add_lines", lines: [{ sku: "SSO" }] },
    { action: "remove_line", sku: "NOT-ON-QUOTE" },
  ]), []), (error: unknown) => error instanceof ChangeError && /change 2 \(remove_line\) does not apply: no line has the SKU NOT-ON-QUOTE; no change was applied/.test(error.message));
  assert.deepEqual(quote, snapshot);
  assert.throws(() => applyChanges(quote, readChanges([{ action: "update_section", index: 2, set: { kind: "text" } }]), []), /keeps a section's kind/);
  assert.throws(() => applyChanges(quote, readChanges([{ action: "add_package", package: "Nope" }]), []), /no package named "Nope"/);
  assert.throws(() => applyChanges(quote, readChanges([{ action: "set_discount", year: "Year 9", discount_percent: "5" }]), []), /there is no year "Year 9"/);
});

test("unknown actions and keys are refused when read", () => {
  assert.throws(() => readChanges([{ action: "delete_everything" }]), InputError);
  assert.throws(() => readChanges([{ action: "add_lines", lines: [{ sku: "A", price: "1" }] }]), /unknown key "price"/);
  assert.throws(() => readChanges([{ action: "set_discount", discount_percent: "101" }]), /at most 100/);
});

test("an approval holds for exactly the discount it saw: a changed discount asks again", () => {
  const dir = scratch();
  const run = (quote: Record<string, unknown>, changes?: unknown) => {
    const quotePath = writeJson(dir, "quote.json", quote);
    const changesPath = changes === undefined ? undefined : writeJson(dir, "changes.json", changes);
    return price({ catalogue: join(SAMPLES, "products.csv"), rules: join(SAMPLES, "price_rules.csv"), quote: quotePath, ...(changesPath === undefined ? {} : { changes: changesPath }), out: join(dir, "out") });
  };
  const lines = [{ sku: "PLAT-CORE", quantity: "1", discount_percent: "25" }];
  const approved = [{ year: "Year 1", sku: "PLAT-CORE", discount_percent: "25", by: "Finance lead" }];
  assert.equal(run(readyQuote({ lines }))["status"], "needs_approval");
  assert.equal(run(readyQuote({ lines, approved }))["status"], "ready");
  const moved = run(readyQuote({ lines, approved }), [{ action: "set_discount", sku: "PLAT-CORE", discount_percent: "26" }]);
  assert.deepEqual([moved["status"], (moved["approvals_pending"] as { discount_percent: string }[])[0]?.discount_percent], ["needs_approval", "26"]);
  assert.deepEqual(JSON.parse(readFileSync(join(dir, "out", "quote.json"), "utf8")).approved, []);
});

test("dates: a term ends the day before its anniversary", () => {
  assert.equal(endOf("2027-01-01", 12), "2027-12-31");
  // No 31 February: the month's last day is the anniversary, and the term ends the day before it.
  assert.equal(endOf("2027-01-31", 1), "2027-02-27");
});
