"""Every skill can search and read the RevOps wiki (scripts/wiki.py), in the whole pack and installed alone."""
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILLS = os.path.join(ROOT, "skills")
OWNER = "revops-complete-audit"
AUDIT = os.path.join(SKILLS, OWNER, "scripts")
sys.path[:0] = [AUDIT, os.path.join(ROOT, "tools")]
import build_audit_kit  # noqa: E402
import build_wiki_pages  # noqa: E402
import wiki  # noqa: E402
import wiki_graph  # noqa: E402

NAMES = sorted(n for n in os.listdir(SKILLS) if n != OWNER and os.path.isfile(os.path.join(SKILLS, n, "SKILL.md")))


def run(script, *args, **env):
    clean = {k: v for k, v in os.environ.items() if k != "REVOPS_SKILLS_ROOT"}
    p = subprocess.run([sys.executable, script, *args], capture_output=True, text=True, encoding="utf-8",
                       env=dict(clean, **env))
    return p.returncode, p.stdout, p.stderr


class EverySkill(unittest.TestCase):
    def test_files_are_up_to_date(self):
        self.assertEqual(build_wiki_pages.main(["--check"]), 0, "run tools/build_wiki_pages.py")

    def test_skill_md_names_the_lookup_before_the_workflow(self):
        texts = set()
        for n in NAMES:
            with open(os.path.join(SKILLS, n, "SKILL.md"), encoding="utf-8") as fh:
                heads = wiki.sections(fh.read())
            self.assertEqual([h for h, _ in heads][:2], ["Look it up in the wiki first", "Evidence check"], n)
            texts.add(heads[0][1])
        self.assertEqual(len(texts), 1, "the lookup step differs between skills")

    def test_alone_each_skill_finds_and_reads_its_own_pages(self):
        for n in NAMES:
            b = wiki.Bundle(os.path.join(SKILLS, n, "references", "wiki-pages.json"))
            self.assertTrue(b.pages, n)
            for path, p in b.pages.items():
                self.assertEqual(b.resolve(path), path)
                self.assertIn(path, [h["path"] for h in b.search(p["title"], [], 3)], "%s: %s" % (n, p["title"]))
                self.assertGreater(len(wiki.excerpt(p)), 100, path)
                self.assertNotRegex(p["text"], r"\[\^", path)


class Layouts(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)

    def install(self, name, *where):
        """Copy a skill as an installer would; returns its lookup script."""
        to = os.path.join(self.tmp, *where)
        shutil.copytree(os.path.join(SKILLS, name), to, ignore=shutil.ignore_patterns("__pycache__", "sources"))
        return os.path.join(to, "scripts", "wiki.py")

    def test_one_skill_alone_uses_its_own_pages_and_says_so(self):
        s = self.install("revops-renewals", "revops-renewals")
        code, out, _ = run(s, "ask", "why do our renewals start so late")
        self.assertEqual(code, 0)
        self.assertIn("bundled with this skill", out.splitlines()[0])
        self.assertIn("failure-modes/renewals-worked-late.md", out)
        code, out, _ = run(s, "read", "NRR", "--section", "Formula")
        self.assertEqual(code, 0)
        self.assertIn("## Formula", out)

    def test_audit_beside_it_or_in_a_plugin_cache_gives_the_full_wiki(self):
        self.install(OWNER, "flat", OWNER)
        self.install(OWNER, "cache", OWNER, "1.0")
        for where in (("flat", "revops-cpq"), ("cache", "revops-cpq", "1.0")):
            s = self.install("revops-cpq", *where)
            code, out, _ = run(s, "ask", "what is a good net revenue retention", REVOPS_WIKI_CACHE="off")
            self.assertEqual(code, 0)
            self.assertIn("the full RevOps wiki", out.splitlines()[0])
            self.assertIn("metrics/net-revenue-retention.md", out)

    def test_works_when_nothing_can_be_written(self):
        s = os.path.join(SKILLS, "revops-renewals", "scripts", "wiki.py")
        blocked = os.path.join(self.tmp, "file")
        with open(blocked, "w"):
            pass
        code, out, err = run(s, "ask", "renewals worked late", REVOPS_WIKI_CACHE=blocked)
        self.assertEqual((code, err), (0, ""))
        self.assertIn("failure-modes/renewals-worked-late.md", out)


