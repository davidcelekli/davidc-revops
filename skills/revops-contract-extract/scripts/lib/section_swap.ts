/**
 * A section of an earlier paper is deleted and new text put in its place. New wording amends the paper. When the section
 * lists what was sold (products, quantities, prices), the old lines end and new ones start: that replaces a part.
 * The section's name decides, else the new text when it is in the same document, else it is left to the reader. Pure.
 */
export type SectionSwap = { kind: "replaces_part" | "amends_earlier_paper"; /** Nothing showed which kind of section it is. */ read: boolean };

export const READ_THE_SECTION = "The paper does not show what this section holds, and ARR depends on it: read it. New wording amends the order. If the section lists the products, quantities or prices sold, it is replaces_part: swap those lines' ARR.";

const NUMBER = String.raw`(?:[\dA-Z][\d.]*(?:\([a-z\d]+\))*|[IVXL]+)`;
const SECTION = String.raw`(?:\b(?:sections?|clauses?|articles?|paragraphs?)\b|§+)`;
const SECTION_RE = new RegExp(SECTION, "gi");
const GONE = /\b(?:deleted|replaced|superseded|substituted(?!\s+for\b)|withdrawn|struck(?:\s+out)?|removed|revoked|rescinded|restated|amended\b[^.;]{0,60}\bto\s+read|(?:shall|will|is\s+to)\s+(?:now\s+)?(?:be\s+)?read|now\s+reads?|(?:is|are)\s+given|receives?|gets?|gives?\s+way)\b/i;
const NEW_ONE = /\b(?:replac\w+|supersed\w+|substitut\w+|restated|to\s+read|reads?\s+as|gives?\s+way\s+to|(?:new|following|revised)\s+(?:section|clause|article|wording|text|version|provisions?))\b/i;
const NOT_DONE = /\b(?:may|might|if|unless|not|never|neither|nor|can|cannot|would)\b/i;
/** "The first sentence of Section 4", "the price in Section 4": a thing inside the section, not the section. */
const INSIDE = /\b(?:in|of|under|at|from|to|within|by)\s+(?:the\s+|that\s+|your\s+|our\s+)?$/i;
const THING_INSIDE = /\b(?:sentences?|paragraphs?|lines?|words?|phrases?|figures?|numbers?|amounts?|sums?|percentages?|rates?|prices?|pricing|fees?|charges?|periods?|dates?|definitions?|references?|tables?|lists?|grids?|schedules?|products|services|quantities)\s+(?:["“][^"”]*["”]\s+)?(?:in|of|under|at|from|to)\s+(?:the\s+)?$/i;
const ALL_OF_IT = /\b(?:text|whole|entirety|contents?|wording|provisions|all)\s+of\s+(?:the\s+)?$/i;
const LIST_INSIDE = /\b(?:(?:price|pricing|fee|rate|product|order|quantity)s?\s+(?:table|list|schedule|grid)|(?:table|list|schedule)\s+of\s+(?:products|prices|fees|rates|services|quantities))\s+(?:in|of|under|at)\s+(?:the\s+)?$/i;

const LIST_WORD = /\b(?:(?:price|pricing|fee|rate|product|order|quantity)s?\s+(?:table|list|schedule|grid)|(?:table|list|schedule)\s+of\s+(?:products|prices|fees|rates|services|quantities))\b/i;

const KIND_OF = String.raw`(?:(?:the|your|our|and|annual|monthly|quarterly|yearly|total|contract|subscription|licen[cs]ed?|licen[cs]es?|software|platform|products?|services?|hardware|equipment|users?|seats?|units?|net|agreed|applicable|initial|recurring|one-?time|implementation|professional|cloud|saas|order(?:ed)?|purchased|customer['’]?s?|client['’]?s?|list|usage|commercial)\s+)*`;
const SOLD_THING = String.raw`(?:fees?|pric(?:es?|ing)|charges|rates|products?|goods|quantit(?:y|ies)|subscriptions?|line\s+items?|items|bill\s+of\s+materials|order(?:ed)?\s+(?:details?|summary|items?|lines?|products?|services?)|(?:products?|services?|subscriptions?|licen[cs]es?|items?|goods|modules?)\s+(?:ordered|purchased|sold|and\s+quantit(?:y|ies)|details?|summary)|what\s+(?:you|the\s+customer)\s+(?:buys?|bought|ordered|(?:is|are)\s+buying|pays?|gets?)|what\s+(?:it|this)\s+costs|(?:your|the)\s+order|licen[cs]es|modules|seats|contract\s+(?:value|price|sum)|consideration)`;
const SOLD_NAME = new RegExp(String.raw`^${KIND_OF}${SOLD_THING}(?:\s+(?:table|list|schedule|summary|details?|section|ordered|purchased))?$`, "i");
/** Names that fit a list of what was sold as well as plain wording. */
const EITHER_NAME = /^(?:(?:the|your|our|professional|managed|support|commercial|special|key|additional|other)\s+)*(?:services?|commercials?|terms|commercial\s+terms|scope(?:\s+of\s+(?:work|services?))?|order|details?|schedule|summary|deliverables|business\s+terms)$/i;

type Name = "sold" | "mixed" | "either" | "wording";
/** "Fees and Payment" lists fees; "Payment Terms", "Late Fees", "Price Increases" and "Fee Adjustments" are wording. */
function nameKind(raw: string): Name | undefined {
  const name = raw.replace(/["“”'‘*_]+/g, " ").replace(/’(?!s)/g, " ").replace(/^\W*(?:(?:sections?|clauses?|articles?)\s+)?(?:\d[\d.]*|[IVXL]+)?[.):\s–—-]*/i, "").replace(/[\s.:;,–—-]+$/, "").replace(/\s+/g, " ").trim();
  if (!/\p{L}{3,}/u.test(name)) return undefined;
  if (SOLD_NAME.test(name)) return "sold";
  const parts = name.split(/\s*(?:,|;|&|\/|\band\b)\s*/i).filter((p) => p !== "");
  // In "Fee and Price Increases" the last word belongs to both.
  const tail = /\b(?:increases?|adjustments?|changes?|caps?|reviews?|disputes?|protection|refunds?|restrictions?)$/i.test(name);
  if (!tail && parts.length > 1 && parts.some((p) => SOLD_NAME.test(p))) return parts.every((p) => SOLD_NAME.test(p)) ? "sold" : "mixed";
  return EITHER_NAME.test(name) ? "either" : "wording";
}

/** Names the sentence gives the section: "Section 4 (Fees)", "Article 5 - Products and Pricing", "the Fees section". */
function namesIn(before: string, span: string): string[] {
  const out: string[] = [];
  const ahead = /\b(?:the|your|our)\s+["“]?((?:[\w’'&,-]+\s+){0,5}[\w’'&-]+)["”]?\s+$/i.exec(before)?.[1];
  if (ahead !== undefined && !/\b(?:whole|entire|text|of|in|following|existing|current|original|old|new|said|relevant|present|previous)\b/i.test(ahead)) out.push(ahead);
  const marked = /["“(]+([^"“”()]{3,80})["”)]+/g;
  for (const m of span.matchAll(marked)) out.push(m[1] ?? "");
  const rest = span.replace(marked, " , ").replace(/\b(?:headed|titled|entitled|called|named|on|about)\b/gi, " : ")
    // "... of Order Form QT-31 dated 4 May" names the paper, up to the next mark.
    .replace(/\b(?:of|to|in|under|from|dated)\s[^,:]*/gi, " , ");
  for (const p of rest.split(/\s*[,:–—]\s*|\s-\s/)) out.push(p.replace(new RegExp(String.raw`^\s*(?:${SECTION})?\s*(?:(?:nos?\.?\s*)?${NUMBER}(?![\p{L}])(?:\s*(?:,|and|to|&)\s*(?=${NUMBER}(?![\p{L}])))?\s*)*`, "u"), ""));
  return out.filter((n) => /\p{L}{3,}/u.test(n) && !/^\W*(?:the\s+)?(?:(?:[\w-]+\s+){0,3}(?:agreement|contract|order\s+form|msa)\b|(?:[\w-]+\s+){0,3}order\s*$|as\s+(?:amended|set)|dated|and\s*$|each|both|thereof|above|below|which|it\b|the\s*$|(?:is|are|shall|will|hereby|be|has|have)\b)/i.test(n));
}

const ABOUT_ELSE = /\b(?:late|overdue|interest|liabilit\w*|liable|damages|insur\w*|penalt\w*|refund\w*|credits?|increas\w*|uplift|exceed\w*|cap(?:ped)?|terminat\w*|expenses?|disput\w*|tax(?:es)?|minimum\s+insurance|reassign\w*|transfer\w*|(?:processing|handling|administrative|admin|reconnection|reinstatement)\s+(?:fees?|charges?))\b/i;
const MONEY = String.raw`(?:(?:[$€£¥₹]|\b(?:USD|EUR|GBP|CHF|INR|SGD|AUD|CAD|JPY|SEK|NOK|DKK)\b)\s?\d[\d.,' ]*|\b\d[\d.,']*\s?(?:[$€£¥₹]|(?:USD|EUR|GBP|CHF|INR|SGD|AUD|CAD|JPY|SEK|NOK|DKK)\b))`;
const UNIT = String.raw`(?:seats?|users?|licen[cs]es?|units?|modules?|devices?|sites?|subscriptions?|machines?|agents?|credits|items?|packs?|pieces?)`;
const COUNTED = new RegExp(String.raw`\b\d[\d,.]*\s+(?:[\w-]+\s+){0,3}?${UNIT}\b`, "i");
const PER_UNIT = new RegExp(String.raw`${MONEY}\s*(?:\w+\s+)?(?:per|an?|each|/|for\s+each)\s*(?:[\w-]+\s+){0,2}?${UNIT}?\b`, "i");
const PRICED_LABEL = new RegExp(String.raw`^\W*(?:[\d.]+\s+)?${KIND_OF}(?:fees?|prices?|charges?|quantity|qty|unit\s+price|seats|users|licen[cs]es)\b(?:\s+\([^)]*\))?\s*(?::|\bis\b|\bare\b|\bof\b)\s*(?:${MONEY}|\d)`, "i");
const THING_COLUMN = /\b(?:products?|items?|modules?|sku|part\s+(?:no|number)|services?|description|plan|licen[cs]es?|subscription)\b/i;
const FIGURE_COLUMN = /\b(?:qty|quantity|seats|users|units|price|fees?|amount|charge|rate|cost|total)\b/i;
const CELLS = /\s\|\s|\t|\S {3,}\S/;

/** The new text prints products, quantities or prices. Money in passing (interest, a cap, a refund) does not count. */
export function listsWhatWasSold(text: string): boolean {
  const lines = text.split("\n").map((l) => l.trim()).filter((l) => l !== "");
  return lines.some((line, i) => {
    if (ABOUT_ELSE.test(line)) return false;
    if (CELLS.test(line) && THING_COLUMN.test(line) && FIGURE_COLUMN.test(line) && lines.slice(i + 1, i + 4).some((l) => CELLS.test(l) && /\d/.test(l))) return true;
    return PRICED_LABEL.test(line) || (COUNTED.test(line) && (new RegExp(MONEY, "i").test(line) || PER_UNIT.test(line))) || (PER_UNIT.test(line) && new RegExp(String.raw`(?:per|each|/|for\s+each|an?)\s*(?:[\w-]+\s+){0,2}?${UNIT}\b`, "i").test(line));
  });
}

/** "The substitution of the wording below for that now standing in Section 2": old text goes, new text comes. */
const FOR_THAT_IN = /\bsubstitut\w*\s+(?:of\s+)?([^.;]{1,120}?)\s+for\s+(?:that|those|the\s+(?:present\s+|existing\s+|current\s+)?(?:words?|wording|text|provisions?|language|one))\s+(?:[\w-]+\s+){0,3}?(?:in|of|at|under)\s+(?:the\s+)?$/i;
/** "By the replacement of Article 6 with ...", "by exchanging the present text of Section 8 for ...". */
const NOUN_FORM = /\b(?:(?:replacement|deletion|exchange|substitution)\s+of|exchang(?:e|es|ing))\s+(?:the\s+)?(?:(?:existing|current|original|old|present|whole|entire)\s+)?(?:(?:text|wording|contents?)\s+of\s+)?(?:the\s+)?$/i;

/** `after`: the text that follows the sentence in the same document, as far as it can be the new section (`newTextAfter`). */
export function sectionSwap(raw: string, after = ""): SectionSwap | null {
  // A sentence of thousands of words is a broken layout: its first part is read, so the time stays in proportion.
  const text = raw.slice(0, 6000).replace(/[*_`]+/g, "").replace(/\s+/g, " ").trim().slice(0, 3000);
  let found: SectionSwap | null = null;
  for (const m of [...text.matchAll(SECTION_RE)].slice(0, 40)) {
    const before = text.slice(0, m.index);
    const tail = text.slice(m.index);
    if (/\bthis\s+$/i.test(before) || /^\S+\s+(?:headings?|titles?|numbers?|numbering|references?)\b/i.test(tail)) continue;
    // "Section 4 is deleted and replaced", or "replaces Section 4", "delete Section 4 and replace it".
    const swapped = FOR_THAT_IN.exec(before);
    if (swapped !== null && LIST_WORD.test(swapped[1] ?? "") && !NOT_DONE.test(before)) return { kind: "replaces_part", read: false };
    const noun = swapped !== null || NOUN_FORM.test(before);
    const active = noun || /\b(?:replac(?:e|es|ing)|delet(?:e|es|ing)|supersed(?:e|es|ing)|substituted\s+for|in\s+(?:the\s+)?place\s+of|instead\s+of)\s+(?:the\s+)?(?:(?:existing|current|original|old|whole\s+of|entire)\s+)?(?:the\s+)?(?:(?!(?:under|in|of|from|at|for|to)\s)[\w’'&-]+\s+){0,3}$/i.test(before);
    // The verb is outside the name: "(What You Get)" says nothing about the section.
    const verb = active ? undefined : GONE.exec(tail.replace(/\([^()]*\)|["“][^"“”]*["”]/g, (q) => "_".repeat(q.length)));
    if (!active && (verb === null || verb === undefined || /[.;]\s/.test(tail.slice(0, verb.index).replace(/\bno\.\s/gi, " ")))) continue;
    const head = noun ? (/^[^,.;:]*?(?=\s+(?:and|with|by|for)\s|[,.;:]\s|[,.;:]?$)/i.exec(tail)?.[0] ?? tail) : active ? (/^[^.;]*?(?=\s+(?:and|with|by|shall|is|are|as|in\s+its)\s+(?:replac|substitut|the\s+following|the\s+text|be\b|hereby|entirety|set|follows)|[.;:]\s|[.;:]?$)/i.exec(tail)?.[0] ?? tail) : tail.slice(0, verb?.index);
    if (NOT_DONE.test(`${before} ${head}`.replace(/\bMay\s+(?=\d)|(?<=\d\s|\d(?:st|nd|rd|th)\s|\bof\s)May\b/g, " ")) || !(active || NEW_ONE.test(text))) continue;
    if (!active && INSIDE.test(before) && !ALL_OF_IT.test(before)) {
      // The whole price table of a section is the list itself; a sentence or a figure in it is wording changed in place.
      // "The table in Section 2 is replaced by this one:" and a price table after it.
      if (/\b(?:tables?|lists?|grids?|schedules?)\s+(?:in|of|under|at)\s+(?:the\s+)?$/i.test(before) && listsWhatWasSold(after)) return { kind: "replaces_part", read: false };
      if (THING_INSIDE.test(before) || (/\bin\s+$/i.test(before) && /["“”]/.test(tail))) found ??= { kind: LIST_INSIDE.test(before) ? "replaces_part" : "amends_earlier_paper", read: false };
      continue;
    }
    // "Clause 1: Clean slate. This contract ...": the number is this paper's own, and another subject follows.
    if (/\bthis\s+(?:[\w-]+\s+)?(?:contract|agreement|order|amendment|plan|letter|document)\b/i.test(head)) continue;
    const names = namesIn(active ? "" : before, head.replace(/\s+(?:(?:is|are|shall|will|be|has|have|been|hereby|also|now)\s*)+$/i, "")).map(nameKind);
    const rest = text.slice(m.index + head.length);
    const given = rest.slice(Math.max(0, rest.search(/:\s/)));
    const title = after.split("\n").find((l) => l.trim() !== "") ?? "";
    if (title.split(/\s+/).length <= 8 && !/[|\d$€£]/.test(title.replace(/^\W*(?:section|clause|article)?\s*[\d.]+/i, ""))) names.push(nameKind(title));
    if (names.includes("sold")) return { kind: "replaces_part", read: false };
    if (names.includes("wording")) { found ??= { kind: "amends_earlier_paper", read: false }; continue; }
    const fresh = `${/:\s/.test(rest) ? given : ""}\n${after}`;
    if (listsWhatWasSold(fresh)) return { kind: "replaces_part", read: false };
    // "Fees and Payment": half of it lists prices. Without the new text it counts as that; text without a price does not.
    if (names.includes("mixed") && fresh.replace(/[^\p{L}]/gu, "").length < 12) return { kind: "replaces_part", read: false };
    found = { kind: "amends_earlier_paper", read: true };
  }
  return found ?? (MOVED.test(text) && !NOT_DONE.test(text) ? { kind: "amends_earlier_paper", read: false } : null);
}

/** "The pricing in Section 4 is changed from 10 to 12": a figure moved in place. */
const MOVED = new RegExp(String.raw`\b(?:in|of|under|at)\s+(?:the\s+)?${SECTION}\s*${NUMBER}[^;]{0,80}?\b(?:is|are|shall\s+be)\s+(?:hereby\s+)?(?:changed|increased|reduced|raised|lowered|amended|modified|varied)\s+from\s+\S[^;]{0,40}?\s+to\s`, "i");

const ANNOUNCED = /\b(?:following|below|as\s+follows|hereunder|set\s+out|new\s+(?:text|wording|version))\b|:\s*$/i;
const OTHERWISE = /\b(?:except\s+as|save\s+as|otherwise|all\s+other|remains?\s+in\s+(?:full\s+)?(?:force|effect)|in\s+witness)\b/i;
/** The text after a sentence, as far as it can be the new section: to the paper's own next clause or the next heading. */
export function newTextAfter(raw: string, following: Iterable<{ text: string; kind: string }>): string {
  if (!ANNOUNCED.test(raw.replace(/[*_]+/g, "").trim()) || sectionSwap(raw) === null) return "";
  const number = new RegExp(String.raw`${SECTION}\s*(\d+)`, "i").exec(raw)?.[1];
  const out: string[] = [];
  for (const { text, kind } of following) {
    if (out.length >= 60) break;
    if (kind === "contents" || kind === "instruction_like") continue;
    const plain = text.replace(/^[\s"“'‘*_#>]+/, "");
    const own = /^(?:(?:section|clause|article)\s+)?(\d+)(?:(?:\.\d+)+|[.):])\s*(?=\D|$)/i.exec(plain)?.[1];
    if ((kind === "heading" && out.length > 0 && own !== number) || (own !== undefined && own !== number) || OTHERWISE.test(text) || sectionSwap(text) !== null) break;
    out.push(text);
  }
  return out.join("\n");
}
