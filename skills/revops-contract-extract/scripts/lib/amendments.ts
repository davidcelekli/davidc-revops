/**
 * Amendments inside one document. Finds where each amendment starts, its title and its effective date, so a value
 * stated in an amendment can be set beside the value in the original. Which record governs stays a person's call:
 * nothing here knows whether an amendment was signed. Pure.
 */
import type { Candidate, FieldSpec } from "./fields.ts";
import type { DocumentJson, Page } from "./model.ts";
import { findDates } from "./values.ts";
import type { DateOrder } from "./values.ts";
import { withhold } from "./paper_status.ts";

export interface Section {
  kind: "original" | "amendment";
  title: string;
  page: number;
  start: number;
  /** Amendments: the date after "effective", when one is stated and has one reading. */
  effective?: string;
  /** Why this amendment sets no value: withdrawn or replaced by another, a draft, or another customer's paper. */
  withheld?: string;
}

export interface Amended {
  value: string | number | boolean;
  display: string;
  unit?: string;
  currency?: string;
  page: number;
  start: number;
  end: number;
  text: string;
  /** Title of the amendment that states the value. */
  amendment: string;
  effective?: string;
}

const ORDINAL = "first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|\\d{1,2}(?:st|nd|rd|th)";
/**
 * The line that opens an amendment: "Amendment No. 1 to ...", "Amendment 2", "First Amendment to ...", "Amendment to
 * Order Form", "Change Order No. 3". A clause about amendments ("12. Amendments. ...") or a sentence that starts with
 * the word ("Amendment of this Order needs ...") is not one.
 */
