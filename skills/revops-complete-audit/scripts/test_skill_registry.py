"""Static cohesion tests for references/skill-registry.json.

The registry, the wiki graph, the audit kit and the routing table in SKILL.md must agree. Tests
that need the sibling skills read the skills root from $REVOPS_SKILLS_ROOT and skip when it is
not set or not a folder.

    python3 -m unittest discover -s scripts
    REVOPS_SKILLS_ROOT=/path/to/skills python3 -m unittest discover -s scripts
"""

import json
import os
import re
import sys
import unittest

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import skill_evidence as se  # noqa: E402

ROOT = os.path.normpath(os.path.join(HERE, ".."))
REG = se.load_registry()


def _read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as fh:
        return fh.read()


GRAPH = json.loads(_read("references", "wiki", "graph.json"))
KIT = json.loads(_read("references", "audit-kit.json"))
SKILL_MD = _read("SKILL.md")
FM = {os.path.basename(n["path"])[:-3] for n in GRAPH["nodes"] if n["type"] == "Failure Mode"}
METRICS = {os.path.basename(n["path"])[:-3] for n in GRAPH["nodes"] if n["type"] == "Metric"}
QUESTIONS = {q["id"]: q for q in KIT["questions"]}
EXPECTED = {
    "revops-icp-scoring", "revops-lead-lifecycle", "revops-marketing-performance",
    "revops-stage-conversion", "revops-pipeline-health-forecast", "revops-win-loss",
    "revops-deal-desk", "revops-cpq", "revops-contract-extract", "revops-billing-collections",
    "revops-onboarding-support", "revops-renewals", "revops-territories", "revops-quota-capacity",
    "revops-crm-data-audit", "revops-call-notes-to-crm", "revops-board-deck-check", "revops-dashboards",
    "revops-deal-inspection", "revops-account-plays", "revops-partner-deals", "revops-outbound-compliance",
    "revops-feedback-themes",
}
LOCATE_KINDS = {"csv", "json", "json_list"}


def routing_table_skills():
    """Skill names in the 'When to use / when not' table (second column)."""
    sec = SKILL_MD.split("## When to use / when not", 1)[1].split("\n## ", 1)[0]
    names = set()
    for line in sec.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 2:
            names.update(re.findall(r"`(revops-[a-z0-9-]+)`", cells[1]))
    names.discard("revops-complete-audit")
    return names


def skills_root():
    r = os.environ.get(se.SKILLS_ROOT_ENV)
    return r if r and os.path.isdir(r) else None


class RegistryShape(unittest.TestCase):
    def test_all_eighteen_skills_once(self):
        names = [s["name"] for s in REG["skills"]]
        self.assertEqual(len(names), len(set(names)))
        self.assertEqual(set(names), EXPECTED)

    def test_command_placeholders_are_inputs(self):
        for s in REG["skills"]:
            if not s.get("command"):
                self.assertTrue(s.get("notes"), "%s: no command and no reason" % s["name"])
                continue
            keys = {i["key"] for i in s["inputs"]} | {"skill_dir", "out", "as_of"}
            used = set(se.PLACEHOLDER_RE.findall(s["command"]))
            self.assertLessEqual(used, keys, s["name"])
            self.assertIn("{out}", s["command"], s["name"])
            # every required input is outside an optional [ ] group
            required_part = re.sub(r"\[[^\]]*\]", "", s["command"])
            for i in s["inputs"]:
                if i["required"] and i["key"] in used:
                    self.assertIn("{%s}" % i["key"], required_part, "%s: %s" % (s["name"], i["key"]))
            # the template expands with only the required inputs
            vals = {i["key"]: "x" for i in s["inputs"] if i["required"]}
            vals.update(skill_dir="d", out="o")
            argv = se.build_argv(s["command"], vals)
            self.assertNotIn("--as-of", argv)

    def test_locates_are_well_formed(self):
        for s in REG["skills"]:
            for c in s.get("crosswalk", []):
                for key in ("locate", "ran"):
                    loc = c.get(key)
                    if loc is None:
                        continue
                    where = "%s %s %s" % (s["name"], c["check"], key)
                    self.assertIn(loc["kind"], LOCATE_KINDS, where)
                    self.assertTrue(loc["file"], where)
                    if loc["kind"] != "csv":
                        self.assertTrue(loc.get("path"), where)
                self.assertIn(c["locate"]["file"], s["outputs"],
                              "%s %s: locate file not in outputs" % (s["name"], c["check"]))


