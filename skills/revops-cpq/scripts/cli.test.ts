import { test } from "node:test";
import assert from "node:assert/strict";
import { readdirSync, readFileSync, statSync, writeFileSync } from "node:fs";
import { join, relative } from "node:path";
import { cli, SAMPLES, scratch } from "./test_helpers.ts";

/** Each CLI as a user runs it: one JSON document on stdout, exit 0, or {"error": ...} and exit 1. */

const sample = (name: string) => join(SAMPLES, name);

test("price, document, sign and verify on a sample quote; a tampered folder fails verification", () => {
  const dir = scratch();
  const priced = cli("price.ts", ["--catalogue", sample("products.csv"), "--rules", sample("price_rules.csv"), "--quote", sample("quote_annual.json"), "--out", join(dir, "priced")]);
  assert.equal(priced.code, 0, priced.stdout);
  assert.deepEqual([priced.json["status"], priced.json["tcv"], priced.json["acv"]], ["ready", "$43,200.00", "$43,200.00"]);
  const doc = cli("document.ts", ["--quote", join(dir, "priced", "priced_quote.json"), "--template", "order_form", "--out", join(dir, "doc")]);
  assert.equal(doc.code, 0, doc.stdout);
  for (const [role, name, email, now] of [["client", "Dana Rivers", "dana.rivers@example.com", "2026-12-02T09:00:00Z"], ["provider", "Sam Okafor", "sam.okafor@example.org", "2026-12-03T15:30:00Z"]] as const) {
    const signed = cli("sign.ts", ["--document", join(dir, "doc"), "--role", role, "--name", name, "--email", email, "--now", now, "--out", join(dir, "signed")]);
    assert.equal(signed.code, 0, signed.stdout);
  }
  assert.equal(cli("verify.ts", ["--signed", join(dir, "signed")]).code, 0);
  const md = join(dir, "signed", "document.md");
  writeFileSync(md, readFileSync(md, "utf8").replace("$43,200.00", "$34,200.00"));
  const tampered = cli("verify.ts", ["--signed", join(dir, "signed")]);
  assert.equal(tampered.code, 1);
  assert.match(String(tampered.json["error"]), /document\.md matches its manifest hash/);
});

test("document.ts refuses a quote waiting for approval, listing what waits (exit 1)", () => {
  const dir = scratch();
  assert.equal(cli("price.ts", ["--catalogue", sample("products.csv"), "--rules", sample("price_rules.csv"), "--quote", sample("quote_over_limit.json"), "--out", join(dir, "priced")]).json["status"], "needs_approval");
  const refused = cli("document.ts", ["--quote", join(dir, "priced", "priced_quote.json"), "--out", join(dir, "doc")]);
  assert.equal(refused.code, 1);
  assert.deepEqual((refused.json["approvals_pending"] as { sku: string }[]).map((one) => one.sku), ["PLAT-CORE", "TRAIN"]);
  assert.match(String(refused.json["error"]), /refused until every discount over its limit and any wording that differs from the approved template is approved/);
});

test("catalogue_check.ts reports findings as JSON and Markdown", () => {
  const dir = scratch();
  const checked = cli("catalogue_check.ts", ["--catalogue", sample("products.csv"), "--rules", sample("price_rules.csv"), "--as-of", "2026-12-01", "--out", dir]);
  assert.equal(checked.code, 0, checked.stdout);
  assert.deepEqual(checked.json["counts"], { no_list_price: 1, expired_rule: 1, inactive_in_bundle: 1, rule_names_unknown_sku: 1, tier_over_limit: 2 });
});

test("bad input exits 1 with a JSON error that says where", () => {
  const dir = scratch();
  const unknown = cli("price.ts", ["--catalogue", sample("products.csv"), "--bogus", "x"]);
  assert.deepEqual([unknown.code, /unknown option --bogus/.test(String(unknown.json["error"]))], [1, true]);
  const missing = cli("price.ts", ["--catalogue", sample("products.csv"), "--rules", sample("price_rules.csv"), "--out", dir]);
  assert.deepEqual([missing.code, missing.json["error"]], [1, "--quote is required"]);
  const quote = join(dir, "q.json");
  writeFileSync(quote, JSON.stringify({ template: "order_form", term_months: 12, lines: [{ sku: "SEAT", quantity: "ten" }] }));
  const bad = cli("price.ts", ["--catalogue", sample("products.csv"), "--rules", sample("price_rules.csv"), "--quote", quote, "--out", dir]);
  assert.deepEqual([bad.code, bad.json["error"]], [1, 'quote.lines[1].quantity: "ten" is not a decimal number (up to 12 digits, 6 after the point; commas only between thousands)']);
  const time = cli("sign.ts", ["--document", dir, "--role", "client", "--name", "A", "--email", "a@example.com", "--out", dir]);
  assert.equal(time.code, 1);
});

function files(root: string): Map<string, Buffer> {
  const out = new Map<string, Buffer>();
  const walk = (dir: string) => {
    for (const name of readdirSync(dir)) {
      const path = join(dir, name);
      if (statSync(path).isDirectory()) walk(path);
      else out.set(relative(root, path), readFileSync(path));
    }
  };
  walk(root);
  return out;
}

test("make_examples.ts writes the same bytes twice, with no absolute path in any file", () => {
  const one = scratch();
  const two = scratch();
  assert.equal(cli("make_examples.ts", ["--out", one]).code, 0);
  assert.equal(cli("make_examples.ts", ["--out", two]).code, 0);
  const first = files(one);
  const second = files(two);
  assert.deepEqual([...first.keys()].sort(), [...second.keys()].sort());
  for (const [name, bytes] of first) {
    assert.ok(bytes.equals(second.get(name)!), `${name} differs between runs`);
    assert.ok(!bytes.toString("latin1").includes(one), `${name} holds the output path`);
    assert.ok(!/\/(Users|home|private|tmp)\//.test(bytes.toString("latin1")), `${name} holds an absolute path`);
  }
  const index = JSON.parse(first.get("index.json")!.toString("utf8"));
  assert.deepEqual(Object.keys(index), ["catalogue", "annual", "three_year", "over_limit", "upgrade", "target_total", "ramp", "template_edit", "catalogue_edit"]);
  assert.equal(index.over_limit.document.refused, true);
  for (const name of ["annual", "three_year", "upgrade", "target_total", "ramp"]) assert.equal(index[name].signed.verified, true);
  assert.deepEqual([index.template_edit.applied, index.template_edit.problems, index.catalogue_edit.applied], [7, [], 4]);
});
