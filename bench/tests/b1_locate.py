"""Minimal reader of key.v1 locates, for lane B1's tests (the harness's bench/adapter.py is lane C's).

grade(check, run_dir, exit_code) -> {"ran", "hit", "value"} with the semantics in bench/schema/key.v1.json.
"""

import csv
import json
import os
import re


def _num(v):
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip()
    neg = s.startswith("(") and s.endswith(")")
    s = re.sub(r"[A-Za-z$€£¥₩%()\s,']", "", s)
    try:
        f = float(s)
    except ValueError:
        return None
    return -f if neg else f


def _eq(cell, want):
    if isinstance(want, bool) or want is None:
        return cell == want if not isinstance(cell, str) else str(cell).strip().lower() == str(want).lower()
    if isinstance(want, (int, float)):
        return _num(cell) is not None and _num(cell) == float(want)
    return str(cell if cell is not None else "").strip() == str(want).strip()


def _pointer(doc, ptr):
    cur = doc
    for part in [p for p in ptr.split("/")[1:]] if ptr else []:
        part = part.replace("~1", "/").replace("~0", "~")
        if isinstance(cur, list):
            cur = cur[int(part)]
        elif isinstance(cur, dict):
            cur = cur[part]
        else:
            raise KeyError(ptr)
    return cur


def _row_ok(r, loc):
    get = (lambda k: r.get(k)) if isinstance(r, dict) else None
    for k, v in (loc.get("match") or {}).items():
        if not _eq(get(k), v):
            return False
    for k, v in (loc.get("match_ci") or {}).items():
        if str(get(k) or "").strip().lower() != str(v).strip().lower():
            return False
    for k, v in (loc.get("regex") or {}).items():
        if not re.search(v, str(get(k) if get(k) is not None else "")):
            return False
    return True


def locate(loc, path, exit_code=None, output=""):
    """(hit, value)."""
    kind = loc["kind"]
    if kind == "exit_code":
        ok = (exit_code == 0) if loc["code"] == 0 else (exit_code not in (0, None))
        ok = ok and "Traceback (most recent call last)" not in output
        if loc.get("stdout_regex"):
            ok = ok and bool(re.search(loc["stdout_regex"], output))
        return ok, None
    if kind == "file_exists":
        return os.path.isfile(path) and os.path.getsize(path) > 0, None
    if not os.path.isfile(path):
        return False, None
    if kind == "text":
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        from adapter import text_hit
        with open(path, encoding="utf-8", errors="replace") as fh:
            return text_hit(fh.read(), loc), None
    if kind == "csv_row":
        with open(path, encoding="utf-8-sig", newline="") as fh:
            rows = [r for r in csv.DictReader(fh) if _row_ok(r, loc)]
        if not rows or (loc.get("unique") and len(rows) > 1):
            return False, None
        return True, _num(rows[0].get(loc["field"])) if loc.get("field") else None
    with open(path, encoding="utf-8") as fh:
        doc = json.load(fh)
    try:
        target = _pointer(doc, loc["pointer"])
    except (KeyError, IndexError, ValueError):
        return False, None
    if kind == "json_contains":
        return isinstance(target, list) and loc["value"] in target, None
    if kind == "json_find":
        if not isinstance(target, list):
            return False, None
        for el in target:
            if isinstance(el, dict) and _row_ok(el, loc):
                val = None
                if loc.get("field"):
                    try:
                        val = _num(_pointer(el, loc["field"]))
                    except (KeyError, IndexError, ValueError):
                        val = None
                return True, val
        return False, None
    if kind == "json_value":
        if "equals" in loc and not _eq(target, loc["equals"]):
            return False, _num(target)
        if "regex_value" in loc and not re.search(loc["regex_value"], str(target)):
            return False, _num(target)
        return True, _num(target)
    raise ValueError(kind)


def grade(check, run_dir, exit_code=0, output=""):
    loc = check["locate"]
    path = os.path.join(run_dir, check["output_file"])
    want_exit = loc["code"] if loc["kind"] == "exit_code" else 0
    ran = (exit_code == 0) if want_exit == 0 else exit_code not in (0, None)
    if loc["kind"] != "exit_code":
        ran = ran and os.path.isfile(path)
    if ran and check.get("requires"):
        ran = locate(check["requires"], path, exit_code, output)[0]
    hit, value = locate(loc, path, exit_code, output)
    return {"ran": bool(ran), "hit": bool(hit), "value": value}


def passes(check, result):
    if not result["ran"]:
        return False
    e = check["expect"]
    if "hit" in e:
        return result["hit"] == e["hit"]
    if "at_least" in e:
        return result["hit"] and result["value"] is not None and result["value"] >= e["at_least"]
    if result["value"] is None:
        return False
    return abs(result["value"] - e["value"]) / max(abs(e["value"]), 1e-9) <= e["rel_tol"]
