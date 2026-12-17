import type { Approved, Quote } from "./types.ts";
import type { Approval, Priced } from "./engine.ts";
import { approvalCovers, BOUND_BASES, PAYMENT_TERMS_APPROVER } from "./engine.ts";
import { canonicalJson, sha256 } from "./esign.ts";
import type { WordingPolicy } from "./wording.ts";
import { DEFAULT_WORDING_POLICY, speaksForCustomLines, speaksForSpecialTerms, withoutFacts } from "./wording.ts";
import { approverRank, titlesGiven } from "./ranks.ts";

/**
 * Approvals bound to what they saw. A quote's content hash is the SHA-256 of the canonical JSON of what sets its money
 * and who it is for: currency, term, start date, customer values, special terms, and each year's priced lines and nets
 * with the totals. Approvals, signatories, document values and sections are left out, so adding an approval or a signer
 * does not move it, and any change to a priced line does. An approval with `quote_hash` holds only while the hash is
 * the same; one with `expires_on` holds only for a quote starting on or before that day. A stale approval releases nothing.
 */

const usageTerms = (quote: Quote) => quote.years.flatMap((year) => year.lines.filter((line) => line.overage_unit_price !== undefined || line.unused_commitment !== undefined)
  .map((line) => ({ year: year.key, sku: line.sku, overage_unit_price: line.overage_unit_price ?? null, unused_commitment: line.unused_commitment ?? null })));

const lineStarts = (priced: Priced) => priced.years.flatMap((year) => year.lines.flatMap((one, index) => (one.starts_on === undefined ? [] : [{ year: year.key, line: index + 1, starts_on: one.starts_on }])));

export function quoteHash(quote: Quote, priced: Priced): string {
  return sha256(canonicalJson({
    currency: quote.currency, term_months: quote.term_months, start_on: quote.start_on, customer: quote.customer, special_terms: quote.special_terms,
    // usage terms bind too, only when a quote has any, so the hash of every other quote is unchanged
    ...(usageTerms(quote).length === 0 ? {} : { usage_terms: usageTerms(quote) }),
    // the billing terms, a line's start inside a year and how part years are priced bind the same way
    ...(quote.billing === undefined ? {} : { billing: quote.billing }),
    ...(quote.proration === undefined ? {} : { proration: quote.proration }),
    ...(lineStarts(priced).length === 0 ? {} : { line_starts: lineStarts(priced) }),
    ...(quote.renewal_uplift_percent === undefined ? {} : { renewal_uplift_percent: quote.renewal_uplift_percent }),
    years: priced.years.map((year) => ({ key: year.key, label: year.label, period: year.period, months: year.months, net_minor: year.net_minor, lines: year.lines.map((one) => ({ line: one.line, list_minor: one.list_minor, discount_minor: one.discount_minor, total_minor: one.total_minor })) })),
    totals: priced.totals,
  }));
}

/** The quote hash taken without the exempt facts (wording.ts EXEMPT). */
export const termsHash = (quote: Quote, priced: Priced): string => quoteHash(withoutFacts(quote), priced);

/** Why an approval that matches a discount still does not hold for this quote, or null. */
export function bindingProblem(given: Approved, hash: string, startOn: string | null, wordingHash?: string, terms?: string): string | null {
  if (given.expires_on !== undefined) {
    if (startOn === null) return `it expires on ${given.expires_on}, and the quote has no start date to check that against`;
    if (given.expires_on < startOn) return `it expired on ${given.expires_on}, before the quote's start date ${startOn}`;
  }
  // terms_hash is the quote hash without the facts that are not terms: with it, a new PO number or contact changes nothing.
  if (given.terms_hash !== undefined) {
    if (terms !== undefined && given.terms_hash !== terms) return `it was given for terms_hash ${given.terms_hash.slice(0, 12)}..., and this quote's is ${terms.slice(0, 12)}...: the commercial terms changed since it was approved`;
  } else if (given.quote_hash !== undefined && given.quote_hash !== hash) return `it was given for quote_hash ${given.quote_hash.slice(0, 12)}..., and this quote's is ${hash.slice(0, 12)}...: the priced quote changed since it was approved`;
  if (wordingHash !== undefined && given.wording_hash !== undefined && given.wording_hash !== wordingHash) return `it was given for wording_hash ${given.wording_hash.slice(0, 12)}..., and this quote's is ${wordingHash.slice(0, 12)}...: the wording changed since it was approved`;
  return null;
}

