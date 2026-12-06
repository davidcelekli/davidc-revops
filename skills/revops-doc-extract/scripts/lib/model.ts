/** Shared shapes of document.json, tree.json and chunks.jsonl. Offsets are UTF-16 code units, end-exclusive. */

export const SCHEMA_VERSION = 1;
export const TOOL_VERSION = "revops-doc-extract 1.0.0";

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
}

export interface TableInfo {
  header: string[];
  /** Line indices of the rows, header first. */
  rows: number[];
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
}

export interface OutlineEntry {
  title: string;
  page: number | null;
  level: number;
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
  source: { name: string; format: "pdf" | "text" | "markdown" | "html"; bytes: number; sha256: string };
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
  children: TreeNode[];
}

export interface TreeJson {
  schema_version: number;
  source: "outline" | "headings" | "none";
  title: string;
  root: TreeNode;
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
