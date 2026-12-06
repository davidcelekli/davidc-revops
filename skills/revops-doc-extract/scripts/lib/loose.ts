/**
 * Loose text matching: find a phrase in page text ignoring case, runs of whitespace, curly vs straight quotes
 * and dash variants and line-end hyphens, never inside a larger word or number, and return the span in the
 * original text. Pure.
 */

const CLASSES: Record<string, string> = {
  "'": "['‘’ʼ`]",
  "‘": "['‘’ʼ`]",
  "’": "['‘’ʼ`]",
  '"': '["“”]',
  "“": '["“”]',
  "”": '["“”]',
  "-": "[-‐‑‒–—−]",
  "–": "[-‐‑‒–—−]",
  "—": "[-‐‑‒–—−]",
};

function escapeChar(ch: string): string {
  return CLASSES[ch] ?? ch.replace(/[.*+?^${}()|[\]\\/]/g, "\\$&");
}

/** Collapse whitespace and unify quotes and dashes, for display and comparison. */
export function normalizeSpace(text: string): string {
  return text
    .normalize("NFKC")
    .replace(/[‘’ʼ`]/g, "'")
    .replace(/[“”]/g, '"')
    .replace(/[‐-—−]/g, "-")
    .replace(/\s+/g, " ")
    .trim();
}

/** A line-end hyphen that splits a word ("non-re-" / "newal"), allowed between any two letters of a phrase. */
const BREAK = "(?:-[ \\t]*\\n[ \\t]*)?";

function wordSource(word: string): string {
  const chars = [...word];
  let out = "";
  chars.forEach((ch, i) => {
    out += escapeChar(ch);
    const next = chars[i + 1];
    if (next === undefined) return;
    if (/\p{L}/u.test(ch) && /\p{L}/u.test(next)) out += BREAK;
    else if (CLASSES[ch] === CLASSES["-"]) out += "(?:[ \\t]*\\n[ \\t]*)?";
  });
  return out;
}

/** A regex source that matches `phrase` loosely; null for an empty phrase. Capped so a huge quote can't blow up. */
export function looseSource(phrase: string): string | null {
  const words = phrase.trim().split(/\s+/).filter((w) => w !== "").slice(0, 400);
  if (words.length === 0) return null;
  return words.map(wordSource).join("\\s+");
}

/**
 * The loose source with token boundaries: a quote that starts or ends with a letter or digit never matches
 * inside a larger word or number ("6" does not match "36", "Net 4" does not match "Net 45").
 */
export function boundedSource(phrase: string): string | null {
  const source = looseSource(phrase);
  if (source === null) return null;
  const t = phrase.trim();
  const head = /^[\p{L}\p{N}]/u.test(t) ? "(?<![\\p{L}\\p{N}])" : "";
  const tail = /[\p{L}\p{N}]$/u.test(t) ? "(?![\\p{L}\\p{N}]|[.,]\\d)" : "";
  return head + source + tail;
}

export function findLoose(haystack: string, phrase: string, from = 0): { start: number; end: number } | null {
  const source = boundedSource(phrase);
  if (source === null) return null;
  const re = new RegExp(source, "giu");
  re.lastIndex = from;
  const match = re.exec(haystack);
  return match === null ? null : { start: match.index, end: match.index + match[0].length };
}

export function findAllLoose(haystack: string, phrase: string): { start: number; end: number }[] {
  const source = boundedSource(phrase);
  if (source === null) return [];
  const out: { start: number; end: number }[] = [];
  for (const match of haystack.matchAll(new RegExp(source, "giu"))) out.push({ start: match.index ?? 0, end: (match.index ?? 0) + match[0].length });
  return out;
}
