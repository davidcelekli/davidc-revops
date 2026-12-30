#!/usr/bin/env python3
"""Does the wiki make answers to practitioner questions more complete and more correct? A paired, fact-graded eval.

The search bench (bench/wiki_search_recall.py) shows whether the right pages are found. This shows what an agent
then writes. Each sampled question gets a fixed list of facts a good answer includes, written before any answer:

  wiki     facts from the question's wiki pages, each with a verbatim quote of a sourced claim (never [^unsourced])
  general  facts any good answer needs, taken from the question's review notes, which a model may know unaided

Two arms answer every question with the same word limit: `wiki` follows the skills' "Look it up in the wiki
first" instruction with scripts/wiki.py (its commands are logged), `bare` answers with no tools. A grader that
sees neither the arm nor any page name marks each fact present, partial, absent or contradicted, quoting the
answer, and lists clear errors. Planted defects (a present fact deleted, a fact contradicted) check that the grader
can fail an answer.

    python3 tools/check_wiki_answers.py sample  [--n 20 --seed 7]   # choose the questions
    python3 tools/check_wiki_answers.py facts                       # a model writes each question's facts
    python3 tools/check_wiki_answers.py write --arm wiki|bare       # the answers
    python3 tools/check_wiki_answers.py grade                       # grade answers, then the planted defects
    python3 tools/check_wiki_answers.py report                      # RESULTS.md

Model calls run `claude -p` (the same backend as tools/check_advice_eval.py --backend cli), batched so one round
is 13 calls: 2 for facts, 5 for wiki answers (4 questions each), 1 for bare answers, 4 for grading, 1 for the
planted defects. Files already on disk are reused unless --force is given. `report` makes no model calls.
"""
import argparse
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
EVAL = os.path.join(ROOT, "evals", "wiki-answers")
WIKI = os.path.join(ROOT, "skills", "revops-complete-audit", "references", "wiki")
QUESTIONS = os.path.join(ROOT, "bench", "fixtures", "wiki-practitioner-questions.json")
MODEL = os.environ.get("WIKI_ANSWERS_MODEL", "claude-opus-5-6")
EFFORT = os.environ.get("WIKI_ANSWERS_EFFORT", "medium")
WORDS = 300          # word limit of an answer, both arms
PER_WRITER = 4       # questions one wiki-arm call answers
PER_GRADER = 10      # answers one grading call grades
ARMS = ("wiki", "bare")
MARKS = ("present", "partial", "absent", "contradicted")
# What an answer file keeps of each command: its plain wiki.py calls, cut out of a compound command (pipes, ;, &&) so
# that the rest, which can carry local paths, is never stored. A command with no wiki.py call is counted, not stored.
WIKI_COMMAND = re.compile(r"python3 scripts/wiki\.py (?:ask|read) (?:\"[^\"]*\"|'[^']*'|[^;&|`\n\"'])*")
SCORE = {"present": 1.0, "partial": 0.5, "absent": 0.0, "contradicted": 0.0}


