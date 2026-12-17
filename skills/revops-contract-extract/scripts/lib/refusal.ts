/**
 * Was a value asked for and turned down, or agreed after all? The verb can stand before the value ("the supplier vetoed a
 * discount of 5%"), after it ("a discount of 5% was asked for and denied") or in the next sentence ("The supplier said no").
 * What is turned down has to be the value: "5% applies; any further discount was refused" states 5%. Pure.
 */
/** Participles after the value. Each alternative takes the whole of what was said no to. */
const DOWN = String.raw`(?:reject|declin|refus|deni|dismiss|veto|rebuff|disallow|abandon|shelv|scrapp|oppos|block|quash|overrul|overturn)ed|dropped(?!\s+(?:to|from|by)\s)|withdrawn|withheld|(?:turned|voted|shot|knocked|struck)\s+(?:down|back)|ruled\s+out|thrown\s+out|(?:not|never)\s+(?:been\s+)?(?:agreed|accepted|granted|adopted|approved|allowed|given|offered|taken\s+up|pursued|authori[sz]ed)|unsuccessful|unacceptable`;
const NO_DEAL = String.raw`(?:remains?|is|are|was|were)\s+(?:still\s+)?(?:under\s+(?:discussion|negotiation|review|consideration)|to\s+be\s+agreed)|(?:came\s+to\s+nothing|fell\s+through|(?:is|was)\s+(?:off\s+the\s+table|out\s+of\s+the\s+question|not\s+(?:on\s+offer|on\s+the\s+table|possible))|got\s+nowhere|(?:met|got|received)\s+(?:with\s+)?(?:an?\s+)?(?:\w+\s+)?(?:refusal|rejection|no))`;
/** "Was refused", "and then withdrawn", "has not been granted"; "is never refused" and "cannot be withdrawn" are promises. */
const DOWN_AFTER = new RegExp(String.raw`\b(?:was|were|is|are|been|being|has|have|and|but|then|later)\s+(?:(?!(?:not|never|no|cannot|when|if|unless|until)\b)\w+\s+){0,3}?(?:${DOWN})\b|\b(?:${NO_DEAL})\b|\b(?:could|can|would|will|shall)\s*not\s+be\s+(?:agreed|accepted|granted|approved|allowed|offered|given|met)\b`, "i");
/** Somebody turns it down: "which the seller threw out". */
const DOWN_VERB = String.raw`(?:(?:reject|declin|refus|deni|dismiss|veto|rebuff|disallow|withh[eo]ld|oppos)(?:ed|es|s|ies)?|denies|blocked|quashed|overruled|withdrew|(?:turn|vot|shot|knock|shoot)(?:ed|s)?\s+(?:down|back)|rul(?:ed|es)\s+out|thr(?:ew|ows)\s+out|(?:said|says)\s+no|(?:did|does|would|will|could|can|do)\s*(?:not|n['’]t|never)\s+(?:agree|accept|grant|approve|consent|allow|give|offer|want)|cannot\s+(?:agree|accept|grant|approve|offer)|not\s+(?:yet\s+)?(?:agreed|accepted|approved|granted)|(?:was|is|were|are)\s+(?:not\s+(?:willing|prepared|able|ready)|unwilling|unable|not\s+in\s+a\s+position)\s+to)`;
const NAME = String.raw`(?!(?:is|are|was|were|be|been|not|never|no|may|shall|will|can|cannot|has|have|the|which|that)\b)[\w&.-]+`;
const HE = String.raw`(?:(?:the|our|its|their)\s+)?${NAME}(?:\s+${NAME}){0,2}\s+(?:(?:has|have|had|then|later|also)\s+)*`;
/** What the verb takes is something else: "refused any further discount", "rejected the longer term". */
const IT = String.raw`(?=\s*(?:$|[.;,!)]|(?:it|this|that|them|to\s+(?:agree|accept|grant|give|approve|do|it|this|that|these)|the\s+(?:idea|request|proposal|offer|suggestion|demand|discount|term|clause)|because|as|on|in|at|by|and|so)\b))`;
const HE_SAYS_NO = new RegExp(String.raw`(?:[,;]|\b(?:but|and|then|yet|which|that))\s+(?:(?:but|and|then|yet|which|that)\s+)?${HE}${DOWN_VERB}${IT}`, "iu");
const NEXT_SAYS_NO = new RegExp(String.raw`^\W*(?:(?:but|however|yet)\s*,?\s+)?${HE}${DOWN_VERB}${IT}`, "iu");
/** "The seller ruled out a discount of": the verb governs the value that follows in its own clause. */
const VERB = new RegExp(String.raw`^${DOWN_VERB}`, "i");
const GOVERNS = new RegExp(String.raw`(?<!\bmay\s+)\b${DOWN_VERB}\b[^,;:]*$`, "i");
/** "The request for a discount of", "pushed for a discount of": the value is what somebody wants. */
const WANTED = /\b(?:(?:requests?|wish(?:es)?|proposals?|bids?|demands?|pleas?|calls?|suggestions?|push(?:ed|es)?|press(?:ed|es)?|lobb(?:ied|ies)|argu(?:ed|es)|hop(?:ed|es)|ask(?:ed|s)?)\s+for|ideas?\s+of|sought|seeks|float(?:ed|s)|ba(?:u)?lk(?:ed|s)\s+at)\b[^,;:]*$/i;
const GRANTS = /\b(?:agree[ds]?|grant(?:ed|s)|accept(?:ed|s)|approve[ds]|allow(?:ed|s)|confirm(?:ed|s))\b/i;
/** "Turned a discount of 5% down". */
const SPLIT_VERB = /\b(?:turn|vot|knock|rul|threw|throw|shot|set|put)(?:ed|s|es|n)?\s+(?:(?!and\b|but\b)[\w-]+\s+){0,5}$/i;
/** "Was requested by the buyer", with no answer. */
const ONLY_ASKED = /^[^,;.]{0,30}?\b(?:was|were|has\s+been|had\s+been|is\s+being)\s+(?:\w+ly\s+|then\s+|also\s+|first\s+)?(?:requested|asked\s+for|sought|suggested|floated|demanded|discussed|considered|proposed)\b/i;
/** "... and granted by the seller", "was agreed", "and the seller accepted". "And was granted 8%" is a yes to another figure. */
const YES_AFTER = new RegExp(String.raw`(?<!\b(?:not|never)\s+)\b(?:was|were|is|are|been|and|then|but)\s+(?:(?:then|later|finally|also|hereby|eventually|\w+ly)\s+)?(?:agreed|granted|accepted|approved|confirmed)\b(?![^.;]{0,40}?(?:\d\s*%|[$€£]|\bnet\s+\d|\d,\d{3}|\b\d+\s+(?:days|months|years)\b|\b(?:smaller|lower|shorter|less|half|another|instead)\b))|^\s*(?:(?:shall|will)\s+)?appl(?:y|ies)\b`, "iu");
const HE_SAYS_YES = new RegExp(String.raw`(?:,|\b(?:and|which|but))\s+${HE}(?:agreed|granted|accepted|approved|confirmed|agrees|grants|accepts)\b(?![^.;]{0,40}\d)`, "iu");
/** Something granted after an earlier no: "rejected the longer term and granted a discount of". */
const YES_BEFORE = /(?:[,;]|\b(?:and|but))\s+(?:(?!not\b|never\b|would\b|did\b)[\w&.-]+\s+){0,4}?(?:agreed|agrees|granted|grants|accepted|accepts|approved|gave|gives|receives?|received|gets?|pays?|enjoys?)\s+(?:(?:to|on|with)\s+)?(?:(?:a|an|the)\s+)?/iu;
/** A clause that says when or why, or an exception: what was refused there is something else. */
const ASIDE = /\b(?:after|following|although|though|because|since|unless|until|if|when|whenever|where)\b/i;

