import { copyFileSync, existsSync, lstatSync, mkdirSync, readdirSync, readFileSync, readlinkSync, realpathSync, rmSync, statSync, writeFileSync } from "node:fs";
import { basename, dirname, join, resolve } from "node:path";
import type { Quote, Role, Section, ServiceRow, Template } from "./types.ts";
import type { Approval, Priced } from "./engine.ts";
import { approvalCovers, MARGIN_PREFIX, priceQuote, rulesInForce, shapeBlockers } from "./engine.ts";
import type { Refused } from "./approvals.ts";
import { bindingProblem, checkApprovals } from "./approvals.ts";
import type { LintConfig, LintScope } from "./lint.ts";
import { DEFAULT_LINT, lintText, partiesOf, readLintConfig, scopeOf } from "./lint.ts";
import type { Turnaround } from "./policy.ts";
import { approvalTurnaround, earlyDiscountWarnings, NO_POLICY, opportunityProblems, readPolicy } from "./policy.ts";
import { array, date, InputError, object, text } from "./check.ts";
import { checkCatalogue, hygieneReport } from "./hygiene.ts";
import type { Catalogue, RuleSet } from "./inputs.ts";
import { productsIn, readCatalogue, readJsonFile, readQuote, readRules } from "./inputs.ts";
import type { Instalment } from "./billing.ts";
import { invoiceSchedule } from "./billing.ts";
import { toCsv } from "./csv.ts";
import { applyChanges, quoteSections, quoteValues, readChanges, servicesOf } from "./quote.ts";
import { compileSections, fillVariables, readTemplate, sectionProblems } from "./sections.ts";
import { renderHtml } from "./html.ts";
import { renderPdf } from "./pdf.ts";
import { quoteReport } from "./report.ts";
import type { Audit, AuditEvent, CompletedEvent, CreatedEvent, Manifest, SignedEvent } from "./esign.ts";
import {
  AUDIT_FORMAT, canonicalJson, canonicalTime, certificateMarkdown, checksumFile, DEFAULT_CONSENT, DOCUMENT_FORMAT, eventHash, GENESIS, readAudit,
  readManifest, refusal, rosterOf, serialiseAudit, serialiseManifest, sha256, stateOf, timed, utc,
} from "./esign.ts";

/** Each command as a function: the CLIs, make_examples.ts and the tests all go through these. */

export const SKILL_DIR = resolve(import.meta.dirname, "..", "..");
export const TEMPLATES_DIR = join(SKILL_DIR, "templates");
export const PRICED_FORMAT = "revops-cpq/priced-quote@1";

/** The file a template name (templates/<name>.json) or path stands for. */
function templateFile(nameOrPath: string): string {
  const byName = /^[a-z][a-z0-9_]{0,40}$/.test(nameOrPath) ? join(TEMPLATES_DIR, `${nameOrPath}.json`) : null;
  return byName !== null && existsSync(byName) ? byName : nameOrPath;
}

/** Are two existing paths the same file (by the file's identity, so spelling, links and case do not matter)? */
function sameFile(a: string, b: string): boolean {
  const x = statSync(a);
  const y = statSync(b);
  return x.dev === y.dev && x.ino === y.ino;
}

/** Do two template names or paths stand for the same file, from this folder? */
export function sameTemplate(a: string, b: string): boolean {
  const one = templateFile(a);
  const two = templateFile(b);
  if (!existsSync(one) || !existsSync(two)) return resolve(one) === resolve(two);
  return sameFile(one, two);
}

/**
 * Where price.ts read the quote's template, so document.ts can find it again from any folder: a starter by its name
 * (no path, so the file holds none), any other template by its absolute path; and the SHA-256 of its bytes, which
 * identifies it when that path no longer exists.
 */
export interface TemplateSource { starter: string | null; file: string | null; sha256: string }
export function templateSource(nameOrPath: string): TemplateSource {
  const path = templateFile(nameOrPath);
  const bytes = readFileSync(path);
  const dir = resolve(path, "..");
  const starter = existsSync(TEMPLATES_DIR) && sameFile(dir, TEMPLATES_DIR) && /^[a-z][a-z0-9_]{0,40}\.json$/.test(basename(path)) ? basename(path, ".json") : null;
  return { starter, file: starter === null ? resolve(path) : null, sha256: sha256(bytes) };
}
const recordedPath = (source: Partial<TemplateSource>): string | null => (typeof source.starter === "string" ? join(TEMPLATES_DIR, `${source.starter}.json`) : typeof source.file === "string" ? source.file : null);

/** Is the template asked for the one the quote was priced with: the same file, or (if that file is gone) the same bytes? */
function isPricedTemplate(given: string, file: PricedFile): boolean {
  const source = file.template as Partial<TemplateSource>;
  // A priced quote from before the source was recorded: compared by name or path from this folder.
  if (typeof source.sha256 !== "string") return sameTemplate(given, file.quote.template);
  const path = templateFile(given);
  if (!existsSync(path)) return false;
  const recorded = recordedPath(source);
  if (recorded !== null && existsSync(recorded)) return sameFile(path, recorded);
  return sha256(readFileSync(path)) === source.sha256;
}

// ------------------------------------------------------------------- the starters are never written

