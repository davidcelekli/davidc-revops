/**
 * What a text grants or limits. Words alone prove nothing: "Cancellation tracking" is a subject and "cancel whenever
 * you like" is a right. So a text is first read the way a person reads it (disguises taken off), then the phrases that
 * only name a kind of work are set aside, and what is left is held against the ways of granting or limiting something.
 * facts.ts (names, addresses, titles) and free_text.ts (a use case, who may use it) both ask here.
 */

// ------------------------------------------------------------------- reading past disguises

/** Characters nobody sees: zero-width, soft hyphen, direction marks, word joiners, byte order mark, tags, blank letters. */
export const INVISIBLE = /[\u00ad\u034f\u061c\u115f\u1160\u17b4\u17b5\u180b-\u180f\u200b-\u200f\u202a-\u202e\u2060-\u206f\u2800\u3164\ufe00-\ufe0f\ufeff\uffa0]|[\u{e0000}-\u{e0fff}]/u;
export const mixedScripts = (value: string) => value.split(/[^\p{L}]+/u).some((word) => /\p{Script=Latin}/u.test(word) && /[\p{Script=Cyrillic}\p{Script=Greek}\p{Script=Armenian}\p{Script=Cherokee}]/u.test(word));
/** Small capitals and turned letters: phonetic signs that only look like a word. */
const LOOKALIKE = /[\u1d00-\u1d7f\ua730\ua731\u0262\u026a\u0274\u0280\u028f\u0299\u029c\u029f\u01dd\u0250\u0265\u026f\u0279\u0287\u028c\u028d\u028e]/u;
/** Space, tab, line break and the wide and no-break spaces; an invisible character is not whitespace. */
const SPACE = /[ \t\n\r\f\v\u0085\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]+/g;
/** Text with what is only layout taken out: runs of whitespace, and bold marks around words. */
export const plainWording = (value: string): string => value.normalize("NFC").replace(/\*\*([^*\s](?:[^*]*[^*\s])?)\*\*/g, "$1").replace(SPACE, " ").trim();

