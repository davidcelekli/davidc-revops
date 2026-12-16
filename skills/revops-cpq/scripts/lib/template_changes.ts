import { DEFAULT_WORDING_POLICY, isApprovedTemplate, templateWordingHash } from "./wording.ts";
import type { Role, Section, SignatureLine, Template } from "./types.ts";
import { SIGNATURE_LINES } from "./types.ts";
import { array, fail, InputError, integer, KEY, object, oneOf, optionalText, text } from "./check.ts";
import { compileSections, readSection, readTemplate, sectionProblems, variablesIn } from "./sections.ts";
import { ChangeError } from "./quote.ts";
import type { SectionChange } from "./section_changes.ts";
import { applySectionChange, isSectionAction, readSectionChange, SECTION_ACTIONS } from "./section_changes.ts";

/**
 * Typed changes to a template, applied in order to a copy, all or nothing, as quote changes are: the template's name
 * and note, its sections (the quote's five section changes), clauses, rows, the pricing table, and its signers (role
 * and signature block kept in step). After every change the template must still read; a change that leaves a new
 * problem (a signer with no block, a pricing table with no total) is refused by number.
 */

export const TEMPLATE_ACTIONS = [
  "set_template", ...SECTION_ACTIONS, "add_clause", "update_clause", "remove_clause", "move_clause", "add_row", "update_row", "remove_row",
  "set_pricing", "add_signer", "update_signer", "remove_signer",
] as const;

type SignerSet = { name?: string; kind?: Role["kind"]; step?: number; label?: string; lines?: SignatureLine[] };
export type TemplateChange =
  | { action: "set_template"; name?: string; note?: string | null }
  | SectionChange
  | { action: "add_clause"; section?: number; at?: number; heading?: string; text: string }
  | { action: "update_clause"; section?: number; clause: number; set: { heading?: string | null; text?: string } }
  | { action: "remove_clause"; section?: number; clause: number }
  | { action: "move_clause"; section?: number; from: number; to: number }
  | { action: "add_row"; section: number; at?: number; row: unknown }
  | { action: "update_row"; section: number; row: number; set: unknown }
  | { action: "remove_row"; section: number; row: number }
  | { action: "set_pricing"; section?: number; set: Record<string, unknown> }
  | { action: "add_signer"; slug: string; name: string; kind: Role["kind"]; step: number; label?: string; lines?: SignatureLine[] }
  | { action: "update_signer"; slug: string; set: SignerSet }
  | { action: "remove_signer"; slug: string };

const PRICING_FIELDS = ["title", "period", "columns", "show_list_total", "show_discount_total", "note"] as const;
const DEFAULT_LINES: SignatureLine[] = ["name", "title", "signature", "date"];

function readLines(value: unknown, path: string): SignatureLine[] {
  return array(value, path, 1, 5).map((one, index) => oneOf(one, `${path}[${index + 1}]`, SIGNATURE_LINES));
}

