#!/usr/bin/env python3
"""Run every revops skill on every company export and record what happened.

    python3 bench/run_skills.py --run-id r1 [--data bench/data] [--keys bench/keys] [--out bench/out]
                                [--slugs a,b] [--skills x,y] [--workers 8] [--timeout 300]

Layout written (bench/schema/outputs.v1.json):
    <out>/<run_id>/manifest.json                      run-level facts (fingerprints, job table, wall time)
    <out>/<run_id>/<slug>/<skill>/<run>/              the skill's own output files
    <out>/<run_id>/<slug>/<skill>/<run>/run.json      exit code, traceback flag, runtime, steps
    <out>/<run_id>/<slug>/<skill>/<run>/run.stdout.txt / run.stderr.txt  (bounded)

<run> is 'main' for single-run skills, the quote id or 'catalogue' (cpq), the document id (doc-extract),
'notes' / 'email' (call-notes), 'check' / 'pack' (claim-check), the source skill (dashboards).

Input convention (one folder per skill, skill-native names; a file that is absent is not passed):
    <data>/<slug>/meta.json                 optional {"as_of", "fy_start_month", "world_fingerprint"};
                                            falls back to bench/roster.json, then as_of 2026-11-30
    <data>/<slug>/<skill>/args.json         optional {"extra_args": [...]}; "./x" resolves in the skill folder
                                            (single-run skills and call-notes only)
    INPUTS below lists file -> flag per skill. cpq, doc-extract, call-notes, claim-check, dashboards are
    multi-run and documented in their builders.

Order: phase 1 runs every independent job; phase 2 runs renewals (it reads this run's doc-extract
fields.json folders) and dashboards --from-skill (after each source skill); phase 3 runs claim-check
build_pack from the other skills' outputs. Jobs run in a subprocess pool; files and the manifest are
written in sorted order, so only runtimes differ between two runs of the same inputs.
Stdlib only, Python 3.10+.
"""
import argparse
import concurrent.futures
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ext_jobs  # noqa: E402

BENCH = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(BENCH)
SKILLS_DIR = os.path.join(REPO, "skills")
DEFAULT_AS_OF = "2026-11-30"
LOG_LIMIT = 200_000  # bytes kept per stream

SKILL_ORDER = ["pipeline-forecast", "data-audit", "icp-scoring", "deal-desk", "territories", "renewals",
               "deal-journeys", "cpq", "doc-extract", "call-notes", "claim-check", "dashboards",
               "lead-lifecycle", "quota-capacity", "billing-collections", "onboarding-support",
               "marketing-performance", "win-loss", "complete-audit",
               "deal-inspection", "partner-deals", "outbound-compliance", "account-plays", "feedback-themes"]

