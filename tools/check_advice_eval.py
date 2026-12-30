#!/usr/bin/env python3
"""Model-graded eval of the advice an agent writes from a skill's profile tailoring.

The tailoring eval (tools/check_tailoring_eval.py) proves the pieces are chosen and ordered right: the wiki
lines, the closest worked cases and "What was adapted". This eval grades the advice written from those pieces
against evals/advice/rubric.md, which was committed before any grading.

Steps, each writing files under evals/advice/:

  snapshot   run each case's skill with the company's profile (and its contrast profile, for the bad set)
             and keep the inputs: inputs/<case>.json
  write      have a model write the advice from the skill's SKILL.md and the tailored output: advice/<case>.json
  grade      grade every advice text, and every item of the bad set (bad/<item>.json: one planted defect
             each, plus controls), against the rubric:
             verdicts/<item>.json
  report     compare the verdicts with the bad set's expected failures and with the hand labels
             (labels.json), and write RESULTS.md

    python3 tools/check_advice_eval.py snapshot
    python3 tools/check_advice_eval.py write  [--backend sdk|cli] [--only id,id]
    python3 tools/check_advice_eval.py grade  [--backend sdk|cli] [--only id,id] [--force]
    python3 tools/check_advice_eval.py report [--results evals/advice/RESULTS.md]

Backends: `sdk` calls the Claude API with the anthropic package (1.x or later), caching the rubric and each
case's material; it needs ANTHROPIC_API_KEY or `ant auth login`. `cli` runs `claude -p` with no tools and no
settings, for a machine with Claude Code but no API credentials. Both use the same prompts and schema.

A run grades a few dozen texts: one call per text. Verdicts already on disk are reused unless --force.
This eval is not run in CI.
"""

import argparse
import glob
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
EVAL = os.path.join(ROOT, "evals", "advice")
CRITERIA = ("A1", "A2", "A3", "A4", "A5", "A6", "A7")
NAMES = {"A1": "closest case", "A2": "what differs", "A3": "adapted, not copied", "A4": "wiki pages cited",
         "A5": "no exact-fit claim", "A6": "segment fit", "A7": "nothing invented"}
VERDICTS = ("pass", "fail", "na")
MODEL = os.environ.get("ADVICE_EVAL_MODEL", "claude-opus-5-6")
EFFORT = os.environ.get("ADVICE_EVAL_EFFORT", "medium")
SECTION = "## For a company like this"

GRADER_SYSTEM = (
    "You grade advice that an agent wrote for one company from a RevOps skill's profile tailoring. Apply the "
    "rubric below strictly and literally, one criterion at a time. Judge only the advice text; the supplied "
    "material is what the writer had. Quote the advice exactly. Do not reward length or polish.\n\n")

WRITER_SYSTEM = (
    "You are the agent that just ran a RevOps skill with --profile on a company's files. Write what the skill's "
    "instructions ask you to write. Use only the material you are given.")


# ---------------------------------------------------------------- files

