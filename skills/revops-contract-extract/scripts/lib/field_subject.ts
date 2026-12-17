/**
 * Does a sentence that holds a value speak of the claimed field? The words nearest to the value decide: "the monthly fee
 * is $4,000" states no annual fee, "kept confidential for 36 months" no term. verify_claims.ts asks this after the
 * extractor's own guards, for every type. It can only refuse: a field is confirmed by a word for it, never by the lack of
 * another. Pure.
 */
import type { FieldSpec } from "./fields.ts";
import { findAllLoose } from "./loose.ts";

interface Subject {
  /** Words for the field. */
  own: RegExp;
  /** Words for another field with the same kind of value. The one nearest before the value wins. */
  rival?: RegExp;
  /** Words that give the clause to something else wherever they stand in it. */
  never?: RegExp;
}

const re = (source: string): RegExp => new RegExp(String.raw`(?<!\w)(?:${source})(?!\w)`, "gi");
const YEAR = String.raw`annual(?:ly|i[sz]ed)?|yearly|\barr\b|per\s+(?:contract\s+|subscription\s+)?year|per\s+annum|p\.\s?a\.|(?:a|each|every|one|any)\s+(?:contract\s+|subscription\s+|full\s+)?(?:year|twelve[- ]month)|(?:12|twelve)(?:\s*\(12\))?\s+months|year(?:['’]s)?\b`;
const MONTH = String.raw`month(?:ly|['’]?s)?|\bmrr\b|per\s+month|p\.?c\.?m\.?`;
const WHOLE = String.raw`total|tcv|whole|overall|altogether|in\s+all|all\s+in|all\s+told|aggregate|contract\s+(?:value|sum|price)|order\s+value|value\s+of\s+(?:this|the)|entire|everything|all\s+of\s+(?:it|this)|add(?:ed)?\s+up|(?:will|shall)\s+have\s+paid|full\s+(?:term|period)|(?:over|across|for|during)\s+the\s+(?:\w+\s+){0,3}(?:term|period)|grand|sum`;
const RAISE = String.raw`uplift|increas\w*|ris(?:e|es|ing)|rais\w*|go(?:es)?\s+up|higher|escalat\w*|adjust\w*|inflat\w*|renewal\s+pric\w*|above|step\w*\s+up|index\w*|climb\w*|plus|put\s+up`;
const CEILING = String.raw`(?:no|not|never|nor|n['’]t)\b[^.;]{0,80}?\b(?:more|greater|higher|above|over|beyond|exceed\w*|in\s+excess)|up\s+to|at\s+(?:the\s+)?most|max\w*|cap(?:ped|s)?|ceiling|limit\w*|within|may\s+(?:\w+\s+){0,3}?(?:rise|increase\w*|raise|be\s+(?:raised|increased))|highest|upper`;
const LATE = String.raw`interest|overdue|late\s+pay\w*|paid\s+late|unpaid|past\s+due|arrears\s+interest`;
const START = String.raw`start\w*|beg[iu]n\w*|commenc\w*|effective|go(?:es)?[- ]live|kick\w*\s+off|first\s+day|opens?|from|as\s+of|with\s+effect|takes?\s+effect|in\s+force`;
const END = String.raw`end(?:s|ed|ing)?|expir\w*|until|till|through|terminat\w*|last\s+day|clos\w*|run(?:s|ning)?\s+out|finish\w*|laps\w*|cease\w*|up\s+to|stops?|conclud\w*|complet\w*`;
const SIGNED = String.raw`sign\w*|dated?|order(?:ed)?|executed|made|placed|agreed|concluded|issued|entered\s+into|accepted`;
const OFFER = String.raw`(?:this\s+|the\s+|our\s+|an?\s+)?(?:offer|quot(?:e|ation)|proposal|bid|estimate)\b|pric(?:es?|ing)\s+(?:is|are)\s+(?:valid|held|good)|open\s+for\s+acceptance`;
const OTHER_LENGTH = String.raw`confidential\w*|secre\w*|disclos\w*|warrant\w*|guarantee\w*|surviv\w*|insur\w*|non-?compet\w*|non-?solicit\w*|retain\w*|retention|records|archiv\w*|backups?|suspend\w*|notice|pilot|trial|evaluation|payment\s+holiday|deliver\w*\s+within`;
const NEXT = String.raw`(?:renew\w*|roll(?:s|ed)?\s+(?:over|on)|extend(?:s|ed)?\s+(?:for|by)|prolong\w*|successive|further|additional|subsequent|another|(?:later|following)\s+(?:terms?|periods?)|each\s+(?:later|following))`;

