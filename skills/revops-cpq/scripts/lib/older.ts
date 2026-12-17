import type { Section } from "./types.ts";
import { PRICING_COLUMNS } from "./types.ts";
import type { WordingChange, WordingPolicy } from "./wording.ts";
import { afterYear, differences, namesOf, printedReason } from "./wording.ts";
import { freeTextReason } from "./free_text.ts";
import { plainWording } from "./grants.ts";
import { compileSections } from "./sections.ts";
import { formatQuantity } from "./money.ts";
import type { Fill } from "./pdf_text.ts";
import { headersOf, pagesOf, streamOf, textDifference } from "./pdf_text.ts";

/**
 * Documents made before wording approval existed. Their folder holds what was printed and not which wording was
 * approved, so there are two things to say about one. Signed or not, is it still what it was (verify.ts)? Its hashes say
 * so, and this file adds what an older layout needs. And before anyone signs it now, is its wording the template's
 * (sign.ts)? That is read back here from document.md, line by line, against every approved release of the template.
 */

export const NOT_ASSESSED = "made before wording approval existed: wording not assessed";

// ------------------------------------------------------------------- the wording, read back from document.md

/** A filled value: text with every character that means something escaped, as sections.ts writes it. */
const VALUE = "((?:\\\\.|[^\\\\`*_{}\\[\\]<>|~#])+?)";
const unescaped = (value: string) => value.replace(/\\(.)/gu, "$1");
const VARIABLE = /\{\{\s*([a-z][a-z0-9_]*(?:\.[a-z][a-z0-9_]*)?)\s*\}\}/g;
const DAY = "\\d{4}-\\d\\d-\\d\\d";
const MONEY = /^-?(?:[A-Z]{0,4}\p{Sc}? ?)?-?\d[\d,.]*(?: ?[A-Z]{3})?$/u;

interface Line { text: string; pattern: RegExp; names: string[] }
/** One line of the template as compiled: its own words exactly, and a capture wherever the document fills a blank. */
function lineOf(text: string): Line {
  const names = [...text.matchAll(VARIABLE)].map((one) => one[1]!);
  const literal = text.split(/\{\{[^{}]*\}\}/).map((one) => one.replace(/[\\^$.*+?()[\]{}|/]/g, "\\$&"));
  return { text, names, pattern: new RegExp(`^${literal.join(`\\\\?${VALUE}`)}$`, "u") };
}
const linesOf = (markdown: string) => markdown.split("\n").map((one) => one.trim()).filter((one) => one !== "");
const cellsOf = (line: string): string[] | null => (/^\|.*\|$/.test(line) ? line.slice(1, -1).split(/(?<!\\)\|/).map((one) => unescaped(one.trim())) : null);

interface Expected { lines: Line[]; services: { lines: Line[]; header: string; columns: number } | null; pricing: { header: string; separator: string; columns: readonly string[] } | null }
function expectedOf(sections: readonly Section[]): Expected {
  const out: Expected = { lines: [], services: null, pricing: null };
  for (const section of sections) {
    if (section.kind === "pricing") {
      // One table a year is made from the template's first; the rest of its own pricing sections only fill in years.
      if (out.pricing !== null) continue;
      const table = linesOf(compileSections([{ ...section, title: undefined, note: undefined, period: undefined, items: [] } as unknown as Section])).filter((one) => one.startsWith("|"));
      out.pricing = { header: table[0]!, separator: table[1]!, columns: section.columns };
      out.lines.push(...linesOf(compileSections([{ kind: "text", ...(section.title === undefined ? {} : { title: section.title }), body: section.note ?? "" } as Section])).map(lineOf));
    } else if (section.kind === "services") {
      const all = linesOf(compileSections([section], {}, [{ sku: "x", name: "x", description: "x", unit: "x", billing: "x" }])).slice(0, -1);
      out.services = { lines: all.map(lineOf), header: all.at(-2)!, columns: section.columns.length };
      out.lines.push(...out.services.lines);
    } else out.lines.push(...linesOf(compileSections([section])).map(lineOf));
  }
  return out;
}
/** The price table quote.ts adds to a template without one. Its own heading line is the engine's (withoutEngine). */
const ADDED = expectedOf([{ kind: "pricing", key: "year", currency: "USD", columns: [...PRICING_COLUMNS], items: [] } as unknown as Section]).pricing!;

interface Found { where: string; text: string; kind: "year_period" | "line_description" | "unused_commitment" }
interface Read { left: string[]; found: Found[]; sold: Set<string>; services: number }

/**
 * The document's lines without what the engine writes from the quote's figures: the price tables, the totals, the
 * invoice schedule, the usage and renewal clauses and the rows of the services list. A line is the engine's only in
 * exactly the engine's form; any other stays, and the text a quote puts into one is kept to be judged.
 */