# Single-run Python skills: (flag, [accepted file names in <data>/<slug>/<skill>/]) in argv order.
INPUTS = {
    "pipeline-forecast": {
        "script": "revops-pipeline-health-forecast/scripts/pipeline_forecast.py", "as_of": True, "fy": True,
        "files": [("--opportunities", ["opportunities.csv"]), ("--targets", ["targets.csv"]),
                  ("--stage-history", ["stage_history.csv"]), ("--close-date-history", ["close_date_history.csv"]),
                  ("--snapshots", ["snapshots.csv"]), ("--forecast-calls", ["forecast_calls.csv"]),
                  ("--config", ["config.json"])]},
    "data-audit": {
        "script": "revops-crm-data-audit/scripts/data_audit.py", "as_of": True,
        "files": [("--opportunities", ["opportunities.csv"]), ("--accounts", ["accounts.csv"]),
                  ("--contacts", ["contacts.csv"]), ("--fields", ["fields.csv"]), ("--users", ["users.csv"]),
                  ("--stages", ["stages.csv"]), ("--contact-roles", ["contact_roles.csv"]),
                  ("--field-owners", ["field_owners.csv"]), ("--trusted", ["trusted_accounts.csv", "trusted.csv"]),
                  ("--previous", ["previous"]), ("--decisions", ["decisions.json", "decisions.csv"]),
                  ("--config", ["config.json"])]},
    "icp-scoring": {
        "script": "revops-icp-scoring/scripts/icp_score.py", "as_of": False,
        "files": [("--customers", ["customers.csv"]), ("--prospects", ["prospects.csv"]),
                  ("--lost", ["lost_deals.csv"]), ("--reason-map", ["reason_map.json", "reason_map.csv"]),
                  ("--config", ["icp_config.json", "config.json"])]},
    "deal-desk": {
        "script": "revops-deal-desk/scripts/deal_check.py", "as_of": True,
        "files": [("--deals", ["deals.csv"]), ("--price-book", ["price_book.csv"]), ("--invoices", ["invoices.csv"]),
                  ("--amendments", ["amendments.csv"]), ("--policy", ["policy.json"])]},
    "territories": {
        "script": "revops-territories/scripts/territories.py", "as_of": True,
        "files": [("--accounts", ["accounts.csv"]), ("--reps", ["reps.csv"]), ("--history", ["history.csv"]),
                  ("--locks", ["locks.csv"]), ("--config", ["config.json"])]},
    "renewals": {
        "script": "revops-renewals/scripts/renewals.py", "as_of": True,
        "files": [("--contracts", ["contracts.csv"]), ("--arr-movements", ["arr_movements.csv"]),
                  ("--signals", ["health_signals.csv", "signals.csv"]), ("--contacts", ["contacts.csv"]),
                  ("--doc-extract", ["doc_extract"]), ("--config", ["config.json"])]},
    "deal-journeys": {
        "script": "revops-stage-conversion/scripts/deal_journeys.py", "as_of": True,
        "files": [("--opportunities", ["opportunities.csv"]), ("--stage-history", ["stage_history.csv"]),
                  ("--activities", ["activities.csv"]), ("--contact-roles", ["contact_roles.csv"]),
                  ("--config", ["config.json"])]},
    "lead-lifecycle": {
        "script": "revops-lead-lifecycle/scripts/lead_lifecycle.py", "as_of": True,
        "files": [("--leads", ["leads.csv"]), ("--owners", ["owners.csv"]), ("--config", ["config.json"])]},
    "quota-capacity": {
        "script": "revops-quota-capacity/scripts/quota_capacity.py", "as_of": True,
        "files": [("--roster", ["roster.csv"]), ("--bookings", ["bookings.csv"]), ("--config", ["config.json"])]},
    "billing-collections": {
        "script": "revops-billing-collections/scripts/billing_collections.py", "as_of": True,
        "files": [("--invoices", ["invoices.csv"]), ("--contracts", ["contracts.csv"]), ("--usage", ["usage.csv"])]},
    "onboarding-support": {
        "script": "revops-onboarding-support/scripts/onboarding_support.py", "as_of": True,
        "files": [("--deals", ["deals.csv"]), ("--tickets", ["tickets.csv"]), ("--config", ["config.json"])]},
    "marketing-performance": {
        "script": "revops-marketing-performance/scripts/marketing_performance.py", "as_of": True,
        "files": [("--opportunities", ["opportunities.csv"]), ("--history", ["source_history.csv"]),
                  ("--config", ["config.json"])]},
    "win-loss": {
        "script": "revops-win-loss/scripts/win_loss.py", "as_of": True,
        "files": [("--opportunities", ["opportunities.csv"]), ("--config", ["config.json"])]},
    "complete-audit": {
        "script": "revops-complete-audit/scripts/run_audit.py", "as_of": True,
        "files": [("--profile", ["profile.json"]), ("--answers", ["answers.json"])]},
    "deal-inspection": {
        "script": "revops-deal-inspection/scripts/deal_inspection.py", "as_of": True,
        "files": [("--opportunities", ["opportunities.csv"]), ("--evidence", ["evidence.csv", "evidence"]),
                  ("--readings", ["readings.json"]), ("--config", ["config.json"])]},
    "partner-deals": {
        "script": "revops-partner-deals/scripts/partner_deals.py", "as_of": True,
        "files": [("--registrations", ["registrations.csv"]), ("--opportunities", ["opportunities.csv"]),
                  ("--bookings", ["bookings.csv"]), ("--config", ["config.json"])]},
    "outbound-compliance": {
        "script": "revops-outbound-compliance/scripts/outbound_compliance.py", "as_of": True,
        "files": [("--contacts", ["contacts.csv"]), ("--suppression", ["suppression.csv"]),
                  ("--send-log", ["send_log.csv"]), ("--templates", ["templates.csv"]),
                  ("--accounts", ["accounts.csv"]), ("--sender-profile", ["sender_profile.csv"]),
                  ("--config", ["config.json"])]},
    "feedback-themes": {
        "script": "revops-feedback-themes/scripts/feedback_themes.py", "as_of": True,
        "files": [("--feedback", ["feedback.csv"]), ("--accounts", ["accounts.csv"]), ("--lost-deals", ["lost_deals.csv"]),
                  ("--entitlements", ["entitlements.csv"]), ("--releases", ["releases.csv"]),
                  ("--objections", ["objections.csv"]), ("--themes", ["themes.json"]), ("--config", ["config.json"])]},
    "account-plays": {
        "script": "revops-account-plays/scripts/account_plays.py", "as_of": True,
        "files": [("--accounts", ["accounts.csv"]), ("--catalog", ["catalog.csv"]), ("--signals", ["signals.csv"]),
                  ("--contacts", ["contacts.csv"]), ("--holds", ["holds.csv"]), ("--config", ["config.json"])]},
}
DASHBOARD_SOURCES = ["pipeline-forecast", "deal-desk", "territories", "icp-scoring", "data-audit", "call-notes"]
PACK_INPUTS = [("--pipeline", "pipeline-forecast"), ("--deal-desk", "deal-desk"), ("--data-audit", "data-audit"),
               ("--icp", "icp-scoring"), ("--territories", "territories"), ("--renewals", "renewals")]
