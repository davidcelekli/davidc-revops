#!/usr/bin/env python3
"""Run every skill on the eval datasets in evals/ and compare the output with each answer key.

For each company it runs the commands listed in evals/<company>/answer_key.json (from the pack root),
writes the outputs under out/evals/<company>/, and checks every planted finding. A finding passes
only when every one of its checks passes. The answer key is never edited here: a failure is
reported as it is, with what the output said instead.

Writes evals/CHECK_RESULTS.md and prints one line per finding.

    python3 tools/check_eval_data.py [--only quillmesh,tallowfin] [--skip-run]
"""

import argparse
import csv
import glob
import json
import os
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


def read_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as fh:
        return list(csv.DictReader(fh))


def get_path(doc, path):
    cur = doc
    for part in path.split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            raise KeyError(path)
    return cur


def norm(v):
    return str(v).strip().lower()


class Checker:
    def __init__(self, out_dir, eval_dir):
        self.out = out_dir
        self.eval = eval_dir
        self.cache = {}

    def file(self, rel):
        p = os.path.join(self.out, rel)
        if p not in self.cache:
            if not os.path.exists(p):
                raise FileNotFoundError(rel)
            if p.endswith(".csv"):
                self.cache[p] = read_csv(p)
            elif p.endswith(".json"):
                with open(p) as fh:
                    self.cache[p] = json.load(fh)
            else:
                with open(p, encoding="utf-8") as fh:
                    self.cache[p] = fh.read()
        return self.cache[p]

    def run(self, c):
        fn = getattr(self, "c_" + c["type"])
        return fn(c)

    @staticmethod
    def _match(row, where=None, where_not=None, contains=None):
        for k, v in (where or {}).items():
            if norm(row.get(k, "")) != norm(v):
                return False
        for k, v in (where_not or {}).items():
            if norm(row.get(k, "")) == norm(v):
                return False
        for k, v in (contains or {}).items():
            if norm(v) not in norm(row.get(k, "")):
                return False
        return True

    def c_run_ok(self, c):
        code = self.exits.get(c["skill"])
        return code == 0, f"{c['skill']} exit code {code}"

    def c_exists(self, c):
        p = os.path.join(self.out, c["file"])
        return os.path.exists(p), f"{c['file']} " + ("written" if os.path.exists(p) else "missing")

    def c_csv_rows(self, c):
        rows = self.file(c["file"])
        ids = c.get("ids") or c.get("ids_any")
        found, missing, detail = [], [], {}
        for i in ids:
            mine = [r for r in rows if r.get(c["key"]) == i]
            ok = [r for r in mine if self._match(r, c.get("where"), c.get("where_not"), c.get("contains"))]
            if ok:
                found.append(i)
            else:
                missing.append(i)
                if mine:
                    col = next(iter((c.get("contains") or c.get("where") or c.get("where_not") or {"": ""})))
                    detail[i] = "; ".join(sorted({(r.get(col) or "")[:160] for r in mine}))[:300]
                else:
                    detail[i] = "not in file"
        passed = bool(found) if "ids_any" in c else not missing
        msg = f"{len(found)}/{len(ids)} found in {c['file']}"
        if missing:
            msg += "; missing " + ", ".join(f"{i} ({detail[i]})" for i in missing[:6])
        return passed, msg

    def c_csv_values(self, c):
        """One row picked by `where`, each `expect` column equal to its number (within `tol`)."""
        rows = [r for r in self.file(c["file"]) if self._match(r, c["where"])]
        name = "/".join(c["where"].values())
        if len(rows) != 1:
            return False, f"{name}: {len(rows)} rows in {c['file']}"
        bad = []
        for col, want in c["expect"].items():
            got = rows[0].get(col)
            try:
                same = abs(float(got) - want) <= c.get("tol", 0)
            except (TypeError, ValueError):
                same = False
            if not same:
                bad.append(f"{col} {got!r}, expected {want}")
        return not bad, f"{name}: " + ("; ".join(bad) if bad else ", ".join(f"{k} {v}" for k, v in c["expect"].items()))

    def c_csv_table(self, c):
        """Every row of an expected CSV (in evals/<company>/) against the output: the same keys, once each, and the
        same `columns`. `key` is one column or a list. `only` keeps the expected rows to compare; an expected "?" is
        not compared."""
        on = [c["key"]] if isinstance(c["key"], str) else c["key"]
        want = {"/".join(r[k] for k in on): r for r in read_csv(os.path.join(self.eval, c["expected"]))
                if self._match(r, c.get("only"))}
        got = {}
        for r in self.file(c["file"]):
            got.setdefault("/".join(r.get(k) or "" for k in on), []).append(r)
        bad = [f"{k} missing" for k in want if k not in got] + [f"{k} not expected" for k in got if k not in want]
        bad += [f"{k} listed {len(v)} times" for k, v in got.items() if len(v) > 1]
        compared = 0
        for k, w in want.items():
            for col in c["columns"] if k in got else []:
                if w[col] == "?":
                    continue
                compared += 1
                a, b = w[col], got[k][0].get(col)
                try:
                    same = abs(float(a) - float(b)) <= 0.005
                except (TypeError, ValueError):
                    same = b is not None and norm(a) == norm(b)
                if not same:
                    bad.append(f"{k} {col} {b!r}, expected {a!r}")
        return not bad and bool(want), (f"{compared} values in {len(want)} rows of {c['file']}"
                                        + (f"; {len(bad)} wrong: " + "; ".join(bad[:5]) if bad else " match"))

    def c_json_ids(self, c):
        """The ids of a list, exactly: none missing and none extra."""
        got = sorted(x["id"] for x in get_path(self.file(c["file"]), c["path"]))
        return got == sorted(c["ids"]), f"{c['path']}: {', '.join(got)}" + (
            "" if got == sorted(c["ids"]) else f"; expected {', '.join(sorted(c['ids']))}")

    def c_csv_count(self, c):
        n = sum(self._match(r, c["where"]) for r in self.file(c["file"]))
        return n == c["count"], f"{'/'.join(c['where'].values())}: {n} rows, expected {c['count']}"

    def c_csv_absent(self, c):
        rows = self.file(c["file"])
        bad = [r.get(c["key"]) for r in rows if r.get(c["key"]) in c["ids"]
               and self._match(r, c.get("where"), contains=c.get("contains"))]
        return not bad, ("none present" if not bad else "present: " + ", ".join(bad))

    def c_csv_contains(self, c):
        rows = self.file(c["file"])
        hits = [r for r in rows if self._match(r, c.get("where")) and norm(c["text"]) in norm(r.get(c["column"], ""))]
        return bool(hits), f"{len(hits)} matching rows in {c['file']}"

    def c_csv_any(self, c):
        rows = self.file(c["file"])
        hits = []
        for r in rows:
            if all(norm(r.get(k, "")) in [norm(x) for x in v] for k, v in c["where_in"].items()) and \
                    self._match(r, contains=c.get("contains")):
                hits.append(r)
        shown = [f"{r.get('scope')}/{r.get('dimension')}: {r.get('win_rate')}" for r in rows
                 if all(norm(r.get(k, "")) in [norm(x) for x in v] for k, v in c["where_in"].items())]
        return bool(hits), (f"{len(hits)} rows match" if hits else "no match; rows were: " + " | ".join(shown[:6]))

    def c_csv_absent_check(self, c):
        rows = self.file(c["file"])
        bad = [r for r in rows if r.get("check") == c["check"] and norm(c["detail_contains"]) in norm(r.get("detail", ""))]
        return not bad, f"{len(bad)} '{c['check']}' rows mention {c['detail_contains']}" + \
            (": " + bad[0].get("detail", "")[:160] if bad else "")

    def c_json(self, c):
        doc = self.file(c["file"])
        try:
            v = get_path(doc, c["path"])
        except KeyError:
            return False, f"{c['path']} not in {c['file']}"
        op, want = c["op"], c.get("value")
        if op == "eq":
            ok = v == want
        elif op == "gt":
            ok = v is not None and v > want
        elif op == "gte":
            ok = v is not None and v >= want
        elif op == "lt":
            ok = v is not None and v < want
        elif op == "contains":
            ok = want in v
        elif op == "contains_ci":
            ok = norm(want) in json.dumps(v).lower()
        elif op == "nonempty":
            ok = bool(v)
        elif op == "empty":
            ok = not v
        elif op == "truthy":
            ok = bool(v)
        else:
            raise ValueError(op)
        return ok, f"{c['path']} = {json.dumps(v)[:200]}"

    def c_json_diff(self, c):
        doc = self.file(c["file"])
        try:
            x, y = get_path(doc, c["a"]), get_path(doc, c["b"])
        except KeyError as e:
            return False, f"{e} not in {c['file']}"
        diff = x - y
        ok = diff > c["value"] if c["op"] == "gt" else diff < c["value"]
        return ok, f"{c['a']} - {c['b']} = {x} - {y} = {diff:.1f}"

    def c_json_list(self, c):
        doc = self.file(c["file"])
        try:
            items = get_path(doc, c["path"])
        except KeyError:
            return False, f"{c['path']} not in {c['file']}"
        if isinstance(items, dict):
            items = [dict(v, owner=k) if isinstance(v, dict) else {"owner": k, "value": v} for k, v in items.items()]
        mine = [it for it in items if all(norm(it.get(k)) == norm(v) for k, v in c["match"].items())]
        if not mine:
            return False, f"no item matching {c['match']} in {c['path']}"
        vals = [it.get(c["field"]) for it in mine]
        op, want = c["op"], c.get("value")
        if op == "eq":
            ok = any(v == want for v in vals)
        elif op == "gte":
            ok = any(v is not None and v >= want for v in vals)
        elif op == "any_true":
            ok = any(bool(v) for v in vals)
        else:
            raise ValueError(op)
        return ok, f"{c['field']} = {json.dumps(vals)[:200]}"

    def c_merge_pairs(self, c):
        rows = self.file(c["file"])
        if c.get("object"):
            rows = [r for r in rows if r.get("object") == c["object"]]
        groups = []
        for r in rows:
            ids = {r.get("survivor_id", "")} | {x.strip() for x in (r.get("merge_ids") or "").replace(";", ",").split(",") if x.strip()}
            groups.append((ids, r))
        ok, notes = 0, []
        for a, b in c["pairs"]:
            g = [r for ids, r in groups if a in ids and b in ids]
            if g:
                ok += 1
                if g[0].get("verdict") != "merge" or g[0].get("survivor_id") != a:
                    notes.append(f"{a}+{b}: verdict {g[0].get('verdict')}, survivor {g[0].get('survivor_id')}")
            else:
                notes.append(f"{a}+{b}: not grouped")
        return ok == len(c["pairs"]), f"{ok}/{len(c['pairs'])} pairs grouped" + ("; " + "; ".join(notes) if notes else "")

    def c_not_merged(self, c):
        rows = self.file(c["file"])
        bad = []
        for r in rows:
            ids = {r.get("survivor_id", "")} | {x.strip() for x in (r.get("merge_ids") or "").replace(";", ",").split(",")}
            if r.get("verdict") == "merge" and set(c["ids"]) & ids:
                bad.append(r.get("group_id"))
        return not bad, "not in any merge group" if not bad else "merged in " + ", ".join(bad)

    def c_report_contains(self, c):
        return norm(c["text"]) in norm(self.file(c["file"])), f"'{c['text']}' in {c['file']}"

    def c_icp_woe_not_negative(self, c):
        doc = self.file(c["file"])
        for a in doc.get("attributes", []):
            if a["attr"] == c["attr"]:
                v = a["values"].get(c["value"])
                if v is None:
                    return True, f"{c['value']} not a value in the model's {c['attr']}"
                return v["woe"] >= 0, f"{c['attr']} = {c['value']}: WoE {v['woe']}"
        return True, f"{c['attr']} not selected for the model (no penalty possible)"

    def c_cpq_status(self, c):
        doc = self.file(f"cpq/{c['quote']}/priced_quote.json")
        return doc.get("status") == c["value"], f"status = {doc.get('status')}; approvals pending: " \
            f"{len(doc.get('approvals_pending') or [])}; problems: {json.dumps(doc.get('problems'))[:160]}"

    def _doc_fields(self):
        doc = self.file("doc-extract/fields.json")
        return {f["name"]: f for f in doc["fields"]}

    def c_doc_field(self, c):
        f = self._doc_fields().get(c["field"], {})
        shown = f.get("display", f.get("value", f.get("status")))
        return norm(c["contains"]) in norm(shown), f"{c['field']} = {shown!r}"

    def c_doc_amount_differs(self, c):
        fs = self._doc_fields()
        vals = {k: fs[k].get("value") for k in ("net_price", "total", "annual_amount", "list_price") if k in fs}
        nums = []
        for v in vals.values():
            if isinstance(v, dict):
                v = v.get("amount")
            try:
                nums.append(float(str(v).replace(",", "")))
            except (TypeError, ValueError):
                pass
        if not nums:
            return False, f"no amount read from the document ({vals})"
        return all(abs(n - c["crm_amount"]) > 1 for n in nums), f"document amounts {nums} vs CRM {c['crm_amount']}"


