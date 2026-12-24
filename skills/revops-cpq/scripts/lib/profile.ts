import { existsSync, readFileSync, writeFileSync } from "node:fs";
import { join, resolve } from "node:path";
import { InputError } from "./check.ts";
import { csvObjects } from "./csv.ts";

/**
 * Tailor a report to the company's profile: the TypeScript port of the shared revops_profile.py and the parts of
 * case_match.py it uses, which every Python RevOps skill carries. cpq cannot load Python, so this file follows
 * those two line by line; profile.test.ts runs the Python helper on the same input and checks the two agree.
 *
 * A profile is revops-complete-audit's profile.json shape ({"company", "segments": {axis: slug or [slugs]}, ...}) or
 * revops-renewals' own shape, mapped onto the same seven axes. An axis the profile leaves out (or sets to null) stays
 * out, and a value with no single matching segment is dropped and named: nothing is guessed. With a profile, `apply`
 * puts a "For a company like this" section under the report's title and writes profile_tailoring.json. It picks and
 * orders wiki text from references/profile-guidance.json; the reader writes the final adaptation.
 */

// ---------------------------------------------------------------- case_match.py

export const AXES = ["size", "motion", "model", "offering", "complexity", "data-sensitivity", "market-focus"] as const;
type Axis = (typeof AXES)[number];
const WEIGHTS: Record<Axis, number> = { size: 3, model: 3, motion: 2, offering: 2, complexity: 1, "data-sensitivity": 1, "market-focus": 1 };
export const AXIS_LABEL: Record<Axis, string> = {
  size: "size", motion: "motion", model: "pricing model", offering: "offering", complexity: "deal complexity",
  "data-sensitivity": "data sensitivity", "market-focus": "market focus",
};
const OWNERSHIP_LABEL: Record<string, string> = {
  public: "listed company", pe: "private-equity owned", vc: "venture-backed", private: "privately held", "public-sector": "public sector",
};
const SIZE_ORDER = ["early-stage", "smb", "mid-market", "enterprise"];
// A hybrid value covers some single values on its axis, so against one of them it neither matches nor differs.
const HYBRID: [string, Set<string> | null][] = [["hybrid-motion", null], ["hybrid-pricing", new Set(["seat-subscription", "usage-based"])]];
export const AXIS_ALIASES: Record<string, Axis> = {
  size: "size", stage: "size", "company-size": "size", "size-stage": "size", "company-stage": "size",
  motion: "motion", "sales-motion": "motion", "go-to-market": "motion",
  model: "model", pricing: "model", "pricing-model": "model", "business-model": "model",
  offering: "offering", product: "offering",
  complexity: "complexity", "deal-complexity": "complexity",
  "data-sensitivity": "data-sensitivity", sensitivity: "data-sensitivity",
  "market-focus": "market-focus", market: "market-focus",
};
const ADAPT_LABEL = "For a smaller or differently priced company:";

type Client = Map<Axis, Set<string>>;
type Titles = Record<string, string>;
interface Shared { axis: Axis; values: string[] }
interface Differs { axis: Axis; case: string[]; company: string[] }
interface PoolCase { path: string; title: string; profile: Record<string, unknown>; transfer: Record<string, string>; failure_mode: string }
interface Ranked extends PoolCase { score: number; shared: Shared[]; differs: Differs[] }

/** Python's sorted() on text: by code point, not by locale. */
const sorted = (values: Iterable<string>): string[] => [...values].sort((a, b) => (a < b ? -1 : a > b ? 1 : 0));

export function asList(value: unknown): unknown[] {
  if (value === null || value === undefined || value === "" || (Array.isArray(value) && value.length === 0)) return [];
  return Array.isArray(value) ? [...value] : [value];
}

/** repr() of a profile value, for messages that match the Python helper's. */
const repr = (value: unknown): string => (typeof value === "string" ? `'${value}'` : JSON.stringify(value));

