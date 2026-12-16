/** The quote check must still refuse wrong values on every path that accepts a value read from a sentence. */
import assert from "node:assert/strict";
import { test } from "node:test";
import { defaultSchemaUrl, loadSchema } from "../lib/fields.ts";
import { DEFAULT_LIMITS, parseBytes } from "../lib/pipeline.ts";
import { type Claim, verifyClaims } from "../lib/verify_claims.ts";

const schema = loadSchema(defaultSchemaUrl());
async function check(text: string, quote: string, field: string, value: Claim["value"]): Promise<boolean> {
  const doc = await parseBytes("t.md", new TextEncoder().encode(`# Order Form\n\n${text}\n`), DEFAULT_LIMITS);
  const [r] = verifyClaims(doc, [{ id: "c", field, value, page: 1, quote }], schema);
  assert.equal(r?.checks.quote_found, true, quote);
  return r?.pass === true;
}

const EXTENDS = "Upon expiry this Order shall be extended for additional twelve-month periods unless either party gives notice.";
const CASES: [string, string, string, Claim["value"], boolean][] = [
  // yes/no from a renewal sentence
  [EXTENDS, EXTENDS, "auto_renewal", true, true],
  [EXTENDS, EXTENDS, "auto_renewal", false, false],
  ["This Order shall not be extended for additional twelve-month periods.", "be extended for additional twelve-month periods", "auto_renewal", true, false],
  ["This Order renews automatically for one year.", "This Order renews automatically for one year", "auto_renewal", false, false],
  ["The renewal shall not be automatic and needs a signed order.", "The renewal shall not be automatic and needs a signed order", "auto_renewal", true, false],
  // a struck clause is a no; a replaced one is not
  ["Section 8 (Automatic Renewal) is hereby deleted in its entirety.", "Section 8 (Automatic Renewal) is hereby deleted in its entirety", "auto_renewal", false, true],
  ["Section 8 (Automatic Renewal) is hereby deleted and replaced with the following.", "Section 8 (Automatic Renewal) is hereby deleted and replaced", "auto_renewal", false, false],
  ["Section 8 (Automatic Renewal) is hereby deleted and replaced with the following.", "Section 8 (Automatic Renewal) is hereby deleted", "auto_renewal", false, false],
  ["Section 9 (Publicity) is deleted. This Order renews automatically for one year.", "Section 9 (Publicity) is deleted. This Order renews automatically", "auto_renewal", false, false],
  // billing
  ["Fees are invoiced quarterly in advance.", "Fees are invoiced quarterly in advance", "billing_frequency", "quarterly in advance", true],
  ["Fees are invoiced quarterly in advance.", "Fees are invoiced quarterly in advance", "billing_frequency", "monthly in advance", false],
  ["Fees are invoiced quarterly in advance.", "Fees are invoiced quarterly in advance", "billing_frequency", "quarterly in arrears", false],
  ["Fees are invoiced quarterly in advance.", "Fees are invoiced quarterly in advance", "billing_frequency", "quarterly", false],
  // a short quote that is a whole line
  ["Billed monthly.", "Billed monthly", "billing_frequency", "monthly", true],
  ["Billed monthly.", "Billed monthly", "billing_frequency", "annually", false],
  ["Billed monthly. Payment due on receipt.", "Billed monthly.", "billing_frequency", "monthly", true],
  ["Billed monthly. Payment due on receipt.", "Billed monthly.", "billing_frequency", "annually", false],
  ["The notice is 60 days before the end.", "60 days", "notice_period", 60, false],
  // a value's own table cell
  ["| Item | Terms |\n|---|---|\n| Payment | 30 days from invoice date |", "Payment | 30 days from invoice date", "payment_terms", "Net 30", true],
  ["| Item | Terms |\n|---|---|\n| Payment | 30 days from invoice date |", "Payment | 30 days from invoice date", "payment_terms", "Net 60", false],
  // days read with the words around the quote
  ["Invoices are payable within sixty (60) days of the invoice date.", "Invoices are payable within sixty (60) days", "payment_terms", "Net 60", true],
  ["Invoices are payable within sixty (60) days of the invoice date.", "within sixty (60) days of the invoice date", "payment_terms", "Net 30", false],
  ["Support replies within thirty (30) days of the ticket date.", "within thirty (30) days of the ticket date", "payment_terms", "Net 30", false],
  // free months
  ["The first three months of the subscription are free of charge.", "The first three months of the subscription are free of charge", "free_months", 3, true],
  ["The first three months of the subscription are free of charge.", "The first three months of the subscription are free of charge", "free_months", 2, false],
  // plain wording of a true value, each with false claims on the same words
  ["Due date: invoice date plus 35 days.", "Due date: invoice date plus 35 days", "payment_terms", "Net 35", true],
  ["Due date: invoice date plus 35 days.", "Due date: invoice date plus 35 days", "payment_terms", "Net 30", false],
  ["Delivery: order date plus 35 days.", "Delivery: order date plus 35 days", "payment_terms", "Net 35", false],
  ["Late fees start at the invoice date plus 35 days.", "Late fees start at the invoice date plus 35 days", "payment_terms", "Net 35", false],
  ["Each invoice shall fall due 40 days from the date thereof.", "Each invoice shall fall due 40 days from the date thereof", "payment_terms", "Net 40", true],
  ["Each invoice shall fall due 40 days from the date thereof.", "Each invoice shall fall due 40 days from the date thereof", "payment_terms", "Net 45", false],
  ["Each report shall fall due 40 days from the date thereof.", "Each report shall fall due 40 days from the date thereof", "payment_terms", "Net 40", false],
  ["Either party may stop the renewal by notice 4 or more months before the end date.", "by notice 4 or more months before the end date", "notice_period", 4, true],
  ["Either party may stop the renewal by notice 4 or more months before the end date.", "by notice 4 or more months before the end date", "notice_period", 3, false],
  ["Either party may stop the renewal by notice 4 or more months before the end date.", "by notice 4 or more months before the end date", "term_length", 4, false],
  ["A payment period of 35 days from the date of invoice is agreed.", "A payment period of 35 days from the date of invoice is agreed", "payment_terms", "Net 35", true],
  ["A payment period of 35 days from the date of invoice is agreed.", "A payment period of 35 days from the date of invoice is agreed", "payment_terms", "Net 30", false],
  ["The guarantee falls due upon expiry of 35 days after delivery.", "The guarantee falls due upon expiry of 35 days after delivery", "payment_terms", "Net 35", false],
  ["Any renewal clause in the general terms is not to be applied to this order.", "Any renewal clause in the general terms is not to be applied to this order", "auto_renewal", false, true],
  ["Any renewal clause in the general terms is not to be applied to this order.", "Any renewal clause in the general terms is not to be applied to this order", "auto_renewal", true, false],
  ["An objection must arrive 70 days before the last day of the term; failing that, a new period of 12 months follows.", "failing that, a new period of 12 months follows", "auto_renewal", true, true],
  ["An objection must arrive 70 days before the last day of the term; failing that, a new period of 12 months follows.", "failing that, a new period of 12 months follows", "auto_renewal", false, false],
  ["This licence renews by itself for further one-year terms.", "This licence renews by itself for further one-year terms", "auto_renewal", true, true],
  ["This licence renews by itself for further one-year terms.", "This licence renews by itself for further one-year terms", "auto_renewal", false, false],
  ["This licence never renews by itself for further one-year terms.", "renews by itself for further one-year terms", "auto_renewal", true, false],
  ["No licence renews by itself for further one-year terms.", "No licence renews by itself for further one-year terms", "auto_renewal", true, false],
  ["Fees are invoiced once per Contract Year at the start of that year.", "Fees are invoiced once per Contract Year at the start of that year", "billing_frequency", "annually in advance", true],
  ["Fees are invoiced once per Contract Year at the start of that year.", "Fees are invoiced once per Contract Year at the start of that year", "billing_frequency", "annually in arrears", false],
  ["Fees are invoiced once per Contract Year at the start of that year.", "Fees are invoiced once per Contract Year at the start of that year", "billing_frequency", "upfront", false],
  ["Usage is reviewed once per Contract Year at the start of that year.", "Usage is reviewed once per Contract Year at the start of that year", "billing_frequency", "annually in advance", false],
  ["The annual fee is payable in two equal instalments, one at the start of each Contract Year and one at its midpoint.", "payable in two equal instalments, one at the start of each Contract Year and one at its midpoint", "billing_frequency", "semi-annually in advance", true],
  ["The annual fee is payable in two equal instalments, one at the start of each Contract Year and one at its midpoint.", "payable in two equal instalments, one at the start of each Contract Year and one at its midpoint", "billing_frequency", "annually in advance", false],
  ["The fee is payable once, for the whole term, in advance.", "payable once, for the whole term, in advance", "billing_frequency", "annually in advance", false],
  ["Message credits are use-it-or-lose-it.", "Message credits are use-it-or-lose-it", "unused_commitment_rollover", false, true],
  ["Message credits are use-it-or-lose-it.", "Message credits are use-it-or-lose-it", "unused_commitment_rollover", true, false],
  ["Unconsumed credits shall be added to the allowance for the next Contract Year.", "Unconsumed credits shall be added to the allowance for the next Contract Year", "unused_commitment_rollover", true, true],
  ["Unconsumed credits shall be added to the allowance for the next Contract Year.", "Unconsumed credits shall be added to the allowance for the next Contract Year", "unused_commitment_rollover", false, false],
  ["Unconsumed credits shall not be added to the allowance for the next Contract Year.", "Unconsumed credits shall not be added to the allowance for the next Contract Year", "unused_commitment_rollover", true, false],
  ["Unused holiday days carry over into the next year for staff.", "holiday days carry over into the next year", "auto_renewal", true, false],
  ["Free months: 4, applied at the start.", "Free months: 4", "free_months", 4, true],
  ["Free months: 4, applied at the start.", "Free months: 4", "free_months", 3, false],
  ["Free seats: 4, applied at the start.", "Free seats: 4", "free_months", 4, false],
  ["Term in months: 18", "Term in months: 18", "free_months", 18, false],
];

for (const [text, quote, field, value, want] of CASES) {
  test(`${field} = ${String(value)} is ${want ? "accepted" : "refused"} for "${quote.slice(0, 60)}"`, async () => {
    assert.equal(await check(text, quote, field, value), want, text);
  });
}
