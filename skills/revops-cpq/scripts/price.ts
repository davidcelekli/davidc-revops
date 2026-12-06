/**
 * Price a quote: catalogue + pricing rules + quote (+ changes) -> priced_quote.json, quote_report.md, quote.json.
 *
 *   node scripts/price.ts --catalogue products.csv --rules price_rules.csv --quote quote.json [--changes changes.json] --out out/quote
 */
import { maybe, need, parseArgs, run } from "./lib/cli.ts";
import { price } from "./lib/pipeline.ts";

run(() => {
  const args = parseArgs(process.argv.slice(2), ["catalogue", "rules", "quote", "changes", "out"]);
  const changes = maybe(args, "changes");
  return price({ catalogue: need(args, "catalogue"), rules: need(args, "rules"), quote: need(args, "quote"), ...(changes === undefined ? {} : { changes }), out: need(args, "out") });
});
