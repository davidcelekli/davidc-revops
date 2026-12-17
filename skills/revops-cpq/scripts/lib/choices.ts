import { readable } from "./grants.ts";

/**
 * The blanks with a standard answer: payment terms, billing frequency, payment method, data region and dates, in the
 * spellings people use. One reader for the wording check and for holding typed words against the billing fields
 * (billing.ts). What none of these reads is not a standard choice.
 */

const list = (words: string) => new Set(words.split(/\s+/).filter(Boolean));
const tidy = (raw: string) => inEnglish(readable(raw).toLowerCase().replace(/[.!]$/, "").trim());

/**
 * The same short answers in German, French, Spanish, Italian, Portuguese, Dutch and the Nordic languages, without their
 * accents (readable() takes them off). A closed list can be translated word for word; free text cannot, and waits.
 */
const IN_ENGLISH: readonly (readonly [RegExp, string])[] = ([
  // paying
  ["bankuberweisung|uberweisung|virement(?: bancaire)?|transferencia(?: bancaria)?|bonifico(?: bancario)?|bankoverschrijving|overschrijving|overboeking|bankoverforing|bankoverforsel|przelew(?: bankowy)?", "bank transfer"],
  ["(?:sepa[ -])?lastschrift|prelevement(?: automatique| sepa)?|domiciliacion(?: bancaria)?|addebito diretto|debito (?:direto|directo)|automatische incasso|autogiro", "direct debit"],
  ["kreditkarte|carte (?:bancaire|de credit)|tarjeta(?: de credito)?|carta di credito|cartao de credito|creditcard|kreditkort|firmenkarte", "credit card"],
  ["boleto bancario", "boleto"], ["(?:auf |per )?rechnung|facture|factura|fattura|fatura|factuur|faktura", "invoice"], ["cheque bancaire|assegno", "cheque"], ["telegraphic transfer|direct credit|t/t|tt", "wire transfer"],
  // days to pay
  ["tage?n?|jours?|dias?|giorni|dagen|dagar|dager|dage|dni", "days"], ["netto|neto|nets", "net"], ["(?:a |per )?(?:fin de mois|fine mese|fin de mes|fim do mes|monatsende|einde maand)", "end of month"],
  ["(?:ab|nach|vanaf|na) (?:rechnungsdatum|invoice(?:datum|sdatum)?|factuurdatum|rechnungserhalt)|date (?:de )?(?:la )?invoice|(?:desde |a partir de )?(?:la )?fecha (?:de )?(?:la )?invoice|(?:dalla )?data (?:da |di |della )?invoice|fra invoicedato", "from invoice date"],
  ["(?:a|des) (?:la )?reception(?: de (?:la )?invoice)?|(?:sofort|zahlbar) (?:bei|nach) erhalt|sofort fallig|al recibir(?: la invoice)?|al ricevimento(?: invoice)?|a vista|bij ontvangst|omgaande", "on receipt"], ["innerhalb(?: von)?|sous|entro|binnen|inom|innen", "within"],
  // how often
  ["halbjahrlich|semestriel(?:le(?:ment)?)?|semestral(?:mente|e)?|halfjaarlijks|halvarsvis|halvarligt", "semi-annual"], ["vierteljahrlich|quartalsweise|pro quartal|trimestriel(?:le(?:ment)?)?|par trimestre|trimestral(?:mente|e)?|per kwartaal|kwartaal|elk kwartaal|kvartalsvis|kvartalsweise|per kvartal", "quarterly"],
  ["monatlich|pro monat|mensuel(?:le(?:ment)?)?|par mois|mensual(?:mente)?|mensal(?:mente)?|mensile|mensilmente|maandelijks|per maand|manadsvis|manedlig(?:t)?|per manad", "monthly"], ["jahrlich|pro jahr|annuel(?:le(?:ment)?)?|par an|anual(?:mente)?|annuale|annualmente|jaarlijks|per jaar|arligen|arlig(?:t)?|per ar", "annual"],
  ["(?:im )?voraus|vorab|(?:a l')?avance|d'avance|por adelantado|(?:por |con )?anticipad[oa]|in anticipo|anticipat[oa]|antecipado|vooraf|vooruit|i forskott|forskudd(?:svis)?|forud", "in advance"],
  // months
  ["1er", "1"], ["januar[iy]?|janvier|enero|gennaio|janeiro", "january"], ["februar[iy]?|fevrier|febrero|febbraio|fevereiro", "february"], ["marz|mars|marzo|marco|maart", "march"], ["avril|abril|aprile", "april"], ["mai|mayo|maggio|maio|mei|maj", "may"], ["juni?|juin|junio|giugno|junho", "june"], ["juli?|juillet|julio|luglio|julho", "july"],
  ["aout|agosto|augustus|augusti", "august"], ["septembre|septiembre|settembre|setembro", "september"], ["oktober|octobre|octubre|ottobre|outubro", "october"], ["novembre|noviembre|novembro", "november"], ["dezember|decembre|diciembre|dicembre|dezembro", "december"],
] as const).map(([words, english]) => [new RegExp(`(?<![\\p{L}\\p{N}])(?:${words})(?![\\p{L}\\p{N}])`, "gu"), english] as const);
const inEnglish = (value: string) => IN_ENGLISH.reduce((text, [words, english]) => text.replace(words, english), value).replace(/(?<=\d)\. (?=\p{L})| (?:de|del|den) (?=\p{L}|\d)/gu, " ").replace(/ {2,}/g, " ").trim();
const NUMBER_WORDS: Record<string, number> = { seven: 7, ten: 10, fourteen: 14, fifteen: 15, twenty: 20, thirty: 30, "forty-five": 45, "forty five": 45, sixty: 60, seventy: 70, "seventy-five": 75, ninety: 90, "one hundred and twenty": 120 };

