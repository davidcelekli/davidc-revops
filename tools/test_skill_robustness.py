#!/usr/bin/env python3
"""Tests for tools/skill_robustness.py and tools/mutation_test.py (the parts that don't run skills)."""
import ast
import csv
import os
import random
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mutation_test as M  # noqa: E402
import skill_robustness as R  # noqa: E402


def write(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerows(rows)


def read(path, encoding="utf-8-sig"):
    with open(path, newline="", encoding=encoding) as fh:
        return list(csv.reader(fh))


class Normalise(unittest.TestCase):
    def test_every_written_form_of_the_run_folder_is_replaced(self):
        root = "/tmp/x/a/out"
        data = b'{"p": "/tmp/x/a/out/s/main", "q": "tmp/x/a/out/s/main"}'
        self.assertEqual(R.normalise(data, [root]), b'{"p": "<RUN>/s/main", "q": "<RUN>/s/main"}')

    def test_a_longer_root_is_replaced_before_a_shorter_one_inside_it(self):
        self.assertEqual(R.normalise(b"/t/a/out/x", ["/t/a", "/t/a/out"]), b"<RUN>/x")

    def test_elapsed_time_fields_are_ignored(self):
        self.assertEqual(R.normalise(b'{"ms": 4253, "n": 2}', []), R.normalise(b'{"ms": 3787, "n": 2}', []))

    def test_a_real_difference_survives(self):
        self.assertNotEqual(R.normalise(b"/r/1/v=1.0", ["/r/1"]), R.normalise(b"/r/2/v=1.1", ["/r/2"]))


class Fuzz(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "deals.csv")
        self.rows = [["deal_id", "account_name", "amount", "close_date"]] + \
                    [[f"D{i}", f"Acme {i}", str(1000 * i), f"2026-0{1 + i % 9}-1{i % 9}"] for i in range(40)]

    def tearDown(self):
        self.tmp.cleanup()

    def fuzzed(self, seed):
        write(self.path, self.rows)
        desc = R.fuzz_csv(self.path, random.Random(seed))
        with open(self.path, "rb") as fh:
            return desc, fh.read()

    def test_the_same_seed_gives_the_same_file(self):
        self.assertEqual(self.fuzzed(7), self.fuzzed(7))

    def test_different_seeds_give_different_files(self):
        self.assertNotEqual(self.fuzzed(7)[1], self.fuzzed(8)[1])

    def test_the_result_is_still_a_readable_csv_in_the_encoding_it_names(self):
        for seed in range(30):
            desc, raw = self.fuzzed(seed)
            text = raw.decode(desc["encoding"])
            self.assertTrue(list(csv.reader(text.splitlines())), seed)

    def test_a_file_in_another_encoding_is_left_alone(self):
        with open(self.path, "wb") as fh:
            fh.write("id,name\n1,Caf\xe9\n".encode("cp1252"))
        self.assertIsNone(R.fuzz_csv(self.path, random.Random(1)))

    def test_excel_serial_dates_are_excel_day_numbers(self):
        self.assertEqual(R.excel_serial("2026-01-01"), "46023")
        self.assertEqual(R.excel_serial("1900-03-01"), "61")

    def test_bad_json_finds_nan_and_infinity_only(self):
        with tempfile.TemporaryDirectory() as d:
            for name, body in (("ok.json", '{"a": 1.5}'), ("nan.json", '{"a": NaN}'), ("inf.json", '[-Infinity]'),
                               ("run.json", '{"a": NaN}')):
                with open(os.path.join(d, name), "w") as fh:
                    fh.write(body)
            self.assertEqual(sorted(b.split(":")[0] for b in R.bad_json(d)), ["inf.json", "nan.json"])


class KnockOn(unittest.TestCase):
    def test_a_traceback_through_a_skill_counts(self):
        trace = f'Traceback (most recent call last):\n  File "{R.SKILLS_DIR}/revops-x/scripts/x.py", line 3, in f\nKeyError'
        self.assertTrue(R.in_skill_code(trace))

    def test_a_node_stack_through_a_skill_counts(self):
        self.assertTrue(R.in_skill_code(f"Error: x\n    at parse ({R.SKILLS_DIR}/revops-cpq/scripts/a.ts:4:9)"))

    def test_a_bench_helper_reached_through_skills_dot_dot_does_not(self):
        trace = f'File "{R.SKILLS_DIR}/../bench/gen/ext/service_steps.py", line 22, in rows\nFileNotFoundError'
        self.assertFalse(R.in_skill_code(trace))


class Scale(unittest.TestCase):
    def test_copies_join_across_files_and_are_not_duplicates(self):
        with tempfile.TemporaryDirectory() as d:
            acc, opp = os.path.join(d, "accounts.csv"), os.path.join(d, "opportunities.csv")
            write(acc, [["Account ID", "Account Name", "Domain"], ["A1", "Acme", "acme.com"]])
            write(opp, [["opportunity_id", "account_id", "amount", "Owner Email"], ["O1", "A1", "500", "jo@acme.com"]])
            self.assertEqual(R.scale_csv(acc, 3), 3)
            self.assertEqual(R.scale_csv(opp, 3), 3)
            accs, opps = read(acc)[1:], read(opp)[1:]
            self.assertEqual({r[0] for r in accs}, {r[1] for r in opps})
            self.assertEqual(len({r[1] for r in accs}), 3)
            self.assertEqual(len({r[2] for r in accs}), 3)
            self.assertEqual([r[2] for r in opps], ["500"] * 3)
            self.assertEqual(opps[2][3], "jo@acme-r2.com")

    def test_copy_values(self):
        self.assertEqual(R.copy_value("https://www.acme.co.uk", "domain", 4), "https://www.acme-r4.co.uk")
        self.assertEqual(R.copy_value("ACC-1", "id", 2), "ACC-1-r2")
        self.assertEqual(R.copy_value("Acme Inc", "name", 2), "Acme Inc R2")


SOURCE = '''
import argparse

def grade(x, limit):
    if x >= limit and x > 0:
        return x + 1
    return 0

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", default=3)
    print(grade(1 < 2, 5))
'''


class Mutation(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "grade.py")
        with open(self.path, "w") as fh:
            fh.write(SOURCE)

    def tearDown(self):
        self.tmp.cleanup()

    def test_candidates_cover_the_operators_and_skip_the_main_block(self):
        found = {(line, desc) for _i, _k, line, desc in M.candidates(self.path)}
        self.assertIn((5, "GtE -> Gt"), found)
        self.assertIn((5, "Gt -> GtE"), found)
        self.assertIn((5, "And -> Or"), found)
        self.assertIn((5, "condition negated"), found)
        self.assertIn((6, "Add -> Sub"), found)
        self.assertIn((7, "0 -> 1"), found)
        self.assertFalse([f for f in found if f[0] >= 9], "the __main__ block is not mutated")

    def test_each_mutant_parses_and_changes_behaviour_or_text(self):
        original = ast.unparse(ast.parse(SOURCE))
        for index, kind, line, desc in M.candidates(self.path):
            mutated = M.mutate_source(self.path, index, kind)
            ast.parse(mutated)
            self.assertNotEqual(mutated, original, f"{line} {desc}")

    def test_a_mutant_actually_breaks_the_function(self):
        cand = next(c for c in M.candidates(self.path) if c[3] == "Add -> Sub")
        env = {}
        exec(compile(M.mutate_source(self.path, cand[0], cand[1]), "m", "exec"), env)
        self.assertEqual(env["grade"](5, 3), 4)

    def test_string_concatenation_is_not_swapped(self):
        with open(self.path, "w") as fh:
            fh.write('def f(a):\n    return "x" + a + f"{a}"\n')
        self.assertFalse([c for c in M.candidates(self.path) if c[3] == "Add -> Sub"])

    def test_the_copy_keeps_a_skill_s_own_bench_folder(self):
        # partner-deals' tests read skills/revops-partner-deals/bench; only the repo's own bench/ and out/ are left out.
        with tempfile.TemporaryDirectory() as t:
            M.copy_repo(os.path.join(t, "r"))
            self.assertTrue(os.path.isdir(os.path.join(t, "r", "skills", "revops-partner-deals", "bench")))
            self.assertFalse(os.path.exists(os.path.join(t, "r", "bench")))

    def test_shared_helpers_and_tests_are_never_mutated(self):
        scripts = os.path.join(self.tmp.name, "scripts")
        os.makedirs(scripts)
        for n in ("main.py", "test_main.py", "revops_labels.py", "notes.txt"):
            open(os.path.join(scripts, n), "w").close()
        self.assertEqual([os.path.basename(p) for p in M.skill_scripts(self.tmp.name)], ["main.py"])


if __name__ == "__main__":
    unittest.main()
