import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { cli, readyQuote, SAMPLES, scratch, writeJson, writeText } from "./test_helpers.ts";

/**
 * Free text the customer will see. Patterns cannot list every way of writing a term, so: after an approval any change to
 * it reopens legal's; before one, all of it is listed as not checked, and what is not plainly harmless waits.
 */

const HEADER = "name,kind,skus,families,priority,active,starts_on,ends_on,config";
const rule = (config: unknown, kind = "legal_wording") => `${kind},${kind},,,0,true,,,"${JSON.stringify(config).replace(/"/g, '""')}"`;
const LIMIT = rule({ max_percent: "20" }, "discount_limit");

interface Change { change: string; where: string; before: string | null; after: string | null; reason?: string }
interface Text { where: string; text: string; reason: string | null }
interface Need { sku: string; basis: string; note: string; wording_hash: string; changes: Change[]; free_text: Text[] }
interface Run { dir: string; json: Record<string, unknown>; status: string; legal: Need | undefined; waits: string[]; free: Text[]; quote: Record<string, unknown>; report: string }
type Json = Record<string, unknown>;

function priced(quote: Json, options: { rules?: string[]; changes?: unknown[] } = {}): Run {
  const dir = scratch();
  const args = ["--catalogue", join(SAMPLES, "products.csv"), "--rules", writeText(dir, "rules.csv", `${[HEADER, ...(options.rules ?? [])].join("\n")}\n`), "--quote", writeJson(dir, "q.json", quote), "--out", join(dir, "p")];
  if (options.changes !== undefined) args.push("--changes", writeJson(dir, "c.json", options.changes));
  const { json, stdout, code } = cli("price.ts", args);
  assert.equal(code, 0, stdout);
  const pending = json["approvals_pending"] as Need[];
  return { dir, json, status: String(json["status"]), legal: pending.find((one) => one.sku === "legal_wording"), waits: pending.map((one) => one.sku), free: (json["free_text"] ?? []) as Text[], quote: JSON.parse(readFileSync(join(dir, "p", "quote.json"), "utf8")) as Json, report: readFileSync(join(dir, "p", "quote_report.md"), "utf8") };
}
const value = (quote: Json, key: string, text: string): Json => {
  const copy = structuredClone(quote);
  (copy["values"] as Record<string, string>)[key] = text;
  return copy;
};
const document = (run: Run, name = "d") => ({ ...cli("document.ts", ["--quote", join(run.dir, "p", "priced_quote.json"), "--out", join(run.dir, name)]), folder: join(run.dir, name) });
const legal = (hash: string, more: Json = {}) => ({ year: "all", sku: "legal_wording", discount_percent: "0", by: "Lee Park", role: "General Counsel", wording_hash: hash, ...more });
const also = (quote: Json, ...more: unknown[]): Json => ({ ...quote, approved: [...((quote["approved"] as unknown[] | undefined) ?? []), ...more] });

// ------------------------------------------------------------------- before approval

test("free text in another language, measured, long or promising something waits for legal, and says why", () => {
  for (const [field, text, why] of [
    ["use_case", "Auswertungen für das Lager, jederzeit kostenlos kündbar", /not clearly in English/],
    ["use_case", "Berichte aus dem Lager", /not clearly in English/],
    ["use_case", "Reporting for the stock team, jederzeit kuendbar", /not clearly in English/],
    ["use_case", "Le client peut partir sans frais", /not clearly in English/],
    ["use_case", "Service client et support, sans engagement", /not clearly in English/],
    ["use_case", "Kostenlose Stornierung", /not clearly in English/],
    ["use_case", "Sin permanencia", /not clearly in English/],
    ["use_case", "Service de support client", /not clearly in English/],
    ["permitted_users", "いつでも解約できます", /not clearly in English/],
    ["entities_covered", "Test Customer, 料金は無料", /not clearly in English/],
    ["use_case", "We're happy to let you out early if it isn't working", /reads as a term/],
    ["use_case", "We’re happy to let you out early if it isn’t working", /reads as a term/],
    ["use_case", "Stock reports, and premium support is on us", /reads as a term/],
    ["use_case", "Walk away whenever it suits", /reads as a term/],
    ["use_case", "A pilot of thirty days", /a number with a unit/],
    ["use_case", "Support included for 12 months", /a number with a unit/],
    ["use_case", "Reporting on 2 TB a day", /a number with a unit/],
    ["use_case", "Reporting at CHF 500", /a number with a unit/],
    ["use_case", "Reporting at a 15 percent rebate", /a number with a unit/],
    ["data_region", "Frankfurt until June", /a number with a unit/],
    ["use_case", `Reporting for ${"the stock team and ".repeat(9)}the store`, /longer than a short description \(160 characters\)/],
  ] as const) {
    const run = priced(value(readyQuote(), field, text));
    assert.equal(run.status, "needs_approval", `${field}: ${text} went through`);
    const change = run.legal!.changes.find((one) => one.where === `value "${field}"`)!;
    assert.deepEqual([change.change, change.after], ["filled", text]);
    assert.match(change.reason!, why, text);
    assert.equal(document(run).code, 1);
  }
});

