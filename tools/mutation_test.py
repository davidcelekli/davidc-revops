#!/usr/bin/env python3
"""Mutation testing for the Python skills: do the unit tests notice when the code is wrong?

For each skill, makes small deliberate mistakes in its own scripts (one at a time, chosen by seed), runs that skill's
unit tests against each, and counts a mistake as caught ("killed") when a test fails or the suite times out, and as
missed ("survived") when every test still passes. Survivors point at code the tests don't pin down.

The mistakes are the usual ones: a comparison flipped or loosened (< to <=, == to !=), arithmetic swapped (+ to -,
* to /), and/or swapped, a condition negated, a number moved by one, True and False swapped. Some survivors are
equivalent mutants (the change makes no difference to behaviour), so a kill rate is never expected to reach 100%.

All work happens in a temporary copy of the repository; the checkout itself is never edited. Shared helper files
(tools/check_shared_copies.py SHARED_NAMES) are left out, as are the TypeScript skills. Standard library only.

  python3 tools/mutation_test.py --skills revops-win-loss --mutants 40 --seed 1
  python3 tools/mutation_test.py --all --mutants 25 --json out/mutation.json
"""
import argparse
import ast
import copy
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from check_shared_copies import SHARED_NAMES  # noqa: E402

COPY_SKIP = {".git", "node_modules", "__pycache__"}   # at any depth
ROOT_SKIP = {"bench", "out"}   # only at the repo root: a skill may keep its own bench/ folder

CMP_SWAP = {ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE, ast.GtE: ast.Gt, ast.Eq: ast.NotEq,
            ast.NotEq: ast.Eq, ast.In: ast.NotIn, ast.NotIn: ast.In, ast.Is: ast.IsNot, ast.IsNot: ast.Is}
BIN_SWAP = {ast.Add: ast.Sub, ast.Sub: ast.Add, ast.Mult: ast.Div, ast.Div: ast.Mult, ast.FloorDiv: ast.Div,
            ast.Mod: ast.FloorDiv}
BOOL_SWAP = {ast.And: ast.Or, ast.Or: ast.And}


def skill_scripts(skill_dir):
    scripts = os.path.join(skill_dir, "scripts")
    if not os.path.isdir(scripts):
        return []
    return sorted(os.path.join(scripts, n) for n in os.listdir(scripts)
                  if n.endswith(".py") and not n.startswith("test_") and n not in SHARED_NAMES)


def has_tests(skill_dir):
    scripts = os.path.join(skill_dir, "scripts")
    return os.path.isdir(scripts) and any(n.startswith("test_") and n.endswith(".py") for n in os.listdir(scripts))


def in_docstring_or_main_guard(tree):
    """Line ranges not worth mutating: argparse set-up and `if __name__ == "__main__"` blocks."""
    skip = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.If) and isinstance(node.test, ast.Compare) and \
                isinstance(node.test.left, ast.Name) and node.test.left.id == "__name__":
            skip.update(range(node.lineno, (node.end_lineno or node.lineno) + 1))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "add_argument":
            skip.update(range(node.lineno, (node.end_lineno or node.lineno) + 1))
    return skip


def candidates(path):
    """-> list of (index into ast.walk order, kind, line, description) for one file."""
    with open(path, encoding="utf-8") as fh:
        tree = ast.parse(fh.read(), filename=path)
    skip = in_docstring_or_main_guard(tree)
    out = []
    for i, node in enumerate(ast.walk(tree)):
        line = getattr(node, "lineno", None)
        if line is None or line in skip:
            continue
        if isinstance(node, ast.Compare):
            for j, op in enumerate(node.ops):
                if type(op) in CMP_SWAP:
                    out.append((i, ("cmp", j), line, f"{type(op).__name__} -> {CMP_SWAP[type(op)].__name__}"))
        elif isinstance(node, ast.BinOp) and type(node.op) in BIN_SWAP:
            if isinstance(node.op, ast.Add) and (isinstance(node.left, ast.JoinedStr) or isinstance(node.right, ast.JoinedStr)
                                                  or _is_str(node.left) or _is_str(node.right)):
                continue  # string concatenation: a swap is a TypeError, which tells us nothing about the tests
            out.append((i, ("bin",), line, f"{type(node.op).__name__} -> {BIN_SWAP[type(node.op)].__name__}"))
        elif isinstance(node, ast.BoolOp):
            out.append((i, ("bool",), line, f"{type(node.op).__name__} -> {BOOL_SWAP[type(node.op)].__name__}"))
        elif isinstance(node, (ast.If, ast.While)) and not isinstance(node.test, ast.Constant):
            out.append((i, ("not",), line, "condition negated"))
        elif isinstance(node, ast.Constant) and type(node.value) in (int, float) and not isinstance(node.value, bool):
            out.append((i, ("num",), line, f"{node.value!r} -> {node.value + 1!r}"))
        elif isinstance(node, ast.Constant) and isinstance(node.value, bool):
            out.append((i, ("boolc",), line, f"{node.value} -> {not node.value}"))
    return out


def _is_str(node):
    return isinstance(node, ast.Constant) and isinstance(node.value, str)


def mutate_source(path, index, kind):
    with open(path, encoding="utf-8") as fh:
        tree = ast.parse(fh.read(), filename=path)
    node = list(ast.walk(tree))[index]
    if kind[0] == "cmp":
        node.ops[kind[1]] = CMP_SWAP[type(node.ops[kind[1]])]()
    elif kind[0] == "bin":
        node.op = BIN_SWAP[type(node.op)]()
    elif kind[0] == "bool":
        node.op = BOOL_SWAP[type(node.op)]()
    elif kind[0] == "not":
        node.test = ast.UnaryOp(op=ast.Not(), operand=copy.deepcopy(node.test))
    elif kind[0] == "num":
        node.value = node.value + 1
    elif kind[0] == "boolc":
        node.value = not node.value
    ast.fix_missing_locations(tree)
    return ast.unparse(tree)