function withoutEngine(markdown: string, expected: Expected): Read {
  const lines = linesOf(markdown);
  const out: Read = { left: [], found: [], sold: new Set(), services: 0 };
  const items = new Set<string>();
  const periods = new Set<string>();
  const column = (name: string, value: string): boolean => {
    switch (name) {
      case "quantity": return /^\d[\d,.]*$/.test(value);
      case "discount": return /^(?:-|-?\d[\d.,]*%)$/.test(value);
      case "unit_price": case "total": return MONEY.test(value);
      default: return true;
    }
  };
  const bare = (value: string) => value.replace(/^\*\*(.*)\*\*$/, "$1");
  let at = 0;
  /** Takes table rows while they read; says whether every row of the table did. */
  const rows = (reads: (cells: string[]) => boolean): boolean => {
    let all = true;
    for (; at < lines.length && lines[at]!.startsWith("|"); at += 1) {
      const cells = cellsOf(lines[at]!);
      if (cells !== null && reads(cells)) continue;
      out.left.push(lines[at]!);
      all = false;
    }
    return all;
  };
  const table = (header: string, separator: RegExp) => lines[at + 1] === header && separator.test(lines[at + 2] ?? "");
  while (at < lines.length) {
    const line = lines[at]!;
    if (line === ":::pricing") {
      at += 1;
      const period = /^\*\*(.+)\*\*$/.exec(lines[at] ?? "")?.[1];
      if (period !== undefined) {
        periods.add(unescaped(period));
        out.found.push({ kind: "year_period", where: "the line above a price table", text: unescaped(period) });
        at += 1;
      }
      const { header, separator, columns } = expected.pricing ?? ADDED;
      if (lines[at] === header && lines[at + 1] === separator) at += 2;
      const sold = new Map<string, number>();
      rows((cells) => {
        if (cells.length !== columns.length) return false;
        if (cells.slice(0, -2).every((one) => one === "")) return /^(?:List price|Discount|One-time items|Net total)$/.test(bare(cells.at(-2)!)) && MONEY.test(bare(cells.at(-1)!));
        if (!columns.every((name, index) => column(name, cells[index]!))) return cells.every((one) => one === "" || one === "No items");
        const sku = cells[columns.indexOf("sku")] ?? "";
        const item = cells[columns.indexOf("description")] ?? "";
        for (const one of [sku, item, item.replace(/ \([^()]*\)$/, "")]) if (one !== "") items.add(one);
        const count = Number((cells[columns.indexOf("quantity")] ?? "").replace(/,/g, ""));
        sold.set(sku === "" ? item : sku, (sold.get(sku === "" ? item : sku) ?? 0) + count);
        return true;
      });
      for (const count of sold.values()) if (Number.isFinite(count)) out.sold.add(formatQuantity(String(count)));
      while (at < lines.length && lines[at] !== ":::") out.left.push(lines[at++]!);
      at += 1;
    } else if (line === "## Services and pricing" && expected.pricing === null) at += 1;
    else if (line === "## Contract total" && table("| Contract year | Net total |", /^\| --- \| ---:? \|$/)) {
      at += 3;
      rows((cells) => cells.length === 2 && MONEY.test(bare(cells[1]!)) && (periods.has(cells[0]!) || cells[0] === "**Total contract value**"));
    } else if (line === "## Invoice schedule" && table("| Invoice | Invoice date | Due date | Covers | Amount |", /^\|(?: ---:? \|){5}$/)) {
      at += 3;
      const day = new RegExp(`^${DAY}$`);
      rows((cells) => cells.length === 5 && /^\d+$/.test(cells[0]!) && day.test(cells[1]!) && day.test(cells[2]!) && new RegExp(`^${DAY}(?: to ${DAY})?$`).test(cells[3]!) && MONEY.test(cells[4]!));
      if (/^Amounts exclude taxes\.(?: Use above the committed quantity is invoiced separately, as used\.)?$/.test(lines[at] ?? "")) at += 1;
    } else if (/^## (?:Usage terms|Renewal terms|Renewal and usage terms)$/.test(line) && !expected.lines.some((one) => one.text === line) && /^\*\*1\. /.test(lines[at + 1] ?? "")) {
      at += 1;
      for (; at < lines.length && /^\*\*\d+\. /.test(lines[at]!); at += 1) {
        const text = unescaped(lines[at]!);
        if (/^\*\*\d+\. Renewal uplift\*\* (?:Prices do not increase at renewal \(0%\): each renewal keeps the yearly prices in effect when the term before it ends\.|At each renewal, prices may increase by up to [\d.]+% over the (?:prices of the term that ends|yearly prices in effect when the term before it ends)\.)$/.test(text)) continue;
        const usage = /^\*\*\d+\. (.+?)\*\* (?:Use above the committed quantity of [\d,.]+ is billed at [\d.]+ [A-Z]{3} per unit, as used\.)?(?: ?Unused commitment: (.+)\.)?$/.exec(text);
        if (usage === null) {
          out.left.push(lines[at]!);
          continue;
        }
        const product = [...items].find((one) => usage[1]!.endsWith(`: ${one}`));
        out.found.push({ kind: "year_period", where: `usage term "${usage[1]!}"`, text: product === undefined ? usage[1]! : usage[1]!.slice(0, -product.length - 2) });
        if (usage[2] !== undefined) out.found.push({ kind: "unused_commitment", where: `usage term "${usage[1]!}", unused commitment`, text: usage[2] });
      }
    } else if (expected.services !== null && line === expected.services.header) {
      out.left.push(line, ...(lines[at + 1] === undefined ? [] : [lines[at + 1]!]));
      at += 2;
      rows((cells) => {
        out.services += 1;
        return cells.length === expected.services!.columns;
      });
    } else {
      out.left.push(line);
      at += 1;
    }
  }
  return out;
}

