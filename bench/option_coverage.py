#!/usr/bin/env python3
"""Which skill scripts and flags no bench job uses.

    python3 bench/option_coverage.py [--data DIR ...] [--exemptions FILE] [--json]

Scripts: every runnable file under skills/*/scripts (Python with a __main__, TypeScript that reads process.argv), tests
left out. Flags: Python from the script's own --help, so options registered in a loop count; TypeScript from its usage
line and its option list. Uses: the commands run_skills.py would build for every company under --data (its plan(), which
reads INPUTS, args.json, commands.json and ext_jobs.json), plus the cpq follow-up steps it runs after pricing. A flag
belongs to the skill script named before it in the same command, so a helper that is handed a script counts for it.

bench/option_exemptions.json lists what no job needs, each with a reason: {"<script>": "why"} or {"<script> --flag": "why"},
script as "<skill folder>/scripts/<file>". Exit 0 when every script and flag is used or exempt; 1 naming each that is
not, or an exemption that is out of date; 2 when a built command uses a flag this reader did not find (the reader is wrong).
"""
import argparse
import collections
import glob
import json
import os
import re
import subprocess
import sys

BENCH = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BENCH)
import run_skills  # noqa: E402

SKILLS = run_skills.SKILLS_DIR
CPQ = "revops-cpq/scripts/"
CPQ_POST = {CPQ + "document.ts": ["--quote", "--out"], CPQ + "sign.ts": ["--document", "--role", "--name", "--email", "--now", "--out"],
            CPQ + "verify.ts": ["--signed"]}  # run_skills.cpq_post, after each priced quote
FLAG = re.compile(r"--[a-z][a-z0-9]*(?:-[a-z0-9]+)*")


def scripts(root=SKILLS):
    """-> {script: source text} for what a person can run."""
    out = {}
    for path in sorted(glob.glob(os.path.join(root, "*", "scripts", "*"))):
        name = os.path.basename(path)
        if not name.endswith((".py", ".ts")) or name.startswith("test_") or name.endswith(".test.ts"):
            continue
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        if ('"__main__"' in text) if name.endswith(".py") else ("process.argv" in text):
            out[os.path.relpath(path, root).replace(os.sep, "/")] = text
    return out


def ts_flags(text):
    """The option list given to parseArgs or parseFlags, and the flags of the usage line."""
    found = set()
    for m in re.finditer(r"parse(?:Args|Flags)\((.*?)\)\s*;", text, re.S):
        body = m.group(1)
        found |= {"--" + n for block in re.findall(r"\[([^\]]*)\]", body) for n in re.findall(r'"([a-z][a-z0-9-]*)"', block)}
        for block in re.findall(r"\{([^}]*)\}", body):
            found |= {"--" + n for n in re.findall(r'"?([a-z][a-z0-9-]*)"?\s*:\s*"(?:string|number|boolean)"', block)}
    for usage in re.findall(r"const USAGE = (.*)", text):
        found |= set(FLAG.findall(usage))
    return found


def py_flags(path):
    env = dict(os.environ, COLUMNS="200", PYTHONDONTWRITEBYTECODE="1")
    r = subprocess.run([sys.executable, path, "--help"], capture_output=True, text=True, timeout=120, env=env)
    if r.returncode != 0:
        raise RuntimeError(f"{path} --help exited {r.returncode}: {r.stderr[-300:]}")
    listed = re.findall(r"^\s+(?:-\w(?: \S+)?, )?(--[a-z][a-z0-9-]*)", r.stdout, re.M)
    return set(listed) - {"--help"}


def flags(found, root=SKILLS):
    return {s: ts_flags(text) if s.endswith(".ts") else py_flags(os.path.join(root, s)) for s, text in found.items()}


