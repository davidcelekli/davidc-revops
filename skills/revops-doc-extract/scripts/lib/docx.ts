/**
 * Word (.docx) into the same page/line model as the other formats. Reads word/document.xml (and word/styles.xml for
 * heading style names) with a small tag scanner; header, footer, footnote and comment parts are never read.
 *
 * - Paragraphs become lines; Heading 1..n styles (by id, or by a style named "heading N", or outline level) set
 *   heading levels; tables become rows of cells (gridSpan cells fill their first column and leave the rest empty,
 *   vMerge continuation cells repeat the text above so every value stays under its header).
 * - Pages are approximate: a new page starts at an explicit page break or at Word's saved rendered-page-break mark,
 *   counted once when both sit together.
 * - Tracked changes: text in w:ins / w:moveTo is current text; text in w:del / w:moveFrom is not. Each one is listed
 *   as a revision with author, date, text and page; insertions carry their span in the page text (resolved in
 *   layout), deletions carry the paragraph as it read before the change, so struck values can be found.
 */
import { decodeEntities } from "./text_formats.ts";
import type { ProtoLine, ProtoPage } from "./layout.ts";
import type { Revision } from "./model.ts";
import { ZipError, ZipReader } from "./zip.ts";

/** [pack default] Elements scanned in document.xml before the file is refused. */
export const DOCX_MAX_ELEMENTS = 5_000_000;

export interface DocxResult {
  pages: ProtoPage[];
  revisions: Revision[];
  notes: string[];
}

interface Piece {
  text: string;
  kind: "text" | "ins" | "del";
  rev?: number;
}

interface Para {
  pieces: Piece[];
  style?: string;
  outline?: number;
  /** A page break was seen after text in this paragraph: the next block starts a new page. */
  breakAfter: boolean;
}

interface Built {
  text: string;
  marks: { ref: number; start: number; end: number }[];
}

interface Cell {
  parts: Built[];
  span: number;
  merge: "none" | "restart" | "continue";
}

/** [pack default] Element nesting depth and wall-clock time allowed for reading one package. */
export const DOCX_MAX_DEPTH = 256;
export const DOCX_TIMEOUT_MS = 20_000;

type Token = { type: "text"; text: string } | { type: "tag"; name: string; closing: boolean; selfClosing: boolean; attrs: string };

const refused = (why: string): ZipError => new ZipError("invalid", `not a readable .docx (${why})`);

/**
 * Tokens of an XML part in one linear pass: every search for a closing "-->", "]]>", "?>" or ">" starts where the
 * last one ended, so an unterminated comment or tag is refused instead of being rescanned. DOCTYPE and other
 * declarations are refused (no entity expansion). `tick` is called per token for the element and time limits.
 */
function* scanXml(xml: string, tick: () => void): Generator<Token> {
  let i = 0;
  while (i < xml.length) {
    tick();
    const lt = xml.indexOf("<", i);
    if (lt < 0) {
      yield { type: "text", text: decodeEntities(xml.slice(i)) };
      return;
    }
    if (lt > i) yield { type: "text", text: decodeEntities(xml.slice(i, lt)) };
    if (xml.startsWith("<!--", lt)) {
      const end = xml.indexOf("-->", lt + 4);
      if (end < 0) throw refused("an unterminated comment");
      i = end + 3;
      continue;
    }
    if (xml.startsWith("<![CDATA[", lt)) {
      const end = xml.indexOf("]]>", lt + 9);
      if (end < 0) throw refused("an unterminated CDATA section");
      yield { type: "text", text: xml.slice(lt + 9, end) };
      i = end + 3;
      continue;
    }
    if (xml.startsWith("<?", lt)) {
      const end = xml.indexOf("?>", lt + 2);
      if (end < 0) throw refused("an unterminated processing instruction");
      i = end + 2;
      continue;
    }
    if (xml.startsWith("<!", lt)) throw refused("document.xml declares a DOCTYPE or entities; refused");
    // The tag ends at the first ">" outside a quoted attribute value; a value ends only at its own quote character,
    // so a "'" inside "..." (or a '"' inside '...') is plain text.
    let gt = -1;
    let quote = "";
    for (let j = lt + 1; j < xml.length; j += 1) {
      const ch = xml[j];
      if (quote !== "") {
        if (ch === quote) quote = "";
      } else if (ch === '"' || ch === "'") quote = ch;
      else if (ch === ">") {
        gt = j;
        break;
      } else if (ch === "<") break;
    }
    if (gt < 0) throw refused("an unterminated tag");
    const inner = xml.slice(lt + 1, gt);
    const m = /^(\/?)([A-Za-z_][\w.:-]*)([\s\S]*?)(\/?)\s*$/.exec(inner);
    i = gt + 1;
    if (m === null) continue;
    yield { type: "tag", name: m[2] ?? "", closing: m[1] === "/", selfClosing: m[4] === "/", attrs: m[3] ?? "" };
  }
}

