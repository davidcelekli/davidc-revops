/**
 * Terms that change ARR, revenue timing, billing, renewals, what is delivered, upgrades or day-to-day operations.
 * Two layers. Known terms: each rule names the term, what it can affect and the question to settle. Fallback: every
 * other sentence that sets an obligation about something commercial, and every sentence under a "special terms"
 * heading, goes on a list to read. Nothing here says what the effect is worth, or how revenue must be recognised:
 * the sentence, its page and its figures are given, and a person decides. Pure.
 */
import type { DocumentJson, Page } from "./model.ts";
import { RELATION_ASKS, relationsOf } from "./relations.ts";
import { findDates, findDays, findDuration, findMoney, findPercent } from "./values.ts";
import type { DateOrder, ValueMatch } from "./values.ts";

export const AFFECTS = ["arr", "revenue", "billing", "renewal", "delivery", "upgrades", "operations"] as const;
export type Affects = (typeof AFFECTS)[number];

export interface TermHit {
  page: number;
  start: number;
  end: number;
  /** The whole sentence as written. */
  text: string;
  section?: string;
  /** Every figure in the sentence, as read: amounts, percents, periods and dates. */
  figures?: string[];
}
export interface KnownTerm extends TermHit { term: string; affects: Affects[]; ask: string }
export interface UnclassifiedTerm extends TermHit {
  /** A guess from the words used, to sort the reading; empty when the words give none. */
  may_affect: Affects[];
  why: "special_terms_section" | "commercial_obligation" | "commercial_statement";
}
export interface TermReview {
  known: KnownTerm[];
  /** The fallback: no rule knows these. Read each one. */
  unclassified: UnclassifiedTerm[];
  /** Obligations with nothing commercial in their words: kept apart, so that they are never lost. */
  other: TermHit[];
  sentences: number;
}

interface Rule { term: string; affects: Affects[]; all: RegExp[]; none?: RegExp; ask: string }

const FEE = /\b(?:fees?|prices?|pricing|rates?|charges?|subscription|licen[cs]es?|amounts?)\b/i;
const USAGE = /\b(?:usage|consumption|overages?|excess|exceeds?|exceeded|exceeding|allowance|allotment|quota|committed volume|usage limits?|usage tiers?|usage caps?)\b/i;
const CHANGE_OK = /\b(?:may|will|shall|can|are|is|must|entitled|right)\b/i;

