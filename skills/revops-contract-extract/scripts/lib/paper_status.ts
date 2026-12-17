/**
 * Amendments that set nothing: withdrawn or replaced by another one, marked as a draft, or written for another customer
 * and another order. Their values are still named, in a flag, so nobody has to find out why one is missing. Pure.
 */
import type { Section } from "./amendments.ts";

const ORDINALS = ["first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth", "ninth", "tenth"];
const WORDS = ["one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"];
const NAMED = String.raw`(?:amendment\s+(?:agreement\s+)?(?:(?:no\.?|number|#)\s*)?(\d{1,3}|${WORDS.join("|")})\b|(${ORDINALS.join("|")}|\d{1,2}(?:st|nd|rd|th))\s+amendment\b|change\s+order\s+(?:(?:no\.?|number|#)\s*)?(\d{1,3})\b)`;

const numberOf = (m: RegExpExecArray | RegExpMatchArray): number => {
  const word = (m[1] ?? m[2] ?? m[3] ?? "").toLowerCase();
  const at = Math.max(WORDS.indexOf(word), ORDINALS.indexOf(word));
  return at >= 0 ? at + 1 : Number.parseInt(word, 10);
};

const ENDS = String.raw`(?:withdraw(?:n|s)?|withdrew|replace[sd]?|supersede[sd]?|rescind(?:ed|s)?|revoke[sd]?|cancel(?:s|led|ed)?|annul(?:s|led)?|terminate[sd]?|void(?:s|ed)?|set\s+aside)`;
const GONE = new RegExp(String.raw`^["”’)\s,]*(?:(?:dated|of)\s[^,;.]{1,30},?\s+)?(?:(?:is|was|are|has\s+been|shall\s+be|stands?)\s+(?:hereby\s+|now\s+|null\s+and\s+)?${ENDS}|(?:has|shall\s+have|is\s+of|will\s+have)\s+no\s+(?:further\s+)?(?:force|effect)|no\s+longer\s+applies|never\s+took\s+effect|(?:is|are|shall\s+be)\s+(?:hereby\s+)?(?:deemed|treated)\s+(?:as\s+)?(?:(?:never|not)\s+to\s+have\s+been|void|withdrawn|cancelled|of\s+no\s+effect))\b`, "i");
const ENDS_IT = new RegExp(String.raw`\b${ENDS}(?:\s+(?:and|or)\s+${ENDS})?\s+(?:in\s+(?:full|its\s+entirety)\s+)?(?:the\s+|its\s+)?["“‘(\s]*$`, "i");
const HOLD = /\b(?:not|never|nor|neither|if|unless|until|should|may|might)\b|n['’]t\b/i;

/** Numbers of the amendments this text ends: "replaces Amendment No. 1", "the First Amendment is withdrawn". */
export function endedHere(text: string): number[] {
  const out = new Set<number>();
  for (const sentence of text.replace(/\bno\.\s*/gi, "no ").split(/(?<=[.;!?])\s+|\n/)) {
    if (sentence.length > 1500 || HOLD.test(sentence.replace(/\bnever\s+(?:to\s+have|took)\b|\bnot\s+to\s+have\b/gi, " "))) continue;
    for (const m of sentence.matchAll(new RegExp(NAMED, "gi"))) {
      const at = m.index ?? 0;
      const before = sentence.slice(0, at);
      // "Section 3 of Amendment No. 1 is replaced": a part of it only.
      if (/\b(?:of|in|under|to|by|with)\s+(?:the\s+)?["“‘(]*$/i.test(before)) continue;
      if (GONE.test(sentence.slice(at + m[0].length)) || (ENDS_IT.test(before) && !/\b(?:is|are|was|be|been)\s+(?:hereby\s+)?\w+\s+(?:the\s+)?["“‘(\s]*$/i.test(before))) out.add(numberOf(m));
    }
  }
  return [...out];
}

/** The number an amendment gives itself, in its title or first lines. */
export function ownNumber(text: string): number | undefined {
  const m = new RegExp(NAMED, "i").exec(text.slice(0, 400));
  return m === null ? undefined : numberOf(m);
}

const DRAFT = /^\W*(?:unsigned\s+|working\s+|first\s+|final\s+)?draft(?:\s*$|\s*[-–—:(,|]|\s+(?:v\.?\s*)?\d|\s+(?:version|copy|for|only|not|amendment|of)\b)|[-–—:(|]\s*draft\W*$|\bnot\s+for\s+(?:signature|execution)\b|\bfor\s+discussion\s+(?:purposes\s+)?only\b|^\W*subject\s+to\s+contract\W*$|\bthis\s+is\s+(?:only\s+)?a\s+draft\b/i;

/** The line that marks the paper as a draft: in its first lines, or standing alone on a short line. */
export function draftMark(text: string): string | undefined {
  const lines = text.split("\n").map((l) => l.replace(/^#+\s*/, "").trim()).filter((l) => l !== "");
  return lines.slice(0, 6).find((l) => l.length <= 120 && DRAFT.test(l));
}

/** Signature lines, all of them empty. */
export function blankSignature(text: string): boolean {
  const lines = text.split("\n").filter((l) => /^\W*(?:signed(?:\s+by)?|signature|by|sign\s+here)\s*:|_{6,}/i.test(l.trim()));
  if (lines.length === 0) return false;
  return lines.every((l) => {
    const rest = l.replace(/[_.…\s|]+/g, " ").replace(/\b(?:signed(?:\s+by)?|signature|by|sign\s+here|name|title|date|for(?:\s+and\s+on\s+behalf\s+of)?|customer|client|provider|vendor|supplier|the)\b/gi, " ");
    return !/[\p{L}\d]/u.test(rest);
  });
}

/** Marks each amendment that another one ends, or that is a draft. `texts` are the sections' own texts, `names` what to call them. */
export function withhold(sections: Section[], texts: readonly string[], names: readonly string[]): void {
  const numbers = sections.map((s, i) => (s.kind === "amendment" ? ownNumber(`${s.title}\n${texts[i] ?? ""}`) : undefined));
  sections.forEach((s, i) => {
    if (s.kind !== "amendment") return;
    const mark = draftMark(texts[i] ?? "");
    if (mark !== undefined) s.withheld = `it is marked as a draft ("${mark.slice(0, 80)}")`;
  });
  sections.forEach((s, i) => {
    // A draft ends nothing.
    if (s.kind !== "amendment" || s.withheld !== undefined) return;
    for (const n of endedHere(texts[i] ?? "")) {
      const j = numbers.findIndex((x, k) => x === n && k !== i);
      const target = sections[j];
      if (target !== undefined) target.withheld = `${names[i] ?? s.title} says it is withdrawn or replaced`;
    }
  });
}
