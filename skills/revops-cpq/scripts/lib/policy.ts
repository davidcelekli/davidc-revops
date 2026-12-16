import type { Approved, Product, Quote } from "./types.ts";
import type { Priced } from "./engine.ts";
import { array, date, fail, object, readStamp, text } from "./check.ts";
import { readJsonFile } from "./inputs.ts";
import { parseDecimal } from "./money.ts";

/**
 * The deal-process policy (`--policy policy.json`), every key optional and off by default:
 * - `require_opportunity_id`: a quote with no CRM `opportunity_id` is a problem (no quote, no deal);
 * - `early_stages`: opportunity stage names (any case) at which a rep-given discount is warned about (`early_discount`);
 * - `approval_sla_business_hours`: the approval service level, a number or a map by approver role (`default` for the rest).
 * - `holidays`: dates the desk is closed, left out of the turnaround's business hours.
 * Approval turnaround is reported whenever an approval carries `requested_at` or `decided_at`, with or without a policy.
 * Defaults and their sources: references/method.md, "Deal process"; references/sources.md.
 */

export interface Policy {
  require_opportunity_id: boolean;
  early_stages: string[];
  /** Hours by lower-cased approver role, and `default` when the policy sets one. */
  approval_sla: Record<string, number>;
  /** Days the desk is closed (YYYY-MM-DD, on the requester's clock), left out of business hours like a weekend. */
  holidays: string[];
}

/** GitLab's deal desk resolution target for a basic quote request (8 business hours); Sourcegraph's is one business day. */
export const DEFAULT_SLA_BUSINESS_HOURS = 8;
/** Business hours: Monday to Friday, 09:00 to 17:00 on the requester's clock (pack default; holidays only as the policy lists them). */
export const WORKDAY = { start: 9, end: 17 } as const;

export const NO_POLICY: Policy = { require_opportunity_id: false, early_stages: [], approval_sla: {}, holidays: [] };

const hoursValue = (value: unknown, where: string): number => {
  if (typeof value !== "number" || !Number.isFinite(value) || value <= 0 || value > 10_000) return fail(where, "must be a number of business hours above 0");
  return value;
};

export function readPolicy(path: string): Policy {
  const raw = object(readJsonFile(path, "policy"), "policy", ["require_opportunity_id", "early_stages", "approval_sla_business_hours", "holidays"]);
  const sla: Record<string, number> = {};
  const given = raw["approval_sla_business_hours"];
  if (typeof given === "number" || (given !== undefined && (typeof given !== "object" || given === null || Array.isArray(given)))) sla["default"] = hoursValue(given, "policy.approval_sla_business_hours");
  else if (given !== undefined) {
    for (const [role, hours] of Object.entries(object(given, "policy.approval_sla_business_hours"))) {
      const key = text(role, "policy.approval_sla_business_hours", { min: 1, max: 200 }).trim().toLowerCase();
      sla[key] = hoursValue(hours, `policy.approval_sla_business_hours.${role}`);
    }
  }
  return {
    require_opportunity_id: raw["require_opportunity_id"] === undefined ? false : strictBool(raw["require_opportunity_id"], "policy.require_opportunity_id"),
    early_stages: raw["early_stages"] === undefined ? [] : array(raw["early_stages"], "policy.early_stages", 0, 100).map((one, index) => text(one, `policy.early_stages[${index + 1}]`, { min: 1, max: 200 }).trim().toLowerCase()),
    approval_sla: sla,
    holidays: raw["holidays"] === undefined ? [] : [...new Set(array(raw["holidays"], "policy.holidays", 0, 1000).map((one, index) => date(one, `policy.holidays[${index + 1}]`)))].sort(),
  };
}

const strictBool = (value: unknown, where: string): boolean => (typeof value === "boolean" ? value : fail(where, "must be true or false"));

// ------------------------------------------------------------------- opportunity

export const OPPORTUNITY_REQUIRED = "the quote names no opportunity_id: the policy requires every quote to be linked to a CRM opportunity (no quote, no deal)";

export function opportunityProblems(quote: Quote, policy: Policy): string[] {
  return policy.require_opportunity_id && quote.opportunity_id === undefined ? [OPPORTUNITY_REQUIRED] : [];
}

/**
 * A discount given by the rep while the opportunity is at an early stage: an agreed discount, an agreed total that the
 * engine turned into a discount, or an agreed unit price below catalogue list. Automatic tier, term and bundle
 * discounts from the rules are the price book, not a negotiation, and do not count.
 */
