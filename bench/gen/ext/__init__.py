"""Cohort 3 extension layer: registry and merge into one company's data and key. See README.md here."""
import importlib
import json
import os
from pathlib import Path

MODULES = ("contracts", "cpq", "revenue_ops", "service_ops", "downstream", "wiki_metrics", "health_options",
           "health_segment_checks", "new_outputs", "review_lessons", "send_partner")
COHORT = 3
ROSTER = Path(__file__).resolve().parents[2] / "roster.json"


def in_cohort(slug, roster=None):
    companies = (roster or json.loads(ROSTER.read_text(encoding="utf-8")))["companies"]
    return any(c["slug"] == slug and c.get("cohort") == COHORT for c in companies)


def build(world, company_dir, modules=MODULES):
    """Run every module for one company; returns the checks, with ids and tags filled in. Writes ext_jobs.json."""
    import sys
    sys.path.insert(0, str(ROSTER.parent))
    import ext_jobs
    slug = world["company"]["slug"]
    jobs, checks = [], []
    for name in modules:
        if not (Path(__file__).parent / f"{name}.py").is_file():
            continue
        res = importlib.import_module(f"ext.{name}").build(world, Path(company_dir))
        jobs += res.get("jobs", [])
        for c in res.get("checks", []):
            if c["finding_type"].endswith("_stretch"):  # beyond what the skill promises: reported, never gated
                c = {"known_gap": "stretch", **c}
            if c["locate"].get("kind") == "exit_code" and not c.get("output_file"):
                c = {**c, "output_file": "run.json"}  # the key format wants a name; an exit-code check never opens it
            checks.append({"plant_id": None, **c, "id": f"{slug}-X{name[:3]}-{c['id']}"})
    problems = ext_jobs.validate(jobs)
    for c in checks:
        if c["expect"].get("hit") is False and "requires" not in c and c["locate"].get("kind") != "exit_code":
            problems.append(f"{c['id']}: hit false without requires")
    ids = [c["id"] for c in checks]
    problems += [f"{i}: duplicate id" for i in sorted({i for i in ids if ids.count(i) > 1})]
    if problems:
        raise ValueError(f"{slug}: {'; '.join(problems[:20])}")
    jobs.sort(key=lambda j: (j["phase"], j["skill"], j["run"]))
    with open(os.path.join(company_dir, "ext_jobs.json"), "w", encoding="utf-8") as fh:
        fh.write(json.dumps(jobs, indent=1, sort_keys=True) + "\n")
    return checks
