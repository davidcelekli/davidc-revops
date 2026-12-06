// Regression tests from the independent review: each states the correct behaviour for a defect the review found.
// Ported unchanged except for the import path.
import assert from "node:assert/strict";
import { test } from "node:test";
const LIB = new URL("../lib", import.meta.url).href;
const { findMoney, findPercent, findDuration } = await import(`${LIB}/values.ts`);
const { parseBytes, buildAll, DEFAULT_LIMITS } = await import(`${LIB}/pipeline.ts`);
const { loadSchema, defaultSchemaUrl } = await import(`${LIB}/fields.ts`);
const { verifyClaims } = await import(`${LIB}/verify_claims.ts`);

const schema = loadSchema(defaultSchemaUrl());
async function fieldsOf(text: string) {
  const doc = await parseBytes("t.txt", new TextEncoder().encode(text), DEFAULT_LIMITS);
  const built = buildAll(doc, schema, "templates/fields.json");
  return { doc, get: (n: string) => built.fields.fields.find((f: { name: string }) => f.name === n) };
}
// Correct behaviour: the right value, or no match at all (abstain). Anything else is a wrong value.
const okOrNone = (got: unknown[], want: unknown) => assert.ok(got.length === 0 || (got.length === 1 && got[0] === want), `got ${JSON.stringify(got)}, want [] or [${JSON.stringify(want)}]`);
const moneyValues = (t: string) => findMoney(t).map((m: { value: string }) => m.value);

// P0-1 money: a match must never be a prefix of a larger amount.
test("EU decimal comma is not read as USD 1.20", () => okOrNone(moneyValues("EUR 1.200,00"), "1200.00"));
test("space-grouped thousands are not read as 10", () => okOrNone(moneyValues("EUR 10 000"), "10000.00"));
test("$24k is not read as 24", () => okOrNone(moneyValues("$24k"), "24000.00"));
test("$1.2M is not read as 1.20", () => okOrNone(moneyValues("$1.2M"), "1200000.00"));
// P0-2 numbers inside numbers.
test("1,5% is not 5%", () => okOrNone(findPercent("Discount: 1,5%").map((m: { value: number }) => m.value), 1.5));
test("2.5 years is not 60 months", () => okOrNone(findDuration("2.5 years").map((m: { value: number }) => m.value), 30));
test("one hundred twenty months is not 20 months", () => okOrNone(findDuration("one hundred twenty months").map((m: { value: number }) => m.value), 120));

// P0-3 boolean label followed by "No".
test("'Auto-renew: No' is not auto_renewal = true", async () => {
  const { get } = await fieldsOf("ORDER FORM\n\nAuto-renew: No\n");
  assert.ok(get("auto_renewal").status === "not found" || get("auto_renewal").value === false);
});
// P0-4 generic 'increase' label picks a late-payment rate.
test("late-payment interest is not the price uplift cap", async () => {
  const { get } = await fieldsOf("ORDER FORM\n\nLate payment: overdue amounts increase by 1.5% per month.\n");
  assert.notEqual(get("price_uplift_cap").status, "found");
});
// P0-5 per-unit price reported as the net (total) price, and the cited text cut before "per user".
test("a per-user price is not presented as net_price without a unit", async () => {
  const { get } = await fieldsOf("ORDER FORM\n\nNet Price: $1,000 per user per month (Total: $36,000)\n");
  const f = get("net_price");
  assert.ok(f.value !== "1000.00" || /per user/.test(f.text ?? ""), `got ${f.value} citing "${f.text}"`);
});

// P1 verify: a one-character quote inside a larger number must not pass.
test("verify rejects a quote that is a fragment of a token", async () => {
  const { doc } = await fieldsOf("ORDER FORM\n\nThe term is thirty-six (36) months.\n");
  const [r] = verifyClaims(doc, [{ id: "x", value: 6, page: 1, quote: "6" }], schema);
  assert.equal(r.pass, false);
});
test("verify rejects a claim whose currency differs from the quote", async () => {
  const { doc } = await fieldsOf("ORDER FORM\n\nAnnual Subscription Fee: $56,000.00\n");
  const [r] = verifyClaims(doc, [{ id: "x", field: "net_price", value: "EUR 56,000.00", page: 1, quote: "Annual Subscription Fee: $56,000.00" }], schema);
  assert.equal(r.pass, false);
});
test("verify rejects 'yes' for a cropped quote whose sentence negates it", async () => {
  const { doc } = await fieldsOf("ORDER FORM\n\nThe Agreement shall not renew automatically.\n");
  const [r] = verifyClaims(doc, [{ id: "x", field: "auto_renewal", value: true, page: 1, quote: "renew automatically" }], schema);
  assert.equal(r.pass, false);
});
