#!/usr/bin/env python3
"""Intake: describe a company's files once, then route the question. Standard library only.

  intake.py describe --data deals.csv --data customers.csv [--goal "forecast the quarter"] [--set close_date=Signed]
                     [--profile .revops/profile.json]
  intake.py missing --skill revops-pipeline-health-forecast [--profile .revops/profile.json]
  intake.py route --goal "which customers will leave" [--profile .revops/profile.json]

`describe` reads each file's headers and a sample of its rows and infers what it can: the file's role (pipeline,
closed deals, customers, leads, projects...), a column mapping {canonical name: the file's header} through the
same names every skill reads (revops_columns.py), the outcome column and its values, the column that orders the
records in time, the date format and the currency. It asks only for what it could not infer and the chosen
route needs; `--set name=value` answers one (a canonical column, or outcome.positive / outcome.open / role /
facts.currency). It writes the profile (schema/company-profile.schema.json; `.revops/` gets a .gitignore so
it stays local), then names:
  - the skill to run, with its command from references/skill-registry.json;
  - the wiki search to run first, through that skill's own scripts/wiki.py;
  - the calculation: predict.py on the company's own past records when the question is about what will
    happen, with its flags filled in.
Skills read the column mapping when REVOPS_PROFILE points at the profile (or it sits at ./.revops/profile.json).

Prints one JSON document. Exit 0 when nothing required is missing, 3 when the JSON's "missing" lists questions,
2 for bad input. Nothing is sent anywhere.
"""

import argparse
import csv
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import revops_columns as rc  # noqa: E402

DEFAULT_PROFILE = rc.PROFILE_PATH
REGISTRY = os.path.join(os.path.dirname(HERE), "references", "skill-registry.json")
SAMPLE = 2000

OUTCOME_POSITIVE = {"won", "win", "closed won", "closed_won", "signed", "converted", "deal", "renewed",
                    "left", "churned", "lost customer", "cancelled", "canceled"}
OUTCOME_NEGATIVE = {"lost", "closed lost", "closed_lost", "slipped", "not interested", "went cold",
                    "disqualified", "customer", "active", "renewed"}
# yes / no counts as an outcome only in a column named like one: elsewhere it is a checkbox (budget confirmed...)
YES_NO = {"yes", "no", "true", "false", "y", "n", "1", "0"}
OPEN_WORDS = {"open", "new", "in progress", "pending", "active deal", "working", "pipeline", ""}
OUTCOME_NAMES = {"outcome", "result", "status", "deal_status", "won_lost", "win_loss", "deal_outcome", "stage"}
# hours or amounts at the end: a number outcome
NUMBER_OUTCOME = re.compile(r"(^|_)(final|actual)(_|$)|at_the_end$|_at_end$")
PERIOD_NAMES = ("quarter", "period", "month", "week", "opened", "created", "created_date", "start", "started",
                "start_date", "checked_on", "date")
DATE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})")
DMY_RE = re.compile(r"^(\d{1,2})[/.](\d{1,2})[/.](\d{4})$")
CURRENCY_RE = re.compile(r"\b(EUR|USD|GBP|CHF|NZD|AUD|CAD|SEK|NOK|DKK|JPY)\b|([€$£])")

# role -> header concepts that point to it, and file-name words
ROLE_HINTS = {
    "pipeline": ({"deal_id", "stage", "close_date", "amount"}, ("open", "pipeline", "opportunit")),
    "closed_deals": ({"deal_id", "close_date", "status", "loss_reason"}, ("closed", "won", "lost", "past", "deals")),
    "leads": ({"lead_id", "source", "title", "email"}, ("lead", "prospect")),
    "customers": ({"customer_id", "renewal_date", "start_date", "seats"}, ("customer", "account", "contract")),
    "billing": ({"invoice_id", "invoice_date", "due_date", "paid_date"}, ("invoice", "billing", "payment")),
    "usage": ({"month", "seats"}, ("usage", "adoption", "signal")),
    "projects": ({"project_id"}, ("project", "job")),
    "tickets": (set(), ("ticket", "support")),
}

