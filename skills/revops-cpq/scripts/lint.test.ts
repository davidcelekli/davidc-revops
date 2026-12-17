import { test } from "node:test";
import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { DEFAULT_LINT, lintText, readLintConfig } from "./lib/lint.ts";
import { makeDocument, price } from "./lib/pipeline.ts";
import { specialTermId } from "./lib/engine.ts";
import { cli, priceLegal, readyQuote, SAMPLES, scratch, writeJson, writeText } from "./test_helpers.ts";

/** Quote lint over the rendered document: placeholders and missing essentials fail closed; urgency and unprovable claims warn. */

const ESSENTIALS = [
  "| **Customer** | Harbor Lane Analytics |",
  "| **Start date** | 2027-01-01 | **Subscription term** | 12 months |",
  "| **Payment terms** | Net 30 |",
  "|  | **Net total** | **$43,200.00** |",
].join("\n");
const lint = (text: string, slug = "order_form", parties = ["Harbor Lane Analytics"]) => lintText(text, { template: slug, parties, config: DEFAULT_LINT });

test("a complete order form text passes with no errors and no warnings", () => {
  assert.deepEqual(lint(ESSENTIALS), { errors: [], warnings: [], required_checked: true });
});

test("unresolved placeholders fail, escaped or not; signature fields and #12 do not", () => {
  for (const placeholder of ["[fill: the start date]", "\\[fill: x\\]", "{{customer.name}}", "TODO", "price TBD"]) {
    const result = lint(`${ESSENTIALS}\n\nNote: ${placeholder}`);
    assert.equal(result.errors.length, 1, placeholder);
    assert.match(result.errors[0]!, /^line 6: unresolved placeholder/, placeholder);
  }
  // Braces a value holds are escaped in the Markdown and shown as typed: data, so a warning, not a refusal.
  const literal = lint(`${ESSENTIALS}\n\nNote: \\{\\{later\\}\\}`);
  assert.deepEqual([literal.errors, literal.warnings.length], [[], 1]);
  assert.deepEqual(lint(`${ESSENTIALS}\n\nNote: todo list`).errors, []);
  assert.deepEqual(lint(`${ESSENTIALS}\n\n| Signature | [[signature:client]] |\n| Date | [[date:client]] |\n\nOrder #12 of the batch.`).errors, []);
});

test("each missing essential fails closed with what is missing", () => {
  const without = (needle: RegExp) => ESSENTIALS.split("\n").filter((line) => !needle.test(line)).join("\n");
  assert.match(lint(without(/Net total/)).errors.join(";"), /no price total/);
  // Any currency's amount counts: no minor unit (JPY) or three decimals (KWD).
  for (const amount of ["**¥31,200**", "**31,200.000 KWD**"]) assert.deepEqual(lint(ESSENTIALS.replace("**$43,200.00**", amount)).errors, [], amount);
  assert.match(lint(`${without(/Net total/)}\n| SKU | Item | Total |`).errors.join(";"), /no price total/);
  assert.match(lint(without(/Start date/)).errors.join(";"), /no start date or term/);
  assert.match(lint(without(/Payment terms/)).errors.join(";"), /no payment terms/);
  assert.match(lint(ESSENTIALS.replace("| **Payment terms** | Net 30 |", "| **Payment terms** |  |")).errors.join(";"), /no payment terms/);
  assert.match(lint(ESSENTIALS, "order_form", ["Someone Else"]).errors.join(";"), /names no party/);
  assert.match(lint(ESSENTIALS, "order_form", []).errors.join(";"), /names no party/);
});

test("essentials are required only for the templates the config lists; placeholders and claims are checked everywhere", () => {
  const dpa = lint("Data processing terms. Guaranteed uptime. {{x}}", "dpa");
  assert.equal(dpa.required_checked, false);
  assert.equal(dpa.errors.length, 1);
  assert.equal(dpa.warnings.length, 1);
  assert.match(dpa.errors[0]!, /"\{\{x\}\}"/);
  assert.equal(lint(ESSENTIALS.replace("Net 30", ""), "reseller_order_form").required_checked, true);
});