const SUBJECTS: Record<string, Subject> = {
  customer_name: { own: re(String.raw`customers?|clients?|buyers?|purchasers?|subscribers?|licensees?|bill(?:ed)?\s+to|sold\s+to|order(?:ed)?\s+by|between|prepared\s+for|on\s+behalf\s+of|for\b|you\b|account\s+name|end\s+user`), rival: re(String.raw`suppliers?|vendors?|providers?|sellers?|licensors?|contractors?|resellers?|partners?|distributors?|prepared\s+by|account\s+manager|guarantor`) },
  order_date: { own: re(SIGNED), rival: re(String.raw`start\w*|beg[iu]n\w*|commenc\w*|end(?:s|ing)?|expir\w*|until|deliver\w*|due|renew\w*|go(?:es)?[- ]live`), never: re(String.raw`valid\s+until|expires?\s+on`) },
  start_date: { own: re(START), rival: re(`${END}|${SIGNED}|due|deliver\\w*|renew\\w*`), never: re(OFFER) },
  end_date: { own: re(END), rival: re(`${START}|${SIGNED}|due|deliver\\w*`), never: re(`${OFFER}|unless\\s+(?:\\w+\\s+){0,3}extended|if\\s+(?:\\w+\\s+){0,3}extended`) },
  renewal_date: { own: re(String.raw`renew\w*`) },
  term_length: { own: re(String.raw`terms?|periods?|duration|length|run(?:s|ning)?|lasts?|contract\w*|subscri\w*|licen[cs]\w*|commit\w*|in\s+force|order|agreement|remains?|continu\w*|engag\w*|for`), never: re(`${OTHER_LENGTH}|${NEXT}`) },
  list_price: { own: re(String.raw`list|standard\s+pric\w*|before\s+(?:any\s+|the\s+)?discount|undiscounted|gross|rack\s+rate`), rival: re(String.raw`net|after\s+(?:the\s+|any\s+)?discount|discounted|payable|final`) },
  net_price: { own: re(String.raw`net|after\s+(?:the\s+|any\s+)?(?:discount|reduction)|discounted|payable|final|you\s+pay`), rival: re(String.raw`list|gross|before\s+(?:any\s+|the\s+)?discount|standard\s+pric\w*`) },
  discount: { own: re(String.raw`discount\w*|reduc\w*|off\b|rebate|sav(?:e|es|ing|ings)|below|less\b|lower\w*|concession|cheaper|deduct\w*|knock\w*|cut`), never: re(`${LATE}|uptime|availab\\w*|service\\s+(?:credit|level)s?|early\\s+(?:payment|settlement)|prompt\\s+payment|volume\\s+may|(?:discount|reduction|rebate)s?\\s+(?:over|above|beyond|greater|larger|exceeding|of\\s+more)`) },
  arr: { own: re(YEAR), rival: re(`${MONTH}|total|tcv|one[- ]off|one[- ]time|quarter\\w*|set[- ]?up|implementation`), never: re(String.raw`liabilit\w*|liable|indemni\w*|damages|insur\w*|penalt\w*|budget\w*|expenses?|travel|spend(?:ing)?\s+limit|overage`) },
  monthly_fee: { own: re(MONTH), rival: re(`${YEAR}|total|tcv|one[- ]off|one[- ]time|quarter\\w*|set[- ]?up|implementation`), never: re(String.raw`liabilit\w*|liable|indemni\w*|damages|insur\w*|penalt\w*|budget\w*|expenses?|travel|overage`) },
  total_contract_value: { own: re(WHOLE), rival: re(`annual|yearly|arr|per\\s+(?:contract\\s+)?year|per\\s+annum|${MONTH}|list|one[- ]off|set[- ]?up`), never: re(String.raw`liabilit\w*|liable|indemni\w*|damages|insur\w*|penalt\w*|budget\w*`) },
  payment_terms: { own: re(String.raw`pa(?:y|ys|id|yable|yment|yments|ying)|due|invoic\w*|net\b|settle\w*|remit\w*|owed|falls?\s+due|credit\s+terms|bill\w*`), never: re(String.raw`(?:resellers?|partners?|distributors?|providers?|vendors?|suppliers?|sellers?)\s+(?:shall\s+|will\s+|must\s+)?(?:pa(?:y|ys)|refunds?|settles?|remits?)|credits?\s+(?:is|are)|refund\w*|reimburs\w*|disput\w*|breach|cure[ds]?|remed\w*|notice`) },
  billing_frequency: { own: re(String.raw`invoic\w*|bill(?:s|ed|ing)?|charg\w*|pa(?:y|ys|id|yable|yment|yments)|instal\w*|collect\w*|debit\w*|fees?|subscri\w*|due|prepa\w*|up\s?front`), never: re(String.raw`(?:travel|expenses?|out[- ]of[- ]pocket|training|consult\w*|professional\s+services|reports?|review\w*|audit\w*|support\s+hours)\b`) },
  notice_period: { own: re(String.raw`notice|notif\w*|non-?renewal|writ\w*|tell\w*|inform\w*|before|prior|cancel\w*|says?|let(?:s|ting)?\s+\w+\s+know|opt\w*\s+out|in\s+advance|ahead`), never: re(String.raw`breach\w*|cure[ds]?|remed\w*|suspen\w*|discontinu\w*|features?|convenience|audit\w*|inspect\w*|price\s+change|change\s+(?:of|in|to)\s+(?:the\s+)?(?:price|fee)s?|insolven\w*|maintenance|downtime|invoic\w*|overdue|(?:price|fee)\s+(?:increase|rise|change)|increas\w*\s+(?:the\s+|its\s+)?(?:price|fee)s?|subcontract\w*|force\s+majeure`) },
  price_uplift_cap: { own: re(CEILING), never: re(`${LATE}|(?:error|failure|response|defect|churn|attrition|tax|exchange|utili[sz]ation|absence)\\s+rates?|(?:volumes?|usage|seats?|headcount|numbers?)\\s+(?:may|can|shall|will)|uptime|availab\\w*|discount\\w*`) },
  price_escalator: { own: re(RAISE), never: re(`${LATE}|${CEILING}|uptime|availab\\w*|volume\\s+(?:will|shall)`) },
  usage_commitment: { own: re(String.raw`commit\w*|minimum|prepa\w*|guarantee\w*|at\s+least|credits?|floor|budget|in\s+advance|drawdown|no\s+less|not\s+less`), never: re(String.raw`(?:customer|client|buyer)(?:['’]s)\s+budget|(?:once|when|if|where)\b[^.;]{0,60}\b(?:pass\w*|reach\w*|exceed\w*|over|above)|without\s+(?:an?\s+|any\s+)?commitment|liabilit\w*|liable|insur\w*`) },
  overage_rate: { own: re(String.raw`overages?|above|excess|beyond|over\b|additional|extra|more\s+than|exceed\w*|on\s+top|further`), never: re(String.raw`within\s+(?:the|your|its|this)\s+(?:\w+\s+){0,2}(?:allowance|commitment|quota|limit|volume)|below\s+the\s+\w+`) },
  free_months: { own: re(String.raw`free|waiv\w*|no\s+(?:charge|fee|cost)|without\s+charge|complimentary|on\s+us|nothing|not\s+(?:be\s+)?(?:charged|billed|invoiced|payable)|at\s+our\s+expense|holiday`) },
};