# question -> (words, skill, roles that feed the calculation, required canonical fields, wiki searches)
ROUTES = [
    ("forecast", ("forecast", "commit", "likelihood", "probab", "quarter", "close rate", "will close", "will sign",
                  "landing"),
     "revops-pipeline-health-forecast", ("closed_deals", "pipeline"), ("deal_id", "outcome", "amount"),
     ["forecast accuracy and commit", "win rate by stage", "forecast category definitions"]),
    ("churn", ("churn", "leave", "renewal", "retention", "cancel", "at risk"),
     "revops-renewals", ("customers",), ("customer_id", "outcome"),
     ["gross revenue retention", "churn early warning signals", "renewal risk"]),
    ("leads", ("lead", "mql", "which leads", "prospect", "score"),
     "revops-lead-lifecycle", ("leads",), ("lead_id", "outcome"),
     ["lead scoring", "lead to opportunity conversion", "speed to lead"]),
    ("estimate", ("hours", "estimate", "project", "percentage of completion", "revenue recognition", "month end",
                  "close the month", "overrun"),
     "revops-billing-collections", ("projects",), ("project_id", "outcome"),
     ["revenue recognition", "bookings billings revenue", "estimate at completion"]),
    ("winloss", ("why we lose", "why we win", "loss reason", "win loss", "win/loss", "competitor"),
     "revops-win-loss", ("closed_deals",), ("deal_id", "status"),
     ["win loss analysis", "loss reason quality", "competitive win rate"]),
    ("marketing", ("channel", "spend", "cac", "campaign", "budget", "marketing"),
     "revops-marketing-performance", ("leads", "closed_deals"), ("deal_id", "amount"),
     ["cac payback by channel", "sourced pipeline", "marketing attribution"]),
    ("quality", ("duplicate", "hygiene", "data quality", "missing fields", "crm data"),
     "revops-crm-data-audit", ("pipeline", "accounts"), ("deal_id",),
     ["crm data quality", "duplicate records"]),
]

QUESTIONS = {
    "outcome": "Which column says how each past record ended, and which value means yes (for example status = won)?",
    "outcome.positive": "Which value in the outcome column means yes (won, renewed, left...)?",
    "deal_id": "Which column identifies each deal?",
    "customer_id": "Which column identifies each customer?",
    "lead_id": "Which column identifies each lead?",
    "project_id": "Which column identifies each project?",
    "amount": "Which column holds each deal's value?",
    "status": "Which column holds won / lost?",
    "files": "Which file holds the records this question is about?",
}


class InputError(ValueError):
    pass


def sample(path):
    if not os.path.isfile(path):
        raise InputError(f"{path}: file not found")
    if not path.lower().endswith((".csv", ".tsv", ".txt")):
        raise InputError(f"{path}: intake reads CSV; save other formats as CSV first")
    with open(path, newline="", encoding="utf-8-sig") as fh:
        text = fh.read(1 << 20)
    delim = "\t" if text.split("\n", 1)[0].count("\t") > text.split("\n", 1)[0].count(",") else ","
    rows = list(csv.reader(text.splitlines(), delimiter=delim))
    if not rows:
        raise InputError(f"{path}: empty")
    head = rows[0]
    body = [dict(zip(head, r)) for r in rows[1:SAMPLE + 1] if any(c.strip() for c in r)]
    return head, body


def header_concept(h):
    """The canonical concept a header names, by the shared layer's anchors and synonyms."""
    n = rc.norm(h)
    if n in rc.ANCHOR:
        return rc.ANCHOR[n]
    for c, (_, syns) in rc.CONCEPTS.items():
        if n in syns:
            return c
    if n in ("id",):
        return None
    return None


