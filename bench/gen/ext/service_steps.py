#!/usr/bin/env python3
"""Run-time steps of the service_ops jobs: work that needs another step's output. Stdlib only, no skill imported.

gather OUT TO BENCH[:RUN]...        copy <OUT>/<bench skill>/<run or main> to <TO>/<skill folder name> for each that ran
decide ISSUES_CSV TO CHECK=ID...    a decisions file accepting the named finding (check and record id) as an exception
settled ISSUES REVIEWED DECISIONS TO  how many accepted findings are still listed, and how many sit under "reviewed"
approve PROPOSED TO WHO             copy a proposed change file with the approval a person would give
listing FOLDER TO                   the file names in a folder
diff ORIGINAL UPDATED CONFIG TO     cells that differ between two record exports, by the config's field names
"""
import csv
import json
import shutil
import sys
from pathlib import Path

NAMES = {"pipeline-forecast": "pipeline-health-forecast", "data-audit": "crm-data-audit", "deal-journeys": "stage-conversion",
         "doc-extract": "contract-extract", "call-notes": "call-notes-to-crm", "claim-check": "board-deck-check"}


def rows(path):
    raw = Path(path).read_bytes()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp1252")
    return list(csv.DictReader(text.splitlines(keepends=True)))


def dump(path, doc):
    Path(path).write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")


def gather(out, to, *skills):
    for spec in skills:
        s, _, run = spec.partition(":")
        src = Path(out) / s / (run or "main")
        if src.is_dir():
            shutil.copytree(src, Path(to) / f"revops-{NAMES.get(s, s)}", dirs_exist_ok=True)
        else:
            print(f"no output for {spec}: left out")


def decide(issues, to, *wanted):
    listed = rows(issues)
    with open(to, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["fingerprint", "verdict", "reason", "date"])
        for item in wanted:
            check, rid = item.split("=", 1)
            hit = next((r for r in listed if r["check"] == check and r["record_id"] == rid), None)
            if hit is None:
                sys.exit(f"{item} is not in {issues}")
            w.writerow([hit["fingerprint"], "accepted_exception", "agreed with the owner", "2026-11-25"])


def settled(issues, reviewed, decisions, to):
    marks = {r["fingerprint"] for r in rows(decisions)}
    dump(to, {"decided": len(marks), "still_listed": len({r["fingerprint"] for r in rows(issues)} & marks),
              "reviewed": len({r["fingerprint"] for r in rows(reviewed)} & marks)})


def approve(proposed, to, who):
    doc = json.loads(Path(proposed).read_text(encoding="utf-8"))
    doc.update(approved_by=who, approved_at="2026-11-30")
    for c in doc["changes"]:
        c["approved"] = True
        if c.get("needs_confirmation"):
            c["confirmed"] = True
    dump(to, doc)


def diff(original, updated, config, to):
    fields = json.loads(Path(config).read_text(encoding="utf-8")).get("columns", {})
    key = next((h for h, f in fields.items() if f == "id"), None)
    a, b = rows(original), rows(updated)
    key = key or next(h for h in a[0] if h.strip().lower() in ("id", "opportunity id", "opportunity_id", "deal id"))
    after = {r[key]: r for r in b}
    out = [{"record": r[key], "field": fields.get(h, h), "before": v, "after": after.get(r[key], {}).get(h)}
           for r in a for h, v in r.items() if after.get(r[key], {}).get(h) != v]
    dump(to, {"rows_before": len(a), "rows_after": len(b), "different": len(out), "changes": out})


def listing(folder, to):
    dump(to, {"files": sorted(p.name for p in Path(folder).iterdir())})


if __name__ == "__main__":
    {f.__name__: f for f in (gather, decide, settled, approve, diff, listing)}[sys.argv[1]](*sys.argv[2:])
