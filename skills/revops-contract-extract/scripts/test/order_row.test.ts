/** order_row.ts: one signed-order row for the deal desk from a parse output folder, compared with the quote when given. */
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { before, describe, test } from "node:test";

const SCRIPTS = new URL("..", import.meta.url).pathname;
const SAMPLES = new URL("../../examples-input/", import.meta.url).pathname;
const HEADER = "deal_id,order_total,currency,page,source_field,confidence,flags,document";
let dir = "";

function run(script: string, args: string[]): { code: number; json: Record<string, unknown>; stdout: string } {
  const r = spawnSync(process.execPath, [join(SCRIPTS, script), ...args], { encoding: "utf8", timeout: 60_000 });
  let json: Record<string, unknown> = {};
  try {
    json = JSON.parse(r.stdout) as Record<string, unknown>;
  } catch {
    json = { unparsable: r.stdout, stderr: r.stderr };
  }
  return { code: r.status ?? -1, json, stdout: r.stdout };
}

/** Parse a document into its own folder and return the folder. */
function parsed(input: string, name: string): string {
  const out = join(dir, name);
  const r = run("parse.ts", ["--in", input, "--out", out]);
  assert.equal(r.code, 0, r.stdout);
  return out;
}
const write = (name: string, text: string) => {
  const path = join(dir, name);
  writeFileSync(path, text);
  return path;
};
const hashes = (folder: string) => Object.fromEntries(readdirSync(folder).sort().map((f) => [f, createHash("sha256").update(readFileSync(join(folder, f))).digest("hex")]));

let pdf = "";
let md = "";
before(() => {
  dir = mkdtempSync(join(tmpdir(), "doc-extract-order-row-"));
  process.on("exit", () => rmSync(dir, { recursive: true, force: true }));
  pdf = parsed(join(SAMPLES, "order_form.pdf"), "pdf");
  md = parsed(join(SAMPLES, "order_form.md"), "md");
});