const RENEWAL_TALK = /\b(?:renew\w*|non-?renewal|exten[ds]\w*|extension|expir\w*|roll\w*|carr(?:y|ies)\s+on|continu\w*|end\w*|anniversary|term|period|laps\w*|stop\w*|cancel\w*|terminat\w*|notice\s+period)\b/i;
const PRICES = /\b(?:pric\w*|fees?|charg\w*|rates?|subscription|uplift|cost\w*|renewal|increas\w*|amounts?|rent|adjust\w*|tariffs?|escalat\w*|sums?|remuneration|retainer)\b/i;
/** A yes/no phrase said of an extra, not of the order. */
export const EXTRA = /^\W*(?:(?:the|any|all|this|such|premium|optional|ssl|tls|web)\s+)*(?:support(?:\s+(?:plan|services?))?|maintenance|training|insurance|certificates?|domains?|add-?ons?|warrant(?:y|ies)|consulting|discounts?|hosting\s+add-?on)\b/i;

const PER = /^\W{0,3}(?:\(?\s*(?:excl|plus|ex)\w*\.?\s+\w+\)?\s*)?(?:(?:per|each|every|an?|\/|p\.)\s*(?:contract\s+|subscription\s+|calendar\s+)?(year|annum|a\.|yr|month|mo\b|m\b|quarter)|(annually|yearly|monthly|quarterly))/i;