/** Days to pay, from the invoice: 0 for on receipt. Null when the text says anything else. */
export function paymentDays(raw: string): number | null {
  const value = tidy(raw).replace(new RegExp(`(?<!\\p{L})(${Object.keys(NUMBER_WORDS).sort((a, b) => b.length - a.length).join("|")})(?!\\p{L})(?: \\((\\d{1,3})\\))?`, "u"), (_, word: string, digits: string | undefined) => (digits !== undefined && Number(digits) !== NUMBER_WORDS[word] ? _ : String(NUMBER_WORDS[word])));
  const lead = "(?:payment |invoices? |standard |all invoices )?(?:terms?:? )?(?:(?:is |are )?(?:due|payable|to be paid) )?";
  if (new RegExp(`^${lead}(?:(?:immediately|immediate|promptly)(?: (?:on|upon) (?:receipt|invoice))?|(?:on|upon|at) (?:receipt|presentation)|(?:on|upon) invoice)(?: of (?:the |an? )?invoice)?(?: ?\\(?net 0\\)?)?$`).test(value) || /^immediate payment$/.test(value)) return 0;
  const from = "(?:,? (?:(?:from|after|of|following|as of) (?:the )?(?:date of (?:the |an? )?|receipt of (?:the |an? )?)?(?:valid )?(?:invoice(?: date| receipt| issue| issuance)?|receipt|issue|billing date)|(?:from |of )?invoice date|e\\.?o\\.?m|end of month|from end of month))?";
  const match = new RegExp(`^${lead}(?:(?:within|in|strictly|at) )?(?:n(?:et)?[ -]?(\\d{1,3})(?:[ -]?(?:calendar )?days?)?|(\\d{1,3})(?:[ -]?(?:calendar )?days?| d)(?: net)?)${from}$`).exec(value);
  return match === null ? null : Number(match[1] ?? match[2]);
}

export interface Said { frequency: "monthly" | "quarterly" | "semiannual" | "annual" | "upfront" | "other"; timing: "advance" | "arrears" | null }
const PERIODS: readonly [Said["frequency"], RegExp][] = [
  ["semiannual", /semi[ -]?annual(?:ly)?|half[ -]?yearly|bi-?annual(?:ly)?|twice (?:a|per) year|(?:every|each) (?:six|6) months|6[ -]monthly|six[ -]monthly|every half[ -]year/],
  ["other", /weekly|fortnightly|bi-?monthly|every (?:two|2|four|4) (?:months|weeks)|(?:every|each) week/],
  ["quarterly", /quarterly|(?:each|every|per|once a) quarter|(?:every|each) (?:three|3) months|3[ -]monthly|four times a year/],
  ["annual", /annual(?:ly)?|yearly|(?:each|every|per|once (?:a|per)) (?:contract )?year|(?:every|each) (?:twelve|12) months|per annum|one annual payment/],
  ["monthly", /monthly|(?:each|every|per|once a) (?:calendar )?month/],
  ["upfront", /once(?:,? for the whole term)?|one[ -](?:time|off)|up[ -]?front|prepaid|prepay(?:ment)?|(?:at|on|upon) (?:signing|signature|order)|(?:one|single) (?:invoice|payment)|whole term|full term|in full/],
];
/** Words that may stand beside a period without changing what it says. */
const BESIDE = list("single one in advance arrears up front upfront billed billing invoiced invoice invoices invoicing paid payment payments payable prepaid recurring instalments instalment installments installment of at the start beginning end each on from subscription for whole full term contract order signature signing a per period cycle prepay four equal 1st last day");

