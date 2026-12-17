import { createHash } from "node:crypto";
import type { WordingRecord } from "./wording.ts";
import type { Approved, Role, Signatory } from "./types.ts";
import { InputError } from "./check.ts";
import { neutralise, PAGE_BREAK } from "./sections.ts";

/**
 * A local e-signature record. Each signing or decline is an event: who (role, typed name, email), the typed signature
 * text, the SHA-256 of the consent text shown, the UTC time, the SHA-256 of the exact unsigned PDF and of the document
 * manifest (which holds the Markdown, HTML and PDF hashes and the roles with their steps), and the previous event's
 * hash. An event's hash is the SHA-256 of its canonical JSON (keys sorted) without its own hash, so changing any event,
 * or the order of events, breaks the chain.
 *
 * The chain starts with a `created` event, written by document.ts: the document's hashes, the quote's id and the
 * roster (each role, its step and the signatory the quote names). Every signing or decline is checked against it.
 *
 * What it is not: no identity check, no delivery, no trusted timestamp, no certificate-based (PAdES) signature, and no
 * secret. Anyone with the folder can rewrite every file, or cut events off the end, and recompute what is needed; only a
 * chain head or signed.pdf hash kept somewhere else (emailed to the parties) shows that. It is a local record for
 * drafts, internal approvals and demos.
 */

export const GENESIS = "0".repeat(64);
export const DOCUMENT_FORMAT = "revops-cpq/document@1";
export const AUDIT_FORMAT = "revops-cpq/audit@1";
export const DEFAULT_CONSENT = "I agree to sign this document electronically. The name I typed is my signature. I understand this is a local record kept with the document: nobody checked my identity, nothing was delivered through a signing service, and the time comes from the signer's computer, not a trusted timestamp authority.";

export const sha256 = (data: string | Uint8Array): string => createHash("sha256").update(data).digest("hex");

/** JSON with object keys sorted at every level, no spaces: the form every hash here is taken over. */
export function canonicalJson(value: unknown): string {
  if (value === null || typeof value !== "object") return JSON.stringify(value);
  if (Array.isArray(value)) return `[${value.map(canonicalJson).join(",")}]`;
  const entries = Object.entries(value as Record<string, unknown>).filter(([, one]) => one !== undefined).sort(([a], [b]) => (a < b ? -1 : a > b ? 1 : 0));
  return `{${entries.map(([key, one]) => `${JSON.stringify(key)}:${canonicalJson(one)}`).join(",")}}`;
}

// ------------------------------------------------------------------- the document manifest

export interface Manifest {
  format: typeof DOCUMENT_FORMAT;
  title: string;
  template: string;
  date: string;
  roles: Role[];
  signatories: Signatory[];
  files: { "document.md": string; "document.html": string; "document.pdf": string };
  replaced_characters: string[];
  /** The wording: its hash, whether it needed legal approval, and whose (wording.ts). A document from before has none. */
  wording?: WordingRecord;
  /** The CRM opportunity the quote names, and its stage; only when it names them. */
  opportunity_id?: string;
  opportunity_stage?: string;
}

/** The manifest as written: fixed key order, two-space JSON, so its bytes are stable and any edit shows. */
export function serialiseManifest(manifest: Manifest): string {
  const ordered = {
    format: manifest.format, title: manifest.title, template: manifest.template, date: manifest.date,
    roles: manifest.roles.map((role) => ({ slug: role.slug, name: role.name, kind: role.kind, step: role.step })),
    signatories: manifest.signatories.map((one) => ({ role: one.role, name: one.name, email: one.email, ...(one.title === undefined ? {} : { title: one.title }) })),
    files: { "document.md": manifest.files["document.md"], "document.html": manifest.files["document.html"], "document.pdf": manifest.files["document.pdf"] },
    replaced_characters: [...manifest.replaced_characters],
    ...(manifest.wording === undefined ? {} : { wording: { hash: manifest.wording.hash, template_approved: manifest.wording.template_approved, approval: manifest.wording.approval, approver: manifest.wording.approver, ...(manifest.wording.template_hash === undefined ? {} : { template_hash: manifest.wording.template_hash }) } }),
    ...(manifest.opportunity_id === undefined ? {} : { opportunity_id: manifest.opportunity_id }),
    ...(manifest.opportunity_stage === undefined ? {} : { opportunity_stage: manifest.opportunity_stage }),
  };
  return `${JSON.stringify(ordered, null, 2)}\n`;
}

