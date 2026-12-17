import type { Block } from "./markdown.ts";
import { parseDocument, plain } from "./markdown.ts";
import { drawable, winAnsiChar } from "./pdf.ts";

/**
 * The words on a PDF this skill made, read back so two files can be compared by what they say. How a line or a cell is
 * broken depends on everything else in its table, so the text is compared with no spaces and no line breaks in it, and
 * a table's header row that is drawn again at the top of a page is not counted as new text.
 */

/** One page's words in the order they are drawn, without its footer. */
type Page = string[];
const FOOTER_BASELINE = "28";
/** The skill draws each word as `BT /F1 size Tf colour rg x y Td <hex> Tj ET`; the footer sits on one fixed line. */
const DRAWN = /\/F[123] ([\d.]+) Tf [^\n]*? rg [\d.-]+ ([\d.-]+) Td <([0-9a-f]*)> Tj ET/g;

export function pagesOf(pdf: Buffer): Page[] {
  const raw = pdf.toString("latin1");
  return [...raw.matchAll(/stream\n([\s\S]*?)\nendstream/g)].map((page) => [...page[1]!.matchAll(DRAWN)]
    .filter((one) => !(one[1] === "7.5" && one[2] === FOOTER_BASELINE)).map((one) => Buffer.from(one[3]!, "hex").reduce((text, byte) => text + winAnsiChar(byte), "")));
}

/** Does the file draw text, or an image, in any way but the skill's own? What is drawn so is not read here. */
export const drawsOtherwise = (pdf: Buffer): boolean => /\/Filter|\/Annots|\/XObject|\/AcroForm/.test(pdf.toString("latin1")) || [...pdf.toString("latin1").matchAll(/stream\n([\s\S]*?)\nendstream/g)].some((page) => /(?<![\w])(?:Tj|TJ|Do|BI)(?!\w)|[)>\]] *['"]/.test(page[1]!.replace(DRAWN, "")));

export type Fill = (field: "signature" | "date", role: string) => string | null;
const squeeze = (text: string) => text.replace(/\s/g, "");
/** Text as the PDF can draw it, with no spaces. */
const drawn = (text: string) => squeeze(drawable(text, new Set()));

/** The text of a file as one run of characters, and where each page starts in it. A field not signed yet is filled by `fill`. */
export interface Stream { text: string; pages: Set<number> }
export function streamOf(pages: readonly Page[], fill: Fill = () => null): Stream {
  const out: Stream = { text: "", pages: new Set() };
  for (const page of pages) {
    out.pages.add(out.text.length);
    for (const word of page) {
      // A field's label is the one word drawn with a space inside it.
      const field = /^(signature|date) \(([a-z0-9_]+)\)$/.exec(word);
      const value = field === null ? null : fill(field[1] as "signature" | "date", field[2]!);
      out.text += value === null ? squeeze(word) : drawn(value);
    }
  }
  return out;
}

const cellsText = (cells: Extract<Block, { type: "table" }>["header"]) => (cells ?? []).map((cell) => drawn(plain(cell))).join("");
/** The header rows of a document's tables, as they are drawn. */
export const headersOf = (markdown: string): string[] => [...new Set(parseDocument(markdown).flatMap((block) => {
  if (block.type !== "table" || block.header === null) return [];
  return [cellsText(block.header), cellsText(block.header.filter((_, index) => index % 2 === 0))];
}))].filter((one) => one !== "").sort((a, b) => b.length - a.length);

/** Where `found` stops saying what `wanted` says, as a sentence, or null when they hold the same text. */
export function textDifference(found: Stream, wanted: Stream, headers: readonly string[]): string | null {
  // A header row drawn again: at the start of a page, and already drawn before it.
  const again = (stream: Stream, at: number, seen: string) => (stream.pages.has(at) && at > 0 ? headers.find((one) => stream.text.startsWith(one, at) && seen.includes(one)) : undefined);
  let i = 0;
  let j = 0;
  for (;;) {
    const mine = again(found, i, found.text.slice(0, i));
    const theirs = again(wanted, j, wanted.text.slice(0, j));
    if (mine !== undefined && !wanted.text.startsWith(mine, j)) i += mine.length;
    else if (theirs !== undefined && !found.text.startsWith(theirs, i)) j += theirs.length;
    if (i >= found.text.length || j >= wanted.text.length || found.text[i] !== wanted.text[j]) break;
    i += 1;
    j += 1;
  }
  if (i >= found.text.length && j >= wanted.text.length) return null;
  const near = (text: string, at: number) => text.slice(Math.max(0, at - 12), at + 28);
  if (i >= found.text.length) return `it leaves out "${near(wanted.text, j)}"`;
  return j >= wanted.text.length ? `it says "${near(found.text, i)}" where the document does not` : `it says "${near(found.text, i)}" where the document says "${near(wanted.text, j)}"`;
}