function lastEnd(pattern: RegExp, text: string): number {
  let at = -1;
  for (const m of text.matchAll(pattern)) if (/^\W|^$/.test(text.slice((m.index ?? 0) - 1, m.index ?? 0)) || (m.index ?? 0) === 0) at = (m.index ?? 0) + m[0].length;
  return at;
}
function firstStart(pattern: RegExp, text: string): number {
  for (const m of text.matchAll(pattern)) if ((m.index ?? 0) === 0 || /\W/.test(text[(m.index ?? 0) - 1] ?? " ")) return m.index ?? 0;
  return Number.POSITIVE_INFINITY;
}

/** The clause opens with something beside the subscription: its delivery, its invoices, an extra. */
const BESIDE = /^\W*(?:(?:the|any|all|first|this|these|such|each|our|your|its|of)\s+)*(?:[\w-]+\s+)?(?:deliver(?:y|ies)|training|onboarding|installation|invoices?|payments?|credits?|overages?|excess(?:\s+usage)?|travel|expenses|hardware|maintenance|warrant(?:y|ies)|price\s+lists?)\b/i;

const RANGE_AFTER = /^\s*(?:through|to|until|till|up\s+to|[-\u2013\u2014])\s*(?:and\s+including\s+)?(?:\d{1,4}\b|(?:January|February|March|April|May|June|July|August|September|October|November|December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sept?|Oct|Nov|Dec)\b)/i;
const OWN_PERIOD = /^\W*(?:\d[\d.]*\s+)?(?:the\s+)?(?:(?:initial|service|subscription|contract|licen[cs]e|agreement|order)\s+)?(?:term|period)\s*(?::|from|is|runs)?\s*$/i;

/** Where the value stands: the sentence around it, and what names it from outside (a row label, a column heading, a title). */
export interface Place { before: string; after: string; /** Nearest first. */ names: string[]; table: boolean }

const CHARGE = /\b(?:charges?|fees?|prices?|costs?|pays?|payable|remuneration|consideration|rent|retainer)\b/i;
const PERIODS: Record<string, string> = { arr: "that it is charged every year", monthly_fee: "that it is charged every month", total_contract_value: "that it is the total for the whole contract" };
/** "$31,000 is the charge": the sentence calls the amount a charge and does not say for how long. What it proves, and what it leaves open. */
export function chargeOnly(spec: FieldSpec, place: Place): { confirmed: string; unconfirmed: string } | undefined {
  const open = PERIODS[spec.name];
  const text = `${place.before} ${place.after}`;
  if (open === undefined || place.table || !CHARGE.test(text) || /\b(?:liab\w*|insur\w*|damages|penalt\w*|budget\w*|deposit|refund\w*|late|overdue|one[- ](?:off|time)|set-?up|implementation|expenses?|travel)\b/i.test(text)) return undefined;
  return { confirmed: "the page calls the amount a charge or payment", unconfirmed: `${open}: the sentence does not say` };
}

