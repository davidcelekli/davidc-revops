import { createHash } from "node:crypto";
import { HELVETICA, HELVETICA_BOLD } from "./afm.ts";
import type { Block, Inline } from "./markdown.ts";
import { isTotalRow, parseDocument, plain } from "./markdown.ts";
import type { FieldFill } from "./html.ts";

/**
 * A small PDF writer for the compiled document: A4 pages, the standard fonts Helvetica, Helvetica-Bold and
 * Helvetica-Oblique in WinAnsiEncoding (a character they cannot draw becomes "?" and is counted), text wrapped by the
 * fonts' AFM widths, columns as wide as what is in them (smaller type before a broken amount, email or label), a letterhead, headings, tables with a header row repeated on each page, banded rows and totals,
 * signature blocks, page breaks and page numbers. Text is written as hex strings, so no character can close a string
 * or start an operator. Deterministic: no clock, no random ID; the same input gives the same bytes.
 */

export const PAGE = { width: 595.28, height: 841.89, margin: 56 };
type RGB = readonly [number, number, number];
const INK: RGB = [0.09, 0.09, 0.11];
const MUTED: RGB = [0.365, 0.376, 0.44];
const LINE: RGB = [0.75, 0.75, 0.8];
const ACCENT: RGB = [0.263, 0.22, 0.792];
const TINT: RGB = [0.933, 0.941, 0.984];
const ZEBRA: RGB = [0.969, 0.973, 0.988];
const WHITE: RGB = [1, 1, 1];

type Face = "R" | "B" | "I";
const FONT_NAME: Record<Face, string> = { R: "Helvetica", B: "Helvetica-Bold", I: "Helvetica-Oblique" };

// ------------------------------------------------------------------- encoding

const WIN_HIGH: Record<number, number> = {
  0x20ac: 0x80, 0x201a: 0x82, 0x0192: 0x83, 0x201e: 0x84, 0x2026: 0x85, 0x2020: 0x86, 0x2021: 0x87, 0x02c6: 0x88, 0x2030: 0x89,
  0x0160: 0x8a, 0x2039: 0x8b, 0x0152: 0x8c, 0x017d: 0x8e, 0x2018: 0x91, 0x2019: 0x92, 0x201c: 0x93, 0x201d: 0x94, 0x2022: 0x95,
  0x2013: 0x96, 0x2014: 0x97, 0x02dc: 0x98, 0x2122: 0x99, 0x0161: 0x9a, 0x203a: 0x9b, 0x0153: 0x9c, 0x017e: 0x9e, 0x0178: 0x9f,
};

/** A character's WinAnsi code, or null when the standard fonts cannot draw it. */
export function winAnsi(char: string): number | null {
  const code = char.codePointAt(0)!;
  if (code >= 0x20 && code <= 0x7e) return code;
  if (code >= 0xa0 && code <= 0xff) return code === 0xad ? 0x2d : code;
  return WIN_HIGH[code] ?? null;
}

const WIN_CHAR = new Map(Object.entries(WIN_HIGH).map(([code, byte]) => [byte, String.fromCodePoint(Number(code))]));
/** The character a WinAnsi byte draws: the same table read the other way. */
export const winAnsiChar = (byte: number): string => WIN_CHAR.get(byte) ?? String.fromCodePoint(byte);

/** Text the fonts can draw: control characters become spaces, anything else outside WinAnsi becomes "?" and is noted. */
export function drawable(text: string, replaced: Set<string>): string {
  let out = "";
  for (const char of text.normalize("NFC").replace(/[\u0000-\u001f\u007f\u2028\u2029]/g, " ")) {
    if (winAnsi(char) === null) {
      replaced.add(char);
      out += "?";
    } else out += char;
  }
  return out;
}

export function textWidth(text: string, face: Face, size: number): number {
  const table = face === "B" ? HELVETICA_BOLD : HELVETICA;
  let units = 0;
  for (const char of text) {
    const code = winAnsi(char) ?? 63;
    units += table[code - 32] || table[63 - 32]!;
  }
  return (units * size) / 1000;
}

