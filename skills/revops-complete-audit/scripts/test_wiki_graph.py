import os
import shutil
import tempfile
import unittest

import wiki_graph as wg

AREA_BODY = "".join("## %s\n\nx\n\n" % h for h in wg.HEADINGS[wg.AREA])
FM_BODY = "".join("## %s\n\nx\n\n" % h for h in wg.HEADINGS[wg.FM])
MET_BODY = "".join("## %s\n\nx\n\n" % h for h in wg.HEADINGS[wg.MET])


def page(header, body):
    return "---\n" + header.strip("\n") + "\n---\n\n" + body


class HeaderParsing(unittest.TestCase):
    def test_scalars_lists_and_mappings(self):
        h, body = wg.parse_header(page(
            'type: Metric\ntitle: "Win rate: closed"\ntags: [a, "b, c"]\n'
            'generated: { by: "agent/x", at: "2026-12-10" }\n'
            "sources:\n  - { id: s1, resource: https://example.com/a?b=c }\n  - plain\n",
            "body"))
        self.assertEqual(h["title"], "Win rate: closed")
        self.assertEqual(h["tags"], ["a", "b, c"])
        self.assertEqual(h["generated"], {"by": "agent/x", "at": "2026-12-10"})
        self.assertEqual(h["sources"][0]["resource"], "https://example.com/a?b=c")
        self.assertEqual(h["sources"][1], "plain")
        self.assertEqual(body.strip(), "body")

    def test_double_quoted_escapes_match_yaml(self):
        h, _ = wg.parse_header(page('type: Metric\ntitle: "a\\u2013b \\"q\\" c\\\\d"', ""))
        self.assertEqual(h["title"], 'a\u2013b "q" c\\d')

    def test_comments_are_dropped_outside_quotes(self):
        h, _ = wg.parse_header(page('type: Metric  # a note\ntitle: "a # b"', ""))
        self.assertEqual(h["type"], "Metric")
        self.assertEqual(h["title"], "a # b")

    def test_rejects_what_real_yaml_would_reject(self):
        for bad in ("type: Metric\ntype: Metric", "type: A: B", "type: [a, b",
                    "type: Metric\ntags: { a: 1, a: 2 }", "  - orphan item"):
            with self.assertRaises(wg.HeaderError, msg=bad):
                wg.parse_header(page(bad, ""))

    def test_no_header_is_not_a_node(self):
        self.assertEqual(wg.parse_header("# Title\n")[0], None)


