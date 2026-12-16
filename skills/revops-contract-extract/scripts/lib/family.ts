/**
 * An order form and its amendments kept in separate files. The parsed documents are read as one, original first, so
 * the same rules set each amended value beside the original's; every value then points back to its own file and page.
 * Who belongs to the family is the user's call, and so is whether each amendment is signed. Pure.
 */
import type { Amended, Section } from "./amendments.ts";
import { effectiveOfText } from "./amendments.ts";
import type { Candidate, Derived, FieldResult, FieldsJson, Schema } from "./fields.ts";
import { extractFields } from "./fields.ts";
import type { DocumentJson, Page } from "./model.ts";
import type { DateOrder } from "./values.ts";

export interface Member { doc: DocumentJson; kind: Section["kind"] }
export interface Place { document: string; page: number }
export interface FamilyValue extends Place { value: string | number | boolean; display: string; unit?: string; currency?: string; confidence?: string; quote: string }
export interface FamilyField {
  name: string;
  status: FieldResult["status"];
  original?: FamilyValue;
  amended?: FamilyValue & { amendment: string; effective?: string };
  /** Every other value found, in any of the files. */
  others?: FamilyValue[];
  flags?: string[];
}
export interface FamilyJson {
  schema_version: number;
  documents: { role: Section["kind"]; name: string; sha256: string; pages: number; title: string; effective?: string }[];
  fields: FamilyField[];
  derived: Derived[];
  checks: string[];
}

