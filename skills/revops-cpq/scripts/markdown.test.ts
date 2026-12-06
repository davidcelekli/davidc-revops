import { test } from "node:test";
import assert from "node:assert/strict";
import { parseDocument, parseInline, plain } from "./lib/markdown.ts";

/** The document reader shared by the HTML and the PDF. */

test("stray or nested block markers are read as text and never stall the reader", () => {
  // Regression: a lone ":::" or a ":::name" inside an open block used to loop forever.
  const blocks = parseDocument(":::\n\n:::pricing\n:::details\nafter\n:::\n:::x y\n");
  assert.deepEqual(blocks.map((block) => block.type), ["paragraph", "paragraph", "paragraph"]);
  const first = blocks[0];
  assert.equal(first?.type === "paragraph" ? plain(first.text) : null, ":::");
});

test("escapes, bold and fields read as inline items", () => {
  assert.deepEqual(parseInline("**Total** \\*not bold\\* [[signature:client]] \\[\\[date:client\\]\\]"), [
    { kind: "text", text: "Total", bold: true },
    { kind: "text", text: " *not bold* ", bold: false },
    { kind: "field", field: "signature", role: "client" },
    { kind: "text", text: " [[date:client]]", bold: false },
  ]);
});

test("a pipe table with escaped pipes keeps its cells", () => {
  const [table] = parseDocument("| A | B |\n| --- | ---: |\n| x \\| y | 2 |\n");
  assert.equal(table?.type, "table");
  if (table?.type !== "table") return;
  assert.deepEqual(table.aligns, ["left", "right"]);
  assert.deepEqual(table.rows.map((row) => row.map((cell) => plain(cell))), [["x | y", "2"]]);
});
