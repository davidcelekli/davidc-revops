import { PAGE_BREAK, REFERENCE_MARK } from "./sections.ts";

/**
 * The compiled document read back into blocks, once, for both the HTML and the PDF. The Markdown is this skill's own
 * subset: `#`/`##` headings, paragraphs with **bold**, pipe tables, named blocks (`:::header`, `:::details`,
 * `:::pricing`, `:::signatures` closed by `:::`), the page break line, backslash escapes, and the fields
 * [[signature:<role>]] and [[date:<role>]]. Nothing in it is raw HTML: every renderer escapes all text.
 */

export type Inline = { kind: "text"; text: string; bold: boolean } | { kind: "field"; field: "signature" | "date"; role: string };
export type BlockName = "details" | "pricing" | "signatures" | null;
export type Block =
  | { type: "header"; name: Inline[]; lines: Inline[][]; reference: Inline[] | null }
  | { type: "heading"; level: 1 | 2; text: Inline[] }
  | { type: "paragraph"; text: Inline[]; block: BlockName }
  | { type: "table"; block: BlockName; header: Inline[][] | null; aligns: ("left" | "right")[]; rows: Inline[][][] }
  | { type: "page_break" };

const FIELD = /^\[\[(signature|date):([a-z][a-z0-9_]{0,40})\]\]/;
const PUNCTUATION = /[!-/:-@[-`{-~]/;

/** One line of inline text: escapes, **bold** and fields. */
export function parseInline(source: string): Inline[] {
  const out: Inline[] = [];
  let bold = false;
  let buffer = "";
  const flush = () => {
    if (buffer !== "") out.push({ kind: "text", text: buffer, bold });
    buffer = "";
  };
  for (let at = 0; at < source.length; at += 1) {
    const char = source[at]!;
    if (char === "\\" && at + 1 < source.length && PUNCTUATION.test(source[at + 1]!)) {
      buffer += source[at + 1];
      at += 1;
      continue;
    }
    if (char === "*" && source[at + 1] === "*") {
      flush();
      bold = !bold;
      at += 1;
      continue;
    }
    if (char === "[") {
      const match = FIELD.exec(source.slice(at));
      if (match !== null) {
        flush();
        out.push({ kind: "field", field: match[1] as "signature" | "date", role: match[2]! });
        at += match[0].length - 1;
        continue;
      }
    }
    buffer += char;
  }
  flush();
  return out;
}

/** A table row's cells, split on pipes that are not escaped. */
function cells(line: string): string[] {
  const inner = line.trim().replace(/^\|/, "").replace(/(?<!\\)\|$/, "");
  const out: string[] = [];
  let current = "";
  for (let at = 0; at < inner.length; at += 1) {
    const char = inner[at]!;
    if (char === "\\" && at + 1 < inner.length) {
      current += char + inner[at + 1];
      at += 1;
      continue;
    }
    if (char === "|") {
      out.push(current.trim());
      current = "";
      continue;
    }
    current += char;
  }
  out.push(current.trim());
  return out;
}
const isSeparator = (line: string) => /^\|(\s*:?-{3,}:?\s*\|)+\s*$/.test(line.trim());

export function parseDocument(markdown: string): Block[] {
  const lines = markdown.replace(/\r\n/g, "\n").split("\n");
  const blocks: Block[] = [];
  let block: string | null = null;
  let header: Extract<Block, { type: "header" }> | null = null;
  let at = 0;
  const named = (): BlockName => (block === "details" || block === "pricing" || block === "signatures" ? block : null);
  while (at < lines.length) {
    const line = lines[at]!;
    const trimmed = line.trim();
    if (trimmed === "") {
      at += 1;
      continue;
    }
    const open = /^:::([a-z]+)$/.exec(trimmed);
    if (block === null && open !== null) {
      block = open[1]!;
      if (block === "header") header = { type: "header", name: [], lines: [], reference: null };
      at += 1;
      continue;
    }
    if (block !== null && trimmed === ":::") {
      if (header !== null) blocks.push(header);
      header = null;
      block = null;
      at += 1;
      continue;
    }
    if (header !== null) {
      if (trimmed.startsWith(REFERENCE_MARK)) header.reference = [{ kind: "text", text: "Reference: ", bold: false }, ...parseInline(trimmed.slice(REFERENCE_MARK.length))];
      else if (header.name.length === 0) header.name = parseInline(trimmed).map((one) => (one.kind === "text" ? { ...one, bold: false } : one));
      else header.lines.push(parseInline(trimmed));
      at += 1;
      continue;
    }
    if (trimmed === PAGE_BREAK) {
      blocks.push({ type: "page_break" });
      at += 1;
      continue;
    }
    const headingMatch = /^(#{1,2}) (.*)$/.exec(trimmed);
    if (headingMatch !== null) {
      blocks.push({ type: "heading", level: headingMatch[1]!.length as 1 | 2, text: parseInline(headingMatch[2]!) });
      at += 1;
      continue;
    }
    if (trimmed.startsWith("|")) {
      const rows: string[] = [];
      while (at < lines.length && lines[at]!.trim().startsWith("|")) {
        rows.push(lines[at]!.trim());
        at += 1;
      }
      const hasHeader = rows.length > 1 && isSeparator(rows[1]!);
      const aligns = hasHeader ? cells(rows[1]!).map((one) => (one.endsWith(":") ? "right" as const : "left" as const)) : [];
      const body = (hasHeader ? rows.slice(2) : rows).map((one) => cells(one).map(parseInline));
      blocks.push({ type: "table", block: named(), header: hasHeader ? cells(rows[0]!).map(parseInline) : null, aligns, rows: body });
      continue;
    }
    // A paragraph always takes its first line, so a stray marker (an unmatched ":::") can never stall the reader.
    const paragraph: string[] = [trimmed];
    at += 1;
    while (at < lines.length) {
      const next = lines[at]!.trim();
      if (next === "" || next.startsWith("|") || next.startsWith(":::") || /^#{1,2} /.test(next) || next === PAGE_BREAK) break;
      paragraph.push(next);
      at += 1;
    }
    blocks.push({ type: "paragraph", text: parseInline(paragraph.join(" ")), block: named() });
  }
  return blocks;
}

/** Plain text of inline items; a field reads as what fills it, or a blank to sign on. */
export function plain(items: readonly Inline[], fill: (field: "signature" | "date", role: string) => string | null = () => null): string {
  return items.map((one) => (one.kind === "text" ? one.text : fill(one.field, one.role) ?? "")).join("");
}

/** Is a pricing table's row a totals row (only the last two cells hold text)? */
export const isTotalRow = (row: readonly Inline[][]): boolean => row.length >= 2 && row.slice(0, -2).every((one) => plain(one).trim() === "") && plain(row.at(-2) ?? []).trim() !== "";
