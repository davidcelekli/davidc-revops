"""revops-contract-extract inputs from a world's documents (lane B2).

export(world, out_dir, rng) writes under <out_dir>/doc-extract/, where out_dir is bench/data/<slug>/:

  documents/<doc_id>.<ext>        one rendered document per world document; ext pdf, docx, html, md, txt, or json
                                  for Firecrawl (the run name is the document id: lane C's run_skills.py doc_jobs)
  documents/<doc_id>.options.json {"date_order": "dmy"|"mdy"} for documents whose dates are written that way (the
                                  skill asks for --date-order when the convention is known)
  ground_truth/<document_id>.json the document's expected values (world document.expected), never next to inputs
  manifest.json                   [{id, file, format, file_name}] (file_name = the world's human file name)

Run per document (harness): node skills/revops-contract-extract/scripts/parse.ts --in <documents/file> --out <run>/<doc_id>/

Renderer conventions (doc_spec -> file), agreed here for lane A:
- Pages are explicit. A PDF page that overflows raises; nothing moves to another page, so ground-truth pages hold.
  HTML, Markdown and TXT are one page for the extractor (text_formats.ts): their ground-truth page is 1.
  Firecrawl JSON has one `pages[]` entry per doc_spec page (pageNumber = page number).
- The first heading of the document is the title (PDF 18pt bold, DOCX Heading1, '#'); later headings are section
  headings (12pt bold, DOCX style 'Kop2' = "heading 2", '##').
- table.rows: list of rows (lists of cell strings); row 0 is the header. A table that is the last block of page N
  followed by a table as the first block of page N+1 is one table broken across the page (cross_page_table): the
  first part is drawn at the bottom of page N, the continuation (no header row) at the top of N+1; Markdown and
  TXT join the two parts.
- A page whose first heading is "Contents" / "Table of contents" is a printed TOC: later PDF pages get printed
  folio numbers (PDF page - contents page) and no running chrome; write TOC entries with those printed numbers.
  Other PDFs of 3+ pages get a running header "<title> - Confidential" and footer "Page n of N".
- Redlines (DOCX only): an 'inserted' block is a tracked insertion, a 'deleted' block a tracked deletion (with its
  paragraph mark). A 'deleted' block followed directly by an 'inserted' block becomes one paragraph whose common
  words stay plain and whose differing middle is struck and inserted (the skill's value-only strike). In every
  other format deleted blocks are left out (a clean copy) and inserted text is plain.
- Hazards: pdf 'truncated' (30% of the bytes plus a bad startxref), 'encrypted' (an /Encrypt no password opens),
  'scanned_ocr' (image-only pages), 'two_column' (title full width, then the page's other blocks split in two
  columns, left read first); docx 'truncated' (30% of the zip). Other format/hazard pairs raise ValueError.
  What parse.ts does with them (smoke-tested): truncated pdf/docx exit 1 with "not a readable PDF/.docx" and no
  traceback; encrypted and scanned_ocr PDFs exit 0 with status not_assessed and no field (expected.exit 'ok').
- PDF text is ASCII (the pack writer prints '?' otherwise): currency symbols become codes (EUR, GBP, JPY, KRW),
  typographic quotes and dashes plain ones; any other non-ASCII character raises ValueError.

Shared helpers for the other B2 exporters live here too (write_json, write_csv, write_text, run_node_jobs).
Deterministic: no clock, sorted iteration, fixed PDF/ZIP metadata (from the pack writers).
"""
from __future__ import annotations

import csv
import html
import io
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RENDER_TS = Path(__file__).resolve().parent / "render_docs.ts"
SKILL = "doc-extract"

# ----------------------------------------------------------------------------------------------- shared helpers


def write_bytes(path: Path, data: bytes, written: list) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    written.append(path)
    return path


def write_text(path: Path, text: str, written: list) -> Path:
    return write_bytes(path, text.encode("utf-8"), written)


def dumps(obj) -> str:
    return json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def write_json(path: Path, obj, written: list) -> Path:
    return write_text(path, dumps(obj), written)