/** What an older document says that this release of its template does not, each with its place. */
function against(markdown: string, sections: readonly Section[], policy: WordingPolicy): WordingChange[] {
  const expected = expectedOf(sections);
  const read = withoutEngine(markdown, expected);
  // A document with nothing to list has no services section, heading and all.
  const listed = expected.services === null || read.left.includes(expected.services.header);
  const lines = listed ? expected.lines : expected.lines.filter((one) => !expected.services!.lines.includes(one));
  const matches = lines.map((line) => read.left.map((text) => line.pattern.exec(text)));
  const [rows, cols] = [lines.length, read.left.length];
  const longest = Array.from({ length: rows + 1 }, () => new Uint16Array(cols + 1));
  for (let i = rows - 1; i >= 0; i -= 1) for (let j = cols - 1; j >= 0; j -= 1) longest[i]![j] = matches[i]![j] !== null ? longest[i + 1]![j + 1]! + 1 : Math.max(longest[i + 1]![j]!, longest[i]![j + 1]!);
  // A line that is the template's with its blanks filled is the template's line; what fills them is judged by itself.
  const item = (text: string, index: number) => ({ kind: "line", where: `line ${index + 1} of the document's text`, heading: "", text });
  const after = read.left.map((text, index) => item(unescaped(text), index));
  const values: { name: string; value: string }[] = [];
  for (let i = 0, j = 0; i < rows && j < cols;) {
    const match = matches[i]![j]!;
    if (match !== null) {
      after[j] = item(unescaped(lines[i]!.text), j);
      lines[i]!.names.forEach((name, at) => values.push({ name, value: unescaped(match[at + 1]!) }));
      i += 1;
      j += 1;
    } else if (longest[i + 1]![j]! >= longest[i]![j + 1]!) i += 1;
    else j += 1;
  }
  const changes = differences(lines.map((line, index) => item(unescaped(line.text), index)), after);
  const known = Object.fromEntries(values.map((one) => [one.name, one.value]));
  const facts = { names: namesOf(known), sold: read.sold };
  const seen = new Set<string>();
  const judge = (where: string, text: string, reason: string | null) => {
    if (reason === null || seen.has(`${where}\n${text}`)) return;
    seen.add(`${where}\n${text}`);
    changes.push({ change: "filled", where, before: null, after: text, reason });
  };
  for (const { name, value } of values) judge(`value "${name}"`, value, printedReason(name, value, policy, facts));
  for (const one of read.found) {
    if (one.kind !== "year_period") {
      judge(one.where, one.text, printedReason(one.kind, one.text, policy, facts));
      continue;
    }
    const days = one.text.match(new RegExp(DAY, "g")) ?? [];
    const outside = known["start_on"] !== undefined && known["end_on"] !== undefined && days.some((day) => day < known["start_on"]! || day > known["end_on"]!);
    const own = new RegExp(`^Year \\d{1,2}(?: \\(\\d{1,2} months?\\))?(?:: ${DAY} to ${DAY})?$`).test(one.text);
    judge(one.where, one.text, outside ? "it names a date outside the term" : own ? null : freeTextReason(afterYear(one.text).replace(new RegExp(DAY, "g"), " "), facts.names));
  }
  return changes;
}

/** An older document's wording against each approved release of its template: the differences from the nearest one. */
export function olderChanges(markdown: string, releases: readonly (readonly Section[])[], policy: WordingPolicy): WordingChange[] {
  return releases.map((sections) => against(markdown, sections, policy)).reduce((best, one) => (one.length < best.length ? one : best));
}

// ------------------------------------------------------------------- a signed PDF laid out by an older version

/**
 * Why an older folder's signed.pdf is not its own document with the signatures filled in, or null. An older version laid
 * pages out differently, so the file cannot be made again here; but its document.pdf came from that same version, and
 * the signed one says the same, character for character, with each role's own name and date where its fields were.
 */
export function signedTextProblem(signed: Buffer, unsigned: Buffer, markdown: string, fill: Fill): string | null {
  const wanted = streamOf(pagesOf(unsigned), fill);
  const found = streamOf(pagesOf(signed));
  const end = found.text.lastIndexOf("Certificateofsigning");
  if (wanted.text === "" || end < 0) return "its text or its certificate of signing cannot be read";
  return textDifference({ text: found.text.slice(0, end), pages: found.pages }, wanted, headersOf(markdown));
}
