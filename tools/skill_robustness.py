#!/usr/bin/env python3
"""Robustness checks for every skill, run through the bench harness (bench/run_skills.py).

  determinism  run every skill on a world twice, with different PYTHONHASHSEED, TZ, output folder and working
               folder, and require byte-identical output files.
  perf         scale a world's CSV inputs up (every row repeated k times, IDs and emails made unique per copy),
               run each skill alone at several sizes, and report seconds and peak memory. Fails when a skill's run
               time grows much faster than its input (an exponent above --max-exponent between the two largest
               sizes) or a run times out.
  fuzz         rewrite a world's CSV inputs into messy but legitimate exports (byte-order marks, cp1252, CRLF,
               Excel serial dates, currency strings, duplicate headers, blank and padded cells...) from a seed,
               run every skill and require: no traceback, no timeout, no NaN or Infinity in any JSON output.

Both use the same commands, inputs and phases as the bench ratchet, so a skill added there is covered here.
Standard library only. Exit 1 when a check fails; the report names the seed so a failure can be replayed.
"""
import argparse
import csv
import io
import json
import os
import random
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BENCH = os.path.join(ROOT, "bench")
sys.path.insert(0, BENCH)
import run_skills  # noqa: E402

TRACEBACK_RE = run_skills.TRACEBACK_RE
# Files a run writes about itself rather than about the data: timings and logs.
RUN_META = {"run.json", "run.stdout.txt", "run.stderr.txt"}


# ------------------------------------------------------------------ running

PEAK_WRAPPER = (
    "import resource, subprocess, sys\n"
    "p = subprocess.run(sys.argv[2:])\n"
    "peak = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss\n"
    "open(sys.argv[1], 'w').write(str(peak if sys.platform == 'darwin' else peak * 1024))\n"
    "sys.exit(p.returncode)\n")


def make_run_cmd(env_overrides, cwd_override=None, peaks=None):
    """A run_skills.run_cmd replacement with a chosen environment and working folder. With peaks (a list), each
    command runs under a wrapper that has it as its only child, and (argv, peak bytes) is appended."""
    def run_cmd(argv, cwd, timeout):
        peak_file = None
        if peaks is not None:
            fd, peak_file = tempfile.mkstemp(prefix="revops_peak_")
            os.close(fd)
            real_argv, argv = argv, [sys.executable, "-c", PEAK_WRAPPER, peak_file, *argv]
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", LC_ALL="C.UTF-8")
        env.pop("PYTHONHASHSEED", None)
        env.update(env_overrides)
        started = time.monotonic()
        proc = subprocess.Popen(argv, cwd=cwd_override or cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                env=env, start_new_session=True)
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
        if peak_file:
            try:
                with open(peak_file, encoding="utf-8") as fh:
                    peaks.append((real_argv, int(fh.read() or 0)))
            except (OSError, ValueError):
                pass
            os.unlink(peak_file)
            argv = real_argv
        return {"argv": argv, "exit_code": 124 if timed_out else proc.returncode, "timed_out": timed_out,
                "stdout": out.decode("utf-8", "replace"), "stderr": err.decode("utf-8", "replace"),
                "runtime_s": round(time.monotonic() - started, 3)}
    return run_cmd


def run_world(data_dir, slug, out_root, env, cwd=None, workers=4, timeout=300.0, skills=None, peaks=None):
    """Run every skill on one world. -> list of run records (as run_skills.run_all returns)."""
    saved = run_skills.run_cmd
    run_skills.run_cmd = make_run_cmd(env, cwd, peaks)
    try:
        jobs = run_skills.plan(data_dir, out_root, [slug], set(skills or ()))
        if cwd:
            for j in jobs:
                j.cwd = cwd
        os.makedirs(out_root, exist_ok=True)
        return run_skills.run_all(jobs, out_root, workers, timeout)
    finally:
        run_skills.run_cmd = saved


def output_files(root):
    """{relative path: bytes} for every file a skill wrote, leaving out the harness's own run files."""
    files = {}
    for d, _dirs, names in os.walk(root):
        for n in names:
            if n in RUN_META:
                continue
            p = os.path.join(d, n)
            with open(p, "rb") as fh:
                files[os.path.relpath(p, root)] = fh.read()
    return files


# ------------------------------------------------------------------ determinism

