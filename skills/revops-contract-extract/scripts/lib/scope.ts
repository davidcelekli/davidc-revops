/**
 * Whose value is it? A figure belongs to the subject of its clause, and the nearest label is not always that subject:
 * "a further term of 12 months" is the renewal's, "2% if paid within 10 days" is the early payer's, "if the total
 * fees exceed $X" is a threshold. These checks say when a value next to a label is about something else. Pure.
 */
import type { ValueType } from "./values.ts";

const WORDS = /[\p{L}][\p{L}\p{N}'’-]*/gu;
/** What may stand before a label and leave it the same label: "Total Contract Value", "The Customer:". */
const PLAIN_LEAD = new Set(["the", "a", "an", "this", "our", "your", "and", "for", "of", "in", "on", "agreed", "name", "full", "legal", "overall", "section", "clause", "part", "to", "us", "you"]);

/**
 * The label is the tail of a longer one. Before "Label:", free text allows nothing but a number, a bullet or an
 * article ("Early termination by Customer:" names no customer); any type refuses the words in `notAfter`.
 */
export function longerLabel(lead: string, rest: string, type: ValueType, notAfter: readonly string[]): boolean {
  // "Customer: Acme Inc. Provider: ..." on one line: an earlier "Label: value" ends where this one starts.
  const own = lead.replace(/[*_#>|]+/g, " ").split(/[:;|•]/).pop() ?? "";
  const words = [...own.matchAll(WORDS)].map((m) => m[0].toLowerCase());
  const tail = words.join(" ");
  if (notAfter.some((w) => tail === w || tail.endsWith(` ${w}`))) return true;
  // "Annual price increase: $8,400": the label goes on and means the change, not the price.
  if (type === "money" && /^\s+(?:increase|uplift|rise|adjustment|change|review|cap|reduction)s?\s*(?:[:(–-]|of\b|is\b|are\b|may\b|will\b)/i.test(rest)) return true;
  // "The annual cost of our competitor": not the price of this order. "Of our platform" is.
  if (type === "money" && /^\s+(?:of|for)\s+(?:an?|our|their|another|any|each|other)\s+(?!(?:[\w-]+\s+)?(?:platform|software|services?|subscriptions?|licen[cs]es?|plan|contract|system|product|order|agreement)\b(?!\s+elsewhere))/i.test(rest) || (type === "money" && /^\s+of\s+another\b/i.test(rest))) return true;
  if (type !== "text" || !opensValue(rest)) return false;
  return !/[:|]/.test(lead) && words.some((w) => w.length > 1 && !PLAIN_LEAD.has(w));
}

/** ":" right after the label, with at most a bracket between. Trimmed first: two runs of spaces in one pattern are slow. */
export const opensValue = (rest: string): boolean => /^(?:[([][^)\]]{0,200}[)\]]\s*)?[*_]*\s*:/.test(rest.trimStart());

const THRESHOLD = /\b(?:exceed\w*|reach\w*|surpass\w*|falls?|fell|below|above|more than|less than|in excess of|up to|capped)\b/i;
const OTHER_DATE = /\b(?:entered into|dated|signed|executed|concluded|quoted)\b/i;
const OTHER_SPAN = /\b(?:waiv\w*|free|no charge|not charged|notice|suspend\w*|paused?|holiday|exten[ds]\w*|renew\w*|further|additional|successive|subsequent|paid|payable|late|credit\w*|pilot|trial)\b/i;

/** The words between a label and a value further on in its sentence say that the value is not the label's. */
export function foreignGap(gap: string, type: ValueType, after = ""): boolean {
  if (type === "money") return THRESHOLD.test(gap);
  if (type === "date") return OTHER_DATE.test(gap);
  // "The Term is extended from 24 months to 36 months" does speak of the term.
  if (type === "duration") return OTHER_SPAN.test(gap.replace(/\bextended\s+(?:from|to)\b.*/is, " ")) || /^\s+(?:free|without charge|at no c)/i.test(after);
  return false;
}

const OTHER_LENGTH = /\b(?:confidential\w*|secret|warrant\w*|guarantee\w*|surviv\w*|insurance|non-?compet\w*|non-?solicit\w*|retain(?:ed|s)?|retention|records|archiv\w*)\b/i;
const AFTER_THE_END = /^\s*(?:after|following|from|beyond)\s+(?:the\s+|its\s+|any\s+)?(?:terminat\w+|expir\w+|disclosure|delivery|end\b|handover|installation)/i;
const NOT_GIVEN = /\b(?:does|do|shall|will|is|are)\s+not\s+(?:\w+\s+)?(?:appl\w+|available|granted|given|offered|valid)\b|\bno longer\s+(?:appl\w+|available|granted|valid)\b/i;
const YEAR_BEFORE = /\b(?:previous|prior|preceding|last|earlier|past)\s+(?:contract\s+|calendar\s+|subscription\s+)?(?:year|term|period|quarter|order|contract|agreement)\b/i;

/**
 * The whole clause is about something else, or takes the value back: "confidential for a term of 5 years", "the 10%
 * discount does not apply", "fees paid in the previous year were $40,000". `before` runs from the clause's start.
 */
/** "May reduce the number of seats by up to 10%": less is bought, the price per seat stays. */
const FEWER_BOUGHT = /\b(?:reduc\w*|cut|lower\w*|decreas\w*|shrink|give\s+(?:back|up)|return)\s+(?:[\w-]+\s+){0,4}?(?:quantit(?:y|ies)|volumes?|seats?|users?|sites?|licen[cs]es?|units?|machines?|headcount|commitment)\b(?:(?!\b(?:discounts?|prices?|off|and)\b)[^.;]){0,90}$|\b(?:quantit(?:y|ies)|volumes?|seats?|users?|sites?|licen[cs]es?|units?|machines?|headcount|commitment)\b[^.;]{0,20}\b(?:be\s+(?:reduced|cut|lowered)|go(?:es)?\s+down|fall|drop|decrease)\b(?:(?!\b(?:discounts?|prices?|off|and)\b)[^.;]){0,90}$/i;
export function otherSubject(before: string, after: string, type: ValueType): boolean {
  const clause = before.split(/[;:|\n]/).pop() ?? "";
  if (type === "duration") return OTHER_LENGTH.test(clause) || AFTER_THE_END.test(after);
  if (type === "percent") return NOT_GIVEN.test(after) || NOT_GIVEN.test(clause) || FEWER_BOUGHT.test((before.split(/[;:|]|\n\n/).pop() ?? "").replace(/\s+/g, " "));
  if (type === "money") return YEAR_BEFORE.test(clause) && /\b(?:was|were|had|paid)\b/i.test(clause);
  return false;
}

const LESS = /(?:\d\s*%|percent|per\s+cent)\)?\s+(?:\w+\s+)?(?:off|less|lower|cheaper)\b|\b(?:discount\w*|deduct\w*|rebate|reduc\w*|allowance|skonto|less)\b/i;
const PAID_WITHIN = /\b(?:pa(?:y|ys|id|yment|yments)|settle[sd]?|settlement|credited|remit\w*|received)\b[^.;]{0,60}\b(?:within|in|by|before|inside|(?:no|not)\s+later\s+than|at\s+most|up\s+to)\b[^.;]{0,25}\bdays?\b/i;

/** `upTo` is the sentence up to and with the value, `after` the rest of it. */
export function settlesEarly(upTo: string, after: string, type: ValueType): boolean {
  const all = upTo + after;
  if (!LESS.test(all) || !PAID_WITHIN.test(all)) return false;
  if (type === "percent") return true;
  // "Payable within 30 days, with 2% off if paid within 10 days": the first period stays, the second is the condition.
  if (/\bnet\b[^.;]{0,12}$/i.test(upTo)) return false;
  return /\b(?:if|where|when|provided|whenever|on|for|early)\b[^,;]{0,80}$/i.test(upTo.replace(/\b(?:for|on) (?:each|every|all|any|the) /gi, ""));
}

const UNLESS_FAILED = /\b(?:service credits?|uptime|availab\w*|(?:month|period|quarter) in question|affected (?:month|period))\b/i;
/** A percentage owed only on an event: a missed service level, a volume reached. */
export function conditionalOn(sentence: string): boolean {
  return /^\W*(?:if|where|when|whenever|should|once|in the event)\b/i.test(sentence) || UNLESS_FAILED.test(sentence);
}
