#!/usr/bin/env python3
"""Tests for check_shared_copies.py. Run: python3 -m unittest tools/test_check_shared_copies.py"""

import io
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import check_shared_copies as csc  # noqa: E402


def tree(root, files):
    for rel, text in files.items():
        path = os.path.join(root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as fh:
            fh.write(text)


def labels(skill, text):
    return {f"skills/{skill}/scripts/revops_labels.py": text}


class SharedCopies(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def main(self, *args):
        out = io.StringIO()
        with redirect_stdout(out):
            code = csc.main(["--root", self.root, *args])
        return code, out.getvalue()

    def test_identical_copies_pass(self):
        tree(self.root, {**labels("a", "X = 1\n"), **labels("b", "X = 1\n"), **labels("c", "X = 1\n")})
        code, out = self.main()
        self.assertEqual(code, 0)
        self.assertIn("3 identical copies", out)

    def test_a_drifted_copy_fails_and_is_named_with_a_diff(self):
        tree(self.root, {**labels("a", "X = 1\n"), **labels("b", "X = 1\n"), **labels("c", "X = 2\n")})
        code, out = self.main()
        self.assertEqual(code, 1)
        self.assertIn("differs", out)
        self.assertIn("skills/c/scripts/revops_labels.py", out)
        self.assertIn("-X = 1", out)
        self.assertIn("+X = 2", out)

    def test_sync_repairs_to_the_majority(self):
        tree(self.root, {**labels("a", "X = 1\n"), **labels("b", "X = 1\n"), **labels("c", "X = 2\n")})
        code, out = self.main("--sync")
        self.assertEqual(code, 0)
        self.assertIn("synced  skills/c/scripts/revops_labels.py", out)
        with open(os.path.join(self.root, "skills/c/scripts/revops_labels.py")) as fh:
            self.assertEqual(fh.read(), "X = 1\n")
        self.assertEqual(self.main()[0], 0)

    def test_sync_spreads_the_owner_s_copy_even_when_outvoted(self):
        owner = "skills/revops-complete-audit/scripts/case_match.py"
        tree(self.root, {owner: "NEW = 1\n", "skills/a/scripts/case_match.py": "OLD = 1\n",
                         "skills/b/scripts/case_match.py": "OLD = 1\n"})
        code, out = self.main("--sync")
        self.assertEqual(code, 0)
        self.assertNotIn(f"synced  {owner}", out)
        for rel in (owner, "skills/a/scripts/case_match.py", "skills/b/scripts/case_match.py"):
            with open(os.path.join(self.root, rel)) as fh:
                self.assertEqual(fh.read(), "NEW = 1\n", rel)

    def test_a_tie_has_no_majority_and_sync_refuses_to_guess(self):
        tree(self.root, {**labels("a", "X = 1\n"), **labels("b", "X = 2\n")})
        code, out = self.main("--sync")
        self.assertEqual(code, 1)
        self.assertIn("no majority version", out)
        with open(os.path.join(self.root, "skills/b/scripts/revops_labels.py")) as fh:
            self.assertEqual(fh.read(), "X = 2\n")

    def test_examples_are_searched_and_unrelated_names_ignored(self):
        tree(self.root, {"skills/d/scripts/push_to_redash.py": "a\n", "examples/d/push_to_redash.py": "b\n",
                         "skills/d/scripts/other.py": "c\n", "skills/e/scripts/other.py": "d\n"})
        code, out = self.main()
        self.assertEqual(code, 1)
        self.assertIn("push_to_redash.py", out)
        self.assertNotIn("other.py", out)

    def test_a_single_copy_is_not_a_group(self):
        tree(self.root, labels("a", "X = 1\n"))
        code, out = self.main()
        self.assertEqual(code, 0)
        self.assertEqual(out, "")

    def test_a_companion_name_is_grouped_only_beside_its_companion(self):
        tree(self.root, {"skills/a/scripts/date_order.py": "D\n", "skills/a/scripts/test_date_order.py": "T\n",
                         "skills/b/scripts/date_order.py": "D\n", "skills/b/scripts/test_date_order.py": "T\n",
                         "skills/c/scripts/test_date_order.py": "its own test\n"})
        code, out = self.main()
        self.assertEqual(code, 0)
        self.assertIn("test_date_order.py: 2 identical copies", out)
        tree(self.root, {"skills/b/scripts/test_date_order.py": "T, edited\n"})
        code, out = self.main()
        self.assertEqual(code, 1)
        self.assertIn("skills/b/scripts/test_date_order.py", out)
        self.assertNotIn("skills/c/", out)

    def test_the_repository_itself_has_no_drift(self):
        report = csc.run(csc.ROOT)
        self.assertEqual(report["drifted"], 0, report)
        self.assertTrue(any(g["name"] == "revops_labels.py" and g["copies"] >= 2 for g in report["groups"]))


if __name__ == "__main__":
    unittest.main()
