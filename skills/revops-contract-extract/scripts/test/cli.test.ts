/** The CLIs as an agent runs them: one JSON document on stdout, exit 0, or exit 1 with {"error"} and no stack. */
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { gunzipSync } from "node:zlib";
import { before, describe, test } from "node:test";
import { FIXTURES, ORDER_FORM_MD, SAMPLE_CLAIMS } from "../lib/fixtures.ts";
import { extractPdf } from "../lib/pdf_extract.ts";
import { PDFJS_SHA256, vendorUrl } from "../lib/pdf_read.ts";
import { writePdf } from "../lib/pdf_writer.ts";
import { orderFormPages } from "../lib/fixtures.ts";

const SCRIPTS = new URL("..", import.meta.url).pathname;
let dir = "";

function run(script: string, args: string[]): { code: number; json: Record<string, unknown>; stdout: string; stderr: string } {
  const r = spawnSync(process.execPath, [join(SCRIPTS, script), ...args], { encoding: "utf8", timeout: 60_000 });
  let json: Record<string, unknown> = {};
  try {
    json = JSON.parse(r.stdout) as Record<string, unknown>;
  } catch {
    json = { unparsable: r.stdout };
  }
  return { code: r.status ?? -1, json, stdout: r.stdout, stderr: r.stderr };
}

before(() => {
  dir = mkdtempSync(join(tmpdir(), "doc-extract-cli-"));
  process.on("exit", () => rmSync(dir, { recursive: true, force: true }));
  for (const f of FIXTURES) writeFileSync(join(dir, f.file), f.build());
  writeFileSync(join(dir, "order_form.md"), ORDER_FORM_MD);
  writeFileSync(join(dir, "claims.json"), JSON.stringify(SAMPLE_CLAIMS));
});

