"""Long contract paper for the cohort 3 layer: clause wording, flowing page layout and the five file formats.

A document is {"id", "title", "format", "blocks", "toc"}. Blocks: heading (level), para (flow: may break between lines
over two pages; otherwise kept whole, so a value and its quote sit on one page), label ("Order Date: ..."), table
(rows, row 0 the header; may break between rows) and toc (a printed contents page). `lay_out` decides pages and says on
which page every block and table row landed: those page numbers are the answer key's. HTML, Markdown and TXT are page 1.
PDF and DOCX bytes come from bench/gen/render_docs.ts, the text formats from bench/gen/export_docs.py.
"""
import json
import re
from pathlib import Path

import common
import export_docs as ed

WORDING = Path(__file__).resolve().parents[2] / "ext_wording" / "clauses.json"
TOP, BOTTOM, LH, GAP = 712, 76, 14, 8  # one-inch margins
MIN_ROWS = 3                           # header and two rows before a table may break
PLACEHOLDER = re.compile(r"\{([a-z0-9_]+)\}")
ABBREVIATION = re.compile(r"(?:\b(?:No|Nos|Inc|Ltd|Co|Corp|Art|Sec|vs|approx|e\.g|i\.e|St|Mr|Ms|Dr)|\b[A-Z])\.$")


# ------------------------------------------------------------------------------------------------- wording

ONES = ("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen "
        "eighteen nineteen").split()
TENS = "x x twenty thirty forty fifty sixty seventy eighty ninety".split()