class Text(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.full = wiki.Full(AUDIT)

    def test_evidence_labels_match_the_audits(self):
        pages, errors = wiki_graph.load(self.full.w.root)
        self.assertEqual(errors, [])
        seen = 0
        for path, page in pages.items():
            if page["header"].get("type") not in ("Metric", "Failure Mode", "Funnel Area", "Template"):
                continue
            want = {k: v["label"] for k, v in build_audit_kit.evidence_map(pages, page).items()}
            for sid, label in re.findall(r"\[([a-z0-9-]+): ([a-z-]+)\]", self.full.page(path.lstrip("/"))["text"]):
                if sid in want:
                    self.assertEqual(label, want[sid], "%s %s" % (path, sid))
                    seen += 1
        self.assertGreater(seen, 1000)

    def test_links_become_pages_that_read_can_open(self):
        text = wiki.readable("metrics/a.md", "See [B](../areas/b.md#x), [top](#top) and [web](https://x.org/y).", None)
        self.assertEqual(text, "See B (areas/b.md), top and web (https://x.org/y).")

    def test_ask_reads_three_pages_and_lists_cases(self):
        lines, code = wiki.ask(self.full, "why do deals slip", [])
        self.assertEqual(code, 0)
        heads = [line for line in lines if re.match(r"# .+ \[.+\] .+\.md$", line)]
        self.assertEqual(len(heads), 3)
        self.assertFalse([h for h in heads if "[Case Study]" in h])
        self.assertTrue([line for line in lines if line.startswith("- cases/")])

    def test_ask_lists_the_metrics_of_the_top_failure_mode(self):
        lines, code = wiki.ask(self.full, "why do deals slip", [])
        self.assertEqual(code, 0)
        listed = [line.split()[1] for line in lines if line.startswith("- ")]
        self.assertEqual(len(listed), len(set(listed)))  # a linked metric already listed is not repeated
        at = [i for i, line in enumerate(lines) if line.startswith("# Metrics linked to failure-modes/")]
        self.assertEqual(len(at), 1)
        fm = "/" + lines[at[0]].rsplit(" ", 1)[1]
        want = {e["to"].lstrip("/") for e in self.full.w.edges
                if e["from"] == fm and e["rel"] in ("signalled_by", "fix_verified_by")}
        linked = [line.split()[1] for line in lines[at[0] + 1:] if line.startswith("- ")]
        self.assertTrue(linked)
        self.assertLessEqual(set(linked), want)
        self.assertEqual(wiki.Bundle(os.path.join(AUDIT, "..", "..", "revops-cpq", "references",
                                                  "wiki-pages.json")).linked("x.md", "signalled_by"), [])

    def test_ask_prints_the_section_that_matches_the_question(self):
        page = {"text": "## Definition\nA rate.\n\n## Maturity rubric\nLevel 1: renewals tracked in a spreadsheet.\n"}
        self.assertEqual(wiki.best_sections(page, wiki.words("renewal maturity"), 1), ["Maturity rubric"])
        self.assertEqual(wiki.best_sections(page, wiki.words("zebra"), 1), [])
        # A Funnel Area prints its first two sections, then the one the question is about.
        lines, code = wiki.ask(self.full, "renewals expansion maturity rubric levels", [])
        self.assertEqual(code, 0)
        self.assertIn("\n\n## Maturity rubric\n", "\n".join(lines))
        # A listed page names its best-matching section, which read --section prints.
        listed = [line for line in lines if line.startswith("- ") and " Best section: " in line]
        self.assertTrue(listed)
        path, sec = listed[0].split()[1], listed[0].rsplit(" Best section: ", 1)[1].rstrip(".")
        text, code = wiki.read(self.full, [path], sec)
        self.assertEqual(code, 0)
        self.assertIn("## " + sec + "\n", "\n".join(text))

    def test_unknown_page_and_no_match(self):
        lines, code = wiki.read(self.full, ["no-such-page-at-all"], None)
        self.assertEqual(code, 1)
        lines, code = wiki.read(self.full, ["NRR"], "Nope")
        self.assertEqual(code, 1)
        self.assertIn("Formula", lines[-1])
        self.assertEqual(run(os.path.join(AUDIT, "wiki.py"), "ask", " ? ")[0], 2)


if __name__ == "__main__":
    unittest.main()
