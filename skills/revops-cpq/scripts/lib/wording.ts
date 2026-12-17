import type { Approved, FreeText, Quote, Rule, Section, ServiceRow } from "./types.ts";
import type { Approval } from "./engine.ts";
import { canonicalJson, sha256 } from "./esign.ts";
import { bindingProblem } from "./approvals.ts";
import { titlesGiven, wholeTitle } from "./ranks.ts";
import { freeTextReason } from "./free_text.ts";
import { INVISIBLE, plainWording } from "./grants.ts";
import type { Shape } from "./facts.ts";
import { factReason, noneGiven, strictFact } from "./facts.ts";
import { billingFrequency, dataRegion, isDate, paymentDays, paymentMethod } from "./choices.ts";
import { variablesIn } from "./sections.ts";
import { decimalText, formatQuantity, parseDecimal } from "./money.ts";
import { quoteValues, yearPeriod } from "./quote.ts";

/**
 * Legal wording: what the customer will read, held against the approved template and bound to its approval by a hash of
 * its own, apart from the quote hash (approvals.ts) that binds the commercial terms.
 *
 * The wording is every section in order, the free text filled into it (`values`, customer fields), and the free text a
 * quote puts on the document elsewhere (special terms, line descriptions, year labels and periods, unused-commitment
 * terms). What differs from the approved template needs one approval, `legal_wording`, that names the `wording_hash` it
 * saw. A blank the template declares, filled with what it asks for, is not a difference (BLANKS); free text in one is,
 * when it reads as a term, is not in English, measures something or is long (free_text.ts), and so is any field not
 * listed. Free text that needs none of that is listed for the approver as not checked. Once a quote has an approval, any
 * change to its free text needs legal's, whatever it says. Facts in EXEMPT are left out of the hash while they read as
 * that fact.
 */

export const WORDING_SKU = "legal_wording";
export const DEFAULT_WORDING_APPROVER = "Legal";
export const DEFAULT_SPECIAL_TERMS_APPROVER = "Deal desk";
export const DEFAULT_CUSTOM_LINES_APPROVER = "Custom product desk";
/** The titles the default approver stands for; a `legal_wording` rule's `approver` replaces them all. */
const DEFAULT_TITLES = ["legal", "legal counsel", "general counsel", "counsel", "legal team", "head of legal", "chief legal officer", "clo"];
const DESK_TITLES = ["deal desk", "deal desk manager", "deal desk lead", "deal desk analyst", "head of deal desk", "director of deal desk"];
/** Who reviews whether a product built to order can be delivered, and at what price: either desk releases a custom line. */
const PRODUCT_TITLES = ["custom product desk", "custom products desk", "head of engineering", "vp engineering", "vp of engineering", "engineering manager", "cto", "chief technology officer", "head of product", "vp product", "vp of product", "chief product officer", "cpo", "solutions engineering", "head of solutions engineering"];

/**
 * The starters' wording as released, so a starter file swapped under its own name is seen. A deliberate edit of a
 * starter adds its hash here (`template.ts show` prints it as wording_hash) and keeps the old one, so quotes already made
 * on the older wording stay untouched.
 */
export const STARTER_HASHES: Readonly<Record<string, readonly string[]>> = {
  // the one in templates/, then the earlier releases in scripts/earlier_templates/, oldest first
  order_form: ["0e95ca9d031fee38ab74886dfc787824800002aed27107d2cf52234d7abbf314", "a8dabf66a96e0d759ebc86403322a2df6656599928b76deb6f9080aec8c50304", "621ff2e9b164640d39875935eb67d1619e665ed5ac4876636e5e5ccff07255a5", "b34779d5573f51cf5a967b5bcbd62954bae2276956bfd9e214bc0330ff8e16a0",
    "66bb8acbee5d11ca54ce8634cfac2cf990136f7eb06aadbe43cfb23fb63f91a7", "1fb026ca5abe3950c695401b2cd9e310d7877e4413ea2974cd9d723e1028841d", "61d486f33d7edc43a1951ba0622e0cf11cf8698affb6096bdb7eba795056589a"],
  amendment: ["4142a0ec660ff70731192a3a3c0bca6443e76b32785fb03ae8faa7541667977f", "c848f386a2e0432dd846b2da4d7ecd57e33106a1da0393cc8159b8e70ac12bc1"],
  enterprise_agreement: ["ef1c7f3fcf6ecdd2ff73f05098467841271fd5136fcafb5c9722ef7a686cb198", "78a5d0fd784433fff29ceb263fa345fe3dfe25b868ee3c90d5c20936b0e7c967"],
  dpa: ["b6a875ac1fd12a5a3dd4ea251515da0dbd0615c1eb5567af8435de2667447bbd", "d41b79464a2060307f2f33d44c0dee2fba453bec026251b18dbadead978ec133"],
};