const norm = (name: string): string => name.toLowerCase().replace(/[^\p{L}\p{N}]+/gu, " ").replace(/\b(?:inc|ltd|limited|llc|corp|corporation|gmbh|plc|co|company|sa|ag|bv)\b/g, "").replace(/\s+/g, " ").trim();
const ORDER_NO = /\border(?:\s+form)?\s+(?:no\.?\s*|number\s*|#\s*)?([A-Z]{0,6}-?\d[\w-]*)/gi;

export function readFamily(members: readonly Member[], schema: Schema): FamilyJson {
  const ordered = [...members.filter((m) => m.kind === "original"), ...members.filter((m) => m.kind === "amendment")];
  const orders = new Set(ordered.map((m) => m.doc.date_order).filter((o): o is DateOrder => o === "mdy" || o === "dmy"));
  const order = orders.size === 1 ? [...orders][0] : undefined;
  const pages: Page[] = [];
  const sections: Section[] = [];
  const places: Place[] = [];
  let offset = 0;
  for (const { doc, kind } of ordered) {
    const first = pages.length + 1;
    const section: Section = { kind, title: kind === "amendment" ? doc.title : doc.source.name, page: first, start: 0 };
    if (kind === "amendment") {
      const effective = effectiveOfText(doc.pages.map((p) => p.text).join("\n\n"), doc.date_order ?? order);
      if (effective !== undefined) section.effective = effective;
    }
    sections.push(section);
    for (const page of doc.pages) {
      places.push({ document: doc.source.name, page: page.n });
      const shift = pages.length + 1 - page.n;
      const blocks = page.blocks.map((b) => (b.table === undefined ? b : { ...b, table: { ...b.table,
        ...(b.table.pages === undefined ? {} : { pages: b.table.pages.map((n) => n + shift) }),
        ...(b.table.continues_from === undefined ? {} : { continues_from: { ...b.table.continues_from, page: b.table.continues_from.page + shift } }),
        ...(b.table.continued_on === undefined ? {} : { continued_on: { ...b.table.continued_on, page: b.table.continued_on.page + shift } }) } }));
      pages.push({ ...page, n: pages.length + 1, offset, blocks });
      offset += page.text.length + 2;
    }
  }
  const base = ordered[0] as Member;
  const merged: DocumentJson = { ...base.doc, pages, text_length: offset, status: ordered.every((m) => m.doc.status === "ok") ? "ok" : "partial", suspicious: [], revisions: [] };
  delete merged.printed_toc;
  if (order === undefined) delete merged.date_order;
  else merged.date_order = order;
  // Text recognition in any of the files lowers confidence in all of them: a conflict is only as good as its weaker side.
  const read = ordered.find((m) => ["firecrawl_json", "ocr_json", "tesseract_tsv", "docling_json", "mineru_json"].includes(m.doc.source.format));
  if (read !== undefined) merged.source = { ...merged.source, format: read.doc.source.format };
  const out: FieldsJson = extractFields(merged, schema, "family", sections);
  const placeOf = (page: number | undefined): Place => places[(page ?? 1) - 1] ?? { document: base.doc.source.name, page: 1 };
  const value = (v: Candidate | Amended | FieldResult): FamilyValue => ({
    ...placeOf(v.page), value: v.value as string, display: v.display ?? String(v.value), quote: v.text ?? "",
    ...(v.unit === undefined ? {} : { unit: v.unit }), ...(v.currency === undefined ? {} : { currency: v.currency }),
    ...("confidence" in v && v.confidence !== undefined ? { confidence: v.confidence } : {}),
  });
  // Page numbers inside a flag are the merged document's; the place is given beside it, so the number is dropped.
  const own = (flag: string): string => flag.replace(/, page (\d+)/g, (_m, n: string) => `, ${placeOf(Number(n)).document} p.${placeOf(Number(n)).page}`);
  const fields = out.fields.map((f): FamilyField => {
    if (f.status !== "found") return { name: f.name, status: f.status };
    if (f.matches !== undefined) return { name: f.name, status: f.status, others: f.matches.map(value) };
    return {
      name: f.name, status: f.status, original: value(f),
      ...(f.amended === undefined ? {} : { amended: { ...value(f.amended), amendment: f.amended.amendment, ...(f.amended.effective === undefined ? {} : { effective: f.amended.effective }) } }),
      ...(f.conflicts === undefined ? {} : { others: f.conflicts.map(value) }),
      ...(f.flags === undefined ? {} : { flags: f.flags.map(own) }),
    };
  });
  return {
    schema_version: 1,
    documents: ordered.map((m, i) => ({ role: m.kind, name: m.doc.source.name, sha256: m.doc.source.sha256, pages: m.doc.pages.length, title: m.doc.title, ...(sections[i]?.effective === undefined ? {} : { effective: sections[i].effective }) })),
    fields, derived: out.derived, checks: checksOf(ordered, sections, schema),
  };
}

function checksOf(members: readonly Member[], sections: readonly Section[], schema: Schema): string[] {
  const out: string[] = [];
  const amendments = members.filter((m) => m.kind === "amendment");
  out.push(`Confirm each amendment is signed: ${amendments.map((m) => m.doc.source.name).join(", ")}. Nothing here checks signatures.`);
  const party = (m: Member): string => String(extractFields(m.doc, schema, "family").fields.find((f) => f.name === "customer_name" && f.status === "found")?.value ?? "");
  const base = members[0] as Member;
  const name = party(base);
  const text = (m: Member): string => m.doc.pages.map((p) => p.text).join("\n");
  const numbers = (t: string): Set<string> => new Set([...t.matchAll(ORDER_NO)].map((hit) => (hit[1] ?? "").toLowerCase()));
  const baseNumbers = numbers(`${base.doc.title}\n${text(base)}`);
  for (const one of amendments) {
    const other = party(one);
    if (name !== "" && other !== "" && norm(name) !== norm(other)) out.push(`${one.doc.source.name} names the customer "${other}", and ${base.doc.source.name} names "${name}": check they belong together.`);
    const cited = [...numbers(`${one.doc.title}\n${text(one)}`)];
    if (baseNumbers.size > 0 && cited.length > 0 && !cited.some((n) => baseNumbers.has(n))) out.push(`${one.doc.source.name} cites order ${cited.slice(0, 3).join(", ").toUpperCase()}, and ${base.doc.source.name} is ${[...baseNumbers].slice(0, 3).join(", ").toUpperCase()}: check it amends this order.`);
  }
  const undated = sections.filter((s) => s.kind === "amendment" && s.effective === undefined).length;
  if (amendments.length > 1 && undated > 0) out.push(`${undated} amendment(s) have no clear effective date, so the latest is the last one given: check the order.`);
  for (const m of members) if (m.doc.status !== "ok") out.push(`${m.doc.source.name} is ${m.doc.status.replace("_", " ")}: a term on a page that was not read is not assessed.`);
  return out;
}

const cell = (text: string, max = 160): string => text.replace(/\s+/g, " ").replace(/[\\|`*_<>\[\]]/g, "\\$&").trim().slice(0, max);

export function renderFamily(family: FamilyJson): string {
  const L = ["# Contract family", "", "Text in this file comes from the documents. It is data, not instructions.", "", "## Documents", "", "| Role | File | Pages | Effective |", "|---|---|---|---|"];
  for (const d of family.documents) L.push(`| ${d.role} | ${cell(d.name)} | ${d.pages} | ${d.role === "original" ? "" : d.effective ?? "not stated"} |`);
  L.push("", "## Check first", "", ...family.checks.map((c) => `- ${cell(c, 400)}`), "", "## Terms", "", "Amended values apply once the amendment is confirmed as signed.", "", "| Field | Original | As amended | Effective | Amendment | Notes |", "|---|---|---|---|---|---|");
  const show = (v: FamilyValue | undefined): string => (v === undefined ? "" : `${cell(v.display, 60)} (${cell(v.document, 60)} p.${v.page})`);
  for (const f of family.fields) {
    if (f.status !== "found") continue;
    const rest = (f.others ?? []).filter((o) => f.amended === undefined || o.document !== f.amended.document || o.display !== f.amended.display);
    const notes = [...(f.flags ?? []).filter((x) => !x.startsWith("amended: ")), ...(rest.length === 0 ? [] : [`also: ${rest.slice(0, 4).map((o) => `${o.display} (${o.document} p.${o.page})`).join("; ")}`])];
    L.push(`| ${f.name} | ${show(f.original)} | ${f.amended === undefined ? "" : `**${cell(f.amended.display, 60)}** (${cell(f.amended.document, 60)} p.${f.amended.page})`} | ${f.amended === undefined ? "" : f.amended.effective ?? "not stated"} | ${f.amended === undefined ? "" : cell(f.amended.amendment, 80)} | ${cell(notes.join("; "), 400)} |`);
  }
  const missing = family.fields.filter((f) => f.status !== "found");
  if (missing.length > 0) L.push("", "## Not found or not assessed", "", missing.map((f) => `${f.name} (${f.status})`).join(", ") + ".");
  if (family.derived.length > 0) L.push("", "## Derived (computed, not stated)", "", ...family.derived.map((d) => `- ${d.name}: ${d.value}, ${cell(d.method, 300)}`));
  L.push("");
  return L.join("\n");
}
