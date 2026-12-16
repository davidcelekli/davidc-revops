import type { PricedFile } from "./pipeline.ts";
import { formatPercent, formatQuantity, formatUnitPrice } from "./money.ts";
import { approvalFor } from "./approvals.ts";
import { neutralise } from "./sections.ts";

/** quote_report.md: the priced quote as a person reads it. Every value from an input file is neutralised. */

const say = (value: string) => neutralise(value);

export function quoteReport(file: PricedFile): string {
  const { quote, priced } = file;
  const t = priced.totals;
  const L: string[] = [];
  L.push(`# Quote: ${say(quote.name ?? file.template.name)}`, "");
  L.push(`Status: **${file.status.replace(/_/g, " ")}**. Template ${say(file.template.slug)}, ${say(quote.currency)}, ${quote.term_months} months${quote.start_on === null ? "" : ` from ${quote.start_on}`}.`, "");
  if (file.opportunity_id !== undefined || file.opportunity_stage !== undefined) L.push(`CRM opportunity: ${file.opportunity_id === undefined ? "not given" : say(file.opportunity_id)}${file.opportunity_stage === undefined ? "" : `, stage ${say(file.opportunity_stage)}`}.`, "");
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
  if (file.invoice_schedule !== undefined) {
    L.push("## Invoice schedule", "", "| Invoice | Invoice date | Due date | Covers | Amount |", "| ---: | --- | --- | --- | ---: |");
    for (const one of file.invoice_schedule) L.push(`| ${one.number} | ${one.invoice_on} | ${one.due_on} | ${one.covers_from === one.covers_to ? one.covers_from : `${one.covers_from} to ${one.covers_to}`} | ${one.amount} |`);
    L.push(`| | | | **Total** | **${t.tcv}** |`, "", "Each instalment is cut to the minor unit, with the remainder on the last of its contract year, so the invoices add up to the TCV. One-time items are on the first invoice they fall with. Taxes and usage above the commitment are not included.", "");
  }
  if (priced.margin !== undefined) {
    const m = priced.margin;
    L.push("## Margin (internal, not on the document)", "", `Lines with a known cost: ${m.net} net, ${m.cost} cost, ${m.margin_percent === null ? "no margin to show" : `${m.margin_percent}% margin`}.${m.lines_without_cost.length === 0 ? "" : ` No cost is known for ${m.lines_without_cost.map(say).join(", ")}, left out of these figures.`}`, "");
  }
  L.push("## Approvals", "");
  if (priced.approvals.length === 0) {
    // The floor and the payment terms are named only where they could have been checked.
    const more = [...(priced.margin === undefined ? [] : ["no line checked is under a margin floor"]), ...(quote.billing === undefined ? [] : ["the payment terms need no approval"])];
    L.push(`No discount is above a discount limit, ${more.map((one) => `${one}, `).join("")}and there is no special term or custom line.`);
  }
  for (const need of priced.approvals) {
    const found = approvalFor(quote, need, file.quote_hash);
    const who = need.approver === undefined ? "" : `; needs ${say(need.approver)}`;
    const state = (held: typeof found.held) => held !== undefined
      ? `approved by ${say(held.by)}${held.role === undefined ? "" : ` (${say(held.role)})`}${held.at === undefined ? "" : ` on ${held.at}`}${held.expires_on === undefined ? "" : `, until ${held.expires_on}`}${held.quote_hash === undefined ? " (approval not bound to this quote: it names no quote_hash)" : ", bound to this quote"}`
      : found.refused !== undefined ? `**waiting for approval**; the approval by ${say(found.refused.given.by)} was refused: ${say(found.refused.reason)}` : "**waiting for approval**";
    if (need.basis === "special_term" || need.basis === "custom_line") {
      const what = need.basis === "special_term"
        ? `special term "${say(need.note ?? "")}" is non-standard`
        : `custom line "${say(need.note ?? need.sku)}" is not in the catalogue: approve it after a product or engineering feasibility check`;
      L.push(`- ${say(need.year)}, ${say(need.sku)}: ${what} (approve as year ${say(need.year)}, sku ${say(need.sku)}, discount_percent 0${who}): ${state(found.held)}.`);
      continue;
    }
    if (need.basis === "margin" || need.basis === "payment_terms") {
      const what = need.basis === "margin"
        ? `${say(need.note ?? "")}, below the ${need.max_percent}% floor by ${need.shown_percent} points (${say(need.rule)})`
        : `${say(need.note ?? "")} (${say(need.rule)})`;
      L.push(`- ${say(need.year)}, ${say(need.sku)}: ${what}; approve as year ${say(need.year)}, sku ${say(need.sku)}, discount_percent ${need.discount_percent}${who}: ${state(found.held)}.`);
      continue;
    }
    const what = need.basis === "net_vs_list" ? `the net is ${need.shown_percent}% below catalogue list (approve as ${need.discount_percent})` : `${need.discount_percent}% off`;
    L.push(`- ${say(need.year)}, ${say(need.sku)}: ${what}, above the ${need.max_percent}% limit (${say(need.rule)}${who}): ${state(found.held)}.`);
  }
  if (priced.approvals.length > 0) L.push("", `Quote hash: \`${file.quote_hash}\`. Bind an approval to this exact quote by giving it as \`quote_hash\`, with \`at\` (the day it was given) and, if it lapses, \`expires_on\`. Any change to a priced line, the term, the dates, the customer or the special terms changes the hash, and a bound approval then releases nothing.`);
  if (priced.approvals.some((need) => need.basis === "net_vs_list")) L.push("", "A limit measures each line's net against its catalogue list price, so a discount written as an agreed price or reached through tier prices needs the same approval as a percentage. Approve it with the exact percentage in brackets: an approval holds for exactly the discount it saw. In a later year the list is the uplifted list: uplift never absorbs a discount.");
  if (priced.approvals.some((need) => need.approver !== undefined && need.basis !== "special_term" && need.basis !== "custom_line" && need.basis !== "payment_terms")) L.push("", "Where a limit names approvers, give the approver's title as `role` on the approval (or in `by`). A title ranked below the one named releases nothing. Ranks: 1 manager, sales manager, director; 2 VP, head of sales, CRO; 3 CFO, CEO.");
  L.push("");
  if (file.approval_turnaround !== undefined) {
    L.push("## Approval turnaround", "", `Business hours from request to decision, Monday to Friday 09:00 to 17:00 on the requester's clock; ${file.holidays_counted === undefined ? "public holidays are not taken out" : `the policy's ${file.holidays_counted} holiday${file.holidays_counted === 1 ? "" : "s"} taken out`}.`, "");
    for (const one of file.approval_turnaround) {
      const measured = one.business_hours === null ? say(one.note ?? "not assessed") : `${one.business_hours} business hours, ${one.within_sla === true ? "within" : "over"} the ${one.sla_business_hours}-hour service level (${say(one.sla_source)})`;
      L.push(`- ${say(one.year)}, ${say(one.sku)}, approved by ${say(one.by)}: ${measured}.`);
    }
    L.push("");
  }
  L.push("## Warnings", "");
  if (priced.warnings.length === 0) L.push("None.");
  for (const warning of priced.warnings) L.push(`- ${say(warning)}`);
  L.push("", "## Rules not applied", "");
  if (priced.skipped_rules.length === 0) L.push("Every rule was in force on the quote's start date and read correctly.");
  for (const rule of priced.skipped_rules) L.push(`- ${say(rule.name)} (${say(rule.kind)}): ${say(rule.reason)}.`);
  L.push("", "## Document lint", "");
  const lintWarnings = file.lint_warnings ?? [];
  if (file.lint_scope === "not_run") L.push("Quote lint did not run: the document is not whole yet (see Document readiness). Price again once it is.");
  else {
    if (file.lint_scope === "no_essentials") L.push(`The essentials (price total, dates, payment terms, party) were not checked: the template ${say(file.template.slug)} is not on the lint's require_for list. Placeholders and claims were checked.`, "");
    if (lintWarnings.length === 0) L.push("No urgency or unprovable claim found. Placeholders and missing essentials, if any, are listed under Document readiness.");
    for (const warning of lintWarnings) L.push(`- ${say(warning)}`);
  }
  L.push("", "## Document readiness", "");
  if (file.missing_values.length === 0 && file.problems.length === 0) L.push("Every template variable has a value.");
  if (file.missing_values.length > 0) L.push(`Variables with no value: ${file.missing_values.map(say).join(", ")}. Set them in the quote's \`values\`, \`customer\` or \`signatories\`, or with a \`set_values\` change.`);
  for (const problem of file.problems) L.push(`- ${say(problem)}`);
  if (file.changes_applied > 0) L.push("", `${file.changes_applied} change${file.changes_applied === 1 ? " was" : "s were"} applied before pricing; quote.json is the quote after them.`);
  L.push("", "Amounts are exact decimals, each line rounded half away from zero to the currency's minor unit; totals are sums of rounded lines. Not tax, legal or accounting advice.", "");
  return L.join("\n");
}
