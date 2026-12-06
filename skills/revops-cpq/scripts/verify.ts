/**
 * Recompute a signed folder's document hashes and audit chain; exit 1 if anything was changed. With --expect-head,
 * also check the chain head against the one kept somewhere else (the only check that catches a full rewrite).
 *
 *   node scripts/verify.ts --signed out/signed [--expect-head <sha256>]
 */
import { maybe, need, parseArgs, run } from "./lib/cli.ts";
import { verify } from "./lib/pipeline.ts";

run(() => {
  const args = parseArgs(process.argv.slice(2), ["signed", "expect-head"]);
  const expectHead = maybe(args, "expect-head");
  return verify({ signed: need(args, "signed"), ...(expectHead === undefined ? {} : { expectHead }) });
});