function attr(attrs: string, name: string): string | undefined {
  const m = new RegExp(`(?:^|\\s)${name.replace(/[.:]/g, "\\$&")}\\s*=\\s*(?:"([^"]*)"|'([^']*)')`).exec(attrs);
  return m === null ? undefined : decodeEntities(m[1] ?? m[2] ?? "");
}

const flat = (text: string): string => text.replace(/[\t\n\r\f\v]/g, " ");

/**
 * Heading level of each paragraph style id, from styles.xml names ("heading 2") and outline levels. Linear: each
 * "</w:style>" closes the last "<w:style" opened before it, so unclosed openers are skipped, not rescanned.
 */
interface StyleInfo {
  levels: Map<string, number>;
  /** Style id -> its own vanish setting, and the style it is based on. */
  vanish: Map<string, boolean>;
  basedOn: Map<string, string>;
}

/** [pack default] basedOn links followed when resolving a style's hidden setting. */
const STYLE_CHAIN_DEPTH = 10;

/** Whether a style hides its text: its own w:vanish, else the nearest style it is based on that sets one. */
function styleHides(info: StyleInfo, id: string | undefined): boolean | undefined {
  let current = id;
  for (let depth = 0; current !== undefined && depth < STYLE_CHAIN_DEPTH; depth += 1) {
    const own = info.vanish.get(current);
    if (own !== undefined) return own;
    current = info.basedOn.get(current);
  }
  return undefined;
}

const vanishValue = (attrs: string): boolean => !/^(?:0|false|off)$/i.test(attr(attrs, "w:val") ?? "");

function styleLevels(xml: string | null, tick: () => void): StyleInfo {
  const out = new Map<string, number>();
  const info: StyleInfo = { levels: out, vanish: new Map(), basedOn: new Map() };
  if (xml === null) return info;
  let from = 0;
  for (let close = xml.indexOf("</w:style>"); close >= 0; close = xml.indexOf("</w:style>", from)) {
    tick();
    const open = xml.lastIndexOf("<w:style ", close);
    const segment = open >= from ? xml.slice(open, close) : "";
    from = close + 10;
    const head = /^<w:style\b([^>]*)>/.exec(segment);
    if (head === null) continue;
    const id = attr(head[1] ?? "", "w:styleId");
    if (id === undefined) continue;
    const name = /<w:name\s+w:val="([^"]*)"/.exec(segment)?.[1] ?? "";
    const outline = /<w:outlineLvl\s+w:val="(\d)"/.exec(segment)?.[1];
    const based = /<w:basedOn\s+w:val="([^"]*)"/.exec(segment)?.[1];
    if (based !== undefined) info.basedOn.set(id, based);
    const vanish = /<w:rPr\b[\s\S]*?<w:vanish\b([^>]*?)\/?>/.exec(segment);
    if (vanish !== null) info.vanish.set(id, vanishValue(vanish[1] ?? ""));
    const named = /^heading\s*(\d)$/i.exec(name)?.[1];
    if (named !== undefined) out.set(id, Number(named));
    else if (/^title$/i.test(name)) out.set(id, 1);
    else if (outline !== undefined && Number(outline) < 9) out.set(id, Number(outline) + 1);
  }
  return info;
}