const hex = (text: string) => {
  let out = "";
  for (const char of text) out += (winAnsi(char) ?? 63).toString(16).padStart(2, "0");
  return `<${out}>`;
};
const n = (value: number) => (Math.round(value * 100) / 100).toString();
const rgb = (color: RGB) => color.map(n).join(" ");

// ------------------------------------------------------------------- layout

interface Run { kind: "text"; text: string; face: Face; size: number; color: RGB }
interface Blank { kind: "blank"; width: number; label: string }
type Piece = Run | Blank;

const pieceWidth = (piece: Piece) => (piece.kind === "blank" ? piece.width : textWidth(piece.text, piece.face, piece.size));
const pieceHeight = (piece: Piece) => (piece.kind === "blank" ? 22 : piece.size * 1.4);

/** A word, with the spaces after it. An amount and its currency code ("1,250 KRW") are one word: neither reads alone. */
const WORD = /(?:-?\d[\d.,]* [A-Z]{3}(?![A-Za-z0-9])|[^ ]+) *| +/g;
const wordsOf = (pieces: readonly Piece[]): Piece[] => pieces.flatMap((piece) => (piece.kind === "blank" ? [piece] : (piece.text.match(WORD) ?? []).map((word) => ({ ...piece, text: word }))));

/** Pieces as lines no wider than `max`, word by word; a word wider than a line is broken, after a - _ or / when it has one. */
function wrap(pieces: readonly Piece[], max: number): Piece[][] {
  const words = wordsOf(pieces);
  const lines: Piece[][] = [];
  let line: Piece[] = [];
  let used = 0;
  const ink = (piece: Piece) => (piece.kind === "text" ? textWidth(piece.text.trimEnd(), piece.face, piece.size) : piece.width);
  const push = (piece: Piece) => {
    if (used + ink(piece) > max && line.length > 0) {
      lines.push(line);
      line = [];
      used = 0;
      if (piece.kind === "text" && piece.text.trim() === "") return;
    }
    line.push(piece);
    used += pieceWidth(piece);
  };
  for (const word of words) {
    if (word.kind === "text" && ink(word) > max) {
      let chunk = "";
      for (const char of word.text) {
        if (textWidth((chunk + char).trimEnd(), word.face, word.size) > max && chunk !== "") {
          const soft = Math.max(chunk.lastIndexOf("-"), chunk.lastIndexOf("_"), chunk.lastIndexOf("/")) + 1;
          const cut = soft * 3 > chunk.length ? soft : chunk.length;
          push({ ...word, text: chunk.slice(0, cut) });
          chunk = chunk.slice(cut);
        }
        chunk += char;
      }
      if (chunk !== "") push({ ...word, text: chunk });
      continue;
    }
    push(word);
  }
  if (line.length > 0) lines.push(line);
  return lines;
}
const lineWidth = (line: readonly Piece[]) => {
  const last = line.at(-1);
  const trailing = last?.kind === "text" ? textWidth(last.text, last.face, last.size) - textWidth(last.text.trimEnd(), last.face, last.size) : 0;
  return line.reduce((sum, piece) => sum + pieceWidth(piece), 0) - trailing;
};
const lineHeight = (line: readonly Piece[], size: number) => Math.max(size * 1.4, ...line.map(pieceHeight));

