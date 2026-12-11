/**
 * Citation check: does each quoted text exist on the page the claim names (whitespace, case, quote and dash
 * variants ignored, never inside a larger word or number), is the quote long enough to locate the value, and
 * does the value parsed from the quote by the field's type equal the claim (amount and currency, percent,
 * months, days, "Net N", date)? A yes claim fails when its sentence negates it. Every claim gets pass or fail. Pure.
 */
import type { FieldSpec, Schema } from "./fields.ts";
import { answerAfter, negatedBefore, sentenceStart } from "./fields.ts";
import { findAllLoose, findLoose, normalizeSpace } from "./loose.ts";
import type { DocumentJson } from "./model.ts";
import type { DateOrder, ValueType } from "./values.ts";
import { finderFor, findDates, findMoney, findPaymentTerms, findPaymentTermsText, numbersIn } from "./values.ts";

export interface Claim {
  id: string;
  field?: string;
  type?: ValueType;
  value: string | number | boolean;
  page: number;
  quote: string;
}

export interface ClaimResult {
  id: string;
  field?: string;
  page: number;
  pass: boolean;
  checks: { page_exists: boolean; quote_found: boolean; value_in_quote: boolean };
  reason: string;
  found_on_pages?: number[];
  span?: { start: number; end: number };
}

const CLAIM_KEYS = new Set(["id", "field", "type", "value", "page", "quote"]);

export function validateClaims(raw: unknown): Claim[] {
  const list = Array.isArray(raw) ? raw : (raw as { claims?: unknown } | null)?.claims;
  if (!Array.isArray(list)) throw new Error('claims file must be a list of claims or {"claims": [...]}');
  if (list.length > 2000) throw new Error("more than 2000 claims");
  return list.map((item, i) => {
    const at = `claims[${i}]`;
    if (typeof item !== "object" || item === null) throw new Error(`${at} must be an object`);
    const o = item as Record<string, unknown>;
    const unknown = Object.keys(o).filter((k) => !CLAIM_KEYS.has(k));
    if (unknown.length > 0) throw new Error(`${at}: unknown key(s) ${unknown.join(", ")} (allowed: id, field, type, value, page, quote)`);
    if (!["string", "number", "boolean"].includes(typeof o["value"])) throw new Error(`${at}.value must be a string, number or boolean`);
    if (typeof o["page"] !== "number" || !Number.isInteger(o["page"])) throw new Error(`${at}.page must be an integer`);
    if (typeof o["quote"] !== "string" || o["quote"].trim() === "") throw new Error(`${at}.quote must be non-empty text copied from the page`);
    if (o["quote"].length > 4000) throw new Error(`${at}.quote is over 4000 characters; quote the sentence that holds the value`);
    const claim: Claim = { id: typeof o["id"] === "string" ? o["id"] : `claim_${i + 1}`, value: o["value"] as Claim["value"], page: o["page"], quote: o["quote"] };
    if (typeof o["field"] === "string") claim.field = o["field"];
    if (typeof o["type"] === "string") claim.type = o["type"] as ValueType;
    return claim;
  });
}

const STOP = new Set(["the", "and", "for", "per", "with", "from", "that", "this", "are", "was", "net"]);
const NUMERIC = /^[-+]?(?:[A-Z]{3}\s?|US\$|[$€£¥])?\s?\d[\d,]*(?:\.\d+)?\s?(?:%|[A-Z]{3})?$/;
/** A quote shorter than this (and without the field's label) is too small to show where a value comes from. */
export const MIN_QUOTE_CHARS = 20;
export const MIN_QUOTE_WORDS = 4;

function phrasesFor(field: string | undefined, schema: Schema | null): FieldSpec | undefined {
  return field === undefined ? undefined : schema?.fields.find((f) => f.name === field);
}

/** A quote must be long enough to locate the value, or name the field's label or phrase. */
function quoteLongEnough(quote: string, spec: FieldSpec | undefined): boolean {
  const norm = normalizeSpace(quote);
  if (norm.length >= MIN_QUOTE_CHARS || norm.split(" ").length >= MIN_QUOTE_WORDS) return true;
  // "Net 45" names its own meaning; a bare "6" or "$5" does not.
  if ((spec?.type === "payment_terms" || /^net\s*\d/i.test(norm)) && findPaymentTerms(norm).length > 0) return true;
  const words = [...(spec?.labels ?? []), ...(spec?.true_phrases ?? []), ...(spec?.false_phrases ?? []), ...(spec?.phrases ?? [])];
  return words.some((w) => findLoose(quote, w) !== null);
}

/**
 * A negation in the same clause before the hit ("shall not renew automatically", "unless agreed, renews..."). Only
 * text before the quote counts: "renews automatically unless either party gives notice" is an auto-renewal.
 */
