/**
 * Products, pricing rules and discount limits changed with typed changes -> products.csv, price_rules.csv, and the
 * hygiene check on the result (catalogue_report.md, catalogue_check.json). All or nothing.
 *
 *   node scripts/catalogue_edit.ts --catalogue products.csv --rules price_rules.csv --changes changes.json [--as-of YYYY-MM-DD] --out out/catalogue [--force]
 */
import { maybe, need, parseArgs, run } from "./lib/cli.ts";
import { catalogueEdit } from "./lib/catalogue_edit.ts";

run(() => {
  const args = parseArgs(process.argv.slice(2), ["catalogue", "rules", "changes", "as-of", "out"], ["force"]);
  const asOf = maybe(args, "as-of");
  return catalogueEdit({ catalogue: need(args, "catalogue"), rules: need(args, "rules"), changes: need(args, "changes"), out: need(args, "out"), ...(asOf === undefined ? {} : { asOf }), force: args["force"] === true });
});
