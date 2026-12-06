/** Parse a file into document.json, then build the tree, chunks, index and fields, and write every output. */
import { createHash } from "node:crypto";
import { existsSync, mkdirSync, readFileSync, realpathSync, rmSync, statSync, writeFileSync } from "node:fs";
import { basename, dirname, extname, join, relative, resolve, isAbsolute } from "node:path";
import type { IndexJson } from "./bm25.ts";
import { buildIndex } from "./bm25.ts";
import { buildChunks, DEFAULT_CHUNK_TOKENS } from "./chunk.ts";
import type { FieldsJson, Schema } from "./fields.ts";
import { extractFields } from "./fields.ts";
import type { ProtoPage } from "./layout.ts";
import { addressesReader, layoutPages, protoPage, removeRepeated } from "./layout.ts";
import type { Chunk, DocumentJson, TreeJson } from "./model.ts";
import { SCHEMA_VERSION, TOOL_VERSION } from "./model.ts";
import { extractPdf } from "./pdf_extract.ts";
import { PdfReadError } from "./pdf_read.ts";
import { renderReadingOrder, renderReport } from "./report.ts";
import { decodeText, htmlToMarkdown, textPage } from "./text_formats.ts";
import { buildTree } from "./tree.ts";

export interface ParseOptions {
  maxBytes: number;
  maxPages: number;
  pageTimeoutMs: number;
  maxHeapMb: number;
  boldDetection: boolean;
  /** How to read 03/04/2026; unset means such dates are flagged ambiguous and reported as weak. */
  dateOrder?: "mdy" | "dmy";
}

/** [pack default] limits for untrusted files. */
export const DEFAULT_LIMITS: ParseOptions = { maxBytes: 50 * 1024 * 1024, maxPages: 500, pageTimeoutMs: 20_000, maxHeapMb: 1536, boldDetection: true };

export class InputError extends Error {
  readonly kind: string;
  constructor(kind: string, message: string) {
    super(message);
    this.kind = kind;
  }
}

type Format = DocumentJson["source"]["format"];

function formatOf(path: string, bytes: Uint8Array): Format {
  const head = Buffer.from(bytes.subarray(0, 1024)).toString("latin1");
  if (head.includes("%PDF-")) return "pdf";
  const ext = extname(path).toLowerCase();
  if (ext === ".pdf") return "pdf";
  if (ext === ".md" || ext === ".markdown") return "markdown";
  if (ext === ".html" || ext === ".htm" || ext === ".xhtml") return "html";
  if (ext === ".txt" || ext === ".text" || ext === "") return "text";
  throw new InputError("unsupported", `unsupported file type "${ext}": give a PDF, .txt, .md or .html file (export office files to PDF first)`);
}

function emptyDoc(name: string, format: Format, bytes: Uint8Array, sha256: string, reason: string): DocumentJson {
  return {
    schema_version: SCHEMA_VERSION,
    tool: TOOL_VERSION,
    source: { name, format, bytes: bytes.byteLength, sha256 },
    status: "not_assessed",
    not_assessed_reason: reason,
    title: name,
    body_size: 0,
    pages: [],
    outline: [],
    removed: [],
    suspicious: [],
    notes: [],
    text_length: 0,
  };
}

export async function parseFile(path: string, options: ParseOptions): Promise<DocumentJson> {
  let size: number;
  try {
    const stat = statSync(path);
    if (!stat.isFile()) throw new InputError("invalid_input", `${basename(path)} is not a file`);
    size = stat.size;
  } catch (error) {
    if (error instanceof InputError) throw error;
    throw new InputError("invalid_input", `cannot read ${basename(path)}: ${(error as NodeJS.ErrnoException).code ?? "error"}`);
  }
  if (size > options.maxBytes) throw new InputError("too_large", `${basename(path)} is ${size} bytes, over the limit of ${options.maxBytes} (raise --max-bytes to read it)`);
  if (size === 0) throw new InputError("invalid_input", `${basename(path)} is empty`);
  const bytes = new Uint8Array(readFileSync(path));
  return parseBytes(basename(path), bytes, options);
}

