/**
 * The document for a priced quote -> document.md, document.html, document.pdf, document.json, document.sha256.
 * Refused (exit 1, listed) while a discount waits for approval, a template variable has no value, or quote lint finds
 * a placeholder or a missing essential.
 *
 *   node scripts/document.ts --quote out/quote/priced_quote.json [--template order_form|path.json] [--lint lint.json] [--policy policy.json] --out out/doc
 */
import { maybe, need, parseArgs, run } from "./lib/cli.ts";
import { makeDocument } from "./lib/pipeline.ts";

run(() => {
  const args = parseArgs(process.argv.slice(2), ["quote", "template", "lint", "policy", "out"]);
  const template = maybe(args, "template");
  const lint = maybe(args, "lint");
  const policy = maybe(args, "policy");
  return makeDocument({ quote: need(args, "quote"), ...(template === undefined ? {} : { template }), ...(lint === undefined ? {} : { lint }), ...(policy === undefined ? {} : { policy }), out: need(args, "out") });
});
