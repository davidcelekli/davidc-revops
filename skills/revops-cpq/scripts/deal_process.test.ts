import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { makeDocument, price, sign, verify } from "./lib/pipeline.ts";
import { businessHours } from "./lib/policy.ts";
import { cli, readyQuote, SAMPLES, scratch, writeJson } from "./test_helpers.ts";

/**
 * The optional deal-process inputs: the CRM opportunity on a quote, an opt-in policy (require an opportunity, warn on
 * a discount at an early stage, the approval service level), and approval request and decision times. Every one is
 * optional: without them every output is byte for byte what it was.
 */

type Pending = { year: string; sku: string; discount_percent: string; approver?: string };
type Turn = { sku: string; business_hours: number | null; sla_business_hours: number; within_sla: boolean | null; note?: string };

function runner() {
  const dir = scratch();
  let n = 0;
  return (quote: Record<string, unknown>, policy?: unknown) => {
    n += 1;
    const out = join(dir, `out${n}`);
    const policyPath = policy === undefined ? undefined : writeJson(dir, `policy${n}.json`, policy);
    const result = price({ catalogue: join(SAMPLES, "products.csv"), rules: join(SAMPLES, "price_rules.csv"), quote: writeJson(dir, `quote${n}.json`, quote), ...(policyPath === undefined ? {} : { policy: policyPath }), out });
    const file = (name: string) => readFileSync(join(out, name), "utf8");
    return { result, out, policyPath, priced: JSON.parse(file("priced_quote.json")) as Record<string, unknown>, file };
  };
}

/** A quote with one discount over the limit, and the approval it needs (approved by a title that ranks high enough). */
function discounted(run: ReturnType<typeof runner>, extra: Record<string, unknown> = {}) {
  const base = readyQuote({ lines: [{ sku: "PLAT-CORE", quantity: "1", discount_percent: "25" }, { sku: "SEAT", quantity: "20" }], ...extra });
  const first = run(base);
  const need = (first.result["approvals_pending"] as Pending[])[0]!;
  assert.ok(need, "the 25% discount waits for approval");
  const approval = { year: need.year, sku: need.sku, discount_percent: need.discount_percent, by: "Alex Approver", role: "CFO", quote_hash: first.result["quote_hash"] as string };
  return { base, need, approval };
}

test("businessHours counts Mon-Fri 09:00-17:00 on the requester's clock", () => {
  assert.deepEqual(businessHours("2026-12-04T16:00:00", "2026-12-07T10:00:00"), { hours: 2 }); // Fri 16:00 -> Mon 10:00
  assert.deepEqual(businessHours("2026-12-07T09:00:00", "2026-12-07T17:00:00"), { hours: 8 });
  assert.deepEqual(businessHours("2026-12-05T10:00:00", "2026-12-06T18:00:00"), { hours: 0 }); // a weekend
  assert.deepEqual(businessHours("2026-12-07T08:00:00", "2026-12-07T09:30:00"), { hours: 0.5 });
  // Offsets: decided_at is read on requested_at's clock. 14:00Z is 09:00 at -05:00.
  assert.deepEqual(businessHours("2026-12-07T09:00:00-05:00", "2026-12-07T15:00:00Z"), { hours: 1 });
  assert.deepEqual(businessHours("2026-12-07T09:00:00+01:00", "2026-12-07T10:00:00+01:00"), { hours: 1 });
  assert.deepEqual(businessHours("2026-12-07T09:00:00Z", "2026-12-07T10:00:00"), { not_assessed: "not assessed: mixed time zones" });
  assert.deepEqual(businessHours("2026-12-07T12:00:00", "2026-12-07T10:00:00"), { not_assessed: "not assessed: decided before requested" });
});

test("no opportunity, no times and no policy: the outputs do not change, and an empty policy changes nothing", () => {
  const run = runner();
  const plain = run(readyQuote());
  const empty = run(readyQuote(), {});
  for (const name of ["priced_quote.json", "quote_report.md", "quote.json"]) assert.equal(empty.file(name), plain.file(name), name);
  // The default shape, pinned: no new key in priced_quote.json or document.json, no new report section.
  assert.deepEqual(Object.keys(plain.priced), ["format", "status", "quote", "template", "priced", "services", "approvals_pending", "missing_values", "problems", "rules_not_read", "changes_applied", "quote_hash", "terms_hash", "wording_hash", "wording", "approvals_refused", "before_you_send", "lint_warnings", "lint_scope"]);
  assert.doesNotMatch(plain.file("quote_report.md"), /CRM opportunity|Approval turnaround|early_discount/);
  assert.ok(!("opportunity_id" in (plain.priced["quote"] as Record<string, unknown>)));
  const docA = makeDocument({ quote: join(plain.out, "priced_quote.json"), out: join(plain.out, "doc") });
  const docB = makeDocument({ quote: join(empty.out, "priced_quote.json"), policy: empty.policyPath!, out: join(empty.out, "doc") });
  assert.deepEqual(docB, { ...docA, out: join(empty.out, "doc") });
  assert.equal(readFileSync(join(empty.out, "doc", "document.json"), "utf8"), readFileSync(join(plain.out, "doc", "document.json"), "utf8"));
  assert.deepEqual(Object.keys(JSON.parse(readFileSync(join(plain.out, "doc", "document.json"), "utf8")) as object), ["format", "title", "template", "date", "roles", "signatories", "files", "replaced_characters", "wording"]);
});

