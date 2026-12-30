"""Each SKILL.md is loaded whole every time its skill opens, so it stays short: the trigger, workflow, rules and
outputs. Detail lives in references/guide-*.md, which the body names and loads only when needed."""
import glob
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILLS = os.path.join(ROOT, "skills")
# complete-audit carries the routing table to every other skill and the plan-writing rules, so it gets more room.
LIMIT = {"revops-complete-audit": 2500}
DEFAULT_LIMIT = 2000


def names():
    return sorted(n for n in os.listdir(SKILLS) if os.path.isfile(os.path.join(SKILLS, n, "SKILL.md")))


def body(name):
    with open(os.path.join(SKILLS, name, "SKILL.md"), encoding="utf-8") as fh:
        return fh.read()


class SkillSize(unittest.TestCase):
    def test_body_stays_short(self):
        for n in names():
            words = len(body(n).split())
            self.assertLessEqual(words, LIMIT.get(n, DEFAULT_LIMIT),
                                 "%s: SKILL.md is %d words; move detail to references/guide-*.md" % (n, words))

    def test_every_guide_is_named_in_the_body(self):
        for n in names():
            text = body(n)
            for g in glob.glob(os.path.join(SKILLS, n, "references", "guide-*.md")):
                self.assertIn(os.path.basename(g), text, "%s: the body never says when to load %s" % (n, g))


if __name__ == "__main__":
    unittest.main()