DOC_EXTS = (".pdf", ".docx", ".html", ".htm", ".md", ".txt", ".json")
TRACEBACK_RE = re.compile(r"Traceback \(most recent call last\)|^\s+at .+:\d+:\d+\)?\s*$", re.M)


def rel(path):
    """Repo-relative path with forward slashes (absolute if outside the repo)."""
    p = os.path.abspath(path)
    r = os.path.relpath(p, REPO)
    return p if r.startswith("..") else r.replace(os.sep, "/")


def canon(obj):
    return json.dumps(obj, sort_keys=True, indent=1, ensure_ascii=False) + "\n"


def write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(canon(obj))


def tree_fingerprint(root):
    """sha256 over sorted (relative path, sha256(bytes)) of every file under root; None if absent."""
    if not os.path.isdir(root):
        return None
    h = hashlib.sha256()
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d != "__pycache__")
        for name in sorted(f for f in filenames if f != ".DS_Store" and not f.endswith(".pyc")):
            fp = os.path.join(dirpath, name)
            with open(fp, "rb") as fh:
                digest = hashlib.sha256(fh.read()).hexdigest()
            h.update(f"{os.path.relpath(fp, root).replace(os.sep, '/')}\0{digest}\n".encode())
    return h.hexdigest()


def find_key(keys_dir, slug):
    """<keys>/<slug>.json, else <keys>/key.json naming that slug (the tiny fixture layout); same rule as adapter."""
    p = os.path.join(keys_dir, f"{slug}.json")
    if os.path.isfile(p):
        return p
    p = os.path.join(keys_dir, "key.json")
    if os.path.isfile(p):
        with open(p, encoding="utf-8") as fh:
            if json.load(fh).get("slug") == slug:
                return p
    return None


def file_sha(path):
    if not path or not os.path.isfile(path):
        return None
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def pack_sha():
    """git HEAD of the pack plus '+dirty-<hash>' when skills/ has uncommitted changes (read-only git calls)."""
    try:
        head = subprocess.run(["git", "-C", REPO, "rev-parse", "HEAD"], capture_output=True, text=True,
                              timeout=30).stdout.strip()
        status = subprocess.run(["git", "-C", REPO, "status", "--porcelain", "--", "skills"], capture_output=True,
                                text=True, timeout=60).stdout
    except (OSError, subprocess.SubprocessError):
        head, status = "", ""
    if not head:
        return "nogit-" + (tree_fingerprint(SKILLS_DIR) or "none")[:12]
    if status.strip():
        return f"{head}+dirty-{(tree_fingerprint(SKILLS_DIR) or '')[:12]}"
    return head


def company_meta(data_dir, slug):
    meta = {}
    mp = os.path.join(data_dir, slug, "meta.json")
    if os.path.isfile(mp):
        with open(mp, encoding="utf-8") as fh:
            meta = json.load(fh)
    roster_as_of = DEFAULT_AS_OF
    rp = os.path.join(BENCH, "roster.json")
    if os.path.isfile(rp):
        with open(rp, encoding="utf-8") as fh:
            roster = json.load(fh)
        roster_as_of = roster.get("as_of", DEFAULT_AS_OF)
        for c in roster.get("companies", []):
            if c.get("slug") == slug:
                meta.setdefault("fy_start_month", c.get("fy_start_month"))
    meta.setdefault("as_of", roster_as_of)
    return meta


# ------------------------------------------------------------------ jobs

class Job:
    """One run folder. steps: list of argv lists (cpq has several); exit_step: index whose exit is the run's."""

    def __init__(self, slug, skill, run, steps, phase=1, cwd=None, post=None, ext=None):
        self.slug, self.skill, self.run, self.steps, self.phase = slug, skill, run, steps, phase
        self.cwd = cwd or REPO
        self.ext = ext  # cohort 3 job spec (ext_jobs.py): (spec, placeholder values)
        self.post = post  # callable(job, run_dir) -> [step records], run after a successful first step

    @property
    def key(self):
        return (self.slug, SKILL_ORDER.index(self.skill), self.run)


def py(script, *args):
    return [sys.executable, os.path.join(SKILLS_DIR, script), *args]


def node(script, *args):
    return ["node", os.path.join(SKILLS_DIR, script), *args]


def first_existing(folder, names):
    for n in names:
        p = os.path.join(folder, n)
        if os.path.exists(p):
            return p
    return None


