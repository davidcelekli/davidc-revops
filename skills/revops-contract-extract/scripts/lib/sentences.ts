/**
 * Values stated in a sentence rather than after a label: "the initial term begins on March 1, 2027 and ends on ...",
 * "$60,000 per year", "invoiced quarterly in advance", "the first three months are free of charge". Each rule needs
 * its subject and its wording in the same clause; a pilot, a quote or a support period never gives the contract's
 * dates. Pure.
 */
import type { DateOrder, ValueMatch } from "./values.ts";
import { findDates, findDuration, findMoney, findPercent, replacedValues } from "./values.ts";

export type SentenceRule = "start" | "end" | "term" | "annual_fee" | "monthly_fee" | "billing" | "free_period" | "renewal" | "rollover" | "total" | "discount" | "increase" | "increase_cap";
export const SENTENCE_RULES: SentenceRule[] = ["start", "end", "term", "annual_fee", "monthly_fee", "billing", "free_period", "renewal", "rollover", "total", "discount", "increase", "increase_cap"];

const SUBJECT = /\b(?:we|deal|plan|term|subscriptions?|agreement|order(?: form)?|contract|services?)\b/i;
/** A period or paper that is not the contract's own. */
const OTHER_PERIOD = /\b(?:pilot|trial|evaluation|promotion\w*|offer|quote|quotation|proposal|support|warranty|discount|insurance|confidential\w*|escrow|legacy|old|available|migration|lease|audit|credits?|implementation|onboarding|training|professional services|free|grace|transition|price|pricing|fees?|previous|prior|former|current|supplier|third[- ]part(?:y|ies)|insurer|landlord)\b/i;
/** "the subscription that ends on ...", "which was to expire on ...": the paper being replaced, not this one. */
const RELATIVE = /\b(?:(?:that|which)\s+(?:is (?:due|set) to\s+|will\s+)?(?:end|expire|terminate|began|started|commenced)\w*|(?:was|were) (?:due |set )?to|would (?:otherwise )?)\b/i;
/** "Starts 2026-09-14, ends 2027-09-13": no subject, in a list of terms. */
const START_BARE = /(?:^|[,:])\W*(?:starts|begins|commences)\s+(?:on\s+)?$/i;
const END_BARE = /,\s*(?:and\s+)?(?:ends|expires)\s+(?:on\s+)?$/i;
/** A line that opens with the start or the term itself: "Start: 1 May 2026", "Period: 15.05.2026 to 14.05.2028". */
const START_LINE = /^\W*(?:\d+[.)]\s*)?(?:starts?|begins|commences|commencement(?: date)?|live from)\W*$/i;
const RANGE_LEAD = /\b(?:term|period|subscription|contract|dates?|duration)\b[^.;]{0,25}$/i;
const START = /\b(?:begin(?:s|ning)?|commenc(?:e|es|ed|ing)|start(?:s|ed|ing)?|began|(?:is |becomes? )?effective|runs?|from)\s+(?:on|as of|from|upon)?\s*$/i;
const END = /\b(?:end(?:s|ing)?|expir(?:e|es|ing)|terminat(?:es|ing)|continu(?:e|es|ing)|runs?|remains? in (?:full force and )?effect|through|until)\b[^.;]{0,30}$/i;
const END_LINK = /(?:\bon|\bthrough|\buntil|\bto|\bending|\band including|\bends|\bexpires)\s*$/i;
const OTHER_FEE = /\b(?:implementation|professional services|training|onboarding|set-?up|one[- ]time|cap(?:ped)?|liabilit\w*|insurance|credits?|discount\w*|increas\w*|commit\w*|minimum|overages?|excess|travel|expenses?|salary|penalt\w*|late|falling|falls?|drop\w*|revert\w*|step(?:s|ping)? (?:up|down)|converted|afterwards|thereafter|escrow|adding|add-?ons?|additional|extra|not[- ]to[- ]exceed|ceiling|previous(?:ly)?|prior|former(?:ly)?|list|up to|at least|exceed\w*|if|option(?:al)?|support|maintenance|per (?:user|seat|unit))\b/i;
const FEE = /\b(?:plan|costs?|paid|recurring|charged|billed|invoiced|fees?|subscriptions?|prices?|pay(?:s|able)?|licen[cs]es?|charges?|services?|platform|software)\b/i;

/** "(a) 40% on signature; (b) 40% on delivery; and (c) ...": one list, so one statement. */
export const LIST_GOES_ON = /^\s*(?:and |or )?\((?:[a-z]|[ivx]{1,4}|\d)\)\s/i;

interface Clause { from: number; to: number; text: string }

function clauses(text: string): Clause[] {
  const out: Clause[] = [];
  let from = 0;
  for (const m of text.matchAll(/[.;!?](?=\s|$)|\n\n|\n(?=(?:[-*\u2022]|\d{1,2}[.)]|\([a-z]\))\s|[*_]{0,2}[A-Z][\w /&-]{1,40}:[*_]{0,2}\s|[^\n]{1,200} \| )/g)) {
    const at = m.index ?? 0;
    if (m[0] === "." && /\b(?:no|e\.g|i\.e|inc|ltd|co|corp|art|sec|approx)$/i.test(text.slice(Math.max(0, at - 6), at))) continue;
    if (m[0] === ";" && LIST_GOES_ON.test(text.slice(at + 1, at + 16))) continue;
    out.push({ from, to: at, text: text.slice(from, at) });
    from = at + m[0].length;
  }
  if (from < text.length) out.push({ from, to: text.length, text: text.slice(from) });
  return out;
}

const shift = (c: Clause, start: number, m: ValueMatch): ValueMatch => ({ ...m, start: c.from + start, end: c.from + m.end });

