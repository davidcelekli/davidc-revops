/**
 * Deterministic field extraction. A field is found by a label (synonyms) next to a typed value, by a typed
 * sentence pattern, or in a table (label in a row, or label as a column header with a Total row). Every result
 * carries page, span, the exact matched text, a confidence label (exact-label | pattern | weak) and the rule id.
 * A field with no match is "not found"; nothing is guessed. Values on instruction-like lines are never used. Pure.
 */
import { billingIn, SENTENCE_RULES, sentenceValues } from "./sentences.ts";
import type { SentenceRule } from "./sentences.ts";
import { type LookHere, lookHere } from "./look_here.ts";
import { reviewTerms, sentencesOf } from "./terms.ts";
import type { TermReview } from "./terms.ts";
import { priceSchedules } from "./schedules.ts";
import type { PriceSchedule } from "./schedules.ts";
import { isPeriodCell } from "./schedules.ts";
import { conditionalOn, foreignGap, longerLabel, opensValue, otherSubject, settlesEarly } from "./scope.ts";
import { readFileSync } from "node:fs";
import type { Amended } from "./amendments.ts";
import { ownEffectiveDate, readAmendment, sectionOf, sectionsOf, type Section } from "./amendments.ts";
import { doubtOf, placeOf, valueSpans } from "./place.ts";
import { type Doubt, hangsOn } from "./statement.ts";
import { looseSource } from "./loose.ts";
import { addressesReader } from "./layout.ts";
import type { Block, DocumentJson, Line, Page, TableInfo } from "./model.ts";
import { SCHEMA_VERSION } from "./model.ts";
import type { DateOrder, ValueMatch, ValueType } from "./values.ts";
import { finderFor, findDates, findDays, findDuration, findMoney, findPaymentTermsText, findPercent, isoDate, replacedValues } from "./values.ts";

export interface FieldSpec {
  name: string;
  type: ValueType;
  description?: string;
  labels?: string[];
  true_phrases?: string[];
  false_phrases?: string[];
  phrases?: string[];
  match_without_label?: boolean;
  /** A money field that means a total: a per-unit amount ("$10 per user per month") is never reported as it. */
  total?: boolean;
  /** Drop a match whose sentence contains one of these words (e.g. "late", "interest" for a price cap). */
  exclude_context?: string[];
  /**
   * Drop a match whose sentence contains one of `words`, unless it also contains one of `unless`: a price cap drops
   * "fees will increase by 7%" (a required increase) but keeps "fees will increase by no more than 7%".
   */
  exclude_unless?: { words: string[]; unless: string[] };
  /** Lower a match to weak, with `flag`, when its sentence (label included) has none of `words`. */
  weak_without?: { words: string[]; flag: string };
  /** Days only: also read the notice in a renewal sentence with no label ("renews ... unless a party gives 90 days' notice"). */
  renewal_sentence?: boolean;
  /** Yes/no only: flag a yes whose sentence names a percent ("up to 20% carries over"): it holds for a part only. */
  flag_partial?: boolean;
  /** Also read the value from a sentence with no label, by the named rule (see sentences.ts). */
  sentence?: SentenceRule;
  /** Words that turn a label into another one when they stand right before it: "further term", "cash discount". */
  not_after?: string[];
  /** Yes/no only: these phrases count only when their sentence names one of `words` ("expires at the end" of what?). */
  needs_subject?: { phrases: string[]; words: string[] };
}

export interface Schema {
  fields: FieldSpec[];
}

export type Confidence = "exact-label" | "pattern" | "weak";

export interface Candidate {
  value: string | number | boolean;
  display: string;
  unit?: string;
  currency?: string;
  days?: number;
  page: number;
  start: number;
  end: number;
  text: string;
  confidence: Confidence;
  rule: string;
  label?: string;
  /** Why the match was lowered to weak: ambiguous, running_text, superseded_section, suspicious_context, per_unit. */
  flags?: string[];
}

export interface FieldResult {
  name: string;
  type: ValueType;
  status: "found" | "not found" | "not assessed";
  value?: string | number | boolean;
  display?: string;
  unit?: string;
  currency?: string;
  days?: number;
  page?: number;
  start?: number;
  end?: number;
  text?: string;
  confidence?: Confidence;
  rule?: string;
  label?: string;
  flags?: string[];
  candidates: number;
  conflicts?: Candidate[];
  /** What the latest amendment in the same document says instead. `value` stays the original's. */
  amended?: Amended;
  matches?: Candidate[];
  note?: string;
}

export interface Derived {
  name: string;
  value: string;
  from: string[];
  method: string;
}

export interface SkippedDerivation {
  name: string;
  reason: string;
}

/** A value a tracked deletion struck: found in the paragraph as it read before the change. */
export interface DeletedValue {
  field: string;
  value: string | number | boolean;
  display: string;
  page: number;
  /** The deleted text and who struck it. */
  deleted_text: string;
  author: string;
  date: string;
  /** The matched text in the paragraph as it read before the change. */
  text: string;
}

export interface FieldsJson {
  schema_version: number;
  document: { name: string; sha256: string };
  schema_source: string;
  schema: Schema;
  fields: FieldResult[];
  /** Tables with a price per period (a ramp) or per usage band; left out when there are none. */
  price_schedules?: PriceSchedule[];
  /** Terms that touch ARR, revenue, billing, renewals, delivery, upgrades or operations, and the ones no rule knows. */
  terms: TermReview;
  /** For each field with no clear value, the sentences that may hold it. */
  look_here: LookHere[];
  derived: Derived[];
  derived_skipped: SkippedDerivation[];
  date_order: DateOrder;
  ignored_on_instruction_like_lines: number;
  /** Word redlines: values that tracked deletions struck (empty for other formats). */
  deleted_values: DeletedValue[];
  summary: { found: number; not_found: number; not_assessed: number; weak: number; with_conflicts: number };
}

// ---------------------------------------------------------------- schema

const TYPES: ValueType[] = ["money", "percent", "duration", "days", "date", "payment_terms", "billing", "text", "boolean", "clause", "count"];
const RULE_TYPE: Record<SentenceRule, ValueType> = { start: "date", end: "date", term: "duration", annual_fee: "money", total: "money", monthly_fee: "money", billing: "billing", free_period: "duration", renewal: "boolean", rollover: "boolean", discount: "percent", increase: "percent", increase_cap: "percent" };
const KEYS = new Set(["name", "type", "description", "labels", "true_phrases", "false_phrases", "phrases", "match_without_label", "total", "exclude_context", "exclude_unless", "weak_without", "renewal_sentence", "flag_partial", "sentence", "not_after", "needs_subject"]);

function stringList(value: unknown, where: string): string[] {
  if (!Array.isArray(value) || value.some((v) => typeof v !== "string" || v.trim() === "" || v.length > 80)) {
    throw new Error(`${where} must be a list of non-empty strings of at most 80 characters`);
  }
  if (value.length > 40) throw new Error(`${where} has more than 40 entries`);
  return value as string[];
}

export function validateSchema(raw: unknown, where: string): Schema {
  if (typeof raw !== "object" || raw === null || !Array.isArray((raw as { fields?: unknown }).fields)) throw new Error(`${where}: expected {"fields": [...]}`);
  const extra = Object.keys(raw).filter((k) => k !== "fields" && k !== "$comment");
  if (extra.length > 0) throw new Error(`${where}: unknown top-level key(s) ${extra.join(", ")}`);
  const list = (raw as { fields: unknown[] }).fields;
  if (list.length > 100) throw new Error(`${where}: more than 100 fields`);
  const names = new Set<string>();
  const fields = list.map((f, i): FieldSpec => {
    const at = `${where}: fields[${i}]`;
    if (typeof f !== "object" || f === null) throw new Error(`${at} must be an object`);
    const o = f as Record<string, unknown>;
    const unknown = Object.keys(o).filter((k) => !KEYS.has(k));
    if (unknown.length > 0) throw new Error(`${at}: unknown key(s) ${unknown.join(", ")}`);
    if (typeof o["name"] !== "string" || !/^[a-z][a-z0-9_]{0,40}$/.test(o["name"])) throw new Error(`${at}.name must be snake_case (a-z, 0-9, _)`);
    if (names.has(o["name"])) throw new Error(`${at}: duplicate field name ${o["name"]}`);
    names.add(o["name"]);
    if (typeof o["type"] !== "string" || !TYPES.includes(o["type"] as ValueType)) throw new Error(`${at}.type must be one of ${TYPES.join(", ")}`);
    const spec: FieldSpec = { name: o["name"], type: o["type"] as ValueType };
    if (o["description"] !== undefined) {
      if (typeof o["description"] !== "string") throw new Error(`${at}.description must be a string`);
      spec.description = o["description"];
    }
    if (spec.type === "boolean") {
      spec.true_phrases = stringList(o["true_phrases"] ?? [], `${at}.true_phrases`);
      spec.false_phrases = stringList(o["false_phrases"] ?? [], `${at}.false_phrases`);
      if (spec.true_phrases.length + spec.false_phrases.length === 0) throw new Error(`${at}: a boolean field needs true_phrases or false_phrases`);
    } else if (spec.type === "clause") {
      spec.phrases = stringList(o["phrases"], `${at}.phrases`);
    } else {
      spec.labels = stringList(o["labels"], `${at}.labels`);
      if (spec.labels.length === 0) throw new Error(`${at}.labels must not be empty`);
    }
    if (o["match_without_label"] !== undefined) {
      if (typeof o["match_without_label"] !== "boolean") throw new Error(`${at}.match_without_label must be true or false`);
      spec.match_without_label = o["match_without_label"];
    }
    if (o["total"] !== undefined) {
      if (typeof o["total"] !== "boolean" || spec.type !== "money") throw new Error(`${at}.total must be true or false, on a money field`);
      spec.total = o["total"];
    }
    if (o["renewal_sentence"] !== undefined) {
      if (typeof o["renewal_sentence"] !== "boolean" || spec.type !== "days") throw new Error(`${at}.renewal_sentence must be true or false, on a days field`);
      spec.renewal_sentence = o["renewal_sentence"];
    }
    if (o["flag_partial"] !== undefined) {
      if (typeof o["flag_partial"] !== "boolean" || spec.type !== "boolean") throw new Error(`${at}.flag_partial must be true or false, on a boolean field`);
      spec.flag_partial = o["flag_partial"];
    }
    if (o["sentence"] !== undefined) {
      if (!SENTENCE_RULES.includes(o["sentence"] as SentenceRule)) throw new Error(`${at}.sentence must be one of ${SENTENCE_RULES.join(", ")}`);
      if (RULE_TYPE[o["sentence"] as SentenceRule] !== spec.type) throw new Error(`${at}.sentence "${o["sentence"]}" needs a ${RULE_TYPE[o["sentence"] as SentenceRule]} field`);
      spec.sentence = o["sentence"] as SentenceRule;
    }
    if (o["not_after"] !== undefined) spec.not_after = stringList(o["not_after"], `${at}.not_after`);
    if (o["needs_subject"] !== undefined) {
      const x = o["needs_subject"];
      if (spec.type !== "boolean" || typeof x !== "object" || x === null || Array.isArray(x) || Object.keys(x).some((k) => k !== "phrases" && k !== "words")) throw new Error(`${at}.needs_subject must be {"phrases": [...], "words": [...]}, on a boolean field`);
      const xo = x as Record<string, unknown>;
      spec.needs_subject = { phrases: stringList(xo["phrases"], `${at}.needs_subject.phrases`), words: stringList(xo["words"], `${at}.needs_subject.words`) };
    }
    if (o["exclude_context"] !== undefined) spec.exclude_context = stringList(o["exclude_context"], `${at}.exclude_context`);
    if (o["exclude_unless"] !== undefined) {
      const x = o["exclude_unless"];
      if (typeof x !== "object" || x === null || Array.isArray(x) || Object.keys(x).some((k) => k !== "words" && k !== "unless")) throw new Error(`${at}.exclude_unless must be {"words": [...], "unless": [...]}`);
      const xo = x as Record<string, unknown>;
      spec.exclude_unless = { words: stringList(xo["words"], `${at}.exclude_unless.words`), unless: stringList(xo["unless"] ?? [], `${at}.exclude_unless.unless`) };
    }
    if (o["weak_without"] !== undefined) {
      const x = o["weak_without"];
      if (typeof x !== "object" || x === null || Array.isArray(x) || Object.keys(x).some((k) => k !== "words" && k !== "flag")) throw new Error(`${at}.weak_without must be {"words": [...], "flag": "..."}`);
      const xo = x as Record<string, unknown>;
      if (typeof xo["flag"] !== "string" || !/^[a-z_]{1,40}:/.test(xo["flag"])) throw new Error(`${at}.weak_without.flag must read "snake_case_name: why"`);
      spec.weak_without = { words: stringList(xo["words"], `${at}.weak_without.words`), flag: xo["flag"] };
    }
    return spec;
  });
  return { fields };
}

