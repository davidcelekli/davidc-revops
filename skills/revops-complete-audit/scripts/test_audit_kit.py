"""Tests for build_audit_kit.py and run_audit.py.

Run from the skill folder: python3 -m pytest -q scripts   or   python3 -m unittest discover -s scripts
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_audit_kit as bk  # noqa: E402
import run_audit as ra  # noqa: E402

SKILL = os.path.normpath(os.path.join(HERE, ".."))
REAL_KIT = os.path.join(SKILL, "references", "audit-kit.json")
EXAMPLES = os.path.join(SKILL, "examples")

# ------------------------------------------------------------------ a small wiki to test against

FIXTURE = {
    "stages/one.md": """---
type: Stage
title: "Stage one"
x-revops-order: 1
---
## Summary
x
""",
    "segments/smb.md": "---\ntype: Segment\ntitle: \"SMB\"\ntags: [segment, size]\n---\n## Definition\nx\n",
    "segments/enterprise.md": "---\ntype: Segment\ntitle: \"Enterprise\"\ntags: [segment, size]\n---\n## Definition\nx\n",
    "segments/plg.md": "---\ntype: Segment\ntitle: \"PLG\"\ntags: [segment, motion]\n---\n## Definition\nx\n",
    "sources/survey.md": "---\ntype: Source\ntitle: \"A survey\"\nx-revops-evidence: survey\n---\n## What it is\nx\n",
    "roles/ops.md": "---\ntype: Role\ntitle: \"Ops lead\"\n---\n## Summary\nx\n",
    "metrics/win-rate.md": "---\ntype: Metric\ntitle: \"Win rate\"\n---\n## Definition\nx\n",
    "metrics/push-rate.md": "---\ntype: Metric\ntitle: \"Push rate\"\n---\n## Definition\nx\n",
    "areas/sales.md": """---
type: Funnel Area
title: "Sales"
sources:
  - { id: s1, resource: /sources/survey.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: part_of, to: /stages/one.md }
  - { rel: owned_by, to: /roles/ops.md }
---
## Summary
x
## Auditor questions

- **SAL-Q01** Do you have a CRM pipeline?
  - Listen for: [Big leak](../failure-modes/big-leak.md)
- **SAL-Q02** Enterprise only question
  that wraps onto a second line.
  - Ask if: [Enterprise](../segments/enterprise.md)
  - Listen for: [Small slip](../failure-modes/small-slip.md)
- **SAL-Q03** Skipped for SMB.
  - Skip if: [SMB](../segments/smb.md)
  - Listen for: [Slow fix](../failure-modes/slow-fix.md)
- **SAL-Q04** Depends on Q01.
  - Skip if: SAL-Q01 found no CRM pipeline.
  - Listen for: [Big leak](../failure-modes/big-leak.md), [Small slip](../failure-modes/small-slip.md)
  - Follow-up: if "none", ask SAL-Q02.
- **SAL-Q05** PLG only.
  - Ask if: [PLG](../segments/plg.md)
  - Listen for: [Slow fix](../failure-modes/slow-fix.md)

## Maturity rubric

- **0 — None:** nothing written.[^unsourced]
- **1 — Informal:** habits only.[^s1]
- **2 — Written:** written down.[^s1]
- **3 — Enforced:** the CRM enforces it.[^s1]
- **4 — Managed:** reviewed and improved.[^s1]

[^s1]: A survey.
[^unsourced]: needs a source.
""",
    "connective/pipeline.md": """---
type: Connective Topic
title: "Pipeline"
x-revops-relations:
  - { rel: part_of, to: /stages/one.md }
---
## Summary
x
## Auditor questions

- **PIP-Q01** Who owns stages?
  - Listen for: [Slow fix](../failure-modes/slow-fix.md)
""",
    "failure-modes/big-leak.md": """---
type: Failure Mode
title: "Big leak"
description: "Money is lost."
x-revops-severity: high
x-revops-effort: S
sources:
  - { id: s1, resource: /sources/survey.md }
x-revops-relations:
  - { rel: occurs_in, to: /areas/sales.md }
  - { rel: signalled_by, to: /metrics/push-rate.md }
  - { rel: fix_verified_by, to: /metrics/win-rate.md }
  - { rel: causes, to: /failure-modes/small-slip.md }
---
## What happens
x
## Fix

