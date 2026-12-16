/**
 * A document another tool has already read, as a saved JSON file: Docling's document (`schema_name` "DoclingDocument")
 * and MinerU's content list or structured content. Both run on the user's own machine. Each page becomes one page of
 * Markdown, as a Firecrawl response does; headers, footers and page numbers are left out. The shapes follow the
 * published schema and docs (see references/sources.md); no code from either project is used. Reads text only. Pure.
 */
import { FirecrawlError } from "./firecrawl.ts";
import type { ProtoPage } from "./layout.ts";
import { htmlToMarkdown, textPage } from "./text_formats.ts";

type Obj = Record<string, unknown>;
const obj = (v: unknown): Obj => (typeof v === "object" && v !== null && !Array.isArray(v) ? (v as Obj) : {});
const list = (v: unknown): unknown[] => (Array.isArray(v) ? v : []);
const str = (v: unknown): string => (typeof v === "string" ? v.replace(/\r\n?/g, "\n").replace(/\u0000/g, "") : "");
const bad = (message: string): never => {
  throw new FirecrawlError("invalid_input", message);
};

export interface Converted {
  tool: "Docling" | "MinerU";
  pages: ProtoPage[];
  title: string | null;
  notes: string[];
}

/** Which tool wrote this JSON, or null when neither did. */
export function convertedBy(raw: unknown): "docling" | "mineru" | null {
  const top = obj(raw);
  if (top["schema_name"] === "DoclingDocument") return "docling";
  if (Array.isArray(raw) && raw.length > 0 && raw.every((one) => typeof obj(one)["page_idx"] === "number" && typeof obj(one)["type"] === "string")) return "mineru";
  const pages = list(top["pages"]);
  if (pages.length > 0 && pages.every((one) => typeof obj(one)["page_idx"] === "number" && Array.isArray(obj(one)["blocks"]))) return "mineru";
  return null;
}

const oneLine = (text: string): string => text.replace(/\s+/g, " ").trim();
const pipeRow = (cells: string[]): string => `| ${cells.map((c) => oneLine(c).replace(/\|/g, "/")).join(" | ")} |`;

function toPages(byPage: Map<number, string[]>, last: number, maxPages: number, tool: string): ProtoPage[] {
  if (last > maxPages) throw new FirecrawlError("too_many_pages", `the ${tool} file has page ${last}, over the limit of ${maxPages} (raise --max-pages to read it)`);
  const pages: ProtoPage[] = [];
  for (let n = 1; n <= last; n += 1) {
    const parts = byPage.get(n);
    if (parts === undefined || parts.join("").trim() === "") pages.push({ n, width: 1000, height: 1000, lines: [], columns: 1, status: "not_assessed", reason: `no text for this page in the ${tool} file` });
    else pages.push({ ...textPage(parts.join("\n\n"), true), n });
  }
  return pages;
}

const pageNumber = (value: unknown, least: number, where: string): number => {
  if (typeof value !== "number" || !Number.isInteger(value) || value < least) return bad(`${where} must be a whole number from ${least}`);
  return value;
};

// ---------------------------------------------------------------- Docling

/** The table on its grid: a cell over several columns fills the first, one over several rows repeats, as for HTML. */
function doclingTable(item: Obj): string {
  const data = obj(item["data"]);
  const cells = list(data["table_cells"]).map(obj);
  const grid: string[][] = [];
  for (const cell of cells) {
    const at = (key: string): number => (typeof cell[key] === "number" && Number.isInteger(cell[key]) && (cell[key] as number) >= 0 && (cell[key] as number) <= 2000 ? (cell[key] as number) : bad(`a table cell's ${key} must be a whole number up to 2000`));
    const col = at("start_col_offset_idx");
    for (let row = at("start_row_offset_idx"); row < at("end_row_offset_idx"); row += 1) {
      const line = (grid[row] ??= []);
      line[col] = str(cell["text"]);
    }
  }
  const width = Math.max(0, ...grid.filter((r) => r !== undefined).map((r) => r.length));
  return grid.filter((r) => r !== undefined).map((r) => pipeRow(Array.from({ length: width }, (_, i) => r[i] ?? ""))).join("\n");
}

