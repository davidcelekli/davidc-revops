#!/usr/bin/env python3
"""A company's own column names work without renaming, for every Python skill script that reads tables.

For each single-run skill in bench/run_skills.py INPUTS, on a bench company that has its inputs:
  1. run it on the files as they are;
  2. rename every header the shared layer (revops_columns.py) knows another everyday name for, to that name
     written the way people write headers ("close_date" -> "Closed On"), with no config change, and run again;
  3. require the same exit code and the same output files, byte for byte once the renamed headers are written
     back where an output quotes them.
Then, for the scripts the 26-week-company check stopped, the same with made-up headers ("Fld 1", "Fld 2"...)
and a company profile (REVOPS_PROFILE) mapping canonical names to them.

Standard library only. Slow-ish (two runs per skill); run_tests.sh runs it.
"""
import csv
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "bench"))
import run_skills  # noqa: E402

DATA = os.path.join(ROOT, "bench", "data")
SKIP = {"complete-audit"}   # reads a profile and answers, not tables
RUN_META = {"run.json", "run.stdout.txt", "run.stderr.txt"}
# Headers whose output already changed with their spelling before this layer: renaming icp-scoring's "ARR" to
# "ACV", or "AMOUNT" to "Opportunity Amount", names it always accepted, changes its backtest too. Not renamed here; a follow-up for that skill.
HEADER_DEPENDENT = {("icp-scoring", "arr"), ("icp-scoring", "amount")}

# Loads a script with a recording widen(), and prints {"before": ALIASES as written, "after": widened}.
PROBE = r"""
import copy, importlib.util, json, os, sys
script = sys.argv[1]
d = os.path.dirname(script)
sys.path.insert(0, d)
import revops_columns as rc
seen = {}
real = rc.widen
def rec(aliases, table=None, profile=None):
    seen["before"] = copy.deepcopy(aliases); seen["table"] = table
    real(aliases, table, profile)
    seen["after"] = aliases
    return aliases
rc.widen = rec
spec = importlib.util.spec_from_file_location("probe_target", script)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
print(json.dumps(seen))
"""


def probe(script):
    env = dict(os.environ, REVOPS_PROFILE=os.devnull)
    r = subprocess.run([sys.executable, "-c", PROBE, script], capture_output=True, text=True, env=env, timeout=60)
    if r.returncode:
        raise AssertionError(f"probe {script}: {r.stderr[-400:]}")
    seen = json.loads(r.stdout)
    as_tables = lambda a: {"": a} if all(isinstance(v, list) for v in a.values()) else a  # noqa: E731
    return as_tables(seen["before"]), as_tables(seen["after"])


def norm(h):
    import re
    return re.sub(r"[^a-z0-9]+", "_", (h or "").strip().lower()).strip("_")


def synonym_for(h, before, after, concepts, concept_of):
    """A name the widened table reads as the same field as h, in every table where h names a field."""
    options = None
    for t, fields in before.items():
        for f, names in fields.items():
            if h not in names:
                continue
            c = concept_of(f, names)
            if not c:
                return None
            # two-word names only: they can be written back into an output that quotes a header without
            # also rewriting ordinary words of the report's prose
            added = [s for s in after[t][f] if s not in names and s in concepts[c][1] and "_" in s]
            options = added if options is None else [s for s in options if s in added]
    return options[0] if options else None


def find_world(skill):
    """(company slug, input folder): a bench company with this skill's inputs, else the skill's own sample data."""
    for slug in sorted(os.listdir(DATA)):
        folder = os.path.join(DATA, slug, skill)
        if os.path.isdir(folder) and any(f.endswith(".csv") for f in os.listdir(folder)):
            return slug, folder
    sample = os.path.join(ROOT, "skills", run_skills.INPUTS[skill]["script"].split("/")[0], "sample-data")
    if os.path.isdir(sample) and any(f.endswith(".csv") for f in os.listdir(sample)):
        return "sample", sample
    return None, None