function negatedInClause(text: string, at: number): boolean {
  const clause = text.slice(sentenceStart(text, at), at).split(/[,;:]/).pop() ?? "";
  return /\b(not|no|never|neither|nor|without|unless)\b|n't\b/i.test(clause);
}

function inferType(value: Claim["value"], spec: FieldSpec | undefined, type: ValueType | undefined): ValueType | undefined {
  if (type !== undefined) return type;
  if (spec !== undefined) return spec.type;
  if (typeof value === "boolean") return "boolean";
  const v = String(value).trim();
  if (/^\d{4}-\d{2}-\d{2}$/.test(v)) return "date";
  if (/^net\s*\d+$/i.test(v)) return "payment_terms";
  if (/%$/.test(v)) return "percent";
  if (findMoney(v).length > 0) return "money";
  return undefined;
}

function sameDecimal(a: string, b: string): boolean {
  return Number(a) === Number(b) && Number.isFinite(Number(a));
}

/**
 * Whether `value` is stated in `text`, by the value's type. `context` is the page text and `at` the quote's start,
 * for checks that need the whole sentence (a negation cropped out of the quote).
 */
export function valueInText(value: Claim["value"], text: string, type: ValueType | undefined, spec: FieldSpec | undefined, context?: { page: string; at: number; dateOrder?: DateOrder }): { ok: boolean; why: string } {
  const norm = normalizeSpace(text).toLowerCase();
  const kind = inferType(value, spec, type);
  if (typeof value === "boolean" || kind === "boolean") {
    if (spec === undefined || spec.type !== "boolean") return { ok: false, why: "a yes/no value needs a field with true/false phrases (set claim.field)" };
    const has = (list: string[] | undefined): boolean => (list ?? []).some((p) => findLoose(text, p) !== null);
    const negatedTrue = (spec.true_phrases ?? []).some((p) => findAllLoose(text, p).some((hit) => negatedBefore(text, hit.start)));
    const answeredNo = (spec.true_phrases ?? []).some((p) => findAllLoose(text, p).some((hit) => answerAfter(text.slice(hit.end).split("\n")[0] ?? "")?.value === false));
    // The quote may crop a negation: check the clause on the page that leads into it.
    const croppedNegation = context !== undefined && negatedInClause(context.page, context.at);
    const negative = has(spec.false_phrases) || negatedTrue || answeredNo;
    const truthy = value === true || value === "true" || value === "yes";
    if (truthy) {
      if (negative || croppedNegation) return { ok: false, why: "the quote, or the sentence it comes from, states the negative" };
      return has(spec.true_phrases) ? { ok: true, why: "" } : { ok: false, why: "no phrase for 'yes' in the quote" };
    }
    return negative || croppedNegation ? { ok: true, why: "" } : { ok: false, why: "no phrase for 'no' in the quote" };
  }
  const asString = String(value).trim();
  const options = context?.dateOrder === undefined ? {} : { dateOrder: context.dateOrder };
  if (kind === "date") {
    const dates = findDates(text, options);
    if (dates.some((d) => d.value === asString && d.ambiguous === undefined)) return { ok: true, why: "" };
    const unclear = dates.find((d) => d.ambiguous !== undefined);
    return { ok: false, why: unclear !== undefined ? `the date is ambiguous: ${unclear.ambiguous}` : `no date equal to ${asString} in the quote` };
  }
  if (kind === "money") {
    const claimed = typeof value === "number" ? { value: String(value), currency: undefined } : findMoney(asString)[0] ?? (NUMERIC.test(asString) ? { value: asString.replace(/[^\d.]/g, ""), currency: undefined } : undefined);
    if (claimed === undefined) return { ok: false, why: `"${asString}" is not an amount` };
    const found = findMoney(text);
    const match = found.find((m) => sameDecimal(m.value as string, claimed.value as string));
    if (match === undefined) return { ok: false, why: `no amount equal to ${claimed.value} in the quote (amounts there: ${found.map((m) => m.display).join(", ") || "none"})` };
    if (match.ambiguous !== undefined) return { ok: false, why: `the amount is ambiguous: ${match.ambiguous}` };
    if (claimed.currency !== undefined && claimed.currency !== match.currency) return { ok: false, why: `currency differs: the claim says ${claimed.currency}, the quote says ${match.currency}` };
    if (spec?.total === true && match.unit !== undefined) return { ok: false, why: `the quoted amount is ${match.unit}, not a total` };
    return { ok: true, why: "" };
  }
  const typed = kind === "percent" || kind === "duration" || kind === "days" || kind === "count" || kind === "payment_terms" ? finderFor(kind, options) : null;
  if (typed !== null) {
    const found = typed(text);
    if (kind === "payment_terms") {
      const want = normalizeSpace(asString).toLowerCase();
      if (found.some((m) => String(m.value).toLowerCase() === want)) return { ok: true, why: "" };
      // A worded term ("Annual upfront") is checked as written: the quote must contain it after a payment label.
      const label = /\bpayment(?:\s+terms?)?\s*[:\-–]\s*/i.exec(text);
      const after = label === null ? "" : normalizeSpace(text.slice(label.index + label[0].length));
      const worded = findPaymentTermsText(after)[0];
      if (worded !== undefined && normalizeSpace(String(worded.value)).toLowerCase() === want) return { ok: true, why: "" };
      return { ok: false, why: `no payment term equal to "${asString}" in the quote` };
    }
    const n = typeof value === "number" ? value : Number(asString.replace(/[^\d.+-]/g, ""));
    // A notice claim written with its unit ("3 months", "30 business days") must match that unit too.
    const unit = kind !== "days" || typeof value === "number" ? undefined : /\bbusiness|working\b/i.test(asString) ? "business_days" : /\bmonths?\b/i.test(asString) ? "months" : /\b(?:days?|weeks?)\b/i.test(asString) ? "days" : undefined;
    const match = found.find((m) => m.value === n && (unit === undefined || m.unit === unit));
    if (match === undefined) return { ok: false, why: `no ${kind} value equal to ${unit === undefined ? n : asString} in the quote` };
    if (match.ambiguous !== undefined) return { ok: false, why: `the value is ambiguous: ${match.ambiguous}` };
    return { ok: true, why: "" };
  }
  if (typeof value === "number" || NUMERIC.test(asString)) {
    const n = typeof value === "number" ? value : Number(asString.replace(/[^\d.+-]/g, ""));
    return numbersIn(text).some((m) => Math.abs(m - n) < 1e-9) ? { ok: true, why: "" } : { ok: false, why: `the number ${n} is not in the quote` };
  }
  const want = normalizeSpace(asString).toLowerCase();
  if (want !== "" && norm.includes(want)) return { ok: true, why: "" };
  const numbers = numbersIn(asString);
  const have = numbersIn(text);
  const words = (want.match(/[a-z]{3,}/g) ?? []).filter((w) => !STOP.has(w));
  const numbersOk = numbers.every((n) => have.some((m) => Math.abs(m - n) < 1e-9));
  const wordsOk = words.every((w) => norm.includes(w.replace(/s$/, "")));
  if (numbers.length > 0 && numbersOk && wordsOk) return { ok: true, why: "" };
  return { ok: false, why: `"${asString}" is not stated in the quote` };
}

