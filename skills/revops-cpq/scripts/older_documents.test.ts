import { test } from "node:test";
import assert from "node:assert/strict";
import { cpSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { SKILL_DIR } from "./lib/pipeline.ts";
import { checksumFile, eventHash, GENESIS, readAudit, readManifest, rosterOf, serialiseAudit, serialiseManifest, sha256 } from "./lib/esign.ts";
import type { AuditEvent, Manifest } from "./lib/esign.ts";
import { renderHtml } from "./lib/html.ts";
import { renderPdf } from "./lib/pdf.ts";
import { cli, readyQuote, SAMPLES, scratch, writeJson, writeText } from "./test_helpers.ts";

/**
 * Documents made before wording approval existed. The folders in fixtures/older were made and signed by the skill as it
 * was released before that check: an archive stays intact, and one still to be signed is compared with the template now.
 */

const OLDER = join(SKILL_DIR, "scripts", "fixtures", "older");
const copy = (name: string): string => {
  const to = join(scratch(), name);
  cpSync(join(OLDER, name), to, { recursive: true });
  return to;
};
const verify = (folder: string) => cli("verify.ts", ["--signed", folder]);
const sign = (folder: string, role = "client", more: string[] = []) => cli("sign.ts", ["--document", folder, "--role", role, ...(role === "client" ? ["--name", "Maja Lindqvist", "--email", "maja@example.com", "--now", "2026-12-02T09:00:00Z"] : ["--name", "Ravi Anand", "--email", "ravi@example.org", "--now", "2026-12-02T10:00:00Z"]), "--out", folder, ...more]);
const NOT_ASSESSED = "made before wording approval existed: wording not assessed";

/** The folder with its text or record edited and every hash over it made right again: only the wording can give it away. */
function remade(folder: string, text: (markdown: string) => string, manifestEdit: (manifest: Manifest) => void = () => {}, approvals?: unknown[]): string {
  const read = (name: string) => readFileSync(join(folder, name), "utf8");
  const markdown = text(read("document.md"));
  const manifest = readManifest(read("document.json"));
  manifestEdit(manifest);
  // The page and the PDF are made again too, as anyone with the skill can: only the wording can give the edit away.
  const files = { "document.md": Buffer.from(markdown), "document.html": Buffer.from(renderHtml(markdown, manifest.title)), "document.pdf": renderPdf(markdown, { title: manifest.title, date: manifest.date }).bytes };
  for (const [name, bytes] of Object.entries(files)) {
    writeFileSync(join(folder, name), bytes);
    manifest.files[name as keyof typeof files] = sha256(bytes);
  }
  const manifestText = serialiseManifest(manifest);
  const audit = readAudit(read("audit.json"));
  const { hash: _hash, approvals: had, ...rest } = audit.events[0] as unknown as Record<string, unknown>;
  const kept = approvals ?? had;
  const first = { ...rest, roster: rosterOf(manifest), ...(kept === undefined || (kept as unknown[]).length === 0 ? {} : { approvals: kept }), document_sha256: manifest.files["document.pdf"], manifest_sha256: sha256(manifestText), prev_hash: GENESIS };
  writeFileSync(join(folder, "document.json"), manifestText);
  writeFileSync(join(folder, "document.sha256"), checksumFile({ "document.pdf": manifest.files["document.pdf"], "document.md": manifest.files["document.md"], "document.html": manifest.files["document.html"], "document.json": sha256(manifestText) }));
  writeFileSync(join(folder, "audit.json"), serialiseAudit({ ...audit, events: [{ ...first, hash: eventHash(first as unknown as AuditEvent) } as unknown as AuditEvent] }));
  return folder;
}
const edited = (from: string, to: string) => (markdown: string) => {
  assert.ok(markdown.includes(from), `the fixture does not say ${from}`);
  return markdown.replace(from, to);
};

test("an intact archive from before wording approval verifies as intact, and says the wording was not assessed", () => {
  for (const [name, status] of [["signed", "complete"], ["unsigned", "waiting"], ["special_term", "waiting"]] as const) {
    const run = verify(copy(name));
    assert.equal(run.code, 0, `${name}: ${run.stdout}`);
    assert.deepEqual([run.json["ok"], run.json["status"], run.json["signing_status"], run.json["wording"]], [true, "intact", status, NOT_ASSESSED]);
    assert.ok((run.json["checks"] as { ok: boolean; check: string }[]).every((one) => one.ok && !/wording/.test(one.check)));
  }
});

test("an older archive still fails for what failed before: changed bytes, a broken chain, another signed PDF", () => {
  const bytes = copy("signed");
  writeFileSync(join(bytes, "document.md"), `${readFileSync(join(bytes, "document.md"), "utf8")}\n`);
  assert.equal(verify(bytes).code, 1);
  const pdf = copy("signed");
  writeFileSync(join(pdf, "signed.pdf"), Buffer.concat([readFileSync(join(pdf, "signed.pdf")), Buffer.from("\n")]));
  assert.match(String(verify(pdf).json["error"]), /signed\.pdf matches the sealed hash/);
  const chain = copy("signed");
  writeFileSync(join(chain, "audit.json"), readFileSync(join(chain, "audit.json"), "utf8").replace("2026-09-10T09:00:00Z", "2026-09-10T08:00:00Z"));
  assert.equal(verify(chain).code, 1);
});

/** The folder with another signed PDF in it, and its seal made right again: only the text can give it away. */
function resealed(folder: string, edit: (pdf: string) => string): string {
  const old = readFileSync(join(folder, "signed.pdf"), "latin1");
  const changed = edit(old);
  assert.notEqual(changed, old, "the edit changed nothing");
  const bytes = Buffer.from(changed, "latin1");
  writeFileSync(join(folder, "signed.pdf"), bytes);
  const audit = readAudit(readFileSync(join(folder, "audit.json"), "utf8"));
  const sealed = { ...audit.events.at(-1)!, signed_pdf_sha256: sha256(bytes) } as AuditEvent;
  audit.events[audit.events.length - 1] = { ...sealed, hash: eventHash(sealed) } as AuditEvent;
  writeFileSync(join(folder, "audit.json"), serialiseAudit(audit));
  return folder;
}
const hexOf = (text: string) => Buffer.from(text, "latin1").toString("hex");
const TEXT_CHECK = /signed\.pdf holds the same text/;

test("an older archive signed with long or accented names is intact: a word may break anywhere, a letter may draw as ?", () => {
  for (const name of ["signed_long", "signed_accents"]) {
    const run = verify(copy(name));
    assert.deepEqual([run.code, run.json["status"], run.json["signing_status"]], [0, "intact", "complete"], `${name}: ${run.stdout}`);
  }
});

test("an older signed PDF with a name changed, two names swapped or its end cut off is seen", () => {
  // The same letters in another signature: each role's own name is expected, not any name that was typed.
  const swapped = resealed(copy("signed"), (pdf) => pdf.replaceAll(`<${hexOf("Maja ")}> Tj`, "<@> Tj").replaceAll(`<${hexOf("Ravi ")}> Tj`, `<${hexOf("Maja ")}> Tj`).replaceAll("<@> Tj", `<${hexOf("Ravi ")}> Tj`));
  assert.match(String(verify(swapped).json["error"]), TEXT_CHECK);
  // The last words before the certificate drawn as nothing: what is missing at the end counts as much as what is added.
  const cut = resealed(copy("signed"), (pdf) => {
    const end = pdf.lastIndexOf(`<${hexOf("Certificate ")}> Tj`);
    const at = pdf.lastIndexOf(`<${hexOf("2026-09-11")}> Tj`, end);
    assert.ok(at > 0);
    return pdf.slice(0, at) + pdf.slice(at).replace(hexOf("2026-09-11"), hexOf("          "));
  });
  assert.match(JSON.stringify(verify(cut).json), /leaves out \\"[^"]*2026-09-11/);
  const long = resealed(copy("signed_long"), (pdf) => pdf.replace(hexOf("Holdings"), hexOf("Holding ")));
  assert.match(String(verify(long).json["error"]), TEXT_CHECK);
});