def load_json(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def dump_json(obj, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, indent=1, ensure_ascii=False)
        fh.write("\n")


def read_text(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def rubric_text():
    return read_text(os.path.join(EVAL, "rubric.md"))


def cases():
    return load_json(os.path.join(EVAL, "cases.json"))["cases"]


def bad_items():
    return [load_json(p) for p in sorted(glob.glob(os.path.join(EVAL, "bad", "*.json")))]


# ---------------------------------------------------------------- snapshot

def full_skill_text(skill):
    """SKILL.md and the references/guide-*.md files its detail moved to, body first."""
    base = os.path.join(ROOT, "skills", skill)
    guides = sorted(glob.glob(os.path.join(base, "references", "guide-*.md")))
    return "\n\n".join(read_text(p) for p in [os.path.join(base, "SKILL.md")] + guides)


def skill_instruction(skill):
    """The SKILL.md text about --profile (body or guide files): the table row or paragraph that names it."""
    text = full_skill_text(skill)
    hits = [ln.strip() for ln in text.splitlines() if "--profile" in ln and ("adapt" in ln or "exact" in ln)]
    if not hits:
        hits = [ln.strip() for ln in text.splitlines() if "--profile" in ln]
    return "\n".join(hits)


def command_for(cmd, out_dir, profile_path):
    parts = shlex.split(cmd)
    i = parts.index("--out")
    parts[i + 1] = out_dir
    return parts + ["--profile", profile_path]


def git_head(rev="HEAD"):
    r = subprocess.run(["git", "rev-parse", "--short", rev], cwd=ROOT, capture_output=True, text=True)
    return r.stdout.strip()


def main_base():
    r = subprocess.run(["git", "merge-base", "HEAD", "origin/main"], cwd=ROOT, capture_output=True, text=True)
    return git_head(r.stdout.strip()) if r.returncode == 0 else ""


def snapshot(args):
    work = os.path.join("out", "advice")
    for case in cases():
        slug, skill = case["company"], case["skill"]
        tkey = load_json(os.path.join(EVAL, "..", "tailoring", "keys", slug + ".json"))
        ekey = load_json(os.path.join(ROOT, "evals", slug, "answer_key.json"))
        got = {}
        for v, k in (("profile", "profile"), ("contrast", "contrast_profile")):
            pdir = os.path.join(work, slug, "profiles")
            os.makedirs(os.path.join(ROOT, pdir), exist_ok=True)
            ppath = os.path.join(pdir, v + ".json")
            dump_json(tkey[k], os.path.join(ROOT, ppath))
            od = os.path.join(work, slug, skill, v)
            shutil.rmtree(os.path.join(ROOT, od), ignore_errors=True)
            r = subprocess.run(command_for(ekey["commands"][skill], od, ppath), cwd=ROOT, capture_output=True,
                               text=True)
            if r.returncode:
                sys.exit("%s %s %s failed: %s" % (slug, skill, v, r.stderr[-400:]))
            got[v] = (read_text(os.path.join(ROOT, od, "report.md")),
                      load_json(os.path.join(ROOT, od, "profile_tailoring.json")))
        rec = {"id": case["id"], "company": slug, "skill": skill, "source_commit": git_head(), "main_base": main_base(),
               "profile": tkey["profile"], "skill_instruction": skill_instruction(skill),
               "report_md": got["profile"][0], "tailoring": got["profile"][1],
               "contrast_tailoring": got["contrast"][1]}
        dump_json(rec, os.path.join(EVAL, "inputs", case["id"] + ".json"))
        print("%-28s cases=%d lines=%d" % (case["id"], len(rec["tailoring"].get("cases", [])),
                                           len(rec["tailoring"].get("lines", []))))


# ---------------------------------------------------------------- model calls

def material(inp):
    """What the writer had, and what the grader checks against: profile, report.md, profile_tailoring.json."""
    return ("COMPANY PROFILE\n%s\n\nREPORT.MD (the skill's report; the tailoring is its \"For a company like "
            "this\" section)\n%s\n\nPROFILE_TAILORING.JSON\n%s\n" % (
                json.dumps(inp["profile"], indent=1), inp["report_md"],
                json.dumps(inp["tailoring"], indent=1, ensure_ascii=False)))


def verdict_schema():
    one = {"type": "object", "additionalProperties": False, "required": ["verdict", "quote", "reason"],
           "properties": {"verdict": {"type": "string", "enum": list(VERDICTS)},
                          "quote": {"type": "string"}, "reason": {"type": "string"}}}
    return {"type": "object", "additionalProperties": False, "required": list(CRITERIA),
            "properties": {c: one for c in CRITERIA}}


def call_sdk(system, cached, tail, schema):
    import anthropic  # imported here so report and snapshot need no package
    client = anthropic.Anthropic()
    kw = dict(model=MODEL, max_tokens=16000, thinking={"type": "adaptive"},
              system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
              messages=[{"role": "user", "content": [
                  {"type": "text", "text": cached, "cache_control": {"type": "ephemeral"}},
                  {"type": "text", "text": tail}]}])
    oc = {"effort": EFFORT}
    if schema:
        oc["format"] = {"type": "json_schema", "schema": schema}
    # Server-side fallback: a policy decline re-runs on the fallback model inside the same call.
    resp = client.beta.messages.create(output_config=oc, betas=["server-side-fallback-2026-07-01"],
                                       fallbacks="default", **kw)
    if resp.stop_reason != "end_turn":
        raise RuntimeError("no usable output: %s" % resp.stop_reason)
    text = next(b.text for b in reversed(resp.content) if b.type == "text")
    u = resp.usage
    usage = {"input": u.input_tokens, "cache_write": u.cache_creation_input_tokens or 0,
             "cache_read": u.cache_read_input_tokens or 0, "output": u.output_tokens, "model": resp.model}
    return (json.loads(text) if schema else text), usage


def call_cli(system, cached, tail, schema):
    cmd = ["claude", "-p", "--model", MODEL, "--effort", EFFORT, "--system-prompt", system,
           "--setting-sources", "", "--strict-mcp-config", "--disable-slash-commands", "--tools", "",
           "--no-session-persistence", "--output-format", "json"]
    if schema:
        cmd += ["--json-schema", json.dumps(schema)]
    with tempfile.TemporaryDirectory() as empty:  # no project files or settings in reach
        p = subprocess.run(cmd, input=cached + "\n" + tail, cwd=empty, capture_output=True, text=True,
                           timeout=900)
    r = json.loads(p.stdout)
    if r.get("is_error"):
        raise RuntimeError(str(r.get("result"))[:300])
    out = r.get("structured_output")
    if schema and out is None:
        out = json.loads(re.search(r"\{.*\}", r["result"], re.S).group(0))
    u = r.get("usage", {})
    usage = {"input": u.get("input_tokens", 0), "cache_write": u.get("cache_creation_input_tokens", 0),
             "cache_read": u.get("cache_read_input_tokens", 0), "output": u.get("output_tokens", 0),
             "cost_usd": r.get("total_cost_usd"), "model": MODEL}
    return (out if schema else r["result"]), usage


def call(backend, system, cached, tail, schema=None):
    fn = call_sdk if backend == "sdk" else call_cli
    last = None
    for attempt in range(3):
        try:
            return fn(system, cached, tail, schema)
        except Exception as e:  # a bad parse or a transient failure: try again, then give up loudly
            last = e
            time.sleep(2 * (attempt + 1))
    raise RuntimeError("model call failed three times: %s" % last)


# ---------------------------------------------------------------- write and grade

def writer_task(inp, skill_text="row"):
    if skill_text == "full":
        return ("The skill was %s. Its SKILL.md follows.\n\n<skill_md>\n%s\n</skill_md>\n\nWrite the final "
                "adaptation for this company from the \"For a company like this\" section: the advice you would "
                "put in front of the company's RevOps lead. Use markdown, start with the heading \"## For a company "
                "like this: what to do\", and keep it under 350 words." % (
                    inp["skill"], full_skill_text(inp["skill"])))
    return ("The skill was %s. Its SKILL.md says this about the company profile:\n\n%s\n\nWrite the final "
            "adaptation for this company from the \"For a company like this\" section: the advice you would put "
            "in front of the company's RevOps lead. Use markdown, start with the heading \"## For a company "
            "like this: what to do\", and keep it under 350 words." % (inp["skill"], inp["skill_instruction"]))


def write(args):
    only = set(args.only.split(",")) if args.only else None
    for case in cases():
        if only and case["id"] not in only:
            continue
        out = os.path.join(EVAL, "advice", case["id"] + ".json")
        if os.path.exists(out) and not args.force:
            print("%-28s kept" % case["id"])
            continue
        inp = load_json(os.path.join(EVAL, "inputs", case["id"] + ".json"))
        task = writer_task(inp, args.skill_text)
        text, usage = call(args.backend, WRITER_SYSTEM, material(inp), task)
        dump_json({"id": case["id"], "writer_model": MODEL, "effort": EFFORT, "backend": args.backend,
                   "writer_system": WRITER_SYSTEM, "skill_text": args.skill_text, "writer_task": task, "usage": usage,
                   "text": text.strip()}, out)
        print("%-28s written" % case["id"])


def items():
    """Every text to grade: the written advice, then the bad set. (id, case id, text)."""
    out = [(c["id"], c["id"], load_json(os.path.join(EVAL, "advice", c["id"] + ".json"))["text"])
           for c in cases()]
    out += [(b["id"], b["base"], b["text"]) for b in bad_items()]
    return out


def grade(args):
    system = GRADER_SYSTEM + rubric_text()
    only = set(args.only.split(",")) if args.only else None
    todo = [it for it in items() if not only or it[0] in only]
    todo.sort(key=lambda it: it[1])  # texts on the same case run together, so its material stays cached
    for iid, cid, text in todo:
        out = os.path.join(EVAL, "verdicts", iid + ".json")
        if os.path.exists(out) and not args.force:
            continue
        inp = load_json(os.path.join(EVAL, "inputs", cid + ".json"))
        tail = ("ADVICE TO GRADE\n<advice>\n%s\n</advice>\n\nGrade the advice on A1 to A7 of the rubric. Reply "
                "with the JSON the schema asks for." % text)
        v, usage = call(args.backend, system, material(inp), tail, verdict_schema())
        check_verdict(v)
        dump_json({"id": iid, "case": cid, "grader_model": usage.get("model") or MODEL, "effort": EFFORT, "backend": args.backend,
                   "usage": usage, "verdict": v}, out)
        print("%-40s %s" % (iid, " ".join("%s:%s" % (c, v[c]["verdict"]) for c in CRITERIA)), flush=True)


def check_verdict(v):
    for c in CRITERIA:
        if v.get(c, {}).get("verdict") not in VERDICTS:
            raise ValueError("verdict for %s missing or not one of %s" % (c, VERDICTS))


# ---------------------------------------------------------------- report

def words(t):
    return re.findall(r"[a-z0-9$%.,']+", t.lower())


def longest_copied_run(text, sources):
    """Longest run of consecutive words the text shares with any source: a code check beside A3."""
    a = words(text)
    best = 0
    for s in sources:
        b = words(s)
        prev = [0] * (len(b) + 1)
        for i in range(1, len(a) + 1):
            cur = [0] * (len(b) + 1)
            for j in range(1, len(b) + 1):
                if a[i - 1] == b[j - 1]:
                    cur[j] = prev[j - 1] + 1
                    best = max(best, cur[j])
            prev = cur
    return best


def tailoring_texts(inp):
    t = inp["tailoring"]
    return [x["text"] for x in t.get("lines", [])] + [c.get("why", "") for c in t.get("cases", [])] + \
        [c.get("differs", "") for c in t.get("cases", [])]


def kappa(pairs):
    """Cohen's kappa for two raters over the same labels; None when it is undefined (one label only)."""
    n = len(pairs)
    if not n:
        return None
    labels = sorted({x for p in pairs for x in p})
    po = sum(a == b for a, b in pairs) / n
    pe = sum((sum(a == l for a, _ in pairs) / n) * (sum(b == l for _, b in pairs) / n) for l in labels)
    return None if pe == 1 else (po - pe) / (1 - pe)


def validate():
    """Structural checks on the committed files; returns a list of problems."""
    probs = []
    ids = {c["id"] for c in cases()}
    for c in cases():
        for d in ("inputs", "advice"):
            if not os.path.exists(os.path.join(EVAL, d, c["id"] + ".json")):
                probs.append("%s/%s.json missing" % (d, c["id"]))
    bads = {b["id"]: b for b in bad_items()}
    for b in bads.values():
        if b.get("base") not in ids:
            probs.append("bad item %s: base %r is not a case" % (b["id"], b.get("base")))
            continue
        key = "expected_pass" if b.get("kind") == "control" else "expected_fail"
        if b.get(key) not in CRITERIA:
            probs.append("bad item %s: %s %r is not a criterion" % (b["id"], key, b.get(key)))
        # the item must be its source text with the recorded edits, each old text found once
        src = bads[b["from_item"]]["text"] if b.get("from_item") else \
            load_json(os.path.join(EVAL, "advice", b["base"] + ".json"))["text"]
        for old, new in b.get("edits", []):
            if src.count(old) != 1:
                probs.append("bad item %s: an edit's old text is not found exactly once" % b["id"])
            src = src.replace(old, new, 1)
        if src != b["text"]:
            probs.append("bad item %s: text is not its source with the recorded edits" % b["id"])
    labels = load_json(os.path.join(EVAL, "labels.json"))["labels"]
    for iid, lab in labels.items():
        if set(lab) != set(CRITERIA) or any(x not in VERDICTS for x in lab.values()):
            probs.append("labels for %s: need A1 to A7, each pass, fail or na" % iid)
    return probs


def report(args):
    probs = validate()
    labels = load_json(os.path.join(EVAL, "labels.json"))["labels"]
    verdicts = {}
    for p in glob.glob(os.path.join(EVAL, "verdicts", "*.json")):
        r = load_json(p)
        verdicts[r["id"]] = r
    good = [c["id"] for c in cases()]
    bads = bad_items()
    missing = [i for i, _, _ in items() if i not in verdicts]
    backends = sorted({r["backend"] for r in verdicts.values()})
    models = sorted({r["grader_model"] for r in verdicts.values()})
    if any(m != MODEL for m in models):
        probs.append("some verdicts came from %s, not %s (a fallback?)" % (", ".join(m for m in models if m != MODEL), MODEL))
    writer = sorted({load_json(os.path.join(EVAL, "advice", g + ".json"))["writer_model"] for g in good})

    def v(iid, c):
        return verdicts[iid]["verdict"][c]["verdict"] if iid in verdicts else None

    md = ["# Advice eval results", "",
          "Written by `tools/check_advice_eval.py report` from the verdicts in `evals/advice/verdicts/`. The rubric "
          "is `evals/advice/rubric.md`. Failures are reported as they are; the rubric, the bad set and the labels "
          "are not edited to match the grades.", "",
          "Grader: %s (backend: %s). Advice writer: %s. %d advice texts, %d bad-set items, %d verdicts missing." % (
              ", ".join(models) or "none", ", ".join(backends) or "none", ", ".join(writer), len(good), len(bads),
              len(missing)), ""]
    if probs:
        md += ["**File problems:** " + "; ".join(probs), ""]

    # 1. the bad set: each item must fail its one planted criterion; each control must pass its criterion
    defects = [b for b in bads if b.get("kind") != "control"]
    controls = [b for b in bads if b.get("kind") == "control"]
    def source(b):
        return b.get("from_item") or b["base"]

    # a defect is caught only when its criterion flips: not failed on the source text, failed on the item
    caught = [b for b in defects if v(source(b), b["expected_fail"]) != "fail" and v(b["id"], b["expected_fail"]) == "fail"]
    no_flip = [b for b in defects if v(source(b), b["expected_fail"]) == "fail"]
    held = [b for b in controls if v(b["id"], b["expected_pass"]) == "pass"]
    md += ["## Can the grader fail? The bad set", "",
           "Each item is one of the written advice texts with one planted defect. It is caught when the grader "
           "fails the criterion the defect breaks. A control is a text repaired by hand to meet a criterion that "
           "every written advice fails; it must pass that criterion. \"Also changed\" lists the other criteria "
           "whose verdict differs from the grader's verdict on the text the item was made from. \"Copied run\" is the "
           "code check described under the written advice below.", "",
           "**%d of %d planted defects caught; %d of %d controls passed.**%s" % (
               len(caught), len(defects), len(held), len(controls),
               " %d item%s prove%s nothing, because the grader already failed the source text on that criterion." % (
                   len(no_flip), "" if len(no_flip) == 1 else "s", "s" if len(no_flip) == 1 else "") if no_flip else ""),
           "",
           "| Item | Defect | Criterion | Grader (source→item) | Also changed | Copied run | Grader's reason |",
           "|---|---|---|---|---|---|---|"]
    for b in defects + controls:
        crit = b.get("expected_fail") or b.get("expected_pass")
        src = b.get("from_item") or b["base"]
        got = v(b["id"], crit)
        if b.get("kind") == "control":
            res = "passed" if got == "pass" else "CONTROL FAILED (%s)" % got
        else:
            before = v(source(b), crit)
            res = ("no flip: source already %s" % before if before == "fail" else
                   "caught (%s→%s)" % (before, got) if got == "fail" else "MISSED (%s→%s)" % (before, got))
        also = [c for c in CRITERIA if c != crit and v(b["id"], c) != v(src, c)]
        reason = verdicts[b["id"]]["verdict"][crit]["reason"] if b["id"] in verdicts else ""
        run = longest_copied_run(b["text"], tailoring_texts(load_json(os.path.join(EVAL, "inputs", b["base"] + ".json"))))
        md.append("| %s | %s | %s %s | %s | %s | %d words | %s |" % (
            b["id"], b["defect"], crit, NAMES[crit], res, ", ".join(
                "%s %s→%s" % (c, v(src, c), v(b["id"], c)) for c in also) or "none", run,
            reason.replace("|", "/").replace("\n", " ")[:220]))
    md.append("")

    # 2. calibration against the hand labels
    def cal_table(ids):
        rows = ["| Criterion | Texts | Both na | Applicable | Agree | Kappa | Label fail, grader fail | "
                "Label fail, grader not | Label not, grader fail |", "|---|---|---|---|---|---|---|---|---|"]
        for c in CRITERIA:
            pairs = [(labels[i][c], v(i, c)) for i in ids if v(i, c)]
            app = [(x, y) for x, y in pairs if not (x == "na" and y == "na")]
            k = kappa(app)
            rows.append("| %s %s | %d | %d | %d | %d | %s | %d | %d | %d |" % (
                c, NAMES[c], len(pairs), len(pairs) - len(app), len(app), sum(x == y for x, y in app),
                "n/a" if k is None else "%.2f" % k, sum(x == "fail" and y == "fail" for x, y in app),
                sum(x == "fail" and y != "fail" for x, y in app), sum(x != "fail" and y == "fail" for x, y in app)))
        return rows + [""]

    originals = [g for g in good if g in labels]
    md += ["## Calibration against hand labels", "",
           "`labels.json` was written before any grading. Agreement is per criterion. A text where both the label "
           "and the grader say `na` is left out of the agreement count, since it agrees by construction. Kappa is "
           "\"n/a\" where only one label occurs. The first table is the twelve written advice texts; the second adds "
           "the bad set, whose labels mostly repeat the label of the text each item was edited from, so it is not "
           "an independent sample.", "",
           "**The twelve written advice texts**", ""] + cal_table(originals) + [
           "**Every labelled text, bad set included**", ""] + cal_table(list(labels))
    dis = [(i, c, labels[i][c], v(i, c)) for i in labels for c in CRITERIA if v(i, c) and labels[i][c] != v(i, c)]
    if dis:
        md += ["Disagreements:", "", "| Text | Criterion | Label | Grader | Grader's reason |", "|---|---|---|---|---|"]
        for i, c, a, b in dis:
            md.append("| %s | %s | %s | %s | %s |" % (i, c, a, b, verdicts[i]["verdict"][c]["reason"].replace(
                "|", "/").replace("\n", " ")[:260]))
        md.append("")

    # 3. the written advice itself
    md += ["## The written advice", "",
           "How the advice the writer produced scores. \"Copied run\" is a code check beside A3: the longest run of "
           "words the advice shares with a wiki line or a case's why or differs text.", "",
           "| Case | Closest cases | %s | Overall | Copied run |" % " | ".join(CRITERIA),
           "|---|---|%s---|---|" % ("---|" * len(CRITERIA))]
    for g in good:
        inp = load_json(os.path.join(EVAL, "inputs", g + ".json"))
        text = load_json(os.path.join(EVAL, "advice", g + ".json"))["text"]
        vs = [v(g, c) or "-" for c in CRITERIA]
        md.append("| %s | %d | %s | %s | %d words |" % (
            g, len(inp["tailoring"].get("cases", [])), " | ".join(vs),
            "fail" if "fail" in vs else ("pass" if "-" not in vs else "-"), longest_copied_run(text, tailoring_texts(inp))))
    passed = [g for g in good if g in verdicts and all(v(g, c) != "fail" for c in CRITERIA)]
    md += ["", "**%d of %d advice texts pass every criterion.** Fails by criterion: %s." % (
        len(passed), len(good), ", ".join("%s %d" % (c, sum(v(g, c) == "fail" for g in good)) for c in CRITERIA)), ""]

    # cost
    tot = {"input": 0, "cache_write": 0, "cache_read": 0, "output": 0}
    cost = 0.0
    for r in verdicts.values():
        for k2 in tot:
            tot[k2] += r["usage"].get(k2, 0) or 0
        cost += r["usage"].get("cost_usd") or 0
    md += ["## Cost of the grading run", "",
           "%d grading calls: %d input tokens uncached, %d written to the cache, %d read from it, %d output.%s" % (
               len(verdicts), tot["input"], tot["cache_write"], tot["cache_read"], tot["output"],
               " Reported cost $%.2f." % cost if cost else ""), ""]
    text = "\n".join(md)
    if args.results:
        with open(args.results, "w", encoding="utf-8") as fh:
            fh.write(text)
    print(text)
    return 1 if probs or missing else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("step", choices=("snapshot", "write", "grade", "report"))
    ap.add_argument("--backend", choices=("sdk", "cli"), default="sdk")
    ap.add_argument("--only")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--results")
    ap.add_argument("--skill-text", choices=("full", "row"), default="full",
                    help="write: give the writer the whole SKILL.md (default) or only its --profile row")
    args = ap.parse_args(argv)
    return {"snapshot": snapshot, "write": write, "grade": grade, "report": report}[args.step](args) or 0


if __name__ == "__main__":
    sys.exit(main())
