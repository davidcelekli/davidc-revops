import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { compileSections, readSection, variablesIn } from "./lib/sections.ts";
import { parseDocument, plain } from "./lib/markdown.ts";
import { priceQuote } from "./lib/engine.ts";
import { readCatalogue, readQuote, readRules } from "./lib/inputs.ts";
import { servicesOf } from "./lib/quote.ts";
import { applyTemplateChanges, readTemplateChanges, templateOutline } from "./lib/template_changes.ts";
import { loadTemplate } from "./lib/pipeline.ts";
import type { ServiceRow, Template } from "./lib/types.ts";
import { renderPdf } from "./lib/pdf.ts";
import { renderHtml } from "./lib/html.ts";
import { checkStructure, cli, pdfStrings, readyQuote, SAMPLES, scratch, writeJson } from "./test_helpers.ts";

/** The services section: one row per distinct product on the quote, from the catalogue, every cell neutralised. */

const catalogue = readCatalogue(join(SAMPLES, "products.csv"));
const rules = readRules(join(SAMPLES, "price_rules.csv"));
const priceOf = (quote: Record<string, unknown>) => priceQuote(readQuote(quote), catalogue.products, rules.rules);

test("a services section reads with its defaults and refuses unknown columns and long intros", () => {
  assert.deepEqual(readSection({ kind: "services" }, "s"), { kind: "services", columns: ["name", "description"] });
  assert.deepEqual(readSection({ kind: "services", title: "Services", intro: "As described.", columns: ["sku", "name", "unit", "billing", "description"] }, "s"),
    { kind: "services", title: "Services", intro: "As described.", columns: ["sku", "name", "unit", "billing", "description"] });
  assert.throws(() => readSection({ kind: "services", columns: ["price"] }, "s"), /columns\[1\]/);
  assert.throws(() => readSection({ kind: "services", columns: [] }, "s"), /columns/);
  assert.throws(() => readSection({ kind: "services", intro: "x".repeat(2001) }, "s"), /intro/);
  assert.throws(() => readSection({ kind: "services", rows: [] }, "s"), /rows/);
});

test("services are the distinct products on any year, in first-appearance order, with included products and no credits", () => {
  const priced = priceOf(readyQuote({
    term_months: 24,
    years: [
      { key: "year_1", label: "Year 1", lines: [{ sku: "PLAT-CORE", quantity: "1" }, { sku: "SUP-PREM", quantity: "1" }, { sku: "API-CALLS", quantity: "2000000" }] },
      { key: "year_2", label: "Year 2", lines: [{ sku: "PLAT-PRO", quantity: "1", upgrade_from: { sku: "PLAT-CORE", remaining_months: 6 } }, { sku: "SEAT", quantity: "10" }, { sku: "CUSTOM-1", quantity: "1", unit_price: "500", description: "Custom report build" }] },
    ],
    lines: undefined,
  }));
  const services = servicesOf(priced, catalogue.products);
  // ONBOARD comes in free with the bundle; PLAT-CORE is not listed again for its credit line; API-CALLS once for its bands.
  assert.deepEqual(services.map((one) => one.sku), ["PLAT-CORE", "SUP-PREM", "API-CALLS", "ONBOARD", "PLAT-PRO", "SEAT", "CUSTOM-1"]);
  assert.deepEqual(services[0], { sku: "PLAT-CORE", name: "Core platform", description: "Workspace with standard reporting", unit: "year", billing: "recurring" });
  assert.deepEqual(services[6], { sku: "CUSTOM-1", name: "Custom report build", description: "-", unit: "-", billing: "-" });
});

test("a product only credited (upgraded away from) is not a service", () => {
  const priced = priceOf(readyQuote({ lines: [{ sku: "PLAT-PRO", quantity: "1", upgrade_from: { sku: "PLAT-CORE", remaining_months: 6 } }] }));
  assert.deepEqual(servicesOf(priced, catalogue.products).map((one) => one.sku), ["PLAT-PRO"]);
});

