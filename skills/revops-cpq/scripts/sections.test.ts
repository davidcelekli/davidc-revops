import { test } from "node:test";
import assert from "node:assert/strict";
import { compileSections, fillVariables, neutralise, readSections, readTemplate, sectionProblems, variablesIn } from "./lib/sections.ts";
import { parseDocument, parseInline, plain } from "./lib/markdown.ts";
import { renderHtml } from "./lib/html.ts";
import { loadTemplate } from "./lib/pipeline.ts";

/** Sections compile to the Markdown subset; data from inputs can open nothing. */

const HOSTILE = "Acme | {{seller_name}} [[signature:client]] ]] }} ::: <script>alert(1)</script>\n# Heading\n- item **bold** `code` _x_ ~y~ [link](http://evil.example)";

test("a neutralised value is one line and opens no variable, field, cell, block, heading, emphasis, link or tag", () => {
  const safe = neutralise(HOSTILE);
  assert.ok(!safe.includes("\n"));
  // Every opener left in the text is escaped by a backslash (CommonMark reads `\<` as a plain "<").
  for (const opener of [/\{\{/, /\}\}/, /\[\[/, /\]\]/, /:::/, /(?<=(?:^|[^\\])(?:\\\\)*)</, /(?<=(?:^|[^\\])(?:\\\\)*)\*\*/, /(?<=(?:^|[^\\])(?:\\\\)*)\]\(/, /(?<=(?:^|[^\\])(?:\\\\)*)\|/, /(?<=(?:^|[^\\])(?:\\\\)*)`/]) assert.ok(!opener.test(safe), `${opener} survived: ${safe}`);
  assert.deepEqual(variablesIn(safe), []);
  // Read back, it is exactly the original text on one line.
  const [block] = parseDocument(`Value: ${safe}`);
  assert.equal(block?.type === "paragraph" ? plain(block.text) : null, `Value: ${HOSTILE.replace(/\s+/g, " ")}`);
  assert.equal(neutralise("- 1. list"), "\\- 1. list");
  // The point is escaped, not the digits (a backslash before a digit is no escape and showed as "\\1.").
  assert.equal(neutralise("1. first"), "1\\. first");
  assert.equal(plain(parseInline(neutralise("12. Twelve"))), "12. Twelve");
});

test("filling is one pass: a value naming a variable is not filled again, and missing ones are listed", () => {
  const filled = fillVariables("To {{customer.name}} from {{seller_name}} on {{start_on}}", { "customer.name": "{{seller_name}}", seller_name: "Seller | Ltd" });
  assert.equal(filled.body, "To \\{\\{seller\\_name\\}\\} from Seller \\| Ltd on {{start_on}}");
  assert.deepEqual(filled.missing, ["start_on"]);
});

test("a hostile value inside a details table stays in its cell, and the HTML escapes everything", () => {
  const sections = readSections([{ kind: "details", rows: [{ label: "Customer", value: "{{customer.name}}" }, { label: "Next", value: "after" }] }, { kind: "signatures", parties: [{ role: "client", label: "Client" }] }], "sections");
  const { body } = fillVariables(compileSections(sections), { "customer.name": HOSTILE, "client.name": "<b>x</b>", "client.title": "T" });
  const table = parseDocument(body).find((block) => block.type === "table");
  assert.equal(table?.type === "table" ? table.rows[0]!.length : 0, 4);
  assert.equal(table?.type === "table" ? plain(table.rows[0]![1]!) : null, HOSTILE.replace(/\s+/g, " "));
  // The only fields are the template's own (the signature block's), never one from the value.
  assert.equal((body.match(/\[\[signature:client\]\]/g) ?? []).length, 1);
  const html = renderHtml(body, "t");
  assert.ok(!/<script|<b>x/i.test(html));
  assert.ok(html.includes("&lt;script&gt;alert(1)&lt;/script&gt;"));
});

test("pricing tables compute their totals and show one-time items and the net", () => {
  const sections = readSections([{ kind: "pricing", key: "year_1", title: "Pricing", currency: "EUR" }], "s");
  const body = compileSections(sections, { year_1: [
    { sku: "A", description: "Thing", quantity: "3", unit_price: "10.005", discount_percent: "10" },
    { description: "Setup", quantity: "1", unit_price: "100", one_time: true },
  ] });
  // 3 × 10.005 × 0.9 = 27.0135, rounded once to 27.01, so the row's own arithmetic holds; list 30.015 rounds to 30.02
  // and the discount shown is their difference, 3.01.
  assert.match(body, /\| A \| Thing \| 3 \| €10.005 \| 10% \| €27.01 \|/);
  assert.match(body, /\| Discount \| -€3.01 \|/);
  assert.match(body, /\| {2}\| {2}\| {2}\| {2}\| One-time items \| €100.00 \|/);
  assert.match(body, /\*\*Net total\*\* \| \*\*€127.01\*\*/);
  assert.deepEqual(sectionProblems(sections, { year_1: [{ description: "x", quantity: "a", unit_price: "1" }], year_9: [] }), ['pricing table "year_1", line 1: quantity "a" is not a number', 'there is no pricing table with the key "year_9"']);
});

test("templates: every starter reads, names only declared signer roles, and says it is example terms to the seller only", () => {
  for (const name of ["order_form", "amendment", "enterprise_agreement", "dpa"]) {
    const template = loadTemplate(name);
    assert.ok(template.roles.length >= 2);
    assert.match(template.note ?? "", /Example terms, not legal advice/);
    assert.doesNotMatch(compileSections(template.sections), /Example terms|legal advice|lawyer/);
  }
  assert.throws(() => readTemplate({ slug: "x", name: "X", roles: [{ slug: "a", name: "A" }], sections: [{ kind: "signatures", parties: [{ role: "b", label: "B" }] }] }, "t"), /does not declare/);
  assert.throws(() => readTemplate({ slug: "x", name: "X", roles: [{ slug: "a", name: "A", kind: "cc" }], sections: [{ kind: "signatures", parties: [{ role: "a", label: "A" }] }] }, "t"), /cc roles never sign/);
  assert.throws(() => readSections([{ kind: "title", text: "x", colour: "red" }], "s"), /unknown key "colour"/);
});

// ------------------------------------------------------------------- backslash runs (review P0)

/** A `<`, `>`, `[` or `]` after an even run of backslashes (none included) is live in any CommonMark viewer. */
const LIVE = /(?:^|[^\\])(?:\\\\)*[<>[\]]/m;
const withoutFields = (markdown: string) => markdown.replace(/\[\[(signature|date):[a-z_]+\]\]/g, "");

test("no run of backslashes in author text can un-escape a tag, a link, a field, a block or a table", () => {
  for (let run = 1; run <= 4; run += 1) {
    const b = "\\".repeat(run);
    const hostile = `A ${b}<img src=x onerror=alert(1)${b}> B ${b}[here${b}](https://evil.example) C ${b}[[signature:client${b}]] D ${b}<${b}/b>`;
    const lines = `${b}:::signatures\n${b}| x | y |\n${b}| --- | --- |\n:::details\n| a | b |`;
    const body = compileSections(readSections([
      { kind: "header", name: hostile, lines: [hostile], reference: hostile },
      { kind: "title", text: hostile },
      { kind: "pricing", key: "year_1", title: hostile, period: hostile, note: `${hostile}\n\n${lines}` },
      { kind: "services", title: hostile, intro: `${hostile}\n\n${lines}` },
      { kind: "text", title: hostile, body: `${hostile}\n\n${lines}` },
      { kind: "terms", clauses: [{ heading: hostile, text: `${hostile}\n\n${lines}` }] },
      { kind: "details", rows: [{ label: hostile, value: hostile }] },
      { kind: "table", columns: [hostile], rows: [[hostile]] },
      { kind: "signatures", intro: hostile, parties: [{ role: "client", label: hostile }] },
    ], "s"), {}, [{ sku: "S", name: hostile, description: lines, unit: "-", billing: "-" }]);
    const live = LIVE.exec(withoutFields(body));
    assert.equal(live, null, `${run} backslash(es): live "${live?.[0]}" in\n${body}`);
    // Read back: the only named block is the template's own signatures, and the only plain table is the table section.
    const blocks = parseDocument(body);
    assert.deepEqual(blocks.filter((one) => one.type === "table").map((one) => (one.type === "table" ? one.block : "")), ["pricing", null, "details", null, "signatures"], `${run}`);
    assert.equal((body.match(/^:::signatures$/gm) ?? []).length, 1);
    assert.deepEqual(body.match(/\[\[(signature|date):[a-z]+\]\]/g), ["[[signature:client]]", "[[date:client]]"]);
    const html = renderHtml(body, "t");
    assert.ok(!/<img|<a |<\/b>/i.test(html), `${run}: a tag or link in the HTML`);
  }
});

test("a backslash before a variable cannot turn the filled value's escape into a literal backslash", () => {
  for (let run = 1; run <= 4; run += 1) {
    const b = "\\".repeat(run);
    const body = compileSections(readSections([{ kind: "text", body: `Hello ${b}{{customer.name}} and ${b}{{customer.name}}` }], "s"));
    const filled = fillVariables(body, { "customer.name": "<img src=x onerror=alert(1)> [x](https://evil.example)" }).body;
    assert.equal(LIVE.exec(filled), null, `${run}: ${filled}`);
    assert.ok(!/<img|<a /.test(renderHtml(filled, "t")));
  }
});