export const STARTERS_NEVER_WRITTEN = "the skill's templates/ folder holds the starter templates and is never written";

/** Where a path really leads: symlinks followed (a dangling one to where it points), then the real folder it sits in. */
function realTarget(path: string): string {
  let at = resolve(path);
  for (let hop = 0; hop < 40; hop += 1) {
    let link = false;
    try {
      link = lstatSync(at).isSymbolicLink();
    } catch {
      break;
    }
    if (!link) break;
    at = resolve(dirname(at), readlinkSync(at));
  }
  const rest: string[] = [];
  let base = at;
  while (!existsSync(base) && dirname(base) !== base) {
    rest.unshift(basename(base));
    base = dirname(base);
  }
  return join(realpathSync.native(base), ...rest);
}

/**
 * Refuse to write any of `paths` if it would land in the skill's templates/ folder: by the folder's identity (so a
 * symlink, "..", or a case-insensitive disk cannot get past it), and by the file's identity (so a hard link to a
 * starter outside the folder cannot either). `hint` says what to do instead.
 */
export function refuseStarters(paths: readonly string[], hint = ""): void {
  if (!existsSync(TEMPLATES_DIR)) return;
  const starters = statSync(TEMPLATES_DIR);
  const files = readdirSync(TEMPLATES_DIR).map((name) => statSync(join(TEMPLATES_DIR, name)));
  const no = () => {
    throw new InputError(`${STARTERS_NEVER_WRITTEN}${hint}`);
  };
  for (const path of paths) {
    for (const candidate of [resolve(path), realTarget(path)]) {
      for (let at = candidate; ; at = dirname(at)) {
        if (existsSync(at)) {
          const here = statSync(at);
          if (here.dev === starters.dev && here.ino === starters.ino) no();
          if (at === candidate && here.isFile() && files.some((one) => one.dev === here.dev && one.ino === here.ino)) no();
        }
        if (dirname(at) === at) break;
      }
    }
  }
}

/** A template by name (templates/<name>.json) or by path to a JSON file. */
export function loadTemplate(nameOrPath: string): Template {
  const path = templateFile(nameOrPath);
  if (!existsSync(path)) throw new InputError(`there is no template "${nameOrPath}"; starter templates: order_form, amendment, enterprise_agreement, dpa, or give a path to a template JSON file`);
  return readTemplate(readJsonFile(path, "template"), "template");
}

const write = (dir: string, name: string, content: string | Uint8Array) => writeFileSync(join(dir, name), content);
const outDir = (dir: string) => {
  mkdirSync(dir, { recursive: true });
  return dir;
};

// ------------------------------------------------------------------- price

export interface PricedFile {
  format: typeof PRICED_FORMAT;
  status: "ready" | "needs_approval" | "missing_values" | "problems";
  quote: Quote;
  template: { slug: string; name: string; roles: Role[] } & TemplateSource;
  priced: Priced;
  /** The products sold, as the catalogue describes them, for a services section (document.ts has no catalogue). */
  services: ServiceRow[];
  approvals_pending: Approval[];
  missing_values: string[];
  problems: string[];
  rules_not_read: { row: number; name: string; reason: string }[];
  changes_applied: number;
  /** The content hash an approval binds to with `quote_hash` (approvals.ts). */
  quote_hash: string;
  /** Approvals that match a discount but do not hold: expired, or given for a quote whose content has changed. */
  approvals_refused: Refused[];
  /** Quote lint warnings on the filled document: urgency and claims nobody can check (its errors are in `problems`). */
  lint_warnings: string[];
  /** What quote lint covered (lint.ts): all, no_essentials (the template is not on require_for) or not_run. */
  lint_scope: LintScope;
  /** The CRM opportunity and its stage, only when the quote names them. */
  opportunity_id?: string;
  opportunity_stage?: string;
  /** Business hours from request to decision for each approval with a time on it (policy.ts); absent when none has. */
  approval_turnaround?: Turnaround[];
  /** The holidays the turnaround left out, when the policy lists any. */
  holidays_counted?: number;
  /** The invoices the quote's billing terms lead to; absent without billing terms or a start date. */
  invoice_schedule?: Instalment[];
}

const statusOf = (pending: readonly unknown[], missing: readonly unknown[], problems: readonly unknown[]): PricedFile["status"] =>
  problems.length > 0 ? "problems" : pending.length > 0 ? "needs_approval" : missing.length > 0 ? "missing_values" : "ready";

/**
 * A usage line (catalogue billing "usage") must state its overage rate and what happens to unused commitment before
 * it goes out: committed and overage are separate quote fields, and an overage rate nobody wrote down is never billed.
 */
export function usageMissing(quote: Quote, services: readonly ServiceRow[]): string[] {
  const usage = new Set(services.filter((one) => one.billing === "usage").map((one) => one.sku));
  const out: string[] = [];
  for (const year of quote.years) {
    for (const line of year.lines) {
      if (!usage.has(line.sku)) continue;
      if (line.overage_unit_price === undefined) out.push(`${year.label}: ${line.sku} (usage): overage_unit_price`);
      if (line.unused_commitment === undefined) out.push(`${year.label}: ${line.sku} (usage): unused_commitment`);
    }
  }
  return out;
}