/** The facts that are not terms, by the variable that prints them. Nothing else is exempt. */
export const EXEMPT: Readonly<Record<string, Shape>> = {
  "customer.billing_contact": "name", "customer.registered_address": "address", "customer.billing_address": "address",
  "customer.billing_email": "email", "customer.phone": "phone", "customer.tax_id": "reference",
  "customer.po_number": "reference", order_number: "reference", seller_address: "address",
};
/**
 * Who the customer is: filling it in needs no approval, but an approval given for one party's document does not cover
 * another's, so it is in the hash.
 */
const PARTY: Readonly<Record<string, Shape>> = { "customer.name": "name", "customer.company_number": "reference" };
/** Filled by the engine from the quote's commercial fields: the quote hash binds them, and they are left out here. */
const ENGINE = new Set(["currency", "term", "start_on", "end_on"]);
const ENGINE_FORM: Readonly<Record<string, RegExp>> = { currency: /^[A-Z]{3}$/, term: /^\d{1,3} months$/, start_on: /^\d{4}-\d\d-\d\d$/, end_on: /^\d{4}-\d\d-\d\d$/ };

/** The quote without its exempt facts (a fact that does not read as one stays): what `terms_hash` is taken over. */
export function withoutFacts(quote: Quote): Quote {
  const customer = Object.fromEntries(Object.entries(quote.customer).filter(([key, value]) => !(Object.hasOwn(EXEMPT, `customer.${key}`) && (value.trim() === "" || strictFact(EXEMPT[`customer.${key}`]!, value)))));
  return { ...quote, customer };
}

// ------------------------------------------------------------------- what may fill a blank the template declares

export const BLANK_KINDS = ["name", "address", "date", "number", "currency", "text"] as const;
export type BlankKind = typeof BLANK_KINDS[number];
/**
 * Choices: a payment term, a billing frequency, a payment method and where data is kept, in any usual spelling
 * (choices.ts). Going from one standard choice to another is a commercial matter: the billing fields and a payment_terms
 * rule hold it, and legal does not, so a standard choice is in neither half of the wording's hash.
 */
const CHOICES: Readonly<Record<string, (value: string) => boolean>> = {
  payment_terms: (value) => paymentDays(value) !== null, billing_frequency: (value) => billingFrequency(value) !== null, payment_method: paymentMethod, data_region: dataRegion,
};
const isChoice = (key: string, value: string): boolean => Object.hasOwn(CHOICES, key) && factReason("name", value) !== "it hides characters or pulls letters apart" && CHOICES[key]!(value);
/** What happens to unused commitment. */
const UNUSED = /^(?:unused \w+ )?(?:expires?|lapses?|is forfeited|does not roll over|rolls? over once|rolls? over|carries over)(?: (?:at the end of|to|into) (?:each|the|the next) (?:contract |calendar )?(?:month|quarter|year|term))?$/i;

/** The blanks the starters declare, and what each asks for. Any other name that prints is wording (or an EXEMPT or PARTY fact). */
const BLANKS: Readonly<Record<string, BlankKind | RegExp | "choice">> = {
  seller_name: "name", seller_legal_name: "name", agreement_date: "date", offer_expires: "date", payment_terms: "choice", billing_frequency: "choice", payment_method: "choice",
  data_region: "text", use_case: "text", permitted_users: "text", entities_covered: "text", remittance_details: "text",
  line_description: "text", year_label: "text", year_period: "text", unused_commitment: UNUSED,
};

function fits(kind: BlankKind | RegExp, raw: string): boolean {
  const value = plainWording(raw);
  if (kind instanceof RegExp) return kind.test(value.replace(/\.$/, ""));
  switch (kind) {
    case "name": return factReason("name", raw) === null;
    case "address": return factReason("address", raw) === null;
    case "date": return isDate(value);
    case "number": return /^\d{1,3}(?:,?\d{3})*(?:\.\d+)?$/.test(value);
    case "currency": return /^[A-Z]{3}$/.test(value);
    case "text": return freeTextReason(value) === null;
  }
}

/** The quote's own facts that its free text may repeat: the parties' names and the quantities sold. */
export interface Facts { names: readonly string[]; sold: ReadonlySet<string> }
const ENTITY_FACTS = ["customer.name", "seller_name", "seller_legal_name"];
export const namesOf = (values: Readonly<Record<string, string>>): string[] => ENTITY_FACTS.flatMap((key) => (values[key] !== undefined && factReason("name", values[key]!) === null ? [plainWording(values[key]!)] : []));
/** "Up to 40 named users" on an order for 40 seats repeats the quote; any other number is a limit of its own. */
const repeated = (text: string, sold: ReadonlySet<string>) => text.replace(/(?:up to )?(\d[\d,]*) (?=(?:named |concurrent |active )*(?:users?|seats?)(?![\p{L}\p{N}]))/giu, (whole, count: string) => (sold.has(formatQuantity(count.replace(/,/g, ""))) ? "" : whole));

/** A label or period after the number of its own year ("Year 2", "Year 2 (6 months)"), which measures nothing. */
export const afterYear = (text: string): string => plainWording(text).replace(/^Year \d{1,2}(?: \(\d{1,2} months?\))?(?![\p{L}\p{N}])/u, " ");

