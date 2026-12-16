/** Replace, add, amend or neither: mixing up the first two counts ARR twice or drops it. */
import assert from "node:assert/strict";
import { test } from "node:test";
import { relationOf, relationsOf, type Relation } from "../lib/relations.ts";
import { billingIn, sentenceValues } from "../lib/sentences.ts";
import { findPaymentTerms } from "../lib/values.ts";

const CASES: [Relation | null, string][] = [
  ["replaces_earlier_paper", "This Order Form supersedes and replaces Order Form OF-112 in its entirety."],
  ["replaces_earlier_paper", "Your old plan stops the day this one starts."],
  ["replaces_earlier_paper", "This order is in lieu of the subscription agreement dated 3 April 2025."],
  ["replaces_part", "Only the analytics module under Order OF-9 is replaced; everything else carries on."],
  ["replaces_part", "The payroll line on Order Form DW-2 is superseded by the module above; every other line of DW-2 runs to its end date."],
  ["replaces_part", "The rate card at Annex 2 to the Supply Agreement dated 4 May 2024 is withdrawn and the rate card attached here is substituted for it."],
  ["replaces_part", "Exhibit D (Fees) to the Agreement is deleted in its entirety and replaced with the attached Exhibit D-1."],
  ["replaces_part", "Lot 4 of Call-Off Order No. 12 shall cease on 1 May and be provided here instead, while Lots 1 to 3 shall carry on under that order."],
  ["replaces_part", "Order RN-118 ceases to apply to 20 of its 70 licences, but goes on applying to the other 50."],
  // the whole order ends, though a line, a schedule or "alone" is mentioned
  ["replaces_earlier_paper", "This cancels the remaining term of subscription SUB-551, with a credit of $900 applied to line 1."],
  ["replaces_earlier_paper", "The contract dated 3 May 2023 shall fall away and the parties shall be governed by this letter alone."],
  ["replaces_earlier_paper", "SOW No. 3 is closed on signature and any work outstanding shall be charged solely under this SOW."],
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

test("what is left of a partly replaced order belongs to the same change", () => {
  const kinds = relationsOf;
  const ended = "The hosting element of HO-207 falls away and is picked up here.";
  assert.deepEqual(kinds([ended, "The backup elements of HO-207 stay where they are."]), ["replaces_part", "replaces_part"]);
  assert.deepEqual(kinds(["The backup elements of HO-207 stay where they are.", "Support is by phone.", ended]), ["replaces_part", null, "replaces_part"]);
  // another order, a refusal and a survival clause keep their own reading
  assert.equal(kinds([ended, "The backup elements of HO-310 stay where they are."])[1], "runs_alongside");
  assert.equal(kinds([ended, "This order does not replace Order Form OF-5."])[1], "runs_alongside");
  assert.notEqual(kinds([ended, "The confidentiality provisions of HO-207 remain in force."])[1], "replaces_part");
  assert.equal(kinds(["The backup elements of HO-207 stay where they are."])[0], "runs_alongside");
});

test("sentences read together show a partial replacement that one alone hides", () => {
  const both = ["replaces_part", "replaces_part"];
  assert.deepEqual(relationsOf(["We will stop the terrace visits listed in your 2024 agreement after Friday.", "The other areas covered by it will be looked after just as they are now."]), both);
  assert.deepEqual(relationsOf(["The 30 Team seats on SO-17702 are cancelled on go-live.", "SO-17702 otherwise runs to its own end date."]), both);
  assert.deepEqual(relationsOf(["Night guarding, which is line 3 of HG-2891, finishes at 06:00 on 4 May 2026.", "The day guarding lines of that order keep running until April 2027."]), both);
  // the whole order ends and only a duty survives
  assert.equal(relationsOf(["Order Form OF-88 is superseded by this order.", "Confidentiality duties and unpaid invoices under OF-88 remain in force."])[0], "replaces_earlier_paper");
  assert.deepEqual(relationsOf(["Clause 1: Clean slate This contract supersedes the linen hire contract made in March 2020.", "Invoices already raised under the 2020 contract remain payable."]), ["replaces_earlier_paper", null]);
  // unusual wording about a named order is listed to be read, never dropped
  assert.deepEqual(relationsOf(["The gloves part of call-off UW-112 is wound down this spring."]), ["relation_unclear"]);
  // a changed term, and the closing sentence after each kind of change
  assert.deepEqual(relationsOf(["PO-90031 is modified so that the quantity reads 52,000 in lieu of 40,000."]), ["amends_earlier_paper"]);
  const close = "Save as set out above, the Contract continues in full force.";
  assert.deepEqual(relationsOf(["This is a contract variation to WS-0419.", "Schedule 3 (Price List) is withdrawn and the revised Schedule 3 annexed takes effect instead.", close]).slice(1), both);
  assert.equal(relationsOf(["The fee in Order WS-0419 is raised from 1,500 to 2,200.", close])[1], "amends_earlier_paper");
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