export async function parseBytes(name: string, bytes: Uint8Array, options: ParseOptions): Promise<DocumentJson> {
  const sha256 = createHash("sha256").update(bytes).digest("hex");
  const format = formatOf(name, bytes);
  let protoPages: ProtoPage[];
  let outline: DocumentJson["outline"] = [];
  let metaTitle: string | null = null;
  const notes: string[] = [];
  let networkAttempts = 0;
  if (format === "pdf") {
    try {
      const raw = await extractPdf(bytes.slice(), options);
      protoPages = raw.pages.map(protoPage);
      outline = raw.outline;
      metaTitle = raw.title;
      if ((raw.network_attempts ?? 0) > 0) notes.push(`pdf.js tried to use the network ${raw.network_attempts} time(s); every attempt was refused.`);
      networkAttempts = raw.network_attempts ?? 0;
    } catch (error) {
      if (error instanceof PdfReadError && error.kind === "encrypted") return emptyDoc(name, format, bytes, sha256, "encrypted (needs a password; decrypt it with the owner's permission and run again)");
      if (error instanceof PdfReadError) throw new InputError(error.kind, error.message);
      throw error;
    }
  } else {
    const text = decodeText(bytes);
    if (format === "html") {
      const html = htmlToMarkdown(text);
      metaTitle = html.title === "" ? null : html.title;
      protoPages = [textPage(html.text, true)];
    } else protoPages = [textPage(text, format === "markdown")];
  }
  const removed = removeRepeated(protoPages);
  const layout = layoutPages(protoPages);
  const pages = layout.pages;
  const textChars = pages.reduce((n, p) => n + p.text.length, 0);
  const naPages = pages.filter((p) => p.status !== "ok");
  let status: DocumentJson["status"] = naPages.length === 0 ? "ok" : naPages.length === pages.length ? "not_assessed" : "partial";
  let reason: string | undefined;
  if (textChars === 0) {
    status = "not_assessed";
    reason = naPages.some((p) => (p.reason ?? "").startsWith("needs OCR")) ? "needs OCR: no text layer on any page" : "no text found";
  } else if (status === "not_assessed") reason = naPages[0]?.reason ?? "no page could be read";
  const twoColumn = pages.filter((p) => p.columns > 1).map((p) => p.n);
  if (twoColumn.length > 0) notes.push(`Two columns detected on page ${twoColumn.join(", ")}: read left column, then right.`);
  const tables = pages.flatMap((p) => p.blocks.filter((b) => b.kind === "table").map(() => p.n));
  if (tables.length > 0) notes.push(`${tables.length} table(s) on page ${[...new Set(tables)].join(", ")}; cells are separated by " | " in the text.`);
  if (naPages.length > 0 && status !== "not_assessed") notes.push(`Pages not assessed: ${naPages.map((p) => `${p.n} (${p.reason ?? ""})`).join(", ")}.`);
  if (format === "pdf" && layout.bodySize > 0) notes.push(`Body text size ${layout.bodySize} pt; headings found by size, bold font names and numbering.`);
  const firstHeading = pages[0]?.blocks.find((b) => b.kind === "heading" && b.level === 1)?.title;
  // The title lands at the top of report.md, so it is one line, capped, and never text that addresses a reader.
  let title = (firstHeading ?? metaTitle ?? name.replace(/\.[^.]+$/, "")).replace(/\s+/g, " ").trim().slice(0, 200);
  if (addressesReader(title)) {
    notes.push("The document title reads like an instruction to an automated reader; the file name is used as the title instead.");
    title = name.replace(/\.[^.]+$/, "").replace(/\s+/g, " ").slice(0, 200);
  }
  const doc: DocumentJson = {
    schema_version: SCHEMA_VERSION,
    tool: TOOL_VERSION,
    source: { name, format, bytes: bytes.byteLength, sha256 },
    status,
    title,
    body_size: layout.bodySize,
    pages,
    outline,
    removed,
    suspicious: layout.suspicious,
    notes,
    text_length: pages.reduce((n, p) => Math.max(n, p.offset + p.text.length), 0),
    network_attempts: networkAttempts,
  };
  if (reason !== undefined) doc.not_assessed_reason = reason;
  if (options.dateOrder !== undefined) doc.date_order = options.dateOrder;
  return doc;
}