# Elapsed-time fields a skill prints about its own run (contract-extract's parse summary has "ms").
TIMING_RE = re.compile(rb'"(ms|elapsed_ms|elapsed_s|runtime_s|duration_ms)": [0-9.]+')


def normalise(data, roots):
    """Replace each run's own folder names, and elapsed-time fields, so two runs compare equal."""
    data = TIMING_RE.sub(lambda m: b'"' + m.group(1) + b'": 0', data)
    for r in sorted(roots, key=len, reverse=True):
        # as written, with forward slashes, JSON-escaped, and without the leading slash (board-deck-check's form)
        for form in (r, r.replace(os.sep, "/"), json.dumps(r)[1:-1], r.lstrip("/")):
            data = data.replace(form.encode("utf-8"), b"<RUN>")
    return data


def determinism(args):
    slug = args.world
    with tempfile.TemporaryDirectory(prefix="revops_det_") as tmp:
        a_root, b_root = os.path.join(tmp, "a", "out"), os.path.join(tmp, "b", "elsewhere", "out")
        b_cwd = os.path.join(tmp, "cwd")
        os.makedirs(b_cwd)
        a = run_world(args.data, slug, a_root, {"PYTHONHASHSEED": "1", "TZ": "UTC"},
                      workers=args.workers, skills=args.skills)
        b = run_world(args.data, slug, b_root, {"PYTHONHASHSEED": "2", "TZ": "Pacific/Auckland"}, cwd=b_cwd,
                      workers=args.workers, skills=args.skills)
        fa, fb = output_files(a_root), output_files(b_root)
        roots = [a_root, b_root, os.path.realpath(a_root), os.path.realpath(b_root)]
        problems = []
        for ra, rb in zip(a, b):
            if (ra["exit_code"], ra["traceback"]) != (rb["exit_code"], rb["traceback"]):
                problems.append(f"{ra['skill']}/{ra['run']}: exit {ra['exit_code']} vs {rb['exit_code']}")
        for path in sorted(set(fa) | set(fb)):
            if path not in fa or path not in fb:
                problems.append(f"{path}: written by only one run")
            else:
                na, nb = normalise(fa[path], roots), normalise(fb[path], roots)
                if na != nb:
                    problems.append(f"{path}: differs ({first_difference(na, nb)})")
        report = {"check": "determinism", "world": slug, "runs": len(a), "files": len(fa), "problems": problems}
        print(json.dumps(report, indent=2) if args.json else render(report))
        return 1 if problems else 0


def first_difference(x, y):
    i = next((k for k in range(min(len(x), len(y))) if x[k] != y[k]), min(len(x), len(y)))
    return f"byte {i}: {x[max(0, i - 30):i + 30]!r} vs {y[max(0, i - 30):i + 30]!r}"


# ------------------------------------------------------------------ perf

ID_COL = re.compile(r"(^|[ _])(id|key|number|no)$|_id$|^id_", re.I)
EMAIL_COL = re.compile(r"email", re.I)
DOMAIN_COL = re.compile(r"domain|website|url", re.I)
NAME_COL = re.compile(r"name|company|account|owner|rep$|^rep[ _]|manager|partner", re.I)


def copy_value(cell, kind, j):
    """The cell as it reads in copy j: a different company, person or record, but the same kind of value."""
    if kind == "id":
        return f"{cell}-r{j}"
    if kind in ("email", "domain"):
        user, at, host = cell.rpartition("@") if "@" in cell else ("", "", cell)
        lead = re.match(r"^(\w+://)?(www\.)?", host).group(0)
        rest = host[len(lead):]
        label, dot, tail = rest.partition(".")
        return f"{user}{at}{lead}{label}-r{j}{dot}{tail}"
    return f"{cell} R{j}"


def scale_csv(path, k):
    """Repeat every data row k times. In copy j > 0, ID, email, domain and name cells get a per-copy suffix, so
    joins between files still match (the same rule runs on every file) and no copy is a duplicate of another:
    the result reads like a company k times the size, not like the same company k times."""
    try:
        with open(path, newline="", encoding="utf-8-sig") as fh:
            table = list(csv.reader(fh))
    except UnicodeDecodeError:
        return 0
    if len(table) < 2:
        return len(table) - 1 if table else 0
    header, rows = table[0], table[1:]
    kinds = {}
    for i, h in enumerate(header):
        h = h.strip()
        kind = ("id" if ID_COL.search(h) else "email" if EMAIL_COL.search(h) else
                "domain" if DOMAIN_COL.search(h) else "name" if NAME_COL.search(h) else None)
        if kind:
            kinds[i] = kind
    out = [header]
    for j in range(k):
        for r in rows:
            if j:
                r = list(r)
                for i, kind in kinds.items():
                    if i < len(r) and r[i].strip():
                        r[i] = copy_value(r[i], kind, j)
            out.append(r)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerows(out)
    return len(out) - 1


