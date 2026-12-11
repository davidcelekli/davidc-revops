/**
 * Printed table of contents. In the first pages, find pages with three or more consecutive leader lines ("Fees ....
 * 4", or "Fees" and "4" in separate cells), match each entry's title to a heading after those pages, and take the
 * page offset as the most common (PDF page - printed page) over the matches. A contents page is confirmed only when
 * enough titles match, the printed numbers never go down and none is past the last page; otherwise nothing is marked,
 * so a table of label/number rows keeps its values. Pure.
 */
import type { PrintedToc, TocEntry } from "./model.ts";
import { numberingOf } from "./layout.ts";

/** [pack default] Contents must start within the first pages. */
export const TOC_SEARCH_PAGES = 5;
/** [pack default] Consecutive leader lines that make a contents page. */
export const TOC_MIN_RUN = 3;
/** [pack default] Share of entries that must match a heading after the contents pages. */
export const TOC_MIN_MATCHED = 0.5;

export interface TocLineInput {
  segs: string[];
  x: number;
}

export interface TocPageInput {
  n: number;
  lines: TocLineInput[];
  /** Line indices planned as headings, with their text. */
  headings: { line: number; text: string }[];
}

export interface TocResult {
  toc: PrintedToc;
  /** Page number -> indices of the lines that belong to the contents. */
  lines: Map<number, Set<number>>;
}

const LEADER = /^(.*?[\p{L}\p{N})\]])\s*(?:[.·…_]\s*){3,}(\d{1,4})$/u;
const SPACED = /^(.*?\S)[ \t]{3,}(\d{1,4})$/;
const CONTENTS = /^(?:table of contents|contents)$/i;

/** "Fees .... 4", "Fees   4" or the cells ["Fees", "4"]: title and printed page, else null. */
export function leaderLine(segs: string[]): { title: string; page: number } | null {
  let title: string;
  let page: string;
  const last = segs[segs.length - 1] ?? "";
  if (segs.length >= 2 && /^\d{1,4}$/.test(last)) {
    title = segs.slice(0, -1).join(" ").replace(/(?:\s*[.·…_]){3,}\s*$/u, "");
    page = last;
  } else if (segs.length === 1) {
    const m = LEADER.exec(last) ?? SPACED.exec(last);
    if (m === null) return null;
    title = m[1] ?? "";
    page = m[2] ?? "";
  } else return null;
  title = title.trim();
  if (title === "" || title.length > 120 || !/\p{L}/u.test(title)) return null;
  const n = Number(page);
  return n >= 1 ? { title, page: n } : null;
}

function keys(text: string): { full: string; bare: string } {
  const norm = (s: string): string => s.toLowerCase().replace(/[^\p{L}\p{N}]+/gu, " ").trim();
  const numbering = numberingOf(text.trim());
  return { full: norm(text), bare: norm(numbering?.rest ?? text) };
}

/** Same title, ignoring case, punctuation and the numbering ("1. Fees", "1 Fees" and "Fees" match). */
export function sameTitle(a: string, b: string): boolean {
  const x = keys(a);
  const y = keys(b);
  return (x.full !== "" && x.full === y.full) || (x.bare !== "" && x.bare === y.bare);
}

function longestRun(page: TocPageInput): number {
  let best = 0;
  let run = 0;
  for (const line of page.lines) {
    run = leaderLine(line.segs) === null ? 0 : run + 1;
    best = Math.max(best, run);
  }
  return best;
}

function levelsOf(entries: { title: string; x: number }[]): number[] {
  const xs = [...new Set(entries.map((e) => Math.round(e.x / 6)))].sort((a, b) => a - b);
  return entries.map((e) => {
    const numbering = numberingOf(e.title);
    if (numbering !== null) return Math.min(6, numbering.kind === "article" ? 1 : numbering.depth);
    return Math.min(6, xs.indexOf(Math.round(e.x / 6)) + 1);
  });
}

interface RawEntry {
  title: string;
  page: number;
  x: number;
  tocPage: number;
}

/** Contents read from these pages, confirmed against the headings after the last of them; null when not confirmed. */
function confirm(pages: TocPageInput[], tocPages: TocPageInput[]): { result: TocResult; raw: RawEntry[]; matched: boolean[] } | null {
  const raw: RawEntry[] = [];
  const lines = new Map<number, Set<number>>();
  for (const page of tocPages) {
    const set = new Set<number>();
    page.lines.forEach((line, index) => {
      const hit = leaderLine(line.segs);
      if (hit !== null) {
        raw.push({ ...hit, x: line.x, tocPage: page.n });
        set.add(index);
      } else if (CONTENTS.test(line.segs.join(" ").trim())) set.add(index);
    });
    lines.set(page.n, set);
  }
  const last = tocPages[tocPages.length - 1]?.n ?? 0;
  if (raw.some((e, i) => i > 0 && e.page < (raw[i - 1]?.page ?? 0)) || raw.some((e) => e.page > pages.length)) return null;
  // Match in document order: each entry's heading comes after the previous match.
  const later = pages.filter((p) => p.n > last).flatMap((p) => p.headings.map((h) => ({ page: p.n, text: h.text })));
  let cursor = 0;
  const physical: (number | null)[] = raw.map((entry) => {
    const at = later.findIndex((h, i) => i >= cursor && sameTitle(h.text, entry.title));
    if (at < 0) return null;
    cursor = at + 1;
    return later[at]?.page ?? null;
  });
  const matchedCount = physical.filter((p) => p !== null).length;
  if (matchedCount < Math.max(2, Math.ceil(TOC_MIN_MATCHED * raw.length))) return null;
  const counts = new Map<number, number>();
  physical.forEach((p, i) => {
    if (p !== null) counts.set(p - (raw[i]?.page ?? 0), (counts.get(p - (raw[i]?.page ?? 0)) ?? 0) + 1);
  });
  let offset = 0;
  let best = 0;
  for (const [diff, count] of counts) {
    if (count > best) {
      offset = diff;
      best = count;
    }
  }
  const levels = levelsOf(raw);
  const entries: TocEntry[] = raw.map((e, i) => {
    const page = e.page + offset;
    return { title: e.title, printed_page: e.page, page: page >= 1 && page <= pages.length ? page : null, level: levels[i] ?? 1, matched: physical[i] !== null };
  });
  return { result: { toc: { toc_pages: tocPages.map((p) => p.n), offset, entries }, lines }, raw, matched: physical.map((p) => p !== null) };
}

export function detectPrintedToc(pages: TocPageInput[]): TocResult | null {
  const startAt = pages.slice(0, TOC_SEARCH_PAGES).findIndex((p) => longestRun(p) >= TOC_MIN_RUN);
  if (startAt < 0) return null;
  const tocPages = [pages[startAt] as TocPageInput];
  let found = confirm(pages, tocPages);
  if (found === null) return null;
  // A following page continues the contents only when the whole still confirms and that page's own entries match
  // headings too, so a table of small ascending numbers on the next page is not taken for more contents.
  for (let i = startAt + 1; i < pages.length && longestRun(pages[i] as TocPageInput) >= TOC_MIN_RUN; i += 1) {
    const page = pages[i] as TocPageInput;
    const next = confirm(pages, [...tocPages, page]);
    if (next === null) break;
    const own = next.raw.map((e, k) => (e.tocPage === page.n ? next.matched[k] : undefined)).filter((m) => m !== undefined);
    if (own.length === 0 || own.filter(Boolean).length < Math.ceil(TOC_MIN_MATCHED * own.length)) break;
    tocPages.push(page);
    found = next;
  }
  return found.result;
}