test("another signed PDF sealed into an older folder is seen: it must hold its own document's text, nothing more", () => {
  for (const [from, to] of [["Northport", "Southport"], ["overdue", "forgiven"]] as const) {
    // Same length, so the PDF still reads.
    const folder = resealed(copy("signed"), (pdf) => pdf.replaceAll(hexOf(from), hexOf(to)));
    assert.match(String(verify(folder).json["error"]), /signed\.pdf holds the same text/);
  }
});

test("an older unsigned document whose wording is the template's is signed, by each party", () => {
  const folder = copy("unsigned");
  const first = sign(folder);
  assert.equal(first.code, 0, first.stdout);
  assert.match(String(first.json["wording"]), /made before wording approval existed.*compared with the approved template now.*matches/);
  const second = sign(folder, "provider");
  assert.deepEqual([second.code, second.json["status"]], [0, "complete"], second.stdout);
  const checked = verify(folder);
  assert.deepEqual([checked.code, checked.json["wording"]], [0, NOT_ASSESSED], checked.stdout);
});

test("an older unsigned document whose wording differs is not signed: it asks for legal and says what differs", () => {
  const term = sign(copy("special_term"));
  assert.equal(term.code, 1);
  assert.match(String(term.json["error"]), /made before wording approval existed.*needs legal wording approval/);
  assert.match(String(term.json["error"]), /price\.ts/);
  assert.match(JSON.stringify(term.json["wording_changes"]), /The customer may end this order after twelve months/);
  // Saying no never needs an approval.
  assert.equal(sign(copy("special_term"), "client", ["--decline", "--reason", "Not for us"]).code, 0);

  for (const [from, to, seen] of [
    ["charge interest at the lower of one percent", "charge interest at the lower of nine percent", /nine percent/], // a clause
    ["**2. Taxes** Fees exclude", "**2. Taxes** Fees include", /Fees include/],
    ["## Terms of service\n", "## Side letter\n\nFees are capped.\n\n## Terms of service\n", /Fees are capped/], // a section added
    ["| **Use case** | Stock reporting for the warehouse team |", "| **Use case** | Stock reporting, refunds within thirty days |", /refunds within thirty days/], // a blank
    ["expires at the end of each contract year.", "is paid back to the customer in cash.", /paid back/], // an engine clause's own text
    ["is billed at 0.003 USD per unit, as used.", "is billed at 0.003 USD per unit, as used, and never more than 10 USD.", /never more/],
    ["**Year 1: 2026-10-01 to 2027-09-30**", "**Year 1: 2026-10-01 to 2027-09-30, then free**", /then free/],
    ["| Title | CEO |", "| Title | CEO, who may cancel |", /who may cancel/],
    ["| **Payment terms** | Net 30 |", "| **Payment terms** | Net 30, or when convenient |", /when convenient/],
  ] as const) {
    const run = sign(remade(copy("unsigned"), edited(from, to)));
    assert.equal(run.code, 1, `${to} was signed`);
    assert.match(JSON.stringify(run.json["wording_changes"]), seen);
  }
  const without = sign(remade(copy("unsigned"), (markdown) => markdown.replace(/\*\*3\. Late payment\*\*[^\n]*\n\n/, "")));
  assert.equal(without.code, 1);
  assert.match(JSON.stringify(without.json["wording_changes"]), /"removed".*Late payment/);
});

