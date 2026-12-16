/**
 * Does the sentence state a value, or only mention it? A value that is negated, asked for, turned down, struck out, left
 * unticked, tied to a condition or said of another paper is not a term of this order. fields.ts uses it to drop or lower a
 * match, verify_claims.ts to refuse a claim: both must judge a sentence the same way. Pure.
 */
import { agreedAfter, saidOfValue, sinceYes, turnedDown } from "./refusal.ts";
import { EARLIER_PAPER } from "./relations.ts";

export type Doubt = { kind: "refused" | "unsure"; why: string };
export type Asked = "yes_no" | "notice" | "payment_terms" | "rate" | "overage" | "text" | "other";

/** "No more than", "not later than", "shall not rise by more than": a bound, not a refusal. */
const BOUND = /(?:\b(?:not?|never|cannot|neither|nor)|n['’]t)\s+(?:[\w'’-]+\s+){0,10}?(?:(?:more|less|fewer|later|earlier|longer|shorter|higher|lower|greater|sooner)\s+than|exceed\w*|only|in\s+excess|under|over|above|below|beyond|until)\b/gi;
/** "Order Form No. Q-1" is a number, not a refusal. */
const NOT = /\b(?:no(?!\s*[.:#]|\s+\d)|not|never|neither|nor|cannot)\b|n['’]t\b/i;
const FALSE_THAT = /\b(?:not\s+the\s+case|untrue|incorrect|wrong|not\s+true|false)\s+(?:to\s+say\s+)?that\b/i;
const WHO = String.raw`(?:customer|client|buyer|provider|vendor|supplier|seller|we|you|they|parties|party)`;
const ASKED = String.raw`(?:['’]s)?\s+(?:had\s+|has\s+|have\s+|also\s+|first\s+|originally\s+|usually\s+|normally\s+|generally\s+)*(?:asks?(?:ed)?\s+(?:for|to)|request(?:s|ed)?|propos(?:es|ed|al)|suggest(?:s|ed|ion)|want(?:s|ed)|consider(?:s|ed)|discuss(?:es|ed)|reject(?:s|ed)|declin(?:es|ed)|refus(?:es|ed)|turned\s+down|hop(?:es|ed)|offered)\b`;
const ASKS = new RegExp(String.raw`\b${WHO}${ASKED}`, "i");
/** The same said of a party by its name. */
const NAMED_ASKS = new RegExp(String.raw`(?<![\w])\p{Lu}[\w&.-]+${ASKED}`, "u");
/** "The parties may agree net 60 later" agrees nothing; "unless the parties may agree otherwise" says nothing of the value. */
const MAY_AGREE = /\b(?:may|might|could|can)\s+(?:\w+\s+){0,2}?(?:agree|negotiate|discuss|consider)\b(?!\s+(?:otherwise|differently|in\s+writing\s+otherwise))/i;
/** "Most other clients pay ...": somebody else's terms. */
const OTHERS = /\b(?:similar|other|another|most|typical|average|comparable|existing)\s+(?:\w+\s+)?(?:customers?|clients?|buyers?|subscribers?|companies|businesses|organi[sz]ations)\s+(?:\w+\s+){0,2}?(?:pa(?:y|ys|id)|spen[dt]s?|gets?|receives?|has|have|commits?|buys?|sign(?:s|ed)?)\b/i;
/** "The provider's own payment terms with its data centre". */
const THEIR_OWN = /\b(?:vendor|provider|supplier|seller|licensor|reseller|partner|distributor)['’]s\s+own\b/i;
const USUALLY = /\b(?:usually|normally|typically|generally|ordinarily)\s+(?:offers?|charges?|bills?|gives?|grants?|asks?)\b/i;
/** "Our usual terms are net 30, but for this order ...": the rule, and then the exception that counts. */
const USUAL = /\b(?:usual|standard|normal|typical|default|general)\s+(?:\w+\s+)?(?:terms?|fees?|prices?|rates?|discounts?|periods?|notice|cap|uplift)\s+(?:is|are|of|would\s+be)\b/i;
const EXCEPTION = /\b(?:but|however|whereas|while|except)\b/i;
const NOT_HERE = /\b(?:does|do|did|shall|will|has|have|is|are)\s+(?:not\s+(?:apply|agree|accept|form|agreed|accepted|applicable)|no\s+(?:effect|application))\b|\bno\s+longer\s+appl/i;
const STRUCK = /\b(?:is|are|was|were|be|hereby)\s+(?:hereby\s+)?(?:struck(?:\s+(?:out|from))?|deleted|excluded|disapplied|removed|stricken|void|cancelled)\b|\b(?:has|have|of)\s+no\s+(?:further\s+)?(?:effect|force)\b|\b(?:shall|does|do|will)\s+not\s+apply\b/i;
const STRIKES = /\b(?:strikes?|deletes?|excludes?|removes?|disappl(?:y|ies)|waives?)\s+(?:the\s+|any\s+|section\s|clause\s)/i;
const IN_ITS_PLACE = /\b(?:replac|substitut|instead|insert)/i;
const IF_FIRST = /^\W*(?:[\d.]+\s+|\(\w\)\s+)?(?:only\s+)?(?:if|should|had|were|in\s+the\s+event|provided|once|whenever|as\s+soon\s+as)\b/i;
const IF_AFTER = /^[^.;]{0,80}?\b(?:if|provided\s+that|in\s+the\s+event|as\s+soon\s+as|once)\b/i;
/** "Refer a friend and get 1 month free", "Upgrade at any time for ...": an invitation. */
const INVITES = /^\W*(?:please\s+)?(?:refer|upgrade|switch|sign\s+up|subscribe|invite|bring|recommend|move|ask|contact|speak\s+(?:to|with)|talk\s+(?:to|with)|call)\b(?!-|\s*:|\s+(?:fees?|charges?|prices?|terms?|periods?|dates?|names?|cent(?:re|er)s?|options?|rights?|support|sales|persons?|details?|numbers?|orders?|seats?|managers?)\b)/i;
const CHOICE = /\b(?:(?:if|where|when)\s+(?:the\s+)?(?:customer|client|you|buyer)\s+(?:elects?|chooses?|ticks?|opts?|exercises?|selects?|switch(?:es)?)|exercises?\s+(?:the|its|an)\s+option|may\s+(?:\w+\s+)?(?:choose|elect|opt|switch|extend|renew|upgrade|downgrade|move|convert|prolong)|at\s+(?:its|your|customer['’]s)\s+option|switch\s+to|would\s+(?:have\s+)?(?:receiv|be|get|appl|pay|earn)\w*)\b/i;
/** "Our old terms were net 60", "spent $60,000 last year": how it was, unless the sentence goes on to change it. */
const PAST = /\b(?:was|were|used\s+to\s+be|had\s+been)\s+(?:\w+\s+){0,2}$/i;
const PAST_YEAR = /\blast\s+(?:year|quarter|term|season)\b|\bin\s+(?:the\s+)?(?:previous|past|prior)\s+(?:year|term|season)\b/i;
const THIS = /\b(?:this|these|present|hereby|herein|hereunder|new|now|renew\w*|instead|replac\w*|amend\w*|chang\w*|extend\w*|increas\w*|reduc\w*|revis\w*|becomes?|from\s+\S+\s+to)\b/i;

/** The sentence hangs on an event: "If Customer renews, ...", "... if Customer adds 100 seats". */
export function hangsOn(sentence: string): boolean {
  return IF_FIRST.test(sentence) || /\b(?:if|provided\s+that|in\s+the\s+event|as\s+soon\s+as|on\s+condition)\b/i.test(sentence);
}

/** The last option box before the value on its line is empty: "[ ] 36 months  [X] 12 months". */
function unticked(page: string, start: number): boolean {
  const line = page.slice(page.lastIndexOf("\n", start - 1) + 1, start + 1);
  const boxes = [...line.matchAll(/\[\s*([xX✓✔]?)\s*\]|([☐☑☒□■])|\(\s\)/g)];
  const last = boxes[boxes.length - 1];
  return last !== undefined && (last[1] ?? "") === "" && !/[☑☒■]/.test(last[2] ?? "");
}

/**
 * `saysNo`: the claim is that something does not happen, which a struck clause supports.
 * Why the value at `start`..`end` of `page` is not stated as a term, or undefined. `from`..`to` is its sentence. A refused
 * value is no value; an unsure one depends on something the reader has to look at.
 */
export function doubtAbout(page: string, from: number, to: number, start: number, end: number, asked: Asked, saysNo = false): Doubt | undefined {
  const sentence = page.slice(from, to).slice(0, 2000);
  // "At Customer's request, Payment Terms are changed": why it was done, not a wish.
  const before = page.slice(Math.max(from, start - 1200), start).replace(/\s+/g, " ").replace(/\b(?:at|on|upon|per|following|with|under)\s+(?:the\s+)?[\w&.-]+['’]s\s+(?:own\s+)?(?:request|proposal|suggestion|offer)\b/gi, " ");
  const after = page.slice(end, Math.min(to, end + 600)).replace(/\s+/g, " ");
  const clause = before.split(/[;:|]|,\s+(?:but|and|while)\b/).pop() ?? before;
  const next = page.slice(to, to + 120).replace(/\s+/g, " ").split(/[.!?](?:\s|$)/).find((t) => t.trim().length > 2) ?? "";
  if (unticked(page, start)) return { kind: "refused", why: "its box is not ticked" };
  // "Renewal of: Order Q-1 (expires 30 June 2026)": what stands in the bracket after a paper's number is that paper's.
  const bracket = /\(([^()]*)$/.exec(before);
  if (bracket !== null && EARLIER_PAPER.test(`${before.slice(0, bracket.index).trimEnd()} `) && /\d[\w-]*\s*$/.test(before.slice(0, bracket.index)) && /\b(?:expir|end|start|dated?|sign|from|until|term)\w*/i.test(bracket[1] ?? "")) return { kind: "refused", why: "it belongs to the earlier paper named before the bracket" };
  if (FALSE_THAT.test(before)) return { kind: "refused", why: "the sentence says it is not so" };
  if (!saysNo && /\b(?:notwithstanding|despite|contrary\s+to|regardless\s+of|rather\s+than|instead\s+of)\b[^,;.]*$/i.test(before)) return { kind: "refused", why: "the sentence sets it aside" };
  if (!saysNo && STRIKES.test(clause) && !IN_ITS_PLACE.test(sentence)) return { kind: "refused", why: "the sentence strikes the clause it stands in" };
  if (!saysNo && !IN_ITS_PLACE.test(before) && STRUCK.test(after.split(/[;]|,\s+(?:but|and|while)\b/)[0] ?? "")) return { kind: "refused", why: "the sentence strikes it" };
  if (/^\s*[(,–—-]*\s*(?:not\s+applicable|not\s+applied|n\/a)\b/i.test(after)) return { kind: "refused", why: "it is marked as not applicable" };
  if (USUAL.test(before) && (EXCEPTION.test(after) || /^\W*(?:but|however)\b/i.test(next)) && !EXCEPTION.test(before)) return { kind: "refused", why: "it is the usual term, and the sentence makes an exception" };
  if (asked !== "yes_no") {
    // "The Annual Fee is not $120,000". Yes/no clauses have their own reading of a negation.
    const bare = clause.replace(BOUND, " ").split(/,\s+/).pop() ?? "";
    if (asked !== "notice" ? NOT.test(bare) : /\b(?:not|never|no)\s+(?:\w+\s+){0,2}(?:obliged|required|bound|needed?)\b|\bno\s+notice\b/i.test(bare)) return { kind: "refused", why: "the sentence negates it" };
  }
  const asking = sinceYes(before);
  if ((asked !== "notice" && !agreedAfter(after, before) && (ASKS.test(asking) || NAMED_ASKS.test(asking))) || (asked !== "yes_no" && asked !== "notice" && USUALLY.test(before)) || (asked !== "notice" && turnedDown(asked === "yes_no" ? "" : before, after, next))) return { kind: "refused", why: "it was asked for, talked about or turned down, not agreed" };
  if (asked !== "notice" && (/^[^.;]{0,40}\bfor\s+(?:all\s+)?(?:new|other|existing)\s+(?:customers|clients|buyers|subscribers)\b/i.test(after) || MAY_AGREE.test(clause) || OTHERS.test(clause) || THEIR_OWN.test(clause))) return { kind: "refused", why: "it is not agreed for this order" };
  if (/^\W*(?:which|but|however|that|this|such|these|those|the\s+\w+|\w+)\b/i.test(next) && /^\W*(?:(?:but\s+)?(?:that|this|such|the)\s+(?:offer|request|proposal|term|discount|clause))\b[^.]{0,20}\b(?:did|does|do|has|have)\s+not\s+(?:agree|accept|apply|agreed|accepted)/i.test(next)) return { kind: "refused", why: "the next sentence turns it down" };
  if (!saysNo && saidOfValue(NOT_HERE, before, after.split(/[;.]/)[0] ?? "") || /^[^.]{0,20};\s*(?:that|this|such)\b[^.;]{0,30}\bnot\s+apply/i.test(after)) return { kind: "refused", why: "the sentence says it does not apply" };
  // A name or a number is no promise: what follows is about terms.
  if (asked === "text") return undefined;
  if ((asked !== "notice" && CHOICE.test(before)) || INVITES.test(sentence) || /\bif\s+(?:the\s+)?(?:customer|client|you|buyer)\s+(?:elects?|chooses?|ticks?|opts?|exercises?|selects?|orders?|buys?|adds?|takes?|upgrades?|wants?|signs\s+up)\b/i.test(after) || (asked === "yes_no" && /\bonly\s+if\b/i.test(before)) || /\binstead\b(?!\s+of\b)/i.test(after)) return { kind: "unsure", why: "it holds only if an option is taken" };
  if (((asked === "other" || asked === "rate") && IF_FIRST.test(sentence)) || (asked === "rate" && IF_AFTER.test(after))) return { kind: "unsure", why: "it holds only if something happens" };
  if ((PAST.test(before) || PAST_YEAR.test(clause) || PAST_YEAR.test(after)) && !THIS.test(sentence) && asked !== "yes_no" && asked !== "notice") return { kind: "unsure", why: "it is said of the past" };
  const own = before.split(/[;]/).pop() ?? "";
  if ((EARLIER_PAPER.test(own) && !THIS.test(own)) || /^[^.;]{0,20}\bunder\s+the\s+(?:earlier|previous|prior|old|former|expired|existing)\b/i.test(after)) return { kind: "unsure", why: "it is said of another paper" };
  return undefined;
}