def run(argv, cwd, env=None):
    full = dict(os.environ, PYTHONHASHSEED="0", REVOPS_PROFILE=os.devnull)
    full.update(env or {})
    r = subprocess.run(argv, cwd=cwd, capture_output=True, text=True, timeout=600, env=full)
    return r.returncode, r.stdout + r.stderr


def tree(root, back, other=None):
    """{relative path: bytes}. back: (new, old) names written back. A normalised name that the other run's
    output already holds (a word of the report, such as "deal_size") is not written back. CSV rows are sorted,
    since some outputs order rows by the header's own name."""
    out = {}
    blob = b"".join((other or {}).values())
    for dp, _, fs in os.walk(root):
        for f in fs:
            if f in RUN_META:
                continue
            p = os.path.join(dp, f)
            with open(p, "rb") as fh:
                data = fh.read()
            for new, old in back:
                if other is not None and " " not in new and new.encode() in blob:
                    continue
                data = data.replace(new.encode(), old.encode())
            if f.endswith(".csv"):
                lines = data.split(b"\n")
                data = b"\n".join(lines[:1] + sorted(lines[1:]))
            out[os.path.relpath(p, root)] = data
    return out


class ColumnSynonyms(unittest.TestCase):
    maxDiff = 2000

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, os.path.join(ROOT, "skills", "revops-complete-audit", "scripts"))
        import revops_columns
        cls.rc = revops_columns

    def test_every_table_script_reads_renamed_headers(self):
        renamed_total = {}
        only = set(filter(None, os.environ.get("SYN_SKILLS", "").split(",")))
        for skill, spec in run_skills.INPUTS.items():
            if skill in SKIP or (only and skill not in only):
                continue
            with self.subTest(skill=skill):
                slug, folder = find_world(skill)
                self.assertIsNotNone(slug, f"{skill}: no bench company has its inputs")
                script = os.path.join(ROOT, "skills", spec["script"])
                before, after = probe(script)
                meta = run_skills.company_meta(DATA, slug)
                tmp = tempfile.mkdtemp(prefix="revops_syn_")
                try:
                    a_dir, b_dir = os.path.join(tmp, "a"), os.path.join(tmp, "b")
                    shutil.copytree(folder, a_dir)
                    shutil.copytree(folder, b_dir)
                    cfg_cols = set()
                    cp = os.path.join(folder, "config.json")
                    if os.path.isfile(cp):
                        with open(cp, encoding="utf-8") as fh:
                            cfg = json.load(fh)
                        cfg_cols = {norm(h) for h in (cfg.get("columns") or {}) if isinstance(cfg, dict)}
                    back, n = [], 0
                    for fname in sorted(os.listdir(b_dir)):
                        if not fname.endswith(".csv"):
                            continue
                        path = os.path.join(b_dir, fname)
                        with open(path, newline="", encoding="utf-8-sig") as fh:
                            rows = list(csv.reader(fh))
                        if not rows:
                            continue
                        head = rows[0]
                        taken = {norm(h) for h in head}
                        for i, h in enumerate(head):
                            nh = norm(h)
                            if nh in cfg_cols:
                                continue
                            if (skill, nh) in HEADER_DEPENDENT:
                                continue
                            syn = synonym_for(nh, before, after, self.rc.CONCEPTS, self.rc.field_concept)
                            if syn and syn not in taken:
                                shown = syn.replace("_", " ").title()
                                head[i] = shown
                                taken.add(syn)
                                back += [(shown, h), (syn, nh)] if syn != nh else [(shown, h)]
                                n += 1
                        with open(path, "w", newline="", encoding="utf-8") as fh:
                            csv.writer(fh).writerows(rows)
                    renamed_total[skill] = n
                    self.assertGreater(n, 0, f"{skill}: no header of {slug} has another everyday name to test")
                    outs = []
                    for d in (a_dir, b_dir):
                        job = run_skills.single_run_job(skill, slug, d, os.path.join(tmp, "out_" + os.path.basename(d)), meta)
                        outs.append(run(job.steps[0], ROOT) + (os.path.join(tmp, "out_" + os.path.basename(d)),))
                    (ca, la, oa), (cb, lb, ob) = outs
                    self.assertEqual(ca, cb, f"{skill}: exit {ca} with its own headers, {cb} renamed\n{lb[-800:]}")
                    ta = tree(oa, [])
                    tb = tree(ob, sorted(back, key=lambda t: -len(t[0])), ta)
                    self.assertEqual(sorted(ta), sorted(tb), f"{skill}: different output files")
                    for k in ta:
                        if ta[k] != tb[k]:
                            import difflib
                            d = list(difflib.unified_diff(ta[k].decode(errors="replace").splitlines(),
                                                          tb[k].decode(errors="replace").splitlines(), lineterm="", n=0))
                            self.fail(f"{skill}: {k} differs after renaming {n} headers ({back[:6]}...)\n"
                                      + "\n".join(d[:14]))
                finally:
                    shutil.rmtree(tmp, ignore_errors=True)
        print("\nrenamed headers per skill:", json.dumps(renamed_total, sort_keys=True), file=sys.stderr)