test("a plain description, a name in any language, and an account number are only listed", () => {
  const quote = readyQuote({ customer: { ...(readyQuote()["customer"] as object), name: "株式会社サンプル" } });
  const given = {
    use_case: "Refund fraud detection for the retail team", permitted_users: "Up to 20 named users", entities_covered: "株式会社サンプル only", data_region: "São Paulo, Brazil",
    remittance_details: "IBAN GB29 NWBK 6016 1331 9268 19, BIC NWBKGB2L",
  };
  Object.assign(quote["values"] as object, given);
  const run = priced(quote);
  assert.deepEqual([run.waits, run.status], [[], "ready"], JSON.stringify(run.legal?.changes));
  assert.deepEqual(Object.fromEntries(run.free.map((one) => [one.where.slice(7, -1), one.text])), given);
  assert.ok(run.free.every((one) => one.reason === null));
  assert.match(run.report, /Free text the customer will see, not checked as terms[\s\S]*named users[\s\S]*Refund fraud detection/);
  const made = document(run);
  assert.equal(made.code, 0, made.stdout);
  assert.equal((made.json["free_text"] as Text[]).length, 5);
});

test("the approval view lists all the free text, what waits and what nobody checked", () => {
  const run = priced(value(readyQuote({ years: [{ key: "year_1", label: "Pilot year", lines: [{ sku: "SEAT", quantity: "20", description: "Seats for the night shift" }] }], lines: undefined }), "use_case", "Berichte aus dem Lager"));
  const rows = run.legal!.free_text;
  assert.deepEqual(rows.filter((one) => one.reason !== null).map((one) => one.where), ['value "use_case"']);
  for (const text of ["Pilot year", "Seats for the night shift", "Named users only", "United States"]) assert.ok(rows.some((one) => one.text === text && one.reason === null), `${text} is not listed`);
  // Text legal approved word for word by rule was checked: it is not on the list and needs nothing.
  const known = priced(value(readyQuote(), "use_case", "Berichte aus dem Lager"), { rules: [rule({ standard_values: { use_case: ["Berichte aus dem Lager"] } })] });
  assert.equal(known.status, "ready");
  assert.ok(!known.free.some((one) => /use_case/.test(one.where)));
});

// ------------------------------------------------------------------- after approval

const lines = [{ sku: "PLAT-CORE", quantity: "1", discount_percent: "30" }, { sku: "SEAT", quantity: "20" }];
const desk = { year: "Year 1", sku: "PLAT-CORE", discount_percent: "30", by: "Deal desk" };

