/**
 * How this paper stands to an earlier order or agreement. It decides whether new ARR adds to the old (both run) or
 * takes its place (one ends), so the two must never be mixed up. One kind per sentence, from its words alone; a
 * sentence that names earlier paper and fits no kind is `relation_unclear`, to be read. English only. Pure.
 */
export const RELATIONS = ["replaces_earlier_paper", "replaces_part", "runs_alongside", "amends_earlier_paper", "order_of_precedence", "entire_agreement", "relation_unclear"] as const;
export type Relation = (typeof RELATIONS)[number];

export const RELATION_ASKS: Record<Relation, string> = {
  replaces_earlier_paper: "Which order ends, and on what date? Take its ARR out when this one's goes in, and check for credit on what was prepaid.",
  replaces_part: "Which lines end and which go on? Only the replaced lines' ARR comes out. Find the sentence for each half.",
  runs_alongside: "Both orders count: add this ARR to the earlier one's. Do they renew on different dates?",
  amends_earlier_paper: "Which terms change, and from when? Read it with the original (combine.ts).",
  order_of_precedence: "This only says which paper wins in a conflict. It does not end an order.",
  entire_agreement: "A standard clause. It does not say by itself that an earlier paid order ends: check what is still active.",
  relation_unclear: "An earlier order or agreement is named. Does it end, change or run on beside this one?",
};

const MONTH = String.raw`(?:January|February|March|April|May|June|July|August|September|October|November|December)`;
const PAPER = String.raw`(?:agreements?|orders?(?:\s+(?:forms?|schedules?))?|contracts?|subscriptions?|statements?\s+of\s+work|sows?|pos?(?=\s+(?:no|#|\d))|quot(?:es?|ations?)|licen[cs]es?|call-?offs?(?:\s+(?:orders?|contracts?|schedules?))?|work\s+orders?|purchase\s+orders?|plans?|deals?|arrangements?|engagements?|addend(?:um|a)|amendments?|msas?|paperwork|leases?|retainers?|packages?|letter)`;
// "May" alone is left out of OLD: "Customer may terminate the Order Form".
const OLD = String.raw`(?:prior|previous|earlier|existing|original|current|present|old|older|former|preceding|expiring|outgoing|legacy|first|initial|principal|last\s+year['’]?s|today['’]?s|20\d\d|${MONTH}\s+20\d\d|(?:January|February|March|April|June|July|August|September|October|November|December))`;
/** "OF-112", "ref. HV/FM/019", "No. 30-7714", "4500179804". */
const CODE = String.raw`(?:nos?\.?\s*|numbers?\s+|ref(?:erence)?\.?\s*|#\s*)?(?:[A-Z]{1,8}(?:[-/][A-Z]{1,8})*[-/]?\d[\w/-]*|\d[\w/-]*)`;
/** Paper that carries a number of its own. "Schedule 4" is a part of this one. */
const ISSUED = String.raw`(?:agreements?|orders?(?:\s+(?:forms?|schedules?))?|contracts?|subscriptions?|statements?\s+of\s+work|sows?|pos?|quot(?:es?|ations?)|call-?offs?(?:\s+(?:orders?|contracts?|schedules?))?|work\s+orders?|purchase\s+orders?|amendments?|leases?)`;
/** "The current contract year" is a period, not a paper. */
const NOT_PERIOD = String.raw`(?!\s+(?:years?|terms?|periods?|months?|quarters?|dates?|anniversar\w+|fees?|prices?|charges?|costs?|rates?|start|end)\b)`;
const DATE = String.raw`(?:\d{1,2}(?:st|nd|rd|th)?\s+${MONTH}|${MONTH}|20\d\d)`;
/** Words for an earlier order: "the prior agreement", "Order Form OF-12", "the contract dated 1 May", "the plan you already have". */
const EARLIER = new RegExp([
  String.raw`\b${OLD}\s+(?:[\w’'&-]+\s+){0,4}?${PAPER}\b${NOT_PERIOD}`,
  String.raw`\b${ISSUED}\s+(?:\(\s*)?${CODE}`,
  String.raw`\b${PAPER}\s*\((?:ref\.?\s*)?${CODE}\)`,
  String.raw`\b${PAPER}\b[^.;]{0,60}?\b(?:dated|signed(?:\s+(?:in|on))?|made\s+on)\s+${DATE}`,
  String.raw`\b${PAPER}\s+(?:\([^)]{1,40}\)\s+)?of\s+${DATE}`,
  String.raw`\b${PAPER}\s+from\s+(?:last|${DATE})`,
  String.raw`\b${PAPER}\s+(?:(?:that\s+|which\s+)?(?:you|we|they)\s+)?(?:already\s+)?(?:signed|executed|entered\s+into|placed|agreed|bought|took\s+out|have|hold)\s+(?:on|in|last|back|already|today|with|since)\b`,
  String.raw`\b${PAPER}\s+(?:you|they)\s+(?:already\s+)?(?:have|hold|signed|bought|placed)\b`,
  String.raw`\b${PAPER}\s+(?:already\s+)?in\s+place\b`,
  String.raw`\b[A-Z]{2,6}-\d{3,}\b`,
  String.raw`\b(?:seats?|licen[cs]es?|modules?|units?)\s+(?:you|they)\s+(?:already\s+)?(?:bought|have|hold)\b`,
].join("|"), "i");
/** A word inside a paper's name, so "the Trust may put the agreement on hold" names none. */
const NAME_WORD = String.raw`(?!(?:the|an?|this|may|will|shall|must|can|for|of|to|in|on|by|at|and|or|is|are|which|that|with|does|do|new|renewed|total|paid|end|end-customer|subscription|order)\b)[\w’'&-]+`;
/** A paper named without saying it is an earlier one: "your annual Ordering plan", "the Maintenance Agreement". */
const NAMED = new RegExp(String.raw`\b(?:your|our|the|that|its|their)\s+(?:${NAME_WORD}\s+){1,4}?${PAPER}\b${NOT_PERIOD}`, "i");
const THIS = new RegExp(String.raw`\b(?:this|these)\s+(?:[\w-]+\s+){0,3}?(?:${PAPER}|rider|confirmation|page|letter|modification)(?:\s+${CODE})?`, "gi");
const ANY_PAPER = new RegExp(String.raw`\b(?:${PAPER}|terms|documents?|page|tender)\b|\b[A-Z]{2,6}-\d{3,}\b|\b(?:seats?|modules?)\s+you\s+(?:already\s+)?(?:bought|have|hold)\b`, "i");