function clientFromSegments(segments: Record<string, unknown>, segAxis: Record<string, string>): [Client, string[]] {
  const client: Client = new Map();
  const errors: string[] = [];
  for (const key of sorted(Object.keys(segments))) {
    const axis = AXIS_ALIASES[key.trim().toLowerCase().replaceAll("_", "-").replaceAll(" ", "-")];
    if (axis === undefined) {
      errors.push(`profile: unknown segment axis ${repr(key)} (axes: ${AXES.join(", ")})`);
      continue;
    }
    for (const value of asList(segments[key])) {
      const slug = String(value).trim().toLowerCase();
      if (segAxis[slug] !== axis) {
        errors.push(`profile: ${repr(value)} is not a ${axis} segment (one of: ${sorted(Object.keys(segAxis).filter((s) => segAxis[s] === axis)).join(", ")})`);
        continue;
      }
      if (!client.has(axis)) client.set(axis, new Set());
      client.get(axis)!.add(slug);
    }
  }
  return [client, errors];
}

function overlapsHybrid(mine: Set<string>, theirs: Set<string>): boolean {
  for (const [hybrid, covers] of HYBRID) {
    for (const [a, b] of [[mine, theirs], [theirs, mine]] as const) {
      if (a.has(hybrid) && (covers === null || [...b].some((x) => covers.has(x)))) return true;
    }
  }
  return false;
}

function compare(client: Client, caseProfile: Record<string, unknown>): [number, Shared[], Differs[]] {
  let score = 0;
  const shared: Shared[] = [];
  const differs: Differs[] = [];
  for (const axis of AXES) {
    const mine = client.get(axis) ?? new Set<string>();
    const theirs = new Set(asList(caseProfile[axis]).map(String));
    if (mine.size === 0 || theirs.size === 0) continue;
    const both = [...mine].filter((x) => theirs.has(x));
    if (both.length > 0) {
      score += WEIGHTS[axis];
      shared.push({ axis, values: sorted(both) });
    } else if (overlapsHybrid(mine, theirs)) {
      continue;
    } else {
      score -= WEIGHTS[axis];
      differs.push({ axis, case: sorted(theirs), company: sorted(mine) });
    }
  }
  return [score, shared, differs];
}

const cmp = (a: string, b: string): number => (a < b ? -1 : a > b ? 1 : 0);

/** (closest, further reading): up to `lead` cases scoring above zero, ranked as case_match.rank does. */
function split(client: Client, cases: readonly PoolCase[], lead = 2): [Ranked[], Ranked[]] {
  const ranked: Ranked[] = cases.map((c) => {
    const [score, shared, differs] = compare(client, c.profile);
    return { ...c, score, shared, differs };
  });
  // the pool has no scope, so case_match's "failure mode first" key is the same for every case
  ranked.sort((a, b) => b.score - a.score || a.differs.length - b.differs.length || cmp(a.title, b.title) || cmp(a.path, b.path));
  const closest = ranked.slice(0, lead).filter((c) => c.score > 0);
  return [closest, ranked.filter((c) => !closest.includes(c))];
}

const slugs = (values: readonly string[], titles: Titles, sep = " and "): string => values.map((v) => titles[v] ?? v).join(sep);

function whyLine(c: Ranked, titles: Titles): string {
  const parts: string[] = [];
  if (c.shared.length > 0) parts.push(`Shares the company's ${c.shared.map((s) => `${AXIS_LABEL[s.axis]} (${slugs(s.values, titles)})`).join(", ")}.`);
  if (c.transfer["carries"]) parts.push(c.transfer["carries"]);
  return parts.join(" ");
}

function adaptApplies(c: Ranked): boolean {
  const rank = (values: readonly string[]): number => Math.min(...values.filter((v) => SIZE_ORDER.includes(v)).map((v) => SIZE_ORDER.indexOf(v)));
  for (const d of c.differs) {
    if (d.axis === "model") return true;
    if (d.axis === "size" && rank(d.company) < rank(d.case)) return true;
  }
  return false;
}