/** One template change, checked; unknown actions and keys are refused. */
export function readTemplateChange(value: unknown, path: string): TemplateChange {
  const action = oneOf(object(value, path)["action"], `${path}.action`, TEMPLATE_ACTIONS);
  if (isSectionAction(action)) return readSectionChange(value, path, action);
  const index = (raw: Record<string, unknown>, key: string) => integer(raw[key], `${path}.${key}`, 1, 1000);
  const maybeIndex = (raw: Record<string, unknown>, key: string) => (raw[key] === undefined ? {} : { [key]: index(raw, key) });
  const slug = (raw: Record<string, unknown>) => text(raw["slug"], `${path}.slug`, { pattern: KEY, hint: "must be a role slug such as reseller" });
  switch (action) {
    case "set_template": {
      const raw = object(value, path, ["action", "name", "note"]);
      const name = optionalText(raw["name"], `${path}.name`, { min: 1, max: 200 });
      if (name === undefined && !("note" in raw)) fail(path, "sets nothing; give name or note");
      return { action, ...(name === undefined ? {} : { name }), ...("note" in raw ? { note: raw["note"] === null ? null : text(raw["note"], `${path}.note`, { max: 2000 }) } : {}) };
    }
    case "add_clause": {
      const raw = object(value, path, ["action", "section", "at", "heading", "text"]);
      const heading = optionalText(raw["heading"], `${path}.heading`, { max: 200 });
      return { action, ...maybeIndex(raw, "section"), ...maybeIndex(raw, "at"), ...(heading === undefined ? {} : { heading }), text: text(raw["text"], `${path}.text`, { min: 1, max: 10_000 }) };
    }
    case "update_clause": {
      const raw = object(value, path, ["action", "section", "clause", "set"]);
      const set = object(raw["set"], `${path}.set`, ["heading", "text"]);
      if (!("heading" in set) && set["text"] === undefined) fail(`${path}.set`, "sets nothing; give heading or text");
      return {
        action, ...maybeIndex(raw, "section"), clause: index(raw, "clause"),
        set: { ...("heading" in set ? { heading: set["heading"] === null ? null : text(set["heading"], `${path}.set.heading`, { max: 200 }) } : {}), ...(set["text"] === undefined ? {} : { text: text(set["text"], `${path}.set.text`, { min: 1, max: 10_000 }) }) },
      };
    }
    case "remove_clause": {
      const raw = object(value, path, ["action", "section", "clause"]);
      return { action, ...maybeIndex(raw, "section"), clause: index(raw, "clause") };
    }
    case "move_clause": {
      const raw = object(value, path, ["action", "section", "from", "to"]);
      return { action, ...maybeIndex(raw, "section"), from: index(raw, "from"), to: index(raw, "to") };
    }
    case "add_row": {
      const raw = object(value, path, ["action", "section", "at", "row"]);
      if (raw["row"] === undefined) fail(`${path}.row`, "is required");
      return { action, section: index(raw, "section"), ...maybeIndex(raw, "at"), row: raw["row"] };
    }
    case "update_row": {
      const raw = object(value, path, ["action", "section", "row", "set"]);
      if (raw["set"] === undefined) fail(`${path}.set`, "is required");
      return { action, section: index(raw, "section"), row: index(raw, "row"), set: raw["set"] };
    }
    case "remove_row": {
      const raw = object(value, path, ["action", "section", "row"]);
      return { action, section: index(raw, "section"), row: index(raw, "row") };
    }
    case "set_pricing": {
      const raw = object(value, path, ["action", "section", ...PRICING_FIELDS]);
      const set = Object.fromEntries(PRICING_FIELDS.filter((key) => key in raw).map((key) => [key, raw[key]]));
      if (Object.keys(set).length === 0) fail(path, `sets nothing; give any of ${PRICING_FIELDS.join(", ")}`);
      return { action, ...maybeIndex(raw, "section"), set };
    }
    case "add_signer": {
      const raw = object(value, path, ["action", "slug", "name", "kind", "step", "label", "lines"]);
      const label = optionalText(raw["label"], `${path}.label`, { min: 1, max: 200 });
      return {
        action, slug: slug(raw), name: text(raw["name"], `${path}.name`, { min: 1, max: 200 }),
        kind: raw["kind"] === undefined ? "signer" : oneOf(raw["kind"], `${path}.kind`, ["signer", "cc"] as const),
        step: raw["step"] === undefined ? 1 : integer(raw["step"], `${path}.step`, 1, 10),
        ...(label === undefined ? {} : { label }), ...(raw["lines"] === undefined ? {} : { lines: readLines(raw["lines"], `${path}.lines`) }),
      };
    }
    case "update_signer": {
      const raw = object(value, path, ["action", "slug", "set"]);
      const set = object(raw["set"], `${path}.set`, ["name", "kind", "step", "label", "lines"]);
      const out: SignerSet = {};
      if (set["name"] !== undefined) out.name = text(set["name"], `${path}.set.name`, { min: 1, max: 200 });
      if (set["kind"] !== undefined) out.kind = oneOf(set["kind"], `${path}.set.kind`, ["signer", "cc"] as const);
      if (set["step"] !== undefined) out.step = integer(set["step"], `${path}.set.step`, 1, 10);
      if (set["label"] !== undefined) out.label = text(set["label"], `${path}.set.label`, { min: 1, max: 200 });
      if (set["lines"] !== undefined) out.lines = readLines(set["lines"], `${path}.set.lines`);
      if (Object.keys(out).length === 0) fail(`${path}.set`, "sets nothing");
      return { action, slug: slug(raw), set: out };
    }
    case "remove_signer":
      return { action, slug: slug(object(value, path, ["action", "slug"])) };
  }
}

