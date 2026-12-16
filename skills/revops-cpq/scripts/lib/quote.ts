import type { BillingTerms, PriceLine, Product, Quote, QuoteLine, Rule, Section, ServiceRow, Signatory } from "./types.ts";
import type { Priced } from "./engine.ts";
import { expandPackage, monthsOf } from "./engine.ts";
import { formatQuantity, parseDecimal, TOTAL_DIGITS } from "./money.ts";
import { frequencyText, invoiceSchedule, paymentTermsText, readBilling } from "./billing.ts";
import { endOf, yearDates } from "./dates.ts";
import { array, DATE, decimal, fail, InputError, integer, object, oneOf, optionalText, text, valueKeyProblem } from "./check.ts";
import { PRORATIONS, readLine, SIGNATORY, SPECIAL_TERM } from "./inputs.ts";
import { neutralise } from "./sections.ts";
import type { SectionChange } from "./section_changes.ts";
import { applySectionChange, isSectionAction, readSectionChange } from "./section_changes.ts";

/**
 * Typed changes to a quote, applied in order to a copy: what someone asks for in words becomes one of these, so what
 * changed is exact and reviewable. A change that does not apply fails them all, with its reason.
 */

export const CHANGE_ACTIONS = [
  "add_lines", "add_package", "update_line", "remove_line", "set_discount", "set_line_total", "set_years", "set_term", "set_billing", "set_values",
  "add_special_term", "remove_special_term", "set_signatories", "insert_section", "replace_section", "update_section",
  "remove_section", "move_section",
] as const;
export type ChangeAction = (typeof CHANGE_ACTIONS)[number];

export type Change =
  | { action: "add_lines"; year?: string; lines: QuoteLine[] }
  | { action: "add_package"; year?: string; package: string; quantity: string }
  | { action: "update_line"; year?: string; sku: string; set: Partial<QuoteLine> }
  | { action: "remove_line"; year?: string; sku: string }
  | { action: "set_discount"; year?: string; sku?: string; discount_percent: string | null }
  | { action: "set_line_total"; year?: string; sku: string; total: string | null }
  | { action: "set_years"; count: number; copy_lines: boolean }
  | { action: "set_term"; term_months?: number; start_on?: string; currency?: string; proration?: Quote["proration"] | null }
  | { action: "set_billing"; billing: BillingTerms | null }
  | { action: "set_values"; values: Record<string, string | null> }
  | { action: "add_special_term"; heading?: string; text: string }
  | { action: "remove_special_term"; index: number }
  | { action: "set_signatories"; signatories: Signatory[] }
  | SectionChange;

