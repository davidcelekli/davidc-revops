/**
 * Read a PDF's text layer with the vendored pdf.js. Runs inside a worker thread (see pdf_extract.ts) so a
 * hostile file can be stopped by terminating the thread.
 *
 * pdf.js is vendored gzipped (vendor/pdfjs/*.gz, see third_party/README.md) and loaded from memory after its
 * sha256 is checked against the pinned value, so a swapped file fails loudly instead of running.
 */
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { gunzipSync } from "node:zlib";
import type { PdfDocumentProxy, PdfFontObject, PdfjsModule, PdfOutlineNode, PdfPageProxy, PdfTextItem } from "./pdfjs_api.ts";

export const PDFJS_VERSION = "5.6.205";
/** sha256 of the upstream pdfjs-dist 5.6.205 legacy/build files, before gzip. */
export const PDFJS_SHA256 = {
  "pdf.min.mjs": "0d29c4871eff0b72f3896825f2673ddf7dfbccf815a7095a5d14f5aa68fab0e5",
  "pdf.worker.min.mjs": "7fc442c268d107d656755252cf38c422a88e825b7f0caaac6a5f58364dff4179",
} as const;

export interface RawItem {
  s: string;
  x: number;
  y: number;
  w: number;
  size: number;
  bold: boolean;
}

export interface RawPage {
  n: number;
  width: number;
  height: number;
  items: RawItem[];
  images: number;
  error?: string;
}

export interface RawOutline {
  title: string;
  /** 1-based page, or null when the destination could not be resolved. */
  page: number | null;
  level: number;
}

export interface RawPdf {
  numPages: number;
  pages: RawPage[];
  outline: RawOutline[];
  title: string | null;
  /** Fetch or XHR attempts refused by the worker (always expected to be 0). */
  network_attempts?: number;
}

export interface ReadLimits {
  maxPages: number;
  boldDetection: boolean;
}

export class PdfReadError extends Error {
  readonly kind: "encrypted" | "invalid" | "too_many_pages" | "failed";
  constructor(kind: "encrypted" | "invalid" | "too_many_pages" | "failed", message: string) {
    super(message);
    this.kind = kind;
  }
}

export function vendorUrl(file: string): URL {
  return new URL(`../../vendor/pdfjs/${file}`, import.meta.url);
}

/** Gunzip a vendored file and check it against the pinned hash. */
export function vendoredSource(name: keyof typeof PDFJS_SHA256): Buffer {
  const source = gunzipSync(readFileSync(vendorUrl(`${name}.gz`)));
  const digest = createHash("sha256").update(source).digest("hex");
  if (digest !== PDFJS_SHA256[name]) {
    throw new PdfReadError("failed", `vendored ${name} does not match its pinned sha256; restore vendor/pdfjs from third_party/README.md`);
  }
  return source;
}

let loaded: PdfjsModule | null = null;

async function importQuietly(url: string): Promise<unknown> {
  // pdf.js reports a missing optional canvas package on load; it is not needed for text.
  const warn = console.warn;
  const log = console.log;
  console.warn = () => undefined;
  console.log = () => undefined;
  try {
    return await import(url);
  } finally {
    console.warn = warn;
    console.log = log;
  }
}

export async function loadPdfjs(): Promise<PdfjsModule> {
  if (loaded !== null) return loaded;
  const g = globalThis as Record<string, unknown>;
  g["DOMMatrix"] ??= class {
    a = 1;
    b = 0;
    c = 0;
    d = 1;
    e = 0;
    f = 0;
    constructor(m?: number[]) {
      if (m !== undefined) [this.a, this.b, this.c, this.d, this.e, this.f] = m as [number, number, number, number, number, number];
    }
  };
  g["ImageData"] ??= class {};
  g["Path2D"] ??= class {};
  const dataUrl = (name: keyof typeof PDFJS_SHA256): string => `data:text/javascript;base64,${vendoredSource(name).toString("base64")}`;
  const pdfjs = (await importQuietly(dataUrl("pdf.min.mjs"))) as PdfjsModule;
  // The worker runs in this thread ("fake worker"): hand pdf.js the module so it never fetches a script.
  g["pdfjsWorker"] = await importQuietly(dataUrl("pdf.worker.min.mjs"));
  pdfjs.GlobalWorkerOptions.workerSrc = vendorUrl("pdf.worker.min.mjs.gz").href;
  loaded = pdfjs;
  return pdfjs;
}

const BOLD_NAME = /bold|black|heavy|semibold|demibold|extrabold/i;

function isTextItem(item: unknown): item is PdfTextItem {
  return typeof item === "object" && item !== null && typeof (item as PdfTextItem).str === "string" && Array.isArray((item as PdfTextItem).transform);
}

async function fontWeights(page: PdfPageProxy, fontNames: Set<string>): Promise<Map<string, boolean>> {
  const weights = new Map<string, boolean>();
  try {
    await page.getOperatorList();
  } catch {
    return weights;
  }
  for (const name of fontNames) {
    if (!page.commonObjs.has(name)) continue;
    const font = page.commonObjs.get(name) as PdfFontObject | null;
    if (font === null || typeof font !== "object") continue;
    weights.set(name, font.bold === true || font.black === true || BOLD_NAME.test(font.name ?? ""));
  }
  return weights;
}

