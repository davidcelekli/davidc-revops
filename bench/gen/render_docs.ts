/**
 * render_docs.ts: write PDF and DOCX files for the bench from a job list on stdin (lane B2).
 *
 *   node bench/gen/render_docs.ts < jobs.json
 *
 * Layout is decided in Python (bench/gen/export_docs.py); this script only turns the laid-out model into bytes
 * with the pack's own writers (skills/revops-contract-extract/scripts/lib/pdf_writer.ts, zip_writer.ts via
 * fixtures.ts wPara/wIns/wDel; the .docx package is built here
 * with the world's own names in its header), so the bench documents are built the same way as the skill's own
 * samples. Deterministic: the writers use no dates or random IDs; every author and date comes from the job.
 *
 * Jobs (JSON array):
 *   {"kind": "pdf",  "out": path, "spec": PdfSpec, "truncate": 0.3?}
 *   {"kind": "docx", "out": path, "blocks": DocxBlock[], "truncate": 0.3?}
 *   {"kind": "firecrawl_sample", "out": path}   (the skill's own Firecrawl sample, for shape tests)
 *   {"kind": "cpq_sign", "catalogue", "rules", "quote", "work": dir, "out": signed dir, "signers": [{role, name,
 *    email, now}]}: price -> document -> sign with the revops-cpq pipeline (skills/revops-cpq/scripts/lib/
 *    pipeline.ts); a quote that is not ready is priced but not signed (result status says why).
 * Prints {"written": [paths], "results": [one per job]} on stdout.
 */
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname } from "node:path";
import type { PdfSpec } from "../../skills/revops-contract-extract/scripts/lib/pdf_writer.ts";
import { writePdf } from "../../skills/revops-contract-extract/scripts/lib/pdf_writer.ts";
import { firecrawlResponse, wDel, wIns, wPara } from "../../skills/revops-contract-extract/scripts/lib/fixtures.ts";
import { writeZip } from "../../skills/revops-contract-extract/scripts/lib/zip_writer.ts";

interface Segment {
  text: string;
  redline: "none" | "inserted" | "deleted";
  id?: number;
  author?: string;
  date?: string;
}

type DocxBlock =
  | { type: "heading"; level: 1 | 2; text: string }
  | { type: "para"; segments: Segment[]; deleted_mark?: { id: number; author: string; date: string } }
  | { type: "table"; rows: string[][] }
  | { type: "page_break" };

type Job =
  | { kind: "pdf"; out: string; spec: PdfSpec; truncate?: number }
  | { kind: "docx"; out: string; blocks: DocxBlock[]; header: string; truncate?: number }
  | { kind: "firecrawl_sample"; out: string }
  | { kind: "cpq_sign"; out: string; catalogue: string; rules: string; quote: string; work: string; signers: { role: string; name: string; email: string; now: string }[] };