- Lock the field.[^s1]
- Review weekly, see [Pipeline](../connective/pipeline.md).[^s1]
- Owner: the [Ops lead](../roles/ops.md).
- Common snag: people work around it.

[^s1]: A survey.
""",
    "failure-modes/small-slip.md": """---
type: Failure Mode
title: "Small slip"
x-revops-severity: medium
x-revops-effort: S
sources:
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: occurs_in, to: /areas/sales.md }
  - { rel: signalled_by, to: /metrics/push-rate.md }
---
## Fix

Write the rule down.[^unsourced] Owner: RevOps.
""",
    "failure-modes/slow-fix.md": """---
type: Failure Mode
title: "Slow fix"
x-revops-severity: high
x-revops-effort: L
x-revops-relations:
  - { rel: occurs_in, to: /connective/pipeline.md }
---
## Fix

- Rebuild the model.
""",
    "templates/rules.md": """---
type: Template
title: "Rule catalogue"
x-revops-relations:
  - { rel: implements, to: /failure-modes/big-leak.md }
---
## Purpose
x
""",
    "cases/leak-case.md": """---
type: Case Study
title: "A leak case"
x-revops-relations:
  - { rel: illustrates, to: /failure-modes/big-leak.md }
---
## Situation
x
""",
}


def make_wiki(root):
    for rel, text in FIXTURE.items():
        path = os.path.join(root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)


def run(script, *args):
    return subprocess.run([sys.executable, os.path.join(HERE, script)] + list(args),
                          capture_output=True, text=True)


class Fixture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.wiki = os.path.join(self.tmp, "skill", "references", "wiki")
        self.refs = os.path.join(self.tmp, "skill", "references")
        make_wiki(self.wiki)
        self.kit = bk.build_kit(self.wiki)
        self.K = ra.Kit(self.kit)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def write_json(self, name, data):
        path = os.path.join(self.tmp, name)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(data, fh)
        return path

    def build_files(self):
        p = run("build_audit_kit.py", "--root", self.wiki, "--out-dir", self.refs)
        self.assertEqual(p.returncode, 0, p.stderr)
        return os.path.join(self.refs, bk.KIT_NAME)


class Generation(Fixture):
    def test_parses_questions_conditions_and_rubric(self):
        q = {x["id"]: x for x in self.kit["questions"]}
        self.assertEqual(len(q), 6)
        self.assertEqual(q["SAL-Q02"]["text"], "Enterprise only question that wraps onto a second line.")
        self.assertEqual(q["SAL-Q02"]["ask_if"], ["/segments/enterprise.md"])
        self.assertEqual(q["SAL-Q03"]["skip_if"]["segments"], ["/segments/smb.md"])
        self.assertEqual(q["SAL-Q04"]["skip_if"]["questions"], ["SAL-Q01"])
        self.assertEqual(q["SAL-Q04"]["follow_up_questions"], ["SAL-Q02"])
        self.assertEqual(q["SAL-Q04"]["stage"], "/stages/one.md")
        self.assertEqual(q["PIP-Q01"]["page"], "/connective/pipeline.md")
        sales = next(t for t in self.kit["topics"] if t["code"] == "SAL")
        self.assertEqual([r["level"] for r in sales["rubric"]], [0, 1, 2, 3, 4])
        self.assertTrue(sales["rubric"][0]["unsourced"])
        self.assertIn("[s1: survey]", sales["rubric"][1]["text"])

    def test_failure_mode_fields(self):
        f = {x["slug"]: x for x in self.kit["failure_modes"]}
        leak = f["big-leak"]
        self.assertEqual((leak["severity"], leak["effort"]), ("high", "S"))
        self.assertEqual([m["path"] for m in leak["signalled_by"]], ["/metrics/push-rate.md"])
        self.assertEqual([m["path"] for m in leak["fix_verified_by"]], ["/metrics/win-rate.md"])
        self.assertEqual([s["text"] for s in leak["fix_summary"]],
                         ["Lock the field.[s1: survey]",
                          "Review weekly, see Pipeline (references/wiki/connective/pipeline.md).[s1: survey]"])
        self.assertEqual(leak["owner"]["roles"], ["/roles/ops.md"])
        self.assertEqual([r["path"] for r in leak["owner_roles_from_areas"]], ["/roles/ops.md"])
        self.assertEqual([t["path"] for t in leak["templates"]], ["/templates/rules.md"])
        self.assertEqual([c["path"] for c in leak["cases"]], ["/cases/leak-case.md"])
        self.assertEqual(leak["questions"], ["SAL-Q01", "SAL-Q04"])
        slip = f["small-slip"]
        self.assertEqual(slip["owner"]["text"], "Owner: RevOps.")
        self.assertTrue(slip["fix_summary"][0]["unsourced"])
        self.assertIn("fix_verified_by", slip["gaps"])

    def test_generation_is_deterministic(self):
        a, _ = bk.expected(self.wiki)
        b, _ = bk.expected(self.wiki)
        self.assertEqual(a, b)
        text = a[bk.KIT_NAME] + a[bk.BANK_NAME]
        self.assertNotIn(self.tmp, text)
        self.assertNotRegex(text, r"\d{4}-\d{2}-\d{2}T\d{2}:")

    def test_check_detects_stale_files(self):
        self.build_files()
        self.assertEqual(run("build_audit_kit.py", "--root", self.wiki, "--out-dir", self.refs,
                             "--check").returncode, 0)
        page = os.path.join(self.wiki, "areas", "sales.md")
        with open(page, encoding="utf-8") as fh:
            text = fh.read()
        with open(page, "w", encoding="utf-8") as fh:
            fh.write(text.replace("Do you have a CRM pipeline?", "Is there a CRM pipeline?"))
        p = run("build_audit_kit.py", "--root", self.wiki, "--out-dir", self.refs, "--check")
        self.assertEqual(p.returncode, 1)
        self.assertIn("out of date", p.stdout)

    def test_check_fails_when_files_missing(self):
        p = run("build_audit_kit.py", "--root", self.wiki, "--out-dir", os.path.join(self.tmp, "none"),
                "--check")
        self.assertEqual(p.returncode, 1)


class Planning(Fixture):
    def plan(self, segments, answers=None, skip=None):
        prof = {"segments": segments}
        if skip:
            prof["skip_questions"] = skip
        segs, axes, prof = ra.read_profile(self.K, prof)
        return {p["id"]: p for p in ra.plan_questions(self.K, segs, axes, prof, answers)}

    def test_ask_if_and_skip_if_segments(self):
        p = self.plan({"size": "smb", "motion": "plg"})
        self.assertEqual(p["SAL-Q02"]["status"], "skip")   # Ask if enterprise only
        self.assertEqual(p["SAL-Q03"]["status"], "skip")   # Skip if SMB
        self.assertEqual(p["SAL-Q05"]["status"], "ask")    # Ask if PLG
        self.assertEqual(p["SAL-Q01"]["status"], "ask")    # no conditions
        p = self.plan({"size": "enterprise", "motion": "plg"})
        self.assertEqual(p["SAL-Q02"]["status"], "ask")
        self.assertEqual(p["SAL-Q03"]["status"], "ask")

    def test_unknown_axis_keeps_question_with_note(self):
        p = self.plan({"size": "smb"})
        self.assertEqual(p["SAL-Q05"]["status"], "ask")
        self.assertTrue(any("motion" in n for n in p["SAL-Q05"]["notes"]))

    def test_skip_if_question_condition(self):
        p = self.plan({"size": "enterprise"})
        self.assertEqual(p["SAL-Q04"]["status"], "ask")
        self.assertTrue(any(n.startswith("conditional") for n in p["SAL-Q04"]["notes"]))
        p = self.plan({"size": "enterprise"}, {"SAL-Q01": {"skip_condition_met": True}})
        self.assertEqual(p["SAL-Q04"]["status"], "skip")

    def test_manual_skip(self):
        p = self.plan({"size": "enterprise"}, skip={"SAL-Q01": "already covered"})
        self.assertEqual(p["SAL-Q01"]["status"], "skip")

    def test_bad_profile(self):
        for prof, msg in (({"segments": {"size": "plg"}}, "motion segment, not size"),
                          ({"segments": {"colour": "red"}}, "unknown segment axis"),
                          ({"segments": {"size": "giant"}}, "unknown size segment"),
                          ({"segments": {}}, "'segments' must be"),
                          ({"segments": {"size": "smb"}, "extra": 1}, "unknown key")):
            with self.assertRaises(ra.InputError) as cm:
                ra.read_profile(self.K, prof)
            self.assertIn(msg, " ".join(cm.exception.errors))


class Scoring(Fixture):
    def report(self, answers, maturity=None, scope=None):
        segs, axes, prof = ra.read_profile(self.K, {"segments": {"size": "enterprise"}})
        a, m = ra.read_answers(self.K, {"answers": answers, "maturity": maturity or {}})
        return ra.build_report(self.K, segs, axes, prof, a, m, "2026-12-11", scope)

    def test_scope_excludes_findings_and_scores_from_reused_answers(self):
        r = self.report({"SAL-Q01": {"answer": "no", "heard": ["big-leak"]}},
                        {"sales": 2}, scope={2})
        self.assertEqual(r["coverage"]["answered"], 0)
        self.assertEqual(r["findings"], [])
        self.assertEqual(r["areas"], [])
        self.assertEqual(r["stages"], [])
        self.assertFalse(any("finding" in step for phase in r["plan_30_60_90"] for step in phase["steps"]))
        self.assertEqual(r["warnings"], ["Answers outside the audit scope were excluded: SAL-Q01",
                                         "Maturity scores outside the audit scope were excluded: Sales"])

        r = self.report({"SAL-Q01": {"answer": "no", "heard": ["big-leak"]}},
                        {"sales": 2}, scope={1})
        self.assertEqual(r["coverage"]["answered"], 1)
        self.assertEqual([f["title"] for f in r["findings"]], ["Big leak"])
        self.assertEqual(r["stages"][0]["mean_level"], 2.0)

    def test_ranking_severity_times_inverse_effort(self):
        r = self.report({
            "SAL-Q01": {"answer": "no", "heard": ["big-leak"]},
            "SAL-Q02": {"answer": "x", "heard": ["small-slip"]},
            "PIP-Q01": {"answer": "y", "heard": ["slow-fix"]},
        })
        self.assertEqual([f["title"] for f in r["findings"]], ["Big leak", "Small slip", "Slow fix"])
        self.assertEqual([f["score"] for f in r["findings"]], [9, 6, 3])
        leak = r["findings"][0]
        self.assertEqual(leak["leads_to"], [{"path": "references/wiki/failure-modes/small-slip.md",
                                             "title": "Small slip", "found": True}])
        days = {p["window"]: p["steps"] for p in r["plan_30_60_90"]}
        self.assertIn("Big leak", [s.get("finding") for s in days["Days 1-30"]])
        self.assertIn("Slow fix", [s.get("finding") for s in days["Days 61-90"]])

    def test_equal_scores_break_ties_by_downstream_causes(self):
        # high/M and medium/S both score 6; only the second causes nothing downstream
        kit = json.loads(json.dumps(self.kit))
        for f in kit["failure_modes"]:
            if f["slug"] == "small-slip":
                f["causes"] = ["/failure-modes/slow-fix.md"]
            if f["slug"] == "big-leak":
                f["effort"], f["causes"] = "M", []
        K = ra.Kit(kit)
        segs, axes, prof = ra.read_profile(K, {"segments": {"size": "enterprise"}})
        a, m = ra.read_answers(K, {"answers": {"SAL-Q04": {"answer": "x", "heard": ["big-leak", "small-slip"]}}})
        r = ra.build_report(K, segs, axes, prof, a, m)
        self.assertEqual([f["score"] for f in r["findings"]], [6, 6])
        self.assertEqual(r["findings"][0]["title"], "Small slip")

    def test_higher_score_ranks_first(self):
        r = self.report({"SAL-Q04": {"answer": "x", "heard": ["small-slip", "big-leak"]}})
        self.assertEqual(r["findings"][0]["title"], "Big leak")

    def test_thirty_day_cap_moves_overflow_to_sixty(self):
        saved, ra.MAX_30 = ra.MAX_30, 1
        try:
            r = self.report({"SAL-Q04": {"answer": "x", "heard": ["small-slip", "big-leak"]}})
        finally:
            ra.MAX_30 = saved
        days = {p["window"]: [s.get("finding") for s in p["steps"]] for p in r["plan_30_60_90"]}
        self.assertIn("Big leak", days["Days 1-30"])
        self.assertNotIn("Small slip", days["Days 1-30"])
        self.assertIn("Small slip", days["Days 31-60"])

    def test_causal_roadmap_defers_symptom_behind_upstream_root_cause(self):
        # Upstream cause (big-leak) has effort M (Days 31-60); downstream symptom (small-slip) has effort S (Days 1-30).
        kit = json.loads(json.dumps(self.kit))
        for f in kit["failure_modes"]:
            if f["slug"] == "big-leak":
                f["effort"] = "M"
        K = ra.Kit(kit)
        segs, axes, prof = ra.read_profile(K, {"segments": {"size": "enterprise"}})
        a, m = ra.read_answers(K, {"answers": {"SAL-Q04": {"answer": "x", "heard": ["big-leak", "small-slip"]}}})
        r = ra.build_report(K, segs, axes, prof, a, m, "2026-12-11")
        days = {p["window"]: [s for s in p["steps"] if "finding" in s] for p in r["plan_30_60_90"]}
        self.assertEqual(days["Days 1-30"], [])
        names60 = [s["finding"] for s in days["Days 31-60"]]
        self.assertEqual(names60, ["Big leak", "Small slip"])
        slip_step = days["Days 31-60"][1]
        self.assertTrue(slip_step["deferred_for_prerequisite"])
        self.assertEqual(slip_step["effort_window"], "Days 1-30")
        self.assertEqual(slip_step["prerequisites"][0]["finding"], "Big leak")
        md = ra.render_report_md(r)
        self.assertIn("After: #1 Big leak (deferred from Days 1-30).", md)

    def test_maturity_by_area_and_stage(self):
        r = self.report({"SAL-Q01": "we have one"}, {"sales": 2})
        sales = next(a for a in r["areas"] if a["code"] == "SAL")
        self.assertEqual((sales["level"], sales["level_name"]), (2, "Written"))
        self.assertIn("enforces", sales["next"])
        st = r["stages"][0]
        self.assertEqual((st["areas_scored"], st["mean_level"]), (1, 2.0))
        self.assertIn("Pipeline", st["not_scored"])

    def test_recommendations_cite_existing_pages(self):
        ra.WIKI_ROOT_FOR_CHECK[0] = self.wiki
        r = self.report({"SAL-Q01": {"answer": "no", "heard": ["big-leak"]}})
        self.assertEqual(r["missing_pages"], [])
        leak = r["findings"][0]
        self.assertEqual(leak["path"], "references/wiki/failure-modes/big-leak.md")
        self.assertEqual(leak["templates"][0]["path"], "references/wiki/templates/rules.md")
        self.assertEqual(leak["cases"][0]["path"], "references/wiki/cases/leak-case.md")
        self.assertEqual(leak["watch_metrics"][0]["title"], "Push rate")
        self.assertEqual(leak["proof_metrics"][0]["title"], "Win rate")
        ra.WIKI_ROOT_FOR_CHECK[0] = ra.DEFAULT_WIKI

    def test_broken_answers_fail_validation(self):
        bad = {"answers": {
            "SAL-Q99": "no such question",
            "SAL-Q01": {"answer": "", "heard": ["small-slip"]},
            "SAL-Q02": {"answer": "ok", "heard": ["not-a-failure"], "colour": "red"},
            "SAL-Q03": {"answer": "ok", "skip_condition_met": "yes"},
        }, "maturity": {"sales": 7, "pipeline": 2, "nowhere": 1}}
        with self.assertRaises(ra.InputError) as cm:
            ra.read_answers(self.K, bad)
        errs = " | ".join(cm.exception.errors)
        for msg in ("SAL-Q99]: unknown question ID", "'answer' must be non-empty",
                    "not in this question's 'Listen for'", "not a failure mode in the kit",
                    "unknown key 'colour'", "'skip_condition_met' must be true or false",
                    "level must be a whole number 0-4", "has no maturity rubric",
                    "maturity[nowhere]: unknown area"):
            self.assertIn(msg, errs)

    def test_cli_rejects_broken_answers_and_writes_nothing(self):
        kit = self.build_files()
        prof = self.write_json("p.json", {"segments": {"size": "smb"}})
        ans = self.write_json("a.json", {"answers": {"SAL-Q01": {"answer": "x", "heard": ["slow-fix"]}}})
        out = os.path.join(self.tmp, "out")
        p = run("run_audit.py", "--kit", kit, "--wiki", self.wiki, "--profile", prof, "--answers", ans,
                "--out", out)
        self.assertEqual(p.returncode, 2)
        self.assertFalse(json.loads(p.stdout)["ok"])
        self.assertFalse(os.path.exists(out))

    def test_cli_plan_and_report(self):
        kit = self.build_files()
        prof = self.write_json("p.json", {"company": "Test Co", "segments": {"size": "smb", "motion": "plg"}})
        ans = self.write_json("a.json", {"answers": {"SAL-Q01": {"answer": "no", "heard": ["big-leak"]}},
                                         "maturity": {"SAL": 1}})
        out = os.path.join(self.tmp, "out")
        p = run("run_audit.py", "--kit", kit, "--wiki", self.wiki, "--profile", prof, "--plan", "--out", out)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        plan = json.load(open(os.path.join(out, "plan.json"), encoding="utf-8"))
        status = {q["id"]: q["status"] for q in plan["questions"]}
        self.assertEqual(status["SAL-Q03"], "skip")
        p = run("run_audit.py", "--kit", kit, "--wiki", self.wiki, "--profile", prof, "--answers", ans,
                "--out", out, "--as-of", "2026-12-11")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        first = open(os.path.join(out, "report.md"), encoding="utf-8").read()
        run("run_audit.py", "--kit", kit, "--wiki", self.wiki, "--profile", prof, "--answers", ans,
            "--out", out, "--as-of", "2026-12-11")
        self.assertEqual(first, open(os.path.join(out, "report.md"), encoding="utf-8").read())
        self.assertIn("Big leak", first)
        self.assertNotIn("[^", first)
        self.assertNotIn("](../", first)


class RealWiki(unittest.TestCase):
    """Invariants on the shipped kit and the worked example (no fixed counts: the wiki grows)."""

    @classmethod
    def setUpClass(cls):
        with open(REAL_KIT, encoding="utf-8") as fh:
            cls.kit = json.load(fh)

    def test_kit_is_up_to_date(self):
        p = run("build_audit_kit.py", "--check")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)

    def test_ids_unique_and_links_resolve(self):
        ids = [q["id"] for q in self.kit["questions"]]
        self.assertEqual(len(ids), len(set(ids)))
        fms = {f["path"] for f in self.kit["failure_modes"]}
        segs = {s["path"] for s in self.kit["segments"]}
        for q in self.kit["questions"]:
            self.assertTrue(set(q["listen_for"]) <= fms, q["id"])
            self.assertTrue(set(q["ask_if"]) <= segs, q["id"])
            self.assertTrue(q["stage"], q["id"])
        for t in self.kit["topics"]:
            if t["kind"] == "area":
                self.assertEqual([r["level"] for r in t["rubric"]], [0, 1, 2, 3, 4], t["path"])

    def test_example_report_cites_existing_pages(self):
        with open(os.path.join(EXAMPLES, "report.json"), encoding="utf-8") as fh:
            report = json.load(fh)
        cited = sorted(set(ra.cited_paths(report)))
        self.assertTrue(cited)
        for p in cited:
            self.assertTrue(os.path.exists(os.path.join(SKILL, p)), p)
        for f in report["findings"]:
            self.assertTrue(f["path"].startswith("references/wiki/failure-modes/"))
            self.assertTrue(f["fix"], f["path"])

    def test_example_matches_a_fresh_run(self):
        out = tempfile.mkdtemp()
        try:
            p = run("run_audit.py", "--profile", os.path.join(EXAMPLES, "profile.json"),
                    "--answers", os.path.join(EXAMPLES, "answers.json"), "--out", out, "--as-of", "2026-12-11")
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            for name in ("report.md", "report.json"):
                with open(os.path.join(out, name), encoding="utf-8") as a, \
                        open(os.path.join(EXAMPLES, name), encoding="utf-8") as b:
                    self.assertEqual(a.read(), b.read(), name + " is stale: rerun the sample")
        finally:
            shutil.rmtree(out)

    def test_real_outputs_have_no_raw_footnotes_or_relative_links(self):
        for name in (os.path.join(SKILL, "references", "question-bank.md"), os.path.join(EXAMPLES, "report.md"),
                     os.path.join(EXAMPLES, "plan.md")):
            with open(name, encoding="utf-8") as fh:
                text = fh.read()
            self.assertNotIn("[^", text, name)
            self.assertNotIn("](", text, name)

    def test_outputs_hold_no_private_paths_or_emails(self):
        files = [REAL_KIT, os.path.join(SKILL, "references", "question-bank.md")]
        files += [os.path.join(EXAMPLES, n) for n in sorted(os.listdir(EXAMPLES))]
        for path in files:
            with open(path, encoding="utf-8") as fh:
                text = fh.read()
            self.assertNotIn("/Users/", text, path)
            self.assertIsNone(re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", text), path)


if __name__ == "__main__":
    unittest.main()