const listed = (policy: WordingPolicy, key: string, text: string): boolean => {
  const given = Object.hasOwn(policy.standard_values, key) ? policy.standard_values[key]! : [];
  return typeof given === "string" ? fits(given, text) : given.some((value) => plainWording(value) === text);
};
/** Is this free text nobody checked as a term? Text legal approved word for word by rule is not. */
function unchecked(policy: WordingPolicy, key: string, text: string): boolean {
  const given = Object.hasOwn(policy.standard_values, key) ? policy.standard_values[key]! : [];
  return typeof given === "string" ? given === "text" : Object.hasOwn(BLANKS, key) && BLANKS[key] === "text" && !listed(policy, key, text);
}
/** Why what fills a blank needs approval, or null when it is what the blank asks for. */
function blankReason(key: string, raw: string, policy: WordingPolicy, facts: Facts): string | null {
  const text = plainWording(raw);
  if (listed(policy, key, text)) return null;
  if (!Object.hasOwn(BLANKS, key)) return key === "special_term" ? "a clause the template does not have" : "a field no approved template is known to ask for";
  if (isChoice(key, raw)) return null;
  const kind = BLANKS[key]!;
  if (kind === "choice") return "it is not one of the usual choices for this blank";
  if (kind === "name" || kind === "address") return factReason(kind, raw);
  if (kind !== "text") return fits(kind, raw) ? null : "it is not what this blank asks for";
  return freeTextReason(key === "permitted_users" ? repeated(text, facts.sold) : key === "year_label" ? afterYear(text) : raw, facts.names, key === "remittance_details");
}
/** Why a value printed for a variable needs approval, or null: for a document read back, where only the text is left. */
export function printedReason(name: string, value: string, policy: WordingPolicy, facts: Facts): string | null {
  if (Object.hasOwn(ENGINE_FORM, name)) return ENGINE_FORM[name]!.test(value) ? null : "it is not what this blank asks for";
  const shape: Shape | undefined = Object.hasOwn(EXEMPT, name) ? EXEMPT[name] : Object.hasOwn(PARTY, name) ? PARTY[name] : /^(?!customer\.).*\.(?:name|title)$/.test(name) ? "name" : /^(?!customer\.).*\.email$/.test(name) ? "email" : undefined;
  if (shape !== undefined) return factReason(shape, value);
  return blankReason(name, value, policy, facts);
}

// ------------------------------------------------------------------- sections as clauses

/** One thing the customer reads: where it is, what kind it is, and its text. */
export interface Item { kind: string; where: string; heading: string; text: string }
const said = (item: Item) => (item.heading === "" ? item.text : item.text === "" ? item.heading : `${item.heading}: ${item.text}`);
const same = (a: Item, b: Item) => a.kind === b.kind && a.heading === b.heading && a.text === b.text;
const onlyVariables = (label: string) => variablesIn(label).length > 0 && plainWording(label.replace(/\{\{[^{}]*\}\}/g, "")) === "";

/** Sections as items, in order. Page breaks and the number of columns in a details table are layout and left out. */
function itemsOf(sections: readonly Section[]): Item[] {
  const out: Item[] = [];
  sections.forEach((section, index) => {
    if (section.kind === "page_break") return;
    const place = `section ${index + 1}${"title" in section && section.title !== undefined ? ` "${plainWording(section.title)}"` : ` (${section.kind})`}`;
    const add = (kind: string, where: string, text: string, heading = "") => {
      const item = { kind, where, heading: plainWording(heading), text: plainWording(text) };
      if (said(item) !== "") out.push(item);
    };
    if ("title" in section && section.title !== undefined) add("title", `${place}, title`, section.title);
    // Where an untitled section starts is part of what it says: a clause moved over that line has moved.
    else if (section.kind !== "title" && section.kind !== "header") add("section", place, `(${section.kind} section, no title)`);
    switch (section.kind) {
      case "header":
        add("header", `${place}, name`, section.name);
        add("header", `${place}, lines`, section.lines.join(" "));
        add("header", `${place}, reference`, section.reference ?? "");
        break;
      case "title": add("title", place, section.text); break;
      case "details": section.rows.forEach((row) => add("row", `${place}, "${plainWording(row.label)}"`, row.value, row.label)); break;
      case "pricing":
        add("pricing", `${place}, columns`, [...section.columns, ...(section.show_list_total ? ["list total"] : []), ...(section.show_discount_total ? ["discount total"] : [])].join(", "));
        section.items.forEach((item, at) => add("pricing", `${place}, item ${at + 1}`, canonicalJson(item)));
        add("pricing", `${place}, note`, section.note ?? "");
        break;
      case "table":
        add("table", `${place}, columns`, canonicalJson(section.columns.map(plainWording)));
        section.rows.forEach((row, at) => add("table", `${place}, row ${at + 1}`, canonicalJson(row.map(plainWording))));
        break;
      case "text": add("text", place, section.body); break;
      case "terms":
        section.clauses.forEach((clause, at) => add(section.numbered ? "clause" : "unnumbered clause", `${place}, clause ${at + 1}`, clause.text, clause.heading ?? ""));
        break;
      case "signatures":
        add("text", `${place}, line above the signatures`, section.intro ?? "");
        // Who signs is a fact, unless a party's label says more than a name.
        section.parties.forEach((party) => { if (!onlyVariables(party.label) && factReason("label", party.label) !== null) add("party", `${place}, ${party.role}`, party.label); });
        break;
      case "services":
        add("services", `${place}, line above the list`, section.intro ?? "");
        add("services", `${place}, columns`, section.columns.join(", "));
        break;
    }
  });
  return out;
}

