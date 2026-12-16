import assert from "node:assert/strict";
import { test } from "node:test";
import { findDates, findDays, findDuration, findMoney, findPaymentTerms, findPercent, findText, numbersIn, wordToNumber } from "../lib/values.ts";

test("money keeps currency and exact decimals", () => {
  assert.deepEqual(findMoney("Total $56,000.00 and EUR 1,200 and 3,500.5 GBP").map((m) => [m.value, m.currency]), [
    ["56000.00", "USD"],
    ["1200.00", "EUR"],
    ["3500.50", "GBP"],
  ]);
  assert.equal(findMoney("JPY 1,200,000")[0]?.value, "1200000");
  assert.equal(findMoney("50 users and 36 months").length, 0, "a bare number is not money");
});

test("percent from digits and words, never over 100", () => {
  assert.deepEqual(findPercent("no more than five percent (5%) per year").map((m) => m.value), [5]);
  assert.deepEqual(findPercent("17.6% off; seven percent; 250%").map((m) => m.value), [17.6, 7]);
});

test("durations in months and days", () => {
  assert.deepEqual(findDuration("thirty-six (36) months").map((m) => m.value), [36]);
  assert.deepEqual(findDuration("a 36-month term and three (3) years").map((m) => m.value), [36, 36]);
  assert.deepEqual(findDuration("twelve months").map((m) => m.value), [12]);
  assert.deepEqual(findDays("at least sixty (60) days before; 2 weeks; 30 calendar days").map((m) => m.value), [60, 14, 30]);
  assert.equal(findDuration("sixty (60) days").length, 0, "days are not a duration in months");
});

test("dates in common formats, invalid ones rejected", () => {
  const found = findDates("March 3, 2026; 1 April 2026; 2026-12-31; 03/04/2026; 13/04/2026; 04/13/2026; 05.05.2026");
  assert.deepEqual(found.map((m) => m.value), ["2026-03-03", "2026-04-01", "2026-12-31", "2026-03-04", "2026-04-13", "2026-04-13", "2026-05-05"]);
  // Only 03/04/2026 has two readings; it is flagged unless a date order is given.
  assert.deepEqual(found.map((m) => m.ambiguous !== undefined), [false, false, false, true, false, false, false]);
  assert.equal(findDates("03/04/2026", { dateOrder: "mdy" })[0]?.value, "2026-03-04");
  assert.equal(findDates("03/04/2026", { dateOrder: "dmy" })[0]?.value, "2026-04-03");
  assert.equal(findDates("03/04/2026", { dateOrder: "dmy" })[0]?.ambiguous, undefined);
  assert.equal(findDates("February 30, 2026").length, 0);
  assert.equal(findDates("the 1st day of July 2026")[0]?.value, "2026-07-01");
});

test("payment terms", () => {
  assert.deepEqual(findPaymentTerms("Net 45 from invoice; (Net 30); net-60").map((m) => m.days), [45, 30, 60]);
  assert.equal(findPaymentTerms("Net Price $5").length, 0);
  assert.equal(findPaymentTerms("due upon receipt")[0]?.value, "Due on receipt");
});

test("number words and numbers", () => {
  assert.equal(wordToNumber("thirty-six"), 36);
  assert.equal(wordToNumber("sixty"), 60);
  assert.equal(wordToNumber("one hundred"), 100);
  assert.equal(wordToNumber("thirty-ten"), null);
  assert.deepEqual(numbersIn("thirty-six (36) months, $56,000.00"), [36, 56000, 36]);
});

test("free text stops at the line end and keeps only the punctuation that is its own", () => {
  assert.equal(findText(" Northwind Analytics Ltd.\nOrder Date")[0]?.value, "Northwind Analytics Ltd.");
  assert.equal(findText(" Northwind Analytics.\nOrder Date")[0]?.value, "Northwind Analytics");
  assert.equal(findText("   \n").length, 0);
});

test("whole numeric tokens: separators, suffixes, never a fragment", () => {
  const money = (t: string) => findMoney(t).map((m) => [m.value, m.currency, m.ambiguous !== undefined]);
  assert.deepEqual(money("EUR 1.200,50"), [["1200.50", "EUR", false]]);
  assert.deepEqual(money("EUR 10 000"), [["10000.00", "EUR", false]]);
  assert.deepEqual(money("CHF 1'250'000.00"), [["1250000.00", "CHF", false]]);
  assert.deepEqual(money("$24k and $1.2M and USD 3bn and $2 million"), [
    ["24000.00", "USD", false],
    ["1200000.00", "USD", false],
    ["3000000000.00", "USD", false],
    ["2000000.00", "USD", false],
  ]);
  assert.deepEqual(money("1.200 EUR"), [["1200.00", "EUR", true]], "a lone dot plus three digits is flagged ambiguous");
  assert.deepEqual(money("$1,2,3"), [], "inconsistent groups are not a number");
  assert.deepEqual(findPercent("1,5% and 12.5 percent and 5k%").map((m) => m.value), [1.5, 12.5]);
  assert.deepEqual(numbersIn("order 12345 and 6"), [12345, 6]);
  assert.ok(!numbersIn("order 12345").includes(345), "no number is cut out of a larger one");
});

test("fractional years, spelled hundreds, business days and line-break hyphens", () => {
  assert.deepEqual(findDuration("2.5 years").map((m) => m.value), [30]);
  assert.deepEqual(findDuration("one hundred twenty months; one hundred and eight months").map((m) => m.value), [120, 108]);
  assert.equal(wordToNumber("thirty-\nsix"), 36);
  assert.equal(findDuration("thirty-six (24) months")[0]?.ambiguous !== undefined, true, "words and digits disagree");
  const biz = findDays("within ten (10) business days")[0];
  assert.equal(biz?.value, 10);
  assert.equal(biz?.unit, "business_days");
});

test("per-unit money carries the unit and the span covers it", () => {
  const text = "Net Price: $1,000 per user per month";
  const m = findMoney(text)[0];
  assert.equal(m?.unit, "per user per month");
  assert.equal(text.slice(m?.start, m?.end), "$1,000 per user per month");
  assert.equal(findMoney("$12/seat")[0]?.unit, "per seat");
});

test("count type: the method.md seats example returns 250", async () => {
  const { parseBytes, DEFAULT_LIMITS } = await import("../lib/pipeline.ts");
  const { extractFields, validateSchema } = await import("../lib/fields.ts");
  const custom = validateSchema({ fields: [{ name: "seats", type: "count", labels: ["seats"] }] }, "t");
  const doc = await parseBytes("s.txt", new TextEncoder().encode("ORDER FORM\n\nSeats: 250 named users\n"), DEFAULT_LIMITS);
  assert.equal(extractFields(doc, custom, "t").fields[0]?.value, 250);
});

test("durations and money read grouped digits as whole tokens", () => {
  assert.deepEqual(findDays("1,095 days").map((m) => m.value), [1095]);
  assert.deepEqual(findDays("1 000 days").map((m) => m.value), [1000]);
  assert.deepEqual(findMoney("USD56,000.00").map((m) => [m.value, m.currency]), [["56000.00", "USD"]]);
  assert.deepEqual(findMoney("XUSD56").length, 0);
});