test("a document that needed legal approval, with the record and the approval taken out, is not signed as an older one", () => {
  const dir = scratch();
  const price = (quote: unknown) => cli("price.ts", ["--catalogue", join(SAMPLES, "products.csv"), "--rules", writeText(dir, "r.csv", "name,kind,skus,families,priority,active,starts_on,ends_on,config\n"), "--quote", writeJson(dir, "q.json", quote), "--out", join(dir, "p")]);
  const quote = readyQuote({ signatories: [{ role: "client", name: "Maja Lindqvist", email: "maja@example.com", title: "CEO" }, { role: "provider", name: "Ravi Anand", email: "ravi@example.org", title: "CRO" }], special_terms: [{ text: "Fees are refundable." }] });
  const asked = price(quote).json["approvals_pending"] as { sku: string; wording_hash?: string }[];
  const ok = price({ ...quote, approved: asked.map((one) => ({ year: "all", sku: one.sku, discount_percent: "0", by: "Lee Park", role: "General Counsel", roles: ["Deal desk"], ...(one.wording_hash === undefined ? {} : { wording_hash: one.wording_hash }) })) });
  assert.equal(ok.json["status"], "ready", ok.stdout);
  const made = (name: string) => {
    const folder = join(dir, name);
    assert.equal(cli("document.ts", ["--quote", join(dir, "p", "priced_quote.json"), "--out", folder]).code, 0);
    return folder;
  };
  const bare = remade(made("a"), (text) => text, (manifest) => { delete manifest.wording; }, []);
  const run = sign(bare);
  assert.equal(run.code, 1);
  assert.match(JSON.stringify(run.json["wording_changes"]), /Fees are refundable/);
  // The approval left in, only the record gone: no older document has both, so it was changed.
  const half = remade(made("b"), (text) => text, (manifest) => { delete manifest.wording; });
  assert.match(String(sign(half).json["error"]), /record of its wording was taken out/);
  assert.match(verify(half).stdout, /record of its wording was taken out/);
});