export const readTemplateChanges = (value: unknown, path = "changes"): TemplateChange[] => {
  const raw = Array.isArray(value) ? value : object(value, path, ["changes"])["changes"];
  return array(raw, path, 1, 100).map((one, index) => readTemplateChange(one, `${path}[${index + 1}]`));
};

// ------------------------------------------------------------------- applying

type Signatures = Extract<Section, { kind: "signatures" }>;
type Party = Signatures["parties"][number];

/** The template as JSON, keys in a fixed order, so the file it is written to is stable. */
export function templateJson(template: Template): Record<string, unknown> {
  return { slug: template.slug, name: template.name, ...(template.note === undefined ? {} : { note: template.note }), roles: template.roles, sections: template.sections };
}

/** What would stop a document being made from this template: section problems and signers with no signature block. */
export function templateProblems(template: Template): string[] {
  const signing = new Set(template.sections.flatMap((section) => (section.kind === "signatures" ? section.parties.map((party) => party.role) : [])));
  return [
    ...sectionProblems(template.sections),
    ...template.roles.filter((role) => role.kind === "signer" && !signing.has(role.slug)).map((role) => `the signer role ${role.slug} has no signature block, so a document from this template is refused`),
  ];
}

/** The changes applied in order to a copy of the template; a change that does not apply fails them all. */
export function applyTemplateChanges(start: Template, changes: readonly TemplateChange[]): Template {
  let template: Template = structuredClone(start);
  const before = new Set(templateProblems(start));
  const after: Set<string>[] = [];
  changes.forEach((change, number) => {
    const no = (message: string): never => {
      throw new ChangeError(`change ${number + 1} (${change.action}) does not apply: ${message}; no change was applied`);
    };
    apply(template, change, no);
    try {
      template = readTemplate(JSON.parse(JSON.stringify(templateJson(template))), "template");
    } catch (thrown) {
      if (thrown instanceof InputError) no(`the template would not read: ${thrown.message}`);
      throw thrown;
    }
    after.push(new Set(templateProblems(template)));
  });
  // A problem the edits leave behind is blamed on the change from which it lasted to the end; one fixed by a later
  // change (remove the signatures, then add a signer) is no problem.
  const left = [...(after.at(-1) ?? [])].filter((problem) => !before.has(problem));
  if (left.length > 0) {
    let culprit = after.length - 1;
    while (culprit > 0 && left.some((problem) => after[culprit - 1]!.has(problem))) culprit -= 1;
    throw new ChangeError(`change ${culprit + 1} (${changes[culprit]!.action}) does not apply: it leaves ${left.join("; ")}; no change was applied`);
  }
  return template;
}

