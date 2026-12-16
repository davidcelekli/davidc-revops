/**
 * Text recognition run on the user's own machine, with a position for each piece of text: the JSON `ocr_mac.swift`
 * writes, or Tesseract's TSV. The positions go through the same layout step as a PDF's, so tables and columns are
 * found the same way. Pure.
 *
 * JSON: {"format": "revops-ocr@1", "engine": "...", "pages": [{"page": 1, "width": 612, "height": 792,
 *        "items": [{"text": "...", "x": 72, "y": 90, "w": 120, "h": 11, "confidence": 0.98}]}]}; x, y from the top left;
 * confidence may be left out.
 */
import { FirecrawlError } from "./firecrawl.ts";
import type { ProtoPage } from "./layout.ts";
import { protoPage } from "./layout.ts";
import type { RawItem, RawPage } from "./pdf_read.ts";

const bad = (message: string): never => {
  throw new FirecrawlError("invalid_input", message);
};
/** [pack default] Text the engine itself was unsure of is named in the notes below this confidence. */
const LOW = 0.5;

interface Piece { text: string; x: number; y: number; w: number; h: number; confidence?: number }
interface OcrPage { page: number; width: number; height: number; pieces: Piece[] }
export interface Positioned { pages: ProtoPage[]; notes: string[] }

export const isOcrJson = (raw: unknown): boolean => (raw as { format?: unknown } | null)?.format === "revops-ocr@1";

const median = (values: number[]): number => [...values].sort((a, b) => a - b)[Math.floor(values.length / 2)] ?? 10;

/** [pack default] The tilt looked for, in degrees either way. Past this, rows could line up with the row above by chance. */
const MAX_TILT = 2;

/**
 * Takes out the tilt of a scan: at 0.7 degrees the last column of a table sits half a line above the first, and its
 * rows fall apart. The tilt is the one at which most side-by-side pieces sit level; a page where none sits clearly
 * better than as it is, is left alone. A tilted line's box is also taller than its text, by its width times the slope.
 */
function straighten(page: OcrPage): OcrPage {
  const usual = median(page.pieces.map((p) => p.h));
  const at = page.pieces.slice(0, 3000).map((p) => ({ x: p.x + p.w / 2, y: p.y + p.h / 2, from: p.x, to: p.x + p.w })).sort((a, b) => a.y - b.y);
  // Side-by-side neighbours only, near enough in height to share a row at the largest tilt.
  const reach = usual + page.width * Math.tan((MAX_TILT * Math.PI) / 180);
  const pairs: { dx: number; dy: number }[] = [];
  for (let i = 0; i < at.length && pairs.length < 200_000; i += 1) {
    for (let j = i + 1; j < at.length; j += 1) {
      const a = at[i] as (typeof at)[number];
      const b = at[j] as (typeof at)[number];
      if (b.y - a.y > reach) break;
      if (a.to <= b.from || b.to <= a.from) pairs.push({ dx: b.x - a.x, dy: b.y - a.y });
    }
  }
  const level = (slope: number): number => pairs.reduce((n, p) => n + Math.max(0, 1 - Math.abs(p.dy + p.dx * slope) / (usual * 0.25)), 0);
  const asIs = level(0);
  let best = { slope: 0, score: asIs };
  for (let step = 1; step <= MAX_TILT * 20; step += 1) {
    for (const sign of [1, -1]) {
      const slope = Math.tan((sign * step * 0.05 * Math.PI) / 180);
      const score = level(slope);
      if (score > best.score * 1.02) best = { slope, score };
    }
  }
  if (best.slope === 0 || best.score < asIs * 1.15 + 1) return page;
  return { ...page, pieces: page.pieces.map((p) => {
    const h = Math.max(p.h * 0.5, p.h - p.w * Math.abs(best.slope));
    const middle = p.y + p.h / 2 + (p.x + p.w / 2) * best.slope;
    return { ...p, h, y: middle - h / 2 };
  }) };
}

/**
 * Recognised boxes vary a little in height from line to line. Heights close to the page's usual one are set to it, so
 * that the noise does not make headings; pages are scaled to 612 wide, the scale the layout step's distances fit.
 */
function rawPage(tilted: OcrPage): RawPage {
  const page = straighten(tilted);
  const scale = 612 / page.width;
  const usual = median(page.pieces.map((p) => p.h * scale));
  const items = page.pieces.map((p): RawItem => {
    const h = p.h * scale;
    const size = h > usual * 1.35 ? h : usual;
    // The bottom edge of neighbours on a row differs by descenders; the middle is steadier.
    return { s: p.text, x: p.x * scale, y: (page.height - p.y - p.h / 2) * scale, w: p.w * scale, size: Math.round(size * 0.62 * 10) / 10, bold: false };
  });
  return { n: page.page, width: 612, height: page.height * scale, items, images: items.length === 0 ? 1 : 0 };
}