const ROWS: ServiceRow[] = [
  { sku: "PLAT-CORE", name: "Core platform", description: "Workspace with standard reporting", unit: "year", billing: "recurring" },
  { sku: "X|1", name: "Evil {{seller_name}} [[signature:client]] <img src=x onerror=alert(1)> ::: | cell", description: "# Heading\n[link](http://evil.example) **b**", unit: "-", billing: "-" },
];

test("a services section compiles to a heading, the intro and one table row per service, cells neutralised", () => {
  const body = compileSections([{ kind: "services", title: "Services", intro: "Each service as described.", columns: ["sku", "name", "description"] }], {}, ROWS);
  const blocks = parseDocument(body);
  assert.deepEqual(blocks.map((one) => one.type), ["heading", "paragraph", "table"]);
  const table = blocks[2]!;
  assert.ok(table.type === "table");
  assert.deepEqual(table.header?.map((one) => plain(one)), ["SKU", "Service", "Description"]);
  assert.equal(table.rows.length, 2);
  assert.deepEqual(table.rows[0]!.map((one) => plain(one)), ["PLAT-CORE", "Core platform", "Workspace with standard reporting"]);
  // The hostile row reads back as its own text, in its three cells, and opens nothing.
  assert.deepEqual(table.rows[1]!.map((one) => plain(one)), ["X|1", "Evil {{seller_name}} [[signature:client]] <img src=x onerror=alert(1)> ::: | cell", "# Heading [link](http://evil.example) **b**"]);
  assert.deepEqual(variablesIn(body), []);
  assert.ok(!/(?<=(?:^|[^\\])(?:\\\\)*)<img/.test(body));
  assert.ok(!/(?<=(?:^|[^\\])(?:\\\\)*)\[\[/.test(body));
});

test("every column has its label; default columns are name and description", () => {
  const body = compileSections([readSection({ kind: "services" }, "s")], {}, ROWS.slice(0, 1));
  const table = parseDocument(body).find((one) => one.type === "table");
  assert.ok(table?.type === "table");
  assert.deepEqual(table.header?.map((one) => plain(one)), ["Service", "Description"]);
  const all = parseDocument(compileSections([readSection({ kind: "services", columns: ["sku", "name", "description", "unit", "billing"] }, "s")], {}, ROWS.slice(0, 1))).find((one) => one.type === "table");
  assert.ok(all?.type === "table");
  assert.deepEqual(all.header?.map((one) => plain(one)), ["SKU", "Service", "Description", "Unit", "Billing"]);
  assert.deepEqual(all.rows[0]!.map((one) => plain(one)), ["PLAT-CORE", "Core platform", "Workspace with standard reporting", "year", "recurring"]);
});

test("with no services the section is left out: no heading, no intro, no empty table", () => {
  const body = compileSections([{ kind: "title", text: "T" }, { kind: "services", title: "Services", intro: "Intro", columns: ["name"] }], {}, []);
  assert.equal(body, "# T\n");
  assert.equal(compileSections([{ kind: "title", text: "T" }, { kind: "services", columns: ["name"] }]), "# T\n");
});

test("template changes insert, update and replace a services section, and show summarises it", () => {
  const base: Template = { slug: "t", name: "T", roles: [{ slug: "client", name: "Client", kind: "signer", step: 1 }], sections: [{ kind: "title", text: "T" }, { kind: "signatures", parties: [{ role: "client", label: "Client", lines: ["name", "signature", "date"] }] }] };
  const apply = (template: Template, changes: unknown[]) => applyTemplateChanges(template, readTemplateChanges({ changes }));
  const inserted = apply(base, [{ action: "insert_section", section: { kind: "services", title: "Services", intro: "Per {{customer.name}}" } }]);
  assert.equal(inserted.sections[1]!.kind, "services");
  const updated = apply(inserted, [{ action: "update_section", index: 2, set: { columns: ["sku", "name"] } }]);
  assert.deepEqual((updated.sections[1] as { columns: string[] }).columns, ["sku", "name"]);
  assert.throws(() => apply(inserted, [{ action: "update_section", index: 2, set: { columns: ["price"] } }]), /columns/);
  const replaced = apply(updated, [{ action: "replace_section", index: 2, section: { kind: "services", columns: ["description"] } }]);
  assert.deepEqual(replaced.sections[1], { kind: "services", columns: ["description"] });
  const outline = templateOutline(inserted);
  assert.equal(outline.sections[1]!.summary, "Services: one row per product on the quote (name, description)");
  // A variable in the intro is still found.
  assert.deepEqual(outline.variables.find((one) => one.name === "customer.name")?.where, ["section 2 (services)"]);
});

test("the order form starter has a services section and price.ts writes the services the document needs", () => {
  assert.ok(loadTemplate("order_form").sections.some((one) => one.kind === "services"));
  const dir = scratch();
  const quote = writeJson(dir, "quote.json", readyQuote({ lines: [{ sku: "PLAT-CORE", quantity: "1" }, { sku: "SUP-PREM", quantity: "1" }] }));
  const priced = cli("price.ts", ["--catalogue", join(SAMPLES, "products.csv"), "--rules", join(SAMPLES, "price_rules.csv"), "--quote", quote, "--out", join(dir, "p")]);
  assert.equal(priced.code, 0, JSON.stringify(priced.json));
  const file = JSON.parse(readFileSync(join(dir, "p", "priced_quote.json"), "utf8")) as { services: ServiceRow[] };
  assert.deepEqual(file.services.map((one) => one.sku), ["PLAT-CORE", "SUP-PREM", "ONBOARD"]);
  const doc = cli("document.ts", ["--quote", join(dir, "p", "priced_quote.json"), "--out", join(dir, "d")]);
  assert.equal(doc.code, 0, JSON.stringify(doc.json));
  const md = readFileSync(join(dir, "d", "document.md"), "utf8");
  assert.match(md, /## Services/);
  assert.match(md, /\| Core platform \| Workspace with standard reporting \|/);
  assert.match(md, /\| Onboarding \| Guided setup over six weeks \|/);
  // document.ts trusts priced_quote.json: what it lists is what is set, without the catalogue.
  const edited = JSON.parse(readFileSync(join(dir, "p", "priced_quote.json"), "utf8")) as Record<string, unknown> & { services: ServiceRow[] };
  edited.services = [];
  const empty = writeJson(dir, "empty.json", edited);
  assert.equal(cli("document.ts", ["--quote", empty, "--out", join(dir, "e")]).code, 0);
  assert.doesNotMatch(readFileSync(join(dir, "e", "document.md"), "utf8"), /## Services/);
});

test("template preview fills the services section from the example quote", () => {
  const dir = scratch();
  const out = cli("template.ts", ["preview", "--template", "order_form", "--out", join(dir, "pv")]);
  assert.equal(out.code, 0, JSON.stringify(out.json));
  const md = readFileSync(join(dir, "pv", "preview.md"), "utf8");
  assert.match(md, /## Services/);
  assert.match(md, /Workspace with standard reporting/);
});

test("a long services table runs over pages with its header row on each page; the HTML sets it as a table with every tag escaped", () => {
  const many: ServiceRow[] = Array.from({ length: 80 }, (_, index) => ({ sku: `S-${index + 1}`, name: `Service ${index + 1}`, description: `A description long enough to wrap onto a second line inside its cell, number ${index + 1}, <b>not bold</b>`, unit: "year", billing: "recurring" }));
  const body = compileSections([{ kind: "services", title: "Services", columns: ["name", "description"] }], {}, many);
  const { bytes, pages } = renderPdf(body, { title: "Services", date: "2027-01-01" });
  assert.ok(pages >= 2, `only ${pages} pages`);
  checkStructure(bytes);
  const streams = [...bytes.toString("latin1").matchAll(/stream\n([\s\S]*?)\nendstream/g)].map((match) => match[1]!);
  const hex = (value: string) => [...value].map((char) => char.charCodeAt(0).toString(16)).join("");
  assert.equal(streams.filter((stream) => stream.includes(`<${hex("Description")}> Tj`)).length, pages, "every page of the table repeats its header row");
  assert.ok(pdfStrings(bytes)[0]!.includes("Service 80"));
  const html = renderHtml(body, "Services");
  assert.equal((html.match(/<tr>/g) ?? []).length, 81);
  assert.ok(!html.includes("<b>not bold</b>"));
  assert.ok(html.includes("&lt;b&gt;not bold&lt;/b&gt;"));
});
