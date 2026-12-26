"""Lane C: bench/wiki_search_recall.py, the deterministic search-recall ratchet on the practitioner questions."""
import json
import tempfile
import unittest
from pathlib import Path

import c_helpers as h  # noqa: F401  makes the bench modules importable in unittest discovery
import wiki_search_recall as sr


class FakeWiki:
    def __init__(self, answers):
        self.answers = answers

    def search(self, question, limit=10):
        return [{"path": p} for p in self.answers.get(question, [])][:limit]


QUESTIONS = [{"id": "q1", "question": "one", "pages": ["a.md", "b.md"]},
             {"id": "q2", "question": "two", "pages": ["c.md"]}]


class SearchRecallTest(unittest.TestCase):
    def test_ranks_and_totals(self):
        ranks = sr.measure(QUESTIONS, FakeWiki({"one": ["x.md", "a.md"], "two": ["c.md"]}), limit=10)
        self.assertEqual(ranks, {"q1": {"a.md": 2, "b.md": None}, "q2": {"c.md": 1}})
        t = sr.totals(ranks)
        self.assertEqual((t["pages"], t["pages_found"], t["questions_complete"]), (3, 2, 1))
        self.assertEqual(t["mrr"], round((1 / 2 + 1) / 2, 3))
        self.assertEqual((t["pages_found_top5"], t["page_recall_top5"]), (2, round(2 / 3, 3)))

    def test_top5_counts_only_ranks_up_to_five(self):
        t = sr.totals({"q1": {"a.md": 5, "b.md": 6}, "q2": {"c.md": None}})
        self.assertEqual((t["pages_found"], t["pages_found_top5"]), (2, 1))

    def test_limit_cuts_results(self):
        ranks = sr.measure(QUESTIONS, FakeWiki({"one": ["x.md", "a.md"]}), limit=1)
        self.assertEqual(ranks["q1"], {"a.md": None, "b.md": None})

    def test_compare_reports_lost_pages_and_removed_questions_not_new_ones(self):
        baseline = {"found": {"q1": ["a.md"], "q2": ["c.md"], "gone": ["z.md"]}}
        ranks = {"q1": {"a.md": None, "b.md": 3}, "q2": {"c.md": 1}, "new": {"n.md": None}}
        problems, new = sr.compare(baseline, ranks)
        self.assertEqual(problems, ["gone: question removed (run record if that was intended)",
                                    "q1: no longer finds a.md"])
        self.assertEqual(new, ["new"])

    def test_record_refuses_to_lose_pages_without_allow_loss(self):
        with tempfile.TemporaryDirectory() as d:
            qpath, bpath = Path(d) / "q.json", Path(d) / "b.json"
            qpath.write_text(json.dumps([{"id": "q1", "question": "net revenue retention", "skill": None,
                                          "pages": ["metrics/net-revenue-retention.md"], "review": "r"}]))
            bpath.write_text(json.dumps({"schema": sr.SCHEMA, "limit": 10, "totals": {"pages_found": 1},
                                         "found": {"q1": ["metrics/not-a-real-page.md"]}}))
            args = ["--questions", str(qpath), "--baseline", str(bpath)]
            self.assertEqual(sr.main(["record", *args]), 1)
            self.assertEqual(sr.main(["check", *args]), 1)
            self.assertEqual(sr.main(["record", "--allow-loss", *args]), 0)
            self.assertEqual(sr.main(["check", *args]), 0)

    def test_the_committed_baseline_holds(self):
        self.assertEqual(sr.main(["check"]), 0)

    def test_the_committed_holdout_baseline_holds(self):
        self.assertEqual(sr.main(["check", "--holdout"]), 0)

    def test_the_second_holdout_baseline_holds(self):
        self.assertEqual(sr.main(["check", "--holdout2"]), 0)

    def test_the_holdouts_share_no_question_or_id_with_the_main_set_or_each_other(self):
        sets = [sr.load_questions(p) for p in (sr.QUESTIONS, sr.HOLDOUT, sr.HOLDOUT2)]
        self.assertGreaterEqual(min(len(s) for s in sets[1:]), 40)
        for i in range(3):
            for j in range(i + 1, 3):
                a, b = sets[i], sets[j]
                self.assertFalse({q["question"].strip().lower() for q in a} & {q["question"].strip().lower() for q in b})
                self.assertFalse({q["id"] for q in a} & {q["id"] for q in b})


if __name__ == "__main__":
    unittest.main()