/** One change, checked; unknown keys and actions are refused. */
export function readChange(value: unknown, path: string): Change {
  const action = oneOf(object(value, path)["action"], `${path}.action`, CHANGE_ACTIONS);
  const year = (raw: Record<string, unknown>) => {
    const ref = optionalText(raw["year"], `${path}.year`, { max: 40 });
    return ref === undefined ? {} : { year: ref };
  };
  const index = (raw: Record<string, unknown>, key: string) => integer(raw[key], `${path}.${key}`, 1, 1000);
  switch (action) {
    case "add_lines": {
      const raw = object(value, path, ["action", "year", "lines"]);
      return { action, ...year(raw), lines: array(raw["lines"], `${path}.lines`, 1, 30).map((one, i) => readLine(one, `${path}.lines[${i + 1}]`) as QuoteLine) };
    }
    case "add_package": {
      const raw = object(value, path, ["action", "year", "package", "quantity"]);
      return { action, ...year(raw), package: text(raw["package"], `${path}.package`, { min: 1, max: 200 }), quantity: raw["quantity"] === undefined ? "1" : decimal(raw["quantity"], `${path}.quantity`, { min: 0n }) };
    }
    case "update_line": {
      const raw = object(value, path, ["action", "year", "sku", "set"]);
      return { action, ...year(raw), sku: text(raw["sku"], `${path}.sku`, { min: 1, max: 60 }), set: readLine(raw["set"], `${path}.set`, true) };
    }
    case "remove_line": {
      const raw = object(value, path, ["action", "year", "sku"]);
      return { action, ...year(raw), sku: text(raw["sku"], `${path}.sku`, { min: 1, max: 60 }) };
    }
    case "set_discount": {
      const raw = object(value, path, ["action", "year", "sku", "discount_percent"]);
      const sku = optionalText(raw["sku"], `${path}.sku`, { max: 60 });
      if (!("discount_percent" in raw)) fail(path, "needs discount_percent (null puts back the rules' own discounts)");
      return { action, ...year(raw), ...(sku === undefined ? {} : { sku }), discount_percent: raw["discount_percent"] === null ? null : decimal(raw["discount_percent"], `${path}.discount_percent`, { min: 0n, max: 100n }) };
    }
    case "set_line_total": {
      const raw = object(value, path, ["action", "year", "sku", "total"]);
      if (!("total" in raw)) fail(path, "needs total (null puts back the rules' own discounts)");
      return { action, ...year(raw), sku: text(raw["sku"], `${path}.sku`, { min: 1, max: 60 }), total: raw["total"] === null ? null : decimal(raw["total"], `${path}.total`, { whole: TOTAL_DIGITS }) };
    }
    case "set_years": {
      const raw = object(value, path, ["action", "count", "copy_lines"]);
      return { action, count: integer(raw["count"], `${path}.count`, 1, 10), copy_lines: raw["copy_lines"] !== false };
    }
    case "set_term": {
      const raw = object(value, path, ["action", "term_months", "start_on", "currency", "proration"]);
      const out: Change = { action };
      if (raw["term_months"] !== undefined) out.term_months = integer(raw["term_months"], `${path}.term_months`, 1, 120);
      if (raw["start_on"] !== undefined) out.start_on = text(raw["start_on"], `${path}.start_on`, { pattern: DATE, hint: "must be a date as YYYY-MM-DD" });
      if (raw["currency"] !== undefined) out.currency = text(raw["currency"], `${path}.currency`, { pattern: /^[A-Z]{3}$/ });
      if (raw["proration"] !== undefined) out.proration = raw["proration"] === null ? null : oneOf(raw["proration"], `${path}.proration`, PRORATIONS);
      return out;
    }
    case "set_billing": {
      const raw = object(value, path, ["action", "billing"]);
      if (!("billing" in raw)) fail(path, "needs billing (null removes the billing terms)");
      return { action, billing: raw["billing"] === null ? null : readBilling(raw["billing"], `${path}.billing`) };
    }
    case "set_values": {
      const raw = object(value, path, ["action", "values"]);
      const values: Record<string, string | null> = {};
      for (const [key, one] of Object.entries(object(raw["values"], `${path}.values`))) {
        const customer = /^customer\.[a-z][a-z0-9_]*$/.test(key);
        const problem = customer ? null : valueKeyProblem(key);
        if (problem !== null) fail(`${path}.values.${key}`, problem);
        values[key] = one === null ? null : text(typeof one === "number" ? String(one) : one, `${path}.values.${key}`, { max: 2000 });
      }
      return { action, values };
    }
    case "add_special_term": {
      const raw = object(value, path, ["action", "heading", "text"]);
      return { action, ...SPECIAL_TERM({ ...(raw["heading"] === undefined ? {} : { heading: raw["heading"] }), text: raw["text"] }, path) };
    }
    case "remove_special_term":
      return { action, index: index(object(value, path, ["action", "index"]), "index") };
    case "set_signatories": {
      const raw = object(value, path, ["action", "signatories"]);
      return { action, signatories: array(raw["signatories"], `${path}.signatories`, 1, 6).map((one, i) => SIGNATORY(one, `${path}.signatories[${i + 1}]`)) };
    }
    default:
      if (isSectionAction(action)) return readSectionChange(value, path, action);
      return fail(`${path}.action`, `unknown action ${action}`);
  }
}