def commands(data_dir):
    """-> [(job name, argv)] for every company under data_dir, as run_skills would build them."""
    slugs = sorted(d for d in os.listdir(data_dir) if os.path.isdir(os.path.join(data_dir, d)) and not d.startswith("."))
    out = []
    for j in run_skills.plan(data_dir, os.path.join(BENCH, "out", "option-coverage"), slugs, set()):
        name = f"{j.skill}/{j.run}"
        steps = [s["argv"] for s in j.ext[0]["steps"]] if j.ext else j.steps
        out += [(name, [str(t) for t in argv]) for argv in steps]
        if j.post:
            out += [(name, [s, *f]) for s, f in CPQ_POST.items()]
    return out


def uses(cmds, known):
    """known: {script: its flags}. -> {script: {flag or "": job names}}. A script an output folder carries a copy of (the
    Redash export ships push_to_redash.py) counts by its name. After a helper's "--script X", only X's own flags count."""
    out = {s: collections.defaultdict(set) for s in known}
    names = collections.Counter(os.path.basename(s) for s in known)
    alone = {os.path.basename(s): s for s in known if names[os.path.basename(s)] == 1}
    for name, argv in cmds:
        at, direct = None, False
        for i, tok in enumerate(argv):
            hit = next((s for s in known if tok.endswith("/" + s) or tok == s), None) or ("/" in tok and alone.get(os.path.basename(tok)) or None)
            if hit:
                at, direct = hit, i <= 1
                out[at][""].add(name)
            elif at and tok.startswith("--") and FLAG.fullmatch(tok.split("=")[0]):
                flag = tok.split("=")[0]
                if direct or flag in known[at]:
                    out[at][flag].add(name)
    return out


def report(flagged, used, exempt):
    """-> (unused, stale exemptions, flags used but not read)."""
    unused, unread = [], []
    for s, fl in flagged.items():
        if not used[s].get(""):
            unused.append(s)
            continue
        unused += [f"{s} {f}" for f in sorted(fl) if f not in used[s]]
        unread += [f"{s} {f}" for f in sorted(used[s]) if f and f not in fl]
    names = set(flagged) | {f"{s} {f}" for s, fl in flagged.items() for f in fl}
    stale = [f"{e}: {'now used by a job' if e in names else 'no such script or flag'}" for e in exempt if e not in unused
             and not (e in names and " " in e and e.split(" ")[0] in unused)]
    return [u for u in unused if not str(exempt.get(u) or "").strip()], stale, unread


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--data", action="append", help="folder of company folders (repeatable; default bench/data)")
    ap.add_argument("--exemptions", default=os.path.join(BENCH, "option_exemptions.json"))
    ap.add_argument("--json", action="store_true", help="print every script and flag with the jobs that use it")
    a = ap.parse_args(argv)
    with open(a.exemptions, encoding="utf-8") as fh:
        exempt = json.load(fh)
    flagged = flags(scripts())
    used = uses([c for d in a.data or [os.path.join(BENCH, "data")] for c in commands(d)], flagged)
    unused, stale, unread = report(flagged, used, exempt)
    if a.json:
        print(json.dumps({s: {"jobs": sorted(used[s].get("", [])), "flags": {f: sorted(used[s].get(f, [])) for f in sorted(fl)}} for s, fl in flagged.items()}, indent=1))
    else:
        for s, fl in flagged.items():
            print(f"{s}: {len(used[s].get('', []))} kinds of job")
            for f in sorted(fl):
                jobs = sorted(used[s].get(f, []))
                print(f"  {f:24} " + (", ".join(jobs[:3]) + (f" and {len(jobs) - 3} more" if len(jobs) > 3 else "") if jobs else f"unused ({exempt.get(f'{s} {f}') or exempt.get(s) or 'no reason given'})"))
    for title, rows in (("Used by a job but not found by this reader", unread), ("Unused, with no reason in the exemptions", unused), ("Exemptions out of date", stale)):
        if rows:
            print(f"\n{title}:\n  " + "\n  ".join(rows), file=sys.stderr)
    return 2 if unread else 1 if unused or stale else 0


if __name__ == "__main__":
    sys.exit(main())