function apply(template: Template, change: TemplateChange, no: (message: string) => never): void {
  const list = template.sections;
  /** A section by 1-based index that must be of `kind`, or the first of that kind. */
  const sectionOf = <K extends Section["kind"]>(kind: K, ref: number | undefined): { at: number; section: Extract<Section, { kind: K }> } => {
    if (ref === undefined) {
      const at = list.findIndex((section) => section.kind === kind);
      if (at < 0) no(`the template has no ${kind} section; add one with insert_section`);
      return { at, section: list[at] as Extract<Section, { kind: K }> };
    }
    if (ref > list.length) no(`there is no section ${ref}; there are ${list.length}`);
    const found = list[ref - 1]!;
    if (found.kind !== kind) no(`section ${ref} is a ${found.kind} section, not ${kind}`);
    return { at: ref - 1, section: found as Extract<Section, { kind: K }> };
  };
  const put = (at: number, section: unknown) => {
    try {
      list[at] = readSection(section, `section ${at + 1}`);
    } catch (thrown) {
      if (thrown instanceof InputError) no(`the section would not read: ${thrown.message}`);
      throw thrown;
    }
  };
  const position = (n: number, length: number, what: string) => (n > length ? no(`there is no ${what} ${n}; the section has ${length}`) : n - 1);
  const roleOf = (slug: string) => template.roles.find((role) => role.slug === slug) ?? no(`there is no role ${slug}`);
  const lastSigner = (slug: string) => template.roles.filter((role) => role.kind === "signer").length === 1 && no(`${slug} is the last signer; a template needs one`);
  const signatureBlocks = () => list.map((section, at) => ({ section, at })).filter((one): one is { section: Signatures; at: number } => one.section.kind === "signatures");
  /** Every party of a role taken out; a signatures section left with no party goes too. */
  const dropParties = (slug: string) => {
    for (const { section, at } of signatureBlocks().reverse()) {
      const parties = section.parties.filter((party) => party.role !== slug);
      if (parties.length === section.parties.length) continue;
      if (parties.length === 0) list.splice(at, 1);
      else list[at] = { ...section, parties };
    }
  };
  const addParty = (party: Party) => {
    const block = signatureBlocks()[0];
    if (block === undefined) list.push({ kind: "signatures", title: "Signatures", parties: [party] });
    else put(block.at, { ...block.section, parties: [...block.section.parties, party] });
  };

  switch (change.action) {
    case "set_template":
      if (change.name !== undefined) template.name = change.name;
      if (change.note === null) delete template.note;
      else if (change.note !== undefined) template.note = change.note;
      break;
    case "insert_section":
    case "replace_section":
    case "update_section":
    case "remove_section":
    case "move_section":
      applySectionChange(list, change, no);
      break;
    case "add_clause": {
      const { at, section } = sectionOf("terms", change.section);
      const where = change.at === undefined ? section.clauses.length : change.at > section.clauses.length + 1 ? no(`there is no place ${change.at}; the section has ${section.clauses.length} clauses`) : change.at - 1;
      const clauses = [...section.clauses];
      clauses.splice(where, 0, { ...(change.heading === undefined ? {} : { heading: change.heading }), text: change.text });
      put(at, { ...section, clauses });
      break;
    }
    case "update_clause": {
      const { at, section } = sectionOf("terms", change.section);
      const index = position(change.clause, section.clauses.length, "clause");
      const clause = { ...section.clauses[index]! };
      if (change.set.heading === null) delete clause.heading;
      else if (change.set.heading !== undefined) clause.heading = change.set.heading;
      if (change.set.text !== undefined) clause.text = change.set.text;
      put(at, { ...section, clauses: section.clauses.map((one, i) => (i === index ? clause : one)) });
      break;
    }
    case "remove_clause": {
      const { at, section } = sectionOf("terms", change.section);
      const index = position(change.clause, section.clauses.length, "clause");
      if (section.clauses.length === 1) no(`clause ${change.clause} is the section's last clause; remove the section instead`);
      put(at, { ...section, clauses: section.clauses.filter((_, i) => i !== index) });
      break;
    }
    case "move_clause": {
      const { at, section } = sectionOf("terms", change.section);
      const from = position(change.from, section.clauses.length, "clause");
      const to = position(change.to, section.clauses.length, "clause");
      const clauses = [...section.clauses];
      const [moved] = clauses.splice(from, 1);
      clauses.splice(to, 0, moved!);
      put(at, { ...section, clauses });
      break;
    }
    case "add_row":
    case "update_row":
    case "remove_row": {
      if (change.section > list.length) no(`there is no section ${change.section}; there are ${list.length}`);
      const at = change.section - 1;
      const section = list[at]!;
      if (section.kind !== "details" && section.kind !== "table") return no(`section ${change.section} is a ${section.kind} section; rows are edited on details and table sections`);
      const rows: unknown[] = [...section.rows];
      const isRow = (value: unknown) => (section.kind === "details" ? typeof value === "object" && value !== null && !Array.isArray(value) : Array.isArray(value));
      const shape = section.kind === "details" ? "a details row is {label, value}" : `a table row is a list of ${section.columns.length} cells (${section.columns.join(", ")})`;
      if (change.action === "add_row") {
        if (!isRow(change.row)) no(shape);
        const where = change.at === undefined ? rows.length : change.at > rows.length + 1 ? no(`there is no place ${change.at}; the section has ${rows.length} rows`) : change.at - 1;
        rows.splice(where, 0, change.row);
      } else {
        const index = change.row > rows.length ? no(`there is no row ${change.row}; the section has ${rows.length}`) : change.row - 1;
        if (change.action === "remove_row") rows.splice(index, 1);
        else if (section.kind === "details") {
          if (!isRow(change.set)) no(shape);
          rows[index] = { ...section.rows[index]!, ...(change.set as Record<string, unknown>) };
        } else if (Array.isArray(change.set)) rows[index] = change.set;
        else if (typeof change.set === "object" && change.set !== null) {
          // A table row's cells by column name.
          const cells = [...section.rows[index]!];
          for (const [column, cellValue] of Object.entries(change.set)) {
            const col = section.columns.indexOf(column);
            if (col < 0) no(`the table has no column "${column}"; its columns are ${section.columns.join(", ")}`);
            while (cells.length <= col) cells.push("");
            cells[col] = cellValue as string;
          }
          rows[index] = cells;
        } else no(`${shape}, or an object of cells by column name`);
      }
      put(at, { ...section, rows });
      break;
    }
    case "set_pricing": {
      const { at, section } = sectionOf("pricing", change.section);
      const next: Record<string, unknown> = { ...section };
      for (const [key, value] of Object.entries(change.set)) {
        if (value === null) delete next[key];
        else next[key] = value;
      }
      put(at, next);
      break;
    }
    case "add_signer": {
      if (template.roles.some((role) => role.slug === change.slug)) no(`the role ${change.slug} already exists; change it with update_signer`);
      if (change.kind === "cc" && (change.label !== undefined || change.lines !== undefined)) no("a cc role has no signature block, so no label or lines");
      template.roles.push({ slug: change.slug, name: change.name, kind: change.kind, step: change.step });
      if (change.kind === "signer") addParty({ role: change.slug, label: change.label ?? change.name, lines: change.lines ?? [...DEFAULT_LINES] });
      break;
    }
    case "update_signer": {
      const role = roleOf(change.slug);
      const kind = change.set.kind ?? role.kind;
      if (role.kind === "signer" && kind === "cc") lastSigner(change.slug);
      if (kind === "cc" && (change.set.label !== undefined || change.set.lines !== undefined)) no("a cc role has no signature block, so no label or lines");
      Object.assign(role, { ...(change.set.name === undefined ? {} : { name: change.set.name }), kind, ...(change.set.step === undefined ? {} : { step: change.set.step }) });
      if (kind === "cc") {
        dropParties(change.slug);
        break;
      }
      const blocks = signatureBlocks().filter(({ section }) => section.parties.some((party) => party.role === change.slug));
      if (blocks.length === 0) addParty({ role: change.slug, label: change.set.label ?? role.name, lines: change.set.lines ?? [...DEFAULT_LINES] });
      for (const { section, at } of blocks) {
        put(at, { ...section, parties: section.parties.map((party) => (party.role !== change.slug ? party : { ...party, ...(change.set.label === undefined ? {} : { label: change.set.label }), ...(change.set.lines === undefined ? {} : { lines: change.set.lines }) })) });
      }
      break;
    }
    case "remove_signer": {
      const role = roleOf(change.slug);
      if (role.kind === "signer") lastSigner(change.slug);
      template.roles = template.roles.filter((one) => one.slug !== change.slug);
      dropParties(change.slug);
      break;
    }
  }
}

