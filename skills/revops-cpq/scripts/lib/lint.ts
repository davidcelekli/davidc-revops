import type { Quote } from "./types.ts";
import { array, object, oneOf, text } from "./check.ts";
import { readJsonFile } from "./inputs.ts";

/**
 * Quote lint over a document's text as a reader sees it (Markdown escapes taken out). Errors fail closed: a placeholder
 * left in ([fill: ...], {{...}}, TODO, TBD), and on the templates `require_for` lists, a missing essential: a price
 * total, a start date or term, payment terms, a party's name. Warnings flag urgency and claims nobody can check, from a
 * configurable list. Every default here is a pack default (references/method.md).
 */

export const REQUIRED = ["price_total", "dates", "payment_terms", "party"] as const;
export type RequiredElement = (typeof REQUIRED)[number];
export interface LintConfig { claims: string[]; require: RequiredElement[]; require_for: string[] }
export interface LintResult { errors: string[]; warnings: string[]; required_checked: boolean }
/** What lint covered: everything, everything but the essentials (template not on require_for), or nothing yet. */
export type LintScope = "all" | "no_essentials" | "not_run";
export const scopeOf = (result: LintResult | null): LintScope => (result === null ? "not_run" : result.required_checked ? "all" : "no_essentials");

export const DEFAULT_LINT: LintConfig = {
  claims: ["act now", "last chance", "limited time", "today only", "guaranteed", "risk-free", "#1", "best in the industry"],
  require: [...REQUIRED],
  require_for: ["order_form"],
};

/** Said to the seller, never printed on the document: the starters' clauses are examples nobody's lawyer has read. */
export const EXAMPLE_TERMS = "the clauses are the starter template's example terms, not legal advice: replace them with your own reviewed wording, or have your lawyer approve them as they are, before the customer gets this document";
/** The drafter's note the starters printed under the title until that warning took its place: older copies still hold it. */
const DRAFT_NOTE = /\bexample terms, not legal advice\b/i;

/** Placeholders in the text as read. TODO and TBD in capitals only: "todo" is an ordinary word in some languages. */
const PLACEHOLDERS: RegExp[] = [/\[fill:[^\]\n]*\]?/gi, /\b(?:TODO|TBD)\b/g];
/** A live variable: braces no backslash escapes (one the template left unfilled). */
const LIVE_VARIABLE = /(?<=(?:^|[^\\])(?:\\\\)*)\{\{[^}\n]*\}?\}?/g;
/** Braces a value holds as text: escaped in the Markdown, so shown literally. */
const LITERAL_BRACES = /\{\{[^}\n]*\}?\}?/g;

/** A total: the word, then an amount after it, in any currency's format (31,200, 43,200.00, 31,200.000). */
const TOTAL = /\btotal\b.*\d/i;
const DATE_TEXT = /\b\d{4}-\d{2}-\d{2}\b|\b\d+ months?\b|\b\d{1,2} (?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]* \d{4}\b|\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]* \d{1,2},? \d{4}\b/i;

