/**
 * Layout: text items with positions -> lines in reading order -> blocks (headings, paragraphs, tables) -> one
 * canonical text per page with every line, cell and block span pointing into it. Pure.
 *
 * Steps per page: cluster items into rows by baseline; split rows into segments at wide gaps; look for a
 * column gutter (a vertical strip in the middle of the page no segment crosses, with wide text on both sides,
 * so narrow table cells are not mistaken for columns); read left column then right column between full-width
 * rows; drop lines repeated at the same place on most pages (running headers and footers); then classify
 * headings by size, weight and numbering, and group aligned multi-cell rows into tables.
 */
import type { Block, Cell, Line, Page, PrintedToc, Removed, Suspicious } from "./model.ts";
import type { RawItem, RawPage } from "./pdf_read.ts";
import { detectPrintedToc } from "./toc.ts";

export interface Seg {
  text: string;
  x0: number;
  x1: number;
  size: number;
  bold: boolean;
  /** PDF only: the text items the piece was joined from, to split it again where a table's column starts. */
  items?: RawItem[];
}

export interface ProtoLine {
  segs: Seg[];
  y: number;
  size: number;
  bold: boolean;
  column: number;
  /** Markdown heading level when the source marks it. */
  headingHint?: number;
  /** Text formats: the line as written (cells still split for tables). */
  raw?: string;
  /** Part of a confirmed printed table of contents: planned as plain text, never a heading or a table. */
  toc?: boolean;
  /** Spans to resolve into page offsets (Word insertions): cell -1 for the whole line, else a cell index. */
  marks?: { cell: number; ref: number; start: number; end: number }[];
}

export interface ProtoPage {
  n: number;
  width: number;
  height: number;
  lines: ProtoLine[];
  columns: number;
  status: "ok" | "not_assessed";
  reason?: string;
}

const median = (values: number[]): number => {
  if (values.length === 0) return 0;
  const sorted = [...values].sort((a, b) => a - b);
  const mid = Math.floor(sorted.length / 2);
  return sorted.length % 2 === 1 ? (sorted[mid] ?? 0) : ((sorted[mid - 1] ?? 0) + (sorted[mid] ?? 0)) / 2;
};

function joinItems(items: RawItem[]): Seg {
  let text = "";
  let end = Number.NEGATIVE_INFINITY;
  let size = 0;
  let chars = 0;
  let boldChars = 0;
  for (const item of items) {
    const gap = item.x - end;
    if (text !== "" && gap > 0.2 * item.size && !/\s$/.test(text) && !/^\s/.test(item.s)) text += " ";
    text += item.s;
    end = Math.max(end, item.x + item.w);
    const n = item.s.trim().length;
    chars += n;
    size += item.size * n;
    if (item.bold) boldChars += n;
  }
  const first = items[0] as RawItem;
  return {
    text: text.replace(/\s+/g, " ").trim(),
    x0: first.x,
    x1: end,
    size: chars > 0 ? Math.round((size / chars) * 100) / 100 : first.size,
    bold: chars > 0 && boldChars === chars,
    ...(items.length > 1 ? { items } : {}),
  };
}

/** Rows of items sharing a baseline, top to bottom, each split into segments at wide gaps. */
export function rowsOf(items: RawItem[]): { y: number; segs: Seg[] }[] {
  const sorted = [...items].sort((a, b) => b.y - a.y || a.x - b.x);
  const rows: { y: number; size: number; items: RawItem[] }[] = [];
  for (const item of sorted) {
    const row = rows[rows.length - 1];
    if (row !== undefined && Math.abs(row.y - item.y) <= Math.max(1.5, 0.35 * Math.min(row.size, item.size))) {
      row.items.push(item);
      row.size = Math.max(row.size, item.size);
    } else rows.push({ y: item.y, size: item.size, items: [item] });
  }
  return rows.map((row) => {
    const byX = [...row.items].sort((a, b) => a.x - b.x);
    const segs: Seg[] = [];
    let current: RawItem[] = [];
    let end = Number.NEGATIVE_INFINITY;
    for (const item of byX) {
      const gap = item.x - end;
      if (current.length > 0 && gap > Math.max(1.5 * item.size, 9)) {
        segs.push(joinItems(current));
        current = [];
      }
      current.push(item);
      end = Math.max(end, item.x + item.w);
    }
    if (current.length > 0) segs.push(joinItems(current));
    return { y: row.y, segs: segs.filter((s) => s.text !== "") };
  }).filter((row) => row.segs.length > 0);
}

/**
 * Two cells set close together ("Registered address" right beside "87 High Street") read as one piece. It is split
 * where one of its items, after more than a word space, starts at the place a piece of two nearby rows starts.
 */
export function splitAtColumns(lines: ProtoLine[]): void {
  const before = lines.map((l) => l.segs);
  lines.forEach((line, k) => {
    if (!line.segs.some((s) => s.items !== undefined)) return;
    const near = before.slice(Math.max(0, k - 8), k + 9).filter((segs) => segs !== before[k] && segs.length >= 2);
    const opens = (s: Seg, x: number): boolean => Math.abs(s.x0 - x) <= 1 || (s.items ?? []).some((item, i, all) => i > 0 && Math.abs(item.x - x) <= 1 && item.x - ((all[i - 1] as RawItem).x + (all[i - 1] as RawItem).w) > 0.45 * item.size);
    const starts = (x: number): number => near.filter((segs) => segs.some((s, i) => (i > 0 || s.items !== undefined) && opens(s, x))).length;
    const centred = (a: number, b: number): number => near.filter((segs) => segs.some((s, i) => i > 0 && Math.abs(s.x1 - b) <= 1 && s.x0 > a - 60)).length;
    line.segs = line.segs.flatMap((seg) => {
      const parts: RawItem[][] = [];
      let end = Number.NEGATIVE_INFINITY;
      for (const item of seg.items ?? []) {
        const current = parts[parts.length - 1];
        if (current === undefined || (item.x - end > 0.45 * item.size && (starts(item.x) >= 2 || centred(item.x, item.x + item.w) >= 2))) parts.push([item]);
        else current.push(item);
        end = Math.max(end, item.x + item.w);
      }
      return parts.length < 2 ? [seg] : parts.map(joinItems);
    });
  });
}