function differsLine(c: Ranked, titles: Titles): string {
  const parts: string[] = [];
  if (c.differs.length > 0) {
    parts.push(`Differs on ${c.differs.map((d) => `${AXIS_LABEL[d.axis]}: the case is ${slugs(d.case, titles)}, the company ${slugs(d.company, titles)}`).join("; ")}.`);
  }
  if (c.transfer["specific"]) parts.push(c.transfer["specific"]);
  if (c.transfer["adapt"] && adaptApplies(c)) parts.push(`${ADAPT_LABEL} ${c.transfer["adapt"]}`);
  return parts.join(" ");
}

function describeCase(profile: Record<string, unknown>, titles: Titles): string {
  const bits = AXES.filter((a) => asList(profile[a]).length > 0).map((a) => slugs(asList(profile[a]).map(String), titles, " / "));
  if (profile["industry"]) bits.unshift(String(profile["industry"]));
  if (profile["ownership"]) bits.push(OWNERSHIP_LABEL[String(profile["ownership"])] ?? String(profile["ownership"]));
  if (profile["era"]) bits.push(String(profile["era"]));
  return bits.join(", ");
}

interface Line { segments: string[]; text: string }

function forProfile(client: Client, items: readonly Line[]): Line[] {
  const mine = new Set([...client.values()].flatMap((s) => [...s]));
  return items.flatMap((it) => {
    const both = it.segments.filter((s) => mine.has(s));
    return both.length > 0 ? [{ segments: sorted(new Set(both)), text: it.text }] : [];
  });
}

// ---------------------------------------------------------------- revops_profile.py

// slug -> [axis, title], as the wiki's segment pages define them (the same table as revops_profile.SEGMENTS).
export const SEGMENTS: Record<string, [Axis, string]> = {
  "early-stage": ["size", "Early-stage"], smb: ["size", "Small business (SMB)"],
  "mid-market": ["size", "Mid-market"], enterprise: ["size", "Enterprise"],
  "field-sales": ["motion", "Field sales"], "inside-sales": ["motion", "Inside sales"],
  plg: ["motion", "Product-led growth (PLG)"], "partner-channel": ["motion", "Partner and channel"],
  "hybrid-motion": ["motion", "Hybrid motion"],
  "seat-subscription": ["model", "Seat subscription"], "usage-based": ["model", "Usage-based"],
  "hybrid-pricing": ["model", "Hybrid pricing"], transactional: ["model", "Transactional"],
  marketplace: ["model", "Two-sided marketplace"], "services-heavy": ["model", "Services-heavy"],
  "software-platform": ["offering", "Software platform"], "api-product": ["offering", "API product"],
  "data-product": ["offering", "Data product"], "physical-product": ["offering", "Physical product"],
  "professional-services": ["offering", "Professional services"],
  "complex-deal": ["complexity", "Complex deals"], "simple-deal": ["complexity", "Simple deals"],
  "sensitive-data": ["data-sensitivity", "Sensitive data"],
  "low-data-sensitivity": ["data-sensitivity", "Low data sensitivity"],
  "horizontal-saas": ["market-focus", "Horizontal SaaS"], "vertical-saas": ["market-focus", "Vertical SaaS"],
};
const SEG_AXIS: Record<string, string> = Object.fromEntries(Object.entries(SEGMENTS).map(([s, [a]]) => [s, a]));
const TITLES: Titles = Object.fromEntries(Object.entries(SEGMENTS).map(([s, [, t]]) => [s, t]));
const BY_TITLE: Record<string, string> = Object.fromEntries(Object.entries(TITLES).map(([s, t]) => [t.toLowerCase(), s]));
const AUDIT_KEYS = new Set(["company", "segments", "skip_questions", "notes", "fiscal_year_start_month", "revenue_unit"]);
const RENEWALS_MAP: Record<string, Record<string, string>> = {
  pricing: { seat: "seat-subscription", usage: "usage-based", hybrid: "hybrid-pricing", "services-heavy": "services-heavy", marketplace: "marketplace" },
  motion: { plg: "plg", hybrid: "hybrid-motion" },
  segment: { smb: "smb", "mid-market": "mid-market", enterprise: "enterprise" },
  product: { api: "api-product", data: "data-product" },
};
const RENEWALS_KEYS = new Set([...Object.keys(RENEWALS_MAP), "key_integrations", "success_milestones", "signals", "weights", "contraction_share", "expansion_owner", "segments"]);
const MAX_LINES = 4; // pack default: "for a company like this" lines at the top of a report
const MAX_CASES = 2; // pack default: closest worked cases shown
export const OUT_FILE = "profile_tailoring.json";
const SECTION = "## For a company like this";