def extras(ch, key):
    """Headline counts from each skill's output beside what was planted, so extras are visible."""
    planted = {}
    for it in key["planted"]:
        planted.setdefault(it["skill"], set()).update(it["records"])
    out = []
    try:
        ic = ch.file("data-audit/audit_summary.json")["issue_counts"]
        out.append("data audit issue counts: " + ", ".join(f"{k} {v}" for k, v in sorted(ic.items())))
    except Exception:
        out.append("data audit: no summary")
    try:
        risks = ch.file("pipeline/deal_risks.csv")
        mine = planted.get("revops-pipeline-health-forecast", set())
        out.append(f"pipeline deal risks: {len(risks)} deals, {sum(r['opportunity_id'] in mine for r in risks)} of "
                   "them planted")
    except Exception:
        out.append("pipeline: no deal_risks.csv")
    try:
        rc = ch.file("deal-desk/deal_desk_summary.json")["rule_counts"]
        out.append("deal desk rule counts: " + ", ".join(f"{k} {v}" for k, v in sorted(rc.items()) if v))
        rec = ch.file("deal-desk/reconciliation_exceptions.csv")
        mine = planted.get("revops-deal-desk", set())
        out.append(f"reconciliation exceptions: {len(rec)}, {sum(r['deal_id'] in mine for r in rec)} on planted deals")
    except Exception:
        out.append("deal desk: no summary")
    try:
        out.append("ICP prospect tiers: " + json.dumps(ch.file("icp/icp_model.json")["prospect_tiers"]))
    except Exception:
        out.append("ICP: no model")
    try:
        mv = ch.file("territories/territories_summary.json")["moves"]
        out.append("territory moves: " + json.dumps({k: (len(v) if isinstance(v, list) else v) for k, v in mv.items()}))
    except Exception:
        out.append("territories: no summary")
    return out


