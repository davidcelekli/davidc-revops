/**
 * One signed-order row for the deal desk, read from a parse output folder (fields.json), and its comparison with the
 * quote total. The order total is the extracted `total_contract_value`, else the extracted `net_price` (a table total),
 * else blank and flagged: it is never computed or summed here. Amounts are compared as exact decimals.
 */
import { existsSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import type { FieldResult } from "./fields.ts";

export const ORDER_COLUMNS = ["deal_id", "order_total", "currency", "page", "source_field", "confidence", "flags", "document"] as const;
export const ORDER_HEADER = ORDER_COLUMNS.join(",");
/** The order total may differ from the quote by this share of the quote total and still match (pack default). */
export const DEFAULT_TOLERANCE_PCT = "0.5";
/** Fields read for the order total, in order of preference. */
export const TOTAL_FIELDS = ["total_contract_value", "net_price"] as const;
export const CPQ_PRICED_FORMAT = "revops-cpq/priced-quote@1";

export interface OrderRow {
  deal_id: string;
  order_total: string | null;
  currency: string | null;
  page: number | null;
  source_field: string | null;
  confidence: string | null;
  flags: string[];
  document: string;
  /** The order's own term in months, when the document states it. Not a CSV column: compare() uses it. */
  term_months?: number;
}

export interface Comparison {
  quote_total: string;
  quote_currency: string;
  quote_source: string;
  tolerance_pct: string;
  difference?: string;
  match: boolean | null;
  note?: string;
}

interface FieldsFile { document?: { name?: string }; fields?: FieldResult[] }

export class OrderRowError extends Error {}

/** A plain decimal (no exponent, no grouping): "168000", "168000.00", "-5.5". */
const DECIMAL = /^-?\d{1,15}(?:\.\d{1,6})?$/;
const SCALE = 6;

function scaled(text: string): bigint {
  const negative = text.startsWith("-");
  const [whole, fraction = ""] = (negative ? text.slice(1) : text).split(".");
  const value = BigInt(whole! + fraction.padEnd(SCALE, "0"));
  return negative ? -value : value;
}
function unscaled(value: bigint, decimals: number): string {
  const negative = value < 0n;
  const digits = (negative ? -value : value).toString().padStart(SCALE + 1, "0");
  const whole = digits.slice(0, -SCALE);
  const fraction = digits.slice(-SCALE).slice(0, decimals);
  return `${negative ? "-" : ""}${whole}${decimals > 0 ? `.${fraction}` : ""}`;
}
const decimalsOf = (text: string) => text.split(".")[1]?.length ?? 0;

export function readDecimal(text: string, what: string): string {
  const value = text.trim();
  if (!DECIMAL.test(value)) throw new OrderRowError(`${what} must be a plain number such as 168000 or 168000.00 (no grouping or exponent), got "${text}"`);
  return value;
}

/** The term stated, or counted from the start and end dates; undefined when neither is read. */
function termMonths(byName: (name: string) => FieldResult | undefined): number | undefined {
  const of = (name: string): FieldResult | undefined => { const f = byName(name); return f?.status === "found" && f.confidence !== "weak" ? f : undefined; };
  const stated = of("term_length")?.value;
  if (typeof stated === "number") return stated;
  const [start, end] = [String(of("start_date")?.value ?? ""), String(of("end_date")?.value ?? "")];
  if (!/^\d{4}-\d{2}-\d{2}$/.test(start) || !/^\d{4}-\d{2}-\d{2}$/.test(end) || end <= start) return undefined;
  return Math.round((Date.parse(end) - Date.parse(start)) / 86_400_000 / 30.4375);
}

/** The order row from a parse output folder. Reads only; writes nothing there. */
export function orderRow(doc: string, dealId: string): OrderRow {
  const path = join(doc, "fields.json");
  if (!existsSync(path)) throw new OrderRowError(`fields.json not found in ${doc}: run parse.ts first`);
  let file: FieldsFile;
  try {
    file = JSON.parse(readFileSync(path, "utf8")) as FieldsFile;
  } catch (error) {
    throw new OrderRowError(`fields.json is not valid JSON: ${(error as Error).message}`);
  }
  if (!Array.isArray(file.fields)) throw new OrderRowError("fields.json has no fields: run parse.ts again");
  const document = file.document?.name ?? "";
  const byName = (name: string) => file.fields!.find((f) => f.name === name);
  const term = termMonths(byName);
  for (const name of TOTAL_FIELDS) {
    const field = byName(name);
    if (field?.status !== "found" || typeof field.value !== "string") continue;
    const flags = [...(field.flags ?? []), ...((field.conflicts ?? []).length > 0 ? ["conflict"] : [])];
    return {
      deal_id: dealId, order_total: field.value, currency: field.currency ?? null, page: field.page ?? field.matches?.[0]?.page ?? null,
      source_field: name, confidence: field.confidence ?? "pattern", flags, document, ...(term === undefined ? {} : { term_months: term }),
    };
  }
  // Nothing to read: a page not assessed (scan, encryption) says so; otherwise the total is not in the text.
  const assessed = TOTAL_FIELDS.every((name) => byName(name)?.status !== "not assessed");
  return { deal_id: dealId, order_total: null, currency: null, page: null, source_field: null, confidence: null, flags: [assessed ? "not_found" : "not_assessed"], document };
}

/** The TCV a revops-cpq priced_quote.json states (priced.totals.tcv, every line and every year) and its currency. */
export function quoteFromPriced(path: string): { total: string; currency: string } {
  let raw: { format?: unknown; quote?: { currency?: unknown }; priced?: { totals?: { tcv?: unknown; tcv_minor?: unknown } } };
  try {
    raw = JSON.parse(readFileSync(path, "utf8")) as typeof raw;
  } catch (error) {
    throw new OrderRowError(`cannot read ${path} as JSON: ${(error as Error).message}`);
  }
  if (raw?.format !== CPQ_PRICED_FORMAT) throw new OrderRowError(`${path} is not a ${CPQ_PRICED_FORMAT} file from revops-cpq price.ts`);
  const tcv = raw.priced?.totals?.tcv;
  const minor = raw.priced?.totals?.tcv_minor;
  const currency = raw.quote?.currency;
  if (typeof tcv !== "string" || typeof minor !== "string" || typeof currency !== "string" || !/^[A-Z]{3}$/.test(currency)) throw new OrderRowError(`${path} has no priced.totals.tcv and quote.currency`);
  // CPQ prints "$168,000.00" or "1,250.00 CHF": comma groups, a point before the minor digits. Check against tcv_minor.
  const total = tcv.replace(/[^0-9.-]/g, "");
  if (!DECIMAL.test(total) || total.replace(/[.-]/g, "").replace(/^0+(?=\d)/, "") !== minor.replace(/^-/, "").replace(/^0+(?=\d)/, "")) throw new OrderRowError(`${path}: priced.totals.tcv "${tcv}" does not agree with tcv_minor ${minor}`);
  return { total, currency };
}

/** Order total against quote total: same currency and |order - quote| <= tolerance% of the quote total. */
export function compare(row: OrderRow, quote: { total: string; currency: string; source: string }, tolerancePct: string): Comparison {
  const base = { quote_total: quote.total, quote_currency: quote.currency, quote_source: quote.source, tolerance_pct: tolerancePct };
  if (row.order_total === null) return { ...base, match: null, note: `not assessed: order total ${row.flags.includes("not_assessed") ? "not assessed" : "not found"}` };
  if (row.currency === null) return { ...base, match: null, note: "not assessed: the order total states no currency" };
  if (row.currency !== quote.currency) return { ...base, match: null, note: "not assessed: currency mismatch" };
  const diff = scaled(row.order_total) - scaled(quote.total);
  const magnitude = diff < 0n ? -diff : diff;
  const quoteMagnitude = scaled(quote.total) < 0n ? -scaled(quote.total) : scaled(quote.total);
  // |diff| <= quote * pct / 100, all at the same scale: |diff| * 100 * 10^6 <= quote * pct * 10^6.
  const within = magnitude * 100n * 10n ** BigInt(SCALE) <= quoteMagnitude * scaled(tolerancePct);
  // A net price total is often one year's. On a longer order a difference says nothing about the whole term.
  if (!within && row.source_field === "net_price" && (row.term_months ?? 0) > 12) {
    return { ...base, match: null, note: `not assessed: the order states a net price total, which may be one year, and its term is ${row.term_months} months; the quote total is the whole term. Find the contract's own total or add up its years by hand` };
  }
  const decimals = Math.max(2, decimalsOf(row.order_total), decimalsOf(quote.total));
  return {
    ...base, difference: unscaled(diff, decimals), match: within,
    ...(row.source_field === "net_price" ? { note: "the order total is the net price table total, which may be one year; the quote total is the whole term" } : {}),
  };
}

// ------------------------------------------------------------------- CSV

/** A text cell a spreadsheet would run as a formula gets a leading apostrophe; then quoted if it holds , " or a line break. */
export function textCell(value: string): string {
  const guarded = /^[=+\-@\t\r]/.test(value) ? `'${value}` : value;
  return /[",\n\r]/.test(guarded) ? `"${guarded.replace(/"/g, '""')}"` : guarded;
}
/** A number is written as it is (a negative total stays a number); blank when there is none. */
const numberCell = (value: string | number | null) => (value === null ? "" : String(value));

export function csvLine(row: OrderRow): string {
  return [
    textCell(row.deal_id), numberCell(row.order_total), textCell(row.currency ?? ""), numberCell(row.page), textCell(row.source_field ?? ""),
    textCell(row.confidence ?? ""), textCell(row.flags.join(";")), textCell(row.document),
  ].join(",");
}

/** Write a new CSV with the header, or append one row to a CSV whose header is exactly ours. */
export function appendCsv(path: string, row: OrderRow): "created" | "appended" {
  if (!existsSync(path) || readFileSync(path, "utf8") === "") {
    writeFileSync(path, `${ORDER_HEADER}\n${csvLine(row)}\n`);
    return "created";
  }
  const existing = readFileSync(path, "utf8");
  const header = existing.split(/\r?\n/, 1)[0];
  if (header !== ORDER_HEADER) throw new OrderRowError(`${path} has a different header ("${header}"); expected "${ORDER_HEADER}". Use a new file.`);
  writeFileSync(path, `${existing.endsWith("\n") ? "" : "\n"}${csvLine(row)}\n`, { flag: "a" });
  return "appended";
}
