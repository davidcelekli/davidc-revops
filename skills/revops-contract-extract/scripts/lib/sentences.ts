/**
 * Values stated in a sentence rather than after a label: "the initial term begins on March 1, 2027 and ends on ...",
 * "$60,000 per year", "invoiced quarterly in advance", "the first three months are free of charge". Each rule needs
 * its subject and its wording in the same clause; a pilot, a quote or a support period never gives the contract's
 * dates. Pure.
 */
import type { DateOrder, ValueMatch } from "./values.ts";
import { findDates, findDuration, findMoney } from "./values.ts";

export type SentenceRule = "start" | "end" | "term" | "annual_fee" | "monthly_fee" | "billing" | "free_period" | "renewal";
export const SENTENCE_RULES: SentenceRule[] = ["start", "end", "term", "annual_fee", "monthly_fee", "billing", "free_period", "renewal"];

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

interface Clause { from: number; to: number; text: string }

function clauses(text: string): Clause[] {
  const out: Clause[] = [];
  let from = 0;
  for (const m of text.matchAll(/[.;!?](?=\s|$)|\n\n|\n(?=(?:[-*\u2022]|\d{1,2}[.)]|\([a-z]\))\s|[*_]{0,2}[A-Z][\w /&-]{1,40}:[*_]{0,2}\s|[^\n]{1,200} \| )/g)) {
    const at = m.index ?? 0;
    if (m[0] === "." && /\b(?:no|e\.g|i\.e|inc|ltd|co|corp|art|sec|approx)$/i.test(text.slice(Math.max(0, at - 6), at))) continue;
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
  all.forEach((m, i) => {
    const lead = c.text.slice(0, m.start);
    const subject = SUBJECT.exec(lead);
    // "for the period from 1 March 2027 to 28 February 2029" needs no other subject.
    const span = /\bperiod\s+(?:from|of|beginning|commencing|starting)\b/i.test(lead);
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
      const verb = START.exec(lead);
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

function term(c: Clause): ValueMatch[] {
  return findDuration(c.text).flatMap((m) => {
    // "unless terminated earlier in accordance with clause 12," says nothing about the length.
    const lead = c.text.slice(0, m.start).replace(/,?\s*unless\s+(?:earlier\s+)?terminated[^,]*,/i, " ");
    const after = c.text.slice(m.end);
    if (OTHER_PERIOD.test(lead) || /\b(?:additional|successive|further|subsequent|renew\w*|each|every|notice|prior|first|unless)\b/i.test(lead)) return [];
    const before = /\b(?:(?:an?|the)\s+)?(?:initial|subscription|fixed|committed|full|whole|entire)\s+(?:term\s+of\s+)?$/i.test(lead) && (/\bterm\s+of\s+$/i.test(lead) || /^\s*(?:initial |subscription )?(?:term|period|subscription)\b/i.test(after));
    const length = SUBJECT.test(lead) && /\b(?:continues?|remains? in (?:full force and )?effect|runs?|lasts?|is|has a term|for)\b[^.;]{0,40}\b(?:for|of)\s+(?:an?\s+)?(?:(?:initial |fixed )?(?:term|period) of\s+)?$/i.test(lead) && /\b(?:term|continu\w*|remain\w*|runs?|lasts?|period)\b/i.test(lead);
    const opens = /^\W*$/.test(lead) && /^\s*(?:initial |subscription )?term\b/i.test(after);
    const plain = SUBJECT.test(lead) && (/\blasts?\s+$/i.test(lead) || (/\bfor\s+$/i.test(lead) && /^\s+(?:from|beginning|starting|commencing)\b/i.test(after)));
    const named = /\bfor\s+an?\s+$/i.test(lead) && /^\s*(?:subscription|term|contract)\b/i.test(after);
    return before || length || opens || plain || named ? [shift(c, m.start, m)] : [];
  });
}

const CADENCE: [string, RegExp][] = [
  ["semi-annually", /\b(?:semi-?\s?annual(?:ly)?|every six months|twice (?:a|per) year|half-?yearly)\b/i],
  ["annually", /\b(?:annual(?:ly)?|yearly|once (?:a|per) year|each year|every (?:year|twelve months|12 months)|each (?:January|February|March|April|May|June|July|August|September|October|November|December))\b/i],
  ["quarterly", /\b(?:quarterly|each (?:calendar )?quarter|every (?:quarter|three months|3 months))\b/i],
  ["monthly", /\b(?:monthly|each (?:calendar )?month|every month)\b/i],
  ["by milestone", /\bmilestones?\b|\d+\s?%\s+(?:up)?on\b[^.;]{3,80}\d+\s?%\s+(?:up)?on\b/i],
  ["upfront", /\b(?:up-?\s?front|in full|one lump sum|on (?:signature|signing|execution)|upon (?:signature|signing|execution))\b/i],
];
const INVOICED = /\b(?:invoic(?:e|es|ed|ing)|bill(?:ed|s|ing)?|payable|paid|prepaid|charged|collect(?:ed)?|taken)\b/i;
const NOT_BILLING = /\b(?:interest|late|overdue|overages?|excess|usage above|report\w*|implementation|one[- ]time|expenses|support ticket|audit\w*|review\w*|maintenance)\b/i;
/** Words that price the thing rather than say when it is billed: "per month", "Annual fee". Blanked, so positions hold. */
const PRICE_WORDS = /(?<!\b(?:(?:invoice|bill|instal?ment|payment)s?|once|twice)\s)(?:\b(?:per|a)\s+|(?<=\d\s)each\s+|\/\s*)(?:annum|year|yr|quarter|month|mo)\b|\b(?:annual|yearly|quarterly|monthly)(?=\s+(?:[a-z]+\s+)?(?:fees?|subscription|charges?|price|amount|commitment|total|rate)\b)/gi;

const SPAN = String.raw`(?:calendar\s+|billing\s+|contract\s+|service\s+|subscription\s+|fee\s+)?(?:months?|quarters?|half-?years?|halves|half|years?|periods?|terms?|cycles?|(?:six|three|twelve|6|3|12)\s+months)`;
const EACH = String.raw`(?:the|each|every|that|a|this|any|its|their|those|these)`;
/** "for the month ahead", "for the quarter just gone": what the invoice covers, the surest sign. */
const COVERS_NEXT = new RegExp(String.raw`\b(?:for|covering)\s+(?:the\s+|each\s+)?(?:${SPAN}\s+(?:ahead|to\s+come|to\s+follow|then\s+(?:beginning|starting)|(?:that\s+is\s+)?(?:about\s+to|just)\s+(?:begin\w*|start\w*)|it\s+opens)|(?:coming|next|following|upcoming|forthcoming)\s+${SPAN})\b`, "i");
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
  const text = raw.replace(PRICE_WORDS, (w) => " ".repeat(w.length));
  const hits = CADENCE.flatMap(([name, re]) => {
    const m = re.exec(text);
    return m === null ? [] : [{ name, start: m.index, end: m.index + m[0].length }];
  }).filter((h, _i, all) => !all.some((o) => o !== h && o.start <= h.start && h.end <= o.end && o.end - o.start > h.end - h.start));
  const timing = timingIn(raw);
  const cadence = hits.filter((h) => h.name !== "upfront");
  // "Invoiced at the start of the quarter" says how often as well as when.
  const named = timing === null || cadence.length > 0 ? null : /\b(?:the|each|every|that)\s+(?:calendar\s+)?(month|quarter)\b/i.exec(text.slice(timing.start, timing.end));
  const best = cadence[0] ?? (named === null || timing === null ? hits[0] : { name: /month/i.test(named[1] ?? "") ? "monthly" : "quarterly", start: timing.start, end: timing.end });
  if (best === undefined || new Set(cadence.map((h) => h.name)).size > 1) return null;
  const upfront = hits.find((h) => h.name === "upfront");
  const when = timing !== null ? ` in ${timing.when}` : upfront !== undefined && best.name !== "upfront" ? " in advance" : "";
  const value = `${best.name}${when}`;
  const ends = [best.end, ...(timing === null ? [] : [timing.end])];
  const starts = [best.start, ...(timing === null ? [] : [timing.start])];
  return { start: Math.min(...starts), end: Math.max(...ends), value, display: value };
}

function billing(c: Clause): ValueMatch[] {
  const verb = INVOICED.exec(c.text);
  // "was paid for in full in 2024" is history, not how this order bills.
  if (verb === null || /\bcancel\w*\b[^.;]{0,120}\balready paid\b/i.test(c.text) || /\b(?:was|were|has been|have been)\s+(?:already\s+)?(?:paid|invoiced|billed)\b/i.test(c.text)) return [];
  const found = billingIn(c.text);
  if (found === null || (found.value !== "by milestone" && NOT_BILLING.test(c.text))) return [];
  return [{ ...found, start: c.from + Math.min(verb.index, found.start), end: c.from + Math.max(verb.index + verb[0].length, found.end) }];
}

function fee(c: Clause, per: "year" | "month"): ValueMatch[] {
  // "Last year's price was $13,800 a year", "under which Customer paid $24,000 a year": what an earlier deal cost.
  if (/\b(?:(?:was|were|used to be)\s+(?:only\s+)?[$€£]|paid\s+(?:[A-Z]{3}\s*)?[$€£]|(?:prior|previous|old|last year['\u2019]s|expiring)\s+(?:\w+\s+){0,2}(?:agreement|order|contract|price|plan|fee|deal|rate))/i.test(c.text)) return [];
  return findMoney(c.text).flatMap((m) => {
    const after = c.text.slice(m.end);
    const lead = c.text.slice(0, m.start);
    const unit = m.unit === `per ${per}` || (m.unit === undefined && (per === "year" ? /^\s*(?:annually|yearly|per annum|p\.a\b|each year|every year)/i : /^\s*(?:monthly|each month|every month)/i).test(after));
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
  if (!FREE.test(c.text) || /\b(?:support|training|storage|upgrade|consult\w*|not free|trial)\b/i.test(c.text)) return [];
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
const AGAIN = /\b(?:additional|successive|further|subsequent|consecutive|another|one-year|like|same|equal|every month|each month|every year|each year|monthly|from year to year|by one year|by (?:twelve|12) months|indefinitely|at a time|until either|year-to-year|month-to-month)\b/i;
const AGREED = /\b(?:mutual\w*|both parties|parties (?:sign|agree)|signed order|signed by|written agreement|new order|separate order|renewal order|by agreement|upon agreement|customer(?:'s)? (?:written )?(?:election|request)|at (?:its|customer's) option)\b/i;
const OPTION = /\b(?:may|option to|right to)\s+(?:extend|renew)\s+(?:the\s+|this\s+)?(?:initial\s+)?(?:term|contract|agreement|order|subscription)\b/i;
const LAPSES = /\b(?:term|order(?: form)?|agreement|subscription|contract|licen[cs]es?)\b[^.;]{0,60}\b(?:do|does|will|shall)\s+not\s+(?:automatically\s+)?renew\b|\b(?:terminate|expire|end)s?\s+automatically\b(?![^.;]*\bunless\b)/i;
const NEEDED = /\b(?:any|each) (?:renewal|extension)(?: of [^.;]{0,30})? (?:requires?|is subject to|must|shall require|will require)\b|\bonly\b|\bexpires? (?:automatically )?at the end\b|\bunless renewed by\b|\bends? at the (?:close|end)\b|\brenewal will require\b/i;
function renewal(c: Clause): ValueMatch[] {
  const nothing = /\b(?:nothing|none of (?:this|it|the \w+))\s+(?:here\s+)?(?:will\s+)?(?:automatically\s+)?(?:renews?|rolls? over|extends?)\b/i.exec(c.text);
  if (nothing !== null) return [{ start: c.from + nothing.index, end: c.from + nothing.index + nothing[0].length, value: "no", display: "no" }];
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
  const lapses = LAPSES.exec(c.text) ?? (yes === null ? OPTION.exec(c.text) : null);
  if (lapses !== null) return [span(lapses, false)];
  if (yes === null || agreed !== null || /\b(?:not|never)\b/i.test(yes[0])) return [];
  // "renews unless cancelled" needs no word for another period; "extended" does.
  const again = AGAIN.test(c.text) || /\brenew/i.test(yes[0]);
  return again && (/\bunless\b|\bsave (?:where|that|if)\b|\buntil ended\b|\band either (?:side|party) (?:can|may)\b|\bautomatic\w*\b|\buntil (?:either|you|cancel\w*|terminat\w*)\b|\bfailing which\b|\botherwise\b/i).test(c.text) ? [span(yes, true)] : [];
}

export function sentenceValues(text: string, rule: SentenceRule, order?: DateOrder): ValueMatch[] {
  return clauses(text).flatMap((c) => {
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
        return billing(c);
      case "free_period":
        return free(c);
      case "renewal":
        return renewal(c);
    }
  });
}
