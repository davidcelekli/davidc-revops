/** Printed table of contents: detection, page offset, tree, page labels, and TOC lines kept out of fields and search. */
import assert from "node:assert/strict";
import { before, test } from "node:test";
import { searchIndex } from "../lib/bm25.ts";
import { defaultSchemaUrl, loadSchema, mergeSchemas } from "../lib/fields.ts";
import { printedTocPages } from "../lib/fixtures.ts";
import type { DocumentJson, TreeNode } from "../lib/model.ts";
import type { Built } from "../lib/pipeline.ts";
import { buildAll, DEFAULT_LIMITS, parseBytes } from "../lib/pipeline.ts";
import { writePdf } from "../lib/pdf_writer.ts";
import { renderReport } from "../lib/report.ts";
import { flattenTree } from "../lib/tree.ts";

const schema = mergeSchemas(loadSchema(defaultSchemaUrl()), { fields: [{ name: "seats", type: "count", labels: ["seats"] }] });
let doc: DocumentJson;
let built: Built;

before(async () => {
  doc = await parseBytes("printed_toc.pdf", writePdf({ pages: printedTocPages() }), DEFAULT_LIMITS);
  built = buildAll(doc, schema, "test");
});

const node = (title: string): TreeNode | undefined => flattenTree(built.tree.root).find((n) => n.title === title);

test("the contents page is found and the page offset is PDF page minus printed page", () => {
  assert.deepEqual(doc.printed_toc?.toc_pages, [2]);
  assert.equal(doc.printed_toc?.offset, 2);
  assert.equal(doc.printed_toc?.entries.length, 6);
  assert.equal(built.tree.source, "printed_toc");
});

test("tree nodes sit on the matched heading's page and carry the printed page", () => {
  assert.equal(node("1. Fees")?.page_start, 3);
  assert.equal(node("1. Fees")?.page_label, "1");
  assert.equal(node("3. Payment")?.page_start, 4);
  assert.equal(node("2.1 Seats")?.level, 2);
  assert.equal(node("4. General")?.title_found, true, "a contents line in two runs ('4. General   3') is read too");
  assert.equal(node("5. Signatures"), undefined, "an entry that matches no heading is not a node");
  assert.equal(doc.printed_toc?.entries.find((e) => e.title === "5. Signatures")?.matched, false);
  assert.equal(doc.pages[2]?.page_label, "1");
  assert.equal(doc.pages[1]?.page_label, undefined, "the contents page has no printed number");
});

test("report shows printed and PDF pages", () => {
  const report = renderReport(doc, built.tree, built.chunks, built.fields);
  assert.match(report, /printed table of contents/);
  assert.match(report, /printed p\.1, PDF p\.3/);
});

test("contents lines never give a field value or a search hit", () => {
  const seats = built.fields.fields.find((f) => f.name === "seats");
  assert.equal(seats?.value, 250);
  assert.equal(seats?.page, 4);
  assert.equal(seats?.conflicts, undefined, "the '2.1 Seats .... 2' contents line is not a value");
  const hits = searchIndex(built.index, "payment", 10).scored.map((s) => built.chunks.find((c) => c.id === s.id)?.page);
  assert.ok(hits.length > 0);
  assert.ok(!hits.includes(2), "no hit on the contents page");
  assert.ok(doc.pages[1]?.lines.filter((l) => l.toc === true).length === 7, "six entries and the Contents title");
});

test("a table of label/number rows is not a table of contents", async () => {
  const pages = [
    { runs: [{ x: 72, y: 740, text: "Order Summary", size: 14, bold: true }, ...["Term", "Notice", "Seats"].flatMap((t, i) => [{ x: 72, y: 716 - i * 14, text: t, size: 10 }, { x: 400, y: 716 - i * 14, text: ["36", "60", "250"][i] ?? "", size: 10 }])] },
    { runs: [{ x: 72, y: 740, text: "Term", size: 12, bold: true }, { x: 72, y: 716, text: "The term is thirty-six (36) months.", size: 10 }] },
    { runs: [{ x: 72, y: 740, text: "Notice", size: 12, bold: true }, { x: 72, y: 716, text: "Notice is sixty (60) days.", size: 10 }] },
  ];
  const d = await parseBytes("t.pdf", writePdf({ pages }), DEFAULT_LIMITS);
  assert.equal(d.printed_toc, undefined);
  const b = buildAll(d, schema, "test");
  assert.equal(b.tree.source, "headings");
  assert.equal(b.fields.fields.find((f) => f.name === "seats")?.value, 250);
});

