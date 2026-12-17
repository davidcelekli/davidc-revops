/**
 * Citation check: does each quoted text exist on the page the claim names (whitespace, case, quote and dash
 * variants ignored, never inside a larger word or number), is the quote long enough to locate the value, and
 * does the value parsed from the quote by the field's type equal the claim (amount and currency, percent,
 * months, days, "Net N", date)? A yes claim fails when its sentence negates it. With a
 * field, the whole sentence on the page must also state that field, or the claim gets its own result, which is no pass. Pure.
 */
import { billingIn, sentenceValues } from "./sentences.ts";
import type { ValueMatch } from "./values.ts";
import type { FieldSpec, Schema } from "./fields.ts";
import { answerAfter, countAfterLabel, negatedBefore, sentenceEnd, sentenceStart } from "./fields.ts";
import { findAllLoose, findLoose, normalizeSpace } from "./loose.ts";
import type { DocumentJson, Page } from "./model.ts";
import { chargeOnly, notAbout } from "./field_subject.ts";
import { doubtOf, placeOf, valueSpans } from "./place.ts";
import { conditionalOn, otherSubject, settlesEarly } from "./scope.ts";
import type { DateOrder, ValueType } from "./values.ts";
import { finderFor, findDates, findMoney, findPaymentTerms, findPaymentTermsText, numbersIn, replacedValues } from "./values.ts";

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
  /** `value_found_field_not_confirmed`: the quote is there and holds the value, but its sentence does not state this field. */
  result: "pass" | "value_found_field_not_confirmed" | "fail";
  pass: boolean;
  checks: { page_exists: boolean; quote_found: boolean; value_in_quote: boolean };
  reason: string;
  /** With `value_found_field_not_confirmed`: what the sentence does prove, and what it leaves open. */
  confirmed?: string;
  unconfirmed?: string;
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

const GONE = /\b(?:is|are)\s+(?:hereby\s+)?(?:deleted|removed|struck)\b/i;
const IN_ITS_PLACE = /\b(?:replac|substitut|insert)/i;

/** "Section 8 (Automatic Renewal) is deleted": the phrase and the deletion in one sentence, with nothing put in its place. */
function struckClause(text: string, spec: FieldSpec, context?: { page: string; at: number }): boolean {
  const [page, from, to] = context === undefined ? [text, 0, text.length] : [context.page, context.at, context.at + text.length];
  for (const phrase of spec.true_phrases ?? []) {
    for (const hit of findAllLoose(page.slice(from, to), phrase)) {
      const at = from + hit.start;
      // The whole sentence on the page, so a quote cut before "and replaced with" does not read as a deletion.
      const sentence = page.slice(sentenceStart(page, at), sentenceEnd(page, at));
      const gone = GONE.exec(page.slice(from + hit.end, Math.min(to, sentenceEnd(page, at))));
      if (gone !== null && !IN_ITS_PLACE.test(sentence)) return true;
    }
  }
  return false;
}

/** What the field's sentence rule reads on the page, when all of it lies inside the quote. */
function sentenceInQuote(text: string, spec: FieldSpec | undefined, context?: { page: string; at: number; dateOrder?: DateOrder }): ValueMatch[] {
  if (spec?.sentence === undefined) return [];
  if (context === undefined) return sentenceValues(text, spec.sentence);
  return sentenceValues(context.page, spec.sentence, context.dateOrder).filter((m) => m.start >= context.at && m.end <= context.at + text.length);
}

