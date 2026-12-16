/**
 * Where a value stands on its page: its sentence or table cell, what names it from outside, and whether the sentence
 * states it at all. The extractor and the quote check both use this, so they judge a sentence the same way. Pure.
 */
import type { Place } from "./field_subject.ts";
import { type FieldSpec, sentenceEnd, sentenceStart } from "./fields.ts";
import { findAllLoose, normalizeSpace } from "./loose.ts";
import type { Page } from "./model.ts";
import { billingIn, sentenceValues } from "./sentences.ts";
import { EXTRA } from "./field_subject.ts";
import { type Doubt, doubtAbout } from "./statement.ts";
import { type DateOrder, finderFor, findDates, findMoney } from "./values.ts";

type Value = string | number | boolean;

/** Every place in the quote where the claimed value stands; the whole quote when it is worded in a way no finder reads. */
export function valueSpans(page: Page, hit: { start: number; end: number }, value: Value, spec: FieldSpec, order: DateOrder | undefined): { start: number; end: number }[] {
  const text = page.text.slice(hit.start, hit.end);
  const inPage = (list: { start: number; end: number }[]): { start: number; end: number }[] => list.map((m) => ({ start: hit.start + m.start, end: hit.start + m.end })).filter((m) => m.end <= hit.end);
  const options = order === undefined ? {} : { dateOrder: order };
  const asString = normalizeSpace(String(value)).toLowerCase();
  let spans: { start: number; end: number }[] = [];
  if (spec.type === "boolean") {
    const yes = value === true || value === "true" || value === "yes";
    const phrases = yes ? spec.true_phrases ?? [] : [...(spec.false_phrases ?? []), ...(spec.true_phrases ?? [])];
    spans = inPage([...phrases.flatMap((p) => findAllLoose(text, p)), ...(spec.sentence === undefined ? [] : sentenceValues(text, spec.sentence))]);
  } else if (spec.type === "text") spans = inPage(findAllLoose(text, String(value)));
  else if (spec.type === "date") spans = inPage(findDates(text, options).filter((m) => m.value === String(value).trim()));
  else if (spec.type === "money") {
    const want = typeof value === "number" ? value : Number(asString.replace(/[^\d.]/g, ""));
    // The number only, without its unit ("$4,000 / month"): the unit is what names the field.
    spans = inPage(findMoney(text).filter((m) => Number(m.value) === want).map((m) => ({ start: m.start, end: m.start + (/^\D*\d[\d.,\u00a0' ]*(?<=\d)/.exec(text.slice(m.start, m.end))?.[0].length ?? m.end - m.start) })));
  } else if (spec.type !== "clause" && spec.type !== "billing") {
    const want = spec.type === "payment_terms" ? asString : typeof value === "number" ? value : Number(asString.replace(/[^\d.+-]/g, ""));
    // A payment term is found with its verb ("pays invoices within forty-five (45) days"); the verb belongs to the sentence.
    spans = inPage(finderFor(spec.type, options)(text).filter((m) => (typeof m.value === "string" ? m.value.toLowerCase() : m.value) === want).map((m) => {
      const within = spec.type === "payment_terms" ? /\b(?:within|net|in|by|after|of)\s+/i.exec(text.slice(m.start, m.end)) : null;
      return within === null ? m : { start: m.start + within.index + within[0].length, end: m.end };
    }));
  } else if (spec.type === "billing") {
    const m = billingIn(text);
    spans = m === null ? [] : inPage([m]);
  }
  if (spans.length > 0) return spans;
  // "Free months: 3": no finder reads a bare number, so the number itself is the place.
  const bare = /^\d[\d.,]*/.exec(asString)?.[0];
  const at = bare === undefined ? -1 : text.search(new RegExp(`(?<![\\d.,])${bare.replace(/[.,]/g, "\\$&")}(?![\\d])`));
  return at >= 0 && bare !== undefined ? [{ start: hit.start + at, end: hit.start + at + bare.length }] : [hit];
}

const LABEL_LINE = /^\W{0,4}\p{L}[\p{L}\p{N} .'’/()&-]{1,50}:\s*\S/u;

/** The sentence around a value and what names it from outside: a row label, a column heading, the line or title above. */
export function placeOf(page: Page, span: { start: number; end: number }): Place & { from: number; to: number } {
  const line = page.lines.find((l) => l.start <= span.start && span.start < l.end);
  const block = page.blocks.find((b) => b.start <= span.start && span.start < b.end);
  const at = line?.cells?.findIndex((c) => c.start <= span.start && span.start < c.end) ?? -1;
  const cell = line?.cells?.[at];
  if (line !== undefined && cell !== undefined && (line.cells?.length ?? 0) >= 2) {
    const info = block?.table;
    // The first row of a table is its heading, but on a later page it may be data under the heading of the page before.
    const isHead = info?.rows[0] !== undefined && page.lines[info.rows[0]] === line && (info.continues_from === undefined || info.repeated_header === true);
    const heads = info === undefined || isHead ? [] : [info.header[cell.col ?? at] ?? ""];
    const left = (line.cells ?? []).slice(0, at).reverse().map((c) => c.text).filter((t) => /\p{L}{2}/u.test(t) && findMoney(t).length === 0);
    // "Fee | $4,000 per month": the cell's own words first, then the nearest label in the row, then the heading.
    const own = page.text.slice(cell.start, cell.end).replace(page.text.slice(span.start, span.end), " ");
    const pairs = heads.every((h) => h === "");
    return { from: cell.start, to: cell.end, before: page.text.slice(cell.start, span.start), after: page.text.slice(span.end, cell.end), names: [own, ...(pairs ? [...left, ...heads] : [...heads, ...left])], table: true };
  }
  const index = line === undefined ? -1 : page.lines.indexOf(line);
  // "Label: value" lines under each other have no full stop between them; each is a statement of its own.
  const own = line !== undefined && LABEL_LINE.test(line.text) ? line : undefined;
  const from = Math.max(Math.min(sentenceStart(page.text, span.start), span.start), own?.start ?? 0);
  const full = Math.max(sentenceEnd(page.text, Math.max(span.start, span.end - 1)), span.end);
  const to = own !== undefined && own.end >= span.end && LABEL_LINE.test(page.lines[index + 1]?.text ?? "") ? Math.min(full, own.end) : full;
  const above = page.lines[index - 1];
  const title = page.blocks.filter((b) => b.kind === "heading" && b.start < span.start).pop()?.title ?? "";
  return { from, to, before: page.text.slice(from, span.start), after: page.text.slice(span.end, to), names: [above !== undefined && above.text.length <= 60 ? above.text : "", title], table: false };
}

/** Why the sentence around `span` does not state the value, or undefined when it does. */
export function doubtOf(page: Page, span: { start: number; end: number }, value: Value, spec: FieldSpec, place: { from: number; to: number } = placeOf(page, span)): Doubt | undefined {
  const no = spec.type === "boolean" && !(value === true || value === "true" || value === "yes");
  const asked = spec.type === "text" ? "text" : spec.type === "boolean" ? "yes_no" : spec.type === "days" ? "notice" : spec.type === "payment_terms" ? "payment_terms" : spec.name === "overage_rate" ? "overage" : spec.type === "percent" || spec.name === "free_months" ? "rate" : "other";
  if (spec.type === "payment_terms" && /\b(?:vendor|provider|supplier|seller|licensor|reseller|partner|distributor)\s+(?:shall\s+|will\s+|must\s+)?(?:pays?|refunds?|settles?|remits?)\b/i.test(page.text.slice(place.from, span.end))) return { kind: "refused", why: "it is what another party pays, not the customer" };
  if (spec.type === "boolean" && EXTRA.test(page.text.slice(place.from, span.start).replace(/\s+/g, " "))) return { kind: "unsure", why: "it is said of an extra, not of the order" };
  if ((spec.name === "price_escalator" || spec.name === "price_uplift_cap") && /\b(?:fuel|energy|electricity|gas|oil|commodity|material|house|market|\w+['\u2019]s?)\s+(?:own\s+)?(?:prices?|rates?|fees?|charges?)\b/i.test(page.text.slice(place.from, span.end)) && !/\b(?:customer|client|provider|vendor|supplier|year)['\u2019]s\s+(?:prices?|rates?|fees?|charges?)\b/i.test(page.text.slice(place.from, span.end))) return { kind: "refused", why: "it is said of other prices" };
  // "Discounts above 25% need approval" grants none.
  if (spec.name === "discount" && /\b(?:discounts?|reductions?|rebates?)\s+(?:of\s+)?(?:above|over|beyond|exceeding|greater\s+than|more\s+than|in\s+excess\s+of)\s*$/i.test(page.text.slice(Math.max(place.from, span.start - 60), span.start))) return { kind: "unsure", why: "it is a threshold, not a discount given" };
  return doubtAbout(page.text, place.from, place.to, span.start, span.end, asked, no);
}