class Bundle(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.root)

    def put(self, rel, text):
        path = os.path.join(self.root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)

    def errors(self):
        wg.build(self.root)
        return [msg for _, msg in wg.lint(self.root, today="2026-12-10")["errors"]]

    def good_bundle(self):
        self.put("areas/sales.md", page(
            "type: Funnel Area\ntitle: Sales\nstatus: draft",
            AREA_BODY + "- **SAL-Q01** Who moves stages?\n"
                        "  - Ask if: [Inside sales](../segments/inside-sales.md)\n"
                        "  - Listen for: [No exit criteria](../failure-modes/no-exit.md)\n"))
        self.put("segments/inside-sales.md", page(
            "type: Segment\ntitle: Inside sales",
            "## Definition\n\nx\n\n## How practice differs\n\nx\n\n## What good looks like\n\nx\n"))
        self.put("metrics/stage-conversion.md", page(
            "type: Metric\ntitle: Stage conversion\nx-revops-relations:\n"
            "  - { rel: measures, to: /areas/sales.md }", MET_BODY))
        self.put("failure-modes/no-exit.md", page(
            "type: Failure Mode\ntitle: No exit criteria\n"
            "x-revops-severity: high\nx-revops-effort: M\nsources:\n"
            '  - { id: operator, resource: "operator interview", x-revops-evidence: operator }\n'
            "x-revops-relations:\n  - { rel: occurs_in, to: /areas/sales.md }\n"
            "  - { rel: signalled_by, to: ../metrics/stage-conversion.md }\n"
            "  - { rel: fix_verified_by, to: /metrics/stage-conversion.md }",
            FM_BODY + "Reps move deals on feel.[^operator]\n\n[^operator]: Operator, anonymised.\n"))

    def test_good_bundle_has_no_errors_and_is_up_to_date(self):
        self.good_bundle()
        self.assertEqual(self.errors(), [])
        self.assertEqual(wg.main(["check", "--root", self.root]), 0)

    def test_relative_and_root_paths_resolve_to_the_same_node(self):
        self.good_bundle()
        wg.build(self.root)
        pages, _ = wg.load(self.root)
        _, edges, _ = wg.build_graph(self.root, pages)
        targets = {e["to"] for e in edges if e["rel"] in ("signalled_by", "fix_verified_by")}
        self.assertEqual(targets, {"/metrics/stage-conversion.md"})

    def test_walk_from_question_to_fix_metric(self):
        self.good_bundle()
        wg.build(self.root)
        pages, _ = wg.load(self.root)
        _, edges, _ = wg.build_graph(self.root, pages)
        fm = [wg.resolve(t, "/areas/sales.md")
              for _, t in wg.LINK_RE.findall(pages["/areas/sales.md"]["clean"])]
        self.assertIn("/failure-modes/no-exit.md", fm)
        checks = [e["to"] for e in edges
                  if e["from"] == "/failure-modes/no-exit.md" and e["rel"] == "fix_verified_by"]
        self.assertEqual(checks, ["/metrics/stage-conversion.md"])

    def test_each_rule_is_enforced(self):
        self.good_bundle()
        self.put("failure-modes/bad.md", page(
            "type: Failure Mode\ntitle: Bad\nx-revops-severity: urgent\nx-revops-relations:\n"
            "  - { rel: hands_off_to, to: /areas/sales.md }\n"
            "  - { rel: signalled_by, to: /areas/sales.md }\n"
            "  - { rel: occurs_in, to: /areas/missing.md }",
            FM_BODY + "A claim.[^nobody] See [gone](../metrics/gone.md) and "
                      "[rooted](/areas/sales.md).\n\n[^nobody]: x\n"))
        self.put("metrics/wrong-folder-area.md", page("type: Funnel Area\ntitle: X", "## Scope\n"))
        self.put("areas/sales-dup.md", page("type: Funnel Area\ntitle: Dup", AREA_BODY))
        self.put("glossary.md", page("type: Glossary", "- **SAL-Q01** duplicate id\n"
                                     "- **SAL-Q02** q\n  - Ask if: [a metric](metrics/stage-conversion.md)\n"))
        self.put("areas/unknown.md", "no header at all\n")
        errs = "\n".join(self.errors())
        for expected in ("hands_off_to can't join Failure Mode -> Funnel Area",
                         "signalled_by can't join Failure Mode -> Funnel Area",
                         "occurs_in points at a page that doesn't exist",
                         "footnote [^nobody] has no matching sources id",
                         "broken link: ../metrics/gone.md",
                         "a Funnel Area page belongs in 'areas/'",
                         "headings must be exactly",
                         "unknown funnel area file name",
                         "item ID SAL-Q01 is already used",
                         "no header with a 'type'",
                         "body link must be relative",
                         "x-revops-severity must be one of",
                         "SAL-Q02: 'Ask if' / 'Skip if' links must point at segment pages"):
            self.assertIn(expected, errs)

    def test_generated_files_out_of_date_is_an_error(self):
        self.good_bundle()
        wg.build(self.root)
        self.put("metrics/new.md", page("type: Metric\ntitle: New", MET_BODY))
        errs = [m for _, m in wg.lint(self.root)["errors"]]
        self.assertTrue(any(m.startswith("out of date") for m in errs))
        self.assertEqual(wg.main(["check", "--root", self.root]), 1)

    def test_check_fails_on_invalid_content_even_after_graph_rebuild(self):
        self.good_bundle()
        self.put("metrics/invalid.md", page("type: Metric\ntitle: Invalid", "## Definition\nMissing sections.\n"))
        errs = self.errors()
        self.assertTrue(any("headings must be exactly" in msg for msg in errs))
        self.assertFalse(any(msg.startswith("out of date") for msg in errs))
        self.assertEqual(wg.main(["check", "--root", self.root]), 1)

    def test_unsourced_claims_go_to_backlog_not_errors(self):
        self.good_bundle()
        self.put("metrics/m2.md", page(
            "type: Metric\ntitle: M2\nsources:\n"
            '  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }',
            MET_BODY + "Claim.[^unsourced]\n\n[^unsourced]: needs a source\n"))
        wg.build(self.root)
        result = wg.lint(self.root)
        self.assertEqual(result["errors"], [])
        self.assertTrue(any("unsourced" in m for _, m in result["backlog"]))
        self.assertTrue(any(p == "/failure-modes/no-exit.md" and "operator-only" in m
                            for p, m in result["backlog"]))

    def test_index_keeps_bundle_header(self):
        self.good_bundle()
        self.put("index.md", '---\nokf_version: "0.3"\ntitle: Mine\n---\nold\n')
        wg.build(self.root)
        with open(os.path.join(self.root, "index.md"), encoding="utf-8") as fh:
            text = fh.read()
        self.assertTrue(text.startswith('---\nokf_version: "0.3"\ntitle: Mine\n---\n'))
        self.assertIn("* [No exit criteria](failure-modes/no-exit.md)", text)
        self.assertNotIn("fix_verified_by from", text)

    def test_sources_entries_become_cites_edges(self):
        self.good_bundle()
        self.put("sources/s1.md", page(
            "type: Source\ntitle: S1\nresource: https://example.com\nx-revops-published: \"2026\"\n"
            "x-revops-read: \"2026-12-10\"\nx-revops-evidence: survey\nx-revops-licence: CC-BY-4.0",
            "## What it is\n\nx\n\n## What it supports\n\nx\n\n## Limits and bias\n\nx\n"))
        self.put("metrics/m3.md", page(
            "type: Metric\ntitle: M3\nsources:\n  - { id: s1, resource: /sources/s1.md }",
            MET_BODY + "Claim.[^s1]\n\n[^s1]: S1\n"))
        self.assertEqual(self.errors(), [])
        pages, _ = wg.load(self.root)
        _, edges, _ = wg.build_graph(self.root, pages)
        self.assertIn({"from": "/metrics/m3.md", "to": "/sources/s1.md", "rel": "cites", "note": "s1"},
                      edges)


