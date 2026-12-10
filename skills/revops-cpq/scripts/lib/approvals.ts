import type { Approved, Quote } from "./types.ts";
import type { Approval, Priced } from "./engine.ts";
import { approvalCovers } from "./engine.ts";
import { canonicalJson, sha256 } from "./esign.ts";

/**
 * Approvals bound to what they saw. A quote's content hash is the SHA-256 of the canonical JSON of what sets its money
 * and who it is for: currency, term, start date, customer values, special terms, and each year's priced lines and nets
 * with the totals. Approvals, signatories, document values and sections are left out, so adding an approval or a signer
 * does not move it, and any change to a priced line does. An approval with `quote_hash` holds only while the hash is
 * the same; one with `expires_on` holds only for a quote starting on or before that day. A stale approval releases nothing.
 */

export function quoteHash(quote: Quote, priced: Priced): string {
  return sha256(canonicalJson({
    currency: quote.currency, term_months: quote.term_months, start_on: quote.start_on, customer: quote.customer, special_terms: quote.special_terms,
    years: priced.years.map((year) => ({ key: year.key, label: year.label, period: year.period, months: year.months, net_minor: year.net_minor, lines: year.lines.map((one) => ({ line: one.line, list_minor: one.list_minor, discount_minor: one.discount_minor, total_minor: one.total_minor })) })),
    totals: priced.totals,
  }));
}

/** Why an approval that matches a discount still does not hold for this quote, or null. */
export function bindingProblem(given: Approved, hash: string, startOn: string | null): string | null {
  if (given.expires_on !== undefined) {
    if (startOn === null) return `it expires on ${given.expires_on}, and the quote has no start date to check that against`;
    if (given.expires_on < startOn) return `it expired on ${given.expires_on}, before the quote's start date ${startOn}`;
  }
  if (given.quote_hash !== undefined && given.quote_hash !== hash) return `it was given for quote_hash ${given.quote_hash.slice(0, 12)}..., and this quote's is ${hash.slice(0, 12)}...: the priced quote changed since it was approved`;
  return null;
}

export interface Refused { year: string; sku: string; discount_percent: string; by: string; reason: string }
export interface ApprovalCheck { quote_hash: string; pending: Approval[]; refused: Refused[] }

/** What still waits for approval once each approval's binding is checked, and every matching approval refused, with why. */
export function checkApprovals(quote: Quote, priced: Priced): ApprovalCheck {
  const hash = quoteHash(quote, priced);
  const refused: Refused[] = [];
  for (const given of quote.approved) {
    if (!priced.approvals.some((need) => approvalCovers(given, need))) continue;
    const reason = bindingProblem(given, hash, quote.start_on);
    if (reason !== null) refused.push({ year: given.year, sku: given.sku, discount_percent: given.discount_percent, by: given.by, reason });
  }
  const holds = (given: Approved, need: Approval) => approvalCovers(given, need) && bindingProblem(given, hash, quote.start_on) === null;
  return { quote_hash: hash, pending: priced.approvals.filter((need) => !quote.approved.some((given) => holds(given, need))), refused };
}

/** The approval that holds for a discount, if any, and one that matches it but was refused. */
export function approvalFor(quote: Quote, need: Approval, hash: string): { held?: Approved; refused?: { given: Approved; reason: string } } {
  const matching = quote.approved.filter((given) => approvalCovers(given, need));
  const held = matching.find((given) => bindingProblem(given, hash, quote.start_on) === null);
  if (held !== undefined) return { held };
  const first = matching[0];
  return first === undefined ? {} : { refused: { given: first, reason: bindingProblem(first, hash, quote.start_on)! } };
}