export const readChanges = (value: unknown, path = "changes"): Change[] => {
  const raw = Array.isArray(value) ? value : object(value, path, ["changes"])["changes"];
  return array(raw, path, 1, 100).map((one, index) => readChange(one, `${path}[${index + 1}]`));
};

export class ChangeError extends InputError {}
const refuse = (index: number, change: Change, message: string): never => {
  throw new ChangeError(`change ${index + 1} (${change.action}) does not apply: ${message}; no change was applied`);
};

/** The changes applied in order to a copy of the quote; a change that does not apply fails them all. */
export function applyChanges(start: Quote, changes: readonly Change[], rules: readonly Rule[]): Quote {
  const quote: Quote = structuredClone(start);
  changes.forEach((change, number) => {
    const no = (message: string) => refuse(number, change, message);
    const yearsOf = (ref: string | undefined) => {
      if (ref === undefined || ref.trim() === "") return quote.years;
      const wanted = ref.trim().toLowerCase();
      const found = quote.years.filter((year) => year.key === wanted || year.label.toLowerCase() === wanted || year.key === wanted.replace(/\s+/g, "_"));
      return found.length > 0 ? found : no(`there is no year "${ref}"; the quote has ${quote.years.map((year) => year.label).join(", ")}`);
    };
    const sections = () => quote.sections ?? no("the quote has no sections yet");
    switch (change.action) {
      case "add_lines":
        for (const year of yearsOf(change.year)) year.lines.push(...change.lines.map((line) => ({ ...line })));
        break;
      case "add_package": {
        const pack = rules.find((rule) => rule.kind === "package" && rule.name.toLowerCase() === change.package.toLowerCase())
          ?? no(`there is no package named "${change.package}" among the rules in force`);
        const quantity = parseDecimal(change.quantity) ?? no(`"${change.quantity}" is not a quantity`);
        for (const year of yearsOf(change.year)) year.lines.push(...expandPackage(pack, quantity));
        break;
      }
      case "update_line":
      case "remove_line": {
        let found = false;
        for (const year of yearsOf(change.year)) {
          const index = year.lines.findIndex((line) => line.sku === change.sku);
          if (index < 0) continue;
          found = true;
          if (change.action === "remove_line") year.lines.splice(index, 1);
          else {
            // An agreed total and an agreed discount replace each other.
            const current = { ...year.lines[index]! };
            if (change.set.total !== undefined) delete current.discount_percent;
            if (change.set.discount_percent !== undefined) delete current.total;
            year.lines[index] = { ...current, ...change.set };
          }
        }
        if (!found) no(`no line has the SKU ${change.sku}`);
        break;
      }
      case "set_discount": {
        let found = false;
        for (const year of yearsOf(change.year)) {
          year.lines = year.lines.map((line) => {
            if (change.sku !== undefined && line.sku !== change.sku) return line;
            found = true;
            // A discount set (or put back) replaces an agreed total on the line.
            const { discount_percent: _dropped, total: _total, ...rest } = line;
            return change.discount_percent === null ? rest : { ...rest, discount_percent: change.discount_percent };
          });
        }
        if (!found) no(change.sku === undefined ? "the quote has no lines" : `no line has the SKU ${change.sku}`);
        break;
      }
      case "set_line_total": {
        let found = false;
        for (const year of yearsOf(change.year)) {
          year.lines = year.lines.map((line) => {
            if (line.sku !== change.sku) return line;
            found = true;
            const { discount_percent: _dropped, total: _total, ...rest } = line;
            return change.total === null ? rest : { ...rest, total: change.total };
          });
        }
        if (!found) no(`no line has the SKU ${change.sku}`);
        break;
      }
      case "set_years": {
        const last = quote.years.at(-1);
        while (quote.years.length < change.count) {
          const index = quote.years.length;
          quote.years.push({ key: `year_${index + 1}`, label: `Year ${index + 1}`, lines: change.copy_lines && last !== undefined ? last.lines.map((line) => ({ ...line })) : [] });
        }
        quote.years.length = change.count;
        // The term follows the years: kept when it already needs this many years (18 months for two), else 12 a year.
        if (Math.max(1, Math.ceil(quote.term_months / 12)) !== change.count) quote.term_months = change.count * 12;
        break;
      }
      case "set_term":
        if (change.term_months !== undefined) quote.term_months = change.term_months;
        if (change.start_on !== undefined) quote.start_on = change.start_on;
        if (change.currency !== undefined) quote.currency = change.currency;
        if (change.proration === null) delete quote.proration;
        else if (change.proration !== undefined) quote.proration = change.proration;
        break;
      case "set_billing":
        if (change.billing === null) delete quote.billing;
        else quote.billing = { ...change.billing };
        // The quote's own words for the old terms would now contradict the fields.
        if (change.billing !== null) for (const key of ["payment_terms", "billing_frequency"]) delete quote.values[key];
        break;
      case "set_values":
        for (const [key, value] of Object.entries(change.values)) {
          const customer = key.startsWith("customer.") ? key.slice("customer.".length) : null;
          const target = customer === null ? quote.values : quote.customer;
          const name = customer ?? key;
          if (value === null) delete target[name];
          else target[name] = value;
        }
        break;
      case "add_special_term":
        quote.special_terms.push({ ...(change.heading === undefined ? {} : { heading: change.heading }), text: change.text });
        break;
      case "remove_special_term":
        if (change.index > quote.special_terms.length) no(`there is no special term ${change.index}`);
        quote.special_terms.splice(change.index - 1, 1);
        break;
      case "set_signatories": {
        quote.signatories = change.signatories.map((one) => ({ ...one }));
        const list = sections();
        const index = list.findIndex((section) => section.kind === "signatures");
        const old = index < 0 ? [] : (list[index] as Extract<Section, { kind: "signatures" }>).parties;
        const parties = change.signatories.map((one) => {
          const before = old.find((party) => party.role === one.role);
          return { role: one.role, label: one.label ?? before?.label ?? one.name, lines: before?.lines ?? ["name", "title", "signature", "date"] as const };
        }).map((party) => ({ ...party, lines: [...party.lines] }));
        if (index < 0) list.push({ kind: "signatures", title: "Signatures", parties });
        else list[index] = { ...(list[index] as Extract<Section, { kind: "signatures" }>), parties };
        break;
      }
      default:
        applySectionChange(sections(), change, no);
        break;
    }
  });
  return quote;
}