class Layout {
  readonly pages: string[][] = [];
  ops: string[] = [];
  y = 0;
  readonly replaced: Set<string>;
  constructor(replaced: Set<string>) {
    this.replaced = replaced;
    this.newPage();
  }
  newPage(): void {
    this.ops = [];
    this.pages.push(this.ops);
    this.y = PAGE.height - PAGE.margin;
  }
  room(height: number): boolean {
    if (this.y - height < PAGE.margin + 24) {
      this.newPage();
      return true;
    }
    return false;
  }
  rect(x: number, y: number, width: number, height: number, fill: RGB | null, stroke: RGB | null, lineWidthValue = 0.5): void {
    if (fill !== null) this.ops.push(`${rgb(fill)} rg ${n(x)} ${n(y)} ${n(width)} ${n(height)} re f`);
    if (stroke !== null) this.ops.push(`${rgb(stroke)} RG ${n(lineWidthValue)} w ${n(x)} ${n(y)} ${n(width)} ${n(height)} re S`);
  }
  rule(x1: number, y1: number, x2: number, y2: number, color: RGB, widthValue: number): void {
    this.ops.push(`${rgb(color)} RG ${n(widthValue)} w ${n(x1)} ${n(y1)} m ${n(x2)} ${n(y2)} l S`);
  }
  text(x: number, baseline: number, text: string, face: Face, size: number, color: RGB): void {
    const shown = drawable(text, this.replaced);
    if (shown === "") return;
    this.ops.push(`BT /${face === "R" ? "F1" : face === "B" ? "F2" : "F3"} ${n(size)} Tf ${rgb(color)} rg ${n(x)} ${n(baseline)} Td ${hex(shown)} Tj ET`);
  }
  /** One laid-out line of pieces, left edge x, its top at `top`. */
  drawLine(line: readonly Piece[], x: number, top: number, size: number): void {
    const height = lineHeight(line, size);
    const baseline = top - height + size * 0.35;
    let at = x;
    for (const piece of line) {
      if (piece.kind === "blank") {
        this.rule(at, top - height + 8, at + piece.width - 6, top - height + 8, INK, 0.6);
        this.text(at, top - height + 1, piece.label, "R", 6.5, MUTED);
      } else this.text(at, baseline, piece.text, piece.face, piece.size, piece.color);
      at += pieceWidth(piece);
    }
  }
  /** A wrapped paragraph across the page width (less `indent`), moving to new pages as it needs. */
  /** Room left above the footer. */
  get left(): number {
    return this.y - (PAGE.margin + 24);
  }
  paragraph(pieces: readonly Piece[], size: number, indent = 0, align: "left" | "center" = "left", width?: number): void {
    const max = width ?? PAGE.width - PAGE.margin * 2 - indent;
    for (const line of wrap(pieces, max)) {
      const height = lineHeight(line, size);
      this.room(height);
      const offset = align === "center" ? Math.max(0, (max - lineWidth(line)) / 2) : 0;
      this.drawLine(line, PAGE.margin + indent + offset, this.y, size);
      this.y -= height;
    }
  }
}

const toPieces = (items: readonly Inline[], size: number, fill: FieldFill, color: RGB = INK, forceBold = false): Piece[] =>
  items.map((item): Piece => {
    if (item.kind === "text") return { kind: "text", text: item.text, face: item.bold || forceBold ? "B" : "R", size, color };
    const value = fill(item.field, item.role);
    if (value === null) return { kind: "blank", width: item.field === "signature" ? 150 : 90, label: `${item.field} (${item.role})` };
    return item.field === "signature" ? { kind: "text", text: value, face: "I", size: size + 3, color: INK } : { kind: "text", text: value, face: "R", size, color: INK };
  });

// ------------------------------------------------------------------- tables

const SIZE = 9;
/** Type sizes a table is tried at, largest first: an amount, an email or a label is set smaller before it is broken. */
const SIZES = [9, 8.5, 8, 7.5, 7] as const;
const PAD = 4;
/**
 * Left and right padding. Two cells side by side stay more than 1.5 × the type size apart, which is where a program that
 * reads the page by position starts a new column; closer than that, a label and its value read as one phrase.
 */
const PAD_X = 7;
const MIN_COLUMN = 32;
/** A cell this short (a name, a title, a date range) is kept on one line while the table can be set at a readable size. */
const SHORT_CELL = 40;
/**
 * What gives way, in order, when a table does not fit: first short cells wrap, then longer text and product codes are
 * set in narrower columns. `text` is the narrowest column for text of several words, `code` for a code in a price table.
 */
interface Fit { whole: boolean; text: number; code: number; sizes: readonly number[] }
const FITS: readonly Fit[] = [
  { whole: true, text: 110, code: 80, sizes: [9, 8.5, 8] },
  { whole: false, text: 110, code: 80, sizes: SIZES },
  { whole: false, text: 75, code: 60, sizes: SIZES },
  { whole: false, text: 0, code: 45, sizes: [7] },
];

type Cells = readonly Piece[][];
interface TableShape { columns: number; block: string | null; aligns: readonly ("left" | "right")[] }

/**
 * Column widths for rows set in one type size, or null when they do not fit the page at it. No label, amount, email or
 * other single word is broken (a long product code is, at a hyphen); with `whole`, no short cell is wrapped either. What is left over goes to the text.
 */
