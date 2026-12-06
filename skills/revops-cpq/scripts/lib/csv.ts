/** A CSV reader (RFC 4180: quoted fields, doubled quotes, newlines inside quotes, CRLF or LF, a leading BOM). */

export function parseCsv(input: string): string[][] {
  const text = input.replace(/^﻿/, "");
  const rows: string[][] = [];
  let row: string[] = [];
  let field = "";
  let quoted = false;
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
      } else field += char;
      at += 1;
      continue;
    }
    if (char === '"' && field === "") quoted = true;
    else if (char === ",") {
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
  return { header, rows: body.map((cells) => Object.fromEntries(header.map((name, index) => [name, (cells[index] ?? "").trim()]))) };
}