/** What a quote's document would need: its sections built, problems, and template variables with no value. */
function documentCheck(quote: Quote, sections: readonly Section[], priced: Priced, services: readonly ServiceRow[]) {
  const built = quoteSections(quote, sections, priced);
  const problems = sectionProblems(built.sections, built.line_items);
  const body = problems.length === 0 ? compileSections(built.sections, built.line_items, services) : "";
  const filled = fillVariables(body, quoteValues(quote));
  return { built, problems, body: filled.body, missing: [...filled.missing, ...usageMissing(quote, services)] };
}

/**
 * The engine on a quote: priced, catalogue and rule problems said, approvals pruned to the discounts they saw, the ones
 * that are stale refused (kept on the quote, so the record says what was tried), and what still waits.
 */
export function priceWith(start: Quote, catalogue: Catalogue, ruleSet: RuleSet): { quote: Quote; priced: Priced; pending: Approval[]; refused: Refused[]; quote_hash: string } {
  const priced = priceQuote(start, productsIn(catalogue, start.currency), ruleSet.rules, new Set(catalogue.price_books.keys()));
  if (catalogue.duplicates.length > 0) priced.warnings.unshift(`the catalogue lists ${[...new Set(catalogue.duplicates)].join(", ")} more than once; the first row of each is used`);
  for (const problem of ruleSet.problems) priced.skipped_rules.push({ name: problem.name, kind: problem.kind, reason: `its settings do not read (${problem.reason})` });
  // Approvals given stay only for exactly the discounts they approved.
  const quote = { ...start, approved: start.approved.filter((one) => priced.approvals.some((need) => approvalCovers(one, need))) };
  const checked = checkApprovals(quote, priced);
  return { quote, priced, pending: checked.pending, refused: checked.refused, quote_hash: checked.quote_hash };
}

/** Quote lint on a filled document body, once nothing else is missing from it. */
function lintBody(body: string, quote: Quote, template: string, config: LintConfig) {
  return lintText(body, { template, parties: partiesOf(quote), config });
}

export function price(options: { catalogue: string; rules: string; quote: string; changes?: string; lint?: string; policy?: string; out: string }): Record<string, unknown> {
  const lintConfig = options.lint === undefined ? DEFAULT_LINT : readLintConfig(options.lint);
  const policy = options.policy === undefined ? NO_POLICY : readPolicy(options.policy);
  const catalogue = readCatalogue(options.catalogue);
  const ruleSet = readRules(options.rules);
  let quote = readQuote(readJsonFile(options.quote, "quote"));
  const template = loadTemplate(quote.template);
  if (quote.sections === null) quote = { ...quote, sections: structuredClone(template.sections) };
  const changes = options.changes === undefined ? [] : readChanges(readJsonFile(options.changes, "changes"));
  quote = applyChanges(quote, changes, rulesInForce(ruleSet.rules, quote.start_on).rules);
  const engine = priceWith(quote, catalogue, ruleSet);
  quote = engine.quote;
  const { priced, pending } = engine;
  priced.warnings.push(...earlyDiscountWarnings(quote, priced, productsIn(catalogue, quote.currency), policy));
  const services = servicesOf(priced, productsIn(catalogue, quote.currency));
  const checked = documentCheck(quote, quote.sections ?? template.sections, priced, services);
  // Lint once the body is whole: an unfilled variable is already listed as missing.
  const linted = checked.missing.length === 0 && checked.problems.length === 0 ? lintBody(checked.body, quote, template.slug, lintConfig) : null;
  const lint = linted ?? { errors: [], warnings: [], required_checked: false };
  checked.problems.push(...lint.errors);
  checked.problems.unshift(...priced.blockers);
  checked.problems.push(...opportunityProblems(quote, policy));
  const turnaround = approvalTurnaround(quote, policy);
  // Only what the quote gives: without an opportunity or approval times these keys are absent, so the file is as before.
  const dealProcess = {
    ...(quote.opportunity_id === undefined ? {} : { opportunity_id: quote.opportunity_id }),
    ...(quote.opportunity_stage === undefined ? {} : { opportunity_stage: quote.opportunity_stage }),
    ...(turnaround.length === 0 ? {} : { approval_turnaround: turnaround }),
    ...(turnaround.length === 0 || policy.holidays.length === 0 ? {} : { holidays_counted: policy.holidays.length }),
  };
  const invoices = priced.blockers.length > 0 ? null : invoiceSchedule(quote, priced);
  const billed = invoices === null ? {} : { invoice_schedule: invoices };
  const file: PricedFile = {
    format: PRICED_FORMAT, status: statusOf(pending, checked.missing, checked.problems), quote,
    template: { slug: template.slug, name: template.name, roles: template.roles, ...templateSource(quote.template) }, priced, services, approvals_pending: pending,
    missing_values: checked.missing, problems: checked.problems, rules_not_read: ruleSet.problems.map((one) => ({ row: one.row, name: one.name, reason: one.reason })), changes_applied: changes.length,
    quote_hash: engine.quote_hash, approvals_refused: engine.refused, lint_warnings: lint.warnings, lint_scope: scopeOf(linted), ...dealProcess, ...billed,
  };
  const dir = outDir(options.out);
  write(dir, "priced_quote.json", `${JSON.stringify(file, null, 2)}\n`);
  write(dir, "quote.json", `${JSON.stringify(quote, null, 2)}\n`);
  write(dir, "quote_report.md", quoteReport(file));
  // A schedule from an earlier run is never left beside a quote that no longer has one.
  rmSync(join(dir, "invoice_schedule.csv"), { force: true });
  if (invoices !== null) write(dir, "invoice_schedule.csv", toCsv([["invoice", "invoice_on", "due_on", "covers_from", "covers_to", "currency", "amount_minor", "amount"], ...invoices.map((one) => [String(one.number), one.invoice_on, one.due_on, one.covers_from, one.covers_to, quote.currency, one.amount_minor, one.amount])]));
  return {
    ok: true, status: file.status, out: options.out, files: ["priced_quote.json", "quote_report.md", "quote.json", ...(invoices === null ? [] : ["invoice_schedule.csv"])],
    currency: quote.currency, years: priced.years.map((year) => ({ label: year.label, net: year.net })),
    tcv: priced.totals.tcv, acv: priced.totals.acv, effective_discount_percent: priced.totals.effective_discount_percent,
    warnings: priced.warnings.length, problems: checked.problems, rules_skipped: priced.skipped_rules.length, approvals_pending: pending, missing_values: checked.missing, changes_applied: changes.length,
    quote_hash: engine.quote_hash, approvals_refused: engine.refused, lint_warnings: lint.warnings, lint_scope: file.lint_scope, ...dealProcess, ...(invoices === null ? {} : { invoices: invoices.length }), ...(priced.margin === undefined ? {} : { margin_percent: priced.margin.margin_percent }),
  };
}