export function verifyClaims(doc: DocumentJson, claims: Claim[], schema: Schema | null): ClaimResult[] {
  return claims.map((claim) => {
    const result: ClaimResult = { id: claim.id, page: claim.page, pass: false, checks: { page_exists: false, quote_found: false, value_in_quote: false }, reason: "" };
    if (claim.field !== undefined) result.field = claim.field;
    const page = doc.pages.find((p) => p.n === claim.page);
    if (page === undefined) {
      result.reason = `page ${claim.page} does not exist (the document has ${doc.pages.length})`;
      return result;
    }
    result.checks.page_exists = true;
    if (page.status !== "ok") {
      result.reason = `page ${claim.page} was not assessed (${page.reason ?? "no text"}); nothing on it can be verified`;
      return result;
    }
    const hit = findLoose(page.text, claim.quote);
    if (hit === null) {
      const elsewhere = doc.pages.filter((p) => p.n !== claim.page && findLoose(p.text, claim.quote) !== null).map((p) => p.n);
      if (elsewhere.length > 0) result.found_on_pages = elsewhere;
      result.reason = elsewhere.length > 0 ? `quote not on page ${claim.page}; it is on page ${elsewhere.join(", ")}` : `quote not found on page ${claim.page} (copy it exactly from reading_order.md)`;
      return result;
    }
    result.checks.quote_found = true;
    result.span = hit;
    const spec = phrasesFor(claim.field, schema);
    if (!quoteLongEnough(claim.quote, spec)) {
      result.reason = `quote too short to locate the value: quote at least ${MIN_QUOTE_CHARS} characters or ${MIN_QUOTE_WORDS} words, or include the field's label`;
      return result;
    }
    const context: { page: string; at: number; dateOrder?: DateOrder } = { page: page.text, at: hit.start };
    if (doc.date_order !== undefined) context.dateOrder = doc.date_order;
    const check = valueInText(claim.value, page.text.slice(hit.start, hit.end), claim.type, spec, context);
    result.checks.value_in_quote = check.ok;
    result.pass = check.ok;
    result.reason = check.ok ? "quote found on the page and the value is in it" : check.why;
    return result;
  });
}
