/**
 * parse.ts --in <file.pdf|.docx|.txt|.md|.html> --out <dir> [--schema fields.json] [--chunk-tokens 400]
 *          [--max-bytes 52428800] [--max-pages 500] [--page-timeout-ms 20000] [--max-unzipped-bytes 104857600]
 *          [--no-bold] [--date-order mdy|dmy]
 * Writes document.json, tree.json, chunks.jsonl, index.json, fields.json, report.md, reading_order.md. Known output
 * files (and verification.json) are deleted first, so a failed run leaves none from an earlier document.
 */
import { emit, parseFlags, requireString, runCli, UsageError } from "./lib/cli.ts";
import { defaultSchemaUrl, loadSchema, mergeSchemas } from "./lib/fields.ts";
import { buildAll, DEFAULT_LIMITS, parseFile, prepareOutDir, writeOutputs } from "./lib/pipeline.ts";

const USAGE = "node scripts/parse.ts --in <file> --out <dir> [--schema fields.json] [--chunk-tokens 400] [--max-bytes N] [--max-pages N] [--page-timeout-ms N] [--max-unzipped-bytes N] [--no-bold] [--date-order mdy|dmy]";

runCli(async () => {
  const started = Date.now();
  const flags = parseFlags(process.argv.slice(2), { in: "string", out: "string", schema: "string", "chunk-tokens": "number", "max-bytes": "number", "max-pages": "number", "page-timeout-ms": "number", "max-unzipped-bytes": "number", "no-bold": "boolean", "date-order": "string" }, USAGE);
  const input = requireString(flags, "in", USAGE);
  const out = requireString(flags, "out", USAGE);
  const dateOrder = flags["date-order"];
  if (dateOrder !== undefined && dateOrder !== "mdy" && dateOrder !== "dmy") throw new UsageError(`--date-order must be mdy or dmy\n${USAGE}`);
  prepareOutDir(out, input);
  const base = loadSchema(defaultSchemaUrl());
  const schema = typeof flags["schema"] === "string" ? mergeSchemas(base, loadSchema(flags["schema"])) : base;
  const doc = await parseFile(input, {
    maxBytes: (flags["max-bytes"] as number | undefined) ?? DEFAULT_LIMITS.maxBytes,
    maxPages: Math.floor((flags["max-pages"] as number | undefined) ?? DEFAULT_LIMITS.maxPages),
    pageTimeoutMs: (flags["page-timeout-ms"] as number | undefined) ?? DEFAULT_LIMITS.pageTimeoutMs,
    maxHeapMb: DEFAULT_LIMITS.maxHeapMb,
    boldDetection: flags["no-bold"] !== true,
    ...(typeof flags["max-unzipped-bytes"] === "number" ? { maxUnzippedBytes: flags["max-unzipped-bytes"] } : {}),
    ...(dateOrder === "mdy" || dateOrder === "dmy" ? { dateOrder } : {}),
  });
  const built = buildAll(doc, schema, typeof flags["schema"] === "string" ? "templates/fields.json + custom" : "templates/fields.json", Math.floor((flags["chunk-tokens"] as number | undefined) ?? 400));
  const files = writeOutputs(out, doc, built);
  emit({
    status: doc.status,
    ...(doc.not_assessed_reason !== undefined ? { not_assessed: doc.not_assessed_reason } : {}),
    title: doc.title,
    format: doc.source.format,
    pages: doc.pages.length,
    pages_not_assessed: doc.pages.filter((p) => p.status !== "ok").map((p) => ({ page: p.n, reason: p.reason })),
    tree_source: built.tree.source,
    chunks: built.chunks.length,
    fields: Object.fromEntries(
      built.fields.fields.map((f) => [
        f.name,
        f.status === "found"
          ? {
              value: f.value,
              ...(f.unit !== undefined ? { unit: f.unit } : {}),
              page: f.page ?? f.matches?.[0]?.page,
              confidence: f.confidence ?? "pattern",
              ...(f.flags !== undefined ? { flags: f.flags } : {}),
              ...(f.amended !== undefined ? { amended: { value: f.amended.value, ...(f.amended.unit !== undefined ? { unit: f.amended.unit } : {}), page: f.amended.page, amendment: f.amended.amendment, effective: f.amended.effective ?? null } } : {}),
              ...(f.conflicts !== undefined ? { conflicts: f.conflicts.map((c) => ({ value: c.value, page: c.page, confidence: c.confidence, ...(c.flags !== undefined ? { flags: c.flags } : {}) })) } : {}),
            }
          : f.status,
      ]),
    ),
    fields_weak: built.fields.summary.weak,
    fields_with_conflicts: built.fields.summary.with_conflicts,
    ...(built.fields.price_schedules === undefined ? {} : { price_schedules: built.fields.price_schedules.map((s) => ({ kind: s.kind, page: s.page, rows: s.rows.map(({ label, item, quantity, unit_price, rate_percent, amount, currency }) => ({ label, item, quantity, unit_price, rate_percent, amount, currency })), check: s.check, flags: s.flags })) }),
    terms: { known: built.fields.terms.known.map(({ term, affects, page, figures, text }) => ({ term, affects, page, figures, text: text.slice(0, 240) })), unclassified: built.fields.terms.unclassified.map(({ may_affect, why, page, text }) => ({ may_affect, why, page, text: text.slice(0, 240) })), other: built.fields.terms.other.length, accounting: built.fields.terms.accounting },
    derived: built.fields.derived,
    ...(built.fields.derived_skipped.length > 0 ? { derived_skipped: built.fields.derived_skipped } : {}),
    suspicious_lines: doc.suspicious.length,
    ...(doc.pages_approximate === true ? { pages_approximate: true } : {}),
    ...(doc.revisions !== undefined ? { revisions: doc.revisions.length, struck_values: built.fields.deleted_values.map((d) => ({ field: d.field, value: d.value, page: d.page })) } : {}),
    ...(doc.printed_toc !== undefined ? { printed_toc: { pages: doc.printed_toc.toc_pages, offset: doc.printed_toc.offset } } : {}),
    out,
    files,
    ms: Date.now() - started,
  });
});