def extra_args(folder):
    p = os.path.join(folder, "args.json")
    if not os.path.isfile(p):
        return []
    with open(p, encoding="utf-8") as fh:
        spec = json.load(fh)
    out = []
    for tok in spec.get("extra_args", []):
        tok = str(tok)
        out.append(os.path.join(folder, tok[2:]) if tok.startswith("./") else tok)
    return out


def single_run_job(skill, slug, folder, out_dir, meta, doc_extract_dir=None):
    spec = INPUTS[skill]
    argv = []
    for flag, names in spec["files"]:
        p = first_existing(folder, names)
        if flag == "--doc-extract" and p is None and doc_extract_dir:
            p = doc_extract_dir
        if p:
            argv += [flag, p]
    if spec.get("as_of") and meta.get("as_of"):
        argv += ["--as-of", meta["as_of"]]
    if spec.get("fy") and meta.get("fy_start_month"):
        argv += ["--fiscal-year-start", str(meta["fy_start_month"])]
    argv += extra_args(folder) + ["--out", os.path.join(out_dir, slug, skill, "main")]
    return Job(slug, skill, "main", [py(spec["script"], *argv)], phase=2 if skill == "renewals" else 1)


def cpq_jobs(slug, folder, out_dir, meta):
    """products.csv + price_rules.csv; quotes/<id>.json, optional <id>.changes.json, <id>.signers.json
    ([{role,name,email,now}], default the quote's signatories at as_of 09:00/15:00Z), <id>.tamper.json ({"file","append"} applied in
    signed/ before verify). Run exit = price.ts exit; document/sign/verify results go in run.json steps."""
    cat, rules = os.path.join(folder, "products.csv"), os.path.join(folder, "price_rules.csv")
    if not (os.path.isfile(cat) and os.path.isfile(rules)):
        return []
    jobs = []
    cat_args = ["--catalogue", cat, "--rules", rules]
    jobs.append(Job(slug, "cpq", "catalogue", [node("revops-cpq/scripts/catalogue_check.ts", *cat_args,
                                                    "--as-of", meta["as_of"], "--out",
                                                    os.path.join(out_dir, slug, "cpq", "catalogue"))]))
    qdir = os.path.join(folder, "quotes")
    if os.path.isdir(qdir):
        for name in sorted(os.listdir(qdir)):
            if not name.endswith(".json") or name.count(".") != 1:
                continue
            qid = name[:-5]
            run_dir = os.path.join(out_dir, slug, "cpq", qid)
            argv = cat_args + ["--quote", os.path.join(qdir, name)]
            ch = os.path.join(qdir, f"{qid}.changes.json")
            if os.path.isfile(ch):
                argv += ["--changes", ch]
            jobs.append(Job(slug, "cpq", qid, [node("revops-cpq/scripts/price.ts", *argv, "--out",
                                                    os.path.join(run_dir, "quote"))],
                            post=lambda job, d, q=qid, qd=qdir, m=meta: cpq_post(job, d, q, qd, m)))
    return jobs


def cpq_post(job, run_dir, qid, qdir, meta):
    steps = []
    doc_dir, signed = os.path.join(run_dir, "document"), os.path.join(run_dir, "signed")
    r = run_cmd(node("revops-cpq/scripts/document.ts", "--quote", os.path.join(run_dir, "quote", "priced_quote.json"),
                     "--out", doc_dir), job.cwd, job.timeout)
    steps.append(step_record("document", r))
    if r["exit_code"] != 0:
        os.makedirs(doc_dir, exist_ok=True)
        try:
            refused = {k: v for k, v in json.loads(r["stdout"]).items() if k != "out"}
        except (ValueError, AttributeError):
            refused = {"error": "document.ts refused (stdout not JSON)"}
        write_json(os.path.join(doc_dir, "refused.json"), refused)
        return steps
    sp = os.path.join(qdir, f"{qid}.signers.json")
    if os.path.isfile(sp):
        with open(sp, encoding="utf-8") as fh:
            signers = json.load(fh)
    else:  # the quote's own signatories, client first, at fixed times on the as-of day
        with open(os.path.join(qdir, f"{qid}.json"), encoding="utf-8") as fh:
            named = {s.get("role"): s for s in json.load(fh).get("signatories") or [] if isinstance(s, dict)}
        signers = [{"role": role, "name": named[role].get("name", ""), "email": named[role].get("email", ""),
                    "now": f"{meta['as_of']}T{hour}:00:00Z"}
                   for role, hour in (("client", "09"), ("provider", "15")) if role in named]
    for s in signers:
        r = run_cmd(node("revops-cpq/scripts/sign.ts", "--document", doc_dir, "--role", s["role"], "--name", s["name"],
                         "--email", s["email"], "--now", s["now"], "--out", signed), job.cwd, job.timeout)
        steps.append(step_record(f"sign:{s['role']}", r))
        if r["exit_code"] != 0:
            return steps
    tp = os.path.join(qdir, f"{qid}.tamper.json")
    if os.path.isfile(tp):
        with open(tp, encoding="utf-8") as fh:
            tamper = json.load(fh)
        target = os.path.join(signed, tamper.get("file", "document.md"))
        with open(target, "ab") as fh:
            fh.write(str(tamper.get("append", "\ntampered\n")).encode("utf-8"))
        steps.append({"step": "tamper", "file": tamper.get("file", "document.md")})
    r = run_cmd(node("revops-cpq/scripts/verify.ts", "--signed", signed), job.cwd, job.timeout)
    steps.append(step_record("verify", r))
    try:
        verified = {k: v for k, v in json.loads(r["stdout"]).items() if k != "out"}
    except (ValueError, AttributeError):
        verified = {"ok": False, "error": "verify.ts stdout not JSON"}
    write_json(os.path.join(run_dir, "verify.json"), verified)
    return steps


