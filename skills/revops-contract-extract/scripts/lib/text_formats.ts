/**
 * Plain text, Markdown and HTML into the same page/line model as a PDF (one page). Pure, no dependency.
 * HTML is read, not sanitised: its output is only ever used as text.
 */
import type { ProtoLine, ProtoPage } from "./layout.ts";

export function decodeText(bytes: Uint8Array): string {
  return new TextDecoder("utf-8", { fatal: false })
    .decode(bytes)
    .replace(/^﻿/, "")
    .replace(/\r\n?/g, "\n")
    .replace(/\u0000/g, "");
}

const ENTITIES: Record<string, string> = {
  amp: "&", lt: "<", gt: ">", quot: '"', apos: "'", nbsp: " ", ndash: "–", mdash: "—", hellip: "…",
  lsquo: "‘", rsquo: "’", ldquo: "“", rdquo: "”", euro: "€", pound: "£", yen: "¥", copy: "©", reg: "®", bull: "•",
};

export function decodeEntities(text: string): string {
  return text.replace(/&(#x[0-9a-f]{1,6}|#\d{1,7}|[a-z][a-z0-9]{1,10});/gi, (match, body: string) => {
    if (body.startsWith("#")) {
      const code = body[1]?.toLowerCase() === "x" ? Number.parseInt(body.slice(2), 16) : Number.parseInt(body.slice(1), 10);
      if (!Number.isFinite(code) || code < 0x20 || code > 0x10ffff || (code >= 0xd800 && code <= 0xdfff)) return "";
      return String.fromCodePoint(code);
    }
    return ENTITIES[body.toLowerCase()] ?? match;
  });
}

const DROP = ["script", "style", "noscript", "template", "svg", "iframe", "object", "embed", "canvas", "nav", "form", "button", "select", "head"];

const VOID = new Set(["area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"]);