// ------------------------------------------------------------------- the blank template and the outline

/** A minimal template: customer and provider sign; header, title, customer details, pricing, one terms clause, signatures. */
export function blankTemplate(slug: string, name: string): Template {
  return {
    slug, name, note: "Example terms, not legal advice. Have your own lawyer review any template before you send it.",
    roles: [{ slug: "client", name: "Customer", kind: "signer", step: 1 }, { slug: "provider", name: "Provider", kind: "signer", step: 2 }],
    sections: [
      { kind: "header", name: "{{seller_name}}", lines: ["{{seller_address}}"] },
      { kind: "title", text: name },
      { kind: "details", title: "Customer", columns: 2, rows: [{ label: "Customer", value: "{{customer.name}}" }, { label: "Billing address", value: "{{customer.billing_address}}" }] },
      { kind: "pricing", key: "year_1", title: "Pricing", currency: "USD", columns: ["sku", "description", "quantity", "unit_price", "discount", "total"], items: [], show_list_total: true, show_discount_total: true },
      { kind: "terms", title: "Terms", numbered: true, clauses: [{ heading: "Fees", text: "The customer pays the net totals shown above." }] },
      { kind: "signatures", title: "Signatures", parties: [
        { role: "client", label: "{{customer.name}}", lines: [...DEFAULT_LINES] },
        { role: "provider", label: "{{seller_name}}", lines: [...DEFAULT_LINES] },
      ] },
    ],
  };
}