def doc_jobs(slug, folder, out_dir):
    """documents/<doc_id>.<ext> (or <doc_id>.<ext> beside ground_truth.json); optional <doc_id>.options.json
    {"date_order": "mdy"|"dmy"}. ground_truth.json and *.options.json are never parsed."""
    src = os.path.join(folder, "documents")
    if not os.path.isdir(src):
        src = folder
    if not os.path.isdir(src):
        return []
    jobs = []
    for name in sorted(os.listdir(src)):
        stem, ext = os.path.splitext(name)
        if ext.lower() not in DOC_EXTS or name in ("ground_truth.json", "args.json") or "." in stem:
            continue
        argv = ["--in", os.path.join(src, name), "--out", os.path.join(out_dir, slug, "doc-extract", stem)]
        op = os.path.join(src, f"{stem}.options.json")
        if os.path.isfile(op):
            with open(op, encoding="utf-8") as fh:
                opts = json.load(fh)
            if opts.get("date_order"):
                argv += ["--date-order", opts["date_order"]]
        jobs.append(Job(slug, "doc-extract", stem, [node("revops-contract-extract/scripts/parse.ts", *argv)]))
    return jobs


def call_notes_jobs(slug, folder, out_dir):
    """records.csv, config.json, calls/ -> run 'notes', emails/ -> run 'email'. Proposals: proposals.<run>.json;
    a plain proposals.json goes to the notes run only (call-notes refuses proposals naming calls it wasn't given)."""
    records = os.path.join(folder, "records.csv")
    if not os.path.isfile(records):
        return []
    jobs = []
    for run, sub in (("notes", "calls"), ("email", "emails")):
        calls = os.path.join(folder, sub)
        if not os.path.isdir(calls):
            continue
        argv = ["--calls", calls, "--crm", "csv", "--records", records]
        cfg = first_existing(folder, ["config.json"])
        if cfg:
            argv += ["--config", cfg]
        prop = first_existing(folder, [f"proposals.{run}.json"] + (["proposals.json"] if run == "notes" else []))
        if prop:
            argv += ["--proposals", prop]
        argv += extra_args(folder) + ["--out", os.path.join(out_dir, slug, "call-notes", run)]
        jobs.append(Job(slug, "call-notes", run, [py("revops-call-notes-to-crm/scripts/call_notes.py", *argv)]))
    return jobs


# Skill folders renamed on 11 December 2026. bench/data and bench/keys are frozen, so their commands still use the
# old folder names; map them here instead of editing frozen files.
RENAMED_SKILL_FOLDERS = {
    "revops-deal-journeys": "revops-stage-conversion",
    "revops-pipeline-forecast": "revops-pipeline-health-forecast",
    "revops-data-audit": "revops-crm-data-audit",
    "revops-call-notes": "revops-call-notes-to-crm",
    "revops-doc-extract": "revops-contract-extract",
    "revops-claim-check": "revops-board-deck-check",
}


def expand(argv, data_slug, run_slug, revenue=None):
    """A lane B2 commands.json argv: {data} = bench/data/<slug>, {run} = <out>/<run_id>/<slug>, {revenue};
    'python3' runs this interpreter and skills/... resolves in the repo."""
    out = []
    for i, tok in enumerate(argv):
        if i == 0 and tok == "python3":
            out.append(sys.executable)
            continue
        if tok == "{revenue}" and revenue is None:
            out.append("{revenue}")
            continue
        tok = tok.replace("{data}", data_slug).replace("{run}", run_slug).replace("{revenue}", revenue or "")
        if tok.startswith("skills/"):
            for was, now in RENAMED_SKILL_FOLDERS.items():  # frozen data names the folders before the rename
                if tok.startswith("skills/" + was + "/"):
                    tok = "skills/" + now + tok[len("skills/" + was):]
            tok = os.path.join(REPO, tok)
        out.append(tok)
    if "{revenue}" in out:  # no revenue folder: drop the flag and its placeholder
        i = out.index("{revenue}")
        del out[i - 1:i + 1]
    return out