// ------------------------------------------------------------------- document

/** The services list in a priced quote: rows of five texts. A priced quote from before services were listed has none. */
function readServices(value: unknown, path: string): ServiceRow[] {
  if (value === undefined) return [];
  return array(value, path, 0, 500).map((one, index) => {
    const row = object(one, `${path}[${index + 1}]`, ["sku", "name", "description", "unit", "billing"]);
    const field = (key: string) => text(row[key], `${path}[${index + 1}].${key}`, { max: 4000 });
    return { sku: field("sku"), name: field("name"), description: field("description"), unit: field("unit"), billing: field("billing") };
  });
}

function readPriced(path: string): PricedFile {
  const raw = readJsonFile(path, "priced quote") as PricedFile;
  if (raw === null || typeof raw !== "object" || raw.format !== PRICED_FORMAT) throw new InputError(`${path} is not a priced quote from price.ts`);
  // The quote inside is checked again, so a hand edit that does not read is refused here; so is the services list.
  return { ...raw, quote: readQuote(raw.quote, "priced_quote.quote"), services: readServices(raw.services, `${path}: services`) };
}

export function makeDocument(options: { quote: string; template?: string; lint?: string; policy?: string; out: string }): Record<string, unknown> {
  const lintConfig = options.lint === undefined ? DEFAULT_LINT : readLintConfig(options.lint);
  const policy = options.policy === undefined ? NO_POLICY : readPolicy(options.policy);
  const file = readPriced(options.quote);
  const quote = file.quote;
  // With no --template, the template price.ts recorded (found from any folder), else the quote's own name or path.
  const recorded = recordedPath(file.template as Partial<TemplateSource>);
  const chosen = options.template ?? (recorded !== null && existsSync(recorded) ? recorded : quote.template);
  const template = loadTemplate(chosen);
  // The quote's own (possibly changed) copy of its template's sections, unless another template is asked for: the
  // same template by short name or by any path to its file (or its same bytes, if it moved) keeps the quote's copy.
  const own = (options.template === undefined || isPricedTemplate(options.template, file)) && quote.sections !== null;
  const sections = own ? quote.sections! : template.sections;
  // The binding is checked again from the quote and its prices as read, never from a stored hash.
  const approvals = checkApprovals(quote, file.priced);
  const pending = approvals.pending;
  const checked = documentCheck(quote, sections, file.priced, file.services);
  const undeclared = sections.flatMap((section) => (section.kind === "signatures" ? section.parties.map((party) => party.role) : [])).filter((role) => !template.roles.some((one) => one.slug === role));
  const signers = template.roles.filter((role) => role.kind === "signer");
  // Everything price.ts would block on, checked again here: the shape of the quote, the engine's blockers, a total
  // below zero, and a signer with no signatory or no field to sign.
  const problems = [...new Set([
    ...(file.status === "problems" ? file.problems : []), ...(file.priced.blockers ?? []), ...shapeBlockers(quote), ...checked.problems,
    ...(BigInt(file.priced.totals.tcv_minor) < 0n ? [`the quote's total is ${file.priced.totals.tcv}`] : []),
    ...undeclared.map((role) => `a signature block names the role ${role}, which the template ${template.slug} does not declare`),
    ...signers.filter((role) => !quote.signatories.some((one) => one.role === role.slug)).map((role) => `the quote names no signatory for the signer role ${role.slug}`),
    ...signers.filter((role) => !checked.body.includes(`[[signature:${role.slug}]]`)).map((role) => `the document has no signature field for the signer role ${role.slug}`),
    ...opportunityProblems(quote, policy),
  ])];
  const linted = checked.missing.length === 0 && checked.problems.length === 0 ? lintBody(checked.body, quote, template.slug, lintConfig) : null;
  const lint = linted ?? { errors: [], warnings: [], required_checked: false };
  problems.push(...lint.errors.filter((one) => !problems.includes(one)));
  if (pending.length > 0 || checked.missing.length > 0 || problems.length > 0) {
    throw new InputError("the document is refused until every discount over its limit is approved, every template variable has a value and every problem below is fixed", {
      approvals_pending: pending, missing_values: checked.missing, problems, approvals_refused: approvals.refused,
    });
  }
  const existing = join(options.out, "audit.json");
  if (existsSync(existing) && readAudit(readFileSync(existing, "utf8")).events.some((event) => event.type !== "created")) {
    throw new InputError(`${options.out} holds a document that has signature events; make the new document in another folder`);
  }
  // The approvals that hold go into the audit; a refused one beside them does not, and neither does one about margin:
  // the audit and its certificate go to the customer.
  const held = quote.approved.filter((one) => !one.sku.startsWith(MARGIN_PREFIX) && bindingProblem(one, approvals.quote_hash, quote.start_on) === null
    && !approvals.refused.some((no) => no.year === one.year && no.sku === one.sku && no.discount_percent === one.discount_percent && no.by === one.by));
  const customerName = quote.customer["name"] === undefined ? "" : `: ${quote.customer["name"]}`;
  const title = !own || quote.name === undefined ? `${template.name}${customerName}` : quote.name;
  const date = quote.start_on ?? "2000-01-01";
  const markdown = checked.body;
  const html = renderHtml(markdown, title);
  const pdf = renderPdf(markdown, { title, date });
  const manifest: Manifest = {
    format: DOCUMENT_FORMAT, title, template: template.slug, date, roles: template.roles,
    signatories: quote.signatories.filter((one) => template.roles.some((role) => role.slug === one.role)),
    files: { "document.md": sha256(markdown), "document.html": sha256(html), "document.pdf": sha256(pdf.bytes) },
    replaced_characters: pdf.replaced,
    ...(quote.opportunity_id === undefined ? {} : { opportunity_id: quote.opportunity_id }),
    ...(quote.opportunity_stage === undefined ? {} : { opportunity_stage: quote.opportunity_stage }),
  };
  const manifestText = serialiseManifest(manifest);
  const dir = outDir(options.out);
  write(dir, "document.md", markdown);
  write(dir, "document.html", html);
  write(dir, "document.pdf", pdf.bytes);
  write(dir, "document.json", manifestText);
  write(dir, "document.sha256", checksumFile({ "document.pdf": manifest.files["document.pdf"], "document.md": manifest.files["document.md"], "document.html": manifest.files["document.html"], "document.json": sha256(manifestText) }));
  // The chain starts here: what was sent for signing, and to whom.
  const created = { seq: 1, type: "created", quote_id: quote.values["order_number"] ?? quote.name ?? null, quote_sha256: sha256(canonicalJson(quote)), roster: rosterOf(manifest), ...(held.length === 0 ? {} : { approvals: held }), document_sha256: manifest.files["document.pdf"], manifest_sha256: sha256(manifestText), prev_hash: GENESIS };
  write(dir, "audit.json", serialiseAudit({ format: AUDIT_FORMAT, consents: {}, events: [{ ...created, hash: eventHash(created as unknown as AuditEvent) } as CreatedEvent] }));
  return {
    ok: true, out: options.out, files: ["document.md", "document.html", "document.pdf", "document.json", "document.sha256", "audit.json"],
    title, template: template.slug, sections_from: own ? "quote" : "template", pages: pdf.pages, document_sha256: manifest.files["document.pdf"],
    signers: template.roles.filter((role) => role.kind === "signer").map((role) => ({ role: role.slug, step: role.step })),
    replaced_characters: pdf.replaced, lint_warnings: lint.warnings, lint_scope: scopeOf(linted),
  };
}

