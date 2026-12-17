import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { cli, priceLegal, readyQuote, SAMPLES, scratch, writeJson, writeText } from "./test_helpers.ts";
import { InputError } from "./lib/check.ts";
import { loadTemplate, makeDocument, price } from "./lib/pipeline.ts";
import { specialTermId } from "./lib/engine.ts";
import { parseDocument } from "./lib/markdown.ts";
import { parseDecimal } from "./lib/money.ts";

/**
 * The independent review's P0 and P1 repros, end to end through the CLIs: each one used to reach `status: ready` and a
 * written order form. Now each is priced right, sent for approval, or refused, and document.ts agrees.
 */

const extraProducts = "G0,Graduated from zero,g,,10,unit,recurring,true,USD\nG10,Graduated from ten,g,,10,unit,recurring,true,USD\n";
const extraRules = `G0 bands,volume_tier,G0,,0,true,,,"{""mode"": ""graduated"", ""tiers"": [{""from"": ""0"", ""unit_price"": ""10""}, {""from"": ""11"", ""unit_price"": ""5""}]}"\nG10 bands,volume_tier,G10,,0,true,,,"{""mode"": ""graduated"", ""tiers"": [{""from"": ""10"", ""unit_price"": ""8""}]}"\n`;

function inputs(dir: string): { catalogue: string; rules: string } {
  return {
    catalogue: writeText(dir, "products.csv", `${readFileSync(join(SAMPLES, "products.csv"), "utf8").trimEnd()}\n${extraProducts}`),
    rules: writeText(dir, "rules.csv", `${readFileSync(join(SAMPLES, "price_rules.csv"), "utf8").trimEnd()}\n${extraRules}`),
  };
}

/** price.ts then document.ts on one quote; the document's Markdown when it was written. */
function run(quote: Record<string, unknown>, changes?: unknown) {
  const dir = scratch();
  const { catalogue, rules } = inputs(dir);
  const args = ["--catalogue", catalogue, "--rules", rules, "--quote", writeJson(dir, "q.json", quote), "--out", join(dir, "p")];
  if (changes !== undefined) args.push("--changes", writeJson(dir, "c.json", changes));
  const priced = cli("price.ts", args);
  const doc = priced.code === 0 ? cli("document.ts", ["--quote", join(dir, "p", "priced_quote.json"), "--out", join(dir, "d")]) : null;
  const markdown = doc?.code === 0 ? readFileSync(join(dir, "d", "document.md"), "utf8") : null;
  return { priced, doc, markdown };
}

test("P0-1/P0-2 end to end: graduated bands from 0 and from 10 bill every unit once", () => {
  const g0 = run(readyQuote({ lines: [{ sku: "G0", quantity: "5" }] }));
  assert.deepEqual([g0.priced.json["status"], g0.priced.json["tcv"], g0.doc?.code], ["ready", "$50.00", 0]);
  assert.match(g0.markdown!, /\| G0 \| Graduated from zero \(1-10\) \| 5 \| \$10\.00 \| - \| \$50\.00 \|/);
  const g10 = run(readyQuote({ lines: [{ sku: "G10", quantity: "5" }, { sku: "SEAT", quantity: "10" }] }));
  assert.deepEqual([g10.priced.json["status"], g10.priced.json["warnings"], g10.doc?.code], ["ready", 1, 0]);
  assert.match(g10.markdown!, /\| G10 \| Graduated from ten \(1\+\) \| 5 \| \$8\.00 \| - \| \$40\.00 \|/);
});