function columnWidths(rows: readonly Cells[], shape: TableShape, fit: Fit): number[] | null {
  const { columns, block, aligns } = shape;
  const total = PAGE.width - PAGE.margin * 2;
  const text = (cell: readonly Piece[]) => cell.reduce((sum, piece) => sum + (piece.kind === "text" ? piece.text.length : 0), 0);
  const label = (index: number) => (block === "details" || block === "signatures") && index % 2 === 0;
  const natural: number[] = [];
  const least: number[] = [];
  for (let index = 0; index < columns; index += 1) {
    const cells = rows.map((row) => row[index] ?? []);
    const word = Math.max(0, ...cells.flatMap((cell) => wordsOf(cell).map((piece) => lineWidth([piece]))));
    const full = Math.max(0, ...cells.map(lineWidth));
    const short = Math.max(0, ...cells.filter((cell) => text(cell) <= SHORT_CELL).map(lineWidth));
    const prose = Math.max(0, ...cells.filter((cell) => wordsOf(cell).length > 1).map((cell) => Math.min(fit.text, lineWidth(cell))));
    const least_ = aligns[index] === "right" ? full : label(index) || fit.whole ? Math.max(word, short, prose)
      // A product code may be a sentence joined by hyphens: it can wrap at one, in a price table whose amounts cannot.
      : block === "pricing" ? Math.max(Math.min(word, fit.code), prose) : word;
    natural.push(Math.max(MIN_COLUMN, full + PAD_X * 2));
    least.push(Math.max(MIN_COLUMN, least_ + PAD_X * 2));
  }
  const sum = (values: readonly number[]) => values.reduce((a, b) => a + b, 0);
  if (sum(least) > total) return null;
  if (block === "signatures") {
    // The parties' halves match: one width for the labels, one for what is signed.
    const labels = Math.max(...least.filter((_, index) => index % 2 === 0));
    const values = total / (columns / 2) - labels;
    return least.some((width, index) => index % 2 === 1 && width > values) ? least.map((width) => (width / sum(least)) * total) : least.map((_, index) => (index % 2 === 0 ? labels : values));
  }
  // Wanted: each column on one line, though a paragraph asks for no more than a wide column, so it does not starve the rest.
  const wanted = natural.map((width, index) => Math.max(least[index]!, Math.min(240, width)));
  const spare = total - sum(wanted);
  if (spare < 0) {
    const over = wanted.map((width, index) => width - least[index]!);
    const room = total - sum(least);
    return least.map((width, index) => width + (over[index]! / sum(over)) * room);
  }
  if (block === "details" && columns > 1) return wanted.map((width, index) => (label(index) ? width : width + spare / Math.floor(columns / 2)));
  if (block === "pricing" && aligns.some((one) => one !== "right")) {
    const widest = wanted.reduce((best, width, index) => (aligns[index] !== "right" && (best < 0 || width > wanted[best]!) ? index : best), -1);
    return wanted.map((width, index) => (index === widest ? width + spare : width));
  }
  return wanted.map((width) => (width / sum(wanted)) * total);
}

/** The largest type size a table fits at, its column widths, and whether every short cell keeps to one line. */
function fitTable(cellsAt: (size: number) => readonly Cells[], shape: TableShape): { size: number; widths: number[]; whole: boolean } {
  for (const fit of FITS) {
    for (const size of fit.sizes) {
      const widths = columnWidths(cellsAt(size), shape, fit);
      if (widths !== null) return { size, widths, whole: fit.whole };
    }
  }
  // Something in it is wider than any column can be: what fits keeps its width, and the rest share what is left and break.
  const size = shape.block === "pricing" ? SIZES.at(-1)! : SIZE;
  const rows = cellsAt(size);
  const total = PAGE.width - PAGE.margin * 2;
  const needs = Array.from({ length: shape.columns }, (_, index) => Math.max(MIN_COLUMN, PAD_X * 2 + Math.max(0, ...rows.flatMap((row) => wordsOf(row[index] ?? []).map((piece) => lineWidth([piece]))))));
  const widths = needs.map(() => 0);
  let open = needs.map((_, index) => index);
  let left = total;
  for (;;) {
    const share = left / open.length;
    const small = open.filter((index) => needs[index]! <= share);
    if (small.length === 0 || small.length === open.length) {
      for (const index of open) widths[index] = share;
      return { size, widths, whole: false };
    }
    for (const index of small) {
      widths[index] = needs[index]!;
      left -= needs[index]!;
    }
    open = open.filter((index) => !small.includes(index));
  }
}