def csv_text(header: list, rows: list) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(header)
    for r in rows:
        w.writerow(["" if v is None else v for v in r])
    return buf.getvalue()


def write_csv(path: Path, header: list, rows: list, written: list) -> Path:
    return write_text(path, csv_text(header, rows), written)


def fmt_num(v) -> str:
    """24000.0 -> '24000', 0.002 -> '0.002', None -> ''."""
    if v is None:
        return ""
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


def fresh_dir(path: Path) -> Path:
    """Empty <path> (an exporter's own skill folder) so a re-export leaves no stale file."""
    if path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True)
    return path


def run_node_jobs(jobs: list) -> list:
    """Run render_docs.ts jobs (PDF/DOCX/cpq signing) in one Node process; returns one result per job."""
    if not jobs:
        return []
    proc = subprocess.run(["node", str(RENDER_TS)], input=json.dumps(jobs).encode("utf-8"),
                          capture_output=True, cwd=str(REPO), timeout=300)
    if proc.returncode != 0:
        raise RuntimeError(f"render_docs.ts failed ({proc.returncode}): {proc.stderr.decode('utf-8', 'replace')[-2000:]}")
    return json.loads(proc.stdout.decode("utf-8"))["results"]


# ----------------------------------------------------------------------------------------------- doc_spec model

PDF_W, PDF_H, LEFT, TOP, BOTTOM, LH = 612, 792, 72, 740, 60, 14
WRAP_FULL, WRAP_COL = 92, 44
CHAR_W = 5.2  # mean Helvetica 10pt advance used to keep table cells inside their column
COLS = {1: [72], 2: [72, 330], 3: [72, 300, 450], 4: [72, 270, 350, 450], 5: [72, 250, 320, 400, 480]}
ASCII_MAP = {"€": "EUR ", "£": "GBP ", "¥": "JPY ", "₩": "KRW ", "’": "'", "‘": "'",
             "“": '"', "”": '"', "–": "-", "—": "-", " ": " "}
TOC_RE = re.compile(r"^(table of )?contents$", re.I)


def pdf_text(text: str, where: str) -> str:
    out = []
    for ch in text:
        if ch in ASCII_MAP:
            out.append(ASCII_MAP[ch])
        elif ord(ch) < 32 or ord(ch) > 126:
            raise ValueError(f"{where}: character U+{ord(ch):04X} can't be drawn by the pack PDF writer (ASCII only)")
        else:
            out.append(ch)
    return re.sub(r"(EUR|GBP|JPY|KRW) (?=\s)", r"\1", "".join(out))


def wrap(text: str, width: int) -> list:
    words, lines, cur = text.split(), [], ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > width:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}" if cur else w
    if cur:
        lines.append(cur)
    return lines or [""]


def _is_title(doc: dict, page_index: int, block_index: int) -> bool:
    for pi, page in enumerate(doc["pages"]):
        for bi, b in enumerate(page["blocks"]):
            if b["kind"] == "heading":
                return (pi, bi) == (page_index, block_index)
    return False


def _contents_page(doc: dict):
    for pi, page in enumerate(doc["pages"]):
        heads = [b for b in page["blocks"] if b["kind"] == "heading"]
        if heads and TOC_RE.match(heads[0]["text"].strip()):
            return pi
    return None


def _continues(doc: dict, pi: int) -> bool:
    """True when page pi's first block continues a table from page pi-1."""
    if pi == 0:
        return False
    prev, cur = doc["pages"][pi - 1]["blocks"], doc["pages"][pi]["blocks"]
    return bool(prev and cur and prev[-1]["kind"] == "table" and cur[0]["kind"] == "table")


def _breaks(doc: dict, pi: int) -> bool:
    return pi + 1 < len(doc["pages"]) and _continues(doc, pi + 1)


def _visible(block: dict, fmt: str) -> bool:
    return block["kind"] != "page_break_hint" and not (block["redline"] == "deleted" and fmt != "docx")


# ----------------------------------------------------------------------------------------------- PDF layout


