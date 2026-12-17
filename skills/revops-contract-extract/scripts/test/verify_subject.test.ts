/**
 * A quote can hold the claimed value and still not state the claimed field. Those claims get their own result, which is
 * not a pass. Every refusal here has a near miss that must keep passing.
 */
import assert from "node:assert/strict";
import { test } from "node:test";
import { defaultSchemaUrl, loadSchema } from "../lib/fields.ts";
import { DEFAULT_LIMITS, parseBytes } from "../lib/pipeline.ts";
import { type Claim, type ClaimResult, verifyClaims } from "../lib/verify_claims.ts";

const schema = loadSchema(defaultSchemaUrl());
async function result(text: string, quote: string, field: string | undefined, value: Claim["value"], type?: Claim["type"]): Promise<ClaimResult> {
  const doc = await parseBytes("t.md", new TextEncoder().encode(`# Order Form\n\n${text}\n`), DEFAULT_LIMITS);
  const claim: Claim = { id: "c", value, page: 1, quote };
  if (field !== undefined) claim.field = field;
  if (type !== undefined) claim.type = type;
  const [r] = verifyClaims(doc, [claim], schema);
  assert.equal(r?.checks.quote_found, true, quote);
  return r as ClaimResult;
}

type Row = [field: string, value: Claim["value"], quote: string, page: string];
/** The value is in the quote; the field is not what it states. */
const NOT_THE_FIELD: Row[] = [
  // a later term, another customer, an offer, an option, another rate
  ["term_length", 18, "each later term lasts 18 months", "The first term lasts 30 months and each later term lasts 18 months."],
  ["arr", "$71,000", "Other clients pay $71,000 a year", "Other clients pay $71,000 a year."],
  ["discount", 12, "the 12% student discount", "Speak to our team about the 12% student discount."],
  ["arr", "$9,000", "The annual fee is $9,000", "The annual fee is $9,000 if the client orders the gold plan."],
  ["price_uplift_cap", 6, "failure rate may not rise by more than 6%", "The failure rate may not rise by more than 6%."],
  // negated, or said not to be so
  ["term_length", 18, "The Initial Term is not 18 months", "The Initial Term is not 18 months; it is 30 months."],
  ["arr", "$48,000", "Annual Fee will not be $48,000", "The Annual Fee will not be $48,000 but $52,000."],
  ["payment_terms", "Net 20", "Invoices are never due net 20", "Invoices are never due net 20; they fall due net 50."],
  ["usage_commitment", "$70,000", "has made no commitment of $70,000", "Customer has made no commitment of $70,000."],
  ["billing_frequency", "quarterly in advance", "Fees are not billed quarterly in advance", "Fees are not billed quarterly in advance. They are billed monthly in arrears."],
  ["auto_renewal", true, "the subscription renews automatically each year", "It would be wrong to say that the subscription renews automatically each year."],
  // asked for, or turned down
  ["discount", 12, "a discount of 12%", "Customer requested a discount of 12%, which Provider declined."],
  ["free_months", 2, "two months free of charge", "The client wanted two months free of charge. The supplier did not agree."],
  ["payment_terms", "Net 90", "payment terms of Net 90", "Buyer proposed payment terms of Net 90 but Seller refused."],
  // only under a condition
  ["discount", 8, "a discount of 8% applies", "If Customer signs before June, a discount of 8% applies."],
  ["auto_renewal", true, "this Order renews automatically for one year", "Only if Customer chooses Plan C, this Order renews automatically for one year."],
  // struck out
  ["auto_renewal", true, "subscriptions renew automatically for a year", "The clause by which subscriptions renew automatically for a year is struck out."],
  // another paper
  ["term_length", 36, "Order Form Q-881 had an initial term of 36 months", "Order Form Q-881 had an initial term of 36 months. The Initial Term here is 12 months."],
  ["arr", "$30,000", "annual fee of $30,000 under the previous order", "Customer paid an annual fee of $30,000 under the previous order."],
  // the past, an option, a threshold, something beside the subscription
  ["arr", "$61,000", "The annual fee was $61,000", "The annual fee was $61,000 until the parties signed."],
  ["term_length", 48, "Customer may move to a term of 48 months", "Customer may move to a term of 48 months."],
  ["discount", 20, "Discounts over 20% are signed off by the board", "Discounts over 20% are signed off by the board."],
  ["auto_renewal", true, "It renews automatically for one year", "It renews automatically for one year if you opt for the standard plan."],
  ["start_date", "2026-04-15", "Onboarding starts on 15 April 2026", "Onboarding starts on 15 April 2026."],
  ["billing_frequency", "monthly in arrears", "Excess usage is invoiced monthly in arrears", "Excess usage is invoiced monthly in arrears."],
  // another subject with the same kind of value
  ["term_length", 36, "kept confidential for a period of 36 months", "Such data is kept confidential for a period of 36 months."],
  ["term_length", 12, "renews for further periods of 12 months", "After the Initial Term it renews for further periods of 12 months."],
  ["term_length", 12, "The renewal term is twelve (12) months", "The Initial Term is 36 months. The renewal term is twelve (12) months."],
  ["notice_period", "14 days", "may suspend access on 14 days' written notice", "Provider may suspend access on 14 days' written notice."],
  ["notice_period", "30 days", "breach is not cured within 30 days of written notice", "Either party may end this Order if a breach is not cured within 30 days of written notice."],
  ["arr", "$1,000,000", "aggregate liability is limited to $1,000,000 per year", "Provider's aggregate liability is limited to $1,000,000 per year."],
  ["arr", "$4,000", "The monthly fee is $4,000", "The monthly fee is $4,000."],
  ["monthly_fee", "$48,000", "an annual fee of $48,000", "Customer pays an annual fee of $48,000."],
  ["total_contract_value", "$48,000", "Customer pays an annual fee of $48,000", "Customer pays an annual fee of $48,000 for three years."],
  ["discount", 2, "Overdue sums carry interest at 2% per month", "Overdue sums carry interest at 2% per month."],
  ["price_uplift_cap", 4, "prices will rise by 4% on each renewal", "The prices will rise by 4% on each renewal."],
  ["price_escalator", 4, "prices may rise by at most 4% on renewal", "The prices may rise by at most 4% on renewal."],
  ["end_date", "2026-06-30", "This quote is valid until 30 June 2026", "This quote is valid until 30 June 2026."],
  ["start_date", "2026-02-09", "This Order Form is dated 9 February 2026", "This Order Form is dated 9 February 2026."],
  ["start_date", "2027-01-31", "The subscription ends on 31 January 2027", "The subscription ends on 31 January 2027."],
  ["customer_name", "Brack Systems Ltd", "Supplier: Brack Systems Ltd, London", "Supplier: Brack Systems Ltd, London"],
  ["list_price", "$64,000", "List price: $80,000. Net price: $64,000", "List price: $80,000. Net price: $64,000."],
  ["billing_frequency", "monthly in arrears", "Travel costs are invoiced monthly in arrears", "Travel costs are invoiced monthly in arrears."],
  ["payment_terms", "Net 15", "Partner pays Supplier net 15 days", "Partner pays Supplier net 15 days from invoice."],
  // turned down: passive or active, before or after the value, in the next sentence; or asked for and never answered
  ["discount", 14, "A discount of 14% was asked for by the buyer and turned down by the seller", "A discount of 14% was asked for by the buyer and turned down by the seller."],
  ["discount", 14, "A discount of 14% was sought and then denied", "A discount of 14% was sought and then denied."],
  ["discount", 14, "A discount of 14% was vetoed by the board", "A discount of 14% was vetoed by the board."],
  ["discount", 14, "The seller ruled out a discount of 14%", "The seller ruled out a discount of 14%."],
  ["discount", 14, "The seller would not grant a discount of 14%", "The seller would not grant a discount of 14%."],
  ["discount", 14, "The seller was not willing to accept a discount of 14%", "The seller was not willing to accept a discount of 14%."],
  ["discount", 14, "The buyer asked for a discount of 14%", "The buyer asked for a discount of 14%. The seller said no."],
  ["discount", 14, "A discount of 14% was raised on a call", "A discount of 14% was raised on a call. The seller dismissed the idea."],
  ["discount", 14, "A discount of 14% was offered and later withdrawn", "A discount of 14% was offered and later withdrawn."],
  ["discount", 14, "A discount of 14% was requested by the buyer", "A discount of 14% was requested by the buyer."],
  ["discount", 14, "The request for a discount of 14% was not granted", "The request for a discount of 14% was not granted."],
  ["discount", 14, "A discount of 14% is still under negotiation", "A discount of 14% is still under negotiation."],
  ["arr", "$58,000", "The buyer offered an annual fee of $58,000, which the seller threw out", "The buyer offered an annual fee of $58,000, which the seller threw out."],
  ["discount", 14, "The buyer pushed for a discount of 14%, and the seller did not move", "The buyer pushed for a discount of 14%, and the seller did not move."],
  ["discount", 14, "A discount of 14% could not be given", "A discount of 14% could not be given."],
  ["discount", 14, "The bid for a discount of 14% was overruled", "The bid for a discount of 14% was overruled."],
  // the yes is about another figure, or about something else
  ["discount", 14, "The buyer requested a discount of 14% and was granted 6%", "The buyer requested a discount of 14% and was granted 6%."],
  ["payment_terms", "Net 85", "The buyer asked for Net 85 and was granted Net 50", "The buyer asked for Net 85 and was granted Net 50."],
  ["discount", 14, "The buyer requested a discount of 14% and the delivery plan was agreed", "The buyer requested a discount of 14% and the delivery plan was agreed."],
  ["discount", 14, "The seller knocked a discount of 14% back", "The seller knocked a discount of 14% back."],
  ["discount", 14, "A discount of 14% met with a firm refusal", "A discount of 14% met with a firm refusal."],
  ["discount", 14, "The buyer floated a discount of 14%", "The buyer floated a discount of 14%."],
  ["discount", 14, "A discount of 14% was raised, yet the seller refused", "A discount of 14% was raised, yet the seller refused."],
  ["discount", 14, "A discount of 14% is out of the question", "A discount of 14% is out of the question."],
  ["discount", 14, "The buyer's wish is a discount of 14%", "The buyer's wish is a discount of 14%. The seller has not agreed to it."],
  ["payment_terms", "Net 85", "Payment terms of Net 85 were proposed by the buyer and knocked back by the seller", "Payment terms of Net 85 were proposed by the buyer and knocked back by the seller."],
];