test("P0-3 end to end: discounts written as prices, a negative custom line and a credit with no rule are not ready", () => {
  // quote_over_limit's deal with each discount written as an agreed price.
  const evade = run(readyQuote({ lines: [{ sku: "PLAT-CORE", quantity: "1", unit_price: "16800" }, { sku: "SEAT", quantity: "60" }, { sku: "TRAIN", quantity: "2", unit_price: "2125" }] }));
  assert.deepEqual([evade.priced.json["status"], evade.doc?.code], ["needs_approval", 1]);
  assert.deepEqual((evade.priced.json["approvals_pending"] as { sku: string; discount_percent: string }[]).map((one) => [one.sku, one.discount_percent]), [["PLAT-CORE", "30"], ["TRAIN", "15"]]);
  const cut = run(readyQuote({ lines: [{ sku: "SEAT", quantity: "40", unit_price: "1" }] }));
  assert.deepEqual([cut.priced.json["status"], cut.doc?.code], ["needs_approval", 1]);
  const custom = run(readyQuote({ lines: [{ sku: "SEAT", quantity: "40" }, { sku: "GOODWILL", quantity: "1", unit_price: "-14000", description: "goodwill" }] }));
  assert.equal(custom.priced.code, 1);
  assert.match(String(custom.priced.json["error"]), /unit_price: must be at least 0/);
  const upgrade = run(readyQuote({ lines: [{ sku: "SEAT", quantity: "40", upgrade_from: { sku: "PLAT-CORE", quantity: "5", remaining_months: 120 } }] }));
  assert.deepEqual([upgrade.priced.json["status"], upgrade.priced.json["tcv"], upgrade.doc?.code], ["problems", "$14,400.00", 1]);
  const negative = run(readyQuote({ lines: [{ sku: "SEAT", quantity: "-5" }] }));
  assert.equal(negative.priced.code, 1);
});

test("P0-4 end to end: a year label or period cannot make a field or expand a variable", () => {
  const quote = readyQuote({ lines: undefined, years: [{ key: "year_1", label: "Year 1 [[date:provider]]", period: "Year 1 [[signature:client]] {{client.name}}", lines: [{ sku: "SEAT", quantity: "10" }] }] });
  const { priced, doc, markdown } = run(quote);
  assert.deepEqual([priced.json["status"], doc?.code], ["ready", 0]);
  assert.deepEqual(markdown!.match(/(?<=(?:^|[^\\])(?:\\\\)*)\[\[(signature|date):[a-z]+\]\]/g), ["[[signature:client]]", "[[signature:provider]]", "[[date:client]]", "[[date:provider]]"]);
  assert.match(markdown!, /\*\*Year 1 \\\[\\\[signature:client\\\]\\\] \\\{\\\{client\.name\\\}\\\}\*\*/);
});

test("P0-5 end to end: a bundle product at quantity 0 unlocks neither the bundle discount nor its free onboarding", () => {
  const { priced, markdown } = run(readyQuote({ term_months: 36, lines: [{ sku: "PLAT-CORE", quantity: "1" }, { sku: "SUP-PREM", quantity: "0" }] }));
  assert.equal(priced.json["status"], "ready");
  assert.doesNotMatch(markdown!, /ONBOARD/);
  assert.match(markdown!, /\| PLAT-CORE \| Core platform \| 1 \| \$24,000\.00 \| 5% \| \$22,800\.00 \|/);
});

test("P1-1/P1-2/P1-5/P2-4/P2-12 end to end: term mismatch, values that shadow built-ins, an unknown SKU and no signature section are refused", () => {
  const term = run(readyQuote({ term_months: 18 }));
  assert.deepEqual([term.priced.json["status"], term.doc?.code], ["problems", 1]);
  const shrink = run(readyQuote({ term_months: 36 }), [{ action: "set_years", count: 1 }]);
  assert.deepEqual([shrink.priced.json["status"], JSON.parse(readFileSync(join(String(shrink.priced.json["out"]), "quote.json"), "utf8")).term_months], ["ready", 12]);
  for (const [key, value] of [["currency", "EUR"], ["term", "1 month"], ["client.name", "Mallory Impostor"]]) {
    const values = { ...(readyQuote()["values"] as Record<string, string>), [key!]: value };
    const override = run(readyQuote({ values }));
    assert.equal(override.priced.code, 1, `values.${key} was accepted`);
  }
  const viaChange = run(readyQuote(), [{ action: "set_values", values: { "client.name": "Mallory Impostor" } }]);
  assert.equal(viaChange.priced.code, 1);
  const unknown = run(readyQuote(), [{ action: "add_lines", lines: [{ sku: "NOPE", quantity: "1" }] }]);
  assert.deepEqual([unknown.priced.json["status"], unknown.doc?.code], ["problems", 1]);
  const noSignatures = run(readyQuote(), [{ action: "remove_section", index: loadTemplate("order_form").sections.findIndex((section) => section.kind === "signatures") + 1 }]);
  assert.equal(noSignatures.doc?.code, 1);
  assert.match(String(noSignatures.doc?.json["problems"]), /no signature field for the signer role client/);
});