export interface Profile { company: string | null; shape: "audit" | "renewals"; client: Record<string, string[]>; dropped: string[]; not_given: string[] }

const isObject = (value: unknown): value is Record<string, unknown> => typeof value === "object" && value !== null && !Array.isArray(value);

/** The audit's shape: "segments" maps axes to slugs (a null axis allowed); revops-renewals' own maps names to objects. */
export function isAuditShape(raw: unknown): boolean {
  const segs = isObject(raw) ? raw["segments"] : undefined;
  return isObject(segs) && Object.keys(segs).length > 0 && Object.values(segs).every((v) =>
    v === null || typeof v === "string" || (Array.isArray(v) && v.every((x) => x === null || typeof x === "string")));
}

/** The slug for a segment named the ways the audit accepts it: its slug, its title or its page path
 * ("segments/mid-market.md"). Anything else comes back as given, for the error to name. */
export function segmentSlug(value: unknown): unknown {
  const text = String(value).trim();
  const low = text.toLowerCase();
  if (low in SEG_AXIS) return low;
  if (low in BY_TITLE) return BY_TITLE[low];
  const path = text.replace(/^\/+/, "");
  const slug = path.startsWith("segments/") && path.endsWith(".md") ? path.slice("segments/".length, -3) : "";
  return slug in SEG_AXIS ? slug : value;
}

/** {company, shape, client: {axis: [slugs]}, dropped, not_given} from a profile object; InputError with every problem.
 * An audit profile whose segments are all unknown (null) is valid, as the audit takes it: its client is empty and
 * apply() then leaves the run untailored. */
export function readProfile(raw: unknown): Profile {
  if (!isObject(raw)) throw new InputError("profile: must be a JSON object");
  const dropped: string[] = [];
  let client: Client;
  let shape: Profile["shape"];
  if (isAuditShape(raw)) {
    shape = "audit";
    const errors = sorted(Object.keys(raw).filter((k) => !AUDIT_KEYS.has(k))).map((k) => `profile: unknown key ${repr(k)} (allowed: ${sorted(AUDIT_KEYS).join(", ")})`);
    const segs = raw["segments"] as Record<string, unknown>;
    // as the audit reads it: a null or empty value (or list item) is an axis not given
    const given: Record<string, unknown> = {};
    for (const [k, v] of Object.entries(segs)) {
      const vals = asList(v).filter((x) => x !== null && x !== "").map(segmentSlug);
      if (vals.length > 0) given[k] = vals;
    }
    let segErrors: string[] = [];
    if (Object.keys(given).length > 0) [client, segErrors] = clientFromSegments(given, SEG_AXIS);
    else client = new Map();
    errors.push(...segErrors);
    if (raw["company"] !== undefined && raw["company"] !== null && typeof raw["company"] !== "string") errors.push("profile: 'company' must be text");
    if (errors.length > 0) throw new InputError(errors.join("; "));
  } else if (Object.keys(RENEWALS_MAP).some((k) => k in raw)) {
    shape = "renewals";
    const unknown = sorted(Object.keys(raw).filter((k) => !RENEWALS_KEYS.has(k)));
    if (unknown.length > 0) throw new InputError(unknown.map((k) => `profile: unknown key ${repr(k)}`).join("; "));
    client = new Map();
    for (const [key, table] of Object.entries(RENEWALS_MAP)) {
      for (const value of asList(raw[key])) {
        const slug = table[String(value).trim().toLowerCase()];
        if (slug) {
          const axis = SEG_AXIS[slug] as Axis;
          if (!client.has(axis)) client.set(axis, new Set());
          client.get(axis)!.add(slug);
        } else {
          dropped.push(`${key} ${repr(value)} has no single matching segment, so it is left out`);
        }
      }
    }
  } else {
    throw new InputError(`profile: give "segments" as {axis: segment}, such as {"size": "mid-market"} (axes: ${AXES.join(", ")})`);
  }
  if (client.size === 0 && shape === "renewals") throw new InputError(`profile: no segment could be read from it${dropped.length > 0 ? ` (${dropped.join("; ")})` : ""}`);
  const company = shape === "audit" && typeof raw["company"] === "string" ? raw["company"].trim() : "";
  return {
    company: company || null, shape,
    client: Object.fromEntries(AXES.filter((a) => client.has(a)).map((a) => [a, sorted(client.get(a)!)])),
    dropped, not_given: AXES.filter((a) => !client.has(a)),
  };
}

