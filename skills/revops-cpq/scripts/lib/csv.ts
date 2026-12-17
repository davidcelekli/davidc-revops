import { InputError } from "./check.ts";

/**
 * A CSV reader (RFC 4180: quoted fields, doubled quotes, newlines inside quotes, CRLF or LF, a leading BOM). A quote
 * that never closes, or that closes in the middle of a cell, has swallowed the rows after it: that is refused.
 */

export function parseCsv(input: string): string[][] {
  const text = input.replace(/^\ufeff/, "");
  const lineAt = (index: number) => text.slice(0, index).split("\n").length;
  const rows: string[][] = [];
  let row: string[] = [];
  let field = "";
  let quoted = false;
  let closed = false;
  let opened = 0;
  let at = 0;
  while (at < text.length) {
    const char = text[at]!;
    if (quoted) {
      if (char === '"') {
        if (text[at + 1] === '"') {
          field += '"';
          at += 2;
          continue;
        }
        quoted = false;
        closed = true;
      } else field += char;
      at += 1;
      continue;
    }
    if (closed && char !== "," && char !== "\n" && char !== "\r") {
      if (char !== " " && char !== "\t") throw new InputError(`line ${lineAt(opened)} of the CSV has a quote (") that opens a cell and closes in the middle of one, near "${text.slice(Math.max(0, at - 20), at + 10).replace(/\s+/g, " ")}"; double a quote that belongs to the text, or remove it`);
      at += 1;
      continue;
    }
    closed = false;
    if (char === '"' && field === "") {
      quoted = true;
      opened = at;
    } else if (char === ",") {
      row.push(field);
      field = "";
    } else if (char === "\n" || char === "\r") {
      row.push(field);
      rows.push(row);
      row = [];
      field = "";
      if (char === "\r" && text[at + 1] === "\n") at += 1;
    } else field += char;
    at += 1;
  }
  if (quoted) throw new InputError(`line ${lineAt(opened)} of the CSV has a quote (") that is never closed, so every row after it would be lost; close it or remove it`);
  if (field !== "" || row.length > 0) {
    row.push(field);
    rows.push(row);
  }
  return rows.filter((one) => one.some((cell) => cell.trim() !== ""));
}

/** Rows as objects keyed by the header, header names trimmed and lower-cased. */
export function csvObjects(input: string): { header: string[]; rows: Record<string, string>[] } {
  const [head, ...body] = parseCsv(input);
  const header = (head ?? []).map((name) => name.trim().toLowerCase());
  const twice = header.find((name, index) => name !== "" && header.indexOf(name) !== index);
  if (twice !== undefined) throw new InputError(`the column "${twice}" is in the CSV header twice, and only one can be read; remove one`);
  return { header, rows: body.map((cells) => Object.fromEntries(header.map((name, index) => [name, (cells[index] ?? "").trim()]))) };
}

/** One CSV cell: quoted when it holds a comma, a quote, a line break or edge spaces; quotes doubled. */
export function csvCell(value: string): string {
  return /[",\r\n]|^\s|\s$/.test(value) ? `"${value.replace(/"/g, '""')}"` : value;
}

/** Rows as CSV text, LF line ends, ending with a line break (what parseCsv reads back to the same cells). */
export const toCsv = (rows: readonly (readonly string[])[]): string => rows.map((row) => row.map(csvCell).join(",")).join("\n") + "\n";
