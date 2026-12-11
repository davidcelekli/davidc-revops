"""Lane B2: doc-extract exporter (bench/gen/export_docs.py + render_docs.ts)."""
import copy
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

BENCH = Path(__file__).resolve().parents[1]
REPO = BENCH.parent
sys.path.insert(0, str(BENCH / "gen"))
import export_docs as ed  # noqa: E402

TINY = json.loads((BENCH / "fixtures" / "tiny" / "world.json").read_text())
DOC_EXTRACT = REPO / "skills" / "revops-contract-extract"


def B(kind, text="", rows=None, field=None, value=None, redline="none"):
    return {"kind": kind, "text": text, "rows": rows, "field": field, "value": value, "redline": redline,
            "instruction_like": False, "decoy_for": None}


def doc(pages, **kw):
    d = {"id": "DT", "kind": "order_form", "contract_id": "K001", "account_id": "A001", "format": "pdf",
         "file_name": "dt.pdf", "title": "Order Form", "date_style": "iso", "hazard": "none",
         "expected": {"fields": {}, "not_found": [], "deleted_values": [], "instruction_like_lines": 0, "exit": "ok"},
         "pages": [{"number": i + 1, "blocks": b} for i, b in enumerate(pages)]}
    d.update(kw)
    return d


def texts(page):
    return [r["text"] for r in page["runs"]]


def tree_hash(root: Path) -> dict:
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(root.rglob("*")) if p.is_file()}


class PdfLayout(unittest.TestCase):
    def test_long_text_wraps_and_title_is_large(self):
        spec = ed.pdf_spec(doc([[B("heading", "Order Form"), B("paragraph", "word " * 60)]]))
        runs = spec["pages"][0]["runs"]
        self.assertEqual((runs[0]["size"], runs[0]["bold"]), (18, True))
        self.assertGreater(len(runs), 3)
        self.assertTrue(all(len(r["text"]) <= ed.WRAP_FULL for r in runs))

    def test_currency_symbols_become_codes_and_other_non_ascii_raises(self):
        spec = ed.pdf_spec(doc([[B("label_value", "Annual fee: €12,000.00")]]))
        self.assertIn("Annual fee: EUR 12,000.00", texts(spec["pages"][0]))
        with self.assertRaisesRegex(ValueError, "U\\+00E9"):
            ed.pdf_spec(doc([[B("paragraph", "Café terms")]]))

    def test_page_overflow_raises_instead_of_moving_text(self):
        with self.assertRaisesRegex(ValueError, "past the bottom"):
            ed.pdf_spec(doc([[B("paragraph", f"Line {i}") for i in range(60)]]))

    def test_cross_page_table_bottom_then_top_without_header(self):
        rows = [["Product", "Quantity", "List Price", "Net Price"], ["Core", "1", "$1.00", "$1.00"]]
        d = doc([[B("heading", "Order Form"), B("table", rows=rows)], [B("table", rows=[["Total", "", "$1.00", "$1.00"]])]],
                hazard="cross_page_table")
        p1, p2 = ed.pdf_spec(d)["pages"]
        head = [r for r in p1["runs"] if r["text"] == "Product"][0]
        self.assertLess(head["y"], 200)
        self.assertTrue(head["bold"])
        total = [r for r in p2["runs"] if r["text"] == "Total"][0]
        self.assertEqual((total["y"], total["bold"]), (ed.TOP, False))

    def test_printed_toc_folios_count_from_contents_page(self):
        d = doc([[B("heading", "Agreement")], [B("heading", "Contents"), B("paragraph", "1. Fees ..... 1")],
                 [B("heading", "1. Fees")], [B("heading", "2. Term")]])
        pages = ed.pdf_spec(d)["pages"]
        folios = [[r["text"] for r in p["runs"] if r["y"] == 30] for p in pages]
        self.assertEqual(folios, [[], [], ["1"], ["2"]])

    def test_running_chrome_on_three_pages(self):
        pages = ed.pdf_spec(doc([[B("heading", "Order Form")], [B("paragraph", "a")], [B("paragraph", "b")]]))["pages"]
        self.assertIn("Page 2 of 3", texts(pages[1]))
        self.assertIn("Order Form - Confidential", texts(pages[2]))

    def test_table_cell_wider_than_its_column_raises(self):
        rows = [["Product", "Quantity", "List Price", "Net Price"], ["A product name far too long for column one", "1", "$1", "$1"]]
        with self.assertRaisesRegex(ValueError, "wider than its column"):
            ed.pdf_spec(doc([[B("table", rows=rows)]]))

    def test_two_column_reads_left_then_right(self):
        d = doc([[B("heading", "Renewal"), B("paragraph", "left one"), B("paragraph", "left two"),
                  B("paragraph", "right one")]], hazard="two_column")
        runs = ed.pdf_spec(d)["pages"][0]["runs"]
        x = {r["text"]: r["x"] for r in runs}
        self.assertEqual((x["left one"], x["left two"], x["right one"]), (72, 72, 330))

    def test_scanned_pages_are_images_and_deleted_blocks_left_out(self):
        self.assertEqual(ed.pdf_spec(doc([[B("paragraph", "x")]], hazard="scanned_ocr"))["pages"],
                         [{"runs": [], "image": True}])
        spec = ed.pdf_spec(doc([[B("paragraph", "cap 7%", redline="deleted"), B("paragraph", "cap 5%", redline="inserted")]]))
        self.assertEqual(texts(spec["pages"][0]), ["cap 5%"])


