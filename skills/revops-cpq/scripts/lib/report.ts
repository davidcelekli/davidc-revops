import type { PricedFile } from "./pipeline.ts";
import { formatPercent, formatQuantity, formatUnitPrice } from "./money.ts";
import { approvalCovers } from "./engine.ts";
import { neutralise } from "./sections.ts";

/** quote_report.md: the priced quote as a person reads it. Every value from an input file is neutralised. */

const say = (value: string) => neutralise(value);

export function quoteReport(file: PricedFile): string {
  const { quote, priced } = file;
  const t = priced.totals;
  const L: string[] = [];
  L.push(`# Quote: ${say(quote.name ?? file.template.name)}`, "");
  L.push(`Status: **${file.status.replace(/_/g, " ")}**. Template ${say(file.template.slug)}, ${say(quote.currency)}, ${quote.term_months} months${quote.start_on === null ? "" : ` from ${quote.start_on}`}.`, "");
  if (file.status === "needs_approval") L.push("The document is refused until the discounts below are approved (add them to the quote's `approved` list) or lowered.", "");
  if (file.status === "missing_values") L.push("The document is refused until every template variable below has a value.", "");
  if (file.status === "problems") L.push("The document is refused until the problems under Document readiness are fixed.", "");
  L.push("## Totals", "", "| Measure | Amount |", "| --- | ---: |");
  for (const year of priced.years) L.push(`| ${say(year.label)} net | ${year.net} |`);
  L.push(`| List price of recurring lines (as priced) | ${t.list} |`, `| Discounts on recurring lines | ${t.discount} |`, `| One-time items and credits | ${t.one_time} |`);
  L.push(`| **TCV** (every line, every year) | **${t.tcv}** |`, `| **ACV** (recurring net × 12 ÷ ${quote.term_months} term months) | **${t.acv}** |`);
  L.push(`| Recurring lines at catalogue list price, for the months each year covers | ${t.catalogue_list} |`, `| Effective discount vs catalogue list | ${t.effective_discount_percent === null ? "n/a" : `${t.effective_discount_percent}%`} |`, "");
  L.push("TCV and ACV are the engine's sums of rounded lines. ACV is the recurring net per year of the term. The effective discount is the recurring lines' net against the same lines at catalogue list price for the months each year covers, so volume-tier prices, agreed prices and percentage discounts count and an uplift lowers it.", "");
  for (const year of priced.years) {
    L.push(`## ${say(year.label)}${year.period === undefined ? "" : ` (${say(year.period)})`}`, "", "| SKU | Item | Quantity | Unit price | Gross | Discount | Discount amount | Total |", "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |");
    if (year.lines.length === 0) L.push("| | No items | | | | | | |");
    for (const one of year.lines) {
      L.push(`| ${say(one.line.sku ?? "")} | ${say(one.line.description)}${one.line.one_time === true ? " (one-time)" : ""} | ${formatQuantity(one.line.quantity)} | ${formatUnitPrice(one.line.unit_price, quote.currency)} | ${one.gross} | ${one.line.discount_percent === undefined ? "-" : formatPercent(one.line.discount_percent)} | ${one.line.discount_percent === undefined ? "-" : one.discount} | ${one.total} |`);
    }
    L.push(`| | **Net** | | | | | | **${year.net}** |`, "");
    if (year.notes.length > 0) {
      L.push("Why each price is what it is:", "");
      for (const note of year.notes) L.push(`- ${say(note)}`);
      L.push("");
    }
  }
  L.push("## Approvals", "");
  if (priced.approvals.length === 0) L.push("No discount is above a discount limit.");
  for (const need of priced.approvals) {
    const given = quote.approved.find((one) => approvalCovers(one, need));
    const what = need.basis === "net_vs_list" ? `the net is ${need.shown_percent}% below catalogue list (approve as ${need.discount_percent})` : `${need.discount_percent}% off`;
    L.push(`- ${say(need.year)}, ${say(need.sku)}: ${what}, above the ${need.max_percent}% limit (${say(need.rule)}): ${given === undefined ? "**waiting for approval**" : `approved by ${say(given.by)}`}.`);
  }
  if (priced.approvals.some((need) => need.basis === "net_vs_list")) L.push("", "A limit measures each line's net against its catalogue list price, so a discount written as an agreed price or reached through tier prices needs the same approval as a percentage. Approve it with the exact percentage in brackets: an approval holds for exactly the discount it saw.");
  L.push("");
  L.push("## Warnings", "");
  if (priced.warnings.length === 0) L.push("None.");
  for (const warning of priced.warnings) L.push(`- ${say(warning)}`);
  L.push("", "## Rules not applied", "");
  if (priced.skipped_rules.length === 0) L.push("Every rule was in force on the quote's start date and read correctly.");
  for (const rule of priced.skipped_rules) L.push(`- ${say(rule.name)} (${say(rule.kind)}): ${say(rule.reason)}.`);
  L.push("", "## Document readiness", "");
  if (file.missing_values.length === 0 && file.problems.length === 0) L.push("Every template variable has a value.");
  if (file.missing_values.length > 0) L.push(`Variables with no value: ${file.missing_values.map(say).join(", ")}. Set them in the quote's \`values\`, \`customer\` or \`signatories\`, or with a \`set_values\` change.`);
  for (const problem of file.problems) L.push(`- ${say(problem)}`);
  if (file.changes_applied > 0) L.push("", `${file.changes_applied} change${file.changes_applied === 1 ? " was" : "s were"} applied before pricing; quote.json is the quote after them.`);
  L.push("", "Amounts are exact decimals, each line rounded half away from zero to the currency's minor unit; totals are sums of rounded lines. Not tax, legal or accounting advice.", "");
  return L.join("\n");
}
