/**
 * The grammar behind relations.ts: what exactly is replaced, and who carries on. "The price in order X is replaced" ends a
 * price, not X; "X runs out and this order carries on" renews, while "X carries on" leaves two live orders. Pure.
 */
const CHANGED_VERB = String.raw`(?:replac|delet|substitut|supersed|withdraw|withdrawn|remov|cancel|strik|struck|swap|chang|amend|correct|updat|dropp|terminat|discontinu|convert|upgrad|mov|transferr)\w*`;
/** Things bought under an order, or papers attached to it: when they go, a part of the order goes. */
const PART = /^(?:lines?|line[- ]items?|items?|modules?|products?|seats?|licen[cs]es?|users?|subscriptions?|services?|sites?|locations?|parts?|portions?|pieces?|elements?|components?|packages?|add-?ons?|lots?|units?|machines?|devices?|equipment|deliverables?|workstreams?|phases?|schedules?|exhibits?|annex(?:es|ures?)?|appendi(?:x|ces)|attachments?|lists?|cards?|tables?|books?|one|ones|\d+)$/i;
/** These stand for the order itself, or for parties and duties under it. */
const WHOLE = /^(?:terms?|remainder|whole|entirety|all|rest|balance|obligations?|rights?|parties|party|customer|client|vendor|provider|supplier|effect|force|place|lieu|accordance|relation|respect|addition|references?)$/i;