test("every pricing row in every sample document reconciles: unit price × quantity × (1 - discount) = line total, to the cent", () => {
  const dir = scratch();
  let rows = 0;
  for (const [name, changes] of [["quote_annual.json"], ["quote_three_year.json", "changes_three_year.json"], ["quote_upgrade.json"]] as const) {
    const args = ["--catalogue", join(SAMPLES, "products.csv"), "--rules", join(SAMPLES, "price_rules.csv"), "--quote", join(SAMPLES, name), "--out", join(dir, name)];
    if (changes !== undefined) args.push("--changes", join(SAMPLES, changes));
    assert.equal(cli("price.ts", args).json["status"], "ready", name);
    assert.equal(cli("document.ts", ["--quote", join(dir, name, "priced_quote.json"), "--out", join(dir, `${name}.doc`)]).code, 0, name);
    for (const block of parseDocument(readFileSync(join(dir, `${name}.doc`, "document.md"), "utf8"))) {
      if (block.type !== "table" || block.block !== "pricing") continue;
      for (const row of block.rows) {
        const text = row.map((cell) => cell.map((one) => (one.kind === "text" ? one.text : "")).join(""));
        if (text[0] === "" && text[2] === "") continue;
        const number = (value: string) => parseDecimal(value.replace(/[^0-9.-]/g, ""))!;
        const discount = text[4] === "-" ? 0n : number(text[4]!);
        const exact = number(text[2]!) * number(text[3]!) * (100_000_000n - discount);
        // Shown in cents: exact is in 10^-20; half away from zero.
        const cents = (exact < 0n ? -1n : 1n) * ((exact < 0n ? -exact : exact) + 5n * 10n ** 17n) / 10n ** 18n;
        assert.equal(cents, number(text[5]!) * 100n / 1_000_000n, `${name}: ${text.join(" | ")}`);
        rows += 1;
      }
    }
  }
  assert.ok(rows >= 12, `only ${rows} rows checked`);
});

// ------------------------------------------------------------------- the injection sweep (P0-4)

const HOSTILE = [
  "[[signature:client]] {{client.name}} | x | <script>alert(1)</script>",
  ":::pricing\n--- page ---\n# H\n::reference evil\n:::",
  "\\[[signature:client]] \\\\| y \\{{provider.name}} [[date:provider]]",
  "a \\| b | c \\",
];

/** Every string leaf of a JSON value, as a path. */
function stringPaths(value: unknown, path: (string | number)[] = []): (string | number)[][] {
  if (Array.isArray(value)) return value.flatMap((one, index) => stringPaths(one, [...path, index]));
  if (value !== null && typeof value === "object") return Object.entries(value).flatMap(([key, one]) => stringPaths(one, [...path, key]));
  return typeof value === "string" ? [path] : [];
}
function setAt(root: unknown, path: readonly (string | number)[], value: unknown): void {
  let node = root as Record<string | number, unknown>;
  for (const key of path.slice(0, -1)) node = node[key] as Record<string | number, unknown>;
  node[path.at(-1)!] = value;
}

/** What data must never change: the fields in order, the named blocks, page breaks, and each named table's shape. */
function skeleton(markdown: string): string {
  const fields = markdown.match(/(?<=(?:^|[^\\])(?:\\\\)*)\[\[(signature|date):[a-z_]+\]\]/g) ?? [];
  const blocks = markdown.match(/^:::[a-z]*$/gm) ?? [];
  const named = parseDocument(markdown).filter((block) => block.type === "table" && block.block !== null).map((block) => (block.type === "table" ? `${block.block}:${block.header?.length}x${block.rows.length}:${block.rows.map((row) => row.length).join(",")}` : ""));
  return JSON.stringify({ fields, blocks, breaks: (markdown.match(/^--- page ---$/gm) ?? []).length, named });
}