/** The text without Markdown backslash escapes, so a neutralised value reads as what it says. */
export const readable = (markdown: string): string => markdown.replace(/\\([!-/:-@[-`{-~])/g, "$1");

/** The cell after a label in a table row, or null when the row has no such label. */
function valueAfter(line: string, label: RegExp): string | null {
  const cells = line.split("|").map((cell) => cell.replace(/\*\*/g, "").trim());
  const at = cells.findIndex((cell) => label.test(cell));
  return at === -1 ? null : (cells[at + 1] ?? "");
}

/** Parties named in the header row of each signatures block: the bold cells. */
export function signatureParties(markdown: string): string[] {
  const out: string[] = [];
  const lines = readable(markdown).split("\n");
  lines.forEach((line, index) => {
    if (line.trim() !== ":::signatures") return;
    const header = lines.slice(index + 1).find((one) => one.trim().startsWith("|"));
    for (const match of header?.matchAll(/\*\*([^*]+)\*\*/g) ?? []) if (match[1]!.trim() !== "") out.push(match[1]!.trim());
  });
  return out;
}

const escapeRegExp = (value: string) => value.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
/** A phrase as a whole-word, case-insensitive pattern: "#1" does not match "#12". */
const phrase = (claim: string) => new RegExp(`(?<![\\w#])${escapeRegExp(claim)}(?!\\w)`, "i");

export const requiredFor = (template: string, config: LintConfig): boolean => config.require_for.some((slug) => template === slug || template.endsWith(`_${slug}`));

export function lintText(markdown: string, options: { template: string; parties: readonly string[]; config: LintConfig }): LintResult {
  const errors: string[] = [];
  const warnings: string[] = [];
  const rawLines = markdown.split("\n");
  const lines = readable(markdown).split("\n");
  lines.forEach((line, index) => {
    // Signature and date fields are the signing step's, not placeholders.
    const scan = line.replace(/\[\[(?:signature|date):[a-z0-9_]+\]\]/g, "");
    for (const pattern of PLACEHOLDERS) for (const match of scan.matchAll(pattern)) errors.push(`line ${index + 1}: unresolved placeholder "${match[0]}"`);
    const live = [...(rawLines[index] ?? "").matchAll(LIVE_VARIABLE)].map((match) => match[0]);
    for (const one of live) errors.push(`line ${index + 1}: unresolved placeholder "${one}"`);
    // A value's own braces are shown as typed: a warning, since they read like a placeholder but are data.
    const literal = [...scan.matchAll(LITERAL_BRACES)].length - live.length;
    if (literal > 0) warnings.push(`line ${index + 1}: text in braces ({{...}}) from a value reads like a placeholder; check it is meant`);
    if (DRAFT_NOTE.test(scan)) warnings.push(`line ${index + 1}: a note to whoever drafts the document ("Example terms, not legal advice") is in the text the customer reads; take it out`);
    const lower = scan.toLowerCase();
    for (const claim of options.config.claims) {
      if (claim.trim() !== "" && phrase(claim).test(lower)) warnings.push(`line ${index + 1}: "${claim}" is urgency or a claim nobody can check; say the real date and reason, or cut it`);
    }
  });
  const required_checked = requiredFor(options.template, options.config);
  if (required_checked) {
    const need = new Set(options.config.require);
    const any = (test: (line: string) => boolean) => lines.some(test);
    if (need.has("price_total") && !any((line) => TOTAL.test(line))) errors.push("the document shows no price total (a line with \"total\" and an amount)");
    if (need.has("dates") && !any((line) => /\b(?:start|starts|effective|term)\b/i.test(line) && DATE_TEXT.test(line))) errors.push("the document shows no start date or term (a start, effective or term label with a date or a number of months)");
    if (need.has("payment_terms")) {
      const stated = any((line) => {
        const value = valueAfter(line, /^payment terms?$/i);
        return (value !== null && value !== "") || /\bnet ?\d{1,3}\b|\bdue (?:on|upon|within)\b/i.test(line);
      });
      if (!stated) errors.push("the document shows no payment terms (a filled Payment terms cell, Net N, or due on/within)");
    }
    if (need.has("party")) {
      const named = options.parties.map((one) => one.trim()).filter((one) => one !== "");
      const body = lines.join("\n").toLowerCase();
      if (named.length === 0 || !named.some((one) => body.includes(one.toLowerCase()))) errors.push(`the document names no party${named.length === 0 ? " (none was given to look for)" : ` (looked for ${named.join(", ")})`}`);
    }
  }
  return { errors, warnings, required_checked };
}

/** The names a quote's document should show: the customer, the seller, and the signers' party labels. */
export const partiesOf = (quote: Quote): string[] =>
  [quote.customer["name"], quote.values["seller_name"], quote.values["seller_legal_name"], ...quote.signatories.map((one) => one.label)].filter((one): one is string => one !== undefined && one.trim() !== "");

/** A lint config file: any of `claims`, `require`, `require_for`; what it leaves out keeps the default. */
export function readLintConfig(path: string): LintConfig {
  const raw = object(readJsonFile(path, "lint config"), "lint", ["claims", "require", "require_for"]);
  const texts = (value: unknown, where: string) => array(value, where, 0, 200).map((one, index) => text(one, `${where}[${index + 1}]`, { min: 1, max: 200 }));
  return {
    claims: raw["claims"] === undefined ? [...DEFAULT_LINT.claims] : texts(raw["claims"], "lint.claims").map((one) => one.toLowerCase()),
    require: raw["require"] === undefined ? [...DEFAULT_LINT.require] : array(raw["require"], "lint.require", 0, REQUIRED.length).map((one, index) => oneOf(one, `lint.require[${index + 1}]`, REQUIRED) as RequiredElement),
    require_for: raw["require_for"] === undefined ? [...DEFAULT_LINT.require_for] : texts(raw["require_for"], "lint.require_for"),
  };
}
