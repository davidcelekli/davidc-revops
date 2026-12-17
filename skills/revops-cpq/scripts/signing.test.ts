import { test } from "node:test";
import assert from "node:assert/strict";
import { cpSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { SKILL_DIR } from "./lib/pipeline.ts";
import { checksumFile, eventHash, GENESIS, sha256 } from "./lib/esign.ts";
import { renderHtml } from "./lib/html.ts";
import { renderPdf } from "./lib/pdf.ts";
import { cli, readyQuote, SAMPLES, scratch, writeJson, writeText } from "./test_helpers.ts";

/** What goes under a signature: the typed name, and a PDF and a page that say what the recorded document says. */

type Json = Record<string, unknown>;
const HEADER = "name,kind,skus,families,priority,active,starts_on,ends_on,config";
function made(quote: Json = readyQuote(), rules: string[] = [], template?: string): string {
  const dir = scratch();
  const priced = cli("price.ts", ["--catalogue", join(SAMPLES, "products.csv"), "--rules", writeText(dir, "r.csv", `${[HEADER, ...rules].join("\n")}\n`), "--quote", writeJson(dir, "q.json", quote), "--out", join(dir, "p")]);
  assert.equal(priced.json["status"], "ready", priced.stdout);
  const document = cli("document.ts", ["--quote", join(dir, "p", "priced_quote.json"), ...(template === undefined ? [] : ["--template", template]), "--out", join(dir, "d")]);
  assert.equal(document.code, 0, document.stdout);
  return join(dir, "d");
}
const signAs = (folder: string, name: string, role = "client", more: string[] = []) => cli("sign.ts", ["--document", folder, "--role", role, "--name", name, "--email", role === "client" ? "casey@example.com" : "pat@example.org", "--now", role === "client" ? "2026-12-01T10:00:00Z" : "2026-12-02T10:00:00Z", "--out", folder, ...more]);
const copy = (folder: string) => {
  const to = join(scratch(), "d");
  cpSync(folder, to, { recursive: true });
  return to;
};
const failed = (run: { json: Json }) => ((run.json["checks"] ?? []) as { check: string; ok: boolean; detail?: string }[]).filter((one) => !one.ok);

/** Files of a folder replaced, and every hash over them made right again. */
function rehashed(folder: string, files: Partial<Record<"document.md" | "document.html" | "document.pdf", string | Buffer>>): string {
  for (const [name, bytes] of Object.entries(files)) writeFileSync(join(folder, name), bytes);
  const manifest = JSON.parse(readFileSync(join(folder, "document.json"), "utf8"));
  for (const name of Object.keys(manifest.files)) manifest.files[name] = sha256(readFileSync(join(folder, name)));
  const text = `${JSON.stringify(manifest, null, 2)}\n`;
  writeFileSync(join(folder, "document.json"), text);
  writeFileSync(join(folder, "document.sha256"), checksumFile({ "document.pdf": manifest.files["document.pdf"], "document.md": manifest.files["document.md"], "document.html": manifest.files["document.html"], "document.json": sha256(text) }));
  const audit = JSON.parse(readFileSync(join(folder, "audit.json"), "utf8"));
  const first = { ...audit.events[0], document_sha256: manifest.files["document.pdf"], manifest_sha256: sha256(text), prev_hash: GENESIS };
  first.hash = eventHash(first);
  writeFileSync(join(folder, "audit.json"), `${JSON.stringify({ ...audit, events: [first] }, null, 2)}\n`);
  return folder;
}
const said = (folder: string, name: string) => readFileSync(join(folder, name), "utf8");

// ------------------------------------------------------------------- the typed name

test("a typed signature is a name: a condition or a note in it is refused", () => {
  const folder = made();
  for (const name of ["Casey Client (if the board agrees)", "Casey Client, with a full refund", "Casey Client 90 days", "I do not agree to clause two", "Casey Client; no renewal", "x".repeat(101), "Casey​ Client"]) {
    const run = signAs(copy(folder), name);
    assert.equal(run.code, 1, `${name} was taken as a signature`);
    assert.match(String(run.json["error"]), /--name must be the signer's own name/);
  }
});

test("names from everywhere sign, and one that is not the quote's is shown as different", () => {
  const folder = made();
  for (const name of ["Zoë Šimková-O’Brien", "山田太郎", "Jan van der Berg III, Esq.", "J. R. Alder"]) {
    const run = signAs(copy(folder), name);
    assert.equal(run.code, 0, run.stdout);
    assert.deepEqual(run.json["name_differs"], { role: "client", named: "Casey Client", typed: name });
  }
  for (const name of ["Casey Client", "casey client"]) {
    const run = signAs(copy(folder), name);
    assert.deepEqual([run.code, run.json["name_differs"]], [0, undefined]);
  }
});

// ------------------------------------------------------------------- one document, three files

test("a PDF or a page that says something else than document.md is seen, though every hash is right", () => {
  const folder = made();
  const other = made(readyQuote({ lines: [{ sku: "SEAT", quantity: "3" }] }));
  for (const name of ["document.pdf", "document.html"] as const) {
    const swapped = rehashed(copy(folder), { [name]: readFileSync(join(other, name)) });
    const signed = signAs(swapped, "Casey Client");
    assert.equal(signed.code, 1, `another quote's ${name} was signed`);
    assert.match(String(signed.json["error"]), new RegExp(`${name.replace(".", "\\.")} does not say what document\\.md says`));
    assert.deepEqual(failed(cli("verify.ts", ["--signed", swapped])).map((one) => one.check), [`${name} says what document.md says`]);
  }
  // The same files with every hash taken again are still intact.
  assert.equal(cli("verify.ts", ["--signed", rehashed(copy(folder), {})]).code, 0);
});

test("a folder from before wording was recorded is held to the same text, however its pages were laid out", () => {
  const older = (name: string) => {
    const to = join(scratch(), name);
    cpSync(join(SKILL_DIR, "scripts", "fixtures", "older", name), to, { recursive: true });
    return to;
  };
  assert.equal(cli("verify.ts", ["--signed", older("unsigned")]).code, 0);
  const swapped = rehashed(older("unsigned"), { "document.pdf": readFileSync(join(made(), "document.pdf")) });
  assert.deepEqual(failed(cli("verify.ts", ["--signed", swapped])).map((one) => one.check), ["document.pdf says what document.md says"]);
  // Text drawn in another way than the skill's own is not read, so it is refused rather than passed over.
  const pdf = readFileSync(join(older("unsigned"), "document.pdf")).toString("latin1");
  const drawn = rehashed(older("unsigned"), { "document.pdf": Buffer.from(pdf.replace(/\nendstream/, "\nBT /F1 12 Tf 60 60 Td (Half off) Tj ET\nendstream"), "latin1") });
  assert.match(failed(cli("verify.ts", ["--signed", drawn]))[0]?.detail ?? "", /draws text this skill did not write/);
});

test("a clause changed in all three files is seen in a document that needed no approval", () => {
  const folder = made();
  const markdown = said(folder, "document.md");
  const clause = /thirty days before the term ends/;
  assert.match(markdown, clause);
  const manifest = JSON.parse(said(folder, "document.json"));
  const changed = markdown.replace(clause, "three days before the term ends");
  const edited = rehashed(copy(folder), { "document.md": changed, "document.html": renderHtml(changed, manifest.title), "document.pdf": renderPdf(changed, { title: manifest.title, date: manifest.date }).bytes });
  const signed = signAs(edited, "Casey Client");
  assert.equal(signed.code, 1, "an edited clause was signed");
  assert.match(JSON.stringify(signed.json["wording_changes"]), /three days before the term ends/);
  assert.deepEqual(failed(cli("verify.ts", ["--signed", edited])).map((one) => one.check), ["document.md reads as its template does"]);
});

test("a document legal approved, or made from a template that is not here, is not faulted for its clauses", () => {
  const dir = scratch();
  const own = JSON.parse(readFileSync(join(SKILL_DIR, "templates", "order_form.json"), "utf8"));
  own.slug = "field_order";
  own.sections.find((one: { kind: string }) => one.kind === "terms").clauses[0].text += " Field work follows the site rules.";
  const path = writeJson(dir, "field_order.json", own);
  const { wording_hash: hash } = cli("template.ts", ["show", "--template", path]).json;
  const folder = made(readyQuote({ template: path }), [`Wording,legal_wording,,,0,true,,,"${JSON.stringify({ approved_templates: { field_order: [hash] } }).replace(/"/g, '""')}"`]);
  const alone = signAs(copy(folder), "Casey Client");
  assert.equal(alone.code, 0, alone.stdout);
  assert.match(String(alone.json["wording"]), /template it was made from is not here/);
  assert.equal(signAs(copy(folder), "Casey Client", "client", ["--template", path]).json["wording"], undefined);
  assert.equal(cli("verify.ts", ["--signed", folder]).code, 0);
});

// ------------------------------------------------------------------- what cannot be made again, and what does not read

test("another signed.pdf sealed with right hashes is seen: it must be the one this document makes", () => {
  const folder = made();
  assert.equal(signAs(folder, "Casey Client").code, 0);
  assert.equal(signAs(folder, "Pat Provider", "provider").json["status"], "complete");
  assert.equal(cli("verify.ts", ["--signed", folder]).code, 0);
  const audit = JSON.parse(said(folder, "audit.json"));
  const pdf = Buffer.from(readFileSync(join(folder, "signed.pdf")).toString("latin1").replace(/<([0-9a-f]{8,})> Tj/, (_, hex: string) => `<${"58".repeat(hex.length / 2)}> Tj`), "latin1");
  writeFileSync(join(folder, "signed.pdf"), pdf);
  const sealed = audit.events.at(-1);
  sealed.signed_pdf_sha256 = sha256(pdf);
  sealed.hash = eventHash(sealed);
  writeFileSync(join(folder, "audit.json"), `${JSON.stringify(audit, null, 2)}\n`);
  assert.deepEqual(failed(cli("verify.ts", ["--signed", folder])).map((one) => one.check), ["signed.pdf regenerates to the same bytes"]);
});

test("a document.json or audit.json that is not of its shape is a failed check, never a crash", () => {
  const folder = made();
  const edits: [string, (one: any) => void][] = [
    ["document.json", (one) => { one.roles = {}; }], ["document.json", (one) => { one.roles[0] = null; }], ["document.json", (one) => { delete one.signatories; }], ["document.json", (one) => { one.files = []; }],
    ["document.json", (one) => { one.replaced_characters = null; }], ["document.json", (one) => { one.title = 4; }], ["document.json", (one) => { one.date = "soon"; }], ["document.json", (one) => { one.wording = null; }], ["document.json", (one) => { one.signatories[0].email = 1; }],
    ["audit.json", (one) => { one.events[0] = null; }], ["audit.json", (one) => { delete one.events[0].roster; }], ["audit.json", (one) => { one.events[0].type = "toString"; }], ["audit.json", (one) => { one.consents = { x: 1 }; }],
  ];
  for (const [name, edit] of edits) {
    const broken = copy(folder);
    const value = JSON.parse(said(broken, name));
    edit(value);
    writeFileSync(join(broken, name), `${JSON.stringify(value, null, 2)}\n`);
    const run = cli("verify.ts", ["--signed", broken]);
    assert.equal(run.code, 1, `${name}: ${edit.toString()}`);
    assert.ok(failed(run).some((one) => one.check === `${name} reads`), `${name}: ${edit.toString()}: ${run.stdout}${JSON.stringify(run.json).slice(0, 300)}`);
  }
});
