/**
 * Lexical search: BM25 over chunks (k1 1.2, b 0.75; Robertson & Zaragoza 2009) with a tokenizer that keeps
 * numbers, amounts, percentages and ISO dates as tokens. Abstains when the best score is a small share of the
 * most the query could score. Pure.
 */
import type { Chunk } from "./model.ts";

export const K1 = 1.2;
export const B = 0.75;
/** [pack default] Below this share of the query's maximum possible score, search answers "no confident match". */
export const MIN_RATIO = 0.2;

const STOP = new Set([
  "a", "an", "the", "and", "or", "of", "to", "in", "on", "for", "by", "with", "at", "as", "is", "are", "be", "been", "was", "were", "this",
  "that", "these", "those", "it", "its", "from", "into", "any", "all", "such", "shall", "will", "may", "which", "who", "what", "when", "where",
  "how", "do", "does", "our", "we", "you", "your", "their", "they", "them", "there", "per", "than", "then", "if", "so", "not",
]);

const CURRENCY: Record<string, string> = { $: "usd", "€": "eur", "£": "gbp", "¥": "jpy" };

export function stem(word: string): string {
  let w = word.replace(/['’]s$/, "");
  if (w.length > 3 && w.endsWith("ies")) w = `${w.slice(0, -3)}y`;
  else if (w.length > 3 && w.endsWith("s") && !w.endsWith("ss")) w = w.slice(0, -1);
  if (w.length > 5 && w.endsWith("ing")) w = w.slice(0, -3);
  else if (w.length > 4 && w.endsWith("ed")) w = w.slice(0, -2);
  // "Exclusivity" and "exclusive" are one subject.
  if (w.length > 7 && w.endsWith("ivity")) w = w.slice(0, -3);
  // "Benchmarker" and "subscriber" are the ones who benchmark and subscribe.
  if (w.length > 9 && w.endsWith("er")) w = w.slice(0, -2);
  if (w.length > 6 && w.endsWith("al")) w = w.slice(0, -2);
  if (w.length > 3 && w.endsWith("e")) w = w.slice(0, -1);
  return w;
}

/** Tokens for indexing and querying. Numbers lose their thousands separators; "56,000.00" also yields "56000". */
export function tokenize(text: string): string[] {
  const out: string[] = [];
  const re = /(\d{4}-\d{2}-\d{2})|(?:([$€£¥])\s?)?(\d[\d,]*(?:\.\d+)?)(\s?%)?|([\p{L}][\p{L}\p{N}'’]*(?:-[\p{L}\p{N}]+)*)/gu;
  for (const m of text.toLowerCase().matchAll(re)) {
    if (m[1] !== undefined) {
      out.push(m[1]);
      continue;
    }
    if (m[3] !== undefined) {
      if (m[2] !== undefined) out.push(CURRENCY[m[2]] ?? m[2]);
      const plain = m[3].replace(/,/g, "").replace(/\.$/, "");
      out.push(plain);
      const whole = plain.replace(/\.0+$/, "");
      if (whole !== plain) out.push(whole);
      if (m[4] !== undefined) out.push(`${whole}%`);
      continue;
    }
    const word = m[5] ?? "";
    const parts = word.split("-");
    if (parts.length > 1) out.push(word);
    for (const part of parts) if (part.length > 1 && !STOP.has(part)) out.push(stem(part));
  }
  return out;
}

export interface IndexDoc {
  id: string;
  len: number;
  tf: Record<string, number>;
}

export interface IndexJson {
  schema_version: number;
  params: { k1: number; b: number; min_ratio: number };
  n_docs: number;
  avgdl: number;
  df: Record<string, number>;
  docs: IndexDoc[];
}

/** Index text for a chunk: its section path (so a section title matches its body) and its own text. */
export function chunkIndexText(chunk: Chunk): string {
  return `${chunk.node_path.join(" ")}\n${chunk.text}`;
}

export function buildIndex(chunks: Chunk[]): IndexJson {
  const df: Record<string, number> = {};
  // Printed table-of-contents chunks stay in chunks.jsonl but are never a search hit.
  const docs: IndexDoc[] = chunks.filter((chunk) => chunk.toc !== true).map((chunk) => {
    const tokens = tokenize(chunkIndexText(chunk));
    const tf: Record<string, number> = {};
    for (const t of tokens) tf[t] = (tf[t] ?? 0) + 1;
    for (const t of Object.keys(tf)) df[t] = (df[t] ?? 0) + 1;
    return { id: chunk.id, len: tokens.length, tf };
  });
  const avgdl = docs.length === 0 ? 0 : docs.reduce((n, d) => n + d.len, 0) / docs.length;
  const sortedDf: Record<string, number> = {};
  for (const key of Object.keys(df).sort()) sortedDf[key] = df[key] ?? 0;
  return { schema_version: 1, params: { k1: K1, b: B, min_ratio: MIN_RATIO }, n_docs: docs.length, avgdl, df: sortedDf, docs };
}

export function idf(index: IndexJson, term: string): number {
  const df = index.df[term] ?? 0;
  return Math.log(1 + (index.n_docs - df + 0.5) / (df + 0.5));
}

export interface Scored {
  id: string;
  score: number;
  ratio: number;
  matched: string[];
}

export interface SearchOutcome {
  terms: string[];
  /** Query terms that occur nowhere in the document. They do not count toward max_possible. */
  missing_terms: string[];
  max_possible: number;
  best_ratio: number;
  abstained: boolean;
  scored: Scored[];
}

export function searchIndex(index: IndexJson, query: string, k: number, minRatio = MIN_RATIO): SearchOutcome {
  const terms = [...new Set(tokenize(query))];
  const k1 = index.params.k1;
  const b = index.params.b;
  // Each term's contribution approaches idf * (k1 + 1) as its frequency grows, so this bounds any score. The bound
  // covers only terms the document contains: an extra query word that appears nowhere ("termination fee clause"
  // when the document never says "clause") cannot make a good match abstain. A query none of whose terms occur
  // abstains outright.
  const present = terms.filter((t) => (index.df[t] ?? 0) > 0);
  const missing = terms.filter((t) => (index.df[t] ?? 0) === 0);
  const maxPossible = present.reduce((n, t) => n + idf(index, t) * (k1 + 1), 0);
  const scored: Scored[] = [];
  for (const doc of index.docs) {
    let score = 0;
    const matched: string[] = [];
    for (const t of terms) {
      const f = doc.tf[t] ?? 0;
      if (f === 0) continue;
      matched.push(t);
      const norm = index.avgdl > 0 ? doc.len / index.avgdl : 1;
      score += (idf(index, t) * f * (k1 + 1)) / (f + k1 * (1 - b + b * norm));
    }
    if (score > 0) scored.push({ id: doc.id, score, ratio: maxPossible > 0 ? score / maxPossible : 0, matched });
  }
  scored.sort((x, y) => y.score - x.score || x.id.localeCompare(y.id));
  const best = scored[0]?.ratio ?? 0;
  return { terms, missing_terms: missing, max_possible: maxPossible, best_ratio: best, abstained: present.length === 0 || best < minRatio, scored: scored.slice(0, Math.max(1, k)) };
}