/** "Usage is reviewed annually": a whole sentence with a rhythm in it and no word for money or invoices. */
function aboutAnotherThing(text: string, context?: { page: string; at: number }): boolean {
  const sentence = context === undefined ? text : context.page.slice(sentenceStart(context.page, context.at), Math.max(context.at + text.length, sentenceEnd(context.page, context.at)));
  return sentence.trim().split(/\s+/).length >= 6 && !/\b(?:invoic\w*|bill(?:s|ed|ing)?|pay\w*|paid|prepaid|charg\w*|fees?|prices?|instal?ments?|amounts?|collect\w*|due|sums?|subscription|rent|costs?)\b/i.test(sentence);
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
    // A renewal with no set phrase ("shall be extended for additional terms unless"), read by the same rule on its whole sentence.
    const read = sentenceInQuote(text, spec, context);
    if (read.length > 0 && read.every((m) => (m.value === "yes") === truthy)) return { ok: true, why: "" };
    if (!truthy && struckClause(text, spec, context)) return { ok: true, why: "" };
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
    // Wording just outside a short quote can be what makes the days a payment term or a notice: read the page, and keep
    // only what lies inside the quote.
    const inside = context === undefined ? [] : typed(context.page).filter((m) => m.start >= context.at && m.end <= context.at + text.length).map((m) => ({ ...m, start: m.start - context.at, end: m.end - context.at }));
    // "Payment | 30 days from invoice date": the value's own cell.
    const cell = text.lastIndexOf(" | ") + 3;
    const own = cell < 3 ? [] : typed(text.slice(cell)).map((m) => ({ ...m, start: m.start + cell, end: m.end + cell }));
    const labelled = (spec?.labels ?? []).flatMap((label) => findAllLoose(text, label).flatMap((hit) => {
      const m = countAfterLabel(text.slice(hit.end), kind, label);
      return m === null ? [] : [{ ...m, start: hit.end + m.start, end: hit.end + m.end }];
    }));
    const all = [...typed(text), ...labelled, ...inside, ...own, ...(kind === "duration" ? sentenceInQuote(text, spec, context).map((m) => ({ ...m, start: m.start - (context?.at ?? 0), end: m.end - (context?.at ?? 0) })) : [])];
    // "changed from 30 days to 90 days": 30 days is what the document no longer says. Checked on the page, so a quote
    // cropped after the old value does not hide the change.
    const onPage = context === undefined ? { text, at: 0 } : { text: context.page, at: context.at };
    const old = replacedValues(onPage.text, typed(onPage.text)).map((r) => r.old);
    const found = all.filter((m) => !old.some((o) => o.start < onPage.at + m.end && onPage.at + m.start < o.end));
    const gone = all.filter((m) => !found.includes(m));
    const want0 = kind === "payment_terms" ? normalizeSpace(asString).toLowerCase() : typeof value === "number" ? value : Number(asString.replace(/[^\d.+-]/g, ""));
    if (gone.some((m) => (typeof m.value === "string" ? m.value.toLowerCase() : m.value) === want0) && !found.some((m) => (typeof m.value === "string" ? m.value.toLowerCase() : m.value) === want0)) {
      return { ok: false, why: `${gone[0]?.display} is the value this sentence says was replaced` };
    }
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
  if (kind === "billing") {
    const want = normalizeSpace(asString).toLowerCase();
    const read = [...sentenceInQuote(text, spec, context), ...(aboutAnotherThing(text, context) ? [] : [billingIn(text.replace(/^[^:|\n]{1,40}[:|]/, ""))].filter((m) => m !== null))];
    if (read.some((m) => m.value === want)) return { ok: true, why: "" };
    return { ok: false, why: `no billing frequency equal to "${asString}" in the quote (read there: ${read.map((m) => m.display).join(", ") || "none"})` };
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

/**
 * Why the quote does not state the claimed field, or undefined when one place in it does: the guards the extractor uses
 * (another subject, a condition, a discount for paying early, words that shut the field out), then what the sentence
 * does with the value, then whether it names the field. Always on the whole sentence of the page, never on the quote alone.
 */
function fieldDoubt(page: Page, hit: { start: number; end: number }, value: Claim["value"], spec: FieldSpec, order: DateOrder | undefined): string | undefined {
  let first: string | undefined;
  for (const span of valueSpans(page, hit, value, spec, order)) {
    const why = doubtAt(page, span, value, spec);
    if (why === undefined) return undefined;
    first ??= why;
  }
  return first;
}

function doubtAt(page: Page, span: { start: number; end: number }, value: Claim["value"], spec: FieldSpec): string | undefined {
  if (spec.type === "clause") return undefined;
  const place = placeOf(page, span);
  const { from, to } = place;
  const upTo = page.text.slice(from, span.end);
  const rest = page.text.slice(span.end, to);
  const sentence = page.text.slice(from, to);
  const doubt = doubtOf(page, span, value, spec, place);
  if (doubt !== undefined) return doubt.why;
  if ((spec.type === "payment_terms" || spec.type === "percent") && settlesEarly(upTo, rest, spec.type)) return "it is the term of a discount for paying early";
  if (spec.type !== "boolean" && otherSubject(upTo, rest, spec.type)) return "its clause is about something else";
  if (spec.type === "percent" && conditionalOn(sentence)) return "it holds only if something happens";
  const said = (words: readonly string[] | undefined): string | undefined => words?.find((w) => findLoose(sentence, w) !== null);
  const shut = said(spec.exclude_context) ?? (said(spec.exclude_unless?.unless) === undefined ? said(spec.exclude_unless?.words) : undefined);
  if (shut !== undefined) return `its sentence says "${shut}", which is not this field`;
  // "The renewal term is 12 months" is this paper's term only when the paper names no first term.
  if (spec.name === "term_length" && /\brenewal\s+(?:term|period)\b/i.test(place.before) && !/\b(?:initial|first|original|subscription|minimum|contract)\s+(?:term|period)\b/i.test(page.text)) return undefined;
  // "The first month is free": the words for the field stand inside the value itself.
  // "One invoice a year. It comes at the start of the year": the invoice is named inside the value's own words.
  const inside = spec.type === "billing" && /\b(?:invoices?|bills?|instal?lments?|payments?)\b/i.test(page.text.slice(span.start, span.end)) ? `${place.before}${page.text.slice(span.start, span.end)} ` : place.before;
  return notAbout(spec, { ...place, before: spec.name === "free_months" ? upTo : inside });
}

export function verifyClaims(doc: DocumentJson, claims: Claim[], schema: Schema | null): ClaimResult[] {
  return claims.map((claim) => {
    const result: ClaimResult = { id: claim.id, page: claim.page, result: "fail", pass: false, checks: { page_exists: false, quote_found: false, value_in_quote: false }, reason: "" };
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
    // A short quote that is a whole line or sentence, found once on the page, has only one place to be.
    const bare = (t: string): string => normalizeSpace(t).replace(/[.;]$/, "");
    const line = page.lines.find((l) => l.start <= hit.start && hit.end <= l.end);
    const wholes = [line?.text ?? "", page.text.slice(sentenceStart(page.text, hit.start), sentenceEnd(page.text, hit.start))];
    const whole = bare(claim.quote).split(" ").length >= 2 && wholes.some((t) => bare(t) === bare(page.text.slice(hit.start, hit.end))) && findAllLoose(page.text, claim.quote).length === 1;
    if (!whole && !quoteLongEnough(claim.quote, spec)) {
      result.reason = `quote too short to locate the value: quote at least ${MIN_QUOTE_CHARS} characters or ${MIN_QUOTE_WORDS} words, or include the field's label`;
      return result;
    }
    const context: { page: string; at: number; dateOrder?: DateOrder } = { page: page.text, at: hit.start };
    if (doc.date_order !== undefined) context.dateOrder = doc.date_order;
    const check = valueInText(claim.value, page.text.slice(hit.start, hit.end), claim.type, spec, context);
    result.checks.value_in_quote = check.ok;
    if (!check.ok) {
      result.reason = check.why;
      return result;
    }
    const doubt = spec === undefined ? undefined : fieldDoubt(page, hit, claim.value, spec, doc.date_order);
    if (doubt !== undefined) {
      result.result = "value_found_field_not_confirmed";
      result.reason = `the value is in the quote, but ${doubt}: read the sentence on the page`;
      const part = spec === undefined || !doubt.startsWith("nothing in the sentence names") ? undefined : valueSpans(page, hit, claim.value, spec, doc.date_order).map((s) => chargeOnly(spec, placeOf(page, s))).find((p) => p !== undefined);
      if (part !== undefined) {
        result.confirmed = part.confirmed;
        result.unconfirmed = part.unconfirmed;
        result.reason = `${part.confirmed}. Not confirmed: ${part.unconfirmed}. Tell the user so, or quote the clause that says it`;
      }
      return result;
    }
    result.result = "pass";
    result.pass = true;
    result.reason = spec === undefined ? "quote found on the page and the value is in it (no field was named, so what the value means was not checked)" : "quote found on the page and the value is in it";
    return result;
  });
}