def claim_jobs(slug, folder, out_dir):
    """Prefers <folder>/commands.json (lane B2: "check" and "pack" argvs with {data}/{run}/{revenue}).
    Otherwise: check = qbr_draft.md + claims.json, data/ (else the folder itself), config.json;
    pack (phase 3) = commentary.json, revenue/, config.json, pack.json {"kind"}. Never --root: build_pack's
    default (the inputs' common parent) is the only root holding both run and data folders."""
    jobs = []
    data_slug, run_slug = os.path.dirname(folder), os.path.join(out_dir, slug)
    rev = os.path.join(folder, "revenue")
    rev = rev if os.path.isdir(rev) else None
    cmd_path = os.path.join(folder, "commands.json")
    if os.path.isfile(cmd_path):
        with open(cmd_path, encoding="utf-8") as fh:
            cmds = json.load(fh)
        if cmds.get("check"):
            jobs.append(Job(slug, "claim-check", "check", [expand(cmds["check"], data_slug, run_slug, rev)]))
        if cmds.get("pack"):
            jobs.append(Job(slug, "claim-check", "pack", [expand(cmds["pack"], data_slug, run_slug, rev)], phase=3))
        return jobs
    doc, claims = os.path.join(folder, "qbr_draft.md"), os.path.join(folder, "claims.json")
    cfg = first_existing(folder, ["config.json"])
    if os.path.isfile(doc) and os.path.isfile(claims):
        data = os.path.join(folder, "data")
        argv = ["--doc", doc, "--claims", claims, "--data", data if os.path.isdir(data) else folder]
        if cfg:
            argv += ["--config", cfg]
        argv += ["--out", os.path.join(run_slug, "claim-check", "check")]
        jobs.append(Job(slug, "claim-check", "check", [py("revops-board-deck-check/scripts/check_claims.py", *argv)]))
    commentary = os.path.join(folder, "commentary.json")
    if os.path.isfile(commentary):
        kind = "qbr"
        pj = os.path.join(folder, "pack.json")
        if os.path.isfile(pj):
            with open(pj, encoding="utf-8") as fh:
                kind = json.load(fh).get("kind", "qbr")
        argv = ["--kind", kind]
        for flag, skill in PACK_INPUTS:
            argv += [flag, os.path.join(run_slug, skill, "main")]  # filtered to existing at run time
        if rev:
            argv += ["--revenue", rev]
        argv += ["--commentary", commentary] + (["--config", cfg] if cfg else [])
        argv += ["--out", os.path.join(run_slug, "claim-check", "pack")]
        jobs.append(Job(slug, "claim-check", "pack", [py("revops-board-deck-check/scripts/build_pack.py", *argv)], phase=3))
    return jobs


def dashboard_jobs(slug, data_slug, out_dir):
    jobs = []
    for src in DASHBOARD_SOURCES:
        run = "notes" if src == "call-notes" else "main"
        argv = ["--from-skill", os.path.join(out_dir, slug, src, run),
                "--out", os.path.join(out_dir, slug, "dashboards", src)]
        if os.path.isdir(os.path.join(data_slug, src)):
            argv += ["--source-data", os.path.join(data_slug, src)]
        jobs.append(Job(slug, "dashboards", src, [py("revops-dashboards/scripts/build_dashboard.py", *argv)], phase=2))
    return jobs


def plan(data_dir, out_root, slugs, skills):
    jobs = []
    for slug in slugs:
        data_slug = os.path.join(data_dir, slug)
        meta = company_meta(data_dir, slug)
        for skill in SKILL_ORDER:
            if skills and skill not in skills:
                continue
            folder = os.path.join(data_slug, skill)
            if skill in INPUTS:
                if not os.path.isdir(folder):
                    continue
                if skill == "renewals":
                    dx = os.path.join(out_root, slug, "doc-extract")
                    jobs.append(single_run_job(skill, slug, folder, out_root, meta, doc_extract_dir=dx))
                else:
                    jobs.append(single_run_job(skill, slug, folder, out_root, meta))
            elif skill == "cpq":
                jobs += cpq_jobs(slug, folder, out_root, meta)
            elif skill == "doc-extract":
                jobs += doc_jobs(slug, folder, out_root)
            elif skill == "call-notes":
                jobs += call_notes_jobs(slug, folder, out_root)
            elif skill == "claim-check":
                jobs += claim_jobs(slug, folder, out_root)
            elif skill == "dashboards":
                jobs += dashboard_jobs(slug, data_slug, out_root)
        for spec in ext_jobs.load(data_slug):
            if skills and spec["skill"] not in skills:
                continue
            values = {"skills": SKILLS_DIR, "data": os.path.abspath(data_slug), "out": os.path.abspath(os.path.join(out_root, slug)),
                      "run": os.path.abspath(os.path.join(out_root, slug, spec["skill"], spec["run"])), "as_of": meta["as_of"]}
            jobs.append(Job(slug, spec["skill"], spec["run"], [], phase=spec["phase"], ext=(spec, values)))
    return sorted(jobs, key=lambda j: j.key)


