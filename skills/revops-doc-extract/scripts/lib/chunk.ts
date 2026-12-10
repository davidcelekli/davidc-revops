/**
 * Chunking that respects structure. A chunk never crosses a page, never crosses the start of a tree node at
 * level 1 or 2, and stays within a token budget (about 4 characters a token; default 400; no overlap, because
 * every chunk is an exact slice of its page and the tree gives the surrounding section). A table is a chunk of
 * its own; a table over budget is split by rows and each part names the header row. Pure.
 */
import type { Block, Chunk, DocumentJson, Page, TreeJson } from "./model.ts";
import { flattenTree, pathAt } from "./tree.ts";

export const CHARS_PER_TOKEN = 4;
export const DEFAULT_CHUNK_TOKENS = 400;

export const estimateTokens = (text: string): number => Math.ceil(text.length / CHARS_PER_TOKEN);

interface Piece {
  start: number;
  end: number;
}

/** Split an over-budget span at sentence ends, then at spaces, then hard. */
function splitSpan(text: string, start: number, end: number, budget: number): Piece[] {
  const pieces: Piece[] = [];
  let from = start;
  while (end - from > budget) {
    const window = text.slice(from, from + budget);
    let cut = -1;
    for (const m of window.matchAll(/[.!?;](\s+)/g)) cut = (m.index ?? 0) + m[0].length;
    if (cut < budget * 0.3) {
      const space = window.lastIndexOf(" ");
      cut = space > budget * 0.3 ? space + 1 : budget;
    }
    pieces.push({ start: from, end: from + cut });
    from += cut;
  }
  if (end > from) pieces.push({ start: from, end });
  return pieces.map((p) => trimPiece(text, p)).filter((p) => p.end > p.start);
}

function trimPiece(text: string, p: Piece): Piece {
  let { start, end } = p;
  while (start < end && /\s/.test(text[start] ?? "")) start += 1;
  while (end > start && /\s/.test(text[end - 1] ?? "")) end -= 1;
  return { start, end };
}

export function buildChunks(doc: DocumentJson, tree: TreeJson, maxTokens = DEFAULT_CHUNK_TOKENS): Chunk[] {
  const budget = Math.max(40, maxTokens * CHARS_PER_TOKEN);
  const boundaries = new Set(flattenTree(tree.root).filter((n) => n.level >= 1 && n.level <= 2).map((n) => n.start));
  const chunks: Chunk[] = [];
  const emit = (page: Page, piece: Piece, kind: Chunk["kind"], header?: string, toc?: boolean): void => {
    const p = trimPiece(page.text, piece);
    if (p.end <= p.start) return;
    const path = pathAt(tree.root, page.offset + p.start);
    const node = path[path.length - 1];
    const text = page.text.slice(p.start, p.end);
    const chunk: Chunk = {
      id: `c${String(chunks.length + 1).padStart(4, "0")}`,
      page: page.n,
      start: p.start,
      end: p.end,
      doc_start: page.offset + p.start,
      doc_end: page.offset + p.end,
      kind,
      node_id: node?.id ?? "n0000",
      node_path: path.slice(1).map((n) => n.title),
      tokens: estimateTokens(text),
      text,
    };
    if (header !== undefined) chunk.table_header = header;
    if (toc === true) chunk.toc = true;
    chunks.push(chunk);
  };
  for (const page of doc.pages) {
    if (page.status !== "ok" || page.text === "") continue;
    let open: Piece | null = null;
    const flush = (): void => {
      if (open !== null) {
        for (const piece of splitSpan(page.text, open.start, open.end, budget)) emit(page, piece, "text");
        open = null;
      }
    };
    const startsBoundary = (block: Block): boolean => {
      for (let o = page.offset + block.start; o < page.offset + block.end; o += 1) if (boundaries.has(o)) return true;
      return false;
    };
    let toc: Piece | null = null;
    const flushToc = (): void => {
      if (toc !== null) for (const piece of splitSpan(page.text, toc.start, toc.end, budget)) emit(page, piece, "text", undefined, true);
      toc = null;
    };
    for (const block of page.blocks) {
      // Printed contents lines form chunks of their own, flagged so the index leaves them out.
      if (block.lines.length > 0 && block.lines.every((i) => page.lines[i]?.toc === true)) {
        flush();
        if (toc === null) toc = { start: block.start, end: block.end };
        else toc.end = block.end;
        continue;
      }
      flushToc();
      if (block.kind === "table") {
        flush();
        emitTable(page, block, budget, emit);
        continue;
      }
      if (startsBoundary(block)) flush();
      if (open !== null && block.end - open.start > budget) flush();
      if (open === null) open = { start: block.start, end: block.end };
      else open.end = block.end;
    }
    flushToc();
    flush();
  }
  return chunks;
}

function emitTable(page: Page, block: Block, budget: number, emit: (page: Page, piece: Piece, kind: Chunk["kind"], header?: string) => void): void {
  // A part of a table continued from the page before names the header it is read with.
  const carried = block.table?.continues_from !== undefined && block.table.repeated_header !== true ? block.table.header.join(" | ") : undefined;
  if (block.end - block.start <= budget) {
    emit(page, { start: block.start, end: block.end }, "table", carried);
    return;
  }
  const rows = block.lines.map((i) => page.lines[i]).filter((l) => l !== undefined);
  const header = carried ?? rows[0]?.text ?? "";
  let part: Piece | null = null;
  for (const row of rows) {
    if (part !== null && row.end - part.start > budget) {
      emit(page, part, "table", header);
      part = null;
    }
    if (part === null) part = { start: row.start, end: row.end };
    else part.end = row.end;
  }
  if (part !== null) emit(page, part, "table", header);
}
