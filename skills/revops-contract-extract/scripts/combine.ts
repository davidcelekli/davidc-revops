/**
 * combine.ts --original <parse out dir> --amendment <parse out dir> [--amendment <dir> ...] --out <dir> [--schema fields.json]
 * Sets the terms of separately filed amendments beside the original's: family.json and family_report.md. Give the
 * amendments oldest first; effective dates decide when every one that states a term has one. Reads the parsed folders
 * and never writes to them. It does not check signatures.
 */
import { mkdirSync, realpathSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { emit, parseFlags, requireString, runCli, UsageError } from "./lib/cli.ts";
import { readFamily, renderFamily } from "./lib/family.ts";
import type { Member } from "./lib/family.ts";
import { defaultSchemaUrl, loadSchema, mergeSchemas } from "./lib/fields.ts";
import type { DocumentJson } from "./lib/model.ts";
import { readJson } from "./lib/pipeline.ts";

const USAGE = "node scripts/combine.ts --original <out dir> --amendment <out dir> [--amendment <out dir> ...] --out <dir> [--schema fields.json]";

runCli(async () => {
  const argv = process.argv.slice(2);
  // --amendment may be given more than once; the rest go through the strict reader.
  const amendments: string[] = [];
  const rest: string[] = [];
  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i] as string;
    if (arg !== "--amendment" && !arg.startsWith("--amendment=")) rest.push(arg);
    else {
      const value = arg === "--amendment" ? argv[(i += 1)] : arg.slice("--amendment=".length);
      if (value === undefined || value === "" || value.startsWith("--")) throw new UsageError(`--amendment needs a value; usage: ${USAGE}`);
      amendments.push(value);
    }
  }
  const flags = parseFlags(rest, { original: "string", out: "string", schema: "string" }, USAGE);
  const original = requireString(flags, "original", USAGE);
  const out = requireString(flags, "out", USAGE);
  if (amendments.length === 0) throw new UsageError(`give at least one --amendment; usage: ${USAGE}`);
  if (amendments.length > 50) throw new UsageError("more than 50 amendments");
  const read = (dir: string, kind: Member["kind"]): Member => {
    const doc = readJson<DocumentJson>(join(dir, "document.json"), "document.json");
    if (!Array.isArray(doc.pages)) throw new Error("document.json has no pages: run parse.ts again");
    return { doc, kind };
  };
  const members = [read(original, "original"), ...amendments.map((dir) => read(dir, "amendment"))];
  const twice = members.find((m, i) => members.findIndex((o) => o.doc.source.sha256 === m.doc.source.sha256) !== i);
  if (twice !== undefined) throw new UsageError(`${twice.doc.source.name} is given twice`);
  const base = loadSchema(defaultSchemaUrl());
  const family = readFamily(members, typeof flags["schema"] === "string" ? mergeSchemas(base, loadSchema(flags["schema"])) : base);
  mkdirSync(out, { recursive: true });
  if ([original, ...amendments].some((dir) => realpathSync(dir) === realpathSync(out))) throw new UsageError("--out is one of the parsed folders; give another folder");
  writeFileSync(join(out, "family.json"), `${JSON.stringify(family, null, 1)}\n`);
  writeFileSync(join(out, "family_report.md"), renderFamily(family));
  emit({
    documents: family.documents.map((d) => ({ role: d.role, name: d.name, ...(d.effective === undefined ? {} : { effective: d.effective }) })),
    changed: family.fields.filter((f) => f.amended !== undefined).map((f) => ({ name: f.name, original: f.original?.display, amended: f.amended?.display, document: f.amended?.document, page: f.amended?.page, effective: f.amended?.effective ?? null })),
    unclear: family.fields.filter((f) => (f.flags ?? []).some((x) => x.startsWith("amendment_unclear"))).map((f) => ({ name: f.name, why: f.flags?.find((x) => x.startsWith("amendment_unclear")) })),
    derived: family.derived, checks: family.checks, out, files: ["family.json", "family_report.md"],
  });
});