/** A template's wording as one hash: what a `legal_wording` rule's `approved_templates` lists. */
export const templateWordingHash = (sections: readonly Section[]): string => sha256(canonicalJson({ wording: 1, sections: itemsOf(sections).map((one) => [one.kind, one.heading, one.text]) }));

// ------------------------------------------------------------------- the quote's own free text

/** `reason`: why it needs approval, null when it does not. `free`: is it free text, or a fact such as a date or a name? */
type Free = Item & {
  key: string; reason: string | null; free: boolean;
  /** In neither half of the hash: a fact with the strict shape of its kind, or a standard choice. */
  settled: boolean;
};
const isFree = (key: string) => !Object.hasOwn(PARTY, key) && !Object.hasOwn(EXEMPT, key) && !(Object.hasOwn(BLANKS, key) && ["name", "address", "date", "number", "currency"].includes(String(BLANKS[key])));
/** The free text a quote puts on its document outside the sections, and facts that do not read as facts. */
function freeText(quote: Quote, sections: readonly Section[], services: readonly ServiceRow[], templateName: string, policy: WordingPolicy): Free[] {
  const out: Free[] = [];
  // The same values the document is filled from, so nothing prints that is not read here.
  const values = quoteValues(quote);
  const sold = new Set(quote.years.flatMap((year) => [...new Set(year.lines.map((line) => line.sku))].map((sku) => formatQuantity(decimalText(year.lines.filter((line) => line.sku === sku).reduce((sum, line) => sum + (parseDecimal(line.quantity) ?? 0n), 0n))))));
  const facts: Facts = { names: namesOf(values), sold };
  const add = (key: string, where: string, text: string, heading = "", reason = blankReason(key, heading === "" ? text : `${heading}: ${text}`, policy, facts), settled = false) => out.push({ key, reason, settled, free: isFree(key), kind: key, where, heading: plainWording(heading), text: plainWording(text) });
  const printed = JSON.stringify(sections.filter((one) => one.kind !== "page_break").map((section) => (section.kind === "signatures" ? { ...section, parties: section.parties.map((one) => one.label) } : section)));
  const roles = new Set(quote.signatories.flatMap((one) => [`${one.role}.name`, `${one.role}.email`, `${one.role}.title`]));
  for (const name of variablesIn(printed).sort()) {
    if (roles.has(name)) continue;
    const value = Object.hasOwn(values, name) ? values[name]! : undefined;
    if (value === undefined || value.trim() === "") continue;
    const derived = ENGINE.has(name) || (quote.billing !== undefined && (name === "payment_terms" || name === "billing_frequency") && quote.values[name] === undefined);
    if (derived) continue;
    const where = `value "${name}"`;
    const shape = Object.hasOwn(EXEMPT, name) ? EXEMPT[name]! : Object.hasOwn(PARTY, name) ? PARTY[name]! : undefined;
    if (shape !== undefined) {
      const reason = factReason(shape, value);
      add(name, reason === null ? where : `${where} (it does not read as a plain fact)`, value, "", reason, Object.hasOwn(EXEMPT, name) && strictFact(shape, value));
    } else add(name, Object.hasOwn(BLANKS, name) ? where : `${where} (a field no approved template is known to ask for)`, value, "", undefined, isChoice(name, value));
  }
  for (const one of quote.signatories) {
    for (const [field, shape] of [["name", "name"], ["title", "name"], ["email", "email"]] as const) {
      const value = one[field];
      if (value === undefined || value.trim() === "") continue;
      const reason = factReason(shape, value);
      // A signer's address and title as they should be are the roster's, which signing holds them to.
      add(`${one.role}.${field}`, `signatory ${one.role}, ${field}${reason === null ? "" : " (it does not read as a plain fact)"}`, value, "", reason, strictFact(shape, value));
    }
  }
  for (const [label, value] of [["the template's name", templateName], ["the quote's name", quote.name]] as const) {
    if (value === undefined) continue;
    const reason = factReason("label", value);
    if (reason !== null) add("name", `${label} (it does not read as a plain name)`, value, "", reason);
  }
  quote.special_terms.forEach((term, index) => add("special_term", `special term ${index + 1}`, term.text, term.heading ?? ""));
  quote.years.forEach((year, index) => {
    if (!/^Year \d{1,2}(?: \(\d{1,2} months?\))?$/.test(year.label)) add("year_label", `year ${index + 1}, label`, year.label);
    // A period in other words may name only dates inside the term.
    const inside = (year.period?.match(/\d{4}-\d\d-\d\d/g) ?? []).every((day) => values["start_on"] !== undefined && day >= values["start_on"] && day <= values["end_on"]!);
    if (year.period !== undefined) add("year_period", `${year.label}, period`, year.period, "", inside ? (listed(policy, "year_period", plainWording(year.period)) ? null : freeTextReason(afterYear(year.period).replace(/\d{4}-\d\d-\d\d/g, " "), facts.names)) : "it names a date outside the term");
    for (const line of year.lines) {
      const row = services.find((one) => one.sku === line.sku);
      // The catalogue's own name is its wording already; a custom line's description is not in the catalogue.
      const own = row !== undefined && row.unit !== "-" && row.name === line.description;
      if (!own && (row?.unit === "-" || line.description !== undefined)) add("line_description", `${year.label}, ${line.sku}, description`, line.description ?? line.sku);
      if (line.unused_commitment !== undefined) add("unused_commitment", `${year.label}, ${line.sku}, unused commitment`, line.unused_commitment);
    }
  });
  return out;
}

