import { test } from "node:test";
import assert from "node:assert/strict";
import { cpSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { makeDocument, price, sign, verify } from "./lib/pipeline.ts";
import { canonicalJson, eventHash, sha256, utc } from "./lib/esign.ts";
import { readyQuote, SAMPLES, scratch, writeJson } from "./test_helpers.ts";

/** The local e-signature record: order of signing, decline, and that verification catches any change. */

function documentFolder(quote: Record<string, unknown> = readyQuote(), template?: string): string {
  const dir = scratch();
  const quotePath = writeJson(dir, "quote.json", quote);
  price({ catalogue: join(SAMPLES, "products.csv"), rules: join(SAMPLES, "price_rules.csv"), quote: quotePath, out: join(dir, "priced") });
  makeDocument({ quote: join(dir, "priced", "priced_quote.json"), ...(template === undefined ? {} : { template }), out: join(dir, "doc") });
  return dir;
}
const CLIENT = { role: "client", name: "Casey Client", email: "casey@example.com", now: "2026-12-01T10:00:00Z" };
const PROVIDER = { role: "provider", name: "Pat Provider", email: "pat@example.org", now: "2026-12-02T10:00:00Z" };

function signedFolder(): string {
  const dir = documentFolder();
  sign({ document: join(dir, "doc"), ...CLIENT, out: join(dir, "signed") });
  sign({ document: join(dir, "doc"), ...PROVIDER, out: join(dir, "signed") });
  return join(dir, "signed");
}

test("canonical JSON sorts keys at every level and the event hash covers every field", () => {
  assert.equal(canonicalJson({ b: 1, a: { d: [2, { z: 1, y: 2 }], c: "x" } }), '{"a":{"c":"x","d":[2,{"y":2,"z":1}]},"b":1}');
  const event = { seq: 1, type: "completed" as const, at: "2026-12-01T00:00:00Z", document_sha256: "a", manifest_sha256: "b", prev_hash: "0".repeat(64) };
  assert.equal(eventHash({ ...event, hash: "ignored" }), sha256('{"at":"2026-12-01T00:00:00Z","document_sha256":"a","manifest_sha256":"b","prev_hash":"0000000000000000000000000000000000000000000000000000000000000000","seq":1,"type":"completed"}'));
});

test("step 1 signs first; the last signer completes the document with signed.pdf and a sealed chain", () => {
  const dir = documentFolder();
  assert.throws(() => sign({ document: join(dir, "doc"), ...PROVIDER, out: join(dir, "signed") }), /not provider's turn/);
  const first = sign({ document: join(dir, "doc"), ...CLIENT, out: join(dir, "signed") });
  assert.deepEqual([first["status"], first["waiting_for"]], ["waiting", ["provider"]]);
  assert.throws(() => sign({ document: join(dir, "doc"), ...CLIENT, out: join(dir, "signed") }), /already signed/);
  const second = sign({ document: join(dir, "doc"), ...PROVIDER, out: join(dir, "signed") });
  assert.deepEqual([second["status"], second["files"]], ["complete", ["audit.json", "signed.pdf"]]);
  const audit = JSON.parse(readFileSync(join(dir, "signed", "audit.json"), "utf8"));
  assert.deepEqual(audit.events.map((event: { type: string }) => event.type), ["created", "signed", "signed", "completed", "sealed"]);
  assert.deepEqual(audit.events[0].roster.map((one: { role: string; email: string }) => [one.role, one.email]), [["client", "casey@example.com"], ["provider", "pat@example.org"]]);
  assert.equal(audit.events[4].signed_pdf_sha256, sha256(readFileSync(join(dir, "signed", "signed.pdf"))));
  assert.equal(audit.events[1].document_sha256, sha256(readFileSync(join(dir, "doc", "document.pdf"))));
  const result = verify({ signed: join(dir, "signed") });
  assert.equal(result["ok"], true, JSON.stringify(result["checks"]));
  assert.throws(() => sign({ document: join(dir, "doc"), ...CLIENT, out: join(dir, "signed") }), /complete|already signed/);
});

test("signers in the same step sign in any order, and a cc role never signs", () => {
  const dir = scratch();
  const template = JSON.parse(readFileSync(join(SAMPLES, "..", "templates", "order_form.json"), "utf8"));
  template.roles = [{ slug: "client", name: "Customer", kind: "signer", step: 1 }, { slug: "provider", name: "Provider", kind: "signer", step: 1 }, { slug: "legal", name: "Legal", kind: "cc", step: 1 }];
  const templatePath = writeJson(dir, "same_step.json", template);
  const folder = documentFolder(readyQuote(), templatePath);
  assert.throws(() => sign({ document: join(folder, "doc"), role: "legal", name: "Lou", email: "lou@example.com", now: "2026-12-01T09:00:00Z", out: join(folder, "signed") }), /cc role and never signs/);
  sign({ document: join(folder, "doc"), ...PROVIDER, now: "2026-12-01T09:00:00Z", out: join(folder, "signed") });
  assert.equal(sign({ document: join(folder, "doc"), ...CLIENT, now: "2026-12-01T09:30:00Z", out: join(folder, "signed") })["status"], "complete");
  assert.equal(verify({ signed: join(folder, "signed") })["ok"], true);
});

test("a decline is an event, and a declined document cannot be signed further", () => {
  const dir = documentFolder();
  const declined = sign({ document: join(dir, "doc"), ...CLIENT, decline: true, reason: "Wrong billing address", out: join(dir, "signed") });
  assert.equal(declined["status"], "declined");
  assert.throws(() => sign({ document: join(dir, "doc"), ...PROVIDER, out: join(dir, "signed") }), /declined by client/);
  const result = verify({ signed: join(dir, "signed") });
  assert.deepEqual([result["ok"], result["signing_status"]], [true, "declined"]);
});

test("the email must match the signatory the quote names, and --now cannot go back in time", () => {
  const dir = documentFolder();
  assert.throws(() => sign({ document: join(dir, "doc"), ...CLIENT, email: "someone.else@example.com", out: join(dir, "signed") }), /does not match/);
  sign({ document: join(dir, "doc"), ...CLIENT, out: join(dir, "signed") });
  assert.throws(() => sign({ document: join(dir, "doc"), ...PROVIDER, now: "2026-11-01T00:00:00Z", out: join(dir, "signed") }), /before the last event/);
});

test("a changed document is refused for signing", () => {
  const dir = documentFolder();
  writeFileSync(join(dir, "doc", "document.md"), `${readFileSync(join(dir, "doc", "document.md"), "utf8")}\nExtra clause.\n`);
  assert.throws(() => sign({ document: join(dir, "doc"), ...CLIENT, out: join(dir, "signed") }), /document\.md changed/);
});

/** Every leaf of a JSON value, as a path and a replacement that differs from it. */
function leaves(value: unknown, path: (string | number)[] = []): { path: (string | number)[]; replacement: unknown }[] {
  if (Array.isArray(value)) return value.flatMap((one, index) => leaves(one, [...path, index]));
  if (value !== null && typeof value === "object") return Object.entries(value).flatMap(([key, one]) => leaves(one, [...path, key]));
  const replacement = typeof value === "number" ? value + 1 : typeof value === "string" ? (value.length > 0 ? `${value.slice(0, -1)}${value.endsWith("x") ? "y" : "x"}` : "x") : !value;
  return [{ path, replacement }];
}
function setAt(root: unknown, path: readonly (string | number)[], value: unknown): void {
  let node = root as Record<string | number, unknown>;
  for (const key of path.slice(0, -1)) node = node[key] as Record<string | number, unknown>;
  node[path.at(-1)!] = value;
}

test("verification fails on a change to any leaf of audit.json, a removed or reordered event, or any byte of any file", () => {
  const signed = signedFolder();
  const original = readFileSync(join(signed, "audit.json"), "utf8");
  const parsed = JSON.parse(original);
  const all = leaves(parsed);
  assert.ok(all.length > 40, `only ${all.length} leaves`);
  let caught = 0;
  for (const leaf of all) {
    const copy = scratch();
    cpSync(signed, copy, { recursive: true });
    const mutated = structuredClone(parsed);
    setAt(mutated, leaf.path, leaf.replacement);
    writeFileSync(join(copy, "audit.json"), `${JSON.stringify(mutated, null, 2)}\n`);
    if (verify({ signed: copy })["ok"] === false) caught += 1;
    else assert.fail(`a change at ${leaf.path.join(".")} was not caught`);
  }
  assert.equal(caught, all.length);
  const reorder = (events: unknown[]) => [events[0], events[2], events[1], ...events.slice(3)];
  for (const events of [parsed.events.slice(1), parsed.events.slice(0, -1), reorder(parsed.events)]) {
    const copy = scratch();
    cpSync(signed, copy, { recursive: true });
    writeFileSync(join(copy, "audit.json"), `${JSON.stringify({ ...parsed, events }, null, 2)}\n`);
    assert.equal(verify({ signed: copy })["ok"], false);
  }
  // Whitespace alone: the bytes must be exactly what was written.
  const copy = scratch();
  cpSync(signed, copy, { recursive: true });
  writeFileSync(join(copy, "audit.json"), JSON.stringify(parsed));
  assert.equal(verify({ signed: copy })["ok"], false);
  for (const name of ["document.md", "document.html", "document.pdf", "document.json", "document.sha256", "signed.pdf"]) {
    const bytes = readFileSync(join(signed, name));
    for (const at of [0, Math.floor(bytes.length / 2), bytes.length - 2]) {
      const target = scratch();
      cpSync(signed, target, { recursive: true });
      const flipped = Buffer.from(bytes);
      flipped[at] = flipped[at]! ^ 0x01;
      writeFileSync(join(target, name), flipped);
      assert.equal(verify({ signed: target })["ok"], false, `a flipped byte ${at} in ${name} was not caught`);
    }
  }
  assert.equal(verify({ signed })["ok"], true);
});

test("an audit rewritten with recomputed hashes still fails when it skips a signer's turn", () => {
  const signed = signedFolder();
  const parsed = JSON.parse(readFileSync(join(signed, "audit.json"), "utf8"));
  // Swap the two signatures and recompute the whole chain: every hash is consistent, the order is not.
  const swapped = [parsed.events[0], parsed.events[2], parsed.events[1], ...parsed.events.slice(3)];
  let prev = "0".repeat(64);
  swapped.forEach((event: Record<string, unknown>, index: number) => {
    event["seq"] = index + 1;
    event["prev_hash"] = prev;
    if (event["type"] !== "created") event["at"] = "2026-12-02T10:00:00Z";
    event["hash"] = eventHash(event as never);
    prev = event["hash"] as string;
  });
  writeFileSync(join(signed, "audit.json"), `${JSON.stringify({ ...parsed, events: swapped }, null, 2)}\n`);
  const result = verify({ signed });
  assert.equal(result["ok"], false);
  // The rewritten chain itself is consistent (local hashing cannot catch that); the replayed order is what fails.
  const outcome = Object.fromEntries((result["checks"] as { check: string; ok: boolean }[]).map((one) => [one.check, one.ok]));
  assert.deepEqual([outcome["audit chain intact"], outcome["signing order follows the roster and the roles' steps"]], [true, false]);
});

test("the same inputs give the same document and signed PDF bytes", () => {
  const one = signedFolder();
  const two = signedFolder();
  for (const name of ["document.md", "document.html", "document.pdf", "document.json", "document.sha256", "audit.json", "signed.pdf"]) {
    assert.ok(readFileSync(join(one, name)).equals(readFileSync(join(two, name))), `${name} differs between runs`);
  }
});

// ------------------------------------------------------------------- review regressions (P1-3, P1-4, P2-5, P2-6, P2-11)

test("P1-3: deleting audit.json after a decline does not let the document be signed again", () => {
  const dir = documentFolder();
  const signedOut = join(dir, "signed");
  assert.equal(sign({ document: join(dir, "doc"), ...CLIENT, decline: true, reason: "No", out: signedOut })["status"], "declined");
  rmSync(join(signedOut, "audit.json"));
  assert.throws(() => sign({ document: join(dir, "doc"), ...CLIENT, out: signedOut }), /already sent for signing/);
  // Signing straight into the document folder: its audit.json holds the created event, and without it nothing signs.
  sign({ document: join(dir, "doc"), ...CLIENT, decline: true, reason: "No", out: join(dir, "doc") });
  rmSync(join(dir, "doc", "audit.json"));
  assert.throws(() => sign({ document: join(dir, "doc"), ...CLIENT, out: join(dir, "doc") }), /no audit\.json/);
});

test("P1-3/P1-4: verify lists every event and the decline; cutting the tail is caught only against a chain head kept elsewhere", () => {
  const dir = documentFolder();
  const signedOut = join(dir, "signed");
  sign({ document: join(dir, "doc"), ...CLIENT, out: signedOut });
  const declined = sign({ document: join(dir, "doc"), ...PROVIDER, decline: true, reason: "Price changed", out: signedOut });
  const result = verify({ signed: signedOut });
  assert.deepEqual([result["ok"], result["signing_status"], (result["declined"] as { role: string; reason: string }).reason], [true, "declined", "Price changed"]);
  assert.deepEqual((result["events"] as { type: string }[]).map((one) => one.type), ["created", "signed", "declined"]);
  // Cut the decline off the end: nothing needs rehashing, and the folder alone still verifies (the stated limit) ...
  const audit = JSON.parse(readFileSync(join(signedOut, "audit.json"), "utf8"));
  writeFileSync(join(signedOut, "audit.json"), `${JSON.stringify({ ...audit, events: audit.events.slice(0, -1) }, null, 2)}\n`);
  assert.equal(verify({ signed: signedOut })["ok"], true);
  // ... but not against the chain head the parties were sent.
  const anchored = verify({ signed: signedOut, expectHead: String(declined["chain_head"]) });
  assert.equal(anchored["ok"], false);
  assert.match(String(anchored["error"]), /expect-head/);
});

test("P2-5: impossible dates are refused at signing, and an event time that is not a valid UTC time fails verify even rehashed", () => {
  assert.throws(() => utc("2026-02-30T10:00:00Z", "--now"), /not an ISO date or time/);
  assert.throws(() => utc("2026-12-01T25:00:00Z", "--now"), /not an ISO date or time/);
  const signed = signedFolder();
  const audit = JSON.parse(readFileSync(join(signed, "audit.json"), "utf8"));
  let prev = "0".repeat(64);
  for (const event of audit.events) {
    if (event.type === "sealed") event.at = "zzzz-not-a-time";
    event.prev_hash = prev;
    event.hash = eventHash(event);
    prev = event.hash;
  }
  writeFileSync(join(signed, "audit.json"), `${JSON.stringify(audit, null, 2)}\n`);
  const result = verify({ signed });
  assert.equal(result["ok"], false);
  assert.match(JSON.stringify(result["checks"]), /not a valid UTC time/);
});

test("P2-6: verify fails a signed.pdf in a folder that is not complete, and any file it does not expect", () => {
  const dir = documentFolder();
  sign({ document: join(dir, "doc"), ...CLIENT, out: join(dir, "signed") });
  writeFileSync(join(dir, "signed", "signed.pdf"), "%PDF-1.4 stray");
  assert.match(String(verify({ signed: join(dir, "signed") })["error"]), /no signed\.pdf before every signer has signed/);
  rmSync(join(dir, "signed", "signed.pdf"));
  writeFileSync(join(dir, "signed", "notes.txt"), "x");
  assert.match(String(verify({ signed: join(dir, "signed") })["error"]), /no files besides/);
});

test("P2-11: document.ts refuses to write over a folder that holds signature events", () => {
  const dir = documentFolder();
  sign({ document: join(dir, "doc"), ...CLIENT, out: join(dir, "doc") });
  assert.throws(() => makeDocument({ quote: join(dir, "priced", "priced_quote.json"), out: join(dir, "doc") }), /has signature events/);
  // A folder holding only the created event is a document not yet signed: making it again is fine.
  const fresh = documentFolder();
  assert.equal(makeDocument({ quote: join(fresh, "priced", "priced_quote.json"), out: join(fresh, "doc") })["ok"], true);
});