type RowKind = "head" | "body" | "total" | "net";

type Table = Extract<Block, { type: "table" }>;
const columnsOf = (block: Table) => Math.max(block.header?.length ?? 0, ...block.rows.map((row) => row.length));
const kindOf = (block: Table, row: readonly Inline[][]): RowKind =>
  (block.block === "pricing" && isTotalRow(row) ? ((row.at(-1) ?? []).some((one) => one.kind === "text" && one.bold) ? "net" : "total") : "body");

/** A table's cells at one type size: its header row (when it has one) and its body. */
function cellsOf(block: Table, fill: FieldFill, size: number): { head: Piece[][] | null; body: Piece[][][] } {
  const columns = columnsOf(block);
  const head = block.header === null ? null : block.header.map((cell) => toPieces(cell, size, fill, block.block === "pricing" ? WHITE : INK, true));
  const body = block.rows.map((row) => Array.from({ length: columns }, (_, index) => {
    const muted = (kindOf(block, row) === "total" && index === columns - 2) || (block.block === "signatures" && index % 2 === 0);
    return toPieces(row[index] ?? [], size, fill, muted ? MUTED : INK, block.block === "details" && index % 2 === 0);
  }));
  return { head, body };
}

/** `alike`: the tables whose columns line up with this one's (the price table of every year), this one included. */
function drawTable(layout: Layout, block: Table, fill: FieldFill, alike: readonly Table[]): void {
  const columns = columnsOf(block);
  if (columns === 0) return;
  const pricing = block.block === "pricing";
  const details = block.block === "details";
  const signatures = block.block === "signatures";
  const { size: SIZE, widths, whole } = fitTable((size) => alike.flatMap((one) => {
    const { head, body } = cellsOf(one, fill, size);
    // A party's name heads its half of a signature block, across both columns.
    return head === null || signatures ? body : [head, ...body];
  }), { columns, block: block.block, aligns: block.aligns });
  // Two label and value pairs a row, and a long name or email squeezes the other: one pair a row gives each the page.
  if (details && columns === 4 && !whole) {
    const rows = block.rows.flatMap((row) => [row.slice(0, 2), row.slice(2, 4)]).filter((pair) => pair.some((cell) => plain(cell).trim() !== ""));
    const one: Table = { ...block, header: null, rows };
    if (block.header === null && rows.length > 0) return drawTable(layout, one, fill, [one]);
  }
  const { head: cells, body } = cellsOf(block, fill, SIZE);
  const kinds: RowKind[] = block.rows.map((row) => kindOf(block, row));
  const paired = signatures && cells !== null && columns % 2 === 0;
  const head = paired ? cells.filter((_, index) => index % 2 === 0) : cells;
  const headWidths = paired ? widths.filter((_, index) => index % 2 === 0).map((width, index) => width + widths[index * 2 + 1]!) : widths;
  const minHeight = signatures ? 26 : 0;
  const laidOut = (cells: readonly Piece[][], across: readonly number[] = widths) => cells.map((pieces, index) => wrap(pieces, across[index]! - PAD_X * 2 + 0.01));
  const heightOf = (laid: Piece[][][]) => Math.max(minHeight, SIZE * 1.4 + PAD * 2, ...laid.map((lines) => lines.reduce((sum, line) => sum + lineHeight(line, SIZE), 0) + PAD * 2));

  const drawLaid = (laid: Piece[][][], kind: RowKind, stripe: boolean) => {
    const height = heightOf(laid);
    const top = layout.y;
    let x = PAGE.margin;
    laid.forEach((lines, index) => {
      const width = (kind === "head" ? headWidths : widths)[index]!;
      const lastTwo = index >= columns - 2;
      const fillColor = kind === "head" ? (pricing ? ACCENT : TINT)
        : kind === "net" && lastTwo ? TINT
        : kind === "body" && details && index % 2 === 0 ? TINT
        : kind === "body" && pricing && stripe ? ZEBRA : null;
      const bordered = !((kind === "total" || kind === "net") && !lastTwo);
      layout.rect(x, top - height, width, height, fillColor, bordered ? (kind === "head" && pricing ? ACCENT : LINE) : null);
      const right = block.aligns[index] === "right" || ((kind === "total" || kind === "net") && lastTwo);
      const content = lines.reduce((sum, line) => sum + lineHeight(line, SIZE), 0);
      let y = top - PAD - (signatures ? Math.max(0, (height - PAD * 2 - content) / 2) : 0);
      for (const line of lines) {
        const offset = right ? Math.max(0, width - PAD_X * 2 - lineWidth(line)) : 0;
        layout.drawLine(line, x + PAD_X + offset, y, SIZE);
        y -= lineHeight(line, SIZE);
      }
      x += width;
    });
    layout.y = top - height;
  };
  const drawRow = (cells: readonly Piece[][], kind: RowKind, stripe: boolean) => drawLaid(laidOut(cells, kind === "head" ? headWidths : widths), kind, stripe);
  const headHeight = head === null ? 0 : heightOf(laidOut(head, headWidths));
  const newPageWithHead = () => {
    layout.newPage();
    if (head !== null) drawRow(head, "head", false);
  };
  /** A row taller than a page: its cells' lines split across pages, the header row repeated on each. */
  const drawSplit = (laid: Piece[][][], kind: RowKind, stripe: boolean) => {
    let rest = laid;
    while (rest.some((lines) => lines.length > 0)) {
      const room = layout.left - PAD * 2;
      const slice = rest.map((lines) => {
        const taken: Piece[][] = [];
        let used = 0;
        for (const line of lines) {
          if (used + lineHeight(line, SIZE) > room) break;
          taken.push(line);
          used += lineHeight(line, SIZE);
        }
        return taken;
      });
      if (slice.every((lines) => lines.length === 0)) {
        newPageWithHead();
        continue;
      }
      drawLaid(slice, kind, stripe);
      rest = rest.map((lines, index) => lines.slice(slice[index]!.length));
      if (rest.some((lines) => lines.length > 0)) newPageWithHead();
    }
  };

  const usable = PAGE.height - PAGE.margin * 2 - 24 - headHeight;
  // A signature table is kept whole on one page when it fits on one.
  if (signatures) {
    const whole = headHeight + body.reduce((sum, row) => sum + heightOf(laidOut(row)), 0);
    if (whole <= usable) layout.room(whole);
  }
  if (head !== null) {
    layout.room(headHeight + Math.min(usable - headHeight, heightOf(laidOut(body[0] ?? []))));
    drawRow(head, "head", false);
  }
  let stripe = false;
  body.forEach((row, at) => {
    const laid = laidOut(row);
    const height = heightOf(laid);
    if (height > usable) {
      if (layout.left < SIZE * 1.4 * 3 + PAD * 2) newPageWithHead();
      drawSplit(laid, kinds[at] ?? "body", stripe);
      stripe = !stripe;
      return;
    }
    // The last line of a pricing table keeps its totals with it.
    const tail = kinds[at] === "body" && kinds.slice(at + 1).length > 0 && kinds.slice(at + 1).every((kind) => kind !== "body")
      ? body.slice(at + 1).reduce((sum, next) => sum + heightOf(laidOut(next)), 0) : 0;
    const totalsOnly = kinds[at] !== "body" && at > 0;
    const need = height + (totalsOnly ? 0 : tail);
    const moved = layout.room(need <= usable ? need : height);
    if (moved && head !== null) drawRow(head, "head", false);
    drawLaid(laid, kinds[at] ?? "body", stripe);
    stripe = !stripe;
  });
  layout.y -= 10;
}