# made-up headers + a profile mapping: the intake's way, for files with names nobody could guess
MAPPED = {
    "win-loss": ("revops-win-loss/scripts/win_loss.py", "--opportunities", "closed_deals",
                 ["id", "close_date", "amount", "stage", "status", "created"]),
    "marketing-performance": ("revops-marketing-performance/scripts/marketing_performance.py", "--opportunities",
                              "pipeline", ["opportunity_id", "amount", "created_date", "close_date"]),
    "onboarding-support": ("revops-onboarding-support/scripts/onboarding_support.py", "--deals", "closed_deals",
                           ["deal_id", "account", "close_date"]),
}


class MappedHeaders(unittest.TestCase):
    def test_profile_mapping_reads_made_up_headers(self):
        for skill, (script, flag, role, fields) in MAPPED.items():
            with self.subTest(skill=skill):
                slug, folder = find_world(skill)
                spec = run_skills.INPUTS[skill]
                fname = dict(spec["files"])[flag][0]
                src = os.path.join(folder, fname)
                before, _ = probe(os.path.join(ROOT, "skills", script))
                tmp = tempfile.mkdtemp(prefix="revops_map_")
                try:
                    a_dir, b_dir = os.path.join(tmp, "a"), os.path.join(tmp, "b")
                    shutil.copytree(folder, a_dir)
                    shutil.copytree(folder, b_dir)
                    cfg_path, cfg = os.path.join(b_dir, "config.json"), None
                    if os.path.isfile(cfg_path):
                        with open(cfg_path, encoding="utf-8") as fh:
                            cfg = json.load(fh)
                    with open(src, newline="", encoding="utf-8-sig") as fh:
                        rows = list(csv.reader(fh))
                    head = rows[0]
                    table = max(before, key=lambda t: sum(f in before[t] for f in fields))
                    fields = [f for f in fields if f in before[table]]
                    mapping, back = {}, []
                    for k, f in enumerate(fields):
                        known = set(before[table][f]) | {norm(h) for h, g in ((cfg or {}).get("columns") or {}).items()
                                                         if g == f}
                        hit = next((i for i, h in enumerate(head) if norm(h) in known), None)
                        if hit is None:
                            continue
                        made_up = f"Fld {k + 1}"
                        back.append((made_up, head[hit]))
                        head[hit] = made_up
                        mapping[f] = made_up
                    self.assertGreaterEqual(len(mapping), 2, f"{skill}: too few mapped fields to test")
                    if cfg and cfg.get("columns"):
                        # the skill's own config named some of these headers; the profile replaces it for them
                        gone = {norm(old) for _, old in back}
                        cfg["columns"] = {h: g for h, g in cfg["columns"].items() if norm(h) not in gone}
                        with open(cfg_path, "w", encoding="utf-8") as fh:
                            json.dump(cfg, fh)
                    with open(os.path.join(b_dir, fname), "w", newline="", encoding="utf-8") as fh:
                        csv.writer(fh).writerows(rows)
                    prof = os.path.join(tmp, "profile.json")
                    with open(prof, "w", encoding="utf-8") as fh:
                        json.dump({"schema_version": "1", "data": [{"role": role, "path": fname, "columns": mapping}]}, fh)
                    meta = run_skills.company_meta(DATA, slug)
                    ja = run_skills.single_run_job(skill, slug, a_dir, os.path.join(tmp, "oa"), meta)
                    jb = run_skills.single_run_job(skill, slug, b_dir, os.path.join(tmp, "ob"), meta)
                    # without the profile the made-up names stop the script; with it, the output is the same
                    cn, ln = run(jb.steps[0], ROOT)
                    self.assertNotEqual(cn, 0, f"{skill}: made-up headers should stop it without a mapping")
                    shutil.rmtree(os.path.join(tmp, "ob"), ignore_errors=True)
                    ca, la = run(ja.steps[0], ROOT)
                    cb, lb = run(jb.steps[0], ROOT, {"REVOPS_PROFILE": prof})
                    self.assertEqual((ca, cb), (0, 0), f"{skill}: {lb[-600:]}")
                    ta = tree(os.path.join(tmp, "oa"), [])
                    tb = tree(os.path.join(tmp, "ob"), sorted(back, key=lambda t: -len(t[0])), ta)
                    self.assertEqual(sorted(ta), sorted(tb))
                    for k in ta:
                        self.assertEqual(ta[k], tb[k], f"{skill}: {k} differs with mapped headers")
                finally:
                    shutil.rmtree(tmp, ignore_errors=True)