test("once a quote is approved, any change to its free text waits for legal, whatever it says, until legal has seen it", () => {
  const run = priced(readyQuote({ lines, approved: [desk] }), { rules: [LIMIT] });
  assert.equal(run.status, "ready", JSON.stringify(run.json));
  for (const [field, text] of [["use_case", "Payroll reporting"], ["permitted_users", "Employees only"], ["entities_covered", "The customer's UK branches"], ["remittance_details", "Printed on each invoice"]] as const) {
    const before = (run.quote["values"] as Record<string, string>)[field]!;
    const after = priced(value(run.quote, field, text), { rules: [LIMIT] });
    assert.deepEqual(after.waits, ["legal_wording"], field);
    assert.deepEqual(after.legal!.changes.map((one) => [one.change, one.where, one.before, one.after]), [["changed", `value "${field}"`, before, text]]);
    assert.match(after.legal!.changes[0]!.reason!, /changed after the quote was approved/);
    assert.equal(document(after).code, 1);
    // Pricing again does not wear it off.
    const again = priced(after.quote, { rules: [LIMIT] });
    assert.deepEqual(again.waits, ["legal_wording"]);
    const ok = priced(also(again.quote, legal(again.legal!.wording_hash)), { rules: [LIMIT] });
    assert.deepEqual([ok.status, document(ok).code], ["ready", 0]);
    assert.equal(priced(ok.quote, { rules: [LIMIT] }).status, "ready");
    // And what legal has seen is what the next change is held against.
    const next = priced(value(ok.quote, field, before), { rules: [LIMIT] });
    assert.deepEqual(next.legal?.changes.map((one) => [one.before, one.after]), [[text, before]]);
  }
  // The same text, a new date and a new contact are not changes to free text.
  const facts = value(run.quote, "offer_expires", "2027-01-31");
  (facts["customer"] as Record<string, string>)["billing_contact"] = "Ines Vale";
  assert.equal(priced(facts, { rules: [LIMIT] }).status, "ready");
});

test("a change made through --changes, or in priced_quote.json, after the approval waits too", () => {
  const approved = readyQuote({ lines, approved: [desk] });
  const changed = priced(approved, { rules: [LIMIT], changes: [{ action: "set_values", values: { use_case: "Payroll reporting" } }] });
  assert.deepEqual(changed.legal?.changes.map((one) => [one.before, one.after]), [["Test reporting", "Payroll reporting"]]);
  const run = priced(approved, { rules: [LIMIT] });
  const path = join(run.dir, "p", "priced_quote.json");
  const file = JSON.parse(readFileSync(path, "utf8")) as { quote: Json };
  file.quote = value(file.quote, "use_case", "Payroll reporting");
  writeFileSync(path, JSON.stringify(file));
  const made = document(run);
  assert.equal(made.code, 1);
  assert.match(JSON.stringify(made.json["approvals_pending"]), /"before":"Test reporting","after":"Payroll reporting"/);
});

test("the same in a source quote price.ts never wrote to: the free_text_hash on the approval shows the change", () => {
  const source = readyQuote({ lines });
  const asked = priced(source, { rules: [LIMIT] });
  const need = (asked.json["approvals_pending"] as { sku: string; free_text_hash: string }[])[0]!;
  assert.match(need.free_text_hash, /^[0-9a-f]{32}$/);
  const given = { ...desk, free_text_hash: need.free_text_hash };
  assert.equal(priced(also(source, given), { rules: [LIMIT] }).status, "ready");
  const changed = priced(also(value(source, "use_case", "Payroll reporting"), given), { rules: [LIMIT] });
  assert.deepEqual(changed.waits, ["legal_wording"]);
  // The deal desk approving again does not stand in for legal, and its own approval is not undone by the text.
  const now = changed.legal!.wording_hash.slice(32);
  assert.deepEqual(priced(also(value(source, "use_case", "Payroll reporting"), given, { ...desk, by: "Deal desk, second look", free_text_hash: now }), { rules: [LIMIT] }).waits, ["legal_wording"]);
  assert.equal(priced(also(value(source, "use_case", "Payroll reporting"), given, legal(changed.legal!.wording_hash)), { rules: [LIMIT] }).status, "ready");
});

test("what stays a limit: a few foreign words no list knows, and a hand edit nothing recorded, are listed and not stopped", () => {
  const words = priced(value(readyQuote(), "use_case", "Analisi vendite"));
  assert.equal(words.status, "ready");
  assert.ok(words.free.some((one) => one.text === "Analisi vendite" && one.reason === null));
  // An approval that carries no hash, on a source quote edited by hand: nothing says what it saw.
  const bare = priced(readyQuote({ lines, approved: [desk], values: { ...(readyQuote()["values"] as object), use_case: "Payroll reporting" } }), { rules: [LIMIT] });
  assert.equal(bare.status, "ready");
  assert.ok(bare.free.some((one) => one.text === "Payroll reporting"));
});