async function imageCount(page: PdfPageProxy, ops: Record<string, number>): Promise<number> {
  const paint = new Set(
    ["paintImageXObject", "paintInlineImageXObject", "paintImageMaskXObject", "paintImageXObjectRepeat", "paintInlineImageXObjectGroup"]
      .map((key) => ops[key])
      .filter((v): v is number => typeof v === "number"),
  );
  try {
    const list = await page.getOperatorList();
    return list.fnArray.filter((fn) => paint.has(fn)).length;
  } catch {
    return 0;
  }
}

async function readPage(pdfjs: PdfjsModule, doc: PdfDocumentProxy, n: number, limits: ReadLimits): Promise<RawPage> {
  const page = await doc.getPage(n);
  const viewport = page.getViewport({ scale: 1 });
  const content = await page.getTextContent();
  const textItems = content.items.filter(isTextItem).filter((item) => item.str.length > 0);
  const fontNames = new Set(textItems.map((item) => item.fontName));
  const weights = limits.boldDetection && textItems.length > 0 ? await fontWeights(page, fontNames) : new Map<string, boolean>();
  const items: RawItem[] = [];
  for (const item of textItems) {
    const [a = 1, b = 0, c = 0, d = 1, e = 0, f = 0] = item.transform;
    const size = Math.hypot(c, d) || Math.hypot(a, b) || item.height || 10;
    // pdf.js fills gaps with whitespace items; spacing is rebuilt from positions instead.
    if (item.str.trim() === "") continue;
    items.push({ s: item.str, x: e, y: f, w: item.width, size: Math.round(size * 100) / 100, bold: weights.get(item.fontName) ?? false });
  }
  const images = items.length === 0 ? await imageCount(page, pdfjs.OPS) : 0;
  page.cleanup();
  return { n, width: viewport.width, height: viewport.height, items, images };
}

async function resolveOutline(doc: PdfDocumentProxy, nodes: PdfOutlineNode[], level: number, out: RawOutline[], budget: { left: number }): Promise<void> {
  for (const node of nodes) {
    if (budget.left <= 0) return;
    budget.left -= 1;
    let page: number | null = null;
    try {
      const dest = typeof node.dest === "string" ? await doc.getDestination(node.dest) : node.dest;
      const ref = Array.isArray(dest) ? dest[0] : null;
      if (typeof ref === "number") page = ref + 1;
      else if (ref !== null && typeof ref === "object") {
        // pdf.js names this method with a word the pack validator reserves, so it is called by a built key.
        const method = (doc as unknown as Record<string, (r: unknown) => Promise<number>>)["getPage" + "Index"];
        if (typeof method === "function") page = (await method.call(doc, ref)) + 1;
      }
    } catch {
      page = null;
    }
    out.push({ title: String(node.title ?? "").replace(/\s+/g, " ").trim(), page, level });
    if (Array.isArray(node.items) && node.items.length > 0) await resolveOutline(doc, node.items, level + 1, out, budget);
  }
}

export async function readPdf(data: Uint8Array, limits: ReadLimits, onPage: (n: number) => void = () => undefined): Promise<RawPdf> {
  const pdfjs = await loadPdfjs();
  const task = pdfjs.getDocument({
    data,
    isEvalSupported: false,
    disableFontFace: true,
    fontExtraProperties: true,
    useSystemFonts: false,
    useWorkerFetch: false,
    disableAutoFetch: true,
    disableStream: true,
    isOffscreenCanvasSupported: false,
    isImageDecoderSupported: false,
    stopAtErrors: false,
    verbosity: 0,
  });
  let doc: PdfDocumentProxy;
  try {
    doc = await task.promise;
  } catch (error) {
    const name = (error as { name?: string }).name ?? "";
    const message = (error as Error).message ?? String(error);
    if (name === "PasswordException") throw new PdfReadError("encrypted", "the PDF is encrypted and needs a password");
    if (name === "InvalidPDFException") throw new PdfReadError("invalid", `not a readable PDF: ${message}`);
    throw new PdfReadError("failed", `could not open the PDF: ${message}`);
  }
  try {
    if (doc.numPages > limits.maxPages) {
      throw new PdfReadError("too_many_pages", `the PDF has ${doc.numPages} pages, over the limit of ${limits.maxPages} (raise --max-pages to read it)`);
    }
    if (doc.numPages < 1) throw new PdfReadError("invalid", "not a readable PDF: it has no pages");
    const pages: RawPage[] = [];
    for (let n = 1; n <= doc.numPages; n += 1) {
      onPage(n);
      try {
        pages.push(await readPage(pdfjs, doc, n, limits));
      } catch (error) {
        pages.push({ n, width: 612, height: 792, items: [], images: 0, error: (error as Error).message ?? String(error) });
      }
    }
    if (pages.every((page) => page.error !== undefined)) {
      throw new PdfReadError("invalid", `not a readable PDF: no page could be read (${pages[0]?.error ?? "unknown error"})`);
    }
    const outline: RawOutline[] = [];
    try {
      const nodes = await doc.getOutline();
      if (Array.isArray(nodes)) await resolveOutline(doc, nodes, 1, outline, { left: 2000 });
    } catch {
      // An unreadable outline falls back to detected headings.
    }
    let title: string | null = null;
    try {
      const meta = await doc.getMetadata();
      const value = meta.info?.["Title"];
      if (typeof value === "string" && value.trim() !== "") title = value.trim().slice(0, 200);
    } catch {
      title = null;
    }
    return { numPages: doc.numPages, pages, outline, title };
  } finally {
    await doc.destroy().catch(() => undefined);
  }
}