def infer_outcome(head, body, role):
    """{"column", "positive", "open", "kind"} or None."""
    best = None
    for h in head:
        n = rc.norm(h)
        vals = [str(r.get(h, "")).strip().lower() for r in body]
        distinct = {v for v in vals if v}
        named = n in OUTCOME_NAMES
        if named or distinct & (OUTCOME_POSITIVE | OUTCOME_NEGATIVE):
            words_pos = OUTCOME_POSITIVE | ({"yes", "true", "y", "1"} if named else set())
            pos = sorted(distinct & words_pos)
            known = distinct & (words_pos | OUTCOME_NEGATIVE | OPEN_WORDS | (YES_NO if named else set()))
            if len(distinct) <= 12 and known and len(known) >= len(distinct) - 1:
                # in a customers file "renewed" or "customer" is the no; "left" the yes
                if role == "customers":
                    pos = [p for p in pos if p in {"left", "churned", "cancelled", "canceled", "lost customer"}]
                elif len(pos) > 1:
                    pos = [p for p in pos if p in {"won", "win", "closed won", "closed_won", "signed", "converted",
                                                   "deal"}][:1] or pos[:1]
                opn = sorted(distinct & OPEN_WORDS)
                cand = {"column": h, "positive": pos, "open": opn, "kind": "binary"}
                score = (n in OUTCOME_NAMES) + len(known) / max(1, len(distinct))
                if best is None or score > best[0]:
                    best = (score, cand)
        if NUMBER_OUTCOME.search(n) and body:
            nums = [v for v in vals if re.fullmatch(r"-?\d+(\.\d+)?", v)]
            if len(nums) >= 0.9 * len([v for v in vals if v]) and nums:
                cand = {"column": h, "positive": [], "open": [], "kind": "number"}
                if best is None or best[0] < 1.5:
                    best = (1.5, cand)
    return best[1] if best else None


ID_ROLE = {"deal_id": ("pipeline", "closed_deals"), "lead_id": ("leads",), "customer_id": ("customers",),
           "project_id": ("projects",), "invoice_id": ("billing",), "contract_id": ("customers",)}


def infer_role(path, concepts, outcome, has_open, first=None):
    """The file's role: its first column's id concept counts most (a file's id usually comes first), then
    the other columns it has, then words in its name."""
    name = os.path.basename(path).lower()
    scores = {}
    for role, (cons, words) in ROLE_HINTS.items():
        scores[role] = len(cons & concepts) + any(w in name for w in words)
    for role in ID_ROLE.get(first, ()):
        scores[role] += 3
    if "deal_id" in concepts or scores["pipeline"] or scores["closed_deals"]:
        if outcome and outcome["kind"] == "binary" and not has_open:
            scores["closed_deals"] += 2
        elif outcome and has_open:
            scores["closed_deals"] += 1
    role, s = max(scores.items(), key=lambda kv: (kv[1], kv[0]))
    return role if s > 0 else "other"


def infer_date_format(head, body):
    for h in head:
        vals = [str(r.get(h, "")).strip() for r in body[:200] if str(r.get(h, "")).strip()]
        if vals and all(DATE_RE.match(v) for v in vals):
            return "YYYY-MM-DD"
        if vals and all(DMY_RE.match(v) for v in vals):
            firsts = [int(DMY_RE.match(v).group(1)) for v in vals]
            seconds = [int(DMY_RE.match(v).group(2)) for v in vals]
            if max(firsts) > 12:
                return "DD/MM/YYYY"
            if max(seconds) > 12:
                return "MM/DD/YYYY"
            return "ambiguous: DD/MM or MM/DD"
    return None


def infer_currency(head, body):
    found = set()
    for h in head:
        m = CURRENCY_RE.search(h.upper())
        if m and m.group(1):
            found.add(m.group(1))
        if rc.norm(h) in ("currency", "currency_code", "ccy"):
            found |= {str(r.get(h, "")).strip().upper() for r in body if str(r.get(h, "")).strip()}
    for r in body[:200]:
        for v in r.values():
            m = CURRENCY_RE.search(str(v))
            if m:
                found.add(m.group(1) or {"€": "EUR", "$": "USD", "£": "GBP"}[m.group(2)])
    return found.pop() if len(found) == 1 else None


def infer_period(head, body):
    for want in PERIOD_NAMES:
        for h in head:
            if rc.norm(h) == want and any(str(r.get(h, "")).strip() for r in body):
                return h
    return None


def row_band(n):
    return "under_100" if n < 100 else "100_1k" if n < 1000 else "1k_10k" if n < 10000 else "over_10k"