class Duplicates(Bundle):
    SRC_BODY = "## What it is\n\nx\n\n## What it supports\n\nx\n\n## Limits and bias\n\nx\n"

    def source(self, rel, title, url):
        self.put(rel, page(
            "type: Source\ntitle: \"%s\"\nresource: %s\nx-revops-published: \"2026\"\n"
            "x-revops-read: \"2026-12-10\"\nx-revops-evidence: company\nx-revops-licence: x" % (title, url),
            self.SRC_BODY))

    def test_two_source_pages_for_one_document_are_an_error(self):
        self.good_bundle()
        self.source("sources/a.md", "Handbook: CRM", "https://www.example.com/handbook/crm/")
        self.source("sources/b.md", "Handbook: managing the CRM", "https://example.com/Handbook/CRM#loss")
        errs = [m for m in self.errors() if "same document" in m]
        self.assertEqual(len(errs), 1, errs)
        self.assertIn("/sources/a.md", errs[0])

    def test_different_query_strings_are_different_documents(self):
        self.good_bundle()
        self.source("sources/a.md", "Report one", "https://example.com/r?id=1")
        self.source("sources/b.md", "Report two", "https://example.com/r?id=2")
        self.assertEqual(self.errors(), [])

    def test_same_title_within_a_type_is_an_error_but_not_across_types(self):
        self.good_bundle()
        self.source("sources/a.md", "No exit criteria", "https://example.com/a")
        self.assertEqual(self.errors(), [])
        self.put("failure-modes/no-exit-2.md", page(
            "type: Failure Mode\ntitle: No exit  criteria!\nx-revops-severity: high\nx-revops-effort: M",
            FM_BODY))
        errs = [m for m in self.errors() if "same title" in m]
        self.assertEqual(len(errs), 1, errs)

    def test_a_relation_stated_twice_is_an_error(self):
        self.good_bundle()
        self.put("metrics/stage-conversion.md", page(
            "type: Metric\ntitle: Stage conversion\nx-revops-relations:\n"
            "  - { rel: measures, to: /areas/sales.md }\n  - { rel: measures, to: ../areas/sales.md }", MET_BODY))
        self.assertEqual([m for m in self.errors() if "twice" in m], ["relation stated twice: measures /areas/sales.md"])

    def test_source_key(self):
        self.assertEqual(wg.source_key("HTTPS://WWW.Example.com/A/"), "example.com/a")
        self.assertEqual(wg.source_key("example.com/a?x=1#f"), "example.com/a?x=1")
        self.assertIsNone(wg.source_key(""))
        self.assertIsNone(wg.source_key("operator interview"[:0]))