class SharedLayer(unittest.TestCase):
    """The layer's own rules, on a small table."""

    def setUp(self):
        sys.path.insert(0, os.path.join(ROOT, "skills", "revops-complete-audit", "scripts"))
        import revops_columns
        self.rc = revops_columns

    def test_own_names_stay_first_and_synonyms_go_to_one_field(self):
        t = {"id": ["opportunity_id", "id"], "close_date": ["close_date"], "status": ["status"],
             "stage": ["stage"], "amount": ["amount", "value"]}
        self.rc.widen(t, table="opportunities", profile={})
        self.assertEqual(t["id"][:2], ["opportunity_id", "id"])
        self.assertIn("deal", t["id"])
        self.assertIn("closed_on", t["close_date"])
        self.assertIn("result", t["status"])
        self.assertNotIn("status", t["stage"])      # status never stands in for stage
        every = [n for names in t.values() for n in names]
        self.assertEqual(len(every), len(set(every)), "a name claimed by two fields")

    def test_a_name_another_field_claims_is_not_added(self):
        t = {"close_date": ["close_date"], "closed": ["closed", "is_closed"]}
        self.rc.widen(t, table="opportunities", profile={})
        self.assertNotIn("closed", t["close_date"])

    def test_mapping_goes_after_the_first_name_and_only_for_its_role(self):
        prof = {"data": [{"role": "leads", "columns": {"lead_id": "Ref"}},
                         {"role": "closed_deals", "columns": {"deal_id": "Ref No", "close_date": "Signed"}}]}
        t = {"deals": {"id": ["opportunity_id", "deal_id"], "close_date": ["close_date"]},
             "leads": {"id": ["lead_id", "id"]}}
        self.rc.widen(t, profile=prof)
        self.assertEqual(t["deals"]["id"][1], "ref_no")
        self.assertEqual(t["deals"]["close_date"][1], "signed")
        self.assertEqual(t["leads"]["id"][1], "ref")
        self.assertNotIn("ref", t["deals"]["id"])

    def test_broken_profile_never_stops_a_skill(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
            fh.write("{not json")
        try:
            self.assertEqual(self.rc.load_mapping(fh.name), [])
        finally:
            os.remove(fh.name)


if __name__ == "__main__":
    unittest.main()
