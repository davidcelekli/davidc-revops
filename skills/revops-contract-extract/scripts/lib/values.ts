/**
 * Typed value finders: money with currency, percentages, durations ("thirty-six (36) months"), days, dates,
 * payment terms ("Net 45") and counts. Each returns every match with its span in the text given. Pure.
 *
 * Numbers are read as whole tokens: a match never starts or ends inside a larger number. A token may use comma,
 * dot, space or apostrophe thousands separators and a dot or comma decimal ("1,200.50", "1.200,50", "10 000",
 * "1'200.00", "1,5"). A single dot followed by exactly three digits ("1.200") could be 1200 or 1.2 and is marked
 * ambiguous; a single comma followed by three digits ("1,200") is read as thousands, the English convention.
 * Money may carry a magnitude suffix (k, M, bn, thousand, million, billion); any other value followed by one is
 * not read at all.
 */

import { billingIn } from "./sentences.ts";

export type ValueType = "money" | "percent" | "duration" | "days" | "date" | "payment_terms" | "billing" | "text" | "boolean" | "clause" | "count";

export type DateOrder = "mdy" | "dmy" | "ambiguous";

export interface FindOptions {
  dateOrder?: DateOrder;
}

export interface ValueMatch {
  start: number;
  end: number;
  /** money: decimal string; percent, duration, days, count: number; date: ISO string; payment_terms, text: string. */
  value: string | number | boolean;
  display: string;
  unit?: string;
  currency?: string;
  days?: number;
  /** The text supports more than one reading (e.g. 01/07/2026, 1.200). Never reported above "weak". */
  ambiguous?: string;
}

// ---------------------------------------------------------------- number words

