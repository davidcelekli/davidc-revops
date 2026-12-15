import unittest

import c_helpers as h  # makes the bench modules importable in unittest discovery
import wiki_questions


class WikiQuestionsTest(unittest.TestCase):
    def test_fixture_covers_all_skill_entry_points(self):
        skills = {p.parent.name for p in wiki_questions.SKILLS.glob("*/SKILL.md")}
        questions = wiki_questions.load_questions()
        self.assertEqual({q["skill"] for q in questions if q["skill"]}, skills)

    def test_routes_count_missing_attempts_and_repeated_reads(self):
        questions = wiki_questions.load_questions()[:2]
        case = questions[0]
        scored = wiki_questions.score(questions, {case["id"]: {
            "answer": "Example response.", "skill": case["skill"], "page_reads": case["pages"] * 2,
            "input_tokens": 100,
        }})
        self.assertEqual((scored["answered"], scored["routes_passed"]), (1, 1))
        self.assertEqual(scored["results"][0]["reads_beyond_reference"], len(case["pages"]))
        self.assertEqual(scored["measurements"]["input_tokens"], {"n": 1, "median": 100})
        self.assertEqual(scored["measurements"]["elapsed_s"], {"n": 0, "median": None})

    def test_missing_page_and_wrong_skill_cannot_pass(self):
        case = wiki_questions.load_questions()[0]
        trace = {"answer": "Example response.", "skill": case["skill"], "page_reads": []}
        self.assertEqual(wiki_questions.score([case], {case["id"]: trace})["routes_passed"], 0)
        trace.update(skill="revops-complete-audit", page_reads=case["pages"])
        self.assertEqual(wiki_questions.score([case], {case["id"]: trace})["routes_passed"], 0)


if __name__ == "__main__":
    unittest.main()
