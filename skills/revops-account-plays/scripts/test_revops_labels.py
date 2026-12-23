#!/usr/bin/env python3
"""Tests for revops_labels.py, the shared module behind config "columns", "names" and --prep.

The same module and this test ship in every Python skill that uses it; the last test checks the copies in
this repo are identical. Run: python3 -m unittest test_revops_labels.py (from this folder)."""

import filecmp
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import revops_labels as rl  # noqa: E402

ALIASES = {"stage": ["stage", "deal_stage"], "employees": ["employees", "headcount"],
           "amount": ["amount", "deal_size"], "name": ["name", "opportunity_name"]}


def write(folder, name, text, mode="w"):
    path = os.path.join(folder, name)
    with open(path, mode, **({} if "b" in mode else {"encoding": "utf-8", "newline": ""})) as fh:
        fh.write(text)
    return path


class Check(unittest.TestCase):
    def test_split_keeps_label_keys_out_of_the_config(self):
        cfg, labels = rl.split({"seed": 1, "columns": {"A": "stage"}, "names": {"X": "Y"}})
        self.assertEqual(cfg, {"seed": 1})
        self.assertEqual(labels, {"columns": {"A": "stage"}, "names": {"X": "Y"}})

    def test_good_labels_pass(self):
        self.assertIsNone(rl.check({"columns": {"Opp Stage": "stage"}, "names": {"Tier 1": "Named"}},
                                   ALIASES, ("Tier 1", "Tier 2")))

    def test_problems_are_named(self):
        cases = [({"columns": []}, "columns must be an object"),
                 ({"columns": {"X": "nope"}}, "doesn't read"),
                 ({"names": {"Tier 9": "A"}}, "not a name this skill shows"),
                 ({"names": {"Tier 1": "  "}}, "non-empty"),
                 ({"names": {"Tier 1": "Top", "Tier 2": "top"}}, "used for both"),
                 # a name that is another standard name would make two groups read the same
                 ({"names": {"Tier 2": "Tier 1"}}, "standard name of 'Tier 1'")]
        for labels, words in cases:
            with self.subTest(labels=labels):
                self.assertIn(words, rl.check(labels, ALIASES, ("Tier 1", "Tier 2")))

    def test_renaming_a_name_to_itself_is_allowed(self):
        self.assertIsNone(rl.check({"names": {"Tier 1": "tier 1"}}, ALIASES, ("Tier 1",)))


class NamesText(unittest.TestCase):
    def test_all_names_change_at_once(self):
        n = rl.Names({"Tier 1": "Tier 2", "Tier 2": "Tier 1"})   # a swap never feeds itself
        self.assertEqual(n.text("Tier 1 then Tier 2"), "Tier 2 then Tier 1")

    def test_whole_names_only(self):
        n = rl.Names({"Tier 1": "Named"})
        self.assertEqual(n.text("Tier 1, Tier 10, Tier 1-based, xTier 1"), "Named, Tier 10, Tier 1-based, xTier 1")

    def test_joined_numbered_names(self):
        n = rl.Names({"Tier 1": "Named", "Tier 2": "Target"})
        self.assertEqual(n.text("Tier 1-2 share; Tier 1 or 2; Tier 1 and 2; Tier 2-3"),
                         "Named and Target share; Named or Target; Named and Target; Target and Tier 3")
        only_one = rl.Names({"Tier 1": "Named"})
        self.assertEqual(only_one.text("Tier 1 or 2"), "Named or Tier 2")
        self.assertEqual(rl.Names({"Tier 3": "Later"}).text("Tier 1-2; Tier 2-3"), "Tier 1-2; Tier 2 and Later")

    def test_longest_name_wins(self):
        n = rl.Names({"Tier 1": "Named", "Tier 1 and 2": "the outbound list"})   # set by the user: kept
        self.assertEqual(n.text("Tier 1 and 2 share"), "the outbound list share")

    def test_data_values_are_kept(self):
        n = rl.Names({"Tier 1": "Named"})
        keep = n.protected({"Tier 1 Capital", "Tier 1", "Acme"})
        self.assertEqual(keep, {"Tier 1 Capital"})   # an exact standard name is the skill's own word
        self.assertEqual(n.text("Tier 1: Tier 1 Capital", keep), "Named: Tier 1 Capital")

    def test_cells_map_exactly_and_back(self):
        n = rl.Names({"Tier 1": "Named"})
        self.assertEqual(n.cell("Tier 1"), "Named")
        self.assertEqual(n.cell("Tier 1 Capital"), "Tier 1 Capital")
        self.assertEqual(n.cell_back("Named"), "Tier 1")
        self.assertEqual(n.cell(3), 3)

    def test_no_names_changes_nothing(self):
        n = rl.Names({})
        self.assertFalse(n)
        self.assertEqual(n.text("Tier 1"), "Tier 1")
        self.assertEqual(n.protected({"Tier 1 Capital"}), set())