test("opportunity_id and opportunity_stage are carried into priced_quote.json and document.json", () => {
  const run = runner();
  const plain = run(readyQuote());
  const linked = run(readyQuote({ opportunity_id: "OPP-0042", opportunity_stage: "Negotiation" }));
  assert.equal(linked.priced["opportunity_id"], "OPP-0042");
  assert.equal(linked.priced["opportunity_stage"], "Negotiation");
  assert.equal(linked.result["quote_hash"], plain.result["quote_hash"], "the opportunity does not move the quote hash");
  assert.match(linked.file("quote_report.md"), /OPP-0042/);
  makeDocument({ quote: join(linked.out, "priced_quote.json"), out: join(linked.out, "doc") });
  const manifest = JSON.parse(readFileSync(join(linked.out, "doc", "document.json"), "utf8")) as Record<string, unknown>;
  assert.equal(manifest["opportunity_id"], "OPP-0042");
  assert.equal(manifest["opportunity_stage"], "Negotiation");
  assert.throws(() => run(readyQuote({ opportunity_id: "" })), /opportunity_id/);
});

test("require_opportunity_id blocks a quote with no opportunity, in price.ts and document.ts, only when asked", () => {
  const run = runner();
  const policy = { require_opportunity_id: true };
  const missing = run(readyQuote(), policy);
  assert.equal(missing.result["status"], "problems");
  assert.ok((missing.result["problems"] as string[]).some((one) => /opportunity_id/.test(one)));
  assert.throws(() => makeDocument({ quote: join(missing.out, "priced_quote.json"), out: join(missing.out, "doc") }), /refused/);
  // Priced without the policy, the document step still refuses when it is given the policy.
  const unpoliced = run(readyQuote());
  assert.equal(unpoliced.result["status"], "ready");
  assert.throws(() => makeDocument({ quote: join(unpoliced.out, "priced_quote.json"), policy: missing.policyPath!, out: join(unpoliced.out, "doc") }), /refused/);
  const linked = run(readyQuote({ opportunity_id: "OPP-7" }), policy);
  assert.equal(linked.result["status"], "ready");
  makeDocument({ quote: join(linked.out, "priced_quote.json"), policy: linked.policyPath!, out: join(linked.out, "doc") });
});

test("early_discount: a discount or an agreed price below list at an early stage warns; later stages and no stage do not", () => {
  const run = runner();
  const policy = { early_stages: ["Discovery", "qualification"] };
  const warned = (quote: Record<string, unknown>) => (run(quote, policy).priced["priced"] as { warnings: string[] }).warnings.filter((one) => one.startsWith("early_discount"));
  const discountLines = [{ sku: "PLAT-CORE", quantity: "1", discount_percent: "10" }, { sku: "SEAT", quantity: "20" }];
  assert.equal(warned(readyQuote({ lines: discountLines, opportunity_stage: "QUALIFICATION" })).length, 1);
  assert.match(warned(readyQuote({ lines: discountLines, opportunity_stage: "discovery" }))[0]!, /Ebsta/);
  assert.equal(warned(readyQuote({ lines: [{ sku: "PLAT-CORE", quantity: "1", unit_price: "1" }], opportunity_stage: "Discovery" })).length, 1, "agreed price below list");
  assert.equal(warned(readyQuote({ lines: [{ sku: "PLAT-CORE", quantity: "1", total: "1000" }], opportunity_stage: "Discovery" })).length, 1, "agreed total below list");
  assert.equal(warned(readyQuote({ lines: discountLines, opportunity_stage: "Negotiation" })).length, 0);
  assert.equal(warned(readyQuote({ lines: discountLines })).length, 0, "no stage given");
  assert.equal(warned(readyQuote({ opportunity_stage: "Discovery" })).length, 0, "no discount");
  // Without early_stages in the policy nothing is said.
  assert.equal((run(readyQuote({ lines: discountLines, opportunity_stage: "Discovery" })).priced["priced"] as { warnings: string[] }).warnings.filter((one) => one.startsWith("early_discount")).length, 0);
});

test("request and decision times do not move quote_hash or the approval binding", () => {
  const run = runner();
  const { base, approval } = discounted(run);
  const bare = run({ ...base, approved: [approval] });
  const stamped = run({ ...base, approved: [{ ...approval, requested_at: "2026-12-04T16:00:00", decided_at: "2026-12-07T10:00:00" }] });
  assert.equal(bare.result["status"], "ready");
  assert.equal(stamped.result["status"], "ready");
  assert.equal(stamped.result["quote_hash"], bare.result["quote_hash"]);
  assert.deepEqual(stamped.priced["priced"], bare.priced["priced"]);
  assert.ok(!("approval_turnaround" in bare.priced));
  assert.throws(() => run({ ...base, approved: [{ ...approval, requested_at: "next tuesday" }] }), /requested_at/);
});

