import type { PriceLine, PricingColumn, Role, Section, ServiceColumn, ServiceRow, SignatureLine, Template } from "./types.ts";
import { PRICING_COLUMNS, SECTION_KINDS, SERVICE_COLUMNS, SIGNATURE_LINES } from "./types.ts";
import { array, bool, fail, integer, KEY, object, oneOf, optionalText, text } from "./check.ts";
import { formatMoney, formatPercent, formatQuantity, formatUnitPrice, lineProblem, priceLines } from "./money.ts";

/**
 * Sectioned templates: a document built from typed sections in order (header, title, details, pricing, services,
 * table, text, terms, signatures, page_break), compiled into one Markdown text. Tables sit in named blocks (`:::details`,
 * `:::pricing`, `:::signatures`, `:::header`, closed by `:::`) so the HTML and the PDF can set them as an order form.
 * A page break is the line `--- page ---`.
 *
 * Text in a template's sections may hold {{variables}}; signature blocks hold the fields [[signature:<role>]] and
 * [[date:<role>]], filled when a role signs. Anything that comes from data (a filled value, a product name, a SKU, a
 * special term) is neutralised: one line, and no character in it can open a cell, a variable, a field, a block, a
 * heading, a link or HTML.
 */

export const PAGE_BREAK = "--- page ---";

// ------------------------------------------------------------------- reading

