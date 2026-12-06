/**
 * Outline tree: the document's own PDF outline when it has one, else a tree of the detected headings. Each node
 * carries its pages, its whole-document span and a short extractive summary, so an agent can pick the sections
 * to read by structure instead of by similarity. Pure.
 */
import { findLoose } from "./loose.ts";
import type { DocumentJson, Page, TreeJson, TreeNode } from "./model.ts";
import { documentText, pageOfOffset, SCHEMA_VERSION } from "./model.ts";

interface Flat {
  title: string;
  level: number;
  start: number;
  /** Where the node's own text starts (after its heading). */
  bodyStart: number;
  titleFound: boolean;
}

const SUMMARY_CHARS = 240;

/** First sentence or two of a span, whitespace collapsed, at most SUMMARY_CHARS. */
export function extractiveSummary(text: string): string {
  const flat = text.replace(/\s+/g, " ").trim();
  if (flat === "") return "";
  const sentences = flat.split(/(?<=[.!?])\s+(?=[A-Z0-9"'(])/);
  let out = "";
  for (const sentence of sentences) {
    const next = (out === "" ? "" : `${out} `) + sentence.trim();
    if (out !== "" && next.length > SUMMARY_CHARS) break;
    out = next;
    if (out.length >= 120) break;
  }
  return out.length > SUMMARY_CHARS ? `${out.slice(0, SUMMARY_CHARS - 1).trimEnd()}…` : out;
}

function fromOutline(doc: DocumentJson): Flat[] {
  const flats: Flat[] = [];
  for (const entry of doc.outline) {
    if (entry.page === null || entry.title === "") continue;
    const page = doc.pages[entry.page - 1];
    if (page === undefined) continue;
    const hit = findLoose(page.text, entry.title);
    const start = page.offset + (hit?.start ?? 0);
    flats.push({ title: entry.title, level: entry.level, start, bodyStart: page.offset + (hit?.end ?? 0), titleFound: hit !== null });
  }
  return flats;
}

function fromHeadings(pages: Page[]): Flat[] {
  const flats: Flat[] = [];
  for (const page of pages) {
    for (const block of page.blocks) {
      if (block.kind !== "heading") continue;
      flats.push({ title: block.title ?? "", level: block.level ?? 1, start: page.offset + block.start, bodyStart: page.offset + block.end, titleFound: true });
    }
  }
  return flats;
}

export function buildTree(doc: DocumentJson): TreeJson {
  const text = documentText(doc.pages);
  const total = text.length;
  const lastPage = doc.pages[doc.pages.length - 1]?.n ?? 1;
  const outline = fromOutline(doc);
  const source: TreeJson["source"] = outline.length > 0 ? "outline" : "headings";
  let flats = source === "outline" ? outline : fromHeadings(doc.pages);
  // Keep document order; an outline entry pointing backwards keeps its place but not an earlier start.
  let floor = 0;
  flats = flats.map((f) => {
    const start = Math.max(f.start, floor);
    floor = start;
    return { ...f, start, bodyStart: Math.max(f.bodyStart, start) };
  });
  const pageAt = (offset: number): number => pageOfOffset(doc.pages, Math.max(0, Math.min(offset, Math.max(0, total - 1)))).n;
  const root: TreeNode = {
    id: "n0000",
    title: doc.title,
    level: 0,
    page_start: doc.pages[0]?.n ?? 1,
    page_end: lastPage,
    start: 0,
    end: total,
    summary: extractiveSummary(text.slice(0, flats[0]?.start ?? total)),
    title_found: true,
    children: [],
  };
  const nodes: TreeNode[] = flats.map((f, i) => {
    let end = total;
    for (let j = i + 1; j < flats.length; j += 1) {
      const next = flats[j] as Flat;
      if (next.level <= f.level) {
        end = next.start;
        break;
      }
    }
    const nextStart = flats[i + 1]?.start ?? end;
    return {
      id: `n${String(i + 1).padStart(4, "0")}`,
      title: f.title,
      level: f.level,
      page_start: pageAt(f.start),
      page_end: pageAt(Math.max(f.start, end - 1)),
      start: f.start,
      end,
      summary: extractiveSummary(text.slice(f.bodyStart, Math.max(f.bodyStart, Math.min(end, nextStart)))),
      title_found: f.titleFound,
      children: [],
    };
  });
  const stack: TreeNode[] = [root];
  for (const node of nodes) {
    while (stack.length > 1 && (stack[stack.length - 1] as TreeNode).level >= node.level) stack.pop();
    (stack[stack.length - 1] as TreeNode).children.push(node);
    stack.push(node);
  }
  return { schema_version: SCHEMA_VERSION, source: nodes.length === 0 ? "none" : source, title: doc.title, root };
}

export function flattenTree(root: TreeNode): TreeNode[] {
  const out: TreeNode[] = [];
  const walk = (node: TreeNode): void => {
    out.push(node);
    node.children.forEach(walk);
  };
  walk(root);
  return out;
}

/** The deepest node whose span contains `offset`, with its ancestors (root first). */
export function pathAt(root: TreeNode, offset: number): TreeNode[] {
  const path: TreeNode[] = [root];
  let current = root;
  for (;;) {
    const child = current.children.find((c) => c.start <= offset && offset < c.end);
    if (child === undefined) return path;
    path.push(child);
    current = child;
  }
}