class DocxAndText(unittest.TestCase):
    def test_deleted_then_inserted_becomes_value_only_strike(self):
        d = doc([[B("paragraph", "Uplift is capped at seven percent (7%) per year.", redline="deleted"),
                  B("paragraph", "Uplift is capped at five percent (5%) per year.", redline="inserted")]], format="docx")
        para = ed.docx_blocks(TINY, d)[0]
        self.assertEqual([(s["redline"], s["text"]) for s in para["segments"]],
                         [("none", "Uplift is capped at "), ("deleted", "seven percent (7%)"),
                          ("inserted", "five percent (5%)"), ("none", " per year.")])
        self.assertEqual([s["id"] for s in para["segments"] if s["redline"] != "none"], [1, 2])

    def test_lone_deletion_strikes_paragraph_mark(self):
        d = doc([[B("paragraph", "Customer may terminate for convenience.", redline="deleted")], [B("paragraph", "x")]],
                format="docx")
        blocks = ed.docx_blocks(TINY, d)
        self.assertIn("deleted_mark", blocks[0])
        self.assertEqual(blocks[1], {"type": "page_break"})

    def test_markdown_joins_cross_page_table_and_html_escapes(self):
        d = doc([[B("heading", "Order <Form>"), B("table", rows=[["A", "B"], ["x", "1"]])], [B("table", rows=[["Total", "1"]])]],
                hazard="cross_page_table", format="md")
        md = ed.markdown_of(d, ed._merged_blocks(d, "md"))
        self.assertIn("| A | B |\n|---|---|\n| x | 1 |\n| Total | 1 |", md)
        self.assertIn("<h1>Order &lt;Form&gt;</h1>", ed.html_of(d))

    def test_firecrawl_has_one_page_per_doc_page_like_the_skill_sample(self):
        d = doc([[B("heading", "Order Form"), B("paragraph", "Net 30")], [B("paragraph", "Term 12 months")]], format="firecrawl")
        ours = json.loads(ed.firecrawl_of(d))
        self.assertEqual([p["pageNumber"] for p in ours["data"]["pages"]], [1, 2])
        with tempfile.TemporaryDirectory() as tmp:
            ed.run_node_jobs([{"kind": "firecrawl_sample", "out": f"{tmp}/s.json"}])
            sample = json.loads(Path(tmp, "s.json").read_text())

        def shape(o):
            if isinstance(o, dict):
                return {k: shape(v) for k, v in o.items()}
            if isinstance(o, list):
                return [shape(o[0])] if o else []
            return type(o).__name__
        self.assertEqual(shape(ours), shape(sample))

    def test_unsupported_hazard_for_format_raises(self):
        with self.assertRaisesRegex(ValueError, "not supported"):
            ed.render(TINY, doc([[B("paragraph", "x")]], hazard="encrypted", format="md"), "md", Path("x.md"), [], [])