/** [pack default] One rule per term. `all` must each match the sentence; `none` drops it. */
const RULES: Rule[] = [
  // Price and ARR
  { term: "overage", affects: ["arr", "revenue", "billing"], all: [USAGE, /\b(?:overages?|excess|exceed\w*|above|beyond|over)\b/i, /\b(?:charg\w*|bill\w*|invoic\w*|fees?|rates?|pay\w*|pric\w*)\b|[$€£]/i], none: /\b(?:liabilit|damages|late)\w*/i, ask: "Rate, unit, how usage is measured and when it is billed? Usage above the commitment is not contracted ARR." },
  { term: "automatic_tier_upgrade", affects: ["arr", "billing", "upgrades"], all: [/\b(?:automatic(?:ally)?|auto-?)\s*(?:be\s+)?(?:upgrad\w*|mov\w*|increas\w*|convert\w*|adjust\w*|bump\w*|transition\w*)\b|\b(?:upgraded|moved|converted)\s+automatically\b/i, /\b(?:tier|plan|package|edition|level|usage|seats?|users?|licen[cs]es?|paid)\b/i], ask: "What triggers the move, from when, at what price, and can the customer refuse?" },
  { term: "true_up", affects: ["arr", "billing"], all: [/\btrue-?\s?(?:up|down|forward)s?\b|\breconcil\w*\b.*\b(?:seats?|users?|usage|licen[cs]es?)\b/i], ask: "How often, against what count, and is it billed back to when use began?" },
  { term: "usage_commitment", affects: ["arr", "revenue", "billing"], all: [/\b(?:minimum|committed|commitment|commits?)\b/i, /\b(?:usage|spend|purchase|consumption|annual|credits?|volume|seats?|users?)\b/i], none: /\b(?:confidential|employ|security|privacy|uptime|availability|committed to)\w*/i, ask: "Is the minimum owed whether used or not, and over which period?" },
  { term: "unused_balance", affects: ["revenue", "billing", "renewal"], all: [/\b(?:unused|unspent|remaining|unconsumed)\b/i, /\b(?:credits?|balance|commitment|usage|seats?|users?|entitlements?|hours?|allowance|funds)\b/i], ask: "Does it expire, carry over or come back as a credit? This sets when the revenue can be booked." },
  { term: "price_increase", affects: ["arr", "renewal"], all: [/\b(?:fees?|prices?|pricing|rates?|uplift|escalator|renewals?)\b/i, /\b(?:increas\w*|uplift|escalat\w*|rais\w*|adjust\w*|CPI|RPI|inflation)\b/i], none: /\b(?:late payment|interest)\b/i, ask: "Is it a ceiling or a required rise, on what base, and from when?" },
  { term: "price_protection", affects: ["arr", "renewal"], all: [/\b(?:price (?:lock|protection|hold|guarantee)|(?:fees?|prices?|pricing|rates?)\b.{0,60}\b(?:fixed|locked|held|remain (?:the same|unchanged|fixed|constant)|not (?:be )?increase)|same (?:per[- ]\w+ |unit )?(?:price|rate|pricing)|no (?:price )?increase)\b/i], ask: "Which items and how long is the price held, and does it cover added seats?" },
  { term: "most_favoured_customer", affects: ["arr", "revenue"], all: [/\bmost[- ]favou?red\b|\b(?:lower|better|more favou?rable) (?:price|pricing|rates?|terms)\b.*\b(?:other|another|any) customers?\b|\bno less favou?rable\b/i], ask: "Does a lower price elsewhere force a cut or a refund here?" },
  { term: "free_period", affects: ["arr", "revenue", "billing"], all: [/\b(?:free of charge|free months?|months? free|no charge|at no cost|without charge|no additional (?:charge|cost|fee)|complimentary|waiv\w*|fee holiday|abat\w*)\b/i], none: /\b(?:waiver|waive any (?:right|claim|breach)|rights?)\b/i, ask: "Which item, how long, and is the total spread over the whole term including the free part?" },
  { term: "discount_or_promotion", affects: ["arr", "renewal"], all: [/\b(?:discount\w*|promotion\w*|introductory|rebates?|incentive)\b/i], ask: "Does it end, and does the price step up at renewal?" },
  { term: "credit_or_concession", affects: ["arr", "revenue", "billing"], all: [/\b(?:credit(?:s|ed)?|concession|allowance|set[- ]?off|offset)\b/i, /[$€£%]|\b(?:against|toward|towards|applied|apply|receive|issue|credited)\b/i], none: /\b(?:credit card|credit report|creditworth\w*|credit check)\b/i, ask: "Is it owed whatever happens or only on an event, and against which fees?" },
  { term: "one_time_fee", affects: ["arr", "revenue", "billing"], all: [/\b(?:one[- ]time|non-?recurring|set-?up|implementation|onboarding|professional services|migration|training|configuration)\b/i, /[$€£]|\b(?:fees?|charges?)\b/i], ask: "Keep it out of ARR. Is the work distinct from the subscription, and when is it done?" },
  { term: "ramp", affects: ["arr", "revenue", "billing"], all: [/\bramp(?:s|ed|ing|-up)?\b|\b(?:seats?|users?|licen[cs]es?|quantit\w+)\b.{0,60}\b(?:increas\w+|rises?|grow)\b.{0,60}\b(?:month|year|quarter)\b/i], ask: "What is contracted in each period, and is every step committed?" },
  { term: "price_by_period", affects: ["arr", "revenue", "billing"], all: [/^\W*(?:\w+\s+)?(?:year|yr|period|phase|quarter|months?)\s*(?:\d|one|two|three)/i, /[$€£]|\b(?:USD|EUR|GBP)\b/], ask: "Is each period committed? Use the period's own amount for ARR, not the average." },
  // Revenue timing
  { term: "acceptance", affects: ["revenue", "billing", "delivery"], all: [/\b(?:customer |final |written |user )?accept(?:ance|s|ed)\b/i, /\b(?:upon|until|after|following|subject to|criteria|test\w*|deemed|written|begin\w*|commenc\w*|within)\b/i], none: /\b(?:accept(?:s|ed|ance of)? (?:these|this|the) (?:terms|agreement|order|quote)|accepts? (?:orders|payment))\b/i, ask: "What counts as accepted, by when, and do fees or revenue wait for it?" },
  { term: "go_live_dependent_fees", affects: ["arr", "revenue", "billing"], all: [/\b(?:go[- ]live|production use|deployment|provision\w*|activation|completion of (?:the )?implementation|delivery of)\b/i, FEE, /\b(?:upon|until|after|begin\w*|commenc\w*|start\w*|only)\b/i], ask: "Does the paid term start on signature or on this event?" },
  { term: "termination_right", affects: ["arr", "revenue", "renewal"], all: [/\b(?:terminat\w*|cancel\w*)\b/i, /\b(?:convenience|without (?:cause|penalty)|at any time|for any reason|early|prior to the end)\b/i], none: /\b(?:may not|no right|cannot)\b/i, ask: "Who can leave, when, and what is refunded? Only the part that cannot be cancelled may count as contracted." },
  { term: "opt_out_or_pilot", affects: ["arr", "revenue", "renewal"], all: [/\b(?:pilot|proof of concept|trial|evaluation period|opt[- ]?out)\b/i], none: /\b(?:marketing|emails?|cookies?|jury)\b/i, ask: "Is anything after the pilot committed? ARR usually waits until the way out has passed." },
  { term: "funding_out", affects: ["arr", "revenue", "renewal"], all: [/\b(?:funds?|funding|budget|appropriat\w*)\b/i, /\b(?:not (?:be )?(?:appropriated|available|allocated|approved)|non-?appropriation|lack of|subject to|contingent)\b/i], ask: "Can the customer leave if the budget is cut, and from which year?" },
  { term: "refund", affects: ["revenue", "billing"], all: [/\b(?:refund(?:s|ed|able)?|money[- ]back|reimburse\w*)\b/i], none: /\bnon-?refundable\b/i, ask: "When is it due and how much? A likely refund is not revenue yet." },
  { term: "performance_penalty", affects: ["revenue", "billing", "delivery"], all: [/\b(?:service credits?|service level|SLA|uptime|availability|liquidated damages|penalt(?:y|ies))\b/i, /[%$€£]|\b(?:credits?|damages|penalt(?:y|ies)|terminate)\b/i], none: /\bwithout penalty\b/i, ask: "What is the target, the credit and its ceiling?" },
  { term: "contingent_fee", affects: ["revenue", "billing"], all: [FEE, /\b(?:contingent|conditional|success fee|milestones?|payable only|only if|only upon|holdback|retainage)\b/i], ask: "What has to happen before the money is owed?" },
  { term: "option_to_buy", affects: ["arr", "revenue", "upgrades"], all: [/\b(?:option|right|elect|may)\b.{0,40}\b(?:purchase|buy|add|order|expand)\b/i, /\b(?:additional|further|more|extra|seats?|users?|modules?|products?|units)\b/i], ask: "At what price and until when? A discount others would not get may be a separate promise for revenue. It is not ARR until bought." },
  { term: "perpetual_or_term_licence", affects: ["arr", "revenue"], all: [/\b(?:perpetual|irrevocable)\b/i, /\blicen[cs]es?\b/i], none: /\b(?:feedback|suggestions|customer data|content)\b/i, ask: "Is the licence separate from support? Its revenue timing differs from a subscription." },
  // Billing
  { term: "billing_schedule", affects: ["billing"], all: [/\b(?:invoic\w*|bill(?:ed|s|ing)|payable|paid)\b/i, /\b(?:annual(?:ly)?|yearly|quarterly|monthly|semi-?annual(?:ly)?|in advance|in arrears|up-?front|instal?lments?|milestones?|on signature|upon (?:signature|execution|signing))\b/i], ask: "Does the CRM and billing system show the same schedule?" },
  { term: "purchase_order_or_portal", affects: ["billing", "operations"], all: [/\b(?:purchase orders?|PO number|vendor (?:registration|onboarding)|supplier portal|e-?invoic\w*|billing portal)\b/i], none: /\b(?:preprinted|pre-printed|additional terms|shall not (?:modify|apply)|no force)\b/i, ask: "Is a purchase order or portal entry needed before an invoice is paid?" },
  { term: "late_payment", affects: ["billing", "operations"], all: [/\b(?:late|overdue|past due|unpaid)\b/i, /\b(?:interest|fees?|charges?|suspend\w*|payments?)\b/i], ask: "Interest, and when can service be suspended?" },
  { term: "withholding_or_dispute", affects: ["billing"], all: [/\b(?:withhold\w*|disput\w*)\b/i, /\b(?:invoices?|fees?|amounts?|payments?|tax(?:es)?)\b/i], ask: "How long may an invoice be disputed, and can payment be held back?" },
  // Renewal
  { term: "renewal_mechanics", affects: ["renewal", "arr"], all: [/\b(?:renew(?:s|al|als|ed)?|non-?renew\w*)\b|\b(?:extend(?:ed|s)?|continues?)\b.{0,60}\b(?:additional|successive|further|subsequent|month-to-month)\b/i], ask: "Automatic or by agreement, for how long, with what notice and price?" },
  { term: "co_termination", affects: ["renewal", "arr", "billing"], all: [/\bco-?termin\w*\b|\b(?:same|align\w*|coincide\w*)\b.{0,50}\b(?:end date|expir\w*|renewal date|term)\b/i], ask: "Are added items prorated to the same end date?" },
  { term: "holdover", affects: ["renewal", "arr", "billing"], all: [/\b(?:holdover|month-to-month|transition period|wind-?down)\b/i], ask: "What price applies after the term ends, and for how long?" },
  // Products delivered and upgrades
  { term: "delivery_commitment", affects: ["revenue", "delivery"], all: [/\b(?:will|shall|must|agrees? to|commits? to)\b.{0,40}\b(?:deliver|develop|build|release|make available|complete|launch|integrate)\b/i, /\b(?:by|before|within|no later than|prior to|on or before|roadmap|custom|feature|connector|integration|module|functionality)\b/i], none: /\b(?:notice|confidential)\b/i, ask: "What is promised and by when? A promised feature can hold back revenue, and a missed date may free the customer." },
  { term: "future_functionality", affects: ["revenue", "delivery", "upgrades"], all: [/\b(?:roadmap|future (?:features?|functionality|products?|releases?|versions?)|specified upgrades?|when and if available)\b/i], ask: "Is a future feature promised, or is it expressly not part of the purchase?" },
  { term: "automatic_updates", affects: ["upgrades", "delivery", "operations"], all: [/\b(?:automatic(?:ally)?|auto-?|from time to time|periodic(?:ally)?)\b/i, /\b(?:updat\w*|upgrad\w*|patch\w*|new (?:versions?|releases?|features?)|releas\w*)\b/i, /\b(?:software|service|services|product|platform|version|features?|releases?|modules?|applications?|updates?)\b/i], ask: "Are updates included in the fee, can the customer defer them, and what notice is given?" },
  { term: "upgrade_right", affects: ["upgrades", "arr", "revenue"], all: [/\b(?:upgrad\w*|downgrad\w*|new versions?|new releases?|successor products?)\b/i, /\b(?:entitled|includ\w*|may|right|free|fees?|charge|receive|access)\b/i], ask: "Included, or at what price? A right to a named upgrade may be a separate promise." },
  { term: "swap_or_reduce", affects: ["arr", "revenue", "upgrades"], all: [/\b(?:swap|exchange|substitut\w*|reduc\w*|decreas\w*|remove|reallocat\w*|downgrad\w*)\b/i, /\b(?:seats?|users?|licen[cs]es?|products?|modules?|quantit\w+|subscriptions?|plan|tier)\b/i, CHANGE_OK], none: /\b(?:may not|shall not|cannot|no (?:reduction|right))\b/i, ask: "Can the customer cut or swap during the term, and how often?" },
  { term: "product_change_or_retirement", affects: ["delivery", "upgrades", "operations"], all: [/\b(?:discontinu\w*|deprecat\w*|sunset\w*|end[- ]of[- ](?:life|support)|retir(?:e|es|ed|ement)|material(?:ly)? (?:reduc\w*|chang\w*|degrad\w*|decreas\w*))\b/i, /\b(?:products?|services?|features?|functionality|modules?|versions?|platform|API)\b/i], ask: "What notice, replacement or refund is owed?" },
  { term: "included_scope", affects: ["delivery", "operations"], all: [/\b(?:dedicated|named|24\s?[x/]\s?7|premium support|customer success manager|technical account manager|data residency|on-?site)\b/i], ask: "Who delivers it, and is the cost covered in the price?" },
  // Operations
  { term: "unilateral_change", affects: ["operations", "arr"], all: [/\b(?:may|reserves? the right to)\b.{0,40}\b(?:modify|change|amend|update|revise)\b/i, /\b(?:terms|agreement|polic(?:y|ies)|pricing|fees?|documentation)\b/i], ask: "Can terms or prices change mid-term without a signature?" },
  { term: "assignment_or_change_of_control", affects: ["operations", "renewal"], all: [/\b(?:assign(?:ed|s|ment)?|change (?:of|in) control|merger|acquisition)\b/i, /\b(?:consent|terminat\w*|may|successor|prior written)\b/i], none: /\bassigned (?:to (?:a|the|each) (?:user|support)|users?)\b/i, ask: "Does a sale of either company need consent or allow an exit?" },
  { term: "affiliate_or_shared_use", affects: ["arr", "operations"], all: [/\b(?:affiliates?|subsidiar(?:y|ies)|acquired (?:companies|entities))\b/i, /\b(?:use|access|purchase|order|seats?|users?)\b/i], ask: "May group companies use it without buying more?" },
  { term: "exclusivity", affects: ["operations", "revenue"], all: [/\bexclusiv(?:e|ity|ely)\b/i], none: /\b(?:exclusive (?:remedy|jurisdiction|property|owner|venue)|non-?exclusive|exclusive of|exclusively (?:by|in)|sole and exclusive)\b/i, ask: "What is excluded, where and for how long?" },
  { term: "uncapped_liability", affects: ["operations"], all: [/\b(?:unlimited|uncapped|no (?:limit|cap))\b/i, /\bliabilit\w*\b/i], ask: "Send to legal." },
  { term: "escrow", affects: ["operations", "delivery"], all: [/\bescrow\b/i], ask: "What releases it?" },
  { term: "side_agreement", affects: ["revenue", "operations"], all: [/\b(?:side letter|separate (?:agreement|letter)|notwithstanding)\b/i, /\b(?:agreement|order|terms|letter|contract)\b/i], none: /\bentire agreement\b/i, ask: "Which paper governs? Read it with this one." },
];

