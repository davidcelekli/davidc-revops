import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { cli, pdfStrings, readyQuote, scratch, writeJson, writeText } from "./test_helpers.ts";
import { parseDocument, plain } from "./lib/markdown.ts";
import { specialTermId } from "./lib/engine.ts";

/**
 * Hostile values end to end, through the CLIs: product and rule names from the CSVs, a SKU and description on a line,
 * customer values, special terms, signatory fields, and the typed name and email at signing. None of them may open a
 * variable, a field, a table cell, a block, a heading, an HTML tag, or break out of a PDF string.
 */

const EVIL = "Evil | {{seller_name}} [[signature:client]] ]] }} ::: <script>alert(1)</script> <img src=x onerror=alert(2)>";
const NAME = "Robin (x) \\ ) Tj /F1 99 Tf (pwned";

test("hostile values from every input stay plain text in the report, Markdown, HTML and PDF", () => {
  const dir = scratch();
  const products = `sku,name,family,description,list_price,unit,billing,active,currency\nPLAT-CORE,"${EVIL.replace(/"/g, '""')}",platform,,1000,unit,recurring,true,\nSEAT,Seat,seats,,10,unit,recurring,true,\n`;
  const rules = `name,kind,skus,families,priority,active,starts_on,ends_on,config\n"${EVIL.replace(/"/g, '""')}",volume_tier,SEAT,,0,true,,,"{""tiers"": [{""from"": ""1"", ""unit_price"": ""10""}]}"\n`;
  const quote = readyQuote({
    lines: [{ sku: "PLAT-CORE", quantity: "1" }, { sku: "SEAT", quantity: "20" }, { sku: "CUSTOM|X", quantity: "1", unit_price: "5", description: EVIL }],
    customer: { ...(readyQuote()["customer"] as Record<string, string>), name: EVIL, billing_address: "line one\nline two | three" },
    special_terms: [{ heading: EVIL, text: `${EVIL}\n\n:::signatures\n| [[signature:provider]] |\n:::` }],
    // A special term waits for approval of its exact text; approved here so the document is made.
    approved: [{ year: "all", sku: `special_term:${specialTermId({ heading: EVIL, text: `${EVIL}\n\n:::signatures\n| [[signature:provider]] |\n:::` })}`, discount_percent: "0", by: "Deal desk" }],
    signatories: [
      { role: "client", name: EVIL, email: "casey@example.com", title: "<b>Boss</b> [[date:client]]" },
      { role: "provider", name: "Pat Provider", email: "pat@example.org", title: "CRO" },
    ],
  });
  const priced = cli("price.ts", ["--catalogue", writeText(dir, "p.csv", products), "--rules", writeText(dir, "r.csv", rules), "--quote", writeJson(dir, "q.json", quote), "--out", join(dir, "priced")]);
  assert.equal(priced.code, 0, priced.stdout);
  assert.equal(priced.json["status"], "ready");

  // The report: every table row keeps its header's cells (the year tables have eight).
  const report = readFileSync(join(dir, "priced", "quote_report.md"), "utf8");
  const tables = parseDocument(report).filter((block) => block.type === "table");
  assert.ok(tables.some((block) => block.type === "table" && block.header?.length === 8));
  for (const block of tables) if (block.type === "table" && block.header !== null) for (const row of block.rows) assert.equal(row.length, block.header.length);
  assert.ok(!/(?<=(?:^|[^\\])(?:\\\\)*)<(script|img)/.test(report));

  const doc = cli("document.ts", ["--quote", join(dir, "priced", "priced_quote.json"), "--out", join(dir, "doc")]);
  assert.equal(doc.code, 0, doc.stdout);
  const markdown = readFileSync(join(dir, "doc", "document.md"), "utf8");
  // Fields: exactly the template's two signature blocks (signature and date per party), none from data.
  assert.deepEqual(markdown.match(/\[\[(signature|date):[a-z]+\]\]/g), ["[[signature:client]]", "[[signature:provider]]", "[[date:client]]", "[[date:provider]]"]);
  assert.equal((markdown.match(/^:::signatures$/gm) ?? []).length, 1);
  assert.ok(!/(?<=(?:^|[^\\])(?:\\\\)*)<(script|img|b>)/.test(markdown), "an unescaped tag reached the Markdown");
  assert.ok(!markdown.includes("{{"), "a variable survived or was injected");
  const blocks = parseDocument(markdown);
  for (const block of blocks) if (block.type === "table") for (const row of block.rows) assert.equal(row.length, block.header?.length ?? row.length);
  const texts = blocks.flatMap((block) => (block.type === "paragraph" ? [plain(block.text)] : block.type === "table" ? block.rows.flat().map((one) => plain(one)) : []));
  assert.ok(texts.some((one) => one.includes(EVIL)), "the hostile value is shown as text");
  // The services table: the hostile catalogue name and the hostile custom line, each one cell of its own row.
  const services = blocks.find((block) => block.type === "table" && block.header !== null && plain(block.header[0]!) === "Service");
  assert.ok(services?.type === "table");
  assert.deepEqual(services.rows.map((row) => plain(row[0]!)), [EVIL.replace(/\s+/g, " ").trim(), "Seat", EVIL.replace(/\s+/g, " ").trim()]);

  const html = readFileSync(join(dir, "doc", "document.html"), "utf8");
  assert.ok(!/<script|<img|<b>Boss/i.test(html));
  assert.ok(html.includes("&lt;script&gt;alert(1)&lt;/script&gt;"));

  const signedOut = join(dir, "signed");
  const first = cli("sign.ts", ["--document", join(dir, "doc"), "--role", "client", "--name", NAME, "--email", "casey@example.com", "--now", "2026-12-01T10:00:00Z", "--out", signedOut]);
  assert.equal(first.code, 0, first.stdout);
  const second = cli("sign.ts", ["--document", join(dir, "doc"), "--role", "provider", "--name", "Pat Provider", "--email", "pat@example.org", "--now", "2026-12-01T11:00:00Z", "--out", signedOut]);
  assert.equal(second.json["status"], "complete", second.stdout);
  const pdf = readFileSync(join(signedOut, "signed.pdf"));
  // Every text-showing operator takes a hex string; the typed name is inside one, intact.
  const raw = pdf.toString("latin1");
  assert.ok(!/\)\s*Tj/.test(raw.replace(/\/(Producer|Creator) \(revops-cpq\)/g, "")), "a literal string reached a content stream");
  assert.ok(!raw.includes("pwned"), "the typed name escaped its hex string");
  assert.ok(pdfStrings(pdf).some((one) => one.includes(NAME)), "the typed name is drawn as text");
  assert.ok(pdfStrings(pdf).some((one) => one.includes("Evil | {{seller_name}}")));
  const verified = cli("verify.ts", ["--signed", signedOut]);
  assert.equal(verified.code, 0, verified.stdout);
});
