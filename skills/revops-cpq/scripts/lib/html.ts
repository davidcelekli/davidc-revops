import type { Block, Inline } from "./markdown.ts";
import { isTotalRow, parseDocument } from "./markdown.ts";

/**
 * The document as one HTML page: one stylesheet, a white page whatever the reader's theme, print-ready on A4. Every
 * piece of text is escaped; there is no script and no outside resource.
 */

export const DOCUMENT_CSS = `:root{color-scheme:light}
*{box-sizing:border-box}
html{background:#fff}
body{margin:0;background:#fff;color:#17171c;font:14px/1.5 Helvetica,Arial,sans-serif}
main{max-width:794px;margin:0 auto;padding:56px}
.letterhead{display:flex;justify-content:space-between;gap:24px;border-bottom:2px solid #4338ca;padding-bottom:12px;margin-bottom:24px}
.letterhead .name{font-weight:700;font-size:16px}
.letterhead .line{color:#5d6070}
.letterhead .reference{text-align:right;color:#5d6070}
h1{text-align:center;font-size:24px;margin:24px 0}
h2{font-size:16px;margin:28px 0 10px;padding-bottom:4px;border-bottom:1px solid #4338ca}
p{margin:0 0 10px}
table{width:100%;border-collapse:collapse;margin:8px 0 16px;font-size:12px}
th,td{border:1px solid #c0c0cc;padding:5px 7px;vertical-align:top;text-align:left}
td{overflow-wrap:break-word}
td.num,th.num,.details td.label{white-space:nowrap}
td.num,th.num{text-align:right}
.details td.label{background:#eef0fb;font-weight:700}
.details td:not(.label){width:30%}
.pricing th{background:#4338ca;color:#fff;border-color:#4338ca}
.pricing tbody tr:nth-child(even) td{background:#f7f8fc}
.pricing tr.total td{border:none;background:#fff}
.pricing tr.total td.amount,.pricing tr.total td.label{border:1px solid #c0c0cc;text-align:right;white-space:nowrap}
.pricing tr.net td.amount,.pricing tr.net td.label{background:#eef0fb;font-weight:700}
.signatures td{height:30px}
.signatures td:nth-child(odd){color:#5d6070;width:16%}
.field{display:inline-block;min-width:180px;border-bottom:1px solid #17171c;color:#5d6070;font-size:11px}
.signed{font-style:italic;font-size:15px}
.page-break{border:none;border-top:1px dashed #c0c0cc;margin:28px 0}
.banner{border:1px solid #c0c0cc;background:#f7f8fc;padding:8px 12px;margin-bottom:16px;font-size:12px;color:#5d6070}
@page{size:A4;margin:16mm}
@media print{main{padding:0;max-width:none}.page-break{break-after:page;border:none;margin:0}h2{break-after:avoid}tr{break-inside:avoid}}
`;

export const escapeHtml = (value: string): string =>
  value.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&#39;");

export type FieldFill = (field: "signature" | "date", role: string) => string | null;

function inline(items: readonly Inline[], fill: FieldFill): string {
  return items.map((one) => {
    if (one.kind === "field") {
      const value = fill(one.field, one.role);
      return value === null ? `<span class="field">${escapeHtml(one.field === "signature" ? `signature (${one.role})` : `date (${one.role})`)}</span>` : `<span class="${one.field === "signature" ? "signed" : ""}">${escapeHtml(value)}</span>`;
    }
    return one.bold ? `<strong>${escapeHtml(one.text)}</strong>` : escapeHtml(one.text);
  }).join("");
}

function table(block: Extract<Block, { type: "table" }>, fill: FieldFill): string {
  const cls = block.block ?? "plain";
  const num = (index: number) => block.aligns[index] === "right";
  const out = [`<table class="${cls}">`];
  if (block.header !== null) out.push(`<thead><tr>${block.header.map((cell, index) => `<th${num(index) ? ' class="num"' : ""}>${inline(cell, fill)}</th>`).join("")}</tr></thead>`);
  out.push("<tbody>");
  for (const row of block.rows) {
    const total = block.block === "pricing" && isTotalRow(row);
    const net = total && (row.at(-1) ?? []).some((one) => one.kind === "text" && one.bold);
    if (total) {
      out.push(`<tr class="total${net ? " net" : ""}">${row.map((cell, index) => `<td class="${index === row.length - 1 ? "amount num" : index === row.length - 2 ? "label" : ""}">${inline(cell, fill)}</td>`).join("")}</tr>`);
      continue;
    }
    out.push(`<tr>${row.map((cell, index) => {
      const cls2 = block.block === "details" && index % 2 === 0 ? "label" : num(index) ? "num" : "";
      return `<td${cls2 === "" ? "" : ` class="${cls2}"`}>${inline(cell, fill)}</td>`;
    }).join("")}</tr>`);
  }
  out.push("</tbody></table>");
  return out.join("");
}

/** The page for a compiled document. `banner` (plain text) sits above it, as for a draft. */
export function renderHtml(markdown: string, title: string, fill: FieldFill = () => null, banner: string | null = null): string {
  const body: string[] = [];
  for (const block of parseDocument(markdown)) {
    switch (block.type) {
      case "header":
        body.push(`<header class="letterhead"><div><div class="name">${inline(block.name, fill)}</div>${block.lines.map((line) => `<div class="line">${inline(line, fill)}</div>`).join("")}</div>${block.reference === null ? "" : `<div class="reference">${inline(block.reference, fill)}</div>`}</header>`);
        break;
      case "heading":
        body.push(`<h${block.level}>${inline(block.text, fill)}</h${block.level}>`);
        break;
      case "paragraph":
        body.push(`<p>${inline(block.text, fill)}</p>`);
        break;
      case "table":
        body.push(table(block, fill));
        break;
      case "page_break":
        body.push('<hr class="page-break">');
        break;
    }
  }
  return `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>${escapeHtml(title)}</title>
<style>${DOCUMENT_CSS}</style>
</head>
<body>
<main>
${banner === null ? "" : `<div class="banner">${escapeHtml(banner)}</div>\n`}${body.join("\n")}
</main>
</body>
</html>
`;
}
