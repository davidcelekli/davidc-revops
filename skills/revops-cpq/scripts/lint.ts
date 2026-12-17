/**
 * Quote lint on a rendered document: a document folder (document.md and document.json) or a Markdown file. Exit 1 when
 * a placeholder is left or an essential is missing; urgency and unprovable claims are warnings. Reads, never writes.
 *
 *   node scripts/lint.ts --document out/doc [--template order_form] [--party "Customer Ltd"] [--lint lint.json]
 */
import { existsSync, readFileSync, statSync } from "node:fs";
import { join } from "node:path";
import { maybe, need, parseArgs, run } from "./lib/cli.ts";
import { InputError } from "./lib/check.ts";
import { DEFAULT_LINT, EXAMPLE_TERMS, lintText, readLintConfig, signatureParties } from "./lib/lint.ts";
import { exampleTerms } from "./lib/wording.ts";

run(() => {
  const args = parseArgs(process.argv.slice(2), ["document", "template", "party", "lint"]);
  const target = need(args, "document");
  if (!existsSync(target)) throw new InputError(`${target} does not exist`);
  const folder = statSync(target).isDirectory();
  const markdownPath = folder ? join(target, "document.md") : target;
  if (!existsSync(markdownPath)) throw new InputError(`${target} has no document.md; give a document folder or a Markdown file`);
  const markdown = readFileSync(markdownPath, "utf8");
  let template = maybe(args, "template");
  let examples = false;
  if (folder && existsSync(join(target, "document.json"))) {
    const manifest = JSON.parse(readFileSync(join(target, "document.json"), "utf8")) as { template?: unknown; wording?: { template_hash?: string } };
    if (typeof manifest.template === "string") {
      template ??= manifest.template;
      examples = exampleTerms(manifest.template, manifest.wording?.template_hash);
    }
  }
  const party = maybe(args, "party");
  const config = maybe(args, "lint");
  const parties = party === undefined ? signatureParties(markdown) : [party];
  const result = lintText(markdown, { template: template ?? "order_form", parties, config: config === undefined ? DEFAULT_LINT : readLintConfig(config) });
  return { ok: result.errors.length === 0, template: template ?? "order_form", parties, ...result, warnings: [...(examples ? [EXAMPLE_TERMS] : []), ...result.warnings] };
});