/** How often it is billed and on which side of the period, or null when the text says anything else. */
export function billingFrequency(raw: string): Said | null {
  const value = tidy(raw);
  const found = PERIODS.map(([frequency, pattern]) => ({ frequency, text: new RegExp(`(?<!\\p{L})(?:${pattern.source})(?!\\p{L})`, "u").exec(value)?.[0] })).filter((one) => one.text !== undefined);
  // "Annually, upfront" is a yearly bill in advance; the period named first in the list above is the one meant.
  const own = found[0];
  if (own === undefined) return null;
  const rest = value.replace(own.text!, " ").split(/[^\p{L}\p{N}]+/u).filter(Boolean);
  if (!rest.every((word) => BESIDE.has(word))) return null;
  const arrears = /arrears/.test(value) || /(?:at|on) (?:the )?end/.test(value);
  const advance = /advance|up[ -]?front|prepaid|start|beginning|signature|signing/.test(value);
  if (arrears && advance) return null;
  return { frequency: own.frequency, timing: arrears ? "arrears" : advance || own.frequency === "upfront" ? "advance" : null };
}

const METHOD_WORDS = list(`bank transfer transfers wire wires ach eft sepa swift bacs chaps fps faster payment payments direct debit credit deposit card cards check cheque checks cheques
 purchase order po invoice corporate virtual company amex american express visa mastercard debit giro ideal bpay pix interac e-transfer etransfer electronic funds fund online portal stripe paypal remittance online
 international domestic local us uk eu eur usd gbp via by or and to on account bankgiro autogiro plusgiro klarna upi neft rtgs imps paynow zelle fedwire spei boleto furikomi standing bill pay standard mandate p-card pcard procurement purchasing draft ct dd b2b core instant gocardless`);
const METHOD_HEAD = /transfer|wire|ach|eft|sepa|swift|bacs|chaps|faster|debit|card|che(?:ck|que)|invoice|purchase|giro|ideal|bpay|pix|paypal|stripe|deposit|upi|neft|rtgs|imps|paynow|zelle|fedwire|spei|boleto|portal|electronic|furikomi|standing|payment|draft|bill pay|amex|gocardless/;
const CURRENCIES = new Set(Intl.supportedValuesOf("currency").map((code) => code.toLowerCase()).filter((code) => code !== "all"));
/** Is it a way of paying, or several, and nothing more? */
export function paymentMethod(raw: string): boolean {
  const words = tidy(raw).split(/[^\p{L}\p{N}-]+/u).filter((word) => word !== "" && !CURRENCIES.has(word));
  return words.length > 0 && words.length <= 14 && words.every((word) => METHOD_WORDS.has(word)) && METHOD_HEAD.test(words.join(" "));
}

