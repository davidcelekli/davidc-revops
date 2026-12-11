/**
 * make_examples.ts --out <dir> [--inputs-only]
 * Writes the sample documents (PDF, Markdown, HTML), their ground truth and a sample claims file to <dir>/input,
 * then parses each readable one into <dir>/<name>/. Deterministic: the same files on every run.
 * With --inputs-only the samples go straight into <dir> (this is how examples-input/ is made).
 */
import { mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { emit, parseFlags, requireString, runCli } from "./lib/cli.ts";
import { defaultSchemaUrl, loadSchema } from "./lib/fields.ts";
import { FIXTURES, ORDER_FORM_HTML, ORDER_FORM_MD, SAMPLE_CLAIMS } from "./lib/fixtures.ts";
import { buildAll, DEFAULT_LIMITS, InputError, parseFile, writeOutputs } from "./lib/pipeline.ts";

const USAGE = "node scripts/make_examples.ts --out <dir> [--inputs-only]";


runCli(async () => {
  const flags = parseFlags(process.argv.slice(2), { out: "string", "inputs-only": "boolean" }, USAGE);
  const out = requireString(flags, "out", USAGE);
  const inputDir = flags["inputs-only"] === true ? out : join(out, "input");
  mkdirSync(inputDir, { recursive: true });
  const truth: Record<string, unknown> = {};
  for (const fixture of FIXTURES) {
    writeFileSync(join(inputDir, fixture.file), fixture.build());
    truth[fixture.file] = fixture.truth;
  }
  writeFileSync(join(inputDir, "order_form.md"), ORDER_FORM_MD);
  writeFileSync(join(inputDir, "order_form.html"), ORDER_FORM_HTML);
  writeFileSync(join(inputDir, "ground_truth.json"), `${JSON.stringify(truth, null, 2)}\n`);
  writeFileSync(join(inputDir, "order_form_claims.json"), `${JSON.stringify(SAMPLE_CLAIMS, null, 2)}\n`);
  const written = [...FIXTURES.map((f) => f.file), "order_form.md", "order_form.html", "ground_truth.json", "order_form_claims.json"];
  if (flags["inputs-only"] === true) {
    emit({ out, inputs: written });
    return;
  }
  const schema = loadSchema(defaultSchemaUrl());
  const results: Record<string, unknown> = {};
  for (const file of [...FIXTURES.map((f) => f.file), "order_form.md", "order_form.html"]) {
    const name = file.replace(/\./g, "_");
    try {
      const doc = await parseFile(join(inputDir, file), DEFAULT_LIMITS);
      writeOutputs(join(out, name), doc, buildAll(doc, schema, "templates/fields.json"));
      results[file] = { status: doc.status, out: name };
    } catch (error) {
      results[file] = { error: (error as Error).message, kind: error instanceof InputError ? error.kind : "failed" };
    }
  }
  emit({ out, inputs: written.map((f) => `input/${f}`), results });
});
