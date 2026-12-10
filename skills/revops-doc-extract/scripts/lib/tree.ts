/**
 * Outline tree: the document's own PDF outline when it has one, else a tree of the detected headings. Each node
 * carries its pages, its whole-document span and a short extractive summary, so an agent can pick the sections
 * to read by structure instead of by similarity. Pure.
 */
import { findLoose } from "./loose.ts";
import { sameTitle } from "./toc.ts";
import type { DocumentJson, Page, TreeJson, TreeNode } from "./model.ts";
import { documentText, pageOfOffset, SCHEMA_VERSION } from "./model.ts";

interface Flat {
  title: string;
  level: number;
  start: number;
  /** Where the node's own text starts (after its heading). */
  bodyStart: number;
  titleFound: boolean;
  pageLabel?: string;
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

/** Entries of a printed table of contents, each placed on its heading (or at the top of its page when not found). */
function fromPrintedToc(doc: DocumentJson): Flat[] {
  const toc = doc.printed_toc;
  if (toc === undefined) return [];
  const flats: Flat[] = [];
  for (const entry of toc.entries) {
    // Only entries whose title matched a heading become nodes; the rest stay listed in document.json.
    if (entry.page === null || !entry.matched) continue;
    const page = doc.pages[entry.page - 1];
    if (page === undefined) continue;
    // The same title test detection used: numbering and punctuation ignored.
    const heading = page.blocks.find((b) => b.kind === "heading" && sameTitle(b.title ?? "", entry.title));
    const hit = heading !== undefined ? { start: heading.start, end: heading.end } : findLoose(page.text, entry.title);
    flats.push({ title: entry.title, level: entry.level, start: page.offset + (hit?.start ?? 0), bodyStart: page.offset + (hit?.end ?? 0), titleFound: hit !== null, pageLabel: String(entry.printed_page) });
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
  const printed = outline.length > 0 ? [] : fromPrintedToc(doc);
  const source: TreeJson["source"] = outline.length > 0 ? "outline" : printed.length > 0 ? "printed_toc" : "headings";
  let flats = source === "outline" ? outline : source === "printed_toc" ? printed : fromHeadings(doc.pages);
  // Keep document order; an outline entry pointing backwards keeps its place but not an earlier start.
  const issues: string[] = [];
  flats.forEach((f, i) => {
    const before = flats[i - 1];
    if (before !== undefined && f.start < before.start) {
      issues.push(`entry "${f.title}" points before the entry above it ("${before.title}"); it is placed after it`);
    }
  });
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
    const node: TreeNode = {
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
    if (f.pageLabel !== undefined) {
      // children stays last in tree.json.
      const { children, ...rest } = node;
      return { ...rest, page_label: f.pageLabel, children };
    }
    return node;
  });
  const stack: TreeNode[] = [root];
  for (const node of nodes) {
    while (stack.length > 1 && (stack[stack.length - 1] as TreeNode).level >= node.level) stack.pop();
    (stack[stack.length - 1] as TreeNode).children.push(node);
    stack.push(node);
  }
  addIntroNodes(root, text, pageAt);
  const tocPages = new Set(doc.printed_toc?.toc_pages ?? []);
  const textPages = doc.pages.filter((p) => p.status === "ok" && p.text.trim() !== "" && !tocPages.has(p.n)).map((p) => p.n);
  const checks = validateTree(root, textPages).map((i) => (i.startsWith("pages covered") && tocPages.size > 0 ? `${i} (the contents pages are not counted)` : i));
  return { schema_version: SCHEMA_VERSION, source: nodes.length === 0 ? "none" : source, title: doc.title, root, tree_issues: [...issues, ...checks] };
}

/**
 * A section whose own text comes before its first sub-section gets a first child "<title> (intro)" for that text.
 * It starts where its section starts (so it adds no chunk boundary) and ends where the first sub-section starts.
 * Its id is the section's id plus ".0", so the other ids do not move.
 */
function addIntroNodes(root: TreeNode, text: string, pageAt: (offset: number) => number): void {
  const walk = (node: TreeNode): void => {
    node.children.forEach(walk);
    const first = node.children[0];
    if (node.level === 0 || first === undefined) return;
    const headingEnd = node.start + (text.slice(node.start, first.start).indexOf("\n") + 1 || first.start - node.start);
    const own = text.slice(headingEnd, first.start);
    if (own.trim() === "") return;
    node.children.unshift({
      id: `${node.id}.0`,
      title: `${node.title} (intro)`,
      level: first.level,
      page_start: pageAt(node.start),
      page_end: pageAt(Math.max(node.start, first.start - 1)),
      start: node.start,
      end: first.start,
      summary: extractiveSummary(own),
      title_found: true,
      ...(node.page_label !== undefined ? { page_label: node.page_label } : {}),
      children: [],
    });
  };
  walk(root);
}

/**
 * Structural checks (after PageIndex's validate): a node whose start is after its end, a child outside its parent,
 * a node that starts before the sibling before it ends, and pages with text that no section covers.
 */
export function validateTree(root: TreeNode, textPages: number[]): string[] {
  const issues: string[] = [];
  const covered = new Set<number>();
  let sections = 0;
  const walk = (node: TreeNode, parent: TreeNode | null): void => {
    if (node.start > node.end) issues.push(`[${node.id}] start ${node.start} is after end ${node.end}`);
    if (node.page_start > node.page_end) issues.push(`[${node.id}] page_start ${node.page_start} is after page_end ${node.page_end}`);
    if (parent !== null && (node.start < parent.start || node.end > parent.end)) issues.push(`[${node.id}] span ${node.start}-${node.end} is outside its parent ${parent.id} (${parent.start}-${parent.end})`);
    if (parent !== null) {
      sections += 1;
      for (let p = node.page_start; p <= node.page_end; p += 1) covered.add(p);
    }
    node.children.forEach((child, i) => {
      const before = node.children[i - 1];
      if (before !== undefined && child.start < before.end) issues.push(`[${child.id}] starts before the sibling before it (${before.id}) ends`);
      walk(child, node);
    });
  };
  walk(root, null);
  const gaps = textPages.filter((p) => !covered.has(p));
  if (sections > 0 && gaps.length > 0) issues.push(`pages covered by no section: ${gaps.join(", ")}`);
  return issues;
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