def perf(args):
    sizes = sorted(set(args.scales))
    by_run = {}
    for k in sizes:
        with tempfile.TemporaryDirectory(prefix="revops_perf_") as tmp:
            data = os.path.join(tmp, "data")
            shutil.copytree(os.path.join(args.data, args.world), os.path.join(data, args.world))
            rows = 0
            for d, _dirs, names in os.walk(os.path.join(data, args.world)):
                for n in names:
                    if n.endswith(".csv"):
                        rows += scale_csv(os.path.join(d, n), k)
            out_root = os.path.join(tmp, "out")
            peaks = []
            records = run_world(data, args.world, out_root, {"PYTHONHASHSEED": "0", "TZ": "UTC"}, workers=1,
                                timeout=args.timeout, skills=args.skills, peaks=peaks)
            prefix = os.path.join(out_root, args.world) + os.sep
            peak_by_run = {}
            for argv, peak in peaks:
                outs = [argv[i + 1] for i, t in enumerate(argv[:-1]) if t == "--out"] or \
                       [t for t in argv if t.startswith(prefix)]
                for o in outs[-1:]:
                    parts = os.path.relpath(o, prefix).split(os.sep)
                    if len(parts) >= 2:
                        key = f"{parts[0]}/{parts[1]}"
                        peak_by_run[key] = max(peak_by_run.get(key, 0), peak)
            for r in records:
                key = f"{r['skill']}/{r['run']}"
                by_run.setdefault(key, []).append({
                    "scale": k, "input_rows": rows, "seconds": r["runtime_s"],
                    "peak_mb": round(peak_by_run.get(key, 0) / 2 ** 20, 1),
                    "ok": not (r.get("traceback") or r.get("timed_out") or r.get("harness_error")),
                    "exit_code": r.get("exit_code"),
                    "timed_out": bool(r.get("timed_out"))})
    import math
    problems, table = [], []
    for key in sorted(by_run):
        pts = by_run[key]
        row = {"run": key, "points": pts, "exponent": None}
        # only runs that finished: a refusal (a clean non-zero exit) is fast and says nothing about scaling
        big = [p for p in pts if p["ok"] and p["exit_code"] == 0]
        if len(big) >= 2 and big[-2]["seconds"] > 0 and big[-1]["input_rows"] > big[-2]["input_rows"]:
            # time ~ rows^b between the two largest sizes; a fixed start-up cost only pulls b down
            b = math.log(big[-1]["seconds"] / big[-2]["seconds"]) / math.log(big[-1]["input_rows"] / big[-2]["input_rows"])
            row["exponent"] = round(b, 2)
            if b > args.max_exponent and big[-1]["seconds"] >= args.min_seconds:
                problems.append(f"{key}: run time grows as rows^{b:.2f} ({big[-2]['seconds']:.1f}s -> {big[-1]['seconds']:.1f}s)")
        for p in pts:
            if p["timed_out"]:
                problems.append(f"{key}: timed out at scale {p['scale']} ({p['input_rows']} rows)")
            elif not p["ok"]:
                problems.append(f"{key}: crashed at scale {p['scale']}")
        table.append(row)
    report = {"check": "perf", "world": args.world, "scales": sizes, "max_exponent": args.max_exponent,
              "runs": table, "problems": problems}
    if args.report:
        with open(args.report, "w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=2)
    print(json.dumps(report, indent=2) if args.json else render(report))
    return 1 if problems else 0


# ------------------------------------------------------------------ fuzz

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
MONEY_RE = re.compile(r"^-?\d+(\.\d+)?$")
EXCEL_EPOCH_ORDINAL = 693594  # date(1899, 12, 30).toordinal()


def excel_serial(value):
    import datetime
    d = datetime.date.fromisoformat(value)
    return str(d.toordinal() - EXCEL_EPOCH_ORDINAL)


def money_text(value, rng):
    n = float(value)
    style = rng.choice(["usd", "eur", "paren", "space", "plain_comma"])
    if style == "usd":
        return f"${n:,.2f}"
    if style == "eur":
        whole, frac = f"{abs(n):,.2f}".split(".")
        return ("-" if n < 0 else "") + whole.replace(",", ".") + "," + frac + " €"
    if style == "paren":
        return f"({abs(n):,.2f})" if n < 0 else f"{n:,.2f}"
    if style == "space":
        return f" {value} "
    return f"{n:,.0f}"


# Each transform takes (header, rows, rng) and returns (header, rows). Every one is something real CRM and spreadsheet
# exports produce; the skills may reject a file, but must say why instead of crashing.
def t_excel_dates(header, rows, rng):
    for row in rows:
        for i, cell in enumerate(row):
            if DATE_RE.match(cell) and rng.random() < 0.3:
                try:
                    row[i] = excel_serial(cell)
                except ValueError:
                    pass
    return header, rows


def t_other_date_formats(header, rows, rng):
    for row in rows:
        for i, cell in enumerate(row):
            if DATE_RE.match(cell) and rng.random() < 0.3:
                y, m, d = cell.split("-")
                row[i] = rng.choice([f"{m}/{d}/{y}", f"{d}.{m}.{y}", f"{cell}T00:00:00Z", f"{cell} 00:00:00"])
    return header, rows


def t_money_strings(header, rows, rng):
    money_cols = [i for i, h in enumerate(header)
                  if re.search(r"amount|arr|acv|tcv|price|value|revenue|quota|ote|spend|cost|total", h, re.I)]
    for row in rows:
        for i in money_cols:
            if i < len(row) and MONEY_RE.match(row[i]) and rng.random() < 0.3:
                row[i] = money_text(row[i], rng)
    return header, rows


def t_blank_cells(header, rows, rng):
    for row in rows:
        for i in range(len(row)):
            if rng.random() < 0.03:
                row[i] = rng.choice(["", " ", "NULL", "null", "N/A", "-", "#N/A"])
    return header, rows


def t_padding_and_case(header, rows, rng):
    header = [rng.choice([h, f" {h} ", h.upper(), h.title()]) if rng.random() < 0.3 else h for h in header]
    for row in rows:
        for i, cell in enumerate(row):
            if cell and rng.random() < 0.05:
                row[i] = rng.choice([f" {cell}", f"{cell} ", f"\t{cell}", cell.upper()])
    return header, rows


def t_duplicate_header(header, rows, rng):
    if not header:
        return header, rows
    i = rng.randrange(len(header))
    header = header + [header[i]]
    rows = [r + [rng.choice(["", r[i] if i < len(r) else ""])] for r in rows]
    return header, rows


def t_extra_and_ragged(header, rows, rng):
    header = header + ["Unnamed: 99", ""]
    out = []
    for r in rows:
        r = r + ["x", ""]
        if rng.random() < 0.05:
            r = r[:max(1, len(r) - rng.randint(1, 3))]  # short row
        elif rng.random() < 0.05:
            r = r + ["stray"]  # long row
        out.append(r)
    return header, out


def t_duplicate_rows(header, rows, rng):
    extra = [list(r) for r in rows if rng.random() < 0.05]
    return header, rows + extra


def t_embedded_newlines_quotes(header, rows, rng):
    for row in rows:
        for i, cell in enumerate(row):
            if cell and not DATE_RE.match(cell) and not MONEY_RE.match(cell) and rng.random() < 0.03:
                row[i] = rng.choice([f'{cell}\nsecond line', f'{cell}, "quoted"', f'{cell};semi', f"{cell}\u00a0"])
    return header, rows


def t_unicode(header, rows, rng):
    for row in rows:
        for i, cell in enumerate(row):
            if cell and not DATE_RE.match(cell) and not MONEY_RE.match(cell) and rng.random() < 0.03:
                row[i] = cell + rng.choice([" Café", " Zoë GmbH", " 株式会社", " \u200b", " 🚀", " Ångström"])
    return header, rows


def t_blank_lines(header, rows, rng):
    out = []
    for r in rows:
        out.append(r)
        if rng.random() < 0.03:
            out.append([])
    return header, out + [[], []]


TRANSFORMS = {f.__name__[2:]: f for f in (
    t_excel_dates, t_other_date_formats, t_money_strings, t_blank_cells, t_padding_and_case, t_duplicate_header,
    t_extra_and_ragged, t_duplicate_rows, t_embedded_newlines_quotes, t_unicode, t_blank_lines)}
ENCODINGS = ["utf-8", "utf-8-sig", "cp1252", "utf-16"]


def fuzz_csv(path, rng):
    """Rewrite one CSV in place with a random mix of transforms and an encoding. -> description."""
    try:
        with open(path, newline="", encoding="utf-8-sig") as fh:
            table = list(csv.reader(fh))
    except UnicodeDecodeError:  # the world already ships this file in another encoding: leave it as it is
        return None
    if not table:
        return None
    header, rows = table[0], table[1:]
    names = rng.sample(sorted(TRANSFORMS), rng.randint(1, 4))
    for n in names:
        header, rows = TRANSFORMS[n](header, rows, rng)
    encoding = rng.choices(ENCODINGS, weights=[5, 3, 2, 1])[0]
    newline = rng.choice(["\n", "\r\n"])
    buf = io.StringIO()
    csv.writer(buf, lineterminator=newline).writerows([header] + rows)
    with open(path, "wb") as fh:
        fh.write(buf.getvalue().encode(encoding, errors="replace"))
    return {"transforms": names, "encoding": encoding, "newline": repr(newline)}


def bad_json(out_root):
    bad = []
    for d, _dirs, names in os.walk(out_root):
        for n in names:
            if not n.endswith(".json") or n in RUN_META:
                continue
            p = os.path.join(d, n)
            with open(p, encoding="utf-8", errors="replace") as fh:
                raw = fh.read()
            try:
                json.loads(raw, parse_constant=lambda c: (_ for _ in ()).throw(ValueError(f"{c} in JSON")))
            except ValueError as e:
                bad.append(f"{os.path.relpath(p, out_root)}: {e}")
    return bad


SKILLS_DIR = os.path.realpath(os.path.join(ROOT, "skills"))
PY_FRAME = re.compile(r'File "([^"]+)", line \d+')
NODE_FRAME = re.compile(r"at (?:.+ \()?(/[^():]+):\d+:\d+\)?$", re.M)


def in_skill_code(trace):
    """True when a traceback runs through a skill's own code. A bench helper or a world's own tool that fails
    because an earlier skill step (rightly) refused the input is the harness's knock-on, not a skill crash."""
    frames = PY_FRAME.findall(trace) + NODE_FRAME.findall(trace)
    return any(os.path.realpath(f).startswith(SKILLS_DIR + os.sep) for f in frames)


def fuzz(args):
    failures, rounds = [], []
    for k in range(args.rounds):
        seed = args.seed + k
        rng = random.Random(seed)
        with tempfile.TemporaryDirectory(prefix="revops_fuzz_") as tmp:
            data = os.path.join(tmp, "data")
            shutil.copytree(os.path.join(args.data, args.world), os.path.join(data, args.world))
            changed = {}
            for d, _dirs, names in os.walk(os.path.join(data, args.world)):
                for n in sorted(names):
                    if n.endswith(".csv") and rng.random() < args.share:
                        p = os.path.join(d, n)
                        desc = fuzz_csv(p, rng)
                        if desc:
                            changed[os.path.relpath(p, data)] = desc
            out_root = os.path.join(tmp, "out")
            records = run_world(data, args.world, out_root, {"PYTHONHASHSEED": "0", "TZ": "UTC"},
                                workers=args.workers, timeout=args.timeout, skills=args.skills)
            crashed, knock_on = [], []
            for r in records:
                if r.get("traceback") or r.get("timed_out") or r.get("harness_error"):
                    run_dir = os.path.join(out_root, r["slug"], r["skill"], r["run"])
                    tail = ""
                    for s in ("run.stderr.txt", "run.stdout.txt"):
                        p = os.path.join(run_dir, s)
                        if os.path.isfile(p):
                            with open(p, encoding="utf-8", errors="replace") as fh:
                                text = fh.read()
                            m = TRACEBACK_RE.search(text)
                            if m:
                                tail = text[m.start():][-2000:]
                                break
                    if r.get("timed_out"):
                        kind = "timeout"
                    elif r.get("harness_error") or in_skill_code(tail):
                        kind = "traceback"
                    else:
                        knock_on.append(f"{r['skill']}/{r['run']}")
                        continue
                    crashed.append({"skill": r["skill"], "run": r["run"], "kind": kind, "tail": tail})
            nan = bad_json(out_root)
            rounds.append({"seed": seed, "files_changed": len(changed), "runs": len(records),
                           "crashes": len(crashed), "bad_json": len(nan), "harness_knock_on": knock_on})
            if crashed or nan:
                failures.append({"seed": seed, "world": args.world, "changed": changed, "crashed": crashed,
                                 "bad_json": nan})
    report = {"check": "fuzz", "world": args.world, "rounds": rounds, "failures": failures}
    if args.report:
        with open(args.report, "w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=2, ensure_ascii=False)
    print(json.dumps(report, indent=2, ensure_ascii=False) if args.json else render(report))
    return 1 if failures else 0


# ------------------------------------------------------------------ report

def render(report):
    lines = [f"# {report['check']} on {report['world']}"]
    if report["check"] == "perf":
        sizes = report["scales"]
        lines.append("| Run | " + " | ".join(f"x{k} s / MB" for k in sizes) + " | exponent |")
        lines.append("|---|" + "---:|" * (len(sizes) + 1))
        for r in report["runs"]:
            cells = {p["scale"]: f"{p['seconds']:.1f} / {p['peak_mb']:.0f}" +
                     ("" if not p["ok"] and p["timed_out"] else " crash" if not p["ok"] else
                      "" if p["exit_code"] == 0 else f" (exit {p['exit_code']})") +
                     (" timeout" if p["timed_out"] else "") for p in r["points"]}
            lines.append(f"| {r['run']} | " + " | ".join(cells.get(k, "-") for k in sizes) +
                         f" | {'-' if r['exponent'] is None else r['exponent']} |")
        lines += [f"- {p}" for p in report["problems"]] or ["no problems"]
        return "\n".join(lines)
    if report["check"] == "determinism":
        lines.append(f"{report['runs']} runs, {report['files']} output files compared")
        lines += [f"- {p}" for p in report["problems"]] or ["no differences"]
    else:
        for r in report["rounds"]:
            lines.append(f"seed {r['seed']}: {r['files_changed']} files rewritten, {r['runs']} runs, "
                         f"{r['crashes']} crashes, {r['bad_json']} bad JSON files"
                         + (f", {len(r['harness_knock_on'])} bench helper steps without their input"
                            if r.get("harness_knock_on") else ""))
        for f in report["failures"]:
            for c in f["crashed"]:
                lines.append(f"\n## seed {f['seed']}: {c['skill']}/{c['run']} {c['kind']}\n{c['tail']}")
            for b in f["bad_json"]:
                lines.append(f"- seed {f['seed']}: {b}")
        if not report["failures"]:
            lines.append("no crashes")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("check", choices=["determinism", "fuzz", "perf"])
    ap.add_argument("--world", default="ashgrove")
    ap.add_argument("--data", default=os.path.join(BENCH, "data"))
    ap.add_argument("--skills", type=lambda s: s.split(","), help="comma list (default: all)")
    ap.add_argument("--workers", type=int, default=min(8, os.cpu_count() or 2))
    ap.add_argument("--timeout", type=float, default=300.0, help="seconds per command")
    ap.add_argument("--seed", type=int, default=1, help="fuzz: first seed")
    ap.add_argument("--rounds", type=int, default=1, help="fuzz: seeds to try, from --seed")
    ap.add_argument("--share", type=float, default=0.6, help="fuzz: chance each CSV is rewritten")
    ap.add_argument("--report", help="fuzz, perf: write the full report as JSON here")
    ap.add_argument("--scales", type=lambda s: [int(x) for x in s.split(",")], default=[1, 10, 100],
                    help="perf: copies of each CSV's rows, comma list")
    ap.add_argument("--max-exponent", type=float, default=1.5,
                    help="perf: fail when time grows faster than rows^this between the two largest sizes")
    ap.add_argument("--min-seconds", type=float, default=5.0,
                    help="perf: ignore the exponent for runs faster than this at the largest size")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    return {"determinism": determinism, "fuzz": fuzz, "perf": perf}[a.check](a)


if __name__ == "__main__":
    sys.exit(main())