const T = (max: number) => ({ max });
export function readSection(value: unknown, path: string): Section {
  const kind = oneOf(object(value, path)["kind"], `${path}.kind`, SECTION_KINDS);
  const opt = (raw: Record<string, unknown>, key: string, max = 200) => {
    const one = optionalText(raw[key], `${path}.${key}`, T(max));
    return one === undefined ? {} : { [key]: one };
  };
  switch (kind) {
    case "header": {
      const raw = object(value, path, ["kind", "name", "lines", "reference"]);
      return { kind, name: text(raw["name"], `${path}.name`, { min: 1, max: 200 }), lines: raw["lines"] === undefined ? [] : array(raw["lines"], `${path}.lines`, 0, 8).map((one, i) => text(one, `${path}.lines[${i + 1}]`, T(300))), ...opt(raw, "reference") };
    }
    case "title": {
      const raw = object(value, path, ["kind", "text"]);
      return { kind, text: text(raw["text"], `${path}.text`, { min: 1, max: 200 }) };
    }
    case "details": {
      const raw = object(value, path, ["kind", "title", "columns", "rows"]);
      const columns = raw["columns"] === undefined ? 2 : integer(raw["columns"], `${path}.columns`, 1, 2) as 1 | 2;
      const rows = array(raw["rows"], `${path}.rows`, 1, 40).map((one, i) => {
        const row = object(one, `${path}.rows[${i + 1}]`, ["label", "value"]);
        return { label: text(row["label"], `${path}.rows[${i + 1}].label`, { min: 1, max: 200 }), value: text(row["value"], `${path}.rows[${i + 1}].value`, T(2000)) };
      });
      return { kind, ...opt(raw, "title"), columns, rows };
    }
    case "pricing": {
      const raw = object(value, path, ["kind", "key", "title", "period", "currency", "columns", "items", "show_list_total", "show_discount_total", "note"]);
      const columns = raw["columns"] === undefined ? [...PRICING_COLUMNS] : array(raw["columns"], `${path}.columns`, 2, 6).map((one, i) => oneOf(one, `${path}.columns[${i + 1}]`, PRICING_COLUMNS));
      const items = raw["items"] === undefined ? [] : array(raw["items"], `${path}.items`, 0, 50).map((one, i) => {
        const where = `${path}.items[${i + 1}]`;
        const item = object(one, where, ["sku", "description", "quantity", "unit_price", "discount_percent", "one_time"]);
        const sku = optionalText(item["sku"], `${where}.sku`, T(60));
        const discount = optionalText(item["discount_percent"], `${where}.discount_percent`, T(20));
        return {
          ...(sku === undefined ? {} : { sku }), description: text(item["description"], `${where}.description`, { min: 1, max: 500 }),
          quantity: item["quantity"] === undefined ? "1" : text(String(item["quantity"]), `${where}.quantity`, T(40)), unit_price: text(String(item["unit_price"] ?? ""), `${where}.unit_price`, T(40)),
          ...(discount === undefined ? {} : { discount_percent: discount }), ...(item["one_time"] === true ? { one_time: true } : {}),
        };
      });
      return {
        kind, key: text(raw["key"], `${path}.key`, { pattern: KEY, hint: "must be a key such as year_1" }), ...opt(raw, "title"), ...opt(raw, "period"),
        currency: raw["currency"] === undefined ? "USD" : text(raw["currency"], `${path}.currency`, { pattern: /^[A-Z]{3}$/ }), columns: columns as PricingColumn[], items,
        show_list_total: bool(raw["show_list_total"], `${path}.show_list_total`, true), show_discount_total: bool(raw["show_discount_total"], `${path}.show_discount_total`, true), ...opt(raw, "note", 2000),
      };
    }
    case "table": {
      const raw = object(value, path, ["kind", "title", "columns", "rows"]);
      const columns = array(raw["columns"], `${path}.columns`, 1, 8).map((one, i) => text(one, `${path}.columns[${i + 1}]`, T(200)));
      const rows = array(raw["rows"], `${path}.rows`, 0, 60).map((one, i) => array(one, `${path}.rows[${i + 1}]`, 0, 8).map((cellText, j) => text(cellText, `${path}.rows[${i + 1}][${j + 1}]`, T(2000))));
      return { kind, ...opt(raw, "title"), columns, rows };
    }
    case "text": {
      const raw = object(value, path, ["kind", "title", "body"]);
      return { kind, ...opt(raw, "title"), body: text(raw["body"], `${path}.body`, T(20_000)) };
    }
    case "terms": {
      const raw = object(value, path, ["kind", "title", "numbered", "clauses"]);
      const clauses = array(raw["clauses"], `${path}.clauses`, 1, 60).map((one, i) => {
        const clause = object(one, `${path}.clauses[${i + 1}]`, ["heading", "text"]);
        const heading = optionalText(clause["heading"], `${path}.clauses[${i + 1}].heading`, T(200));
        return { ...(heading === undefined ? {} : { heading }), text: text(clause["text"], `${path}.clauses[${i + 1}].text`, { min: 1, max: 10_000 }) };
      });
      return { kind, ...opt(raw, "title"), numbered: bool(raw["numbered"], `${path}.numbered`, true), clauses };
    }
    case "signatures": {
      const raw = object(value, path, ["kind", "title", "intro", "parties"]);
      return { kind, ...opt(raw, "title"), ...opt(raw, "intro", 2000), parties: array(raw["parties"], `${path}.parties`, 1, 6).map((one, i) => readParty(one, `${path}.parties[${i + 1}]`)) };
    }
    case "page_break":
      object(value, path, ["kind"]);
      return { kind };
    case "services": {
      const raw = object(value, path, ["kind", "title", "intro", "columns"]);
      const columns = raw["columns"] === undefined ? ["name", "description"] as ServiceColumn[] : array(raw["columns"], `${path}.columns`, 1, 5).map((one, i) => oneOf(one, `${path}.columns[${i + 1}]`, SERVICE_COLUMNS));
      return { kind, ...opt(raw, "title"), ...opt(raw, "intro", 2000), columns };
    }
  }
}

export function readParty(value: unknown, path: string): { role: string; label: string; lines: SignatureLine[] } {
  const party = object(value, path, ["role", "label", "lines"]);
  return {
    role: text(party["role"], `${path}.role`, { pattern: KEY, hint: "must be a role slug such as client" }),
    label: text(party["label"], `${path}.label`, { min: 1, max: 200 }),
    lines: party["lines"] === undefined ? ["name", "title", "signature", "date"] : array(party["lines"], `${path}.lines`, 1, 5).map((one, j) => oneOf(one, `${path}.lines[${j + 1}]`, SIGNATURE_LINES)),
  };
}