const OPENS = new RegExp(
  `^(?:#+\\s*)?(?:(?:${ORDINAL})\\s+amendment\\b|amendment\\s+(?:agreement\\b|(?:no\\.?|number|#)\\s*\\w+|\\d{1,3}\\b|to\\s+(?:the\\s+)?(?:order|master|service|services|subscription|agreement|contract|statement)\\b)|change\\s+order\\s+(?:(?:no\\.?|number|#)\\s*)?\\d)`,
  "i",
);
/** A heading that opens a new original document after an amendment (a bundle filed newest first). */
const ORIGINAL = /^(?:#+\s*)?(?:(?:service |sales )?order(?: form)?|master (?:services?|subscription) agreement|(?:subscription|services?) agreement|statement of work)(?:\s+(?:no\.?\s*|#\s*)?[\w-]*\d[\w-]*)?$/i;

const EFFECTIVE = /\beffective\b(?:\s+date\b)?(?:\s+(?:as\s+of|on|from|is))?\s*[:\-–]?\s*/i;
/** "This Amendment ... takes effect on 1 April": said of the amendment, so a price that takes effect later is not its date. */
const TAKES_EFFECT = /\b(?:this\s+(?:\w+\s+){0,2}?(?:amendment|change\s+order|addendum|agreement)|amendment\s+(?:no\.?\s*)?\d+|it)\b(?:[^.;]|\.(?=\d)){0,80}?\b(?:takes?\s+effect|comes?\s+into\s+(?:force|effect)|(?:applies|apply|is\s+in\s+force|starts)|with\s+effect)(?:\s+(?:with\s+effect\s+)?(?:on|from|as\s+of))?\s+/i;

export function effectiveOfText(text: string, order: DateOrder | undefined): string | undefined {
  for (const words of [EFFECTIVE, TAKES_EFFECT]) {
    const m = words.exec(text);
    if (m === null) continue;
    const at = m.index + m[0].length;
    const date = findDates(text.slice(at, at + 60), order === undefined ? {} : { dateOrder: order })[0];
    if (date !== undefined && date.ambiguous === undefined && date.start <= 12) return String(date.value);
  }
  return undefined;
}

/** Originals and amendments in document order. Empty when the document has no amendment, or is nothing but one. */
export function sectionsOf(doc: DocumentJson, order?: DateOrder): Section[] {
  const marks: Section[] = [];
  for (const page of doc.pages) {
    if (page.status !== "ok") continue;
    for (const block of page.blocks) {
      const line = page.lines[block.lines[0] ?? -1];
      if (line === undefined || line.toc === true || line.suspicious === true || block.kind === "table") continue;
      const last = marks[marks.length - 1];
      if (OPENS.test(line.text.trim())) {
        const title = (/^.*?\D\.(?=\s+[A-Z])/.exec(line.text.replace(/\b(no)\./i, "$1\u0000"))?.[0] ?? line.text).replace(/\u0000/g, ".").replace(/^#+\s*/, "").replace(/\.$/, "").trim().slice(0, 100);
        // A title repeated on the next page (a running header) continues the same amendment.
        if (last?.kind === "amendment" && last.title === title) continue;
        marks.push({ kind: "amendment", title, page: page.n, start: block.start });
      } else if (last?.kind === "amendment" && block.kind === "heading" && ORIGINAL.test(line.text.trim())) {
        marks.push({ kind: "original", title: line.text.replace(/^#+\s*/, "").trim(), page: page.n, start: block.start });
      }
    }
  }
  if (!marks.some((m) => m.kind === "amendment")) return [];
  const first = marks[0] as Section;
  // A title over the amendment's opening line ("Renewal Amendment") is not an original: that takes body text.
  const body = (p: Page): boolean => p.blocks.length === 0 ? p.text.trim() !== "" : p.blocks.some((b) => b.kind !== "heading" && (p.n < first.page || b.start < first.start));
  const before = doc.pages.some((p) => p.n <= first.page && body(p) && (p.n < first.page || p.text.slice(0, first.start).trim() !== ""));
  if (before) marks.unshift({ kind: "original", title: doc.title, page: 0, start: 0 });
  if (!marks.some((m) => m.kind === "original")) return [];
  marks.forEach((m, i) => {
    if (m.kind !== "amendment") return;
    const effective = effectiveOfText(textBetween(doc.pages, m, marks[i + 1]), order);
    if (effective !== undefined) m.effective = effective;
  });
  withhold(marks, marks.map((m, i) => textBetween(doc.pages, m, marks[i + 1])), marks.map((m) => m.title));
  return marks;
}

function textBetween(pages: readonly Page[], from: Section, to: Section | undefined): string {
  return pages
    .filter((p) => p.n >= from.page && (to === undefined || p.n <= to.page))
    .map((p) => p.text.slice(p.n === from.page ? from.start : 0, to !== undefined && p.n === to.page ? to.start : p.text.length))
    .join("\n\n");
}

export function sectionOf(sections: readonly Section[], at: { page: number; start: number }): Section | undefined {
  return sections.findLast((s) => s.page < at.page || (s.page === at.page && s.start <= at.start));
}

/** Fields that name the paper itself: an amendment has its own date and parties, which change nothing. */
const OWN = new Set(["order_date", "customer_name"]);

/** "Effective Date" in an amendment is when the amendment starts, not when the subscription does. */
export function ownEffectiveDate(spec: FieldSpec, c: Candidate, sections: readonly Section[]): boolean {
  const section = sectionOf(sections, c);
  return spec.name === "start_date" && section?.kind === "amendment" && (c.label === "effective date" || c.value === section.effective);
}

/** Amounts and one-off concessions may add to the original instead of replacing it. */
const additive = (spec: FieldSpec): boolean => spec.type === "money" || spec.type === "count" || spec.name === "discount" || spec.name === "free_months";

export interface AmendmentReading {
  amended?: Amended;
  /** Why an amendment's value could not be set beside the original without a person reading it. */
  unclear?: string;
}

/**
 * The value the latest amendment gives a field whose original value is `original`. "Latest" is by effective date when
 * every amendment that states the field has one, else by order in the document. Unclear when that amendment gives
 * two values (in one sentence or in two), only a weak one, or an amount with no wording that says it replaces the old one.
 */
export function readAmendment(spec: FieldSpec, original: Candidate | undefined, all: readonly Candidate[], sections: readonly Section[], same: (a: Candidate, b: Candidate) => boolean, replaces: (c: Candidate) => boolean, others: (c: Candidate) => string | undefined = () => undefined): AmendmentReading {
  if (OWN.has(spec.name) || spec.type === "clause") return {};
  const bySection = new Map<Section, Candidate[]>();
  for (const c of all) {
    const s = sectionOf(sections, c);
    if (s?.kind === "amendment") bySection.set(s, [...(bySection.get(s) ?? []), c]);
  }
  if (bySection.size === 0) return {};
  const stating = [...bySection.keys()];
  if (stating.every((s) => s.effective !== undefined)) stating.sort((a, b) => (a.effective as string).localeCompare(b.effective as string) || sections.indexOf(a) - sections.indexOf(b));
  const section = stating[stating.length - 1] as Section;
  const found = bySection.get(section) ?? [];
  const firm = found.filter((c) => c.confidence !== "weak");
  const values = firm.filter((c, i) => firm.findIndex((d) => same(c, d)) === i);
  const where = `${section.title}, page ${found[0]?.page}`;
  const now = values[0];
  if (now === undefined) return original !== undefined && found.every((c) => same(c, original)) ? {} : { unclear: `${where} may change this; the wording is unclear: read it` };
  if (values.length > 1) return { unclear: `${where} gives ${values.map((c) => c.display).join(" and ")}: read it` };
  // "Payment Terms: Net 30 for licences, Net 60 for services": the second value is never left unsaid.
  const second = others(now);
  if (second !== undefined) return { unclear: `${where} gives ${now.display} and ${second} in one sentence: read it` };
  if (original !== undefined && same(now, original)) return {};
  if (original !== undefined && additive(spec) && !firm.some((c) => same(c, now) && replaces(c))) return { unclear: `${where} states ${now.display}; it may replace this or add to it: read it` };
  const amended: Amended = { value: now.value, display: now.display, page: now.page, start: now.start, end: now.end, text: now.text, amendment: section.title };
  if (now.unit !== undefined) amended.unit = now.unit;
  if (now.currency !== undefined) amended.currency = now.currency;
  if (section.effective !== undefined) amended.effective = section.effective;
  return { amended };
}
