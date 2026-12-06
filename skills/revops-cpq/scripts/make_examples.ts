/**
 * The example outputs, deterministically: the catalogue check, and for each sample quote its priced quote, its document
 * (or the refusal), the signed folder and the verification. Fixed dates throughout, so two runs give the same bytes.
 * Files hold no absolute path; index.json lists every output relative to --out.
 *
 *   node scripts/make_examples.ts --out examples/cpq
 */
import { mkdirSync, rmSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { need, parseArgs, run } from "./lib/cli.ts";
import { InputError } from "./lib/check.ts";
import { catalogueCheck, makeDocument, price, SKILL_DIR, sign, verify } from "./lib/pipeline.ts";

const INPUT = join(SKILL_DIR, "examples-input");
const input = (name: string) => join(INPUT, name);

interface Example { name: string; quote: string; changes?: string; signers: { role: string; name: string; email: string; now: string }[] }
const PROVIDER = { role: "provider", name: "Sam Okafor", email: "sam.okafor@example.org" };
export const EXAMPLES: Example[] = [
  { name: "annual", quote: "quote_annual.json", signers: [{ role: "client", name: "Dana Rivers", email: "dana.rivers@example.com", now: "2026-12-02T09:00:00Z" }, { ...PROVIDER, now: "2026-12-03T15:30:00Z" }] },
  { name: "three_year", quote: "quote_three_year.json", changes: "changes_three_year.json", signers: [{ role: "client", name: "Priya Natarajan", email: "priya.n@example.com", now: "2027-01-10T11:00:00Z" }, { ...PROVIDER, now: "2027-01-11T08:45:00Z" }] },
  { name: "over_limit", quote: "quote_over_limit.json", signers: [] },
  { name: "upgrade", quote: "quote_upgrade.json", signers: [{ role: "client", name: "Dana Rivers", email: "dana.rivers@example.com", now: "2027-04-20T14:00:00Z" }, { ...PROVIDER, now: "2027-04-21T10:15:00Z" }] },
];

/** A command's result without the absolute output path it echoes. */
const portable = (result: Record<string, unknown>) => Object.fromEntries(Object.entries(result).filter(([key]) => key !== "out"));
const json = (value: unknown) => `${JSON.stringify(value, null, 2)}\n`;

export function makeExamples(out: string): Record<string, unknown> {
  // Only what this script writes is cleared, never the rest of --out.
  for (const name of ["catalogue", "index.json", ...EXAMPLES.map((one) => one.name)]) rmSync(join(out, name), { recursive: true, force: true });
  mkdirSync(out, { recursive: true });
  const index: Record<string, unknown> = {};
  const check = catalogueCheck({ catalogue: input("products.csv"), rules: input("price_rules.csv"), asOf: "2026-12-01", out: join(out, "catalogue") });
  index["catalogue"] = { folder: "catalogue", findings: check["findings"], files: check["files"] };
  for (const example of EXAMPLES) {
    const base = join(out, example.name);
    const priced = price({ catalogue: input("products.csv"), rules: input("price_rules.csv"), quote: input(example.quote), ...(example.changes === undefined ? {} : { changes: input(example.changes) }), out: join(base, "quote") });
    const entry: Record<string, unknown> = { quote: { folder: `${example.name}/quote`, status: priced["status"], tcv: priced["tcv"], acv: priced["acv"] } };
    try {
      const doc = makeDocument({ quote: join(base, "quote", "priced_quote.json"), out: join(base, "document") });
      entry["document"] = { folder: `${example.name}/document`, pages: doc["pages"], document_sha256: doc["document_sha256"] };
    } catch (thrown) {
      if (!(thrown instanceof InputError)) throw thrown;
      // The refusal exactly as document.ts prints it, kept as the example's output.
      mkdirSync(join(base, "document"), { recursive: true });
      writeFileSync(join(base, "document", "refused.json"), json({ error: thrown.message, ...(thrown.details ?? {}) }));
      entry["document"] = { folder: `${example.name}/document`, refused: true };
      index[example.name] = entry;
      continue;
    }
    let status: unknown = "not signed";
    for (const signer of example.signers) {
      status = sign({ document: join(base, "document"), role: signer.role, name: signer.name, email: signer.email, now: signer.now, out: join(base, "signed") })["status"];
    }
    if (example.signers.length > 0) {
      const checked = verify({ signed: join(base, "signed") });
      // Beside the signed folder, not in it: verify.ts fails a signed folder that holds anything else.
      writeFileSync(join(base, "verify.json"), json(portable(checked)));
      entry["signed"] = { folder: `${example.name}/signed`, status, verified: checked["ok"] };
    }
    index[example.name] = entry;
  }
  writeFileSync(join(out, "index.json"), json(index));
  return { ok: true, out, examples: Object.keys(index) };
}

if (import.meta.main) run(() => makeExamples(need(parseArgs(process.argv.slice(2), ["out"]), "out")));