// ------------------------------------------------------------------- the document

export interface PdfOptions {
  title: string;
  /** Fixed creation date (ISO), from the quote or --now; never the clock. */
  date: string;
  /** Footer text on every page, left of the page number. */
  footer?: string;
  fill?: FieldFill;
}

/** The compiled Markdown as PDF bytes, with the characters that had to be replaced. */
export function renderPdf(markdown: string, options: PdfOptions): { bytes: Buffer; replaced: string[]; pages: number } {
  const replaced = new Set<string>();
  const layout = new Layout(replaced);
  const fill = options.fill ?? (() => null);
  const width = PAGE.width - PAGE.margin * 2;
  const blocks = parseDocument(markdown);
  /** About how tall the start of a block is: what a heading (or a table's period line) must keep on its page. */
  const startOf = (block: Block | undefined): number => {
    if (block === undefined) return 0;
    if (block.type === "paragraph") {
      // The line over the signatures stays with them, so a heading, its line and what is signed share a page.
      const next = blocks[blocks.indexOf(block) + 1];
      if (next?.type !== "table" || next.block !== "signatures") return 10 * 1.4 * 2;
      return wrap(toPieces(block.text, 10, fill), width).reduce((sum, line) => sum + lineHeight(line, 10), 6) + startOf(next);
    }
    if (block.type === "table") {
      if (block.block === "signatures") {
        // Its real height, from drawing it where nothing is kept.
        const trial = new Layout(new Set());
        const top = trial.y;
        drawTable(trial, block, fill, [block]);
        return Math.min(PAGE.height - PAGE.margin * 2 - 120, trial.pages.length > 1 ? PAGE.height : top - trial.y);
      }
      return (SIZE * 1.4 + PAD * 2) * 3;
    }
    if (block.type === "heading") return 40;
    return 0;
  };
  blocks.forEach((block, index) => {
    const following = blocks[index + 1];
    switch (block.type) {
      case "header": {
        layout.room(60);
        const top = layout.y;
        // The reference sits top right, wrapped in a column of its own; the name and address lines keep to the left.
        let column = 0;
        if (block.reference !== null) {
          const pieces = toPieces(block.reference, 9, fill, MUTED);
          column = Math.min(width * 0.4, Math.max(...wrap(pieces, width * 0.4).map(lineWidth)));
          layout.y = top - 2;
          for (const line of wrap(pieces, width * 0.4)) {
            const height = lineHeight(line, 9);
            layout.drawLine(line, PAGE.margin + width - lineWidth(line), layout.y, 9);
            layout.y -= height;
          }
        }
        const below = layout.y;
        layout.y = top;
        const left = column === 0 ? width : width - column - 16;
        layout.paragraph(toPieces(block.name, 14, fill, INK, true), 14, 0, "left", left);
        for (const line of block.lines) layout.paragraph(toPieces(line, 9, fill, MUTED), 9, 0, "left", left);
        layout.y = Math.min(layout.y, below);
        layout.y -= 6;
        layout.rule(PAGE.margin, layout.y, PAGE.margin + width, layout.y, ACCENT, 1.5);
        layout.y -= 18;
        break;
      }
      case "heading":
        if (block.level === 1) {
          layout.room(40 + startOf(following));
          layout.y -= 6;
          layout.paragraph(toPieces(block.text, 18, fill, INK, true), 18, 0, "center");
          layout.y -= 12;
        } else {
          // A heading never ends a page: it goes with the start of what it heads.
          layout.room(36 + startOf(following));
          layout.y -= 8;
          layout.paragraph(toPieces(block.text, 12, fill, INK, true), 12);
          layout.rule(PAGE.margin, layout.y - 1, PAGE.margin + width, layout.y - 1, ACCENT, 0.6);
          layout.y -= 8;
        }
        break;
      case "paragraph":
        // A pricing table's period line ("Year 1") stays with its table.
        if (block.block === "pricing" && following?.type === "table") layout.room(10 * 1.4 + startOf(following));
        else if (following?.type === "table" && following.block === "signatures") layout.room(startOf(block));
        layout.paragraph(toPieces(block.text, 10, fill), 10);
        layout.y -= 6;
        break;
      case "table":
        drawTable(layout, block, fill, block.block === "pricing" ? blocks.filter((one): one is Table => one.type === "table" && one.block === "pricing" && columnsOf(one) === columnsOf(block) && one.aligns.join() === block.aligns.join()) : [block]);
        break;
      case "page_break":
        layout.newPage();
        break;
    }
  });
  const total = layout.pages.length;
  layout.pages.forEach((ops, index) => {
    const label = `Page ${index + 1} of ${total}`;
    const footer = options.footer ?? options.title;
    ops.push(`${rgb(LINE)} RG 0.5 w ${n(PAGE.margin)} 40 m ${n(PAGE.width - PAGE.margin)} 40 l S`);
    const shown = drawable(footer, replaced);
    const room = width - textWidth(label, "R", 7.5) - 12;
    let cut = shown;
    while (cut.length > 0 && textWidth(cut, "R", 7.5) > room) cut = cut.slice(0, -1);
    if (cut !== "") ops.push(`BT /F1 7.5 Tf ${rgb(MUTED)} rg ${n(PAGE.margin)} 28 Td ${hex(cut)} Tj ET`);
    ops.push(`BT /F1 7.5 Tf ${rgb(MUTED)} rg ${n(PAGE.width - PAGE.margin - textWidth(label, "R", 7.5))} 28 Td ${hex(label)} Tj ET`);
  });
  return { bytes: serialise(layout.pages, options), replaced: [...replaced], pages: total };
}