class Crosswalk(unittest.TestCase):
    def test_failure_mode_and_metric_slugs_exist_in_graph(self):
        for s in REG["skills"]:
            for c in s.get("crosswalk", []):
                self.assertTrue(c["failure_modes"], "%s %s maps no failure mode" % (s["name"], c["check"]))
                for f in c["failure_modes"]:
                    self.assertIn(f, FM, "%s %s: failure mode %s" % (s["name"], c["check"], f))
                for m in c.get("metrics", []):
                    self.assertIn(m, METRICS, "%s %s: metric %s" % (s["name"], c["check"], m))
        for x in REG["interview_only"]:
            self.assertIn(x["failure_mode"], FM)

    def test_measures_name_real_metrics_and_outputs(self):
        seen = set()
        for s in REG["skills"]:
            for m in s.get("measures", []):
                where = "%s %s" % (s["name"], m["metric"])
                self.assertIn(m["metric"], METRICS, where)
                self.assertIn(m["file"], s["outputs"], where)
                self.assertIn(m["kind"], ("json", "csv"), where)
                self.assertEqual(m["kind"] == "json", bool(m.get("path")), where)
                seen.add(m["metric"])
        for slug in ("net-revenue-retention", "gross-revenue-retention", "sales-velocity", "pipeline-per-sdr",
                     "contract-cycle-time", "customer-acquisition-cost"):
            self.assertIn(slug, seen)

    def test_every_failure_mode_is_covered_or_interview_only(self):
        covered = {f for s in REG["skills"] for c in s.get("crosswalk", []) for f in c["failure_modes"]}
        interview = {x["failure_mode"] for x in REG["interview_only"]}
        for x in REG["interview_only"]:
            self.assertGreater(len(x["reason"]), 20, x["failure_mode"])
        self.assertEqual(covered & interview, set(), "both mapped and interview-only")
        self.assertEqual(FM - covered - interview, set(), "wiki failure modes with no skill and no reason")

    def test_question_ids_exist_and_listen_for_the_mapped_failure(self):
        for s in REG["skills"]:
            for c in s.get("crosswalk", []):
                self.assertTrue(c["questions"], "%s %s answers no question" % (s["name"], c["check"]))
                for q in c["questions"]:
                    self.assertIn(q, QUESTIONS, "%s %s: %s" % (s["name"], c["check"], q))
                    self.assertFalse(QUESTIONS[q]["retired"], q)
                    listen = {os.path.basename(p)[:-3] for p in QUESTIONS[q]["listen_for"]}
                    self.assertTrue(listen & set(c["failure_modes"]),
                                    "%s %s: %s doesn't listen for %s" % (s["name"], c["check"], q, c["failure_modes"]))


class RoutingTable(unittest.TestCase):
    def test_registry_and_routing_table_agree(self):
        table = routing_table_skills()
        reg = {s["name"] for s in REG["skills"]}
        self.assertEqual(reg - table, set(), "in the registry, missing from the routing table")
        self.assertEqual(table - reg, set(), "in the routing table, missing from the registry")

    def test_skill_md_names_only_registry_skills(self):
        named = set(re.findall(r"`(revops-[a-z0-9-]+)`", SKILL_MD)) - {"revops-complete-audit"}
        self.assertEqual(named - {s["name"] for s in REG["skills"]}, set())


@unittest.skipUnless(skills_root(), "set %s to a skills folder to check the siblings" % se.SKILLS_ROOT_ENV)
class SiblingsInstalled(unittest.TestCase):
    def test_every_registry_skill_resolves(self):
        root = skills_root()
        missing = []
        for s in REG["skills"]:
            d, note = se.resolve_skill_dir(root, s)
            if d is None:
                missing.append("%s (%s)" % (s["name"], note))
            else:
                self.assertTrue(os.path.isfile(os.path.join(d, s["entrypoint"])), s["name"])
        self.assertEqual(missing, [])

    def test_in_repo_folders_match_registry_names(self):
        """Inside this repo the folders carry the registry names exactly (no fallback by entrypoint)."""
        repo_skills = os.path.normpath(os.path.join(ROOT, ".."))
        if os.path.normpath(skills_root()) != repo_skills:
            self.skipTest("skills root is not this repo's skills folder")
        folders = {d for d in os.listdir(repo_skills) if os.path.isfile(os.path.join(repo_skills, d, "SKILL.md"))}
        self.assertEqual({s["name"] for s in REG["skills"]} | {"revops-complete-audit"}, folders)

    def test_check_identifiers_are_real(self):
        root = skills_root()
        for s in REG["skills"]:
            d, _ = se.resolve_skill_dir(root, s)
            if d is None:
                continue
            for c in s.get("crosswalk", []):
                f = c.get("defined_at", "").split(":")[0]
                path = os.path.join(d, f)
                self.assertTrue(os.path.isfile(path), "%s %s: %s" % (s["name"], c["check"], f))
                with open(path, encoding="utf-8", errors="replace") as fh:
                    text = fh.read()
                self.assertIn(c["check"].rstrip("*"), text, "%s: check %r not in %s" % (s["name"], c["check"], f))


if __name__ == "__main__":
    unittest.main()