// ------------------------------------------------------------------- sign

const DOCUMENT_FILES = ["document.md", "document.html", "document.pdf", "document.json", "document.sha256"] as const;

/** The document files in a folder, checked against their manifest; throws when any was changed. */
function loadDocument(dir: string): { manifest: Manifest; manifestText: string; pdf: Buffer; markdown: string } {
  for (const name of DOCUMENT_FILES) if (!existsSync(join(dir, name))) throw new InputError(`${dir} has no ${name}; make the document with document.ts first`);
  const manifestText = readFileSync(join(dir, "document.json"), "utf8");
  const manifest = readManifest(manifestText);
  if (serialiseManifest(manifest) !== manifestText) throw new InputError("document.json was changed after it was written");
  const markdown = readFileSync(join(dir, "document.md"), "utf8");
  const pdf = readFileSync(join(dir, "document.pdf"));
  const html = readFileSync(join(dir, "document.html"));
  const changed = [["document.md", sha256(markdown)], ["document.html", sha256(html)], ["document.pdf", sha256(pdf)]].filter(([name, hash]) => manifest.files[name as keyof Manifest["files"]] !== hash).map(([name]) => name);
  if (changed.length > 0) throw new InputError(`${changed.join(", ")} changed after the document was made`);
  return { manifest, manifestText, pdf, markdown };
}