export interface Outline {
  slug: string; name: string; note: string | null; roles: Role[];
  sections: { n: number; kind: Section["kind"]; summary: string }[];
  variables: { name: string; where: string[] }[];
  problems: string[];
}

const words = (value: string, count: number) => {
  const all = value.replace(/\s+/g, " ").trim().split(" ");
  return all.length > count ? `${all.slice(0, count).join(" ")} ...` : all.join(" ");
};

/** One stand-in service, so a services section compiles and the variables in its title and intro are found. */
const OUTLINE_SERVICE = [{ sku: "-", name: "-", description: "-", unit: "-", billing: "-" }];

function summaryOf(section: Section): string {
  switch (section.kind) {
    case "header": return section.reference === undefined ? section.name : `${section.name}; reference: ${section.reference}`;
    case "title": return section.text;
    case "text": return section.title === undefined ? words(section.body, 12) : `${section.title}: ${words(section.body, 12)}`;
    case "details": return `${section.title === undefined ? "" : `${section.title}: `}${section.rows.map((row) => row.label).join(", ")}`;
    case "pricing": {
      const totals = [section.show_list_total ? "list total" : "", section.show_discount_total ? "discount total" : ""].filter(Boolean);
      return `${section.title ?? "Pricing table"} (${section.key}): ${section.columns.join(", ")}; ${totals.length === 0 ? "net total only" : totals.join(", ")}`;
    }
    case "table": return `${section.title ?? "Table"}: ${section.columns.join(", ")}; ${section.rows.length} row${section.rows.length === 1 ? "" : "s"}`;
    case "terms": return `${section.title ?? "Terms"}: ${section.clauses.map((clause, index) => `${index + 1}. ${clause.heading ?? words(clause.text, 6)}`).join("; ")}`;
    case "signatures": return `${section.title ?? "Signatures"}: ${section.parties.map((party) => party.role).join(", ")}`;
    case "page_break": return "page break";
    case "services": return `${section.title ?? "Services"}: one row per product on the quote (${section.columns.join(", ")})`;
  }
}

/** The template at a glance: roles, sections numbered from 1 (the numbers changes use), variables and where, problems. */
export function templateOutline(template: Template): Outline {
  const where = new Map<string, string[]>();
  template.sections.forEach((section, index) => {
    for (const name of variablesIn(compileSections([section], {}, OUTLINE_SERVICE))) where.set(name, [...(where.get(name) ?? []), `section ${index + 1} (${section.kind})`]);
  });
  return {
    slug: template.slug, name: template.name, note: template.note ?? null, roles: template.roles,
    wording_hash: templateWordingHash(template.sections), approved_starter: isApprovedTemplate(DEFAULT_WORDING_POLICY, template),
    sections: template.sections.map((section, index) => ({ n: index + 1, kind: section.kind, summary: summaryOf(section) })),
    variables: [...where.keys()].sort((a, b) => (a < b ? -1 : a > b ? 1 : 0)).map((name) => ({ name, where: where.get(name)! })),
    problems: templateProblems(template),
  };
}