const COUNTRIES = (() => {
  const names = new Intl.DisplayNames(["en"], { type: "region" });
  const out: string[] = [];
  for (let a = 65; a <= 90; a += 1) for (let b = 65; b <= 90; b += 1) {
    const code = String.fromCharCode(a, b);
    const name = names.of(code);
    if (name !== undefined && name !== code && code !== "ZZ" && code !== "EU" && code !== "UN") out.push(readable(name).toLowerCase());
  }
  return out;
})();
const REGION = new RegExp(`(?<![\\p{L}\\p{N}])(?:${[
  // a cloud provider's own codes first, then places, then bare points of the compass
  "[a-z]{2}(?:-gov)?-(?:(?:north|south|east|west|central|northeast|southeast|northwest|southwest)+)-?\\d?[a-z]?", "(?:europe|asia|us|australia|northamerica|southamerica|me|africa)-(?:[a-z]+)\\d{1,2}",
  ...[...COUNTRIES, "european union", "european economic area", "united states of america", "czech republic", "south korea", "the netherlands", "great britain", "england", "scotland", "wales", "northern ireland", "turkey", "hong kong", "macau",
  "north america", "south america", "latin america", "middle east", "asia[ -]pacific", "asia", "africa", "europe", "oceania", "australasia", "nordics?", "benelux", "dach", "emea", "apac", "latam", "gcc", "mena", "anz", "eu", "eea", "uk", "usa?", "uae", "nz", "ca", "de", "fr", "ie", "global",
  "frankfurt", "dublin", "london", "paris", "stockholm", "milan", "madrid", "spain", "zurich", "geneva", "amsterdam", "warsaw", "berlin", "munich", "vienna", "brussels", "oslo", "copenhagen", "helsinki", "cardiff", "manchester", "virginia", "n\\. virginia", "ohio", "oregon", "california", "n\\. california", "iowa", "texas", "illinois", "arizona", "wyoming", "washington", "montreal", "toronto", "quebec", "ontario", "calgary", "sydney", "melbourne", "canberra", "auckland", "tokyo", "osaka", "seoul", "singapore", "jakarta", "mumbai", "hyderabad", "chennai", "pune", "tel aviv", "dubai", "abu dhabi", "bahrain", "doha", "riyadh", "cape town", "johannesburg", "sao paulo", "santiago", "queretaro", "eemshaven", "belgium", "st\\. ghislain"].sort((a, b) => b.length - a.length),
  "(?:north|south|east|west|central|northern|southern|eastern|western)(?: ?(?:central|europe|us|uk|east|west))*(?: ?\\d)?"].join("|")})(?![\\p{L}\\p{N}])`, "giu");
const REGION_WORDS = list("aws azure google cloud gcp oracle region regions data centre centres center centers datacentre datacenter hosted hosting in at the and or only primary secondary backup backups failover with of residency zone zones area member states location: within stored processed both");
/** Is it where data is kept, and nothing more: countries, regions, cloud locations? */
export function dataRegion(raw: string): boolean {
  const value = tidy(raw);
  const rest = value.replace(REGION, " ").split(/[^\p{L}\p{N}]+/u).filter(Boolean);
  return value.length <= 120 && rest.every((word) => REGION_WORDS.has(word)) && value.replace(REGION, "") !== value;
}

const MONTH = "(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\\.?";
const DAY = "(?:0?[1-9]|[12]\\d|3[01])(?:st|nd|rd|th)?";
const MONTH_NUMBER = "(?:0?[1-9]|1[0-2])";
const YEAR = "(?:(?:19|20)\\d\\d|'?\\d\\d)";
const FULL_YEAR = "(?:19|20)\\d\\d";
const WEEKDAY = "(?:(?:mon|tues?|wed(?:nes)?|thu(?:rs)?|fri|sat(?:ur)?|sun)(?:day)?\\.?,? )?";
const DATE = new RegExp(`^(?:(?:(?:by |at )?(?:close of business|cob|end of (?:the )?(?:business )?day|eod|midnight|\\d{1,2}(?::\\d\\d)? ?(?:am|pm)?)(?: (?:gmt|utc|cet|cest|bst|est|edt|pst|pdt|et|pt|jst|local time))?(?:,| on|,? )? ?)?${WEEKDAY}(?:the )?(?:${FULL_YEAR}[-/.]${MONTH_NUMBER}[-/.](?:0?[1-9]|[12]\\d|3[01])|${FULL_YEAR}(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\\d|3[01])|(?:0?[1-9]|[12]\\d|3[01])[-/. ]${MONTH_NUMBER}[-/. ]${YEAR}|${MONTH_NUMBER}[-/.](?:0?[1-9]|[12]\\d|3[01])[-/.]${YEAR}|${DAY}(?: of)?[ -]?${MONTH}[ -]?,? ?${YEAR}|${MONTH}[ -]?${DAY},?[ -]?,? ?${FULL_YEAR}|${FULL_YEAR},? ?-?${MONTH}[ -]${DAY}))(?: ?\\(?(?:close of business|cob|eod|end of (?:the )?(?:business )?day|midnight)\\)?)?$`, "iu");
/** Is it a calendar date, in any common spelling? */
export const isDate = (raw: string): boolean => DATE.test(tidy(raw)) || DATE.test(readable(raw).replace(/\.$/, ""));