test("contents whose titles match no heading falls back to the detected headings", async () => {
  const pages = printedTocPages().map((p, i) => (i < 2 ? p : { runs: p.runs.map((r) => (r.bold === true ? { ...r, text: `Part ${r.text}` } : r)) }));
  const d = await parseBytes("t.pdf", writePdf({ pages }), DEFAULT_LIMITS);
  assert.equal(d.printed_toc, undefined);
  assert.equal(buildAll(d, schema, "test").tree.source, "headings");
});

test("an entry whose printed page disagrees with the offset keeps title_found: false", async () => {
  const pages = printedTocPages();
  const toc = pages[1];
  assert.ok(toc !== undefined);
  // "2. Term and Renewal" is printed as page 1, so its node lands on PDF page 3, where that heading is not.
  pages[1] = { ...toc, runs: toc.runs.map((r) => (r.text.startsWith("2. Term") ? { ...r, text: r.text.replace(/2$/, "1") } : r)) };
  const d = await parseBytes("t.pdf", writePdf({ pages }), DEFAULT_LIMITS);
  assert.equal(d.printed_toc?.offset, 2);
  const tree = buildAll(d, schema, "test").tree;
  const term = flattenTree(tree.root).find((n) => n.title === "2. Term and Renewal");
  assert.equal(term?.page_start, 3);
  assert.equal(term?.title_found, false);
});

test("a table of small ascending numbers on the page after the contents does not join it", async () => {
  const pages = printedTocPages();
  const p3 = pages[2];
  assert.ok(p3 !== undefined);
  const rows: [string, string, string][] = [["Platform subscription", "$20,000.00", "1"], ["Premium support", "$5,000.00", "2"], ["Onboarding", "$5,000.00", "3"]];
  pages[2] = {
    runs: [
      ...p3.runs.filter((r) => r.y >= 740 || r.y < 100),
      ...["Product", "Net Price", "Quantity"].map((text, i) => ({ x: [72, 330, 450][i] ?? 72, y: 716, text, size: 10, bold: true })),
      ...rows.flatMap(([a, b, c], k) => [a, b, c].map((text, i) => ({ x: [72, 330, 450][i] ?? 72, y: 700 - k * 14, text, size: 10 }))),
    ],
  };
  const d = await parseBytes("t.pdf", writePdf({ pages }), DEFAULT_LIMITS);
  assert.deepEqual(d.printed_toc?.toc_pages, [2]);
  assert.equal(d.pages[2]?.lines.some((l) => l.toc === true), false);
  assert.equal(buildAll(d, schema, "test").fields.fields.find((f) => f.name === "seats")?.value, 250);
});

test("contents titles with other numbering or none still land on their heading", async () => {
  const pages = printedTocPages();
  const toc = pages[1];
  assert.ok(toc !== undefined);
  pages[1] = { ...toc, runs: toc.runs.map((r) => ({ ...r, text: r.text.replace(/^1\. Fees/, "Fees").replace(/^3\. Payment/, "3 Payment") })) };
  const d = await parseBytes("t.pdf", writePdf({ pages }), DEFAULT_LIMITS);
  const tree = buildAll(d, schema, "test").tree;
  const fees = flattenTree(tree.root).find((n) => n.title === "Fees");
  const pay = flattenTree(tree.root).find((n) => n.title === "3 Payment");
  assert.equal(fees?.title_found, true);
  assert.equal(fees?.start, d.pages[2]?.offset, "starts at the heading '1. Fees', not inside it");
  assert.equal(pay?.title_found, true);
  assert.equal(d.pages[3]?.text.slice((pay?.start ?? 0) - (d.pages[3]?.offset ?? 0)).startsWith("3. Payment"), true);
});

test("contents that run over two pages are read as one, when the second page's entries match headings too", async () => {
  const pages = printedTocPages();
  const toc = pages[1];
  assert.ok(toc !== undefined);
  const first = toc.runs.filter((r) => r.y >= 680);
  const rest = toc.runs.filter((r) => r.y < 680).map((r) => ({ ...r, y: r.y + 40 }));
  pages.splice(1, 1, { runs: first }, { runs: rest });
  const d = await parseBytes("t.pdf", writePdf({ pages }), DEFAULT_LIMITS);
  assert.deepEqual(d.printed_toc?.toc_pages, [2, 3]);
  assert.equal(d.printed_toc?.offset, 3);
  assert.equal(flattenTree(buildAll(d, schema, "test").tree.root).find((n) => n.title === "4. General")?.page_start, 6);
});
