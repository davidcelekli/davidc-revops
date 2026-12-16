/**
 * extract.ts --doc <out dir> [--schema my_fields.json] [--replace-schema] [--date-order mdy|dmy]
 * Re-runs field extraction on a parsed document (document.json) and rewrites fields.json and report.md.
 * --date-order settles dates like 03/04/2026 and is saved in document.json so verify.ts reads them the same way.
 * Custom fields are added to templates/fields.json; with --replace-schema only the custom file is used.
 */
import { writeFileSync } from "node:fs";
import { join } from "node:path";
import { emit, parseFlags, requireString, runCli, UsageError } from "./lib/cli.ts";
import { defaultSchemaUrl, extractFields, loadSchema, mergeSchemas } from "./lib/fields.ts";
import type { DocumentJson, TreeJson } from "./lib/model.ts";
import { readChunks, readJson } from "./lib/pipeline.ts";
import { renderReport } from "./lib/report.ts";

const USAGE = "node scripts/extract.ts --doc <out dir> [--schema fields.json] [--replace-schema] [--date-order mdy|dmy]";

runCli(async () => {
  const flags = parseFlags(process.argv.slice(2), { doc: "string", schema: "string", "replace-schema": "boolean", "date-order": "string" }, USAGE);
  const dir = requireString(flags, "doc", USAGE);
  const custom = typeof flags["schema"] === "string" ? loadSchema(flags["schema"]) : null;
  if (flags["replace-schema"] === true && custom === null) throw new Error("--replace-schema needs --schema");
  const schema = custom === null ? loadSchema(defaultSchemaUrl()) : flags["replace-schema"] === true ? custom : mergeSchemas(loadSchema(defaultSchemaUrl()), custom);
  const source = custom === null ? "templates/fields.json" : flags["replace-schema"] === true ? "custom" : "templates/fields.json + custom";
  const doc = readJson<DocumentJson>(join(dir, "document.json"), "document.json");
  if (!Array.isArray(doc.pages)) throw new Error("document.json has no pages: run parse.ts again");
  const order = flags["date-order"];
  if (order !== undefined) {
    if (order !== "mdy" && order !== "dmy") throw new UsageError(`--date-order must be mdy or dmy\n${USAGE}`);
    doc.date_order = order;
    writeFileSync(join(dir, "document.json"), `${JSON.stringify(doc, null, 1)}\n`);
  }
  const tree = readJson<TreeJson>(join(dir, "tree.json"), "tree.json");
  const chunks = readChunks(join(dir, "chunks.jsonl"));
  const fields = extractFields(doc, schema, source);
  writeFileSync(join(dir, "fields.json"), `${JSON.stringify(fields, null, 1)}\n`);
  writeFileSync(join(dir, "report.md"), renderReport(doc, tree, chunks, fields));
  emit({
    schema_source: source,
    summary: fields.summary,
    fields: fields.fields.map((f) => (f.status === "found" ? { name: f.name, value: f.value, display: f.display, page: f.page ?? f.matches?.[0]?.page, text: f.text ?? f.matches?.[0]?.text, confidence: f.confidence ?? "pattern", rule: f.rule ?? f.matches?.[0]?.rule, ...(f.flags !== undefined ? { flags: f.flags } : {}), ...(f.amended !== undefined ? { amended: f.amended } : {}), conflicts: f.conflicts?.length ?? 0 } : { name: f.name, status: f.status, note: f.note })),
    ...(fields.price_schedules === undefined ? {} : { price_schedules: fields.price_schedules }),
    terms: { known: fields.terms.known.map(({ term, affects, page, figures, text }) => ({ term, affects, page, figures, text: text.slice(0, 240) })), unclassified: fields.terms.unclassified.map(({ may_affect, why, page, text }) => ({ may_affect, why, page, text: text.slice(0, 240) })), other: fields.terms.other.length, accounting: fields.terms.accounting },
    derived: fields.derived,
    ...(fields.derived_skipped.length > 0 ? { derived_skipped: fields.derived_skipped } : {}),
    files: ["fields.json", "report.md"],
  });
});