export interface Built {
  tree: TreeJson;
  chunks: Chunk[];
  index: IndexJson;
  fields: FieldsJson;
}

export function buildAll(doc: DocumentJson, schema: Schema, schemaSource: string, chunkTokens = DEFAULT_CHUNK_TOKENS): Built {
  const tree = buildTree(doc);
  const chunks = buildChunks(doc, tree, chunkTokens);
  return { tree, chunks, index: buildIndex(chunks), fields: extractFields(doc, schema, schemaSource) };
}

export const OUTPUT_FILES = ["document.json", "tree.json", "chunks.jsonl", "index.json", "fields.json", "report.md", "reading_order.md"] as const;

/** Every file parse.ts or verify.ts writes into --out. */
export const KNOWN_OUTPUTS = [...OUTPUT_FILES, "verification.json"] as const;

function real(path: string): string {
  // Resolve symlinks for the deepest part of the path that exists.
  let head = resolve(path);
  const tail: string[] = [];
  while (!existsSync(head) && dirname(head) !== head) {
    tail.unshift(basename(head));
    head = dirname(head);
  }
  return join(realpathSync(head), ...tail);
}

/**
 * Make --out safe to write before anything is parsed: refuse an input inside the output folder and an output that
 * is a file, then delete the known output files so a failed run never leaves a previous document's results behind.
 */
export function prepareOutDir(outDir: string, inputPath: string): void {
  const out = real(outDir);
  const rel = relative(out, real(inputPath));
  if (rel === "" || (!rel.startsWith("..") && !isAbsolute(rel))) throw new InputError("invalid_input", "the input file is inside --out; give an output folder that does not contain the input");
  if (existsSync(out) && !statSync(out).isDirectory()) throw new InputError("invalid_input", "--out is an existing file; give a folder");
  for (const name of KNOWN_OUTPUTS) rmSync(join(out, name), { force: true });
}

export function writeOutputs(outDir: string, doc: DocumentJson, built: Built): string[] {
  mkdirSync(outDir, { recursive: true });
  const json = (value: unknown): string => `${JSON.stringify(value, null, 1)}\n`;
  writeFileSync(join(outDir, "document.json"), json(doc));
  writeFileSync(join(outDir, "tree.json"), json(built.tree));
  writeFileSync(join(outDir, "chunks.jsonl"), built.chunks.map((c) => JSON.stringify(c)).join("\n") + (built.chunks.length > 0 ? "\n" : ""));
  writeFileSync(join(outDir, "index.json"), `${JSON.stringify(built.index)}\n`);
  writeFileSync(join(outDir, "fields.json"), json(built.fields));
  writeFileSync(join(outDir, "report.md"), renderReport(doc, built.tree, built.chunks, built.fields));
  writeFileSync(join(outDir, "reading_order.md"), renderReadingOrder(doc));
  return [...OUTPUT_FILES];
}

export function readJson<T>(path: string, what: string): T {
  try {
    return JSON.parse(readFileSync(path, "utf8")) as T;
  } catch (error) {
    const code = (error as NodeJS.ErrnoException).code;
    throw new InputError("invalid_input", code === "ENOENT" ? `${what} not found: run parse.ts first` : `${what} is not valid JSON: ${(error as Error).message}`);
  }
}

export function readChunks(path: string): Chunk[] {
  let text: string;
  try {
    text = readFileSync(path, "utf8");
  } catch {
    throw new InputError("invalid_input", "chunks.jsonl not found: run parse.ts first");
  }
  return text
    .split("\n")
    .filter((l) => l.trim() !== "")
    .map((l) => JSON.parse(l) as Chunk);
}
