import { test } from "node:test";
import assert from "node:assert/strict";
import { cpSync, existsSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { createHash } from "node:crypto";
import { spawnSync } from "node:child_process";
import { SKILL_DIR } from "./lib/pipeline.ts";
import { cli, readyQuote, SAMPLES, scratch, writeJson, writeText } from "./test_helpers.ts";

/**
 * Legal wording: what differs from the approved template, and any change after approval, needs its own approval, at
 * every step that can let a document out. All through the command-line scripts.
 */

const HEADER = "name,kind,skus,families,priority,active,starts_on,ends_on,config";
const STANDARD = {
  seller_name: ["Example Software Ltd"], seller_legal_name: ["Example Software Ltd"], payment_terms: ["Net 30"], billing_frequency: ["Annually"], payment_method: ["Bank transfer"],
  remittance_details: ["Bank details are printed on each invoice"], data_region: ["United States"], use_case: ["The customer's internal business reporting"],
  permitted_users: ["Named users up to the seats on this order"], entities_covered: ["The customer only"], agreement_date: "date", offer_expires: "date",
};
const row = (kind: string, config: unknown, name = kind) => `${name},${kind},,,0,true,,,"${JSON.stringify(config).replace(/"/g, '""')}"`;
const legalRule = (config: Record<string, unknown> = {}) => row("legal_wording", { standard_values: STANDARD, ...config });
/** A copy of the rules file; the version of the skill from before this check skips the kind it does not know. */
const rulesFile = (dir: string, rules: string[]) => writeText(dir, "rules.csv", `${[HEADER, ...rules].join("\n")}\n`);

interface Change { change: string; where: string; before: string | null; after: string | null; characters?: string[] }
interface Need { year: string; sku: string; basis: string; approver: string; note: string; wording_hash: string; changes: Change[] }
interface Run { dir: string; file: string; json: Record<string, unknown>; status: string; legal: Need | undefined; changes: Change[]; refused: string; report: string; quote: Record<string, unknown> }

function priced(quote: Record<string, unknown>, options: { changes?: unknown[]; rules?: string[] } = {}): Run {
  const dir = scratch();
  const args = ["--catalogue", join(SAMPLES, "products.csv"), "--rules", rulesFile(dir, options.rules ?? [legalRule()]), "--quote", writeJson(dir, "q.json", quote), "--out", join(dir, "p")];
  if (options.changes !== undefined) args.push("--changes", writeJson(dir, "c.json", options.changes));
  const { json, stdout } = cli("price.ts", args);
  const file = join(dir, "p", "priced_quote.json");
  assert.ok(existsSync(file), stdout);
  const legal = (json["approvals_pending"] as Need[]).find((one) => one.sku === "legal_wording");
  return {
    dir, file, json, status: String(json["status"]), legal, changes: legal?.changes ?? [], report: readFileSync(join(dir, "p", "quote_report.md"), "utf8"),
    refused: ((json["approvals_refused"] ?? []) as { sku: string; reason: string }[]).map((one) => `${one.sku}: ${one.reason}`).join(" | "), quote: JSON.parse(readFileSync(join(dir, "p", "quote.json"), "utf8")),
  };
}
const document = (from: Run, extra: string[] = [], name = "d") => ({ ...cli("document.ts", ["--quote", from.file, ...extra, "--out", join(from.dir, name)]), folder: join(from.dir, name) });
const approval = (from: Run, more: Record<string, unknown> = {}) => ({ year: "all", sku: "legal_wording", discount_percent: "0", by: "Lee Park", role: "General Counsel", at: "2026-12-01", wording_hash: from.legal!.wording_hash, ...more });
const withApproval = (from: Run, more: Record<string, unknown> = {}) => ({ ...from.quote, approved: [approval(from, more)] });
const set = (values: Record<string, string>) => ({ action: "set_values", values });
const sectionAt = (quote: Record<string, unknown>, kind: string) => (quote["sections"] as { kind: string }[]).findIndex((one) => one.kind === kind);
type Terms = { kind: "terms"; numbered?: boolean; clauses: { heading?: string; text: string }[] };
const termsOf = (quote: Record<string, unknown>) => (quote["sections"] as Terms[])[sectionAt(quote, "terms")]!;
/** The quote with its own sections, edited. */
function edited(from: Record<string, unknown>, edit: (quote: Record<string, unknown>) => void): Record<string, unknown> {
  const quote = structuredClone(from);
  edit(quote);
  return quote;
}
const clean = priced(readyQuote());
const own = clean.quote;
/** A quote whose first clause was edited, and legal approved it. */
const first = termsOf(own).clauses[0]!;
const agreed = edited(own, (quote) => { termsOf(quote).clauses[0]!.text = `${first.text} Either party may end this order on 60 days notice.`; });
const asked = priced(agreed);
const sign = (folder: string, role = "client", out = `${folder}-signed`) => cli("sign.ts", ["--document", folder, "--role", role, ...(role === "client" ? ["--name", "Casey Client", "--email", "casey@example.com", "--now", "2026-12-02T09:00:00Z"] : ["--name", "Pat Provider", "--email", "pat@example.org", "--now", "2026-12-02T10:00:00Z"]), "--out", out]);

// ------------------------------------------------------------------- what needs approval

test("untouched template wording needs no approval, and the document goes out", () => {
  assert.deepEqual([clean.status, clean.legal], ["ready", undefined]);
  assert.match(String(clean.json["wording_hash"]), /^[0-9a-f]{64}$/);
  assert.equal(document(clean).code, 0);
});

test("an edited, added, removed or reordered clause waits for legal, with before and after", () => {
  assert.equal(asked.status, "needs_approval");
  assert.deepEqual([asked.legal!.basis, asked.changes.length, asked.changes[0]!.change], ["legal_wording", 1, "edited"]);
  assert.ok(asked.changes[0]!.before!.includes(first.text) && asked.changes[0]!.after!.endsWith("on 60 days notice."));
  assert.match(asked.report, /## Legal wording[\s\S]*edited[\s\S]*60 days notice/);
  const refused = document(asked);
  assert.equal(refused.code, 1);
  assert.deepEqual((refused.json["approvals_pending"] as Need[]).map((one) => one.sku), ["legal_wording"]);

  const added = priced(edited(own, (quote) => termsOf(quote).clauses.push({ heading: "Exit", text: "The customer may leave at any time." })));
  assert.deepEqual(added.changes.map((one) => [one.change, one.before, one.after]), [["added", null, "Exit: The customer may leave at any time."]]);
  const removed = priced(edited(own, (quote) => termsOf(quote).clauses.splice(1, 1)));
  assert.deepEqual(removed.changes.map((one) => [one.change, one.after]), [["removed", null]]);
  const moved = priced(edited(own, (quote) => termsOf(quote).clauses.reverse()));
  assert.ok(moved.changes.length > 0 && moved.changes.every((one) => one.change === "moved"), JSON.stringify(moved.changes));
  const gone = priced(edited(own, (quote) => (quote["sections"] as unknown[]).splice(sectionAt(quote, "terms"), 1)));
  assert.ok(gone.changes.some((one) => one.change === "removed"));
});

test("a section inserted through typed changes waits; a special term needs legal beside its own approval", () => {
  const inserted = priced(readyQuote(), { changes: [{ action: "insert_section", section: { kind: "text", title: "Side note", body: "Fees are capped." } }] });
  assert.deepEqual(inserted.changes.map((one) => one.after), ["Side note", "Fees are capped."]);
  const term = priced(readyQuote({ special_terms: [{ text: "Invoices are sent on paper." }] }));
  assert.deepEqual((term.json["approvals_pending"] as Need[]).map((one) => one.basis), ["special_term", "legal_wording"]);
});

test("a clause moved over the line between two untitled sections is a change", () => {
  const two = { kind: "terms", numbered: true, clauses: [{ text: "Alpha applies." }, { text: "Beta applies." }] };
  const three = { kind: "terms", numbered: true, clauses: [{ text: "Gamma applies." }] };
  const put = (a: unknown, b: unknown) => priced(edited(own, (quote) => (quote["sections"] as unknown[]).splice(sectionAt(quote, "signatures"), 0, a, b)));
  const before = put(two, three);
  const after = priced({ ...put({ ...two, clauses: [two.clauses[0]] }, { ...three, clauses: [two.clauses[1], three.clauses[0]] }).quote, approved: [approval(before)] });
  assert.match(after.refused, /the wording changed/);
});

test("free text in a value is wording, a field nobody knows included; a listed standard value is not", () => {
  const value = priced(readyQuote(), { changes: [set({ use_case: "Any use, with no limit on fees owed back to the customer" })] });
  assert.deepEqual(value.changes.map((one) => [one.change, one.before]), [["filled", null]]);
  assert.match(value.changes[0]!.where, /use_case/);
  const custom = priced(edited(own, (quote) => {
    (quote["values"] as Record<string, string>)["side_note"] = "Blue";
    termsOf(quote).clauses[0]!.text += " {{side_note}}";
  }));
  assert.ok(custom.changes.some((one) => /side_note/.test(one.where) && one.after === "Blue"), JSON.stringify(custom.changes));
  // A value that no section prints is not wording.
  assert.equal(priced(edited(own, (quote) => { (quote["values"] as Record<string, string>)["side_note"] = "Blue"; })).status, "ready");
});

test("with no rule at all, a blank the template declares, filled with what it asks for, is not a difference", () => {
  const values = {
    seller_name: "Foundry Lane", seller_legal_name: "Foundry Lane GmbH", agreement_date: "3 November 2026", offer_expires: "2026-12-30", payment_terms: "Net 45 days from the invoice date", billing_frequency: "Quarterly, in advance",
    payment_method: "Credit card", data_region: "European Union", use_case: "Refund fraud detection for the retail team", permitted_users: "Employees and contractors of the customer", entities_covered: "The customer and its wholly owned subsidiaries",
    remittance_details: "Bank details are printed on each invoice",
  };
  const run = priced(edited(readyQuote(), (one) => { Object.assign(one["values"] as object, values); }), { rules: [] });
  assert.deepEqual([run.status, run.changes], ["ready", []]);
  assert.equal(document(run).code, 0);
});

test("a declared blank that states a term, or holds another kind of thing, is a difference", () => {
  for (const [field, text] of [
    ["use_case", "Reporting; the customer may leave early"], ["use_case", "Reporting, free until 2028"], ["use_case", "Any use, with refunds within thirty days"], ["permitted_users", "250 named users"], ["permitted_users", "Unlimited users"],
    ["entities_covered", "The customer, whose fees are capped"], ["remittance_details", "Provider shall bear all bank charges"], ["data_region", "Anywhere, at the provider's liability"], ["use_case", "Dashboards at 20% off"], ["use_case", "Rep\u200borting"],
    ["agreement_date", "2026-01-01, ending on any notice"], ["offer_expires", "never"], ["offer_expires", "2026-12-31, or later if we agree"], ["payment_terms", "Net 30, or when convenient"], ["billing_frequency", "When the customer asks"], ["payment_method", "Goods in kind"], ["seller_name", "Example Software Ltd, which must refund"],
  ] as const) {
    const run = priced(edited(readyQuote(), (one) => { (one["values"] as Record<string, string>)[field] = text; }), { rules: [] });
    assert.ok(run.changes.some((one) => one.where.includes(`"${field}"`) && one.change === "filled"), `${field}: ${JSON.stringify(text)} went through`);
  }
  // readyQuote sells 20 seats: repeating that number is the quote's own fact, another number is a limit.
  const users = (text: string) => priced(edited(readyQuote(), (one) => { (one["values"] as Record<string, string>)["permitted_users"] = text; }), { rules: [] }).legal;
  assert.equal(users("Up to 20 named users"), undefined);
  assert.ok(users("Up to 21 named users") !== undefined);
  const usage = (text: string) => priced(readyQuote({ lines: [{ sku: "PLAT-CORE", quantity: "1" }, { sku: "API-CALLS", quantity: "1000", overage_unit_price: "0.003", unused_commitment: text }] }), { rules: [] });
  assert.equal(usage("expires at the end of each contract year").legal, undefined);
  assert.ok(usage("expires, and the customer is credited").legal !== undefined);
  const period = (text: string) => priced(readyQuote({ lines: undefined, years: [{ key: "year_1", label: "First year", period: text, lines: [{ sku: "SEAT", quantity: "20" }] }] }), { rules: [] });
  assert.equal(period("2027-01-01 to 2027-12-31").legal, undefined);
  assert.ok(period("2027-01-01 to 2028-12-31").legal !== undefined, "a date past the term");
});

test("a filled blank changed after an approval reopens it; a house template's own field is approved by kind", () => {
  const moved = priced(edited(withApproval(asked), (one) => { (one["values"] as Record<string, string>)["use_case"] = "Payroll reporting"; }));
  assert.match(moved.refused, /the wording changed/);
  const quote = edited(own, (one) => {
    (one["values"] as Record<string, string>)["project_site"] = "12 Mill Lane, Northport";
    termsOf(one).clauses[0]!.text += " Site: {{project_site}}.";
  });
  const fields = (rules: string[]) => priced(quote, { rules }).changes.filter((one) => /project_site/.test(one.where) && one.change === "filled").length;
  assert.equal(fields([]), 1);
  assert.equal(fields([row("legal_wording", { standard_values: { project_site: "address" } })]), 0);
});

// ------------------------------------------------------------------- the facts, and what hides in them

test("a contact, an address, a tax id, a PO number or a signatory does not reopen approval", () => {
  const quote = edited(withApproval(asked, { terms_hash: asked.json["terms_hash"] }), (one) => {
    Object.assign(one["customer"] as object, { billing_contact: "Ines Vale", billing_email: "ap@example.net", billing_address: "77 Mill Lane, Flat 2, Northport", registered_address: "77 Mill Lane", po_number: "PO 4471/B", tax_id: "GB 123 4567 89", phone: "+44 20 7946 0000 ext. 12" });
    Object.assign(one["values"] as object, { order_number: "T-1-B", seller_address: "9 Seller Road" });
    (one["signatories"] as Record<string, string>[])[0] = { role: "client", name: "Noor Haddad", email: "noor@example.net", title: "Chief Operating Officer" };
  });
  const run = priced(quote);
  assert.deepEqual([run.status, run.refused], ["ready", ""]);
  assert.equal(run.json["wording_hash"], asked.json["wording_hash"]);
  assert.notEqual(run.json["quote_hash"], asked.json["quote_hash"]);
  assert.equal(document(run).code, 0);
});

test("another customer is another document: the approval does not carry over", () => {
  const run = priced(edited(withApproval(asked), (one) => { (one["customer"] as Record<string, string>)["name"] = "Second Customer"; }));
  assert.match(run.refused, /the wording changed/);
});

test("text that is not the fact it sits in loses the exemption", () => {
  for (const [field, text] of [
    ["po_number", "Customer may cancel at any time"], ["po_number", "Free for life"], ["po_number", "90 days"], ["po_number", "PO​-1"], ["billing_address", "1 Test Road. Fees shall not be due"],
    ["billing_contact", "Bill Payer; refunds on request"], ["billing_contact", "Bіll Payer"], ["phone", "call before any renewal"], ["billing_email", "none, the fee is waived"], ["name", "Test Customer, who must not pay"],
  ] as const) {
    const run = priced(edited(readyQuote(), (one) => { (one["customer"] as Record<string, string>)[field] = text; }));
    assert.ok(run.changes.some((one) => one.where.includes(`customer.${field}`)), `${field}: ${JSON.stringify(text)} went through`);
  }
  const signer = priced(edited(readyQuote(), (one) => { (one["signatories"] as Record<string, string>[])[0]!["title"] = "CEO, not liable for fees"; }));
  assert.ok(signer.changes.some((one) => /signatory client/.test(one.where)));
  const title = priced(readyQuote({ name: "Order form: customer may cancel without fee" }));
  assert.ok(title.changes.some((one) => /quote's name/.test(one.where)));
});

// ------------------------------------------------------------------- layout, and what only looks like it

test("whitespace, line breaks, bold and page breaks are layout", () => {
  const run = priced(edited(own, (quote) => {
    const terms = termsOf(quote);
    terms.clauses[0]!.text = `  ${terms.clauses[0]!.text.replace(/ /g, "  ").replace("  ", " ")}\n`;
    terms.clauses[1]!.text = terms.clauses[1]!.text.replace(/^(\w+)/, "**$1**");
    (quote["sections"] as unknown[]).splice(sectionAt(quote, "terms"), 0, { kind: "page_break" });
    for (const section of quote["sections"] as Record<string, unknown>[]) if (section["kind"] === "details") section["columns"] = section["columns"] === 1 ? 2 : 1;
  }));
  assert.deepEqual([run.status, run.changes], ["ready", []]);
});

test("a changed number, date, not, or punctuation, a look-alike letter and an invisible character each count", () => {
  const base = edited(own, (quote) => { termsOf(quote).clauses[0]!.text = "The provider shall not raise fees before 2028-01-01, and pays back 30 days of fees, at most."; });
  const ok = priced(base);
  const held = withApproval(ok);
  assert.equal(priced(held).status, "ready");
  for (const [from, to, code] of [["30", "90"], ["2028", "2027"], ["shall not", "shall"], ["fees, at most", "fees at most"], ["provider", "prоvider", "U+043E"], ["shall not", "shall​ not", "U+200B"], ["fees", "f­ees", "U+00AD"], ["not", "not﻿", "U+FEFF"]] as const) {
    const run = priced(edited(held, (quote) => { termsOf(quote).clauses[0]!.text = termsOf(quote).clauses[0]!.text.replace(from, to); }));
    assert.equal(run.status, "needs_approval", `${JSON.stringify(from)} to ${JSON.stringify(to)} went through`);
    assert.match(run.refused, /the wording changed since it was approved/);
    if (code !== undefined) assert.ok(run.changes.some((one) => (one.characters ?? []).join().includes(code)), `${code} is not named: ${JSON.stringify(run.changes)}`);
  }
  // On an untouched template too.
  const hidden = priced(edited(own, (quote) => { termsOf(quote).clauses[0]!.text = first.text.replace(" ", " ⁠"); }));
  assert.equal(hidden.status, "needs_approval");
});

// ------------------------------------------------------------------- the approval

test("legal's approval releases exactly the wording it saw, through document, signing and verify", () => {
  const run = priced(withApproval(asked));
  assert.equal(run.status, "ready", JSON.stringify(run.json));
  const made = document(run);
  assert.equal(made.code, 0, made.stdout);
  assert.equal(sign(made.folder).code, 0);
  const done = sign(made.folder, "provider");
  assert.equal(done.json["status"], "complete", done.stdout);
  assert.equal(cli("verify.ts", ["--signed", `${made.folder}-signed`]).code, 0);
  assert.match(run.report, /approved by Lee Park/);
  // The customer gets no before and after.
  for (const name of ["document.json", "audit.json"]) assert.doesNotMatch(readFileSync(join(made.folder, name), "utf8"), /"before"/);
});

test("an edit after approval reopens it, and the reason says whether the wording or the price changed", () => {
  const bound = withApproval(asked, { quote_hash: asked.json["quote_hash"] });
  const words = priced(edited(bound, (quote) => { termsOf(quote).clauses[0]!.text += " Fees are refundable."; }));
  assert.match(words.refused, /legal_wording: .*the wording changed since it was approved/);
  assert.doesNotMatch(words.refused, /priced quote changed/);
  assert.equal(document(words).code, 1);
  const price = priced(edited(bound, (quote) => { ((quote["years"] as { lines: Record<string, string>[] }[])[0]!.lines[1]!)["quantity"] = "30"; }));
  assert.match(price.refused, /legal_wording: .*the priced quote changed since it was approved/);
  // Putting the template's own clause back needs no approval at all.
  assert.equal(priced(edited(bound, (quote) => { termsOf(quote).clauses[0]!.text = first.text; })).status, "ready");
});

test("an approval from before this check, with no wording_hash, is not valid for the wording and says so", () => {
  const lines = [{ sku: "PLAT-CORE", quantity: "1", discount_percent: "30" }, { sku: "SEAT", quantity: "20" }];
  const limit = row("discount_limit", { max_percent: "20" });
  const old = { year: "Year 1", sku: "PLAT-CORE", discount_percent: "30", by: "Deal desk" };
  const changed = { changes: [{ action: "insert_section", section: { kind: "text", title: "Side note", body: "Fees are capped." } }], rules: [legalRule(), limit] };
  const run = priced(readyQuote({ lines, approved: [old] }), changed);
  assert.deepEqual((run.json["approvals_pending"] as Need[]).map((one) => one.sku), ["legal_wording"]);
  assert.match(run.legal!.note, /cover the commercial terms only: none names a wording_hash/);
  const bare = priced({ ...run.quote, approved: [old, { year: "all", sku: "legal_wording", discount_percent: "0", by: "Lee Park", role: "Legal" }] }, { rules: [legalRule(), limit] });
  assert.match(bare.refused, /legal_wording: it carries no wording_hash.*not valid for the wording/);
  assert.equal(bare.status, "needs_approval");
  // On untouched wording the old approval stands as it did, bound to the quote or not.
  const same = priced(readyQuote({ lines, approved: [old] }), { rules: [legalRule(), limit] });
  assert.equal(same.status, "ready");
  assert.equal(priced(readyQuote({ lines, approved: [{ ...old, quote_hash: same.json["quote_hash"] }] }), { rules: [legalRule(), limit] }).status, "ready");
});

test("only the approver named for legal wording counts, and the default is legal", () => {
  for (const role of ["VP Sales", "Not legal", "Paralegal assistant"]) assert.match(priced(withApproval(asked, { role })).refused, /is not the approver legal wording needs: it needs Legal/);
  assert.equal(priced(withApproval(asked, { role: "Legal" })).status, "ready");
  const rules = [legalRule({ approver: ["Contracts Manager", "Commercial Counsel"] })];
  const other = priced(agreed, { rules });
  assert.equal(other.legal!.approver, "Contracts Manager or Commercial Counsel");
  assert.equal(priced(withApproval(other, { role: "contracts manager" }), { rules }).status, "ready");
  assert.match(priced(withApproval(other, { role: "General Counsel" }), { rules }).refused, /needs Contracts Manager or Commercial Counsel/);
});

test("a legal approval that expired does not hold, and no other approval stands in for it", () => {
  assert.match(priced(withApproval(asked, { expires_on: "2026-12-31" })).refused, /expired on 2026-12-31/);
  const deal = priced({ ...agreed, approved: [{ year: "all", sku: "special_term:0123456789ab", discount_percent: "0", by: "Lee Park", role: "General Counsel", wording_hash: asked.legal!.wording_hash }] });
  assert.equal(deal.status, "needs_approval");
});

test("a new line or a longer term is a commercial change: legal's approval of the wording alone stands, one bound to the terms does not", () => {
  const more = (bound: Record<string, unknown>) => priced(edited(withApproval(asked, bound), (quote) => { (quote["years"] as { lines: unknown[] }[])[0]!.lines.push({ sku: "SSO", quantity: "1" }); }));
  const alone = more({});
  assert.deepEqual([alone.status, alone.json["wording_hash"]], ["ready", asked.json["wording_hash"]]);
  assert.match(more({ terms_hash: asked.json["terms_hash"] }).refused, /the commercial terms changed/);
  const later = priced(edited(withApproval(asked), (quote) => { quote["start_on"] = "2027-03-01"; }));
  assert.deepEqual([later.status, later.refused], ["ready", ""]);
});

// ------------------------------------------------------------------- templates

const STARTERS = ["order_form", "amendment", "enterprise_agreement", "dpa"];
test("every starter is approved as it is, and changing any text in its sections is a different wording", async () => {
  const { templateWordingHash, STARTER_HASHES } = await import("./lib/wording.ts");
  const { loadTemplate } = await import("./lib/pipeline.ts");
  // Not wording: what kind a section is or which table it fills, and who signs on which line (a label is checked as a name).
  const layout = /^(kind|key|currency|period|parties|columns\.\d+)(\.|$)/;
  let leaves = 0;
  for (const name of STARTERS) {
    const sections = loadTemplate(name).sections;
    const hash = templateWordingHash(sections);
    assert.ok(STARTER_HASHES[name]!.includes(hash), `${name} is not the wording its approved hash names`);
    const walk = (value: unknown, path: (string | number)[]): void => {
      if (typeof value === "string") {
        const inside = path.slice(1).join(".");
        if (layout.test(inside) && !(inside.startsWith("columns") && sections[path[0] as number]!.kind === "table")) return;
        const copy = structuredClone(sections) as unknown;
        let at = copy as Record<string | number, unknown>;
        for (const step of path.slice(0, -1)) at = at[step] as Record<string | number, unknown>;
        at[path.at(-1)!] = `${value} x`;
        assert.notEqual(templateWordingHash(copy as typeof sections), hash, `${name}: a change at ${path.join(".")} is not seen`);
        leaves += 1;
      } else if (value !== null && typeof value === "object") for (const [key, one] of Object.entries(value)) walk(one, [...path, Array.isArray(value) ? Number(key) : key]);
    };
    walk(sections, []);
    sections.forEach((section, index) => {
      if (section.kind === "page_break") return;
      assert.notEqual(templateWordingHash(sections.filter((_, at) => at !== index)), hash, `${name}: section ${index + 1} removed is not seen`);
      // A column left out or a switch turned is seen too.
      if ("columns" in section && Array.isArray(section.columns)) assert.notEqual(templateWordingHash(sections.map((one, at) => (at === index ? { ...section, columns: section.columns.slice(1) } as typeof section : one))), hash);
      if (section.kind === "terms") assert.notEqual(templateWordingHash(sections.map((one, at) => (at === index ? { ...section, numbered: !section.numbered } : one))), hash);
    });
  }
  assert.ok(leaves > 80, `only ${leaves} texts tried`);
});

const starter = JSON.parse(readFileSync(join(SKILL_DIR, "templates", "order_form.json"), "utf8")) as Record<string, unknown>;
const swapped = (edit: (text: string) => string) => edited(starter, (one) => { const clause = termsOf(one).clauses[0]!; clause.text = edit(clause.text); });

test("a template file swapped under the same name is not the approved template", () => {
  const dir = scratch();
  const path = writeJson(dir, "order_form.json", swapped((text) => `${text} Fees are refundable.`));
  const run = priced(readyQuote({ template: path }));
  assert.equal(run.status, "needs_approval");
  assert.deepEqual(run.changes.map((one) => one.change), ["edited"]);
  assert.ok(run.changes[0]!.after!.endsWith("Fees are refundable."));
  // At the document step too, on a quote that was priced on the real one.
  const late = document(clean, ["--template", path], "swapped");
  assert.equal(late.code, 1);
  assert.match(JSON.stringify(late.json["approvals_pending"]), /Fees are refundable/);
  // A copy with the same wording is the approved template, wherever it is.
  assert.equal(priced(readyQuote({ template: writeJson(dir, "copy.json", starter) })).status, "ready");
});

test("a starter file changed in the skill's own folder is seen", () => {
  const dir = scratch();
  const skill = join(dir, "skills", "revops-cpq");
  cpSync(SKILL_DIR, skill, { recursive: true });
  const real = join(SKILL_DIR, "..", "revops-contract-extract");
  if (existsSync(real)) cpSync(real, join(dir, "skills", "revops-contract-extract"), { recursive: true, dereference: true });
  writeJson(join(skill, "templates"), "order_form.json", swapped((text) => `${text} Fees are refundable.`));
  const run = cliIn(skill, "price.ts", ["--catalogue", join(SAMPLES, "products.csv"), "--rules", rulesFile(dir, [legalRule()]), "--quote", writeJson(dir, "q.json", readyQuote()), "--out", join(dir, "p")]);
  assert.equal(run["status"], "needs_approval");
  assert.match(JSON.stringify(run["approvals_pending"]), /not on the approved list/);
});

test("a company's own template is approved by its hash; an update keeps quotes on the old version and reopens on the new one", () => {
  const dir = scratch();
  const mine = (text: string) => ({ ...swapped(() => text), slug: "house_form", name: "House form" });
  const v1 = writeJson(dir, "house.json", mine("The order runs for the term."));
  const unlisted = priced(readyQuote({ template: v1 }));
  assert.equal(unlisted.status, "needs_approval");
  assert.match(unlisted.legal!.note, /house_form is not on the approved list/);
  const hashOf = (path: string) => String(cli("template.ts", ["show", "--template", path]).json["wording_hash"]);
  const old = hashOf(v1);
  const rules = (...hashes: string[]) => [legalRule({ approved_templates: { house_form: hashes } })];
  const run = priced(readyQuote({ template: v1 }), { rules: rules(old) });
  assert.equal(run.status, "ready");
  // The file is updated under the same name: the quote keeps the wording it was made with.
  writeJson(dir, "house.json", mine("The order runs for the term and renews."));
  const next = hashOf(v1);
  assert.equal(document(run).code, 0);
  assert.equal(priced(run.quote, { rules: rules(next, old) }).status, "ready");
  // Made again on the new template, whose wording is not approved yet, it waits; once approved it does not.
  const again = edited(run.quote, (quote) => { delete quote["sections"]; });
  const waits = priced(again, { rules: rules(old) });
  assert.equal(waits.status, "needs_approval");
  assert.equal(priced(again, { rules: rules(next, old) }).status, "ready");
  // An approval of an edit on the old version does not cover the new one.
  const edit = edited(run.quote, (quote) => { termsOf(quote).clauses[1]!.text = "Agreed for this order only."; });
  const legal = priced(edit, { rules: rules(next, old) });
  const kept = withApproval(legal);
  assert.equal(priced(kept, { rules: rules(next, old) }).status, "ready");
  assert.match(priced(edited(kept, (quote) => { termsOf(quote).clauses[0]!.text = "The order runs for the term and renews."; }), { rules: rules(next, old) }).refused, /the wording changed/);
});

test("document.ts --template with other wording does not use the approval given for the quote's own", () => {
  const run = priced(withApproval(asked));
  assert.equal(document(run).code, 0);
  const path = writeJson(run.dir, "other.json", swapped(() => "Something else applies."));
  const other = document(run, ["--template", path], "other");
  assert.equal(other.code, 1);
  assert.match(JSON.stringify(other.json["approvals_refused"]), /the wording changed/);
});

// ------------------------------------------------------------------- files changed or kept from before

const patch = (path: string, edit: (value: Record<string, any>) => void) => {
  const value = JSON.parse(readFileSync(path, "utf8"));
  edit(value);
  writeFileSync(path, `${JSON.stringify(value, null, 2)}\n`);
};

test("priced_quote.json edited by hand, or made before this check, is judged on the wording it holds", () => {
  const run = priced(readyQuote());
  patch(run.file, (file) => { file["quote"].sections[sectionAt(file["quote"], "terms")].clauses[0].text += " Fees are refundable."; });
  const refused = document(run);
  assert.equal(refused.code, 1);
  assert.match(JSON.stringify(refused.json["approvals_pending"]), /Fees are refundable/);

  const legacy = priced(agreed);
  patch(legacy.file, (file) => {
    for (const key of ["wording", "wording_hash", "terms_hash"]) delete file[key];
    Object.assign(file, { status: "ready", approvals_pending: [] });
  });
  const old = document(legacy);
  assert.equal(old.code, 1);
  assert.match(String(old.json["error"]), /wording that differs from the approved template/);
});

/** A document folder whose manifest was changed and every hash over it made right again. */
function reseal(folder: string, edit: (manifest: Record<string, any>) => void): void {
  const sha = (text: string) => createHash("sha256").update(text).digest("hex");
  const before = readFileSync(join(folder, "document.json"), "utf8");
  patch(join(folder, "document.json"), edit);
  const after = readFileSync(join(folder, "document.json"), "utf8");
  for (const name of ["document.sha256", "audit.json"]) writeFileSync(join(folder, name), readFileSync(join(folder, name), "utf8").replaceAll(sha(before), sha(after)));
}

test("sign.ts and verify.ts refuse a document whose record of its wording was taken out, and one changed to say none was needed", () => {
  const run = priced(withApproval(asked));
  const made = document(run);
  const bare = join(run.dir, "bare");
  cpSync(made.folder, bare, { recursive: true });
  reseal(bare, (manifest) => { delete manifest["wording"]; });
  const refused = sign(bare);
  assert.equal(refused.code, 1);
  assert.match(String(refused.json["error"]), /record of its wording was taken out/);

  // Every hash over the manifest put right again, so only the wording check is left to see it.
  const flipped = join(run.dir, "flipped");
  cpSync(made.folder, flipped, { recursive: true });
  reseal(flipped, (manifest) => { manifest["wording"].approval = "not_needed"; });
  assert.match(String(sign(flipped).json["error"]), /the record was changed after the document was made/);

  // A signed folder changed afterwards.
  sign(made.folder);
  sign(made.folder, "provider");
  const signed = `${made.folder}-signed`;
  patch(join(signed, "document.json"), (manifest) => { delete manifest["wording"]; });
  const checked = cli("verify.ts", ["--signed", signed]);
  assert.equal(checked.code, 1);
  assert.match(checked.stdout, /record of its wording was taken out/);
});

test("sign.ts refuses a document that needed legal approval and whose record names none, or one for other wording", () => {
  const run = priced(withApproval(asked));
  const made = document(run);
  const other = join(run.dir, "other");
  cpSync(made.folder, other, { recursive: true });
  reseal(other, (manifest) => { manifest["wording"].hash = "0".repeat(64); });
  assert.match(String(sign(other).json["error"]), /its legal approval is for other wording/);
});

test("an old refused approval by the same person does not hide the good one from the audit", () => {
  const run = priced({ ...agreed, approved: [approval(asked, { wording_hash: "1".repeat(64) }), approval(asked)] });
  assert.equal(run.status, "ready");
  const made = document(run);
  assert.equal(made.code, 0, made.stdout);
  assert.equal(sign(made.folder).code, 0);
});

test("the quote hash is what it was, and terms_hash leaves out only facts", () => {
  const ramp = cli("price.ts", ["--catalogue", join(SAMPLES, "products_price_books.csv"), "--rules", join(SAMPLES, "price_rules_deal_terms.csv"), "--quote", join(SAMPLES, "quote_ramp.json"), "--out", join(scratch(), "p")]);
  assert.equal(ramp.json["quote_hash"], "3f6e67bb3681de76d170076412cb678c28d85a64a8a07a97604ed8e621b23593");
  assert.equal(asked.json["quote_hash"], clean.json["quote_hash"], "wording is not in the quote hash");
  const customer = (change: Record<string, string>) => priced(edited(readyQuote(), (one) => { Object.assign(one["customer"] as object, change); })).json["terms_hash"];
  assert.equal(customer({ po_number: "PO-2" }), clean.json["terms_hash"]);
  assert.notEqual(customer({ po_number: "Free for life" }), clean.json["terms_hash"]);
  assert.notEqual(customer({ name: "Second Customer" }), clean.json["terms_hash"]);
  const terms = priced(withApproval(asked, { terms_hash: "2".repeat(64) }));
  assert.match(terms.refused, /the commercial terms changed since it was approved/);
});

function cliIn(skill: string, script: string, args: string[]): Record<string, unknown> {
  const result = spawnSync(process.execPath, [join(skill, "scripts", script), ...args], { encoding: "utf8" });
  return JSON.parse(result.stdout) as Record<string, unknown>;
}

// A template without a price table gets the engine's own (quote.ts): its rows are figures, not changed wording.
for (const name of STARTERS) test(`${name}: an untouched, priced document signs on both sides, over one year and over two`, async () => {
  const lines = [{ sku: "PLAT-CORE", quantity: "1" }, { sku: "SEAT", quantity: "20" }];
  const years = [1, 2].map((n) => ({ key: `year_${n}`, label: `Year ${n}`, lines }));
  const { lines: _, ...open } = readyQuote({ template: name });
  for (const quote of [readyQuote({ template: name }), { ...open, term_months: 24, years }]) {
    const made = document(priced(quote));
    assert.equal(made.code, 0, made.stdout.slice(0, 600));
    const client = sign(made.folder);
    assert.equal(client.code, 0, client.stdout.slice(0, 600));
    assert.equal(sign(`${made.folder}-signed`, "provider", `${made.folder}-both`).code, 0);
    // Words put in with the figures are still seen.
    const { olderChanges } = await import("./lib/older.ts");
    const { loadTemplate } = await import("./lib/pipeline.ts");
    const { DEFAULT_WORDING_POLICY } = await import("./lib/wording.ts");
    const text = readFileSync(join(made.folder, "document.md"), "utf8");
    const changed = (body: string) => olderChanges(body, [loadTemplate(name).sections], DEFAULT_WORDING_POLICY).filter((one) => one.change !== "filled").length;
    assert.equal(changed(text), 0);
    assert.ok(changed(text.replace(":::pricing\n", ":::pricing\n\nThe customer may cancel at any time.\n")) > 0);
  }
});