/** True claims, each close to a refusal above. */
const THE_FIELD: Row[] = [
  ["term_length", 30, "The first term lasts 30 months", "The first term lasts 30 months and each later term lasts 18 months."],
  ["free_months", 1, "The first month is free", "The first month is free."],
  ["billing_frequency", "quarterly in advance", "We invoice quarterly in advance", "We invoice quarterly in advance."],
  ["price_uplift_cap", 6, "rates may not rise by more than 6%", "The subscription rates may not rise by more than 6%."],
  ["term_length", 30, "The Initial Term is 30 months, not 18 months", "The Initial Term is 30 months, not 18 months."],
  ["term_length", 24, "The term of this Order is no less than 24 months", "The term of this Order is no less than 24 months."],
  ["arr", "$52,000", "The Annual Fee is $52,000 and shall not change", "The Annual Fee is $52,000 and shall not change during the term."],
  ["payment_terms", "Net 50", "Invoices are due net 50, not net 20", "Invoices are due net 50, not net 20."],
  ["payment_terms", "Net 30", "payable no later than 30 days after the invoice date", "Each invoice is payable no later than 30 days after the invoice date."],
  ["usage_commitment", "$70,000", "minimum commitment of $70,000", "Customer makes a minimum commitment of $70,000, which is not refundable."],
  ["billing_frequency", "quarterly in advance", "Fees are billed quarterly in advance and are not refundable", "Fees are billed quarterly in advance and are not refundable."],
  ["discount", 12, "Provider grants a discount of 12%", "Provider grants a discount of 12% on the list price."],
  ["discount", 12, "a discount of 12% applies, as Customer requested", "To the subscription fees a discount of 12% applies, as Customer requested."],
  ["free_months", 2, "first two months are free of charge", "The first two months are free of charge."],
  ["auto_renewal", true, "renews automatically for one year unless cancelled", "This Order renews automatically for one year unless cancelled."],
  ["auto_renewal", true, "If neither party objects, this Order renews automatically", "If neither party objects, this Order renews automatically for a further year."],
  ["auto_renewal", false, "will lapse on the End Date and shall not renew", "The subscription will lapse on the End Date and shall not renew."],
  ["auto_renewal", false, "The automatic renewal clause is deleted", "The automatic renewal clause is deleted."],
  ["term_length", 36, "replaces Order Form Q-881 and has an initial term of 36 months", "This Order replaces Order Form Q-881 and has an initial term of 36 months."],
  ["notice_period", "45 days", "gives written notice at least 45 days before the term ends", "It renews unless a party gives written notice at least 45 days before the term ends."],
  ["arr", "$48,000", "Annual Fee of $48,000, billed in monthly parts of $4,000", "Customer pays an Annual Fee of $48,000, billed in monthly parts of $4,000."],
  ["monthly_fee", "$4,000", "The monthly fee is $4,000", "The monthly fee is $4,000."],
  ["total_contract_value", "$144,000", "total contract value is $144,000", "Over three years the total contract value is $144,000."],
  ["price_uplift_cap", 4, "prices may not rise by more than 4% on renewal", "The prices may not rise by more than 4% on renewal."],
  ["price_escalator", 4, "prices will increase by 4% on each anniversary", "The prices will increase by 4% on each anniversary."],
  ["end_date", "2027-01-31", "The subscription ends on 31 January 2027", "The subscription ends on 31 January 2027."],
  ["end_date", "2027-01-31", "runs from 1 February 2026 to 31 January 2027", "The term runs from 1 February 2026 to 31 January 2027."],
  ["start_date", "2026-02-01", "runs from 1 February 2026 to 31 January 2027", "The term runs from 1 February 2026 to 31 January 2027."],
  ["customer_name", "Brack Systems Ltd", "Customer: Brack Systems Ltd, London", "Customer: Brack Systems Ltd, London"],
  ["arr", "$66,000", "The annual fee was $61,000 and is now $66,000", "The annual fee was $61,000 and is now $66,000."],
  ["discount", 20, "a discount of 20%", "Fees include a discount of 20%, signed off by the board."],
  ["start_date", "2026-04-15", "The subscription and onboarding start on 15 April 2026", "The subscription and onboarding start on 15 April 2026."],
  ["billing_frequency", "quarterly in advance", "Invoices are sent quarterly in advance", "Invoices are sent quarterly in advance."],
  ["net_price", "$64,000", "List price: $80,000. Net price: $64,000", "List price: $80,000. Net price: $64,000."],
  ["term_length", 12, "The renewal term is twelve (12) months", "The renewal term is twelve (12) months from 1 July 2026."],
  ["customer_name", "Brack Systems Ltd", "Customer: Brack Systems Ltd", "Order Form No. Q-77120\nCustomer: Brack Systems Ltd\nOrder Date: 4 May 2026"],
  ["overage_rate", "$0.30", "usage above the allowance costs $0.30 per call", "All usage above the allowance costs $0.30 per call."],
  // asked for and agreed, or something else was turned down
  ["discount", 14, "A discount of 14% was requested by the buyer and granted by the seller", "A discount of 14% was requested by the buyer and granted by the seller."],
  ["discount", 14, "The buyer's request for 30% was turned down, and a discount of 14% was agreed", "The buyer's request for 30% was turned down, and a discount of 14% was agreed."],
  ["discount", 14, "A discount of 14% was agreed after a higher one was refused", "A discount of 14% was agreed after a higher one was refused."],
  ["discount", 14, "A discount of 14% applies", "A discount of 14% applies. The seller refused any further discount."],
  ["discount", 14, "The seller rejected the longer term and granted a discount of 14%", "The seller rejected the longer term and granted a discount of 14%."],
  ["discount", 14, "A discount of 14% applies to all fees and cannot be withdrawn", "A discount of 14% applies to all fees and cannot be withdrawn."],
  ["discount", 14, "The buyer declined the support plan and gets a discount of 14%", "The buyer declined the support plan and gets a discount of 14%."],
  ["discount", 14, "The seller approved the request for a discount of 14%", "The seller approved the request for a discount of 14%."],
  // what is refused stands in another clause
  ["term_length", 36, "The Initial Term is 36 months and early termination is not allowed", "The Initial Term is 36 months and early termination is not allowed."],
  ["arr", "$58,000", "The annual fee is $58,000 and refunds are not given", "The annual fee is $58,000 and refunds are not given."],
  ["payment_terms", "Net 35", "The buyer may reject faulty goods but shall pay all invoices Net 35", "The buyer may reject faulty goods but shall pay all invoices Net 35."],
  ["arr", "$58,000", "The seller may reject late orders and the annual fee is $58,000", "The seller may reject late orders and the annual fee is $58,000."],
  ["arr", "$58,000", "An annual fee of $58,000 applies and refunds will not be given", "An annual fee of $58,000 applies and refunds will not be given."],
  ["payment_terms", "Net 35", "Invoices are payable Net 35 and part payments are not accepted", "Invoices are payable Net 35 and part payments are not accepted."],
  ["payment_terms", "Net 35", "Invoices are payable Net 35", "Invoices are payable Net 35. The seller does not accept part payments."],
  ["payment_terms", "Net 35", "Invoices are payable Net 35 unless an invoice is rejected in good faith", "Invoices are payable Net 35 unless an invoice is rejected in good faith."],
  ["arr", "$58,000", "The annual fee is $58,000 and may be paid by card, which is never refused", "The annual fee is $58,000 and may be paid by card, which is never refused."],
];