export function readManifest(raw: string): Manifest {
  let parsed: Manifest;
  try {
    parsed = JSON.parse(raw) as Manifest;
  } catch {
    throw new InputError("document.json is not valid JSON");
  }
  if (parsed === null || typeof parsed !== "object" || parsed.format !== DOCUMENT_FORMAT) throw new InputError(`document.json is not a ${DOCUMENT_FORMAT} manifest`);
  const wrong = shapeProblem(parsed as unknown as Record<string, unknown>);
  if (wrong !== null) throw new InputError(`document.json does not read: ${wrong}`);
  return parsed;
}

/** What in a manifest is not of the kind the rest of this skill relies on, or null. */
function shapeProblem(one: Record<string, unknown>): string | null {
  const record = (value: unknown): value is Record<string, unknown> => value !== null && typeof value === "object" && !Array.isArray(value);
  const texts = (value: Record<string, unknown>, keys: readonly string[]) => keys.every((key) => typeof value[key] === "string");
  if (!texts(one, ["title", "template", "date"]) || !/^\d{4}-\d\d-\d\d$/.test(String(one["date"]))) return "title, template and date must be texts, the date as YYYY-MM-DD";
  if (!Array.isArray(one["roles"]) || one["roles"].length === 0 || !one["roles"].every((role) => record(role) && texts(role, ["slug", "name"]) && (role["kind"] === "signer" || role["kind"] === "cc") && Number.isInteger(role["step"]))) return "every role needs a slug, a name, a kind (signer or cc) and a whole step";
  if (!Array.isArray(one["signatories"]) || !one["signatories"].every((each) => record(each) && texts(each, ["role", "name", "email"]) && (each["title"] === undefined || typeof each["title"] === "string"))) return "every signatory needs a role, a name and an email";
  if (!record(one["files"]) || !texts(one["files"], ["document.md", "document.html", "document.pdf"])) return "files must hold the three hashes";
  if (!Array.isArray(one["replaced_characters"]) || !one["replaced_characters"].every((each) => typeof each === "string")) return "replaced_characters must be a list of texts";
  if (one["wording"] !== undefined && !record(one["wording"])) return "wording must be the record document.ts wrote";
  for (const key of ["opportunity_id", "opportunity_stage"]) if (one[key] !== undefined && typeof one[key] !== "string") return `${key} must be a text`;
  return null;
}

/** document.sha256, in the format `sha256sum -c` reads. */
export const checksumFile = (hashes: Record<string, string>): string => `${Object.entries(hashes).map(([name, hash]) => `${hash}  ${name}`).join("\n")}\n`;

// ------------------------------------------------------------------- events

interface Chained { seq: number; document_sha256: string; manifest_sha256: string; prev_hash: string; hash: string }
interface Base extends Chained { at: string }
/** Who may sign, as the quote named them when the document was made. */
export interface RosterEntry { role: string; kind: "signer" | "cc"; step: number; name: string; email: string }
/**
 * The first event: what was sent for signing. It has no time, so making a document stays deterministic. `approvals`
 * (only when the quote has any): who approved which discount, when, and the quote_hash it was bound to.
 */
export type CreatedEvent = Chained & { type: "created"; quote_id: string | null; quote_sha256: string; roster: RosterEntry[]; approvals?: Approved[] };
export type SignedEvent = Base & { type: "signed"; role: string; name: string; email: string; signature_text: string; consent_sha256: string };
export type DeclinedEvent = Base & { type: "declined"; role: string; name: string; email: string; reason: string; consent_sha256: string };
export type CompletedEvent = Base & { type: "completed" };
export type SealedEvent = Base & { type: "sealed"; signed_pdf_sha256: string };
export type AuditEvent = CreatedEvent | SignedEvent | DeclinedEvent | CompletedEvent | SealedEvent;
export type TimedEvent = Exclude<AuditEvent, CreatedEvent>;
export const timed = (event: AuditEvent): event is TimedEvent => event.type !== "created";