def pdf_spec(doc: dict) -> dict:
    """PdfSpec for pdf_writer.ts: runs at fixed positions, one PDF page per doc_spec page."""
    hazard, n = doc["hazard"], len(doc["pages"])
    if hazard == "scanned_ocr":
        return {"pages": [{"runs": [], "image": True} for _ in doc["pages"]], "title": pdf_text(doc["title"], doc["id"])}
    toc = _contents_page(doc)
    pages = []
    for pi, page in enumerate(doc["pages"]):
        where = f"{doc['id']} page {page['number']}"
        runs = []
        if toc is not None:
            if pi > toc:
                runs.append({"x": 300, "y": 30, "text": str(pi - toc), "size": 8})
        elif n >= 3:
            runs.append({"x": 72, "y": 760, "text": pdf_text(f"{doc['title']} - Confidential", where), "size": 8})
            runs.append({"x": 280, "y": 30, "text": f"Page {pi + 1} of {n}", "size": 8})
        blocks = [(bi, b) for bi, b in enumerate(page["blocks"]) if _visible(b, "pdf")]
        if hazard == "two_column":
            runs += _two_column(doc, pi, blocks, where)
        else:
            y = TOP
            for k, (bi, b) in enumerate(blocks):
                last = k == len(blocks) - 1
                if b["kind"] == "table" and last and _breaks(doc, pi):
                    rows = b["rows"] or []
                    y = min(y, BOTTOM + 30 + LH * (len(rows) - 1))
                y = _draw_block(runs, doc, pi, bi, b, y, LEFT, WRAP_FULL, where,
                                continuation=(k == 0 and b["kind"] == "table" and _continues(doc, pi)))
        pages.append({"runs": runs})
    return {"pages": pages, "title": pdf_text(doc["title"], doc["id"])}


def _draw_block(runs, doc, pi, bi, b, y, x, width, where, continuation=False):
    kind = b["kind"]
    if kind == "heading":
        title = _is_title(doc, pi, bi)
        if y < TOP:
            y -= 10
        runs.append({"x": x, "y": y, "text": pdf_text(b["text"], where), "size": 18 if title else 12, "bold": True})
        y -= 24
    elif kind == "table":
        rows = b["rows"] or []
        cols = COLS.get(max((len(r) for r in rows), default=1))
        if cols is None:
            raise ValueError(f"{where}: tables up to 5 columns")
        for ri, row in enumerate(rows):
            for ci, cell in enumerate(row):
                room = (cols[ci + 1] if ci + 1 < len(cols) else PDF_W - 40) - cols[ci] - 6
                if len(str(cell)) * CHAR_W > room:
                    raise ValueError(f"{where}: table cell {str(cell)[:30]!r} is wider than its column "
                                     f"(max {int(room // CHAR_W)} characters)")
                if str(cell) != "":
                    runs.append({"x": cols[ci], "y": y, "text": pdf_text(str(cell), where), "size": 10,
                                 "bold": ri == 0 and not continuation})
            y -= LH
        y -= 10
    else:
        for line in wrap(pdf_text(b["text"], where), width):
            runs.append({"x": x, "y": y, "text": line, "size": 10})
            y -= LH
        if kind == "signature":
            y -= 6
    if y < BOTTOM:
        raise ValueError(f"{where}: text runs past the bottom of the page; shorten the page in the doc_spec")
    return y


def _two_column(doc, pi, blocks, where):
    runs, y = [], TOP
    rest = list(blocks)
    if rest and rest[0][1]["kind"] == "heading":
        bi, b = rest.pop(0)
        y = _draw_block(runs, doc, pi, bi, b, y, LEFT, WRAP_FULL, where)
    half = (len(rest) + 1) // 2
    for col, part in ((LEFT, rest[:half]), (330, rest[half:])):
        yc = y
        for bi, b in part:
            if b["kind"] == "table":
                raise ValueError(f"{where}: no tables in a two_column page")
            if b["kind"] == "heading":
                runs.append({"x": col, "y": yc, "text": pdf_text(b["text"], where), "size": 11, "bold": True})
                yc -= 18
            else:
                yc = _draw_block(runs, doc, pi, bi, b, yc, col, WRAP_COL, where)
    return runs