# ------------------------------------------------------------------ execution

def run_cmd(argv, cwd, timeout):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONHASHSEED="0", TZ="UTC", LC_ALL="C.UTF-8")
    started = time.monotonic()
    proc = subprocess.Popen(argv, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env,
                            start_new_session=True)
    timed_out = False
    try:
        out, err = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        timed_out = True
        try:
            os.killpg(proc.pid, signal.SIGKILL)  # our own child's process group only
        except ProcessLookupError:
            pass
        out, err = proc.communicate()
    return {"argv": argv, "exit_code": 124 if timed_out else proc.returncode, "timed_out": timed_out,
            "stdout": out.decode("utf-8", "replace"), "stderr": err.decode("utf-8", "replace"),
            "runtime_s": round(time.monotonic() - started, 3)}


def step_record(name, r):
    return {"step": name, "argv": [rel(a) if os.path.isabs(a) else a for a in r["argv"][1:]],
            "exit_code": r["exit_code"], "timed_out": r["timed_out"],
            "traceback": bool(TRACEBACK_RE.search(r["stdout"] + "\n" + r["stderr"])), "runtime_s": r["runtime_s"]}


def execute(job, out_root):
    run_dir = os.path.join(out_root, job.slug, job.skill, job.run)
    if os.path.isdir(run_dir):
        shutil.rmtree(run_dir)
    os.makedirs(run_dir, exist_ok=True)
    if job.ext:
        code, steps, stdout, stderr = ext_jobs.execute(*job.ext, run_cmd, step_record, job.cwd, job.timeout)
        return finish(job, run_dir, code, any(s["timed_out"] for s in steps), steps, stdout, stderr)
    argv = list(job.steps[0])
    if job.skill == "claim-check" and job.run == "pack":  # optional inputs: pass only the outputs that exist
        kept, i = [argv[0], argv[1]], 2
        flags = {f for f, _ in PACK_INPUTS} | {"--revenue"}
        while i < len(argv):
            if argv[i] in flags and i + 1 < len(argv) and not (os.path.isdir(argv[i + 1]) and os.listdir(argv[i + 1])):
                i += 2
                continue
            kept.append(argv[i])
            i += 1
        argv = kept
    if job.skill == "renewals":  # the doc-extract folder only when this run produced fields.json files
        if "--doc-extract" in argv:
            i = argv.index("--doc-extract")
            d = argv[i + 1]
            has = os.path.isdir(d) and any("fields.json" in fs for _, _, fs in os.walk(d))
            if not has:
                del argv[i:i + 2]
    if job.skill == "dashboards" and not os.path.isdir(argv[argv.index("--from-skill") + 1]):
        record = {"slug": job.slug, "skill": job.skill, "run": job.run, "exit_code": None, "skipped": True,
                  "reason": "source skill output missing", "traceback": False, "timed_out": False, "runtime_s": 0.0,
                  "steps": []}
        write_json(os.path.join(run_dir, "run.json"), record)
        return record
    r = run_cmd(argv, job.cwd, job.timeout)
    steps = [step_record("main", r)]
    stdout, stderr = r["stdout"], r["stderr"]
    if job.post and r["exit_code"] == 0:
        steps += job.post(job, run_dir)
    return finish(job, run_dir, r["exit_code"], r["timed_out"], steps, stdout, stderr)


def finish(job, run_dir, exit_code, timed_out, steps, stdout, stderr):
    with open(os.path.join(run_dir, "run.stdout.txt"), "w", encoding="utf-8") as fh:
        fh.write(stdout[:LOG_LIMIT])
    with open(os.path.join(run_dir, "run.stderr.txt"), "w", encoding="utf-8") as fh:
        fh.write(stderr[:LOG_LIMIT])
    record = {"slug": job.slug, "skill": job.skill, "run": job.run, "exit_code": exit_code,
              "traceback": any(s.get("traceback") for s in steps), "timed_out": timed_out,
              "runtime_s": round(sum(s.get("runtime_s", 0) for s in steps), 3), "skipped": False, "steps": steps}
    write_json(os.path.join(run_dir, "run.json"), record)
    return record


