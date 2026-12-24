/**
 * Catalogue and pricing rule hygiene -> catalogue_report.md, catalogue_check.json.
 *
 *   node scripts/catalogue_check.ts --catalogue products.csv --rules price_rules.csv [--as-of YYYY-MM-DD] [--profile profile.json] --out out/catalogue
 *
 * --profile takes the audit's profile.json: catalogue_report.md then opens with "For a company like this" (the wiki's
 * lines for the company's segments and the closest worked case), also written to profile_tailoring.json.
 */
import { maybe, need, parseArgs, run } from "./lib/cli.ts";
import { catalogueCheck } from "./lib/pipeline.ts";
import { apply, loadProfile, OUT_FILE } from "./lib/profile.ts";

run(() => {
  const args = parseArgs(process.argv.slice(2), ["catalogue", "rules", "as-of", "profile", "out"]);
  const asOf = maybe(args, "as-of");
  const profilePath = maybe(args, "profile");
  const profile = profilePath === undefined ? undefined : loadProfile(profilePath); // checked before any work
  const out = need(args, "out");
  const result = catalogueCheck({ catalogue: need(args, "catalogue"), rules: need(args, "rules"), ...(asOf === undefined ? {} : { asOf }), out });
  if (profile === undefined) return result;
  if (apply(profile, out, "catalogue_report.md") === null) return result; // the profile names no segment
  return { ...result, files: [...(result["files"] as string[]), OUT_FILE] };
});
