/**
 * Price tables that a single field cannot hold: a schedule with one row per period (a ramp), and a usage tier table.
 * Each row keeps its page, its span and its cells as written. Amounts are read, never worked out; the only sum is the
 * check that the rows add up to a stated total. Pure.
 */
import type { DocumentJson, Line, Page } from "./model.ts";
import { findMoney, findPercent, numericTokens } from "./values.ts";

export interface ScheduleRow {
  page: number;
  start: number;
  end: number;
  text: string;
  /** The period, or the usage band, as written. */
  label: string;
  item?: string;
  quantity?: string;
  unit_price?: string;
  unit_price_unit?: string;
  amount?: string;
  currency?: string;
  /** A rate in percent ("8.5%" commission in a band). */
  rate_percent?: string;
}

export interface PriceSchedule {
  kind: "periods" | "usage_tiers";
  page: number;
  header: string[];
  rows: ScheduleRow[];
  /** The amount of the table's own total row, when it has one. */
  stated_total?: { amount: string; currency: string; page: number };
  /** The total row as written, when there is one. `flags` says so when there is none. */
  total_row?: string;
  /** The rows' amounts added up and set beside the stated total; missing when a row has no amount or the currencies differ. */
  check?: { sum: string; currency: string; stated: string; stated_in: string; matches: boolean };
  flags?: string[];
}

