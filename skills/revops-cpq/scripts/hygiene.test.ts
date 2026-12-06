import { test } from "node:test";
import assert from "node:assert/strict";
import { join } from "node:path";
import { readFileSync } from "node:fs";
import { catalogueCheck } from "./lib/pipeline.ts";
import { scratch, writeText } from "./test_helpers.ts";

/** The catalogue and rule check: each kind of finding from a small catalogue built to have it. */

const PRODUCTS = `sku,name,family,description,list_price,unit,billing,active,currency
A,Product A,core,,100,unit,recurring,true,
A,Product A again,core,,90,unit,recurring,true,
B,Product B,core,,,unit,recurring,true,
C,Old product,core,,50,unit,recurring,false,
D,Product D,other,,200,unit,recurring,true,
`;
const rule = (name: string, kind: string, skus: string, families: string, config: unknown, extra = { starts: "", ends: "", active: "true" }) =>
  `${name},${kind},"${skus}",${families},0,${extra.active},${extra.starts},${extra.ends},"${JSON.stringify(config).replace(/"/g, '""')}"`;
const RULES = [
  "name,kind,skus,families,priority,active,starts_on,ends_on,config",
  rule("Tiers one", "volume_tier", "A", "", { tiers: [{ from: "1", unit_price: "100" }, { from: "10", unit_price: "60" }] }),
  rule("Tiers two", "volume_tier", "A", "", { tiers: [{ from: "1", unit_price: "95" }, { from: "1", unit_price: "90" }] }),
  rule("Gap bands", "volume_tier", "D", "", { mode: "graduated", tiers: [{ from: "5", unit_price: "200" }, { from: "10", unit_price: "250" }] }),
  rule("Zero bands", "volume_tier", "B", "", { mode: "graduated", tiers: [{ from: "0", unit_price: "10" }, { from: "11", unit_price: "5" }] }),
  rule("Term", "term_discount", "", "core", { min_months: 12, discount_percent: "10" }),
  rule("Limit core", "discount_limit", "", "core", { max_percent: "25" }),
  rule("Bundle old", "bundle", "", "", { skus: ["A", "C"], discount_percent: "5" }),
  rule("Ghost", "minimum", "GHOST", "nofamily", { min_quantity: "1" }),
  rule("Old promo", "term_discount", "", "core", { min_months: 1, discount_percent: "5" }, { starts: "2025-01-01", ends: "2025-02-01", active: "true" }),
  rule("Backwards", "year_uplift", "", "", { percent: "3" }, { starts: "2026-06-01", ends: "2026-01-01", active: "true" }),
  rule("Broken", "discount_limit", "", "", { max: "10" }),
  rule("Other promo", "term_discount", "", "other", { min_months: 12, discount_percent: "5" }),
].join("\n");

test("finds duplicate SKUs, missing list prices, broken and dated rules, unknown SKUs, tier problems and tier prices past the limit", () => {
  const dir = scratch();
  const result = catalogueCheck({ catalogue: writeText(dir, "p.csv", PRODUCTS), rules: writeText(dir, "r.csv", RULES), asOf: "2026-12-01", out: join(dir, "out") });
  assert.deepEqual(result["counts"], {
    duplicate_sku: 1, no_list_price: 1, rule_does_not_read: 1, expired_rule: 2, rule_dates_reversed: 1, rule_names_unknown_sku: 1,
    rule_names_unknown_family: 1, inactive_in_bundle: 1, overlapping_tiers: 2, tier_gap: 1, tier_starts_at_zero: 1, tier_price_rises: 1, tier_over_limit: 1, no_discount_limit: 1,
  });
  const written = JSON.parse(readFileSync(join(dir, "out", "catalogue_check.json"), "utf8"));
  const over = written.findings.find((one: { check: string }) => one.check === "tier_over_limit");
  // Tier price 60 against list 100, with the 10% term and 5% bundle discounts: 60 x 0.85 = 51, 49% off list, above the 25% limit,
  // so every quote at that volume waits for approval.
  assert.match(over.detail, /a tier price of 60 against a list price of 100, with term 10% \+ bundle 5%, 49.00% off list, above the 25% limit .*waits for approval/);
  assert.match(written.findings.find((one: { check: string }) => one.check === "tier_starts_at_zero").detail, /starts at 0.*read as 1/);
  assert.match(written.findings.find((one: { check: string }) => one.check === "rule_does_not_read").detail, /unknown key "max"/);
  const report = readFileSync(join(dir, "out", "catalogue_report.md"), "utf8");
  assert.match(report, /## Recommendation candidates/);
  assert.match(report, /- \*\*this week:\*\* Cover every product the rules discount with an approval limit.*\*\*\(decision for you\)\*\*\. Why: .*Measure: .*Owner: .*Effort: M\./);
  assert.match(report, /- \*\*this week:\*\* Make the volume tier prices and the discount limits agree/);
});

test("a clean catalogue has no findings", () => {
  const dir = scratch();
  const products = "sku,name,list_price\nA,Product A,100\n";
  const rules = `name,kind,skus,families,priority,active,starts_on,ends_on,config\n${rule("Limit", "discount_limit", "", "", { max_percent: "20" })}\n`;
  const result = catalogueCheck({ catalogue: writeText(dir, "p.csv", products), rules: writeText(dir, "r.csv", rules), asOf: "2026-12-01", out: join(dir, "out") });
  assert.deepEqual([result["findings"], result["recommendations"]], [0, 0]);
});