test("urgency and unprovable claims warn, case-insensitive, from a configurable list", () => {
  const result = lint(`${ESSENTIALS}\n\nAct now: this is your LAST CHANCE for the #1 platform, guaranteed.`);
  assert.deepEqual(result.errors, []);
  // One warning per phrase found, in the config's order.
  assert.deepEqual(result.warnings.map((one) => /"([^"]+)"/.exec(one)![1]), ["act now", "last chance", "guaranteed", "#1"]);
  const custom = lintText(`${ESSENTIALS}\n\nAct now. Industry leading.`, { template: "order_form", parties: ["Harbor Lane Analytics"], config: { ...DEFAULT_LINT, claims: ["industry leading"] } });
  assert.deepEqual(custom.warnings.map((one) => /"([^"]+)"/.exec(one)![1]), ["industry leading"]);
});

test("the lint config file is read and checked", () => {
  const dir = scratch();
  const config = readLintConfig(writeJson(dir, "lint.json", { claims: ["best price ever"], require: ["price_total"], require_for: ["order_form", "amendment"] }));
  assert.deepEqual(config, { claims: ["best price ever"], require: ["price_total"], require_for: ["order_form", "amendment"] });
  assert.deepEqual(readLintConfig(writeJson(dir, "partial.json", { claims: [] })), { ...DEFAULT_LINT, claims: [] });
  assert.throws(() => readLintConfig(writeJson(dir, "bad.json", { require: ["vibes"] })), /require/);
  assert.throws(() => readLintConfig(writeJson(dir, "bad2.json", { other: 1 })), /unknown key/);
});