const ONES = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen"];
const TENS = ["", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"];
const SEP = String.raw`(?:-[ \t]*\n[ \t]*|[- ])`;
const UNIT_WORD = "one|two|three|four|five|six|seven|eight|nine";
const BELOW_100 = `(?:(?:twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)(?:${SEP}(?:${UNIT_WORD}))?|zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen)`;
const NUMBER_WORD = `(?:(?:${UNIT_WORD})\\s+hundred(?:\\s+(?:and\\s+)?${BELOW_100})?|${BELOW_100})`;

function below100(w: string): number | null {
  const direct = ONES.indexOf(w);
  if (direct >= 0) return direct;
  const [tens, ones, extra] = w.split(" ");
  if (extra !== undefined) return null;
  const t = TENS.indexOf(tens ?? "");
  if (t < 2) return null;
  if (ones === undefined) return t * 10;
  const o = ONES.indexOf(ones);
  return o >= 1 && o <= 9 ? t * 10 + o : null;
}

export function wordToNumber(word: string): number | null {
  const w = word.toLowerCase().replace(/-[ \t]*\n[ \t]*/g, " ").replace(/-/g, " ").replace(/\s+/g, " ").trim();
  if (w === "hundred") return 100;
  const m = /^(\w+) hundred(?: (?:and )?(.+))?$/.exec(w);
  if (m !== null) {
    const h = ONES.indexOf(m[1] ?? "");
    if (h < 1 || h > 9) return null;
    if (m[2] === undefined) return h * 100;
    const rest = below100(m[2]);
    return rest === null ? null : h * 100 + rest;
  }
  return below100(w);
}

// ---------------------------------------------------------------- numeric tokens

export interface NumToken {
  start: number;
  end: number;
  raw: string;
  /** Exact decimal digits: integer part and fraction part. */
  int: string;
  frac: string;
  value: number;
  ambiguous?: string;
}

const GROUP = String.raw`[,.'’   ]`;
const NUM_BODY = String.raw`(?:\d{1,3}(?:${GROUP}\d{3})+(?:[.,]\d+)?|\d+(?:[.,]\d+)?)(?![\p{N}]|[.,'’]\d)`;
const NUM_SOURCE = String.raw`(?<![\p{L}\p{N}_.,'’])${NUM_BODY}`;

/** Split a numeric token into integer and fraction digits; null when its separators are inconsistent. */
export function parseNumber(raw: string): { int: string; frac: string; ambiguous?: string } | null {
  const seps = [...raw.matchAll(/[^\d]/g)].map((m) => ({ ch: m[0], at: m.index ?? 0 }));
  if (seps.length === 0) return { int: raw, frac: "" };
  const last = seps[seps.length - 1] as { ch: string; at: number };
  const after = raw.length - last.at - 1;
  const isDecimalChar = last.ch === "." || last.ch === ",";
  let decimal: { ch: string; at: number } | null = null;
  if (isDecimalChar && after !== 3) decimal = last;
  else if (isDecimalChar && seps.some((s) => s.ch !== last.ch)) decimal = last;
  const groups = decimal === null ? seps : seps.slice(0, -1);
  if (groups.some((g) => g.ch !== (groups[0] as { ch: string }).ch)) return null;
  if (decimal !== null && groups.some((g) => g.ch === decimal.ch)) return null;
  const intRaw = decimal === null ? raw : raw.slice(0, decimal.at);
  const frac = decimal === null ? "" : raw.slice(decimal.at + 1);
  const int = intRaw.replace(/[^\d]/g, "");
  let ambiguous: string | undefined;
  // "1.200" alone: thousands in much of Europe, 1.2 in English.
  if (decimal === null && seps.length === 1 && last.ch === "." && after === 3) ambiguous = `"${raw}" could be ${int} or ${raw}`;
  return ambiguous === undefined ? { int: int.replace(/^0+(?=\d)/, ""), frac } : { int: int.replace(/^0+(?=\d)/, ""), frac, ambiguous };
}

/** Every whole numeric token in a text. `source` may widen what can precede a token (a currency code). */
export function numericTokens(text: string, source = NUM_SOURCE): NumToken[] {
  const out: NumToken[] = [];
  for (const m of text.matchAll(new RegExp(source, "gu"))) {
    const parsed = parseNumber(m[0]);
    if (parsed === null) continue;
    const token: NumToken = { start: m.index ?? 0, end: (m.index ?? 0) + m[0].length, raw: m[0], int: parsed.int, frac: parsed.frac, value: Number(`${parsed.int}.${parsed.frac || "0"}`) };
    if (parsed.ambiguous !== undefined) token.ambiguous = parsed.ambiguous;
    out.push(token);
  }
  return out;
}

/** Every number in a text, from whole numeric tokens or number words. */
export function numbersIn(text: string): number[] {
  const out = numericTokens(text).filter((t) => t.ambiguous === undefined).map((t) => t.value);
  for (const m of text.matchAll(new RegExp(`\\b${NUMBER_WORD}\\b`, "gi"))) {
    const n = wordToNumber(m[0]);
    if (n !== null) out.push(n);
  }
  return out;
}

const MAGNITUDE = /^(?:\s?(k|K|M|MM|mn|bn|B)\b|\s(thousand|million|billion)\b)/;
const MAGNITUDE_POW: Record<string, number> = { k: 3, K: 3, thousand: 3, M: 6, MM: 6, mn: 6, million: 6, bn: 9, B: 9, billion: 9 };

// ---------------------------------------------------------------- money

// ISO 4217 codes read before or after an amount. Codes that are also common words or product names before a number
// (ALL, TOP, TRY, PEN, CUP, PHP) are left out on purpose.
const CODES = "USD|EUR|GBP|CAD|AUD|NZD|JPY|CHF|SEK|NOK|DKK|ISK|PLN|CZK|HUF|RON|BGN|ILS|AED|SAR|INR|SGD|HKD|CNY|TWD|KRW|THB|MYR|IDR|BRL|MXN|ZAR";
const SYMBOL: Record<string, string> = { $: "USD", "US$": "USD", "CA$": "CAD", "C$": "CAD", "AU$": "AUD", "A$": "AUD", "NZ$": "NZD", "HK$": "HKD", "S$": "SGD", "SG$": "SGD", "MX$": "MXN", "R$": "BRL", "€": "EUR", "£": "GBP", "¥": "JPY", "₩": "KRW", "₹": "INR" };
/** Currencies written without minor units. */
const ZERO_DECIMAL = new Set(["JPY", "KRW", "ISK"]);
const PER_UNIT = /^\s*(?:per|\/|each|a)\s*(users?|seats?|units?|licen[cs]es?|members?|employees?|months?|mo|years?|yr|annum|days?|hours?|hr|instances?|devices?|accounts?)\b(?:\s*(?:per|\/)\s*(months?|mo|years?|yr|annum))?/i;

function scaleDecimal(int: string, frac: string, pow: number, places: number): string {
  let digits = int + frac;
  let point = int.length + pow;
  while (digits.length < point) digits += "0";
  let whole = digits.slice(0, point).replace(/^0+(?=\d)/, "") || "0";
  let fraction = digits.slice(point);
  fraction = fraction.replace(/0+$/, "");
  if (fraction.length < places) fraction = fraction.padEnd(places, "0");
  if (places === 0 && fraction === "") return whole;
  if (whole === "") whole = "0";
  return fraction === "" ? whole : `${whole}.${fraction}`;
}

function formatMoney(value: string, currency: string): string {
  const [whole = "0", frac] = value.split(".");
  return `${currency} ${whole.replace(/\B(?=(\d{3})+(?!\d))/g, ",")}${frac !== undefined ? `.${frac}` : ""}`;
}

// "USD56,000.00": a currency code written against the number.
const CODE_JOINED = String.raw`(?<=(?<![A-Za-z])(?:${CODES}))${NUM_BODY}`;

const CURRENCY_BEFORE = new RegExp(String.raw`(?:(?<![A-Za-z])(${CODES})|(?<![A-Za-z])(US\$|CA\$|AU\$|NZ\$|HK\$|SG\$|MX\$|S\$|C\$|A\$|R\$)|([$€£¥₩₹]))\s?$`);

export function findMoney(text: string): ValueMatch[] {
  const out: ValueMatch[] = [];
  const tokens = [...numericTokens(text), ...numericTokens(text, CODE_JOINED)].sort((a, b) => a.start - b.start);
  for (const t of tokens) {
    const before = text.slice(Math.max(0, t.start - 8), t.start);
    const pre = CURRENCY_BEFORE.exec(before);
    let end = t.end;
    const mag = MAGNITUDE.exec(text.slice(end));
    let pow = 0;
    if (mag !== null) {
      pow = MAGNITUDE_POW[(mag[1] ?? mag[2] ?? "").trim()] ?? 0;
      end += mag[0].length;
    }
    let currency: string | undefined = pre === null ? undefined : (pre[1] ?? SYMBOL[pre[2] ?? pre[3] ?? ""]);
    const post = new RegExp(String.raw`^\s?(?:(${CODES})\b|([€£¥₩₹]))`).exec(text.slice(end));
    if (currency === undefined && post !== null) {
      currency = post[1] ?? SYMBOL[post[2] ?? ""];
      end += post[0].length;
    }
    if (currency === undefined) continue;
    if (/^\s?%/.test(text.slice(end))) continue;
    const start = pre === null ? t.start : t.start - pre[0].length;
    const value = scaleDecimal(t.int, t.frac, pow, ZERO_DECIMAL.has(currency) ? 0 : 2);
    const match: ValueMatch = { start, end, value, display: formatMoney(value, currency), currency };
    const unit = PER_UNIT.exec(text.slice(end));
    if (unit !== null) {
      const per = [unit[1], unit[2]].filter((u): u is string => u !== undefined).map((u) => u.toLowerCase().replace(/^(mo|months)$/, "month").replace(/^(yr|years|annum)$/, "year").replace(/s$/, ""));
      match.unit = per.map((u) => `per ${u}`).join(" ");
      match.end = end + unit[0].length;
      match.display = `${match.display} ${match.unit}`;
    }
    if (t.ambiguous !== undefined) match.ambiguous = t.ambiguous;
    out.push(match);
  }
  return out;
}

// ---------------------------------------------------------------- percent

export function findPercent(text: string): ValueMatch[] {
  const out: ValueMatch[] = [];
  for (const t of numericTokens(text)) {
    const tail = /^\s?(?:%|percent\b|per cent\b)/i.exec(text.slice(t.end));
    if (tail === null) continue;
    const n = t.value;
    if (!Number.isFinite(n) || n > 100) continue;
    const m: ValueMatch = { start: t.start, end: t.end + tail[0].length, value: n, display: `${n}%`, unit: "percent" };
    if (t.ambiguous !== undefined) m.ambiguous = t.ambiguous;
    out.push(m);
  }
  for (const m of text.matchAll(new RegExp(String.raw`\b(${NUMBER_WORD})\s(?:percent|per cent)\b(?!\s*\(\s*\d)`, "gi"))) {
    const n = wordToNumber(m[1] ?? "");
    if (n === null || n > 100) continue;
    out.push({ start: m.index ?? 0, end: (m.index ?? 0) + m[0].length, value: n, display: `${n}%`, unit: "percent" });
  }
  return out.sort((a, b) => a.start - b.start);
}

// ---------------------------------------------------------------- durations and days

const UNIT = String.raw`(months?|years?|yrs?|days?|weeks?)`;
const DIGITS = String.raw`(?<![\p{N}.,])(\d{1,3}(?:[,'’   ]\d{3})+(?:\.\d+)?|\d+(?:[.,]\d+)?)(?![\p{N}]|[.,]\d)`;

interface Span {
  start: number;
  end: number;
  n: number;
  unit: string;
  business: boolean;
  /** "3 or more months": a lower bound. It can be a notice, never a term. */
  open?: boolean;
  ambiguous?: string;
}

function durationMatches(text: string): Span[] {
  const re = new RegExp(
    String.raw`(?:\b(${NUMBER_WORD})\s*\(\s*${DIGITS}\s*\)|${DIGITS}|\b(${NUMBER_WORD}))[\s-]*(?:\(\s*\d{1,4}\s*\)\s*)?(or\s+more\s+)?(?:(calendar|business|working)\s+)?${UNIT}\b`,
    "giu",
  );
  const out: Span[] = [];
  for (const m of text.matchAll(re)) {
    const word = m[1] ?? m[4];
    const digits = m[2] ?? m[3];
    const parsed = digits === undefined ? null : parseNumber(digits);
    if (digits !== undefined && parsed === null) continue;
    const fromDigits = parsed === null ? null : Number(`${parsed.int}.${parsed.frac || "0"}`);
    const fromWord = word === undefined ? null : wordToNumber(word);
    const n = fromDigits ?? fromWord;
    if (n === null || !Number.isFinite(n)) continue;
    const span: Span = { start: m.index ?? 0, end: (m.index ?? 0) + m[0].length, n, unit: (m[7] ?? "").toLowerCase(), business: /^(business|working)$/i.test(m[6] ?? "") };
    if (m[5] !== undefined) span.open = true;
    if (fromDigits !== null && fromWord !== null && fromDigits !== fromWord) span.ambiguous = `words say ${fromWord}, digits say ${fromDigits}`;
    else if (parsed?.ambiguous !== undefined) span.ambiguous = parsed.ambiguous;
    out.push(span);
  }
  return out;
}

/** Durations in months (years are converted; days and weeks are left to findDays). */
export function findDuration(text: string): ValueMatch[] {
  return durationMatches(text)
    .filter((d) => d.open !== true && /^(month|year|yr)/.test(d.unit))
    .map((d) => {
      const years = /^(year|yr)/.test(d.unit);
      const months = years ? Math.round(d.n * 12 * 1000) / 1000 : d.n;
      const m: ValueMatch = { start: d.start, end: d.end, value: months, display: years ? `${d.n} years (${months} months)` : `${months} months`, unit: "months" };
      if (d.ambiguous !== undefined) m.ambiguous = d.ambiguous;
      return m;
    });
}

/** A month count followed by a term word ("12-month terms", "twelve (12) month renewal periods") is a term, not a notice. */
const TERM_AFTER = /^[\s'’-]*(?:(?:renewal|subscription|initial|contract|service)\s+)?(?:terms?|periods?|subscriptions?|contracts?|renewals?|agreements?|commitments?)\b/i;

/** A month count is a notice only next to notice wording: right after a notice label, or followed by notice/prior/before. */
const MONTHS_NOTICE_BEFORE = /(?:^|notice(?:\s+period)?|non-?renewal)\s*(?:[:=\-–]|\bis\b|\bof\b|\bshall be\b|\bwill be\b)?\s*(?:(?:at least|not less than|no less than|a minimum of|minimum of|minimum)\s+)?$/i;
const MONTHS_NOTICE_AFTER = /^['’]?s?['’]?\s*(?:prior\b|in advance\b|advance\b|before\b|ahead\b|written\b|notice\b|notification\b)/i;

function monthsNotice(text: string, d: Span): boolean {
  if (d.business || TERM_AFTER.test(text.slice(d.end))) return false;
  return MONTHS_NOTICE_AFTER.test(text.slice(d.end)) || MONTHS_NOTICE_BEFORE.test(text.slice(Math.max(0, d.start - 60), d.start));
}

/**
 * Notice periods: days and weeks (in days, calendar or business), and whole months (unit "months"; notice in months
 * counts back calendar months, so it is never turned into days). A month count must sit next to notice wording, so a
 * term length in the same sentence ("the initial term is twelve (12) months") is never read as the notice.
 */
export function findDays(text: string): ValueMatch[] {
  const all = durationMatches(text);
  return all
    // "no fewer than 60 days and no more than 150 days before": the far end of a window is not the notice.
    .filter((d) => !(/\b(?:no|not)\s+(?:more|earlier|sooner|greater)\s+than\s*$/i.test(text.slice(Math.max(0, d.start - 24), d.start)) && all.some((o) => o !== d && Math.abs(o.start - d.start) < 90 && /\b(?:no|not)\s+(?:less|fewer|later)\s+than\s*$|\bat\s+least\s*$/i.test(text.slice(Math.max(0, o.start - 24), o.start)))))
    .map((d) => {
      // "between 30 and 120 days before the term ends": a window; the notice needed is its near end.
      const low = new RegExp(String.raw`\b(?:between|minimum\s+of|at\s+least|(?:no|not)\s+(?:less|fewer)\s+than)\s+(?:(?:${NUMBER_WORD})\s*\(\s*)?(\d{1,3})\s*\)?\s+(?:and|to|but)\s+(?:(?:an?\s+)?maximum\s+of\s+|at\s+most\s+|(?:no|not)\s+more\s+than\s+)?$`, "i").exec(text.slice(Math.max(0, d.start - 60), d.start));
      return low === null ? d : { ...d, n: Number(low[1]) };
    })
    .filter((d) => /^(day|week)/.test(d.unit) || (/^month/.test(d.unit) && monthsNotice(text, d)))
    .map((d) => {
      if (d.unit.startsWith("month")) {
        const mo: ValueMatch = { start: d.start, end: d.end, value: d.n, display: `${d.n} ${d.n === 1 ? "month" : "months"}`, unit: "months" };
        if (d.ambiguous !== undefined) mo.ambiguous = d.ambiguous;
        return mo;
      }
      const days = d.unit.startsWith("week") ? d.n * 7 : d.n;
      const m: ValueMatch = d.business
        ? { start: d.start, end: d.end, value: days, display: `${days} business days`, unit: "business_days" }
        : { start: d.start, end: d.end, value: days, display: `${days} days`, unit: "days" };
      if (d.ambiguous !== undefined) m.ambiguous = d.ambiguous;
      return m;
    });
}

/** Plain counts ("250 named users", "Seats: 250"): whole integer tokens that are not money, percent or a duration. */
export function findCount(text: string): ValueMatch[] {
  const taken = [...findMoney(text), ...findPercent(text), ...durationMatches(text), ...findDates(text)];
  return numericTokens(text)
    .filter((t) => t.frac === "" && t.ambiguous === undefined && !MAGNITUDE.test(text.slice(t.end)))
    .filter((t) => !taken.some((s) => s.start <= t.start && t.end <= s.end))
    .map((t) => ({ start: t.start, end: t.end, value: t.value, display: String(t.value) }));
}

// ---------------------------------------------------------------- dates

const MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"];
const MONTH_NAME = String.raw`(Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)`;

export function isoDate(y: number, m: number, d: number): string | null {
  if (m < 1 || m > 12 || d < 1 || d > 31 || y < 1900 || y > 2200) return null;
  const date = new Date(Date.UTC(y, m - 1, d));
  if (date.getUTCMonth() !== m - 1 || date.getUTCDate() !== d) return null;
  return `${String(y).padStart(4, "0")}-${String(m).padStart(2, "0")}-${String(d).padStart(2, "0")}`;
}

export function findDates(text: string, options: FindOptions = {}): ValueMatch[] {
  const order = options.dateOrder ?? "ambiguous";
  const out: ValueMatch[] = [];
  const push = (m: RegExpMatchArray, iso: string | null, ambiguous?: string): void => {
    if (iso === null) return;
    const start = m.index ?? 0;
    const end = start + m[0].length;
    if (out.some((o) => o.start < end && start < o.end)) return;
    const v: ValueMatch = { start, end, value: iso, display: iso };
    if (ambiguous !== undefined) v.ambiguous = ambiguous;
    out.push(v);
  };
  const monthIndex = (name: string): number => MONTHS.indexOf(name.slice(0, 3).toLowerCase()) + 1;
  for (const m of text.matchAll(/(?<![\d/.-])(\d{4})-(\d{2})-(\d{2})(?![\d])/g)) push(m, isoDate(Number(m[1]), Number(m[2]), Number(m[3])));
  for (const m of text.matchAll(new RegExp(String.raw`\b${MONTH_NAME}\.?\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})\b`, "gi"))) push(m, isoDate(Number(m[3]), monthIndex(m[1] ?? ""), Number(m[2])));
  for (const m of text.matchAll(new RegExp(String.raw`\b(\d{1,2})(?:st|nd|rd|th)?\s+(?:day\s+of\s+)?${MONTH_NAME}\.?,?\s+(\d{4})\b`, "gi"))) push(m, isoDate(Number(m[3]), monthIndex(m[2] ?? ""), Number(m[1])));
  for (const m of text.matchAll(/(?<![\d/.])(\d{1,2})([/.])(\d{1,2})\2(\d{4})(?![\d])/g)) {
    const a = Number(m[1]);
    const b = Number(m[3]);
    const y = Number(m[4]);
    if (a > 12 || b > 12 || a === b) {
      // Only one reading is possible: whichever part is over 12 is the day.
      push(m, a > 12 || b > 12 ? (a > 12 ? isoDate(y, b, a) : isoDate(y, a, b)) : isoDate(y, a, b));
      continue;
    }
    if (order === "mdy") push(m, (a > 12 ? isoDate(y, b, a) : isoDate(y, a, b)));
    else if (order === "dmy") push(m, isoDate(y, b, a));
    else {
      const mdy = isoDate(y, a, b);
      push(m, mdy, `"${m[0]}" could be ${mdy} (month first) or ${isoDate(y, b, a)} (day first); pass --date-order`);
    }
  }
  return out.sort((x, y) => x.start - y.start);
}

// ---------------------------------------------------------------- payment terms and text

export function findPaymentTerms(text: string): ValueMatch[] {
  const out: ValueMatch[] = [];
  for (const m of text.matchAll(/\bnet[\s-]*(\d{1,3})(?![\d.,]?\d)\b(?!\s*(?:%|percent|price|amount|total|fee))/gi)) {
    const days = Number(m[1]);
    out.push({ start: m.index ?? 0, end: (m.index ?? 0) + m[0].length, value: `Net ${days}`, display: `Net ${days}`, days });
  }
  // "60 days net", "due net thirty (30) days".
  for (const m of text.matchAll(new RegExp(String.raw`(?<![\w.,])(\d{1,3})\s+days\s+net\b|\bnet\s+(${NUMBER_WORD})\s*(?:\(\s*\d{1,3}\s*\)\s*)?days\b`, "gi"))) {
    const days = m[1] === undefined ? wordToNumber(m[2] ?? "") : Number(m[1]);
    if (days !== null) out.push({ start: m.index ?? 0, end: (m.index ?? 0) + m[0].length, value: `Net ${days}`, display: `Net ${days}`, days });
  }
  for (const m of text.matchAll(/\b(?:have|got|get|gets|allow|allows)\s+(\d{1,3})\s+days\s+(?:from\s+[^.;]{1,40}?\s+)?to\s+(?:pay|settle)\b/gi)) {
    out.push({ start: m.index ?? 0, end: (m.index ?? 0) + m[0].length, value: `Net ${Number(m[1])}`, display: `Net ${Number(m[1])}`, days: Number(m[1]) });
  }
  for (const m of text.matchAll(/\b(?:due|payable)\s+(?:up)?on\s+receipt\b/gi)) {
    out.push({ start: m.index ?? 0, end: (m.index ?? 0) + m[0].length, value: "Due on receipt", display: "Due on receipt", days: 0 });
  }
  // "pay each invoice by the forty-fifth (45th) day after its date".
  for (const m of text.matchAll(/\b(?:pa(?:y|ys|id|yable)|settled?|settles|due)\b[^.;]{0,60}?\b(?:by|on|before|until|no\s+later\s+than)\s+the\s+(?:[a-z-]+\s+\(\s*)?(\d{1,3})(?:st|nd|rd|th)\s*\)?\s+(?:calendar\s+)?day\s+(?:after|following|from)\b/gi)) {
    if (NOT_PAYMENT.test(clauseLead(text, m.index ?? 0))) continue;
    out.push({ start: m.index ?? 0, end: (m.index ?? 0) + m[0].length, value: `Net ${Number(m[1])}`, display: `Net ${Number(m[1])}`, days: Number(m[1]) });
  }
  // "Payment: 30 days", a "30 days from invoice date" cell, "Invoicing: annually in advance, 30 days".
  for (const m of text.matchAll(/(?:^|\n)[ \t>*\u2022-]*(?:(?:payment(?: terms?)?|net terms)\**:?\**[ \t]*)?:?[ \t]*(\d{1,3})[ \t]+days(?:[ \t]+(?:from|of|after)[ \t]+(?:the[ \t]+)?(?:date[ \t]+of[ \t]+)?(?:the[ \t]+)?invoice(?:[ \t]+date)?)?[ \t]*[.;]?[ \t]*(?=\n|$)|\binvoic\w*\b[^.;\n]{0,40},[ \t]*(\d{1,3})[ \t]+days[ \t]*(?=\n|$)/gi)) {
    const paid = /payment|net terms|invoic/i.test(m[0]);
    if (!paid) continue;
    const n = Number(m[1] ?? m[2]);
    const from = (m.index ?? 0) + m[0].search(/\d/);
    out.push({ start: from, end: (m.index ?? 0) + m[0].trimEnd().length, value: `Net ${n}`, display: `Net ${n}`, days: n });
  }
  // "Due date: invoice date plus 60 days".
  for (const m of text.matchAll(/\binvoice\s+date\s*(?:plus|\+)\s*(\d{1,3})\s+(?:calendar\s+)?days\b/gi)) {
    if (NOT_PAYMENT.test(clauseLead(text, m.index ?? 0))) continue;
    out.push({ start: m.index ?? 0, end: (m.index ?? 0) + m[0].length, value: `Net ${Number(m[1])}`, display: `Net ${Number(m[1])}`, days: Number(m[1]) });
  }
  // "A payment period of 35 days from the date of invoice"; "due upon expiry of 35 days, beginning on the date of the invoice".
  for (const m of text.matchAll(/\b(?:payment\s+period\s+of|(?:fall|falls|is|are|becomes?)\s+due\b[^.;\n]{0,20}\b(?:up)?on\s+(?:the\s+)?expiry\s+of)\s+(\d{1,3})\s+(?:calendar\s+)?days\b(?=[^.;]{0,60}\binvoice\b)/gi)) {
    if (NOT_PAYMENT.test(clauseLead(text, m.index ?? 0))) continue;
    out.push({ start: m.index ?? 0, end: (m.index ?? 0) + m[0].length, value: `Net ${Number(m[1])}`, display: `Net ${Number(m[1])}`, days: Number(m[1]) });
  }
  for (const m of payWithin(text)) if (!out.some((o) => o.start < m.end && m.start < o.end)) out.push(m);
  return out.sort((x, y) => x.start - y.start);
}

const PAY_WORD = /\b(?:payable|due|pay|pays|paid|payment|remit|settle[sd]?)\b/gi;
const WITHIN = /\b(?:within|no later than|not later than|due in)\s+$/i;
const OF_INVOICE = /^\s*(?:of|after|from|following)\s+(?:[\w'\u2019]+\s+){0,5}?(?:invoices?|bills?|receipt)\b(?:\s+date\b)?/i;
/** "Each invoice shall fall due 90 days from the date thereof": the invoice was named just before. */
const OF_ITS_DATE = /^\s*(?:of|after|from|following)\s+(?:(?:the\s+)?date\s+(?:thereof|of\s+(?:it|the\s+same|issue)|on\s+it)|its\s+(?:date|issue|receipt))\b/i;
/** Another thing paid or done within N days: a refund, a dispute, a late charge, an answer to a request. */
const NOT_PAYMENT = /\b(?:refund\w*|reimburs\w*|disput\w*|late|overdue|past due|interest|suspend\w*|suspension|credit note|request)\b/i;

/** "payable within forty-five days of receipt", "due within 30 days after the invoice date": Net N, calendar days only. */
function payWithin(text: string): ValueMatch[] {
  const out: ValueMatch[] = [];
  for (const d of durationMatches(text)) {
    if (!/^day/.test(d.unit) || d.business || d.ambiguous !== undefined || !Number.isInteger(d.n)) continue;
    const lead = clauseLead(text, d.start);
    const direct = /\b(?:due|payable)\s*:?\s+$/i.test(lead) || /\bpayments?\b[^.;:]{0,20}:\s*$/i.test(lead);
    if (!WITHIN.test(lead) && !direct) continue;
    const next = text.slice(d.end, d.end + 120);
    const after = OF_INVOICE.exec(next) ?? (/\binvoic\w*\b/i.test(lead) ? OF_ITS_DATE.exec(next) : null);
    const pay = [...lead.matchAll(PAY_WORD)].pop();
    const rest = text.slice(d.end, d.end + 160).split(/[.;](?=\s|$)|\n\n/)[0] ?? "";
    // "Invoices are payable within 60 days.": the invoice comes first, and nothing else is counted from.
    const bare = after === null && !direct && /\binvoic\w*\b/i.test(lead) && !/^\s*(?:of|after|from|following|before|prior)\b/i.test(rest);
    // "The college pays within 30 days.", with nothing after it.
    const plain = after === null && /\b(?:pays?|payments?)\s+(?:is\s+due\s+)?(?:within|no later than|not later than)\s+$/i.test(lead) && rest.trim() === "";
    if ((after === null && !bare && !plain) || pay === undefined) continue;
    if (NOT_PAYMENT.test(lead) || NOT_PAYMENT.test(rest)) continue;
    const start = d.start - lead.length + (pay.index ?? 0);
    out.push({ start, end: d.end + (after?.[0].length ?? 0), value: `Net ${d.n}`, display: `Net ${d.n}`, days: d.n });
  }
  return out;
}

/** The text before `at` back to the last sentence break or blank line, at most 200 characters. */
function clauseLead(text: string, at: number): string {
  return text.slice(Math.max(0, at - 200), at).split(/[.;!?](?=\s)|\n\n/).pop() ?? "";
}

// ---------------------------------------------------------------- changes from one value to another

const CHANGE_VERB = /\b(?:chang|amend|reduc|increas|extend|revis|modif|lower|rais|shorten|decreas|updat|adjust)\w*\b/i;
/** "from 2% to 6%" after one of these is a span, not a change. Any other verb is one: "moves from", "goes from". */
const RANGE = /\b(?:rang\w*|runs?|running|var(?:y|ies|ied|ying)|lasts?|between|anywhere|extends\s+over|spans?|valid|open|available|start\w*|begin\w*|commenc\w*)\b/i;
const VERB = /\b(?!(?:this|its|is|as|was|has|terms|fees|days|months|years|percent|customers|users|seats|services|licen[cs]es)\b)[a-z]{2,}(?:s|ed|es)\b|\b(?:is|are|shall|will|to|be)\s+(?:\w+\s+)?[a-z]+\b|\b(?:move|go|shift|step|drop|rise|fall|grow|cut|come|slide|jump|switch|turn|tighten|ease|went|goes|rose|fell|grew)\b/i;
/** A date needs a verb that moves it: "applies from 1 May to 30 June" is a span. */
const MOVES = /\b(?:mov|shift|push|pull|br(?:ing|ought)|go(?:es)?\b|slip|postpon|defer|delay|reschedul)\w*/i;
const OPEN = String.raw`["\u201c'\u2018(]*`;
const CLOSE = String.raw`["\u201d'\u2019)]*`;
/** "seven percent (" in "from seven percent (7%) to three percent (3%)": the words before the digits that are read. */
const WORDED = String.raw`(?:[a-z]+(?:-[a-z]+)?\s+(?:percent|per cent)\s*)?`;
const FROM_BEFORE = new RegExp(String.raw`\bfrom\s+${WORDED}${OPEN}$`, "i");
const TO_BETWEEN = new RegExp(String.raw`^${CLOSE}\s*to\s+${WORDED}${OPEN}$`, "i");
const CHANGED_BETWEEN = new RegExp(String.raw`^${CLOSE}\s*(?:(?:is|are|shall be|will be|has been)\s+)?(?:hereby\s+)?(?:(?:deleted|struck)\s+and\s+)?(?:(?:replaced|substituted)\s+(?:with|by)|(?:changed|amended|reduced|increased|extended|revised|lowered|raised)\s+to)\s*:?\s*${WORDED}${OPEN}$`, "i");
const REPLACE_BEFORE = new RegExp(String.raw`\b(?:replac\w*|delet\w*|substitut\w*|strik\w*)\s+${WORDED}${OPEN}$`, "i");
const WITH_BETWEEN = new RegExp(String.raw`^${CLOSE}\s*(?:with|by|and\s+(?:inserting|substituting|replacing\s+(?:it|them)\s+with))\s+${WORDED}${OPEN}$`, "i");

/**
 * Matches that a sentence changes to another value: "changed from 30 days to 90 days", "Net 30 is replaced with Net
 * 60", "replacing 7% with 3%". The old side is returned: it is no longer what the document says.
 */
export function replacedValues(text: string, matches: readonly ValueMatch[]): { old: ValueMatch; new: ValueMatch }[] {
  const out: { old: ValueMatch; new: ValueMatch }[] = [];
  for (let i = 0; i + 1 < matches.length; i += 1) {
    const a = matches[i] as ValueMatch;
    const b = matches[i + 1] as ValueMatch;
    if (b.start < a.end || b.start - a.end > 80) continue;
    const between = text.slice(a.end, b.start);
    const lead = clauseLead(text, a.start);
    const changed =
      CHANGED_BETWEEN.test(between) ||
      (FROM_BEFORE.test(lead) && TO_BETWEEN.test(between) && (CHANGE_VERB.test(lead) || (/^\d{4}-\d{2}-\d{2}$/.test(String(a.value)) ? MOVES.test(lead) : !RANGE.test(lead) && VERB.test(lead)))) ||
      (REPLACE_BEFORE.test(lead) && WITH_BETWEEN.test(between));
    if (changed) out.push({ old: a, new: b });
  }
  return out;
}

/** Words that make a short phrase a payment schedule ("Annual upfront", "quarterly in advance"). */
export const PAYMENT_SCHEDULE = /\b(?:up[- ]?front|in advance|in arrears|pre-?paid|prepayment|(?:upon|on) (?:signature|signing|execution|invoice|receipt)|(?:semi-?)?annual(?:ly)?|quarterly|monthly)\b/i;

/**
 * A worded payment term right at the start of the text (the text after a "Payment terms:" label): the phrase up to
 * the end of its sentence or line, at most 8 words and 60 characters, kept as written. Only called after a label;
 * never scanned for across a page.
 */
export function findPaymentTermsText(text: string): ValueMatch[] {
  const m = /^[ \t]*([A-Za-z][A-Za-z0-9 \t,'’()\/-]{1,59}?)[ \t]*(?:[.;]?(?=[ \t]*(?:\n|\||$))|[.;](?=\s))/.exec(text);
  if (m === null) return [];
  const value = (m[1] ?? "").trim().replace(/[,]$/, "");
  if (value.split(/\s+/).length > 8 || !PAYMENT_SCHEDULE.test(value) || /\d/.test(value)) return [];
  const start = m[0].length - m[0].trimStart().length;
  return [{ start, end: start + value.length, value, display: value }];
}

/** Text after a label: the rest of the line, trimmed, up to 120 characters. */
export function findText(text: string): ValueMatch[] {
  const m = /^[ \t]*([^\n|]{1,120}?)[ \t.;,]*(?:\n|\||$)/.exec(text);
  if (m === null || (m[1] ?? "").trim() === "") return [];
  const start = (m.index ?? 0) + (m[0].length - m[0].trimStart().length);
  // "Customer: Acme Inc. Provider: Beta Ltd": the name stops where the next label starts.
  const value = ((m[1] ?? "").trim().split(NEXT_LABEL)[0] ?? "");
  // "Customer: see signature page", "Customer: as stated above": a pointer, not the thing itself.
  if (!/[\p{L}\d]/u.test(value)) return [];
  if (/^(?:see|same as|as before|idem|refer to|as (?:per|stated|set out|named|defined|shown|above|below)|to be (?:confirmed|advised|completed|agreed)|tb[acd]|n\/a)\b/i.test(value)) return [];
  // "Acme Ltd (company no. 0123)", 'Acme Co. (the "Customer")': the bracket says something about the name. "(UK)" is part of it.
  const about = /^(\S.*?\S)\s*\((?:[^()]*["“”‘]|(?:the|a|an|formerly|company|registered|reg|incorporated|hereinafter|vat|no|number)\b|[^()]*\d)[^()]*\)?[\s.,;]*$/i.exec(value);
  if (about !== null) return [{ start, end: start + (about[1] ?? "").length, value: about[1] ?? "", display: about[1] ?? "" }];
  // "Customer: Acme Ltd, Cardiff": a place after the legal form. "Acme, Finch & Co. Ltd" and "Acme, Inc." stay whole.
  const place = /^(.*\b(?:ltd|limited|llc|llp|plc|gmbh|inc|corp|b\.?v|s\.?a|s\.?r\.?l|oy|ab|a\/s|pty\s+ltd)\.?),\s+(\p{Lu}[\p{L}'’-]+(?:[ ,]+\p{Lu}[\p{L}'’-]+){0,3})[.\s]*$/iu.exec(value);
  if (place !== null && !/\b(?:ltd|limited|llc|llp|plc|gmbh|inc|corp|co|company|group|sons|partners)\b/i.test(place[2] ?? "")) return [{ start, end: start + (place[1] ?? "").length, value: place[1] ?? "", display: place[1] ?? "" }];
  const end = endOfText(value + (text.slice(start + value.length).match(/^[ \t.;,]*/)?.[0] ?? ""));
  if (end === "") return [];
  return [{ start, end: start + end.length, value: end, display: end }];
}

/** A full stop that belongs to the last word: "Inc.", "Co.", and any word with one inside it, "S.A.", "B.V.", "S.p.A.". */
const OWN_STOP = /(?:(?:^|[\s,&(])(?:inc|ltd|ltda|lda|co|corp|bros|pty|pte|pvt|sdn|bhd|cie|cia|mfg|assn|assoc|jr|sr)|\p{L}\.\p{L}+)\.$/iu;
/** Text without the punctuation after it. The full stop of "Larkfield Co." is the name's own, so it stays. */
export function endOfText(text: string): string {
  const bare = text.replace(/[ \t.;,]+$/, "");
  return OWN_STOP.test(`${bare}.`) && text[bare.length] === "." ? `${bare}.` : bare;
}

const NEXT_LABEL = /\s+(?=(?:provider|supplier|vendor|seller|customer|client|bill to|ship to|address|attn|attention|contact|e-?mail|phone|(?:effective |order |start |end |signature )?date|order (?:form|no\.?|number)|term|currency|account(?: id| number)?|po(?: number| no\.?)?)[ \t]*:)/i;

export function finderFor(type: ValueType, options: FindOptions = {}): ((text: string) => ValueMatch[]) | null {
  switch (type) {
    case "money":
      return findMoney;
    case "percent":
      return findPercent;
    case "duration":
      return findDuration;
    case "days":
      return findDays;
    case "date":
      return (text) => findDates(text, options);
    case "payment_terms":
      return findPaymentTerms;
    case "billing":
      // A table cell or the rest of a labelled line; in running text the sentence rule reads it.
      return (text) => {
        const m = text.length <= 60 ? billingIn(text) : null;
        return m === null ? [] : [m];
      };
    case "text":
      return findText;
    case "count":
      return findCount;
    default:
      return null;
  }
}
