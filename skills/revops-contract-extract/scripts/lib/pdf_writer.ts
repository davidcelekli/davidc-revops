/**
 * A minimal PDF writer for test fixtures and sample inputs. Deterministic: no dates, no random IDs.
 * Built-in fonts only (Helvetica, Helvetica-Bold); ASCII text; optional gray image, outline and an
 * encryption dictionary that no password opens (to exercise the "encrypted" path).
 */

export interface TextRun {
  x: number;
  y: number;
  text: string;
  size?: number;
  bold?: boolean;
}

export interface PageSpec {
  runs: TextRun[];
  /** Draw a gray image covering the page body: a stand-in for a scanned page. */
  image?: boolean;
  width?: number;
  height?: number;
}

export interface OutlineSpec {
  title: string;
  /** 1-based page number. */
  page: number;
  children?: OutlineSpec[];
}

export interface PdfSpec {
  pages: PageSpec[];
  outline?: OutlineSpec[];
  title?: string;
  /** Add an /Encrypt dictionary whose password check always fails. */
  encrypted?: boolean;
}

function escapePdfString(text: string): string {
  let out = "";
  for (const ch of text) {
    const code = ch.charCodeAt(0);
    if (ch === "(" || ch === ")" || ch === "\\") out += `\\${ch}`;
    else if (code < 32 || code > 126) out += "?";
    else out += ch;
  }
  return out;
}

function fmt(n: number): string {
  return Number.isInteger(n) ? String(n) : n.toFixed(2);
}

export function writePdf(spec: PdfSpec): Uint8Array {
  const objects: string[] = [];
  const reserve = (): number => {
    objects.push("");
    return objects.length;
  };
  const set = (id: number, body: string): void => {
    objects[id - 1] = body;
  };

  const catalogId = reserve();
  const pagesId = reserve();
  const fontRegular = reserve();
  const fontBold = reserve();
  set(fontRegular, "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>");
  set(fontBold, "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>");

  let imageId = 0;
  if (spec.pages.some((p) => p.image === true)) {
    imageId = reserve();
    const side = 16;
    let hex = "";
    for (let i = 0; i < side * side; i += 1) hex += ((i * 37) % 200 + 40).toString(16).padStart(2, "0");
    hex += ">";
    set(
      imageId,
      `<< /Type /XObject /Subtype /Image /Width ${side} /Height ${side} /ColorSpace /DeviceGray /BitsPerComponent 8 /Filter /ASCIIHexDecode /Length ${hex.length} >>\nstream\n${hex}\nendstream`,
    );
  }

  const pageIds: number[] = [];
  for (const page of spec.pages) {
    const width = page.width ?? 612;
    const height = page.height ?? 792;
    const pageId = reserve();
    const contentId = reserve();
    pageIds.push(pageId);
    let content = "";
    if (page.image === true) content += `q ${width - 100} 0 0 ${height - 100} 50 50 cm /Im1 Do Q\n`;
    for (const run of page.runs) {
      const font = run.bold === true ? "F2" : "F1";
      content += `BT /${font} ${fmt(run.size ?? 10)} Tf 1 0 0 1 ${fmt(run.x)} ${fmt(run.y)} Tm (${escapePdfString(run.text)}) Tj ET\n`;
    }
    const xobject = page.image === true ? ` /XObject << /Im1 ${imageId} 0 R >>` : "";
    set(
      pageId,
      `<< /Type /Page /Parent ${pagesId} 0 R /MediaBox [0 0 ${width} ${height}] /Resources << /Font << /F1 ${fontRegular} 0 R /F2 ${fontBold} 0 R >>${xobject} >> /Contents ${contentId} 0 R >>`,
    );
    set(contentId, `<< /Length ${content.length} >>\nstream\n${content}endstream`);
  }
  set(pagesId, `<< /Type /Pages /Kids [${pageIds.map((id) => `${id} 0 R`).join(" ")}] /Count ${pageIds.length} >>`);

  let outlinesRef = "";
  if (spec.outline !== undefined && spec.outline.length > 0) {
    const outlinesId = reserve();
    const build = (items: OutlineSpec[], parentId: number): { first: number; last: number; count: number } => {
      const ids = items.map(() => reserve());
      let count = 0;
      items.forEach((item, index) => {
        const id = ids[index] ?? 0;
        const pageRef = pageIds[item.page - 1] ?? pageIds[0] ?? 0;
        let extra = "";
        if (item.children !== undefined && item.children.length > 0) {
          const sub = build(item.children, id);
          extra = ` /First ${sub.first} 0 R /Last ${sub.last} 0 R /Count ${sub.count}`;
          count += sub.count;
        }
        const prev = index > 0 ? ` /Prev ${ids[index - 1]} 0 R` : "";
        const next = index < ids.length - 1 ? ` /Next ${ids[index + 1]} 0 R` : "";
        set(id, `<< /Title (${escapePdfString(item.title)}) /Parent ${parentId} 0 R /Dest [${pageRef} 0 R /XYZ 0 792 0]${prev}${next}${extra} >>`);
        count += 1;
      });
      return { first: ids[0] ?? 0, last: ids[ids.length - 1] ?? 0, count };
    };
    const top = build(spec.outline, outlinesId);
    set(outlinesId, `<< /Type /Outlines /First ${top.first} 0 R /Last ${top.last} 0 R /Count ${top.count} >>`);
    outlinesRef = ` /Outlines ${outlinesId} 0 R /PageMode /UseOutlines`;
  }
  set(catalogId, `<< /Type /Catalog /Pages ${pagesId} 0 R${outlinesRef} >>`);

  let infoRef = "";
  if (spec.title !== undefined) {
    const infoId = reserve();
    set(infoId, `<< /Title (${escapePdfString(spec.title)}) /Producer (revops-contract-extract fixture writer) >>`);
    infoRef = ` /Info ${infoId} 0 R`;
  }

  let encryptRef = "";
  if (spec.encrypted === true) {
    const encryptId = reserve();
    const filler = "A1B2C3D4E5F60718293A4B5C6D7E8F90A1B2C3D4E5F60718293A4B5C6D7E8F90";
    set(encryptId, `<< /Filter /Standard /V 1 /R 2 /Length 40 /P -44 /O <${filler}> /U <${filler}> >>`);
    encryptRef = ` /Encrypt ${encryptId} 0 R /ID [<00112233445566778899AABBCCDDEEFF> <00112233445566778899AABBCCDDEEFF>]`;
  }

  let out = "%PDF-1.4\n%\xE2\xE3\xCF\xD3\n";
  const offsets: number[] = [];
  objects.forEach((body, index) => {
    offsets.push(out.length);
    out += `${index + 1} 0 obj\n${body}\nendobj\n`;
  });
  const xref = out.length;
  out += `xref\n0 ${objects.length + 1}\n0000000000 65535 f \n`;
  for (const offset of offsets) out += `${String(offset).padStart(10, "0")} 00000 n \n`;
  out += `trailer\n<< /Size ${objects.length + 1} /Root ${catalogId} 0 R${infoRef}${encryptRef} >>\nstartxref\n${xref}\n%%EOF\n`;
  return Uint8Array.from(out, (ch) => ch.charCodeAt(0) & 0xff);
}