test("an older document on a company's own template is signed only against an approved copy of that template", () => {
  const folder = remade(copy("unsigned"), edited("**2. Taxes** Fees exclude", "**2. Taxes** Our fees exclude"), (manifest) => { manifest.template = "house_form"; });
  const bare = sign(folder);
  assert.equal(bare.code, 1);
  assert.match(String(bare.json["error"]), /house_form.*--template.*--rules/);
  const dir = scratch();
  const released = JSON.parse(readFileSync(join(SKILL_DIR, "scripts", "earlier_templates", "order_form.5.json"), "utf8")) as { slug: string; sections: { kind: string; clauses?: { text: string }[] }[] };
  released.slug = "house_form";
  for (const section of released.sections) for (const clause of section.clauses ?? []) clause.text = clause.text.replace("Fees exclude", "Our fees exclude");
  const template = writeJson(dir, "house.json", released);
  const hash = String(cli("template.ts", ["show", "--template", template]).json["wording_hash"]);
  const rules = (hashes: string[]) => writeText(dir, "rules.csv", `name,kind,skus,families,priority,active,starts_on,ends_on,config\nLegal,legal_wording,,,0,true,,,"${JSON.stringify({ approved_templates: { house_form: hashes } }).replace(/"/g, '""')}"\n`);
  // Not on the approved list: the signer's own copy proves nothing.
  assert.match(String(sign(folder, "client", ["--template", template]).json["error"]), /not on the approved list/);
  assert.equal(sign(folder, "client", ["--template", template, "--rules", rules(["0".repeat(64)])]).code, 1);
  const good = sign(folder, "client", ["--template", template, "--rules", rules([hash])]);
  assert.equal(good.code, 0, good.stdout);
});

test("a quote made on an earlier release of the starter keeps its wording without approval", () => {
  const dir = scratch();
  for (const number of [1, 2, 3, 4, 5, 6]) {
    const path = join(SKILL_DIR, "scripts", "earlier_templates", `order_form.${number}.json`);
    const quote = readyQuote({ sections: (JSON.parse(readFileSync(path, "utf8")) as { sections: unknown }).sections });
    const run = cli("price.ts", ["--catalogue", join(SAMPLES, "products.csv"), "--rules", writeText(dir, "r.csv", "name,kind,skus,families,priority,active,starts_on,ends_on,config\n"), "--quote", writeJson(dir, "q.json", quote), "--out", join(dir, `p${number}`)]);
    assert.deepEqual(run.json["wording_changes"], 0, `release ${number}: ${JSON.stringify(run.json["approvals_pending"])}`);
    // Its own copy still prints the drafter's note: the seller is told to take it out.
    assert.match(JSON.stringify(run.json["lint_warnings"]), /a note to whoever drafts the document/);
  }
});
