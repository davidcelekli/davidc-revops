/**
 * Contract terms the RevOps wiki says renewals depend on: notice given in months, an escalator (a contracted
 * increase) kept apart from an uplift cap (a ceiling), term ends kept at month end, and usage terms on the order form.
 */
import assert from "node:assert/strict";
import { test } from "node:test";
import type { FieldResult } from "../lib/fields.ts";
import { defaultSchemaUrl, deriveFields, extractFields, loadSchema } from "../lib/fields.ts";
import { DEFAULT_LIMITS, parseBytes } from "../lib/pipeline.ts";
import { findDays } from "../lib/values.ts";
import { verifyClaims } from "../lib/verify_claims.ts";

const schema = loadSchema(defaultSchemaUrl());

async function fieldsOf(markdown: string) {
  const doc = await parseBytes("t.md", new TextEncoder().encode(markdown), DEFAULT_LIMITS);
  const out = extractFields(doc, schema, "default");
  return { get: (name: string): FieldResult | undefined => out.fields.find((f) => f.name === name), doc, out };
}

const found = (name: string, value: string | number, unit?: string): FieldResult => {
  const f: FieldResult = { name, type: "text", status: "found", candidates: 1, value, display: String(value) } as FieldResult;
  if (unit !== undefined) f.unit = unit;
  return f;
};

test("notice in months is read as months, not dropped", () => {
  const m = findDays("at least three (3) months' written notice");
  assert.deepEqual(m.map((x) => [x.value, x.unit]), [[3, "months"]]);
  assert.deepEqual(findDays("one month prior").map((x) => [x.value, x.unit]), [[1, "months"]]);
  // A term length next to the notice is not a notice period.
  assert.equal(findDays("renews for successive 12-month terms").length, 0);
  assert.equal(findDays("renews for successive twelve (12) month renewal periods").length, 0);
});

test("notice_period: three (3) months' notice of non-renewal is 3 months", async () => {
  const { get } = await fieldsOf("ORDER FORM\n\nEither party may stop renewal by giving three (3) months' written notice of non-renewal.\n");
  const f = get("notice_period");
  assert.equal(f?.status, "found");
  assert.equal(f?.value, 3);
  assert.equal(f?.unit, "months");
  assert.equal(f?.display, "3 months");
});

test("notice_period: a 12-month renewal term is never read as the notice", async () => {
  const none = await fieldsOf("ORDER FORM\n\nThis order renews for successive 12-month terms unless either party gives notice of non-renewal.\n");
  assert.notEqual(none.get("notice_period")?.status, "found");
  const days = await fieldsOf("ORDER FORM\n\nThis order renews for successive twelve (12) month periods unless either party gives at least sixty (60) days' notice of non-renewal.\n");
  assert.equal(days.get("notice_period")?.value, 60);
  assert.equal(days.get("notice_period")?.unit, "days");
  assert.equal(days.get("notice_period")?.conflicts, undefined);
});

test("notice_period: 3 months and 3 days are different values (a conflict, not a match)", async () => {
  const { get } = await fieldsOf("ORDER FORM\n\nNotice period: 3 months\n\nAmendment 1. Notice period: 3 days\n");
  const f = get("notice_period");
  assert.equal(f?.unit, "months");
  assert.deepEqual(f?.conflicts?.map((c) => [c.value, c.unit]), [[3, "days"]]);
});

test("notice deadline counts back whole months, kept at month end", () => {
  const d = deriveFields([found("end_date", "2027-03-31"), found("notice_period", 1, "months")]);
  const deadline = d.find((x) => x.name === "notice_deadline");
  assert.equal(deadline?.value, "2027-02-28");
  assert.match(deadline?.method ?? "", /months/);
  const days = deriveFields([found("end_date", "2027-03-31"), found("notice_period", 30, "days")]);
  assert.equal(days.find((x) => x.name === "notice_deadline")?.value, "2027-03-01");
});

test("computed end date keeps month ends (same rule as revops-renewals)", () => {
  const end = (start: string, months: number) =>
    deriveFields([found("start_date", start), found("term_length", months, "months")]).find((x) => x.name === "end_date")?.value;
  assert.equal(end("2026-03-01", 1), "2026-03-31");
  assert.equal(end("2026-01-31", 1), "2026-02-28");
  assert.equal(end("2024-01-31", 1), "2024-02-29");
  assert.equal(end("2024-02-29", 12), "2025-02-28");
  assert.equal(end("2026-03-31", 3), "2026-06-30");
  assert.equal(end("2026-04-15", 12), "2027-04-14");
});

test("verify: a months notice needs the right number and unit", async () => {
  const { doc } = await fieldsOf("ORDER FORM\n\nEither party may stop renewal by giving three (3) months' written notice of non-renewal.\n");
  const quote = "three (3) months' written notice of non-renewal";
  const results = verifyClaims(doc, [
    { id: "months", field: "notice_period", value: "3 months", page: 1, quote },
    { id: "bare", field: "notice_period", value: 3, page: 1, quote },
    { id: "as_days", field: "notice_period", value: "3 days", page: 1, quote },
    { id: "ninety", field: "notice_period", value: 90, page: 1, quote },
  ], schema);
  assert.deepEqual(results.map((r) => [r.id, r.pass]), [["months", true], ["bare", true], ["as_days", false], ["ninety", false]]);
});