def run_skill(slug, skill, cmd, log_dir):
    os.makedirs(log_dir, exist_ok=True)
    p = subprocess.run(cmd, shell=True, cwd=ROOT, capture_output=True, text=True, timeout=900)
    with open(os.path.join(log_dir, f"{skill}.log"), "w") as fh:
        fh.write(f"$ {cmd}\nexit {p.returncode}\n--- stdout\n{p.stdout[-4000:]}\n--- stderr\n{p.stderr[-4000:]}\n")
    return p.returncode, (p.stderr or p.stdout)[-400:]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only")
    ap.add_argument("--skip-run", action="store_true", help="check existing outputs without re-running")
    ap.add_argument("--results", default=os.path.join(ROOT, "evals", "CHECK_RESULTS.md"))
    a = ap.parse_args()
    only = set(a.only.split(",")) if a.only else None
    lines_out = ["# Eval check results", "",
                 "Written by `tools/check_eval_data.py`. Each planted finding from the answer keys, and whether the "
                 "skill's own output shows it. Failures are reported as they are; the answer keys are not edited to "
                 "match.", ""]
    totals = {}
    for key_path in sorted(glob.glob(os.path.join(ROOT, "evals", "*", "answer_key.json"))):
        with open(key_path) as fh:
            key = json.load(fh)
        slug = key["slug"]
        if only and slug not in only:
            continue
        out = os.path.join(ROOT, "out", "evals", slug)
        runs = {}
        exits_path = os.path.join(out, "logs", "exits.json")
        if not a.skip_run:
            for skill, cmd in key["commands"].items():
                if skill.startswith("fallback:"):
                    continue
                runs[skill] = run_skill(slug, skill, cmd, os.path.join(out, "logs"))
                fb = key["commands"].get("fallback:" + skill)
                if runs[skill][0] != 0 and fb:
                    runs[skill + " (fallback: inputs re-encoded to UTF-8)"] = run_skill(
                        slug, skill + "-fallback", fb, os.path.join(out, "logs"))
            if "revops-cpq" in key["commands"]:
                cmd = key["commands"]["revops-cpq"].replace("within_limit", "over_limit")
                runs["revops-cpq (over limit)"] = run_skill(slug, "revops-cpq-over", cmd, os.path.join(out, "logs"))
            with open(exits_path, "w") as fh:
                json.dump({k: v[0] for k, v in runs.items()}, fh)
        elif os.path.exists(exits_path):
            with open(exits_path) as fh:
                runs = {k: (v, "") for k, v in json.load(fh).items()}
        ch = Checker(out, os.path.dirname(key_path))
        ch.exits = {k: v[0] for k, v in runs.items()}
        lines_out += [f"## {key['company']} (`{slug}`)", ""]
        if runs:
            lines_out += ["| Skill run | Exit |", "|---|---|"]
            for skill, (code, err) in runs.items():
                lines_out.append(f"| {skill} | {code}" + (f": {err.strip().splitlines()[-1][:150]}" if code and err.strip() else "") + " |")
            lines_out.append("")
        lines_out += ["| Finding | Skill | Result | Evidence |", "|---|---|---|---|"]
        for it in key["planted"]:
            if not it["checks"]:
                res, ev = "not checked", "no script output covers it; see the answer key"
            else:
                oks, evs = [], []
                for c in it["checks"]:
                    try:
                        ok, msg = ch.run(c)
                    except FileNotFoundError as e:
                        ok, msg = False, f"output missing: {e}"
                    except Exception as e:  # report, don't crash the whole run
                        ok, msg = False, f"checker error: {type(e).__name__}: {e}"
                    oks.append(ok)
                    evs.append(msg)
                res = "PASS" if all(oks) else "FAIL"
                ev = " / ".join(evs)
            totals.setdefault(it["skill"], {"PASS": 0, "FAIL": 0, "not checked": 0})[res] += 1
            print(f"{res:11} {it['id']:40} {ev[:220]}")
            lines_out.append(f"| `{it['id']}` | {it['skill']} | {res} | {ev.replace('|', '/')[:400]} |")
        lines_out += ["", "Unplanted findings the skills also reported (natural noise in the simulated CRM, not errors):", ""]
        lines_out += [f"- {x}" for x in extras(ch, key)]
        lines_out.append("")
    lines_out += ["## Totals by skill", "", "| Skill | Pass | Fail | Not checked |", "|---|---|---|---|"]
    for s, t in sorted(totals.items()):
        lines_out.append(f"| {s} | {t['PASS']} | {t['FAIL']} | {t['not checked']} |")
    lines_out.append("")
    with open(a.results, "w") as fh:
        fh.write("\n".join(lines_out))
    print(json.dumps(totals, indent=1))


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    main()