function finish(pages: OcrPage[], maxPages: number, engine: string): Positioned {
  if (pages.length === 0) bad("the text recognition file holds no page");
  const last = Math.max(...pages.map((p) => p.page));
  if (last > maxPages) throw new FirecrawlError("too_many_pages", `the file has page ${last}, over the limit of ${maxPages} (raise --max-pages to read it)`);
  const out: ProtoPage[] = [];
  for (let n = 1; n <= last; n += 1) {
    const page = pages.find((p) => p.page === n);
    out.push(page === undefined ? { n, width: 612, height: 792, lines: [], columns: 1, status: "not_assessed", reason: "not in the text recognition file" }
      : page.pieces.length === 0 ? { n, width: 612, height: 792, lines: [], columns: 1, status: "not_assessed", reason: "text recognition found no text on this page" } : protoPage(rawPage(page)));
  }
  const unsure = pages.flatMap((p) => p.pieces.filter((one) => one.confidence !== undefined && one.confidence < LOW).map((one) => `"${one.text.slice(0, 40)}" (page ${p.page})`));
  const notes = unsure.length === 0 ? [] : [`${engine} was unsure of ${unsure.length} piece(s) of text: ${unsure.slice(0, 5).join(", ")}${unsure.length > 5 ? " and more" : ""}; read them on the scan.`];
  return { pages: out, notes };
}

export function readOcrJson(raw: unknown, maxPages: number): Positioned {
  const top = raw as { engine?: unknown; pages?: unknown };
  if (!Array.isArray(top.pages)) return bad("the text recognition file has no pages list");
  const seen = new Set<number>();
  const pages = top.pages.map((one: unknown, i): OcrPage => {
    const p = (typeof one === "object" && one !== null ? one : {}) as Record<string, unknown>;
    const num = (v: unknown, where: string, least: number): number => (typeof v === "number" && Number.isFinite(v) && v >= least && v < 1e6 ? v : bad(`${where} must be a number from ${least}`));
    const n = num(p["page"], `pages[${i}].page`, 1);
    if (!Number.isInteger(n) || seen.has(n)) bad(`pages[${i}].page must be a whole number given once`);
    seen.add(n);
    if (!Array.isArray(p["items"])) bad(`pages[${i}].items must be a list`);
    return {
      page: n, width: num(p["width"], `pages[${i}].width`, 1), height: num(p["height"], `pages[${i}].height`, 1),
      pieces: (p["items"] as unknown[]).map((item, k): Piece => {
        const o = (typeof item === "object" && item !== null ? item : {}) as Record<string, unknown>;
        const where = `pages[${i}].items[${k}]`;
        if (typeof o["text"] !== "string") bad(`${where}.text must be text`);
        return { text: (o["text"] as string).replace(/\s+/g, " ").replace(/\u0000/g, "").trim(), x: num(o["x"], `${where}.x`, -100), y: num(o["y"], `${where}.y`, -100), w: num(o["w"], `${where}.w`, 0), h: num(o["h"], `${where}.h`, 0.1), ...(typeof o["confidence"] === "number" ? { confidence: o["confidence"] } : {}) };
      }).filter((piece) => piece.text !== ""),
    };
  });
  return finish(pages, maxPages, typeof top.engine === "string" ? top.engine.replace(/\s+/g, " ").slice(0, 60) : "The engine");
}

const TSV_HEADER = "level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext";
export const isTesseractTsv = (text: string): boolean => text.startsWith(TSV_HEADER);

/** Tesseract's TSV: level 1 rows are pages, level 5 rows words, positions in pixels, confidence 0-100. */
export function readTesseractTsv(text: string, maxPages: number): Positioned {
  if (!isTesseractTsv(text)) bad("the .tsv file is not Tesseract's output (its first line names the columns level, page_num, ... conf, text)");
  const pages = new Map<number, OcrPage>();
  text.split("\n").slice(1).forEach((row, i) => {
    if (row.trim() === "") return;
    const cells = row.split("\t");
    const [level, page, , , , , left, top, width, height, conf] = cells.slice(0, 11).map(Number) as number[];
    if ([level, page, left, top, width, height].some((n) => n === undefined || !Number.isFinite(n)) || !Number.isInteger(page) || (page as number) < 1) bad(`line ${i + 2} of the .tsv file does not read`);
    if (level === 1) pages.set(page as number, { page: page as number, width: Math.max(1, width as number), height: Math.max(1, height as number), pieces: [] });
    if (level !== 5) return;
    const word = cells.slice(11).join(" ").trim();
    if (word === "" || (height as number) <= 0) return;
    const on = pages.get(page as number) ?? bad(`line ${i + 2} of the .tsv file is on page ${page}, which has no page row`);
    on.pieces.push({ text: word, x: left as number, y: top as number, w: width as number, h: height as number, confidence: (conf as number) / 100 });
  });
  return finish([...pages.values()], maxPages, "Tesseract");
}