/** The head noun of a phrase: "the cap of 5%" -> cap, "the first sentence of the intro" -> sentence, "seat price" -> price. */
function headOf(phrase: string): string {
  const np = phrase.replace(/["“”][^"“”]*["“”]/g, " ").replace(/\([^)]*\)/g, " ").split(/[,;:]/).pop() ?? "";
  const first = np.trim().split(/\s+(?:of|to|in|for|on|under|from|with|at|between|that|which)\s+/i).find((p) => p.trim() !== "") ?? "";
  // "the price list attached to", "Schedule 2", "Section 6.1": the noun stands before the participle or the number.
  const noun = first.trim().replace(/\s+(?:attached|annexed|appended|contained|set\s+out|listed|shown|agreed|stated|given|printed|named|included|quoted)$/i, "").replace(/(?<=[a-z])\s+(?:\d[\d.]*|[A-Z]{1,4}(?:-\d+)?)$/, "");
  return (noun.trim().split(/\s+/).pop() ?? "").replace(/[^\p{L}\p{N}-]/gu, "");
}

export type Touched = "thing" | "part" | "unclear" | null;
const kindOf = (phrase: string, verb = ""): Touched => {
  const head = headOf(phrase);
  if (head === "" || /^(?:the|a|an|its|your|our|and|or|is|are|this|that|it|hereby)$/i.test(head)) return null;
  if (/^references?$/i.test(head)) return "thing";
  // A schedule that is updated or amended stays; one that is replaced or deleted goes.
  if (PART.test(head)) return /^(?:chang|amend|correct|updat)/i.test(verb) ? "thing" : "part";
  // "The two warehouse scanners ... are removed": counted goods are lines, whatever they are called.
  if (/^(?:remov|delet|cancel|withdr|terminat|discontinu|convert|upgrad|mov|transfer)/i.test(verb) && /^\W*(?:the\s+|all\s+)?(?:\d+|two|three|four|five|six|seven|eight|nine|ten|twelve)\s/i.test(phrase) && /s$/.test(head)) return "part";
  // A bare capital is a name ("Larkfield of ..."); "the Subscription End Date" is a thing.
  return WHOLE.test(head) || (!/^\p{Ll}/u.test(head) && !/\b(?:the|your|our|each|its)\s/i.test(phrase)) ? null : "thing";
};

const COMPILED = new Map<string, RegExp>();
/** The same few patterns for every sentence: built once. */
function compiled(source: string): RegExp {
  let re = COMPILED.get(source);
  if (re === undefined) COMPILED.set(source, (re = new RegExp(source, "i")));
  return re;
}

/** What a sentence changes inside an earlier paper, when the paper is only the place it stands in. `paper`: a regex source. */
export function touchedIn(text: string, paper: string): Touched {
  const at = String.raw`\s+(?:in|of|to|under|at|from|on)\s+(?:(?:the|your|our|that|its)\s+)?`;
  // "The price in X is replaced with ..."
  const passive = compiled(String.raw`^(.*?)${at}(?:${paper})([^;]*?)\b(?:is|are|be|was|were|being)\s+(?:\w+ly\s+|hereby\s+)?(${CHANGED_VERB})\b`).exec(text);
  if (passive !== null && !/\b(?:and|which|that|,)\b/i.test(passive[2] ?? "")) {
    const before = passive[1] ?? "";
    // "This order ends and the fee in X ...": the phrase starts after the last clause break.
    if (!/\b(?:is|are|replaces?|ends)\b/i.test(before.split(/[,;]|\band\b/).pop() ?? "")) return kindOf(before, passive[3]);
  }
  // "The hourly rate under X goes from 80 to 92", "The night shift under X stops".
  const moved = compiled(String.raw`^([^;]*?)${at}(?:${paper})([^;,]{0,40}?)\bfrom\s+\S*\d[^;]{0,30}?\bto\s+\S*\d`).exec(text);
  if (moved !== null && kindOf(moved[1] ?? "", "change") === "thing") return "thing";
  const stops = compiled(String.raw`^([^;,]*?)${at}(?:${paper})\s+(?:(?:will|shall)\s+)?(?:ends?|stops?|ceases?|lapses?|finish(?:es)?|falls?\s+away|comes?\s+to\s+an\s+end|goes\s+away)\b`).exec(text);
  const stopped = stops === null ? null : kindOf(stops[1] ?? "", "end");
  if (stopped !== null) return stopped === "part" ? "part" : "unclear";
  // "In X, the contact is replaced by ..."
  const place = compiled(String.raw`^\W*(?:[\d.]+\s+)?(?:in|under|throughout)\s+(?:the\s+)?(?:${paper})[^,;]{0,40}?(?:,\s*|\s+(?=(?:the|any|each|every)\s))(.+?)\s+(?:is|are|shall\s+be)\s+(?:hereby\s+)?(${CHANGED_VERB})\b`).exec(text);
  if (place !== null) return kindOf(place[1] ?? "", place[2]);
  // "replaces the end date in X with ...", "swapping your Basic licences from X for ..."
  const active = compiled(String.raw`\b(replac(?:e|es|ing)|delet(?:e|es|ing)|swap(?:s|ping)?|cancel(?:s|ling)?|remov(?:e|es|ing)|chang(?:e|es|ing)|amend(?:s|ing)?|correct(?:s|ing)?)\s+((?:the|your|our|all|\d)[^;]*?)${at}(?:${paper})`).exec(text);
  return active === null ? null : kindOf(active[2] ?? "", active[1]);
}

/** "including its Schedule 1 and Schedule 2", "and its Exhibit A": what hangs on the order goes with it, and names no part. */
const WITH_ITS_PAPERS = /,?\s*\b(?:including|together\s+with|along\s+with|with|and)\s+(?:all\s+(?:of\s+)?)?(?:its|their|the)\s+(?:\w+\s+)?(?:schedules?|exhibits?|annex(?:es|ures?)?|appendi(?:x|ces)|attachments?)\b(?:\s+[A-Z\d]{1,3}\b)?(?:\s*(?:,|and|to)\s*(?:(?:schedules?|exhibits?|annex|appendix)\s+)?[A-Z\d]{1,3}\b)*/gi;
/** "As permitted by clause 9, X is terminated": why it may be done, not what is done to clause 9. */
const GROUND = /^\W*(?:as\s+(?:permitted|allowed|agreed|provided)\s+(?:by|under|in)|in\s+accordance\s+with|pursuant\s+to|under|per)\s+(?:section|clause|article|paragraph)\s+[\d.]+\s*,/i;
export const withoutItsPapers = (text: string): string => text.replace(GROUND, " ").replace(WITH_ITS_PAPERS, " ");

/** Words for ending, swapping or changing a paper, in any form. */
const ACTS = String.raw`(?:replac|supersed|terminat|cancel|swap|exchang|convert|substitut|renew|extend|prolong|withdr[ae]w|surrender|clos|retir|discontinu|stopp?|leav|rescind|drop|end|add|remov|delet|chang|amend|modif|vary|adjust|increas|reduc|upgrad|downgrad|mov|switch|fold|merg|trad|giv|roll)(?:e|es|s|ed|ing|led|ling|y|ping|ped|ies|ied|ged|ging|ting|n|ement|ation|lation|al)?`;
/** Being free to do something: "may", "can", "is entitled to", "has the option to", "reserves the right to", "wishes to". */
const RIGHT = String.raw`(?:may|might|can|could|would|wish(?:es)?\s+to|(?:is|are)\s+(?:considering|contemplating|discussing|exploring|weighing|thinking\s+(?:of|about))|(?:is|are|be|remains?)\s+(?:\w+\s+)?(?:entitled|free|permitted|allowed|authori[sz]ed|at\s+liberty|eligible|able)\s+to|(?:has|have|holds?|retains?|keeps?|reserves?|enjoys?|gets?|receives?|(?:is|are)\s+(?:given|granted))\s+(?:the|an?|its|their)\s+(?:[\w-]+\s+){0,2}?(?:rights?|options?|choice|possibility|opportunity|freedom)\s+(?:to|of)|(?:the|an?|its|their)\s+(?:[\w-]+\s+){0,2}?(?:rights?|options?|possibility|opportunity|freedom)\s+(?:to|of)|open\s+to\s+(?:\S+\s+){1,3}?to|whether\s+(?:or\s+not\s+)?to|nothing\s+(?:stops|prevents|keeps|hinders)\s+(?:\S+\s+){1,4}?from)`;
const RIGHT_TO_ACT = new RegExp(String.raw`\b${RIGHT}\s+(?!not\b)[^,;:]{0,80}?\b${ACTS}\b`, "i");
/** The whole sentence waits for a choice: "at its election", "if Customer so chooses". */
const WAITS = /\b(?:at|upon|on)\s+(?:the\s+)?(?:[\w&.-]+(?:['’]s?)?\s+){1,3}(?:sole\s+|own\s+)?(?:option|election|discretion|choice)\b|\bif\s+(?:the\s+)?(?:\w+\s+){1,3}(?:so\s+)?(?:chooses?|elects?|wish(?:es)?|decides?|prefers?|opts?)\b/i;
/** The right is used: "exercises its option to cancel". "May exercise" only has it. */
export const USED = /\b(?:(?:exercis|us|invok)(?:es|ed|ing)|mak(?:es|ing)\s+use\s+of|made\s+use\s+of|in\s+exercise\s+of|by\s+virtue\s+of|has\s+(?:elected|chosen|decided|opted)\s+to)\b/i;
/** Something is done outright beside the right: "this order replaces X", "X is amended so that Customer may ...". */
const DONE = new RegExp(String.raw`\b(?:is|are|was|were|been|stands?|hereby)\s+(?:\w+ly\s+|hereby\s+)?(?:replaced|superseded|terminated|cancell?ed|amended|changed|modified|varied|extended|renewed|deleted|removed|withdrawn|swapped|substituted|rescinded|ended)\b|\b(?:replaces|supersedes|cancels|terminates|amends|renews|extends|adds|swaps|modifies|removes|deletes|rescinds|takes\s+(?:the|its|their)\s+place)\b|\b(?:parties|we|you|both\s+sides)\s+(?:hereby\s+)?(?:agree\s+to\s+)?(?:replace|cancel|terminate|amend|renew|extend|add|change|swap|modify|end)\b`, "i");

/** The month gets another name, and "by written notice" between two commas goes: neither is part of the grammar here. */
const plain = (raw: string): string => raw.replace(/\bMay\b/g, "Mai").replace(/\bMAY\b(?=\W{0,2}\d)/g, "Mai")
  .replace(/,\s+(?:at|on|upon|by|from|in|with|without|subject|after|until)\s[^,;]{1,60},/gi, " ");
/**
 * What is done outright in a sentence that also names a right, or null when there is no right, when the right is used, or
 * when everything waits for a choice: "X is a renewal of Y, and Customer may add seats" -> "X is a renewal of Y, and".
 */
export function besideRights(raw: string): string | null {
  const text = plain(raw);
  if (!RIGHT_TO_ACT.test(text) || WAITS.test(text) || USED.test(text)) return null;
  return withoutRights(text).replace(/\b(?:if|when|where|once|unless|until|after|should)\b[^,;]*/gi, " ").replace(/\bMai\b/g, "May").replace(/[\s,]+(?:and|so\s+that)?\W*$/, ".");
}
/** The sentence without what somebody is merely free to do. */
const withoutRights = (text: string): string => (RIGHT_TO_ACT.test(text) ? text.replace(RIGHT_PART, (m) => (/^May\b/.test(m) ? m : " ")) : text);
const RIGHT_PART = new RegExp(String.raw`\b${RIGHT}\s+(?!\d)[^,;:]*?(?=$|[,;:]|\band\s+(?:this|these|the\s+parties|order|contract|agreement)\b)`, "gi");

/**
 * Somebody is free to end, replace or change the paper, and nobody has done it. "May" the month has a capital; a right
 * that is used, or an act that stands beside the right, is no mere right.
 */
export function onlyAllowed(raw: string): boolean {
  const text = plain(raw);
  if (!RIGHT_TO_ACT.test(text) && !WAITS.test(text)) return false;
  if (USED.test(text)) return false;
  if (WAITS.test(text) && !/\bthis\s+(?:[\w-]+\s+){1,3}(?:hereby\s+)?(?:replaces|supersedes|cancels|terminates|renews|amends)\b/i.test(text)) return true;
  // What is left when the right, and any clause that only names a condition, is taken out.
  const rest = withoutRights(text)
    .replace(/\b(?:if|when|where|once|unless|until|after|should)\b[^,;]*/gi, " ");
  return !DONE.test(rest);
}

export const endsEarly = (text: string): boolean => /\b(?:early|ahead\s+of\s+(?:time|its)|prematurely|before\s+(?:its|it)\s+(?:\w+\s+)?(?:end|expir\w+|ends))\b/i.test(text);

/** This paper, the services under it, or the customer's stay goes on after the old one's end. */
export function carriesOn(text: string, paper: string): boolean {
  const go = String.raw`(?:continu\w*|prolongs?|carr(?:y|ies)\s+on|follow(?:s|ing)?(?:\s+on)?|picks?\s+up|renews?|succeeds?|takes?\s+over|goes\s+on|starts?|begins?)`;
  return new RegExp(String.raw`\bthis\s+(?:[\w-]+\s+){0,2}?${paper}\s+(?:\w+\s+)?${go}\b`, "i").test(text)
    || new RegExp(String.raw`\b(?:services?|access|use|supply|cover|work|support|subscription)\b[^.;,]{0,40}\bcontinu\w*\b[^.;]{0,40}\b(?:(?:under|on|by|through)\s+(?:the\s+terms\s+of\s+)?this\b|hereunder)`, "i").test(text)
    || new RegExp(String.raw`\bthe\s+same\s+[\w-]+\b[^.;,]{0,40}\b(?:go(?:es)?\s+on|continues?|keeps?|remains?|stays?)\b[^.;]{0,40}\b(?:under|on|by|through)\s+this\s+(?:[\w-]+\s+){0,2}?${paper}`, "i").test(text)
    || /\b(?:you|we|parties|customer|client)\b[^.;,]{0,30}\b(?:stay(?:ing)?(?!\s+\w+\s+(?:until|to))|renew(?:s|ing)?|sign(?:s|ing)?\s+up\s+again)\b/i.test(text)
    || new RegExp(String.raw`\b(?:parties|we|you)\s+(?:\w+ly\s+|hereby\s+)?renew\b`, "i").test(text)
    || /\b(?:another|a\s+(?:further|new|second))\s+(?:term|year|period)\b/i.test(text);
}

/** "X runs until 30 June; this order carries on from the next day": one after the other, with no gap named. "Starts" alone is no renewal. */
export function carriesOnAfter(text: string, paper: string): boolean {
  return /\b(?:runs?|ran|lasts?|stays?|remains?|finish(?:es)?|ends?|expires?)\b[^.;]{0,40}?\b(?:until|till|to|through|on|up\s+to)\s+[^.;]{0,20}?\d|\b(?:end|close|expiry)\s+of\s+(?:its|the)\s+(?:[\w-]+\s+)?(?:term|period)\b/i.test(text)
    && compiled(String.raw`\bthis\s+(?:[\w-]+\s+){0,2}?${paper}\s+(?:then\s+)?(?:continues|prolongs|carries\s+on|extends|picks\s+up)\b[^.;]{0,80}\b(?:(?:next|following)\s+day|day\s+after|from\s+(?:then|that\s+(?:date|day|point))|after\s+that|thereafter|afterwards|from\s+(?:there|\d))\b`).test(text);
}

/** The sentence says outright that this is the next order in line: "a renewal of X", "renews X", "succeeds X". */
export function saysRenewal(text: string, paper: string): boolean {
  if (/\bnot\s+(?:\w+\s+)?(?:a\s+)?(?:renew|succe)/i.test(text)) return false;
  return /^\W*(?:[\d.]+\s+)?(?:this\s+(?:[\w-]+\s+){0,3}?(?:is|constitutes|represents|serves\s+as)\s+(?:a|the)\s+)?renewal\s*(?:of|for|:)/i.test(text)
    || new RegExp(String.raw`\bthis\s+(?:[\w-]+\s+){0,2}?(?:${paper}\s+)?(?:hereby\s+)?(?:renews|succeeds|continues)\s+(?:(?:the|your|our)\s+)?(?!to\b|until\b)`, "i").test(text)
    || new RegExp(String.raw`\b(?:renews|(?:parties|we|you)\s+(?:hereby\s+)?renew)\s+(?:(?:its|the|their|your)\s+)?(?:[\w-]+\s+){0,3}?(?:under|on|in)?\s*(?:the\s+)?${paper}`, "i").test(text);
}
