import { foreignTermInName, grants, hides, money, pairs, plainWording, readable, spans } from "./grants.ts";

/**
 * Facts: names, addresses, titles, labels, contacts, references. A fact is judged by its shape, not by single words in
 * it: "Doctors Without Borders" and "VP, Contracts & Liability" are what they look like. It waits when it holds a
 * clause: an obligation or a right, a sentence, money, or a time span. Every fact is listed for the approver; only one
 * with the strict shape of its kind is left out of the wording's hash.
 */

/** `label`: a document's or a party's own name, which may say how long the term is. */
export type Shape = "name" | "label" | "address" | "email" | "phone" | "reference";

/** "None given", for a fact that may be absent (a PO number, a tax id, a phone). */
const ABSENT = /^(?:-+|\u2013|\u2014|n\.?\s?\/?\s?a\.?|nil|none|none (?:given|provided|required|yet|issued)|no (?:po|purchase order|vat|tax id|tax number|number|phone|reference)(?: (?:number|required|needed|used|issued))?|not (?:applicable|required|needed|provided|available|issued|registered|given|yet issued)(?: for (?:po|vat))?|(?:(?:po|purchase order|vat|tax|sales tax|gst) )?(?:exempt|not required|not applicable|n\/a|pending|to follow|tbc|tbd)(?: ?\([\p{L} ]{1,40}\))?|(?:to be|will be) (?:confirmed|provided|advised|supplied|issued|determined)|(?:tax|vat)[ -]exempt(?: (?:charity|organisation|organization|entity|status))?|same as (?:above|registered(?: (?:address|office))?|billing(?: address)?|customer)|as above|see above)\.?$/iu;
export const noneGiven = (raw: string): boolean => {
  const value = readable(raw);
  return ABSENT.test(value) && !grants(value);
};