// ------------------------------------------------------------------- the differences

export interface WordingChange {
  /** edited, added, removed, moved; filled for free text put into a blank or beside the template; changed for free text that is not what it was when the quote was approved. */
  change: "edited" | "added" | "removed" | "moved" | "filled" | "changed";
  where: string; before: string | null; after: string | null;
  /** Why free text needs approval (filled and changed only). */
  reason?: string;
  /** Characters in `after` that are not plain ASCII and not in `before`, by code: a look-alike or invisible one shows here. */
  characters?: string[];
}

function unusual(before: string, after: string): { characters?: string[] } {
  const known = new Set(before);
  const found = [...new Set([...after].filter((char) => char.codePointAt(0)! > 126 && !known.has(char)))];
  if (found.length === 0) return {};
  return { characters: found.slice(0, 20).map((char) => `U+${char.codePointAt(0)!.toString(16).toUpperCase().padStart(4, "0")}${INVISIBLE.test(char) ? " (invisible)" : ` (${char})`}`) };
}

const wordsOf = (item: Item) => new Set(said(item).toLowerCase().split(/[^\p{L}\p{N}]+/u).filter(Boolean));
/** Two texts are one clause edited when they share a heading or label, or at least half their words. */
function alike(a: Item, b: Item): boolean {
  if (a.kind !== b.kind) return false;
  if (a.heading !== "" && a.heading === b.heading) return true;
  const [x, y] = [wordsOf(a), wordsOf(b)];
  return [...x].filter((word) => y.has(word)).length * 2 >= Math.max(x.size, y.size);
}

/** Each item removed, added, edited or moved between two lists, in the order the reader meets them. */
export function differences(before: readonly Item[], after: readonly Item[]): WordingChange[] {
  const rows = before.length;
  const cols = after.length;
  const longest = Array.from({ length: rows + 1 }, () => new Uint16Array(cols + 1));
  for (let i = rows - 1; i >= 0; i -= 1) for (let j = cols - 1; j >= 0; j -= 1) longest[i]![j] = same(before[i]!, after[j]!) ? longest[i + 1]![j + 1]! + 1 : Math.max(longest[i + 1]![j]!, longest[i]![j + 1]!);
  const gone: { item: Item; at: number }[] = [];
  const fresh: { item: Item; at: number }[] = [];
  for (let i = 0, j = 0; i < rows || j < cols;) {
    if (i < rows && j < cols && same(before[i]!, after[j]!)) { i += 1; j += 1; }
    else if (j >= cols || (i < rows && longest[i + 1]![j]! >= longest[i]![j + 1]!)) gone.push({ item: before[i++]!, at: j });
    else fresh.push({ item: after[j]!, at: j++ });
  }
  const found: { at: number; change: WordingChange }[] = [];
  const pair = (matches: (a: Item, b: Item) => boolean, change: "moved" | "edited") => {
    for (const one of [...gone]) {
      const index = fresh.findIndex((other) => matches(one.item, other.item));
      if (index < 0) continue;
      const other = fresh.splice(index, 1)[0]!;
      gone.splice(gone.indexOf(one), 1);
      const [was, now] = [said(one.item), said(other.item)];
      found.push({ at: other.at, change: { change, where: change === "moved" ? `${one.item.where}, now ${other.item.where}` : other.item.where, before: was, after: now, ...unusual(was, now) } });
    }
  };
  pair(same, "moved");
  pair(alike, "edited");
  for (const { item, at } of gone) found.push({ at, change: { change: "removed", where: item.where, before: said(item), after: null } });
  for (const { item, at } of fresh) found.push({ at, change: { change: "added", where: item.where, before: null, after: said(item), ...unusual("", said(item)) } });
  return found.sort((a, b) => a.at - b.at).map((one) => one.change);
}

// ------------------------------------------------------------------- the policy