# ----------------------------------------------------------------------------------------------- DOCX model


def _common(a: list, b: list):
    p = 0
    while p < min(len(a), len(b)) and a[p] == b[p]:
        p += 1
    s = 0
    while s < min(len(a), len(b)) - p and a[-1 - s] == b[-1 - s]:
        s += 1
    return p, s


def docx_blocks(world: dict, doc: dict) -> list:
    owner, buyer = _redline_authors(world, doc)
    day = _redline_day(world, doc)
    ins = {"author": owner, "date": f"{day}T10:00:00Z"}
    dele = {"author": buyer, "date": f"{day}T09:30:00Z"}
    out, rid = [], [0]

    def nid():
        rid[0] += 1
        return rid[0]

    for pi, page in enumerate(doc["pages"]):
        if pi > 0:
            out.append({"type": "page_break"})
        blocks = [(bi, b) for bi, b in enumerate(page["blocks"]) if _visible(b, "docx")]
        k = 0
        while k < len(blocks):
            bi, b = blocks[k]
            kind, red = b["kind"], b["redline"]
            if kind == "heading":
                out.append({"type": "heading", "level": 1 if _is_title(doc, pi, bi) else 2, "text": b["text"]})
            elif kind == "table":
                out.append({"type": "table", "rows": [[str(c) for c in r] for r in (b["rows"] or [])]})
            elif red == "deleted" and k + 1 < len(blocks) and blocks[k + 1][1]["redline"] == "inserted" \
                    and blocks[k + 1][1]["kind"] not in ("heading", "table"):
                old, new = b["text"].split(" "), blocks[k + 1][1]["text"].split(" ")
                p, s = _common(old, new)
                segs = []
                if p:
                    segs.append({"text": " ".join(old[:p]) + " ", "redline": "none"})
                segs.append({"text": " ".join(old[p:len(old) - s]), "redline": "deleted", "id": nid(), **dele})
                segs.append({"text": " ".join(new[p:len(new) - s]), "redline": "inserted", "id": nid(), **ins})
                if s:
                    segs.append({"text": " " + " ".join(old[len(old) - s:]), "redline": "none"})
                out.append({"type": "para", "segments": [x for x in segs if x["text"].strip() or x["redline"] == "none"]})
                k += 1
            elif red == "deleted":
                mark = {"id": nid(), **dele}
                out.append({"type": "para", "deleted_mark": mark,
                            "segments": [{"text": b["text"], "redline": "deleted", "id": nid(), **dele}]})
            elif red == "inserted":
                out.append({"type": "para", "segments": [{"text": b["text"], "redline": "inserted", "id": nid(), **ins}]})
            else:
                out.append({"type": "para", "segments": [{"text": b["text"], "redline": "none"}]})
            k += 1
    return out


def docx_header(world: dict, doc: dict) -> str:
    """Running header of a .docx (not read by the extractor): the vendor's and customer's own world names."""
    acc = next((a["name"] for a in world.get("accounts", []) if a["id"] == doc.get("account_id")), None)
    names = [world["company"]["name"]] + ([acc] if acc else [])
    return " / ".join(names) + " - Confidential"


def _redline_authors(world: dict, doc: dict):
    contract = next((c for c in world.get("contracts", []) if c["id"] == doc.get("contract_id")), None)
    emp = {e["id"]: e["name"] for e in world.get("employees", [])}
    owner = emp.get((contract or {}).get("owner_id")) or emp.get(sorted(emp)[0]) if emp else "Deal Desk"
    contacts = sorted((c for c in world.get("contacts", []) if c["account_id"] == doc["account_id"]), key=lambda c: c["id"])
    buyer = f"{contacts[0]['first_name']} {contacts[0]['last_name']}" if contacts else "Customer Legal"
    return owner, buyer


