#!/usr/bin/env python3
"""Desk helper shipped with the cohort 3 CPQ inputs: the hand work between two skill commands (copying an approval,
editing a signed order, adding up a schedule). It prices nothing and knows no expected value.

  approve      copy the entries waiting in a priced quote into a quote file as approvals, the way method.md says to
  edit-total   the customer's edited order: replace the amount of the "Net total" row of a document
  copy         copy a folder, optionally appending a line to one of its files
  add-up       sum invoice_schedule.csv in minor units
  verify-head  run verify.ts with the chain head sign.ts printed
"""
import argparse
import csv
import json
import re
import shutil
import subprocess
import sys


def load(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def save(path, obj):
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(json.dumps(obj, indent=1, ensure_ascii=False) + "\n")


def approve(a):
    priced, quote = load(a.priced), load(a.quote)
    entries = list(quote.get("approved") or [])
    for d in load(a.decisions):
        for p in priced["approvals_pending"]:
            if p["sku"].startswith(d["sku"]) and d.get("year", p["year"]) == p["year"]:
                e = {k: p[k] for k in ("year", "sku", "discount_percent")}
                e.update({k: v for k, v in d.items() if k not in ("sku", "year", "bind")})
                if d.get("bind"):
                    e["quote_hash"] = priced["quote_hash"]
                if p["sku"] == "legal_wording":   # legal approves one wording: the entry names it
                    e["wording_hash"] = p["wording_hash"]
                entries.append(e)
    quote["approved"] = entries
    save(a.out, quote)


def edit_total(a):
    with open(a.doc, encoding="utf-8") as fh:
        text = fh.read()
    grouped = "{:,}".format(int(a.new[:-a.digits] if a.digits else a.new)) + ("." + a.new[-a.digits:] if a.digits else "")
    at = text.find("Net total")
    m = next((m for m in re.finditer(r"\d[\d,]*(?:\.\d+)?", text[at:at + 400]) if re.sub(r"\D", "", m.group(0)) == a.old), None)
    if at < 0 or m is None:
        sys.exit(f"no Net total of {a.old}")
    text = text[:at + m.start()] + grouped + text[at + m.end():]
    with open(a.out, "w", encoding="utf-8") as fh:
        fh.write(text)


def copy(a):
    shutil.copytree(a.src, a.dst)
    if a.file:
        with open(f"{a.dst}/{a.file}", "a", encoding="utf-8") as fh:
            fh.write(a.append + "\n")


def add_up(a):
    with open(a.schedule, encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    save(a.out, {"invoices": len(rows), "sum_minor": str(sum(int(r["amount_minor"]) for r in rows))})


def verify_head(a):
    head = load(a.signed_json)["chain_head"]
    sys.exit(subprocess.run(["node", a.script, "--signed", a.folder, "--expect-head", head], check=False).returncode)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, fn, flags in (("approve", approve, ("priced", "quote", "decisions", "out")),
                            ("edit-total", edit_total, ("doc", "old", "new", "out")),
                            ("copy", copy, ("src", "dst")), ("add-up", add_up, ("schedule", "out")),
                            ("verify-head", verify_head, ("signed-json", "script", "folder"))):
        p = sub.add_parser(name)
        p.set_defaults(fn=fn)
        for f in flags:
            p.add_argument("--" + f, required=True)
        if name == "edit-total":
            p.add_argument("--digits", type=int, default=2)
        if name == "copy":
            p.add_argument("--file")
            p.add_argument("--append", default="")
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