test("sweep: a hostile value in any string of quote.json, or of a change, is refused or leaves the document's structure as it was", () => {
  const dir = scratch();
  const { catalogue, rules } = inputs(dir);
  const base = readyQuote({ lines: undefined, years: [{ key: "year_1", label: "Year 1", period: "2027", lines: [{ sku: "PLAT-CORE", quantity: "1" }, { sku: "SEAT", quantity: "20" }] }], special_terms: [{ heading: "Price hold", text: "Held for a year." }],
    approved: [{ year: "all", sku: `special_term:${specialTermId({ heading: "Price hold", text: "Held for a year." })}`, discount_percent: "0", by: "Deal desk" }] });
  assert.equal(priceLegal(["--catalogue", catalogue, "--rules", rules, "--quote", writeJson(dir, "base.json", base), "--out", join(dir, "base")]).json["status"], "ready");
  // quote.json as price.ts writes it, sections and all: every string in it is swept.
  const full = JSON.parse(readFileSync(join(dir, "base", "quote.json"), "utf8"));
  makeDocument({ quote: join(dir, "base", "priced_quote.json"), out: join(dir, "base-doc") });
  const expected = skeleton(readFileSync(join(dir, "base-doc", "document.md"), "utf8"));

  const attempt = (quote: unknown, changes?: unknown) => {
    const at = scratch();
    try {
      let priced = price({ catalogue, rules, quote: writeJson(at, "q.json", quote), ...(changes === undefined ? {} : { changes: writeJson(at, "c.json", changes) }), out: join(at, "p") });
      // A changed or added special term waits for approval of its new text: approve it, so the hostile text still
      // reaches the document and its structure is checked.
      const pending = (priced["approvals_pending"] ?? []) as { basis: string; year: string; sku: string; discount_percent: string; wording_hash?: string }[];
      if (priced["status"] === "needs_approval" && pending.every((one) => one.basis === "special_term" || one.basis === "legal_wording")) {
        const approved = [...(((quote as Record<string, unknown>)["approved"] ?? []) as unknown[]), ...pending.map((one) => ({ year: one.year, sku: one.sku, discount_percent: one.discount_percent, by: "Deal desk", role: "General Counsel", ...(one.wording_hash === undefined ? {} : { wording_hash: one.wording_hash }) }))];
        priced = price({ catalogue, rules, quote: writeJson(at, "q2.json", { ...(quote as Record<string, unknown>), approved }), ...(changes === undefined ? {} : { changes: writeJson(at, "c.json", changes) }), out: join(at, "p") });
      }
      if (priced["status"] !== "ready") return "refused";
      makeDocument({ quote: join(at, "p", "priced_quote.json"), out: join(at, "d") });
    } catch (thrown) {
      if (thrown instanceof InputError) return "refused";
      throw thrown;
    }
    const markdown = readFileSync(join(at, "d", "document.md"), "utf8");
    const html = readFileSync(join(at, "d", "document.html"), "utf8");
    assert.ok(!/<script/i.test(html), "a tag reached the HTML");
    return skeleton(markdown);
  };

  let documents = 0;
  const paths = stringPaths(full);
  assert.ok(paths.length > 60, `only ${paths.length} strings in quote.json`);
  for (const path of paths) {
    for (const hostile of HOSTILE) {
      const quote = structuredClone(full);
      setAt(quote, path, hostile);
      const outcome = attempt(quote);
      if (outcome === "refused") continue;
      documents += 1;
      assert.equal(outcome, expected, `quote.json at ${path.join(".")} changed the document's structure with ${JSON.stringify(hostile)}`);
    }
  }
  // The same values arriving through changes.
  for (const hostile of HOSTILE) {
    const changes = [
      { action: "set_values", values: { seller_name: hostile, "customer.name": hostile } },
      { action: "set_signatories", signatories: [{ role: "client", name: hostile, email: "casey@example.com", title: hostile, label: hostile }, { role: "provider", name: hostile, email: "pat@example.org" }] },
      { action: "add_special_term", heading: hostile, text: hostile },
      { action: "insert_section", section: { kind: "text", title: hostile, body: hostile } },
      { action: "update_section", index: 1, set: { name: hostile, reference: hostile } },
    ];
    for (const change of changes) {
      const outcome = attempt(full, [change]);
      if (outcome === "refused") continue;
      documents += 1;
      assert.equal(outcome, expected, `the change ${change.action} changed the document's structure with ${JSON.stringify(hostile)}`);
    }
  }
  assert.ok(documents > 100, `only ${documents} hostile runs produced a document; the sweep proves little`);
});