def run_suite(scripts_dir, timeout, env):
    started = time.monotonic()
    try:
        p = subprocess.run([sys.executable, "-m", "unittest", "-q", "-f"], cwd=scripts_dir, env=env,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=timeout)
        code = p.returncode
    except subprocess.TimeoutExpired:
        code = "timeout"
    return code, time.monotonic() - started


def copy_repo(dest):
    def ignore(d, names):
        top = os.path.realpath(d) == os.path.realpath(ROOT)
        return [n for n in names if n in COPY_SKIP or (top and n in ROOT_SKIP)]
    shutil.copytree(ROOT, dest, ignore=ignore, symlinks=True)


def test_skill(name, copy_root, n_mutants, rng, log):
    skill_dir = os.path.join(copy_root, "skills", name)
    scripts_dir = os.path.join(skill_dir, "scripts")
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONHASHSEED="0", TZ="UTC",
               REVOPS_SKILLS_ROOT=os.path.join(copy_root, "skills"))
    base_code, base_time = run_suite(scripts_dir, 1800, env)
    if base_code != 0:
        return {"skill": name, "error": f"unit tests fail before any change (exit {base_code})"}
    # Control: the same scripts rewritten by ast.unparse with no change. If that alone fails a test, every mutant
    # would look killed, so the skill is reported instead of scored.
    originals = {}
    for path in skill_scripts(skill_dir):
        with open(path, encoding="utf-8") as fh:
            originals[path] = fh.read()
    try:
        for path, src in originals.items():
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(ast.unparse(ast.parse(src)))
        control_code, _ = run_suite(scripts_dir, max(60.0, base_time * 3), env)
    finally:
        for path, src in originals.items():
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(src)
    if control_code != 0:
        return {"skill": name, "error": "unit tests fail on the scripts reformatted with no change"}
    pool = []
    for path in skill_scripts(skill_dir):
        pool += [(path, *c) for c in candidates(path)]
    picked = rng.sample(pool, min(n_mutants, len(pool)))
    timeout = max(30.0, base_time * 3)
    results = []
    for path, index, kind, line, desc in picked:
        with open(path, encoding="utf-8") as fh:
            original = fh.read()
        try:
            mutated = mutate_source(path, index, kind)
        except Exception as e:  # an unparsable mutant says nothing about the tests
            log(f"  skip {os.path.basename(path)}:{line} {desc}: {type(e).__name__}")
            continue
        try:
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(mutated)
            code, took = run_suite(scripts_dir, timeout, env)
        finally:
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(original)
        status = "survived" if code == 0 else "killed"
        rel = os.path.relpath(path, copy_root)
        results.append({"file": rel, "line": line, "mutation": desc, "status": status,
                        "how": "timeout" if code == "timeout" else (None if code == 0 else "test failed")})
        log(f"  {status:8} {rel}:{line} {desc} ({took:.0f}s)")
    killed = sum(r["status"] == "killed" for r in results)
    return {"skill": name, "baseline_s": round(base_time, 1), "candidates": len(pool), "mutants": len(results),
            "killed": killed, "kill_rate": round(killed / len(results), 3) if results else None,
            "survivors": [r for r in results if r["status"] == "survived"]}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--skills", type=lambda s: s.split(","), help="comma list of skill folder names")
    ap.add_argument("--all", action="store_true", help="every Python skill with unit tests")
    ap.add_argument("--mutants", type=int, default=25, help="mutants per skill")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--json", help="write the full result here")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args(argv)
    names = a.skills or []
    if a.all:
        names = sorted(n for n in os.listdir(os.path.join(ROOT, "skills"))
                       if skill_scripts(os.path.join(ROOT, "skills", n)) and has_tests(os.path.join(ROOT, "skills", n)))
    if not names:
        ap.error("name --skills or pass --all")

    def log(msg):
        if not a.quiet:
            print(msg, flush=True)

    rng = random.Random(a.seed)
    out = []
    with tempfile.TemporaryDirectory(prefix="revops_mut_") as tmp:
        copy_root = os.path.join(tmp, "repo")
        copy_repo(copy_root)
        for name in names:
            log(f"{name}:")
            out.append(test_skill(name, copy_root, a.mutants, random.Random(f"{a.seed}:{name}"), log))
    total = sum(r.get("mutants", 0) for r in out)
    killed = sum(r.get("killed", 0) for r in out)
    summary = {"schema": "revops.mutation.v1", "seed": a.seed, "mutants_per_skill": a.mutants,
               "mutants": total, "killed": killed, "kill_rate": round(killed / total, 3) if total else None,
               "skills": out}
    if a.json:
        os.makedirs(os.path.dirname(os.path.abspath(a.json)), exist_ok=True)
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump(summary, fh, indent=2)
    print("\n| Skill | Mutants | Killed | Kill rate |\n|---|---:|---:|---:|")
    for r in out:
        if "error" in r:
            print(f"| {r['skill']} | - | - | {r['error']} |")
        else:
            print(f"| {r['skill']} | {r['mutants']} | {r['killed']} | {r['kill_rate']:.0%} |")
    if total:
        print(f"| **all** | {total} | {killed} | {killed / total:.0%} |")
    return 1 if any("error" in r for r in out) else 0


if __name__ == "__main__":
    sys.exit(main())