test("price.ts and document.ts refuse a quote whose filled document holds a placeholder, and list claim warnings", () => {
  const dir = scratch();
  const base = readyQuote();
  const quote = writeJson(dir, "quote.json", { ...base, values: { ...(base["values"] as Record<string, string>), payment_terms: "TBD" }, special_terms: [{ text: "Guaranteed savings in year one." }] });
  const out = join(dir, "q");
  const priced = price({ catalogue: join(SAMPLES, "products.csv"), rules: join(SAMPLES, "price_rules.csv"), quote, out });
  assert.equal(priced["status"], "problems");
  assert.ok((priced["problems"] as string[]).some((one) => /unresolved placeholder "TBD"/.test(one)));
  assert.match(String((priced["lint_warnings"] as string[])[0]), /"guaranteed"/);
  assert.match(readFileSync(join(out, "quote_report.md"), "utf8"), /## Document lint/);
  assert.throws(() => makeDocument({ quote: join(out, "priced_quote.json"), out: join(dir, "doc") }), (error: unknown) => ((error as { details?: { problems?: string[] } }).details?.problems ?? []).some((one) => /TBD/.test(one)));
  assert.ok(!existsSync(join(dir, "doc", "document.pdf")));
  // The clean quote builds, and its warnings come back on stdout.
  // (The special term is approved: every special term waits for an approval of its exact text.)
  const term = { text: "Act now to keep this price." };
  const clean = writeJson(dir, "clean.json", { ...base, special_terms: [term], approved: [{ year: "all", sku: `special_term:${specialTermId(term)}`, discount_percent: "0", by: "Deal desk" }] });
  price({ catalogue: join(SAMPLES, "products.csv"), rules: join(SAMPLES, "price_rules.csv"), quote: clean, out: join(dir, "c") });
  assert.equal(priceLegal(["--catalogue", join(SAMPLES, "products.csv"), "--rules", join(SAMPLES, "price_rules.csv"), "--quote", clean, "--out", join(dir, "c")]).json["status"], "ready");
  const doc = makeDocument({ quote: join(dir, "c", "priced_quote.json"), out: join(dir, "cdoc") });
  assert.match(String((doc["lint_warnings"] as string[])[0]), /"act now"/);
});

test("lint.ts lints a document folder or Markdown file, exit 1 on errors", () => {
  const dir = scratch();
  const good = writeText(dir, "good.md", ESSENTIALS);
  const ok = cli("lint.ts", ["--document", good, "--party", "Harbor Lane Analytics"]);
  assert.equal(ok.code, 0, ok.stdout);
  assert.deepEqual([ok.json["ok"], ok.json["errors"]], [true, []]);
  const bad = cli("lint.ts", ["--document", writeText(dir, "bad.md", `${ESSENTIALS}\nTODO`), "--party", "Harbor Lane Analytics"]);
  assert.equal(bad.code, 1);
  assert.equal(bad.json["ok"], false);
  // Without --party, the parties named in the signature block's header are used.
  const signed = `${ESSENTIALS.replace("| **Customer** | Harbor Lane Analytics |", "")}\n\n:::signatures\n\n| **Harbor Lane Analytics** |  | **Example Software Ltd** |  |\n| --- | --- | --- | --- |\n| Name | Dana | Name | Sam |\n\n:::\n`;
  assert.equal(cli("lint.ts", ["--document", writeText(dir, "signed.md", signed)]).code, 0);
  const examples = join(SAMPLES, "..", "..", "..", "examples", "cpq", "annual", "document");
  if (existsSync(examples)) assert.equal(cli("lint.ts", ["--document", examples]).json["ok"], true);
});

test("the report and price.ts say when lint did not run, or ran without the essentials", () => {
  const dir = scratch();
  const run = (name: string, quote: string) => {
    const result = price({ catalogue: join(SAMPLES, "products.csv"), rules: join(SAMPLES, "price_rules.csv"), quote, out: join(dir, name) });
    return { scope: result["lint_scope"], file: JSON.parse(readFileSync(join(dir, name, "priced_quote.json"), "utf8"))["lint_scope"], report: readFileSync(join(dir, name, "quote_report.md"), "utf8") };
  };
  const full = run("full", writeJson(dir, "full.json", readyQuote()));
  assert.deepEqual([full.scope, full.file], ["all", "all"]);
  const amendment = run("amendment", join(SAMPLES, "quote_upgrade.json"));
  assert.equal(amendment.scope, "no_essentials");
  assert.match(amendment.report, /essentials \(price total, dates, payment terms, party\) were not checked: the template amendment is not on the lint's require_for list/);
  const base = readyQuote();
  const missing = run("missing", writeJson(dir, "missing.json", { ...base, values: { ...(base["values"] as Record<string, string>), payment_terms: "" } }));
  assert.equal(missing.scope, "not_run");
  assert.match(missing.report, /Quote lint did not run/);
  assert.doesNotMatch(missing.report, /No urgency or unprovable claim found/);
});

test("the clauses being examples is said to the seller everywhere, and to the customer nowhere", () => {
  const dir = scratch();
  const header = "name,kind,skus,families,priority,active,starts_on,ends_on,config\n";
  const price = (rules: string, out: string, quote = readyQuote()) => cli("price.ts", ["--catalogue", join(SAMPLES, "products.csv"), "--rules", writeText(dir, `${out}.csv`, header + rules), "--quote", writeJson(dir, `${out}.json`, quote), "--out", join(dir, out)]);
  const said = /starter template's example terms, not legal advice: replace them/;
  const run = price("", "p");
  assert.match(String(run.json["before_you_send"]), said);
  assert.deepEqual(run.json["lint_warnings"], [], "lint_warnings stay about the words in the text");
  const report = readFileSync(join(dir, "p", "quote_report.md"), "utf8");
  assert.match(report.split("## Totals")[0]!, /\*\*Before you send it:\*\* the clauses are the starter template's example terms/);
  // Still said when the document is not whole yet.
  assert.match(String(price("", "unfilled", readyQuote({ values: {} })).json["before_you_send"]), said);
  const doc = cli("document.ts", ["--quote", join(dir, "p", "priced_quote.json"), "--out", join(dir, "doc")]);
  assert.equal(doc.code, 0, doc.stdout);
  assert.match(String(doc.json["before_you_send"]), said);
  assert.match(JSON.stringify(cli("lint.ts", ["--document", join(dir, "doc")]).json["warnings"]), said);
  for (const name of ["document.md", "document.html"]) assert.doesNotMatch(readFileSync(join(dir, "doc", name), "utf8"), /example terms|reviewed wording/i);
  // A company that approved the starter as it stands is not told again.
  const hash = String(cli("template.ts", ["show", "--template", "order_form"]).json["wording_hash"]);
  const approved = price(`Legal,legal_wording,,,0,true,,,"${JSON.stringify({ approved_templates: { order_form: [hash] } }).replace(/"/g, '""')}"\n`, "ok");
  assert.deepEqual([approved.json["status"], approved.json["before_you_send"]], ["ready", undefined]);
});
