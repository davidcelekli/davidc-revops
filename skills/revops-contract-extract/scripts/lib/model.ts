/** Shared shapes of document.json, tree.json and chunks.jsonl. Offsets are UTF-16 code units, end-exclusive. */

export const SCHEMA_VERSION = 1;
export const TOOL_VERSION = "revops-contract-extract 1.0.0";

export interface Cell {
  text: string;
  /** Page-local span. */
  start: number;
  end: number;
  /** Column index in the table it belongs to (set on table rows). */
  col?: number;
}

export interface Line {
  text: string;
  start: number;
  end: number;
  x: number;
  y: number;
  size: number;
  bold: boolean;
  /** 0 full width, 1 left column, 2 right column. */
  column: number;
  cells?: Cell[];
  /** Reads like an instruction to an AI system: kept as content, never used for a field. */
  suspicious?: boolean;
  /** A line of a printed table of contents: kept as content, never used for a field or a search hit. */
  toc?: boolean;
}

export interface TableInfo {
  /** Header cells. On a continuation part, the header of the part where the table starts. */
  header: string[];
  /** Line indices of the rows, header first (a continuation part starts with data, or with a repeated header). */
  rows: number[];
  /** A table that breaks across pages: every page it is on, set on each part. */
  pages?: number[];
  /** This part continues the table in that block (index into the page's blocks). */
  continues_from?: { page: number; block: number };
  /** The table goes on in that block on the next page. */
  continued_on?: { page: number; block: number };
  /** This continuation part starts with a copy of the header row; it is not data. */
  repeated_header?: boolean;
}

export interface Block {
  kind: "heading" | "paragraph" | "table";
  start: number;
  end: number;
  /** Indices into the page's lines. */
  lines: number[];
  level?: number;
  title?: string;
  numbering?: string;
  table?: TableInfo;
}

export interface Page {
  n: number;
  width: number;
  height: number;
  status: "ok" | "not_assessed";
  reason?: string;
  /** Canonical text of the page: what reading_order.md shows and what every span indexes into. */
  text: string;
  /** Offset of this page's text in the whole-document text (pages joined by a blank line). */
  offset: number;
  columns: number;
  lines: Line[];
  blocks: Block[];
  /** The page number printed on the page, worked out from a printed table of contents (PDF page minus offset). */
  page_label?: string;
}

export interface OutlineEntry {
  title: string;
  page: number | null;
  level: number;
}

export interface TocEntry {
  title: string;
  /** Page number as printed in the contents. */
  printed_page: number;
  /** PDF page: printed page + offset; null when that is outside the document. */
  page: number | null;
  level: number;
  /** A heading with this title was found after the contents pages. */
  matched: boolean;
}

export interface PrintedToc {
  toc_pages: number[];
  /** PDF page minus printed page: the most common difference over matched entries. */
  offset: number;
  entries: TocEntry[];
}

/** A tracked change in a Word document. */
export interface Revision {
  kind: "insertion" | "deletion";
  author: string;
  date: string;
  text: string;
  /** Approximate page, from the page breaks saved in the file. */
  page: number;
  /** Insertions: page-local span of the inserted text in the current text. */
  start?: number;
  end?: number;
  /** Deletions: the paragraph as it read before the change, and where the deleted text sat in it. */
  before?: string;
  before_start?: number;
  before_end?: number;
}

export interface Removed {
  page: number;
  text: string;
  y: number;
  reason: string;
}

export interface Suspicious {
  page: number;
  start: number;
  end: number;
  text: string;
}

export interface DocumentJson {
  schema_version: number;
  tool: string;
  source: { name: string; format: "pdf" | "text" | "markdown" | "html" | "docx" | "firecrawl_json" | "ocr_json" | "tesseract_tsv" | "docling_json" | "mineru_json"; bytes: number; sha256: string };
  status: "ok" | "partial" | "not_assessed";
  not_assessed_reason?: string;
  title: string;
  body_size: number;
  pages: Page[];
  outline: OutlineEntry[];
  removed: Removed[];
  suspicious: Suspicious[];
  notes: string[];
  text_length: number;
  /** Network calls refused while reading (PDF only; expected 0). */
  network_attempts?: number;
  /** How to read 03/04/2026: set by --date-order; absent means such dates are flagged ambiguous. */
  date_order?: "mdy" | "dmy";
  /** A printed table of contents found in the first pages (any format with pages). */
  printed_toc?: PrintedToc;
  /** Pages come from saved page breaks (Word), not from a fixed layout: page numbers are approximate. */
  pages_approximate?: boolean;
  /** Word tracked changes, in document order (absent for other formats). */
  revisions?: Revision[];
}

export interface TreeNode {
  id: string;
  title: string;
  level: number;
  page_start: number;
  page_end: number;
  /** Whole-document span. */
  start: number;
  end: number;
  summary: string;
  /** Outline entries whose title was not found on their page start at the top of that page. */
  title_found: boolean;
  /** Printed page number of page_start, when a printed table of contents gives it. */
  page_label?: string;
  children: TreeNode[];
}

export interface TreeJson {
  schema_version: number;
  source: "outline" | "printed_toc" | "headings" | "none";
  title: string;
  root: TreeNode;
  /** Structural problems found while building and checking the tree; empty when it is sound. */
  tree_issues: string[];
}

export interface Chunk {
  id: string;
  page: number;
  start: number;
  end: number;
  doc_start: number;
  doc_end: number;
  kind: "text" | "table";
  node_id: string;
  node_path: string[];
  tokens: number;
  text: string;
  table_header?: string;
  /** Text of a printed table of contents: kept in chunks.jsonl, left out of the search index. */
  toc?: boolean;
}

/** Whole-document text: pages joined by a blank line, as the offsets in Page.offset assume. */
export function documentText(pages: readonly Page[]): string {
  return pages.map((page) => page.text).join("\n\n");
}

export function pageOfOffset(pages: readonly Page[], offset: number): Page {
  let found = pages[0] as Page;
  for (const page of pages) {
    if (page.offset <= offset) found = page;
    else break;
  }
  return found;
}