/** A PDF date from an ISO date or time: D:20261201000000Z. */
export function pdfDate(iso: string): string {
  const digits = iso.replace(/[^0-9]/g, "").padEnd(14, "0").slice(0, 14);
  return `D:${digits}Z`;
}

/** The PDF file: objects in a fixed order, an xref table with exact offsets, a trailer with an ID from the content. */
function serialise(pages: readonly string[][], options: PdfOptions): Buffer {
  const objects: string[] = [];
  const add = (body: string) => {
    objects.push(body);
    return objects.length;
  };
  const catalog = add("");
  const pagesId = add("");
  const fonts = (["R", "B", "I"] as const).map((face) => add(`<< /Type /Font /Subtype /Type1 /BaseFont /${FONT_NAME[face]} /Encoding /WinAnsiEncoding >>`));
  const title = `<feff${[...options.title.normalize("NFC")].map((char) => char.codePointAt(0)!).flatMap((code) => (code > 0xffff ? [0xd800 + ((code - 0x10000) >> 10), 0xdc00 + ((code - 0x10000) & 0x3ff)] : [code])).map((unit) => unit.toString(16).padStart(4, "0")).join("")}>`;
  const info = add(`<< /Title ${title} /Producer (revops-cpq) /Creator (revops-cpq) /CreationDate (${pdfDate(options.date)}) /ModDate (${pdfDate(options.date)}) >>`);
  const kids: number[] = [];
  for (const ops of pages) {
    const stream = ops.join("\n");
    const content = add(`<< /Length ${Buffer.byteLength(stream, "latin1")} >>\nstream\n${stream}\nendstream`);
    kids.push(add(`<< /Type /Page /Parent ${pagesId} 0 R /MediaBox [0 0 ${n(PAGE.width)} ${n(PAGE.height)}] /Resources << /Font << /F1 ${fonts[0]} 0 R /F2 ${fonts[1]} 0 R /F3 ${fonts[2]} 0 R >> /ProcSet [/PDF /Text] >> /Contents ${content} 0 R >>`));
  }
  objects[catalog - 1] = `<< /Type /Catalog /Pages ${pagesId} 0 R >>`;
  objects[pagesId - 1] = `<< /Type /Pages /Kids [${kids.map((kid) => `${kid} 0 R`).join(" ")}] /Count ${kids.length} >>`;
  let out = "%PDF-1.4\n%\xe2\xe3\xcf\xd3\n";
  const offsets: number[] = [];
  objects.forEach((body, index) => {
    offsets.push(Buffer.byteLength(out, "latin1"));
    out += `${index + 1} 0 obj\n${body}\nendobj\n`;
  });
  const xref = Buffer.byteLength(out, "latin1");
  out += `xref\n0 ${objects.length + 1}\n0000000000 65535 f \n${offsets.map((offset) => `${offset.toString().padStart(10, "0")} 00000 n \n`).join("")}`;
  const id = createHash("sha256").update(out, "latin1").digest("hex").slice(0, 32);
  out += `trailer\n<< /Size ${objects.length + 1} /Root ${catalog} 0 R /Info ${info} 0 R /ID [<${id}> <${id}>] >>\nstartxref\n${xref}\n%%EOF\n`;
  return Buffer.from(out, "latin1");
}