export function defaultSchemaUrl(): URL {
  return new URL("../../templates/fields.json", import.meta.url);
}

export function loadSchema(path: URL | string): Schema {
  let raw: unknown;
  try {
    raw = JSON.parse(readFileSync(path, "utf8"));
  } catch (error) {
    throw new Error(`could not read schema ${typeof path === "string" ? path : "templates/fields.json"}: ${(error as Error).message}`);
  }
  return validateSchema(raw, typeof path === "string" ? path : "templates/fields.json");
}

/** Custom fields are added to the defaults; a custom field with a default's name replaces it. */
export function mergeSchemas(base: Schema, extra: Schema): Schema {
  const names = new Set(extra.fields.map((f) => f.name));
  return { fields: [...base.fields.filter((f) => !names.has(f.name)), ...extra.fields] };
}

// ---------------------------------------------------------------- matching helpers

const RANK: Record<Confidence, number> = { "exact-label": 0, pattern: 1, weak: 2 };

function phraseRegex(phrase: string): RegExp | null {
  const source = looseSource(phrase);
  return source === null ? null : new RegExp(`(?<![\\p{L}\\p{N}])${source}(?![\\p{L}\\p{N}])`, "giu");
}

function lineAt(page: Page, offset: number): Line | undefined {
  return page.lines.find((l) => l.start <= offset && offset < l.end);
}

/** End of the sentence that contains `from`: a full stop or semicolon followed by space, or a blank line. */
export function sentenceEnd(text: string, from: number): number {
  const re = /[.;!?](?=\s|$)|\n\n/g;
  re.lastIndex = from;
  for (let m = re.exec(text); m !== null; m = re.exec(text)) {
    // "No. 5", "e.g." and decimals are not sentence ends.
    if (m[0] === "." && /\b(no|e\.g|i\.e|inc|ltd|ltda|co|art|sec|approx)$/i.test(text.slice(Math.max(0, m.index - 6), m.index))) continue;
    return m[0] === "\n\n" ? m.index : m.index + 1;
  }
  return text.length;
}

export function sentenceStart(text: string, at: number): number {
  for (let i = at - 1; i >= 0; i -= 1) {
    const ch = text[i];
    if (ch === "\n" && text[i - 1] === "\n") return i + 1;
    if ((ch === "." || ch === ";" || ch === "!" || ch === "?") && /\s/.test(text[i + 1] ?? " ")) {
      if (ch === "." && /\b(no|e\.g|i\.e|inc|ltd|ltda|co|art|sec|approx)$/i.test(text.slice(Math.max(0, i - 6), i))) continue;
      return i + 1;
    }
  }
  return 0;
}

const CONNECTOR = /^[*_]{0,3}[ \t]*(?:\([^)\n]{0,24}\)[ \t]*)?(?:[:\uff1a]|-(?=\s)|\u2013|=|(?:is|are|of|shall be|will be|equals)(?=\s))?[*_]{0,3}[ \t]*/i;

/** "Free months: 3": the label carries the unit, so the count alone is the value. */
export function countAfterLabel(rest: string, type: ValueType, label: string): ValueMatch | null {
  if (type !== "duration") return null;
  // "Initial Term (months): 30": the unit stands in the label's bracket.
  const bracket = /^\s{0,3}\(\s*(?:in\s+)?months?\s*\)/i.exec(rest);
  if (bracket === null && !/\bmonths?\b/i.test(label)) return null;
  if (bracket !== null) {
    const m = countAfterLabel(rest.slice(bracket[0].length), type, "months");
    return m === null ? null : { ...m, start: m.start + bracket[0].length, end: m.end + bracket[0].length };
  }
  const m = /^[*_]{0,3}[ \t]*[:=|][*_]{0,3}[ \t]*(\d{1,2})(?=[ \t]*(?:$|[,;.)|\n](?!\d)))/.exec(rest);
  return m === null ? null : { start: m[0].length - (m[1] ?? "").length, end: m[0].length, value: Number(m[1]), display: `${Number(m[1])} months`, unit: "months" };
}

function candidate(page: Page, start: number, rawEnd: number, m: ValueMatch, confidence: Confidence, rule: string, label?: string): Candidate {
  // Close a bracket the value sits in: "five percent (5%)" rather than "five percent (5%".
  const open = (page.text.slice(start, rawEnd).match(/\(/g) ?? []).length;
  const shut = (page.text.slice(start, rawEnd).match(/\)/g) ?? []).length;
  const end = open > shut && page.text[rawEnd] === ")" ? rawEnd + 1 : rawEnd;
  const c: Candidate = { value: m.value, display: m.display, page: page.n, start, end, text: page.text.slice(start, end), confidence, rule };
  if (m.unit !== undefined) c.unit = m.unit;
  if (m.currency !== undefined) c.currency = m.currency;
  if (m.days !== undefined) c.days = m.days;
  if (label !== undefined) c.label = label;
  if (m.ambiguous !== undefined) lower(c, `ambiguous: ${m.ambiguous}`);
  return c;
}

/** Lower a candidate to weak and say why. */
function lower(c: Candidate, flag: string): void {
  c.confidence = "weak";
  c.flags = [...(c.flags ?? []), flag];
}

function blockAt(page: Page, offset: number): Page["blocks"][number] | undefined {
  return page.blocks.find((b) => b.start <= offset && offset < Math.max(b.end, b.start + 1));
}

const SUPERSEDED = /\b(?:superseded|replaced by|no longer (?:applies|in effect)|(?:previous|prior|former|old|expired)\s+(?:order|order form|agreement|quote|version|contract|schedule|price list))\b/i;

const READER_BLOCKS = new WeakMap<Block, boolean>();
/** Asked once for each block, not once for each value in it. */
function blockAddressesReader(page: Page, block: Block): boolean {
  let known = READER_BLOCKS.get(block);
  if (known === undefined) {
    known = block.lines.some((i) => page.lines[i]?.suspicious === true || addressesReader(page.lines[i]?.text ?? ""));
    READER_BLOCKS.set(block, known);
  }
  return known;
}

/**
 * Context that makes a match unsafe to report above weak: text in the top or bottom 8% of a PDF page (running
 * headers and footers that survived removal), a section or paragraph marked previous or superseded, and a
 * paragraph that addresses an automated reader ("note for automated reviewers", "report only").
 */
function contextFlags(doc: DocumentJson, page: Page, c: Candidate): void {
  const line = lineAt(page, c.start);
  if (doc.source.format === "pdf" && line !== undefined && line.size > 0 && page.height > 0 && (line.y > 0.92 * page.height || line.y < 0.08 * page.height)) lower(c, "running_text");
  const block = blockAt(page, c.start);
  const firstLine = page.lines[block?.lines[0] ?? -1];
  const heading = page.blocks.filter((b) => b.kind === "heading" && b.start <= c.start).pop();
  const scope = [page.text.slice(line?.start ?? c.start, c.start), firstLine === line ? "" : firstLine?.text ?? "", heading?.title ?? ""];
  if (scope.some((t) => SUPERSEDED.test(t))) lower(c, "superseded_section");
  if ((block !== undefined && blockAddressesReader(page, block)) || (line !== undefined && addressesReader(line.text))) lower(c, "suspicious_context");
  // A Word redline: the value sits in a tracked insertion that is not accepted yet. Kept at its confidence, flagged.
  const inserted = (doc.revisions ?? []).find((r) => r.kind === "insertion" && r.page === page.n && r.start !== undefined && r.end !== undefined && r.start < c.end && c.start < r.end);
  if (inserted !== undefined) c.flags = [...(c.flags ?? []), `tracked_insertion: inserted by ${inserted.author || "unknown"}${inserted.date === "" ? "" : ` on ${inserted.date.slice(0, 10)}`}, not accepted yet`];
  // "CPI + 3%", "the greater of 5% or inflation": the percent is not the whole cap.
  if (typeof c.value === "number" && c.unit === "percent") {
    const lead = page.text.slice(sentenceStart(page.text, c.start), c.start + (c.end - c.start));
    if (INDEX_LINKED.test(lead)) lower(c, "index_linked: the rate is tied to an index; read the clause");
  }
}