test("text legal approved, changed to something that looks harmless, waits again", () => {
  const asked = priced(value(readyQuote(), "use_case", "Reporting, free until 2028"));
  const approval = legal(asked.legal!.wording_hash);
  const held = priced(also(asked.quote, approval));
  assert.equal(held.status, "ready");
  assert.deepEqual(priced(value(held.quote, "use_case", "Reporting")).waits, ["legal_wording"]);
  // The same on a quote price.ts never saw approved: the approval's own hash says the free text is not what it was.
  const direct = priced(also(value(readyQuote(), "use_case", "Reporting"), approval));
  assert.deepEqual(direct.waits, ["legal_wording"]);
  assert.match(direct.legal!.note, /free text changed after the quote was approved/);
  // A clause edit put back to the template's, with the free text as legal saw it, needs nothing.
  const clause = structuredClone(readyQuote());
  const sections = structuredClone(asked.quote["sections"]) as { kind: string; clauses?: { text: string }[] }[];
  sections.find((one) => one.kind === "terms")!.clauses![0]!.text += " Fees are refundable.";
  const edit = priced({ ...clause, sections });
  assert.equal(priced(also(readyQuote(), legal(edit.legal!.wording_hash))).status, "ready");
});

test("the number of a year in its own label is not a time span; a span beside it is", () => {
  const year = (label: string) => priced(readyQuote({ lines: undefined, years: [{ key: "year_1", label, lines: [{ sku: "SEAT", quantity: "20" }] }] })).waits;
  assert.deepEqual(year("Year 1 launch"), []);
  assert.deepEqual(year("Year 1, two months on trial"), ["legal_wording"]);
});

test("a quote nobody approved yet can be edited freely", () => {
  const run = priced(readyQuote({ lines }), { rules: [LIMIT] });
  assert.deepEqual(priced(value(run.quote, "use_case", "Payroll reporting"), { rules: [LIMIT] }).waits, ["PLAT-CORE"]);
});

// ------------------------------------------------------------------- one person for both desks

test("a special term needs the deal desk and legal; one person who holds both roles approves both in one step", () => {
  const quote = readyQuote({ special_terms: [{ heading: "Price hold", text: "Seats added later cost what they cost now." }] });
  const asked = priced(quote);
  assert.deepEqual(asked.waits.map((one) => one.split(":")[0]), ["special_term", "legal_wording"]);
  const hash = asked.legal!.wording_hash;
  // One role is not both.
  assert.deepEqual(priced(also(asked.quote, legal(hash))).waits.map((one) => one.split(":")[0]), ["special_term"]);
  assert.deepEqual(priced(also(asked.quote, legal(hash, { role: "Deal desk" }))).waits.map((one) => one.split(":")[0]), ["special_term", "legal_wording"]);
  const both = priced(also(asked.quote, legal(hash, { role: "General Counsel", roles: ["Deal desk"] })));
  assert.deepEqual([both.status, both.waits], ["ready", []]);
  assert.match(both.report, /approved by Lee Park \(General Counsel and Deal desk\), with the legal wording/);
  const made = document(both);
  assert.equal(made.code, 0, made.stdout);
  for (const [role, name, email] of [["client", "Casey Client", "casey@example.com"], ["provider", "Pat Provider", "pat@example.org"]] as const) assert.equal(cli("sign.ts", ["--document", made.folder, "--role", role, "--name", name, "--email", email, "--now", "2026-12-02T09:00:00Z", "--out", made.folder]).code, 0);
  assert.equal(cli("verify.ts", ["--signed", made.folder]).code, 0);
  // Other text, other approval: for both desks.
  const other = structuredClone(both.quote);
  (other["special_terms"] as { text: string }[])[0]!.text = "Seats added later are free of charge.";
  assert.deepEqual(priced(other).waits.map((one) => one.split(":")[0]), ["special_term", "legal_wording"]);
  // The two titles are the company's to name, and it never covers a discount.
  const rules = [rule({ approver: "Contracts Manager", special_terms_approver: ["Revenue Desk"] }), LIMIT];
  const own = priced({ ...quote, lines }, { rules });
  const mine = (roles: string[]) => priced(also(own.quote, { ...legal(own.legal!.wording_hash), role: undefined, roles }), { rules }).waits.map((one) => one.split(":")[0]);
  assert.deepEqual(mine(["Contracts Manager", "Revenue Desk"]), ["PLAT-CORE"]);
  assert.deepEqual(mine(["Contracts Manager", "Deal desk"]), ["PLAT-CORE", "special_term"]);
});