/** The value stands in a finished statement, so what follows "and" can have a subject of its own. */
const FINITE = /:|(?<!\bto\s+)\b(?:is|are|was|were|has|have|had|shall|will|must|may|can|pays?|paid|receives?|received|gets?|asks?|asked|requests|requested|proposed|offers|offered|wants|wanted|applies|runs|lasts|agrees?|agreed)\b/i;
/** "... and then", "..., which", "the request": still the same thing. */
const SAME = /^\s*(?:(?:it|this|that|which|these|then|later|so|also|subsequently|\w+ly|(?:the|this|that|such|his|her|its|their)\s+(?:\w+\s+)?(?:idea|request|proposal|offer|suggestion|demand|bid|wish))\s*)*$/i;
/** The first place where `re` says something of the value, and not of a new subject after "and". */
function saidOf(re: RegExp, after: string, valueIsSubject: boolean): RegExpExecArray | null {
  for (const m of after.matchAll(new RegExp(re.source, "giu"))) {
    // The match itself may open with "and": then its own words are looked at.
    const gap = after.slice(0, m.index) + (/^(?:.*\b(?:and|but)\b)?.*?(?=\b(?:was|were|is|are|been|being|has|have|could|can|would|will|shall)\b|$)/iu.exec(m[0])?.[0] ?? "");
    const cuts = [...gap.matchAll(/[,;]|\b(?:and|but)\b/gi)];
    const cut = cuts[cuts.length - 1];
    const tail = cut === undefined ? "" : gap.slice(cut.index + cut[0].length);
    const own = cut === undefined || SAME.test(tail) || /^\s*$/.test(tail) || (valueIsSubject && !FINITE.test(gap.slice(0, cut.index)));
    // "And declined by": the participle follows the "and" with nothing but adverbs between.
    const bare = cut !== undefined && new RegExp(String.raw`^\s*(?:(?:then|later|finally|also|eventually|subsequently|\w+ly)\s+)*(?:${DOWN}|agreed|granted|accepted|approved|confirmed)\b`, "iu").test(after.slice(cut.index + cut[0].length));
    if (own || bare) return m as RegExpExecArray;
  }
  return null;
}