const xmlEscape = (t: string): string => t.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
const xmlAttr = (t: string): string => xmlEscape(t).replace(/"/g, "&quot;");
const run = (t: string): string => `<w:r><w:rPr><w:sz w:val="22"/></w:rPr><w:t xml:space="preserve">${xmlEscape(t)}</w:t></w:r>`;
const cell = (t: string): string => `<w:tc><w:tcPr><w:tcW w:w="2000" w:type="dxa"/></w:tcPr>${wPara(t === "" ? "" : run(t))}</w:tc>`;

function segmentXml(s: Segment): string {
  if (s.redline === "inserted") return wIns(s.id ?? 0, s.text, xmlAttr(s.author ?? ""), s.date);
  if (s.redline === "deleted") return wDel(s.id ?? 0, s.text, xmlAttr(s.author ?? ""), s.date);
  return run(s.text);
}

function docxBody(blocks: DocxBlock[]): string {
  const out: string[] = [];
  for (const b of blocks) {
    if (b.type === "heading") out.push(wPara(run(b.text), b.level === 1 ? "Heading1" : "Kop2"));
    else if (b.type === "para") {
      const inner = b.segments.map(segmentXml).join("");
      if (b.deleted_mark !== undefined) {
        const m = b.deleted_mark;
        out.push(`<w:p><w:pPr><w:rPr><w:del w:id="${m.id}" w:author="${xmlAttr(m.author)}" w:date="${m.date}"/></w:rPr></w:pPr>${inner}</w:p>`);
      } else out.push(wPara(inner));
    } else if (b.type === "table") {
      out.push(`<w:tbl><w:tblPr/><w:tblGrid/>${b.rows.map((r) => `<w:tr>${r.map(cell).join("")}</w:tr>`).join("")}</w:tbl>`);
    } else out.push(`<w:p><w:r><w:br w:type="page"/></w:r></w:p>`);
  }
  return out.join("");
}

const W_NS = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"';

/**
 * The .docx package, laid out as the skill's fixtures.ts docxPackage (same parts, methods and data descriptor) but with
 * the running header text from the job: the world's own names, never the fixture's vendor.
 */
function docxPackage(body: string, header: string): Uint8Array {
  const doc = `<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<w:document ${W_NS}><w:body>${body}<w:sectPr><w:headerReference w:type="default" r:id="rId8"/></w:sectPr></w:body></w:document>`;
  const styles = `<?xml version="1.0" encoding="UTF-8"?><w:styles ${W_NS}><w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/></w:style><w:style w:type="paragraph" w:styleId="Kop2"><w:name w:val="heading 2"/></w:style></w:styles>`;
  return writeZip([
    { name: "[Content_Types].xml", data: '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>', method: 0 },
    { name: "_rels/.rels", data: '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"/>' },
    { name: "word/document.xml", data: doc, descriptor: true },
    { name: "word/styles.xml", data: styles, method: 0 },
    { name: "word/header1.xml", data: `<w:hdr ${W_NS}>${wPara(run(header))}</w:hdr>` },
    { name: "word/footer1.xml", data: `<w:ftr ${W_NS}>${wPara(run("Page 1"))}</w:ftr>` },
  ]);
}

/** Cut a file to a share of its bytes; a PDF also gets a bad startxref, as the skill's hostile_truncated sample. */
function truncate(bytes: Uint8Array, share: number, pdf: boolean): Uint8Array {
  const cut = bytes.slice(0, Math.floor(bytes.length * share));
  if (!pdf) return cut;
  const tail = Uint8Array.from("\nstartxref\n999999\n%%EOF\n", (c) => c.charCodeAt(0));
  const out = new Uint8Array(cut.length + tail.length);
  out.set(cut);
  out.set(tail, cut.length);
  return out;
}

async function cpqSign(job: Extract<Job, { kind: "cpq_sign" }>): Promise<Record<string, unknown>> {
  const cpq = await import("../../skills/revops-cpq/scripts/lib/pipeline.ts");
  const priced = cpq.price({ catalogue: job.catalogue, rules: job.rules, quote: job.quote, out: `${job.work}/quote` });
  if (priced["status"] !== "ready") return { status: priced["status"], signed: false };
  cpq.makeDocument({ quote: `${job.work}/quote/priced_quote.json`, out: `${job.work}/document` });
  let signing: unknown = "not signed";
  for (const s of job.signers) {
    signing = cpq.sign({ document: `${job.work}/document`, role: s.role, name: s.name, email: s.email, now: s.now, out: job.out })["status"];
  }
  return { status: priced["status"], signed: true, signing_status: signing };
}

function build(job: Exclude<Job, { kind: "cpq_sign" }>): Uint8Array {
  if (job.kind === "pdf") {
    const bytes = writePdf(job.spec);
    return job.truncate === undefined ? bytes : truncate(bytes, job.truncate, true);
  }
  if (job.kind === "docx") {
    const bytes = docxPackage(docxBody(job.blocks), job.header);
    return job.truncate === undefined ? bytes : truncate(bytes, job.truncate, false);
  }
  return new TextEncoder().encode(firecrawlResponse());
}

const jobs = JSON.parse(readFileSync(0, "utf8")) as Job[];
const written: string[] = [];
const results: Record<string, unknown>[] = [];
for (const job of jobs) {
  if (job.kind === "cpq_sign") {
    try {
      results.push(await cpqSign(job));
    } catch (thrown) {
      results.push({ status: "error", signed: false, error: (thrown as Error).message });
    }
  } else {
    mkdirSync(dirname(job.out), { recursive: true });
    writeFileSync(job.out, build(job));
    results.push({ status: "written" });
  }
  written.push(job.out);
}
process.stdout.write(`${JSON.stringify({ written, results })}\n`);