export interface Audit { format: typeof AUDIT_FORMAT; consents: Record<string, string>; events: AuditEvent[] }

export const eventHash = (event: Omit<AuditEvent, "hash"> | AuditEvent): string => {
  const { hash: _ignored, ...rest } = event as AuditEvent;
  return sha256(canonicalJson(rest));
};

const EVENT_KEYS: Record<AuditEvent["type"], readonly string[]> = {
  created: ["seq", "type", "quote_id", "quote_sha256", "roster", "approvals", "document_sha256", "manifest_sha256", "prev_hash", "hash"],
  signed: ["seq", "type", "role", "name", "email", "signature_text", "consent_sha256", "at", "document_sha256", "manifest_sha256", "prev_hash", "hash"],
  declined: ["seq", "type", "role", "name", "email", "reason", "consent_sha256", "at", "document_sha256", "manifest_sha256", "prev_hash", "hash"],
  completed: ["seq", "type", "at", "document_sha256", "manifest_sha256", "prev_hash", "hash"],
  sealed: ["seq", "type", "signed_pdf_sha256", "at", "document_sha256", "manifest_sha256", "prev_hash", "hash"],
};

/** The audit as written: fixed key order per event type, two-space JSON. Verification compares the file to this. */
export function serialiseAudit(audit: Audit): string {
  const consents = Object.fromEntries(Object.keys(audit.consents).sort().map((key) => [key, audit.consents[key]]));
  const events = audit.events.map((event) => Object.fromEntries((EVENT_KEYS[event.type] ?? []).map((key) => {
    const value = (event as unknown as Record<string, unknown>)[key];
    return [key, key === "roster" ? (value as RosterEntry[]).map((one) => ({ role: one.role, kind: one.kind, step: one.step, name: one.name, email: one.email })) : value];
  })));
  return `${JSON.stringify({ format: audit.format, consents, events }, null, 2)}\n`;
}

export function readAudit(raw: string): Audit {
  let parsed: Audit;
  try {
    parsed = JSON.parse(raw) as Audit;
  } catch {
    throw new InputError("audit.json is not valid JSON");
  }
  if (parsed === null || typeof parsed !== "object" || parsed.format !== AUDIT_FORMAT || !Array.isArray(parsed.events) || typeof parsed.consents !== "object" || parsed.consents === null) {
    throw new InputError(`audit.json is not a ${AUDIT_FORMAT} audit`);
  }
  // Each event has the texts its kind is read for; what they say is checked by the chain.
  const lists = new Set(["roster", "approvals"]);
  parsed.events.forEach((event, index) => {
    const keys = event === null || typeof event !== "object" || !Object.hasOwn(EVENT_KEYS, String(event.type)) ? null : EVENT_KEYS[event.type];
    const value = event as unknown as Record<string, unknown>;
    if (keys === null || !keys.every((key) => (key === "seq" ? typeof value[key] === "number" : lists.has(key) ? (key === "approvals" && value[key] === undefined) || (Array.isArray(value[key]) && (value[key] as unknown[]).every((one) => one !== null && typeof one === "object")) : typeof value[key] === "string" || (key === "quote_id" && value[key] === null)))) throw new InputError(`audit.json: event ${index + 1} is not an event this skill writes`);
  });
  if (!Object.values(parsed.consents).every((one) => typeof one === "string")) throw new InputError("audit.json: a consent is not a text");
  return parsed;
}