export { endOf } from "./dates.ts";

/**
 * The variables a quote fills. The engine's own (currency, term, dates) and the roster's (each signatory's name, email
 * and title) win over anything else, so the document shows the signer that sign.ts checks; `values` cannot name them.
 */
export function quoteValues(quote: Quote): Record<string, string> {
  const derived: Record<string, string> = { currency: quote.currency, term: `${quote.term_months} months` };
  if (quote.start_on !== null) {
    derived["start_on"] = quote.start_on;
    derived["end_on"] = endOf(quote.start_on, quote.term_months);
  }
  const customer = Object.fromEntries(Object.entries(quote.customer).map(([key, value]) => [`customer.${key}`, value]));
  const people: Record<string, string> = {};
  for (const one of quote.signatories) {
    people[`${one.role}.name`] = one.name;
    people[`${one.role}.email`] = one.email;
    if (one.title !== undefined) people[`${one.role}.title`] = one.title;
  }
  // The billing fields in words, unless the quote has its own words for them (checked against the fields in billing.ts).
  const billing: Record<string, string> = quote.billing === undefined ? {} : { payment_terms: paymentTermsText(quote.billing), billing_frequency: frequencyText(quote.billing) };
  return { ...billing, ...quote.values, ...customer, ...people, ...derived };
}