/** readProfile on a JSON file, checked before a run does any work. */
export function loadProfile(path: string): Profile {
  let raw: unknown;
  try {
    raw = JSON.parse(readFileSync(path, "utf8"));
  } catch (thrown) {
    throw new InputError(`profile: cannot read ${path.split(/[\\/]/).pop()} (${thrown instanceof Error ? thrown.message : String(thrown)})`);
  }
  return readProfile(raw);
}

function describe(profile: Profile): string {
  const bits = Object.entries(profile.client).map(([a, vals]) => `${AXIS_LABEL[a as Axis]} ${vals.map((s) => TITLES[s]).join(" / ")}`);
  return `${profile.company ? `${profile.company}: ` : ""}${bits.join("; ")}`;
}

// ---------------------------------------------------------------- which checks fired in this run

interface Locate { file: string; kind: "csv" | "json" | "json_list"; path?: string; match?: Record<string, unknown>; equals?: unknown }
const FILTER_PART = /^([^[\]]+)\[([^=\]]+)=([^\]]+)\]$/;

function matches(value: unknown, want: unknown): boolean {
  const text = value === null || value === undefined ? "" : String(value);
  return (Array.isArray(want) ? want : [want]).some((w) => {
    const one = String(w);
    return text === one || (one.endsWith("*") && text.startsWith(one.slice(0, -1)));
  });
}

function jsonGet(data: unknown, path: string): [unknown, boolean] {
  let cur: unknown = data;
  for (const part of path ? path.split(".") : []) {
    const filter = FILTER_PART.exec(part);
    if (filter) {
      const [, key, field, want] = filter as unknown as [string, string, string, string];
      if (!isObject(cur) || !Array.isArray(cur[key])) return [null, false];
      const hit = (cur[key] as unknown[]).find((x) => isObject(x) && String(x[field]) === want);
      if (hit === undefined) return [null, false];
      cur = hit;
    } else if (isObject(cur) && part in cur) {
      cur = cur[part];
    } else if (Array.isArray(cur) && /^\d+$/.test(part) && Number(part) < cur.length) {
      cur = cur[Number(part)];
    } else {
      return [null, false];
    }
  }
  return [cur, true];
}

function positive(value: unknown): boolean {
  if (typeof value === "boolean") return value;
  if (typeof value === "number") return value > 0;
  if (Array.isArray(value)) return value.length > 0;
  return isObject(value) && Object.keys(value).length > 0;
}

/** True when the run's output in outDir shows the check found something (the audit's skill-registry locate rules). */
function fired(outDir: string, loc: Locate, cache: Map<string, unknown>): boolean {
  const path = join(outDir, loc.file);
  if (!existsSync(path)) return false;
  const key = `${loc.kind === "csv" ? "csv" : "json"}:${path}`;
  if (!cache.has(key)) {
    try {
      const text = readFileSync(path, "utf8").replace(/^\uFEFF/, "");
      cache.set(key, loc.kind === "csv" ? csvObjects(text).rows : JSON.parse(text));
    } catch {
      return false;
    }
  }
  const data = cache.get(key);
  if (loc.kind === "csv") return (data as Record<string, string>[]).some((r) => Object.entries(loc.match ?? {}).every(([c, w]) => matches(r[c], w)));
  const [value, ok] = jsonGet(data, loc.path ?? "");
  if (loc.kind === "json") return ok && ("equals" in loc ? JSON.stringify(value) === JSON.stringify(loc.equals) : positive(value));
  return ok && Array.isArray(value) && value.some((x) => isObject(x) && Object.entries(loc.match ?? {}).every(([c, w]) => matches(x[c], w)));
}