def describe_file(path, base):
    head, body = sample(path)
    cols, concepts = {}, set()
    for h in head:
        c = header_concept(h)
        if c and c not in cols:
            cols[c] = h
            concepts.add(c)
    outcome = infer_outcome(head, body, None)
    has_open = bool(outcome and outcome["open"])
    role = infer_role(path, concepts, outcome, has_open, header_concept(head[0]) if head else None)
    if role == "customers" and outcome:
        outcome = infer_outcome(head, body, "customers")
    # an id column the concepts didn't name: the first column whose name ends in id or is the role's noun
    noun = {"pipeline": "deal_id", "closed_deals": "deal_id", "leads": "lead_id", "customers": "customer_id",
            "projects": "project_id", "billing": "invoice_id"}.get(role)
    if noun and noun not in cols:
        for h in head:
            vals = [r.get(h, "") for r in body]
            if rc.norm(h) in ("id", "key", "ref", noun.split("_")[0]) and len(set(vals)) == len(vals):
                cols[noun] = h
                break
    rel = os.path.relpath(os.path.abspath(path), base)
    entry = {"role": role, "path": os.path.abspath(path) if rel.startswith("..") else rel, "format": "csv",
             "row_band": row_band(len(body)), "columns": cols}
    if outcome:
        entry["outcome"] = {k: outcome[k] for k in ("column", "positive", "open") if outcome[k] or k == "column"}
        entry["outcome"]["kind"] = "number" if outcome["kind"] == "number" else "yes_no"
        entry["columns"]["outcome"] = outcome["column"]
    p = infer_period(head, body)
    if p:
        entry["period"] = p
    df = infer_date_format(head, body)
    if df:
        entry["date_format"] = df
    cur = infer_currency(head, body)
    if cur:
        entry["currency"] = cur
    return entry, head


def pick_route(goal, roles):
    g = (goal or "").lower()
    if g:
        scored = [(sum(w in g for w in words), i) for i, (_, words, *_r) in enumerate(ROUTES)]
        best = max(scored)
        if best[0] > 0:
            return ROUTES[best[1]]
    for r in ROUTES:   # no goal: the first route the data supports
        if any(role in roles for role in r[3]):
            return r
    return None


def registry_command(skill):
    try:
        with open(REGISTRY, encoding="utf-8") as fh:
            reg = json.load(fh)
    except (OSError, ValueError):
        return None
    for s in reg.get("skills", []):
        if s.get("name") == skill:
            return s.get("command")
    return None


def apply_sets(profile, sets, base="."):
    for item in sets or []:
        if "=" not in item:
            raise InputError(f"--set {item}: use name=value")
        k, v = (x.strip() for x in item.split("=", 1))
        data = profile.setdefault("data", [])
        target = data[0] if len(data) == 1 else None
        if ":" in k:   # file:name=value picks the file by its path or role
            f, k = k.split(":", 1)
            target = next((e for e in data if e.get("path", "").endswith(f) or e.get("role") == f), None)
            if target is None:
                raise InputError(f"--set {item}: no file or role '{f}'")
        if k.startswith("facts."):
            profile.setdefault("facts", {})[k[6:]] = v
            continue
        if target is None:
            raise InputError(f"--set {item}: more than one file; write file:{k}={v}")
        if k == "role":
            target["role"] = v
        elif k in ("outcome.positive", "outcome.open"):
            target.setdefault("outcome", {"column": target.get("columns", {}).get("outcome", "")})[k[8:]] = \
                [x.strip().lower() for x in v.split(",")]
        else:
            target.setdefault("columns", {})[k] = v
            if k == "outcome":
                o = target.setdefault("outcome", {})
                o["column"] = v
                o["kind"] = column_kind(target, v, base)


def missing_for(route, profile):
    """[(field, question)] the route's calculation needs and the profile doesn't have."""
    if not route:
        return []
    data = profile.get("data", [])
    feeds = [e for e in data if e.get("role") in route[3]]
    if not feeds:
        return [("files", QUESTIONS["files"] + f" (one of: {', '.join(route[3])})")]
    out = []
    for f in route[4]:
        if not any(f in e.get("columns", {}) for e in feeds):
            out.append((f, QUESTIONS.get(f, f"Which column holds {f}?")))
        elif f == "outcome":
            e = next(e for e in feeds if "outcome" in e.get("columns", {}))
            o = e.get("outcome", {})
            if not o.get("positive") and not is_number_outcome(e):
                out.append(("outcome.positive", QUESTIONS["outcome.positive"]))
    return out