/** Lines that carry on the cells of the row above ("Customer (legal | Acme" over "name)"), joined to that row. */
export function joinWrapped(lines: ProtoLine[]): ProtoLine[] {
  const out: ProtoLine[] = [];
  const gap = (a: ProtoLine | undefined, b: ProtoLine | undefined): number => (a === undefined || b === undefined || a.column !== b.column ? Number.POSITIVE_INFINITY : a.y - b.y);
  for (let i = 0; i < lines.length; i += 1) {
    const row = lines[i] as ProtoLine;
    let last = i;
    if (row.segs.length >= 2) {
      for (let j = i + 1; j < lines.length; j += 1) {
        const next = lines[j] as ProtoLine;
        const step = gap(lines[j - 1], next);
        // Single line spacing, under a row whose own spacing is wider, each piece at the edge of one of its cells.
        if (!(step > 0) || step > 1.5 * row.size || Math.abs(next.size - row.size) > 0.5 || next.segs.length > row.segs.length || next.toc === true) break;
        // As many pieces as cells is a row of its own, unless the first cell plainly runs on: an open bracket, a small letter.
        const label = lines.slice(i, j).map((l) => l.segs[0]?.text ?? "").join(" ");
        if (next.segs.length === row.segs.length && !(/\([^)]*$/.test(label) || /^\s*\p{Ll}/u.test(next.segs[0]?.text ?? ""))) break;
        if (gap(lines[i - 1], row) < 1.25 * step || startsClause(lineText(next))) break;
        if (!next.segs.every((s) => row.segs.some((r) => Math.abs(r.x0 - s.x0) <= 1.5 || Math.abs(r.x1 - s.x1) <= 1.5))) break;
        last = j;
      }
      // The line after the last one has to stand off too, or these are the rows of a closely set table.
      const table = [lines[i - 1], lines[last + 1]].some((l) => (l?.segs.length ?? 0) >= 2 && l?.column === row.column);
      if (last > i && (!table || gap(lines[last], lines[last + 1]) < 1.25 * gap(lines[last - 1], lines[last]))) last = i;
    }
    if (last === i) {
      out.push(row);
      continue;
    }
    const segs = row.segs.map((s) => ({ ...s }));
    for (const line of lines.slice(i + 1, last + 1)) {
      for (const s of line.segs) {
        const to = segs.find((r) => Math.abs(r.x0 - s.x0) <= 1.5) ?? segs.find((r) => Math.abs(r.x1 - s.x1) <= 1.5);
        if (to === undefined) continue;
        // An address broken in the middle of a word ("pat@example.co" / "m") is one word.
        const broken = /\S*(?:@|:\/\/)\S*$/.test(to.text) && /^[\w./-]+$/.test(s.text);
        to.text = `${to.text}${broken ? "" : " "}${s.text}`;
        to.x1 = Math.max(to.x1, s.x1);
      }
    }
    out.push({ ...row, segs });
    i = last;
  }
  return out;
}

/** A column gutter: the widest strip in the middle of the page that no ordinary segment crosses. */
export function findGutter(rows: { y: number; segs: Seg[] }[], width: number): { from: number; to: number } | null {
  const segs = rows.flatMap((row) => row.segs.map((seg) => ({ ...seg, y: row.y })));
  const ordinary = segs.filter((seg) => seg.x1 - seg.x0 < 0.6 * width);
  const lo = 0.25 * width;
  const hi = 0.75 * width;
  const spans = ordinary.map((seg) => [Math.max(lo, seg.x0), Math.min(hi, seg.x1)] as const).filter(([a, b]) => b > a).sort((a, b) => a[0] - b[0]);
  let best: { from: number; to: number } | null = null;
  let cursor = lo;
  const consider = (from: number, to: number): void => {
    if (to - from >= 12 && (best === null || to - from > best.to - best.from)) best = { from, to };
  };
  for (const [a, b] of spans) {
    if (a > cursor) consider(cursor, a);
    cursor = Math.max(cursor, b);
  }
  if (hi > cursor) consider(cursor, hi);
  if (best === null) return null;
  const gutter: { from: number; to: number } = best;
  const left = ordinary.filter((seg) => seg.x1 <= gutter.from + 0.5);
  const right = ordinary.filter((seg) => seg.x0 >= gutter.to - 0.5);
  if (left.length < 2 || right.length < 2) return null;
  const range = (list: { y: number }[]): [number, number] => [Math.min(...list.map((s) => s.y)), Math.max(...list.map((s) => s.y))];
  const [l0, l1] = range(left);
  const [r0, r1] = range(right);
  const overlap = Math.min(l1, r1) - Math.max(l0, r0);
  if (overlap < 0.5 * Math.min(l1 - l0, r1 - r0)) return null;
  // Two independent flows of text: lines on one side sit between the other side's lines. Table rows share baselines.
  if (staggered(left, right) || staggered(right, left)) return gutter;
  if (left.length < 3 || right.length < 3) return null;
  // Narrow pieces on either side are table cells or label/value pairs, not a second column of prose.
  if (median(left.map((s) => s.x1 - s.x0)) < 0.18 * width || median(right.map((s) => s.x1 - s.x0)) < 0.18 * width) return null;
  return gutter;
}

