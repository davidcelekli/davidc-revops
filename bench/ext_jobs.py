"""Data-driven runs for the cohort 3 extension layer (see bench/gen/ext/README.md).

<data>/<slug>/ext_jobs.json is a list of {"skill", "run", "phase", "steps": [{"name", "argv", "stdout"?, "ok"?}]}.
argv placeholders: {skills} {data} {run} {out} {as_of}. Used by run_skills.py only.
"""
import json
import os
import re
import sys

PLACEHOLDER = re.compile(r"\{(skills|data|run|out|as_of)\}")
RUN_NAME = re.compile(r"x-[A-Za-z0-9_.-]+")


def load(data_slug):
    path = os.path.join(data_slug, "ext_jobs.json")
    if not os.path.isfile(path):
        return []
    with open(path, encoding="utf-8") as fh:
        jobs = json.load(fh)
    problems = validate(jobs)
    if problems:
        raise ValueError(f"{path}: {'; '.join(problems)}")
    return jobs


def validate(jobs):
    out, seen = [], set()
    for j in jobs:
        key = (j.get("skill"), j.get("run"))
        if key in seen:
            out.append(f"{key}: listed twice")
        seen.add(key)
        if not RUN_NAME.fullmatch(str(j.get("run"))):
            out.append(f"{key}: run names start with x-")
        if j.get("phase") not in (4, 5, 6):
            out.append(f"{key}: phase must be 4, 5 or 6")
        for s in j.get("steps") or [{}]:
            if not s.get("argv") or s["argv"][0] not in ("node", "python3"):
                out.append(f"{key}: each step runs node or python3")
    return out


def expand(argv, values):
    out = [PLACEHOLDER.sub(lambda m: values[m.group(1)], str(tok)) for tok in argv]
    return [sys.executable, *out[1:]] if out[0] == "python3" else out


def execute(spec, values, run_cmd, step_record, cwd, timeout):
    """-> (exit code of the run, step records, stdout, stderr). The run's exit is 0 when every step ended as it should."""
    records, outs, errs = [], [], []
    for i, step in enumerate(spec["steps"]):
        r = run_cmd(expand(step["argv"], values), cwd, timeout)
        records.append(step_record(step.get("name", f"step{i + 1}"), r))
        outs.append(r["stdout"])
        errs.append(r["stderr"])
        if step.get("stdout"):
            with open(os.path.join(values["run"], step["stdout"]), "w", encoding="utf-8") as fh:
                fh.write(r["stdout"])
        if r["exit_code"] not in step.get("ok", [0]):
            return r["exit_code"] or 1, records, "\n".join(outs), "\n".join(errs)
    return 0, records, "\n".join(outs), "\n".join(errs)
