/**
 * Catalogue and pricing rule hygiene -> catalogue_report.md, catalogue_check.json.
 *
 *   node scripts/catalogue_check.ts --catalogue products.csv --rules price_rules.csv [--as-of YYYY-MM-DD] --out out/catalogue
 */
import { maybe, need, parseArgs, run } from "./lib/cli.ts";
import { catalogueCheck } from "./lib/pipeline.ts";

run(() => {
  const args = parseArgs(process.argv.slice(2), ["catalogue", "rules", "as-of", "out"]);
  const asOf = maybe(args, "as-of");
  return catalogueCheck({ catalogue: need(args, "catalogue"), rules: need(args, "rules"), ...(asOf === undefined ? {} : { asOf }), out: need(args, "out") });
});