class Columns(unittest.TestCase):
    def test_the_users_column_wins_over_an_alias(self):
        got = rl.pick_columns(["stage", "opp_stage"], ALIASES, {"columns": {"Opp Stage": "stage"}})
        self.assertEqual(got["stage"], "opp_stage")

    def test_suggestions(self):
        self.assertEqual(rl.suggest("emp", ALIASES), "employees")            # abbreviation
        self.assertEqual(rl.suggest("opp_stage", ALIASES), "stage")          # ends with an alias
        self.assertEqual(rl.suggest("deal_sizes", ALIASES), "amount")        # close spelling
        self.assertIsNone(rl.suggest("favourite_colour", ALIASES))
        # a field already read from another column is never proposed
        self.assertIsNone(rl.suggest("opp_stage", ALIASES, taken={"stage"}))


class Profile(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def test_profile_proposes_headers_as_written_and_lists_label_values(self):
        rows = "Opportunity Name,Opp Stage,Amount\n" + "".join(
            f"Deal {i},{'Signed' if i % 3 == 0 else 'Open'},{i * 100}\n" for i in range(30))
        prof, cols = rl.profile({"deals": write(self.d, "d.csv", rows)}, ALIASES, {})
        self.assertEqual(cols, {"Opp Stage": "stage"})
        self.assertEqual(prof["deals"]["values"]["stage"], {"Open": 20, "Signed": 10})
        self.assertNotIn("amount", prof["deals"]["values"])   # numbers are not labels
        self.assertNotIn("name", prof["deals"]["values"])     # 30 different names are not labels

    def test_unreadable_files_raise_prep_error(self):
        cases = [write(self.d, "nul.csv", b"a,b\n\x00\x01,2\n", "wb"),
                 write(self.d, "bad.xlsx", "not a workbook"),
                 os.path.join(self.d, "missing.csv")]
        for path in cases:
            with self.subTest(path=os.path.basename(path)):
                with self.assertRaises(rl.PrepError) as e:
                    rl.profile({"f": path}, ALIASES, {})
                self.assertNotIn(self.d, str(e.exception))   # the file name, never the folder

    def test_write_prep_flags_empty_files(self):
        prof, _ = rl.profile({"deals": write(self.d, "e.csv", "stage,amount\n")}, ALIASES, {})
        out = rl.write_prep(os.path.join(self.d, "prep"), "skill", prof, {}, [])
        self.assertEqual(out["to_confirm"], 1)
        with open(os.path.join(self.d, "prep", "prep.md"), encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn("e.csv has no rows", text)
        self.assertIn("is not followed", text)
        with open(os.path.join(self.d, "prep", "config.proposed.json"), encoding="utf-8") as fh:
            self.assertEqual(json.load(fh), {})


class Copies(unittest.TestCase):
    def test_every_copy_in_the_repo_is_identical(self):
        skills = os.path.normpath(os.path.join(HERE, "..", ".."))
        copies = [os.path.join(skills, s, "scripts", f) for s in sorted(os.listdir(skills))
                  for f in ("revops_labels.py", "test_revops_labels.py")
                  if os.path.isfile(os.path.join(skills, s, "scripts", f))]
        if len(copies) < 4:
            self.skipTest("installed on its own: no sibling skills to compare with")
        for f in ("revops_labels.py", "test_revops_labels.py"):
            group = [c for c in copies if c.endswith(os.sep + f)]
            for c in group[1:]:
                with self.subTest(copy=c):
                    self.assertTrue(filecmp.cmp(group[0], c, shallow=False), f"{c} differs from {group[0]}")


if __name__ == "__main__":
    unittest.main()