export interface WordingPolicy {
  /** The approver's title, or several any of which will do. */
  approver: string[];
  /** The title that approves special terms as a deal, or several: with `approver`'s, in `roles` on one approval, it releases both. */
  special_terms_approver: string[];
  /** The title, or several, that may release a custom line beside the desk above. */
  custom_lines_approver: string[];
  /** Wording hashes of approved templates by slug; a slug listed here replaces the starter's own hash. */
  approved_templates: Record<string, string[]>;
  /** Text already approved for a blank, by variable (or special_term, line_description, year_label, year_period, unused_commitment); a kind (BLANK_KINDS) allows any value of that kind, for a template's own field. */
  standard_values: Record<string, string[] | BlankKind>;
}
export const DEFAULT_WORDING_POLICY: WordingPolicy = { approver: [DEFAULT_WORDING_APPROVER], special_terms_approver: [DEFAULT_SPECIAL_TERMS_APPROVER], custom_lines_approver: [DEFAULT_CUSTOM_LINES_APPROVER], approved_templates: {}, standard_values: {} };

/** The policy from the rules in force (highest priority first). With no `legal_wording` rule the default stands: it is never off. */
export function wordingPolicy(rules: readonly Rule[]): WordingPolicy {
  const rule = rules.find((one) => one.kind === "legal_wording");
  return rule === undefined ? DEFAULT_WORDING_POLICY : { ...DEFAULT_WORDING_POLICY, ...(rule.config as Partial<WordingPolicy>) };
}
const allowedHashes = (policy: WordingPolicy, slug: string): readonly string[] => (Object.hasOwn(policy.approved_templates, slug) ? policy.approved_templates[slug]! : Object.hasOwn(STARTER_HASHES, slug) ? STARTER_HASHES[slug]! : []);
export const isApprovedTemplate = (policy: WordingPolicy, template: { slug: string; sections: readonly Section[] }): boolean => allowedHashes(policy, template.slug).includes(templateWordingHash(template.sections));

/** Are the clauses a starter's, as released, with no word that anyone approved them? Listing the hash in a legal_wording rule says so. */
export const exampleTerms = (slug: string, hash: string | undefined, policy: WordingPolicy = DEFAULT_WORDING_POLICY): boolean =>
  hash !== undefined && !Object.hasOwn(policy.approved_templates, slug) && Object.hasOwn(STARTER_HASHES, slug) && STARTER_HASHES[slug]!.includes(hash);

const title = wholeTitle;
/** The titles a list of approvers stands for: a default stands for the usual names of that desk. */
const titlesOf = (approver: readonly string[], standard: string, titles: readonly string[]) => (approver.length === 1 && title(approver[0]!) === title(standard) ? titles : approver.map(title));
/** Why an approval recorded by this person does not count as legal approval, or null. The whole title must match; `roles` names more than one. */
export function wordingApproverProblem(given: Pick<Approved, "by" | "role" | "roles">, approver: readonly string[]): string | null {
  const wanted = titlesOf(approver, DEFAULT_WORDING_APPROVER, DEFAULT_TITLES);
  const got = titlesGiven(given);
  return got.some((one) => wanted.includes(title(one))) ? null : `"${got.join('", "')}" is not the approver legal wording needs: it needs ${approver.join(" or ")}, given as role`;
}
/** Does a legal approval that holds also speak for the desk that approves special terms? Only when its titles say so. */
export const speaksForSpecialTerms = (given: Pick<Approved, "by" | "role" | "roles">, policy: WordingPolicy): boolean =>
  titlesGiven(given).some((one) => titlesOf(policy.special_terms_approver, DEFAULT_SPECIAL_TERMS_APPROVER, DESK_TITLES).includes(title(one)));
/** May this approver release a custom line: the deal desk, or the desk that reviews what is built to order? */
export const speaksForCustomLines = (given: Pick<Approved, "by" | "role" | "roles">, policy: WordingPolicy): boolean =>
  speaksForSpecialTerms(given, policy) || titlesGiven(given).some((one) => titlesOf(policy.custom_lines_approver, DEFAULT_CUSTOM_LINES_APPROVER, PRODUCT_TITLES).includes(title(one)));

// ------------------------------------------------------------------- the check

export interface Wording {
  /** The hash of the wording the customer will see; a legal_wording approval names it. */
  hash: string;
  template: string;
  /** Is the wording measured against a template on the approved list? False when none is: every clause then counts. */
  template_approved: boolean;
  /** The wording hash of the approved template it was measured against. */
  template_hash?: string;
  policy: WordingPolicy;
  changes: WordingChange[];
  /** Every free-text value the customer will see that no check proved harmless, with why it needs approval (null: it is only listed). */
  free_text: FreeTextRow[];
  /** Every fact and choice typed into the document, as the customer will read it. One that reads as a term is in `changes` too. */
  facts: FreeText[];
}
export interface FreeTextRow extends FreeText { reason: string | null }
export const FREE_TEXT_NOTE = "Free text the customer will see, not checked as terms";

const texts = (free: readonly Free[]): FreeText[] => free.filter((one) => one.free && !one.settled).map((one) => ({ where: one.where, text: said(one) }));
/**
 * The wording's hash in two halves of 32 characters: the sections with the names and dates filled in, then the free
 * text. An approval given for other wording so says which of the two changed, without keeping the text it saw.
 */
