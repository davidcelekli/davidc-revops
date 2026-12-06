/**
 * The document for a priced quote -> document.md, document.html, document.pdf, document.json, document.sha256.
 * Refused (exit 1, listed) while a discount waits for approval or a template variable has no value.
 *
 *   node scripts/document.ts --quote out/quote/priced_quote.json [--template order_form|path.json] --out out/doc
 */
import { maybe, need, parseArgs, run } from "./lib/cli.ts";
import { makeDocument } from "./lib/pipeline.ts";

run(() => {
  const args = parseArgs(process.argv.slice(2), ["quote", "template", "out"]);
  const template = maybe(args, "template");
  return makeDocument({ quote: need(args, "quote"), ...(template === undefined ? {} : { template }), out: need(args, "out") });
});