class Layers(Bundle):
    def stage(self, order="2", summary="Short."):
        body = "".join("## %s\n\n%s\n\n" % (h, summary if h == "Summary" else "x")
                       for h in wg.HEADINGS[wg.STG])
        self.put("stages/convert.md", page(
            "type: Stage\ntitle: Convert\nx-revops-order: %s" % order, body))

    def test_stage_and_role_pages_link_into_the_graph(self):
        self.good_bundle()
        self.stage()
        self.put("roles/revops-analyst.md", page(
            "type: Role\ntitle: RevOps analyst",
            "".join("## %s\n\nx\n\n" % h for h in wg.HEADINGS[wg.ROLE])))
        self.put("areas/sales.md", page(
            "type: Funnel Area\ntitle: Sales\nstatus: draft\nx-revops-relations:\n"
            "  - { rel: part_of, to: /stages/convert.md }\n"
            "  - { rel: owned_by, to: /roles/revops-analyst.md }",
            AREA_BODY + "- **SAL-Q01** Who moves stages?\n"
                        "  - Ask if: [Inside sales](../segments/inside-sales.md)\n"
                        "  - Listen for: [No exit criteria](../failure-modes/no-exit.md)\n"))
        self.assertEqual(self.errors(), [])
        with open(os.path.join(self.root, "index.md"), encoding="utf-8") as fh:
            text = fh.read()
        self.assertLess(text.index("# Stages"), text.index("# Funnel areas"))

    def test_stage_needs_order_and_short_summary(self):
        self.good_bundle()
        self.stage(order="first", summary="word " * 400 + "[^unsourced]")
        errs = "\n".join(self.errors())
        self.assertIn("Stage page needs an integer x-revops-order", errs)
        self.assertIn("Summary has 401 words", errs)
        self.assertIn("Summary may not contain [^unsourced]", errs)

    def test_layer0_and_layer1_forbid_unsourced_anywhere(self):
        self.good_bundle()
        ovr_body = "".join("## %s\n\n%s\n\n" % (
            h, "Claim.[^unsourced]" if h == "Stages" else "x") for h in wg.HEADINGS[wg.OVR])
        self.put("overview.md", page(
            "type: Overview\ntitle: Overview\nsources:\n"
            '  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }',
            ovr_body + "[^unsourced]: needs a source\n"))
        stg_body = "".join("## %s\n\n%s\n\n" % (
            h, "Claim.[^unsourced]" if h == "What good looks like" else "Short.") for h in wg.HEADINGS[wg.STG])
        self.put("stages/convert.md", page(
            "type: Stage\ntitle: Convert\nx-revops-order: 1\nsources:\n"
            '  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }',
            stg_body + "[^unsourced]: needs a source\n"))
        errs = "\n".join(self.errors())
        self.assertIn("Overview page (Layer 0) may not contain [^unsourced] claims", errs)
        self.assertIn("Stage page (Layer 1) may not contain [^unsourced] claims", errs)


class RealWiki(unittest.TestCase):
    def test_shipped_wiki_has_no_errors(self):
        result = wg.lint(wg.DEFAULT_ROOT)
        self.assertEqual(result["errors"], [], result["errors"])


if __name__ == "__main__":
    unittest.main()