def _redline_day(world: dict, doc: dict) -> str:
    od = ((doc.get("expected") or {}).get("fields") or {}).get("order_date") or {}
    v = od.get("value")
    return v if isinstance(v, str) and re.match(r"^\d{4}-\d{2}-\d{2}$", v) else world["company"]["as_of"]


# ----------------------------------------------------------------------------------------------- text formats


def _merged_blocks(doc: dict, fmt: str) -> list:
    """All visible blocks in order, a table continued over a page break joined into one."""
    out = []
    for pi, page in enumerate(doc["pages"]):
        for k, (bi, b) in enumerate([(bi, b) for bi, b in enumerate(page["blocks"]) if _visible(b, fmt)]):
            if k == 0 and b["kind"] == "table" and _continues(doc, pi) and out and out[-1][2]["kind"] == "table":
                prev = out[-1][2]
                out[-1] = (out[-1][0], out[-1][1], {**prev, "rows": list(prev["rows"] or []) + list(b["rows"] or [])})
            else:
                out.append((pi, bi, b))
    return out


def _md_cell(c) -> str:
    return str(c).replace("|", "\\|")


def markdown_of(doc: dict, blocks: list) -> str:
    parts = []
    for pi, bi, b in blocks:
        if b["kind"] == "heading":
            parts.append(("# " if _is_title(doc, pi, bi) else "## ") + b["text"])
        elif b["kind"] == "table":
            rows = b["rows"] or []
            if not rows:
                continue
            width = max(len(r) for r in rows)
            lines = ["| " + " | ".join(_md_cell(c) for c in list(r) + [""] * (width - len(r))) + " |" for r in rows]
            lines.insert(1, "|" + "---|" * width)
            parts.append("\n".join(lines))
        else:
            parts.append(b["text"])
    return "\n\n".join(parts) + "\n"


def html_of(doc: dict) -> str:
    e = html.escape
    body = []
    for pi, bi, b in _merged_blocks(doc, "html"):
        if b["kind"] == "heading":
            tag = "h1" if _is_title(doc, pi, bi) else "h2"
            body.append(f"<{tag}>{e(b['text'])}</{tag}>")
        elif b["kind"] == "table":
            rows = b["rows"] or []
            trs = []
            for ri, r in enumerate(rows):
                tag = "th" if ri == 0 else "td"
                trs.append("<tr>" + "".join(f"<{tag}>{e(str(c))}</{tag}>" for c in r) + "</tr>")
            body.append("<table>\n" + "\n".join(trs) + "\n</table>")
        else:
            body.append(f"<p>{e(b['text'])}</p>")
    return (f"<!doctype html>\n<html><head><meta charset=\"utf-8\"><title>{e(doc['title'])}</title></head>\n"
            f"<body><main>\n" + "\n".join(body) + "\n</main></body></html>\n")


def txt_of(doc: dict) -> str:
    parts = []
    for _pi, _bi, b in _merged_blocks(doc, "txt"):
        if b["kind"] == "table":
            parts.append("\n".join(" | ".join(str(c) for c in r) for r in (b["rows"] or [])))
        else:
            parts.append(b["text"])
    return "\n\n".join(parts) + "\n"


def firecrawl_of(doc: dict) -> str:
    """Shape of Firecrawl's parse response with per-page OCR text, as the skill's firecrawlResponse() sample."""
    pages = []
    for pi, page in enumerate(doc["pages"]):
        blocks = [(pi, bi, b) for bi, b in enumerate(page["blocks"]) if _visible(b, "firecrawl")]
        pages.append({"pageNumber": page["number"], "markdown": markdown_of(doc, blocks)})
    md = "\n".join(p["markdown"] for p in pages)
    resp = {"success": True, "data": {"markdown": md, "pages": pages,
                                      "metadata": {"title": doc["title"], "numPages": len(pages)}}}
    return json.dumps(resp, indent=2, ensure_ascii=False) + "\n"


# ----------------------------------------------------------------------------------------------- dispatch