/** A time as UTC ISO to the second, or an InputError. Impossible dates and times (2026-02-30, 25:00) are refused, not rolled over. */
export function utc(value: string, what: string): string {
  const match = /^(\d{4})-(\d{2})-(\d{2})(?:T(\d{2}):(\d{2})(?::(\d{2})(?:\.\d+)?)?(Z|[+-]\d{2}:\d{2}))?$/.exec(value);
  const bad = () => new InputError(`${what} "${value}" is not an ISO date or time (for example 2026-12-01T10:00:00Z)`);
  if (match === null) throw bad();
  const [, y, mo, d, h = "00", mi = "00", sec = "00", zone] = match;
  const day = new Date(Date.UTC(Number(y), Number(mo) - 1, Number(d)));
  if (day.toISOString().slice(0, 10) !== `${y}-${mo}-${d}` || Number(h) > 23 || Number(mi) > 59 || Number(sec) > 59) throw bad();
  if (zone !== undefined && zone !== "Z" && (Number(zone.slice(1, 3)) > 14 || Number(zone.slice(4, 6)) > 59)) throw bad();
  return new Date(Date.parse(value)).toISOString().replace(/\.\d{3}Z$/, "Z");
}
/** Is this exactly the form utc() writes (2026-12-01T10:00:00Z)? */
export function canonicalTime(value: unknown): boolean {
  if (typeof value !== "string" || !/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$/.test(value)) return false;
  try {
    return utc(value, "time") === value;
  } catch {
    return false;
  }
}

/** The roster a manifest implies: every role, in order, with the signatory the quote names for it ("" when none). */
export function rosterOf(manifest: Manifest): RosterEntry[] {
  return manifest.roles.map((role) => {
    const person = manifest.signatories.find((one) => one.role === role.slug);
    return { role: role.slug, kind: role.kind, step: role.step, name: person?.name ?? "", email: person?.email ?? "" };
  });
}

// ------------------------------------------------------------------- whose turn

export interface State { signed: Map<string, SignedEvent>; declined: DeclinedEvent | null; completed: CompletedEvent | null; sealed: SealedEvent | null; next: Role[] }

export function stateOf(manifest: Manifest, events: readonly AuditEvent[]): State {
  const signed = new Map<string, SignedEvent>();
  let declined: DeclinedEvent | null = null;
  let completed: CompletedEvent | null = null;
  let sealed: SealedEvent | null = null;
  for (const event of events) {
    if (event.type === "signed") signed.set(event.role, event);
    if (event.type === "declined") declined = event;
    if (event.type === "completed") completed = event;
    if (event.type === "sealed") sealed = event;
  }
  const waiting = manifest.roles.filter((role) => role.kind === "signer" && !signed.has(role.slug));
  const step = Math.min(...waiting.map((role) => role.step));
  return { signed, declined, completed, sealed, next: waiting.filter((role) => role.step === step) };
}

/** Why `role` may not sign or decline now, or null. */
export function refusal(manifest: Manifest, state: State, roleSlug: string): string | null {
  const role = manifest.roles.find((one) => one.slug === roleSlug);
  if (role === undefined) return `the document has no role "${roleSlug}"; its roles are ${manifest.roles.map((one) => one.slug).join(", ")}`;
  if (role.kind === "cc") return `${roleSlug} is a cc role and never signs`;
  if (state.declined !== null) return `the document was declined by ${state.declined.role} and cannot be signed further`;
  if (state.completed !== null) return "every signer has signed; the document is complete";
  if (state.signed.has(roleSlug)) return `${roleSlug} has already signed`;
  if (!state.next.some((one) => one.slug === roleSlug)) return `it is not ${roleSlug}'s turn: step ${role.step} signs after ${state.next.map((one) => `${one.slug} (step ${one.step})`).join(", ")}`;
  return null;
}

// ------------------------------------------------------------------- the certificate