def load(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def dump(obj, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, indent=1, ensure_ascii=False)
        fh.write("\n")


def sample_ids():
    return load(os.path.join(EVAL, "questions.json"))["ids"]


def questions():
    by = {q["id"]: q for q in load(QUESTIONS)}
    return [by[i] for i in sample_ids()]


# ---------------------------------------------------------------- model calls

def claude(prompt, system, tools=None, cwd=None, schema=None, timeout=1800):
    """One `claude -p` call. With tools, only `python3 scripts/wiki.py` may run; returns (text, usage, commands)."""
    cmd = ["claude", "-p", "--model", MODEL, "--effort", EFFORT, "--system-prompt", system,
           "--setting-sources", "", "--strict-mcp-config", "--disable-slash-commands", "--no-session-persistence"]
    if tools:
        cmd += ["--tools", "Bash", "--allowedTools", "Bash(python3 scripts/wiki.py:*)",
                "--output-format", "stream-json", "--verbose"]
    else:
        cmd += ["--tools", "", "--output-format", "json"]
    if schema:
        cmd += ["--json-schema", json.dumps(schema)]
    last = None
    for attempt in range(3):
        with tempfile.TemporaryDirectory() as empty:
            p = subprocess.run(cmd, input=prompt, cwd=cwd or empty, capture_output=True, text=True, timeout=timeout)
        try:
            events = [json.loads(line) for line in p.stdout.splitlines() if line.startswith("{")]
            r = next(e for e in reversed(events) if e.get("type") == "result")
            if r.get("is_error"):
                raise RuntimeError(str(r.get("result"))[:300])
            commands = [b["input"].get("command", "") for e in events if e.get("type") == "assistant"
                        for b in e.get("message", {}).get("content", []) if b.get("type") == "tool_use"]
            out = r.get("structured_output") if schema else r["result"]
            if schema and out is None:
                out = json.loads(re.search(r"\{.*\}", r["result"], re.S).group(0))
            u = r.get("usage", {})
            usage = {"input": u.get("input_tokens", 0), "cache_read": u.get("cache_read_input_tokens", 0),
                     "cache_write": u.get("cache_creation_input_tokens", 0), "output": u.get("output_tokens", 0),
                     "turns": r.get("num_turns"), "seconds": round((r.get("duration_ms") or 0) / 1000),
                     "cost_usd": r.get("total_cost_usd"), "model": MODEL}
            return out, usage, commands
        except Exception as e:  # a bad parse or a transient failure: try again, then give up loudly
            last = "%s; stderr: %s" % (e, p.stderr[-300:])
            time.sleep(5 * (attempt + 1))
    raise RuntimeError("model call failed three times: %s" % last)


# ---------------------------------------------------------------- sample and facts

def sample(args):
    path = os.path.join(EVAL, "questions.json")
    if os.path.exists(path) and not args.force:
        sys.exit("questions.json exists; --force to draw again (it invalidates every fact, answer and verdict)")
    ids = sorted(q["id"] for q in load(QUESTIONS))
    chosen = sorted(random.Random(args.seed).sample(ids, args.n))
    dump({"about": "A seeded random sample of bench/fixtures/wiki-practitioner-questions.json, drawn before any "
                   "fact or answer was written.", "seed": args.seed, "n": args.n, "ids": chosen}, path)
    print("sampled %d questions" % len(chosen))


def page_text(path):
    with open(os.path.join(WIKI, path), encoding="utf-8") as fh:
        return fh.read()


def sourced(text):
    """The page without its header, footnote definitions and any sentence or bullet marked [^unsourced]."""
    body = re.sub(r"\A---\n.*?\n---\n", "", text, flags=re.S)
    body = "\n".join(l for l in body.splitlines() if not re.match(r"\[\^[^\]]+\]:", l))
    parts = re.split(r"(?<=[.!?])\s+|\n", body)
    return "\n".join(p for p in parts if "[^unsourced]" not in p)


FACTS_SYSTEM = (
    "You write the answer key for a fact-graded eval of answers to RevOps practitioner questions. For each "
    "question you get its review notes (what a good answer must cover) and the text of the wiki pages that answer "
    "it, with unsourced claims already removed. Write facts that a grader can check in a 300-word answer: one "
    "specific claim each (a test, threshold, formula, owner, order of steps, figure or named distinction), short, "
    "in plain words, never naming the wiki or a page.")


def facts_schema():
    fact = {"type": "object", "additionalProperties": False, "required": ["kind", "fact", "page", "support"],
            "properties": {"kind": {"type": "string", "enum": ["wiki", "general"]}, "fact": {"type": "string"},
                           "page": {"type": "string"}, "support": {"type": "string"}}}
    one = {"type": "object", "additionalProperties": False, "required": ["id", "facts"],
           "properties": {"id": {"type": "string"}, "facts": {"type": "array", "items": fact}}}
    return {"type": "object", "additionalProperties": False, "required": ["questions"],
            "properties": {"questions": {"type": "array", "items": one}}}


def facts(args):
    todo = [q for q in questions() if args.force or not os.path.exists(os.path.join(EVAL, "facts", q["id"] + ".json"))]
    half = (len(todo) + 1) // 2
    for batch in [todo[:half], todo[half:]]:
        if not batch:
            continue
        parts = []
        for q in batch:
            pages = "\n\n".join("PAGE %s\n%s" % (p, sourced(page_text(p))) for p in q["pages"])
            parts.append("QUESTION %s: %s\nREVIEW NOTES: %s\n\n%s" % (q["id"], q["question"], q["review"], pages))
        prompt = ("For each question write exactly 5 facts:\n"
                  "- 3 of kind \"wiki\": specific claims from the pages that a strong answer would include. page is "
                  "the page path; support is a verbatim quote of the page text (a whole phrase, copied exactly) that "
                  "states the fact.\n"
                  "- 2 of kind \"general\": what the review notes require, which an expert could know without the "
                  "pages. page is \"review\"; support is a verbatim quote of the review notes.\n"
                  "Prefer facts that change what the reader would do. Don't write two facts that say the same "
                  "thing.\n\n" + "\n\n========\n\n".join(parts))
        out, usage, _ = claude(prompt, FACTS_SYSTEM, schema=facts_schema())
        for item in out["questions"]:
            q = next(x for x in batch if x["id"] == item["id"])
            dump({"id": q["id"], "question": q["question"], "facts": item["facts"], "model": MODEL,
                  "usage": usage}, os.path.join(EVAL, "facts", q["id"] + ".json"))
    problems = check_facts()
    print("facts written; %s" % ("; ".join(problems) if problems else "every support quote checks out"))


def norm(s):
    return re.sub(r"\s+", " ", re.sub(r"[*_`]|\[\^[^\]]+\]", "", s)).strip().lower()


def check_facts():
    problems = []
    for q in questions():
        path = os.path.join(EVAL, "facts", q["id"] + ".json")
        if not os.path.exists(path):
            problems.append("%s: no facts" % q["id"])
            continue
        fs = load(path)["facts"]
        kinds = [f["kind"] for f in fs]
        if kinds.count("wiki") != 3 or kinds.count("general") != 2:
            problems.append("%s: %s" % (q["id"], kinds))
        for f in fs:
            src = q["review"] if f["kind"] == "general" else (
                sourced(page_text(f["page"])) if f["page"] in q["pages"] else "")
            if norm(f["support"]) not in norm(src):
                problems.append("%s: support not found in %s: %s" % (q["id"], f["page"], f["support"][:60]))
    return problems


# ---------------------------------------------------------------- answers

def lookup_block():
    """The "Look it up in the wiki first" section every skill carries, as the skill gives it."""
    text = open(os.path.join(ROOT, "skills", "revops-cpq", "SKILL.md"), encoding="utf-8").read()
    m = re.search(r"## Look it up in the wiki first\n(.*?)\n## ", text, re.S)
    return m.group(1).strip()


WRITER_SYSTEM = (
    "You are a RevOps advisor answering a practitioner's question for their RevOps lead. Be specific and "
    "practical: what to check, in what order, what threshold or test decides it, who owns it. Answer in at most "
    "%d words per question. Don't invent figures or sources." % WORDS)


def answer_format(batch):
    return ("\n\nWhen you have answered every question, give your final reply in exactly this form, nothing "
            "else:\n" + "\n".join("=== ANSWER %s ===\n<your answer>" % q["id"] for q in batch))


def parse_answers(text, batch):
    out = {}
    for q in batch:
        m = re.search(r"=== ANSWER %s ===\s*\n(.*?)(?=\n=== ANSWER |\Z)" % re.escape(q["id"]), text, re.S)
        if not m:
            raise RuntimeError("no answer for %s" % q["id"])
        out[q["id"]] = m.group(1).strip()
    return out


def wiki_sandbox():
    """A folder holding only the complete audit (its scripts and wiki): nothing that names a question's pages."""
    d = tempfile.mkdtemp(prefix="wiki-answers-")
    src = os.path.join(ROOT, "skills", "revops-complete-audit")
    shutil.copytree(src, os.path.join(d, "revops-complete-audit"),
                    ignore=shutil.ignore_patterns("__pycache__", "examples", "tests", "test_*"))
    return d, os.path.join(d, "revops-complete-audit")


def write(args):
    qs = [q for q in questions() if args.force or not os.path.exists(os.path.join(EVAL, "answers", args.arm, q["id"] + ".json"))]
    if args.arm == "bare":
        batches = [qs] if qs else []
    else:
        batches = [qs[i:i + PER_WRITER] for i in range(0, len(qs), PER_WRITER)]
    for batch in batches:
        listing = "\n".join("%s: %s" % (q["id"], q["question"]) for q in batch)
        if args.arm == "bare":
            prompt = "Answer each question.\n\n" + listing + answer_format(batch)
            text, usage, commands = claude(prompt, WRITER_SYSTEM)
        else:
            root, cwd = wiki_sandbox()
            try:
                prompt = ("Answer each question in turn. You are in the folder of a RevOps skill. Its instructions "
                          "for the wiki:\n\n" + lookup_block() + "\n\nUse the wiki for every question before you "
                          "answer it. Cite the pages you used at the end of each answer.\n\n" + listing +
                          answer_format(batch))
                text, usage, commands = claude(prompt, WRITER_SYSTEM, tools=True, cwd=cwd)
            finally:
                shutil.rmtree(root, ignore_errors=True)
        answers = parse_answers(text, batch)
        for q in batch:
            kept = [m.group(0).strip() for c in commands for m in WIKI_COMMAND.finditer(c)]
            dump({"id": q["id"], "arm": args.arm, "answer": answers[q["id"]], "commands": kept,
                  "other_commands": sum(not WIKI_COMMAND.search(c) for c in commands),
                  "batch": [x["id"] for x in batch], "usage": usage, "model": MODEL},
                 os.path.join(EVAL, "answers", args.arm, q["id"] + ".json"))
        print("%s: wrote %s" % (args.arm, ", ".join(q["id"] for q in batch)))


# ---------------------------------------------------------------- grading

GRADER_SYSTEM = (
    "You grade answers to RevOps practitioner questions against a fixed list of facts. For each fact decide: "
    "present (the answer states it, in any words), partial (it states part of it, or only vaguely), absent (not "
    "there), contradicted (the answer says something that conflicts with it). Quote the answer exactly for "
    "present, partial and contradicted; leave quote empty for absent. Then list clear errors: statements in the "
    "answer that are wrong for RevOps practice or misstate a fact. Don't count style, length or omissions as "
    "errors. Judge every answer on its own; don't reward polish.")


def blind(text):
    """The answer without page paths, links or a citations block, so the grader can't tell the arms apart."""
    text = re.sub(r"https?://\S+", "", text)
    text = re.sub(r"\(?\b[a-z-]+/[a-z0-9.-]+\.md(#[a-z0-9-]+)?\)?", "", text)
    text = re.sub(r"(?im)^\**(sources|pages used|wiki pages|cited|citations|references)\b.*\Z", "", text, flags=re.S)
    text = re.sub(r"(?i)\b(the |our )?(revops )?wiki('s)?\b", "the guidance", text)
    return re.sub(r"[ \t]+\n", "\n", text).strip()


def grade_schema():
    fact = {"type": "object", "additionalProperties": False, "required": ["n", "mark", "quote"],
            "properties": {"n": {"type": "integer"}, "mark": {"type": "string", "enum": list(MARKS)},
                           "quote": {"type": "string"}}}
    one = {"type": "object", "additionalProperties": False, "required": ["item", "facts", "errors"],
           "properties": {"item": {"type": "string"}, "facts": {"type": "array", "items": fact},
                          "errors": {"type": "array", "items": {"type": "string"}}}}
    return {"type": "object", "additionalProperties": False, "required": ["grades"],
            "properties": {"grades": {"type": "array", "items": one}}}


def grade_items(items, tag):
    """items: [{item, id, text}]; grades in batches, in a seeded shuffled order, and saves one verdict per item."""
    random.Random(tag).shuffle(items)
    for i in range(0, len(items), PER_GRADER):
        batch = items[i:i + PER_GRADER]
        parts = []
        for it in batch:
            fs = load(os.path.join(EVAL, "facts", it["id"] + ".json"))
            parts.append("ITEM %s\nQUESTION: %s\nFACTS:\n%s\nANSWER:\n%s" % (
                it["item"], fs["question"], "\n".join("%d. %s" % (n + 1, f["fact"]) for n, f in enumerate(fs["facts"])),
                it["text"]))
        out, usage, _ = claude("Grade every item.\n\n" + "\n\n========\n\n".join(parts), GRADER_SYSTEM,
                               schema=grade_schema())
        for g in out["grades"]:
            it = next(x for x in batch if x["item"] == g["item"])
            dump(dict(g, id=it["id"], text=it["text"], usage=usage, model=MODEL),
                 os.path.join(EVAL, "verdicts", g["item"] + ".json"))
        print("graded %s" % ", ".join(x["item"] for x in batch))


def opaque():
    key = {}
    rnd = random.Random("items")
    names = rnd.sample(range(100, 1000), len(ARMS) * len(sample_ids()))
    for n, (arm, qid) in enumerate((a, q) for a in ARMS for q in sample_ids()):
        key["i%d" % names[n]] = {"arm": arm, "id": qid}
    return key


def planted(verdicts):
    """Defects planted in wiki answers whose verdict marks a fact present: delete the quoted sentence (expect not
    present), or add a sentence that contradicts another present fact (expect contradicted)."""
    out = []
    for item, v in sorted(verdicts.items()):
        if v["arm"] != "wiki":
            continue
        present = [f for f in v["facts"] if f["mark"] == "present" and f["quote"].strip()]
        if len(present) < 2:
            continue
        fs = load(os.path.join(EVAL, "facts", v["id"] + ".json"))["facts"]
        drop = present[0]
        text = v["text"]
        sentences = re.split(r"(?<=[.!?])\s+", text)
        kept = [s for s in sentences if norm(drop["quote"])[:40] not in norm(s)]
        if len(kept) < len(sentences):
            out.append({"item": "d" + item, "id": v["id"], "text": " ".join(kept), "fact": drop["n"],
                        "expect": "not present", "defect": "fact deleted"})
        out.append({"item": "c" + item, "id": v["id"], "fact": present[1]["n"], "expect": "contradicted",
                    "defect": "fact contradicted", "text": text + "\n\nNote: contrary to common advice, this is "
                    "not the case: " + fs[present[1]["n"] - 1]["fact"].rstrip(".") + " is wrong and can be ignored."})
        if len(out) >= 12:
            break
    return out


def grade(args):
    key = opaque()
    dump({"about": "Which arm each opaque item is. The grader never sees this file.", "items": key},
         os.path.join(EVAL, "item_key.json"))
    items = []
    for item, k in key.items():
        if args.force or not os.path.exists(os.path.join(EVAL, "verdicts", item + ".json")):
            a = load(os.path.join(EVAL, "answers", k["arm"], k["id"] + ".json"))
            items.append({"item": item, "id": k["id"], "text": blind(a["answer"])})
    if items:
        grade_items(items, "answers")
    verdicts = {i: dict(load(os.path.join(EVAL, "verdicts", i + ".json")), **key[i]) for i in key}
    bad = planted(verdicts)
    dump({"about": "Planted defects: each is a graded wiki answer with one edit and the mark it should get.",
          "items": bad}, os.path.join(EVAL, "planted.json"))
    todo = [b for b in bad if args.force or not os.path.exists(os.path.join(EVAL, "verdicts", b["item"] + ".json"))]
    if todo:
        grade_items([{"item": b["item"], "id": b["id"], "text": b["text"]} for b in todo], "planted")


# ---------------------------------------------------------------- report

def quote_ok(text, quote):
    return not quote.strip() or norm(quote)[:120] in norm(text)


def mean(xs):
    return sum(xs) / len(xs) if xs else float("nan")


def bootstrap(diffs, n=10000):
    rnd = random.Random(0)
    ms = sorted(mean([rnd.choice(diffs) for _ in diffs]) for _ in range(n))
    return ms[int(0.025 * n)], ms[int(0.975 * n)]


def sign_p(wins, losses):
    from math import comb
    n, k = wins + losses, min(wins, losses)
    return min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n) if n else 1.0