const JOINS = new Set("of the and for in at on to de la le les du des da do dos das del della di von van der den ter ten zu zur et y e o und en i a al el los las & + - / by with c/o s/n nr no bis ul sur aan am an im auf og och ja".split(" "));
const wordsOf = (value: string) => value.split(/[\s,()[\]/|]+/).filter(Boolean);
/** Words in small letters that are not the joining words of names: a name has few, a sentence is made of them. */
const small = (value: string) => wordsOf(value).filter((word) => /^\p{Ll}[\p{Ll}'-]*[.:;]?$/u.test(word) && !JOINS.has(word.replace(/[.:;]$/, "")));

/** A verb or a relative word in small letters: names do not have them, sentences do. */
const SENTENCE = /(?<![\p{L}\p{N}'])(?:who|which|whose|is|are|was|were|be|been|has|have|had|does|shall|must|may|will|would|should|could|cannot|pays?|paying|owes?|gets?|keeps?|agrees?|applies|unless|until|whenever|if|because|therefore|otherwise|never)(?![\p{L}\p{N}'])/u;
/** Any one of these waits in a fact, with its capitals or without. */
const CLAUSE = /(?<![\p{L}\p{N}])(?:(?:customer|client|buyer|provider|seller|supplier|vendor|party|either side|fees?|prices?) (?:shall|must|may|will|can|owes?|pays?)|notwithstanding|net \d+)(?![\p{L}\p{N}])/iu;

/** Forms of company, and "no. 12", which hold words a term uses too. */
const LEGAL_FORM = /(?<![\p{L}\p{N}])(?:(?:un)?limited liability (?:company|partnership|limited partnership)|unlimited company|with limited liability|(?:beschrankter|beschraenkter) haftung|responsabilite limitee|responsabilidad (?:limitada|ltda)|responsabilita limitata|responsabilidade limitada)(?![\p{L}\p{N}])|\u6709\u9650\u8cac\u4efb|\u6709\u9650\u8d23\u4efb/giu;
const NUMBERED = /(?<![\p{L}\p{N}])n(?:o|r|um|umber)s?\.? ?(?=#?[\p{L}-]{0,6}\d)/giu;

/**
 * A short run of capitalised words with nothing set off from it is somebody's name, whatever the words are ("Best Price
 * Pharmacy", "24 Hour Fitness USA, LLC"): a term put into a name comes after a comma, a bracket or a dash. It is listed
 * and stays in the hash like any name without the strict shape.
 */
const COMPANY = /,? (?:inc|incorporated|llc|l\.l\.c|ltd|limited|llp|lp|plc|p\.l\.c|corp|corporation|co|company|gmbh|ag|kg|se|sa|s\.a|sas|sarl|srl|s\.r\.l|spa|s\.p\.a|bv|b\.v|nv|n\.v|ab|as|a\/s|oy|kk|pty ltd|pte ltd|dac|foundation|trust)\.?$/iu;
const properName = (value: string): boolean => {
  const own = value.replace(COMPANY, "");
  const words = own.split(" ");
  return words.length <= 5 && !/[,;:.()[\]/|]|(?:^| )-+(?: |$)/.test(own) && words.every((word) => /^[\p{Lu}\p{Lo}\d]/u.test(word) || JOINS.has(word)) && words.filter((word) => /^\p{Lu}/u.test(word)).length >= (own === value ? 2 : 1)
    && !CLAUSE.test(own) && !money(own) && !/(?<!\p{L})(?:until|till|before|after|unless|if|shall|must|may|any ?time|waived|refund\w*|cancel\w*)(?!\p{L})/iu.test(own);
};
/** A number on a form is a code: a word for money or leaving in it is no part of one. */
const CODE = /(?<![\p{L}\p{N}])(?:free|fees?|off|exit|refund\w*|cancel\w*|waive\w*|credits?|discounts?|void|taxes|borne|terminat\w*|renew\w*|optional|unlimited|pays?|paid)(?![\p{L}\p{N}])/iu;
/** Why a fact needs approval, or null when it is what the blank asks for. */
export function factReason(shape: Shape, raw: string): string | null {
  const shown = plainWording(raw);
  if (hides(raw)) return "it hides characters or pulls letters apart";
  if (noneGiven(raw)) return null;
  const value = readable(raw);
  // An email says what it says between its dots and dashes too.
  const said = (shape === "email" ? value.replace(/[.@_+-]+/g, " ") : value).replace(LEGAL_FORM, " ").replace(NUMBERED, "# ");
  if (shape === "name" && properName(value)) return null;
  if (value.includes(";") && shape !== "email" || SENTENCE.test(said) || CLAUSE.test(said) || grants(said) || pairs(said) || (foreignTermInName(said) && !(shape === "email" && /^[\p{L}]+[0-9]*@/u.test(value))) || (shape === "reference" && CODE.test(said))) return "it reads as a term, not as a plain fact";
  if (money(said)) return "it holds an amount or a percentage, which a plain fact does not";
  if (shape !== "label" && spans(said)) return "it holds a time span, which a plain fact does not";
  if (small(value).length >= (shape === "address" ? 7 : 5)) return "it is a sentence, not a plain fact";
  const length = [...shown].length;
  if (shape === "address" ? length > 250 || wordsOf(value).length > 40 : length > 120 || wordsOf(value).length > 14) return "it is longer than such a fact is";
  if (shape === "email" && !/[^\s@]@[^\s@]+\.[^\s@]/.test(value)) return "it is not an email address";
  if (shape === "phone" && (value.match(/\d/g) ?? []).length < 4) return "it is not a phone number";
  return null;
}

/** Has it the strict shape of its kind, so a new one changes nothing a lawyer read? */
export function strictFact(shape: Shape, raw: string): boolean {
  if (factReason(shape, raw) !== null) return false;
  if (noneGiven(raw)) return true;
  const value = plainWording(raw);
  const words = value.split(" ").length;
  switch (shape) {
    case "email": return /^[^\s@]{1,64}@[^\s@]{1,190}$/.test(value);
    case "phone": return /^[+(\d][\d ()./+-]{2,40}(?: ?(?:x|ext\.?) ?\d{1,6})?$/i.test(value);
    // An identifier: at least one digit, and every word of letters alone an abbreviation in capitals (PO 4471, GB 123 4567 89).
    case "reference": return value.length <= 60 && words <= 5 && /\d/.test(value) && /^[A-Za-z0-9 ./_:#&()-]+$/.test(value) && value.split(" ").every((word) => /\d/.test(word) || /^(?:[A-Z]{1,5}|No|no|Ref|ref)[.:#-]*$|^[#/-]$/.test(word));
    // Capitals, numbers and joining words only. A word in small letters is kept in the hash.
    case "name": case "label": return words <= 12 && small(value).length === 0;
    case "address": return words <= 25 && small(value).length <= 1;
  }
}

/** A person's typed name, as a signature: letters and what stands between them, each name with a capital or in a script without any. */
export function personName(raw: string): boolean {
  const value = plainWording(raw);
  if (factReason("name", raw) !== null || [...value].length > 100 || !/^[\p{L}\p{M}][\p{L}\p{M}\s.,'\u2018\u2019\u02bc\u00b7\u30fb\u2010-\u2014-]*$/u.test(value)) return false;
  const words = value.split(/[\s,]+/).filter(Boolean);
  // One typed all in small letters is still a name when it is short.
  return words.length <= 9 && (small(value).length <= 1 || (value === value.toLowerCase() && words.length <= 4));
}
