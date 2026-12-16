/**
 * A saved Firecrawl parse or scrape response as input, for a scanned PDF that was OCR'd there with the user's
 * consent. The shape (Firecrawl API v2 `Document`, `pages` present only when the PDF parser's `pages` option is on):
 * `{success, data: {markdown, pages: [{pageNumber, markdown}], metadata: {title}}}`, or the bare `data` object.
 * Each page's markdown becomes one page; page numbers missing from the response are pages not assessed. This module
 * reads a file; it makes no network call. Pure.
 */
import type { ProtoPage } from "./layout.ts";
import { textPage } from "./text_formats.ts";

export class FirecrawlError extends Error {
  readonly kind: "invalid_input" | "too_many_pages";
  constructor(kind: FirecrawlError["kind"], message: string) {
    super(message);
    this.kind = kind;
  }
}

export interface FirecrawlPages {
  pages: ProtoPage[];
  title: string | null;
}

export function readFirecrawl(text: string, maxPages: number): FirecrawlPages {
  let raw: unknown;
  try {
    raw = JSON.parse(text);
  } catch (error) {
    throw new FirecrawlError("invalid_input", `the JSON input is not valid JSON: ${(error as Error).message}`);
  }
  const top = (typeof raw === "object" && raw !== null ? raw : {}) as Record<string, unknown>;
  const data = (typeof top["data"] === "object" && top["data"] !== null ? top["data"] : top) as Record<string, unknown>;
  const list = data["pages"];
  if (!Array.isArray(list)) {
    if (typeof data["markdown"] === "string") throw new FirecrawlError("invalid_input", "the Firecrawl response has no per-page text, so nothing could be cited by page: parse again with the PDF parser's pages: true option");
    throw new FirecrawlError("invalid_input", "the JSON input is not a Firecrawl parse or scrape response with per-page text ({data: {pages: [{pageNumber, markdown}]}}), and not one of the other JSON files read here: Docling's document JSON, MinerU's content_list.json or structured content, or revops-ocr@1");
  }
  const byNumber = new Map<number, string>();
  list.forEach((item, i) => {
    const o = (typeof item === "object" && item !== null ? item : {}) as Record<string, unknown>;
    const n = o["pageNumber"];
    if (typeof n !== "number" || !Number.isInteger(n) || n < 1) throw new FirecrawlError("invalid_input", `pages[${i}].pageNumber must be a whole number from 1`);
    if (typeof o["markdown"] !== "string") throw new FirecrawlError("invalid_input", `pages[${i}].markdown must be text`);
    if (n > maxPages) throw new FirecrawlError("too_many_pages", `the response has page ${n}, over the limit of ${maxPages} (raise --max-pages to read it)`);
    if (byNumber.has(n)) throw new FirecrawlError("invalid_input", `page ${n} appears twice in the response`);
    byNumber.set(n, o["markdown"].replace(/\r\n?/g, "\n").replace(/\u0000/g, ""));
  });
  const last = Math.max(0, ...byNumber.keys());
  const pages: ProtoPage[] = [];
  for (let n = 1; n <= last; n += 1) {
    const markdown = byNumber.get(n);
    if (markdown === undefined) {
      pages.push({ n, width: 1000, height: 1000, lines: [], columns: 1, status: "not_assessed", reason: "not in the OCR response" });
      continue;
    }
    pages.push({ ...textPage(markdown, true), n });
  }
  const meta = (typeof data["metadata"] === "object" && data["metadata"] !== null ? data["metadata"] : {}) as Record<string, unknown>;
  const title = typeof meta["title"] === "string" && meta["title"].trim() !== "" ? meta["title"] : typeof data["title"] === "string" ? data["title"] : null;
  return { pages, title };
}