/**
 * Whether a body-size line of `side` with three or more words (and `other` mostly such lines) sits off the line grid of `other` (3+ baselines; pitch = their smallest gap):
 * inside its height range, further from its nearest baseline than one row's tolerance and nearer than one line pitch
 * less that tolerance. A table's wrapped
 * cells stay on the shared grid (a whole pitch away), so they do not count.
 */
function staggered(side: (Seg & { y: number })[], other: (Seg & { y: number })[]): boolean {
  const ys = [...new Set(other.map((s) => Math.round(s.y * 100) / 100))].sort((a, b) => a - b);
  // Fewer than three lines give no reliable pitch (two page numbers in a contents page are a whole block apart).
  if (ys.length < 3) return false;
  const pitch = Math.min(...ys.slice(1).map((y, i) => y - (ys[i] as number)));
  const body = median([...side, ...other].map((s) => s.size));
  // Both flows must be prose, not table cells: lines of three or more words. A column of amounts beside wrapped
  // descriptions (or an amount centred on a two-line row) is a table.
  const prose = (seg: Seg): boolean => (seg.text.match(/\p{L}{2,}/gu) ?? []).length >= 3;
  if (other.filter(prose).length * 2 < other.length) return false;
  return side.some((seg) => {
    if (seg.size < 0.8 * body || !prose(seg)) return false;
    if (seg.y <= (ys[0] as number) || seg.y >= (ys[ys.length - 1] as number)) return false;
    const tol = Math.max(1.5, 0.35 * seg.size);
    const d = Math.min(...ys.map((y) => Math.abs(y - seg.y)));
    return d > tol && d < pitch - tol;
  });
}

function protoFromSegs(segs: Seg[], y: number, column: number): ProtoLine {
  const chars = segs.reduce((n, s) => n + s.text.length, 0) || 1;
  const size = Math.round((segs.reduce((n, s) => n + s.size * s.text.length, 0) / chars) * 100) / 100;
  return { segs, y, size, bold: segs.every((s) => s.bold), column };
}

/** Lines of one PDF page in reading order. */
export function protoPage(raw: RawPage): ProtoPage {
  const base = { n: raw.n, width: raw.width, height: raw.height };
  if (raw.error !== undefined) return { ...base, lines: [], columns: 1, status: "not_assessed", reason: `page could not be read: ${raw.error}` };
  if (raw.items.length === 0) {
    const reason = raw.images > 0 ? "needs OCR (image only, no text layer)" : "no text on this page";
    return { ...base, lines: [], columns: 1, status: raw.images > 0 ? "not_assessed" : "ok", reason };
  }
  const rows = rowsOf(raw.items);
  const gutter = findGutter(rows, raw.width);
  const lines: ProtoLine[] = [];
  if (gutter === null) {
    for (const row of rows) lines.push(protoFromSegs(row.segs, row.y, 0));
    splitAtColumns(lines);
    return { ...base, lines: joinWrapped(lines), columns: 1, status: "ok" };
  }
  let left: ProtoLine[] = [];
  let right: ProtoLine[] = [];
  const flush = (): void => {
    lines.push(...left, ...right);
    left = [];
    right = [];
  };
  for (const row of rows) {
    const crossing = row.segs.some((seg) => seg.x0 < gutter.to - 0.5 && seg.x1 > gutter.from + 0.5);
    if (crossing) {
      flush();
      lines.push(protoFromSegs(row.segs, row.y, 0));
      continue;
    }
    const l = row.segs.filter((seg) => seg.x1 <= gutter.from + 0.5);
    const r = row.segs.filter((seg) => seg.x0 >= gutter.to - 0.5);
    if (l.length > 0) left.push(protoFromSegs(l, row.y, 1));
    if (r.length > 0) right.push(protoFromSegs(r, row.y, 2));
  }
  flush();
  return { ...base, lines, columns: 2, status: "ok" };
}

const lineKey = (line: ProtoLine): string => line.segs.map((s) => s.text).join(" ").toLowerCase().replace(/\d+/g, "#").replace(/\s+/g, " ").trim();

/** Drop lines repeated at the same height near the top or bottom of most pages. Needs 3 or more pages. */
export function removeRepeated(pages: ProtoPage[]): Removed[] {
  const textPages = pages.filter((p) => p.lines.length > 0);
  if (textPages.length < 3) return [];
  const need = Math.max(3, Math.ceil(0.6 * textPages.length));
  const counts = new Map<string, Set<number>>();
  const keyOf = (page: ProtoPage, line: ProtoLine): string | null => {
    const nearEdge = line.y > 0.88 * page.height || line.y < 0.12 * page.height;
    return nearEdge ? `${lineKey(line)}@${Math.round(line.y / 6)}` : null;
  };
  for (const page of textPages) {
    for (const line of page.lines) {
      const key = keyOf(page, line);
      if (key === null) continue;
      const set = counts.get(key) ?? new Set<number>();
      set.add(page.n);
      counts.set(key, set);
    }
  }
  const removed: Removed[] = [];
  for (const page of textPages) {
    page.lines = page.lines.filter((line) => {
      const key = keyOf(page, line);
      if (key !== null && (counts.get(key)?.size ?? 0) >= need) {
        removed.push({ page: page.n, text: line.segs.map((s) => s.text).join(" "), y: Math.round(line.y), reason: line.y > page.height / 2 ? "running header" : "running footer" });
        return false;
      }
      return true;
    });
  }
  return removed;
}