// ---------------------------------------------------------------- tailoring

interface GuidanceFm { title: string; page: string; checks?: Locate[]; by_segment?: Line[]; areas?: { page: string; title: string; by_segment?: Line[] }[]; cases?: string[] }
interface Guidance { skill?: string; failure_modes?: GuidanceFm[]; cases?: Record<string, { title: string; profile?: Record<string, unknown>; transfer?: Record<string, string> }> }
interface TailorLine extends Line { page: string; page_title: string; failure_mode: string; found: boolean }

/** What goes at the top of the report: the wiki's lines for this company's segments, what this run found first, and
 * the closest worked cases with why they apply and what differs. */
export function tailor(profile: Profile, guidance: Guidance, outDir?: string): Record<string, unknown> {
  const client: Client = new Map(Object.entries(profile.client).map(([a, v]) => [a as Axis, new Set(v)]));
  const cache = new Map<string, unknown>();
  const fms = guidance.failure_modes ?? [];
  const found = fms.filter((f) => outDir !== undefined && outDir !== "" && (f.checks ?? []).some((c) => fired(outDir, c, cache)));
  const own = (f: GuidanceFm) => forProfile(client, f.by_segment ?? []).map((x) => ({ ...x, page: f.page, page_title: f.title }));
  const area = (f: GuidanceFm) => (f.areas ?? [])
    .flatMap((a) => forProfile(client, a.by_segment ?? []).map((x) => ({ ...x, page: a.page, page_title: a.title })))
    .sort((a, b) => b.segments.length - a.segments.length);
  const rest = fms.filter((f) => !found.includes(f));
  const lines: TailorLine[] = [];
  const seen = new Set<string>();
  for (const [group, pick] of [[found, own], [found, area], [rest, own], [rest, area]] as const) {
    for (const f of group) {
      for (const x of pick(f)) {
        if (seen.has(x.text)) continue;
        seen.add(x.text);
        lines.push({ ...x, failure_mode: f.title, found: found.includes(f) });
      }
    }
  }
  const casesInfo = guidance.cases ?? {};
  const pool: PoolCase[] = [];
  const picked = new Set<string>();
  for (const f of found.length > 0 ? found : fms) {
    for (const p of f.cases ?? []) {
      const c = casesInfo[p];
      if (picked.has(p) || c === undefined) continue;
      picked.add(p);
      pool.push({ path: p, title: c.title, profile: c.profile ?? {}, transfer: c.transfer ?? {}, failure_mode: f.title });
    }
  }
  const [closest] = split(client, pool, MAX_CASES);
  const cases = closest.map((c) => ({
    path: c.path, title: c.title, failure_mode: c.failure_mode, case_profile: describeCase(c.profile, TITLES), match: c.score,
    why: whyLine(c, TITLES), differs: differsLine(c, TITLES),
  }));
  const adapted: string[] = [];
  if (found.length > 0) {
    const names = found.map((f) => f.title);
    adapted.push(`Led with the wiki failure modes this run found (${names.slice(0, 4).join(", ")}${names.length > 4 ? ` and ${names.length - 4} more` : ""}).`);
  } else {
    adapted.push("This run found none of the wiki failure modes its checks map to, so the lines follow the wiki's order of those failure modes.");
  }
  const shown = lines.slice(0, MAX_LINES);
  if (shown.length > 0) adapted.push(`Kept ${shown.length} of ${lines.length} wiki lines that name this company's segments; left out lines that name only other segments.`);
  else adapted.push("The wiki has no line for this company's segments on these failure modes.");
  if (cases.length > 0) adapted.push(`Picked the closest worked case${cases.length > 1 ? "s" : ""} by shared profile axes (size and pricing model weigh most).`);
  else if (pool.length > 0) adapted.push("No worked case shares an axis with this profile, so none is called closest.");
  if (profile.not_given.length > 0) {
    adapted.push(`Not matched on ${profile.not_given.map((a) => AXIS_LABEL[a as Axis]).join(", ")}: the profile does not give ${profile.not_given.length === 1 ? "it" : "them"}.`);
  }
  adapted.push(...profile.dropped.map((d) => `From the renewals profile: ${d}.`));
  return {
    profile: { company: profile.company, shape: profile.shape, client: profile.client, not_given: profile.not_given, dropped: profile.dropped },
    profile_line: describe(profile), skill: guidance.skill ?? null,
    found: found.map((f) => f.title), lines: shown, cases, adapted,
    note: "The wiki's guidance chosen and ordered for this profile; the final adaptation is the reader's or agent's to write.",
  };
}