test("a value that is there but does not state the field is not a pass", async () => {
  const wrong: string[] = [];
  for (const [field, value, quote, page] of NOT_THE_FIELD) {
    const r = await result(page, quote, field, value);
    if (r.pass) wrong.push(`${field} ${value}: ${page}`);
  }
  assert.deepEqual(wrong, []);
});

test("a true claim still passes", async () => {
  const wrong: string[] = [];
  for (const [field, value, quote, page] of THE_FIELD) {
    const r = await result(page, quote, field, value);
    if (!r.pass || r.result !== "pass") wrong.push(`${field} ${value}: ${page} (${r.reason})`);
  }
  assert.deepEqual(wrong, []);
});

test("each claim says which of the results it got", async () => {
  const mentions = await result("Customer requested a discount of 12%, which Provider declined.", "requested a discount of 12%", "discount", 12);
  assert.equal(mentions.result, "value_found_field_not_confirmed");
  assert.equal(mentions.pass, false);
  assert.equal(mentions.checks.value_in_quote, true);
  assert.match(mentions.reason, /turned down|asked for/);
  assert.equal((await result("The discount is 12% for this order.", "The discount is 12% for this order", "discount", 10)).result, "fail");
});

test("an amount that is only called a charge is confirmed as that, and the rest is named", async () => {
  const ask = async (page: string, quote: string, field: string | undefined) => {
    const doc = await parseBytes("t.txt", new TextEncoder().encode(`ORDER FORM\n\n${page}\n`), DEFAULT_LIMITS);
    return verifyClaims(doc, [{ id: "a", ...(field === undefined ? {} : { field }), value: "$31,000", page: 1, quote }], schema)[0];
  };
  const yearly = await ask("$31,000 is the charge for the services.", "$31,000 is the charge for the services", "arr");
  assert.equal(yearly?.pass, false);
  assert.equal(yearly?.result, "value_found_field_not_confirmed");
  assert.match(yearly?.confirmed ?? "", /charge/);
  assert.match(yearly?.unconfirmed ?? "", /year/);
  const other = await ask("$31,000 is the limit of our liability.", "$31,000 is the limit of our liability", "arr");
  assert.equal(other?.confirmed, undefined);
  const monthly = await ask("The charge is $31,000 per month.", "The charge is $31,000 per month", "arr");
  assert.equal(monthly?.confirmed, undefined, "the sentence says what it is, and it is not yearly");
  assert.equal((await ask("$31,000 is the charge for the services.", "$31,000 is the charge for the services", undefined))?.pass, true);
});

test("a claim with no field passes on its value, and says that is all it checked", async () => {
  const r = await result("The monthly fee is $4,000.", "The monthly fee is $4,000", undefined, "$4,000", "money");
  assert.equal(r.pass, true);
  assert.match(r.reason, /no field/);
});

test("a table cell is confirmed by its own row label or column heading, not by another one", async () => {
  const table = "| Item | Annual Fee | Monthly Fee |\n|---|---|---|\n| Platform seats | $48,000 | $4,000 |";
  const row = "Platform seats | $48,000 | $4,000";
  assert.equal((await result(table, row, "arr", "$48,000")).pass, true);
  assert.equal((await result(table, row, "monthly_fee", "$4,000")).pass, true);
  assert.equal((await result(table, row, "arr", "$4,000")).pass, false);
  assert.equal((await result(table, row, "monthly_fee", "$48,000")).pass, false);
});