/** The signed PDF: the document with each role's typed signature and date filled, then the certificate page. */
export function signedPdf(manifest: Manifest, markdown: string, audit: Audit, completed: CompletedEvent): Buffer {
  const signed = new Map(audit.events.filter((event): event is SignedEvent => event.type === "signed").map((event) => [event.role, event]));
  const fill = (field: "signature" | "date", role: string) => {
    const event = signed.get(role);
    if (event === undefined) return null;
    return field === "signature" ? event.signature_text : event.at.slice(0, 10);
  };
  const body = `${markdown.trimEnd()}\n\n${certificateMarkdown(manifest, audit, completed)}\n`;
  return renderPdf(body, { title: manifest.title, date: completed.at, footer: `Unsigned PDF SHA-256 ${completed.document_sha256}`, fill }).bytes;
}

/** Why an audit cannot be built on: its first event is not the `created` event for this document and roster. */
function createdProblem(manifest: Manifest, events: readonly AuditEvent[], documentHash: string, manifestHash: string): string | null {
  const first = events[0];
  if (first === undefined || first.type !== "created") return "the audit does not start with the document's created event";
  if (first.document_sha256 !== documentHash || first.manifest_sha256 !== manifestHash) return "the created event is for a different document";
  if (canonicalJson(first.roster) !== canonicalJson(rosterOf(manifest))) return "the created event's roster is not the manifest's";
  if (events.slice(1).some((event) => event.type === "created")) return "the audit has more than one created event";
  return null;
}

export function sign(options: { document: string; role: string; name: string; email: string; consentText?: string; now?: string; decline?: boolean; reason?: string; out: string }): Record<string, unknown> {
  const doc = loadDocument(options.document);
  const dir = outDir(options.out);
  const auditPath = join(dir, "audit.json");
  if (resolve(dir) !== resolve(options.document)) {
    const holds = DOCUMENT_FILES.filter((name) => existsSync(join(dir, name)));
    // A folder that was already sent for signing keeps its audit; without it, a decline or a signature could be undone
    // by deleting one file, so that is refused instead of starting over.
    if (holds.length > 0 && !existsSync(auditPath)) throw new InputError(`${options.out} holds this document's files but no audit.json; it was already sent for signing, so it is not started again. Restore audit.json, or start over in a new folder from the document folder`);
    if (holds.length === 0) {
      if (!existsSync(join(options.document, "audit.json"))) throw new InputError(`${options.document} has no audit.json; make the document again with document.ts`);
      for (const name of [...DOCUMENT_FILES, "audit.json"]) copyFileSync(join(options.document, name), join(dir, name));
    }
    for (const name of DOCUMENT_FILES) {
      if (!readFileSync(join(dir, name)).equals(readFileSync(join(options.document, name)))) throw new InputError(`${options.out} already holds a different ${name}; sign into the folder that holds this document's audit`);
    }
  }
  if (!existsSync(auditPath)) throw new InputError(`${options.out} has no audit.json; make the document again with document.ts`);
  const documentHash = sha256(doc.pdf);
  const manifestHash = sha256(doc.manifestText);
  const raw = readFileSync(auditPath, "utf8");
  const audit = readAudit(raw);
  if (serialiseAudit(audit) !== raw) throw new InputError("audit.json was changed after it was written; run verify.ts");
  const createdWhy = createdProblem(doc.manifest, audit.events, documentHash, manifestHash);
  if (createdWhy !== null) throw new InputError(`audit.json cannot be signed: ${createdWhy}`);
  if (audit.events.some((event) => event.document_sha256 !== documentHash || event.manifest_sha256 !== manifestHash)) throw new InputError("audit.json belongs to a different version of this document");
  const state = stateOf(doc.manifest, audit.events);
  const why = refusal(doc.manifest, state, options.role);
  if (why !== null) throw new InputError(`${options.role} cannot ${options.decline === true ? "decline" : "sign"}: ${why}`);
  const name = options.name.replace(/\s+/g, " ").trim();
  const email = options.email.trim();
  if (name === "" || name.length > 200) throw new InputError("--name must be the signer's typed name, 1 to 200 characters");
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email) || email.length > 320) throw new InputError("--email must be an email address");
  const expected = rosterOf(doc.manifest).find((one) => one.role === options.role);
  if (expected === undefined || expected.email === "") throw new InputError(`the quote named no signatory for ${options.role}, so nobody can sign for it`);
  if (expected.email.toLowerCase() !== email.toLowerCase()) throw new InputError(`--email does not match the email the quote names for ${options.role}`);
  const consent = options.consentText === undefined ? DEFAULT_CONSENT : readFileSync(options.consentText, "utf8");
  if (consent.trim() === "") throw new InputError("the consent text is empty");
  const consentHash = sha256(consent);
  const at = utc(options.now ?? new Date().toISOString(), "--now");
  const last = audit.events.filter(timed).at(-1);
  if (last !== undefined && at < last.at) throw new InputError(`--now ${at} is before the last event (${last.at})`);
  const next = (event: Record<string, unknown>): AuditEvent => {
    const base = { seq: audit.events.length + 1, ...event, at, document_sha256: documentHash, manifest_sha256: manifestHash, prev_hash: audit.events.at(-1)?.hash ?? GENESIS };
    const full = { ...base, hash: eventHash(base as unknown as AuditEvent) } as unknown as AuditEvent;
    audit.events.push(full);
    return full;
  };
  audit.consents[consentHash] = consent;
  const recorded = options.decline === true
    ? next({ type: "declined", role: options.role, name, email, reason: (options.reason ?? "").replace(/\s+/g, " ").trim().slice(0, 1000), consent_sha256: consentHash })
    : next({ type: "signed", role: options.role, name, email, signature_text: name, consent_sha256: consentHash });
  const after = stateOf(doc.manifest, audit.events);
  let status = options.decline === true ? "declined" : "waiting";
  if (options.decline !== true && after.next.length === 0) {
    const completed = next({ type: "completed" }) as CompletedEvent;
    const bytes = signedPdf(doc.manifest, doc.markdown, audit, completed);
    write(dir, "signed.pdf", bytes);
    next({ type: "sealed", signed_pdf_sha256: sha256(bytes) });
    status = "complete";
  }
  write(dir, "audit.json", serialiseAudit(audit));
  const final = stateOf(doc.manifest, audit.events);
  return {
    ok: true, status, out: options.out, event_hash: recorded.hash,
    signed: [...final.signed.keys()], waiting_for: status === "waiting" ? final.next.map((role) => role.slug) : [],
    chain_head: audit.events.at(-1)?.hash, files: status === "complete" ? ["audit.json", "signed.pdf"] : ["audit.json"],
    ...(status === "complete" ? { keep_elsewhere: "email chain_head to the parties; verify.ts --expect-head checks the folder against it later" } : {}),
  };
}