export const readSections = (value: unknown, path: string): Section[] => array(value, path, 1, 60).map((one, index) => readSection(one, `${path}[${index + 1}]`));

export function readTemplate(value: unknown, path: string): Template {
  const raw = object(value, path, ["slug", "name", "roles", "sections", "note"]);
  const roles: Role[] = array(raw["roles"], `${path}.roles`, 1, 10).map((one, index) => {
    const where = `${path}.roles[${index + 1}]`;
    const role = object(one, where, ["slug", "name", "kind", "step"]);
    return { slug: text(role["slug"], `${where}.slug`, { pattern: KEY }), name: text(role["name"], `${where}.name`, { min: 1, max: 200 }), kind: role["kind"] === undefined ? "signer" : oneOf(role["kind"], `${where}.kind`, ["signer", "cc"] as const), step: role["step"] === undefined ? 1 : integer(role["step"], `${where}.step`, 1, 10) };
  });
  const slugs = new Set<string>();
  for (const role of roles) {
    if (slugs.has(role.slug)) fail(`${path}.roles`, `the role ${role.slug} is declared twice`);
    slugs.add(role.slug);
  }
  const sections = readSections(raw["sections"], `${path}.sections`);
  for (const section of sections) {
    if (section.kind !== "signatures") continue;
    for (const party of section.parties) {
      const role = roles.find((one) => one.slug === party.role);
      if (role === undefined) fail(`${path}.sections`, `a signature block names the role ${party.role}, which the template does not declare`);
      if (role?.kind === "cc") fail(`${path}.sections`, `a signature block names the cc role ${party.role}; cc roles never sign`);
    }
  }
  const note = optionalText(raw["note"], `${path}.note`, T(2000));
  return { slug: text(raw["slug"], `${path}.slug`, { pattern: KEY }), name: text(raw["name"], `${path}.name`, { min: 1, max: 200 }), ...(note === undefined ? {} : { note }), roles, sections };
}

// ------------------------------------------------------------------- neutralising

