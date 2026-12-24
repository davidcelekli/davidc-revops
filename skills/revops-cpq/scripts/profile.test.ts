import { test } from "node:test";
import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { join, resolve } from "node:path";
import { spawnSync } from "node:child_process";
import { cli, SAMPLES, scratch, writeJson } from "./test_helpers.ts";
import { SKILL_DIR } from "./lib/pipeline.ts";
import { GUIDANCE_PATH, readProfile, render, tailor } from "./lib/profile.ts";

/** --profile on the catalogue check, and lib/profile.ts against the shared Python helper it ports. */

const BIG = { company: "Large field-sales company", segments: { size: "enterprise", motion: "field-sales", pricing_model: "seat-subscription", deal_complexity: "complex-deal", data_sensitivity: "sensitive-data" } };
const SMALL = { company: "Small product-led company", segments: { size: "smb", motion: "plg", pricing_model: "usage-based", deal_complexity: "simple-deal", offering: "api-product" } };
const RENEWALS = { pricing: "usage", motion: "sales-led", segment: "mid-market" };
const ARGS = ["--catalogue", join(SAMPLES, "products.csv"), "--rules", join(SAMPLES, "price_rules.csv"), "--as-of", "2026-12-01"];
// the shared helper, where the repository has it (a skill installed on its own does not)
const PYTHON_HELPER = resolve(SKILL_DIR, "..", "revops-complete-audit", "scripts", "revops_profile.py");

function runWith(profile: unknown): { dir: string; out: string; result: ReturnType<typeof cli> } {
  const dir = scratch();
  const out = join(dir, "out");
  const result = cli("catalogue_check.ts", [...ARGS, "--profile", writeJson(dir, "profile.json", profile), "--out", out]);
  return { dir, out, result };
}

test("--profile puts the section under the report's title and writes profile_tailoring.json", () => {
  const { out, result } = runWith(BIG);
  assert.equal(result.code, 0, result.stdout);
  assert.ok((result.json["files"] as string[]).includes("profile_tailoring.json"));
  const report = readFileSync(join(out, "catalogue_report.md"), "utf8");
  const lines = report.split("\n");
  assert.ok(lines[0]!.startsWith("# "));
  assert.equal(lines[2], "## For a company like this");
  assert.match(report, /Profile: Large field-sales company: size Enterprise; motion Field sales;/);
  assert.match(report, /What was adapted: /);
  assert.doesNotMatch(report.split("## For a company like this")[1]!.split("\n## ")[0]!, /--[a-z]|revops-|\.md\b|\.json\b/);
  const tailoring = JSON.parse(readFileSync(join(out, "profile_tailoring.json"), "utf8")) as Record<string, unknown>;
  assert.equal(tailoring["skill"], "revops-cpq");
  assert.ok((tailoring["lines"] as unknown[]).length <= 4);
});

test("two profiles lead with different wiki lines or cases for the same run", () => {
  const big = runWith(BIG);
  const guidance = JSON.parse(readFileSync(GUIDANCE_PATH, "utf8"));
  const small = tailor(readProfile(SMALL), guidance, big.out);
  const bigJson = JSON.parse(readFileSync(join(big.out, "profile_tailoring.json"), "utf8"));
  assert.notDeepEqual([bigJson.lines, bigJson.cases], [small["lines"], small["cases"]]);
  for (const line of small["lines"] as { segments: string[] }[]) assert.ok(line.segments.every((s) => ["smb", "plg", "usage-based", "simple-deal", "api-product"].includes(s)));
});

test("without --profile the report and files are as before", () => {
  const dir = scratch();
  const plain = cli("catalogue_check.ts", [...ARGS, "--out", join(dir, "out")]);
  assert.equal(plain.code, 0, plain.stdout);
  assert.deepEqual(plain.json["files"], ["catalogue_report.md", "catalogue_check.json"]);
  assert.ok(!existsSync(join(dir, "out", "profile_tailoring.json")));
  assert.doesNotMatch(readFileSync(join(dir, "out", "catalogue_report.md"), "utf8"), /For a company like this/);
});