test("an escalator is an obligation, not a cap", async () => {
  const will = await fieldsOf("ORDER FORM\n\nFees will increase by seven percent (7%) at each renewal.\n");
  assert.equal(will.get("price_escalator")?.value, 7);
  assert.notEqual(will.get("price_uplift_cap")?.status, "found", "a required increase is not a ceiling");
  const label = await fieldsOf("ORDER FORM\n\nAnnual escalator: 5%\n");
  assert.equal(label.get("price_escalator")?.value, 5);
  assert.notEqual(label.get("price_uplift_cap")?.status, "found");
  const cap = await fieldsOf("ORDER FORM\n\nFees may increase at renewal by no more than seven percent (7%).\n");
  assert.equal(cap.get("price_uplift_cap")?.value, 7);
  assert.notEqual(cap.get("price_escalator")?.status, "found", "a ceiling is not a required increase");
  const late = await fieldsOf("ORDER FORM\n\nLate payment: overdue amounts will increase by 1.5% per month.\n");
  assert.notEqual(late.get("price_escalator")?.status, "found");
  const cpi = await fieldsOf("ORDER FORM\n\nPrices will increase annually by CPI + 2%.\n");
  assert.match(String(cpi.get("price_escalator")?.flags), /index_linked/);
});

test("'will increase by no more than' is a cap; exclude_unless is validated", async () => {
  const both = await fieldsOf("ORDER FORM\n\nRenewal pricing will increase by no more than five percent (5%) per year.\n");
  assert.equal(both.get("price_uplift_cap")?.value, 5);
  assert.notEqual(both.get("price_escalator")?.status, "found");
  const { validateSchema } = await import("../lib/fields.ts");
  assert.throws(() => validateSchema({ fields: [{ name: "x", type: "percent", labels: ["x"], exclude_unless: ["late"] }] }, "s"), /exclude_unless/);
});

test("usage terms: commitment, overage rate and rollover are read from the order form", async () => {
  const { get } = await fieldsOf([
    "ORDER FORM",
    "",
    "Annual Commitment: $120,000.00",
    "",
    "Overage Rate: $0.02 per API call",
    "",
    "Unused credits expire at the end of each contract year and do not roll over.",
    "",
  ].join("\n"));
  assert.equal(get("usage_commitment")?.value, "120000.00");
  assert.equal(get("usage_commitment")?.currency, "USD");
  assert.equal(get("overage_rate")?.value, "0.02");
  assert.equal(get("unused_commitment_rollover")?.value, false);
  const rolls = await fieldsOf("ORDER FORM\n\nUnused credits roll over to the next contract year.\n");
  assert.equal(rolls.get("unused_commitment_rollover")?.value, true);
  const seat = await fieldsOf("ORDER FORM\n\nAnnual Fee: $50,000.00\n");
  assert.equal(seat.get("usage_commitment")?.status, "not found");
});

test("special terms and side letters are listed with the non-standard clauses", async () => {
  const { get } = await fieldsOf("ORDER FORM\n\nSpecial terms: Customer may add 50 seats at the current price.\n\nA side letter dated May 1 applies.\n");
  const phrases = (get("non_standard_clauses")?.matches ?? []).map((m) => String(m.value).toLowerCase());
  assert.ok(phrases.includes("special terms"), JSON.stringify(phrases));
  assert.ok(phrases.includes("side letter"), JSON.stringify(phrases));
});

test("a term length in the notice sentence is never read as a months notice", async () => {
  const initial = await fieldsOf("ORDER FORM\n\nThe initial term is twelve (12) months and renews automatically unless either party gives notice of non-renewal.\n");
  assert.notEqual(initial.get("notice_period")?.status, "found", JSON.stringify(initial.get("notice_period")));
  const current = await fieldsOf("ORDER FORM\n\nEither party may give notice of non-renewal before the end of the then-current 12 months.\n");
  assert.notEqual(current.get("notice_period")?.status, "found", JSON.stringify(current.get("notice_period")));
  for (const text of [
    "This order renews for a renewal period of twelve (12) months unless either party gives notice of non-renewal.",
    "The subscription continues for a period of 12 months unless either party gives notice of non-renewal.",
    "Renewal Period: 12 months. Either party may give notice of non-renewal.",
  ]) {
    const f = (await fieldsOf(`ORDER FORM\n\n${text}\n`)).get("notice_period");
    assert.notEqual(f?.status, "found", `${text} -> ${JSON.stringify(f?.value)}`);
  }
  const label = await fieldsOf("ORDER FORM\n\nNotice period: 3 months\n");
  assert.deepEqual([label.get("notice_period")?.value, label.get("notice_period")?.unit], [3, "months"]);
  const before = await fieldsOf("ORDER FORM\n\nCustomer must give notice of non-renewal at least two (2) months before the renewal date.\n");
  assert.deepEqual([before.get("notice_period")?.value, before.get("notice_period")?.unit], [2, "months"]);
});

test("an uplift with no ceiling wording is weak and flagged: it may be a required increase", async () => {
  for (const text of ["Annual uplift: 7%", "Fees are subject to an annual uplift of 7%.", "Price increase: 7% per year"]) {
    const { get } = await fieldsOf(`ORDER FORM\n\n${text}\n`);
    const f = get("price_uplift_cap");
    assert.equal(f?.value, 7, text);
    assert.equal(f?.confidence, "weak", text);
    assert.match(String(f?.flags), /no_ceiling_wording/, text);
  }
  for (const text of ["Price cap: renewal fees may increase by up to 7%", "Fees may increase at renewal by no more than seven percent (7%).", "Price increase: capped at 7% per year"]) {
    const { get } = await fieldsOf(`ORDER FORM\n\n${text}\n`);
    assert.equal(get("price_uplift_cap")?.flags, undefined, text);
  }
});