/** Why the words around the value do not name the field, or undefined when they do. */
export function notAbout(spec: FieldSpec, place: Place): string | undefined {
  const before = place.before.replace(/\s+/g, " ");
  const after = place.after.replace(/\s+/g, " ");
  if (spec.type === "boolean") return EXTRA.test(before) ? "the sentence is about an extra, not the order" : undefined;
  if (spec.type === "clause") return undefined;
  const label = (text: string): boolean => (spec.labels ?? []).some((l) => findAllLoose(text, l.replace(/:$/, "")).length > 0);
  const subject = SUBJECTS[spec.name];
  const unnamed = `nothing in the sentence names ${spec.name.replace(/_/g, " ")}`;
  if (subject === undefined) return [before, after, ...place.names].some(label) ? undefined : unnamed;
  const other = (word: string): string => `the words next to the value speak of something else ("${word.trim()}")`;
  const verdict = (text: string): boolean | string | undefined => {
    const never = subject.never === undefined ? undefined : [...text.matchAll(subject.never)].find((m) => (m.index ?? 0) === 0 || /\W/.test(text[(m.index ?? 0) - 1] ?? " "));
    if (never !== undefined) return other(never[0]);
    const own = Math.max(lastEnd(subject.own, text), ...(spec.labels ?? []).flatMap((l) => findAllLoose(text, l.replace(/:$/, "")).map((h) => h.end)));
    const rival = subject.rival === undefined ? -1 : lastEnd(subject.rival, text);
    if (own < 0 && rival < 0) return undefined;
    return rival > own ? other(text.slice(Math.max(0, rival - 20), rival).replace(/^\S*\s/, "")) : true;
  };
  // "$4,000 per month", "($48,000 a year)": the unit right after an amount is nearer than any label.
  if (spec.name === "arr" || spec.name === "monthly_fee" || spec.name === "total_contract_value") {
    const unit = PER.exec(after);
    const word = (unit?.[1] ?? unit?.[2] ?? "").toLowerCase();
    if (word !== "" && !/\b(?:liab\w*|insur\w*|budget\w*|damages)\b/i.test(before)) {
      const yearly = /^(?:year|annum|a\.|yr|annually|yearly)/.test(word);
      if (spec.name === "arr" && yearly) return undefined;
      if (spec.name === "monthly_fee" && /^mo?/.test(word)) return undefined;
      if (!(spec.name === "arr" || spec.name === "monthly_fee") ? !/\b(?:total|tcv)\b/i.test(before) : true) return other(unit?.[0] ?? word);
    }
  }
  if (place.table) {
    for (const name of place.names) {
      const v = verdict(name);
      if (v === true) return undefined;
      if (typeof v === "string") return v;
    }
    return unnamed;
  }
  // The clause with the value: "...; ", ", and the", ", but" start another one.
  const clause = before.split(/;|,\s+(?:but|whereas|while|and\s+(?:the|this|its?|any))\b/).pop() ?? before;
  if ((spec.name === "start_date" || spec.name === "end_date" || spec.name === "billing_frequency") && BESIDE.test(clause) && !/\b(?:subscri\w*|fees?|order|agreement|terms?|period|licen[cs]\w*)\b/i.test(clause) && !/^\W*(?:the\s+|each\s+|all\s+|our\s+|your\s+)*(?:we\s+|first\s+)?(?:invoices?|payments?)\b/i.test(spec.name === "billing_frequency" ? clause : "")) return other(BESIDE.exec(clause)?.[0] ?? "");
  if (spec.name === "start_date" && /\b(?:from|on\s+and\s+from|starting|beginning)\s+(?:the\s+)?$/i.test(before)) return subject.never !== undefined && clause.search(subject.never) >= 0 ? other("offer") : undefined;
  if (spec.name === "end_date" && /\b(?:to|until|till|through|ending(?:\s+on)?)\s+(?:the\s+)?(?:and\s+including\s+)?$/i.test(before) ) return subject.never !== undefined && clause.search(subject.never) >= 0 ? other("offer") : undefined;
  const near = after.split(/[;]|,\s+(?:but|whereas|while|and)\b/)[0] ?? "";
  // "Service period 1 May 2025 through 30 April 2027": the first date starts the contract's own period and the second ends it.
  if ((spec.name === "start_date" || spec.name === "end_date") && RANGE_AFTER.test(near)) {
    if (spec.name === "end_date") return other("the first date of a range");
    if (OWN_PERIOD.test(clause)) return undefined;
  }
  // "The share is increased to 12 percent": raised to it, not by it.
  if (spec.name === "price_escalator" && /\b(?:increased?|raised?|rises?|lifted)\s+to\s+(?:an?\s+)?$/i.test(before)) return other("to");
  if (spec.name === "term_length" && /^\s*(?:after|following|from)\s+(?:the\s+|its\s+|any\s+)?(?:terminat\w+|expir\w+|disclosure|delivery|end\b)/i.test(near)) return other("after");
  if (spec.name === "customer_name") {
    const role = /^[^.;]{0,80}?\(\s*(?:hereinafter\s+)?(?:referred\s+to\s+as\s+)?(?:the\s+|an?\s+)?["“”']?\s*(\w+)/i.exec(near)?.[1];
    if (role !== undefined && /^(?:customer|client|buyer|purchaser|subscriber|licensee|you)$/i.test(role)) return undefined;
    if (role !== undefined && /^(?:supplier|vendor|provider|seller|licensor|contractor|we)$/i.test(role)) return other(role);
  }
  // "An adjustment by more than 7% is not permitted": the refusal stands after the value.
  if (spec.name === "price_uplift_cap" && /\b(?:more|greater|higher)\s+than\s*$|\b(?:above|beyond|over|exceed\w*)\s*$/i.test(before) && /\b(?:not\s+(?:be\s+)?(?:permitted|allowed|possible|accepted|valid)|excluded|prohibited|ruled\s+out|needs?\s+\w+\s+(?:consent|agreement))\b/i.test(near) && PRICES.test(before + after)) return undefined;
  let v = verdict(clause);
  if (v === undefined) v = verdict(before);
  if (v === true || v === undefined) {
    // What follows can take the value away ("30 days' written notice to terminate for breach") or name it.
    const never = subject.never === undefined ? undefined : firstStart(subject.never, near);
    if (never !== undefined && Number.isFinite(never) && (spec.type === "days" || never < 60) && spec.name !== "term_length" && spec.name !== "payment_terms" && spec.name !== "billing_frequency") return other(near.slice(never, never + 24).replace(/\s\S*$/, ""));
    if (v === undefined) {
      const own = Math.min(firstStart(subject.own, near), label(near) ? 0 : Number.POSITIVE_INFINITY);
      const rival = subject.rival === undefined ? Number.POSITIVE_INFINITY : firstStart(subject.rival, near);
      if (Number.isFinite(own) && own <= rival) v = true;
      else if (Number.isFinite(rival)) return other(near.slice(rival, rival + 20));
    }
  }
  if (v === undefined) for (const name of place.names) {
    v = verdict(name);
    if (v !== undefined) break;
  }
  if (typeof v === "string") return v;
  if (v === undefined) return unnamed;
  const around = `${place.names.join(" ")} ${before} ${after}`;
  if (spec.name === "notice_period" && !RENEWAL_TALK.test(around)) return "the notice in the sentence is not one that stops a renewal";
  if ((spec.name === "price_uplift_cap" || spec.name === "price_escalator") && !PRICES.test(around)) return unnamed;
  return undefined;
}
