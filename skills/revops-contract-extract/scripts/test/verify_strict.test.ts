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
];

for (const [text, quote, field, value, want] of CASES) {
  test(`${field} = ${String(value)} is ${want ? "accepted" : "refused"} for "${quote.slice(0, 60)}"`, async () => {
    assert.equal(await check(text, quote, field, value), want, text);
  });
}