test("approval_turnaround: business hours against the SLA, default 8, a number or a map by role", () => {
  const run = runner();
  const { base, approval } = discounted(run);
  const turns = (stamps: Record<string, string>, policy?: unknown) => run({ ...base, approved: [{ ...approval, ...stamps }] }, policy).priced["approval_turnaround"] as Turn[];
  const fast = turns({ requested_at: "2026-12-04T16:00:00", decided_at: "2026-12-07T10:00:00" })[0]!;
  assert.equal(fast.business_hours, 2);
  assert.equal(fast.sla_business_hours, 8);
  assert.equal(fast.within_sla, true);
  assert.equal(turns({ requested_at: "2026-12-07T09:00:00", decided_at: "2026-12-07T17:00:00" })[0]!.within_sla, true, "exactly at the SLA is within");
  assert.equal(turns({ requested_at: "2026-12-07T09:00:00", decided_at: "2026-12-08T09:30:00" })[0]!.within_sla, false);
  assert.equal(turns({ requested_at: "2026-12-07T09:00:00", decided_at: "2026-12-07T13:00:00" }, { approval_sla_business_hours: 2 })[0]!.within_sla, false);
  const mapped = turns({ requested_at: "2026-12-07T09:00:00", decided_at: "2026-12-08T13:00:00" }, { approval_sla_business_hours: { cfo: 16, default: 4 } })[0]!;
  assert.equal(mapped.sla_business_hours, 16);
  assert.equal(mapped.within_sla, true);
  const mixed = turns({ requested_at: "2026-12-07T09:00:00Z", decided_at: "2026-12-07T10:00:00" })[0]!;
  assert.equal(mixed.business_hours, null);
  assert.equal(mixed.within_sla, null);
  assert.match(mixed.note!, /mixed time zones/);
  const half = turns({ requested_at: "2026-12-07T09:00:00" })[0]!;
  assert.equal(half.within_sla, null);
  assert.match(half.note!, /not assessed/);
  assert.match(run({ ...base, approved: [{ ...approval, requested_at: "2026-12-04T16:00:00", decided_at: "2026-12-07T10:00:00" }] }).file("quote_report.md"), /Approval turnaround/);
});

test("the policy file is checked strictly", () => {
  const run = runner();
  assert.throws(() => run(readyQuote(), { require_opportunity: true }), /unknown key/);
  assert.throws(() => run(readyQuote(), { require_opportunity_id: "yes" }), /require_opportunity_id/);
  assert.throws(() => run(readyQuote(), { approval_sla_business_hours: -1 }), /approval_sla_business_hours/);
  assert.throws(() => run(readyQuote(), { early_stages: "Discovery" }), /early_stages/);
});

test("end to end: an opportunity and a timed approval go through document, signing and verify", () => {
  const run = runner();
  const { base, approval } = discounted(run, { opportunity_id: "OPP-9", opportunity_stage: "Negotiation" });
  const priced = run({ ...base, approved: [{ ...approval, requested_at: "2026-12-07T09:00:00+01:00", decided_at: "2026-12-07T12:00:00+01:00" }] }, { require_opportunity_id: true });
  assert.equal(priced.result["status"], "ready");
  makeDocument({ quote: join(priced.out, "priced_quote.json"), policy: priced.policyPath!, out: join(priced.out, "doc") });
  const signer = (role: string) => (base["signatories"] as { role: string; name: string; email: string }[]).find((one) => one.role === role)!;
  sign({ document: join(priced.out, "doc"), role: "client", name: signer("client").name, email: signer("client").email, now: "2027-01-02T09:00:00Z", out: join(priced.out, "signed") });
  sign({ document: join(priced.out, "signed"), role: "provider", name: signer("provider").name, email: signer("provider").email, now: "2027-01-02T10:00:00Z", out: join(priced.out, "signed") });
  assert.equal(verify({ signed: join(priced.out, "signed") })["ok"], true);
});

test("the --policy flag on price.ts and document.ts", () => {
  const dir = scratch();
  const quote = writeJson(dir, "quote.json", readyQuote());
  const policy = writeJson(dir, "policy.json", { require_opportunity_id: true });
  const priced = cli("price.ts", ["--catalogue", join(SAMPLES, "products.csv"), "--rules", join(SAMPLES, "price_rules.csv"), "--quote", quote, "--policy", policy, "--out", join(dir, "q")]);
  assert.equal(priced.code, 0, priced.stdout);
  assert.equal(priced.json["status"], "problems");
  const plain = cli("price.ts", ["--catalogue", join(SAMPLES, "products.csv"), "--rules", join(SAMPLES, "price_rules.csv"), "--quote", quote, "--out", join(dir, "p")]);
  assert.equal(plain.json["status"], "ready");
  const doc = cli("document.ts", ["--quote", join(dir, "p", "priced_quote.json"), "--policy", policy, "--out", join(dir, "d")]);
  assert.equal(doc.code, 1);
  assert.match(JSON.stringify(doc.json["problems"]), /opportunity_id/);
});
