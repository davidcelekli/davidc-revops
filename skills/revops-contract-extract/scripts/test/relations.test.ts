/** Replace, add, amend or neither: mixing up the first two counts ARR twice or drops it. */
import assert from "node:assert/strict";
import { test } from "node:test";
import { relationOf, type Relation } from "../lib/relations.ts";
import { billingIn, sentenceValues } from "../lib/sentences.ts";
import { findPaymentTerms } from "../lib/values.ts";

const CASES: [Relation | null, string][] = [
  ["replaces_earlier_paper", "This Order Form supersedes and replaces Order Form OF-112 in its entirety."],
  ["replaces_earlier_paper", "Your old plan stops the day this one starts."],
  ["replaces_earlier_paper", "This order is in lieu of the subscription agreement dated 3 April 2025."],
  ["replaces_part", "Only the analytics module under Order OF-9 is replaced; everything else carries on."],
  ["replaces_part", "The payroll line on Order Form DW-2 is superseded by the module above; every other line of DW-2 runs to its end date."],
  ["runs_alongside", "This Order is in addition to, and runs concurrently with, the existing subscription."],
  ["runs_alongside", "This order does not replace your current plan."],
  ["runs_alongside", "Nothing in this order ends, shortens or alters the Core order of 20 January 2025."],
  ["runs_alongside", "Neither the Advisor Agreement dated January 22, 2025 nor the licence granted under it is cancelled by this Agreement."],
  ["runs_alongside", "Contract 2207-A is a separate and continuing obligation and is not discharged by this contract."],
  ["amends_earlier_paper", "Except as amended here, the Agreement remains in full force and effect."],
  ["order_of_precedence", "In the event of conflict, the Order Form prevails over the Agreement."],
  ["entire_agreement", "This Agreement is the entire agreement and supersedes all prior agreements, proposals and understandings."],
  ["relation_unclear", "Under the prior agreement, Client paid $68,400.00 per year."],
  // the same words about something else
  [null, "Up to 50 concurrent users may access the Service under this Agreement."],
  [null, "Version 5 replaces version 4 for all customers."],
  [null, "Customer may terminate the Order Form for convenience on 60 days' notice."],
  [null, "This Agreement shall terminate automatically at the end of the Initial Term."],
  [null, "The annual subscription fee is increased by 3% on each anniversary."],
  [null, "The Trust may put the agreement on hold until it approves a replacement."],
];
for (const [want, text] of CASES) test(`${want ?? "nothing"}: ${text.slice(0, 70)}`, () => assert.equal(relationOf(text), want));

test("an earlier order that runs on is never read as replaced, whatever the negation", () => {
  for (const not of ["does not replace", "doesn't replace", "does not supersede", "shall not terminate", "will not affect", "does not cancel"]) assert.equal(relationOf(`This Order ${not} Order Form OF-77.`), "runs_alongside", not);
});

const TIMING: [string, string][] = [
  ["raised each quarter, ahead of the quarter they cover", "quarterly in advance"],
  ["billed quarterly, once the quarter is done", "quarterly in arrears"],
  ["invoiced at the beginning of each month", "monthly in advance"],
  ["invoiced every month for the month just gone", "monthly in arrears"],
  ["billed on the first day of each month for the previous month", "monthly in arrears"],
  ["invoiced monthly, payable 30 days after the end of the month", "monthly"],
  ["invoiced at the commencement of the quarter", "quarterly in advance"],
  ["billed once a year, after the year it's for has finished", "annually in arrears"],
  ["invoiced once a year when each licence year opens", "annually in advance"],
  ["Fees are invoiced annually", "annually"],
];
for (const [text, want] of TIMING) test(`billing: ${text}`, () => assert.equal(billingIn(text)?.value, want));

test("plain payment and renewal wording", () => {
  const terms = (t: string): unknown[] => findPaymentTerms(t).map((m) => m.value);
  assert.deepEqual(terms("The college pays within 30 days."), ["Net 30"]);
  assert.deepEqual(terms("You've got 30 days to pay each one."), ["Net 30"]);
  assert.deepEqual(terms("We pay any refund within 30 days."), []);
  assert.deepEqual(terms("Fees are payable within 30 days of termination."), []);
  assert.deepEqual(sentenceValues("It will not extend or renew except by written agreement signed by both parties.", "renewal").map((m) => m.value), ["no"]);
});
