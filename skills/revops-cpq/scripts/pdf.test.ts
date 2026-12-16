import { test } from "node:test";
import assert from "node:assert/strict";
import { existsSync, mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { gunzipSync } from "node:zlib";
import { renderPdf, textWidth, winAnsi } from "./lib/pdf.ts";
import { compileSections, fillVariables, readSections } from "./lib/sections.ts";
import { makeDocument, price, SKILL_DIR } from "./lib/pipeline.ts";
import { checkStructure, documentLegal, pdfStrings } from "./test_helpers.ts";

/** The PDF writer: file structure, encoding, layout across pages, determinism, and reading it back with pdf.js. */

const longTable = (rows: number) => compileSections(readSections([
  { kind: "title", text: "Long order" },
  { kind: "pricing", key: "year_1", title: "Pricing", period: "Year 1" },
  { kind: "page_break" },
  { kind: "text", body: "After the break." },
], "s"), { year_1: Array.from({ length: rows }, (_, index) => ({ sku: `SKU-${index + 1}`, description: `Item number ${index + 1} with a description long enough to wrap inside its cell on the page`, quantity: "1", unit_price: "10" })) });

test("the file's cross-reference offsets and stream lengths are exact", () => {
  const { bytes, pages } = renderPdf(longTable(3), { title: "Structure", date: "2027-01-01" });
  assert.equal(checkStructure(bytes), 6 + 2 * pages);
});

test("a long pricing table runs over pages with its header on each, then the page break", () => {
  const { bytes, pages } = renderPdf(longTable(60), { title: "Long", date: "2027-01-01" });
  assert.ok(pages >= 4, `only ${pages} pages`);
  const streams = [...bytes.toString("latin1").matchAll(/stream\n([\s\S]*?)\nendstream/g)].map((match) => match[1]!);
  const header = [..."SKU"].map((char) => char.charCodeAt(0).toString(16)).join("");
  const withHeader = streams.filter((stream) => stream.includes(`<${header}> Tj`)).length;
  assert.equal(withHeader, pages - 1, "every page of the table repeats its header row; the last page holds only the text after the break");
  assert.ok(pdfStrings(bytes)[0]!.includes(`Page ${pages} of ${pages}`));
});

test("WinAnsi: Latin-1 and € kept, other characters replaced with ? and listed", () => {
  const { bytes, replaced } = renderPdf("Zürich €5 — São Paulo 東京 ✓\n", { title: "Encoding", date: "2027-01-01" });
  assert.deepEqual(replaced.sort(), ["京", "東", "✓"].sort());
  assert.ok(pdfStrings(bytes)[0]!.includes("Zürich €5 — São Paulo ?? ?"));
  assert.equal(winAnsi("­"), 0x2d);
  // AFM widths: "Hello" in Helvetica at 10 pt is (722 + 556 + 222 + 222 + 556) / 100.
  assert.equal(textWidth("Hello", "R", 10), 22.78);
  assert.equal(textWidth("Hello", "B", 10), (722 + 556 + 278 + 278 + 611) / 100);
});

test("the same input gives the same bytes; the creation date comes from the options, never the clock", () => {
  const one = renderPdf(longTable(5), { title: "Same", date: "2027-01-01" }).bytes;
  const two = renderPdf(longTable(5), { title: "Same", date: "2027-01-01" }).bytes;
  assert.ok(one.equals(two));
  assert.match(one.toString("latin1"), /\/CreationDate \(D:20270101000000Z\)/);
});

const VENDOR = join(SKILL_DIR, "..", "revops-contract-extract", "vendor", "pdfjs");
const HAS_PDFJS = existsSync(join(VENDOR, "pdf.min.mjs.gz")) && existsSync(join(VENDOR, "pdf.worker.min.mjs.gz"));

// CI that must prove the PDF opens sets CPQ_REQUIRE_PDFJS=1, so a missing pdf.js fails instead of being skipped.
test("pdf.js is present when CPQ_REQUIRE_PDFJS=1", () => {
  if (process.env["CPQ_REQUIRE_PDFJS"] === "1") assert.ok(HAS_PDFJS, "revops-contract-extract/vendor/pdfjs is not present");
});

test("pdf.js (vendored by revops-contract-extract) opens the PDF and reads its pages, text and date", { skip: HAS_PDFJS ? false : "revops-contract-extract/vendor/pdfjs is not present" }, async () => {
  const g = globalThis as Record<string, unknown>;
  g["DOMMatrix"] ??= class { a = 1; b = 0; c = 0; d = 1; e = 0; f = 0; };
  g["ImageData"] ??= class {};
  g["Path2D"] ??= class {};
  const source = (name: string) => `data:text/javascript;base64,${gunzipSync(readFileSync(join(VENDOR, `${name}.gz`))).toString("base64")}`;
  const warn = console.warn;
  console.warn = () => undefined;
  type Pdfjs = { version: string; GlobalWorkerOptions: { workerSrc: string }; getDocument: (options: Record<string, unknown>) => { promise: Promise<{ numPages: number; getPage: (n: number) => Promise<{ getTextContent: () => Promise<{ items: { str?: string }[] }> }>; getMetadata: () => Promise<{ info: Record<string, unknown> }>; destroy: () => Promise<void> }> } };
  let pdfjs: Pdfjs;
  try {
    pdfjs = (await import(source("pdf.min.mjs"))) as Pdfjs;
    g["pdfjsWorker"] = await import(source("pdf.worker.min.mjs"));
  } finally {
    console.warn = warn;
  }
  pdfjs.GlobalWorkerOptions.workerSrc = "data:,";
  const { bytes, pages } = renderPdf(longTable(40), { title: "Read back by pdf.js", date: "2027-01-01" });
  const doc = await pdfjs.getDocument({ data: new Uint8Array(bytes), isEvalSupported: false, disableFontFace: true, useSystemFonts: false, useWorkerFetch: false, stopAtErrors: true, verbosity: 0 }).promise;
  assert.equal(doc.numPages, pages);
  const first = (await (await doc.getPage(1)).getTextContent()).items.map((item) => item.str ?? "").join(" ");
  assert.match(first, /Long order/);
  assert.match(first, /Item number 1 with a description/);
  const last = (await (await doc.getPage(pages)).getTextContent()).items.map((item) => item.str ?? "").join(" ");
  assert.match(last, /After the break\./);
  const meta = await doc.getMetadata();
  assert.deepEqual([meta.info["Title"], meta.info["CreationDate"]], ["Read back by pdf.js", "D:20270101000000Z"]);
  await doc.destroy();
});

// ------------------------------------------------------------------- layout regressions (P1-6, P1-7, P2-8)

interface PlacedRun { page: number; font: string; size: number; x: number; y: number; text: string }
/** Every text run on every page, with its font, size and position. */
function runs(pdf: Buffer): PlacedRun[] {
  const streams = [...pdf.toString("latin1").matchAll(/stream\n([\s\S]*?)\nendstream/g)].map((match) => match[1]!);
  return streams.flatMap((stream, page) => [...stream.matchAll(/BT \/(F\d) ([\d.]+) Tf [\d. ]+ rg (-?[\d.]+) (-?[\d.]+) Td <([0-9a-f]*)> Tj ET/g)].map((match) => ({
    page, font: match[1]!, size: Number(match[2]), x: Number(match[3]), y: Number(match[4]), text: (match[5]!.match(/../g) ?? []).map((pair) => String.fromCharCode(parseInt(pair, 16))).join(""),
  })));
}
const PAGE_WIDTH = 595.28;

test("P1-6: a table cell taller than a page is split across pages; every run stays on the page and no heading ends a page", () => {
  // A billing address with no space in it, longer than a page even at the page's full width.
  const markdown = fillVariables(compileSections(readSections([
    { kind: "title", text: "Tall" },
    { kind: "details", title: "Customer", rows: [{ label: "Billing address", value: "{{customer.billing_address}}" }, { label: "Name", value: "Harbor" }] },
    { kind: "text", title: "Signatures", body: "Signed below." },
  ], "s")), { "customer.billing_address": "W".repeat(6000) }).body;
  const { bytes, pages } = renderPdf(markdown, { title: "Tall", date: "2027-01-01" });
  checkStructure(bytes);
  const all = runs(bytes);
  assert.ok(new Set(all.filter((run) => run.text.startsWith("WWW")).map((run) => run.page)).size >= 2, `the cell was not split (${pages} pages)`);
  for (const run of all) assert.ok(run.y >= 27 && run.y <= 842 && run.x >= 0 && run.x <= PAGE_WIDTH, `a run at ${run.x},${run.y} on page ${run.page + 1} is off the page`);
  for (let page = 0; page < pages; page += 1) {
    const body = all.filter((run) => run.page === page && run.size !== 7.5);
    const last = body.at(-1);
    assert.ok(last === undefined || !(last.font === "F2" && last.size === 12), `page ${page + 1} ends with the heading "${last?.text}"`);
  }
});

test("P1-7: a long header reference wraps in its own column, inside the margins, clear of the seller's name", () => {
  const markdown = compileSections(readSections([{ kind: "header", name: "Example Software Ltd", lines: ["1 Sample Street"], reference: `Order ${"Q-9".repeat(40)}` }, { kind: "title", text: "Order form" }], "s"));
  const header = runs(renderPdf(markdown, { title: "Ref", date: "2027-01-01" }).bytes).filter((run) => run.page === 0 && run.size === 9 || run.size === 14);
  const name = header.find((run) => run.text.startsWith("Example"))!;
  const reference = header.filter((run) => run.text.includes("Q-9") || run.text.startsWith("Reference"));
  assert.ok(reference.length >= 2, "the reference wraps to more than one line");
  for (const run of reference) {
    assert.ok(run.x >= 56 - 0.5 && run.x + textWidth(run.text, "R", 9) <= PAGE_WIDTH - 56 + 0.5, `reference run at x=${run.x} leaves the margins`);
    assert.ok(run.x > name.x + textWidth(name.text, "B", 14), "the reference overlaps the seller's name");
  }
});

test("P2-8: in every sample document under every template, the Signatures heading and every signature line share one page", () => {
  const dir = mkdtempSync(join(tmpdir(), "revops-cpq-test-"));
  const E = join(SKILL_DIR, "examples-input");
  let documents = 0;
  for (const [quote, changes] of [["quote_annual.json"], ["quote_three_year.json", "changes_three_year.json"]] as const) {
    price({ catalogue: join(E, "products.csv"), rules: join(E, "price_rules.csv"), quote: join(E, quote), ...(changes === undefined ? {} : { changes: join(E, changes) }), out: join(dir, quote) });
    for (const template of ["order_form", "enterprise_agreement", "dpa", "amendment"]) {
      const made = documentLegal(["--quote", join(dir, quote, "priced_quote.json"), "--template", template, "--out", join(dir, `${quote}-${template}`)]);
      assert.equal(made.code, 0, made.stdout);
      const placed = runs(readFileSync(join(dir, `${quote}-${template}`, "document.pdf")));
      const heading = placed.filter((run) => run.text === "Signatures" && run.font === "F2");
      const lines = placed.filter((run) => /^(signature|date) \(/.test(run.text));
      const pages = new Set([...heading, ...lines].map((run) => run.page + 1));
      assert.equal(pages.size, 1, `${quote} as ${template}: the heading and signature lines are on pages ${[...pages].join(", ")}`);
      documents += 1;
    }
  }
  assert.equal(documents, 8);
});