const INDEX_LINKED = /\b(?:CPI|RPI|HICP|consumer price index|retail price index|inflation|indexed|greater of|higher of)\b|\+\s*\d/i;

const SUSPICIOUS_LINES = new WeakMap<Page, Line[]>();
function overlapsSuspicious(page: Page, start: number, end: number): boolean {
  let marked = SUSPICIOUS_LINES.get(page);
  if (marked === undefined) {
    marked = page.lines.filter((l) => l.suspicious === true);
    SUSPICIOUS_LINES.set(page, marked);
  }
  return marked.some((l) => l.start < end && start < l.end);
}

/** Finds values, leaving out the old side of a change ("from 30 days" in "changed from 30 days to 90 days"). */
function currentValues(page: Page, find: (t: string) => ValueMatch[]): (from: number, to: number) => ValueMatch[] {
  const old = replacedValues(page.text, find(page.text)).map((r) => r.old);
  return (from, to) => find(page.text.slice(from, to)).filter((m) => !old.some((o) => o.start < from + m.end && from + m.start < o.end));
}

const RENEWS = /\brenew(?:s|al|als|ed|ing)?\b|\b(?:extend(?:ed|s)?|continues?)\b[^.;]{0,60}\b(?:additional|successive|further|subsequent|from year to year)\b|\b(?:carries on|rolls (?:over|on)|continues)\b[^.;]{0,20}\buntil\b/i;
const STOPS = /\bunless\b|\bsave (?:where|that|if)\b|\bstop(?:s|ped)? (?:the|a) renewal\b|\buntil (?:either|one|you|ended)\b|\b(?:not|against|decline|declines)\s+(?:to\s+)?renew\w*\b|\bnon-?renew\w*\b|\bopt(?:s|ing)?[- ]out\b/i;
const NOTICE = /\bnotice\b|\bcancel(?:s|led|ed|lation)?\b|\bopts? out\b|\bstop(?:s|ped)? (?:the|a) renewal\b|\bnotif(?:y|ies|ied|ication)\b/i;
/** "Cancellation must reach us 60 days before the end of the contract", "tell us ... if you do not want to renew". */
const STOPS_END = /\bcancel\w*\b[^.;]{0,60}\bbefore\s+(?:the\s+)?(?:end|expiry|last\s+day)\s+of\s+(?:the|this|your|our)\s+(?:\w+\s+)?(?:contract|agreement|term|subscription|order|year|period)\b|\bcancel\w*\s+(?:the|a|any|your|this)\s+(?:automatic\s+)?renewal\b/i;
const NO_WISH = /\b(?:do|does|did)\s*(?:not|n['\u2019]t)\s+(?:want|wish|intend|plan)\s+to\s+(?:renew\b|(?:continue|extend|carry\s+on)\b(?:\s+with)?(?:\s+(?:the|this|your|our)\s+(?:\w+\s+)?(?:contract|agreement|subscription|order|term|service|plan)\b|\s*,))/i;
const TELLS = /\b(?:tell|inform|write|writing|email\w*|contact|let\s+\w+\s+know|say\s+so)\b/i;
const BEFORE_END = /^\s*(?:before|prior\s+to|ahead\s+of|in\s+advance\s+of)\s+(?:the\s+|this\s+|your\s+|our\s+)?(?:[\w-]+\s+){0,2}?(?:ends?\b|expir\w*|renew\w*|last\s+day)/i;
/** A notice about something else: a price change, a breach, ending for convenience. */
const OTHER_NOTICE = /\bnotice\s+of\s+(?:an?\s+|any\s+|the\s+|such\s+)?(?:price|pricing|fee|rate|increase|change|breach|default)|\b(?:breach|cure|cured|convenience)\b/i;
const NOTICE_AFTER = /^['\u2019]?s?['\u2019]?\s*(?:(?:prior|advance|written)\s+){0,3}(?:notice|notification)\b|^\s*(?:prior|before|in advance|ahead)\b/i;

/**
 * The notice in a renewal sentence that has no label: it must speak of renewing, of stopping it and of giving notice,
 * and the period must be the one given before the end ("at least 90 days before", "60 days' prior written notice").
 */
function renewalNotices(page: Page, values: (from: number, to: number) => ValueMatch[]): ValueMatch[] {
  const out: ValueMatch[] = [];
  for (const hit of page.text.matchAll(new RegExp(`${NOTICE.source}|${NO_WISH.source}`, "gi"))) {
    const at = hit.index ?? 0;
    const from = sentenceStart(page.text, at);
    const to = sentenceEnd(page.text, at);
    if (out.some((m) => from <= m.start && m.start < to)) continue;
    const sentence = page.text.slice(from, to);
    if (OTHER_NOTICE.test(sentence)) continue;
    if (STOPS_END.test(sentence) || (NO_WISH.test(sentence) && TELLS.test(sentence))) {
      const near = values(from, to).find((v) => BEFORE_END.test(page.text.slice(from + v.end, to)));
      if (near !== undefined) {
        out.push({ ...near, start: from + near.start, end: from + near.end });
        continue;
      }
    }
    if (!RENEWS.test(sentence) || !STOPS.test(sentence)) continue;
    const m = values(from, to).find((v) => NOTICE_AFTER.test(page.text.slice(from + v.end, to).replace(/^\s*(?:,\s*)?(?:and|but|nor)\s+(?:no|not)\s+(?:more|earlier|sooner)\s+than\s+[^.;]{1,40}?\bdays\b/i, "")));
    if (m !== undefined) out.push({ ...m, start: from + m.start, end: from + m.end });
  }
  return out;
}

interface Context {
  ignored: number;
  notes: Set<string>;
  dateOrder?: DateOrder;
  /** Where the original and each amendment start (empty when the document has no amendment). */
  sections?: Section[];
  /** Every page, to follow a table onto the next page. */
  pages?: Page[];
}

/** Data rows of a table with the page each is on, following continuation parts onto later pages. */
function tableRows(page: Page, block: Block, pages: Page[]): { page: Page; line: Line }[] {
  const out: { page: Page; line: Line }[] = [];
  let current: { page: Page; block: Block } | undefined = { page, block };
  let first = true;
  for (let guard = 0; current !== undefined && guard < 500; guard += 1) {
    const info: TableInfo | undefined = current.block.table;
    if (info === undefined) break;
    const skip = first || info.repeated_header === true ? 1 : 0;
    for (const i of info.rows.slice(skip)) {
      const line = current.page.lines[i];
      if (line !== undefined) out.push({ page: current.page, line });
    }
    first = false;
    const next: { page: number; block: number } | undefined = info.continued_on;
    const nextPage: Page | undefined = next === undefined ? undefined : pages.find((p) => p.n === next.page);
    const nextBlock: Block | undefined = next === undefined ? undefined : nextPage?.blocks[next.block];
    current = nextPage !== undefined && nextBlock !== undefined ? { page: nextPage, block: nextBlock } : undefined;
  }
  return out;
}

// ---------------------------------------------------------------- per-type extraction

/**
 * The value written right after a label: "Customer: Acme" (free text only after an explicit "Label:"), "Term is
 * twelve (12) months", or a worded payment term after "Payment terms:". `rest` is the text after the label up to the
 * end of its line or cell; `at` is its offset in the page text.
 */
function directValue(page: Page, ls: number, at: number, rest: string, spec: FieldSpec, find: (t: string) => ValueMatch[], label: string): Candidate | null {
  const colon = /^[*_]{0,3}[ \t]*[:\-–]/.test(rest);
  if (spec.type === "text" && !colon && !/[:.#]$/.test(label)) return null;
  const connector = CONNECTOR.exec(rest)?.[0].length ?? 0;
  const direct = find(rest.slice(connector))[0];
  if (direct !== undefined && direct.start === 0) return candidate(page, ls, at + connector + direct.end, direct, "exact-label", `${spec.name}.label_value`, label);
  const counted = countAfterLabel(rest, spec.type, label);
  if (counted !== null) return candidate(page, ls, at + counted.end, counted, "exact-label", `${spec.name}.label_value`, label);
  if (spec.type === "billing") {
    const own = /^[^.;\n|]{0,80}/.exec(rest.slice(connector))?.[0] ?? "";
    const m = colon ? billingIn(own) : null;
    return m === null ? null : candidate(page, ls, at + connector + m.end, m, "exact-label", `${spec.name}.label_value`, label);
  }
  if (spec.type === "payment_terms" && colon) {
    const worded = findPaymentTermsText(rest.slice(connector))[0];
    if (worded !== undefined) return candidate(page, ls, at + connector + worded.end, worded, "exact-label", `${spec.name}.label_text`, label);
  }
  return null;
}

function tableCandidates(page: Page, line: Line, labelStart: number, labelEnd: number, spec: FieldSpec, find: (t: string) => ValueMatch[], label: string, ctx: Context): Candidate[] {
  const out: Candidate[] = [];
  const cells = line.cells ?? [];
  const cellIndex = cells.findIndex((c) => c.start <= labelStart && labelStart < c.end);
  const cell = cells[cellIndex];
  if (cell === undefined) return out;
  // "Label: value" inside one cell (a grid of label/value pairs): the cell's own value, never the next cell's.
  if (labelEnd <= cell.end) {
    const own = directValue(page, labelStart, labelEnd, page.text.slice(labelEnd, cell.end), spec, find, label);
    if (own !== null) {
      own.rule = `${spec.name}.table_cell`;
      out.push(own);
      return out;
    }
    // More words after the label in its own cell ("List Price: ..." for the label "list", "Customer ID: 5" for
    // "customer"): that cell is about something else, so the next cell is not this label's value either.
    const restOfCell = page.text.slice(labelEnd, cell.end);
    if (restOfCell.slice(CONNECTOR.exec(restOfCell)?.[0].length ?? 0).trim() !== "") return out;
  }
  // Label in a row: the value sits in a later cell of the same row.
  for (const next of cells.slice(cellIndex + 1)) {
    const m = find(next.text)[0];
    if (m !== undefined) {
      out.push(candidate(page, line.start, line.end, m, "exact-label", `${spec.name}.table_row`, label));
      return out;
    }
  }
  // Label as a column header: the value is in the Total row, or in the only data row. A table that goes on to the
  // next page is read as one table, and the value is cited on the page its row is on. A repeated header on a
  // continuation part is not read again.
  const block = page.blocks.find((b) => b.kind === "table" && b.lines.some((i) => page.lines[i] === line));
  if (block?.table === undefined || block.table.continues_from !== undefined || page.lines[block.table.rows[0] ?? -1] !== line || cell.col === undefined) return out;
  const rows = tableRows(page, block, ctx.pages ?? [page]);
  const total = rows.find((r) => /^(grand\s+)?total\b/i.test(r.line.cells?.[0]?.text ?? r.line.text));
  // A yearly or monthly amount is never the total of several periods: "Annual fee" over three years adds up to the
  // contract's value, not to a year's. price_schedules holds each period's amount.
  const periods = rows.filter((r) => r !== total && isPeriodCell(r.line.cells?.[0]?.text ?? ""));
  if ((spec.sentence === "annual_fee" || spec.sentence === "monthly_fee") && periods.length > 1) {
    ctx.notes.add(`column "${cell.text}" on page ${page.n} gives an amount per period; see price_schedules`);
    return out;
  }
  const target = total ?? (rows.length === 1 ? rows[0] : undefined);
  if (target === undefined) {
    if (rows.length > 1) ctx.notes.add(`column "${cell.text}" found in the table on page ${page.n}, but the table has no Total row`);
    return out;
  }
  const valueCell = target.line.cells?.find((c) => c.col === cell.col);
  const m = valueCell === undefined ? undefined : find(valueCell.text)[0];
  if (m !== undefined) out.push(candidate(target.page, target.line.start, target.line.end, m, "exact-label", `${spec.name}.${total !== undefined ? "table_total" : "table_single"}`, label));
  return out;
}

/**
 * A per-unit amount for a total field: use a "Total: $X" stated later on the same line, else keep the unit amount
 * as weak so it is never reported as the total.
 */
function totalOrUnit(page: Page, spec: FieldSpec, c: Candidate, find: (t: string) => ValueMatch[]): Candidate {
  if (spec.total !== true || c.unit === undefined) return c;
  const line = lineAt(page, c.start);
  const lineEnd = line?.end ?? page.text.length;
  const rest = page.text.slice(c.end, lineEnd);
  const total = /\btotal\b/i.exec(rest);
  if (total !== null) {
    const from = c.end + total.index + total[0].length;
    const m = find(page.text.slice(from, lineEnd)).find((v) => v.unit === undefined && v.currency === c.currency);
    if (m !== undefined) {
      const t = candidate(page, c.start, from + m.end, m, "pattern", `${spec.name}.label_line_total`, c.label);
      return t;
    }
  }
  lower(c, `per_unit: ${c.unit}, not a total`);
  return c;
}

function excludedByContext(page: Page, spec: FieldSpec, c: Candidate): boolean {
  if (spec.exclude_context === undefined && spec.exclude_unless === undefined) return false;
  const sentence = page.text.slice(sentenceStart(page.text, c.start), sentenceEnd(page.text, c.end));
  const has = (words: string[]): boolean => words.some((w) => phraseRegex(w)?.test(sentence) === true);
  if (has(spec.exclude_context ?? [])) return true;
  const soft = spec.exclude_unless;
  return soft !== undefined && has(soft.words) && !has(soft.unless);
}

/**
 * A quote has to be long enough to find the place again (see verify.ts), so a short one takes in the words around it,
 * on its own line and in its own sentence. "Net 45" and "due on receipt" name their own meaning and stay as they are.
 */
function widen(page: Page, from: number, to: number): [number, number] {
  let [start, end] = [from, to];
  if (/\bnet\b|\breceipt\b/i.test(page.text.slice(from, to))) return [start, end];
  const line = lineAt(page, start);
  const first = Math.max(line?.start ?? 0, sentenceStart(page.text, start));
  const last = Math.max(end, Math.min(line?.end ?? page.text.length, sentenceEnd(page.text, end)));
  while (end - start < 24 && end < last) end = Math.min(last, end + (/^\s*\S+/.exec(page.text.slice(end, last))?.[0].length ?? last - end));
  while (end - start < 24 && start > first) start = Math.max(first, start - (/\S+\s*$/.exec(page.text.slice(first, start))?.[0].length ?? start - first));
  return [start, end];
}

/** Values a sentence rule reads, where no label or phrase in the same sentence has given one already. */
function sentenceCandidates(page: Page, spec: FieldSpec, ctx: Context, had: readonly Candidate[]): Candidate[] {
  if (spec.sentence === undefined) return [];
  const out: Candidate[] = [];
  for (const m of sentenceValues(page.text, spec.sentence, ctx.dateOrder)) {
    if (overlapsSuspicious(page, m.start, m.end)) {
      ctx.ignored += 1;
      continue;
    }
    // A table cell is read by its heading, never as a sentence; a row of a label and its value reads as a line.
    if ((lineAt(page, m.start)?.cells?.length ?? 0) > 2) continue;
    // A label on the same line has the value already; elsewhere a second reading that differs is a conflict to show.
    const line = lineAt(page, m.start);
    const sentence = [sentenceStart(page.text, m.start), sentenceEnd(page.text, m.end)] as const;
    if (had.some((c) => (line !== undefined && c.start < line.end && line.start < c.end) || (c.start < sentence[1] && sentence[0] < c.end && String(c.value) === String(m.value)))) continue;
    const value = spec.type === "boolean" ? { ...m, value: m.value === "yes" } : m;
    const [start, end] = widen(page, m.start, m.end);
    const c = candidate(page, start, end, value as ValueMatch, "pattern", `${spec.name}.sentence_${spec.sentence}`);
    if (spec.sentence === "annual_fee") c.flags = [...(c.flags ?? []), "yearly_fee: the text gives a yearly fee and does not call it ARR; check it recurs for the whole term"];
    if (spec.type === "billing" && /^(?:monthly|quarterly|semi-annually|annually)$/.test(String(m.value))) c.flags = [...(c.flags ?? []), "timing_not_read: no 'in advance' or 'in arrears' was read; check whether the text says it another way"];
    out.push(c);
  }
  return out;
}

function labelCandidates(page: Page, spec: FieldSpec, ctx: Context): Candidate[] {
  const find = finderFor(spec.type, ctx.dateOrder === undefined ? {} : { dateOrder: ctx.dateOrder });
  if (find === null) return [];
  const current = currentValues(page, find);
  const out: Candidate[] = [];
  for (const label of spec.labels ?? []) {
    const re = phraseRegex(label);
    if (re === null) continue;
    for (const hit of page.text.matchAll(re)) {
      const ls = hit.index ?? 0;
      const le = ls + hit[0].length;
      if (overlapsSuspicious(page, ls, le)) {
        ctx.ignored += 1;
        continue;
      }
      const line = lineAt(page, ls);
      if (line === undefined) continue;
      const cell = line.cells?.find((c) => c.start <= ls && ls < c.end);
      const lead = page.text.slice(Math.max(cell?.start ?? 0, sentenceStart(page.text, ls), cell === undefined && opensValue(page.text.slice(le, line.end)) ? line.start : 0), ls);
      // "Early termination by Customer:" is not the label "Customer"; a "further term" is not the term.
      if (longerLabel(lead, page.text.slice(le, line.end), spec.type, spec.not_after ?? [])) continue;
      const had = out.length;
      const renewal = (): void => {
        if (spec.sentence === "term" && /\brenewal\s+$/i.test(lead)) for (const c of out.slice(had)) lower(c, "renewal_term: the length of a renewal, not of the first term");
      };
      if (line.cells !== undefined && line.cells.length >= 2) {
        out.push(...tableCandidates(page, line, ls, le, spec, find, label, ctx));
        renewal();
        continue;
      }
      // exact-label: the value right after the label (and an optional connector) on the same line. Free text is
      // read only after an explicit "Label:" (or a label that ends in ":", "." or "#", like "Order Form No.") so
      // "Customer shall pay" never becomes a name.
      const rest = page.text.slice(le, line.end);
      const direct = directValue(page, ls, le, rest, spec, find, label);
      if (direct !== null && (spec.type === "text" || current(direct.start, direct.end).length > 0 || find(page.text.slice(direct.start, direct.end)).length === 0)) {
        out.push(direct);
        renewal();
        continue;
      }
      if (spec.type === "text") continue;
      // pattern: a typed value later in the same sentence, else earlier in it.
      const sEnd = sentenceEnd(page.text, le);
      const first = current(le, sEnd).filter((m) => !overlapsSuspicious(page, le + m.start, le + m.end))[0];
      // "if the total fees paid exceed $X", "at the start of the Initial Term, hire is waived for 2 months": the words
      // between the two give the value to something else.
      const after = first !== undefined && foreignGap(page.text.slice(le, le + first.start), spec.type, page.text.slice(le + first.end, sEnd)) ? undefined : first;
      if (first !== undefined && after === undefined) continue;
      // "at no charge, and the fee reflects ten months": a period further on is not the free one; the sentence rule reads those.
      if (after !== undefined && !(spec.sentence === "free_period" && after.start > 20)) {
        out.push(candidate(page, ls, le + after.end, after, "pattern", `${spec.name}.label_sentence`, label));
        continue;
      }
      // A value before its label ("sixty (60) days' notice", "a 5% increase") is read only for days and percent.
      const sStart = sentenceStart(page.text, ls);
      const beforeAll = spec.type === "days" || spec.type === "percent" ? current(sStart, ls) : [];
      const before = beforeAll[beforeAll.length - 1];
      if (before !== undefined && !overlapsSuspicious(page, sStart + before.start, sStart + before.end)) {
        out.push(candidate(page, sStart + before.start, le, before, "pattern", `${spec.name}.label_sentence_before`, label));
        continue;
      }
      // weak: the label ends its line and the value opens the next line.
      if (page.text.slice(le, line.end).trim().replace(/[:\-–]$/, "") === "") {
        const next = page.lines.find((l) => l.start > line.end);
        if (next !== undefined && !next.suspicious) {
          const m = find(next.text)[0];
          if (m !== undefined && m.start <= 2) out.push(candidate(page, ls, next.start + m.end, m, "weak", `${spec.name}.next_line`, label));
        }
      }
    }
  }
  if (spec.renewal_sentence === true) {
    for (const m of renewalNotices(page, current)) {
      if (overlapsSuspicious(page, m.start, m.end)) {
        ctx.ignored += 1;
        continue;
      }
      const from = sentenceStart(page.text, m.start);
      const to = sentenceEnd(page.text, m.end);
      if (out.some((c) => c.start < to && from < c.end)) continue;
      const [start, end] = widen(page, m.start, Math.max(m.end, Math.min(to, m.end + (/^[^.;\n]{0,40}/.exec(page.text.slice(m.end, to))?.[0].replace(/\s+\S*$/, "").length ?? 0))));
      out.push(candidate(page, start, end, m, "pattern", `${spec.name}.renewal_sentence`));
    }
  }
  out.push(...sentenceCandidates(page, spec, ctx, out));
  if (spec.match_without_label === true) {
    for (const m of current(0, page.text.length)) {
      if (overlapsSuspicious(page, m.start, m.end)) {
        ctx.ignored += 1;
        continue;
      }
      if (out.some((c) => c.start <= m.start && m.end <= c.end)) continue;
      const [start, end] = widen(page, m.start, m.end);
      out.push(candidate(page, start, end, m, "pattern", `${spec.name}.pattern`));
    }
  }
  const kept = out.filter((c) => {
    const [from, to] = [sentenceStart(page.text, c.start), sentenceEnd(page.text, c.end)];
    // A discount for paying early is neither the price discount nor the day the invoice is due.
    if ((spec.type === "payment_terms" || (spec.type === "percent" && spec.not_after !== undefined)) && settlesEarly(page.text.slice(from, c.end), page.text.slice(c.end, to), spec.type)) {
      ctx.notes.add(`a match on page ${page.n} was dropped: it is the term of a discount for paying early`);
      return false;
    }
    if ((spec.sentence === "term" || (spec.type === "percent" && spec.not_after !== undefined) || (spec.type === "money" && spec.total === true)) && otherSubject(page.text.slice(from, c.end), page.text.slice(c.end, to), spec.type)) {
      ctx.notes.add(`a match on page ${page.n} was dropped: its clause is about something else`);
      return false;
    }
    // "The share is increased to 12 percent": a new figure, not a rise by that much every year.
    if (spec.sentence === "increase" && /\b(?:increased?|raised?|rises?|lifted)\s+to\s+(?:an?\s+)?$/i.test(page.text.slice(from, c.end).replace(/\s*(?:\([^)]*\)|\d[\d.,]*)\s*(?:%|per\s?cent)?\s*$/i, " "))) {
      ctx.notes.add(`a match on page ${page.n} was dropped: the figure is raised to it, not by it`);
      return false;
    }
    if (!excludedByContext(page, spec, c)) return true;
    ctx.notes.add(`a match on page ${page.n} was dropped: its sentence mentions ${[...(spec.exclude_context ?? []), ...(spec.exclude_unless?.words ?? [])].join(", ")}`);
    return false;
  });
  if (spec.type === "percent" && spec.not_after !== undefined) {
    for (const c of kept) if (conditionalOn(page.text.slice(sentenceStart(page.text, c.start), sentenceEnd(page.text, c.end)))) lower(c, "conditional: it is owed only if something happens; read the sentence");
  }
  const ww = spec.weak_without;
  if (ww !== undefined) {
    for (const c of kept) {
      const sentence = page.text.slice(sentenceStart(page.text, c.start), sentenceEnd(page.text, c.end));
      if (!ww.words.some((w) => phraseRegex(w)?.test(sentence) === true)) lower(c, ww.flag);
    }
  }
  return (spec.name === "discount" ? severalDiscounts(page, kept, spec) : kept).map((c) => totalOrUnit(page, spec, c, find));
}

/** "Loyalty discount: 0%. Bundle discount: 14%": a named discount of nothing gives way to one that applies. With none, it is a lead. */
function severalDiscounts(page: Page, kept: Candidate[], spec: FieldSpec): Candidate[] {
  const others = kept.filter((c) => typeof c.value === "number" && c.value > 0);
  const zeros = kept.filter((c) => c.value === 0);
  if (others.length === 0 || zeros.length === 0) return kept;
  const named = (c: Candidate): boolean => /[\p{L}-]{3,}\s+$/u.test(page.text.slice(Math.max(lineAt(page, c.start)?.start ?? 0, sentenceStart(page.text, c.start)), c.start));
  const applies = others.some((c) => c.confidence !== "weak" && doubtOf(page, c, c.value, spec) === undefined);
  if (applies) return kept.filter((c) => c.value !== 0 || !named(c));
  for (const c of zeros) if (named(c)) lower(c, "several_discounts: the paper names more than one discount; read which one applies");
  return kept;
}

/** A negation shortly before a phrase, in the same clause ("does not renew automatically", "shall not be renewed"). */
export function negatedBefore(text: string, start: number): boolean {
  const before = text.slice(Math.max(0, start - 40), start);
  const clause = before.split(/[.;:!?[\]☐☑☒□■]/).pop() ?? before;
  return /\b(not|no|never|neither|nor|without)\b(\s+\S+){0,3}\s*$/i.test(clause) || /n't\b(\s+\S+){0,3}\s*$/i.test(clause);
}

/**
 * What follows a yes/no phrase on its line: a ticked box, an explicit answer after a colon, or a negation after the
 * phrase. "unless" is not a negation: "renews automatically unless either party gives notice" is an auto-renewal.
 */
export function answerAfter(rest: string): { value: boolean; end: number; confidence: Confidence; rule: string } | null {
  const box = /\[\s*[xX\u2713\u2714]\s*\]\s*(yes|no|true|false)\b|[\u2612\u2611]\s*(yes|no|true|false)\b/i.exec(rest);
  if (box !== null) {
    const word = (box[1] ?? box[2] ?? "").toLowerCase();
    return { value: word === "yes" || word === "true", end: box.index + box[0].length, confidence: "exact-label", rule: "checkbox" };
  }
  // The answer word must end the line or be followed by punctuation: "Auto-renewal: No later than..." is not "No".
  const END = String.raw`(?=[ \t]*(?:[.;,)\]]|$))`;
  const no = new RegExp(String.raw`^[ \t]*(?:[:=\-\u2013][ \t]*|is[ \t]+)(no|none|n\/a|false|not applicable|excluded|not included|disabled|off|inactive)${END}`, "i").exec(rest);
  if (no !== null) return { value: false, end: no[0].length, confidence: "exact-label", rule: "answer_no" };
  const notApply = /^[ \t]*(?:(?:does|do|shall|will)[ \t]+not[ \t]+apply|(?:is|are)[ \t]+(?:not[ \t]+(?:applicable|included|offered)|excluded))\b/i.exec(rest);
  if (notApply !== null) return { value: false, end: notApply[0].length, confidence: "pattern", rule: "phrase_not_applied" };
  const yes = new RegExp(String.raw`^[ \t]*(?:[:=\-\u2013][ \t]*)(yes|true|applies|included|enabled|on|active)${END}`, "i").exec(rest);
  if (yes !== null) return { value: true, end: yes[0].length, confidence: "exact-label", rule: "answer_yes" };
  // A phrase used as a label with some other answer ("Auto-renewal: see Section 9") says nothing either way.
  if (/^[ \t]*:[ \t]*\S/.test(rest)) return { value: true, end: 0, confidence: "weak", rule: "label_without_answer" };
  return null;
}

function booleanCandidates(page: Page, spec: FieldSpec, ctx: Context): Candidate[] {
  const out: Candidate[] = [];
  const falseSpans: { start: number; end: number }[] = [];
  const scan = (phrases: string[], value: boolean): void => {
    for (const phrase of phrases) {
      const re = phraseRegex(phrase);
      if (re === null) continue;
      for (const hit of page.text.matchAll(re)) {
        const start = hit.index ?? 0;
        const end = start + hit[0].length;
        if (overlapsSuspicious(page, start, end)) {
          ctx.ignored += 1;
          continue;
        }
        if (value && falseSpans.some((s) => s.start < end && start < s.end)) continue;
        // "This Order Form expires at the end of the Term" is not about unused credits.
        const needs = spec.needs_subject;
        if (needs?.phrases.includes(phrase) === true && !needs.words.some((w) => phraseRegex(w)?.test(page.text.slice(sentenceStart(page.text, start), sentenceEnd(page.text, end))) === true)) continue;
        // "does not renew automatically": a true phrase under a negation reads as false.
        if (value && negatedBefore(page.text, start)) {
          const from = Math.max(sentenceStart(page.text, start), start - 40);
          const cut = page.text.slice(from, start).search(/\b(not|no|never|neither|nor|without)\b|\S+n't\b/i);
          const s0 = cut < 0 ? from : from + cut;
          falseSpans.push({ start: s0, end });
          out.push(candidate(page, s0, end, { start: s0, end, value: false, display: "no" }, "pattern", `${spec.name}.negated_true_phrase`, phrase));
          continue;
        }
        // "Auto-renew: No", "Auto-Renewal: [ ] Yes [X] No", "Auto-renewal does not apply".
        // "The standard auto-renewal clause is excluded", an option with an empty box: no yes, and nothing to hide the
        // sentence that does say it.
        const doubt = value ? doubtOf(page, { start, end }, true, spec) : undefined;
        if (doubt?.kind === "refused" && !/\b(?:deleted|removed|struck)\b/i.test(page.text.slice(end, sentenceEnd(page.text, end)))) {
          ctx.notes.add(`a match on page ${page.n} was dropped: ${doubt.why}`);
          continue;
        }
        const answer = value ? answerAfter(page.text.slice(end, lineAt(page, start)?.end ?? end)) : null;
        if (answer !== null) {
          if (!answer.value) falseSpans.push({ start, end: end + answer.end });
          const c = candidate(page, start, end + answer.end, { start, end, value: answer.value, display: answer.value ? "yes" : "no" }, answer.confidence, `${spec.name}.${answer.rule}`, phrase);
          out.push(c);
          continue;
        }
        // "Section 8(b) (Automatic Renewal) is hereby deleted": the clause is gone, unless new wording replaces it.
        const gone = value ? /^[^.;]{0,30}\b(?:is|are)\s+(?:hereby\s+)?(?:deleted|removed|struck)\b([^.;]*)/i.exec(page.text.slice(end, sentenceEnd(page.text, end))) : null;
        if (gone !== null) {
          const replaced = /\b(?:replac|substitut|insert)\w*/i.test(gone[1] ?? "");
          const c = candidate(page, start, end + gone[0].length - (gone[1]?.length ?? 0), { start, end, value: false, display: "no" }, "pattern", `${spec.name}.phrase_deleted`, phrase);
          if (replaced) lower(c, "clause_replaced: the clause is deleted and replaced; read the new wording");
          falseSpans.push({ start, end: c.end });
          out.push(c);
          continue;
        }
        if (!value) falseSpans.push({ start, end });
        out.push(candidate(page, start, end, { start, end, value, display: value ? "yes" : "no" }, "pattern", `${spec.name}.${value ? "true" : "false"}_phrase`, phrase));
      }
    }
  };
  scan(spec.false_phrases ?? [], false);
  scan(spec.true_phrases ?? [], true);
  out.push(...sentenceCandidates(page, spec, ctx, out));
  if (spec.flag_partial === true) {
    for (const c of out) {
      if (c.value !== true) continue;
      const line = lineAt(page, c.start);
      const from = Math.max(sentenceStart(page.text, c.start), line?.cells !== undefined ? line.start : 0);
      const part = findPercent(page.text.slice(from, c.end)).pop();
      if (part !== undefined) c.flags = [...(c.flags ?? []), `partial: the sentence names ${part.display}; read how much of it this covers`];
    }
  }
  return out.filter((c) => !excludedByContext(page, spec, c));
}

function clauseCandidates(page: Page, spec: FieldSpec, ctx: Context): Candidate[] {
  const out: Candidate[] = [];
  for (const phrase of spec.phrases ?? []) {
    const re = phraseRegex(phrase);
    if (re === null) continue;
    for (const hit of page.text.matchAll(re)) {
      const start = hit.index ?? 0;
      const end = start + hit[0].length;
      if (overlapsSuspicious(page, start, end)) {
        ctx.ignored += 1;
        continue;
      }
      if (out.some((c) => c.start < end && start < c.end)) continue;
      out.push(candidate(page, start, end, { start, end, value: phrase, display: phrase }, "pattern", `${spec.name}.phrase`, phrase));
    }
  }
  return out;
}

/** A period's unit is part of its value: 3 months and 3 days differ. */
const PERIOD_UNITS = new Set(["days", "business_days", "months"]);
const periodUnit = (c: Candidate): string => (c.unit !== undefined && PERIOD_UNITS.has(c.unit) ? c.unit : "");
const sameValue = (a: Candidate, b: Candidate): boolean => String(a.value).toLowerCase() === String(b.value).toLowerCase() && (a.currency ?? "") === (b.currency ?? "") && periodUnit(a) === periodUnit(b);

function labelOrder(spec: FieldSpec, c: Candidate): number {
  const list = spec.labels ?? spec.true_phrases ?? spec.phrases ?? [];
  const i = c.label === undefined ? list.length : list.indexOf(c.label);
  return i < 0 ? list.length : i;
}

/** The flag for text another tool read, or undefined when this skill read the document itself. */
export function secondHand(format: DocumentJson["source"]["format"]): string | undefined {
  if (format === "firecrawl_json" || format === "ocr_json" || format === "tesseract_tsv") return "ocr_source: text from OCR; check the value against the scan";
  if (format === "docling_json" || format === "mineru_json") return "converted_source: text from another tool's reading, which may be OCR; check the value against the original";
  return undefined;
}

/** "The term starts on the Launch Date", "on delivery": an event, unless it is one of the paper's own dates. */
const STARTS_ON_EVENT = /\b(?:[Tt]erm|[Ss]ubscription|[Ss]ervices?|[Ff]ees?|[Cc]ontract)\b[^.;]{0,60}?\b(?:starts?|begins?|commences?|runs?)\s+(?:on|from|with|upon|after)\s+(?:the\s+)?(?:(?!(?:Effective|Start|Order|Commencement|Subscription|Signature|Agreement|Contract)\b)((?:[A-Z][\w-]*\s+){1,3}Date)\b|(?:go[- ]live|acceptance|delivery|activation|installation|completion|handover|first\s+(?:use|login))\b)/;
/** The event's name, when the page gives it no date of its own. */
const startsOnEvent = (text: string): boolean => {
  const m = STARTS_ON_EVENT.exec(text);
  return m !== null && (m[1] === undefined || !new RegExp(`${m[1].replace(/\s+/g, "\\s+")}\\s*(?::|\\||is|means)\\s*\\W?\\s*\\d`, "i").test(text));
};
const WAITS = /\b(?:term|fees?|subscription)\b[^.;]{0,40}\b(?:shall|will|do|does)\s+not\s+(?:commence|begin|start|accrue)\b[^.;]{0,80}\buntil\b/i;

/**
 * Whether the sentence states the value. One that is negated, struck, unticked, asked for or turned down is no match;
 * one that depends on an option, an event or another paper is weak, with the reason.
 */
function stated(pages: readonly Page[], spec: FieldSpec, c: Candidate, ctx: Context): boolean {
  const page = pages.find((p) => p.n === c.page);
  if (page === undefined) return true;
  let doubt: Doubt | undefined;
  for (const span of valueSpans(page, c, c.value, spec, ctx.dateOrder)) {
    const one = doubtOf(page, span, c.value, spec);
    if (one === undefined) return true;
    doubt ??= one;
  }
  if (doubt === undefined) return true;
  if (doubt.kind === "refused") {
    ctx.notes.add(`a match on page ${page.n} was dropped: ${doubt.why}`);
    return false;
  }
  lower(c, `not_firm: ${doubt.why}; read the sentence`);
  return true;
}

/** "$80,000 less a 15% discount, i.e. $68,000": the fee is the result. */
function resultOf(page: Page, c: Candidate): void {
  const line = /^[^\n]{0,200}/.exec(page.text.slice(c.end))?.[0] ?? "";
  const sum = /^\W{0,3}(?:less|minus|reduced\s+by|after|net\s+of|with)\b[^;\n]{0,90}?(?:\bi\.\s?e\.?|=|\bthat\s+is|\bbeing|\bmakes|\bmaking|\bcomes\s+to|\bgiving|\bso)\s*[:,]?\s*/i.exec(line);
  if (sum === null) return;
  const m = findMoney(line.slice(sum[0].length))[0];
  if (m === undefined || m.start > 1 || m.unit !== undefined) return lower(c, "reduced: the sentence takes something off this amount; read it");
  c.value = m.value;
  c.display = m.display;
  c.end += sum[0].length + m.end;
  c.text = page.text.slice(c.start, c.end);
  c.confidence = "pattern";
}

export function extractField(doc: DocumentJson, spec: FieldSpec, ctx: Context): FieldResult {
  const result: FieldResult = { name: spec.name, type: spec.type, status: "not found", candidates: 0 };
  const readable = doc.pages.filter((p) => p.status === "ok" && p.text !== "");
  const skipped = doc.pages.filter((p) => p.status !== "ok").map((p) => p.n);
  if (readable.length === 0) {
    result.status = "not assessed";
    result.note = doc.not_assessed_reason ?? "no readable text";
    return result;
  }
  const local: Context = { ignored: 0, notes: new Set(), pages: doc.pages };
  const second = secondHand(doc.source.format);
  if (ctx.dateOrder !== undefined) local.dateOrder = ctx.dateOrder;
  let all: Candidate[] = [];
  for (const page of readable) {
    if (spec.type === "boolean") all.push(...booleanCandidates(page, spec, local));
    else if (spec.type === "clause") all.push(...clauseCandidates(page, spec, local));
    else all.push(...labelCandidates(page, spec, local));
  }
  ctx.ignored += local.ignored;
  if (spec.type === "money" && spec.name !== "list_price") for (const c of all) {
    const page = readable.find((p) => p.n === c.page);
    if (page !== undefined) resultOf(page, c);
  }
  if (spec.type !== "clause") all = all.filter((c) => stated(readable, spec, c, local));
  // A printed table of contents names sections, not terms: nothing on its lines is a value.
  const onToc = (c: Candidate): boolean => readable.find((p) => p.n === c.page)?.lines.some((l) => l.toc === true && l.start < c.end && c.start < l.end) === true;
  all = all.filter((c) => !onToc(c));
  const sections = ctx.sections ?? [];
  // An amendment's own date is never the order's start, read or not. (A file that is nothing but an amendment has no sections.)
  all = all.filter((c) => !ownEffectiveDate(spec, c, sections));
  for (const c of all) {
    const page = readable.find((p) => p.n === c.page);
    if (page !== undefined) contextFlags(doc, page, c);
    // The paper's date is not the term's start when the term or the fees wait for an event.
    if (spec.sentence === "start" && c.label === "effective date" && readable.some((p) => WAITS.test(p.text) || startsOnEvent(p.text))) lower(c, "start_depends_on_event: the term or the fees begin only after an event; read the clause");
  }
  // Drop exact duplicates (two labels hitting the same value span).
  all = all.filter((c, i) => all.findIndex((d) => d.page === c.page && d.start === c.start && d.end === c.end && sameValue(c, d)) === i);
  all.sort((a, b) => RANK[a.confidence] - RANK[b.confidence] || labelOrder(spec, a) - labelOrder(spec, b) || a.page - b.page || a.start - b.start);
  result.candidates = all.length;
  const notes = [...local.notes];
  if (local.ignored > 0) notes.push(`${local.ignored} match(es) on instruction-like lines ignored`);
  if (skipped.length > 0) notes.push(`pages ${skipped.join(", ")} not assessed`);
  if (notes.length > 0) result.note = notes.join("; ");
  if (spec.type === "clause") {
    if (all.length === 0) return result;
    if (second !== undefined) for (const c of all) c.flags = [...(c.flags ?? []), second];
    all.sort((a, b) => a.page - b.page || a.start - b.start);
    result.status = "found";
    result.matches = all;
    result.value = [...new Set(all.map((c) => String(c.value)))].join("; ");
    result.display = result.value;
    return result;
  }
  // Text this skill did not read itself (OCR, or another tool's reading): misread digits are possible, so no value is above pattern confidence. Capped
  // after ranking, so the order among matches stays the one the text gives.
  if (second !== undefined) {
    for (const c of all) {
      if (c.confidence === "exact-label") c.confidence = "pattern";
      c.flags = [...(c.flags ?? []), second];
    }
  }
  // A paper that is withdrawn, a draft or somebody else's sets nothing; what it says is named.
  const aside = all.filter((c) => sectionOf(sections, c)?.withheld !== undefined);
  all = all.filter((c) => !aside.includes(c));
  const unused = aside.filter((c, i) => (all[0] === undefined || !sameValue(c, all[0])) && aside.findIndex((d) => sameValue(c, d)) === i).map((c) => `not_used: ${sectionOf(sections, c)?.title}, page ${c.page} says ${c.display}, and ${sectionOf(sections, c)?.withheld}`);
  const best = all[0];
  if (best === undefined) {
    if (unused.length > 0) result.flags = unused;
    return result;
  }
  result.status = "found";
  for (const key of ["value", "display", "unit", "currency", "days", "page", "start", "end", "text", "confidence", "rule", "label", "flags"] as const) {
    if (best[key] !== undefined) (result as unknown as Record<string, unknown>)[key] = best[key];
  }
  // A plain weak match (a value on the next line) is not a conflict; one lowered for its context is.
  const conflicts = all.filter((c) => c !== best && (c.confidence !== "weak" || (c.flags ?? []).some((f) => f !== second)) && !sameValue(c, best));
  if (conflicts.length > 0) result.conflicts = conflicts;
  if (sections.length > 0) noteAmendment(doc, spec, result, best, all, sections);
  if (unused.length > 0) result.flags = [...(result.flags ?? []), ...unused];
  return result;
}

/** Wording that says an amount takes the place of the old one, for fields where an amendment may also add. */
const REPLACES = /\b(?:replac\w*|restat\w*|supersed\w*|in lieu of|(?:chang|amend|revis|increas|reduc|decreas|lower|rais|adjust)\w*\s+(?:from\b(?:[^.;]|\.(?=\d)){0,80}?\s)?to)\b/i;

/** Set the latest amendment's value beside the original's, or say why a person has to read the amendment. */
function noteAmendment(doc: DocumentJson, spec: FieldSpec, result: FieldResult, best: Candidate, all: Candidate[], sections: Section[]): void {
  const inAmendment = (c: Candidate): boolean => sectionOf(sections, c)?.kind === "amendment";
  // Stated only in an amendment: the original may say it in words no rule reads, so the value is never called its own.
  const original = inAmendment(best) ? all.find((c) => !inAmendment(c)) : best;
  const replaces = (c: Candidate): boolean => {
    const text = doc.pages.find((p) => p.n === c.page)?.text ?? "";
    const sentence = text.slice(sentenceStart(text, c.start), sentenceEnd(text, c.end));
    const find = finderFor(spec.type, {});
    return REPLACES.test(sentence) || (find !== null && replacedValues(sentence, find(sentence)).some((r) => r.new.value === c.value));
  };
  // Another value of the same kind in the amendment's sentence, apart from the old one it names.
  const others = (c: Candidate): string | undefined => {
    const page = doc.pages.find((p) => p.n === c.page);
    const find = finderFor(spec.type, {});
    if (page === undefined || find === null || spec.type === "money" || spec.type === "date" || spec.type === "text") return undefined;
    const { from, to } = placeOf(page, { start: Math.max(c.start, c.end - 1), end: c.end });
    const text = page.text.slice(from, to);
    const found = find(text);
    const old = replacedValues(text, found).map((r) => r.old);
    return found.find((m) => !old.includes(m) && m.value !== c.value && !(original !== undefined && m.value === original.value))?.display;
  };
  // "If Customer renews, Payment Terms will become Net 90": nothing is amended yet.
  for (const c of all) {
    const text = doc.pages.find((p) => p.n === c.page)?.text ?? "";
    if (spec.type !== "boolean" && spec.type !== "days" && inAmendment(c) && hangsOn(text.slice(sentenceStart(text, c.start), sentenceEnd(text, c.end)))) lower(c, "conditional: the amendment changes this only if something happens");
  }
  const reading = readAmendment(spec, original, all, sections, sameValue, replaces, others);
  if (original === undefined) {
    const title = sectionOf(sections, best)?.title ?? "an amendment";
    result.flags = [...(result.flags ?? []), `only_in_amendment: ${title} states this and nothing was read in the original; look it up there`];
  }
  // An amendment that speaks of this field in words no rule reads: the value set beside the original may be out of date.
  const unread = unreadAmendment(doc, spec, all, sections, reading.amended);
  if (unread !== undefined) {
    delete reading.amended;
    reading.unclear = unread;
  }
  if (original !== undefined && original !== best) {
    for (const key of ["value", "display", "unit", "currency", "days", "page", "start", "end", "text", "confidence", "rule", "label", "flags"] as const) {
      const v = original[key];
      if (v === undefined) delete (result as unknown as Record<string, unknown>)[key];
      else (result as unknown as Record<string, unknown>)[key] = v;
    }
    const others = all.filter((c) => c !== original && !sameValue(c, original));
    if (others.length > 0) result.conflicts = others;
    else delete result.conflicts;
  }
  if (reading.amended === undefined && reading.unclear === undefined) return;
  if (reading.amended !== undefined) {
    const a = reading.amended;
    result.amended = a;
    result.flags = [...(result.flags ?? []), `amended: ${a.display} in ${a.amendment}, page ${a.page}${a.effective === undefined ? "" : `, effective ${a.effective}`}; confirm it is signed`];
  } else result.flags = [...(result.flags ?? []), `amendment_unclear: ${reading.unclear}`];
}

/** The later amendment whose sentence is about this field, when no value could be read there. */
function unreadAmendment(doc: DocumentJson, spec: FieldSpec, all: readonly Candidate[], sections: readonly Section[], amended: Amended | undefined): string | undefined {
  const about = AMENDS[spec.name];
  if (about === undefined) return undefined;
  const at = amended === undefined ? -1 : sections.findIndex((s) => s === sectionOf(sections, { page: amended.page, start: amended.start }));
  for (const sentence of sentencesOf(doc.pages)) {
    const section = sectionOf(sections, sentence);
    if (section?.kind !== "amendment" || section.withheld !== undefined || !about(sentence.text)) continue;
    const i = sections.indexOf(section);
    const later = amended === undefined || (section.effective !== undefined && amended.effective !== undefined ? section.effective > amended.effective : i > at);
    if (!later || all.some((c) => sectionOf(sections, c) === section)) continue;
    return `${section.title}, page ${sentence.page} may change this, and no value was read there: read "${sentence.text.replace(/\s+/g, " ").slice(0, 160)}"`;
  }
  return undefined;
}

/** Sentences in an amendment that are about a field, however they put it. Narrow: boilerplate must not trigger them. */
const AMENDS: Record<string, (text: string) => boolean> = {
  price_uplift_cap: (t) => /\b(?:uplift|cap(?:ped)?|(?:price|fee|renewal)\s+increases?|increases?\s+(?:in|of|to)\s+(?:the\s+)?(?:fees?|prices?))\b/i.test(t) && (findPercent(t).length > 0 || /\b(?:waiv\w*|remov\w*|delet\w*|no\s+longer|no\s+(?:\w+\s+)?(?:uplift|increases?|cap)|not\s+apply|lifted|dropped|frozen)\b/i.test(t)) && !/\b(?:late|overdue|interest|discount|liabilit\w*)\b/i.test(t),
  arr: (t) => findMoney(t).length > 0 && /\b(?:annual|yearly|per\s+(?:year|annum)|a\s+year|every\s+year|each\s+year)\b/i.test(t) && /\b(?:fees?|charg\w*|pric\w*|subscription|pays?|costs?)\b/i.test(t) && !/\b(?:liabilit\w*|insur\w*|budget|travel|expenses)\b/i.test(t),
  end_date: (t) => findDates(t).length > 0 && /\b(?:term|order|subscription|agreement|contract|services?)\b/i.test(t) && /\b(?:ends?|expir\w*|until|last\s+day|runs?\s+to|finish\w*|clos\w*)\b/i.test(t) && !/\b(?:invoic\w*|offer|quote|trial|pilot)\b/i.test(t),
  term_length: (t) => findDuration(t).length > 0 && /\b(?:term|duration|period|last day|ends?|until|in all|runs?|lasts?)\b/i.test(t) && !/\b(?:renew\w*|notice|objection|free|waiv\w*|pilot|trial|warrant\w*|further|additional|successive|follows?|invoic\w*|pay(?:ment|able)?|surviv\w*|preceding|prior|previous)\b/i.test(t),
  notice_period: (t) => findDays(t).length > 0 && /\b(?:notice|objection|objects?|cancel\w*|opt(?:ing)? out|non-?renewal)\b/i.test(t) && /\b(?:end|expir\w*|last day|current (?:term|period)|renew\w*|continu\w*)\b/i.test(t) && !/\b(?:breach|cure|remed\w*|invoic\w*|insolven\w*)\b/i.test(t),
  payment_terms: (t) => findDays(t).length > 0 && /\b(?:invoic\w*|bill\w*)\b/i.test(t) && /\b(?:pay\w*|paid|due|settle\w*|credit)\b/i.test(t) && !/\b(?:late|overdue|past due|interest|disput\w*|refund\w*|suspend\w*|discount|deduct)\b/i.test(t),
  auto_renewal: (t) => /\b(?:term|order|agreement|contract|subscription|plan)\b/i.test(t) && /\b(?:renew(?:s|ed|al)?|extend(?:s|ed)?|prolong\w*|roll(?:s|ed)?\s+(?:over|on)|comes? to an end|simply runs to its end|when the term is over)\b/i.test(t) && !/\b(?:fees?|prices?|rates?|increase|charges?|uplift)\b/i.test(t),
};

function addDays(iso: string, days: number): string | null {
  const [y, m, d] = iso.split("-").map(Number);
  if (y === undefined || m === undefined || d === undefined) return null;
  const date = new Date(Date.UTC(y, m - 1, d + days));
  return isoDate(date.getUTCFullYear(), date.getUTCMonth() + 1, date.getUTCDate());
}

const daysIn = (y: number, m: number): number => new Date(Date.UTC(y, m, 0)).getUTCDate();

/** iso moved by whole months, the day clamped to the month's length (Jan 31 + 1 month = Feb 28 or 29; Mar 31 - 1 = Feb 28). */
function addMonths(iso: string, months: number): string | null {
  const [y, m, d] = iso.split("-").map(Number);
  if (y === undefined || m === undefined || d === undefined || !Number.isInteger(months)) return null;
  const idx = y * 12 + (m - 1) + months;
  const ty = Math.floor(idx / 12);
  const tm = idx - ty * 12 + 1;
  return isoDate(ty, tm, Math.min(d, daysIn(ty, tm)));
}

/**
 * Last day of a term of whole months: the day before start + months, kept at month end when it falls there (Mar 1 +
 * 1 month ends Mar 31; Jan 31 + 1 month ends Feb 28; Feb 29 2024 + 12 ends Feb 28 2025). Same rule as revops-renewals.
 */
function termEnd(start: string, months: number): string | null {
  const before = addDays(start, -1);
  if (before === null) return null;
  const t = addMonths(before, months);
  if (t === null) return null;
  const [by, bm, bd] = before.split("-").map(Number) as [number, number, number];
  if (bd !== daysIn(by, bm)) return t;
  const [ty, tm] = t.split("-").map(Number) as [number, number];
  return isoDate(ty, tm, daysIn(ty, tm));
}

/** Derived values that were not computed, and why. */
export function skippedDerivations(fields: FieldResult[]): SkippedDerivation[] {
  const out: SkippedDerivation[] = [];
  const found = (name: string): FieldResult | undefined => fields.find((f) => f.name === name && f.status === "found");
  const unclear = ["start_date", "end_date", "term_length", "notice_period"].filter((n) => (found(n)?.flags ?? []).some((x) => x.startsWith("ambiguous")));
  if (unclear.length > 0) out.push({ name: "end_date, notice_deadline", reason: `${unclear.join(", ")} ${unclear.length === 1 ? "has" : "have"} two readings; nothing is computed from an ambiguous value (pass --date-order for dates)` });
  const unread = AMENDABLE_INPUTS.filter((n) => (found(n)?.flags ?? []).some((x) => x.startsWith("amendment_unclear")));
  if (unread.length > 0) out.push({ name: "end_date, notice_deadline", reason: `an amendment may change ${unread.join(", ")}, and its wording is unclear; read it first` });
  if ((found("notice_period")?.amended?.unit ?? found("notice_period")?.unit) === "business_days") {
    out.push({ name: "notice_deadline", reason: "the notice period is in business days; counting them back needs the governing holiday calendar, so no calendar date is given" });
  }
  return out;
}

/** Not to be computed with: two readings, or the length of a renewal and not of the term. */
/** Nothing is computed from a date or a period that has two readings, waits for an event or is not firmly stated. */
const isAmbiguous = (f: FieldResult | undefined): boolean => (f?.flags ?? []).some((x) => /^(?:ambiguous|renewal_term|start_depends_on_event|not_firm|conditional)/.test(x));

const AMENDABLE_INPUTS = ["start_date", "end_date", "term_length", "notice_period"];

/** The same fields with each amended value in place of the original. */
function asAmended(fields: FieldResult[]): FieldResult[] {
  return fields.map((f) => {
    if (f.amended === undefined) return f;
    const { unit: _unit, ...rest } = f;
    return { ...rest, value: f.amended.value, display: f.amended.display, ...(f.amended.unit === undefined ? {} : { unit: f.amended.unit }) };
  });
}

/**
 * Dates computed from found fields. When an amendment changes one of them, the dates use the amended values and say
 * so, and the deadline under the original terms is kept beside it for a reader who finds the amendment unsigned.
 */
export function deriveFields(fields: FieldResult[]): Derived[] {
  const changed = fields.filter((f) => f.amended !== undefined && AMENDABLE_INPUTS.includes(f.name));
  // An unclear amendment to one of these: a date computed from the original could be wrong, so none is given.
  if (fields.some((f) => AMENDABLE_INPUTS.includes(f.name) && (f.flags ?? []).some((x) => x.startsWith("amendment_unclear")))) return [];
  if (changed.length === 0) return derive(fields);
  const titles = [...new Set(changed.map((f) => f.amended?.amendment ?? ""))].join(" and ");
  // The plain names keep the original terms, like the fields do: nothing is taken as signed. The amended dates stand beside them.
  const before = derive(fields).map((d) => ({ ...d, method: `${d.method}; under the original terms, before ${titles}` }));
  const after = derive(asAmended(fields)).filter((d) => before.find((b) => b.name === d.name)?.value !== d.value);
  return [...before, ...after.map((d) => ({ ...d, name: `${d.name}_as_amended`, method: `${d.method}; as amended by ${titles}, if it is signed` }))];
}

function derive(fields: FieldResult[]): Derived[] {
  const get = (name: string): FieldResult | undefined => {
    const f = fields.find((x) => x.name === name && x.status === "found");
    return isAmbiguous(f) ? undefined : f;
  };
  const out: Derived[] = [];
  const start = get("start_date");
  const term = get("term_length");
  let end = get("end_date")?.value;
  const endFrom = ["end_date"];
  if (end === undefined && start !== undefined && term !== undefined && typeof term.value === "number") {
    const last = termEnd(String(start.value), term.value);
    if (last !== null) {
      out.push({ name: "end_date", value: last, from: ["start_date", "term_length"], method: "start date + term months - 1 day, kept at month end (no end date was stated)" });
      end = last;
      endFrom.splice(0, 1, "start_date", "term_length");
    }
  }
  const monthly = get("monthly_fee");
  // Only when nothing states a yearly figure, and one monthly fee is all there is.
  if (monthly !== undefined && monthly.confidence !== "weak" && monthly.conflicts === undefined && fields.some((f) => f.name === "arr" && f.status === "not found")) {
    const short = typeof term?.value === "number" && term.value < 12;
    const [whole = "0", frac = ""] = String(monthly.value).split(".");
    const cents = (BigInt(whole + frac.padEnd(2, "0")) * 12n).toString().padStart(3, "0");
    if (frac.length <= 2) out.push({ name: "annualised_monthly_fee", value: `${monthly.currency ?? ""} ${cents.slice(0, -2)}.${cents.slice(-2)}`.trim(), from: ["monthly_fee"], method: `monthly fee x 12; not stated in the document${short ? `, and the term is only ${term?.value} months` : ""}; check the fee is recurring and does not change` });
  }
  const notice = get("notice_period");
  if (end !== undefined && notice !== undefined && typeof notice.value === "number" && notice.unit !== "business_days") {
    const months = notice.unit === "months";
    const deadline = months ? addMonths(String(end), -notice.value) : addDays(String(end), -notice.value);
    if (deadline !== null) {
      out.push({ name: "notice_deadline", value: deadline, from: [...endFrom, "notice_period"], method: months ? "end date - notice period in whole calendar months, day kept within the month (check how the contract counts months)" : "end date - notice period days (check how the contract counts days)" });
    }
  }
  return out;
}

/**
 * Values that tracked deletions struck: each deleted text is put back into its paragraph as it read before the
 * change, the fields are matched on that text, and a match that overlaps the deleted span is reported. This finds a
 * whole struck clause and a value-only strike ("no more than [5%] 7%") alike.
 */
export function deletedValues(doc: DocumentJson, schema: Schema, dateOrder?: DateOrder): DeletedValue[] {
  const out: DeletedValue[] = [];
  for (const rev of doc.revisions ?? []) {
    if (rev.kind !== "deletion" || rev.before === undefined || rev.before_start === undefined || rev.before_end === undefined) continue;
    const text = rev.before;
    const line: Line = { text, start: 0, end: text.length, x: 0, y: 0, size: 0, bold: false, column: 0 };
    const page: Page = { n: rev.page, width: 0, height: 0, status: "ok", text, offset: 0, columns: 1, lines: [line], blocks: [{ kind: "paragraph", start: 0, end: text.length, lines: [0] }] };
    const ctx: Context = { ignored: 0, notes: new Set(), pages: [page] };
    if (dateOrder !== undefined) ctx.dateOrder = dateOrder;
    for (const spec of schema.fields) {
      const found = spec.type === "boolean" ? booleanCandidates(page, spec, ctx) : spec.type === "clause" ? clauseCandidates(page, spec, ctx) : labelCandidates(page, spec, ctx);
      for (const c of found) {
        if (!(c.start < (rev.before_end as number) && (rev.before_start as number) < c.end)) continue;
        // One entry per field and deletion, even when several labels reach the same struck value.
        if (out.some((d) => d.field === spec.name && d.page === rev.page && d.deleted_text === rev.text && String(d.value) === String(c.value))) continue;
        out.push({ field: spec.name, value: c.value, display: c.display, page: rev.page, deleted_text: rev.text, author: rev.author, date: rev.date, text: c.text });
      }
    }
  }
  return out;
}

/** `sections`: given when the originals and amendments are already known (separate files), else found in the text. */
export function extractFields(doc: DocumentJson, schema: Schema, schemaSource: string, sections?: Section[]): FieldsJson {
  const ctx: Context = { ignored: 0, notes: new Set() };
  const dateOrder: DateOrder = doc.date_order ?? "ambiguous";
  if (dateOrder !== "ambiguous") ctx.dateOrder = dateOrder;
  ctx.sections = sections ?? sectionsOf(doc, ctx.dateOrder);
  const fields = schema.fields.map((spec) => extractField(doc, spec, ctx));
  const struck = deletedValues(doc, schema, ctx.dateOrder);
  for (const f of fields) {
    const mine = struck.filter((d) => d.field === f.name);
    if (mine.length === 0) continue;
    const note = `a tracked deletion struck ${mine.map((d) => `${d.display} (page ${d.page}, by ${d.author || "unknown"})`).join(", ")}; see the revisions`;
    f.note = f.note === undefined ? note : `${f.note}; ${note}`;
  }
  const tcv = fields.find((f) => f.name === "total_contract_value" && f.status === "found" && f.confidence !== "weak");
  const schedules = priceSchedules(doc, tcv?.currency === undefined ? undefined : { amount: String(tcv.value), currency: tcv.currency });
  const ramp = schedules.find((s) => s.kind === "periods");
  const arr = fields.find((f) => f.name === "arr" && f.status === "not found");
  if (ramp !== undefined && arr !== undefined) {
    const note = `page ${ramp.page} has a price schedule with ${ramp.rows.length} periods; see price_schedules for each one's amount`;
    arr.note = arr.note === undefined ? note : `${arr.note}; ${note}`;
  }
  return {
    schema_version: SCHEMA_VERSION,
    document: { name: doc.source.name, sha256: doc.source.sha256 },
    schema_source: schemaSource,
    schema,
    fields,
    ...(schedules.length === 0 ? {} : { price_schedules: schedules }),
    look_here: lookHere(doc, fields.filter((f) => f.status === "not found" || f.confidence === "weak" || (f.flags ?? []).some((x) => x.startsWith("timing_not_read"))).map((f) => f.name)),
    terms: reviewTerms(doc, fields.filter((f) => f.status === "found" && f.confidence !== "weak").flatMap((f) => (f.page === undefined || f.start === undefined || f.end === undefined ? [] : [{ page: f.page, start: f.start, end: f.end }])), new Set(fields.flatMap((f) => (f.status === "found" && f.confidence !== "weak" ? (schema.fields.find((s) => s.name === f.name)?.labels ?? []) : [])))),
    derived: deriveFields(fields),
    derived_skipped: skippedDerivations(fields),
    date_order: dateOrder,
    ignored_on_instruction_like_lines: ctx.ignored,
    deleted_values: struck,
    summary: {
      found: fields.filter((f) => f.status === "found").length,
      not_found: fields.filter((f) => f.status === "not found").length,
      not_assessed: fields.filter((f) => f.status === "not assessed").length,
      weak: fields.filter((f) => f.confidence === "weak").length,
      with_conflicts: fields.filter((f) => (f.conflicts?.length ?? 0) > 0).length,
    },
  };
}
