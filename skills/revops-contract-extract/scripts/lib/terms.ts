/**
 * Terms that change ARR, revenue timing, billing, renewals, what is delivered, upgrades or day-to-day operations.
 * Two layers. Known terms: each rule names the term, what it can affect and the question to settle. Fallback: every
 * other sentence that sets an obligation about something commercial, and every sentence under a "special terms"
 * heading, goes on a list to read. Nothing here says what the effect is worth, or how revenue must be recognised:
 * the sentence, its page and its figures are given, and a person decides. Pure.
 */
import type { Block, DocumentJson, Page } from "./model.ts";
import { isNewParty, RELATION_ASKS, relationsOf, type Relation } from "./relations.ts";
import { newTextAfter, READ_THE_SECTION, sectionSwap } from "./section_swap.ts";
import { findDates, findDays, findDuration, findMoney, findPercent, numericTokens } from "./values.ts";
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
  /** Every other sentence, with nothing commercial in its words: kept apart, so that none is lost. */
  other: TermHit[];
  sentences: number;
  /** How many pieces of text went where. They add up to every piece there is: nothing is dropped unsaid. */
  accounting: Record<Place, number>;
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
  { term: "ramp", affects: ["arr", "revenue", "billing"], all: [/\bramp(?:s|ed|ing|-up)?\b|^\W*(?:\d[\d.]*\s+)?(?:[\w ]{3,30}:\s*)?(?:(?:first|second|third|fourth|fifth)\s+(?:contract\s+|licen[cs]e\s+|subscription\s+)?year|(?:contract\s+)?year\s+\d)\s*:\s*\d[\d,]*(?![\d,]*(?:\.\d|\s*(?:%|[$€£]|[A-Z]{3}\b|per\s?cent)))|\b(?:seats?|users?|licen[cs]es?|quantit\w+)\b.{0,60}\b(?:increas\w+|rises?|grow)\b.{0,60}\b(?:month|year|quarter)\b/i], ask: "What is contracted in each period, and is every step committed?" },
  { term: "price_by_period", affects: ["arr", "revenue", "billing"], all: [/^\W*(?:\w+\s+)?(?:year|yr|period|phase|quarter|months?)\s*(?:\d|one|two|three)/i, /[$€£]|\b(?:USD|EUR|GBP)\b/], ask: "Is each period committed? Use the period's own amount for ARR, not the average." },
  // Revenue timing
  { term: "acceptance", affects: ["revenue", "billing", "delivery"], all: [/\b(?:customer |final |written |user )?accept(?:ance|s|ed)\b/i, /\b(?:upon|until|after|following|subject to|criteria|test\w*|deemed|written|begin\w*|commenc\w*|within)\b/i], none: /\b(?:accept(?:s|ed|ance of)? (?:these|this|the) (?:terms|agreement|order|quote)|accepts? (?:orders|payment))\b/i, ask: "What counts as accepted, by when, and do fees or revenue wait for it?" },
  { term: "go_live_dependent_fees", affects: ["arr", "revenue", "billing"], all: [/\b(?:go[- ]live|production use|deployment|provision\w*|activation|completion of (?:the )?implementation|delivery of)\b/i, FEE, /\b(?:upon|until|after|begin\w*|commenc\w*|start\w*|only)\b/i], ask: "Does the paid term start on signature or on this event?" },
  { term: "termination_right", affects: ["arr", "revenue", "renewal"], all: [/\b(?:terminat\w*|cancel\w*|break clause|(?:can|may) (?:exit|leave|walk away))\b/i, /\b(?:break clause|exit|leave|walk away|convenience|without (?:cause|penalty)|at any time|for any reason|early|prior to the end)\b/i], none: /\b(?:may not|no right|cannot)\b/i, ask: "Who can leave, when, and what is refunded? Only the part that cannot be cancelled may count as contracted." },
  { term: "opt_out_or_pilot", affects: ["arr", "revenue", "renewal"], all: [/\b(?:pilot|proof of concept|trial|evaluation period|opt[- ]?out)\b/i], none: /\b(?:marketing|emails?|cookies?|jury)\b/i, ask: "Is anything after the pilot committed? ARR usually waits until the way out has passed." },
  { term: "funding_out", affects: ["arr", "revenue", "renewal"], all: [/\b(?:funds?|funding|budget|appropriat\w*)\b/i, /\b(?:not (?:be )?(?:appropriated|available|allocated|approved)|non-?appropriation|lack of|subject to|contingent)\b|\b(?:does|do|did|is|are) not (?:be )?(?:fund|appropriat|approv|allocat|grant)\w*/i], ask: "Can the customer leave if the budget is cut, and from which year?" },
  { term: "refund", affects: ["revenue", "billing"], all: [/\b(?:refund(?:s|ed|able)?|money[- ]back|reimburse\w*)\b/i], none: /\bnon-?refundable\b/i, ask: "When is it due and how much? A likely refund is not revenue yet." },
  { term: "performance_penalty", affects: ["revenue", "billing", "delivery"], all: [/\b(?:service credits?|service level|SLA|uptime|availability|liquidated damages|penalt(?:y|ies))\b/i, /[%$€£]|\b(?:credits?|damages|penalt(?:y|ies)|terminate)\b/i], none: /\bwithout penalty\b/i, ask: "What is the target, the credit and its ceiling?" },
  { term: "contingent_fee", affects: ["revenue", "billing"], all: [FEE, /\b(?:contingent|conditional|success fee|milestones?|payable only|only if|only upon|holdback|retainage|retention|retain\w* (?:\d|until)|until (?:final )?acceptance)\b/i], ask: "What has to happen before the money is owed?" },
  { term: "option_to_buy", affects: ["arr", "revenue", "upgrades"], all: [/\b(?:option|right|elect|may)\b.{0,40}\b(?:purchase|buy|add|order|expand)\b/i, /\b(?:additional|further|more|extra|seats?|users?|modules?|products?|units)\b/i], ask: "At what price and until when? A discount others would not get may be a separate promise for revenue. It is not ARR until bought." },
  { term: "perpetual_or_term_licence", affects: ["arr", "revenue"], all: [/\b(?:perpetual|irrevocable)\b/i, /\blicen[cs]es?\b/i], none: /\b(?:feedback|suggestions|customer data|content)\b/i, ask: "Is the licence separate from support? Its revenue timing differs from a subscription." },
  { term: "success_or_outcome_fee", affects: ["arr", "revenue", "billing"], all: [/\b(?:success fee|outcome[- ]based|performance fee|bonus)\b|\b(?:if|once|when|only) (?:this|that|the) (?:condition|target|goal|outcome|result|threshold)\b[^.;]{0,40}\b(?:is|are|has been)\s+(?:met|fulfilled|reached|achieved|hit)\b/i, /\b(?:fees?|remuneration|pay\w*|amounts?|bonus|owed|due)\b|[$€£]/i], ask: "What is measured, by whom and when? It is not contracted ARR until the result is reached." },
  { term: "start_on_event", affects: ["arr", "revenue", "billing", "renewal"], all: [/\b(?:term|subscription|start(?: date)?|order|contract|agreement)\b/i, /\b(?:begins?|commences?|starts?|running|start date)\b/i, /\b(?:on (?:the )?(?:day|date) (?:on )?(?:which|when|that|of)|as soon as|once|depends on|upon|until|left (?:the )?[^.;]{0,20}open)\b/i, /\b(?:go(?:es)?[- ]live|goes live|acceptance|accepted|delivery|delivered|deployment|install\w*|activation|completion|handover|first (?:use|site|login|shipment|user)|occurs|happened)\b/i], none: /\b(?:confidential\w*|warranty)\b/i, ask: "Which event starts the term, and has it happened? Dates and ARR wait for it." },
  // Billing
  { term: "billing_schedule", affects: ["billing"], all: [/\b(?:invoic\w*|bill(?:ed|s|ing)|payable|paid)\b/i, /\b(?:annual(?:ly)?|yearly|quarterly|monthly|semi-?annual(?:ly)?|in advance|in arrears|up-?front|instal?lments?|milestones?|on signature|upon (?:signature|execution|signing))\b/i], ask: "Does the CRM and billing system show the same schedule?" },
  { term: "payment_days", affects: ["billing"], all: [/\b(?:\d{1,3}|thirty|forty-?five|sixty|ninety)\)?\s+(?:calendar\s+)?days\b/i, /\b(?:to pay|payable|(?:fall|falls|are|is|be|becomes?) due|payment due|due date|paid within|pays? within|credit (?:period|terms))\b/i, /\b(?:invoic\w*|pay\w*|paid)\b/i], none: /\b(?:refund\w*|late|overdue|past due|interest|dispute\w*|suspend\w*|terminat\w*)\b/i, ask: "Counted from the invoice date or from receipt, and is it your standard term?" },
  { term: "purchase_order_or_portal", affects: ["billing", "operations"], all: [/\b(?:purchase orders?|PO number|vendor (?:registration|onboarding)|supplier portal|e-?invoic\w*|billing portal)\b/i], none: /\b(?:preprinted|pre-printed|additional terms|shall not (?:modify|apply)|no force)\b/i, ask: "Is a purchase order or portal entry needed before an invoice is paid?" },
  { term: "currency", affects: ["arr", "billing"], all: [/\b(?:(?:invoice|billing|payment|contract) currency|exchange rates?|foreign exchange|currency (?:conversion|fluctuation|adjustment|clause)|convert(?:ed|s)? (?:at|into|from|to))\b/i], ask: "Which currency is the price fixed in, which is invoiced, and whose rate on which date converts it?" },
  { term: "late_payment", affects: ["billing", "operations"], all: [/\b(?:late|overdue|past due|unpaid)\b/i, /\b(?:interest|fees?|charges?|suspend\w*|payments?)\b/i], ask: "Interest, and when can service be suspended?" },
  { term: "withholding_or_dispute", affects: ["billing"], all: [/\b(?:withhold\w*|disput\w*)\b/i, /\b(?:invoices?|fees?|amounts?|payments?|tax(?:es)?)\b/i], ask: "How long may an invoice be disputed, and can payment be held back?" },
  // Renewal
  { term: "renewal_mechanics", affects: ["renewal", "arr"], all: [/\b(?:renew(?:s|al|als|ed)?|non-?renew\w*)\b|\b(?:extend(?:ed|s)?|continues?)\b.{0,60}\b(?:additional|successive|further|subsequent|month-to-month)\b/i], ask: "Automatic or by agreement, for how long, with what notice and price?" },
  { term: "co_termination", affects: ["renewal", "arr", "billing"], all: [/\bco-?termin\w*\b|\b(?:same|align\w*|coincide\w*)\b.{0,50}\b(?:end date|expir\w*|renewal date|term)\b/i], ask: "Are added items prorated to the same end date?" },
  { term: "holdover", affects: ["renewal", "arr", "billing"], all: [/\b(?:holdover|month-to-month|transition period|wind-?down)\b/i], ask: "What price applies after the term ends, and for how long?" },
  { term: "evergreen_or_month_to_month", affects: ["renewal", "arr"], all: [/\b(?:evergreen|month[- ]to[- ]month|rolling (?:monthly|basis|month)|monthly rolling|no (?:minimum|fixed) (?:commitment|term|period|duration)|from month to month|indefinite(?:ly)? (?:term|period|duration)|open[- ]ended)\b/i], none: /\bconfidential\w*\b/i, ask: "Nothing is committed past the next notice date: is it counted as ARR by your policy, and at what notice can it stop?" },
  { term: "early_renewal", affects: ["renewal", "arr"], all: [/\b(?:early renewal|renew(?:s|ed|al)?\b[^.;]{0,60}\b(?:early|before|ahead of|no later than|by (?:the|\d{1,2}(?:st|nd|rd|th)? [a-z]|january|february|march|april|may|june|july|august|september|october|november|december)\b)|(?:renewed|commits? again|extends?|signs? (?:again|up again)))\b/i, /\b(?:discount|price|rate|credit|current|hold|keep|free|bonus|off|same)\b|%/i, /\b(?:if|when|where|provided|by|before)\b/i], none: /\b(?:notice|automatic\w*)\b/i, ask: "Until when can it be used, and what does it give: a price, a credit or free time?" },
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
  { term: "market_restriction", affects: ["operations", "revenue"], all: [/\bcompetitors?\b|\brivals?\b|\b(?:another|any\s+other|no\s+other)\s+[\w-]+\s+(?:of|in|from)\s+the\s+same\b|\bcompet(?:es?|ing) with\b|\b(?:sole|only) (?:customer|one|buyer|distributor|reseller)\b|\bonly one\b/i, /\b(?:supply|sell|offer|serve|accept|turn away|refuse|enquir\w+|deal with|have this|line of business|industry|sector|field|territory|position)\b/i], none: /\b(?:agreement of the other party|assign\w*|confidential\w*|reverse engineer\w*|access the services)\b/i, ask: "Who may not be served, where and for how long?" },
  { term: "data_residency", affects: ["operations", "delivery"], all: [/\b(?:data|records?|information|copy|copies|backups?|prompts?|outputs?|files|content|hosting|servers?)\b/i, /\b(?:held|host(?:ed|ing)|stored?|storage|process(?:ed|ing)|kept|handled|leave|located|resid\w+|servers?|data cent(?:re|er)s?)\b/i, /\b(?:within|in|inside|outside|leave|from)\s+(?:the\s+)?(?:[A-Z][\p{L}]+(?:\s+[A-Z][\p{L}]+){0,2})/u, /\b(?:only|nowhere else|not leave|never leave|at all times|exclusively|solely|must|shall|not (?:be )?(?:removed|transferred|moved))\b/i], none: /\b(?:court|jurisdiction|laws? of|training|train models)\b/i, ask: "Which data, which place, and do backups and support staff count? Can you deliver it?" },
  // "Your files stay in Norway", "the records never leave Chile": one place, however plainly it is put.
  { term: "data_residency", affects: ["operations", "delivery"], all: [/\b(?:data|records|files|backups)\b/i, /\b(?:(?:stays?|remains?|(?:is|are)\s+(?:kept|held|stored|hosted)|(?:[Ww]e|will|shall)\s+(?:keep|hold|store|host)\b[^.;]{0,40}?)\s+(?:with)?in|(?:never|not)\s+leaves?)\s+(?:the\s+)?(?!(?:Section|Schedule|Exhibit|Annex|Appendix|Clause|Customer|Client|Vendor|Provider|Supplier|Company|Licensor|Licensee|Agreement|Order|Contract|Services?|Platform|Software|January|February|March|April|May|June|July|August|September|October|November|December)\b)\p{Lu}\p{Ll}+/u], none: /\b(?:court|jurisdiction|laws? of|training|train models|property|confiden\w*)\b/i, ask: "Which data, and do backups, support access and sub-processors stay there too?" },
  { term: "customer_paper", affects: ["operations", "billing"], all: [/\b(?:customer|client|buyer|purchaser)['\u2019]?s\s+(?:(?:own|standard|general|usual|current)\s+)*(?:(?:purchas|buy|procur)\w+\s+)?(?:terms|conditions)\b/i, /\bgoverned\s+by\s+(?:the\s+)?(?:customer|client|buyer|purchaser)|\bgoverns?\s+(?:this|the|all)\b|\bappl(?:y|ies)\s+(?:here|to\s+this|instead)\b/i], none: /\b(?:personal data|data processing|entire agreement|to the exclusion of|prevail\w*)\b/i, ask: "Whose terms win? Have legal read the customer's paper: your own terms may not apply." },
  { term: "customer_paper", affects: ["operations", "billing"], all: [/\b(?:contract paper|(?:customer|client|buyer|purchaser|authority|hospital|company|licensee)['\u2019]?s?\b[^.;]{0,40}\b(?:paper|terms|conditions|agreement)|conditions of (?:purchase|contract))\b/i, /\b(?:contract paper|to the exclusion of|shall apply|prevail\w*|rank\w* (?:below|above|before|ahead)|on the basis of|takes? (?:precedence|priority)|held to them|override\w*)\b/i], none: /\b(?:personal data|data processing|entire agreement)\b/i, ask: "Whose terms win? Have legal read the customer's paper: your own terms may not apply." },
  { term: "benchmarking", affects: ["arr", "renewal"], all: [/\bbenchmark\w*|\bmarket (?:average|comparison|rate|price|review)\b|\b(?:compar\w+|assess\w*|review\w*)\b[^.;]{0,80}\b(?:market|comparable (?:customers?|services?|suppliers?|providers?))\b/i, /\b(?:fees?|prices?|pricing|rates?|charges?|remuneration|costs?|average|report)\b/i], ask: "Who does the comparison, how often, and must the price come down to it?" },
  { term: "uncapped_liability", affects: ["operations"], all: [/\b(?:unlimited|uncapped|no (?:limit|cap))\b/i, /\bliabilit\w*\b/i], ask: "Send to legal." },
  { term: "escrow", affects: ["operations", "delivery"], all: [/\bescrow\b|\b(?:source (?:code|files?)|firmware|software)\b[^.;]{0,80}\b(?:deposit\w*|keeping of|lodged|neutral|independent (?:agent|third|custodian|depositary)|trustee|custodian)\b/i], ask: "What releases it?" },
  { term: "side_agreement", affects: ["revenue", "operations"], all: [/\b(?:side letter|separate (?:agreement|letter)|notwithstanding)\b/i, /\b(?:agreement|order|terms|letter|contract)\b/i], none: /\bentire agreement\b/i, ask: "Which paper governs? Read it with this one." },
];

const OBLIGES = /\b(?:shall|will|must|may|agrees?|entitled|obligat\w*|required|requires|has the right|have the right|reserves?|waives?|guarantees?|warrants?|commits?|subject to|provided that|unless|except|notwithstanding|in lieu of|conditional|includ(?:es|ed)|exclud(?:es|ed)|receives?|appl(?:y|ies)|grants?|limited to|fixed|begins?|starts?|is owed|are owed|if|where|when|until|once|deemed|from (?:go-live|delivery|acceptance|activation|signature)|\w+[\u2019']ll|no (?:right|fee|charge)|not)\b/i;
/** "31 May 2027" is a date; only the verb gives a right. */
const withoutMay = (text: string): string => text.replace(/\bMay\b(?=[\s,]+\d)|(?<=\d(?:st|nd|rd|th)?\.?\s)May\b/g, "Mai");
const COMMERCIAL: [Affects, RegExp][] = [
  ["arr", /\b(?:fees?|prices?|pricing|subscription|seats?|users?|licen[cs]es?|discount\w*|spend|remuneration|consideration|rent(?:al)?|hire|rebates?|budget|royalt\w+|commissions?|increases|(?:agreed|planned|yearly|annual|price)\s+rises?|(?:not|never|nor)\s+(?:\w+\s+)?free(?!\s+(?:to|of|from)\b))\b|[$€£]/i],
  ["revenue", /\b(?:deliver\w*|accept\w*|refund\w*|credits?|milestones?|performance|completion|terminat\w*|cancel\w*)\b/i],
  ["billing", /\b(?:invoic\w*|bill\w*|charg\w*|instal?lments?|paid|pay\w*|tax\w*|remit\w*|purchase order)\b/i],
  ["billing", /\b(?:every|each|per) (?:month|quarter|year)\b|\bexchange rates?\b|\b(?:invoice|billing|contract) currency\b/i],
  ["renewal", /\b(?:renew\w*|expir\w*|extend\w*|initial term|end of the term)\b/i],
  ["delivery", /\b(?:products?|modules?|features?|functionality|support|services?|software|platform|implement\w*|onboarding|training|integrat\w*|environment|hosting)\b/i],
  ["upgrades", /\b(?:upgrad\w*|updat\w*|versions?|releases?|add-?ons?|downgrad\w*)\b/i],
  ["operations", /\b(?:reports?|audits?|approv\w*|access|provision\w*|contacts?|personnel|subcontract\w*|resell\w*|publicity|reference|case study|data export|transition)\b/i],
];
/** What limits or binds somebody without naming a fee: who may, where, with whom, against whom. */
const RESTRICTS = /^\W*(?:\d[\d.]*\s+)?(?:(?:sales|contract|exclusive)\s+)?(?:territor(?:y|ies)|area|region)\s*:\s*\S|\b(?:rivals?|(?:another|any\s+other|no\s+other|other)\s+[\w-]+\s+(?:of|in|from)\s+the\s+same|undertak(?:es|en)\s+to|nowhere else|no ?one else|nobody else|(?:must|shall|may|will|can) ?not (?:leave|be (?:moved|removed|transferred|stored|opened|held|sold|offered|used) (?:outside|elsewhere|to any))|sole (?:customer|supplier|vendor|provider|source|buyer|distributor)|(?:does|do|is|are|has|have) not yet|(?:can|may) (?:exit|leave|walk away|step out|break)|the only (?:one|customer|supplier|vendor|provider|source|buyer|distributor|company)|competitors?|compet(?:es?|ing) with|turn away|refuse enquiries|without penalty|free to (?:leave|stop|end)|deposit(?:ed|s)? with|held (?:in trust|by (?:a|an) (?:neutral|independent|third))|ranks? (?:below|above|before|behind|ahead)|own (?:terms|conditions)|(?:outside|within) (?:the )?(?:European Union|EU|EEA|United (?:States|Kingdom)|country|territory))\b/i;
const SPECIAL_HEADING = /\b(?:special|additional|custom|negotiated|non-?standard|supplement\w*|other|operational|particular|specific|bespoke|agreed|deal[- ]specific|individual(?:ly agreed)?)\s+(?:commercial\s+|contract(?:ual)?\s+)?(?:terms|conditions|provisions|agreements|arrangements|notes|instructions)\b|\b(?:deviations?|departures?|exceptions?|variations?)\s+(?:from|to)\b|^\W*(?:(?:\d+[.)]?)+\s*)?(?:notes|exceptions|comments|rider|addend\w+|concessions|deviations)\W*$/i;

/** Where one piece of the text ended up. Every piece has exactly one, so nothing is dropped without a trace. */
export const PLACES = ["known", "unclassified", "other", "field", "table_row", "heading", "contents", "instruction_like", "fragment"] as const;
export type Place = (typeof PLACES)[number];

interface Piece extends TermHit { special: boolean; kind: "sentence" | "heading" | "contents" | "instruction_like" | "fragment" }
type Sentence = TermHit & { special: boolean };

/** Sentence ends as in the field rules, kept here so a table row or a list line is never joined to the next. */
function* pieces(text: string, from: number, to: number): Generator<[number, number]> {
  // A new line that opens with its own label ("Payment terms: ...") is its own statement.
  const re = /[.!?](?=\s)|\n\n(?!(?<=[A-Za-z\d]\s*\n\n)(?:\(a\)\s|[a-z]{2})|(?<=\b(?:at|of|by|to|than|within|for|exceed|and|or)\s*\n\n)\d[\d.,]*\s*(?:%|per\s?cent|days|months|years))|(?<=[.;:,!?]|\b(?:and|or)|^[^\n]{0,40})\n(?=\([a-z]\)\s)|\n(?=(?:[-*\u2022]|\d{1,2}[.)])\s|[*_]{0,2}[A-Z][\w /&-]{1,40}:[*_]{0,2}\s|[^\n]{1,200} \| )/g;
  let at = from;
  re.lastIndex = from;
  for (let m = re.exec(text); m !== null && m.index < to; m = re.exec(text)) {
    const before = text.slice(Math.max(0, m.index - 8), m.index);
    if (m[0] === "." && (/\b(?:nos?|refs?|e\.g|i\.e|inc|ltd|ltda|co|corp|art|sec|approx|llc)$/i.test(before) || /(?:^|\s)\(?(?:\d{1,2}(?:\.\d{1,2})*|[a-z])$/.test(before))) continue;
    yield [at, m[0].startsWith("\n") ? m.index : m.index + 1];
    at = m.index + m[0].length;
  }
  if (at < to) yield [at, to];
}

/** A paragraph break in the middle of a sentence: no full stop, colon or comma before it, "(a)" or a small letter after. */
/** "... interest thereon at" / "1.5 percent per month": the figure looked like a clause number. */
const BROKEN_AT_FIGURE = /\b(?:at|of|by|to|than|within|for|exceed|and|or)\s*\n\n\d[\d.,]*\s*(?:%|per\s?cent|days|months|years)/;
const RUNS_ON = /[\p{L}\d]\s*\n\n(?:\(a\)\s|\p{Ll}{2})|\b(?:at|of|by|to|than|within|for|exceed|and|or)\s*\n\n\d[\d.,]*\s*(?:%|per\s?cent|days|months|years)/u;
const NUMBERING = /^\W*(?:(?:section|clause|article|schedule|exhibit|annex|appendix)\s+)?(?:\d{1,3}(?:\.\d{1,3})*[.)]?|\([a-z\d]{1,3}\)|[A-Z][.)])\s+/i;
/** A short numbered clause can be set like a heading: "2.1 Initial Term: 12 months", "4.2 No refund is given." */
function saysSomething(title: string): boolean {
  const own = title.replace(/^#+\s*/, "").replace(NUMBERING, "").trim();
  const words = (own.match(/\p{L}{2,}/gu) ?? []).length;
  return (/:\s*\S/.test(own) && !/^(?:schedule|exhibit|annex|appendix|section|part|article|attachment)\b/i.test(own)) || (words >= 4 && /[.;]$/.test(own)) || words >= 14 || /[$\u20ac\u00a3]\s?\d|\d\s?%/.test(own);
}

/** Every piece of body text, in order: the sentences to review, and what is set aside, with why. */
export function* piecesOf(pages: readonly Page[]): Generator<Piece> {
  let heading = "";
  // A heading under "Special Terms" ("4.1 Holdback") is still special; the next one of the same level is not.
  let specialLevel: number | undefined;
  for (const page of pages) {
    if (page.status !== "ok") continue;
    const marks = page.lines.filter((l) => l.suspicious === true || l.toc === true);
    const blocks: Block[] = [];
    for (const block of page.blocks) {
      const last = blocks[blocks.length - 1];
      // "... equal to the lesser of" / "(a) the increase in the index": one sentence set as two paragraphs.
      if (last !== undefined && last.kind !== "heading" && last.kind !== "table" && block.kind !== "table" && (block.kind !== "heading" ? RUNS_ON : BROKEN_AT_FIGURE).test(page.text.slice(last.start, block.start + 20))) blocks[blocks.length - 1] = { ...last, end: block.end, lines: [...last.lines, ...block.lines] };
      else blocks.push(block);
    }
    for (const block of blocks) {
      if (block.kind === "heading") {
        const title = block.title ?? page.text.slice(block.start, block.end);
        const said = saysSomething(page.text.slice(block.start, block.end));
        if (!said) {
          heading = title;
          const level = block.level ?? 1;
          if (specialLevel === undefined || level <= specialLevel) specialLevel = SPECIAL_HEADING.test(title) ? level : undefined;
          yield { page: page.n, start: block.start, end: block.end, text: page.text.slice(block.start, block.end), special: false, kind: "heading" };
          continue;
        }
      }
      const rows = block.kind === "table" ? block.lines.map((i) => page.lines[i]).filter((l) => l !== undefined).map((l) => [l.start, l.end] as [number, number]) : [[block.start, block.end] as [number, number]];
      for (const [from, to] of rows) {
        // A run-in heading ("4. Special terms. The first ...") holds for the rest of its paragraph.
        let runIn = "";
        for (const [a, b] of pieces(page.text, from, to)) {
          const raw = page.text.slice(a, b);
          const start = a + (raw.length - raw.trimStart().length);
          const text = raw.trim();
          if (text === "") continue;
          const words = (text.match(/\p{L}{2,}/gu) ?? []).length;
          const section = (runIn || heading).replace(/\s+/g, " ").trim().slice(0, 120);
          const piece: Piece = { page: page.n, start, end: start + text.length, text, special: specialLevel !== undefined || SPECIAL_HEADING.test(section), kind: "sentence", ...(section === "" ? {} : { section }) };
          const mark = marks.find((l) => l.start < b && a < l.end);
          if (mark !== undefined) piece.kind = mark.suspicious === true ? "instruction_like" : "contents";
          else if (words <= 5 && SPECIAL_HEADING.test(text.replace(/[.:]$/, ""))) {
            runIn = text;
            piece.kind = "heading";
          } else if (words < (/[$\u20ac\u00a3\d]/.test(text.replace(NUMBERING, "")) ? 1 : 3) && !(words > 0 && /:\s*\S/.test(text))) piece.kind = "fragment";
          yield piece;
        }
      }
    }
  }
}

export function* sentencesOf(pages: readonly Page[]): Generator<Sentence> {
  for (const { kind, ...sentence } of piecesOf(pages)) if (kind === "sentence") yield sentence;
}

function figuresIn(text: string, order: DateOrder | undefined): string[] {
  const dates = findDates(text, order === undefined ? {} : { dateOrder: order });
  const all: ValueMatch[] = [...findMoney(text), ...findPercent(text), ...dates, ...findDuration(text), ...findDays(text)];
  const kept = all.filter((m, i) => !all.some((o, j) => j < i && o.start < m.end && m.start < o.end)).sort((a, b) => a.start - b.start);
  return [...new Set(kept.map((m) => `${m.display}${m.ambiguous === undefined ? "" : " (two readings)"}`))];
}

/** A count in running text ("raised to 50"): not a clause number, an order number or a date. */
function counts(text: string, order: DateOrder | undefined): boolean {
  const bare = text.replace(NUMBERING, "").replace(/\b[\p{L}\d]+(?:[-/][\p{L}\d]+)+\b|\b(?:section|clause|article|schedule|exhibit|annex|no\.?|#)\s*\d[\d.]*/giu, " ");
  const dates = findDates(bare, order === undefined ? {} : { dateOrder: order });
  return numericTokens(bare).some((t) => !dates.some((d) => d.start <= t.start && t.end <= d.end));
}

const LABEL_LINE = /^[^.:|]{2,60}:\s*[^.]{0,80}\.?$/;
const plainLabel = (text: string): string => text.replace(/[*_]+/g, "").replace(NUMBERING, "").replace(/\([^)]*\)/g, " ").split(":")[0]?.trim().toLowerCase().replace(/\s+/g, " ") ?? "";

/**
 * `covered`: spans an extracted field already reports, so a plain "Term: 12 months" is not listed again. `labels`: the
 * labels of the fields that were found, so the same field stated twice ("Total Contract Value: ...") is not either.
 */
export function reviewTerms(doc: Pick<DocumentJson, "pages" | "date_order">, covered: readonly { page: number; start: number; end: number }[] = [], labels: ReadonlySet<string> = new Set()): TermReview {
  const out: TermReview = { known: [], unclassified: [], other: [], sentences: 0, accounting: Object.fromEntries(PLACES.map((p) => [p, 0])) as Record<Place, number> };
  const pieces = [...piecesOf(doc.pages)];
  // Relations are asked for the whole document at once: what one sentence ends, the next may keep.
  const statements = pieces.flatMap((p, piece) => (p.kind === "sentence" ? statementsOf(p.text).map((text) => ({ piece, text })) : []));
  const after = statements.map((s, i) => newTextAfter(s.text, function* () {
    for (let j = i + 1; statements[j]?.piece === s.piece; j += 1) yield { text: statements[j]?.text ?? "", kind: "sentence" };
    for (let j = s.piece + 1; j < pieces.length; j += 1) yield pieces[j] as Piece;
  }()));
  const kinds = relationsOf(statements.map((s) => s.text), after);
  // A replaced section known only by its number: the reader is told to look, since ARR depends on what it holds.
  const toRead = new Set(statements.filter((s, i) => sectionSwap(s.text, after[i])?.read === true).map((s) => s.piece));
  const relations = pieces.map((): Relation[] => []);
  statements.forEach((s, i) => { const kind = kinds[i] ?? null; if (kind !== null) relations[s.piece]?.push(kind); });
  let before: Place | undefined;
  for (const [i, { kind, ...sentence }] of pieces.entries()) {
    const place = kind === "sentence" ? reviewOne(sentence, relations[i] ?? [], toRead.has(i), doc.date_order, covered, labels, out, before) : kind;
    before = place;
    if (kind === "sentence") out.sentences += 1;
    out.accounting[place] += 1;
  }
  return out;
}

/** The statements a semicolon parts ("...; this ends OF-9"), or the sentence itself. "(a) ...; (b) ..." is one. */
const statementsOf = (text: string): string[] => text.split(/;\s+(?!\(?[a-z\d]{1,3}\)\s)/);

/** Put one sentence on its list, or say which field or table already holds it. */
function reviewOne(sentence: Sentence, kinds: readonly Relation[], readSection: boolean, order: DateOrder | undefined, covered: readonly { page: number; start: number; end: number }[], labels: ReadonlySet<string>, out: TermReview, before?: Place): Place {
  const { special, ...hit } = sentence;
  const figures = figuresIn(hit.text, order);
  if (figures.length > 0) hit.figures = figures;
  // A sentence is shown whole; a rule may fit it whole or one of the statements a semicolon parts ("...; this ends OF-9").
  const parts = [hit.text, ...statementsOf(hit.text).filter((p) => p !== hit.text)];
  const rules = RULES.filter((r) => parts.some((t) => r.all.every((re) => re.test(t)) && r.none?.test(t) !== true)).filter((r, i, all) => all.findIndex((o) => o.term === r.term) === i);
  for (const r of rules) out.known.push({ term: r.term, affects: r.affects, ...hit, ask: r.ask });
  const relations = new Set(kinds);
  if (relations.size > 1) relations.delete("relation_unclear");
  for (const relation of relations) out.known.push({ term: relation, affects: ["arr", "revenue", "billing", "renewal"], ...hit, ask: readSection && relation === "amends_earlier_paper" ? READ_THE_SECTION : RELATION_ASKS[relation] });
  const party = parts.some(isNewParty);
  if (party) out.known.push({ term: "change_of_party", affects: ["arr", "billing", "renewal", "operations"], ...hit, ask: "Who is the customer from now on, from what date, and who owes what was invoiced before? Change the account, do not book a new deal." });
  if (rules.length > 0 || relations.size > 0 || party) return "known";
  const may = COMMERCIAL.filter(([, re]) => re.test(hit.text)).map(([name]) => name);
  const obliges = OBLIGES.test(withoutMay(hit.text));
  const restricts = RESTRICTS.test(hit.text);
  const label = LABEL_LINE.test(hit.text);
  const known = covered.some((c) => c.page === hit.page && c.start < hit.end && hit.start < c.end);
  if (!special && !restricts) {
    if (known && !obliges && hit.text.length < 80) return "field";
    // "Subscription Start Date: April 1, 2026", already a field.
    if (known && /^[^.:|]{2,60}:\s*\S+(?:\s+\S+){0,3}$/.test(hit.text) && !OBLIGES.test(withoutMay(hit.text.split(":")[1] ?? ""))) return "field";
    if (label && figures.length > 0 && labels.has(plainLabel(hit.text)) && !OBLIGES.test(withoutMay(hit.text.split(":")[1] ?? ""))) return "field";
    // A price table's own rows ("Platform | 50 | $48,000.00"): short cells and no wording that changes anything.
    if (!obliges && hit.text.includes(" | ") && hit.text.split(" | ").every((cell) => cell.trim().split(/\s+/).length <= 6)) return "table_row";
  }
  // "Signed On: 4 May 2027", "Order Form No.: 12": who, when and which paper, not a term. Its value decides.
  const value = label ? (hit.text.split(":").slice(1).join(":") ?? "") : hit.text;
  const money = findMoney(value).length + findPercent(value).length + findDuration(value).length + findDays(value).length > 0;
  // "Mid-year step: quantity moves to 40 machines on 1 May": a label with a whole statement after it.
  const states = (value.match(/\b[a-z]{2,}\b/g) ?? []).length >= 4;
  const commercial = label && !states ? money || COMMERCIAL.some(([, re]) => re.test(value)) || (/\d/.test(value) && /\b(?:quantit(?:y|ies)|committed|contracted|number\s+of)\b/i.test(hit.text.split(":")[0] ?? "")) : may.length > 0 || figures.length > 0 || counts(hit.text, order);
  // "The increases may lapse. They end if ...": the sentence goes on about the listed one before it, and adds a condition.
  const goesOn = before === "known" || before === "unclassified" ? /^(?:They|These|Those|It|This|Such)\s+(?:\w+\s+){1,12}?(?:if|unless|once|until|as\s+soon\s+as)\b/.test(hit.text.replace(NUMBERING, "")) : false;
  if (!special && !restricts && !commercial && !goesOn) {
    out.other.push(hit);
    return "other";
  }
  out.unclassified.push({ ...hit, may_affect: may, why: special ? "special_terms_section" : obliges || restricts ? "commercial_obligation" : "commercial_statement" });
  return "unclassified";
}