def is_number_outcome(entry):
    kind = entry.get("outcome", {}).get("kind")
    if kind:
        return kind == "number"
    return bool(NUMBER_OUTCOME.search(rc.norm(entry.get("columns", {}).get("outcome", ""))))


def column_kind(entry, header, base):
    """"number" when the column's sampled values are nearly all numbers, else "yes_no"."""
    try:
        head, body = sample(os.path.join(base, entry.get("path", "")))
    except InputError:
        return "yes_no"
    vals = [str(r.get(header, "")).strip() for r in body if str(r.get(header, "")).strip()]
    nums = [v for v in vals if re.fullmatch(r"-?\d+(\.\d+)?", v.replace(",", ""))]
    return "number" if vals and len(nums) >= 0.9 * len(vals) and len(set(nums)) > 2 else "yes_no"


def calculation(route, profile, profile_path):
    """The predict.py command for this route, or None when the question is not about what will happen."""
    if not route or route[0] in ("winloss", "marketing", "quality"):
        return None
    data = profile.get("data", [])
    hist = next((e for e in data if e.get("role") in route[3] and "outcome" in e.get("columns", {})), None)
    if not hist:
        return None
    base = os.path.dirname(os.path.abspath(profile_path))
    path = lambda e: os.path.join(base, e["path"])  # noqa: E731
    own = {"pipeline": "deal_id", "closed_deals": "deal_id", "leads": "lead_id", "customers": "customer_id",
           "projects": "project_id", "billing": "invoice_id"}.get(hist.get("role"))
    idcol = next((hist["columns"][k] for k in (own, "deal_id", "customer_id", "lead_id", "project_id", "invoice_id")
                  if k and k in hist["columns"]), None)
    open_file = next((e for e in data if e is not hist and e.get("role") in route[3] and "outcome" not in e.get("columns", {})), None)
    cmd = ["python3", os.path.join(HERE, "predict.py"), "--history", path(hist)]
    if open_file:
        cmd += ["--open", path(open_file)]
    elif hist.get("outcome", {}).get("open"):
        cmd += ["--open-values", ",".join(hist["outcome"]["open"]) or "''"]
    else:
        return {"command": None, "what": "needs the open records to predict: a file of them (describe it with "
                "--data), or the outcome values that mean still open (--set outcome.open=...). For customers, "
                "a snapshot of who was a customer at an earlier date and whether they left after it"}
    cmd += ["--id", idcol or "?", "--outcome", hist["columns"]["outcome"]]
    o = hist.get("outcome", {})
    if o.get("positive"):
        cmd += ["--positive", ",".join(o["positive"])]
    if hist.get("period"):
        cmd += ["--period", hist["period"]]
    if "stage" in hist["columns"] and route[0] == "forecast":
        cmd += ["--baseline-by", hist["columns"]["stage"]]
    if "amount" in hist["columns"] and not is_number_outcome(hist):
        cmd += ["--weight", hist["columns"]["amount"]]
    cmd += ["--out", "predictions/"]
    return {"command": cmd, "what": "learn from the company's own past records and predict the open ones, "
            "with a backtest on held-back periods against a simple average; it says so when it can't beat it"}


def route_json(route, profile, profile_path):
    if not route:
        return {"skill": "revops-complete-audit",
                "command": registry_command("revops-complete-audit") or "python3 run_audit.py --plan",
                "wiki": None, "calculation": None, "why": "no question given and no file this pack can route"}
    name, _, skill, _, _, terms = route
    wiki = ["python3", f"{skill}/scripts/wiki.py", "ask", terms[0]] + [x for t in terms[1:] for x in ("--also", t)]
    return {"question_type": name, "skill": skill, "command": registry_command(skill), "wiki_terms": terms,
            "wiki": wiki, "calculation": calculation(route, profile, profile_path),
            "env": {rc.PROFILE_ENV: os.path.abspath(profile_path)}}