/**
 * The line over a year's pricing table: the year's own period when the quote gives one; otherwise its label, with the
 * dates that year of service covers when the quote has a start date ("Year 2: 2028-02-01 to 2029-01-31").
 */
export function yearPeriod(quote: Pick<Quote, "start_on" | "term_months">, year: { label: string; period?: string }, index: number): string {
  if (year.period !== undefined) return year.period;
  const span = yearDates(quote.start_on, index, monthsOf(quote.term_months, index));
  return span === null ? year.label : `${year.label}: ${span.from} to ${span.to}`;
}

/**
 * The document's sections: one pricing table per year (where the template's pricing starts, its first pricing table
 * copied for a year it lacks), the special terms before the first terms section, and each table's lines by its key.
 */
export function quoteSections(quote: Quote, sections: readonly Section[], priced: Priced): { sections: Section[]; line_items: Record<string, PriceLine[]> } {
  const yearKeys = new Set(quote.years.map((year) => year.key));
  const out: Section[] = [];
  const pattern = sections.find((section): section is Extract<Section, { kind: "pricing" }> => section.kind === "pricing");
  let placed = false;
  for (const section of sections) {
    if (section.kind !== "pricing") {
      out.push(section);
      continue;
    }
    if (placed) continue;
    placed = true;
    quote.years.forEach((year, index) => {
      const own = sections.find((one): one is Extract<Section, { kind: "pricing" }> => one.kind === "pricing" && one.key === year.key) ?? pattern ?? section;
      const { title: _title, ...rest } = own;
      out.push({ ...rest, ...(index === 0 && own.title !== undefined ? { title: own.title } : {}), key: year.key, currency: quote.currency, period: neutralise(yearPeriod(quote, year, index)) });
    });
  }
  if (!placed && quote.years.length > 0) {
    const at = out.findIndex((section) => section.kind === "terms" || section.kind === "signatures");
    const tables: Section[] = quote.years.map((year, index) => ({ kind: "pricing", key: year.key, ...(index === 0 ? { title: "Services and pricing" } : {}), period: neutralise(yearPeriod(quote, year, index)), currency: quote.currency, columns: ["sku", "description", "quantity", "unit_price", "discount", "total"], items: [], show_list_total: true, show_discount_total: true }));
    out.splice(at < 0 ? out.length : at, 0, ...tables);
  }
  // More than one contract year: each year's net and what they come to, right after the last year's prices. A reader who
  // takes one year's net total for the order's would otherwise find nothing that says better.
  if (quote.years.length > 1) {
    const at = out.reduce((last, section, index) => (section.kind === "pricing" ? index : last), -1) + 1;
    out.splice(at, 0, { kind: "table", title: "Contract total", columns: ["Contract year", "Net total"], amounts: [1], rows: [
      ...priced.years.map((year, index) => [neutralise(yearPeriod(quote, year, index)), neutralise(year.net)]),
      ["**Total contract value**", `**${neutralise(priced.totals.tcv)}**`],
    ] });
  }
  // The invoices the billing terms lead to, under the prices.
  const invoices = invoiceSchedule(quote, priced);
  if (invoices !== null && invoices.length > 0) {
    const at = out.findIndex((section) => section.kind === "terms" || section.kind === "signatures");
    const usage = quote.years.some((year) => year.lines.some((line) => line.overage_unit_price !== undefined));
    out.splice(at < 0 ? out.length : at, 0,
      { kind: "table", title: "Invoice schedule", columns: ["Invoice", "Invoice date", "Due date", "Covers", "Amount"], amounts: [4], rows: invoices.map((one) => [String(one.number), one.invoice_on, one.due_on, one.covers_from === one.covers_to ? one.covers_from : `${one.covers_from} to ${one.covers_to}`, one.amount].map(neutralise)) },
      { kind: "text", body: `Amounts exclude taxes.${usage ? " Use above the committed quantity is invoiced separately, as used." : ""}` });
  }
  if (quote.special_terms.length > 0) {
    const at = out.findIndex((section) => section.kind === "terms" || section.kind === "signatures");
    // Special terms are the quote's data, not template: each paragraph neutralised, so none can open a field or block.
    const literal = (value: string) => value.replace(/\r\n/g, "\n").trim().split(/\n{2,}/).map(neutralise).join("\n\n");
    out.splice(at < 0 ? out.length : at, 0, { kind: "terms", title: "Special terms", numbered: true, clauses: quote.special_terms.map((term) => ({ ...(term.heading === undefined ? {} : { heading: neutralise(term.heading) }), text: literal(term.text) })) });
  }
  // Usage terms from the lines that carry them: the overage rate and what happens to unused commitment, on the document.
  const usageClauses = quote.years.flatMap((year) => year.lines.filter((line) => line.overage_unit_price !== undefined || line.unused_commitment !== undefined)
    .map((line) => ({ heading: neutralise(`${year.label}: ${line.description ?? line.sku}`), text: neutralise([
      line.overage_unit_price === undefined ? "" : `Use above the committed quantity of ${formatQuantity(line.quantity)} is billed at ${line.overage_unit_price} ${quote.currency} per unit, as used.`,
      line.unused_commitment === undefined ? "" : `Unused commitment: ${line.unused_commitment.trim().replace(/\.$/, "")}.`,
    ].filter(Boolean).join(" ")) })));
  // The renewal uplift is a structured field with its own clause, so it reaches billing and needs no special term.
  if (quote.renewal_uplift_percent !== undefined) {
    usageClauses.unshift({ heading: "Renewal uplift", text: neutralise(parseDecimal(quote.renewal_uplift_percent) === 0n
      ? "Prices do not increase at renewal (0%): each renewal keeps the yearly prices in effect when the term before it ends."
      : `At each renewal, prices may increase by up to ${quote.renewal_uplift_percent}% over the yearly prices in effect when the term before it ends.`) });
  }
  if (usageClauses.length > 0) {
    const at = out.findIndex((section) => section.kind === "terms" || section.kind === "signatures");
    out.splice(at < 0 ? out.length : at, 0, { kind: "terms", title: quote.renewal_uplift_percent !== undefined && usageClauses.length === 1 ? "Renewal terms" : quote.renewal_uplift_percent !== undefined ? "Renewal and usage terms" : "Usage terms", numbered: true, clauses: usageClauses });
  }
  const line_items = Object.fromEntries(priced.years.filter((year) => yearKeys.has(year.key)).map((year) => [year.key, year.lines.map((one) => one.line)]));
  return { sections: out, line_items };
}

/**
 * The services a quote sells: one per distinct SKU on any year's priced lines, in first-appearance order, described
 * by the catalogue. Products a bundle includes for free count; credit lines (a negative price, from an upgrade) do
 * not. A line with no catalogue product is named by its own description, "-" for the rest.
 */
export function servicesOf(priced: Priced, catalogue: ReadonlyMap<string, Product>): ServiceRow[] {
  const out = new Map<string, ServiceRow>();
  for (const year of priced.years) {
    for (const { line } of year.lines) {
      const sku = line.sku ?? line.description;
      if (out.has(sku) || line.unit_price.trim().startsWith("-")) continue;
      const product = line.sku === undefined ? undefined : catalogue.get(line.sku);
      const or = (value: string | null | undefined) => (value === null || value === undefined || value.trim() === "" ? "-" : value);
      out.set(sku, product === undefined
        ? { sku: or(line.sku), name: or(line.description), description: "-", unit: "-", billing: "-" }
        : { sku: product.sku, name: or(product.name), description: or(product.description), unit: or(product.unit), billing: or(product.billing) });
    }
  }
  return [...out.values()];
}