const half = (value: unknown) => sha256(canonicalJson(value)).slice(0, 32);
export const freeHalf = (hash: string) => hash.slice(32);
/** The free text each approval says it saw. */
export const textSeen = (approved: readonly Approved[]): string[] => approved.flatMap((one) => (one.wording_hash !== undefined ? [freeHalf(one.wording_hash)] : one.free_text_hash !== undefined ? [one.free_text_hash] : []));

export function wordingOf(quote: Quote, sections: readonly Section[], services: readonly ServiceRow[], template: { slug: string; name: string; sections: readonly Section[] }, starter: readonly Section[] | null, policy: WordingPolicy): Wording & { texts: FreeText[] } {
  const items = itemsOf(sections);
  const free = freeText(quote, sections, services, template.name, policy);
  const rows = (kept: boolean) => free.filter((one) => one.free === kept && !one.settled).map((one) => [one.key, one.where, one.heading, one.text]);
  const hash = half({ wording: 1, sections: items.map((one) => [one.kind, one.heading, one.text]), facts: rows(false) }) + half({ wording: 1, free: rows(true) });
  const allowed = allowedHashes(policy, template.slug);
  // The quote's own copy may be an approved version that is no longer the file's; else the file, else the starter of that name.
  const base = [sections, template.sections, ...(starter === null ? [] : [starter])].find((one) => allowed.includes(templateWordingHash(one)));
  const filled = free.flatMap((one): WordingChange[] => (one.reason === null ? [] : [{ change: "filled", where: one.where, before: null, after: said(one), reason: one.reason, ...unusual("", said(one)) }]));
  return {
    hash, template: template.slug, template_approved: base !== undefined, ...(base === undefined ? {} : { template_hash: templateWordingHash(base) }), policy, changes: [...differences(base === undefined ? [] : itemsOf(base), items), ...filled],
    free_text: free.filter((one) => unchecked(policy, one.key, one.text)).map((one) => ({ where: one.where, text: said(one), reason: one.reason })),
    facts: free.filter((one) => !unchecked(policy, one.key, one.text) && one.key !== "special_term").map((one) => ({ where: one.where, text: said(one) })), texts: texts(free),
  };
}
/** The quote's free text as it stands, to hold later versions against (Quote.approved_free_text). */
export const freeTextOf = (quote: Quote, sections: readonly Section[], services: readonly ServiceRow[], templateName: string, policy: WordingPolicy): FreeText[] => texts(freeText(quote, sections, services, templateName, policy));

const REOPENED = "the free text changed after the quote was approved";
/**
 * The free text that is not what it was when the quote was approved. The quote carries what it was once price.ts has
 * seen an approval on it; without that, the hash on an approval says whether it changed, not from what. Every one must
 * match: a second approval by the deal desk does not stand in for legal's.
 * `own` is false for a document made on another template: it is held only against the text both print.
 */
function changedText(quote: Quote, wording: Wording & { texts: FreeText[] }, own: boolean): WordingChange[] {
  const was = quote.approved_free_text;
  if (was === undefined) {
    return !own || textSeen(quote.approved).every((one) => one === freeHalf(wording.hash)) ? [] : [{ change: "changed", where: "the quote's free text", before: null, after: null, reason: REOPENED }];
  }
  const left = [...was];
  const fresh: FreeText[] = [];
  for (const one of wording.texts) {
    const at = left.findIndex((old) => old.where === one.where && old.text === one.text);
    if (at < 0) fresh.push(one);
    else left.splice(at, 1);
  }
  const out: WordingChange[] = [];
  for (const one of fresh) {
    const at = left.findIndex((old) => old.where === one.where);
    const before = at < 0 ? null : left.splice(at, 1)[0]!.text;
    if (before !== null || own) out.push({ change: "changed", where: one.where, before, after: one.text, reason: REOPENED, ...unusual(before ?? "", one.text) });
  }
  if (own) for (const one of left) out.push({ change: "changed", where: one.where, before: one.text, after: null, reason: REOPENED });
  return out;
}

/**
 * The free text the quote was approved with, to keep on it. Legal's approval of exactly this wording moves it; nothing
 * else does, so a change waits until legal has seen it however often the quote is priced again.
 */
export function approvedFreeText(quote: Quote, wording: Wording & { texts: FreeText[] }, held: Approved | null): FreeText[] | undefined {
  if (held !== null) return wording.texts;
  if (quote.approved_free_text !== undefined) return quote.approved_free_text;
  return quote.approved.length === 0 || changedText(quote, wording, true).length > 0 ? undefined : wording.texts;
}

/** An approval the legal wording still needs, with each changed clause before and after, and the free text nobody checked. */
export interface WordingApproval extends Approval { wording_hash: string; changes: WordingChange[]; free_text: FreeTextRow[]; facts: FreeText[] }
export interface WordingCheck {
  pending: WordingApproval[]; refused: { year: string; sku: string; discount_percent: string; by: string; reason: string }[]; held: Approved | null;
  /** Every difference: from the template, and from the free text the quote was approved with. */
  changes: WordingChange[];
}