describe("order_row.ts", () => {
  test("the sample PDF gives its stated total contract value and page, and leaves the parse folder as it was", () => {
    const before = hashes(pdf);
    const csv = join(dir, "orders_pdf.csv");
    const r = run("order_row.ts", ["--doc", pdf, "--deal-id", "D-1", "--csv", csv]);
    assert.equal(r.code, 0, r.stdout);
    assert.equal(r.json["order_total"], "168000.00");
    assert.equal(r.json["currency"], "USD");
    assert.equal(r.json["page"], 1);
    assert.equal(r.json["source_field"], "total_contract_value");
    assert.equal(r.json["confidence"], "exact-label");
    assert.deepEqual(r.json["flags"], []);
    assert.equal(r.json["document"], "order_form.pdf");
    assert.equal(readFileSync(csv, "utf8"), `${HEADER}\nD-1,168000.00,USD,1,total_contract_value,exact-label,,order_form.pdf\n`);
    assert.deepEqual(hashes(pdf), before);
  });

  test("the sample Markdown has no contract value line, so it falls back to the net price table total", () => {
    const r = run("order_row.ts", ["--doc", md, "--deal-id", "D-2"]);
    assert.equal(r.code, 0, r.stdout);
    assert.equal(r.json["order_total"], "56000.00");
    assert.equal(r.json["source_field"], "net_price");
    assert.equal(r.json["page"], 1);
  });

  test("compared with a quote total: same currency within the tolerance matches, outside it does not", () => {
    const same = run("order_row.ts", ["--doc", pdf, "--deal-id", "D-1", "--quote-total", "168000", "--quote-currency", "USD"]);
    assert.equal(same.json["match"], true);
    assert.equal(same.json["difference"], "0.00");
    const off = run("order_row.ts", ["--doc", pdf, "--deal-id", "D-1", "--quote-total", "170000.00", "--quote-currency", "USD"]);
    assert.equal(off.json["match"], false);
    assert.equal(off.json["difference"], "-2000.00");
    assert.equal(off.json["quote_total"], "170000.00");
    // 168,000 against 160,000 is 8,000 off: exactly 5% of the quote total matches, 4.99% does not.
    assert.equal(run("order_row.ts", ["--doc", pdf, "--deal-id", "D-1", "--quote-total", "160000", "--quote-currency", "USD", "--tolerance-pct", "5"]).json["match"], true);
    assert.equal(run("order_row.ts", ["--doc", pdf, "--deal-id", "D-1", "--quote-total", "160000", "--quote-currency", "USD", "--tolerance-pct", "4.99"]).json["match"], false);
    assert.equal(run("order_row.ts", ["--doc", pdf, "--deal-id", "D-1", "--quote-total", "168000", "--quote-currency", "USD", "--tolerance-pct", "0"]).json["match"], true);
  });

  test("a different currency is not compared", () => {
    const r = run("order_row.ts", ["--doc", pdf, "--deal-id", "D-1", "--quote-total", "168000", "--quote-currency", "EUR"]);
    assert.equal(r.code, 0, r.stdout);
    assert.equal(r.json["match"], null);
    assert.equal(r.json["note"], "not assessed: currency mismatch");
    assert.ok(!("difference" in r.json));
  });

  test("a one-year net against a longer term is not assessed, never a mismatch; the contract's own total still is compared", () => {
    const order = (term: number, extra = ""): string => parsed(write(`y${term}${extra.length}.md`, `# Order Form\n\nTerm: ${term} months\n${extra}\n| Item | Annual fee |\n|---|---|\n| Looms module | $24,000.00 |\n| Net total | $24,000.00 |\n`), `y${term}${extra.length}`);
    const against = (doc: string, total: string) => run("order_row.ts", ["--doc", doc, "--deal-id", "D-9", "--quote-total", total, "--quote-currency", "USD"]).json;
    const long = against(order(36), "72000");
    assert.equal(long["match"], null);
    assert.match(String(long["note"]), /not assessed/);
    assert.equal(against(order(12), "72000")["match"], false, "a one-year term has only one year to be");
    assert.equal(against(order(36, "\nTotal contract value: $70,000.00\n"), "72000")["match"], false, "the contract's own total is the whole term");
  });
  test("reads the TCV from a CPQ priced_quote.json", () => {
    const quote = write("priced_quote.json", JSON.stringify({ format: "revops-cpq/priced-quote@1", quote: { currency: "USD" }, priced: { totals: { tcv: "$168,840.00", tcv_minor: "16884000" } } }));
    const r = run("order_row.ts", ["--doc", pdf, "--deal-id", "D-1", "--quote", quote]);
    assert.equal(r.code, 0, r.stdout);
    assert.equal(r.json["quote_total"], "168840.00");
    assert.equal(r.json["quote_currency"], "USD");
    assert.equal(r.json["match"], true, "840 off is within 0.5% of 168,840");
    assert.equal(run("order_row.ts", ["--doc", pdf, "--deal-id", "D-1", "--quote", write("bad.json", "{\"format\": \"other\"}")]).code, 1);
  });

  test("no total in the document: a blank total flagged not_found, never computed", () => {
    const none = parsed(write("letter.md", "# Letter\n\nThanks for the call. We will send the paperwork soon.\n"), "none");
    const csv = join(dir, "orders_none.csv");
    const r = run("order_row.ts", ["--doc", none, "--deal-id", "D-3", "--csv", csv, "--quote-total", "100", "--quote-currency", "USD"]);
    assert.equal(r.code, 0, r.stdout);
    assert.equal(r.json["order_total"], null);
    assert.deepEqual(r.json["flags"], ["not_found"]);
    assert.equal(r.json["match"], null);
    assert.equal(readFileSync(csv, "utf8"), `${HEADER}\nD-3,,,,,,not_found,letter.md\n`);
  });

  test("an unread document (scan, encryption) is flagged not_assessed, never not_found", () => {
    for (const name of ["scanned.pdf", "encrypted.pdf"]) {
      const doc = parsed(join(SAMPLES, name), `unread_${name}`);
      const csv = join(dir, `orders_${name}.csv`);
      const r = run("order_row.ts", ["--doc", doc, "--deal-id", "D-5", "--csv", csv, "--quote-total", "100", "--quote-currency", "USD"]);
      assert.equal(r.code, 0, r.stdout);
      assert.equal(r.json["order_total"], null);
      assert.deepEqual(r.json["flags"], ["not_assessed"]);
      assert.equal(r.json["match"], null);
      assert.equal(r.json["note"], "not assessed: order total not assessed");
      assert.equal(readFileSync(csv, "utf8"), `${HEADER}\nD-5,,,,,,not_assessed,${name}\n`);
    }
  });

  test("conflicting totals and weak flags are carried, joined by ;", () => {
    const doc = parsed(write("amended.md", "# Order\n\nTotal Contract Value: $100,000.00\n\n# Amendment 1\n\nTotal Contract Value: $120,000.00\n"), "amended");
    const r = run("order_row.ts", ["--doc", doc, "--deal-id", "D-4"]);
    assert.equal(r.json["order_total"], "100000.00");
    assert.ok((r.json["flags"] as string[]).includes("conflict"), JSON.stringify(r.json));
  });

  test("CSV cells a spreadsheet would run get a leading quote; numbers stay numbers; appending keeps one header", () => {
    const csv = join(dir, "orders_guard.csv");
    assert.equal(run("order_row.ts", ["--doc", pdf, "--deal-id", "=HYPERLINK(\"x\")", "--csv", csv]).code, 0);
    assert.equal(run("order_row.ts", ["--doc", pdf, "--deal-id", "@SUM(A1)", "--csv", csv]).code, 0);
    assert.equal(run("order_row.ts", ["--doc", pdf, "--deal-id", "-1+2", "--csv", csv]).code, 0);
    assert.equal(run("order_row.ts", ["--doc", pdf, "--deal-id", "\tD,5", "--csv", csv]).code, 0);
    const lines = readFileSync(csv, "utf8").trimEnd().split("\n");
    assert.equal(lines[0], HEADER);
    assert.equal(lines.filter((l) => l === HEADER).length, 1);
    assert.equal(lines[1], "\"'=HYPERLINK(\"\"x\"\")\",168000.00,USD,1,total_contract_value,exact-label,,order_form.pdf");
    assert.equal(lines[2], "'@SUM(A1),168000.00,USD,1,total_contract_value,exact-label,,order_form.pdf");
    assert.equal(lines[3], "'-1+2,168000.00,USD,1,total_contract_value,exact-label,,order_form.pdf");
    assert.equal(lines[4], "\"'\tD,5\",168000.00,USD,1,total_contract_value,exact-label,,order_form.pdf");
    const other = write("other.csv", "deal_id,amount\nX,1\n");
    const refused = run("order_row.ts", ["--doc", pdf, "--deal-id", "D-1", "--csv", other]);
    assert.equal(refused.code, 1);
    assert.match(String(refused.json["error"]), /header/);
    assert.equal(readFileSync(other, "utf8"), "deal_id,amount\nX,1\n");
  });

  test("bad flags fail cleanly", () => {
    assert.equal(run("order_row.ts", ["--doc", pdf]).code, 1);
    assert.equal(run("order_row.ts", ["--doc", pdf, "--deal-id", "D", "--quote-total", "100"]).code, 1, "needs --quote-currency");
    assert.equal(run("order_row.ts", ["--doc", pdf, "--deal-id", "D", "--quote-total", "1e5", "--quote-currency", "USD"]).code, 1);
    assert.equal(run("order_row.ts", ["--doc", pdf, "--deal-id", "D", "--quote-total", "100", "--quote-currency", "usd"]).code, 1);
    assert.equal(run("order_row.ts", ["--doc", pdf, "--deal-id", "D", "--quote-total", "100", "--quote-currency", "USD", "--tolerance-pct", "-1"]).code, 1);
    assert.equal(run("order_row.ts", ["--doc", join(dir, "absent"), "--deal-id", "D"]).code, 1);
  });
});