export function readDocling(raw: unknown, maxPages: number): Converted {
  const top = obj(raw);
  const notes: string[] = [];
  const byPage = new Map<number, string[]>();
  let last = 0;
  for (const key of Object.keys(obj(top["pages"]))) last = Math.max(last, /^\d{1,6}$/.test(key) ? Number(key) : 0);
  let current = 1;
  let placed = 0;
  let unplaced = 0;
  let title: string | null = null;
  const seen = new Set<string>();
  const resolve = (ref: string): { kind: string; item: Obj } | null => {
    const m = /^#\/(texts|tables|groups|pictures|key_value_items|form_items|field_regions|field_items)\/(\d{1,7})$/.exec(ref);
    if (m === null) return null;
    const item = list(top[m[1] as string])[Number(m[2])];
    return item === undefined ? null : { kind: m[1] as string, item: obj(item) };
  };
  const put = (item: Obj, text: string): void => {
    if (text.trim() === "") return;
    const prov = obj(list(item["prov"])[0]);
    if (prov["page_no"] !== undefined) {
      current = pageNumber(prov["page_no"], 1, "page_no");
      placed += 1;
    } else unplaced += 1;
    last = Math.max(last, current);
    byPage.set(current, [...(byPage.get(current) ?? []), text]);
  };
  // Reading order is the body's tree, depth first; an explicit stack, so a deep file cannot overflow the call stack.
  const stack = list(obj(top["body"])["children"]).map((c) => str(obj(c)["$ref"])).reverse();
  while (stack.length > 0) {
    const ref = stack.pop() as string;
    if (seen.has(ref)) continue;
    seen.add(ref);
    const hit = resolve(ref);
    if (hit === null) {
      notes.push(`Docling refers to ${oneLine(ref).slice(0, 60)}, which the file does not hold.`);
      continue;
    }
    const { kind, item } = hit;
    if (item["content_layer"] !== undefined && item["content_layer"] !== "body") continue;
    if (kind === "texts") {
      const text = str(item["text"]) || str(item["orig"]);
      const label = item["label"];
      if (label === "title") {
        title ??= oneLine(text);
        put(item, `# ${oneLine(text)}`);
      } else if (label === "section_header") {
        const level = typeof item["level"] === "number" ? Math.min(6, Math.max(1, Math.trunc(item["level"]) + 1)) : 2;
        put(item, `${"#".repeat(level)} ${oneLine(text)}`);
      } else if (label === "list_item") put(item, `${str(item["marker"]) || "-"} ${text}`);
      else if (label !== "page_header" && label !== "page_footer") put(item, text);
    } else if (kind === "tables") put(item, doclingTable(item));
    else if (kind === "pictures") notes.push("The file holds a picture; text Docling read inside it is kept, and the picture itself is not looked at.");
    else if (kind === "key_value_items" || kind === "form_items" || kind.startsWith("field_")) notes.push("The file holds form fields Docling keeps apart from the text; check them in the original.");
    stack.push(...list(item["children"]).map((c) => str(obj(c)["$ref"])).reverse());
  }
  if (last === 0) bad("the Docling file holds no text");
  if (placed === 0) notes.push("The Docling file gives no page numbers (it was made from a format without pages), so everything is cited as page 1.");
  else if (unplaced > 0) notes.push(`${unplaced} part(s) had no page number in the Docling file and are cited on the page of the part before.`);
  return { tool: "Docling", pages: toPages(byPage, last, maxPages, "Docling"), title, notes: [...new Set(notes)] };
}

// ---------------------------------------------------------------- MinerU

/** MinerU writes inline Markdown: take off bold marks and backslash escapes, which are not the document's words. */
const plain = (text: string): string => text.replace(/\*\*/g, "").replace(/\\([\\`*_{}\[\]()#+.!|~$-])/g, "$1");
const LEFT_OUT = new Set(["header", "footer", "page_number", "aside_text", "image", "chart", "seal"]);

/** A table as MinerU gives it: HTML, or a Markdown pipe table. */
const tableText = (text: string): string => (/<table\b/i.test(text) ? htmlToMarkdown(text).text : text);
const captions = (value: unknown): string[] => list(value).map((c) => plain(typeof c === "string" ? c : str(obj(c)["content"]))).filter((c) => c.trim() !== "");

function mineruBlock(block: Obj): string {
  const type = str(block["type"]);
  if (LEFT_OUT.has(type)) return "";
  if (type === "table") {
    const body = tableText(str(block["table_body"]) || str(block["content"]));
    return [...captions(block["table_caption"] ?? block["captions"]), body, ...captions(block["table_footnote"] ?? block["footnotes"])].filter((x) => x.trim() !== "").join("\n\n");
  }
  if (Array.isArray(block["list_items"])) return list(block["list_items"]).map((one) => plain(str(one))).join("\n");
  const text = plain(str(block["text"]) || str(block["code_body"]) || str(block["content"]));
  const level = block["text_level"] ?? block["level"];
  const heading = type === "doc_title" || type === "paragraph_title" || block["text_level"] !== undefined;
  return heading && text.trim() !== "" ? `${"#".repeat(typeof level === "number" ? Math.min(6, Math.max(1, Math.trunc(level))) : 1)} ${oneLine(text)}` : text;
}

export function readMineru(raw: unknown, maxPages: number): Converted {
  const blocks = Array.isArray(raw)
    ? raw.map((one) => ({ page: obj(one)["page_idx"], block: obj(one) }))
    : list(obj(raw)["pages"]).flatMap((page) => list(obj(page)["blocks"]).map((block) => ({ page: obj(page)["page_idx"], block: obj(block) })));
  const byPage = new Map<number, string[]>();
  let last = Array.isArray(raw) ? 0 : Math.max(0, ...list(obj(raw)["pages"]).map((page) => pageNumber(obj(page)["page_idx"], 0, "page_idx") + 1));
  let pictures = 0;
  let title: string | null = null;
  for (const { page, block } of blocks) {
    const n = pageNumber(page, 0, "page_idx") + 1; // MinerU counts pages from 0.
    last = Math.max(last, n);
    if (["image", "chart", "seal"].includes(str(block["type"])) || (block["type"] === "table" && mineruBlock(block) === "")) pictures += 1;
    const text = mineruBlock(block);
    if (text.trim() === "") continue;
    if (title === null && (block["type"] === "doc_title" || block["text_level"] === 1)) title = oneLine(text.replace(/^#+\s*/, ""));
    byPage.set(n, [...(byPage.get(n) ?? []), text]);
  }
  const notes = pictures === 0 ? [] : [`${pictures} picture(s), or tables MinerU kept only as a picture, are not read; check them in the original.`];
  return { tool: "MinerU", pages: toPages(byPage, last, maxPages, "MinerU"), title, notes };
}