/** What the deal desk releases, rather than a rank. */
const DESK: ReadonlySet<Approval["basis"]> = new Set<Approval["basis"]>(["special_term", "custom_line", "upgrade_credit", "giveaway"]);

/** Why an approval that matches cannot release this need: it does not say what it saw, or its title is not one that may. */
export function rankProblem(given: Approved, need: Approval, policy: WordingPolicy = DEFAULT_WORDING_POLICY): string | null {
  if (BOUND_BASES.has(need.basis) && given.terms_hash === undefined && given.quote_hash === undefined) return `it names no terms_hash, so it does not say which price and quantity it approved (${need.note ?? need.sku}): copy terms_hash from the pending entry`;
  if (DESK.has(need.basis)) {
    const custom = need.basis === "custom_line";
    const wanted = [...policy.special_terms_approver, ...(custom ? policy.custom_lines_approver : [])];
    return (custom ? speaksForCustomLines : speaksForSpecialTerms)(given, policy) ? null : `"${titlesGiven(given).join('", "')}" is not the approver this needs: it needs ${wanted.join(" or ")}, given as role`;
  }
  if (need.approver === undefined) return null;
  // Finance as a department, or any title, may approve payment terms unless the rule names a ranked title.
  if (need.basis === "payment_terms" && need.approver === PAYMENT_TERMS_APPROVER) return null;
  // A limit naming a title with no rank releases nothing: fail closed, and say why.
  const needed = approverRank(need.approver);
  if (needed === null) return `the limit names "${need.approver}", which has no rank; name a title such as Manager, Director, VP Sales, CRO, CFO or CEO in the rule`;
  // The highest of the titles given: one person may hold two.
  const ranked = titlesGiven(given).map((one) => ({ title: one, rank: approverRank(one) })).sort((a, b) => (b.rank ?? -1) - (a.rank ?? -1))[0]!;
  const { title, rank: got } = ranked;
  if (got === null) return `approver not recognised: "${title}" has no rank; give the approver's title as role (this discount needs ${need.approver})`;
  if (got < needed) return `"${title}" ranks below the approver this discount needs: it needs ${need.approver}`;
  return null;
}

export interface Refused { year: string; sku: string; discount_percent: string; by: string; reason: string }
export interface ApprovalCheck { quote_hash: string; terms_hash: string; pending: Approval[]; refused: Refused[] }

/** What still waits for approval once each approval's binding is checked, and every matching approval refused, with why. */
export function checkApprovals(quote: Quote, priced: Priced, wordingHash?: string, policy?: WordingPolicy): ApprovalCheck {
  const hash = quoteHash(quote, priced);
  const terms = termsHash(quote, priced);
  const refused: Refused[] = [];
  for (const given of quote.approved) {
    const need = priced.approvals.find((one) => approvalCovers(given, one));
    if (need === undefined) continue;
    const reason = bindingProblem(given, hash, quote.start_on, wordingHash, terms) ?? rankProblem(given, need, policy);
    if (reason !== null) refused.push({ year: given.year, sku: given.sku, discount_percent: given.discount_percent, by: given.by, reason });
  }
  const holds = (given: Approved, need: Approval) => approvalCovers(given, need) && bindingProblem(given, hash, quote.start_on, wordingHash, terms) === null && rankProblem(given, need, policy) === null;
  return { quote_hash: hash, terms_hash: terms, pending: priced.approvals.filter((need) => !quote.approved.some((given) => holds(given, need))), refused };
}

/** The approval that holds for a discount, if any, and one that matches it but was refused. */
export function approvalFor(quote: Quote, need: Approval, hash: string, wordingHash?: string, terms?: string, policy?: WordingPolicy): { held?: Approved; refused?: { given: Approved; reason: string } } {
  const matching = quote.approved.filter((given) => approvalCovers(given, need));
  const problem = (given: Approved) => bindingProblem(given, hash, quote.start_on, wordingHash, terms) ?? rankProblem(given, need, policy);
  const held = matching.find((given) => problem(given) === null);
  if (held !== undefined) return { held };
  const first = matching[0];
  return first === undefined ? {} : { refused: { given: first, reason: problem(first)! } };
}