const TOO_SMALL = /\bstyle\s*=\s*["'][^"']*(?:font-size\s*:\s*(?:[01]?(?:\.\d+)?\s*(?:px|pt)\b|0(?:\.[01]\d*)?\s*(?:em|rem|%)?\s*(?:;|["']))|opacity\s*:\s*0?(?:\.0\d*)?\s*(?:;|["'])|(?:left|top|text-indent|margin-left)\s*:\s*-\d{3,})/i;
const WHITE_TEXT = /\bstyle\s*=\s*["'](?:[^"']*;)?\s*color\s*:\s*(?:#fff\b|#(?:f[a-f]){3}\b|white\b|rgba?\(\s*25\d\s*,\s*25\d\s*,\s*25\d|transparent\b)/i;
/** Text with no ink at all, or shrunk to nothing. */
const NO_INK = /\bstyle\s*=\s*["'](?:[^"']*;)?\s*(?:color\s*:\s*rgba\([^)]*,\s*0(?:\.0+)?%?\s*\)|[^"']*\btransform\s*:\s*scale\(\s*0(?:\.0\d*)?\s*[,)])/i;
const WHITE_FONT = /(?:^|\s)color\s*=\s*["']?(?:#?fff(?:fff)?\b|white\b)/i;
const CUT_AWAY = /\bstyle\s*=\s*["'](?=[^"']*overflow\s*:\s*hidden)[^"']*\b(?:max-)?(?:height|width)\s*:\s*0(?:px|em|%)?\s*(?:;|["'])|\bclip(?:-path)?\s*:\s*(?:rect\(\s*[01](?:px)?[\s,]|inset\(\s*(?:50|100)%)/i;

/** `.x { display: none }` in the page's own style sheet, written onto the tags it hits, so one test finds both. Rules for print or a screen size are left out. */
function inlineHiding(html: string): string {
  const css = [...html.matchAll(/<style\b[^>]*>([\s\S]*?)(?:<\/style\s*>|$)/gi)].map((m) => m[1] ?? "").join("\n").slice(0, 200_000)
    .replace(/\/\*[\s\S]*?\*\//g, " ").replace(/@[a-z-]+[^{};]*\{(?:[^{}]*\{[^{}]*\})*[^{}]*\}/gi, " ");
  const dark = DARK_GROUND.test(html);
  const classes = new Map<string, true>();
  for (const rule of css.matchAll(/([^{}]{1,400})\{([^{}]{0,2000})\}/g)) {
    if (!isHiddenTag(`style="${(rule[2] ?? "").replace(/["'\n]/g, " ")}"`, dark)) continue;
    for (const one of (rule[1] ?? "").split(",")) {
      const name = /^\s*(?:[a-z][a-z0-9]*)?([.#][\w-]+)\s*$/i.exec(one)?.[1];
      if (name !== undefined) classes.set(name, true);
    }
  }
  if (classes.size === 0) return html;
  return html.replace(/<([a-zA-Z][a-zA-Z0-9-]*)\b([^>]*)>/g, (tag, name: string, attrs: string) => {
    const own = [...(/(?:^|\s)class\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))/i.exec(attrs)?.slice(1).find((x) => x !== undefined) ?? "").split(/\s+/).map((x) => `.${x}`), `#${/(?:^|\s)id\s*=\s*["']?([\w-]+)/i.exec(attrs)?.[1] ?? ""}`];
    return own.some((x) => classes.has(x)) ? `<${name} hidden${attrs}>` : tag;
  });
}

/** Some ground that is not white: white text may stand on it, so colour alone hides nothing. */
const DARK_GROUND = /\bbgcolor\s*=\s*["']?(?!#?fff|white)|\bbackground(?:-color|-image)?\s*:\s*(?!\s*(?:#fff(?:fff)?\b|white|transparent|none|inherit))/i;

/** An element a reader never sees: hidden, aria-hidden, display:none, visibility:hidden, text of 1px, white on white. */
function isHiddenTag(attrs: string, dark = true): boolean {
  return (
    /(?:^|\s)hidden(?:\s|=|\/|$)/i.test(attrs) ||
    /\baria-hidden\s*=\s*["']?true/i.test(attrs) ||
    /\bstyle\s*=\s*["'][^"']*(?:display\s*:\s*none|visibility\s*:\s*hidden)/i.test(attrs) ||
    TOO_SMALL.test(attrs) || CUT_AWAY.test(attrs) || NO_INK.test(attrs) ||
    (!dark && (WHITE_TEXT.test(attrs) || WHITE_FONT.test(attrs)))
  );
}

/** Remove hidden elements with everything inside them, counting nested tags of the same name. */
export function dropHidden(html: string): string {
  const dark = DARK_GROUND.test(html);
  const tagRe = /<(\/?)([a-zA-Z][a-zA-Z0-9-]*)\b([^>]*)>/g;
  let out = "";
  let last = 0;
  for (let m = tagRe.exec(html); m !== null; m = tagRe.exec(html)) {
    if (m[1] === "/" || !isHiddenTag(m[3] ?? "", dark)) continue;
    const name = (m[2] ?? "").toLowerCase();
    out += html.slice(last, m.index) + " ";
    if (VOID.has(name) || /\/\s*$/.test(m[3] ?? "")) {
      last = tagRe.lastIndex;
      continue;
    }
    const inner = new RegExp(`<(/?)${name}\\b[^>]*>`, "gi");
    inner.lastIndex = tagRe.lastIndex;
    let depth = 1;
    let end = html.length;
    for (let t = inner.exec(html); t !== null; t = inner.exec(html)) {
      depth += t[1] === "/" ? -1 : 1;
      if (depth === 0) {
        end = inner.lastIndex;
        break;
      }
    }
    last = end;
    tagRe.lastIndex = end;
  }
  return out + html.slice(last);
}

function spanOf(attrs: string, name: string): number {
  const m = new RegExp(`\\b${name}\\s*=\\s*["']?(\\d{1,3})`, "i").exec(attrs);
  const n = m === null ? 1 : Number(m[1]);
  return Math.min(Math.max(n, 1), 50);
}

/**
 * One table as Markdown rows on a grid: a colspan cell fills its first column and leaves the rest empty; a rowspan
 * cell repeats its text in the rows below, so every value stays under its own header.
 */
function tableRows(inner: string, strip: (s: string) => string): string {
  const grid: string[][] = [];
  const carry: { text: string; left: number }[] = [];
  for (const row of inner.matchAll(/<tr\b[^>]*>([\s\S]*?)(?:<\/tr\s*>|(?=<tr\b)|$)/gi)) {
    const line: string[] = [];
    let col = 0;
    const fillCarried = (): void => {
      while ((carry[col]?.left ?? 0) > 0) {
        const c = carry[col] as { text: string; left: number };
        line[col] = c.text;
        c.left -= 1;
        col += 1;
      }
    };
    for (const cell of (row[1] ?? "").matchAll(/<t[dh]\b([^>]*)>([\s\S]*?)(?:<\/t[dh]\s*>|(?=<t[dh]\b)|$)/gi)) {
      fillCarried();
      const text = strip(cell[2] ?? "").trim().replace(/\|/g, "/");
      const cols = spanOf(cell[1] ?? "", "colspan");
      const rows = spanOf(cell[1] ?? "", "rowspan");
      for (let k = 0; k < cols; k += 1) {
        line[col + k] = k === 0 ? text : "";
        if (rows > 1) carry[col + k] = { text: k === 0 ? text : "", left: rows - 1 };
      }
      col += cols;
    }
    fillCarried();
    if (line.length > 0) grid.push(Array.from(line, (c) => c ?? ""));
  }
  const width = Math.max(0, ...grid.map((l) => l.length));
  return grid.map((l) => `| ${[...l, ...Array<string>(width - l.length).fill("")].join(" | ")} |`).join("\n");
}

/** HTML to Markdown-flavoured text: headings, paragraphs, list items and table rows survive; hidden content does not. */
export function htmlToMarkdown(source: string): { title: string; text: string } {
  let html = source.replace(/<!--[\s\S]*?(-->|$)/g, " ").replace(/<!\[CDATA\[[\s\S]*?(\]\]>|$)/g, " ");
  const titleMatch = /<title\b[^>]*>([\s\S]*?)<\/title\s*>/i.exec(html);
  html = inlineHiding(html);
  const strip = (s: string): string => decodeEntities(s.replace(/<[^>]*>/g, "")).replace(/[ \t\f\v ]+/g, " ");
  const title = strip(titleMatch?.[1] ?? "").trim();
  for (const tag of DROP) html = html.replace(new RegExp(`<${tag}\\b[^>]*>[\\s\\S]*?(</${tag}\\s*>|$)`, "gi"), " ");
  html = dropHidden(html);
  const body = /<body\b[^>]*>([\s\S]*?)(<\/body\s*>|$)/i.exec(html)?.[1] ?? html;
  let out = body.replace(/<h([1-6])\b[^>]*>([\s\S]*?)<\/h\1\s*>/gi, (_m, level: string, inner: string) => `\n\n${"#".repeat(Number(level))} ${strip(inner).trim()}\n\n`);
  // Innermost tables first, so a nested table never splits its parent's rows.
  for (let guard = 0; guard < 200; guard += 1) {
    const next = out.replace(/<table\b[^>]*>((?:(?!<table\b)[\s\S])*?)(?:<\/table\s*>|$)/i, (_m, inner: string) => `\n\n${tableRows(inner, strip)}\n\n`);
    if (next === out) break;
    out = next;
  }
  out = out.replace(/<\/?(tr|td|th)\b[^>]*>/gi, " ");
  out = out.replace(/<\/?table\b[^>]*>/gi, "\n\n").replace(/<\/?(thead|tbody|tfoot)\b[^>]*>/gi, "");
  out = out.replace(/<li\b[^>]*>/gi, "\n- ").replace(/<\/li\s*>/gi, "\n");
  out = out.replace(/<\/?(p|div|section|article|main|header|footer|br|ul|ol|blockquote|pre|hr|figure|figcaption|dd|dt|dl|address|details|summary)\b[^>]*>/gi, "\n\n");
  const text = strip(out)
    .split("\n")
    .map((line) => line.trim())
    .join("\n")
    .replace(/\n{3,}/g, "\n\n")
    // Rows of one table stay on consecutive lines.
    .replace(/^(\|.*\|)\n\n(?=\|)/gm, "$1\n")
    .replace(/^(\|.*\|)\n\n(?=\|)/gm, "$1\n")
    .trim();
  return { title, text };
}

function proto(raw: string, index: number, cells?: string[], hint?: number): ProtoLine {
  const segs = (cells ?? [raw.trim()]).map((text, i) => ({ text, x0: i * 100, x1: i * 100 + 90, size: 0, bold: false }));
  const line: ProtoLine = { segs: raw.trim() === "" ? [] : segs, y: -index, size: 0, bold: false, column: 0, raw: raw.trim() };
  if (hint !== undefined) line.headingHint = hint;
  return line;
}

/** A cell without the marks that only set it bold or in italics: "**Net total**" is the label "Net total". */
const plainCell = (cell: string): string => {
  const text = cell.trim();
  return text.replace(/(\*\*|__)(?=\S)([^\n]*?\S)\1/g, "$2").replace(/^([*_])(?=[^\s*_])([^*_\n]*[^\s*_])\1$/, "$2");
};

/** One page of lines from Markdown (or plain text, which has no heading or table marks to honour). */
export function textPage(text: string, markdown: boolean): ProtoPage {
  let source = text;
  if (markdown) source = source.replace(/^---\n[\s\S]*?\n---\n/, "");
  // A comment, or inline HTML that is hidden, is not shown when the Markdown is: it is no part of the paper.
  // "[//]: # (text)" is the other way to write a Markdown comment.
  if (markdown) source = source.replace(/^[ \t]{0,3}\[[^\]\n]+\]:[ \t]*#[ \t]*(?:\([^\n]*\)|"[^\n]*"|'[^\n]*')[ \t]*$/gm, "");
  if (markdown) source = dropHidden(source.replace(/<!--[\s\S]*?-->/g, (t) => t.replace(/[^\n]+/g, "")));
  const lines: ProtoLine[] = [];
  let fenced = false;
  const all = source.split("\n");
  const bars = (raw: string | undefined): number => (raw === undefined || /^\s*\|/.test(raw) ? 0 : raw.split(" | ").length - 1 + (/ \|$/.test(raw.trimEnd()) && !raw.endsWith(" | ") ? 1 : 0));
  // "Period | Seats | Fee" over "Year 1 | 10 | $100": a table written with bars and no outer ones, in any text file.
  const barRow = (i: number): boolean => bars(all[i]) > 0 && (bars(all[i - 1]) === bars(all[i]) || bars(all[i + 1]) === bars(all[i]));
  all.forEach((raw, index) => {
    if (markdown && /^\s*(```|~~~)/.test(raw)) fenced = !fenced;
    const heading = markdown && !fenced ? /^(#{1,6})\s+(.+?)\s*#*\s*$/.exec(raw) : null;
    if (heading !== null) {
      lines.push(proto(raw, index, undefined, (heading[1] ?? "#").length));
      return;
    }
    if (markdown && !fenced && /^\s*\|.*\|\s*$/.test(raw)) {
      if (/^\s*\|[\s:|-]+\|\s*$/.test(raw)) return; // separator row
      const cells = raw.trim().replace(/^\|/, "").replace(/\|$/, "").split("|").map((c) => plainCell(c));
      lines.push(proto(raw, index, cells));
      return;
    }
    if (!fenced && barRow(index)) {
      lines.push(proto(raw, index, raw.trim().split("|").map((c) => c.trim())));
      return;
    }
    if (markdown && !fenced && /^\s*:?-{3,}:?(?:\s*\|\s*:?-{3,}:?)+\s*$/.test(raw)) return;
    lines.push(proto(raw, index));
  });
  return { n: 1, width: 1000, height: 1000, lines, columns: 1, status: "ok" };
}