/** `re` says something of the value itself: "Net 30 and set-off is not accepted" turns down the set-off. */
export const saidOfValue = (re: RegExp, before: string, after: string): boolean => saidOf(re, after, !FINITE.test(before)) !== null;

/** The part of the text before the value that still speaks of it: a later yes in the same sentence ends an earlier no. */
export function sinceYes(before: string): string {
  const all = [...before.matchAll(new RegExp(YES_BEFORE.source, "giu"))];
  const last = all[all.length - 1];
  return last === undefined ? before : before.slice(last.index);
}

/** `after` says the value itself was agreed, and nothing later takes that back. */
export function agreedAfter(after: string, before = ""): boolean {
  const subject = !FINITE.test(before);
  const yes = saidOf(YES_AFTER, after, subject) ?? HE_SAYS_YES.exec(after);
  if (yes === null) return false;
  const rest = after.slice(yes.index + yes[0].length);
  const no = saidOf(DOWN_AFTER, rest, false) ?? HE_SAYS_NO.exec(rest);
  return no === null || ASIDE.test(rest.slice(0, no.index));
}

/** Turned down, still talked about, or only asked for. `before` and `after`: the sentence around the value; `next`: the next one. */
export function turnedDown(before: string, after: string, next: string): boolean {
  if (agreedAfter(after, before)) return false;
  const no = saidOf(DOWN_AFTER, after, !FINITE.test(before)) ?? HE_SAYS_NO.exec(after);
  if (no !== null && !ASIDE.test(after.slice(0, no.index + no[0].length))) return true;
  if (SPLIT_VERB.test(before) && /^\s*(?:down|back|out|aside)\b/i.test(after)) return true;
  const own = sinceYes(before).split(/[;:]|,\s+(?:and|but|while|so)\b/).pop() ?? "";
  // The verb has to reach the value: "may reject late orders and the fee is" is a clause of its own.
  const reach = (re: RegExp): boolean => { const m = re.exec(own); return m !== null && !FINITE.test(own.slice(m.index).replace(re === GOVERNS ? VERB : /^\S+/, "")); };
  return reach(GOVERNS) || (reach(WANTED) && !GRANTS.test(own)) || ONLY_ASKED.test(after) || NEXT_SAYS_NO.test(next);
}