const PERIOD_HEADER = /\b(?:period|year|term|phase|months?|dates?)\b/i;
const PERIOD_CELL = /^(?:(?:contract |subscription )?(?:year|yr|period|phase|term)\s*#?\s*(?:\d{1,2}|one|two|three|four|five|six|seven)\b|y\d{1,2}$|months?\s*\d{1,3}|(?:first|second|third|fourth|fifth)\s+(?:contract )?(?:year|period)|fy\s?\d{2,4}|\d{1,2}(?:st|nd|rd|th)\s+(?:contract )?year|.*\b\d{4}\b.*(?:\bto\b|[-–—]|\bthrough\b).*\b\d{4}\b)/i;
/** A cell that names one period of several: "Year 2", "1 May 2027 to 30 April 2028". */
export const isPeriodCell = (text: string): boolean => PERIOD_CELL.test(text.trim());
const CUR = String.raw`(?:(?:[A-Z]{1,3})?[$\u20ac\u00a3\u00a5\u20a9\u20b9]\s?|[A-Z]{3}\s?)?`;
const NUM = String.raw`[\d.,'\u2019]+`;
const MAG = String.raw`(?:\s*(?:k|m|mn|bn|thousand|million|billion))?`;
/** A band of use or of sales: "0 to 50 million", "Over $50,000 up to $200,000", "10,000+". */
const TIER_CELL = new RegExp(String.raw`^(?:(?:from\s+)?${CUR}${NUM}${MAG}\s*(?:to|[-\u2013\u2014])\s*${CUR}${NUM}|(?:over|above|more than|up to|first|next|greater than|below|under|less than|from|at least|the first|the next)\s+${CUR}${NUM}|${CUR}${NUM}${MAG}\s*(?:\+|and (?:above|over|up|more)|or more))`, "i");
const UNIT_HEADER = /\b(?:unit|rate|per|each|list)\b|\/\s*(?:user|seat|month|unit)|\bprice\b(?!.*\b(?:annual|total|extended)\b)/i;
const AMOUNT_HEADER = /\b(?:annual|yearly|total|net|extended|subtotal|amount|fees?|charges?|cost|price)\b/i;
const QUANTITY_HEADER = /\b(?:seats?|users?|quantity|qty|units|licen[cs]es|volume|events)\b/i;
const ITEM_HEADER = /\b(?:service|product|item|description|subscription|module|sku)\b/i;
const TOTAL_ROW = /^(?:grand\s+|sub-?)?totals?\b|^(?:sum|aggregate)\b/i;

/** Whole tables: a part that goes on to the next page is followed there. */
function* tablesOf(pages: readonly Page[]): Generator<{ page: Page; header: string[]; lines: { page: Page; line: Line }[] }> {
  for (const page of pages) {
    if (page.status !== "ok") continue;
    for (const block of page.blocks) {
      if (block.kind !== "table" || block.table === undefined || block.table.continues_from !== undefined) continue;
      const lines = block.table.rows.slice(1).flatMap((at) => (page.lines[at] === undefined ? [] : [{ page, line: page.lines[at] }]));
      let next = block.table.continued_on;
      for (let guard = 0; next !== undefined && guard < 500; guard += 1) {
        const on: Page | undefined = pages.find((p) => p.n === next?.page);
        const table = on?.blocks[next.block]?.table;
        if (on === undefined || table === undefined) break;
        for (const at of table.repeated_header === true ? table.rows.slice(1) : table.rows) if (on.lines[at] !== undefined) lines.push({ page: on, line: on.lines[at] });
        next = table.continued_on;
      }
      yield { page, header: block.table.header, lines };
    }
  }
}

const minor = (amount: string): bigint => {
  const [whole = "0", frac = ""] = amount.split(".");
  return BigInt(whole) * 1_000_000n + BigInt(frac.padEnd(6, "0").slice(0, 6));
};
const fromMinor = (value: bigint): string => {
  const frac = (value % 1_000_000n).toString().padStart(6, "0").replace(/0+$/, "");
  return `${value / 1_000_000n}${frac === "" ? "" : `.${frac.padEnd(2, "0")}`}`;
};

export interface StatedTotal { amount: string; currency: string }

/** `stated`: the document's total contract value, used when the table has no total row of its own. */
export function priceSchedules(doc: Pick<DocumentJson, "pages">, stated?: StatedTotal): PriceSchedule[] {
  const out: PriceSchedule[] = [];
  for (const { page, header, lines } of tablesOf(doc.pages)) {
    const usable = lines.filter(({ line }) => line.suspicious !== true && line.toc !== true && (line.cells?.length ?? 0) >= 2);
    const cellAt = (line: Line, col: number): string => line.cells?.find((c, i) => (c.col ?? i) === col)?.text.trim() ?? "";
    const body = usable.filter(({ line }) => !(line.cells ?? []).some((c) => TOTAL_ROW.test(c.text.trim())));
    if (body.length < 2) continue;
    const share = (col: number, re: RegExp): boolean => body.every(({ line }) => re.test(cellAt(line, col)));
    const columns = header.map((text, col) => ({ text, col }));
    const label = columns.find(({ text, col }) => share(col, PERIOD_CELL) && (PERIOD_HEADER.test(text) || col === 0));
    const tier = label === undefined ? columns.find(({ col }) => share(col, TIER_CELL)) : undefined;
    const key = label ?? tier;
    if (key === undefined) continue;
    const money = columns.filter(({ col }) => col !== key.col && body.some(({ line }) => findMoney(cellAt(line, col)).length === 1));
    const rate = tier === undefined ? undefined : columns.find(({ col }) => col !== key.col && body.every(({ line }) => findPercent(cellAt(line, col)).length === 1));
    if (money.length === 0 && rate === undefined) continue;
    const flags: string[] = [];
    const totalRow = usable.find(({ line }) => (line.cells ?? []).some((c) => TOTAL_ROW.test(c.text.trim())));
    let amountCol: number | undefined;
    let unitCol = money.find(({ text }) => UNIT_HEADER.test(text))?.col;
    if (tier !== undefined) unitCol ??= money.length === 1 ? money[0]?.col : undefined;
    else {
      const amounts = money.filter(({ text, col }) => col !== unitCol && AMOUNT_HEADER.test(text));
      // A heading this list does not know ("Commitment", "Charge for the year"): the column the table itself adds up
      // is the amount, or else the only money column beside the price per unit.
      const others = money.filter(({ col }) => col !== unitCol);
      const summed = totalRow === undefined ? [] : others.filter(({ col }) => findMoney(cellAt(totalRow.line, col)).length === 1);
      // "Machines | Price per Year" merged into one heading: a quantity and a unit price cannot be told apart there.
      if (amounts.length === 1) amountCol = amounts[0]?.col;
      else if (summed.length === 1) amountCol = summed[0]?.col;
      else if (amounts.length === 0 && others.length === 1) amountCol = others[0]?.col;
      else if (amounts.length > 1) flags.push(`amount_unclear: several columns hold amounts (${amounts.map((a) => a.text).join(", ")}); read the table`);
    }
    if (amountCol === undefined && unitCol === undefined && rate === undefined && flags.length === 0) flags.push("amount_unclear: no column heading says what the amounts are; read the table");
    const quantityCol = columns.find(({ text, col }) => col !== key.col && col !== amountCol && col !== unitCol && QUANTITY_HEADER.test(text))?.col;
    const itemCol = columns.find(({ text, col }) => col !== key.col && col !== amountCol && col !== unitCol && col !== quantityCol && ITEM_HEADER.test(text))?.col;
    const rows = body.map(({ page: on, line }): ScheduleRow => {
      const row: ScheduleRow = { page: on.n, start: line.start, end: line.end, text: line.text, label: cellAt(line, key.col) };
      const read = (col: number | undefined) => (col === undefined ? undefined : findMoney(cellAt(line, col)));
      const item = itemCol === undefined ? "" : cellAt(line, itemCol);
      if (item !== "") row.item = item;
      const quantity = quantityCol === undefined ? [] : numericTokens(cellAt(line, quantityCol));
      if (quantity.length === 1 && quantity[0]?.ambiguous === undefined) row.quantity = `${quantity[0]?.int}${quantity[0]?.frac === "" ? "" : `.${quantity[0]?.frac}`}`;
      const unit = read(unitCol);
      if (unit?.length === 1 && unit[0]?.ambiguous === undefined) {
        row.unit_price = String(unit[0]?.value);
        row.unit_price_unit = header[unitCol as number] ?? "";
        if (unit[0]?.currency !== undefined) row.currency = unit[0].currency;
      }
      const percent = rate === undefined ? [] : findPercent(cellAt(line, rate.col));
      if (percent.length === 1 && percent[0]?.ambiguous === undefined) row.rate_percent = String(percent[0]?.value);
      const amount = read(amountCol);
      if (amount?.length === 1 && amount[0]?.ambiguous === undefined) {
        row.amount = String(amount[0]?.value);
        if (amount[0]?.currency !== undefined) row.currency = amount[0].currency;
      }
      return row;
    });
    const schedule: PriceSchedule = { kind: label === undefined ? "usage_tiers" : "periods", page: page.n, header, rows };
    if (totalRow !== undefined) schedule.total_row = totalRow.line.text;
    if (amountCol !== undefined) {
      const missing = rows.filter((r) => r.amount === undefined).length;
      if (missing > 0) flags.push(`rows_without_amount: ${missing} row(s) have no single clear amount`);
      for (const { page: on, line } of usable) {
        if (!(line.cells ?? []).some((c) => TOTAL_ROW.test(c.text.trim()))) continue;
        const total = findMoney(cellAt(line, amountCol));
        if (total.length === 1 && total[0]?.currency !== undefined) schedule.stated_total = { amount: String(total[0].value), currency: total[0].currency, page: on.n };
      }
      const currencies = new Set(rows.map((r) => r.currency));
      const currency = rows[0]?.currency;
      const against = schedule.stated_total ?? stated;
      if (missing === 0 && currencies.size === 1 && currency !== undefined && against?.currency === currency) {
        const sum = rows.reduce((n, r) => n + minor(r.amount as string), 0n);
        const matches = sum === minor(against.amount);
        schedule.check = { sum: fromMinor(sum), currency, stated: against.amount, stated_in: schedule.stated_total === undefined ? "total_contract_value" : "the table's total row", matches };
        if (!matches) flags.push(`does_not_add_up: the rows come to ${currency} ${fromMinor(sum)}, and ${schedule.check.stated_in} says ${currency} ${against.amount}; one-time fees or another table may explain it`);
      }
    }
    if (totalRow === undefined && label !== undefined) flags.push(`no_total_row: the table states no total of its own; ${schedule.check === undefined ? "nothing checks the rows" : "the rows are set beside the contract's total instead"}`);
    if (flags.length > 0) schedule.flags = flags;
    out.push(schedule);
  }
  return out;
}