/** The certificate page as Markdown in this skill's subset; every value from a signer is neutralised. */
export function certificateMarkdown(manifest: Manifest, audit: Audit, completed: CompletedEvent): string {
  const roster = rosterOf(manifest);
  const signedRows = audit.events.filter((event): event is SignedEvent => event.type === "signed").map((event) => {
    const role = manifest.roles.find((one) => one.slug === event.role);
    const named = roster.find((one) => one.role === event.role)?.name ?? "";
    return `| ${neutralise(role?.name ?? event.role)} (step ${role?.step ?? "?"}) | ${neutralise(named)} | ${neutralise(event.name)} | ${neutralise(event.email)} | ${event.at} |`;
  });
  const created = audit.events.find((event): event is CreatedEvent => event.type === "created");
  const approvals = (created?.approvals ?? []).map((one) => `| ${neutralise(one.sku.startsWith("special_term:") ? `special term ${one.sku.slice(13)}` : one.sku === "legal_wording" ? `legal wording${(one.roles ?? []).length === 0 ? "" : ` (as ${[...(one.role === undefined ? [] : [one.role]), ...one.roles!].join(" and ")})`}` : one.sku.startsWith("payment_terms:") ? `payment terms ${one.sku.slice(14)}` : `${one.year}, ${one.sku}, ${one.discount_percent}%`)} | ${neutralise(one.by)} | ${neutralise([one.at === undefined ? "" : `given ${one.at}`, one.expires_on === undefined ? "" : `expires ${one.expires_on}`].filter(Boolean).join("; ") || "-")} | ${one.sku === "legal_wording" && one.wording_hash !== undefined ? neutralise(one.wording_hash) : one.quote_hash === undefined ? "not bound" : neutralise(one.quote_hash)} |`);
  const worded = (created?.approvals ?? []).some((one) => one.sku === "legal_wording");
  const chain = audit.events.filter((event) => event.seq <= completed.seq).map((event) => `| ${event.seq} | ${event.type}${"role" in event ? ` (${neutralise(event.role)})` : ""} | ${timed(event) ? event.at : "-"} | ${event.hash} |`);
  return [
    PAGE_BREAK,
    "# Certificate of signing",
    "**What this is.** A local record kept with this document by the revops-cpq skill, for drafts, internal approvals and demos: each signer typed their name as their signature and accepted the consent text whose SHA-256 is recorded, in the order the roster below sets. **What it is not.** Nobody's identity was checked, nothing was delivered through a signing service, the times come from the signer's computer and not a trusted timestamp authority, and this PDF carries no certificate-based (PAdES) signature. **What local hashing cannot prove.** The chain uses no secret: anyone with the folder can rewrite every file, or cut events off the end, and recompute every hash, and the folder still verifies. The one anchor is a copy kept somewhere else: email the chain head (or this PDF's SHA-256) to the parties, and check the folder against it with `verify.ts --expect-head`. Whether a typed-name electronic signature binds the parties depends on the jurisdiction and on the agreement. This is not legal advice.",
    ":::details",
    `| **Document** | ${neutralise(manifest.title)} |`,
    `| **Unsigned PDF SHA-256** | ${completed.document_sha256} |`,
    `| **Manifest SHA-256** | ${completed.manifest_sha256} |`,
    `| **Completed (UTC)** | ${completed.at} |`,
    `| **Chain head at completion** | ${completed.hash} |`,
    ":::",
    "## Signers",
    "| Role | Named in the quote | Typed name | Email | Signed (UTC) |",
    "| --- | --- | --- | --- | --- |",
    ...signedRows,
    ...(approvals.length === 0 ? [] : [
      "## Discount approvals",
      "Recorded in the created event when the document was made: each discount over its limit, who approved it and when.",
      `| Discount (year, SKU, percent) | Approved by | Dates | ${worded ? "Quote hash (wording hash for legal wording)" : "Quote hash"} |`,
      "| --- | --- | --- | --- |",
      ...approvals,
    ]),
    "## Audit chain",
    "| # | Event | At (UTC) | SHA-256 |",
    "| --- | --- | --- | --- |",
    ...chain,
    "Each event's SHA-256 is taken over its canonical JSON (keys sorted) with the previous event's hash inside it. One more event, sealed, follows completion: it holds this PDF's SHA-256, and its hash is the folder's final chain head. Check the folder with `verify.ts --signed <folder> --expect-head <hash>`.",
  ].join("\n\n").replace(/\n\n(\|)/g, "\n$1");
}
