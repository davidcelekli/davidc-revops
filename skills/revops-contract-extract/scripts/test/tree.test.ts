/** Intro nodes and tree checks. */
import assert from "node:assert/strict";
import { test } from "node:test";
import { defaultSchemaUrl, loadSchema } from "../lib/fields.ts";
import { FIXTURES, ORDER_FORM_MD } from "../lib/fixtures.ts";
import type { TreeNode } from "../lib/model.ts";
import { buildAll, DEFAULT_LIMITS, parseBytes } from "../lib/pipeline.ts";
import { renderReport } from "../lib/report.ts";
import { buildTree, flattenTree, validateTree } from "../lib/tree.ts";

const schema = loadSchema(defaultSchemaUrl());

test("text between a heading and its first sub-heading gets an intro child; ids of other nodes stay", async () => {
  const doc = await parseBytes("order_form.md", new TextEncoder().encode(ORDER_FORM_MD), DEFAULT_LIMITS);
  const tree = buildTree(doc);
  const top = tree.root.children[0];
  assert.equal(top?.title, "Order Form");
  const intro = top?.children[0];
  assert.equal(intro?.title, "Order Form (intro)");
  assert.equal(intro?.id, `${top?.id}.0`);
  assert.equal(intro?.start, top?.start, "the intro starts with its section, so it adds no chunk boundary");
  assert.equal(intro?.end, top?.children[1]?.start);
  assert.match(intro?.summary ?? "", /Order Form No\. OF-2026-0142/);
  assert.equal(top?.children[1]?.id, "n0002", "the first real sub-section keeps its id");
  const fees = flattenTree(tree.root).find((n) => n.title === "1. Fees");
  assert.equal(fees?.children.length, 0, "no intro for a section without sub-sections");
});

test("no intro when the sub-heading follows its heading directly", async () => {
  const doc = await parseBytes("t.md", new TextEncoder().encode("# Agreement\n\n## 1. Fees\n\nFees are due.\n"), DEFAULT_LIMITS);
  assert.equal(buildTree(doc).root.children[0]?.children.map((c) => c.title).join(), "1. Fees");
});

const node = (id: string, start: number, end: number, ps: number, pe: number, children: TreeNode[] = []): TreeNode => ({ id, title: id, level: 1, page_start: ps, page_end: pe, start, end, summary: "", title_found: true, children });

test("validateTree reports start after end, a child outside its parent, siblings out of order and uncovered pages", () => {
  const root = node("n0000", 0, 1000, 1, 4, [node("a", 0, 400, 1, 2, [node("a1", 350, 500, 2, 3)]), node("c", 600, 550, 3, 3), node("b", 400, 600, 2, 3)]);
  const issues = validateTree(root, [1, 2, 3, 4]);
  assert.ok(issues.some((i) => /\[c\] start 600 is after end 550/.test(i)), issues.join("\n"));
  assert.ok(issues.some((i) => /\[a1\] .*outside its parent a/.test(i)), issues.join("\n"));
  assert.ok(issues.some((i) => /\[b\] starts before the sibling before it \(c\)/.test(i)), issues.join("\n"));
  assert.ok(issues.some((i) => /pages covered by no section: 4/.test(i)), issues.join("\n"));
  assert.deepEqual(validateTree(node("n0000", 0, 10, 1, 1), [1]), [], "a tree with no sections has no coverage issue");
});

test("sample trees: clean where the structure is sound, and tree_issues reach tree.json and report.md", async () => {
  for (const file of ["order_form.pdf", "msa_excerpt.pdf", "two_column.pdf", "cross_page_table.pdf"]) {
    const f = FIXTURES.find((x) => x.file === file);
    assert.ok(f !== undefined);
    const doc = await parseBytes(file, f.build(), DEFAULT_LIMITS);
    assert.deepEqual(buildAll(doc, schema, "t").tree.tree_issues, [], file);
  }
  const toc = FIXTURES.find((x) => x.file === "printed_toc.pdf");
  assert.ok(toc !== undefined);
  const doc = await parseBytes(toc.file, toc.build(), DEFAULT_LIMITS);
  const built = buildAll(doc, schema, "t");
  assert.deepEqual(built.tree.tree_issues, ["pages covered by no section: 1 (the contents pages are not counted)"]);
  assert.match(renderReport(doc, built.tree, built.fields), /## Tree checks[\s\S]*pages covered by no section: 1/);
});

test("the report tells its reader about the contract, not how it was cut up for search", async () => {
  for (const f of FIXTURES.filter((x) => ["order_form.pdf", "msa_excerpt.pdf", "printed_toc.pdf", "order_form.md", "scanned.pdf"].includes(x.file))) {
    const doc = await parseBytes(f.file, f.build(), DEFAULT_LIMITS);
    const built = buildAll(doc, schema, "t");
    const report = renderReport(doc, built.tree, built.fields);
    assert.doesNotMatch(report, /tree\.json|chunk|characters a token|by its span|Parser notes/i, f.file);
    assert.doesNotMatch(report, /## Reading notes\n\n(?!- )/, `${f.file}: a heading with nothing under it`);
  }
});

test("an outline entry that points back before the previous one is reported", async () => {
  const f = FIXTURES.find((x) => x.file === "msa_excerpt.pdf");
  assert.ok(f !== undefined);
  const doc = await parseBytes(f.file, f.build(), DEFAULT_LIMITS);
  doc.outline = [doc.outline[0], doc.outline[3], doc.outline[2]].filter((e) => e !== undefined);
  assert.ok(buildTree(doc).tree_issues.some((i) => /points before the entry above it/.test(i)));
});