/** The report section, in plain Markdown. Wiki pages are named by title (paths are in profile_tailoring.json). */
export function render(result: Record<string, unknown>): string {
  const lines = result["lines"] as TailorLine[];
  const cases = result["cases"] as { failure_mode: string; title: string; case_profile: string; why: string; differs: string }[];
  const out = [SECTION, "", `Profile: ${String(result["profile_line"])}.`, ""];
  if (lines.length > 0) {
    out.push(`What the RevOps wiki says for companies like this${(result["found"] as string[]).length > 0 ? ", for what this run found first" : ""}:`, "");
    for (const x of lines) {
      const where = x.page_title === x.failure_mode ? "" : `; wiki page ${x.page_title}`;
      out.push(`- ${x.failure_mode} (${x.segments.map((s) => TITLES[s] ?? s).join(", ")}${x.found ? "; found in this run" : ""}${where}): ${x.text}`);
    }
    out.push("");
  }
  for (const c of cases) {
    out.push(`Closest worked case for ${c.failure_mode}: ${c.title} (${c.case_profile || "no profile on the page"}). Why it applies: ${c.why || "the page gives no transfer notes."} What differs: ${c.differs || "no known difference on the profile's axes."}`, "");
  }
  out.push(`What was adapted: ${(result["adapted"] as string[]).join(" ")} ${String(result["note"])}`, "");
  return `${out.join("\n")}\n`;
}

export const GUIDANCE_PATH = resolve(import.meta.dirname, "..", "..", "references", "profile-guidance.json");

/** Keys sorted at every level, as the Python helper's json.dump(sort_keys=True) writes them. */
function sortKeys(value: unknown): unknown {
  if (Array.isArray(value)) return value.map(sortKeys);
  if (isObject(value)) return Object.fromEntries(sorted(Object.keys(value)).map((k) => [k, sortKeys(value[k])]));
  return value;
}

/** Tailor the run in outDir: the section goes under the report's title, and profile_tailoring.json beside it.
 * A profile that names no segment changes nothing: the run stays as it is without --profile, and null is returned. */
export function apply(profile: Profile, outDir: string, report: string, guidancePath = GUIDANCE_PATH): Record<string, unknown> | null {
  if (Object.keys(profile.client).length === 0) return null;
  const guidance = JSON.parse(readFileSync(guidancePath, "utf8")) as Guidance;
  const result = tailor(profile, guidance, outDir);
  const section = render(result);
  const reportPath = join(outDir, report);
  if (existsSync(reportPath)) {
    const text = readFileSync(reportPath, "utf8");
    const cut = text.startsWith("# ") ? text.indexOf("\n") : -1;
    writeFileSync(reportPath, cut >= 0 ? `${text.slice(0, cut)}\n\n${section}${text.slice(cut + 1).replace(/^\n+/, "")}` : `${section}${text}`);
  }
  writeFileSync(join(outDir, OUT_FILE), `${JSON.stringify(sortKeys(result), null, 2)}\n`);
  return result;
}
