import { test } from "node:test";
import assert from "node:assert/strict";
import { existsSync, mkdirSync, readdirSync, readFileSync, renameSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { join } from "node:path";
import { gunzipSync } from "node:zlib";
import type { Section, Template } from "./lib/types.ts";
import { readTemplate } from "./lib/sections.ts";
import { ChangeError } from "./lib/quote.ts";
import { applyTemplateChanges, blankTemplate, readTemplateChanges, templateOutline } from "./lib/template_changes.ts";
import { loadTemplate, SKILL_DIR } from "./lib/pipeline.ts";
import { parseDocument, plain } from "./lib/markdown.ts";
import { cli, legalEntry, ORDER_FORM_FIXTURE, pdfStrings, priceLegal, readyQuote, SAMPLES, scratch, writeJson } from "./test_helpers.ts";

/** Templates: made, inspected, edited with typed changes (all or nothing) and previewed, never signable. */

const orderForm = (): Template => readTemplate(structuredClone(ORDER_FORM_FIXTURE), "fixture");
const edit = (changes: unknown, start: Template = orderForm()) => applyTemplateChanges(start, readTemplateChanges(changes));
const kinds = (template: Template) => template.sections.map((section) => section.kind);
const only = <K extends Section["kind"]>(template: Template, kind: K): Extract<Section, { kind: K }>[] =>
  template.sections.filter((section): section is Extract<Section, { kind: K }> => section.kind === kind);

// ------------------------------------------------------------------- reading and the blank template

test("a template's note is kept when read; the blank template reads and has the parts the spec names", () => {
  assert.equal(orderForm().note, "Example terms, not legal advice. Have your own lawyer review any template before you send it.");
  const blank = readTemplate(JSON.parse(JSON.stringify(blankTemplate("my_form", "My form"))), "t");
  assert.deepEqual([blank.slug, blank.name], ["my_form", "My form"]);
  assert.deepEqual(blank.roles, [{ slug: "client", name: "Customer", kind: "signer", step: 1 }, { slug: "provider", name: "Provider", kind: "signer", step: 2 }]);
  assert.deepEqual(kinds(blank), ["header", "title", "details", "pricing", "terms", "signatures"]);
  const pricing = only(blank, "pricing")[0]!;
  assert.equal(pricing.key, "year_1");
  const terms = only(blank, "terms")[0]!;
  assert.equal(terms.clauses.length, 1);
  assert.equal(terms.clauses[0]!.heading, "Fees");
  assert.match(terms.clauses[0]!.text, /customer pays the net totals shown/);
  assert.deepEqual(only(blank, "signatures")[0]!.parties.map((party) => party.role), ["client", "provider"]);
});

// ------------------------------------------------------------------- template changes

test("set_template renames and sets the note; the slug stays and cannot be set", () => {
  const changed = edit([{ action: "set_template", name: "Reseller order form", note: "Ours." }]);
  assert.deepEqual([changed.slug, changed.name, changed.note], ["order_form", "Reseller order form", "Ours."]);
  assert.equal(edit([{ action: "set_template", note: null }]).note, undefined);
  assert.throws(() => readTemplateChanges([{ action: "set_template", slug: "other" }]), /unknown key "slug"/);
});

test("section changes work on a template as on a quote: insert goes before the signatures by default", () => {
  const before = orderForm();
  const changed = edit([
    { action: "insert_section", section: { kind: "text", title: "Security", body: "Annual penetration test." } },
    { action: "update_section", index: 2, set: { text: "Order Form (reseller)" } },
    { action: "move_section", from: 3, to: 4 },
    { action: "remove_section", index: 1 },
    { action: "replace_section", index: 1, section: { kind: "title", text: "Quote" } },
  ], before);
  assert.equal(changed.sections.length, before.sections.length);
  assert.deepEqual(changed.sections[0], { kind: "title", text: "Quote" });
  assert.deepEqual(changed.sections.at(-2), { kind: "text", title: "Security", body: "Annual penetration test." });
  assert.equal(changed.sections.at(-1)!.kind, "signatures");
  assert.throws(() => edit([{ action: "remove_section", index: 40 }]), /change 1 \(remove_section\) does not apply: there is no section 40; there are 8/);
});

test("clauses: add (first terms section by default, at a place), update (null heading removes it), move, remove", () => {
  const changed = edit([
    { action: "add_clause", heading: "Data protection", text: "Each party follows the data protection law that applies to it." },
    { action: "add_clause", at: 1, text: "Definitions are in the agreement." },
    { action: "update_clause", clause: 3, set: { heading: "Renewal", text: "Renewal is agreed in writing." } },
    { action: "update_clause", clause: 1, set: { heading: null } },
    { action: "move_clause", from: 6, to: 2 },
    { action: "remove_clause", clause: 5 },
  ]);
  const terms = only(changed, "terms")[0]!;
  assert.deepEqual(terms.clauses.map((clause) => clause.heading ?? "(none)"), ["(none)", "Data protection", "Fees", "Renewal", "Governing agreement"]);
  assert.equal(terms.clauses[3]!.text, "Renewal is agreed in writing.");
});

test("clauses: refused on a section that is not terms, past the end, or when it would remove the last clause", () => {
  assert.throws(() => edit([{ action: "add_clause", section: 2, text: "x" }]), /change 1 \(add_clause\) does not apply: section 2 is a title section, not terms/);
  assert.throws(() => edit([{ action: "update_clause", clause: 9, set: { text: "x" } }]), /there is no clause 9; the section has 4/);
  assert.throws(() => edit([{ action: "move_clause", from: 1, to: 9 }]), /change 1 \(move_clause\) does not apply: there is no clause 9; the section has 4/);
  const one = edit([{ action: "replace_section", index: 7, section: { kind: "terms", clauses: [{ text: "Only one." }] } }]);
  assert.throws(() => edit([{ action: "remove_clause", clause: 1 }], one), /is the section's last clause; remove the section instead/);
  const noTerms = edit([{ action: "remove_section", index: 7 }]);
  assert.throws(() => edit([{ action: "add_clause", text: "x" }], noTerms), /the template has no terms section; add one with insert_section/);
});

test("rows: details rows and table rows are added, updated and removed; a pricing section has no rows", () => {
  const changed = edit([
    { action: "add_row", section: 4, row: { label: "VAT number", value: "{{customer.vat}}" } },
    { action: "add_row", section: 4, at: 1, row: { label: "Account", value: "{{account_id}}" } },
    { action: "update_row", section: 4, row: 2, set: { label: "Customer name" } },
    { action: "remove_row", section: 4, row: 3 },
    { action: "insert_section", section: { kind: "table", title: "Contacts", columns: ["Role", "Name"], rows: [["Billing", "A"]] } },
    { action: "add_row", section: 8, row: ["Legal", "B"] },
    { action: "update_row", section: 8, row: 1, set: { Name: "Accounts team" } },
    { action: "update_row", section: 8, row: 2, set: ["Legal", "Counsel"] },
  ]);
  const details = changed.sections[3] as Extract<Section, { kind: "details" }>;
  assert.deepEqual(details.rows.map((row) => row.label), ["Account", "Customer name", "Contact", "Contact email", "Order number", "Offer valid until", "VAT number"]);
  const table = changed.sections[7] as Extract<Section, { kind: "table" }>;
  assert.deepEqual(table.rows, [["Billing", "Accounts team"], ["Legal", "Counsel"]]);
  assert.throws(() => edit([{ action: "add_row", section: 6, row: { label: "x", value: "y" } }]), /section 6 is a pricing section; rows are edited on details and table sections/);
  assert.throws(() => edit([{ action: "add_row", section: 4, row: ["a", "b"] }]), /a details row is \{label, value\}/);
  assert.throws(() => edit([{ action: "update_row", section: 8, row: 1, set: { Nope: "x" } }], changed), /the table has no column "Nope"/);
  assert.throws(() => edit([{ action: "remove_row", section: 4, row: 99 }]), /there is no row 99/);
});

test("set_pricing: drop the SKU column and show the discount total; a table without its total column is refused", () => {
  const changed = edit([{ action: "set_pricing", columns: ["description", "quantity", "unit_price", "discount", "total"], show_discount_total: true, show_list_total: false, title: "Fees", note: "Prices exclude tax." }]);
  const pricing = only(changed, "pricing")[0]!;
  assert.deepEqual([pricing.columns, pricing.show_list_total, pricing.show_discount_total, pricing.title, pricing.note], [["description", "quantity", "unit_price", "discount", "total"], false, true, "Fees", "Prices exclude tax."]);
  assert.equal(only(edit([{ action: "set_pricing", title: null }]), "pricing")[0]!.title, undefined);
  assert.throws(() => edit([{ action: "set_pricing", columns: ["sku", "description", "quantity"] }]), /change 1 \(set_pricing\) does not apply: .*needs its item and total columns/);
  assert.throws(() => edit([{ action: "set_pricing", section: 2, title: "x" }]), /section 2 is a title section, not pricing/);
});

test("signers: a cc role has no signature block, a signer gets one, and role and party stay in step", () => {
  const changed = edit([
    { action: "add_signer", slug: "finance", name: "Finance", kind: "cc", step: 3 },
    { action: "add_signer", slug: "reseller", name: "Reseller", kind: "signer", step: 2, label: "{{reseller_name}}", lines: ["name", "signature", "date"] },
  ]);
  assert.deepEqual(changed.roles.map((role) => [role.slug, role.kind, role.step]), [["client", "signer", 1], ["provider", "signer", 2], ["finance", "cc", 3], ["reseller", "signer", 2]]);
  const parties = () => only(changed, "signatures")[0]!.parties;
  assert.deepEqual(parties().map((party) => party.role), ["client", "provider", "reseller"]);
  assert.deepEqual(parties()[2], { role: "reseller", label: "{{reseller_name}}", lines: ["name", "signature", "date"] });
  // signer -> cc removes its party; cc -> signer gives it one, labelled with its name.
  const swapped = edit([{ action: "update_signer", slug: "reseller", set: { kind: "cc" } }, { action: "update_signer", slug: "finance", set: { kind: "signer", step: 1, name: "Finance team" } }], changed);
  assert.deepEqual(only(swapped, "signatures")[0]!.parties.map((party) => [party.role, party.label]), [["client", "{{customer.name}}"], ["provider", "{{seller_name}}"], ["finance", "Finance team"]]);
  const relabelled = edit([{ action: "update_signer", slug: "provider", set: { label: "Seller", lines: ["name", "date"] } }]);
  assert.deepEqual(only(relabelled, "signatures")[0]!.parties[1], { role: "provider", label: "Seller", lines: ["name", "date"] });
  const removed = edit([{ action: "remove_signer", slug: "reseller" }, { action: "remove_signer", slug: "finance" }], changed);
  assert.deepEqual([removed.roles.map((role) => role.slug), only(removed, "signatures")[0]!.parties.map((party) => party.role)], [["client", "provider"], ["client", "provider"]]);
});

test("signers: refused when the slug is taken or unknown, a cc is given a block, or the last signer would go", () => {
  assert.throws(() => edit([{ action: "add_signer", slug: "client", name: "Again", kind: "signer", step: 1 }]), /the role client already exists/);
  assert.throws(() => edit([{ action: "add_signer", slug: "audit", name: "Audit", kind: "cc", step: 1, label: "x" }]), /a cc role has no signature block, so no label or lines/);
  assert.throws(() => edit([{ action: "update_signer", slug: "nobody", set: { step: 2 } }]), /there is no role nobody/);
  const single = edit([{ action: "remove_signer", slug: "provider" }]);
  assert.deepEqual(single.roles.map((role) => role.slug), ["client"]);
  assert.throws(() => edit([{ action: "remove_signer", slug: "client" }], single), /client is the last signer; a template needs one/);
  assert.throws(() => edit([{ action: "update_signer", slug: "client", set: { kind: "cc" } }], single), /client is the last signer; a template needs one/);
});

test("add_signer makes a signatures section at the end when the template has none", () => {
  // A template that already lacks its block: those problems were there before, so only new ones are refused.
  const start = { ...orderForm(), sections: orderForm().sections.filter((section) => section.kind !== "signatures") };
  const none = edit([{ action: "add_signer", slug: "witness", name: "Witness", kind: "signer", step: 3 }], start);
  const last = none.sections.at(-1)!;
  assert.equal(last.kind, "signatures");
  assert.deepEqual(last.kind === "signatures" ? last.parties.map((party) => party.role) : null, ["witness"]);
});

test("all or nothing: a later change that fails reports its number and leaves the template untouched", () => {
  const start = orderForm();
  const snapshot = structuredClone(start);
  assert.throws(() => edit([{ action: "set_template", name: "Changed" }, { action: "remove_clause", clause: 77 }], start),
    (error: unknown) => error instanceof ChangeError && /^change 2 \(remove_clause\) does not apply: there is no clause 77; the section has 4; no change was applied$/.test(error.message));
  assert.deepEqual(start, snapshot);
  // A change whose result would not read as a template is refused by number too.
  assert.throws(() => edit([{ action: "set_template", name: "Fine" }, { action: "update_section", index: 8, set: { parties: [{ role: "ghost", label: "Ghost" }] } }]), /change 2 \(update_section\) does not apply: .*does not declare/);
  // A change that leaves a signer without a signature block is refused: documents from it would be.
  assert.throws(() => edit([{ action: "remove_section", index: 8 }]), /change 1 \(remove_section\) does not apply: .*the signer role client has no signature block/);
  assert.throws(() => readTemplateChanges([{ action: "paint_it" }]), /must be one of/);
  assert.throws(() => readTemplateChanges({ changes: [] }), /needs at least 1 item/);
});

// ------------------------------------------------------------------- the outline

test("the outline numbers sections from 1 with a one-line summary, lists variables with where, and lists problems", () => {
  const outline = templateOutline(orderForm());
  assert.deepEqual([outline.slug, outline.name, outline.note], ["order_form", "Order form", "Example terms, not legal advice. Have your own lawyer review any template before you send it."]);
  assert.deepEqual(outline.sections.map((one) => `${one.n} ${one.kind}`), ["1 header", "2 title", "3 text", "4 details", "5 details", "6 pricing", "7 terms", "8 signatures"]);
  const summary = (n: number) => outline.sections[n - 1]!.summary;
  assert.equal(summary(2), "Order Form");
  assert.match(summary(3), /^\*\*Example terms, not legal advice\.\*\* Replace them/);
  assert.equal(summary(4), "Customer: Customer, Billing address, Contact, Contact email, Order number, Offer valid until");
  assert.equal(summary(6), "Pricing (year_1): sku, description, quantity, unit_price, discount, total; list total, discount total");
  assert.equal(summary(7), "Commercial terms: 1. Fees; 2. Term and renewal; 3. More units; 4. Governing agreement");
  assert.equal(summary(8), "Signatures: client, provider");
  const names = outline.variables.map((one) => one.name);
  assert.deepEqual(names, [...names].sort());
  assert.deepEqual(outline.variables.find((one) => one.name === "seller_name")!.where, ["section 1 (header)", "section 8 (signatures)"]);
  assert.deepEqual(outline.variables.find((one) => one.name === "client.email")!.where, ["section 4 (details)"]);
  assert.deepEqual(outline.problems, []);
  const broken = templateOutline({ ...orderForm(), sections: orderForm().sections.filter((section) => section.kind !== "signatures") });
  assert.deepEqual(broken.problems, ["the signer role client has no signature block, so a document from this template is refused", "the signer role provider has no signature block, so a document from this template is refused"]);
});

// ------------------------------------------------------------------- the CLI: new, show, edit

test("template.ts new writes a validated template, refuses to overwrite without --force, and never writes into templates/", () => {
  const dir = scratch();
  const out = join(dir, "mine.json");
  const made = cli("template.ts", ["new", "--from", "blank", "--slug", "my_form", "--name", "My form", "--out", out]);
  assert.equal(made.code, 0, made.stdout);
  assert.deepEqual([made.json["slug"], made.json["name"], (made.json["sections"] as unknown[]).length], ["my_form", "My form", 6]);
  assert.equal(readTemplate(JSON.parse(readFileSync(out, "utf8")), "t").slug, "my_form");
  const again = cli("template.ts", ["new", "--from", "order_form", "--slug", "my_form", "--name", "My form", "--out", out]);
  assert.deepEqual([again.code, /already exists; pass --force/.test(String(again.json["error"]))], [1, true]);
  const forced = cli("template.ts", ["new", "--from", "order_form", "--slug", "reseller_form", "--name", "Reseller order form", "--out", out, "--force"]);
  assert.equal(forced.code, 0, forced.stdout);
  assert.deepEqual([JSON.parse(readFileSync(out, "utf8")).slug, JSON.parse(readFileSync(out, "utf8")).note], ["reseller_form", orderForm().note]);
  const fromFile = cli("template.ts", ["new", "--from", out, "--slug", "copy_two", "--name", "Copy", "--out", join(dir, "two.json")]);
  assert.equal(fromFile.code, 0, fromFile.stdout);
  const before = readdirSync(join(SKILL_DIR, "templates")).sort();
  // Templates/ and TEMPLATES/ are the starters folder only on a case-insensitive disk (macOS, Windows); on Linux
  // they are other folders, which the guard rightly lets you write, so test them only where they alias.
  const caseInsensitive = existsSync(join(SKILL_DIR, "TEMPLATES"));
  const aliases = caseInsensitive ? ["Templates/zz.json", join(SKILL_DIR, "TEMPLATES", "deep", "x.json")] : [];
  for (const target of ["templates/mine.json", join(SKILL_DIR, "templates", "order_form.json"), "./templates/../templates/x.json", ...aliases]) {
    const refused = cli("template.ts", ["new", "--from", "blank", "--slug", "x", "--name", "X", "--out", target, "--force"]);
    assert.equal(refused.code, 1, target);
    assert.match(String(refused.json["error"]), /never written; copy it with `new --from <starter>/);
  }
  assert.deepEqual(readdirSync(join(SKILL_DIR, "templates")).sort(), before);
  assert.match(String(cli("template.ts", ["new", "--from", "blank", "--slug", "Bad Slug", "--name", "X", "--out", join(dir, "b.json")]).json["error"]), /--slug/);
  assert.match(String(cli("template.ts", ["fly"]).json["error"]), /the first argument is the job: new, show, edit or preview/);
  assert.match(String(cli("template.ts", []).json["error"]), /the first argument is the job/);
});

test("template.ts show prints the outline (exit 0), and exits 0 listing the problem when the file does not read", () => {
  const shown = cli("template.ts", ["show", "--template", "order_form"]);
  assert.equal(shown.code, 0, shown.stdout);
  assert.deepEqual([shown.json["slug"], (shown.json["sections"] as unknown[]).length, shown.json["problems"]], ["order_form", 13, []]);
  assert.equal((shown.json["sections"] as { summary: string }[])[5]!.summary, "Services: one row per product on the quote (name, description)");
  const dir = scratch();
  const bad = writeJson(dir, "bad.json", { slug: "bad", name: "Bad", roles: [{ slug: "client", name: "C" }], sections: [{ kind: "signatures", parties: [{ role: "ghost", label: "G" }] }] });
  const shownBad = cli("template.ts", ["show", "--template", bad]);
  assert.equal(shownBad.code, 0, shownBad.stdout);
  assert.equal(shownBad.json["readable"], false);
  assert.match((shownBad.json["problems"] as string[])[0]!, /does not declare/);
});

test("template.ts edit applies the changes to a copy and prints the outline with the count; a failing change writes nothing", () => {
  const dir = scratch();
  const start = join(dir, "start.json");
  assert.equal(cli("template.ts", ["new", "--from", "order_form", "--slug", "my_form", "--name", "My form", "--out", start]).code, 0);
  const out = join(dir, "edited.json");
  const edited = cli("template.ts", ["edit", "--template", start, "--changes", join(SAMPLES, "template_changes.json"), "--out", out]);
  assert.equal(edited.code, 0, edited.stdout);
  assert.equal(edited.json["applied"], readTemplateChanges(JSON.parse(readFileSync(join(SAMPLES, "template_changes.json"), "utf8"))).length);
  assert.deepEqual(edited.json["problems"], []);
  const written = readTemplate(JSON.parse(readFileSync(out, "utf8")), "t");
  assert.equal(written.slug, "my_form");
  assert.ok(written.roles.some((role) => role.slug === "finance" && role.kind === "cc"));
  assert.ok(written.roles.some((role) => role.slug === "reseller" && role.kind === "signer" && role.step === 2));
  const pricing = only(written, "pricing")[0]!;
  assert.ok(!pricing.columns.includes("sku") && pricing.show_discount_total);
  const failing = writeJson(dir, "fail.json", [{ action: "set_template", name: "Never" }, { action: "remove_signer", slug: "nobody" }]);
  const refused = cli("template.ts", ["edit", "--template", start, "--changes", failing, "--out", join(dir, "never.json")]);
  assert.equal(refused.code, 1);
  assert.match(String(refused.json["error"]), /^change 2 \(remove_signer\) does not apply: there is no role nobody; no change was applied$/);
  assert.ok(!existsSync(join(dir, "never.json")));
  assert.equal(cli("template.ts", ["edit", "--template", start, "--changes", failing, "--out", "templates/x.json"]).code, 1);
  const overwrite = cli("template.ts", ["edit", "--template", start, "--changes", join(SAMPLES, "template_changes.json"), "--out", start]);
  assert.match(String(overwrite.json["error"]), /already exists; pass --force/);
});

// ------------------------------------------------------------------- a template file on a quote

test("document.ts keeps a quote's own section changes when its template is a file, and says which sections it used", () => {
  const dir = scratch();
  const file = join(dir, "mine.json");
  assert.equal(cli("template.ts", ["edit", "--template", "order_form", "--changes", join(SAMPLES, "template_changes.json"), "--out", file]).code, 0);
  const quote = JSON.parse(readFileSync(join(SAMPLES, "quote_annual.json"), "utf8"));
  quote.template = file;
  quote.signatories.push({ role: "reseller", name: "Rae Seller", email: "rae@example.net" });
  const changes = writeJson(dir, "c.json", [{ action: "insert_section", section: { kind: "text", title: "Quote-only note", body: "Added on this quote." } }]);
  const priced = priceLegal(["--catalogue", join(SAMPLES, "products.csv"), "--rules", join(SAMPLES, "price_rules.csv"), "--quote", writeJson(dir, "q.json", quote), "--changes", changes, "--out", join(dir, "p")]);
  assert.equal(priced.json["status"], "ready", priced.stdout);
  const make = (name: string, extra: string[] = []) => {
    const result = cli("document.ts", ["--quote", join(dir, "p", "priced_quote.json"), ...extra, "--out", join(dir, name)]);
    assert.equal(result.code, 0, result.stdout);
    return { result, markdown: readFileSync(join(dir, name, "document.md"), "utf8") };
  };
  for (const [name, extra] of [["own", []], ["same_path", ["--template", join(dir, ".", "mine.json")]]] as const) {
    const { result, markdown } = make(name, [...extra]);
    assert.equal(result.json["sections_from"], "quote", name);
    assert.match(markdown, /## Quote-only note/, name);
    assert.match(markdown, /Data protection/, name);
  }
  // Another template replaces the sections, the quote's change with them.
  const other = cli("document.ts", ["--quote", join(dir, "p", "priced_quote.json"), "--template", "order_form", "--out", join(dir, "other")]);
  assert.equal(other.json["sections_from"], "template", other.stdout);
  assert.doesNotMatch(readFileSync(join(dir, "other", "document.md"), "utf8"), /Quote-only note/);
});

test("document.ts with a starter named by short name or by its file keeps the quote's sections", () => {
  const dir = scratch();
  const changes = writeJson(dir, "c.json", [{ action: "insert_section", section: { kind: "text", title: "Quote-only note", body: "Added." } }]);
  assert.equal(priceLegal(["--catalogue", join(SAMPLES, "products.csv"), "--rules", join(SAMPLES, "price_rules.csv"), "--quote", join(SAMPLES, "quote_annual.json"), "--changes", changes, "--out", join(dir, "p")]).code, 0);
  for (const [name, template] of [["short", "order_form"], ["file", join(SKILL_DIR, "templates", "order_form.json")]] as const) {
    const result = cli("document.ts", ["--quote", join(dir, "p", "priced_quote.json"), "--template", template, "--out", join(dir, name)]);
    assert.deepEqual([result.code, result.json["sections_from"]], [0, "quote"], result.stdout);
    assert.match(readFileSync(join(dir, name, "document.md"), "utf8"), /## Quote-only note/);
  }
});

// ------------------------------------------------------------------- preview

function previewOf(template: string, extra: string[] = []) {
  const out = join(scratch(), "preview");
  const result = cli("template.ts", ["preview", "--template", template, ...extra, "--out", out]);
  const read = (name: string) => readFileSync(join(out, name), "utf8");
  return { out, result, read };
}

test("preview prices the example quote with the engine, marks unfilled variables, says it is not for signature, and writes nothing signable", () => {
  const dir = scratch();
  const edited = join(dir, "edited.json");
  assert.equal(cli("template.ts", ["new", "--from", "order_form", "--slug", "my_form", "--name", "My form", "--out", join(dir, "start.json")]).code, 0);
  assert.equal(cli("template.ts", ["edit", "--template", join(dir, "start.json"), "--changes", join(SAMPLES, "template_changes.json"), "--out", edited]).code, 0);
  const { out, result, read } = previewOf(edited);
  assert.equal(result.code, 0, result.stdout);
  assert.deepEqual(readdirSync(out).sort(), ["preview.html", "preview.md", "preview.pdf"]);
  const markdown = read("preview.md");
  assert.equal(markdown.split("\n")[0], "**Preview: not for signature**");
  assert.match(read("preview.html"), /<main>\n<p><strong>Preview: not for signature<\/strong><\/p>/);
  assert.ok(pdfStrings(readFileSync(join(out, "preview.pdf")))[0]!.startsWith("Preview: not for signature"));
  // The example quote names no reseller: its variables show as [name] and are listed.
  assert.deepEqual(result.json["unfilled"], ["reseller.name"]);
  assert.match(markdown, /\\\[reseller\.name\\\]/);
  // Money comes from the engine: the same total price.ts gives for the same quote.
  const priced = cli("price.ts", ["--catalogue", join(SAMPLES, "products.csv"), "--rules", join(SAMPLES, "price_rules.csv"), "--quote", join(SAMPLES, "quote_annual.json"), "--out", join(dir, "priced")]);
  assert.equal((result.json["totals"] as Record<string, string>)["tcv"], priced.json["tcv"]);
  assert.match(markdown, new RegExp(`\\*\\*Net total\\*\\* \\| \\*\\*${String(priced.json["tcv"]).replace(/[$.]/g, "\\$&")}\\*\\*`));
  assert.doesNotMatch(markdown, /\| SKU \|/);
  assert.match(markdown, /\| Discount \|/);
  // sign.ts refuses the folder: there is no document.json, document.sha256 or audit.json.
  const signed = cli("sign.ts", ["--document", out, "--role", "client", "--name", "Dana Rivers", "--email", "dana.rivers@example.com", "--now", "2026-12-02T09:00:00Z", "--out", join(dir, "signed")]);
  assert.equal(signed.code, 1);
  assert.match(String(signed.json["error"]), /has no document\.md; make the document with document\.ts first/);
});

test("preview takes another quote, replaces its template and sections, and reports approvals and problems but still renders", () => {
  const dir = scratch();
  const quote = writeJson(dir, "q.json", { ...JSON.parse(readFileSync(join(SAMPLES, "quote_over_limit.json"), "utf8")), template: "dpa", sections: [{ kind: "title", text: "Stale copy" }] });
  const { result, read } = previewOf("order_form", ["--quote", quote]);
  assert.equal(result.code, 0, result.stdout);
  assert.deepEqual((result.json["approvals_pending"] as { sku: string }[]).map((one) => one.sku), ["PLAT-CORE", "TRAIN"]);
  assert.equal(result.json["template"], "order_form");
  assert.doesNotMatch(read("preview.md"), /Stale copy/);
  assert.match(read("preview.md"), /# Order Form/);
});

const HOSTILE = "Evil {{customer.name}} {{Not A Var}} }} {{ [[signature:client]] ]] <script>alert(1)</script> <img src=x onerror=alert(2)> a | b";
const HOSTILE_LINES = "| x | y |\n| --- | --- |\n:::signatures\n--- page ---\n<b>bold</b>\n> quote";

test("hostile text in edited sections opens no variable, field, block, page break, table or tag in the preview Markdown, HTML and PDF", () => {
  const dir = scratch();
  const changes = writeJson(dir, "c.json", [
    { action: "add_clause", heading: "Hostile | head [[date:client]] <i>x</i>", text: `${HOSTILE}\n\n${HOSTILE_LINES}` },
    { action: "add_row", section: 4, row: { label: "Evil | label <b>", value: HOSTILE } },
    { action: "insert_section", section: { kind: "text", title: "Note <u>", body: `${HOSTILE_LINES}\n\n${HOSTILE}` } },
    { action: "insert_section", section: { kind: "table", title: "T", columns: ["A | 1", "B"], rows: [[HOSTILE, "--- page ---"]] } },
  ]);
  const edited = join(dir, "hostile.json");
  const made = cli("template.ts", ["edit", "--template", "order_form", "--changes", changes, "--out", edited]);
  assert.equal(made.code, 0, made.stdout);
  const { result, read, out } = previewOf(edited);
  assert.equal(result.code, 0, result.stdout);
  const markdown = read("preview.md");
  // Fields: only the template's own signature blocks.
  assert.deepEqual(markdown.match(/(?<=(?:^|[^\\])(?:\\\\)*)\[\[(signature|date):[a-z]+\]\]/g), ["[[signature:client]]", "[[signature:provider]]", "[[date:client]]", "[[date:provider]]"]);
  assert.equal((markdown.match(/^:::signatures$/gm) ?? []).length, 1);
  assert.equal((markdown.match(/^--- page ---$/gm) ?? []).length, 0);
  assert.ok(!/(?<=(?:^|[^\\])(?:\\\\)*)<[a-z/]/i.test(markdown), "an unescaped tag reached the Markdown");
  assert.ok(!/^>/m.test(markdown), "a quote marker reached the Markdown");
  // The live variable filled with the customer; the brace runs that are not variables stay text.
  assert.match(markdown, /Evil Harbor Lane Analytics \{\{Not A Var\}\} \}\} \{\{ /);
  const blocks = parseDocument(markdown);
  // Plain tables: the starter's services table and the inserted table section; no line of hostile text became one.
  const plainTables = blocks.filter((block) => block.type === "table" && block.block === null);
  assert.deepEqual(plainTables.map((block) => (block.type === "table" ? plain(block.header![0]!) : "")), ["Service", "A | 1"]);
  for (const block of blocks) if (block.type === "table") for (const row of block.rows) assert.equal(row.length, block.header?.length ?? row.length);
  const texts = blocks.flatMap((block) => (block.type === "paragraph" ? [plain(block.text)] : block.type === "table" ? block.rows.flat().map((one) => plain(one)) : []));
  assert.ok(texts.some((one) => one.includes("<script>alert(1)</script>")), "the hostile text is shown as text");
  assert.ok(texts.some((one) => one.startsWith("| x | y |")), "the pipe line is shown as text");
  const html = read("preview.html");
  assert.ok(!/<script|<img|<b>|<i>|<u>|<blockquote/i.test(html));
  assert.ok(html.includes("&lt;script&gt;alert(1)&lt;/script&gt;"));
  const pdf = readFileSync(join(out, "preview.pdf"));
  assert.ok(pdfStrings(pdf)[0]!.includes("<script>alert(1)</script>"));
  assert.ok(!/\)\s*Tj/.test(pdf.toString("latin1").replace(/\/(Producer|Creator) \(revops-cpq\)/g, "")));
});

// ------------------------------------------------------------------- pdf.js

const VENDOR = join(SKILL_DIR, "..", "revops-contract-extract", "vendor", "pdfjs");
const HAS_PDFJS = existsSync(join(VENDOR, "pdf.min.mjs.gz")) && existsSync(join(VENDOR, "pdf.worker.min.mjs.gz"));

test("pdf.js (vendored by revops-contract-extract) reads the preview PDF, its banner and the new clause", { skip: HAS_PDFJS ? false : "revops-contract-extract/vendor/pdfjs is not present" }, async () => {
  const g = globalThis as Record<string, unknown>;
  g["DOMMatrix"] ??= class { a = 1; b = 0; c = 0; d = 1; e = 0; f = 0; };
  g["ImageData"] ??= class {};
  g["Path2D"] ??= class {};
  const source = (name: string) => `data:text/javascript;base64,${gunzipSync(readFileSync(join(VENDOR, `${name}.gz`))).toString("base64")}`;
  const warn = console.warn;
  console.warn = () => undefined;
  type Pdfjs = { GlobalWorkerOptions: { workerSrc: string }; getDocument: (options: Record<string, unknown>) => { promise: Promise<{ numPages: number; getPage: (n: number) => Promise<{ getTextContent: () => Promise<{ items: { str?: string }[] }> }>; destroy: () => Promise<void> }> } };
  let pdfjs: Pdfjs;
  try {
    pdfjs = (await import(source("pdf.min.mjs"))) as Pdfjs;
    g["pdfjsWorker"] = await import(source("pdf.worker.min.mjs"));
  } finally {
    console.warn = warn;
  }
  pdfjs.GlobalWorkerOptions.workerSrc = "data:,";
  const dir = scratch();
  const edited = join(dir, "edited.json");
  assert.equal(cli("template.ts", ["edit", "--template", "order_form", "--changes", join(SAMPLES, "template_changes.json"), "--out", edited]).code, 0);
  const { out, result } = previewOf(edited);
  const doc = await pdfjs.getDocument({ data: new Uint8Array(readFileSync(join(out, "preview.pdf"))), isEvalSupported: false, disableFontFace: true, useSystemFonts: false, useWorkerFetch: false, stopAtErrors: true, verbosity: 0 }).promise;
  assert.equal(doc.numPages, result.json["pages"]);
  let text = "";
  for (let page = 1; page <= doc.numPages; page += 1) text += `${(await (await doc.getPage(page)).getTextContent()).items.map((item) => item.str ?? "").join(" ")}\n`;
  assert.match(text, /Preview: not for signature/);
  assert.match(text, /Data protection/);
  await doc.destroy();
});

test("review P0: a doubled backslash in a clause opens no tag and no link in preview.md or document.md", () => {
  const dir = scratch();
  const text = "A \\\\<img src=x onerror=alert(1)\\\\> B \\\\[here\\\\](https://evil.example) C \\\\\\<b\\\\\\>";
  const changes = writeJson(dir, "c.json", [{ action: "add_clause", text }]);
  const edited = join(dir, "t2.json");
  assert.equal(cli("template.ts", ["edit", "--template", "order_form", "--changes", changes, "--out", edited]).code, 0);
  const { result, read } = previewOf(edited);
  assert.equal(result.code, 0, result.stdout);
  const live = /(?:^|[^\\])(?:\\\\)*(<img|<b|\[here)/m;
  assert.equal(live.exec(read("preview.md")), null);
  // The same text as a quote's own section change, through price.ts and document.ts.
  const quote = writeJson(dir, "q.json", readyQuote());
  const quoteChanges = writeJson(dir, "qc.json", [{ action: "insert_section", section: { kind: "text", title: "Note", body: text } }]);
  assert.equal(priceLegal(["--catalogue", join(SAMPLES, "products.csv"), "--rules", join(SAMPLES, "price_rules.csv"), "--quote", quote, "--changes", quoteChanges, "--out", join(dir, "p")]).json["status"], "ready");
  assert.equal(cli("document.ts", ["--quote", join(dir, "p", "priced_quote.json"), "--out", join(dir, "d")]).code, 0);
  const markdown = readFileSync(join(dir, "d", "document.md"), "utf8");
  assert.match(markdown, /here/);
  assert.equal(live.exec(markdown), null);
});

test("review P1: the quote's own sections are kept for its template by any path from any folder; a moved template is matched by its content", () => {
  const work = scratch();
  const elsewhere = scratch();
  const node = (cwd: string, script: string, args: string[]) => {
    const run = spawnSync(process.execPath, [join(SKILL_DIR, "scripts", script), ...args], { cwd, encoding: "utf8" });
    return { code: run.status, json: JSON.parse(run.stdout) as Record<string, unknown> };
  };
  mkdirSync(join(work, "tpl"));
  assert.equal(cli("template.ts", ["new", "--from", "order_form", "--slug", "mine", "--name", "Mine", "--out", join(work, "tpl", "mine.json")]).code, 0);
  writeJson(work, "q.json", readyQuote({ template: "tpl/mine.json" }));
  writeJson(work, "ch.json", [{ action: "insert_section", section: { kind: "text", title: "Quote-only clause", body: "Added on the quote." } }]);
  const priced = node(work, "price.ts", ["--catalogue", join(SAMPLES, "products.csv"), "--rules", join(SAMPLES, "price_rules.csv"), "--quote", "q.json", "--changes", "ch.json", "--out", "p"]);
  assert.equal(priced.json["status"], "needs_approval", JSON.stringify(priced.json));
  const asked = JSON.parse(readFileSync(join(work, "q.json"), "utf8")) as object;
  writeJson(work, "q.json", { ...asked, approved: [legalEntry(priced.json["approvals_pending"])] });
  assert.equal(node(work, "price.ts", ["--catalogue", join(SAMPLES, "products.csv"), "--rules", join(SAMPLES, "price_rules.csv"), "--quote", "q.json", "--changes", "ch.json", "--out", "p"]).json["status"], "ready");
  const pricedFile = join(work, "p", "priced_quote.json");
  const documentOf = (cwd: string, extra: string[], out: string) => {
    const made = node(cwd, "document.ts", ["--quote", pricedFile, ...extra, "--out", join(elsewhere, out)]);
    return { ...made, markdown: made.code === 0 ? readFileSync(join(elsewhere, out, "document.md"), "utf8") : "" };
  };
  // By absolute path from another folder, and with no --template from another folder.
  for (const [extra, out] of [[["--template", join(work, "tpl", "mine.json")], "abs"], [[], "none"]] as const) {
    const made = documentOf(elsewhere, [...extra], out);
    assert.deepEqual([made.code, made.json["sections_from"]], [0, "quote"], JSON.stringify(made.json));
    assert.match(made.markdown, /Quote-only clause/);
  }
  // The template moved: the same content at the new path still counts as the quote's template; other content does not.
  renameSync(join(work, "tpl", "mine.json"), join(work, "tpl", "moved.json"));
  const moved = documentOf(elsewhere, ["--template", join(work, "tpl", "moved.json")], "moved");
  assert.deepEqual([moved.code, moved.json["sections_from"]], [0, "quote"], JSON.stringify(moved.json));
  const other = documentOf(elsewhere, ["--template", "order_form"], "other");
  assert.deepEqual([other.code, other.json["sections_from"]], [0, "template"], JSON.stringify(other.json));
  // A starter is recorded by name: no absolute path in the file.
  const starter = scratch();
  writeJson(starter, "q.json", readyQuote());
  assert.equal(node(starter, "price.ts", ["--catalogue", join(SAMPLES, "products.csv"), "--rules", join(SAMPLES, "price_rules.csv"), "--quote", "q.json", "--out", "p"]).json["status"], "ready");
  const text = readFileSync(join(starter, "p", "priced_quote.json"), "utf8");
  assert.ok(!text.includes(SKILL_DIR) && !text.includes(starter));
  assert.equal((JSON.parse(text) as { template: { file: unknown } }).template.file, null);
});