/** Why a legal_wording approval does not hold for this wording, or null. */
export function wordingProblem(given: Approved, wording: Pick<Wording, "hash" | "policy">, quoteHash: string, termsHash: string, startOn: string | null): string | null {
  if (given.wording_hash === undefined) return "it carries no wording_hash, so it does not say which wording it approved: it is not valid for the wording";
  return bindingProblem(given, quoteHash, startOn, wording.hash, termsHash) ?? wordingApproverProblem(given, wording.policy.approver);
}

export function checkWording(quote: Quote, wording: Wording & { texts: FreeText[] }, quoteHash: string, termsHash: string, own = true): WordingCheck {
  const reopened = changedText(quote, wording, own);
  // Text that both needs approval by itself and changed since the approval is one change, with both reasons.
  const byItself = (where: string) => wording.changes.find((one) => one.change === "filled" && one.where === where);
  const changes = [...wording.changes.filter((one) => one.change !== "filled" || !reopened.some((other) => other.where === one.where && other.after === one.after)), ...reopened.map((one) => {
    const other = byItself(one.where);
    return other === undefined || other.after !== one.after ? one : { ...one, reason: `${one.reason}; ${other.reason}` };
  })];
  const judged = quote.approved.filter((one) => one.sku === WORDING_SKU).map((one) => ({ one, reason: wordingProblem(one, wording, quoteHash, termsHash, quote.start_on) }));
  const held = judged.find((one) => one.reason === null)?.one ?? null;
  if (changes.length === 0) return { pending: [], refused: [], held, changes };
  const refused = judged.flatMap(({ one, reason }) => (reason === null ? [] : [{ year: one.year, sku: one.sku, discount_percent: one.discount_percent, by: one.by, reason }]));
  if (held !== null) return { pending: [], refused, held, changes };
  const unbound = quote.approved.filter((one) => one.sku !== WORDING_SKU && one.wording_hash === undefined).length;
  const apart = changes.length - reopened.length;
  const note = [
    ...(wording.template_approved ? (apart === 0 ? [] : [`${apart} difference${apart === 1 ? "" : "s"} from the approved template ${wording.template}`]) : [`the template ${wording.template} is not on the approved list, so all of its wording waits`]),
    ...(reopened.length === 0 ? [] : [`${REOPENED}, so legal approves it again (${reopened.length})`]),
    ...(unbound === 0 ? [] : [`the quote's other approvals (${unbound}) cover the commercial terms only: none names a wording_hash, so none is valid for the wording`]),
  ].join("; ");
  return { refused, held, changes, pending: [{ year: "all", sku: WORDING_SKU, discount_percent: "0", shown_percent: "0.00", max_percent: "0", rule: "wording that differs from the approved template needs approval", basis: "legal_wording", approver: wording.policy.approver.join(" or "), note, wording_hash: wording.hash, changes, free_text: wording.free_text, facts: wording.facts }] };
}

// ------------------------------------------------------------------- the record a document carries

/** What document.ts records for sign.ts and verify.ts: the wording's hash, whether it needed approval, and whose. */
export interface WordingRecord { hash: string; template_approved: boolean; approval: "not_needed" | "required"; approver: string[]; template_hash?: string }
export const wordingRecord = (wording: Wording, worded: WordingCheck): WordingRecord => ({ hash: wording.hash, template_approved: wording.template_approved, approval: worded.changes.length === 0 && worded.held === null ? "not_needed" : "required", approver: [...wording.policy.approver], ...(wording.template_hash === undefined ? {} : { template_hash: wording.template_hash }) });

/** Made before wording approval existed: no record of its wording, and no approval of it in the audit. */
export const isOlder = (record: unknown, approvals: readonly Approved[] | undefined): boolean => (record === undefined || record === null) && !(Array.isArray(approvals) ? approvals : []).some((one) => one?.sku === WORDING_SKU);

/** Why a document folder may not go out as far as its wording goes, or null. */
export function recordProblem(record: unknown, approvals: readonly Approved[] | undefined): string | null {
  // A document from before wording was checked has neither the record nor an approval of it (older.ts reads those).
  if (record === undefined || record === null) return "legal approved its wording, yet the record of its wording was taken out after the document was made";
  const one = record as Partial<WordingRecord>;
  if (typeof one !== "object" || typeof one.hash !== "string" || !/^[0-9a-f]{64}$/.test(one.hash) || (one.approval !== "not_needed" && one.approval !== "required") || !Array.isArray(one.approver) || one.approver.length === 0 || !one.approver.every((each) => typeof each === "string")) return "the document's record of its wording does not read; make it again with document.ts";
  const given = (Array.isArray(approvals) ? approvals : []).filter((each) => each?.sku === WORDING_SKU);
  if (one.approval === "not_needed") return given.length === 0 ? null : "its record says no legal approval was needed, yet one is recorded: the record was changed after the document was made";
  if (given.some((each) => each.wording_hash === one.hash && typeof each.by === "string" && wordingApproverProblem(each, one.approver!) === null)) return null;
  return given.some((each) => each.wording_hash !== one.hash) ? "its legal approval is for other wording: the wording changed since it was approved" : "its wording differs from the approved template and no valid legal_wording approval is recorded";
}
