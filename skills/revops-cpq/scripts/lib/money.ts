import type { PriceLine } from "./types.ts";

/**
 * Exact money. Quantities, unit prices and percentages are decimal strings held as bigint millionths, so 100,000 units
 * at 0.075 come to exactly 7,500.00. Only a line's amounts are rounded, half away from zero, to the currency's minor
 * unit (its total as quantity × unit price × (1 - discount), rounded once); every total is the sum of rounded lines, so a table always adds up. No float touches an amount.
 */

export const ONE = 1_000_000n;
export const HUNDRED = 100n * ONE;
/** Whole digits a price, quantity or percentage may have; a total (quantity × price) may have twice as many. */
export const WHOLE_DIGITS = 12;
export const TOTAL_DIGITS = 2 * WHOLE_DIGITS;

/**
 * A decimal as written, made plain: commas are read only as thousands grouping ("12,000", "1,234,567.5"), so
 * "1,2,0,0,0" or "12,00" is refused rather than guessed. Up to `whole` digits before the point and 6 after; null
 * when it does not read.
 */
export function plainDecimal(text: string, whole = WHOLE_DIGITS): string | null {
  const trimmed = text.trim();
  if (trimmed.includes(",") && !/^-?\d{1,3}(,\d{3})+(\.\d+)?$/.test(trimmed)) return null;
  const clean = trimmed.replace(/,/g, "");
  return new RegExp(`^-?\\d{1,${whole}}(\\.\\d{1,6})?$`).test(clean) ? clean : null;
}

/** A decimal string as millionths, or null when it does not read. Thousands separators are allowed. */
export function parseDecimal(text: string, whole = WHOLE_DIGITS): bigint | null {
  const clean = plainDecimal(text, whole);
  if (clean === null) return null;
  const negative = clean.startsWith("-");
  const [digits = "0", fraction = ""] = clean.replace(/^-/, "").split(".");
  const value = BigInt(digits) * ONE + BigInt(fraction.padEnd(6, "0"));
  return negative ? -value : value;
}

/** Millionths as a decimal string: 7500000 is "7.5". */
export function decimalText(millionths: bigint): string {
  const negative = millionths < 0n;
  const magnitude = negative ? -millionths : millionths;
  const fraction = (magnitude % ONE).toString().padStart(6, "0").replace(/0+$/, "");
  return `${negative ? "-" : ""}${magnitude / ONE}${fraction === "" ? "" : `.${fraction}`}`;
}

/** `value / divisor`, rounded half away from zero. */
export function divideRounded(value: bigint, divisor: bigint): bigint {
  const negative = value < 0n !== divisor < 0n;
  const a = value < 0n ? -value : value;
  const b = divisor < 0n ? -divisor : divisor;
  const rounded = (a + b / 2n) / b;
  return negative ? -rounded : rounded;
}

/** a × b for two millionths values, rounded half away from zero. */
export const times = (a: bigint, b: bigint): bigint => divideRounded(a * b, ONE);

/** A millionths value rounded half away from zero to `digits` decimals (0 to 6), still in millionths. */
export function roundTo(value: bigint, digits: number): bigint {
  const step = 10n ** BigInt(6 - Math.max(0, Math.min(6, digits)));
  return divideRounded(value, step) * step;
}

/** Digits after the point in a currency's minor unit (ISO 4217). */
const ZERO_DECIMAL = new Set(["JPY", "KRW", "VND", "CLP", "ISK", "HUF", "TWD", "UGX", "XAF", "XOF", "PYG", "RWF", "GNF", "KMF", "VUV", "XPF", "BIF", "DJF"]);
const THREE_DECIMAL = new Set(["KWD", "BHD", "OMR", "JOD", "IQD", "LYD", "TND"]);
export const minorDigits = (currency: string): number => {
  const code = currency.toUpperCase();
  return ZERO_DECIMAL.has(code) ? 0 : THREE_DECIMAL.has(code) ? 3 : 2;
};

/** A line's amounts in minor units. */
export interface PricedLine { line: PriceLine; list: bigint; discount: bigint; total: bigint }
export interface PriceTotals { list: bigint; discount: bigint; one_time: bigint; net: bigint }

/** Why a line does not price, or null. */
export function lineProblem(line: PriceLine): string | null {
  if (parseDecimal(line.quantity) === null) return `quantity "${line.quantity}" is not a number`;
  if (parseDecimal(line.unit_price) === null) return `unit price "${line.unit_price}" is not a number`;
  if (line.discount_percent !== undefined && line.discount_percent.trim() !== "") {
    const pct = parseDecimal(line.discount_percent);
    if (pct === null || pct < 0n || pct > HUNDRED) return `discount "${line.discount_percent}" is not a percentage from 0 to 100`;
  }
  return null;
}

