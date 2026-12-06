/**
 * Record one signing (or a decline) for a document made by document.ts. When every signer role has signed, in step
 * order, writes signed.pdf with a certificate page and seals audit.json.
 *
 *   node scripts/sign.ts --document out/doc --role client --name "Jane Doe" --email jane@example.com \
 *     [--consent-text consent.txt] [--now 2026-12-01T10:00:00Z] [--decline --reason "..."] --out out/signed
 */
import { maybe, need, parseArgs, run } from "./lib/cli.ts";
import { sign } from "./lib/pipeline.ts";

run(() => {
  const args = parseArgs(process.argv.slice(2), ["document", "role", "name", "email", "consent-text", "now", "reason", "out"], ["decline"]);
  const consentText = maybe(args, "consent-text");
  const now = maybe(args, "now");
  const reason = maybe(args, "reason");
  return sign({
    document: need(args, "document"), role: need(args, "role"), name: need(args, "name"), email: need(args, "email"), out: need(args, "out"),
    ...(consentText === undefined ? {} : { consentText }), ...(now === undefined ? {} : { now }), ...(reason === undefined ? {} : { reason }), decline: args["decline"] === true,
  });
});
