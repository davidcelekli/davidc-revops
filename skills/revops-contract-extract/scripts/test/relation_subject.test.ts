/** Who ends, who goes on, and what exactly is replaced: the grammatical subject and object decide, not the words alone. */
import assert from "node:assert/strict";
import { test } from "node:test";
import { isNewParty, relationsOf, type Relation } from "../lib/relations.ts";

const CASES: [Relation | null | "not_renewal", string][] = [
  // the earlier order is the one that continues: both count
  ["runs_alongside", "This contract is a purchase of its own and leaves no mark on Order Form KL-2044, which continues to its own end date."],
  ["runs_alongside", "Order Form KL-2044 continues until its own end date and is not touched by this one."],
  ["runs_alongside", "This purchase is separate from Order Form KL-2044, which expires on 30 June 2027 and continues to be invoiced as before."],
  ["not_renewal", "Order Form KL-2044 expires on 30 June 2027; until then both orders continue and are billed apart."],
  ["runs_alongside", "The support given under Order Form KL-2044 continues until its end date."],
  ["runs_alongside", "Order Form KL-2044 remains active up to its end date and Larkfield will continue to pay for it."],
  // this paper, or the services under it, continues after the old one's end
  ["renews_earlier_paper", "Order Form KL-2044 expires on 30 June 2027 and the services continue under this Order Form from the next day."],
  ["renews_earlier_paper", "Order Form KL-2044 runs out on 30 June 2027 and this order carries on from there."],
  ["renews_earlier_paper", "This Order Form succeeds Order Form KL-2044, which expires on 30 June 2027."],
  ["renews_earlier_paper", "This is a renewal of Order Form KL-2044 for a term of 24 months."],
  ["renews_earlier_paper", "Renewal of: Order Form KL-2044."],
  ["renews_earlier_paper", "Larkfield renews its subscription under Order Form KL-2044 for two years."],
  ["runs_alongside", "This is not a renewal of Order Form KL-2044."],
  ["replaces_earlier_paper", "Order Form KL-2044, due to expire on 30 June 2027, ends early today and the services continue under this Order Form."],
  ["replaces_earlier_paper", "This Order Form replaces Order Form KL-2044 early, before it expires on 30 June 2027, and the services continue hereunder."],
  // a thing in the order is replaced, not the order
  ["amends_earlier_paper", 'The reference to "Net 20" in Order Form KL-2044 is replaced with "Net 50".'],
  ["amends_earlier_paper", "The price in Order Form KL-2044 is replaced with $41,000 per year."],
  ["amends_earlier_paper", "The seat price in Order Form KL-2044 is replaced with $41 per seat."],
  ["amends_earlier_paper", "The delivery address in Order Form KL-2044 is replaced by 4 Mill Lane, Hull."],
  ["amends_earlier_paper", "The notice period in the contract dated 6 June 2025 is replaced by eighty days."],
  ["amends_earlier_paper", "The cap of 6% in Order Form KL-2044 is replaced with a cap of 2%."],
  ["amends_earlier_paper", 'In Order Form KL-2044, the contact "R. Voss" is replaced by "T. Lind".'],
  ["amends_earlier_paper", "This amendment replaces the end date in Order Form KL-2044 with 31 December 2027."],
  ["amends_earlier_paper", "Larkfield adds 15 seats to Order Form KL-2044."],
  ["amends_earlier_paper", "The parties agree to extend Order Form KL-2044 by 12 months."],
  ["amends_earlier_paper", "The Subscription End Date in Order Form KL-2044 is changed from 1 May 2027 to 1 June 2027."],
  ["amends_earlier_paper", "The support schedule to the contract dated 6 June 2025 is updated."],
  ["relation_unclear", "Order Form KL-2044 expires on 30 June 2027."],
  ["replaces_part", "The price list attached to the contract dated 6 June 2025 is replaced by the price list attached to this letter."],
  ["amends_earlier_paper", "Section 3 (Products and Product Warranty) of Order Form KL-2044 is replaced with: \"Products are warranted for 80 days.\""],
  ["replaces_part", "Section 2 (What You Get and What It Costs) of Order Form KL-2044 is deleted and replaced with the following:"],
  ["amends_earlier_paper", "The day rate under contract KL-2044 goes from 300 to 340 euros."],
  ["amends_earlier_paper", 'In contract KL-2044 the word "weekly" is replaced by "monthly".'],
  ["relation_unclear", "The evening cleaning under contract KL-2044 stops."],
  ["replaces_part", "The three floor polishers on purchase order 77310 are removed."],
  ["replaces_earlier_paper", "From signature, contract KL-2044 is of no further effect and only this order applies."],
  ["renews_earlier_paper", "KL-2044 lapses on 30 June 2027 and this order picks up the day after."],
  ["replaces_part", "The archive module in Order Form KL-2044 is replaced by the vault module."],
  ["replaces_part", "We are swapping your Basic licences from Order Form KL-2044 for Plus ones."],
  ["replaces_part", "Delete Schedule C (Order Details) and insert the attached Schedule C."],
  // the whole order, with everything that hangs on it
  ["replaces_earlier_paper", "Order Form KL-2044 is replaced by this one."],
  ["replaces_earlier_paper", "This order form takes over from order form KL-2044, which is of no further force."],
  ["replaces_part", "This order form takes over line 4 of order form KL-2044."],
  ["replaces_earlier_paper", "This Order Form replaces Order Form KL-2044, including its Schedule 1 and Schedule 2."],
  ["replaces_earlier_paper", "Order Form KL-2044 and its Exhibit A are terminated and replaced by this Order Form."],
  ["replaces_part", "This Order Form replaces Schedule 1 to Order Form KL-2044."],
  // a right is not an act, and a named order is never passed over
  ["relation_unclear", "Larkfield may replace Order Form KL-2044 at any time with a larger order."],
  ["relation_unclear", "Order Form KL-2044 was signed by both parties in Hull."],
  ["runs_alongside", "Larkfield keeps Order Form KL-2044 and buys the following as well."],
  [null, "Larkfield orders 4000 units of the Looms module."],
  [null, "The vendor replaces the battery in the meter with a new one."],
  // a right, an option or a choice ends nothing yet, whatever the verb
  ["relation_unclear", "Larkfield is entitled to end Order Form KL-2044 with 45 days' notice."],
  ["relation_unclear", "Larkfield can at its election exchange Order Form KL-2044 for a larger one."],
  ["relation_unclear", "Larkfield has an option to terminate Order Form KL-2044 after twelve months."],
  ["relation_unclear", "The parties might at some point agree that a new order replaces Order Form KL-2044."],
  ["relation_unclear", "The vendor is free to withdraw Order Form KL-2044 until 1 May 2027."],
  ["relation_unclear", "Larkfield retains the right, on 30 days' notice, to cancel Order Form KL-2044."],
  ["relation_unclear", "LARKFIELD MAY TERMINATE ORDER FORM KL-2044 ON NOTICE."],
  ["relation_unclear", "Order Form KL-2044 can be replaced by a new order at any time."],
  ["relation_unclear", "Larkfield may add ten seats to Order Form KL-2044 at the same price."],
  ["relation_unclear", "The right to terminate Order Form KL-2044 lies with Larkfield."],
  ["relation_unclear", "It stands open to Larkfield to replace Order Form KL-2044."],
  ["relation_unclear", "Larkfield will decide in May 2027 whether to cancel Order Form KL-2044."],
  ["relation_unclear", "Nothing prevents Larkfield from cancelling Order Form KL-2044."],
  ["relation_unclear", "Larkfield is thinking about a replacement for Order Form KL-2044."],
  ["relation_unclear", "Larkfield has a right of cancellation for Order Form KL-2044."],
  ["relation_unclear", "Larkfield gave thought to a plan to cancel Order Form KL-2044."],
  ["relation_unclear", "Either party may, by letter, bring Order Form KL-2044 to an end."],
  ["relation_unclear", "Larkfield is allowed to drop the Looms module from Order Form KL-2044."],
  // a right that is used is an act, and so is what stands beside a right
  ["replaces_earlier_paper", "Larkfield has used its right to terminate Order Form KL-2044, and this Order Form takes its place."],
  ["replaces_earlier_paper", "Larkfield hereby exercises its option to cancel Order Form KL-2044."],
  ["replaces_earlier_paper", "In exercise of its right to terminate, Larkfield ends Order Form KL-2044, and this Order Form takes its place."],
  ["renews_earlier_paper", "This Order Form is a renewal of Order Form KL-2044, and Larkfield may add seats at any time."],
  ["replaces_earlier_paper", "As permitted by clause 7, Order Form KL-2044 is terminated and replaced by this Order Form."],
  ["amends_earlier_paper", "As permitted by clause 7, the notice period in Order Form KL-2044 is replaced by 45 days."],
  ["replaces_earlier_paper", "The parties agree to terminate Order Form KL-2044 on the Start Date."],
  ["replaces_earlier_paper", "This Order Form is a replacement for Order Form KL-2044."],
  ["replaces_earlier_paper", "This Order Form, which Larkfield may cancel on 30 days' notice, replaces Order Form KL-2044."],
  ["replaces_earlier_paper", "Order Form KL-2044 is replaced by this Order Form, and Larkfield may extend the new term once."],
  ["replaces_earlier_paper", "This Order Form replaces Order Form KL-2044 from 3 May 2027."],
  ["amends_earlier_paper", "Order Form KL-2044 is amended so that Larkfield may terminate on 30 days' notice."],
  // the earlier term runs out and the same services go on under this paper
  ["renews_earlier_paper", "Order Form KL-2044 runs to the end of its term on 30 June 2027; this Order Form continues the support from the next day."],
  ["renews_earlier_paper", "Order Form KL-2044 runs until 30 June 2027, and this Order Form carries on the subscription from the following day."],
  ["renews_earlier_paper", "Order Form KL-2044 stays in place up to the end of its initial term, and this Order Form continues the licences after that."],
  ["renews_earlier_paper", "The term of Order Form KL-2044 finishes on 30 June 2027 and this Order Form continues the services from then on."],
  ["renews_earlier_paper", "Order Form KL-2044 expires at the close of its present term; this Order Form continues the support from then on."],
  ["renews_earlier_paper", "Order Form KL-2044 ran to the end of its first term, and this Order Form continues the support from then on."],
  // cut short, or two orders side by side: no renewal
  ["relation_unclear", "Order Form KL-2044 is terminated on 30 June 2027; this Order Form continues the services from the day after."],
  ["not_renewal", "Order Form KL-2044 runs until 30 June 2027, and this Order Form starts on 1 May 2027."],
  ["not_renewal", "Order Form KL-2044 runs to the end of its term on 30 June 2027 and is billed apart from this Order Form."],
];
for (const [want, text] of CASES) test(`${want ?? "none"}: ${text.slice(0, 100)}`, () => {
  const got = relationsOf([text])[0];
  if (want === "not_renewal") assert.ok(got === "relation_unclear" || got === "runs_alongside", String(got));
  else assert.equal(got, want);
});