SUPPORTED = {
    "pdf": {"none", "truncated", "encrypted", "scanned_ocr", "two_column", "cross_page_table"},
    "docx": {"none", "truncated", "cross_page_table"},
    "html": {"none", "cross_page_table"},
    "md": {"none", "cross_page_table"},
    "txt": {"none", "cross_page_table"},
    "firecrawl": {"none", "scanned_ocr", "cross_page_table"},
}


def render(world: dict, doc: dict, fmt: str, out: Path, written: list, jobs: list) -> None:
    """Write text formats now; queue PDF/DOCX jobs for one Node run. `written` gets every path."""
    hazard = doc["hazard"]
    if hazard not in SUPPORTED.get(fmt, set()):
        raise ValueError(f"{doc['id']}: hazard {hazard!r} is not supported for format {fmt!r}")
    if fmt == "pdf":
        spec = pdf_spec(doc)
        if hazard == "encrypted":
            spec["encrypted"] = True
        job = {"kind": "pdf", "out": str(out), "spec": spec}
        if hazard == "truncated":
            job["truncate"] = 0.3
        jobs.append(job)
        written.append(out)
    elif fmt == "docx":
        job = {"kind": "docx", "out": str(out), "blocks": docx_blocks(world, doc), "header": docx_header(world, doc)}
        if hazard == "truncated":
            job["truncate"] = 0.3
        jobs.append(job)
        written.append(out)
    elif fmt == "html":
        write_text(out, html_of(doc), written)
    elif fmt == "md":
        write_text(out, markdown_of(doc, _merged_blocks(doc, "md")), written)
    elif fmt == "txt":
        write_text(out, txt_of(doc), written)
    elif fmt == "firecrawl":
        write_text(out, firecrawl_of(doc), written)
    else:
        raise ValueError(f"{doc['id']}: unknown format {fmt!r}")


def ground_truth(doc: dict, file_rel: str) -> dict:
    return {"document_id": doc["id"], "file": file_rel, "format": doc["format"], "hazard": doc["hazard"],
            "kind": doc["kind"], "title": doc["title"], "contract_id": doc["contract_id"],
            "account_id": doc["account_id"], "date_style": doc["date_style"], **doc["expected"]}


EXT = {"pdf": "pdf", "docx": "docx", "html": "html", "md": "md", "txt": "txt", "firecrawl": "json"}
ID_RE = re.compile(r"^[A-Za-z0-9_-]+$")


def export(world: dict, out_dir, rng=None) -> list:
    """Render every world document into <out_dir>/doc-extract/. Returns the written paths (sorted)."""
    base = fresh_dir(Path(out_dir) / SKILL)
    written, jobs, manifest = [], [], []
    for doc in sorted(world["documents"], key=lambda d: d["id"]):
        if not ID_RE.match(doc["id"]):
            raise ValueError(f"document id {doc['id']!r}: letters, digits, '-' and '_' only (it names the file and run)")
        rel = f"documents/{doc['id']}.{EXT[doc['format']]}"
        render(world, doc, doc["format"], base / rel, written, jobs)
        if doc["date_style"] in ("dmy", "mdy"):
            write_json(base / "documents" / f"{doc['id']}.options.json", {"date_order": doc["date_style"]}, written)
        write_json(base / "ground_truth" / f"{doc['id']}.json", ground_truth(doc, rel), written)
        manifest.append({"id": doc["id"], "file": rel, "format": doc["format"], "file_name": doc["file_name"]})
    run_node_jobs(jobs)
    write_json(base / "manifest.json", {"documents": manifest}, written)
    runs = {}
    for doc in manifest:
        argv = ["node", "skills/revops-contract-extract/scripts/parse.ts", "--in", f"{{data}}/{SKILL}/{doc['file']}"]
        opts = base / "documents" / f"{doc['id']}.options.json"
        if opts.exists():
            argv += ["--date-order", json.loads(opts.read_text())["date_order"]]
        runs[doc["id"]] = argv + ["--out", f"{{run}}/{SKILL}/{doc['id']}"]
    write_json(base / "commands.json", {"placeholders": {"data": "bench/data/<slug>", "run": "bench/out/<run_id>/<slug>"},
                                        "runs": runs}, written)
    return sorted(written)
