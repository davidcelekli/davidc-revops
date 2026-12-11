/** Tables that break across a page: joined when the columns line up and nothing sits between them. */
import assert from "node:assert/strict";
import { test } from "node:test";
import { buildAll, DEFAULT_LIMITS, parseBytes } from "../lib/pipeline.ts";
import { defaultSchemaUrl, loadSchema } from "../lib/fields.ts";
import { crossPageTablePages } from "../lib/fixtures.ts";
import type { PageSpec, TextRun } from "../lib/pdf_writer.ts";
import { writePdf } from "../lib/pdf_writer.ts";
import { verifyClaims } from "../lib/verify_claims.ts";

const schema = loadSchema(defaultSchemaUrl());

async function parse(pages: PageSpec[]) {
  const doc = await parseBytes("t.pdf", writePdf({ pages }), DEFAULT_LIMITS);
  return { doc, built: buildAll(doc, schema, "test") };
}

const field = (built: Awaited<ReturnType<typeof parse>>["built"], name: string) => built.fields.fields.find((f) => f.name === name);

test("a lone Total row at the top of the next page is read with the header on the page before", async () => {
  const { doc, built } = await parse(crossPageTablePages());
  const net = field(built, "net_price");
  assert.equal(net?.value, "56000.00");
  assert.equal(net?.page, 2);
  assert.equal(net?.rule, "net_price.table_total");
  const first = doc.pages[0]?.blocks.find((b) => b.kind === "table");
  const second = doc.pages[1]?.blocks[0];
  assert.equal(second?.kind, "table");
  assert.deepEqual(first?.table?.pages, [1, 2]);
  assert.deepEqual(second?.table?.continues_from, { page: 1, block: doc.pages[0]?.blocks.indexOf(first as never) });
  assert.match(doc.notes.join("\n"), /table on page 1 continues on page 2/i);
  const [r] = verifyClaims(doc, [{ id: "n", field: "net_price", value: "56000.00", page: 2, quote: "Total | $68,000.00 | $56,000.00" }], built.fields.schema);
  assert.equal(r?.pass, true, r?.reason);
  const chunk = built.chunks.find((c) => c.page === 2 && c.kind === "table");
  assert.equal(chunk?.table_header, "Product | Quantity | List Price | Net Price");
});

function withPage2(runs: (page2: TextRun[]) => TextRun[]): PageSpec[] {
  const pages = crossPageTablePages();
  const p2 = pages[1] as PageSpec;
  pages[1] = { ...p2, runs: runs(p2.runs) };
  return pages;
}

test("a repeated header row is dropped and the rows below it join the table", async () => {
  const header = ["Product", "Quantity", "List Price", "Net Price"].map((text, i) => ({ x: [72, 270, 350, 450][i] ?? 72, y: 734, text, size: 10, bold: true }));
  const { doc, built } = await parse(withPage2((runs) => [...header, ...runs]));
  assert.equal(doc.pages[1]?.blocks[0]?.table?.repeated_header, true);
  assert.equal(field(built, "net_price")?.page, 2);
  assert.equal(field(built, "net_price")?.value, "56000.00");
});

test("a heading between the two parts stops the join", async () => {
  const { doc, built } = await parse(withPage2((runs) => [{ x: 72, y: 740, text: "Schedule B", size: 12, bold: true }, ...runs]));
  assert.equal(doc.pages[1]?.blocks.find((b) => b.kind === "table"), undefined);
  assert.equal(field(built, "net_price")?.status, "not found");
});

test("a different bold header on the next page starts a new table", async () => {
  const header = ["Service", "Hours", "Rate", "Amount"].map((text, i) => ({ x: [72, 270, 350, 450][i] ?? 72, y: 734, text, size: 10, bold: true }));
  const { doc } = await parse(withPage2((runs) => [...header, ...runs]));
  assert.equal(doc.pages[1]?.blocks[0]?.table?.continues_from, undefined);
});

test("columns that do not line up are not joined", async () => {
  const { doc } = await parse(withPage2((runs) => runs.map((r) => (r.y === 720 ? { ...r, x: r.x === 72 ? 72 : r.x + 37 } : r))));
  assert.equal(doc.pages[1]?.blocks[0]?.table?.continues_from, undefined);
});

test("on a two-page file the surviving page footer and running header do not block the join", async () => {
  const { doc, built } = await parse(crossPageTablePages().slice(0, 2));
  assert.equal(doc.removed.length, 0, "two pages are too few to drop running lines");
  assert.equal(field(built, "net_price")?.page, 2);
  assert.equal(field(built, "net_price")?.value, "56000.00");
});
