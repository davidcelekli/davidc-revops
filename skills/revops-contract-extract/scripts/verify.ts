/**
 * verify.ts --doc <out dir> --claims claims.json
 * For each claim (value, page, quote), checks the quote is on that page (whitespace, case, quote and dash
 * variants ignored), the value is in the quote, and the page's sentence states the claimed field. Writes verification.json next to the document.
 */
import { readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { emit, parseFlags, requireString, runCli } from "./lib/cli.ts";
import type { FieldsJson, Schema } from "./lib/fields.ts";
import { defaultSchemaUrl, loadSchema, validateSchema } from "./lib/fields.ts";
import type { DocumentJson } from "./lib/model.ts";
import { readJson } from "./lib/pipeline.ts";
import { validateClaims, verifyClaims } from "./lib/verify_claims.ts";

const USAGE = "node scripts/verify.ts --doc <out dir> --claims claims.json";

runCli(async () => {
  const flags = parseFlags(process.argv.slice(2), { doc: "string", claims: "string" }, USAGE);
  const dir = requireString(flags, "doc", USAGE);
  const claimsPath = requireString(flags, "claims", USAGE);
  const doc = readJson<DocumentJson>(join(dir, "document.json"), "document.json");
  let raw: unknown;
  try {
    raw = JSON.parse(readFileSync(claimsPath, "utf8"));
  } catch (error) {
    throw new Error(`could not read the claims file: ${(error as Error).message.split("\n")[0]}`);
  }
  const claims = validateClaims(raw);
  let schema: Schema;
  try {
    schema = validateSchema((JSON.parse(readFileSync(join(dir, "fields.json"), "utf8")) as FieldsJson).schema, "fields.json schema");
  } catch {
    schema = loadSchema(defaultSchemaUrl());
  }
  const results = verifyClaims(doc, claims, schema);
  const passed = results.filter((r) => r.pass).length;
  const report = { document: doc.source.name, claims: results.length, passed, failed: results.length - passed, not_confirmed: results.filter((r) => r.result === "value_found_field_not_confirmed").length, all_pass: passed === results.length, results };
  writeFileSync(join(dir, "verification.json"), `${JSON.stringify(report, null, 1)}\n`);
  emit({ ...report, file: "verification.json", rule: "Report only values whose claim passed. A pass proves the words and the value on that page, not that no other clause changes them. For value_found_field_not_confirmed, read the sentence." });
});