def run_all(jobs, out_root, workers, timeout):
    results = {}
    for phase in (1, 2, 3, 4, 5, 6):
        batch = [j for j in jobs if j.phase == phase]
        for j in batch:
            j.timeout = timeout
        with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
            futs = {pool.submit(execute, j, out_root): j for j in batch}
            for f in concurrent.futures.as_completed(futs):
                j = futs[f]
                try:
                    results[j.key] = f.result()
                except Exception as e:  # harness bug: record it, never lose the rest of the run
                    results[j.key] = {"slug": j.slug, "skill": j.skill, "run": j.run, "exit_code": None,
                                      "traceback": True, "timed_out": False, "runtime_s": 0.0, "skipped": False,
                                      "harness_error": f"{type(e).__name__}: {e}", "steps": []}
                    write_json(os.path.join(out_root, j.slug, j.skill, j.run, "run.json"), results[j.key])
    return [results[j.key] for j in jobs]


def company_fingerprints(data_dir, keys_dir, slugs):
    companies = {}
    for slug in slugs:
        meta = company_meta(data_dir, slug)
        key = find_key(keys_dir, slug)
        key_fingerprint = None
        if key:
            with open(key, encoding="utf-8") as fh:
                key_fingerprint = json.load(fh).get("world_fingerprint")
        companies[slug] = {"data_fingerprint": tree_fingerprint(os.path.join(data_dir, slug)),
                           "key_sha256": file_sha(key), "key_world_fingerprint": key_fingerprint,
                           "data_world_fingerprint": meta.get("world_fingerprint"), "as_of": meta.get("as_of")}
    return companies


def main(argv=None):
    ap = argparse.ArgumentParser(description="Run every revops skill per company (bench harness, lane C)")
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--data", default=os.path.join(BENCH, "data"))
    ap.add_argument("--keys", default=os.path.join(BENCH, "keys"))
    ap.add_argument("--out", default=os.path.join(BENCH, "out"))
    ap.add_argument("--slugs", help="comma list (default: every folder under --data)")
    ap.add_argument("--skills", help="comma list (default: all)")
    ap.add_argument("--workers", type=int, default=min(8, os.cpu_count() or 2))
    ap.add_argument("--timeout", type=float, default=300.0, help="seconds per command")
    a = ap.parse_args(argv)
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", a.run_id):
        ap.error("--run-id: letters, digits, _ . - only")
    if not os.path.isdir(a.data):
        ap.error(f"--data folder not found: {a.data}")
    slugs = sorted(a.slugs.split(",")) if a.slugs else sorted(
        d for d in os.listdir(a.data) if os.path.isdir(os.path.join(a.data, d)) and not d.startswith("."))
    skills = set(a.skills.split(",")) if a.skills else set()
    unknown = skills - set(SKILL_ORDER)
    if unknown:
        ap.error(f"unknown skills: {sorted(unknown)}")
    out_root = os.path.join(a.out, a.run_id)
    if not slugs or len(slugs) != len(set(slugs)) or any(
        not re.fullmatch(r"[A-Za-z0-9_-]+", slug) or not os.path.isdir(os.path.join(a.data, slug)) for slug in slugs
    ):
        ap.error("select existing, distinct company folders by slug")
    jobs = plan(a.data, out_root, slugs, skills)
    if not jobs:
        ap.error("no skill jobs match the selected companies and skills")
    try:
        os.makedirs(out_root)
    except FileExistsError:
        ap.error(f"{rel(out_root)} already exists; choose a fresh --run-id")
    snapshot = pack_sha()
    companies = company_fingerprints(a.data, a.keys, slugs)
    started = time.monotonic()
    records = run_all(jobs, out_root, a.workers, a.timeout)
    wall = round(time.monotonic() - started, 3)
    if snapshot != pack_sha() or companies != company_fingerprints(a.data, a.keys, slugs):
        ap.error("skills, inputs or keys changed during the run; rerun from a stable snapshot with a fresh --run-id")
    combined = hashlib.sha256(canon({s: c["data_fingerprint"] for s, c in companies.items()}).encode()).hexdigest()
    keys_combined = hashlib.sha256(canon({s: c["key_sha256"] for s, c in companies.items()}).encode()).hexdigest()
    manifest = {"schema": "revops-bench.run.v1", "run_id": a.run_id, "data_dir": rel(a.data), "keys_dir": rel(a.keys),
                "pack_sha": snapshot, "data_fingerprint": combined, "keys_fingerprint": keys_combined,
                "companies": companies, "skills": sorted(skills) if skills else SKILL_ORDER,
                "wall_time_s": wall, "workers": a.workers,
                "jobs": [{"slug": r["slug"], "skill": r["skill"], "run": r["run"], "exit_code": r["exit_code"],
                          "traceback": r["traceback"], "skipped": r.get("skipped", False),
                          "runtime_s": r["runtime_s"]} for r in records]}
    write_json(os.path.join(out_root, "manifest.json"), manifest)
    bad = [r for r in records if r["traceback"] or r.get("harness_error")]
    print(json.dumps({"run_id": a.run_id, "out": rel(out_root), "jobs": len(records),
                      "nonzero": sum(1 for r in records if r["exit_code"] not in (0, None)),
                      "tracebacks": len(bad), "wall_time_s": wall}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
