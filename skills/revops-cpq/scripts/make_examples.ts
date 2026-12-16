/**
 * The example outputs, deterministically: the catalogue check, and for each sample quote its priced quote, its document
 * (or the refusal), the signed folder and the verification; a template made, edited, shown and previewed
 * (template_edit/); and the catalogue edited with typed changes (catalogue_edit/). Fixed dates throughout, so two runs
 * give the same bytes.
 * Files hold no absolute path; index.json lists every output relative to --out.
 *
 *   node scripts/make_examples.ts --out examples/cpq
 */
import { mkdirSync, rmSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { need, parseArgs, run } from "./lib/cli.ts";
import { InputError } from "./lib/check.ts";
import { catalogueCheck, makeDocument, price, SKILL_DIR, sign, verify } from "./lib/pipeline.ts";
import { editTemplate, newTemplate, previewTemplate, showTemplate } from "./lib/template_jobs.ts";
import { catalogueEdit } from "./lib/catalogue_edit.ts";

const INPUT = join(SKILL_DIR, "examples-input");
const input = (name: string) => join(INPUT, name);

interface Example { name: string; quote: string; catalogue?: string; rules?: string; changes?: string; signers: { role: string; name: string; email: string; now: string }[] }
const PROVIDER = { role: "provider", name: "Sam Okafor", email: "sam.okafor@example.org" };
export const EXAMPLES: Example[] = [
  { name: "annual", quote: "quote_annual.json", signers: [{ role: "client", name: "Dana Rivers", email: "dana.rivers@example.com", now: "2026-12-02T09:00:00Z" }, { ...PROVIDER, now: "2026-12-03T15:30:00Z" }] },
  { name: "three_year", quote: "quote_three_year.json", changes: "changes_three_year.json", signers: [{ role: "client", name: "Priya Natarajan", email: "priya.n@example.com", now: "2027-01-10T11:00:00Z" }, { ...PROVIDER, now: "2027-01-11T08:45:00Z" }] },
  { name: "over_limit", quote: "quote_over_limit.json", signers: [] },
  { name: "upgrade", quote: "quote_upgrade.json", signers: [{ role: "client", name: "Dana Rivers", email: "dana.rivers@example.com", now: "2027-04-20T14:00:00Z" }, { ...PROVIDER, now: "2027-04-21T10:15:00Z" }] },
  { name: "target_total", quote: "quote_target_total.json", signers: [{ role: "client", name: "Dana Rivers", email: "dana.rivers@example.com", now: "2026-12-04T09:30:00Z" }, { ...PROVIDER, now: "2026-12-04T16:00:00Z" }] },
  { name: "ramp", quote: "quote_ramp.json", catalogue: "products_price_books.csv", rules: "price_rules_deal_terms.csv", signers: [{ role: "client", name: "Dana Rivers", email: "dana.rivers@example.com", now: "2026-12-10T10:00:00Z" }, { ...PROVIDER, now: "2026-12-10T15:00:00Z" }] },
];

/** A command's result without the absolute output path it echoes. */
const portable = (result: Record<string, unknown>) => Object.fromEntries(Object.entries(result).filter(([key]) => key !== "out"));
const json = (value: unknown) => `${JSON.stringify(value, null, 2)}\n`;

export function makeExamples(out: string): Record<string, unknown> {
  // Only what this script writes is cleared, never the rest of --out.
  for (const name of ["catalogue", "index.json", ...EXAMPLES.map((one) => one.name), "template_edit", "catalogue_edit"]) rmSync(join(out, name), { recursive: true, force: true });
  mkdirSync(out, { recursive: true });
  const index: Record<string, unknown> = {};
  const check = catalogueCheck({ catalogue: input("products.csv"), rules: input("price_rules.csv"), asOf: "2026-12-01", out: join(out, "catalogue") });
  index["catalogue"] = { folder: "catalogue", findings: check["findings"], files: check["files"] };
  for (const example of EXAMPLES) {
    const base = join(out, example.name);
    const priced = price({ catalogue: input(example.catalogue ?? "products.csv"), rules: input(example.rules ?? "price_rules.csv"), quote: input(example.quote), ...(example.changes === undefined ? {} : { changes: input(example.changes) }), out: join(base, "quote") });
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
  // A template: a copy of the order form, edited with the example changes, shown, and previewed against the annual quote.
  const tdir = join(out, "template_edit");
  mkdirSync(tdir, { recursive: true });
  const made = newTemplate({ from: "order_form", slug: "reseller_order_form", name: "Reseller order form", out: join(tdir, "template.json") });
  const edited = editTemplate({ template: join(tdir, "template.json"), changes: input("template_changes.json"), out: join(tdir, "edited.json") });
  const shown = showTemplate({ template: join(tdir, "edited.json") });
  const preview = previewTemplate({ template: join(tdir, "edited.json"), out: join(tdir, "preview") });
  writeFileSync(join(tdir, "new.json"), json(portable(made)));
  writeFileSync(join(tdir, "edit.json"), json(portable(edited)));
  writeFileSync(join(tdir, "show.json"), json(portable(shown)));
  writeFileSync(join(tdir, "preview.json"), json(portable(preview)));
  index["template_edit"] = { folder: "template_edit", applied: edited["applied"], problems: shown["problems"], preview: { folder: "template_edit/preview", pages: preview["pages"], unfilled: preview["unfilled"] } };
  // The catalogue: the example changes applied, written as CSV, and checked again.
  const cdir = join(out, "catalogue_edit");
  const changed = catalogueEdit({ catalogue: input("products.csv"), rules: input("price_rules.csv"), changes: input("catalogue_changes.json"), asOf: "2026-12-01", out: cdir });
  writeFileSync(join(cdir, "edit.json"), json(portable(changed)));
  index["catalogue_edit"] = { folder: "catalogue_edit", applied: changed["applied"], findings: (changed["hygiene"] as { findings: unknown }).findings, files: changed["files"] };
  writeFileSync(join(out, "index.json"), json(index));
  return { ok: true, out, examples: Object.keys(index) };
}

if (import.meta.main) run(() => makeExamples(need(parseArgs(process.argv.slice(2), ["out"]), "out")));