def load_profile(path):
    if path and os.path.isfile(path):
        with open(path, encoding="utf-8") as fh:
            p = json.load(fh)
        if not isinstance(p, dict):
            raise InputError(f"{path}: not a JSON object")
        return p
    return {"schema_version": rc.SCHEMA_VERSION}


def save_profile(profile, path):
    d = os.path.dirname(os.path.abspath(path))
    os.makedirs(d, exist_ok=True)
    if os.path.basename(d) == ".revops" and not os.path.exists(os.path.join(d, ".gitignore")):
        with open(os.path.join(d, ".gitignore"), "w", encoding="utf-8") as fh:
            fh.write("# company profile and learning files stay local\n*\n")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(profile, fh, indent=2, sort_keys=True)
        fh.write("\n")


def cmd_describe(a):
    profile = load_profile(a.profile)
    base = os.path.dirname(os.path.abspath(a.profile))
    known = {e.get("path"): e for e in profile.get("data", [])}
    for f in a.data or []:
        entry, _ = describe_file(f, base)
        old = known.get(entry["path"])
        if old:   # keep what a person set; add what was inferred and missing
            entry["columns"] = {**entry["columns"], **old.get("columns", {})}
            for k, v in old.items():
                if k != "columns":
                    entry[k] = v
        known[entry["path"]] = entry
    profile["data"] = [known[k] for k in sorted(known)]
    profile.setdefault("schema_version", rc.SCHEMA_VERSION)
    apply_sets(profile, a.set, base)
    curs = {e.get("currency") for e in profile["data"] if e.get("currency")}
    if len(curs) == 1:
        profile.setdefault("facts", {}).setdefault("currency", curs.pop())
    if a.goal:
        profile["notes"] = profile.get("notes") or f"intake goal: {a.goal}"
    roles = {e.get("role") for e in profile["data"]}
    route = pick_route(a.goal, roles)
    miss = missing_for(route, profile)
    save_profile(profile, a.profile)
    out = {"ok": not miss, "profile": os.path.abspath(a.profile),
           "files": [{"path": e["path"], "role": e["role"], "mapped": e.get("columns", {}),
                      "outcome": e.get("outcome"), "period": e.get("period")} for e in profile["data"]],
           "missing": [{"field": f, "question": q} for f, q in miss],
           "route": route_json(route, profile, a.profile)}
    print(json.dumps(out, indent=2))
    return 3 if miss else 0


def cmd_missing(a):
    profile = load_profile(a.profile)
    route = next((r for r in ROUTES if r[2] == a.skill), None)
    if not route:
        raise InputError(f"--skill {a.skill}: no intake route for it (routes: {', '.join(r[2] for r in ROUTES)})")
    miss = missing_for(route, profile)
    print(json.dumps({"ok": not miss, "skill": a.skill, "missing": [{"field": f, "question": q} for f, q in miss]},
                     indent=2))
    return 3 if miss else 0


def cmd_route(a):
    profile = load_profile(a.profile)
    route = pick_route(a.goal, {e.get("role") for e in profile.get("data", [])})
    miss = missing_for(route, profile)
    print(json.dumps({"ok": not miss, "missing": [{"field": f, "question": q} for f, q in miss],
                      "route": route_json(route, profile, a.profile)}, indent=2))
    return 3 if miss else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("describe")
    d.add_argument("--data", action="append", help="a CSV file (repeat)")
    d.add_argument("--goal", help="the question, in your words")
    d.add_argument("--set", action="append", help="answer one field: name=value or file:name=value")
    d.add_argument("--profile", default=DEFAULT_PROFILE)
    m = sub.add_parser("missing")
    m.add_argument("--skill", required=True)
    m.add_argument("--profile", default=DEFAULT_PROFILE)
    r = sub.add_parser("route")
    r.add_argument("--goal", required=True)
    r.add_argument("--profile", default=DEFAULT_PROFILE)
    a = ap.parse_args(argv)
    try:
        return {"describe": cmd_describe, "missing": cmd_missing, "route": cmd_route}[a.cmd](a)
    except (InputError, OSError, ValueError) as e:
        print(json.dumps({"ok": False, "error": str(e)}))
        return 2


if __name__ == "__main__":
    sys.exit(main())
