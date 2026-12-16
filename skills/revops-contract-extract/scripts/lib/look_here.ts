/**
 * The fallback for ordinary fields. When a field has no clear value, the sentences most likely to hold it, so a person
 * or an agent reads those instead of trusting "not found". Wide on purpose: it points, it never reads a value.
 */
import type { DocumentJson } from "./model.ts";
import { sentencesOf, type TermHit } from "./terms.ts";
import { findDates, findDuration, findMoney } from "./values.ts";

export interface LookHere extends TermHit { fields: string[] }

const MONTHLY = /\b(?:months?|monthly|mth|pcm|p\.m)\b/i;
const YEARLY = /\b(?:years?|yearly|annual(?:ly)?|annum|p\.?a|twelve|12)\b/i;
const RENEWAL = /\b(?:renew\w*|extend\w*|extension|roll(?:s|ed|ing)?|continu\w*|carr(?:y|ies) on|expir\w*|laps\w*|successive|another|further|month[- ]to[- ]month|evergreen|stops?|comes? to an end|run on|runs on)\b/i;
const NOTICE = /\b(?:notice|notif\w*|writ\w*|tell\w*|let (?:us|them|the other)|cancel\w*|terminat\w*|says?|inform\w*|before)\b/i;
const PAYS = /\b(?:pay\w*|paid|due|settle\w*|remit\w*|invoic\w*|credit terms)\b/i;
const BILLS = /\b(?:invoic\w*|bill\w*|charg\w*|instal\w*|collect\w*|debit\w*|pay\w*|paid|in advance|in arrears|up ?front)\b/i;
const OFTEN = /\b(?:month\w*|quarter\w*|annual\w*|year\w*|half[- ]year\w*|week\w*|signature|signing|milestones?|advance|arrears|up ?front|once|whole|full)\b/i;
const FREE = /\b(?:free|waiv\w*|no charge|without charge|nothing to pay|not (?:be )?charged|on us|complimentary|holiday)\b/i;
const DAYS = /\b(?:days?|weeks?|months?|fortnight)\b/i;

const CUES: Record<string, (text: string, has: { date: boolean; money: boolean; duration: boolean }) => boolean> = {
  order_date: (t, has) => has.date && /\b(?:sign(?:ed|ature)?|order(?:ed)?|dated?|placed|executed|made)\b/i.test(t),
  start_date: (t, has) => has.date || (/\b(?:start|begin|commenc|go(?:es)?[- ]live|effective)/i.test(t) && /\b(?:on|upon|when|once|from|after|date)\b/i.test(t)),
  end_date: (_, has) => has.date,
  term_length: (_, has) => has.duration,
  arr: (t, has) => has.money && YEARLY.test(t),
  monthly_fee: (t, has) => has.money && MONTHLY.test(t),
  billing_frequency: (t) => BILLS.test(t) && OFTEN.test(t),
  payment_terms: (t) => PAYS.test(t) && (DAYS.test(t) || /\b(?:receipt|immediate\w*|on presentation|straight away)\b/i.test(t)),
  auto_renewal: (t) => RENEWAL.test(t),
  notice_period: (t) => DAYS.test(t) && NOTICE.test(t) && (RENEWAL.test(t) || /\b(?:end|ends|term|anniversary|leave|stop)\b/i.test(t)),
  free_months: (t) => FREE.test(t),
};

/** `open`: the names of fields with no value, a weak one, or one that says it is incomplete. */
export function lookHere(doc: Pick<DocumentJson, "pages" | "date_order">, open: readonly string[]): LookHere[] {
  const wanted = open.filter((name) => CUES[name] !== undefined);
  if (wanted.length === 0) return [];
  const out: LookHere[] = [];
  for (const { special: _special, ...hit } of sentencesOf(doc.pages)) {
    const has = { date: findDates(hit.text).length > 0, money: findMoney(hit.text).length > 0, duration: findDuration(hit.text).length > 0 };
    const fields = wanted.filter((name) => CUES[name]?.(hit.text, has) === true);
    if (fields.length > 0) out.push({ ...hit, fields });
  }
  return out;
}