const OBLIGES = /\b(?:shall|will|must|may|agrees?|entitled|obligat\w*|required|requires|has the right|have the right|reserves?|waives?|guarantees?|warrants?|commits?|subject to|provided that|unless|except|notwithstanding|in lieu of|conditional|includ(?:es|ed)|exclud(?:es|ed)|receives?|appl(?:y|ies)|grants?|limited to|fixed|begins?|starts?|is owed|are owed|if|where|when|until|once|deemed|from (?:go-live|delivery|acceptance|activation|signature)|\w+[\u2019']ll|no (?:right|fee|charge)|not)\b/i;
const COMMERCIAL: [Affects, RegExp][] = [
  ["arr", /\b(?:fees?|prices?|pricing|subscription|seats?|users?|licen[cs]es?|discount\w*|spend)\b|[$€£]/i],
  ["revenue", /\b(?:deliver\w*|accept\w*|refund\w*|credits?|milestones?|performance|completion|terminat\w*|cancel\w*)\b/i],
  ["billing", /\b(?:invoic\w*|bill\w*|pay\w*|tax\w*|remit\w*|purchase order)\b/i],
  ["renewal", /\b(?:renew\w*|expir\w*|extend\w*|initial term|end of the term)\b/i],
  ["delivery", /\b(?:products?|modules?|features?|functionality|support|services?|software|platform|implement\w*|onboarding|training|integrat\w*|environment|hosting)\b/i],
  ["upgrades", /\b(?:upgrad\w*|updat\w*|versions?|releases?|add-?ons?|downgrad\w*)\b/i],
  ["operations", /\b(?:reports?|audits?|approv\w*|access|provision\w*|contacts?|personnel|subcontract\w*|resell\w*|publicity|reference|case study|data export|transition)\b/i],
];
const SPECIAL_HEADING = /\b(?:special|additional|custom|negotiated|non-?standard|supplement\w*|other)\s+(?:commercial\s+)?(?:terms|conditions|provisions|agreements|notes|instructions)\b|^\W*(?:\d+[.)]?\s*)?(?:notes|exceptions|comments|rider|addend\w+)\W*$/i;

interface Sentence extends TermHit { special: boolean }

/** Sentence ends as in the field rules, kept here so a table row or a list line is never joined to the next. */
function* pieces(text: string, from: number, to: number): Generator<[number, number]> {
  // A new line that opens with its own label ("Payment terms: ...") is its own statement.
  const re = /[.;!?](?=\s)|\n\n|\n(?=(?:[-*\u2022]|\d{1,2}[.)]|\([a-z]\))\s|[*_]{0,2}[A-Z][\w /&-]{1,40}:[*_]{0,2}\s|[^\n]{1,200} \| )/g;
  let at = from;
  re.lastIndex = from;
  for (let m = re.exec(text); m !== null && m.index < to; m = re.exec(text)) {
    const before = text.slice(Math.max(0, m.index - 8), m.index);
    if (m[0] === "." && (/\b(?:nos?|refs?|e\.g|i\.e|inc|ltd|co|corp|art|sec|approx|llc)$/i.test(before) || /(?:^|\s)\(?(?:\d{1,2}(?:\.\d{1,2})*|[a-z])$/.test(before))) continue;
    yield [at, m[0].startsWith("\n") ? m.index : m.index + 1];
    at = m.index + m[0].length;
  }
  if (at < to) yield [at, to];
}

export function* sentencesOf(pages: readonly Page[]): Generator<Sentence> {
  let heading = "";
  for (const page of pages) {
    if (page.status !== "ok") continue;
    for (const block of page.blocks) {
      if (block.kind === "heading") {
        heading = block.title ?? page.text.slice(block.start, block.end);
        continue;
      }
      const rows = block.kind === "table" ? block.lines.map((i) => page.lines[i]).filter((l) => l !== undefined).map((l) => [l.start, l.end] as [number, number]) : [[block.start, block.end] as [number, number]];
      for (const [from, to] of rows) {
        // A run-in heading ("4. Special terms. The first ...") holds for the rest of its paragraph.
        let runIn = "";
        for (const [a, b] of pieces(page.text, from, to)) {
          const raw = page.text.slice(a, b);
          const start = a + (raw.length - raw.trimStart().length);
          const text = raw.trim();
          if (page.lines.some((l) => (l.suspicious === true || l.toc === true) && l.start < b && a < l.end)) continue;
          if ((text.match(/\p{L}{2,}/gu) ?? []).length <= 5 && SPECIAL_HEADING.test(text.replace(/[.:]$/, ""))) {
            runIn = text;
            continue;
          }
          if ((text.match(/\p{L}{2,}/gu) ?? []).length < (/[$€£\d]/.test(text) ? 1 : 3)) continue;
          const section = (runIn || heading).replace(/\s+/g, " ").trim().slice(0, 120);
          yield { page: page.n, start, end: start + text.length, text, special: SPECIAL_HEADING.test(section), ...(section === "" ? {} : { section }) };
        }
      }
    }
  }
}

function figuresIn(text: string, order: DateOrder | undefined): string[] {
  const dates = findDates(text, order === undefined ? {} : { dateOrder: order });
  const all: ValueMatch[] = [...findMoney(text), ...findPercent(text), ...dates, ...findDuration(text), ...findDays(text)];
  const kept = all.filter((m, i) => !all.some((o, j) => j < i && o.start < m.end && m.start < o.end)).sort((a, b) => a.start - b.start);
  return [...new Set(kept.map((m) => `${m.display}${m.ambiguous === undefined ? "" : " (two readings)"}`))];
}

/** `covered`: spans an extracted field already reports, so a plain "Term: 12 months" is not listed again. */
export function reviewTerms(doc: Pick<DocumentJson, "pages" | "date_order">, covered: readonly { page: number; start: number; end: number }[] = []): TermReview {
  const out: TermReview = { known: [], unclassified: [], other: [], sentences: 0 };
  const sentences = [...sentencesOf(doc.pages)];
  const relations = relationsOf(sentences.map((s) => s.text));
  for (const [i, sentence] of sentences.entries()) {
    out.sentences += 1;
    const { special, ...hit } = sentence;
    const figures = figuresIn(hit.text, doc.date_order);
    if (figures.length > 0) hit.figures = figures;
    const rules = RULES.filter((r) => r.all.every((re) => re.test(hit.text)) && r.none?.test(hit.text) !== true);
    for (const r of rules) out.known.push({ term: r.term, affects: r.affects, ...hit, ask: r.ask });
    const relation = relations[i] ?? null;
    if (relation !== null) out.known.push({ term: relation, affects: ["arr", "revenue", "billing", "renewal"], ...hit, ask: RELATION_ASKS[relation] });
    if (rules.length > 0 || relation !== null) continue;
    const may = COMMERCIAL.filter(([, re]) => re.test(hit.text)).map(([name]) => name);
    const obliges = OBLIGES.test(hit.text);
    // A plain statement ("Tidewatch takes escalations only.") counts too; a "Label: value" line is a field, not a term.
    const statement = !obliges && (may.length > 0 || figures.length > 0) && !/^[^.:]{2,40}:\s*[^.]{0,80}$/.test(hit.text);
    if (!special && !obliges && !statement) continue;
    const known = covered.some((c) => c.page === hit.page && c.start < hit.end && hit.start < c.end);
    if (known && !special && !obliges && hit.text.length < 80) continue;
    // "Subscription Start Date: April 1, 2026", already a field.
    if (known && !special && /^[^.:|]{2,40}:\s*\S+(?:\s+\S+){0,3}$/.test(hit.text) && !OBLIGES.test(hit.text.split(":")[1] ?? "")) continue;
    // A price table's own rows ("Platform | 50 | $48,000.00"): short cells and no wording that changes anything.
    if (!special && !obliges && hit.text.includes(" | ") && hit.text.split(" | ").every((cell) => cell.trim().split(/\s+/).length <= 6)) continue;
    if (!special && may.length === 0 && figures.length === 0) {
      out.other.push(hit);
      continue;
    }
    out.unclassified.push({ ...hit, may_affect: may, why: special ? "special_terms_section" : obliges ? "commercial_obligation" : "commercial_statement" });
  }
  return out;
}
