import { foreignTerm, grants, hides, money, pairs, plainWording, readable, spans } from "./grants.ts";

/**
 * The free text a quote puts in front of the customer: the wordy blanks (a use case, who may use it, remittance
 * details), a custom line's description, a year's label and period. Nobody can list every way of writing a term, so this
 * does not try to prove text harmless. It says when text needs legal's approval before it goes out: it grants or limits
 * something, it is not in English (the language the checks read), it holds money, a time span or an amount of something
 * sold, it hides characters, or it is long. Text it lets through is still listed for the approver as not checked (wording.ts).
 */

/** The longest a short description may be, in characters. [pack default] */
export const FREE_TEXT_LIMIT = 160;

// ------------------------------------------------------------------- a subject or a term

const bounded = (source: string, flags = "iu") => new RegExp(`(?<![\\p{L}\\p{N}])(?:${source})(?![\\p{L}\\p{N}])`, flags);
/** Work done with software. Words in front of one only say what the work is about: "customer refund tracking". */
const WORK = "(?:accounting|administration|alerts?|analys(?:is|es)|analytics|approvals?|audit(?:s|ing)?|automation|benchmarking|budgeting|calculations?|calendars?|checks?|classification|collection|compliance|coordination|dashboards?|desks?|detection|dispatch|estimation|evaluation|follow-?ups?|forecast(?:s|ing)?|handling|histories|history|insights?|intake|investigations?|journals?|ledgers?|logs?|logging|management|matching|metrics|model(?:s|l?ing)|monitoring|operations|optimi[sz]ation|planning|plans?|prediction|prevention|processing|processes|programmes?|programs?|queues?|reconciliations?|records?|registers?|reminders?|reports?|reporting|research|reviews?|routing|scheduling|scoring|simulations?|stud(?:y|ies)|surveys?|systems?|teams?|department|tracking|trends?|triage|validation|visibility|workflows?)";
/** Work named first: "tracking payments and refunds", "forecasting of renewals". */
const DOING = "(?:administering|analy[sz]ing|auditing|automating|calculating|checking|classifying|collecting|comparing|coordinating|counting|detecting|estimating|forecasting|handling|investigating|logging|managing|mapping|matching|measuring|model?ling|monitoring|organi[sz]ing|planning|predicting|preventing|processing|reconciling|recording|reporting|reviewing|routing|scheduling|scoring|simulating|studying|tracking|triaging|validating|understanding|reducing|(?:analysis|management|tracking|monitoring|reporting|forecasting|oversight|processing|reconciliation)(?: of| on))";
/** Words that make what follows a grant, never a subject: "free reporting", "unlimited analytics", "no termination review". */
const NOT_A_SUBJECT = "(?!(?:free|unlimited|uncapped|complimentary|no|not|never|zero|nil|waived?|without|any|all|until|unless|if|when|our|your|we|you|they|may|can|will|must|shall|is|are|be|to|from|for|at|by|half|bonus|extra|gratis|included)(?![\\p{L}-]))";
const word = `${NOT_A_SUBJECT}[\\p{L}\\p{N}][\\p{L}\\p{N}'/&-]*`;
/** The customer's own business with its customers: "patient invoices", "wholesale invoicing". Ours with it is not among them. */
const OWN = "(?:(?:customer|client|supplier|vendor|wholesale|retail|patient|guest|member|student|tenant|sales|purchase|job|project|medical|freight|utility|insurance|parts|repair|rental|delivery|shipping|export|import) (?:and |& )?)+(?:invoic(?:es?|ing)|billing|quotes|quoting|estimates)";
const SUBJECTS = [new RegExp(`(?<![\\p{L}\\p{N}'-])${OWN}(?![\\p{L}\\p{N}'-])`, "giu"), new RegExp(`(?<![\\p{L}\\p{N}'-])(?:${word}(?:,? (?:and|or|&) |, | )){1,6}${WORK}(?![\\p{L}\\p{N}'-])`, "giu"), new RegExp(`(?<![\\p{L}\\p{N}'-])${DOING}(?: (?:the|and|of|on|how|${word}))?(?:,? (?:and|or|&) | ${word}|, ){1,8}(?![\\p{L}\\p{N}'-])`, "giu")];
/** Set phrases with "free" or "owned" in them that give nothing away. */
// What the customer does with its own people and suppliers: "bills and pays subcontractors", "hires and pays crews in their own currency".
const OWN_PAYING = /(?<!\p{L})(?:bills|invoices|approves|hires|rosters|schedules|onboards) and pays(?= (?:(?:its |their )?(?:staff|crews?|suppliers|contractors|subcontractors|freelancers|drivers|agents|vendors|artists|growers)(?: in (?:its|their) (?:own|local) currenc(?:y|ies))?|in (?:its|their) (?:own|local) currenc(?:y|ies))(?: and |[,.]|$))/giu;
const COMPOUND = /(?<!(?:old|last|previous|earlier|current|existing|agreed|legacy|our|your|'s|\d) )(?:price|rate) (?:list|book|card)s?(?![\p{L}])(?! (?:froze|fix|h[eo]ld|lock|firm|guarant|unchang|stay|stand|appl|forever|for |until|parity|as ))|(?<![\p{L}\p{N}-])free[ -](?:trade|text|zone|cash|port|range|fall|kick|school|church|press|speech|form|space)(?![\p{L}])|(?<![\p{L}\p{N}-])(?:wholly|majority|minority|partly|jointly|family|state|privately)[ -]owned(?![\p{L}])|(?<=\p{L}-)free(?![\p{L}])(?<!(?:charge|cost|fee|risk|rent|liability|interest|penalty|obligation|tax|royalty|payment)-free)/giu;
const DESCRIBES = bounded(`${WORK}|vs|budget|actual`);
const withoutSubjects = (value: string) => SUBJECTS.reduce((left, one) => left.replace(one, "topic"), value).split(/(?<=[,;:.()])|(?= (?:and|or|&) )/u).map((part) => (ordinaryTrade(part) ? "topic" : part)).join("");

/** What any business deals in: "subcontractor payments", "supplier price comparison". */
const TRADE = bounded("payments?|prices?|pricing|invoices|invoicing|bills|deposits", "giu");
/** Beside one of those words these say something is done with it: when, how much, to whose good. Or it speaks of this order. */
const DONE_WITH = bounded(`after|before|until|once|when|while|during|on|upon|at|by|from|within|without|in|with|per|as|than|then|only|no|not|none|never|any|all|every|each|both|same|first|last|next|later|late|early|now|today|extra|more|less|fewer|lower|higher|lowest|highest|best|better|cheaper|half|double|triple|zero|nil|free|fixed|firm|flat|net|full|partial|\\p{L}+ed|due|held?|hold|holds|freeze|frozen|lock|holiday|protection|match|cap|caps|ceiling|floor|guarantees?|certainty|stability|defer\\w*|relief|breaks?|options?|optional|rights?|back|terms?|reductions?|increases?|rises?|changes?|adjustments?|our|your|their|his|its|this|these|that|those|order|contract|agreement|service|services|licen[cs]es?|licen[cs]ing|seats?|users?|software|platform|product|products|subscription|renewal|exit|start|stop|begin|beginning|pause|skip|split|schedule|request|demand|arrears|advance|parity|partners?|preferred|special|friend\\w*|happy|introductory|launch|list|legacy|old|current|existing|previous|standard|loyalty|staff|cost|(?:to|for) the (?:customer|client|buyer)|year|years|month|months|quarter|week|day|\\d+`);
const ordinaryTrade = (part: string): boolean => {
  const words = part.split(/[^\p{L}\p{N}'-]+/u).filter(Boolean);
  const left = part.replace(TRADE, " ");
  // Some other word has to say whose or what for, and none may say what is done with it.
  return left !== part && words.length <= 8 && left.replace(/(?<!\p{L})(?:and|or|of|for|to|the|an?)(?!\p{L})/giu, " ").trim().length > 2 && !DONE_WITH.test(left);
};

/** A noun a term is about, or a subject ("renewal tracking"): it counts only outside the subjects. */
const NOUNS = {
  ending: bounded("terminations?|cancellations?|rescission|withdrawals?|renewals?|rollover|breach(?:es)?|expir(?:y|ation)|exits?|opt-?outs?|extensions?|trials?(?! balance)|acceptance"),
  money: bounded("refunds?|reimbursements?|waivers?|discounts?|rebates?|penalt(?:y|ies)|deposits?|royalt(?:y|ies)|surcharges?|overages?|prices?|pricing|fees?|charges?|credits?|parity"),
  paying: bounded("pay|payments?|invoic(?:es?|ing)|bills"),
  law: bounded("liabilit(?:y|ies)|indemnit(?:y|ies)|warrant(?:y|ies)|guarantees?|damages|jurisdictions?|arbitrations?|litigation|obligations?|assignments?|copyrights?|intellectual property|confidentiality|loss(?:es)?|compensation|rights?|terms(?: and conditions)?|conditions of|audits|uptime|availability"),
  most: bounded("maximum|cancelled|canceled|guaranteed|expired|owned|unpaid|overdue"),
};
/** Words that grant, limit or promise wherever they stand. A description speaks to nobody and allows nothing. */
const GIVING = {
  ending: bounded("terminat(?:e|es|ed|ing|able)|cancel(?:s|able|lable)?(?! (?:rates?|reasons?)(?!\\p{L}))|rescind\\w*|withdrawn?|renew(?:s|ed|able)?|auto-?renew\\w*|perpetual\\w*|irrevocabl\\w+|evergreen|to (?:leave|quit|stop|walk|extend)|on (?:a )?trial|on approval|sale or return|suspended|until|revocable|month to month"),
  money: bounded("refund(?:ed|able)|reimbursed|waived?|waives|discounted|complimentary|gratis|chargeable|charged|free|half-price|at cost|(?:additional|extra|more|spare|bonus) (?:users?|seats?|licen[cs]es?|modules?|copies)|freely|swap(?:s|pable|ped)?|(?:two|three|buy one|get one) (?:for|get)|rival'?s?|mfn|(?:day|hourly|daily) rates?"),
  paying: bounded("pays|paid|(?<!accounts )payable|bill(?:ed)|invoiced"),
  limit: bounded("unlimited|uncapped|capped|exclusiv\\w+|no more than|not exceed\\w*|not to exceed|minimum of|limited to|at (?:most|least) \\d+|excluded|excluding|any number|anyone|anybody|anywhere|anything|including (?:all|any|every|future)|future (?:products?|versions?|releases?|modules?|affiliates?|compan(?:y|ies)|entities|subsidiaries|members|sites?|users?)|(?:present|current|existing) (?:and|or) future|compet(?:e|es|ing)"),
  law: bounded("liable|indemnif\\w+|warrants?|warranted|assured|governing|obliged|entitle\\w*|binding|resold|resell\\w*|resale|sublicen[cs]\\w*|assign(?:s|able)|transferable|ownership|owns|title to|property of|responsib(?:le|ility) for|compensated|laws? of|courts? (?:of|in)|allowed|permitted|prevails?|wins|takes? (?:priority|precedence)|borne|bears?|invites?|non-?compete|same[ -]day (?:fix\\w*|response|repair|support|service)|dedicated (?:engineer|manager|contact|support|team)"),
  // the same said indirectly: a promise, a condition, a way out
  spoken: bounded("you(?:rs?|'\\p{L}+)?|we(?:'(?:re|ll|d|ve)| (?:are|would|offer|include|give|agree|promise|let|won't))|\\p{L}+n't|if|unless|in case|wherever|whoever|whatever|whichever|(?:as|so) long as|whenever|otherwise|happy to|glad to|willing to|prepared to|welcome(?: to)?|decides?|deciding|let (?:you|them|it|this|the (?:customer|client|buyer|contract|order))|(?:out|leave|end|ends|stop|exit) early|no (?:strings|questions|obligation|commitment)|stays? put|thrown in|(?:does )?not apply"),
};

// ------------------------------------------------------------------- numbers that mean something

const WORDS = "(?:two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|(?:twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)(?:-\\p{L}+)?|(?:a )?(?:hundred|thousand|million|dozen)|half)";
/** What an order sells by the number. Places and people ("3 clinics", "400 drivers") are only how big the customer is. */
const SOLD = "(?:users?|seats?|licen[cs]es?|affiliates|subsidiaries|entities|calls|credits|copies|points|api calls|environments|instances)";
const DATA = "(?:[kmgtp]b|bps|pts?|pct)";
const MONTHS = "(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)";
const MEASURE = [
  `(?:\\d[\\d.,]*|${WORDS})[ -](?:\\p{L}+ ){0,2}${SOLD}`, `\\d[\\d.,]* ?${DATA}`,
  "\\d{4}-\\d\\d-\\d\\d|\\d{1,2}[./]\\d{1,2}[./]\\d{2,4}", `(?:until|till|through|by|from|before|after) (?:the (?:end|start) of )?${MONTHS}`,
  "(?:until|till|through|by|from|before|after) (?:\\p{L}+ ){0,3}(?:19|20)\\d\\d|(?:until|till) ",
].map((one) => new RegExp(`(?<![\\p{L}\\p{N}.,])(?:${one})${"(?![\\p{L}\\p{N}])"}`, "iu"));
/** A number that is part of a name: a standard, a tier, a phase. */
const NAMED = /(?<![\p{L}\p{N}])(?:ISO(?:\/IEC)?|IEC|SOC|RFC|IFRS|ASC|PCI DSS|tier|level|phase|wave|type|version|q)[ /-]?\d[\d.:]*/giu;
/** How often something happens, and hours of work: "two deliveries a day", "orders per week", "24/7 dispatch". */
const RATE = /(?<![\p{L}\p{N}])(?:a|an|per|each|every) (?:hour|day|night|shift|week|month|quarter|year|season)(?![\p{L}\p{N}])|(?<![\p{L}\p{N}])24 ?[x/] ?7(?![\p{L}\p{N}])|(?<![\p{L}\p{N}])(?<!(?:within|in|after|for|every) )24(?:[ -]hour(?! (?:notice|response))(?= \p{L})| hours a day)|(?<![\p{L}\p{N}])(?:month|quarter|year)[ -]end(?![\p{L}\p{N}])|(?<=\d )(?:year|month|week|day)s?[- ]olds?/giu;
const DEADLINES = new RegExp(`(?<!\\p{L})(?:\\p{L}+ )?deadlines? (?:and \\p{L}+ )?(?=${WORK}(?!\\p{L}))`, "giu");
const measured = (value: string): boolean => {
  const left = value.replace(NAMED, "that").replace(RATE, "often").replace(DEADLINES, "topic ");
  return money(left) || spans(left) || MEASURE.some((one) => one.test(left));
};

// ------------------------------------------------------------------- is it English

const list = (words: string) => new Set(words.split(/\s+/).filter(Boolean));
/** Words of other languages that are not English words too: one is enough, whatever the rest of the text is in. */
const FOREIGN = list(`
  das dem und oder nicht ist sind wird werden wenn mit ohne f\u00fcr fuer auf aus bei nach \u00fcber ueber vom zum zur ein eine einen einem einer eines kein keine jederzeit kostenlos kostenfrei kunde kunden anbieter vertrag laufzeit
  k\u00fcndigung kuendigung k\u00fcndbar kuendbar k\u00fcndigen kuendigen monat monate monaten jahr jahre jahren tagen preis preise geb\u00fchr gebuehr geb\u00fchren gebuehren nutzer nur auch kann darf k\u00f6nnen koennen sowie bis zwischen innerhalb sofort rabatt erstattung haftung unbegrenzt
  les une sont sera peut peuvent sans avec pour dans chez leur leurs cette ces qui que tout toute tous toutes mois ans ann\u00e9e prix frais gratuit gratuite gratuitement r\u00e9silier resilier r\u00e9siliation resiliation remboursement rembourser utilisateurs donn\u00e9es donnees contrat lorsque jusqu fournisseur soci\u00e9t\u00e9
  puede pueden para por cualquier cuando meses precio precios usuarios contrato cancelar cliente clientes reembolso servicio servicios empresa informes datos seg\u00fan todos todas tambi\u00e9n pero este estos una sin
  pu\u00f2 puo possono senza qualsiasi mesi anno anni prezzo prezzi gratuito gratuita utenti contratto recedere disdire rimborso servizi servizio azienda dati della delle degli nella sono tutti tutte anche oppure entro
  pode podem sem com qualquer ano anos pre\u00e7o precos usu\u00e1rios utilizadores servi\u00e7o dados n\u00e3o nao tamb\u00e9m seus suas pelo pela uma
  het een zonder klant klanten gebruikers opzeggen opzegbaar altijd maanden maand jaar jaren prijs kosten kosteloos overeenkomst niet wordt mogen voor naar ook alleen
  och utan uden uten kund kunder avtal aftale avtale m\u00e5nader m\u00e5neder n\u00e4r n\u00e5r inte ikke kostnadsfritt opsige s\u00e4ga avsluta anv\u00e4ndare brugere brukere pris
  klient klienta klienci mo\u017ce moze bez op\u0142at oplat umowa umow\u0119 umowy miesi\u0119cy miesiecy dowolnym u\u017cytkownicy oraz nie jest cena
  asiakas voi milloin tahansa ilman maksutta sopimus sopimuksen kuukautta m\u00fc\u015fteri musteri herhangi \u00fccretsiz ucretsiz s\u00f6zle\u015fme
  pelanggan dapat tanpa kapan saja bulan tahun harga yang dengan untuk pengguna z\u00e1kazn\u00edk kdykoli smlouva \u00fcgyf\u00e9l b\u00e1rmikor clientul poate oricand
`);
/** Small words that join names in other languages: foreign only where nothing beside them is English. */
const JOINING = list("de du des d la le el los las del di da do dos das von van der den zu et en al y e");
/** Borrowed words English writes with an accent. */
const BORROWED = list("caf\u00e9 caf\u00e9s r\u00e9sum\u00e9 r\u00e9sum\u00e9s na\u00efve fa\u00e7ade clich\u00e9 expos\u00e9 d\u00e9cor voil\u00e0 \u00e0 cr\u00e8che d\u00e9but");
/** English words most short descriptions hold. One the languages above use too ("support", "stock") proves nothing and is left out. */
const ENGLISH = list(`
 the and for with from its only this that these those each every their our are were been has have had not than then they them who which where what when how into onto between across within through
 text search notes note case cases over under using used use uses plan plans review reviews line lines record records shared group hours people work working tasks task job jobs patients students drivers
 it as before after behind around near other own new more most less same both such some any all about above below out up by to
 team teams office offices company companies business department departments staff employees contractors users user seats buyer buyers sales warehouse store stores customer customers supplier suppliers
 data reports report dashboards dashboard analytics workspace payroll cash flow forecast spend quality health safety desk help field fleet retail internal external private   
 custom weekly daily monthly nightly yearly annual feed schema setup access tools tool platform systems hosting storage backup network security growth deal order orders invoice invoices invoiced payment payments price prices
 on file attached bank account transfer card cards reference ref number details payable branch statement
`);
const ENGLISH_ENDING = /(?:ing|ed|ly|ness|ship|ability|ful|less)$/;

/** Is this not English, or not clearly so? `names`: the parties' own names, in whatever language they are. */
function foreign(value: string, names: readonly string[]): boolean {
  let text = value;
  for (const name of names.map(plainWording).filter((one) => one.length > 1).sort((a, b) => b.length - a.length)) text = text.replaceAll(name, " ");
  if (/(?!\p{Script=Latin})\p{L}/u.test(text)) return true;
  const words = text.split(/\s+/).filter((one) => !/[@/]|\.\p{L}/u.test(one)).flatMap((one) => one.match(/\p{L}+/gu) ?? []);
  // A word of three letters or fewer counts as foreign only in small letters or at the start of a phrase: "Das Ltd" and "SIN" are names.
  if (words.some((one) => FOREIGN.has(one.toLowerCase()) && (one.length > 3 || one === one.toLowerCase() || (one === words[0] && /^\p{Ll}/u.test(words[1] ?? ""))))) return true;
  if (foreignTerm(text)) return true;
  const small = words.filter((one) => /^\p{Ll}/u.test(one));
  if (small.some((one) => /[^\u0000-\u007f]/.test(one) && !BORROWED.has(one))) return true;
  const english = DESCRIBES.test(text) || words.some((one) => ENGLISH.has(one.toLowerCase()) || ENGLISH_ENDING.test(one.toLowerCase()));
  return !english && (small.filter((one) => one.length > 1).length >= 4 || small.some((one) => JOINING.has(one)));
}

// ------------------------------------------------------------------- the answer

/** `paying`: the text is about where to pay, so words for paying and invoices say nothing by themselves. */
function readsAsTerm(raw: string, paying: boolean): boolean {
  const value = readable(raw).replace(COMPOUND, "plain").replace(OWN_PAYING, "handles").replace(paying ? /(?<!\p{L})(?:charge (?=card)|(?:automatically |auto[- ]?)?charged to (?:the )?card(?: on file)?(?=[,.]|$)|(?:charged|debited) (?:monthly|quarterly|annually|yearly|(?:automatically )?on (?:the )?(?:\d{1,2}(?:st|nd|rd|th)?|first|last day)(?: of (?:the|each|every) month)?)(?=[,.]|$))/giu : /(?!)/g, "").replace(paying ? /(?<!\p{L})your (?=(?:payment|invoice|bank|account|remittance|reference|transfer|advice))/giu : /(?!)/g, "the ");
  if (grants(value) || pairs(paying ? value.replace(/(?<!\p{L})(?:payments?|invoices?|orders?|bank charges)(?!\p{L})/giu, "that") : value)) return true;
  const left = withoutSubjects(value);
  const says = (words: Record<string, RegExp>, text: string) => Object.entries(words).some(([kind, pattern]) => !(paying && kind === "paying") && pattern.test(text));
  return says(GIVING, value) || says(NOUNS, left);
}

/**
 * Why this text needs legal's approval before the customer sees it, or null for a short English description with no
 * term and no measured number in it. Null does not mean the text was found harmless: it is listed as not checked.
 */
export function freeTextReason(raw: string, names: readonly string[] = [], paying = false): string | null {
  const value = plainWording(raw);
  // The parties' own names are facts, judged as such where they are given.
  let text = value;
  for (const name of names.map(plainWording).filter((one) => one.length > 2).sort((a, b) => b.length - a.length)) text = text.replaceAll(name, " Name ");
  const reasons = [
    ...(hides(raw) ? ["it hides characters or pulls letters apart"] : []),
    ...(readsAsTerm(text, paying) ? ["it reads as a term"] : []),
    ...(foreign(value, names) ? ["it is not clearly in English, the language these checks read"] : []),
    ...(measured(readable(text)) ? ["it holds a number with a unit, a percentage, an amount or a time span"] : []),
    ...([...value].length > FREE_TEXT_LIMIT ? [`it is longer than a short description (${FREE_TEXT_LIMIT} characters)`] : []),
  ];
  return reasons.length === 0 ? null : reasons.join("; ");
}