class Export(unittest.TestCase):
    def test_tiny_export_is_deterministic_and_truth_is_outside_inputs(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            paths = ed.export(TINY, a)
            ed.export(TINY, b)
            self.assertEqual(tree_hash(Path(a)), tree_hash(Path(b)))
            rel = sorted(str(p.relative_to(a)) for p in paths)
            self.assertEqual(rel, ["doc-extract/commands.json", "doc-extract/documents/DOC001.docx",
                                   "doc-extract/ground_truth/DOC001.json", "doc-extract/manifest.json"])
            gt = json.loads(Path(a, "doc-extract/ground_truth/DOC001.json").read_text())
            self.assertEqual(gt["fields"]["price_uplift_cap"], {"page": 2, "value": 5})

    def test_no_generated_document_carries_a_fixture_vendor_name(self):
        """Every B2 output, DOCX parts decompressed and email attachments decoded, holds only world names."""
        import email
        import io
        import zipfile
        from email import policy
        import export_claims, export_comms, export_cpq
        sys.path.insert(0, str(BENCH / "tests"))
        from test_b2_comms import variant
        w = variant()
        w["documents"] += [dict(copy.deepcopy(w["documents"][0]), id=f"DOC-{f}", format=f) for f in ("pdf", "html", "md", "txt", "firecrawl")]

        def texts(data: bytes):
            yield data
            if data[:2] == b"PK":
                with zipfile.ZipFile(io.BytesIO(data)) as z:
                    for n in z.namelist():
                        yield z.read(n)
        with tempfile.TemporaryDirectory() as tmp:
            paths = []
            for m in (ed, export_comms, export_cpq, export_claims):
                paths += m.export(w, tmp)
            blobs = []
            for p in paths:
                data = p.read_bytes()
                blobs += list(texts(data))
                if p.suffix == ".eml":
                    for a in email.message_from_bytes(data, policy=policy.default).iter_attachments():
                        c = a.get_content()
                        blobs += list(texts(c if isinstance(c, bytes) else c.encode()))
            self.assertTrue(any(b"Tinmarsh Analytics / Brackwell Foods Ltd - Confidential" in b for b in blobs))
            for b in blobs:
                self.assertNotIn(b"contoso", b.lower())

    def test_exported_docx_parses_to_the_ground_truth(self):
        with tempfile.TemporaryDirectory() as tmp:
            ed.export(TINY, tmp)
            out = Path(tmp, "run")
            p = subprocess.run(["node", "scripts/parse.ts", "--in", f"{tmp}/doc-extract/documents/DOC001.docx",
                                "--out", str(out)], cwd=DOC_EXTRACT, capture_output=True, text=True, timeout=120)
            self.assertEqual(p.returncode, 0, p.stderr[-500:])
            fields = {f["name"]: f for f in json.loads((out / "fields.json").read_text())["fields"]}
            truth = TINY["documents"][0]["expected"]
            for name, want in truth["fields"].items():
                got = fields[name]
                self.assertEqual(got["page"], want["page"], name)
                if isinstance(want["value"], (int, float)) and not isinstance(want["value"], bool):
                    self.assertAlmostEqual(float(got["value"]), float(want["value"]), msg=name)
                else:
                    self.assertEqual(got["value"], want["value"], name)
            self.assertEqual([d["value"] for d in json.loads((out / "fields.json").read_text())["deleted_values"]], [7])

    def test_firecrawl_is_json_named_by_id_and_dmy_gets_options(self):
        w = copy.deepcopy(TINY)
        w["documents"][0].update(format="firecrawl", date_style="dmy")
        with tempfile.TemporaryDirectory() as tmp:
            rel = sorted(str(p.relative_to(tmp)) for p in ed.export(w, tmp))
            self.assertIn("doc-extract/documents/DOC001.json", rel)
            self.assertEqual(json.loads(Path(tmp, "doc-extract/documents/DOC001.options.json").read_text()),
                             {"date_order": "dmy"})

    def test_ids_that_cannot_name_a_run_are_refused(self):
        w = copy.deepcopy(TINY)
        w["documents"][0]["id"] = "DOC.001"
        with tempfile.TemporaryDirectory() as tmp, self.assertRaisesRegex(ValueError, "letters, digits"):
            ed.export(w, tmp)


if __name__ == "__main__":
    unittest.main()