const CONFLICT = /\b(?:conflicts?|conflicting|inconsisten\w+|discrepanc\w+|contradict\w*|disagree\w*|differ(?:s|ences?)?|clash\w*|mismatch\w*|(?:doesn['’]t|does not|don['’]t|do not) (?:match|agree|line up)|odds with|order of precedence)\b/i;
const WINS = /\b(?:precedence|priority|prevails?|wins?|controls?|governs?|supersedes?|applies|apply|comes? first|rules|override\w*|trumps?|following order|goes with|counts)\b/i;
const TALK = /\b(?:discussions?|negotiations?|proposals?|understandings?|representations?|communications?|correspondence|conversations?|e-?mails|decks?|calls|chats?|drafts?|oral|verbal(?:ly)?|promises|assurances|statements made)\b/i;
const WHOLE = /\b(?:entire|whole|complete|full|sole|only)\s+(?:and\s+\w+\s+)?(?:agreement|understanding|deal|contract|statement|bargain|arrangement)\b|\b(?:whole|entirety) of (?:the|our) (?:agreement|deal)\b|\beverything (?:that )?(?:we(?:['’]ve| have)?\s+)?agreed\b/i;
const SETS_ASIDE = /\b(?:replac\w+|supersed\w+|takes?\s+the\s+place|cancel\w*|overrid\w+|(?:doesn['’]t|does not|don['’]t|do not|no longer) (?:count|apply)|in (?:place|lieu) of|extinguish\w*|merged?)\b/i;

const ENDING = String.raw`(?:replac\w*|discharg\w*|clos\w*|overrid\w*|supersed\w*|end(?:s|ed|ing)?|cancel\w*|terminat\w*|affect\w*|touch\w*|alter\w*|amend\w*|modif\w*|chang\w*|substitut\w*|extinguish\w*|reduc\w*|stop\w*|novat\w*|displac\w*|shorten\w*|bring\b[^.;]{0,50}\bto an end|a (?:renewal|replacement|substitute))`;
const NOT_ENDED = new RegExp(String.raw`\b(?:(?:does|do|did|will|shall|is|are|should|would|must)\s*(?:not|n['’]t)|(?:does|do|is|are|did|wo)n['’]t|never|neither|nor|nothing\s+(?:in|about|here)\b[^.;]{0,50}?|not)\s+(?:[\w-]+\s+){0,3}?${ENDING}\b|\bneither\b[^.;]{0,120}?\b(?:is|are|shall\s+be|will\s+be)\s+(?:[\w-]+\s+)?${ENDING}\b|\bwithout\s+(?:affecting|prejudice\s+to|replacing|ending|changing|touching|disturbing)\b`, "i");
const BESIDE = /\b(?:concurrent(?:ly)?\s+with|(?:runs?|running)\s+concurrently|alongside|in\s+addition\s+to|bolt-?on|come\s+on\s+top|side[- ]by[- ]side|in\s+parallel|parallel\s+(?:to|with)|co-?exist\w*|on\s+top\s+of|next\s+to|(?:separate|independent(?:ly)?|distinct)\s+(?:from|of|to)|additive|incremental\s+to|additional\s+to|supplement(?:s|al|ary)?\s+(?:to\s+)?(?:the|your|our)|adds?\s+to|over\s+and\s+above|as\s+well\s+as\s+(?:the|your)|at\s+the\s+same\s+time\s+as|beside)\b/i;
const GOES_ON = /\b(?:(?:remains?|stays?)\s+(?:[\w-]+\s+){0,3}?(?:force|effect|active|live|place|unchanged|open|running|going|the same|as signed|payable|governed|untouched|on foot|under)|(?:is|are|which\s+is|which\s+are)\s+still\s+(?:live|running|active|open|in\s+force)|still\s+(?:runs?|running|live|active|governed)|continues?|keeps?\s+(?:\w+ing|your|going)|ticks?\s+along|rolls?\s+on|stays?\s+(?:where|as)|remains?\s+(?:operative|as)|(?:is|are)\s+still|carr(?:y|ies)\s+on|runs?\s+(?:on|its\s+(?:own\s+)?course|to\s+(?:its|their)\s+own)|goes\s+on|unaffected|untouched|undisturbed|unchanged|just\s+as\s+(?:you|it|they)|stands?\s+(?:as\s+(?:is|signed)|independently))\b/i;
const ENDS = /\b(?:replac(?:e|es|ed|ing|ement)|supersed\w*|supplant\w*|substitut(?:e|es|ed|ion)|in\s+(?:the\s+|its\s+|their\s+)?(?:place|stead|lieu)(?:\s+of)?|instead\s+of|takes?\s+(?:(?:the|its|their)\s+place|over)|cancel(?:s|led|ed|ling)?|terminat(?:e|es|ed|ing)|ends?|ended|to\s+(?:its|an)\s+end|clos(?:es|ed)|retir(?:e|es|ed)|rolled\s+(?:up\s+)?into|fold(?:s|ed)\s+into|consolidat\w*|merg(?:e|es|ed)\s+into|converts?|void|stops?|stopped|laps(?:e|es|ed)|(?:falls?|drops?)\s+away|no\s+(?:longer|further)|extinguish\w*|discharg\w*|wound\s+up|switch(?:es|ed)?\s+off|tear(?:s|ing)?\s+up|torn\s+up|swap\w*|novat\w*|surrender\w*|ceas(?:e|es|ed)|(?:is|are|as)\s+(?:over|finished)|rescind\w*|moves?\s+(?:over\s+)?(?:from|off)|goes\s+away|stands?\s+down|runs?\s+out|picks?\s+up\s+where|expires?|wraps?\s+up|delet(?:e|es|ed))\b/i;
const FIRM_END = /\b(?:replac(?:e|es|ed|ing)|supersed\w*|substitut(?:e|ed|es|ion)|in\s+(?:the\s+|its\s+|their\s+)?(?:place|stead|lieu)\b|takes?\s+(?:the|its|their)\s+place|torn|rescind\w*\s+up|picks?\s+up\s+where|swap\w*|no\s+further\s+(?:force|effect))/i;
/** The change is to a piece of the earlier paper, not the whole of it. */
const PIECE = /\b(?:only|solely|in\s+part|partial(?:ly)?|portion|part\s+of|to\s+the\s+extent|with\s+respect\s+to|insofar|as\s+regards|the\s+(?:rest|remainder|balance|others)|everything\s+else|(?:all|any)\s+other\s+(?:lines?|items?|modules?|products?|sites?|schedules?|services?|parts?|terms)|line\s+items?|lines?\s+\d|for\s+(?:those|these|the)\s+(?:[\w-]+\s+){0,3}(?:people|users|seats|sites?|employees|modules?|teams?)|(?:the\s+)?[\w-]+\s+(?:section|provisions|terms|schedule|module|portion|line|element|bit|piece|part|component)s?\s+(?:of|in|under|on)|\bevery\s+other\s+\w+|\balone\b|(?:schedules?|exhibits?|annex(?:es)?|appendi(?:x|ces)|section|clause)\s+[A-Z\d])/i;
/** Words of PIECE that speak of this paper, or of where a credit goes, and not of a piece of the earlier one. */
const NOT_PIECE = new RegExp([
  String.raw`\border\s+schedules?(?:\s+${CODE})?`,
  String.raw`\b(?:only|solely|exclusively|entirely)\s+(?:under|by|in|through)\s+this\b`,
  String.raw`\b(?:only|solely)\s+this\b`,
  String.raw`\b(?:by|under|in)\s+this\s+(?:[\w-]+\s+){1,3}?alone\b`,
  String.raw`\bthis\s+(?:[\w-]+\s+){0,2}?(?:schedule|section|clause|exhibit|annex)\b`,
  String.raw`\b(?:credit(?:ed)?|appl(?:y|ied)|deduct(?:ed)?|set\s+off)\b[^.;]{0,40}?\b(?:to|against|from|on)\s+lines?\s+\d+`,
].join("|"), "gi");
const ATTACHED = String.raw`(?:schedules?|exhibits?|annex(?:es|ures?)?|appendi(?:x|ces)|price\s+(?:list|book|schedule)|rate\s+(?:card|schedule|table)|fee\s+(?:schedule|table)|pricing\s+(?:table|schedule|exhibit))`;
const SWAPPED = String.raw`(?:deleted|replaced|withdrawn|substituted|superseded|struck(?:\s+out)?|removed|retired|swapped)`;
/** "Exhibit B to the Agreement is deleted and replaced": a piece of a signed paper goes, whatever that paper is called. */
const ATTACHMENT_OUT = new RegExp(String.raw`\b${ATTACHED}\b[^.;]{0,80}?\b(?:to|of|in|under|from|at)\s+(?:the|that|your|our)\s+(?:[\w’'&-]+\s+){0,5}?${PAPER}\b[^;]{0,80}?\b(?:is|are|hereby)\s+(?:[\w-]+\s+){0,2}?${SWAPPED}\b`, "i");
/** What outlives any ended order, so it doesn't show that part of the order goes on. */
const SURVIVES = /\b(?:confidential\w*|accrued|liabilit\w+|surviv\w*|invoices?|invoiced|sums|payments?|warrant(?:y|ies)|indemnit\w+|data|rights)\b/i;
/** One sentence that ends something and, after a contrast, keeps something: "Lot 2 ceases, while Lot 1 carries on". */
function endsOnePartKeepsAnother(left: string): boolean {
  const clauses = left.split(/;|,\s*(?:but|while|whereas|and|so|with)\b|\b(?:but|while|whereas)\b/i);
  const ended = clauses.findIndex((c) => ENDS.test(c) || /\b(?:knocks?|takes?|drops?|carv\w*|lifts?)\s+out\b/i.test(c));
  return ended >= 0 && clauses.some((c, i) => i !== ended && GOES_ON.test(c) && !SURVIVES.test(c) && !/\bthis\s/i.test(c));
}
const ONLY_THIS = /\bthe\s+only\s+(?:[\w-]+\s+){0,2}(?:subscription|agreement|contract|order|plan)\b|\bonly\s+the\s+terms\s+(?:below|here)/i;
const CHANGED = /\b(?:amend(?:s|ed|ing)?|modif(?:y|ies|ied)|var(?:y|ies|ied)|revis(?:e|es|ed)|chang(?:e(?! of)|es|ed|ing))\b/i;
/** A term of another paper moved, raised or extended: "the Term of the Principal Agreement is extended by 24 months". */
const ADJUSTED = /\b(?:is|are|['’]re|['’]s|hereby|only|modification|amendment|rider|change order)\b[^.;]{0,60}?\b(?:mov(?:ed|ing)|extend(?:s|ed|ing)|increas(?:es|ed|ing)|reduc(?:es|ed|ing)|rais(?:es|ed|ing)|lower(?:s|ed|ing)|dropp(?:ed|ing)|cut(?:ting)?|add(?:s|ed|ing))\b/i;
const OWN_END = new RegExp(String.raw`\b(?:this|the)\s+(?:[\w-]+\s+)?${PAPER}\s+(?:shall|will|may|can)\s+(?:[\w-]+\s+)?(?:terminate|end|expire|lapse|cease)|\b(?:terminate|cancel|end)\s+this\s`, "i");

const OLD_PAPER = new RegExp(String.raw`\b(?:prior|previous|earlier|existing|original|old|former|preceding|expiring|outgoing|legacy)\s+(?!written|notice|consent|approval)(?:[\w’'&-]+\s+){0,3}?${PAPER}\b${NOT_PERIOD}`, "i");
const THAT = new RegExp(String.raw`\b(?:that|those|the\s+other|your)\s+(?:${NAME_WORD}\s+){0,3}?(?:${PAPER}|bundle|service\s+orders?)\b|\bbolt-?on\b`, "i");
/** Clauses on this paper's own life: "the Agreement continues until terminated", "amendments must be in writing". */
const OWN_TERMS = new RegExp(String.raw`\b(?:in\s+writing|written\s+(?:notice|consent|agreement)|(?:automatically\s+)?renews?|notice|breach|convenience|insolven\w+|any\s+(?:order|subscription|amendment|agreement)|an?\s+(?:order|subscription|amendment|agreement))\b`, "i");
/** "Clause 1: Clean slate" at the start of a sentence is this paper's own numbering, not a piece of another. */
const tidy = (raw: string): string => raw.replace(/[*_`]+/g, "").replace(/\s+/g, " ").replace(/^\s*(?:clause|section|article|part|item)\s+\d+(?:\.\d+)*\s*[:.)]\s*/i, "");
/** The kind of one sentence, or null when it says nothing about an earlier paper. */
export function relationOf(raw: string): Relation | null {
  const text = tidy(raw);
  // The clause about concurrent users, sessions or offers is about use, not paper.
  if (/\bconcurrent(?:ly)?[- ](?:users?|sessions?|connections?|licen[cs]es?|seats?|calls?|streams?|jobs?|requests?|access|log-?ins?|devices?|builds?|projects?|agents?|viewers?|usage)\b/i.test(text)) return null;
  if (!ANY_PAPER.test(text)) return null;
  // A heading names the subject and says nothing yet.
  if ((text.match(/\p{L}{2,}/gu) ?? []).length <= 4 && !/\b(?:amendment|change order|variation)\b/i.test(text)) return null;
  const rest = text.replace(THIS, " ");
  const here = rest !== text || /\b(?:here|herein|hereby|below|attached|above|(?:sign|accept|approv|agree)\w*\s+this)\b/i.test(text);
  const earlier = EARLIER.test(rest);
  const named = NAMED.test(rest);
  const coded = new RegExp(String.raw`\b${ISSUED}\s+${CODE}`, "i").test(rest) || /\bdated\b/i.test(rest);

  if (/\b(?:controls?|prevails?|takes? (?:precedence|priority))\s+over\b/i.test(text)) return "order_of_precedence";
  if (CONFLICT.test(text) && WINS.test(text) && !/\bconflicts? of (?:law|interest)/i.test(text)) return "order_of_precedence";
  if (!coded && ((WHOLE.test(text) && (here || SETS_ASIDE.test(text) || /\bparties\b/i.test(text))) || (TALK.test(text) && SETS_ASIDE.test(text) && here)) && !ONLY_THIS.test(text)) return "entire_agreement";

  if ((earlier || named) && /\b(?:term|agreement|contract|order)\b[^.;]{0,60}\b(?:is|are)\s+(?:hereby\s+)?extended\b/i.test(rest)) return "amends_earlier_paper";
  const refused = NOT_ENDED.test(text);
  const left = text.replace(new RegExp(NOT_ENDED.source, "gi"), " ").replace(/\b(?:remains?|stays?|left|is|are)\s+in\s+place\b/gi, " ").replace(/\b(?:end|termination|closing)\s+dates?\b/gi, " ");
  const firm = FIRM_END.test(left);
  const ends = firm || (ENDS.test(left) && !OWN_END.test(text));
  const onward = GOES_ON.test(text);
  const beside = BESIDE.test(text);
  const piece = PIECE.test(left.replace(NOT_PIECE, " "));
  const restStands = /\b(?:all\s+(?:of\s+the\s+)?other|everything\s+else|except\s+as|save\s+as|otherwise)\b[^;]{0,120}\b(?:remain|stay|continue|unchanged|unaffected|apply|stand|same)\w*/i.test(text)
    || ((earlier || named || /\bthe\s+(?:agreement|contract|retainer|lease|order)\b/i.test(rest)) && /\b(?:in\s+(?:every|all)\s+other\s+respects?\b[^;]{0,60}\b(?:stands?|remains?|continues?|unchanged)|nothing\s+else\s+(?:in|about|under)\b[^;]{0,60}\b(?:altered|changed|changes|affected))\b/i.test(text));

  if (!refused && ATTACHMENT_OUT.test(text)) return "replaces_part";
  if ((firm || (ends && piece)) && (earlier || named) && piece && !ONLY_THIS.test(text)) return earlier || onward || firm ? "replaces_part" : "relation_unclear";
  if ((earlier || named || THAT.test(rest)) && !refused && !beside && !restStands && endsOnePartKeepsAnother(left)) return "replaces_part";
  if (restStands) return "amends_earlier_paper";
  if (refused && (earlier || (named && here))) return /\bonly\b/i.test(text) && ADJUSTED.test(text) ? "amends_earlier_paper" : "runs_alongside";
  if (firm && earlier) return "replaces_earlier_paper";
  if (beside && (earlier || named || /\b(?:orders?|engagements?|contracts?|agreements?|subscriptions?)\b/i.test(rest))) return "runs_alongside";
  if (ends && earlier) return onward ? "relation_unclear" : "replaces_earlier_paper";
  if (earlier && onward) return "runs_alongside";
  if (/\b(?:both|the two|all three)\s+(?:[\w-]+\s+){0,2}/i.test(text) && onward && new RegExp(String.raw`\b(?:both|the two|all three)\s+(?:[\w-]+\s+){0,2}${PAPER}`, "i").test(text)) return "runs_alongside";
  if ((earlier || (named && here && !/\b(?:may|shall|will)\b/i.test(text))) && ((CHANGED.test(text) && earlier) || ADJUSTED.test(text)) && !/\b(?:executed|signed)\s+(?:in|by)\s+(?:counterparts|electronic|both)/i.test(text)) return "amends_earlier_paper";
  if (/^\W*(?:[\w.]+\s+){0,4}?(?:amendment|variation|change\s+order|modification)\b[^.;]{0,30}\b(?:to|of|no\.?|\d)/i.test(text) && text.length < 220 && !/\b(?:may|shall|will|must|executed)\b/i.test(text)) return "amends_earlier_paper";
  if (firm && named && here) return "replaces_earlier_paper";
  // Nothing above was sure. Any other paper named beside a word for ending, going on or adding is worth a read.
  const other = earlier || named || THAT.test(rest);
  const moves = ENDS.test(left) || onward || beside || refused || CHANGED.test(text) || /\b(?:swap\w*|switched off|torn up|close[sd]? down|knocks? out|last (?:one|payment|invoice)|go with|modified)\b/i.test(text);
  return OLD_PAPER.test(rest) || (other && moves && !OWN_END.test(text) && !OWN_TERMS.test(text)) ? "relation_unclear" : null;
}

/** "SO-17702", "Q-51377", "RX-0946", "Work Order 14", "contract no. 8". A leading word is dropped when codes are compared. */
const CODES = new RegExp(String.raw`\b(?:[A-Z]{1,8}[-/])+\d[\w/-]*|\b(?:${ISSUED}\s+(?:no\.?\s*|number\s+)?)\d[\w/-]*`, "g");
const codesIn = (text: string): string[] => (text.match(CODES) ?? []).map((c) => c.toLowerCase().replace(/^.*\s/, "").replace(/[-/]+$/, ""));
const BACK = new RegExp(String.raw`\b(?:that|those|the\s+(?:original|same|earlier))\s+(?:[\w-]+\s+)?${PAPER}\b|\b(?:from|of|under|by|on|in)\s+it\b`, "i");
const PART = String.raw`(?:lines?|lots?|work\s*streams?|modules?|products?|seats?|licen[cs]es|users?|sites?|branch(?:es)?|stores?|clubs?|buildings?|locations?|schedules?|attachments?|exhibits?|annex(?:es)?|appendi(?:x|ces)|sections?|items?|elements?|components?|parts?|portions?|units?|services?|visits?|features?|collections?|deliver(?:y|ies)|routes?|meters?|points?|phases?|tasks?|deliverables?|packages?|add-?ons?|provisions|equipment|machines?|vehicles?|devices?|printers?|suites?|rooms?|floors?|blocks?|fields?|logins?|work\s+packages?|hours|positions?|roles?)`;
/** Words that end or take out, wider than ENDS: safe only beside an earlier paper and a piece of it, or what stays. */
const OUT = /\b(?:takes?\s+over\s+from|finish(?:es|ed)?|lapses?|leaves?|com(?:es?|ing)\s+off|com(?:es?|ing)\s+out\s+of|drop(?:s|ped|ping)?|remov(?:e|es|ed|ing)|withdraw(?:n|s)?|tak(?:e|es|en|ing)\b[^.;]{0,50}?\b(?:out|off|over)|carv(?:e|es|ed|ing)|transfer(?:s|red)?|rescind(?:s|ed)?|releas(?:es|ed)|strik(?:es?|ing)|struck|is\s+over|are\s+over|delet(?:es|ed)|retir(?:es|ed)|cancel\w*|terminat(?:es|ed)|ceas(?:e|es|ed)|stops?|clos(?:es|ed)|ends?|ended|replac(?:es|ed)|supersed(?:es|ed)|substituted)\b/i;
const STAYS = /\b(?:keeps?\s+(?:running|going|on)|stays?|stands?|left\s+(?:standing|alone|as|in\s+place)|remains?|continues?|carr(?:y|ies)\s+on|(?:just|exactly)\s+as\s+(?:they|it|now|before)|without\s+(?:interruption|change)|not\s+(?:affected|changed|touched)|unaffected|unchanged|untouched|undisturbed|runs?\s+(?:on|to)|otherwise\s+runs|go(?:es)?\s+on|no\s+other\s+part|nothing\s+else)\b/i;
/** Looser words for the same changes, used only to put a sentence on the reading list. */
const LOOSE = /\b(?:scratch\w*|scrap\w*|void|obsolete|discontinu\w*|done|finished|surrender\w*|revok\w*|(?:wind\w*|wound)\s+(?:up|down)|to\s+a\s+close|switch\w*\s+off|struck|open|as\s+(?:arranged|agreed|before)|unaltered|unchanged|rather\s+than|instead|varied|read\s+as|now|depends?|separate)\b/i;
/** A right or a condition, not something this paper does. */
const OPTIONAL = /\b(?:may(?!\s+\d)|might|[Ii]f|[Uu]nless|until\s+terminated|[Ee]ither\s+party|[Uu]pon\s+(?:breach|termination))\b/;
const FIGURE = String.raw`(?:[$€£]?\s?\d[\d,.]*|${MONTH}|one|two|three|four|five|six|seven|eight|nine|ten|twelve|the\s+(?:first|second|third|last))`;
/** "from 1,500 to 2,200", "reads 52,000 in lieu of 40,000", "read as £2m and not £1m", "two months rather than one". */
const RESET = new RegExp(String.raw`\bfrom\s+${FIGURE}\b[^;]{0,50}?\bto\s+${FIGURE}|\b(?:reads?|read\s+as|is|be|becomes?)\s+${FIGURE}[^;]{0,40}?\b(?:in\s+lieu\s+of|instead\s+of|rather\s+than|and\s+not|not)\s+${FIGURE}`, "i");
/** "Schedule 3 is withdrawn and the revised Schedule 3 takes effect instead": both halves in one sentence. */
const ATTACHMENT_SWAP = new RegExp(String.raw`\b${ATTACHED}\b[^;]{0,80}?\b(?:is|are|hereby)\s+(?:[\w-]+\s+){0,2}?${SWAPPED}\b[^;]{0,120}?\b(?:attached|annexed|enclosed|revised|new|instead|replaced\s+(?:with|by)|in\s+its\s+place|stands?\s+in)\b`, "i");
const WHOLE_PAPER = /\b(?:in\s+(?:its|their)\s+entirety|together\s+with\s+all|as\s+a\s+whole|in\s+full|all\s+(?:of\s+)?(?:its|the)\s+(?:schedules|exhibits|lines|sites))\b/i;
/** "The 30 Team seats on SO-17702", "Lot 2 of that call-off", "the visits listed in your 2024 agreement": a piece, then its paper. */
const PIECE_THEN_PAPER = new RegExp(String.raw`\b${PART}\b[^.;]{0,50}?\b(?:of|on|under|in|to|from|off|out\s+of)\s+(?:(?:the|your|our|that|its)\s+)?(?:[\w’'&-]+\s+){0,5}?(?:${PAPER}\b|[A-Z]{1,8}-)|\b(?:off|out\s+of|from)\s+(?:(?:the|your|our|that)\s+)?(?:[\w’'&-]+\s+){0,4}?(?:${PAPER}\b|[A-Z]{1,8}[-/]|it\b)`, "i");

/**
 * Reads the sentences of one document together. A sentence alone can look like a whole replacement ("we will stop the
 * terrace visits in your 2024 agreement"); the next one ("the other areas carry on") shows it is a part. Two facts
 * decide: a named piece of an earlier paper leaves it, and a paper that goes on cannot have ended. Document order.
 */
export function relationsOf(texts: readonly string[]): (Relation | null)[] {
  const clean = texts.map(tidy);
  const kinds = clean.map(relationOf);
  const defined = clean.flatMap((t) => [...t.matchAll(/\((?:the\s+|together,?\s+the\s+)?["“]([^"”]{3,40})["”]\)/gi)].map((m) => m[1] ?? "")).filter((n) => !/\b(?:customer|client|supplier|provider|vendor|contractor|services?|seller|buyer|party|parties)\b/i.test(n));
  // Only a paper with a date or a number behind it, or "retainer", "lease"; "the Agreement" is often this one.
  const isDefined = (t: string): boolean => defined.some((n) => t.includes(n));
  const codes = clean.map(codesIn);
  const names = clean.map((t) => { const r = t.replace(THIS, " "); return EARLIER.test(r) || codesIn(r).length > 0 || isDefined(r); });
  const settled = (k: Relation | null): boolean => k === "order_of_precedence" || k === "entire_agreement" || k === "replaces_part";
  const out = [...kinds];

  const changesPaper = clean.some((t) => /\b(?:amendment|variation|addendum|deed\s+of\s+variation|change\s+(?:order|notice|note|request|control)|modification)\b/i.test(t)) || defined.length > 0;
  clean.forEach((t, i) => {
    if (changesPaper && !OPTIONAL.test(t) && ATTACHMENT_SWAP.test(t)) { out[i] = "replaces_part"; return; }
    if ((settled(kinds[i] ?? null) && !WHOLE_PAPER.test(t)) || OPTIONAL.test(t) || NOT_ENDED.test(t)) return;
    const reachable = names[i] || BACK.test(t) || NAMED.test(t.replace(THIS, " ")) || (changesPaper && /\b(?:the|our|your)\s+(?:contract|agreement|lease|retainer|order)\b/i.test(t));
    if (reachable && RESET.test(t) && !/\b(?:this|renewal)\b/i.test(t)) out[i] = "amends_earlier_paper";
    else if (WHOLE_PAPER.test(t) && kinds[i] === "replaces_part" && /\b(?:together\s+with|including)\s+all\b/i.test(t)) out[i] = "replaces_earlier_paper";
    else if (reachable && !WHOLE_PAPER.test(t) && OUT.test(t) && PIECE_THEN_PAPER.test(t.replace(THIS, " ").replace(NOT_PIECE, " ")) && !BESIDE.test(t) && !SURVIVES.test(t) && (names[i] || BACK.test(t))) out[i] = "replaces_part";
  });

  // What goes on: "SO-17702 otherwise runs to its own end date". Pair it with the nearest ending of the same paper.
  clean.forEach((t, i) => {
    const kind = out[i] ?? null;
    if (settled(kind) || kind === "amends_earlier_paper" || kind === "replaces_earlier_paper") return;
    if (!STAYS.test(t) && !GOES_ON.test(t)) return;
    if ((NOT_ENDED.test(t) && !/\bno\s+other\s+part|not\s+(?:affected|touched|changed)/i.test(t)) || BESIDE.test(t) || SURVIVES.test(t) || OPTIONAL.test(t)) return;
    const rest = t.replace(THIS, " ");
    if (!names[i] && !BACK.test(rest) && !/\b(?:rest|remainder|remaining|others?|everything\s+else|nothing\s+else)\b/i.test(rest)) return;
    if (rest !== t && !names[i]) return;
    const pair = [i - 1, i + 1, i - 2, i + 2, i + 3, i - 3].find((j) => {
      const k = out[j] ?? null;
      const other = clean[j];
      if (other === undefined || k === "amends_earlier_paper" || k === "runs_alongside" || k === "order_of_precedence" || k === "entire_agreement") return false;
      if (k !== "replaces_part" && (!OUT.test(other) || OPTIONAL.test(other) || NOT_ENDED.test(other) || WHOLE_PAPER.test(other) || SURVIVES.test(other) || !(names[j] || BACK.test(other) || names[i]) || (k !== "replaces_earlier_paper" && Math.abs(j - i) > 1))) return false;
      const mine = codes[i] ?? [];
      const theirs = codes[j] ?? [];
      return mine.length === 0 || theirs.length === 0 || mine.some((c) => theirs.includes(c));
    });
    if (pair === undefined) return;
    out[i] = "replaces_part";
    out[pair] = "replaces_part";
  });

  // "Save as set out above, the Contract continues" closes the change before it: a swapped schedule, or a changed term.
  clean.forEach((t, i) => {
    if (out[i] !== "amends_earlier_paper" || !(STAYS.test(t) || GOES_ON.test(t)) || RESET.test(t) || !/\b(?:save|except|otherwise|other|nothing\s+else|remaining|rest|balance)\b/i.test(t)) return;
    const before = out.slice(Math.max(0, i - 4), i).filter((k) => k === "replaces_part" || (k === "amends_earlier_paper"));
    const changed = clean.slice(Math.max(0, i - 4), i).some((c, j) => out[Math.max(0, i - 4) + j] === "amends_earlier_paper" && (RESET.test(c) || ADJUSTED.test(c)));
    if (before.includes("replaces_part") && !changed) out[i] = "replaces_part";
  });

  // A list of changes: "the guarantee in Section 5.3 is increased from $120,000 to $165,000" beside an amended term.
  clean.forEach((t, i) => {
    if (out[i] === null && RESET.test(t) && !OPTIONAL.test(t) && !/\b(?:this|renewal|year)\b/i.test(t) && [i - 1, i + 1].some((j) => out[j] === "amends_earlier_paper")) out[i] = "amends_earlier_paper";
  });
  // Never silent on an earlier paper: a sentence that names one beside a word for ending, changing or going on is listed.
  clean.forEach((t, i) => {
    if (out[i] === "runs_alongside" && SURVIVES.test(t) && !BESIDE.test(t) && !NOT_ENDED.test(t)) out[i] = null;
    if (out[i] !== null || !names[i] || SURVIVES.test(t) || OPTIONAL.test(t)) return;
    if (OUT.test(t) || STAYS.test(t) || RESET.test(t) || LOOSE.test(t)) out[i] = "relation_unclear";
  });
  return out;
}
