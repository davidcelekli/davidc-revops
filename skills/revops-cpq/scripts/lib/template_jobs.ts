import { existsSync, mkdirSync, writeFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import type { Template } from "./types.ts";
import { InputError, KEY } from "./check.ts";
import { productsIn, readCatalogue, readJsonFile, readQuote, readRules } from "./inputs.ts";
import { quoteSections, quoteValues, servicesOf } from "./quote.ts";
import { compileSections, fillVariables, readTemplate, sectionProblems } from "./sections.ts";
import { renderHtml } from "./html.ts";
import { renderPdf } from "./pdf.ts";
import { loadTemplate, priceWith, refuseStarters, SKILL_DIR } from "./pipeline.ts";
import { applyTemplateChanges, blankTemplate, readTemplateChanges, templateJson, templateOutline, templateProblems } from "./template_changes.ts";

/** The template jobs: new, show, edit and preview. The CLI (template.ts), make_examples.ts and the tests go through these. */

export const PREVIEW_MARK = "Preview: not for signature";
const SAMPLE = (name: string) => join(SKILL_DIR, "examples-input", name);

/** Where a template may be written: never into the skill's own templates/ (by any path or link), never over a file unless forced. */
function checkTarget(out: string, force: boolean): string {
  const target = resolve(out);
  refuseStarters([target], "; copy it with `new --from <starter> --out <file outside templates/>` and edit the copy");
  if (existsSync(target) && !force) throw new InputError(`${out} already exists; pass --force to overwrite it`);
  return target;
}

function writeTemplate(target: string, template: Template): void {
  mkdirSync(dirname(target), { recursive: true });
  writeFileSync(target, `${JSON.stringify(templateJson(template), null, 2)}\n`);
}

export function newTemplate(options: { from: string; slug: string; name: string; out: string; force?: boolean }): Record<string, unknown> {
  if (!KEY.test(options.slug)) throw new InputError("--slug must be a key: lower case letters, digits and underscores, starting with a letter (my_order_form)");
  const name = options.name.trim();
  if (name === "" || name.length > 200) throw new InputError("--name must be 1 to 200 characters");
  const target = checkTarget(options.out, options.force === true);
  const source = options.from === "blank" ? blankTemplate(options.slug, name) : loadTemplate(options.from);
  const template = readTemplate(JSON.parse(JSON.stringify(templateJson({ ...source, slug: options.slug, name }))), "template");
  writeTemplate(target, template);
  return { ok: true, out: options.out, from: options.from === "blank" || /^[a-z][a-z0-9_]{0,40}$/.test(options.from) ? options.from : "file", ...templateOutline(template) };
}

export function showTemplate(options: { template: string }): Record<string, unknown> {
  let template: Template;
  try {
    template = loadTemplate(options.template);
  } catch (thrown) {
    // A file that is there but does not read is shown as its problem; a template that is not there is an error.
    if (!(thrown instanceof InputError) || thrown.message.startsWith("there is no template") || thrown.message.startsWith("cannot read")) throw thrown;
    return { ok: true, readable: false, problems: [thrown.message] };
  }
  return { ok: true, readable: true, ...templateOutline(template) };
}

export function editTemplate(options: { template: string; changes: string; out: string; force?: boolean }): Record<string, unknown> {
  const target = checkTarget(options.out, options.force === true);
  const start = loadTemplate(options.template);
  const changes = readTemplateChanges(readJsonFile(options.changes, "changes"));
  const template = applyTemplateChanges(start, changes);
  writeTemplate(target, template);
  return { ok: true, out: options.out, applied: changes.length, ...templateOutline(template) };
}

/**
 * The template filled with a priced quote (the examples' by default) and rendered as Markdown, HTML and PDF through the
 * document's own compile and writers. Every amount comes from the engine. Variables with no value show as [name].
 * Nothing that sign.ts needs is written, so a preview can never be signed.
 */
export function previewTemplate(options: { template: string; catalogue?: string; rules?: string; quote?: string; out: string }): Record<string, unknown> {
  const files = ["preview.md", "preview.html", "preview.pdf"];
  refuseStarters([options.out, ...files.map((name) => join(options.out, name))]);
  const template = loadTemplate(options.template);
  const catalogue = readCatalogue(options.catalogue ?? SAMPLE("products.csv"));
  const ruleSet = readRules(options.rules ?? SAMPLE("price_rules.csv"));
  const given = readQuote(readJsonFile(options.quote ?? SAMPLE("quote_annual.json"), "quote"));
  // The previewed template replaces the quote's, its own copy of sections included.
  const { quote, priced, pending } = priceWith({ ...given, template: template.slug, sections: structuredClone(template.sections) }, catalogue, ruleSet);
  const built = quoteSections(quote, quote.sections ?? template.sections, priced);
  const problems = [...new Set([...priced.blockers, ...sectionProblems(built.sections, built.line_items), ...templateProblems(template)])];
  const compiled = compileSections(built.sections, built.line_items, servicesOf(priced, productsIn(catalogue, quote.currency)));
  const values = quoteValues(quote);
  const unfilled = fillVariables(compiled, values).missing;
  // One fill: real values, and for the rest a visible placeholder (neutralised like any value).
  const body = fillVariables(compiled, { ...values, ...Object.fromEntries(unfilled.map((name) => [name, `[${name}]`])) }).body;
  const markdown = `**${PREVIEW_MARK}**\n\n${body}`;
  const title = `${PREVIEW_MARK}: ${template.name}`;
  const html = renderHtml(markdown, title);
  const pdf = renderPdf(markdown, { title, date: quote.start_on ?? "2000-01-01" });
  mkdirSync(options.out, { recursive: true });
  writeFileSync(join(options.out, "preview.md"), markdown);
  writeFileSync(join(options.out, "preview.html"), html);
  writeFileSync(join(options.out, "preview.pdf"), pdf.bytes);
  return {
    ok: true, out: options.out, files: ["preview.md", "preview.html", "preview.pdf"], template: template.slug, pages: pdf.pages,
    unfilled, approvals_pending: pending, problems, warnings: priced.warnings,
    totals: { tcv: priced.totals.tcv, acv: priced.totals.acv, effective_discount_percent: priced.totals.effective_discount_percent },
    replaced_characters: pdf.replaced,
  };
}