test("a new party takes the order over, however the sentence is built", () => {
  for (const t of ["Order Form KL-2044 is assigned by Larkfield Mills Ltd to Ashdown Weaving Ltd.", "Larkfield Mills Ltd is released from Order Form KL-2044 and Ashdown Weaving Ltd assumes all of its rights and obligations."]) assert.equal(isNewParty(t), true, t);
  for (const t of ["Order Form KL-2044 may not be assigned by Larkfield to anyone.", "The ticket is assigned by the desk to an engineer."]) assert.equal(isNewParty(t), false, t);
});

test("this paper's own number is not an earlier paper", () => {
  assert.deepEqual(relationsOf(["Order Form No.: KL-3100", "Fees under Order Form KL-3100 are shown on page two."]), [null, null]);
});

test("the earlier term ends in one clause and this paper carries on in the next: a renewal, across a semicolon or a full stop", () => {
  const ends = "Order Form KL-2044 runs to the end of its term on 30 June 2027";
  const of = (...t: string[]): (Relation | null)[] => relationsOf(t);
  assert.deepEqual(of(`${ends};`, "this Order Form continues the support from the next day."), ["renews_earlier_paper", null]);
  assert.deepEqual(of("Order Form KL-2044 expires on 30 June 2027.", "This Order Form carries on the same subscription from the following day.")[0], "renews_earlier_paper");
  assert.equal(of("Order Form KL-2044 lapses at the close of its term;", "this Order Form continues the support from then on.")[0], "renews_earlier_paper");
  assert.equal(of("The current period of Order Form KL-2044 ends on 30 June 2027.", "This Order Form continues the support from 1 July 2027.")[0], "renews_earlier_paper");
  // nobody says that this paper follows on, the earlier one is cut short, or only a right is named
  assert.notEqual(of(`${ends}.`, "This Order Form starts on 1 May 2027.")[0], "renews_earlier_paper");
  assert.notEqual(of("Order Form KL-2044 is terminated on 30 June 2027;", "this Order Form continues the support from the next day.")[0], "renews_earlier_paper");
  assert.notEqual(of("Order Form KL-2044 expires on 30 June 2027.", "This Order Form may continue the support from the next day.")[0], "renews_earlier_paper");
  assert.notEqual(of("Order Form KL-2044 expires on 30 June 2027.", "This Order Form continues until 31 December 2028.")[0], "renews_earlier_paper");
});