// ------------------------------------------------------------------- verify

interface Check { check: string; ok: boolean; detail?: string }
const ALLOWED_FILES = new Set<string>([...DOCUMENT_FILES, "audit.json", "signed.pdf"]);

export function verify(options: { signed: string; expectHead?: string }): Record<string, unknown> {
  const dir = options.signed;
  const checks: Check[] = [];
  const add = (check: string, ok: boolean, detail?: string) => checks.push({ check, ok, ...(detail === undefined ? {} : { detail }) });
  const result = () => {
    const failed = checks.filter((one) => !one.ok);
    return failed.length === 0 ? { ok: true, status: "intact", checks } : { ok: false, error: `verification failed: ${failed.map((one) => one.check).join("; ")}`, checks };
  };
  for (const name of [...DOCUMENT_FILES, "audit.json"]) {
    if (!existsSync(join(dir, name))) {
      add(`${name} present`, false);
      return result();
    }
  }
  const extra = readdirSync(dir).filter((name) => !ALLOWED_FILES.has(name)).sort();
  add("no files besides the document, audit.json and signed.pdf", extra.length === 0, extra.length === 0 ? undefined : extra.join(", "));
  const manifestText = readFileSync(join(dir, "document.json"), "utf8");
  let manifest: Manifest;
  try {
    manifest = readManifest(manifestText);
  } catch (thrown) {
    add("document.json reads", false, (thrown as Error).message);
    return result();
  }
  add("document.json unchanged", serialiseManifest(manifest) === manifestText);
  const pdf = readFileSync(join(dir, "document.pdf"));
  const hashes: Record<string, string> = { "document.md": sha256(readFileSync(join(dir, "document.md"))), "document.html": sha256(readFileSync(join(dir, "document.html"))), "document.pdf": sha256(pdf) };
  for (const [name, hash] of Object.entries(hashes)) add(`${name} matches its manifest hash`, manifest.files[name as keyof Manifest["files"]] === hash, hash);
  const manifestHash = sha256(manifestText);
  add("document.sha256 lists the same hashes", readFileSync(join(dir, "document.sha256"), "utf8") === checksumFile({ "document.pdf": hashes["document.pdf"]!, "document.md": hashes["document.md"]!, "document.html": hashes["document.html"]!, "document.json": manifestHash }));

  const auditRaw = readFileSync(join(dir, "audit.json"), "utf8");
  let audit: Audit;
  try {
    audit = readAudit(auditRaw);
  } catch (thrown) {
    add("audit.json reads", false, (thrown as Error).message);
    return result();
  }
  add("audit.json unchanged since written", serialiseAudit(audit) === auditRaw);
  let prev = GENESIS;
  let chainOk = true;
  let detail: string | undefined;
  const fault = (message: string) => {
    if (chainOk) detail = message;
    chainOk = false;
  };
  let lastAt: string | null = null;
  audit.events.forEach((event, index) => {
    if (event.seq !== index + 1) fault(`event ${index + 1} has seq ${event.seq}`);
    if (event.prev_hash !== prev) fault(`event ${index + 1} does not point to the event before it`);
    if (eventHash(event) !== event.hash) fault(`event ${index + 1}'s hash does not match its content`);
    if (event.document_sha256 !== hashes["document.pdf"]) fault(`event ${index + 1} was made for a different PDF`);
    if (event.manifest_sha256 !== manifestHash) fault(`event ${index + 1} was made for a different manifest`);
    if ((event.type === "signed" || event.type === "declined") && (audit.consents[event.consent_sha256] === undefined || sha256(audit.consents[event.consent_sha256]!) !== event.consent_sha256)) fault(`event ${index + 1}'s consent text is missing or changed`);
    if (timed(event)) {
      if (!canonicalTime(event.at)) fault(`event ${index + 1}'s time "${String(event.at)}" is not a valid UTC time`);
      else if (lastAt !== null && event.at < lastAt) fault(`event ${index + 1} is dated before the event before it`);
      else lastAt = event.at;
    }
    prev = event.hash;
  });
  for (const [hash, text] of Object.entries(audit.consents)) if (sha256(text) !== hash) fault("a consent text does not match its hash");
  add("audit chain intact", chainOk, detail);
  const createdWhy = createdProblem(manifest, audit.events, hashes["document.pdf"]!, manifestHash);
  add("the chain starts with the document's created event and roster", createdWhy === null, createdWhy ?? undefined);

  // The events in the order the roles allow, each signer the one the roster names: replayed one by one against the rules.
  const roster = rosterOf(manifest);
  let orderOk = true;
  let orderDetail: string | undefined;
  const replayed: AuditEvent[] = [];
  const wrong = (message: string) => {
    if (orderOk) orderDetail = message;
    orderOk = false;
  };
  for (const event of audit.events) {
    const state = stateOf(manifest, replayed);
    if (event.type === "signed" || event.type === "declined") {
      const why = refusal(manifest, state, event.role);
      if (why !== null) wrong(`event ${event.seq}: ${why}`);
      const named = roster.find((one) => one.role === event.role);
      if (named === undefined || named.email === "" || named.email.toLowerCase() !== event.email.toLowerCase()) wrong(`event ${event.seq}: ${event.role}'s email is not the one the roster names`);
    } else if (event.type === "completed" && (state.next.length > 0 || state.declined !== null || state.completed !== null)) wrong(`event ${event.seq}: completed before every signer signed`);
    else if (event.type === "sealed" && (state.completed === null || state.sealed !== null)) wrong(`event ${event.seq}: sealed out of order`);
    replayed.push(event);
  }
  add("signing order follows the roster and the roles' steps", orderOk, orderDetail);
  const state = stateOf(manifest, audit.events);
  const status = state.declined !== null ? "declined" : state.sealed !== null ? "complete" : "waiting";
  const signedPath = join(dir, "signed.pdf");
  if (status === "complete" && state.completed !== null && state.sealed !== null) {
    const present = existsSync(signedPath);
    add("signed.pdf matches the sealed hash", present && sha256(readFileSync(signedPath)) === state.sealed.signed_pdf_sha256);
    const again = signedPdf(manifest, readFileSync(join(dir, "document.md"), "utf8"), { ...audit, events: audit.events.filter((event) => event.seq < state.sealed!.seq) }, state.completed);
    add("signed.pdf regenerates to the same bytes", present && again.equals(readFileSync(signedPath)), "a folder signed with an older version of this script may need that version");
  } else {
    if (state.completed !== null) add("the completed document is sealed", false);
    add("no signed.pdf before every signer has signed", !existsSync(signedPath));
  }
  const head = audit.events.at(-1)?.hash ?? null;
  if (options.expectHead !== undefined) add("the chain head is the one kept elsewhere (--expect-head)", head === options.expectHead.trim().toLowerCase(), head ?? "no events");
  const out = result();
  return {
    ...out, signing_status: status, declined: state.declined === null ? null : { role: state.declined.role, name: state.declined.name, reason: state.declined.reason, at: state.declined.at },
    signed: [...state.signed.keys()], chain_head: head, anchored: options.expectHead !== undefined,
    events: audit.events.map((event) => ({ seq: event.seq, type: event.type, ...("role" in event ? { role: event.role, name: event.name } : {}), ...(timed(event) ? { at: event.at } : {}), hash: event.hash })),
  };
}

// ------------------------------------------------------------------- catalogue check

export function catalogueCheck(options: { catalogue: string; rules: string; asOf?: string; out: string }): Record<string, unknown> {
  const catalogue = readCatalogue(options.catalogue);
  const ruleSet = readRules(options.rules);
  const asOf = options.asOf === undefined ? new Date().toISOString().slice(0, 10) : date(options.asOf, "--as-of");
  const result = checkCatalogue(catalogue, ruleSet, asOf);
  const dir = outDir(options.out);
  write(dir, "catalogue_check.json", `${JSON.stringify({ as_of: asOf, products: catalogue.rows.length, rules: ruleSet.rules.length + ruleSet.problems.length, counts: result.counts, findings: result.findings, recommendations: result.candidates }, null, 2)}\n`);
  write(dir, "catalogue_report.md", hygieneReport(result, { products: catalogue.rows.length, rules: ruleSet.rules.length + ruleSet.problems.length, asOf }));
  return { ok: true, out: options.out, files: ["catalogue_report.md", "catalogue_check.json"], as_of: asOf, findings: result.findings.length, counts: result.counts, recommendations: result.candidates.length };
}