function levelOf(para: Para, styles: Map<string, number>): number | undefined {
  if (para.outline !== undefined && para.outline < 9) return Math.min(6, para.outline + 1);
  if (para.style === undefined) return undefined;
  const known = styles.get(para.style);
  if (known !== undefined) return Math.min(6, known);
  const byId = /^heading\s*(\d)$/i.exec(para.style)?.[1];
  if (byId !== undefined) return Math.min(6, Number(byId));
  return /^title$/i.test(para.style) ? 1 : undefined;
}

/** Trim a built text and shift its marks to match. */
function trimBuilt(b: Built): Built {
  const lead = b.text.length - b.text.trimStart().length;
  const text = b.text.trim();
  const marks = b.marks
    .map((m) => ({ ref: m.ref, start: Math.max(0, m.start - lead), end: Math.min(text.length, m.end - lead) }))
    .filter((m) => m.end > m.start);
  return { text, marks };
}

export function readDocx(data: Uint8Array, options: { maxPages: number; maxUnzippedBytes?: number; timeoutMs?: number }): DocxResult {
  const timeoutMs = options.timeoutMs ?? DOCX_TIMEOUT_MS;
  const deadline = Date.now() + timeoutMs;
  let elements = 0;
  const tick = (): void => {
    elements += 1;
    if (elements > DOCX_MAX_ELEMENTS) throw new ZipError("too_large", `document.xml has more than ${DOCX_MAX_ELEMENTS} elements, over the limit`);
    if ((elements & 1023) === 0 && Date.now() > deadline) throw new ZipError("failed", `reading the .docx timed out after ${timeoutMs} ms`);
  };
  let zip: ZipReader;
  try {
    zip = new ZipReader(data, options.maxUnzippedBytes);
  } catch (error) {
    if (error instanceof ZipError) throw error;
    throw new ZipError("invalid", "not a readable .docx (not a ZIP package)");
  }
  if (!zip.has("word/document.xml")) throw new ZipError("invalid", "not a readable .docx (no word/document.xml: not a Word document)");
  const xml = zip.read("word/document.xml").toString("utf8");
  const styleInfo = styleLevels(zip.has("word/styles.xml") ? zip.read("word/styles.xml").toString("utf8") : null, tick);
  const styles = styleInfo.levels;
  if (/<!DOCTYPE|<!ENTITY/i.test(xml)) throw new ZipError("invalid", "not a readable .docx (document.xml declares a DOCTYPE or entities; refused)");

  const pages: ProtoPage[] = [];
  let lines: ProtoLine[] = [];
  let index = 0;
  const revisions: Revision[] = [];
  const pageNo = (): number => pages.length + 1;
  const newPage = (): void => {
    if (!lines.some((l) => l.segs.length > 0)) return;
    pages.push(textProto(pages.length + 1, lines));
    if (pages.length > options.maxPages) throw new ZipError("too_large", `the document has more than ${options.maxPages} pages (from its page breaks), over the limit of ${options.maxPages} (raise --max-pages to read it)`);
    lines = [];
  };
  const blank = (): void => {
    if (lines.length > 0 && lines[lines.length - 1]?.raw !== "") lines.push({ segs: [], y: -(index += 1), size: 0, bold: false, column: 0, raw: "" });
  };
  const push = (line: ProtoLine): void => {
    lines.push(line);
  };

  // Paragraph and table state. Paragraphs can nest (text boxes); tables can nest (a nested table's text joins
  // the cell it sits in).
  const paras: Para[] = [];
  const tables: { rows: Cell[][]; row: Cell[] | null; cell: Cell | null }[] = [];
  const revStack: { kind: "ins" | "del"; ref: number }[] = [];
  let pendingBreak = false;

  const startBlock = (): void => {
    if (pendingBreak) {
      newPage();
      pendingBreak = false;
    }
  };

  const buildPara = (para: Para): { current: Built; before: string; dels: { ref: number; start: number; end: number }[] } => {
    let current = "";
    let before = "";
    const marks: Built["marks"] = [];
    const dels: { ref: number; start: number; end: number }[] = [];
    for (const piece of para.pieces) {
      const t = flat(piece.text);
      if (piece.kind !== "del") {
        if (piece.kind === "ins" && piece.rev !== undefined) {
          const last = marks[marks.length - 1];
          if (last !== undefined && last.ref === piece.rev && last.end === current.length) last.end += t.length;
          else marks.push({ ref: piece.rev, start: current.length, end: current.length + t.length });
        }
        current += t;
      }
      if (piece.kind !== "ins") {
        if (piece.kind === "del" && piece.rev !== undefined) {
          const last = dels[dels.length - 1];
          if (last !== undefined && last.ref === piece.rev && last.end === before.length) last.end += t.length;
          else dels.push({ ref: piece.rev, start: before.length, end: before.length + t.length });
        }
        before += t;
      }
    }
    return { current: { text: current, marks }, before, dels };
  };

  const endPara = (): void => {
    const para = paras.pop();
    if (para === undefined) return;
    const { current, before, dels } = buildPara(para);
    const table = tables[tables.length - 1];
    const inCell = table?.cell != null;
    if (!inCell) startBlock();
    const lead = before.length - before.trimStart().length;
    for (const d of dels) {
      const rev = revisions[d.ref];
      if (rev !== undefined && rev.before === undefined) {
        rev.before = before.trim();
        rev.before_start = Math.max(0, d.start - lead);
        rev.before_end = Math.max(0, d.end - lead);
      }
      if (rev !== undefined) rev.page = pageNo();
    }
    // A paragraph inside a text box becomes its own line, before the paragraph that holds it.
    if (inCell) table?.cell?.parts.push(current);
    else emitPara(current, para);
    if (para.breakAfter) pendingBreak = true;
  };

  const emitPara = (built: Built, para: Para): void => {
    const t = trimBuilt(built);
    if (t.text === "") return;
    startBlock();
    blank();
    const line: ProtoLine = { segs: [{ text: t.text, x0: 0, x1: 90, size: 0, bold: false }], y: -(index += 1), size: 0, bold: false, column: 0, raw: t.text };
    const level = levelOf(para, styles);
    if (level !== undefined) line.headingHint = level;
    if (t.marks.length > 0) line.marks = t.marks.map((m) => ({ cell: -1, ...m }));
    for (const m of t.marks) setPage(m.ref);
    push(line);
  };

  const setPage = (ref: number): void => {
    const rev = revisions[ref];
    if (rev !== undefined) rev.page = pageNo();
  };

  const endTable = (): void => {
    const table = tables.pop();
    if (table === undefined) return;
    const parent = tables[tables.length - 1];
    if (parent?.cell != null) {
      // Nested table: its rows join the outer cell as text.
      for (const row of table.rows) parent.cell.parts.push({ text: row.map((c) => c.parts.map((p) => p.text).join(" ")).join(" "), marks: [] });
      return;
    }
    startBlock();
    blank();
    const above: string[] = [];
    for (const row of table.rows) {
      const texts: string[] = [];
      const cellMarks: NonNullable<ProtoLine["marks"]> = [];
      for (const cell of row) {
        let built: Built = { text: "", marks: [] };
        for (const part of cell.parts) {
          if (part.text.trim() === "") continue;
          const sep = built.text === "" ? "" : " ";
          built = { text: built.text + sep + part.text, marks: [...built.marks, ...part.marks.map((m) => ({ ...m, start: m.start + built.text.length + sep.length, end: m.end + built.text.length + sep.length }))] };
        }
        const t = trimBuilt(built);
        const col = texts.length;
        const text = cell.merge === "continue" && t.text === "" ? (above[col] ?? "") : t.text.replace(/\|/g, "/");
        for (const m of t.marks) cellMarks.push({ cell: col, ...m });
        texts.push(text);
        for (let k = 1; k < cell.span; k += 1) texts.push("");
      }
      texts.forEach((t, i) => {
        above[i] = t;
      });
      if (texts.every((t) => t === "")) continue;
      const line: ProtoLine = { segs: texts.map((t, i) => ({ text: t, x0: i * 100, x1: i * 100 + 90, size: 0, bold: false })), y: -(index += 1), size: 0, bold: false, column: 0 };
      if (texts.length === 1) line.raw = texts[0] ?? "";
      if (cellMarks.length > 0) line.marks = cellMarks;
      for (const m of cellMarks) setPage(m.ref);
      push(line);
    }
    blank();
  };

  const stack: string[] = [];
  let runDirectVanish: boolean | undefined;
  let runStyle: string | undefined;
  let runCounted = false;
  let hiddenRuns = 0;
  /** One entry per open ins/del/moveTo/moveFrom element: true when it pushed a revision. */
  const revOpen: boolean[] = [];
  /** Direct w:vanish wins; else the run's character style chain; else the paragraph style chain. */
  const runHidden = (): boolean => runDirectVanish ?? styleHides(styleInfo, runStyle) ?? styleHides(styleInfo, paras[paras.length - 1]?.style) ?? false;
  let inText = false;
  let inDelText = false;
  for (const token of scanXml(xml, tick)) {
    if (token.type === "text") {
      if ((inText || inDelText) && paras.length > 0) addText(token.text, inDelText ? "del" : "text");
      continue;
    }
    const { name, closing, selfClosing, attrs } = token;
    if (closing) {
      // Pop to the matching open tag (tolerates unclosed elements).
      const at = stack.lastIndexOf(name);
      if (at >= 0) stack.length = at;
      if (name === "w:t") inText = false;
      else if (name === "w:delText") inDelText = false;
      else if (name === "w:p") endPara();
      else if (name === "w:tc") {
        const table = tables[tables.length - 1];
        if (table?.cell != null && table.row !== null) table.row.push(table.cell);
        if (table !== undefined) table.cell = null;
      } else if (name === "w:tr") {
        const table = tables[tables.length - 1];
        if (table?.row != null) table.rows.push(table.row);
        if (table !== undefined) table.row = null;
      } else if (name === "w:tbl") endTable();
      else if (name === "w:ins" || name === "w:del" || name === "w:moveTo" || name === "w:moveFrom") {
        // Pop a revision only if this element's opening tag pushed one (a marker inside w:rPr did not).
        if (revOpen.pop() === true) revStack.pop();
      }
      continue;
    }
    if (!selfClosing) {
      stack.push(name);
      if (stack.length > DOCX_MAX_DEPTH) throw refused(`elements nested more than ${DOCX_MAX_DEPTH} deep`);
    }
    const para = paras[paras.length - 1];
    switch (name) {
      case "w:p":
        if (!selfClosing) paras.push({ pieces: [], breakAfter: false });
        break;
      case "w:pStyle":
        if (para !== undefined && stack.includes("w:pPr")) {
          const v = attr(attrs, "w:val");
          if (v !== undefined) para.style = v;
        }
        break;
      case "w:outlineLvl":
        if (para !== undefined && stack.includes("w:pPr")) para.outline = Number(attr(attrs, "w:val") ?? "9");
        break;
      case "w:r":
        runDirectVanish = undefined;
        runStyle = undefined;
        runCounted = false;
        break;
      case "w:vanish":
        // Hidden text is not shown to a reader of the document; it is not read (it could carry instructions).
        if (stack.includes("w:r") && !stack.includes("w:pPr")) runDirectVanish = vanishValue(attrs);
        break;
      case "w:rStyle":
        if (stack.includes("w:r") && !stack.includes("w:pPr")) runStyle = attr(attrs, "w:val");
        break;
      case "w:t":
        inText = !selfClosing;
        break;
      case "w:delText":
        inDelText = !selfClosing;
        break;
      case "w:tab":
      case "w:ptab":
        if (para !== undefined && !stack.includes("w:pPr") && !stack.includes("w:tabs")) addText(" ", "text");
        break;
      case "w:cr":
        if (para !== undefined) addText(" ", "text");
        break;
      case "w:noBreakHyphen":
        if (para !== undefined) addText("-", "text");
        break;
      case "w:br":
        if (para !== undefined) {
          if (attr(attrs, "w:type") === "page") pageBreak(para);
          else addText(" ", "text");
        }
        break;
      case "w:lastRenderedPageBreak":
        if (para !== undefined) pageBreak(para);
        break;
      case "w:tbl":
        if (!selfClosing) tables.push({ rows: [], row: null, cell: null });
        break;
      case "w:tr": {
        const table = tables[tables.length - 1];
        if (table !== undefined && !selfClosing) table.row = [];
        break;
      }
      case "w:tc": {
        const table = tables[tables.length - 1];
        if (table !== undefined && !selfClosing) table.cell = { parts: [], span: 1, merge: "none" };
        break;
      }
      case "w:gridSpan": {
        const cell = tables[tables.length - 1]?.cell;
        if (cell != null) cell.span = Math.min(50, Math.max(1, Number(attr(attrs, "w:val") ?? "1") || 1));
        break;
      }
      case "w:vMerge": {
        const cell = tables[tables.length - 1]?.cell;
        if (cell != null) cell.merge = attr(attrs, "w:val") === "restart" ? "restart" : "continue";
        break;
      }
      case "w:ins":
      case "w:moveTo":
      case "w:del":
      case "w:moveFrom": {
        // As a wrapper only: <w:ins/> inside run or row properties marks formatting or a paragraph mark.
        if (selfClosing) break;
        if (stack.slice(0, -1).some((n) => n === "w:rPr" || n === "w:pPr" || n === "w:trPr")) {
          revOpen.push(false);
          break;
        }
        revOpen.push(true);
        const kind = name === "w:ins" || name === "w:moveTo" ? "ins" : "del";
        revisions.push({ kind: kind === "ins" ? "insertion" : "deletion", author: attr(attrs, "w:author") ?? "", date: attr(attrs, "w:date") ?? "", text: "", page: pageNo() });
        revStack.push({ kind, ref: revisions.length - 1 });
        break;
      }
      default:
        break;
    }
  }
  if (paras.length > 0) while (paras.length > 0) endPara();
  while (tables.length > 0) endTable();
  if (lines.some((l) => l.segs.length > 0) || pages.length === 0) pages.push(textProto(pages.length + 1, lines));
  if (pages.length > options.maxPages) throw new ZipError("too_large", `the document has ${pages.length} pages (from its page breaks), over the limit of ${options.maxPages} (raise --max-pages to read it)`);
  for (const rev of revisions) rev.text = rev.text.replace(/\s+/g, " ").trim();
  const notes = [
    "Word document: pages are approximate, taken from the page breaks saved in the file (explicit breaks and Word's last rendered layout); headers, footers, footnotes and comments are not read.",
  ];
  if (hiddenRuns > 0) notes.push(`${hiddenRuns} run(s) of hidden text (Word's "hidden" font setting, set directly or by a style) were not read.`);
  return { pages, revisions, notes };

  function addText(text: string, kind: "text" | "del"): void {
    const para = paras[paras.length - 1];
    if (para === undefined) return;
    if (runHidden()) {
      if (!runCounted && text.trim() !== "") hiddenRuns += 1;
      runCounted = runCounted || text.trim() !== "";
      return;
    }
    const top = revStack[revStack.length - 1];
    if (kind === "del" || top?.kind === "del") {
      const ref = top?.kind === "del" ? top.ref : undefined;
      para.pieces.push(ref === undefined ? { text, kind: "del" } : { text, kind: "del", rev: ref });
      if (ref !== undefined) (revisions[ref] as Revision).text += text;
      return;
    }
    if (top?.kind === "ins") {
      para.pieces.push({ text, kind: "ins", rev: top.ref });
      (revisions[top.ref] as Revision).text += text;
      return;
    }
    para.pieces.push({ text, kind: "text" });
  }

  function pageBreak(para: Para): void {
    const hasText = para.pieces.some((p) => p.kind !== "del" && p.text.trim() !== "");
    if (hasText) para.breakAfter = true;
    else pendingBreak = true;
  }
}

function textProto(n: number, lines: ProtoLine[]): ProtoPage {
  while (lines.length > 0 && lines[lines.length - 1]?.raw === "") lines.pop();
  return { n, width: 1000, height: 1000, lines, columns: 1, status: "ok" };
}