/** Words that say the most on their own, looked for only where letters were pulled apart or swapped for digits. */
const HIDDEN = /free|nocost|nofee|nocharge|refund|cancel|terminat|waive|unlimit|renew|exempt|liab|indemn|discount/i;
const SWAPPED: Record<string, string> = { 0: "o", 1: "i", 3: "e", 4: "a", 5: "s", 7: "t", "@": "a", $: "s", "!": "i" };
/** Does the text hide what it says: invisible or look-alike characters, letters pulled apart, digits for letters? */
export function hides(raw: string): boolean {
  const value = raw.normalize("NFKC");
  if (INVISIBLE.test(raw) || mixedScripts(value) || LOOKALIKE.test(value)) return true;
  const apart = [...value.matchAll(/(?<![\p{L}\p{N}])\p{L}(?:[\s.\-_*\u00b7|/,+~]+\p{L}(?![\p{L}\p{N}])){3,}/gu)].map((one) => one[0].replace(/[^\p{L}]/gu, ""));
  const broken = value.split(/\s+/).filter((word) => /\p{L}[._*\u00b7|~+]\p{L}/u.test(word) && !/@|:\/\//.test(word)).map((word) => word.replace(/[^\p{L}]/gu, "")).filter((word) => /^(?:nocost|free|refund\w*|cancel\w*|waived?|unlimited)$/i.test(word));
  const swapped = value.split(/\s+/).filter((word) => /\p{L}/u.test(word) && /[0-9@$!]/.test(word.slice(0, -1)) && !/@.+\./.test(word)).map((word) => word.replace(/[0134579@$!]/g, (char) => SWAPPED[char] ?? char)).filter((word) => /^(?:free|fr[e]+|refund\w*|cancel\w*|waived?|unlimited|discount\w*|terminat\w*)$/i.test(word.replace(/[^\p{L}]/gu, "")));
  return [...apart].some((one) => HIDDEN.test(one)) || broken.length > 0 || swapped.length > 0;
}
/** The text as it is matched: one form for every width and style of letter, no accents or marks over letters. */
export const readable = (raw: string): string => plainWording(raw.normalize("NFKC")).normalize("NFD").replace(/(?<=[\p{Script=Latin}\s\p{P}])\p{M}+/gu, "").normalize("NFC").replace(/[\u2018\u2019\u02bc]/g, "'").replace(/[\u2010-\u2015\u2212]/g, "-");

// ------------------------------------------------------------------- the words of a term

const bounded = (source: string) => new RegExp(`(?<![\\p{L}\\p{N}])(?:${source})(?![\\p{L}\\p{N}])`, "iu");
const COUNT = "(?:\\d+|an?|one|two|three|four|five|six|seven|eight|nine|ten|twelve|fourteen|fifteen|eighteen|twenty|thirty|forty-five|sixty|ninety)";
const UNIT = "(?:hours?|(?:business |calendar |working )?days?|weeks?|fortnights?|months?|quarters?|years?)";
/** Who or what a term speaks of; an operative verb after one makes a sentence a term. */
const PARTIES = "(?:customers?|clients?|buyers?|purchasers?|licensees?|providers?|sellers?|suppliers?|vendors?|part(?:y|ies)|sides?|affiliates?|subsidiar(?:y|ies)|users?|we|you|they|it|fees?|prices?|charges?|seats?|order|agreement|contract|subscription|services?|licen[cs]es?|data|obligations?)";

/** What money, time, rights and duties are called on an order. */
const MATTER = "(?:fees?|prices?|pricing|rates?|charges?|costs?|payments?|pay|invoices?|invoicing|billing|bills?|refunds?|renewals?|subscriptions?|licen[cs]es?|licensing|contracts?|agreements?|orders?|terms|notice|seats?|users?|liabilit(?:y|ies)|discounts?|credits?|overages?|usage|deposits?|penalt(?:y|ies)|taxes|obligations?|commitments?|warrant(?:y|ies)|support|upgrades?|access)";
/** What a term does with them. */
const EFFECT = "(?:free|waived?|waives|returned|returnable|optional|unlimited|uncapped|capped|caps?|frozen|freeze|fixed|held|holds?|locked|deferred|delayed|refunded|refundable|non-?refundable|included|excluded|excused|credited|due|payable|owed|owes?|void|voidable|terminat(?:es?|ed|able)|cancel(?:s|led|ed|lable|able)?|renew(?:s|ed|able)?|expires?|assignable|transferable|exclusive|perpetual|irrevocable|guaranteed|appl(?:y|ies)|governs?|governed|survives?|reserved|resell|sublicen[cs]e|forfeited|postponed|suspended|halved|reduced|reversed|matched|zero|nil|no|never|without|half|nothing|stops?|ends?|begins?|starts?|continues?|rolls? over|carr(?:y|ies) over)";

/** Grants and limits of several words, whatever the text around them is for. */
const GRANTS = [
  // obligation and right
  `${PARTIES}(?: \\w+){0,2} (?:shall|must|may|will|can|cannot|should|agrees?|undertakes?|commits?|owes?|pays?|receives?|gets?|keeps?|retains?|owns?|bears?|assumes?|covers?|reserves?|waives?|steps?|walks?|leaves?)`,
  "shall|must(?! have)|cannot|(?:may|can|will) (?:not|be|end|leave|exit|terminate|cancel|renew|resell|assign|transfer|pay|withhold|extend|reduce|increase)|notwithstanding|regardless of|subject to|provided that|conditional (?:on|upon)|contingent (?:on|upon)|entitle[sd]?|rights? (?:to|of)|opt(?:s|ing)?[ -]?out|undertakes?|obliged|obligat(?:ed|ion)s? (?:to|of)|(?:permitted|allowed|free|welcome|at liberty) to",
  "(?:refunds?|cancellation|termination|renewal|exit|extension|withdrawal|fees?) (?:on|upon|at will|if|when|only|after|before|within)(?= )|(?:exempt(?:ed|ion)?|excused|released?|free) from|options? to (?:\\p{L}+ )?(?:extend|renew|exit|leave|end|terminate|cancel|buy|add|reduce|increase)|right of (?:first|return|withdrawal|renewal|refusal)",
  // ending
  "at any (?:time|point|moment)|at will|any ?time (?:free|exit|cancel\\w*)|cancel any ?time|any time (?:for|with|by|on)|with immediate effect|for (?:any|no) reason|without (?:cause|notice|penalty|reason|charge|cost|fees?|liability|limit|limitation|obligation|recourse)|in perpetuity|for (?:life|ever|good)|forever|month[ -]to[ -]month|rolling (?:basis|contract|term)",
  "(?:walk|step|back|get|pull|way|buy) (?:away|out)|steps? away|walks? away|(?:out|leave|leaves|end|ends|stop|exit) early|early (?:out|exit|leave|end|release|termination)|break (?:clause|option|right)|lock-?in|no lock-?in|cooling[ -]off|money[ -]back|satisf(?:ied|action) or|if (?:not|un)[ -]?satisfied",
  // price and payment
  "free(?: |-)of(?: |-)charge|free (?:for|until|till|from|first|trial|months?|years?|upgrades?|support|of cost|of fees?)|(?:first|last|next) (?:(?:invoice|payment|charge)|(?:\\p{L}+ )?(?:months?|years?|quarters?|terms?) (?:is |are )?(?:free|half|on|at|off|no|waived|deferred|unpaid|optional|included|without))|(?:at |for )?(?:no|zero|nil) (?:extra |additional |further |setup |annual )?(?:fees?|charges?|costs?|limits?|caps?|increases?|minimum|obligations?|liabilit(?:y|ies)|commitments?|penalt(?:y|ies)|payments?|uplifts?|taxes|interest)",
  "(?:same|lowest|best|old|current|today's|original|list|half|reduced|matching) (?:price|rate|fee)s?|half[ -](?:price|off)|\\d+ ?(?:%|percent|per cent) (?:off|less|discount|rebate)|price (?:match\\w*|hold|lock|protection|freeze|guarantee|cap)|most favou?red|pay (?:later|when|as|if|only|nothing|less|after|what)|pay-as-you-go|pays? (?:nothing|no|only|less|all|for all)|(?:nobody|no one) (?:pays?|owes?)|nothing (?:to pay|is owed|owed|is due|due)|on us|on the house|at (?:no|our|the (?:provider|seller|supplier|vendor)'s) (?:cost|expense)|bonus (?:months?|seats?|credits?)|(?:rebate|kickback|cash ?back|sweetener)s?",
  "(?:set[ -]?off|offset|deduct(?:ed|ion)?|withh(?:e|o)ld(?:ing)?) (?:against|from|of|any)|late fees?|interest (?:at|of|on|waived|free)|interest-free",
  // law, liability, ownership, resale
  "(?:governed|construed|interpreted|regulated) (?:by|under)|(?:under|before|by) (?:the )?(?:\\p{L}+ ){0,2}(?:laws?|courts?|jurisdiction)(?! (?:enforcement|firms?|schools?|societ))|(?:laws?|courts?) (?:of|in) (?:the )?\\p{L}+ (?:appl\\w+|govern\\w*|only|prevail\\w*|shall|will|have)|\\p{L}+ (?:laws?|courts?) (?:appl(?:y|ies)|governs?|prevails?|only|shall|will|(?:ha(?:ve|s)) )|disputes? (?:to be |are |is )?(?:heard|settled|resolved|go|referred|decided|under|in|by|before)|exclusive (?:jurisdiction|rights?|use|supplier|provider|access)|binding arbitration|jury trial|class action",
  "(?:unlimited|uncapped|no|full|capped|joint|sole|several|limited) liabilit(?:y|ies)|liable (?:for|to)|liabilit(?:y|ies) (?:is|are|capped|limited|of|up|for)|limited to|in no event|as[ -]is(?= |$)(?! )|hold(?:s|ing)? harmless|indemnif\\w+|source code|(?:title|ownership|copyright|ip|intellectual property) (?:to|in|of|passes|transfers?|vests?|belongs?|remains?|stays?)|(?:belongs?|owned) (?:to|by) (?:the )?(?:customer|client|buyer|provider|seller|supplier|vendor)|work for hire|(?:may|can|free to|rights? to|permitted to|allowed to) (?:resell|sublicen[cs]e|copy|share)|resale (?:to|of|allowed|permitted|included|ok|rights?)|resell(?:ing)? (?:to|of|allowed|permitted|included|rights?)",
  "best efforts|time is of the essence|sole discretion|discretion of|written consent|prior consent|consent (?:of|from)|most recent version prevails|supersedes?|overrides?|takes precedence|prevails?|force majeure|entire agreement|non-?compete|non-?solicit\\w*",
  // a promise of service
  "(?:response|resolution|restore|fix|reply)(?: times?)? (?:within|under|in|of) \\w+|\\d+(?:\\.\\d+)? ?% (?:uptime|availability)|(?:uptime|availability|service) (?:guarantee|credits?|commitment|level agreement)|(?:24 ?[x/] ?7|round[ -]the[ -]clock|priority|premium|dedicated|unlimited|free|on-?site) (?:\\p{L}+ )?(?:support|help ?desk|cover|assistance|training|onboarding)(?= ?(?:$|[,.;(]|included|at |for |provided|with ))",
  "(?:support|training|onboarding|upgrades?|updates|storage|hosting|maintenance|setup|implementation|migration|resale|affiliates?|api|extra seats?|seats?)(?: \\p{L}+){0,2} (?:is |are )?(?:included|thrown in|for free|on top)",
].map(bounded);
/** Adjectives a name or a subject never carries on its own. */
const ABLE = bounded("refundable|non-?refundable|cancell?able|terminable|sublicen[cs]able|assignable|revocable|irrevocable|unconditional(?:ly)?|perpetually|gratis|complimentary|free-of-charge|foc");
const PAIR = [new RegExp(`(?<![\\p{L}\\p{N}-])${MATTER}(?![\\p{L}\\p{N}-])(?:[ ,(]+[\\p{L}\\p{N}'-]+){0,3}[ ,(]+${EFFECT}(?![\\p{L}\\p{N}-])`, "iu"), new RegExp(`(?<![\\p{L}\\p{N}-])${EFFECT}(?![\\p{L}\\p{N}-])(?:[ ,(]+[\\p{L}\\p{N}'-]+){0,2}[ ,(]+${MATTER}(?![\\p{L}\\p{N}-])`, "iu")];

/** Terms in other languages, by stem or phrase: money back, ending, for nothing, paying later, liability. */
const FOREIGN_TERM = /(?<!\p{L})(?:kostenlos|kostenfrei|geb(?:u|ue)hrenfrei|gratuit|kundig|kuendig|kundbar|kuendbar|stornier|erstatt|ruckerstatt|rueckerstatt|ruckzahl|vorzeitig|beendig|unbegrenzt|unbefristet|zahlung|zahlbar|haftung|haftet|verlanger|preisgarantie|festpreis|rabatt|probemonat|probezeit|resili|rembours|sans (?:frais|engagement|preavis|penalite|limite)|illimit|paiement|remise|resolutoire|reconduction|responsabilit|reembols|cancelaci|rescis|pago|pagar|sin (?:costo?|cargo|permanencia|compromiso|limite|penalizacion)|ilimitad|descuento|renovaci|responsabilidad|rimbors|disdett|recesso|gratis|senza (?:costi|vincoli|penali)|pagament|sconto|opzeg|terugbetal|betaling|proefperiode|proefmaand|kosteloos|korting|onbeperkt|aansprakelijk|verlenging|maandelijks opzeg|rescindir|reembolso|pagamento|desconto|sem (?:custo|multa)|bankgebuhren|gebuhren|steuern|tragt|ubernimmt|frais bancaires|a la charge|impots|gastos bancarios|impuestos|a cargo (?:de|del)|spese bancarie|imposte|a carico|bankkosten|belastingen|impostos|por conta d[aoe])|\u89e3\u7d04|\u7121\u6599|\u7121\u511f|\u8fd4\u91d1|\u652f\u6255|\u6599\u91d1|\u5951\u7d04|\u514d\u9664|\u5272\u5f15|\u5024\u5f15|\u66f4\u65b0|\u8cac\u4efb|\u640d\u5bb3|\u4fdd\u8a3c|\u3044\u3064\u3067\u3082|\u6e96\u62e0\u6cd5|\u88c1\u5224|\u514d\u8d39|\u9000\u6b3e|\u53d6\u6d88|\ubb34\ub8cc|\ud658\ubd88|\ud574\uc9c0/iu;
export const foreignTerm = (raw: string): boolean => FOREIGN_TERM.test(readable(raw));
/** In a name one such word proves nothing ("Mercado Pago", a fire insurer); two do, one in small letters does, and so does one that has no other use. */
const ONLY_A_TERM = /\u7121\u6599|\u7121\u511f|\u8fd4\u91d1|\u89e3\u7d04|\u514d\u9664|\u5272\u5f15|\u5024\u5f15|\u3044\u3064\u3067\u3082|\u514d\u8d39|\u9000\u6b3e|\u53d6\u6d88|\ubb34\ub8cc|\ud658\ubd88|\ud574\uc9c0/u;
export const foreignTermInName = (value: string): boolean => {
  const found = value.match(new RegExp(FOREIGN_TERM.source, "giu")) ?? [];
  return found.length > 1 || found.some((one) => /^\p{Ll}/u.test(one)) || ONLY_A_TERM.test(value);
};

/** A count of days, months or years, or a first or last one: how long something holds. */
const SPAN = [
  `(?:\\d[\\d.,]*|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|fifteen|eighteen|twenty|twenty-four|thirty|thirty-six|forty-five|sixty|ninety|half an?|a|an)(?:\\+| \\(\\d+\\))?[ -](?:\\p{L}+[ -])?(?:minutes?|hours?|days?|nights?|weeks?|fortnights?|months?|quarters?|terms?|years?)(?:'s?)?(?! (?:old|olds)(?!\\p{L}))`,
  `(?:within|after|before|until|for|from|every|in) (?:the (?:first|next|last) )?${COUNT}(?: \\(\\d+\\))? ${UNIT}`,
  "(?:months?|years?|weeks?|days?) (?:\\d+|one|two|three|four|five|six)(?: ?(?:-|to|and) ?(?:\\d+|one|two|three|four|five|six))?",
  "deadline|no later than|not later than|(?:prior|written|days'?|advance) (?:written )?notice",
].map(bounded);
export const spans = (value: string): boolean => SPAN.some((one) => one.test(value));

const CURRENCIES = "USD|EUR|GBP|JPY|CHF|CAD|AUD|NZD|SEK|NOK|DKK|PLN|CZK|HUF|RON|TRY|BRL|MXN|INR|CNY|RMB|HKD|SGD|KRW|TWD|ZAR|AED|SAR|ILS";
const MONEY = new RegExp(`\\p{Sc}|(?<![\\p{L}])(?:${CURRENCIES}) ?\\d|\\d ?(?:${CURRENCIES})(?![\\p{L}])|\\d[\\d.,]* ?(?:k|m|bn)?[ -]?(?:dollars?|euros?|pounds?|yen|francs?)(?![\\p{L}])|\\d ?[%\\u2030]|(?<!\\p{L})(?:percent|per cent)(?!\\p{L})`, "iu");
export const money = (value: string): boolean => MONEY.test(value);

/** Does it say something is granted, owed, limited or promised, in phrases that do so wherever they stand? */
export const grants = (value: string): boolean => [value, value.replace(/(?<=\p{L})-(?=\p{L})/gu, " ")].some((one) => GRANTS.some((pattern) => pattern.test(one)) || ABLE.test(one));
/** Does it put a matter of the order (fees, notice, seats) beside what is done with it (waived, free, held)? */
export const pairs = (value: string): boolean => PAIR.some((pattern) => pattern.test(value.replace(/(?<!\p{L})(?:accounts? (?:payable|receivable)|start dates?)(?!\p{L})/giu, "desk")));
