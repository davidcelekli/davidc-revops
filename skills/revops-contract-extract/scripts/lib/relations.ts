/**
 * How this paper stands to an earlier order or agreement. It decides whether new ARR adds to the old (both run) or
 * takes its place (one ends), so the two must never be mixed up. One kind per sentence, from its words alone; a
 * sentence that names earlier paper and fits no kind is `relation_unclear`, to be read. English only. Pure.
 */
import { besideRights, carriesOn, carriesOnAfter, endsEarly, onlyAllowed, saysRenewal, touchedIn, USED, withoutItsPapers } from "./relation_subject.ts";
import { sectionSwap } from "./section_swap.ts";

export const RELATIONS = ["replaces_earlier_paper", "replaces_part", "renews_earlier_paper", "runs_alongside", "amends_earlier_paper", "order_of_precedence", "entire_agreement", "relation_unclear"] as const;
export type Relation = (typeof RELATIONS)[number];

export const RELATION_ASKS: Record<Relation, string> = {
  replaces_earlier_paper: "Which order ends, and on what date? Take its ARR out when this one's goes in, and check for credit on what was prepaid.",
  replaces_part: "Which lines end and which go on? Only the replaced lines' ARR comes out. Find the sentence for each half.",
  renews_earlier_paper: "The earlier order runs to its own end and this one follows it. Its ARR is renewed, not added: compare the two amounts.",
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
  // "After the first term the order goes on", "ends on 1 May 2027 and the subscription starts": another noun or an "and
  // the" between the two, so the old thing is not the paper.
  String.raw`\b${OLD}\s+(?:(?!(?:the|an?|this|these|and|or|to|until|of|in|on|terms?|years?|periods?|months?|quarters?|days?)\s)[\w’'&-]+\s+){0,4}?${PAPER}\b${NOT_PERIOD}`,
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
/** For statement.ts: a value said of one of these is not a term of this paper. */
export const EARLIER_PAPER = EARLIER;
/** A word inside a paper's name, so "the Trust may put the agreement on hold" names none. */
const NAME_WORD = String.raw`(?!(?:the|an?|this|may|will|shall|must|can|for|of|to|in|on|by|at|and|or|is|are|which|that|with|does|do|new|renewed|total|paid|end|end-customer|subscription|order)\b)[\w’'&-]+`;
/** A paper named without saying it is an earlier one: "your annual Ordering plan", "the Maintenance Agreement". */
const NAMED = new RegExp(String.raw`\b(?:your|our|the|that|its|their)\s+(?:${NAME_WORD}\s+){1,4}?${PAPER}\b${NOT_PERIOD}`, "i");
const THIS = new RegExp(String.raw`\b(?:this|these)\s+(?:[\w-]+\s+){0,3}?(?:${PAPER}|rider|confirmation|page|letter|modification)(?:\s+${CODE})?`, "gi");
const ANY_PAPER = new RegExp(String.raw`\b(?:${PAPER}|terms|documents?|page|tender)\b|\b[A-Z]{2,6}-\d{3,}\b|\b(?:seats?|modules?)\s+you\s+(?:already\s+)?(?:bought|have|hold)\b`, "i");

const CONFLICT = /\b(?:conflicts?|conflicting|repugnan\w+|at variance|inconsisten\w+|discrepanc\w+|contradict\w*|disagree\w*|differ(?:s|ences?)?|clash\w*|mismatch\w*|(?:doesn['’]t|does not|don['’]t|do not) (?:match|agree|line up)|odds with|order of precedence)\b/i;
const WINS = /\b(?:precedence|priority|(?:be\s+)?preferred|ranks?|paramount|prevails?|wins?|controls?|governs?|supersedes?|applies|apply|comes? first|rules|override\w*|trumps?|following order|goes with|counts)\b/i;
const TALK = /\b(?:discussions?|talks|quot(?:es|ations)|negotiations?|proposals?|understandings?|representations?|communications?|correspondence|conversations?|e-?mails|decks?|calls|chats?|drafts?|oral|verbal(?:ly)?|promises|assurances|statements made)\b/i;
const WHOLE = /\b(?:entire|whole|complete|full|sole|only)\s+(?:and\s+\w+\s+)?(?:agreement|understanding|deal|contract|statement|bargain|arrangement)\b|\b(?:whole|entirety) of (?:the|our) (?:agreement|deal)\b|\beverything (?:that )?(?:we(?:['’]ve| have)?\s+)?agreed\b/i;
const SETS_ASIDE = /\b(?:replac\w+|sets? aside|supersed\w+|takes?\s+the\s+place|cancel\w*|overrid\w+|(?:doesn['’]t|does not|don['’]t|do not|no longer) (?:count|apply)|in (?:place|lieu) of|extinguish\w*|merged?)\b/i;

const ENDING = String.raw`(?:replac\w*|discharg\w*|clos\w*|overrid\w*|supersed\w*|end(?:s|ed|ing)?|cancel\w*|terminat\w*|affect\w*|touch\w*|alter\w*|amend\w*|modif\w*|chang\w*|substitut\w*|extinguish\w*|reduc\w*|stop\w*|novat\w*|displac\w*|shorten\w*|bring\b[^.;]{0,50}\bto an end|a (?:renewal|replacement|substitute))`;
const NOT_ENDED = new RegExp(String.raw`\b(?:(?:does|do|did|will|shall|is|are|should|would|must)\s*(?:not|n['’]t)|(?:does|do|is|are|did|wo)n['’]t|never|neither|nor|nothing\s+(?:in|about|here)\b[^.;]{0,50}?|not)\s+(?:[\w-]+\s+){0,3}?${ENDING}\b|\b(?:wrong|incorrect|mistaken?|an?\s+error)\s+to\s+(?:conclude|say|read|assume|treat|suppose|think|take)\b[^.;]{0,60}?${ENDING}|\bneither\b[^.;]{0,120}?\b(?:is|are|shall\s+be|will\s+be)\s+(?:[\w-]+\s+)?${ENDING}\b|\bwithout\s+(?:affecting|prejudice\s+to|replacing|ending|changing|touching|disturbing)\b`, "i");
const BESIDE = /\b(?:supplements\s+|concurrent(?:ly)?\s+with|(?:runs?|running)\s+concurrently|alongside|in\s+addition\s+to|bolt-?on|come\s+on\s+top|side[- ]by[- ]side|in\s+parallel|parallel\s+(?:to|with)|co-?exist\w*|on\s+top\s+of|next\s+to|(?:separate(?:ly)?|independent(?:ly)?|distinct)\s+(?:from|of|to)|(?:a\s+)?separate\s+matters?|additive|incremental\s+to|additional\s+to|supplement(?:s|al|ary)?\s+(?:to\s+)?(?:the|your|our)|adds?\s+to|over\s+and\s+above|as\s+well\s+as\s+(?:the|your)|at\s+the\s+same\s+time\s+as|beside)\b/i;
const GOES_ON = /\b(?:(?:remains?|stays?)\s+(?:[\w-]+\s+){0,3}?(?:force|effect|active|live|place|unchanged|open|running|going|the same|as signed|payable|governed|untouched|on foot|under)|(?:is|are|which\s+is|which\s+are)\s+still\s+(?:live|running|active|open|in\s+force)|still\s+(?:runs?|running|live|active|governed)|continues?|keeps?\s+(?:\w+ing|your|going)|ticks?\s+along|rolls?\s+on|stays?\s+(?:where|as)|remains?\s+(?:operative|as)|(?:is|are)\s+still|carr(?:y|ies)\s+on|runs?\s+(?:on|its\s+(?:own\s+)?course|to\s+(?:its|their)\s+own)|go(?:es)?\s+on|(?:is|are)\s+left\s+(?:exactly\s+|just\s+)?(?:as\s+(?:it|they)|alone|untouched|in\s+place)|unaffected|untouched|undisturbed|unchanged|just\s+as\s+(?:you|it|they)|stands?\s+(?:as\s+(?:is|signed)|independently))\b/i;
const ENDS = /\b(?:replac(?:e|es|ed|ing|ement(?=\s+(?:of|for)\b))|supersed\w*|supplant\w*|substitut(?:e|es|ed|ion)|in\s+(?:the\s+|its\s+|their\s+)?(?:place|stead|lieu)(?:\s+of)?|instead\s+of|takes?\s+(?:(?:the|its|their)\s+place|over)|(?:is|are)\s+ending|cancel(?:s|led|ed|ling)?|terminat(?:e|es|ed|ing)|ends?|ended|to\s+(?:its|an)\s+end|clos(?:es|ed)|retir(?:e|es|ed)|rolled\s+(?:up\s+)?into|fold(?:s|ed)\s+into|consolidat\w*|merg(?:e|es|ed)\s+into|converts?|void|stops?|stopped|laps(?:e|es|ed)|(?:falls?|drops?)\s+away|no\s+(?:longer|further)|extinguish\w*|discharg\w*|wound\s+up|switch(?:es|ed)?\s+off|tear(?:s|ing)?\s+up|torn\s+up|swap\w*|novat\w*|surrender\w*|ceas(?:e|es|ed)|(?:is|are|as)\s+(?:over|finished)|rescind\w*|moves?\s+(?:over\s+)?(?:from|off)|goes\s+away|stands?\s+down|runs?\s+out|picks?\s+up\s+where|expires?|wraps?\s+up|delet(?:e|es|ed))\b/i;
const FIRM_END = /\b(?:replac(?:e(?!ment\s+(?!of|for))|es|ed|ing)|supersed\w*|substitut(?:e|ed|es|ion)|in\s+(?:the\s+|its\s+|their\s+)?(?:place|stead|lieu)\b|takes?\s+(?:the|its|their)\s+place|torn\s+up|rescind\w*|picks?\s+up\s+where|swap\w*|no\s+further\s+(?:force|effect))/i;
/** The change is to a piece of the earlier paper, not the whole of it. */
const PIECE = /\b(?:only|solely|in\s+part|\d+\s+(?:of|out\s+of)\s+(?:the|its|your|their)\s+(?:\w+\s+)?\d+|following\s+(?:\w+\s+){0,2}(?:items?|lines?|products?|modules?|services?|subscriptions?|seats?|licen[cs]es?)\b|partial(?:ly)?|portion|part\s+of|to\s+the\s+extent|with\s+respect\s+to|insofar|as\s+regards|the\s+(?:rest|remainder|balance|others)|everything\s+else|(?:all|any)\s+other\s+(?:lines?|items?|modules?|products?|sites?|schedules?|services?|parts?|terms)|line\s+items?|lines?\s+\d|for\s+(?:those|these|the)\s+(?:[\w-]+\s+){0,3}(?:people|users|seats|sites?|employees|modules?|teams?)|(?:the\s+)?[\w-]+\s+(?:section|provisions|terms|schedule|module|portion|line|element|bit|piece|part|component)s?\s+(?:of|in|under|on)|\bevery\s+other\s+\w+|\balone\b|(?:schedules?|exhibits?|annex(?:es)?|appendi(?:x|ces)|section|clause)\s+[A-Z\d])/i;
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
  return ended >= 0 && clauses.some((c, i) => i !== ended && GOES_ON.test(c) && !SURVIVES.test(c) && !/\b(?:this|both|hereunder)\b/i.test(c));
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
const EARLIER_SRC = EARLIER.source;
/** A whole piece attached to a paper: a price list, a schedule, an exhibit. Swapping one out replaces a part. */
const ATTACHMENT = String.raw`(?:(?:(?:price|rate|fee|pricing|order)\s+)?(?:schedules?|exhibits?|annex(?:es|ures?)?|appendi(?:x|ces)|attachments?)|(?:price|pricing|rate|fee)\s+(?:lists?|books?|cards?|tables?)|(?:table|list)\s+of\s+(?:prices|rates|fees|charges))`;
const ATTACHMENT_OF_EARLIER = new RegExp(String.raw`\b${ATTACHMENT}\b[^;]{0,60}?\b(?:of|in|under|to|from)\s+(?:the\s+|your\s+|our\s+)?(?:${EARLIER_SRC})`, "i");
const SWAPPED_OUT = /\b(?:deleted|revoked|withdrawn|removed|struck\s+out|replac\w+|supersed\w+|substitut\w+|swapp\w+)\b/i;
/** What is changed is wording or prices inside the earlier paper: its section, its rates. The piece itself stays. */
const PART_WORDING = new RegExp(String.raw`\b(?:sections?|clauses?|paragraphs?|articles?|provisions?|pricing|prices|rates|fees|charges|wording|definitions?)\b(?:(?!\b(?:line|module|item|seat|product|order)s?\b)[^;]){0,60}?\b(?:of|in|under|to|from)\s+(?:the\s+|your\s+|our\s+)?(?:${EARLIER_SRC})`, "i");
/** A section with a replacement text: "is deleted and replaced with the text set out below". */
const NEW_TEXT = /\b(?:deleted|revoked|replac\w+|supersed\w+|substitut\w+|restated|amended|new\s+(?:wording|text|version))\b/i;
/** A quote or an offer that came to nothing. It never was an order, so nothing is replaced. */
const DEAD_QUOTE = /\b(?:quot(?:es?|ations?)|offers?|proposals?|tenders?|bids?)\b[^.]{0,80}\b(?:laps\w+|expired?|not\s+accepted|declined|withdrawn|rejected|never\s+(?:signed|accepted))\b/i;
/** One party steps out and another steps in: the paper itself goes on. */
const NEW_PARTY = /\b(?:orders?|contracts?|agreements?|subscriptions?|forms?)\b[^.;]{0,30}\b(?:is|are)\s+(?:hereby\s+)?(?:assigned|transferred|novated)\b[^.;]{0,80}\bto\s+(?!an?\s)|\breleased\s+from\b[^.;]{0,80}\bassumes?\b|\bassumes?\s+all\s+(?:of\s+)?(?:its|the|their)\s+(?:rights|obligations)\b|\bnovat\w*\b|\bsubstituted\s+for\b[^.;]{0,60}\bas\s+(?:a\s+|the\s+)?(?:party|customer|buyer|client)\b|\b(?:in\s+(?:the\s+)?place\s+of|instead\s+of)\b[^.;]{0,60}\bas\s+(?:a\s+|the\s+)?(?:party|customer|buyer|client)\b|\bbecomes?\s+(?:the|a)\s+(?:new\s+)?(?:customer|client|buyer|party)\b|\bnew\s+(?:customer|party|contracting\s+party)\b|\b(?:takes?|steps?|stepping)\s+(?:over|into)\b[^.;]{0,60}\b(?:contract|agreement|order|rights|obligations|shoes)\b[^.;]{0,60}\b(?:from|of)\b|\b(?:transfers?|assigns?)\b[^.;]{0,40}\b(?:all|its|the)\b[^.;]{0,20}\brights\b[^.;]{0,30}\bobligations\b[^.;]{0,60}\bto\b/iu;
const ENDS_BY_ITSELF = /\b(?:(?:runs?|ran|stay(?:s|ed)?|continue[sd]?|reach(?:es|ed)?|lasts?|remains?|goes)\b[^.;]{0,40}?\bend\s+of\s+(?:its|the|their)\s+(?:[\w-]+\s+)?(?:term|period|run|life)|at\s+the\s+(?:end|close)\s+of\s+(?:its|the)\s+(?:[\w-]+\s+)?(?:term|period)|on\s+(?:the\s+)?(?:expiry|expiration)\s+of|(?:term|period)\s+of\b[^.;]{0,60}?\b(?:finish(?:es)?|ends?|runs?)\s+(?:on|at|until)|(?:comes?|coming|came)\s+to\s+(?:the|its|an)\s+(?:\w+\s+)?end|(?:up\s+)?(?:to|until)\s+its\s+(?:\w+\s+)?end|has\s+(?:ended|expired|run\s+out)|(?:ended|expired)\s+(?:on|at|in)|laps(?:es|ed)\s+(?:on|at)|reach(?:es|ed)?\s+(?:the|its)\s+end|runs?\s+(?:out|to\s+its\s+end)|(?:is\s+)?(?:due|about)\s+to\s+(?:end|expire)|expires?\s+(?:on|at|in))\b/i;
/** "When order X expires, the sites ...": it runs out by itself. */
const WHEN_IT_EXPIRES = /\b(?:when|once|after|as\s+soon\s+as)\b[^.;,]{0,120}\b(?:expires?|runs?\s+out|lapses?)\b/i;
/** "Cover under order X ends on 30 June 2027": with no word about this paper it is a date, and nobody ended anything. */
const ENDS_ON_DATE = new RegExp(String.raw`\bends\s+on\s+(?:the\s+)?(?:\d|${MONTH})`, "i");
const ONLY_TO_END = /(?<!\b(?:agree[ds]?|hereby|elect(?:s|ed)|deci(?:des?|ded)|chos(?:e|en)|opt(?:s|ed)|serves?|operates?|is|are|instruct(?:s|ed)|wish(?:es)?|intends?)\s+)\bto\s+(?:(?:fully|early|also)\s+)?(?:cancel|terminate|end(?=\s+(?:the|your|our|that|its|order|contract|agreement|[A-Z\d]))|stop|close|void|surrender|retire|discontinue|cease|delete)\b/gi;
/** Added items made to end with the earlier order: both run until then. */
const SAME_END = /\b(?:end|ends|ending|expir\w+|renew\w*|fall\s+due)\b[^.;]{0,40}\b(?:(?:on|at)\s+the\s+same\s+(?:day|date|time)|together|simultaneously)\b|\bco-?termin\w*\b|\bco-?terms?\b/i;
const FOLLOWS_ON = /\b(?:stay\w*|continu\w*|renew\w*|carr(?:y|ies|ied)\s+on|follow(?:s|ing)?\s+on|picks?\s+up|another\s+(?:term|year|period))\b/i;
/** "This order takes over part of what you bought": the paper takes over, not a party. */
const PAPER_TAKES_OVER = new RegExp(String.raw`\b(?:this|the(?:\s+present)?)\s+(?:[\w-]+\s+)?${PAPER}\s+(?:\w+\s+)?takes?\s+over\b`, "i");
/** The earlier order stands but for one thing: "is not replaced, but continues with one altered provision". */
const BUT_CHANGED = /\b(?:but|with|except|save|apart)\b[^.;]{0,80}\b(?:alter\w*|chang\w*|amend\w*|modif\w*|var(?:ied|iation))\b/i;
/** "Nothing under Order Form OF-9 carries on": the order is over, however gently it is put. */
const NOTHING_LEFT = /\b(?:nothing|no\s+part|none)\b[^.;]{0,120}\b(?:carr(?:y|ies)\s+on|continues?|surviv\w+|remains?\s+(?:in\s+(?:force|effect)|payable|due)|lives?\s+on|runs?\s+on)\b/i;
/** "Nobody may terminate the existing agreement", "takes the place of nothing". */
const NOBODY_ENDS = /\b(?:nobody|no\s+one|no\s+party|neither(?:\s+(?:party|side|of\s+us))?)\b[^.;:]{0,30}\b(?:terminat\w+|cancel\w*|end|replace|supersede)\b|\b(?:takes?\s+the\s+place\s+of|replac\w+|supersed\w+|ends?|cancels?)\s+(?:nothing|none|no\s+(?:other|earlier|existing|prior|previous))\b/i;
const GIVES_WAY = /\b(?:gives?|gave|giving)\s+way\s+to\b|\b(?:receives?|gets?|is\s+given|are\s+given)\s+(?:a\s+|the\s+)?(?:new|following|revised)\s+(?:wording|text|version)\b/i;
export const isNewParty = (text: string): boolean => NEW_PARTY.test(text.replace(/\s+/g, " ")) && !PAPER_TAKES_OVER.test(text) && !/\b(?:may(?!\s+\d)|shall not|neither|without\s+(?:the\s+)?(?:prior|consent)|no\s+party|not)\b/i.test(text);

/** An order or contract named by its number: it is never passed over in silence. "Order 4000 units" names none. */
const ISSUED_PAPER = String.raw`(?:agreements?|orders?(?:\s+(?:forms?|schedules?))?|contracts?|subscriptions?|statements?\s+of\s+work|SOWs?|call-?offs?(?:\s+(?:orders?|contracts?))?|work\s+orders?|purchase\s+orders?|leases?)`;
const NUMBERED = new RegExp(String.raw`\b${ISSUED_PAPER}\s+(?:\(\s*)?(?:(?:nos?\.?|number|ref\.?|#)\s*[A-Z\d][\w/-]*\d|[A-Z]{1,8}(?:[-/][A-Z\d]+)*[-/]?\d{2,}[\w/-]*)`, "i");
/** "Schedule C is deleted and the attached one inserted" as an order to the editor: "Delete Schedule C and insert ...". */
const SWAP_ORDERED = new RegExp(String.raw`\b(?:delete|remove|withdraw|replace|take\s+out)\s+(?:the\s+)?${ATTACHMENT}\b[^;]{0,60}?\b(?:and\s+(?:insert|put|use|substitute|replace)|with)\b[^;]{0,30}?\b(?:attached|new|revised|following|annexed|enclosed)\b`, "i");
/** This paper's own number, from its "Order Form No.: KL-3100" line. */
const OWN_NUMBER = /^\W*(?:(?:this\s+)?(?:order(?:\s+form)?|quote|agreement|contract|document|sow|reference)\s*)?(?:no\.?|number|ref(?:erence)?\.?|id|#)\s*[:.]*\s*([A-Z]{1,8}[-/]?[\w/-]*\d[\w/-]*)\W*$/i;

/** "Clause 1: Clean slate" at the start of a sentence is this paper's own numbering, not a piece of another. */
const tidy = (raw: string): string => raw.replace(/[*_`]+/g, "").replace(/\s+/g, " ").replace(/^\s*(?:clause|section|article|part|item)\s+\d+(?:\.\d+)*\s*[:.)]\s*/i, "");
/** The whole set of prices, not one of them: "the pricing in", "the fees and rates set out in", "all prices under". */
const ALL_PRICES = String.raw`(?:(?:all\s+(?:of\s+)?)?(?:the|your|our|its)|all)\s+(?:(?:annual|subscription|unit|list|agreed|current|licen[cs]e)\s+)?(?:pricing|prices|rates|fees|charges|tariffs)(?:\s*(?:,|and|,\s*and)\s+(?:the\s+)?(?:pricing|prices|rates|fees|charges|tariffs)){0,2}`;
const STANDS = String.raw`(?:\s+(?:stated|set\s+out|set\s+forth|given|listed|shown|agreed|contained|printed|payable|named))?`;
const HERE = String.raw`(?:(?:in|of|under|on)\s+th(?:is|ese)\b|herein|below|here\b|attached|hereto)`;
/** "The fees and rates in X are replaced by the fees and rates in this order": every priced line gets a new price. */
const PRICES_REPLACED = new RegExp([
  String.raw`\b${ALL_PRICES}${STANDS}\s+(?:in|of|under|from)\s+(?:the\s+|your\s+|our\s+)?(?:${EARLIER_SRC})[^;.]{0,80}?\b(?:is|are|shall\s+be|will\s+be)\s+(?:hereby\s+)?(?:replaced|superseded|substituted)\s+(?:in\s+full\s+)?(?:by|with)\s+(?:${ALL_PRICES}|those|the\s+ones)${STANDS}\s+${HERE}`,
  String.raw`\b${ALL_PRICES}${STANDS}\s+${HERE}[^;.]{0,60}?\b(?:replaces?|supersedes?|takes?\s+the\s+place\s+of|(?:is|are)\s+(?:substituted\s+for|in\s+place\s+of))\s+(?:${ALL_PRICES}|those|the\s+ones)${STANDS}\s+(?:in|of|under|from)\s+(?:the\s+|your\s+|our\s+)?(?:${EARLIER_SRC})`,
].join("|"), "i");

/** Only the signed paper counts: promises left out of it bind nobody, side agreements do not exist, drafts fall away. */
const SAID = String.raw`(?:statements?|promises?|inducements?|assurances?|representations?|undertakings?|warrant(?:y|ies)|commitments?|declarations?|understandings?|proposals?|drafts?|offers?|presentations?|letters?\s+of\s+intent|declarations?\s+of\s+intent|notes|correspondence|e-?mails)`;
const THE_PAPER = String.raw`(?:this\s+(?:[\w-]+\s+){0,2}?${PAPER}|this\s+(?:document|text)|it|here|herein|the\s+(?:signed|written)\s+(?:text|document|${PAPER}))`;
const ONLY_SIGNED = new RegExp([
  String.raw`\bno(?:ne\s+of\s+the)?\s+(?:\w+\s*,?\s+(?:or\s+)?){0,4}?${SAID}\b[^.;]{0,120}?\b(?:not\s+(?:\w+\s+)?(?:contained|written|set\s+out|recorded|included|stated|repeated|found)|left\s+out|outside)\b[^.;]{0,30}?\b${THE_PAPER}\b[^.;]{0,40}?\b(?:binds?|binding|(?:any|no)\s+(?:force|effect)|valid|counts?|relied)`,
  String.raw`\b${SAID}\b[^.;]{0,80}?\b(?:not\s+(?:\w+\s+)?(?:contained|written|set\s+out|recorded|included|stated|repeated|found)|left\s+out)\b[^.;]{0,30}?\b${THE_PAPER}\b[^.;]{0,20}?\b(?:(?:have|has)\s+no|(?:are|is|shall|do|does)\s+not)\b[^.;]{0,20}?\b(?:force|effect|bind(?:ing)?|valid|count)`,
  String.raw`\bonly\s+(?:what\s+(?:is|stands)\s+(?:\w+\s+)?in\s+${THE_PAPER}|${THE_PAPER})\s+(?:counts|binds|applies|matters|is\s+binding|can\s+be\s+relied\s+(?:up)?on)\b`,
  String.raw`\b(?:there\s+(?:are|is|have\s+been|were)|(?:have|has|made|we\s+have)\s+)\s*(?:no|none)\s+(?:\w+\s+)?(?:(?:oral|verbal|side|collateral|ancillary)\s+)*(?:oral|verbal|side|collateral|ancillary)\s+(?:\w+\s+)?(?:agreements?|arrangements?|promises?|deals?|understandings?)\b|\bno\s+(?:(?:oral|verbal|side|collateral|ancillary)\s+)+(?:agreements?|arrangements?|promises?)\s+(?:exists?|(?:have|has)\s+been\s+made|(?:were|was)\s+made|(?:are|is)\s+(?:valid|binding))\b|\b(?:oral|verbal|side|collateral|ancillary)\s+(?:collateral\s+|ancillary\s+|side\s+)?(?:agreements?|arrangements?|promises?)\s+(?:(?:have|has)\s+not\s+been\s+made|(?:do|does)\s+not\s+exist|were\s+not\s+made|are\s+not\s+(?:valid|binding))\b`,
  String.raw`\b(?:earlier|previous|prior|preceding|former)\s+(?:\w+\s*,?\s+(?:and\s+)?){0,3}?${SAID}\b[^.;]{0,80}?\b(?:los(?:e|es)\s+(?:their|its|all|any)\s+(?:\w+\s+)?(?:meaning|effect|force|validity)|fall(?:s)?\s+away|laps(?:e|es)|(?:are|become|is)\s+(?:void|of\s+no\s+(?:effect|force)))\b[^.;]{0,30}\b(?:signature|signing|signed|once|upon|with)\b`,
  String.raw`\b${SAID}\b[^.;]{0,160}?\b(?:form|are|is|be)\s+(?:no|not\s+(?:a\s+)?)\s*part\s+of\s+${THE_PAPER}\b`,
].join("|"), "i");

/** "Once X has expired, the machines still need service, and this order supplies it": the need goes on and this paper meets it. */
const RUN_OUT = /\b(?:expires?|expired|runs?\s+out|run\s+out|ran\s+out|lapses?|lapsed|ends?|ended|comes?\s+to\s+(?:an|its)\s+end|has\s+come\s+to\s+(?:an|its)\s+end|finish(?:es|ed)?)\b/i;
const STILL_NEEDED = /\bstill\s+(?:need|require|want|have\s+to|has\s+to|must|requires|needs)\b|\bneeds?\b[^.;]{0,50}\b(?:goes\s+on|go\s+on|continues?|remains?)\b|\b(?:continues?|goes\s+on|go\s+on)\s+(?:to\s+(?:need|require)|needing|requiring)\b/i;
const THIS_SUPPLIES = new RegExp(String.raw`\bthis\s+(?:[\w-]+\s+){0,2}?${PAPER}\s+(?:\w+ly\s+|now\s+|then\s+)?(?:provides?|supplies|supply|meets|covers|serves|delivers|secures|sees\s+to|takes\s+care\s+of|fills|answers)\b`, "i");
const needGoesOn = (text: string): boolean => STILL_NEEDED.test(text) && THIS_SUPPLIES.test(text);

/** The kind of one sentence, or null when it says nothing about an earlier paper. */
export function relationOf(raw: string, after = ""): Relation | null {
  // A section deleted and written anew: its name, or the new text, says whether it lists what was sold.
  const swap = sectionSwap(raw, after);
  if (swap !== null) return swap.kind;
  // "X is amended so that Customer may terminate on notice": what is done counts, not what is allowed beside it.
  const done = besideRights(raw);
  const beside = done === null ? null : kindOfSentence(done);
  if (beside !== null && beside !== "relation_unclear") return beside;
  const kind = kindOfSentence(raw);
  // "May replace", "has the option to extend", "at its election": nothing has been done to the paper yet.
  return kind !== null && DONE_TO_PAPER.has(kind) && (done !== null || onlyAllowed(raw)) ? "relation_unclear" : kind;
}

/** "X runs to the end of its term;" and then "this order continues the services from the next day": read as one statement. */
function readOn(text: string, kind: Relation | null, next: string): Relation | null {
  const labelled = underItsStatus(text, next);
  if (labelled !== undefined) return labelled;
  if (kind === "relation_unclear" && THIS_SUPPLIES.test(next) && needGoesOn(`${text} ${next}`) && !NOT_ENDED.test(next) && !EARLIER.test(next.replace(THIS, " ")) && RUN_OUT.test(text) && !onlyAllowed(text)) return "renews_earlier_paper";
  if (kind !== "relation_unclear" || !/^\W*(?:[\d.]+\s+)?this\b/i.test(next) || onlyAllowed(next)) return kind;
  const both = `${text.replace(/[.;\s]+$/, "")}; ${next.trim()}`;
  return carriesOnAfter(both, PAPER) && relationOf(both) === "renews_earlier_paper" ? "renews_earlier_paper" : kind;
}

/** "Prior order: Order Form KL-9, dated 3 May" and on the next line "Status: replaced in full by this order". */
const PAPER_LINE = new RegExp(String.raw`^\W*(?:[\d.]+\s+)?(?:prior|previous|earlier|existing|current|original|old|former|preceding)\s+(?:[\w-]+\s+)?${PAPER}\s*:\s*(\S.*)$`, "i");
const STATUS_LINE = /^\W*(?:[\d.]+\s+)?(?:(?:its|current|new)\s+)?(?:status|effect|outcome|result|treatment|consequence)\s*:\s*(\S.*)$/i;
const NOT_YET = /\b(?:to\s+be|will|may|might|if|unless|pending|proposed|planned|subject\s+to|under\s+review)\b/i;
function underItsStatus(text: string, next: string): Relation | undefined {
  const paper = PAPER_LINE.exec(tidy(text))?.[1];
  const status = STATUS_LINE.exec(tidy(next))?.[1]?.replace(/[.\s]+$/, "");
  if (paper === undefined || status === undefined || !EARLIER.test(paper)) return undefined;
  if (NOT_YET.test(status)) return "relation_unclear";
  const verb = /^(?:stays?|remains?|continues?|runs?|ends?|expires?|is|are|keeps?|goes|carries)\b/i.test(status) ? "" : "is ";
  const kind = relationOf(`${paper.replace(/[.;,\s]+$/, "")}, ${verb}${status}.`) ?? "relation_unclear";
  // "Superseded by Order Form Y", or only "terminated": ended, but not by this paper.
  return kind === "runs_alongside" || /\b(?:this|hereby|herein|hereunder)\b/i.test(status) ? kind : "relation_unclear";
}

const DONE_TO_PAPER: ReadonlySet<Relation> = new Set<Relation>(["replaces_earlier_paper", "replaces_part", "renews_earlier_paper", "amends_earlier_paper"]);
function kindOfSentence(raw: string): Relation | null {
  // "governed solely by this Order Form" limits nothing in the earlier paper.
  const text = tidy(raw).replace(/\b(?:solely|only|exclusively)\s+(?:by|under|in)\s+(?=th(?:is|ese)\b)/gi, "by ").replace(/\bwithout\s+(?:any|a)\s+(?:prior|previous|earlier|separate|new)\s+(?:order|agreement)\b/gi, " ");
  // The clause about concurrent users, sessions or offers is about use, not paper.
  if (/\bconcurrent(?:ly)?[- ](?:users?|sessions?|connections?|licen[cs]es?|seats?|calls?|streams?|jobs?|requests?|access|log-?ins?|devices?|builds?|projects?|agents?|viewers?|usage)\b/i.test(text)) return null;
  // "Section 4 receives a new wording": an amendment need not name its paper again.
  if (GIVES_WAY.test(text) && /^\W*(?:[\d.]+\s+)?(?:section|clause|article|paragraph)\s+\w+/i.test(text)) return "amends_earlier_paper";
  if (SWAP_ORDERED.test(text) && !onlyAllowed(text)) return "replaces_part";
  if (ONLY_SIGNED.test(text) && !new RegExp(String.raw`\b${ISSUED}\s+${CODE}`, "i").test(text.replace(THIS, " ")) && !onlyAllowed(text)) return "entire_agreement";
  if (!ANY_PAPER.test(text)) return null;
  if (isNewParty(text) || (DEAD_QUOTE.test(text) && !/\b(?:replac|supersed|cancel|terminat)\w*/i.test(text))) return null;
  // A heading names the subject and says nothing yet.
  if ((text.match(/\p{L}{2,}/gu) ?? []).length <= 4 && !/\b(?:renewal of|amendment|change order|variation)\b/i.test(text)) return null;
  const rest = text.replace(THIS, " ");
  const here = rest !== text || /\b(?:here|herein|hereby|below|attached|above|(?:sign|accept|approv|agree)\w*\s+this)\b/i.test(text);
  const earlier = EARLIER.test(rest);
  const named = NAMED.test(rest);
  const coded = new RegExp(String.raw`\b${ISSUED}\s+${CODE}`, "i").test(rest) || /\bdated\b/i.test(rest);

  if (/\b(?:controls?|prevails?|takes? (?:precedence|priority))\s+over\b/i.test(text)) return "order_of_precedence";
  if (CONFLICT.test(text) && WINS.test(text) && !/\bconflicts? of (?:law|interest)/i.test(text)) return "order_of_precedence";
  if (!coded && ((WHOLE.test(text) && (here || SETS_ASIDE.test(text) || /\bparties\b/i.test(text))) || (TALK.test(text) && SETS_ASIDE.test(text) && here)) && !ONLY_THIS.test(text)) return "entire_agreement";

  if ((earlier || named) && /\b(?:term|agreement|contract|order)\b[^.;]{0,60}\b(?:is|are)\s+(?:hereby\s+)?extended\b/i.test(rest)) return "amends_earlier_paper";
  const refused = NOT_ENDED.test(text) || NOBODY_ENDS.test(text);
  const left = text.replace(new RegExp(NOT_ENDED.source, "gi"), " ").replace(new RegExp(NOBODY_ENDS.source, "gi"), " ").replace(/\b(?:remains?|stays?|left|is|are)\s+in\s+place\b/gi, " ").replace(/\b(?:end|termination|closing)\s+dates?\b/gi, " ").replace(/\bonly\s+(?=this\b)/gi, " ");
  const firm = FIRM_END.test(left);
  const ends = firm || (ENDS.test(left) && !OWN_END.test(text));
  const onward = GOES_ON.test(text);
  if (!refused && earlier && NOTHING_LEFT.test(text)) return "replaces_earlier_paper";
  // A right to replace it one day: nothing has ended.
  if (!refused && earlier && ends && onlyAllowed(text)) return "relation_unclear";
  if (!refused && earlier && PRICES_REPLACED.test(text)) return "replaces_part";
  // The paper is only the place where something stands: "the price in X is replaced" changes a price, not X.
  // "The first period of X ends on 30 June; this order continues ...": the period is X's own, so X runs out.
  const runsOut = /\b(?:term|period)\s+of\b/i.test(text) && carriesOnAfter(text, PAPER);
  const touched = refused || !earlier || runsOut ? null : touchedIn(rest, EARLIER_SRC);
  if (touched !== null) return touched === "part" ? "replaces_part" : touched === "unclear" ? "relation_unclear" : "amends_earlier_paper";
  if (earlier && /\b(?:agrees?|hereby|shall)\b[^.;]{0,30}\bextends?\b/i.test(text)) return "amends_earlier_paper";
  if (earlier && new RegExp(String.raw`\badds?\s+(?:\S+\s+){1,5}?to\s+(?:the\s+|your\s+)?(?:${EARLIER_SRC})`, "i").test(text)) return "amends_earlier_paper";
  if (earlier && /\b(?:keeps?|retains?)\s+(?:the\s+|its\s+|your\s+)?\S/i.test(text) && /\b(?:and|also)\b[^.;]{0,30}\b(?:buys?|orders?|adds?|purchases?|takes?)\b/i.test(text)) return "runs_alongside";
  if (earlier && PAPER_TAKES_OVER.test(text) && PIECE.test(text)) return "replaces_part";
  // Only a section or the prices of the earlier paper change; the order itself stands.
  if (refused && earlier && BUT_CHANGED.test(text)) return "amends_earlier_paper";
  if (!refused && earlier && new RegExp(String.raw`\bg(?:ives?|ave)\s+way\s+to\s+th(?:is|ese|e\s+present)\b`, "i").test(text) && !PIECE.test(withoutItsPapers(text))) return "replaces_earlier_paper";
  // The whole price list, schedule or exhibit is swapped for another: that piece ends, the rest of the order goes on.
  if (!refused && earlier && ATTACHMENT_OF_EARLIER.test(text) && (SWAPPED_OUT.test(text) || GIVES_WAY.test(text))) return "replaces_part";
  if (GIVES_WAY.test(text) && earlier && /\b(?:figures|prices?|pricing|rates?|fees?|charges?|sections?|clauses?)\b/i.test(text)) return "amends_earlier_paper";
  if (!refused && earlier && NEW_TEXT.test(text) && PART_WORDING.test(text)) return "amends_earlier_paper";
  // "Document amended: Order Form OF-9 (1 May 2027)": a label line.
  if (/^\W*(?:[\d.]+\s+)?(?:document|contract|agreement|order(?: form)?)\s+(?:amended|varied|modified|changed)\s*:/i.test(text)) return "amends_earlier_paper";
  if (!firm && earlier && SAME_END.test(text)) return "runs_alongside";
  // The earlier order runs its course and this one takes over on the next day: a renewal, not a replacement.
  // Someone has to carry on, and it has to be this paper or the services under it: "X, which continues to its own end
  // date" leaves two live orders. "Ends early" is no renewal.
  const beside = BESIDE.test(text);
  const apart = refused || beside || /\b(?:no|without)\s+(?:any\s+)?(?:effect|bearing|impact|influence)\b/i.test(text);
  const early = endsEarly(text);
  if (!apart && !early && earlier && RUN_OUT.test(text) && needGoesOn(text) && !/\b(?:replac|cancel|terminat|supersed)\w*/i.test(text)) return "renews_earlier_paper";
  if (!apart && !early && earlier && !/\b(?:replac|cancel|terminat|supersed)\w*/i.test(text)) {
    if (!onlyAllowed(text) && saysRenewal(text, PAPER)) return "renews_earlier_paper";
    if (!firm && ((ENDS_BY_ITSELF.test(text) && carriesOn(text, PAPER)) || carriesOnAfter(text, PAPER))) return "renews_earlier_paper";
  }
  if (!apart && early && earlier && ends && carriesOn(text, PAPER)) return "replaces_earlier_paper";
  const piece = PIECE.test(withoutItsPapers(left).replace(NOT_PIECE, " "));
  const restStands = /\b(?:all\s+(?:of\s+the\s+)?other|every\s+other\s+(?:particular|respect|way)|all\s+other\s+respects|everything\s+else|except\s+as|save\s+as|otherwise)\b[^;]{0,120}\b(?:remain|stay|continue|unchanged|unaltered|unaffected|apply|stand|same)\w*/i.test(text)
    || ((earlier || named || /\bthe\s+(?:agreement|contract|retainer|lease|order)\b/i.test(rest)) && /\b(?:in\s+(?:every|all)\s+other\s+respects?\b[^;]{0,60}\b(?:stands?|remains?|continues?|unchanged)|nothing\s+else\s+(?:in|about|under)\b[^;]{0,60}\b(?:altered|changed|changes|affected))\b/i.test(text));

  if (!refused && ATTACHMENT_OUT.test(text)) return "replaces_part";
  if ((firm || (ends && piece)) && (earlier || named) && piece && !ONLY_THIS.test(text)) return earlier || onward || firm ? "replaces_part" : "relation_unclear";
  if ((earlier || named || THAT.test(rest)) && !refused && !beside && !restStands && endsOnePartKeepsAnother(left)) return "replaces_part";
  if (restStands) return "amends_earlier_paper";
  if (refused && (earlier || (named && here))) return /\bonly\b/i.test(text) && ADJUSTED.test(text) ? "amends_earlier_paper" : "runs_alongside";
  // "If Customer cancels the earlier order, this one ends too": nothing has ended yet.
  if (ends && earlier && /^\W*(?:[\d.]+\s+)?(?:if|should|where|in\s+case|in\s+the\s+event)\b/i.test(text)) return "relation_unclear";
  if (firm && earlier) return "replaces_earlier_paper";
  if (beside && (earlier || named || /\b(?:orders?|engagements?|contracts?|agreements?|subscriptions?)\b/i.test(rest))) return "runs_alongside";
  // "Order X expires on 30 June 2027": a date, not a replacement. What follows it is said elsewhere or not at all.
  if (ends && earlier && !early && (ENDS_BY_ITSELF.test(text) || WHEN_IT_EXPIRES.test(text) || (ENDS_ON_DATE.test(text) && rest === text && !/\b(?:hereby|agree\w*|new|early)\b/i.test(text))) && !/\b(?:cancel|terminat|clos|stop)\w*/i.test(text.replace(/\bat\s+the\s+close\s+of\b/gi, " "))) return "relation_unclear";
  // "A plan to cancel X", "free to end X": an infinitive is no act, unless somebody agreed or decided on it.
  if (ends && earlier && !USED.test(text) && !ENDS.test(left.replace(ONLY_TO_END, " "))) return "relation_unclear";
  if (ends && earlier) return onward ? "relation_unclear" : "replaces_earlier_paper";
  if (earlier && onward) return "runs_alongside";
  if (/\b(?:both|the two|all three)\s+(?:[\w-]+\s+){0,2}/i.test(text) && onward && new RegExp(String.raw`\b(?:both|the two|all three)\s+(?:[\w-]+\s+){0,2}${PAPER}`, "i").test(text)) return "runs_alongside";
  if ((earlier || (named && here && !/\b(?:may|shall|will)\b/i.test(text))) && ((CHANGED.test(text) && earlier) || ADJUSTED.test(text)) && !/\b(?:executed|signed)\s+(?:in|by)\s+(?:counterparts|electronic|both)/i.test(text)) return "amends_earlier_paper";
  if (/^\W*(?:[\w.]+\s+){0,4}?(?:amendment|variation|change\s+order|modification)\b[^.;]{0,30}\b(?:to|of|no\.?|\d)/i.test(text) && text.length < 220 && !/\b(?:may|shall|will|must|executed)\b/i.test(text)) return "amends_earlier_paper";
  if (firm && named && here) return "replaces_earlier_paper";
  // Nothing above was sure. Any other paper named beside a word for ending, going on or adding is worth a read.
  const other = earlier || named || THAT.test(rest);
  const moves = ENDS.test(left) || onward || beside || refused || CHANGED.test(text) || /\b(?:swap\w*|switched off|torn up|close[sd]? down|knocks? out|last (?:one|payment|invoice)|go with|modified)\b/i.test(text);
  return OLD_PAPER.test(rest) || NUMBERED.test(rest) || (other && moves && !OWN_END.test(text) && !OWN_TERMS.test(text)) ? "relation_unclear" : null;
}

/** The only papers a sentence numbers are this one's own. */
function namesOnly(text: string, own: readonly string[]): boolean {
  const codes = [...text.matchAll(/\b[A-Z]{1,8}[-/][\w/-]*\d[\w/-]*/g)].map((m) => m[0].toLowerCase());
  return codes.length > 0 && codes.every((c) => own.includes(c)) && !OLD_PAPER.test(text);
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
const isOptional = (t: string): boolean => OPTIONAL.test(t) || onlyAllowed(t);
const FIGURE = String.raw`(?:[$€£]?\s?\d[\d,.]*|${MONTH}|one|two|three|four|five|six|seven|eight|nine|ten|twelve|the\s+(?:first|second|third|last))`;
/** "from 1,500 to 2,200", "reads 52,000 in lieu of 40,000", "read as £2m and not £1m", "two months rather than one". */
const RESET = new RegExp(String.raw`\bfrom\s+${FIGURE}\b[^;]{0,50}?\bto\s+${FIGURE}|\b(?:reads?|read\s+as|is|be|becomes?)\s+${FIGURE}[^;]{0,40}?\b(?:in\s+lieu\s+of|instead\s+of|rather\s+than|and\s+not|not)\s+${FIGURE}`, "i");
/** "Schedule 3 is withdrawn and the revised Schedule 3 takes effect instead": both halves in one sentence. */
const ATTACHMENT_SWAP = new RegExp(String.raw`\b${ATTACHED}\b[^;]{0,80}?\b(?:is|are|hereby)\s+(?:[\w-]+\s+){0,2}?${SWAPPED}\b[^;]{0,120}?\b(?:attached|annexed|enclosed|revised|new|instead|replaced\s+(?:with|by)|in\s+its\s+place|stands?\s+in)\b`, "i");
const WHOLE_PAPER = /\b(?:in\s+(?:its|their)\s+entirety|together\s+with\s+all|as\s+a\s+whole|in\s+full|all\s+(?:of\s+)?(?:its|the)\s+(?:schedules|exhibits|lines|sites))\b/i;
/** "The 30 Team seats on SO-17702", "Lot 2 of that call-off", "the visits listed in your 2024 agreement": a piece, then its paper. */
const PIECE_THEN_PAPER = new RegExp(String.raw`\b${PART}\b[^.;]{0,50}?\b(?:of|on|under|in|to|from|off|out\s+of)\s+(?:(?:the|your|our|that|its)\s+)?(?:[\w’'&-]+\s+){0,5}?(?:${PAPER}\b|[A-Z]{1,8}-)|\b(?:off|out\s+of|from)\s+(?:(?:the|your|our|that)\s+)?(?:[\w’'&-]+\s+){0,4}?(?:${PAPER}\b|[A-Z]{1,8}[-/]|it\b)`, "i");

/** A thing inside the paper is changed, by name: no later sentence makes the paper itself end. */
const earlierThing = (t: string): boolean => PART_WORDING.test(t) || touchedIn(t.replace(THIS, " "), EARLIER_SRC) === "thing";

/**
 * Reads the sentences of one document together. A sentence alone can look like a whole replacement ("we will stop the
 * terrace visits in your 2024 agreement"); the next one ("the other areas carry on") shows it is a part. Two facts
 * decide: a named piece of an earlier paper leaves it, and a paper that goes on cannot have ended. Document order.
 */
export function relationsOf(texts: readonly string[], after: readonly string[] = []): (Relation | null)[] {
  const clean = texts.map(tidy);
  const kinds = texts.map((t, i) => {
    const kind = readOn(t, relationOf(t, after[i] ?? ""), texts[i + 1] ?? "");
    // The status line speaks of the paper named on the line above it, and says no more on its own.
    return kind === null ? null : underItsStatus(texts[i - 1] ?? "", t) ?? kind;
  });
  // A section deleted and written anew is settled by its name or its new text (section_swap.ts).
  const swapped = texts.map((t, i) => sectionSwap(t, after[i] ?? "") !== null);
  const defined = clean.flatMap((t) => [...t.matchAll(/\((?:the\s+|together,?\s+the\s+)?["“]([^"”]{3,40})["”]\)/gi)].map((m) => m[1] ?? "")).filter((n) => !/\b(?:customer|client|supplier|provider|vendor|contractor|services?|seller|buyer|party|parties)\b/i.test(n));
  // Only a paper with a date or a number behind it, or "retainer", "lease"; "the Agreement" is often this one.
  const isDefined = (t: string): boolean => defined.some((n) => t.includes(n));
  const codes = clean.map(codesIn);
  const names = clean.map((t) => { const r = t.replace(THIS, " "); return EARLIER.test(r) || codesIn(r).length > 0 || isDefined(r); });
  const settled = (k: Relation | null): boolean => k === "order_of_precedence" || k === "entire_agreement" || k === "replaces_part" || k === "renews_earlier_paper";
  const out = [...kinds];

  const changesPaper = clean.some((t) => /\b(?:amendment|variation|addendum|deed\s+of\s+variation|change\s+(?:order|notice|note|request|control)|modification)\b/i.test(t)) || defined.length > 0;
  clean.forEach((t, i) => {
    if (swapped[i]) return;
    if (changesPaper && !isOptional(t) && ATTACHMENT_SWAP.test(t)) { out[i] = "replaces_part"; return; }
    // Read alone these are sure: a renewal, new wording for a section, added items that end with the earlier order.
    if (kinds[i] === "renews_earlier_paper" || (kinds[i] === "amends_earlier_paper" && earlierThing(t)) || (kinds[i] === "runs_alongside" && SAME_END.test(t))) return;
    if ((settled(kinds[i] ?? null) && !WHOLE_PAPER.test(t)) || isOptional(t) || NOT_ENDED.test(t)) return;
    const reachable = names[i] || BACK.test(t) || NAMED.test(t.replace(THIS, " ")) || (changesPaper && /\b(?:the|our|your)\s+(?:contract|agreement|lease|retainer|order)\b/i.test(t));
    if (reachable && RESET.test(t) && !/\b(?:this|renewal)\b/i.test(t)) out[i] = "amends_earlier_paper";
    else if (WHOLE_PAPER.test(t) && kinds[i] === "replaces_part" && /\b(?:together\s+with|including)\s+all\b/i.test(t)) out[i] = "replaces_earlier_paper";
    else if (/\b(?:is|are|was)\s+not\b/i.test(t)) return;
    else if (reachable && kinds[i] !== "runs_alongside" && !(kinds[i] === "replaces_earlier_paper" && PAPER_TAKES_OVER.test(t)) && !WHOLE_PAPER.test(t) && OUT.test(t.replace(/\b(?:end|expiry|termination)\s+dates?\b|\bexpires?\s+on\b/gi, " ")) && PIECE_THEN_PAPER.test(t.replace(THIS, " ").replace(NOT_PIECE, " ")) && !BESIDE.test(t) && !SURVIVES.test(t) && (names[i] || BACK.test(t))) out[i] = "replaces_part";
  });

  // What goes on: "SO-17702 otherwise runs to its own end date". Pair it with the nearest ending of the same paper.
  clean.forEach((t, i) => {
    const kind = out[i] ?? null;
    if (settled(kind) || kind === "amends_earlier_paper" || kind === "replaces_earlier_paper") return;
    if (!STAYS.test(t) && !GOES_ON.test(t)) return;
    if ((NOT_ENDED.test(t) && !/\bno\s+other\s+part|not\s+(?:affected|touched|changed)/i.test(t)) || BESIDE.test(t) || SURVIVES.test(t) || isOptional(t)) return;
    const rest = t.replace(THIS, " ");
    if (!names[i] && !BACK.test(rest) && !/\b(?:rest|remainder|remaining|others?|everything\s+else|nothing\s+else)\b/i.test(rest)) return;
    if (rest !== t && !names[i]) return;
    const pair = [i - 1, i + 1, i - 2, i + 2, i + 3, i - 3].find((j) => {
      const k = out[j] ?? null;
      const other = clean[j];
      if (other === undefined || k === "amends_earlier_paper" || k === "renews_earlier_paper" || k === "runs_alongside" || k === "order_of_precedence" || k === "entire_agreement") return false;
      // One of the two must name the paper: "the rest stays available" after a rollover clause is about a balance.
      if (!names[i] && !names[j]) return false;
      if (k !== "replaces_part" && (!OUT.test(other) || isOptional(other) || NOT_ENDED.test(other) || WHOLE_PAPER.test(other) || SURVIVES.test(other) || !(names[j] || BACK.test(other) || names[i]) || (k !== "replaces_earlier_paper" && Math.abs(j - i) > 1))) return false;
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
    if (swapped[i] || out[i] !== "amends_earlier_paper" || !(STAYS.test(t) || GOES_ON.test(t)) || RESET.test(t) || !/\b(?:save|except|otherwise|other|nothing\s+else|remaining|rest|balance)\b/i.test(t)) return;
    const before = out.slice(Math.max(0, i - 4), i).filter((k) => k === "replaces_part" || (k === "amends_earlier_paper"));
    const changed = clean.slice(Math.max(0, i - 4), i).some((c, j) => out[Math.max(0, i - 4) + j] === "amends_earlier_paper" && (RESET.test(c) || ADJUSTED.test(c)));
    if (before.includes("replaces_part") && !changed) out[i] = "replaces_part";
  });

  // A list of changes: "the guarantee in Section 5.3 is increased from $120,000 to $165,000" beside an amended term.
  clean.forEach((t, i) => {
    if (out[i] === null && RESET.test(t) && !isOptional(t) && !/\b(?:this|renewal|year)\b/i.test(t) && [i - 1, i + 1].some((j) => out[j] === "amends_earlier_paper")) out[i] = "amends_earlier_paper";
  });
  // Never silent on an earlier paper: a sentence that names one beside a word for ending, changing or going on is listed.
  clean.forEach((t, i) => {
    if (out[i] === "runs_alongside" && SURVIVES.test(t) && !BESIDE.test(t) && !NOT_ENDED.test(t)) out[i] = null;
    if (out[i] !== null || !names[i] || SURVIVES.test(t) || isOptional(t)) return;
    if (OUT.test(t) || STAYS.test(t) || RESET.test(t) || LOOSE.test(t)) out[i] = "relation_unclear";
  });
  const own = texts.map((t) => OWN_NUMBER.exec(t)?.[1]?.toLowerCase()).filter((c) => c !== undefined);
  return out.map((k, i) => (k === "relation_unclear" && namesOnly(texts[i] ?? "", own) ? null : k));
}
