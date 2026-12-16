/**
 * Record one signing (or a decline) for a document made by document.ts. When every signer role has signed, in step
 * order, writes signed.pdf with a certificate page and seals audit.json.
 *
 *   node scripts/sign.ts --document out/doc --role client --name "Jane Doe" --email jane@example.com \
 *     [--template house.json] [--rules price_rules.csv] [--consent-text consent.txt] [--now 2026-12-01T10:00:00Z] [--decline --reason "..."] --out out/signed
 *
 * --template and --rules matter only for a document made before wording approval existed, from a company's own template:
 * its wording is compared with that template before anyone signs.
 */
import { maybe, need, parseArgs, run } from "./lib/cli.ts";
import { sign } from "./lib/pipeline.ts";

run(() => {
  const args = parseArgs(process.argv.slice(2), ["document", "role", "name", "email", "consent-text", "now", "reason", "template", "rules", "out"], ["decline"]);
  const consentText = maybe(args, "consent-text");
  const now = maybe(args, "now");
  const reason = maybe(args, "reason");
  const template = maybe(args, "template");
  const rules = maybe(args, "rules");
  return sign({
    document: need(args, "document"), role: need(args, "role"), name: need(args, "name"), email: need(args, "email"), out: need(args, "out"),
    ...(consentText === undefined ? {} : { consentText }), ...(now === undefined ? {} : { now }), ...(reason === undefined ? {} : { reason }), ...(template === undefined ? {} : { template }), ...(rules === undefined ? {} : { rules }), decline: args["decline"] === true,
  });
});