export function earlyDiscountWarnings(quote: Quote, priced: Priced, products: ReadonlyMap<string, Product>, policy: Policy): string[] {
  const stage = quote.opportunity_stage?.trim().toLowerCase();
  if (stage === undefined || !policy.early_stages.includes(stage)) return [];
  const found: string[] = [];
  quote.years.forEach((year, index) => {
    for (const line of year.lines) {
      const product = products.get(line.sku);
      const list = product?.list_price === null || product === undefined ? null : parseDecimal(product.list_price);
      const pct = line.discount_percent === undefined ? 0n : parseDecimal(line.discount_percent) ?? 0n;
      const pricedLine = priced.years[index]?.lines.find((one) => one.line.sku === line.sku);
      const derived = line.total !== undefined && pricedLine !== undefined && BigInt(pricedLine.discount_minor) > 0n;
      const below = line.unit_price !== undefined && list !== null && (parseDecimal(line.unit_price) ?? list) < list;
      if (pct > 0n || derived || below) found.push(`${year.label} ${line.sku}`);
    }
  });
  if (found.length === 0) return [];
  return [`early_discount: the opportunity is at stage "${quote.opportunity_stage}", which the policy lists as early, and a discount is already on the quote (${found.join(", ")}). In Ebsta and Pavilion's 2024 benchmarks, deals where discount was discussed before the negotiation stage had 39% lower win rates (a correlation, not a cause). Confirm the buyer has agreed the value first, or record the give-get.`];
}

// ------------------------------------------------------------------- approval turnaround

const DAY = 86_400_000;
const HOUR = 3_600_000;

/**
 * Business hours from a request to its decision, on the requester's clock: Monday to Friday, 09:00 to 17:00, less
 * the days in `holidays`. With both offsets given, the decision is moved to the request's offset; with neither, both are read as
 * written; with one, it is not assessed. A decision before its request is not assessed. Rounded to 2 decimals.
 */
export function businessHours(requested: string, decided: string, holidays: readonly string[] = []): { hours: number } | { not_assessed: string } {
  const from = readStamp(requested);
  const to = readStamp(decided);
  if (from === null || to === null) return { not_assessed: "not assessed: a time does not read" };
  if ((from.offsetMinutes === null) !== (to.offsetMinutes === null)) return { not_assessed: "not assessed: mixed time zones" };
  // Both on the requester's wall clock: the decision's UTC moment plus the requester's offset.
  const start = from.wall;
  const end = to.offsetMinutes === null ? to.wall : to.wall - to.offsetMinutes * 60_000 + from.offsetMinutes! * 60_000;
  if (end < start) return { not_assessed: "not assessed: decided before requested" };
  let total = 0;
  for (let day = Math.floor(start / DAY) * DAY; day < end; day += DAY) {
    const weekday = new Date(day).getUTCDay();
    if (weekday === 0 || weekday === 6 || holidays.includes(new Date(day).toISOString().slice(0, 10))) continue;
    const open = Math.max(start, day + WORKDAY.start * HOUR);
    const close = Math.min(end, day + WORKDAY.end * HOUR);
    if (close > open) total += close - open;
  }
  return { hours: Math.round((total / HOUR) * 100) / 100 };
}

export interface Turnaround {
  year: string; sku: string; discount_percent: string; by: string; role?: string;
  requested_at: string | null; decided_at: string | null;
  business_hours: number | null; sla_business_hours: number; sla_source: string; within_sla: boolean | null; note?: string;
}

/** The SLA for an approver: the policy's hours for their role (or title in `by`), else its default. */
function slaFor(given: Approved, policy: Policy): { hours: number; source: string } {
  const role = (given.role ?? given.by).trim().toLowerCase();
  if (policy.approval_sla[role] !== undefined) return { hours: policy.approval_sla[role]!, source: `policy (${role})` };
  if (policy.approval_sla["default"] !== undefined) return { hours: policy.approval_sla["default"], source: "policy (default)" };
  return { hours: DEFAULT_SLA_BUSINESS_HOURS, source: "default: GitLab deal desk basic quote target" };
}

/** Turnaround for each approval the quote keeps that carries a request or decision time; empty when none does. */
export function approvalTurnaround(quote: Quote, policy: Policy): Turnaround[] {
  return quote.approved.filter((one) => one.requested_at !== undefined || one.decided_at !== undefined).map((given) => {
    const sla = slaFor(given, policy);
    const base = {
      year: given.year, sku: given.sku, discount_percent: given.discount_percent, by: given.by, ...(given.role === undefined ? {} : { role: given.role }),
      requested_at: given.requested_at ?? null, decided_at: given.decided_at ?? null, sla_business_hours: sla.hours, sla_source: sla.source,
    };
    if (given.requested_at === undefined || given.decided_at === undefined) return { ...base, business_hours: null, within_sla: null, note: `not assessed: ${given.requested_at === undefined ? "requested_at" : "decided_at"} not given` };
    const measured = businessHours(given.requested_at, given.decided_at, policy.holidays);
    if ("not_assessed" in measured) return { ...base, business_hours: null, within_sla: null, note: measured.not_assessed };
    return { ...base, business_hours: measured.hours, within_sla: measured.hours <= sla.hours };
  });
}