/** Characters that mean something in Markdown or in this format, escaped with a backslash wherever data goes. */
const ESCAPE = /[\\`*_{}[\]<>|~#]/g;

/**
 * Data as text that opens nothing: one line; backslash-escaped `\ ` * _ { } [ ] < > | ~ #`, so no variable, field,
 * cell, emphasis, link or HTML tag can start inside it; `:::` and a leading list or quote marker escaped too.
 */
export function neutralise(value: string): string {
  const oneLine = value.normalize("NFC").replace(/[\u0000-\u001f\u007f\u2028\u2029]+/g, " ").replace(/\s+/g, " ").trim();
  return oneLine.replace(ESCAPE, (char) => `\\${char}`).replace(/:(?=:)/g, "\\:").replace(/^([-+=])/, "\\$1").replace(/^(\d+)\./, "$1\\.");
}

/**
 * Author text (a template's or a quote's sections): its own Markdown (bold, headings) stays, but nothing in it can make a signature or
 * date field (every bracket is escaped: fields come only from a signatures section), open or close a block, start
 * the header's reference line, start a table, open an HTML tag or break a page. Variables in it stay live; they are
 * filled with neutralised values.
 */
/** ASCII punctuation: what a backslash escapes in CommonMark (and in this skill's reader). */
const ESCAPABLE = /^[!-/:-@[-`{-~]$/;

export function authorText(value: string): string {
  // One pass, reading the text as CommonMark does: a backslash and the punctuation after it are a pair (an escape the
  // author wrote, or one neutralise() made), kept as they are; any other bracket or angle bracket is escaped, so no
  // run of backslashes before one can leave it live. Angle brackets are escaped so no HTML tag (or quote marker)
  // reaches the Markdown file; a line that starts with a colon could open a block, one that starts with a pipe a table.
  const lines = value.normalize("NFC").replace(/\r\n/g, "\n").split("\n");
  return lines.map((line) => {
    if (line.trim() === PAGE_BREAK) return `\\${line.trim()}`;
    let out = "";
    let lead = true;
    for (let at = 0; at < line.length; at += 1) {
      const char = line[at]!;
      if (char === "\\" && at + 1 < line.length && ESCAPABLE.test(line[at + 1]!)) {
        out += char + line[at + 1];
        at += 1;
        lead = false;
        continue;
      }
      if ("[]<>".includes(char) || (lead && (char === ":" || char === "|"))) out += `\\${char}`;
      else out += char;
      if (char !== " " && char !== "\t") lead = false;
    }
    return out;
  }).join("\n");
}

/** Author text in a cell or heading: one line, every pipe that is not already escaped kept from closing the cell. */
export function cell(value: string): string {
  const text = authorText(value).replace(/\s*\n\s*/g, " ").trim();
  let out = "";
  for (let at = 0; at < text.length; at += 1) {
    const char = text[at]!;
    // The table reader takes a backslash and the character after it as a pair; so does this.
    if (char === "\\" && at + 1 < text.length) {
      out += char + text[at + 1];
      at += 1;
    } else out += char === "|" ? "\\|" : char;
  }
  return out.endsWith("\\") ? `${out}\\` : out;
}
/** Author text kept to its own block. */
const paragraphText = (value: string) => authorText(value).trim();
/** The header's reference line starts with this; neutralised data can never start a line with "::". */
export const REFERENCE_MARK = "::reference ";

// ------------------------------------------------------------------- compiling

const COLUMN_LABEL: Record<PricingColumn, string> = { sku: "SKU", description: "Item", quantity: "Quantity", unit_price: "Unit price", discount: "Discount", total: "Total" };
const row = (cells: readonly string[]) => `| ${cells.join(" | ")} |`;
const separator = (aligns: readonly ("left" | "right")[]) => `|${aligns.map((align) => (align === "right" ? " ---: " : " --- ")).join("|")}|`;
const heading = (title: string | undefined, level = 2) => (title === undefined || title.trim() === "" ? [] : [`${"#".repeat(level)} ${cell(title)}`]);

/** Every problem the sections have beyond their shape: lines that do not price, pricing keys used twice. */
export function sectionProblems(sections: readonly Section[], lineItems: Readonly<Record<string, readonly PriceLine[]>> = {}): string[] {
  const problems: string[] = [];
  const keys = new Set<string>();
  for (const section of sections) {
    if (section.kind !== "pricing") continue;
    if (keys.has(section.key)) problems.push(`two pricing tables use the key "${section.key}"`);
    keys.add(section.key);
    if (!section.columns.includes("description") || !section.columns.includes("total")) problems.push(`the pricing table "${section.key}" needs its item and total columns`);
    for (const [index, line] of (lineItems[section.key] ?? section.items).entries()) {
      const problem = lineProblem(line);
      if (problem !== null) problems.push(`pricing table "${section.key}", line ${index + 1}: ${problem}`);
    }
  }
  for (const key of Object.keys(lineItems)) if (!keys.has(key)) problems.push(`there is no pricing table with the key "${key}"`);
  return problems;
}

function pricing(section: Extract<Section, { kind: "pricing" }>, lines: readonly PriceLine[]): string[] {
  const out: string[] = [];
  if (section.period !== undefined && section.period.trim() !== "") out.push(`**${cell(section.period)}**`);
  const columns = section.columns;
  const numeric = (column: string) => column === "quantity" || column === "unit_price" || column === "discount" || column === "total";
  const { lines: priced, totals } = priceLines(lines, section.currency);
  const table = [row(columns.map((column) => COLUMN_LABEL[column])), separator(columns.map((column) => (numeric(column) ? "right" : "left")))];
  if (priced.length === 0) table.push(row(columns.map((column) => (column === "description" ? "No items" : ""))));
  for (const one of priced) {
    table.push(row(columns.map((column) => {
      switch (column) {
        case "sku": return neutralise(one.line.sku ?? "");
        case "description": return neutralise(one.line.description);
        case "quantity": return formatQuantity(one.line.quantity);
        case "unit_price": return formatUnitPrice(one.line.unit_price, section.currency);
        case "discount": return one.line.discount_percent === undefined || one.line.discount_percent.trim() === "" ? "-" : formatPercent(one.line.discount_percent);
        case "total": return formatMoney(one.total, section.currency);
      }
    })));
  }
  // Totals sit under the last two columns: the label, then the amount.
  const total = (label: string, amount: bigint, strong = false) => {
    const cells = columns.map(() => "");
    cells[columns.length - 2] = strong ? `**${label}**` : label;
    cells[columns.length - 1] = strong ? `**${formatMoney(amount, section.currency)}**` : formatMoney(amount, section.currency);
    table.push(row(cells));
  };
  if (section.show_list_total) total("List price", totals.list);
  if (section.show_discount_total && totals.discount !== 0n) total("Discount", -totals.discount);
  if (priced.some((one) => one.line.one_time === true)) total("One-time items", totals.one_time);
  total("Net total", totals.net, true);
  out.push(table.join("\n"));
  if (section.note !== undefined && section.note.trim() !== "") out.push(paragraphText(section.note));
  return out;
}

const SIGNATURE_LINE: Record<SignatureLine, (role: string) => [string, string]> = {
  name: (role) => ["Name", `{{${role}.name}}`],
  title: (role) => ["Title", `{{${role}.title}}`],
  email: (role) => ["Email", `{{${role}.email}}`],
  signature: (role) => ["Signature", `[[signature:${role}]]`],
  date: (role) => ["Date", `[[date:${role}]]`],
};

function signatureTables(section: Extract<Section, { kind: "signatures" }>): string[] {
  const out: string[] = [];
  // Two parties side by side, as order forms set them.
  for (let at = 0; at < section.parties.length; at += 2) {
    const pair = section.parties.slice(at, at + 2);
    const depth = Math.max(...pair.map((party) => party.lines.length));
    const table = [row(pair.flatMap((party) => [`**${cell(party.label)}**`, ""])), separator(pair.flatMap(() => ["left", "left"] as const))];
    for (let index = 0; index < depth; index += 1) {
      table.push(row(pair.flatMap((party) => {
        const line = party.lines[index];
        return line === undefined ? ["", ""] : SIGNATURE_LINE[line](party.role);
      })));
    }
    out.push(table.join("\n"));
  }
  return out;
}

const SERVICE_LABEL: Record<ServiceColumn, string> = { sku: "SKU", name: "Service", description: "Description", unit: "Unit", billing: "Billing" };

/**
 * The sections as one Markdown text, pricing tables filled with the lines given for their key (or their own), and a
 * services section with one row per service given (left out, heading and all, when there are none).
 */
export function compileSections(sections: readonly Section[], lineItems: Readonly<Record<string, readonly PriceLine[]>> = {}, services: readonly ServiceRow[] = []): string {
  const blocks: string[] = [];
  for (const section of sections) {
    switch (section.kind) {
      case "header":
        blocks.push(":::header", [`**${cell(section.name)}**`, ...section.lines.filter((line) => line.trim() !== "").map(cell)].join("\n"));
        if (section.reference !== undefined && section.reference.trim() !== "") blocks.push(`${REFERENCE_MARK}${cell(section.reference)}`);
        blocks.push(":::");
        break;
      case "title":
        blocks.push(`# ${cell(section.text)}`);
        break;
      case "details": {
        blocks.push(...heading(section.title));
        const per = section.columns;
        const table: string[] = [];
        for (let at = 0; at < section.rows.length; at += per) {
          const slice = section.rows.slice(at, at + per);
          table.push(row(Array.from({ length: per }, (_, index) => slice[index]).flatMap((one) => (one === undefined ? ["", ""] : [`**${cell(one.label)}**`, cell(one.value)]))));
        }
        blocks.push(":::details", table.join("\n"), ":::");
        break;
      }
      case "pricing":
        blocks.push(...heading(section.title), ":::pricing", ...pricing(section, lineItems[section.key] ?? section.items), ":::");
        break;
      case "table": {
        blocks.push(...heading(section.title));
        const width = section.columns.length;
        const body = section.rows.map((cells) => row(Array.from({ length: width }, (_, index) => cell(cells[index] ?? ""))));
        blocks.push([row(section.columns.map(cell)), separator(section.columns.map((_, index) => (section.amounts?.includes(index) === true ? "right" : "left"))), ...body].join("\n"));
        break;
      }
      case "text":
        blocks.push(...heading(section.title));
        if (section.body.trim() !== "") blocks.push(...paragraphText(section.body).split(/\n{2,}/));
        break;
      case "terms":
        blocks.push(...heading(section.title));
        section.clauses.forEach((clause, index) => {
          const lead = [section.numbered ? `${index + 1}.` : "", clause.heading !== undefined && clause.heading.trim() !== "" ? cell(clause.heading) : ""].filter(Boolean).join(" ");
          const [first = "", ...rest] = paragraphText(clause.text).split(/\n{2,}/);
          blocks.push(lead === "" ? first : `**${lead}** ${first}`, ...rest);
        });
        break;
      case "signatures":
        blocks.push(...heading(section.title));
        if (section.intro !== undefined && section.intro.trim() !== "") blocks.push(paragraphText(section.intro));
        blocks.push(":::signatures", ...signatureTables(section), ":::");
        break;
      case "page_break":
        blocks.push(PAGE_BREAK);
        break;
      case "services": {
        if (services.length === 0) break;
        blocks.push(...heading(section.title));
        if (section.intro !== undefined && section.intro.trim() !== "") blocks.push(paragraphText(section.intro));
        // Every cell is data (the catalogue's, or a line's own description): neutralised, "-" where it is empty.
        const value = (text: string) => (text.trim() === "" ? "-" : neutralise(text));
        blocks.push([row(section.columns.map((column) => SERVICE_LABEL[column])), separator(section.columns.map(() => "left")), ...services.map((one) => row(section.columns.map((column) => value(one[column]))))].join("\n"));
        break;
      }
    }
  }
  return `${blocks.filter((block) => block.trim() !== "").join("\n\n")}\n`;
}

// ------------------------------------------------------------------- variables

const VARIABLE = /\{\{\s*([a-z][a-z0-9_]*(?:\.[a-z][a-z0-9_]*)?)\s*\}\}/g;

/** Every variable a text reads, in order of first use. */
export function variablesIn(body: string): string[] {
  return [...new Set([...body.matchAll(VARIABLE)].map((match) => match[1]!))];
}

/** Variables filled in one pass with neutralised values; the ones with no value are listed and left as they are. */
export function fillVariables(body: string, values: Readonly<Record<string, string>>): { body: string; missing: string[] } {
  const missing = new Set<string>();
  const filled = body.replace(VARIABLE, (whole, name: string, at: number) => {
    const value = values[name];
    if (value === undefined || value.trim() === "") {
      missing.add(name);
      return whole;
    }
    // After an odd run of backslashes the value's first character would pair with the last one, so a value that
    // starts with an escape (`\<`) would show its backslash and leave the `<` live; one more backslash closes the run.
    const run = /\\*$/.exec(body.slice(0, at))![0].length;
    return `${run % 2 === 1 ? "\\" : ""}${neutralise(value)}`;
  });
  return { body: filled, missing: [...missing] };
}