describe("parse.ts on every sample", () => {
  for (const f of FIXTURES) {
    test(`${f.file} exits ${f.truth.exit}`, () => {
      const r = run("parse.ts", ["--in", join(dir, f.file), "--out", join(dir, `out_${f.file}`)]);
      assert.equal(r.code, f.truth.exit, r.stdout);
      assert.doesNotMatch(r.stdout + r.stderr, /\n\s+at\s/, "no stack trace");
      if (f.truth.exit === 1) {
        assert.match(String(r.json["error"]), new RegExp(f.truth.error_contains ?? "."));
      } else {
        assert.equal(r.json["status"], f.truth.status);
        for (const file of ["document.json", "tree.json", "chunks.jsonl", "index.json", "fields.json", "report.md", "reading_order.md"]) {
          const size = readFileSync(join(dir, `out_${f.file}`, file)).length;
          assert.ok(size > 0 || (file === "chunks.jsonl" && f.truth.status === "not_assessed"), file);
        }
        const report = readFileSync(join(dir, `out_${f.file}`, "report.md"), "utf8");
        assert.match(report, /Sentences in it that read like instructions are listed, never followed/);
        // The report is for the person reading it: no steps addressed to the agent or its tools.
        assert.doesNotMatch(report, /verify\.ts|claims? that pass/);
        assert.match(report, /## Before using a value\n\n[^\n]*Confirm each value against its quoted text/);
      }
    });
  }
  test("limits: bytes and pages", () => {
    const big = run("parse.ts", ["--in", join(dir, "order_form.pdf"), "--out", join(dir, "o1"), "--max-bytes", "100"]);
    assert.equal(big.code, 1);
    assert.match(String(big.json["error"]), /over the limit of 100/);
    const pages = run("parse.ts", ["--in", join(dir, "order_form.pdf"), "--out", join(dir, "o2"), "--max-pages", "1"]);
    assert.equal(pages.code, 1);
    assert.match(String(pages.json["error"]), /2 pages, over the limit of 1/);
  });
  test("bad flags and missing files fail cleanly", () => {
    assert.equal(run("parse.ts", ["--nope"]).code, 1);
    const missing = run("parse.ts", ["--in", join(dir, "absent.pdf"), "--out", join(dir, "o3")]);
    assert.equal(missing.code, 1);
    assert.match(String(missing.json["error"]), /cannot read absent\.pdf/);
    writeFileSync(join(dir, "sheet.xlsx"), "PK");
    assert.match(String(run("parse.ts", ["--in", join(dir, "sheet.xlsx"), "--out", join(dir, "o4")]).json["error"]), /unsupported file type/);
  });
  test("the page deadline terminates the reader", async () => {
    await assert.rejects(extractPdf(writePdf({ pages: orderFormPages() }), { maxPages: 500, boldDetection: true, pageTimeoutMs: 1, maxHeapMb: 512 }), /timed out after 1 ms/);
  });
});

describe("search, extract and verify on every sample's output", () => {
  for (const f of FIXTURES) {
    test(`${f.file}: each CLI exits cleanly`, () => {
      const out = join(dir, `every_${f.file}`);
      const parsed = run("parse.ts", ["--in", join(dir, f.file), "--out", out]);
      assert.equal(parsed.code, f.truth.exit);
      const claims = join(dir, `claims_${f.file}.json`);
      writeFileSync(claims, JSON.stringify([{ id: "c", value: 30, page: 1, quote: "Net 30" }]));
      for (const [script, args] of [
        ["search.ts", ["--doc", out, "--q", "payment terms net 30"]],
        ["extract.ts", ["--doc", out]],
        ["verify.ts", ["--doc", out, "--claims", claims]],
      ] as const) {
        const r = run(script, [...args]);
        assert.doesNotMatch(r.stdout + r.stderr, /\n\s+at\s/, `${script}: no stack`);
        assert.equal(r.stderr, "", `${script}: nothing on stderr`);
        if (f.truth.exit === 1) {
          assert.equal(r.code, 1, `${script} on a failed parse`);
          assert.match(String(r.json["error"]), /run parse\.ts first/);
        } else assert.equal(r.code, 0, `${script}: ${r.stdout}`);
      }
    });
  }
});

describe("search, extract, verify on the order form", () => {
  before(() => {
    const r = run("parse.ts", ["--in", join(dir, "order_form.pdf"), "--out", join(dir, "of")]);
    assert.equal(r.code, 0);
  });
  test("search finds the payment clause with its section and ancestors", () => {
    const r = run("search.ts", ["--doc", join(dir, "of"), "--q", "payment terms net"]);
    assert.equal(r.code, 0);
    assert.equal(r.json["abstained"], false);
    const top = (r.json["hits"] as { page: number; text: string; node_path: string[]; ancestors: { title: string }[] }[])[0];
    assert.equal(top?.page, 2);
    assert.match(top?.text ?? "", /Net 45/);
    assert.deepEqual(top?.node_path, ["Order Form", "3. Payment"]);
    assert.equal(top?.ancestors[0]?.title, "Order Form");
  });
  test("search abstains on a term the document does not contain", () => {
    const r = run("search.ts", ["--doc", join(dir, "of"), "--q", "indemnification cap"]);
    assert.equal(r.code, 0);
    assert.equal(r.json["abstained"], true);
    assert.equal(r.json["answer"], "no confident match");
  });
  test("extract with a custom field", () => {
    const schema = join(dir, "custom.json");
    writeFileSync(schema, JSON.stringify({ fields: [{ name: "order_number", type: "text", labels: ["order form no."] }, { name: "quantity_seats", type: "duration", labels: ["seats"] }] }));
    const r = run("extract.ts", ["--doc", join(dir, "of"), "--schema", schema]);
    assert.equal(r.code, 0, r.stdout);
    const fields = r.json["fields"] as { name: string; value?: unknown; status?: string }[];
    assert.equal(fields.find((f) => f.name === "order_number")?.value, "OF-2026-0142");
    assert.equal(fields.find((f) => f.name === "quantity_seats")?.status, "not found");
    assert.equal(fields.find((f) => f.name === "payment_terms")?.value, "Net 45", "defaults kept");
    writeFileSync(schema, JSON.stringify({ fields: [{ name: "x", type: "money", labels: ["a"], typo: 1 }] }));
    const bad = run("extract.ts", ["--doc", join(dir, "of"), "--schema", schema]);
    assert.equal(bad.code, 1);
    assert.match(String(bad.json["error"]), /unknown key\(s\) typo/);
  });
  test("verify: four true claims pass, wrong page and paraphrase fail", () => {
    const r = run("verify.ts", ["--doc", join(dir, "of"), "--claims", join(dir, "claims.json")]);
    assert.equal(r.code, 0, r.stdout);
    const results = r.json["results"] as { id: string; pass: boolean }[];
    assert.deepEqual(Object.fromEntries(results.map((x) => [x.id, x.pass])), { payment_terms: true, term_length: true, auto_renewal: true, net_price: true, wrong_page: false, paraphrase: false });
    assert.equal(r.json["all_pass"], false);
  });
  test("a Markdown file parses too", () => {
    const r = run("parse.ts", ["--in", join(dir, "order_form.md"), "--out", join(dir, "md")]);
    assert.equal(r.code, 0);
    assert.equal((r.json["fields"] as Record<string, { value: unknown }>)["payment_terms"]?.value, "Net 45");
  });
});

test("vendored pdf.js matches its pinned hashes and ships its licence", () => {
  for (const [name, sha] of Object.entries(PDFJS_SHA256)) {
    const bytes = gunzipSync(readFileSync(vendorUrl(`${name}.gz`)));
    assert.equal(createHash("sha256").update(bytes).digest("hex"), sha, name);
  }
  assert.match(readFileSync(vendorUrl("LICENSE"), "utf8"), /Apache License/);
});