/** quantity × unit price, in minor units, rounded per line. */
export function lineAmount(quantity: bigint, unitPrice: bigint, currency: string): bigint {
  // quantity × unit price is scaled by 10^12; one minor unit is 10^(12 - digits) of that.
  return divideRounded(quantity * unitPrice, 10n ** BigInt(12 - minorDigits(currency)));
}

/** Price every line and sum them. A one-time line (a credit, a fee) counts towards the net total on its own row. */
export function priceLines(lines: readonly PriceLine[], currency: string): { lines: PricedLine[]; totals: PriceTotals } {
  const unit = 10n ** BigInt(12 - minorDigits(currency));
  const priced = lines.map((line) => {
    const raw = (parseDecimal(line.quantity) ?? 0n) * (parseDecimal(line.unit_price) ?? 0n);
    const pct = line.discount_percent === undefined || line.discount_percent.trim() === "" ? 0n : parseDecimal(line.discount_percent) ?? 0n;
    // The line total is quantity × unit price × (1 - discount), rounded once, so the document's arithmetic holds on
    // every line; the discount shown is what separates the rounded list amount from that total.
    const list = divideRounded(raw, unit);
    const total = divideRounded(raw * (HUNDRED - pct), unit * HUNDRED);
    return { line, list, discount: list - total, total };
  });
  const totals: PriceTotals = { list: 0n, discount: 0n, one_time: 0n, net: 0n };
  for (const one of priced) {
    if (one.line.one_time === true) totals.one_time += one.total;
    else {
      totals.list += one.list;
      totals.discount += one.discount;
    }
    totals.net += one.total;
  }
  return { lines: priced, totals };
}

const SYMBOLS: Record<string, string> = { USD: "$", EUR: "€", GBP: "£", JPY: "¥", CAD: "CA$", AUD: "A$" };
const group = (digits: string) => digits.replace(/\B(?=(\d{3})+(?!\d))/g, ",");

/** Minor units as a document shows them: -$7,500.00, or 1,250.00 CHF for a currency without a symbol here. */
export function formatMoney(minor: bigint, currency: string): string {
  const digits = minorDigits(currency);
  const negative = minor < 0n;
  const magnitude = negative ? -minor : minor;
  const base = 10n ** BigInt(digits);
  const whole = group((magnitude / base).toString());
  const fraction = digits === 0 ? "" : `.${(magnitude % base).toString().padStart(digits, "0")}`;
  const symbol = SYMBOLS[currency.toUpperCase()];
  const amount = symbol === undefined ? `${whole}${fraction} ${currency.toUpperCase()}` : `${symbol}${whole}${fraction}`;
  return negative ? `-${amount}` : amount;
}

/** A unit price as written, with at least the currency's minor digits: 0.075 stays $0.075, 20 becomes $20.00. */
export function formatUnitPrice(text: string, currency: string): string {
  const value = parseDecimal(text);
  if (value === null) return text;
  const digits = minorDigits(currency);
  const negative = value < 0n;
  const magnitude = negative ? -value : value;
  const fraction = (magnitude % ONE).toString().padStart(6, "0").replace(/0+$/, "").padEnd(digits, "0");
  const whole = group((magnitude / ONE).toString());
  const symbol = SYMBOLS[currency.toUpperCase()];
  const amount = `${whole}${fraction === "" ? "" : `.${fraction}`}`;
  const shown = symbol === undefined ? `${amount} ${currency.toUpperCase()}` : `${symbol}${amount}`;
  return negative ? `-${shown}` : shown;
}

/** A quantity as written, with thousands separators: 100000 reads 100,000. */
export function formatQuantity(text: string): string {
  const value = parseDecimal(text);
  if (value === null) return text;
  const negative = value < 0n;
  const magnitude = negative ? -value : value;
  const fraction = (magnitude % ONE).toString().padStart(6, "0").replace(/0+$/, "");
  return `${negative ? "-" : ""}${group((magnitude / ONE).toString())}${fraction === "" ? "" : `.${fraction}`}`;
}

/** A percentage as written: 63.11%. */
export const formatPercent = (text: string): string => (parseDecimal(text) === null ? text : `${formatQuantity(text)}%`);

/** part / whole as a percentage with two decimals, "16.67"; null when whole is zero. */
export function percentOf(part: bigint, whole: bigint): string | null {
  if (whole === 0n) return null;
  const hundredths = divideRounded(part * 10_000n, whole);
  const negative = hundredths < 0n;
  const magnitude = negative ? -hundredths : hundredths;
  return `${negative ? "-" : ""}${magnitude / 100n}.${(magnitude % 100n).toString().padStart(2, "0")}`;
}