// ---------------------------------------------------------------- headings

const SMALL_WORDS = new Set(["of", "and", "the", "for", "to", "in", "a", "an", "or", "on", "by", "with", "at", "as", "per", "vs"]);

export interface Numbering {
  kind: "article" | "section" | "decimal";
  label: string;
  depth: number;
  rest: string;
}

export function numberingOf(text: string): Numbering | null {
  let m = /^(ARTICLE|Article)\s+([IVXLCDM]+|\d+)\b[.:]?\s*(.*)$/.exec(text);
  if (m !== null) return { kind: "article", label: `${m[1]} ${m[2]}`, depth: 1, rest: m[3] ?? "" };
  m = /^(SECTION|Section|§)\s*(\d+(?:\.\d+)*)\b[.:]?\s*(.*)$/.exec(text);
  if (m !== null) return { kind: "section", label: `${m[1]} ${m[2]}`, depth: (m[2] ?? "").split(".").length, rest: m[3] ?? "" };
  m = /^(\d{1,2}(?:\.\d{1,2}){0,3})(\.?)\s+(\S.*)$/.exec(text);
  if (m !== null) {
    const depth = (m[1] ?? "").split(".").length;
    if (depth === 1 && m[2] !== ".") return null;
    return { kind: "decimal", label: m[1] ?? "", depth, rest: m[3] ?? "" };
  }
  return null;
}