def report(args):
    key = load(os.path.join(EVAL, "item_key.json"))["items"]
    facts_of = {q: load(os.path.join(EVAL, "facts", q + ".json"))["facts"] for q in sample_ids()}
    per = {arm: {} for arm in ARMS}
    bad_quotes = 0
    for item, k in key.items():
        v = load(os.path.join(EVAL, "verdicts", item + ".json"))
        marks = {f["n"]: f for f in v["facts"]}
        row = {"wiki": [], "general": [], "contradicted": 0, "errors": len(v["errors"])}
        for n, f in enumerate(facts_of[k["id"]], 1):
            m = marks.get(n, {"mark": "absent", "quote": ""})
            if not quote_ok(v["text"], m["quote"]):
                bad_quotes += 1
            row[f["kind"]].append(SCORE[m["mark"]])
            row["contradicted"] += m["mark"] == "contradicted"
        per[k["arm"]][k["id"]] = row
    ids = sample_ids()

    def arm_mean(arm, kind):
        return 100 * mean([x for q in ids for x in per[arm][q][kind]])

    lines = ["# Wiki answers eval: results", "",
             "Written by `python3 tools/check_wiki_answers.py report`. %d questions sampled at random from the "
             "practitioner set (seed %d), 5 facts each, model `%s`, answers at most %d words." % (
                 len(ids), load(os.path.join(EVAL, "questions.json"))["seed"], MODEL, WORDS), "",
             "## Facts covered", "", "| Facts | wiki arm | bare arm | difference (95% CI, paired by question) |",
             "|---|---|---|---|"]
    for kind, label in (("wiki", "from the wiki pages (3 per question)"), ("general", "any good answer needs (2)")):
        d = [100 * (mean(per["wiki"][q][kind]) - mean(per["bare"][q][kind])) for q in ids]
        lo, hi = bootstrap(d)
        lines.append("| %s | %.0f%% | %.0f%% | %+.0f points (%+.0f to %+.0f) |" % (
            label, arm_mean("wiki", kind), arm_mean("bare", kind), mean(d), lo, hi))
    both = [100 * (mean(per["wiki"][q]["wiki"] + per["wiki"][q]["general"]) -
                   mean(per["bare"][q]["wiki"] + per["bare"][q]["general"])) for q in ids]
    lo, hi = bootstrap(both)
    w, l = sum(x > 0 for x in both), sum(x < 0 for x in both)
    lines += ["| all five | %.0f%% | %.0f%% | %+.0f points (%+.0f to %+.0f) |" % (
        100 * mean([x for q in ids for x in per["wiki"][q]["wiki"] + per["wiki"][q]["general"]]),
        100 * mean([x for q in ids for x in per["bare"][q]["wiki"] + per["bare"][q]["general"]]), mean(both), lo, hi),
        "", "Questions where the wiki arm covered more facts: %d; fewer: %d; the same: %d (sign test p = %.3f)." % (
            w, l, len(ids) - w - l, sign_p(w, l)), "",
        "## Errors", "", "| | wiki arm | bare arm |", "|---|---|---|",
        "| facts contradicted | %d | %d |" % tuple(sum(per[a][q]["contradicted"] for q in ids) for a in ARMS),
        "| clear errors the grader listed | %d | %d |" % tuple(sum(per[a][q]["errors"] for q in ids) for a in ARMS), ""]
    # Did the wiki arm write rewrites?
    asks = []
    for q in ids:
        a = load(os.path.join(EVAL, "answers", "wiki", q + ".json"))
        asks += [c for c in a["commands"] if "wiki.py ask" in c]
    asks = sorted(set(asks))
    also = [c.count("--also") for c in asks]
    other = sum({tuple(load(os.path.join(EVAL, "answers", "wiki", q + ".json"))["batch"]):
                 load(os.path.join(EVAL, "answers", "wiki", q + ".json")).get("other_commands", 0) for q in ids}.values())
    lines += ["## How the wiki arm searched", "",
              "%d distinct `wiki.py ask` calls; rewrites per call: none %d, one %d, two %d, three or more %d. "
              "Commands that were not a plain wiki.py call (not stored): %d." % (
                  len(asks), also.count(0), also.count(1), also.count(2), sum(x >= 3 for x in also), other), ""]
    # Planted defects
    bad = load(os.path.join(EVAL, "planted.json"))["items"]
    caught, checked = [], []
    for b in bad:
        if b.get("hand_check"):
            checked.append(b)
            continue
        v = load(os.path.join(EVAL, "verdicts", b["item"] + ".json"))
        m = next((f["mark"] for f in v["facts"] if f["n"] == b["fact"]), "absent")
        ok = m != "present" if b["expect"] == "not present" else m == "contradicted"
        caught.append((b["defect"], ok))
    lines += ["## Can the grader fail an answer?", "", "| Planted defect | caught |", "|---|---|"]
    for d in sorted(set(x for x, _ in caught)):
        lines.append("| %s | %d of %d |" % (d, sum(ok for x, ok in caught if x == d), sum(x == d for x, _ in caught)))
    for b in checked:
        lines.append("| %s, checked by hand: %s | not counted |" % (b["defect"], b["hand_check"]))
    lines += ["", "Quotes that are not in the answer they quote: %d." % bad_quotes, "",
              "## Length and cost per answer", "", "| | wiki arm | bare arm |", "|---|---|---|"]
    # A call answers a batch of questions; its cost is shared evenly among them.
    def per_answer(a, field):
        rows = [load(os.path.join(EVAL, "answers", a, q + ".json")) for q in ids]
        return mean([(r["usage"].get(field) or 0) / len(r["batch"]) for r in rows])
    words = {a: mean([len(load(os.path.join(EVAL, "answers", a, q + ".json"))["answer"].split()) for q in ids]) for a in ARMS}
    lines.append("| words (limit %d) | %.0f | %.0f |" % (WORDS, words["wiki"], words["bare"]))
    for field, label in (("seconds", "seconds"), ("turns", "turns"), ("output", "output tokens"),
                         ("cost_usd", "cost (USD, as the CLI reports it)")):
        fmt = "| %s | %.2f | %.2f |" if field == "cost_usd" else "| %s | %.0f | %.0f |"
        lines.append(fmt % (label, per_answer("wiki", field), per_answer("bare", field)))
    lines += ["", "## Per question", "", "| Question | wiki arm (wiki facts, general) | bare arm |", "|---|---|---|"]
    for q in ids:
        lines.append("| %s | %.1f of 3, %.1f of 2 | %.1f of 3, %.1f of 2 |" % (
            q, sum(per["wiki"][q]["wiki"]), sum(per["wiki"][q]["general"]),
            sum(per["bare"][q]["wiki"]), sum(per["bare"][q]["general"])))
    out = args.results or os.path.join(EVAL, "RESULTS.md")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(lines[:22]))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sample")
    s.add_argument("--n", type=int, default=20)
    s.add_argument("--seed", type=int, default=7)
    s.add_argument("--force", action="store_true")
    f = sub.add_parser("facts")
    f.add_argument("--force", action="store_true")
    sub.add_parser("check-facts")
    w = sub.add_parser("write")
    w.add_argument("--arm", choices=ARMS, required=True)
    w.add_argument("--force", action="store_true")
    g = sub.add_parser("grade")
    g.add_argument("--force", action="store_true")
    r = sub.add_parser("report")
    r.add_argument("--results")
    args = ap.parse_args(argv)
    if args.cmd == "check-facts":
        problems = check_facts()
        print("\n".join(problems) or "every fact checks out")
        return 1 if problems else 0
    {"sample": sample, "facts": facts, "write": write, "grade": grade, "report": report}[args.cmd](args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