def words(n):
    n = int(n)
    if n < 20:
        return ONES[n]
    if n < 100:
        return TENS[n // 10] + (f"-{ONES[n % 10]}" if n % 10 else "")
    if n < 1000:
        return f"{ONES[n // 100]} hundred" + (f" {words(n % 100)}" if n % 100 else "")
    raise ValueError(f"no words for {n}")


class Wording:
    def __init__(self, path=None):
        self.slots = json.loads(Path(path or WORDING).read_text(encoding="utf-8"))["slots"]

    def standard(self, slot):
        return bool(self.slots[slot]["standard"])

    def names(self, group):
        return sorted(s for s, v in self.slots.items() if group in v["group"].lower())

    def variants(self, slot, cohort_set, style=None):
        out = [v for v in self.slots[slot]["variants"] if v["set"] == cohort_set]
        if not out:
            raise ValueError(f"{slot}: no {cohort_set} wording")
        return [v for v in out if v["style"] == style] or out

    def fill(self, slot, cohort_set, style, rng, vals, nth=None):
        """One filled clause. The returned style is the variant's own (a slot may lack the one asked for)."""
        options = sorted(self.variants(slot, cohort_set, style), key=lambda v: v["id"])
        v = options[nth % len(options)] if nth is not None else rng.choice(options)

        def value(m):
            name = m.group(1)
            if name in vals:
                return str(vals[name])
            if name.endswith("_w") and name[:-2] in vals:
                return words(vals[name[:-2]])
            raise ValueError(f"{slot} {v['id']}: no value for {{{name}}}")

        text = "\n".join(" ".join(ln.split()) for ln in PLACEHOLDER.sub(value, v["text"]).split("\n") if ln.strip())
        # the sentences that carry a figure, in the template's own terms: what may not get lost
        carrying = [i for i, s in enumerate(sentences(v["text"])) if PLACEHOLDER.search(s)]
        filled = sentences(text)
        if len(filled) != len(sentences(v["text"])):  # a value with a full stop in it moved the split: keep the whole
            filled, carrying = [text], [0]
        return {"slot": slot, "variant": v["id"], "style": v["style"], "heading": v.get("heading") or "",
                "text": text, "sentences": filled, "carrying": carrying}


def sentences(text):
    """The sentences of a clause; a clause set out in lines gives at least one per line."""
    lines = [ln for ln in text.split("\n") if ln.strip()]
    if len(lines) != 1:
        return [s for ln in lines for s in sentences(ln)]
    text = lines[0]
    out, start = [], 0
    for m in re.finditer(r"[.!?][\"')]?\s+(?=[\"'(]?[A-Z{])", text):
        head = text[start:m.end()].strip()
        if ABBREVIATION.search(head):
            continue
        out.append(head)
        start = m.end()
    return [s for s in (*out, text[start:].strip()) if s]


# ------------------------------------------------------------------------------------------------- blocks


def heading(text, level=2, toc=True, id=None):
    return {"kind": "heading", "text": text, "rows": None, "redline": "none", "level": level, "in_toc": toc, "id": id}


def para(text, id=None, flow=False, redline="none"):
    return {"kind": "paragraph", "text": text, "rows": None, "redline": redline, "flow": flow, "id": id}


def label(name, value, id=None):
    return {"kind": "label_value", "text": f"{name}: {value}", "rows": None, "redline": "none", "flow": False, "id": id}


def table(rows, id=None, break_after=None, repeat_header=False):
    """break_after: put the page break after this many data rows (PDF only), when the page has the room."""
    return {"kind": "table", "text": "", "rows": [[str(c) for c in r] for r in rows], "redline": "none", "id": id,
            "break_after": break_after, "repeat_header": repeat_header}


def contents():
    return {"kind": "toc", "text": "", "rows": None, "redline": "none", "id": None}


def signature(text, id=None):
    return {"kind": "signature", "text": text, "rows": None, "redline": "none", "flow": False, "id": id}


def normalise(block, fmt):
    """The text as the format shows it: the PDF writer draws ASCII, so signs become codes there."""
    if fmt != "pdf":
        return block
    return {**block, "text": "\n".join(ed.pdf_text(ln, block["id"] or "text") for ln in block["text"].split("\n")),
            "rows": block["rows"] and [[ed.pdf_text(c, "table") for c in r] for r in block["rows"]]}


# ------------------------------------------------------------------------------------------------- layout


def wrap(text):
    return [part for ln in text.split("\n") for part in ed.wrap(ln, ed.WRAP_FULL)]


def columns(rows):
    """Left edges for a table's columns: each as wide as its longest cell, spare width shared out."""
    n = max(len(r) for r in rows)
    need = [max(len(r[i]) if i < len(r) else 0 for r in rows) * (ed.CHAR_W + 0.3) + 12 for i in range(n)]
    spare = (ed.PDF_W - 2 * ed.LEFT) - sum(need)
    if spare < 0:
        raise ValueError(f"table is {-spare:.0f} pt too wide: {rows[0]}")
    edges, x = [], float(ed.LEFT)
    for w in need:
        edges.append(round(x, 1))
        x += w + min(spare / n, 40)
    return edges


def lay_out(blocks, fmt):
    """-> {"pages": [[(block, part)]], "where": {block id: page}, "rows": {block id: [page per row]}, "toc_page"}.
    part is None, or (first, last) lines or rows of the block on that page."""
    whole = fmt == "docx"
    pages, where, rows_at = [[]], {}, {}
    y, toc_page = TOP, None

    def new_page():
        nonlocal y
        if pages[-1]:
            pages.append([])
        y = TOP

    def put(b, part, height):
        nonlocal y
        pages[-1].append((b, part))
        if b.get("id"):
            where.setdefault(b["id"], len(pages))
        y -= height

    for i, b in enumerate(blocks):
        if b["kind"] == "toc":
            if fmt == "pdf":
                new_page()
                put(b, None, 0)
                toc_page = len(pages)
                new_page()
            continue
        if b["kind"] == "heading":
            nxt = blocks[i + 1] if i + 1 < len(blocks) else None
            follow = LH * (MIN_ROWS if nxt and nxt["kind"] == "table" else 2)
            if y < TOP and y - 34 - follow < BOTTOM:
                new_page()
            put(b, None, 34 if y < TOP else 24)
            continue
        if b["kind"] == "table":
            n, first = len(b["rows"]), 0
            k = b["break_after"]
            if k and not whole and 2 <= k < n - 1:
                start = BOTTOM + LH * (k + 1)
                if y >= start:
                    y = start
            while first < n:
                room = int((y - BOTTOM) // LH)
                lead = 1 if first and b["repeat_header"] else 0
                left = n - first
                if left + lead > room and (whole and (n + 1) * LH <= TOP - BOTTOM or room < MIN_ROWS + lead):
                    new_page()
                    continue
                take = min(left, room - lead)
                if 0 < left - take < 2:  # no orphan row on the next page
                    take -= 1
                put(b, (first, first + take), LH * (take + lead) + (10 if first + take == n else 0))
                rows_at.setdefault(b["id"], []).extend([len(pages)] * take)
                first += take
                if first < n:
                    new_page()
            continue
        lines = wrap(b["text"])
        n, first = len(lines), 0
        if y - LH * (n - 1) < BOTTOM and (not b.get("flow") or whole):
            new_page()
        while first < n:
            room = int((y - BOTTOM) // LH) + 1
            left = n - first
            if left <= room:
                put(b, (first, n), LH * left + GAP)
                break
            take = min(room, left - 2)
            if take < 2:
                new_page()
                continue
            put(b, (first, first + take), LH * take)
            first += take
            new_page()
    if not pages[-1]:
        pages.pop()
    return {"pages": pages, "where": where, "rows": rows_at, "toc_page": toc_page}


def toc_entries(doc, layout):
    out = []
    for p, page in enumerate(layout["pages"], start=1):
        for b, _ in page:
            if b["kind"] == "heading" and b["in_toc"] and p > layout["toc_page"]:
                out.append((b["text"], p - layout["toc_page"]))
    return out


def pdf_spec(doc, layout):
    n, toc = len(layout["pages"]), layout["toc_page"]
    title = ed.pdf_text(doc["title"], doc["id"])
    pages = []
    for p, page in enumerate(layout["pages"], start=1):
        runs, y = [], TOP
        if toc is not None:
            if p > toc:
                runs.append({"x": 300, "y": 30, "text": str(p - toc), "size": 8})
        elif n >= 3:
            runs.append({"x": ed.LEFT, "y": 760, "text": f"{title} - Confidential", "size": 8})
            runs.append({"x": 280, "y": 30, "text": f"Page {p} of {n}", "size": 8})
        for i, (b, part) in enumerate(page):
            if b["kind"] == "toc":
                runs.append({"x": ed.LEFT, "y": y, "text": "Table of Contents", "size": 12, "bold": True})
                y -= 28
                entries = toc_entries(doc, layout)
                step = min(LH, (y - BOTTOM) / max(1, len(entries)))
                if step < 10:
                    raise ValueError(f"{doc['id']}: {len(entries)} contents lines do not fit on a page")
                for text, folio in entries:
                    dots = "." * max(4, 84 - len(text) - len(str(folio)))
                    runs.append({"x": ed.LEFT, "y": round(y, 1), "text": f"{text} {dots} {folio}", "size": 10})
                    y -= step
            elif b["kind"] == "heading":
                if y < TOP:
                    y -= 10
                runs.append({"x": ed.LEFT, "y": y, "text": b["text"], "size": 18 if b["level"] == 1 else 12, "bold": True})
                y -= 24
            elif b["kind"] == "table":
                first, last = part
                xs = columns(b["rows"])
                if last < len(b["rows"]) and i == len(page) - 1:  # a broken table runs to the foot of the page
                    y = min(y, BOTTOM + LH * (last - first + (1 if first and b["repeat_header"] else 0)))
                rows = ([(0, b["rows"][0])] if first and b["repeat_header"] else []) + \
                    [(r, b["rows"][r]) for r in range(first, last)]
                for r, row in rows:
                    runs += [{"x": xs[c], "y": y, "text": cell, "size": 10, "bold": r == 0}
                             for c, cell in enumerate(row) if cell]
                    y -= LH
                y -= 10
            else:
                first, last = part
                for line in wrap(b["text"])[first:last]:
                    runs.append({"x": ed.LEFT, "y": y, "text": line, "size": 10})
                    y -= LH
                y -= GAP
        low = min((r["y"] for r in runs if r["y"] != 30), default=TOP)
        if low < BOTTOM - 2:
            raise ValueError(f"{doc['id']} page {p}: text runs past the bottom margin ({low})")
        pages.append({"runs": runs})
    return {"pages": pages, "title": title}


def by_line(blocks):
    """A clause set out in lines becomes one paragraph per line (Word and text formats)."""
    return [{**b, "text": ln} for b in blocks for ln in (b["text"].split("\n") if b["kind"] != "table" else [""])]


def spec_pages(layout):
    """The layout as export_docs doc pages (for docx_blocks): a table broken over pages becomes two tables."""
    out = []
    for p, page in enumerate(layout["pages"], start=1):
        blocks = []
        for b, part in page:
            if b["kind"] == "table":
                first, last = part
                head = [b["rows"][0]] if first and b["repeat_header"] else []
                b = {**b, "rows": head + b["rows"][first:last]}
            blocks += by_line([b])
        out.append({"number": p, "blocks": blocks})
    return out


def write(world, doc, out, written, node_jobs):
    """Render doc to `out`; fills doc["where"], doc["rows_at"] and doc["n_pages"]. PDF and DOCX are queued."""
    fmt = doc["format"]
    blocks = [normalise(b, fmt) for b in doc["blocks"] if fmt == "docx" or b["redline"] != "deleted"]
    doc["blocks"] = blocks
    if fmt in ("pdf", "docx"):
        layout = lay_out(blocks, fmt)
        doc["where"], doc["rows_at"], doc["n_pages"] = layout["where"], layout["rows"], len(layout["pages"])
    else:
        blocks = [b for b in blocks if b["kind"] != "toc"]
        doc["where"] = {b["id"]: 1 for b in blocks if b["id"]}
        doc["rows_at"] = {b["id"]: [1] * len(b["rows"]) for b in blocks if b["rows"]}
        doc["n_pages"] = 1
    if fmt == "pdf":
        node_jobs.append({"kind": "pdf", "out": str(out), "spec": pdf_spec(doc, layout)})
        written.append(out)
        return
    spec = {"id": doc["id"], "title": doc["title"], "contract_id": None, "account_id": doc["account_id"],
            "expected": {"fields": {"order_date": {"value": doc["date"]}}},
            "pages": spec_pages(layout) if fmt == "docx" else [{"number": 1, "blocks": by_line(blocks)}]}
    if fmt == "docx":
        node_jobs.append({"kind": "docx", "out": str(out), "blocks": ed.docx_blocks(world, spec),
                          "header": ed.docx_header(world, spec)})
        written.append(out)
    elif fmt == "html":
        ed.write_text(out, ed.html_of(spec), written)
    elif fmt == "md":
        ed.write_text(out, ed.markdown_of(spec, ed._merged_blocks(spec, "md")), written)
    elif fmt == "txt":
        ed.write_text(out, ed.txt_of(spec), written)
    else:
        raise ValueError(f"{doc['id']}: unknown format {fmt!r}")


def run_text(text):
    """Regex for a run of words however the reader breaks lines (PDF lines end inside a sentence)."""
    return r"\s+".join(re.escape(w) for w in text.split())


def fold(text):
    return common.ascii_fold(text)