function dates(c: Clause, rule: "start" | "end", order: DateOrder | undefined): ValueMatch[] {
  const all = findDates(c.text, order === undefined ? {} : { dateOrder: order });
  const out: ValueMatch[] = [];
  // "The End Date moves from 31 March 2028 to 31 March 2029": one date replaces the other; neither is a start.
  const moved = replacedValues(c.text, all);
  if (moved.length > 0) {
    const says = c.text.slice(0, (moved[0] as { old: ValueMatch }).old.start);
    const which = /\b(?:end\w*|expir\w*|terminat\w*|last day)\b/i.test(says) ? "end" : /\b(?:start\w*|commenc\w*|begin\w*|go[- ]live|effective)\b/i.test(says) ? "start" : undefined;
    return which === rule ? moved.map((r) => shift(c, 0, r.new)) : [];
  }
  all.forEach((m, i) => {
    // "replaces the previous order and ends on ...": the previous order is not what ends.
    const lead = c.text.slice(0, m.start).replace(/\b(?:replac|supersed|succeed|renew)\w*\s+(?:[\w’'&.#-]+\s+){1,10}?and\s+/i, (t) => " ".repeat(t.length));
    const subject = SUBJECT.exec(lead);
    // "for the period from 1 March 2027 to 28 February 2029" needs no other subject.
    const span = /\bperiod\s+(?:from|of|beginning|commencing|starting)\b/i.test(lead);
    // "becomes the customer from 1 May 2027": a person starts then, not the contract.
    if (/\b(?:customer|client|buyer|party|owner|contact|manager)\s+(?:from|as (?:of|from)|on)\s*$/i.test(lead)) return;
    if (OTHER_PERIOD.test(lead) || RELATIVE.test(lead.slice(i === 0 ? 0 : (all[i - 1] as ValueMatch).end))) return;
    const next = all[i + 1];
    const to = /^\s*(?:,|and)?\s*(?:to|through|until|[-\u2013\u2014])\s*(?:and including\s*)?$/i;
    if (rule === "start") {
      const line = START_LINE.exec(lead);
      const opens = next !== undefined && RANGE_LEAD.test(lead) && to.test(c.text.slice(m.end, next.start));
      if (line !== null || opens) {
        out.push(shift(c, line === null ? (RANGE_LEAD.exec(lead)?.index ?? m.start) : lead.length - lead.trimStart().length, m));
        return;
      }
      const bare = START_BARE.exec(lead);
      if (bare !== null) out.push(shift(c, bare.index, m));
      if (bare !== null || (subject === null && !span)) return;
      const verb = START.exec(lead) ?? (/\b(?:amendment|addendum|change|notice|cancellation|termination|increase)\b/i.test(lead) ? null : /\b(?:takes?\s+effect|comes?\s+into\s+(?:force|effect)|goes\s+live)\s+(?:on|from|as\s+of)\s*$/i.exec(lead));
      if (verb !== null) out.push(shift(c, verb.index, m));
      return;
    }
    const after = lead.slice(i === 0 ? 0 : (all[i - 1] as ValueMatch).end);
    const verb = END.exec(after);
    const first = c.text.slice(0, i > 0 ? (all[i - 1] as ValueMatch).start : 0);
    const range = i > 0 && (START.test(first) || RANGE_LEAD.test(first)) && to.test(after);
    const pair = i > 0 && START_BARE.test(first) && END_BARE.test(after);
    if (pair) out.push(shift(c, all[i - 1]?.end ?? 0, m));
    if (pair || (subject === null && !span && !range)) return;
    if ((verb !== null && END_LINK.test(after)) || range) out.push(shift(c, lead.length - after.length + (verb?.index ?? 0), m));
  });
  return out;
}

/** "This agreement is for two years", "We are signing up for 12 months": the whole clause says it and nothing follows. */
const IS_FOR = /^\W*(?:\d[\d.]*\s+)?(?:(?:this|the|our|your)\s+)?(?:agreement|contract|order(?:\s+form)?|subscription|licen[cs]e|deal|plan)\s+(?:(?:is|will\s+be|shall\s+be)\s+(?:(?:fixed|valid|signed|agreed|made|concluded)\s+)?)for\s+(?:an?\s+(?:fixed\s+|initial\s+)?(?:term|period)\s+of\s+)?$/i;
const SIGNS_UP = /\b(?:sign(?:s|ed|ing)?\s+up|subscrib(?:es?|ing)|commit(?:s|ting)?)\s+(?:to\s+(?:the|this|our)\s+[\w-]+\s+)?for\s+(?:an?\s+(?:fixed\s+|initial\s+)?(?:term|period)\s+of\s+)?$/i;
const ENDS_THERE = /^\s*(?:$|,|\(|(?:from|starting|beginning|commencing|with)\b)/i;

/** "Service period 1 May 2025 to 30 April 2027 (24 months)": the length in brackets after the contract's own dates. */
const OWN_PERIOD = /^\W*(?:\d[\d.]*\s+)?(?:the\s+)?(?:(?:initial|service|subscription|contract|licen[cs]e|agreement|order)\s+)?(?:term|period)\b[^;()]{0,120}$/i;
const IN_BRACKETS = /\(\s*(?:(?:i\.e\.|=|that\s+is|or)\s*)?$/i;

function term(c: Clause): ValueMatch[] {
  return findDuration(c.text).flatMap((m) => {
    // "unless terminated earlier in accordance with clause 12," says nothing about the length.
    const lead = c.text.slice(0, m.start).replace(/,?\s*unless\s+(?:earlier\s+)?terminated[^,]*,/i, " ");
    const after = c.text.slice(m.end);
    if (OTHER_PERIOD.test(lead) || /\b(?:additional|successive|further|subsequent|renew\w*|each|every|notice|prior|first|unless|waiv\w*|free|no charge|suspend\w*|paused|holiday|trial|pilot)\b/i.test(lead)) return [];
    const bracket = IN_BRACKETS.exec(lead);
    if (bracket !== null && /^\s*\)/.test(after) && OWN_PERIOD.test(lead.slice(0, bracket.index)) && findDates(lead).length === 2) return [shift(c, m.start, m)];
    const before = /\b(?:(?:an?|the)\s+)?(?:initial|subscription|fixed|committed|full|whole|entire)\s+(?:term\s+of\s+)?$/i.test(lead) && (/\bterm\s+of\s+$/i.test(lead) || /^\s*(?:initial |subscription )?(?:term|period|subscription)\b/i.test(after));
    const length = SUBJECT.test(lead) && /\b(?:continues?|remains? in (?:full force and )?effect|runs?|lasts?|is|has a term|for)\b[^.;]{0,40}\b(?:for|of)\s+(?:an?\s+)?(?:(?:initial |fixed )?(?:term|period) of\s+)?$/i.test(lead) && /\b(?:term|continu\w*|remain\w*|runs?|lasts?|period)\b/i.test(lead);
    const opens = /^\W*$/.test(lead) && /^\s*(?:initial |subscription )?term\b/i.test(after);
    const plain = SUBJECT.test(lead) && (/\blasts?\s+$/i.test(lead) || (/\bfor\s+$/i.test(lead) && /^\s+(?:from|beginning|starting|commencing)\b/i.test(after)));
    const named = /\bfor\s+an?\s+$/i.test(lead) && /^\s*(?:subscription|term|contract)\b/i.test(after);
    const simple = (IS_FOR.test(lead) || SIGNS_UP.test(lead)) && ENDS_THERE.test(after);
    const commits = /\bcommit(?:s|ted|ting)?\s+to\s+an?\s+$/i.test(lead) && /^\s*(?:initial\s+|minimum\s+)?(?:term|contract|subscription|agreement|period)\b/i.test(after);
    return before || length || opens || plain || named || simple || commits ? [shift(c, m.start, m)] : [];
  });
}

/** "One invoice a year", "a single bill for every quarter": how often, not all at once. */
const ONE_EACH = (unit: string): string => String.raw`(?:one|a single) (?:invoice|bill|payment|instal?lment) (?:a|per|each|every|in (?:each|every|a)|for (?:each|every|a)) (?:(?:contract|subscription|calendar|licen[cs]e|service) )?${unit}`;
/** "All the months of a contract year are put on one invoice". */
const YEAR_ON_ONE = String.raw`months (?:of|in) (?:a|each|every|the) (?:\w+ )?year\b[^.;]{0,60}\b(?:on|in) (?:one|a single) (?:invoice|bill)|(?:one|a single) (?:invoice|bill)\b[^.;]{0,40}\bmonths (?:of|in) (?:a|each|every|the) (?:\w+ )?year`;
const CADENCE: [string, RegExp][] = [
  ["semi-annually", /\b(?:semi-?\s?annual(?:ly)?|every (?:six|6) months|every half[- ]year|twice (?:a|per|each|every|in each) (?:(?:contract|subscription|calendar|licen[cs]e|service) )?year|half-?yearly|(?:each|per) half(?:[- ]year)?|two (?:equal )?(?:half-?yearly )?instal?lments\b[^.;]{0,80}\b(?:year|annum|annual))\b/i],
  ["annually", new RegExp(String.raw`\b(?:${ONE_EACH("year")}|${YEAR_ON_ONE}|annual(?:ly)?|yearly|once (?:a|per|each|every|in each|in every) (?:(?:contract|subscription|calendar|licen[cs]e|service) )?year|each (?:(?:contract|subscription|calendar|licen[cs]e|service) )?year|every (?:year|twelve months|12 months)|each (?:January|February|March|April|May|June|July|August|September|October|November|December))\b`, "i")],
  ["quarterly", new RegExp(String.raw`\b(?:${ONE_EACH("quarter")}|quarterly|each (?:calendar )?quarter|every (?:quarter|three months|3 months))\b`, "i")],
  ["monthly", new RegExp(String.raw`\b(?:${ONE_EACH("month")}|monthly|each (?:calendar )?month|every month)\b`, "i")],
  ["by milestone", /\bmilestones?\b|\b(?:in|by) stages\b|\d+\s?(?:%|per ?cent)\s+(?:up)?on\b[^.]{3,120}?\d+\s?(?:%|per ?cent)\s+(?:up)?on\b/i],
  ["upfront", /\b(?:up-?\s?front|in full (?:in advance|(?:up)?on|at|before)(?! (?:the |its )?due date)|(?:(?:in|as) )?(?:one|a single) (?:lump sum|amount|payment|sum|instal?lment|invoice)|once,? (?:and )?for the (?:whole|full|entire) (?:term|duration|contract)|for the (?:whole|full|entire|complete) (?:(?:initial|contract|subscription) )?(?:term|duration|period),? in advance|on (?:signature|signing|execution)|upon (?:signature|signing|execution))\b/i],
];
const INVOICED = /\b(?:invoic(?:e|es|ed|ing)|bill(?:ed|s|ing)?|payable|paid|prepaid|charged|collect(?:ed)?|taken)\b/i;
const NOT_BILLING = /\b(?:interest|rebates?|refund\w*|bonus(?:es)?|commissions?|compare[sd]?|late|overdue|overages?|excess|usage above|report\w*|implementation|one[- ]time|expenses|support ticket|audit\w*|review\w*|maintenance)\b/i;
/** Words that price the thing rather than say when it is billed: "per month", "Annual fee". Blanked, so positions hold. */
const PRICE_WORDS = /(?<!\b(?:(?:invoice|bill|instal?ment|payment)s?|once|twice|months\s+(?:of|in))\s)(?:\b(?:per|a)\s+|(?<=\d\s)each\s+|\/\s*)(?:annum|year|yr|quarter|month|mo)\b|\b(?:annual|yearly|quarterly|monthly)(?=\s+(?:[a-z]+\s+)?(?:fees?|subscription|charges?|price|amount|commitment|total|rate|remuneration|consideration|sum|cost|value|entitlement|allowance)\b)/gi;

const SPAN = String.raw`(?:calendar\s+|billing\s+|contract\s+|service\s+|subscription\s+|fee\s+)?(?:months?|quarters?|half-?years?|halves|half|years?|periods?|terms?|cycles?|(?:six|three|twelve|6|3|12)\s+months)`;
const EACH = String.raw`(?:the|each|every|that|a|this|any|its|their|those|these)`;
/** "for the month ahead", "for the quarter just gone": what the invoice covers, the surest sign. */
const COVERS_NEXT = new RegExp(String.raw`\b(?:for|covering)\s+(?:the\s+|each\s+)?(?:${SPAN}\s+(?:ahead|to\s+come|to\s+follow|then\s+(?:beginning|starting)|(?:that\s+is\s+)?(?:about\s+to|just)\s+(?:begin\w*|start\w*)|(?:that|which)\s+(?:follows?|lies?\s+ahead)|it\s+opens)|(?:coming|next|following|upcoming|forthcoming)\s+${SPAN})\b`, "i");
const COVERS_PAST = new RegExp(String.raw`\b(?:for|covering)\s+(?:the\s+|each\s+)?(?:${SPAN}\s+(?:just\s+(?:gone|ended|finished|closed|past|completed)|(?:that\s+)?(?:has\s+)?(?:just\s+)?(?:gone|ended|passed|finished|closed)|before|past|behind)|(?:previous|preceding|prior|past|last)\s+${SPAN})\b`, "i");
const AHEAD = new RegExp(String.raw`\bin\s+advance\b|\b(?:ahead|in\s+front)\s+of\s+${EACH}\s+(?:\w+\s+)?${SPAN}|\b(?:before|prior\s+to)\s+(?:the\s+(?:start|beginning)\s+of\s+)?${EACH}\s+(?:new\s+|relevant\s+)?${SPAN}(?!\s+(?:ends?|closes?|is\s+(?:over|out)|finishes))|\b(?:at|on|from)\s+(?:the\s+)?(?:very\s+)?(?:start|beginning|outset|opening|commencement)\s+of\s+${EACH}\s+(?:\w+\s+)?${SPAN}|\b(?:on\s+)?(?:the\s+)?(?:first|1st)\s+(?:business\s+|working\s+|calendar\s+)?day\s+of\s+(?:${EACH}\s+)?(?:new\s+|relevant\s+)?${SPAN}|\bas\s+${EACH}\s+(?:new\s+)?${SPAN}\s+(?:begins|starts|opens)\b|\bbeforehand\b|\bwhen\s+${EACH}\s+(?:\w+\s+)?${SPAN}\s+(?:begins|starts|opens)\b`, "i");
const BEHIND = new RegExp(String.raw`\bin\s+arrears?\b|\b(?:once|when|as\s+soon\s+as)\s+${EACH}\s+(?:\w+\s+)?${SPAN}\s+(?:(?:it['\u2019]s\s+for|it\s+covers|concerned|in\s+question)\s+)?(?:(?:is|are|has|have)\s+)?(?:been\s+)?(?:done|over|finished|finishes|complete[ds]?|closed|closes|ended|ends|up|out|behind|passed|elapsed|run|gone)\b|\bafter\s+${EACH}\s+(?:\w+\s+)?${SPAN}(?:\s+(?:(?:it['\u2019]s\s+for|it\s+covers|concerned|in\s+question)\s+)?(?:(?:is|are|has|have)\s+)?(?:been\s+)?(?:done|over|finished|finishes|complete[ds]?|closed|closes|ended|ends|up|out|behind|passed|elapsed|run|gone))?\b|\b(?:at|after|following|on|upon)\s+(?:the\s+)?(?:very\s+)?(?:end|close|conclusion|completion|expiry|last\s+(?:business\s+|working\s+|calendar\s+)?day)\s+of\s+${EACH}\s+(?:\w+\s+)?${SPAN}|\b(?:at|after)\s+(?:month|quarter|year)-end\b|\bafter\s+the\s+(?:event|fact)\b|\b(?:retrospectively|afterwards)\b`, "i");
/** A payment period counted from a month's end ("30 days after the end of the month") says nothing about timing. */
const COUNTED = /\b(?:days?|weeks?|\d+\)?\s+months?)\s+$/i;

interface Timing { when: "advance" | "arrears"; start: number; end: number }
/** In advance or in arrears, however it is put. Null when nothing says, or when the words pull both ways. */
export function timingIn(text: string): Timing | null {
  const at = (re: RegExp, when: Timing["when"]): Timing | null => {
    const m = re.exec(text);
    return m === null || COUNTED.test(text.slice(0, m.index)) ? null : { when, start: m.index, end: m.index + m[0].trimEnd().length };
  };
  const covers = [at(COVERS_NEXT, "advance"), at(COVERS_PAST, "arrears")].filter((t) => t !== null);
  if (covers.length > 0) return covers.length === 1 ? (covers[0] as Timing) : null;
  const says = [at(AHEAD, "advance"), at(BEHIND, "arrears")].filter((t) => t !== null);
  return says.length === 1 ? (says[0] as Timing) : null;
}

/** The cadence and timing in a phrase: "Annually in advance" -> "annually in advance". */
export function billingIn(raw: string): ValueMatch | null {
  // "changes from annually in advance to quarterly in advance": what it is now.
  const change = /\bfrom\b([^.;]{3,60}?)\bto\b/i.exec(raw);
  if (change !== null && billingIn(change[1] ?? "") !== null) {
    const at = change.index + change[0].length;
    const now = billingIn(raw.slice(at));
    if (now !== null) return { ...now, start: now.start + at, end: now.end + at };
  }
  // "quarterly in advance, not annually": the second one is what it is not.
  const not = /,\s*(?:and\s+)?not\s+(?:annually|yearly|quarterly|monthly|semi-annually)(?:\s+in\s+(?:advance|arrears))?/i.exec(raw);
  if (not !== null) return billingIn(raw.slice(0, not.index));
  const text = raw.replace(PRICE_WORDS, (w) => " ".repeat(w.length));
  const hits = CADENCE.flatMap(([name, re]) => {
    const m = re.exec(text);
    return m === null ? [] : [{ name, start: m.index, end: m.index + m[0].length }];
  }).filter((h, _i, all) => !all.some((o) => o !== h && o.start <= h.start && h.end <= o.end && o.end - o.start > h.end - h.start));
  const timing = timingIn(raw);
  // "two equal instalments, the first at the start of each Contract Year": twice a year, not once.
  const twice = hits.some((h) => h.name === "semi-annually");
  const cadence = hits.filter((h) => h.name !== "upfront" && !(twice && h.name === "annually"));
  // "Invoiced at the start of the quarter" says how often as well as when.
  const named = timing === null || cadence.length > 0 ? null : /\b(?:the|each|every|that)\s+(?:calendar\s+)?(month|quarter)\b/i.exec(text.slice(timing.start, timing.end));
  const best = cadence[0] ?? (named === null || timing === null ? hits[0] : { name: /month/i.test(named[1] ?? "") ? "monthly" : "quarterly", start: timing.start, end: timing.end });
  // "not billed annually", "no longer invoiced monthly": what it says is not so.
  if (best !== undefined && /\b(?:not|never|no longer)\s+(?:\w+\s+){0,3}$/i.test(raw.slice(0, best.start))) return null;
  if (best === undefined || new Set(cadence.map((h) => h.name)).size > 1) return null;
  const upfront = hits.find((h) => h.name === "upfront");
  const when = timing !== null ? ` in ${timing.when}` : upfront !== undefined && best.name !== "upfront" && best.name !== "by milestone" ? " in advance" : "";
  const value = `${best.name}${when}`;
  const ends = [best.end, ...(timing === null ? [] : [timing.end])];
  const starts = [best.start, ...(timing === null ? [] : [timing.start])];
  return { start: Math.min(...starts), end: Math.max(...ends), value, display: value };
}

/** "Fees paid", "what you have paid", "whatever you paid": money that came in earlier, not how this order is billed. */
const PAID_BEFORE = /\b(?:(?:fees?|amounts?|sums?|price|total|spend|anything|everything|what(?:ever)?)\s+(?:(?:that|which)\s+)?(?:(?:was|were|has\s+been|have\s+been)\s+)?(?:(?:you|we|they|it|(?:the\s+)?(?:customer|client|buyer|subscriber))\s+)?(?:(?:has|have|had)\s+)?(?:already\s+|actually\s+)?|(?:you|they|we|customer|client|buyer)\s+(?:(?:has|have|had)\s+)(?:already\s+)?|(?<=\b(?:invoices|bills)\s)(?:you|they|we)\s+(?:have\s+)?)paid\b(?!\s+(?:\w+ly\b|up|in\s+(?:advance|arrears?|full|stages|\d|one|two|three|four|equal)|once|twice|each|every|per|on|at|before|when|after|as|by|for|from|to|the\s+first|within)\b)/gi;
/** The price moves, or the parties look at something: "goes up once a year by 4%", "every year the price is raised". */
const PRICE_MOVES = /\b(?:prices?|pricing|fees?|charges?|rates?|subscription|it)\b[^.;:]{0,40}?\b(?:go(?:es)?\s+up|rises?|raised|increase[sd]?|climbs?|adjusted|indexed|uplifted)\b|\b(?:meet|look)\b[^.;]{0,40}\b(?:at|to)\b|\d\s*(?:%|per\s?cent)\s+(?:on\s+top\s+of|above|over|more\s+than)\b/i;
/** One invoice for what: the whole term or price. "One invoice" alone says nothing about how often. */
const ONE_LONE = /^(?:in |as )?(?:one|a single) (?:lump sum|amount|payment|sum|instal?lment|invoice)$/i;
const FOR_ALL = /\b(?:whole|entire|full|total|complete|all|term|duration|signature|signing|execution|up-?\s?front|lump|in\s+advance|effective\s+date|start\s+date|commencement)\b/i;

function billing(c: Clause): ValueMatch[] {
  const verb = INVOICED.exec(c.text.replace(PAID_BEFORE, (w) => " ".repeat(w.length)));
  // "was paid for in full in 2024" is history, not how this order bills.
  // "5% less for each year paid up front" is what paying early earns, not how this order is billed.
  if (/\bfor (?:each|every|any) (?:year|quarter|month)s? (?:that is )?(?:pre)?paid\b/i.test(c.text)) return [];
  if (verb === null || /\bcancel\w*\b[^.;]{0,120}\balready paid\b/i.test(c.text) || /\b(?:was|were|has been|have been)\s+(?:already\s+)?(?:paid|invoiced|billed)\b/i.test(c.text)) return [];
  // "Invoiced annually in advance, and the fee rises by 3% each year": only the half that bills is read.
  const raised = (t: string): string => t.replace(/\b(?:invoices?|bills?)\b[^.;]*?\braised\b/gi, (w) => " ".repeat(w.length));
  if (PRICE_MOVES.test(raised(c.text))) {
    let from = 0;
    for (const part of c.text.split(/(?<=,\s)|(?=\band\b)/i)) {
      const here = { from: c.from + from, to: c.from + from + part.length, text: part };
      from += part.length;
      if (!PRICE_MOVES.test(raised(part)) && INVOICED.test(part.replace(PAID_BEFORE, " ")) && billingIn(part) !== null) return billing(here);
    }
    return [];
  }
  const found = billingIn(c.text);
  if (found === null || (found.value !== "by milestone" && NOT_BILLING.test(c.text))) return [];
  if (found.value.startsWith("upfront") && ONE_LONE.test(c.text.slice(found.start, found.end).trim()) && (!FOR_ALL.test(c.text) || /\b(?:travel|costs|expenses|project|set-?up)\b/i.test(c.text))) return [];
  // "Payable in each Contract Year": which year's money it is, not how often the invoice comes.
  if (/^(?:annually|quarterly|monthly)$/.test(found.value) && /(?<!\b(?:invoices?|bills?|invoiced|billed)\s+)\b(?:in|for|of|during|over)\s+$/i.test(c.text.slice(0, found.start)) && /^(?:each|every)\b/i.test(c.text.slice(found.start))) return [];
  return [{ ...found, start: c.from + Math.min(verb.index, found.start), end: c.from + Math.max(verb.index + verb[0].length, found.end) }];
}

/** "One invoice a year. It comes at the start of the year": the next sentence about the same invoice gives the timing. */
const SAME_INVOICE = /^\s*(?:\d[\d.]*\s+)?(?:it|they|this|these|each|(?:the|that|this|each|every)\s+(?:invoice|bill)s?)\s+(?:(?:is|are|will\s+be|shall\s+be|will|shall|always|then)\s+)*(?:comes?|arrives?|sent|issued|raised|goes\s+out|go\s+out|made\s+out|covers?|reaches)\b/i;
function billingWithNext(c: Clause, next: Clause | undefined): ValueMatch[] {
  const read = billing(c);
  const one = read[0];
  if (one === undefined || next === undefined || !/^(?:annually|semi-annually|quarterly|monthly)$/.test(String(one.value)) || !SAME_INVOICE.test(next.text)) return read;
  const timing = timingIn(next.text);
  if (timing === null) return read;
  const value = `${one.value} in ${timing.when}`;
  return [{ ...one, end: next.from + timing.end, value, display: value }];
}

function fee(c: Clause, per: "year" | "month"): ValueMatch[] {
  // "Last year's price was $13,800 a year", "under which Customer paid $24,000 a year": what an earlier deal cost.
  if (/\b(?:(?:was|were|used to be)\s+(?:only\s+)?[$€£]|paid\s+(?:[A-Z]{3}\s*)?[$€£]|(?:prior|previous|old|last year['\u2019]s|expiring)\s+(?:\w+\s+){0,2}(?:agreement|order|contract|price|plan|fee|deal|rate))/i.test(c.text)) return [];
  return findMoney(c.text).flatMap((m) => {
    const after = c.text.slice(m.end);
    const lead = c.text.slice(0, m.start);
    const unit = m.unit === `per ${per}` || (m.unit === undefined && (per === "year" ? /^\s*(?:annually|yearly|per annum|p\.a\b|(?:for\s+)?(?:each|every)\s+(?:contract\s+|subscription\s+)?year)/i : /^\s*(?:monthly|each month|every month)/i).test(after));
    if (!unit || !FEE.test(c.text) || OTHER_FEE.test(c.text)) return [];
    const { unit: _unit, ...rest } = m;
    const subject = FEE.exec(lead);
    return [{ ...shift(c, subject?.index ?? m.start, rest), end: c.from + m.end + (m.unit === undefined ? (/^\s*(?:annually|yearly|per annum|p\.a|(?:each|every) (?:year|month)|monthly)/i.exec(after)?.[0].length ?? 0) : 0), display: m.display.replace(/ per (?:year|month)$/, "") }];
  });
}

const FREE = /\b(?:free(?: of charge)?|no charge|without charge|no cost|waived|no fees?)\b/i;
function free(c: Clause): ValueMatch[] {
  const one = /\bfirst month\b/i.exec(c.text);
  if (one !== null && FREE.test(c.text) && !/\btrial\b/i.test(c.text)) return [{ start: c.from + one.index, end: c.from + one.index + one[0].length, value: 1, display: "1 months", unit: "months" }];
  if (!FREE.test(c.text) || /\b(?:support|training|storage|upgrade|consult\w*|not free|trial|pilot)\b/i.test(c.text)) return [];
  return findDuration(c.text).flatMap((m) => {
    const lead = c.text.slice(0, m.start);
    const after = c.text.slice(m.end);
    // "Fixes are free for three months after launch", "storage free for up to two months": a service, not the fee.
    if (/\bup to\s*$/i.test(lead) || /^\s+(?:after|following|from)\s+(?:the\s+)?(?:launch|go-?live|delivery|handover|installation|completion|deployment)\b/i.test(after)) return [];
    const first = /\b(?:first|initial|opening|last|final)\s*$/i.test(lead) || /^[^.;]{0,60}\b(?:is|are)\s+(?:\w+\s+)?(?:free|at no charge|no charge|waived)\b/i.test(after);
    const direct = /^\s*(?:(?:are|is|of)\s+)?(?:free|at no charge|no charge)\b/i.test(after) || /\bfree(?: of charge)?\s+for\s+(?:the\s+)?$/i.test(lead) || /\b(?:waived?|waives?)\b[^.;]{0,40}\bfor\s+(?:the\s+)?$/i.test(lead);
    return first || direct ? [{ ...shift(c, m.start, m) }] : [];
  });
}

/** Words that a term keeps going for another period unless someone stops it, or that it needs a new agreement. */
const GOES_ON = /\b(?:shall|will|is|are|be)\b[^.;]{0,30}\b(?:renew(?:s|ed)?|extend(?:ed|s)?|continue|roll(?:s|ed)? (?:over|on)|carry on)\b|\b(?:renews|extends|rolls (?:over|on)|continues|carr(?:y|ies) on)\b/i;
const AGAIN = /\b(?:additional|successive|further|subsequent|consecutive|another|one-year|like|same|equal|every month|each month|every year|each year|monthly|from year to year|by (?:one|a) (?:further )?year|by (?:twelve|12) months|indefinitely|at a time|until either|year-to-year|month-to-month)\b/i;
const AGREED = /\b(?:mutual\w*|both parties|parties (?:sign|agree)|signed order|signed by|written agreement|new order|separate order|renewal order|by agreement|upon agreement|customer(?:'s)? (?:written )?(?:election|request)|at (?:its|customer's) option)\b/i;
const OPTION = /\b(?:may|option to|right to)\s+(?:extend|renew)\s+(?:the\s+|this\s+)?(?:initial\s+)?(?:term|contract|agreement|order|subscription)\b/i;
const LAPSES = /\b(?:term|order(?: form)?|agreement|subscription|contract|licen[cs]es?)\b[^.;]{0,60}\b(?:do|does|will|shall)\s+not\s+(?:automatically\s+)?renew\b|\b(?:terminate|expire|end)s?\s+automatically\b(?![^.;]*\bunless\b)/i;
const NEEDED = /\b(?:any|each) (?:renewal|extension)(?: of [^.;]{0,30})? (?:requires?|is subject to|must|shall require|will require)\b|\bonly\b|\bexpires? (?:automatically )?at the end\b|\bunless renewed by\b|\bends? at the (?:close|end)\b|\brenewal will require\b/i;
/** Staying on after the end renews nothing: conduct or use, a refusal, and the term, not a guarantee or an earlier order. */
const STAYING_ON = (() => {
  const doing = String.raw`(?:conduct|acts?|actions?|behaviou?r|course\s+of\s+dealing|performance|acceptance|(?:continued|further|later|subsequent|ongoing)\s+(?:use|access|service|supply|performance|payment)|(?:go(?:ing)?\s+on|carry(?:ing)?\s+on|keep(?:ing)?|continu(?:e|ing)\s+(?:to|the))\s+(?:us(?:e|ing)|pay(?:ing)?))`;
  const again = String.raw`(?:(?:an?|any|the|tacit|implied|automatic)\s+){0,2}(?:renewal|extension|prolongation|renewing|extending|prolonging)\b(?!\s+of\s+(?!(?:the|this|its|any)\s+(?:(?!earlier|previous|prior|original|old|former)\w+\s+)?(?:term|order|contract|agreement|subscription|period)))`;
  const read = String.raw`(?:(?:construed|read|taken|treated|regarded|deemed|understood|interpreted|seen|considered)\s+(?:as|to\s+be)|amounts?\s+to|constitutes?|counts?\s+as|(?:is|be|mean|means))`;
  return new RegExp(String.raw`\b(?:no|nothing|neither)\b[^.;]{0,80}?\b(?:${doing}|do(?:es|ne)?\b)[^.;]{0,120}?\b${read}\s+${again}|\b${doing}[^.;]{0,120}?\b(?:not|never)\s+(?:be\s+)?${read}\s+${again}|\b${doing}[^.;]{0,120}?\bis\s+(?:not|never|no)\s+${again}`, "i");
})();
/** "The term expires on ...", said outright. "After the term ends, ..." only says when the rest of the sentence applies. */
const ITS_END = /\b(?:term|order(?:\s+form)?|contract|agreement|subscription|licen[cs]e|it)\s+(?:(?:shall|will|simply|just|then|automatically)\s+)*(?:expires?|lapses?|ends?|terminates?|runs?\s+out|comes?\s+to\s+an\s+end)\b(?!\s+date)/i;
const WHEN_OVER = /\b(?:after|once|when|whenever|if|where|upon|until|as\s+soon\s+as|before)\b[^,;]*/gi;
function renewal(c: Clause, before = ""): ValueMatch[] {
  const nothing = /\b(?:nothing|none of (?:this|it|the \w+))\s+(?:here\s+)?(?:will\s+)?(?:automatically\s+)?(?:renews?|rolls? over|extends?|continues?|carr(?:y|ies) on)\b/i.exec(c.text);
  // "Nothing the Client holds under Order Form OF-9 carries on alongside this order": the earlier paper, not a renewal.
  const beside = /\b(?:alongside|beside|next to|in parallel)\b/i.test(c.text);
  if (nothing !== null && beside) return [];
  if (nothing !== null) return [{ start: c.from + nothing.index, end: c.from + nothing.index + nothing[0].length, value: "no", display: "no" }];
  // "Any renewal clause in the general terms is not to be applied": whatever it says, this order does not renew by it.
  const unused = /\b(?:renewal|extension)\s+(?:clause|provision|term)s?\b[^.;]{0,80}\b(?:not|never)\s+(?:to\s+be\s+|be\s+)?appl(?:y|ied|icable)\b/i.exec(c.text);
  if (unused !== null) return [{ start: c.from + unused.index, end: c.from + unused.index + unused[0].length, value: "no", display: "no" }];
  // "The term lapses, and no conduct is to be read as a renewal". Without the end beside it, the clause only says what
  // happens to somebody who stays on, and the order may renew by its own terms.
  const taken = STAYING_ON.exec(c.text) ?? /\b(?:continued|further|later|subsequent|ongoing)\s+(?:use|access)\b[^.;]{0,80}?\b(?:does|do|shall|will)\s+not\s+(?:renew|extend|prolong)\b/i.exec(c.text);
  if (taken !== null && !ITS_END.test(`${before}; ${c.text.replace(taken[0], " ")}`.replace(WHEN_OVER, " "))) return [];
  if (taken !== null) return [{ start: c.from + taken.index, end: c.from + taken.index + taken[0].length, value: "no", display: "no" }];
  // "Failing that, a new period of 12 months follows": the next period comes unless somebody acts.
  const next = /\b(?:failing (?:that|which|this)|otherwise|if not|in default of (?:that|which)),?\s+(?:a|another|the)\s+(?:new|further|next|fresh)\s+(?:period|term)\b[^.;]{0,40}\b(?:follows?|begins?|starts?|runs?)\b/i.exec(c.text);
  if (next !== null) return [{ start: c.from + next.index, end: c.from + next.index + next[0].length, value: "yes", display: "yes" }];
  // "If you would like to carry on, we will send a proposal": a wish to renew is not a renewal.
  if (/\b(?:would like|wish(?:es)?|wants?|intends?|prefers?|hopes?)\s+to\s+(?:\w+\s+){0,2}(?:renew|extend|continue|carry on|roll over)\b/i.test(c.text) && !/\b(?:not|n['\u2019]t|unless|against)\b[^.;]{0,30}\b(?:wish|want|intend)/i.test(c.text)) return [];
  const about = /\b(?:term|period|it|we|plan|order(?: form)?|agreement|subscriptions?|contract|licen[cs]es?|renewal)\b/i.test(c.text) && !/\b(?:support plan|insurance|certificate|domain)\b/i.test(c.text);
  if (!about || !/\b(?:renew\w*|exten[ds]\w*|continues?|roll(?:s|ed)? (?:over|on)|carr(?:y|ies) on|evergreen|terminates? automatically|expires? automatically)\b/i.test(c.text)) return [];
  const yes = GOES_ON.exec(c.text);
  const span = (m: RegExpExecArray, value: boolean): ValueMatch => ({ start: c.from + m.index, end: c.from + m.index + m[0].length, value: value ? "yes" : "no", display: value ? "yes" : "no" });
  const agreed = AGREED.exec(c.text);
  const needed = NEEDED.exec(c.text);
  if (agreed !== null && needed !== null) return [{ ...span(needed, false), end: c.from + Math.max(needed.index + needed[0].length, agreed.index + agreed[0].length), start: c.from + Math.min(needed.index, agreed.index) }];
  // "It will not extend or renew except by written agreement signed by both parties."
  const refused = /\b(?:will|shall|does|do|is|are)\s*(?:not|n['\u2019]t)\s+(?:\w+\s+){0,3}?(?:renew\w*|extend\w*|continue|roll (?:over|on))\b[^.;]{0,60}\b(?:except|unless|without|other than|save)\b/i.exec(c.text);
  if (refused !== null && agreed !== null) return [span(refused, false)];
  // "It shall lapse at the end of the Term and shall not renew". With a condition after it ("shall not renew if a party
  // gives notice") the sentence says that it otherwise does.
  const never = /\b(?:will|shall|does|do|is|are|may|can)(?:\s+not|n['\u2019]t|not)\s+(?:be\s+)?(?:automatically\s+|itself\s+)?(?:renew(?:ed)?|roll(?:ed)? over)\b(?![^.;]{0,120}\b(?:if|where|when|once|should|in case|in the event|after|following)\b)/i.exec(c.text);
  if (never !== null && (yes === null || (yes.index < never.index + never[0].length && never.index < yes.index + yes[0].length))) return [span(never, false)];
  const lapses = LAPSES.exec(c.text) ?? (yes === null ? OPTION.exec(c.text) : null);
  if (lapses !== null) return [span(lapses, false)];
  // "No subscription renews by itself": the subject carries the negation.
  const subject = yes === null ? "" : (c.text.slice(0, yes.index).split(/[:;]/).pop() ?? "").replace(/\bno\s+(?:fewer|less|later|more|earlier|longer)\b/gi, " ");
  if (beside && /\bnothing\b/i.test(subject)) return [];
  if (yes !== null && /\b(?:no|neither|none|nothing|never)\b[^,]*$/i.test(subject)) return [span(yes, false)];
  if (yes === null || agreed !== null || /\b(?:not|never)\b/i.test(yes[0])) return [];
  // "renews unless cancelled" needs no word for another period; "extended" does.
  const again = AGAIN.test(c.text) || /\brenew/i.test(yes[0]);
  return again && (/\bunless\b|\bsave (?:where|that|if)\b|\buntil ended\b|\band either (?:side|party) (?:can|may)\b|\bautomatic\w*\b|\b(?:by itself|on its own|of its own accord|without (?:any )?(?:further|separate) (?:action|notice|order|signature|agreement))\b|\buntil (?:either|you|cancel\w*|terminat\w*)\b|\bwithout (?:any |prior |further )?notice\b|\bfailing which\b|\botherwise\b|\bif\s+(?:nobody|no\s+one|neither\s+(?:party|side|of\s+us)|(?:you|we|they)\s+(?:do\s+not|don[\u2019']t))\b[^,;.]{0,50}\b(?:cancel|terminat|object|notice|stop)/i).test(c.text) ? [span(yes, true)] : [];
}

const UNUSED = /\b(?:unused|unspent|unconsumed|undrawn|left ?over|unutili[sz]ed|(?:not|n['\u2019]t)\s+(?:been\s+)?(?:used|consumed|drawn|spent|taken)|remain(?:s|ing)?\s+(?:unused|unspent|unconsumed))\b/i;
const BALANCE = /\b(?:credits?|balances?|entitlements?|allowances?|commitments?|usage|units?|hours|volumes?|budgets?|quotas?|days|capacity|minutes|calls|quantit\w+|portion|amounts?)\b/i;
const CARRIES = /\b(?:carr(?:y|ies|ied)\s+(?:over|forward|into)|roll(?:s|ed)?\s+(?:over|forward|into)|added?\s+to\s+(?:the|your|its|that|those)\b[^.;]{0,40}\b(?:next|following|subsequent|succeeding)|(?:moves?|transferred|pass(?:es)?)\s+(?:in)?to\s+the\s+(?:next|following|subsequent|succeeding)|(?:available|usable|used)\s+in\s+the\s+(?:next|following|subsequent|succeeding))\b/i;
const LOST = /\b(?:laps(?:e|es|ed)|forfeit(?:s|ed)?|expires?|(?:is|are|be)\s+(?:lost|gone)|extinguished|no\s+(?:refund|credit|carry[- ]?over|rollover))\b/i;
/** Does what was not used carry into the next period? Both the balance and what happens to it must be in the sentence. */
function rollover(c: Clause): ValueMatch[] {
  const loses = /\buse[- ]it[- ]or[- ]lose[- ]it\b/i.exec(c.text);
  const at = (m: RegExpExecArray, value: boolean): ValueMatch[] => [{ start: c.from + m.index, end: c.from + m.index + m[0].length, value: value ? "yes" : "no", display: value ? "yes" : "no" }];
  if (loses !== null) return at(loses, false);
  if (!UNUSED.test(c.text) || !BALANCE.test(c.text.replace(/\b(?:meeting|board|committee)\s+minutes\b|\bminutes\s+of\b/gi, " "))) return [];
  const on = CARRIES.exec(c.text);
  const lost = LOST.exec(c.text);
  const before = on === null ? "" : c.text.slice(0, on.index).replace(UNUSED, " ");
  if (on !== null && (/(?:\b(?:not|never|nor|cannot|without)|n['\u2019]t)\s+(?:\w+\s+){0,3}$/i.test(before) || /^\W*(?:\d[\d.]*\s+)?(?:no|none|neither|nothing)\b/i.test(before))) return at(on, false);
  if (on !== null && lost !== null) return [];
  if (on !== null) return at(on, true);
  return lost === null || /\b(?:not|never)\s+(?:\w+\s+)?$/i.test(c.text.slice(0, lost.index)) ? [] : at(lost, false);
}

/** "so $690,000 all in", "$40,000 for the whole term": the amount is called the whole. */
function total(c: Clause): ValueMatch[] {
  if (/\b(?:liabilit\w*|insur\w*|budget\w*|damages|penalt\w*|discount\w*|credits?|per\s+(?:user|seat|unit))\b/i.test(c.text)) return [];
  // "The total price for the three years is $72,000"; "for the first year" is a part.
  const whole = /\btotal\s+(?:price|cost|fees?|charges?|amount|sum)\s+(?:payable\s+|due\s+)?(?:for|over|across)\s+(?!(?:the\s+)?(?:first|second|third|last|each|every|next)\b)(?:the\s+|all\s+)?(?:[\w-]+\s+){0,2}(?:years?|months|term|contract|period|agreement)\s*(?:is|are|will\s+be|comes\s+to|:|=)\s*$/i;
  return findMoney(c.text).filter((m) => m.unit === undefined && (whole.test(c.text.slice(0, m.start)) || /^\s*(?:,\s*)?(?:all[- ]in\b|in\s+total\b|altogether\b|in\s+all\b|(?:for|over|across)\s+the\s+(?:whole|full|entire)\s+(?:\w+\s+)?(?:term|period|contract)\b)/i.test(c.text.slice(m.end)))).map((m) => shift(c, m.start, m));
}

/** The prices of this order, at the head of the clause: "our subscription fees", not "fuel prices" or "the error rate". */
const OWN_PRICE = String.raw`(?:^|[,:]\s*|\b(?:and|that|then|at\s+renewal|on\s+renewal|year)\s+)\W*(?:\d[\d.]*\s+)?(?:(?:the|our|your|all|these|this|its|any)\s+)*(?:(?:annual|yearly|monthly|quarterly|subscription|list|standard|normal|regular|usual|platform|software|service|licen[cs]e|renewal|contract|recurring|unit|total|agreed|current)\s+){0,2}(?:prices?|pricing|fees?|charges?|rates?|tariffs?|subscription)`;
const REDUCED = new RegExp(String.raw`${OWN_PRICE}\s+(?:is|are|has\s+been|have\s+been|will\s+be|shall\s+be)\s+(?:reduced|lowered|cut|discounted|marked\s+down)\s+by\s+$`, "i");
const OFF_PRICE = /^\s*off\s+(?:(?:the|our|your|all|of)\s+)*(?:(?:list|standard|normal|usual|regular|catalogue|published|full|annual|monthly|subscription|licen[cs]e|platform)\s+){0,2}(?:prices?|pricing|fees?|rates?|charges|tariffs?)\b/i;
const NO_PRICE = /\b(?:late|interest|overdue|error|failure|tax|exchange|unless|if|when|once|employees|staff|students|members|visitors)\b/i;
function discount(c: Clause): ValueMatch[] {
  return findPercent(c.text).filter((m) => {
    const lead = c.text.slice(0, m.start);
    return !NO_PRICE.test(c.text) && !/\bup\s+to\s*$/i.test(lead) && (REDUCED.test(lead) || OFF_PRICE.test(c.text.slice(m.end)));
  }).map((m) => shift(c, m.start, m));
}

const RISES = String.raw`\s+(?:(?:will|shall|can|may|could|is|are|to)\s+)?(?:(?:automatically|then|only)\s+)?(?:be\s+)?(?:increases?|increased|raised|rises?|goes\s+up|go\s+up|climbs?|steps?\s+up)`;
const RISES_BY = new RegExp(String.raw`${OWN_PRICE}${RISES}\s+(?:by\s+)?$`, "i");
const YEARLY = /^\s*(?:(?:on|at|from|in)\s+)?(?:(?:each|every|per|an?)\s+(?:contract\s+|subscription\s+|following\s+|subsequent\s+)?(?:year|annum|anniversary|renewal)|annually|yearly|year\s+on\s+year)\b/i;
const MOST = /\b(?:up\s+to|at\s+most|max\w*|cap\w*|no\s+more\s+than|not|never|exceed\w*|may|can|could|if|unless)\b|n['\u2019]t\b/i;
/** "Fees increase by 3% every year", "a 2% annual price increase": a rise that comes, not the most it may be. */
function increase(c: Clause): ValueMatch[] {
  return findPercent(c.text).filter((m) => {
    const lead = c.text.slice(0, m.start);
    const after = c.text.slice(m.end);
    if (MOST.test(lead) || /^\s*(?:at\s+most|max\w*)/i.test(after)) return false;
    if (RISES_BY.test(lead)) return YEARLY.test(after);
    return /\b(?:there\s+(?:is|will\s+be)|includes?|with|apply|plus)\s+an?\s+(?:fixed\s+)?$/i.test(lead) && /^\s*(?:annual|yearly)\s+(?:(?:price|fee|subscription)\s+)?(?:increase|uplift|rise|escalator)\s*(?:$|,|in\b|on\b|from\b|to\b|each\b)/i.test(after);
  }).map((m) => shift(c, m.start, m));
}

const NOT_ABOVE = new RegExp(String.raw`(?:\b(?:not|never)|n['\u2019]t)\s+(?:\w+\s+){0,2}?(?:raise|increase|put\s+up|put|lift|rise|go\s+up|be\s+(?:raised|increased))\s+(?:(?:the|our|your|its|any|up)\s+)*(?:(?:annual|subscription|renewal|contract|monthly)\s+)?(?:(?:prices?|pricing|fees?|charges?|rates?|subscription)\s+)?(?:up\s+)?by\s+(?:more|greater|higher)\s+than\s+$`, "i");
const AT_MOST = new RegExp(String.raw`${OWN_PRICE}${RISES}\s+(?:by\s+)?(?:an?\s+maximum\s+of|at\s+most|up\s+to|no\s+more\s+than|not\s+more\s+than)\s+$`, "i");
/** The fees of one term held against those of the term before: "shall not exceed the prior fees by more than 4%". */
const NEXT_TERM = /\b(?:renewal|renewed|following|subsequent|succeeding|next|new|later|each|any)\s+(?:(?:contract|subscription|renewal)\s+)?(?:terms?|periods?|years?|fees?|prices?|charges?)\b|\b(?:on|at|upon)\s+renewal\b/i;
const TERM_BEFORE = /\b(?:prior|previous|preceding|expiring|last|current|then[- ]current|ending|existing)\s+(?:(?:contract|subscription|renewal)\s+)?(?:terms?|periods?|years?|fees?|prices?|charges?)\b|\b(?:term|period|year)\s+(?:immediately\s+)?(?:before|preceding|just\s+ended)\b/i;
const NEVER = /\b(?:not|never|no\s+(?:event|case|circumstances?)|cannot|neither)\b|n['\u2019]t\b/i;
const ABOVE = /^\s*(?:above|over|higher\s+than|greater\s+than|in\s+excess\s+of|more\s+than)\b/i;
function capOverTermBefore(lead: string, after: string): boolean {
  const all = `${lead} ${after}`;
  if (!/\b(?:prices?|pricing|fees?|charges?|subscription)\b/i.test(lead) || !NEXT_TERM.test(all) || !TERM_BEFORE.test(all) || /\b(?:usage|overages?|consumption|travel|estimates?|liabilit\w*|interest|late)\b/i.test(all)) return false;
  if (NEVER.test(lead) && (/\b(?:exceed|(?:be\s+)?(?:higher|greater|more|above))\b.*\bby\s+(?:more\s+than|over|greater\s+than)\s+$/i.test(lead) || (/\bmore\s+than\s+$/i.test(lead) && ABOVE.test(after)))) return true;
  return (/\b(?:at\s+(?:the\s+)?most|no\s+more\s+than|not\s+more\s+than|a\s+maximum\s+of|up\s+to)\s+$/i.test(lead) && ABOVE.test(after)) || /\bexceed\b.*\bby\s+(?:no\s+more\s+than|not\s+more\s+than|at\s+most|a\s+maximum\s+of)\s+$/i.test(lead);
}
/** "We will not raise your price by more than 5%", "the price can go up by a maximum of 4%". */
function increaseCap(c: Clause): ValueMatch[] {
  return findPercent(c.text).filter((m) => {
    const lead = c.text.slice(0, m.start);
    return capOverTermBefore(lead.replace(/\s+/g, " "), c.text.slice(m.end)) || AT_MOST.test(lead) || (NOT_ABOVE.test(lead) && /\b(?:(?:your|our|the|all|its|subscription|renewal|annual|contract)\s+(?:prices?|pricing|fees?|charges?|rates?|subscription)|^\W*(?:prices?|pricing|fees?|charges?|rates?))\b/i.test(lead) && !/\b(?:error|failure|response|tax|exchange|churn)\s+rates?\b/i.test(lead));
  }).map((m) => shift(c, m.start, m));
}

export function sentenceValues(text: string, rule: SentenceRule, order?: DateOrder): ValueMatch[] {
  return clauses(text).flatMap((c, i, all) => {
    switch (rule) {
      case "start":
      case "end":
        return dates(c, rule, order);
      case "term":
        return term(c);
      case "annual_fee":
        return fee(c, "year");
      case "monthly_fee":
        return fee(c, "month");
      case "billing":
        return billingWithNext(c, all[i + 1]);
      case "free_period":
        return free(c);
      case "renewal":
        return renewal(c, text[c.from - 1] === ";" ? all[i - 1]?.text : "");
      case "rollover":
        return rollover(c);
      case "total":
        return total(c);
      case "discount":
        return discount(c);
      case "increase":
        return increase(c);
      case "increase_cap":
        return increaseCap(c);
    }
  });
}