test("a bad profile stops the run before anything is written; null axes, titles and paths read as the audit reads them", () => {
  for (const bad of [{ segments: { size: "plg" } }, { segments: { colour: "red" } }, { company: "x" }, []]) {
    const { out, result } = runWith(bad);
    assert.equal(result.code, 1, result.stdout);
    assert.match(String(result.json["error"]), /^profile: /);
    assert.ok(!existsSync(out));
  }
  const nullAxis = readProfile({ segments: { size: "smb", motion: null } });
  assert.deepEqual([nullAxis.shape, nullAxis.client], ["audit", { size: ["smb"] }]);
  assert.ok(nullAxis.not_given.includes("motion"));
  const titles = readProfile({ segments: { size: "Mid-market", motion: ["plg", null], pricing_model: "/segments/usage-based.md", offering: "segments/api-product.md" } });
  assert.deepEqual(titles.client, { size: ["mid-market"], motion: ["plg"], model: ["usage-based"], offering: ["api-product"] });
  const unknown = runWith({ company: "Acme", segments: { size: null, motion: [null, ""] } });
  assert.equal(unknown.result.code, 0, unknown.result.stdout);
  assert.deepEqual(unknown.result.json["files"], ["catalogue_report.md", "catalogue_check.json"]);
  assert.ok(!existsSync(join(unknown.out, "profile_tailoring.json")));
  assert.doesNotMatch(readFileSync(join(unknown.out, "catalogue_report.md"), "utf8"), /For a company like this/);
  const renewals = readProfile(RENEWALS);
  assert.deepEqual(renewals.client, { size: ["mid-market"], model: ["usage-based"] });
  assert.equal(renewals.dropped.length, 1);
});

test("matches the shared Python helper on the same run, for several profiles", { skip: !existsSync(PYTHON_HELPER) || spawnSync("python3", ["--version"]).status !== 0 }, () => {
  const run = runWith(BIG);
  assert.equal(run.result.code, 0, run.result.stdout);
  const guidance = JSON.parse(readFileSync(GUIDANCE_PATH, "utf8"));
  const profiles = [BIG, SMALL, RENEWALS, { segments: { size: "mid-market", motion: null, pricing: ["hybrid-pricing"] } }, { segments: { offering: "professional-services" } }, { segments: { size: "Enterprise", motion: ["field-sales", null], pricing_model: "segments/seat-subscription.md" } }];
  const script = [
    "import json, sys",
    "sys.path.insert(0, sys.argv[1])",
    "import revops_profile as rp",
    "profiles, guidance_path, out = json.loads(sys.argv[2]), sys.argv[3], sys.argv[4]",
    "g = json.load(open(guidance_path, encoding='utf-8'))",
    "res = []",
    "for p in profiles:",
    "    t = rp.tailor(rp.read(p), g, out)",
    "    res.append({'result': json.loads(json.dumps(t)), 'section': rp.render(t)})",
    "print(json.dumps(res))",
  ].join("\n");
  const py = spawnSync("python3", ["-I", "-c", script, resolve(PYTHON_HELPER, ".."), JSON.stringify(profiles), GUIDANCE_PATH, run.out], { encoding: "utf8" });
  assert.equal(py.status, 0, py.stderr);
  const expected = JSON.parse(py.stdout) as { result: Record<string, unknown>; section: string }[];
  profiles.forEach((p, i) => {
    const mine = tailor(readProfile(p), guidance, run.out);
    assert.deepEqual(JSON.parse(JSON.stringify(mine)), expected[i]!.result, `profile ${i}`);
    assert.equal(render(mine), expected[i]!.section, `profile ${i} section`);
  });
  const written = JSON.parse(readFileSync(join(run.out, "profile_tailoring.json"), "utf8"));
  assert.deepEqual(written, expected[0]!.result);
});