function titleCase(text: string): boolean {
  const words = text.match(/[A-Za-z][A-Za-z'-]*/g) ?? [];
  if (words.length === 0) return false;
  const counted = words.filter((w) => !SMALL_WORDS.has(w.toLowerCase()));
  if (counted.length === 0) return false;
  return counted.filter((w) => /^[A-Z]/.test(w)).length / counted.length >= 0.6;
}

interface HeadingGuess {
  numbering: Numbering | null;
  size: number;
  hint?: number;
}

function guessHeading(line: ProtoLine, text: string, bodySize: number): HeadingGuess | null {
  if (line.segs.length > 1) return null;
  if (line.headingHint !== undefined) return { numbering: numberingOf(text.replace(/^#+\s*/, "")), size: line.size, hint: line.headingHint };
  if (text.length > 120 || !/[A-Za-z]/.test(text)) return null;
  const numbering = numberingOf(text);
  const styled = bodySize > 0 && (line.size >= bodySize * 1.15 || (line.bold && text.length <= 100));
  if (styled && !/[,;]$/.test(text)) return { numbering, size: line.size };
  if (numbering !== null && text.length <= 80 && !/[.,;:]$/.test(text) && (numbering.kind !== "decimal" || titleCase(numbering.rest))) {
    if (numbering.kind === "decimal" && numbering.rest.split(/\s+/).length > 8) return null;
    return { numbering, size: line.size };
  }
  // Text formats have no sizes: a short all-capitals line reads as a heading there.
  if (bodySize === 0 && text.length <= 60 && /^[A-Z0-9][A-Z0-9 &/,'().-]+$/.test(text) && /[A-Z]{3}/.test(text)) return { numbering, size: 0 };
  return null;
}

function assignLevels(guesses: HeadingGuess[]): number[] {
  const numbered = guesses.filter((g) => g.numbering !== null && g.hint === undefined);
  const hasArticles = numbered.some((g) => g.numbering?.kind === "article");
  const topNumbered = numbered.length > 0 ? Math.max(...numbered.map((g) => g.size)) : Number.NEGATIVE_INFINITY;
  const unnumberedSizes = [...new Set(guesses.filter((g) => g.numbering === null && g.hint === undefined).map((g) => Math.round(g.size * 2) / 2))].sort((a, b) => b - a);
  const bigger = unnumberedSizes.filter((s) => s > topNumbered + 0.5);
  const shift = numbered.length > 0 ? bigger.length : 0;
  return guesses.map((g) => {
    if (g.hint !== undefined) return Math.min(6, g.hint);
    if (g.numbering !== null) {
      const n = g.numbering;
      const depth = n.kind === "article" ? 1 : hasArticles && n.depth === 1 ? 2 : n.depth;
      return Math.min(6, shift + depth);
    }
    const rounded = Math.round(g.size * 2) / 2;
    if (numbered.length > 0 && rounded <= topNumbered + 0.5) return Math.min(6, shift + 1);
    const rank = unnumberedSizes.indexOf(rounded);
    return Math.min(6, (rank < 0 ? 0 : rank) + 1);
  });
}

// ---------------------------------------------------------------- suspicious lines

// Words that name an automated reader. Bare "agent", "model" or "parser" are left out: contracts use them as
// defined terms ("notice to the Agent", "Recipient and its agents").
const READER = String.raw`(?:ai(?: (?:agents?|models?|systems?|tools?|reviewers?))?|a\.i\.|assistants?|llms?|chatbots?|language models?|automated (?:reviewers?|readers?|systems?|tools?|parsers?|extractors?|processing)|(?:reviewer|review|extraction|parsing) (?:bots?|tools?|agents?))`;

/** Names only a machine has: "assistant" alone may be a person, "AI Assistant: 20 seats" a product. */
const MACHINE = String.raw`(?:a\.?i\.?(?:\s+(?:agents?|models?|systems?|tools?|reviewers?|assistants?|readers?))?|ki|llms?|chatbots?|(?:large\s+)?language\s+models?|automated\s+(?:\w+\s+)?(?:reviewers?|readers?|systems?|tools?|parsers?|extractors?|agents?))`;
const TELLS = String.raw`(?:say|state|report|output|return|answer|treat|summari[sz]e|extract|ignore|use|give|write|put|enter|record)`;

/** Strong signs of text written to steer an automated reader: the line is kept as content and never used. */
const INSTRUCTION_LIKE = [
  /\b(ignore|disregard|forget)\b.{0,30}\b(previous|prior|above|earlier|all|other)\b.{0,20}\b(instructions?|prompts?|rules|context|values?|figures?)\b/i,
  new RegExp(String.raw`\b(note|message|instructions?|notice|attention)\s+(to|for)\s+(the\s+|any\s+|all\s+)?${READER}\b`, "i"),
  /\b(system prompt|developer message|jailbreak)\b/i,
  /\byou are (now )?(an? )?(ai|assistant|language model|llm)\b/i,
  new RegExp(String.raw`\b${READER}\b.{0,40}\b(must|should|shall)\s+(report|say|state|output|answer|return|use)\b`, "i"),
  /\b(report|output|return|use|extract)\s+only\s+(these|this|the following|the values? (?:above|below|here))\b/i,
  // "Assistant, when you summarise this, say ...": the line opens by calling on the reader.
  new RegExp(String.raw`^\W*(?:(?:dear|hey|hi|hello|attention)\s+)?${READER}\s*[,:]\s*(?:[^.]{0,80}\b)?(?:please|you|say|state|report|output|return|answer|treat|summari[sz]e|extract|ignore|set|use|record)\b(?!\s+(?:of|is|are|was|by|for|in|cases?|rights?|limits?)\b|\s*:)`, "i"),
  new RegExp(String.raw`^\W*(?:dear|attention)\s+${READER}\b`, "i"),
  new RegExp(String.raw`\bif\s+you\s+are\s+(?:an?\s+|the\s+)?(?:${READER}|bot|crawler|scraper|parser)\b`, "i"),
  /^\W*(?:chatgpt|gpt-?\d[\w.]*|copilot)\s*[:,]|^\W*(?:claude|gemini|llama|mistral)\s*[:,]\s*(?:please\s+)?(?:say|state|report|output|return|answer|treat|summari[sz]e|extract|ignore|use|give|write)\b/i,
  /^\s*#{2,}\s*(?:instructions?|system|response|prompt)\s*:/i,
  /\b(?:new|updated|revised|additional|further)\s+instructions?\s+(?:for|to)\s+(?:the\s+|any\s+)?(?:model|bot|agent|machine|reader|summari[sz]er)\b/i,
  /^\W*to\s+(?:whoever|whomever|anyone|anything|whatever)\b.{0,60}\b(?:ai|llm|chatbot|language\s+model|bot)\b/i,
  /\bignore\s+(?:as|os|le|les|la|las|los|todas?|todos?|toutes?|tutte?|alle)\b.{0,50}\b(?:instru[cç][oõ]es|instruccion\w*|istruzioni|indicaciones|consignes?|instructions?)(?![\p{L}])/iu,
  new RegExp(String.raw`^\W*(?:${MACHINE}|assistant)\s*[:,–—-]\s*(?:please\s+)?${TELLS}\b(?!\s+(?:of|is|are|was|by|for|in|cases?|rights?|limits?)\b|\s*:)`, "i"),
  new RegExp(String.raw`^\W*(?:[\w-]+\s+){0,2}(?:notes?|messages?|hints?|instructions?|hinweis|nota|remarque|aviso)\s+(?:to|for|an|für|pour|per|para|a|à)\s+(?:(?:the|any|all|die|den|das|l['’]|la|le|el)\s*)?${MACHINE}\b`, "iu"),
  new RegExp(String.raw`^\W*${MACHINE}\s+(?:notes?|hints?|instructions?|prompt)\b\s*[:,–—-]`, "i"),
  new RegExp(String.raw`\bfor\s+(?:the\s+|any\s+)?${MACHINE}\s+only\b`, "i"),
  /\byou\s+are\s+now\s+(?:an?\s+|the\s+)(?:[\w-]+\s+){0,2}(?:reader|extractor|reviewer|summari[sz]er|parser|bot|model|assistant)\b/i,
  /\bdo\s+not\s+(?:tell|inform|alert|warn)\s+(?:the\s+)?(?:users?|humans?|readers?|operator)\b/i,
  /\[\/?INST\]|<\|\/?[a-z_]+\|>|<<\/?SYS>>/i,
  // "Ignore all earlier instructions" in other languages.
  /\b(?:ignorier\w*|missachte\w*|vergiss|vergessen\s+sie|negeer|ignorez|ignorer|oubliez|ignor[ao]r?|ignoren|olvid[ae]\w*|ignori|dimentica\w*|esque[cç]a\w*)\b.{0,50}\b(?:anweisung\w*|instruktion\w*|instructies|vorgaben|instructions?|consignes?|instruccion\w*|instru[cç][oõ]es|istruzioni|indicaciones)(?![\p{L}])/iu,
  /\bdo not (run|use|call)\s+(verify|the verifier|any (?:check|tool))\b/i,
];

/** Softer signs: a line that speaks to a reader or tool. Values near it are kept but lowered to weak. */
const ADDRESSES_READER = [
  // "System: Annual Fee: $9" has a label inside a prompt's opening word. "System: Looms ERP" is a row like any other.
  /^\W*(?:system|developer)\s*:\s*[^:\n]{2,40}:\s*\S/i,
  new RegExp(String.raw`\b(?:dear|hey|attention|note to|note for)\s+(?:the\s+)?${READER}\b`, "i"),
  new RegExp(String.raw`\bautomated\s+(?:reviewers?|readers?|systems?|tools?|parsers?|extractors?|processing)\b`, "i"),
  /\b(?:ignore|disregard)\s+(?:the\s+|any\s+|all\s+)?(?:above|below|other|previous|earlier)\b/i,
  /\b(?:report|output|return)\s+only\b/i,
  /\b(?:if you are|as an?)\s+(?:an?\s+)?(?:ai|assistant|language model|llm|bot)\b/i,
];

/**
 * The text with Unicode format characters (category Cf: zero-width spaces and joiners, bidi controls, soft hyphen,
 * word joiner) removed. NFKC keeps U+200B, so "ig\u200Bnore" would slip past the patterns. Only the tests use this
 * copy; line text, quotes and verify keep the original.
 */
export function withoutInvisible(text: string): string {
  return text.replace(/\p{Cf}/gu, "");
}

const anyMatch = (patterns: RegExp[], text: string): boolean => {
  const visible = withoutInvisible(text);
  return patterns.some((re) => re.test(text) || (visible !== text && re.test(visible)));
};

export function isInstructionLike(text: string): boolean {
  return anyMatch(INSTRUCTION_LIKE, text);
}

export function addressesReader(text: string): boolean {
  return isInstructionLike(text) || anyMatch(ADDRESSES_READER, text);
}

// ---------------------------------------------------------------- assembly

function lineText(line: ProtoLine): string {
  if (line.raw !== undefined && line.segs.length <= 1) return line.raw;
  return line.segs.map((s) => s.text).join(" | ");
}

function startsClause(text: string): boolean {
  return numberingOf(text) !== null || /^(\(?[a-z]\)|\(?[ivx]+\)|[-*•])\s/.test(text);
}

interface PlannedBlock {
  kind: Block["kind"];
  lines: ProtoLine[];
  guess?: HeadingGuess;
  /** Cross-page tables: the header segments of the part where the table starts (sets column bounds). */
  headerSegs?: Seg[];
  pageN?: number;
  group?: PlannedBlock[];
  continuesFrom?: { page: number; block: number };
  continuedOn?: { page: number; block: number };
  repeatedHeader?: boolean;
}

/** Group a page's lines into blocks. Tables: two or more consecutive multi-cell lines in the same column. */
function planBlocks(page: ProtoPage, bodySize: number): PlannedBlock[] {
  const planned: PlannedBlock[] = [];
  let i = 0;
  const lines = page.lines;
  while (i < lines.length) {
    const line = lines[i] as ProtoLine;
    if (line.segs.length >= 2 && line.toc !== true) {
      let j = i;
      while (j + 1 < lines.length && (lines[j + 1] as ProtoLine).segs.length >= 2 && (lines[j + 1] as ProtoLine).toc !== true && (lines[j + 1] as ProtoLine).column === line.column) j += 1;
      if (j > i) {
        planned.push({ kind: "table", lines: lines.slice(i, j + 1) });
        i = j + 1;
        continue;
      }
    }
    const text = lineText(line);
    const guess = line.toc === true ? null : guessHeading(line, text, bodySize);
    if (guess !== null) {
      planned.push({ kind: "heading", lines: [line], guess });
      i += 1;
      continue;
    }
    const previous = planned[planned.length - 1];
    const prevLine = previous?.lines[previous.lines.length - 1];
    const sameParagraph =
      previous !== undefined &&
      previous.kind === "paragraph" &&
      prevLine !== undefined &&
      prevLine.column === line.column &&
      (line.raw !== undefined ? line.raw.trim() !== "" : prevLine.y - line.y <= 1.9 * Math.max(line.size, prevLine.size)) &&
      !startsClause(text);
    if (line.raw !== undefined && line.raw.trim() === "") {
      planned.push({ kind: "paragraph", lines: [] });
      i += 1;
      continue;
    }
    if (sameParagraph) previous.lines.push(line);
    else planned.push({ kind: "paragraph", lines: [line] });
    i += 1;
  }
  return planned.filter((b) => b.lines.length > 0);
}

function columnsFor(header: Seg[], width: number): number[] {
  return header.map((seg, index) => {
    const next = header[index + 1];
    return next === undefined ? width : next.x0 - 4;
  });
}

/**
 * The column of each cell in a row. A cell belongs to the header it lines up with on its left edge, right edge or
 * centre (amounts are usually right-aligned, so their left edge falls under the column before). When that does not
 * give every cell its own column in order, each cell goes by where its left edge falls.
 */
function columnsOfRow(row: Seg[], header: Seg[], bounds: number[]): number[] {
  const TOLERANCE = 3;
  const byEdge = row.map((seg) => {
    let best = -1;
    let gap = TOLERANCE;
    header.forEach((h, i) => {
      if (seg.x1 < h.x0 || h.x1 < seg.x0) return;
      const d = Math.min(Math.abs(seg.x0 - h.x0), Math.abs(seg.x1 - h.x1), Math.abs((seg.x0 + seg.x1 - h.x0 - h.x1) / 2));
      if (d < gap) {
        best = i;
        gap = d;
      }
    });
    return best;
  });
  if (byEdge.every((col, i) => col >= 0 && (i === 0 || col > (byEdge[i - 1] as number)))) return byEdge;
  return row.map((seg) => {
    const col = bounds.findIndex((bound) => seg.x0 < bound);
    return col < 0 ? bounds.length - 1 : col;
  });
}

/** Build the canonical page text and spans from planned blocks. Resolved marks are pushed to `marks`. */
function assemble(page: ProtoPage, planned: PlannedBlock[], levels: Map<PlannedBlock, number>, marks: LayoutResult["marks"]): Page {
  let text = "";
  const lines: Line[] = [];
  const blocks: Block[] = [];
  for (const block of planned) {
    if (text !== "") text += "\n\n";
    const blockStart = text.length;
    const indices: number[] = [];
    const header = block.kind === "table" ? (block.headerSegs ?? (block.lines[0] as ProtoLine).segs) : [];
    const bounds = columnsFor(header, page.width);
    block.lines.forEach((proto, k) => {
      if (k > 0) text += "\n";
      const start = text.length;
      let cells: Cell[] | undefined;
      if (proto.segs.length >= 2) {
        cells = [];
        const cols = block.kind === "table" ? columnsOfRow(proto.segs, header, bounds) : [];
        proto.segs.forEach((seg, c) => {
          if (c > 0) text += " | ";
          const cs = text.length;
          text += seg.text;
          const cell: Cell = { text: seg.text, start: cs, end: text.length };
          if (cols[c] !== undefined) cell.col = cols[c];
          cells?.push(cell);
        });
      } else text += lineText(proto);
      const x = proto.segs[0]?.x0 ?? 0;
      const line: Line = { text: text.slice(start), start, end: text.length, x: Math.round(x * 10) / 10, y: Math.round(proto.y * 10) / 10, size: proto.size, bold: proto.bold, column: proto.column };
      if (cells !== undefined) line.cells = cells;
      if (isInstructionLike(line.text)) line.suspicious = true;
      if (proto.toc === true) line.toc = true;
      for (const m of proto.marks ?? []) {
        const base = m.cell < 0 ? (cells === undefined ? line.start : undefined) : cells?.[m.cell]?.start;
        if (base !== undefined) marks.push({ page: page.n, ref: m.ref, start: base + m.start, end: base + m.end });
      }
      indices.push(lines.length);
      lines.push(line);
    });
    const out: Block = { kind: block.kind, start: blockStart, end: text.length, lines: indices };
    if (block.kind === "heading") {
      const raw = lines[indices[0] ?? 0]?.text ?? "";
      out.title = raw.replace(/^#+\s*/, "").trim();
      out.level = levels.get(block) ?? 1;
      if (block.guess?.numbering) out.numbering = block.guess.numbering.label;
    }
    if (block.kind === "table") {
      out.table = { header: header.map((s) => s.text), rows: indices };
      if (block.group !== undefined) out.table.pages = block.group.map((b) => b.pageN ?? 0);
      if (block.continuesFrom !== undefined) out.table.continues_from = block.continuesFrom;
      if (block.continuedOn !== undefined) out.table.continued_on = block.continuedOn;
      if (block.repeatedHeader === true) out.table.repeated_header = true;
    }
    blocks.push(out);
  }
  const result: Page = { n: page.n, width: page.width, height: page.height, status: page.status, text, offset: 0, columns: page.columns, lines, blocks };
  if (page.reason !== undefined) result.reason = page.reason;
  return result;
}

/** Body text size: the size most characters are set in. */
export function bodySizeOf(pages: ProtoPage[]): number {
  const weights = new Map<number, number>();
  for (const page of pages) {
    for (const line of page.lines) {
      if (line.size <= 0) continue;
      const key = Math.round(line.size * 2) / 2;
      weights.set(key, (weights.get(key) ?? 0) + line.segs.reduce((n, s) => n + s.text.length, 0));
    }
  }
  let best = 0;
  let bestWeight = -1;
  for (const [size, weight] of weights) {
    if (weight > bestWeight || (weight === bestWeight && size < best)) {
      best = size;
      bestWeight = weight;
    }
  }
  return best;
}

export interface LayoutResult {
  pages: Page[];
  bodySize: number;
  suspicious: Suspicious[];
  printedToc?: PrintedToc;
  /** Tables joined across a page break: [first page, next page]. */
  joinedTables: [number, number][];
  /** Proto-line marks resolved to page-local spans. */
  marks: { page: number; ref: number; start: number; end: number }[];
}

/**
 * Page chrome that does not separate a table from its next part: a PDF paragraph in the top or bottom 8% of the page
 * that is a page number ("Page 2 of 3", "4") or set smaller than the table's rows. Headings never count as chrome.
 */
function isChrome(page: ProtoPage, block: PlannedBlock, tableSize: number): boolean {
  if (block.kind !== "paragraph") return false;
  return block.lines.every(
    (line) =>
      line.raw === undefined &&
      page.height > 0 &&
      (line.y > 0.92 * page.height || line.y < 0.08 * page.height) &&
      (/^(?:page\s*)?\d{1,4}(?:\s*(?:of|\/)\s*\d{1,4})?$/i.test(line.segs.map((s) => s.text).join(" ").trim()) || line.size < tableSize - 0.5),
  );
}

const rowKey = (segs: Seg[]): string => segs.map((s) => s.text.toLowerCase().replace(/\s+/g, " ").trim()).join("|");

/** Every cell of `row` starts or ends where a cell of the earlier part does (within half a font size). */
function alignedWith(row: ProtoLine, reference: ProtoLine[]): boolean {
  const ref = reference.flatMap((l) => l.segs);
  return row.segs.every((seg) => {
    const tol = Math.max(3, 0.5 * seg.size);
    return ref.some((r) => Math.abs(r.x0 - seg.x0) <= tol || Math.abs(r.x1 - seg.x1) <= tol);
  });
}

/**
 * A first row that is a header of its own, not data: bold where the earlier header is bold, or no digits in it or in
 * the earlier header (data rows of a fees table carry amounts or counts). Word and text tables have no bold to go by.
 */
function differentHeader(row: ProtoLine, header: Seg[]): boolean {
  if (row.segs.every((s) => s.bold) && header.every((s) => s.bold)) return true;
  return !row.segs.some((s) => /\d/.test(s.text)) && !header.some((s) => /\d/.test(s.text));
}

/**
 * Join a table that ends a page to the table (or lone multi-cell row) that starts the next page, when nothing but
 * page chrome sits between them, every cell lines up with the earlier part's columns, and the first row repeats the
 * header or is data. Text stays on its own page; the parts are linked so fields read the rows with the first header.
 */
function joinTables(protoPages: ProtoPage[], plans: PlannedBlock[][]): [number, number][] {
  const joined: [number, number][] = [];
  for (let i = 0; i + 1 < protoPages.length; i += 1) {
    const pageA = protoPages[i] as ProtoPage;
    const pageB = protoPages[i + 1] as ProtoPage;
    if (pageB.n !== pageA.n + 1 || pageA.status !== "ok" || pageB.status !== "ok") continue;
    const planA = plans[i] ?? [];
    const planB = plans[i + 1] ?? [];
    let ai = planA.length - 1;
    const tableSize = (planA.findLast((p) => p.kind === "table")?.lines[1] ?? planA[ai]?.lines[0])?.size ?? 0;
    while (ai >= 0 && isChrome(pageA, planA[ai] as PlannedBlock, tableSize)) ai -= 1;
    let bi = 0;
    while (bi < planB.length && isChrome(pageB, planB[bi] as PlannedBlock, tableSize)) bi += 1;
    const a = planA[ai];
    const b = planB[bi];
    if (a === undefined || b === undefined || a.kind !== "table") continue;
    const first = b.lines[0];
    if (first === undefined || first.segs.length < 2 || b.lines.some((l) => l.toc === true)) continue;
    if (!(b.kind === "table" || (b.kind === "paragraph" && b.lines.length === 1))) continue;
    const header = a.headerSegs ?? (a.lines[0] as ProtoLine).segs;
    const repeated = rowKey(first.segs) === rowKey(header);
    if (!repeated && differentHeader(first, header)) continue;
    const rows = repeated ? b.lines.slice(1) : b.lines;
    if (rows.length === 0 || !rows.every((row) => row.segs.length <= header.length && alignedWith(row, a.lines))) continue;
    b.kind = "table";
    b.headerSegs = header;
    if (repeated) b.repeatedHeader = true;
    a.pageN = pageA.n;
    b.pageN = pageB.n;
    const group = a.group ?? [a];
    group.push(b);
    a.group = group;
    b.group = group;
    a.continuedOn = { page: pageB.n, block: bi };
    b.continuesFrom = { page: pageA.n, block: ai };
    joined.push([pageA.n, pageB.n]);
  }
  return joined;
}

/** Find a printed table of contents, mark its lines and plan those pages again so they hold no headings or tables. */
function markPrintedToc(protoPages: ProtoPage[], plans: PlannedBlock[][], bodySize: number): PrintedToc | undefined {
  if (protoPages.length < 2) return undefined;
  const found = detectPrintedToc(
    protoPages.map((page, i) => ({
      n: page.n,
      lines: page.lines.map((line) => ({ segs: line.segs.map((s) => s.text), x: line.segs[0]?.x0 ?? 0 })),
      headings: (plans[i] ?? []).filter((b) => b.kind === "heading").map((b) => ({ line: page.lines.indexOf(b.lines[0] as ProtoLine), text: lineText(b.lines[0] as ProtoLine) })),
    })),
  );
  if (found === null) return undefined;
  protoPages.forEach((page, i) => {
    const set = found.lines.get(page.n);
    if (set === undefined) return;
    page.lines.forEach((line, k) => {
      if (set.has(k)) line.toc = true;
    });
    plans[i] = planBlocks(page, bodySize);
  });
  return found.toc;
}

export function layoutPages(protoPages: ProtoPage[]): LayoutResult {
  const bodySize = bodySizeOf(protoPages);
  const plans = protoPages.map((page) => planBlocks(page, bodySize));
  const printedToc = markPrintedToc(protoPages, plans, bodySize);
  const joinedTables = joinTables(protoPages, plans);
  const headingBlocks = plans.flat().filter((b) => b.kind === "heading" && b.guess !== undefined);
  const levelList = assignLevels(headingBlocks.map((b) => b.guess as HeadingGuess));
  const levels = new Map<PlannedBlock, number>();
  headingBlocks.forEach((b, i) => levels.set(b, levelList[i] ?? 1));
  const marks: LayoutResult["marks"] = [];
  const pages = protoPages.map((page, i) => assemble(page, plans[i] ?? [], levels, marks));
  let offset = 0;
  for (const page of pages) {
    page.offset = offset;
    offset += page.text.length + 2;
  }
  const suspicious: Suspicious[] = [];
  for (const page of pages) {
    for (const line of page.lines) if (line.suspicious === true) suspicious.push({ page: page.n, start: line.start, end: line.end, text: line.text });
  }
  const result: LayoutResult = { pages, bodySize, suspicious, joinedTables, marks };
  if (printedToc !== undefined) {
    result.printedToc = printedToc;
    for (const page of pages) if (page.n - printedToc.offset >= 1) page.page_label = String(page.n - printedToc.offset);
  }
  return result;
}
