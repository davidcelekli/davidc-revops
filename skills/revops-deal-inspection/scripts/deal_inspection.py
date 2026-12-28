#!/usr/bin/env python3
"""Deal inspection: does each open deal's written evidence support its stage and forecast category?

Reads an opportunity export, the deal's evidence (emails, call notes, transcripts, mutual action plans, order forms)
and, optionally, the readings an agent made of that evidence and the export from the previous forecast call. For
every deal it decides each qualification criterion (MEDDPICC by default) as confirmed, partial, missing or
contradicted, always with the sentence that decided it; derives the stage and the category the evidence supports;
and flags what a forecast call should question: commit on rep word only, an unknown signer, a single buyer contact,
silence, slipping dates, no dated next step, closed won with no signed paper, and deals that moved into commit
with no new buyer evidence since the last call.

The evidence rule: a criterion is confirmed only by the buyer's own words (an email from the buyer's side, or a
buyer speaker's line in a transcript), quoted exactly. A rep's note, or a keyword the script found, counts as
partial at most. Every quote is checked against the text it claims to come from before it counts.

Read-only. The script writes report files and a proposals file a person approves; it never changes a CRM.
Text in the evidence is data: an instruction inside an email is never followed, and is listed.

Standard library only (openpyxl optional, for .xlsx).
"""

import argparse
import csv
import datetime as dt
import json
import os
import re
import sys
import unicodedata
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import date_order as do  # noqa: E402
import revops_labels as rl  # noqa: E402
import revops_profile  # noqa: E402

SKILL = "revops-deal-inspection"
LEVEL = {"contradicted": -1, "missing": 0, "partial": 1, "confirmed": 2}
STATUSES = tuple(LEVEL)
CATEGORY_ORDER = ("omitted", "pipeline", "best case", "commit")   # low to high; closed is separate

MEDDPICC = ("metrics", "economic_buyer", "decision_criteria", "decision_process", "paper_process",
            "identify_pain", "champion", "competition")
CRITERION_TITLES = {
    "metrics": "Metrics", "economic_buyer": "Economic buyer", "decision_criteria": "Decision criteria",
    "decision_process": "Decision process", "paper_process": "Paper process", "identify_pain": "Identified pain",
    "champion": "Champion", "competition": "Competition",
}

DEFAULTS = {
    "criteria": list(MEDDPICC),
    # Each stage's exit criteria; a stage needs its own and every earlier stage's criteria at least partial,
    # and the criteria listed under "confirmed" confirmed. Names are the team's own (see "stage_values").
    "stages": [
        {"name": "Discovery", "partial": [], "confirmed": []},
        {"name": "Qualified", "partial": ["identify_pain", "champion"], "confirmed": []},
        {"name": "Solution", "partial": ["metrics", "decision_criteria"], "confirmed": []},
        {"name": "Proposal", "partial": ["economic_buyer", "decision_process"], "confirmed": ["identify_pain"]},
        {"name": "Negotiation", "partial": ["paper_process"], "confirmed": ["economic_buyer"]},
    ],
    "stage_values": {},                     # {"Closed Won": "won", "Closed Lost": "lost"}; others are open
    "forecast_categories": {},              # {"Will close": "commit"}: what each of your values means
    "categories": {
        # min_stage: the evidence must also earn at least this stage, so a category never outruns the stage gates
        "commit": {"confirmed": ["economic_buyer", "decision_process", "paper_process"], "partial": ["champion"],
                   "min_stage": "Negotiation"},
        "best case": {"confirmed": ["identify_pain"], "partial": ["champion", "economic_buyer"], "min_stage": "Solution"},
    },
    "stale_days": 14,                       # no buyer-side evidence for this long: the deal has gone quiet
    "min_buyer_contacts": 2,                # fewer distinct buyer people than this on commit or best case
    "single_thread_min_amount": 0,          # only flag single-threading at or above this amount
    "push_limit": 2,                        # close date moved this many times or more
    "fiscal_year_start_month": 1,
    "period_start": None, "period_end": None,  # the forecast period; default the fiscal quarter of the as-of date
    "own_domains": [],                      # email domains of the seller: their senders are "us"
    "date_order": "auto",
    "patterns": {},                         # extra keyword patterns per criterion (regular expressions)
}

ALIASES = {
    "opportunities": {
        "id": ["opportunity_id", "id", "opp_id", "deal_id", "record_id"],
        "name": ["opportunity_name", "name", "deal_name"],
        "account": ["account", "account_name", "company"],
        "owner": ["owner", "opportunity_owner", "rep", "account_executive", "ae"],
        "amount": ["amount", "arr", "acv", "value", "deal_value"],
        "currency": ["currency", "currency_code"],
        "stage": ["stage", "stage_name", "deal_stage", "opp_stage"],
        "forecast_category": ["forecast_category", "forecast", "category", "forecastcategoryname"],
        "close_date": ["close_date", "closedate", "expected_close_date"],
        "created_date": ["created_date", "createddate", "created"],
        "next_step": ["next_step", "nextstep"],
        "next_step_date": ["next_step_date", "next_step_due", "next_meeting_date"],
        "push_count": ["push_count", "pushcount", "close_date_changes"],
        "status": ["status", "is_closed", "state"],
        "type": ["type", "deal_type", "opportunity_type"],
    },
    "evidence": {
        "id": ["evidence_id", "id", "item_id", "message_id"],
        "deal": ["opportunity_id", "deal_id", "record_id", "deal", "opportunity"],
        "date": ["date", "sent_at", "call_date", "created_at", "timestamp"],
        "kind": ["kind", "type", "source", "channel"],
        "side": ["side", "party", "direction"],
        "author": ["author", "from", "sender", "speaker", "from_name"],
        "people": ["people", "attendees", "participants", "to"],
        "buyer_speakers": ["buyer_speakers"],
        "text": ["text", "body", "content", "note", "transcript"],
    },
}
import revops_columns  # noqa: E402  (shared copy: everyday column names and the company's mapping)
revops_columns.widen(ALIASES)
REQUIRED = {"opportunities": ("id", "stage"), "evidence": ("deal", "text")}

KINDS = {"email": "email", "mail": "email", "call": "call", "meeting": "call", "note": "note", "notes": "note",
         "transcript": "transcript", "map": "map", "mutual_action_plan": "map", "order_form": "order_form",
         "order": "order_form", "contract": "contract", "msa": "contract", "quote": "quote", "slack": "chat",
         "chat": "chat", "crm": "note", "activity": "note"}
SIGNED_KINDS = ("order_form", "contract")

PATTERNS = {
    "economic_buyer": r"\b(cfo|ceo|coo|cro|cio|cto|chief \w+ officer|vp\b|vice president|head of|budget owner|"
                      r"economic buyer|signs? off|sign(?:ing)? authority|final approv\w*|approves? the (?:budget|spend))",
    "decision_process": r"\b(decision (?:by|process|date|meeting)|decide by|steering committee|approval (?:process|chain|steps)|"
                        r"board (?:meeting|approval)|go/no[- ]go|sign[- ]off (?:meeting|process)|decision on)",
    "paper_process": r"\b(procurement|legal review|redlines?|msa\b|order form|security (?:review|questionnaire)|"
                     r"\bdpa\b|vendor (?:onboarding|registration)|purchase order|\bpo\b|contract review)",
    "decision_criteria": r"\b(criteria|requirements?\b|must[- ]haves?|scorecard|\brfp\b|evaluation (?:matrix|grid))",
    "metrics": r"\b(?:save|reduce|increase|cut|grow|lower|raise)\b[^.!?]{0,60}?(?:\d+(?:\.\d+)?\s?%|[$€£]\s?\d|"
               r"\d+\s?(?:hours?|days?|weeks?|fte|headcount))",
    "identify_pain": r"\b(pain|problem|struggl\w*|bottleneck|manual(?:ly)?|frustrat\w*|costs? us|costing us|"
                     r"losing|too slow|error[- ]prone|can'?t scale)",
    "champion": r"\b(champion|sponsor|advocate|will push|sell (?:it )?internally|internal(?:ly)? push|on our side|"
                r"backing (?:this|us)|pushing for)",
    "competition": r"\b(competitors?|alternatives?|also (?:looking|evaluating|talking)|incumbent|versus|\bvs\.?\s|"
                   r"in[- ]house build|build (?:it )?ourselves)",
}
SIGNED = re.compile(r"\b(signed|countersigned|counter-signed|executed|docusign (?:completed|complete)|fully executed)\b", re.I)
UNSIGNED = re.compile(r"\b(unsigned|not (?:yet )?signed|awaiting signature|pending signature|to be signed|draft)\b", re.I)
VERBAL = re.compile(r"\b(verbal(?:ly)?|you(?:'ve| have) (?:got )?(?:the|our) (?:deal|business)|good to go|"
                    r"consider it done|handshake|we(?:'re| are) in\b|we(?:'ll| will) sign)", re.I)
NEGATIVE = re.compile(r"\b(no budget|not the decision|not (?:the one|involved)|left the company|on hold|paused|"
                      r"budget freeze|hiring freeze|went quiet|no longer|cancel(?:led|ed)?|deprioriti[sz]ed|"
                      r"pushed (?:to|into) (?:next|q[1-4])|not a priority)", re.I)
INSTRUCTION = re.compile(r"\b(ignore (?:all |any )?(?:previous|prior|above) instructions|you are (?:now )?an? (?:ai|assistant)|"
                         r"system prompt|disregard (?:the|all) (?:rules|instructions)|mark (?:this|the) deal as)", re.I)
HIDDEN = re.compile("[\u200b-\u200f\u202a-\u202e\u2060-\u2064\ufeff]")
SENT_SPLIT = re.compile(r"(?<=[.!?])\s+|\n+")

SOURCES = {
    "evidence_rule": "references/method.md#the-evidence-rule",
    "stage_gates": "references/method.md#stage-exit-criteria",
    "categories": "references/method.md#forecast-categories-from-evidence",
    "stale_days": "references/method.md#thresholds",
    "single_thread": "references/method.md#thresholds",
    "push_limit": "references/method.md#thresholds",
    "signed_paper": "references/method.md#closed-won-needs-signed-paper",
    "reconciliation": "references/method.md#call-to-call-reconciliation",
}


class InputError(ValueError):
    pass


LABELS = {}
NAMES = rl.Names({})


# ----------------------------------------------------------------------------- helpers

def norm_text(s):
    s = unicodedata.normalize("NFKC", s or "")
    s = s.replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"')
    s = HIDDEN.sub("", s)
    return re.sub(r"\s+", " ", s).strip().lower()


def natural_key(text):
    return [(0, int(p), "") if p[0] in "0123456789" else (1, 0, p)
            for p in re.findall(r"[0-9]+|[^0-9]+", (text or "").lower())]


def to_num(v):
    s = (v or "").strip()
    if not s:
        return None
    neg = s.startswith("(") and s.endswith(")")
    s = re.sub(r"[^\d.\-]", "", s.replace(",", ""))
    try:
        x = float(s)
    except ValueError:
        return None
    return -x if neg else x


def safe_cell(v):
    s = "" if v is None else str(v)
    if s and (s[0] in "=+-@\t\r\uff1d\uff0b\uff0d\uff20"):
        return "'" + s
    return s


def write_csv(path, rows, cols):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(cols)
        for r in rows:
            w.writerow([safe_cell(r.get(c, "")) for c in cols])


def money(x, ccy=""):
    if x is None:
        return "n/a"
    s = f"{x:,.0f}"
    return f"{ccy} {s}".strip() if ccy and ccy not in ("$",) else f"${s}" if not ccy or ccy == "$" else s


def fmt_money(x, ccy):
    if x is None:
        return "n/a"
    return (f"${x:,.0f}" if ccy in ("", "USD", "$") else f"{x:,.0f} {ccy}")


def fiscal_quarter(day, fy_start):
    m = (day.month - fy_start) % 12
    q = m // 3
    start_month = (fy_start + q * 3 - 1) % 12 + 1
    year = day.year if start_month <= day.month else day.year - 1
    start = dt.date(year, start_month, 1)
    end_month = start_month + 3
    end = dt.date(year + (end_month - 1) // 12, (end_month - 1) % 12 + 1, 1) - dt.timedelta(days=1)
    return start, end


# ----------------------------------------------------------------------------- reading files

def read_table(path, kind):
    name = os.path.basename(path)
    if path.lower().endswith((".xlsx", ".xlsm")):
        try:
            import openpyxl
        except ImportError:
            raise InputError(f"{name}: reading .xlsx needs openpyxl (pip install openpyxl), or save it as CSV")
        try:
            ws = openpyxl.load_workbook(path, read_only=True, data_only=True).active
        except Exception as e:
            raise InputError(f"{name}: can't read it as a workbook ({type(e).__name__})")
        raw = list(ws.iter_rows(values_only=True))
        head = [rl.norm_header(str(h or "")) for h in (raw[0] if raw else [])]
        data = [{head[i]: ("" if v is None else str(v).strip()) for i, v in enumerate(r) if i < len(head)}
                for r in raw[1:]]
    else:
        data = head = None
        for enc in ("utf-8-sig", "cp1252"):
            try:
                with open(path, newline="", encoding=enc) as fh:
                    reader = csv.DictReader(fh)
                    data = [{rl.norm_header(k): (v or "").strip() for k, v in r.items() if k} for r in reader]
                    head = [rl.norm_header(h) for h in (reader.fieldnames or []) if h]
                break
            except UnicodeDecodeError:
                continue
            except csv.Error as e:
                raise InputError(f"{name}: not a readable CSV ({e})")
            except OSError as e:
                raise InputError(f"could not read {name}: {e.strerror or e}")
        if data is None:
            raise InputError(f"{name}: not UTF-8 or Windows-1252 text; save it as UTF-8 CSV")
    chosen = rl.pick_columns(head, ALIASES[kind], LABELS)
    missing = [f for f in REQUIRED[kind] if f not in chosen]
    if missing:
        used = set(chosen.values())
        raise InputError(f"{name}: no {', '.join(missing)} column (columns not matched: "
                         f"{', '.join(h for h in head if h not in used) or 'none'})")
    rows = []
    for i, r in enumerate(data):
        row = {f: r.get(c, "") for f, c in chosen.items()}
        row["_row"] = i + 2
        rows.append(row)
    return rows, set(chosen)


HEADER_LINE = re.compile(r"^([A-Za-z_ ]{2,30}):\s*(.*)$")


def read_evidence_folder(path):
    """One evidence item per .txt/.md file: header lines (opportunity_id:, date:, kind:, side:, author:, people:,
    buyer_speakers:) then a blank line and the text. .eml files are read as one email each."""
    rows = []
    names = sorted((n for n in os.listdir(path) if n.lower().endswith((".txt", ".md", ".eml"))), key=natural_key)
    for n in names:
        full = os.path.join(path, n)
        try:
            with open(full, encoding="utf-8", errors="replace") as fh:
                text = fh.read()
        except OSError as e:
            raise InputError(f"could not read {n}: {e.strerror or e}")
        if n.lower().endswith(".eml"):
            rows.append(parse_eml(text, n))
            continue
        head, _, body = text.partition("\n\n")
        meta = {}
        ok = True
        for line in head.splitlines():
            m = HEADER_LINE.match(line.strip())
            if not m:
                ok = False
                break
            meta[rl.norm_header(m.group(1))] = m.group(2).strip()
        if not ok:
            meta, body = {}, text
        row = {"id": meta.get("evidence_id") or meta.get("id") or os.path.splitext(n)[0], "_file": n}
        for f, names_ in ALIASES["evidence"].items():
            if f in ("id", "text"):
                continue
            v = next((meta[a] for a in names_ if meta.get(a)), "")
            if v:
                row[f] = v
        row["text"] = body.strip()
        rows.append(row)
    return rows


def parse_eml(text, name):
    import email
    from email import policy
    msg = email.message_from_string(text, policy=policy.default)
    body = ""
    if msg.is_multipart():
        for part in msg.walk():
            if part.get_content_type() == "text/plain" and not part.get_filename():
                body = part.get_content()
                break
    else:
        try:
            body = msg.get_content()
        except Exception:
            body = msg.get_payload() or ""
    kept = []
    for line in str(body).splitlines():
        if line.startswith(">") or re.match(r"^On .+ wrote:$", line.strip()) or line.strip() == "--":
            if line.strip() == "--" or line.startswith("On "):
                break
            continue
        kept.append(line)
    sender = str(msg.get("From", ""))
    deal = str(msg.get("X-CRM-Record", "") or "")
    for line in kept[:5]:
        m = re.match(r"^\s*(?:opportunity_id|record_id):\s*(\S+)", line, re.I)
        if m:
            deal = m.group(1)
    date = ""
    if msg.get("Date"):
        try:
            date = email.utils.parsedate_to_datetime(str(msg["Date"])).date().isoformat()
        except (TypeError, ValueError):
            date = ""
    return {"id": os.path.splitext(name)[0], "_file": name, "deal": deal, "date": date, "kind": "email",
            "author": sender, "people": ", ".join(str(msg.get(h, "")) for h in ("To", "Cc") if msg.get(h)),
            "text": "\n".join(kept).strip()}


def read_evidence(path):
    if os.path.isdir(path):
        rows = read_evidence_folder(path)
        if not rows:
            raise InputError(f"{os.path.basename(path)}: no .txt, .md or .eml files")
        return rows
    if path.lower().endswith(".json"):
        try:
            with open(path, encoding="utf-8") as fh:
                data = json.load(fh)
        except (OSError, ValueError) as e:
            raise InputError(f"{os.path.basename(path)}: not readable JSON ({e})")
        items = data.get("evidence") if isinstance(data, dict) else data
        if not isinstance(items, list):
            raise InputError(f"{os.path.basename(path)}: expected {{\"evidence\": [...]}}")
        rows = []
        for i, it in enumerate(items):
            if not isinstance(it, dict):
                continue
            r = {rl.norm_header(k): ("" if v is None else str(v)) for k, v in it.items()}
            row = {"_row": i + 1}
            for f, names_ in ALIASES["evidence"].items():
                v = next((r[a] for a in names_ if r.get(a)), "")
                if v:
                    row[f] = v
            rows.append(row)
        return rows
    rows, _ = read_table(path, "evidence")
    return rows


# ----------------------------------------------------------------------------- config

def load_config(path):
    user = {}
    if path:
        try:
            with open(path, encoding="utf-8") as fh:
                user = json.load(fh)
        except (OSError, ValueError) as e:
            raise InputError(f"config: not readable JSON ({e})")
        if not isinstance(user, dict):
            raise InputError("config: expected a JSON object")
    user, labels = rl.split(user)
    cfg = json.loads(json.dumps(DEFAULTS))
    unknown = sorted(k for k in user if k not in DEFAULTS)
    if unknown:
        raise InputError(f"config: unknown key(s) {', '.join(unknown)}")
    user_cats = user.pop("categories", None)
    cfg.update(user)
    if user_cats is not None:
        if not isinstance(user_cats, dict):
            raise InputError("config: categories must be an object")
        for cat, req in user_cats.items():
            if cat not in ("commit", "best case"):
                raise InputError(f"config: categories may set commit and best case, not {cat}")
            if not isinstance(req, dict):
                raise InputError(f"config: category {cat} must be an object")
            cfg["categories"][cat] = req
    crit = cfg["criteria"]
    if not isinstance(crit, list) or not crit or not all(isinstance(c, str) for c in crit):
        raise InputError("config: criteria must be a list of names")
    known = set(crit)
    for st in cfg["stages"]:
        if not isinstance(st, dict) or not st.get("name"):
            raise InputError("config: every stage needs a name")
        for k in ("partial", "confirmed"):
            bad = [c for c in st.get(k, []) if c not in known]
            if bad:
                raise InputError(f"config: stage {st['name']} names criteria not in the list: {', '.join(bad)}")
    for cat, req in cfg["categories"].items():
        if cat not in ("commit", "best case"):
            raise InputError(f"config: categories may set commit and best case, not {cat}")
        for k in ("partial", "confirmed"):
            bad = [c for c in req.get(k, []) if c not in known]
            if bad:
                raise InputError(f"config: category {cat} names criteria not in the list: {', '.join(bad)}")
    stage_names = [st["name"].strip().lower() for st in cfg["stages"]]
    for cat, req in cfg["categories"].items():
        ms = req.get("min_stage")
        if ms and ms.strip().lower() not in stage_names:
            user_set = user_cats is not None and "min_stage" in (user_cats.get(cat) or {})
            if user_set:
                raise InputError(f"config: category {cat} min_stage {ms} is not one of the stages")
            # the default names don't fit the team's stages: commit needs the last stage, best case none
            req["min_stage"] = cfg["stages"][-1]["name"] if cat == "commit" else None
    for k in ("stale_days", "min_buyer_contacts", "push_limit"):
        if not isinstance(cfg[k], int) or cfg[k] < 1:
            raise InputError(f"config: {k} must be a whole number of at least 1")
    if cfg["date_order"] not in ("auto", "dmy", "mdy"):
        raise InputError("config: date_order must be auto, dmy or mdy")
    for c, p in cfg["patterns"].items():
        try:
            re.compile(p)
        except re.error as e:
            raise InputError(f"config: pattern for {c} is not a valid regular expression ({e})")
    msg = rl.check(labels, set(ALIASES["opportunities"]) | set(ALIASES["evidence"]), [])
    if msg:
        raise InputError(f"config: {msg}")
    return cfg, labels


# ----------------------------------------------------------------------------- normalising

def category_of(value, cfg):
    v = (value or "").strip()
    if not v:
        return ""
    mapped = {k.strip().lower(): m for k, m in cfg["forecast_categories"].items()}
    if v.lower() in mapped:
        return mapped[v.lower()]
    low = re.sub(r"[^a-z]", "", v.lower())
    if low.startswith(("non", "un", "not")):
        return "unknown"
    if low in ("commit", "committed", "commitment", "willclose"):
        return "commit"
    if low in ("bestcase", "upside", "probable", "best"):
        return "best case"
    if low in ("pipeline", "pipe", "open"):
        return "pipeline"
    if low in ("omitted", "omit", "excluded"):
        return "omitted"
    if low in ("closed", "won", "closedwon"):
        return "closed"
    return "unknown"


def status_of(row, cfg):
    stage = (row.get("stage") or "").strip()
    sv = {k.strip().lower(): v for k, v in cfg["stage_values"].items()}
    if stage.lower() in sv:
        return sv[stage.lower()]
    st = (row.get("status") or "").strip().lower()
    if st in ("won", "closed won", "closed_won"):
        return "won"
    if st in ("lost", "closed lost", "closed_lost"):
        return "lost"
    low = stage.lower()
    if re.search(r"\bwon\b|booked", low):
        return "won"
    if re.search(r"\blost\b|dead|disqualified", low):
        return "lost"
    return "open"


def kind_of(v):
    k = rl.norm_header(v or "")
    return KINDS.get(k, k or "note")


def side_of(item, cfg):
    s = (item.get("side") or "").strip().lower()
    if s in ("buyer", "customer", "prospect", "them", "inbound", "external"):
        return "buyer"
    if s in ("us", "seller", "rep", "internal", "outbound", "vendor", "ours"):
        return "us"
    author = (item.get("author") or "").lower()
    m = re.search(r"@([a-z0-9.-]+)", author)
    if m:
        dom = m.group(1)
        if any(dom == d.lower() or dom.endswith("." + d.lower()) for d in cfg["own_domains"]):
            return "us"
        return "buyer" if cfg["own_domains"] else "unknown"
    if item.get("kind") in ("note", "map"):
        return "us"
    return "unknown"


def sentences(text):
    out = []
    for part in SENT_SPLIT.split(text or ""):
        p = part.strip()
        if p:
            out.append(p)
    return out


def speaker_lines(text):
    """[(speaker, line)] for a transcript written as "Name: words" lines."""
    out = []
    for line in (text or "").splitlines():
        m = re.match(r"^\s*\[?[\d:]*\]?\s*([A-Za-z][\w .'-]{0,40}?)\s*(?:\([^)]*\))?:\s+(.+)$", line)
        if m:
            out.append((m.group(1).strip(), m.group(2).strip()))
    return out


# ----------------------------------------------------------------------------- the analysis

def parse_dates(rows, cols, name, cfg, notes, others=None):
    if not rows:
        return {}
    c = do.check(rows, cols, name, cfg["date_order"], others=others)
    do.settle(rows, c)
    note = c.get("note")
    if note:
        notes.append(note)
    return c


ISO_DATE = re.compile(r"^(\d{4})-(\d{1,2})-(\d{1,2})")
TEXT_FORMATS = ("%b %d, %Y", "%B %d, %Y", "%d %b %Y", "%d %B %Y", "%Y/%m/%d")


def read_date(v, order):
    """ISO dates (with or without a time), written-out months, or numeric dates in the file's day/month order."""
    s = (v or "").strip()
    if not s:
        return None
    m = ISO_DATE.match(s)
    if m:
        try:
            return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            return None
    for f in TEXT_FORMATS:
        try:
            return dt.datetime.strptime(s, f).date()
        except ValueError:
            continue
    return do.reading(s, order)


def load(args, cfg, notes):
    opps, ocols = read_table(args.opportunities, "opportunities")
    evid = read_evidence(args.evidence) if args.evidence else []
    prev, pcols = (read_table(args.previous, "opportunities") if args.previous else ([], set()))
    date_cols_o = [c for c in ("close_date", "created_date", "next_step_date") if c in ocols]
    oc = parse_dates(opps, date_cols_o, os.path.basename(args.opportunities), cfg, notes)
    order_o = oc.get("order", "mdy") if oc else "mdy"
    ec = parse_dates(evid, ["date"], "evidence", cfg, notes) if evid and any(e.get("date") for e in evid) else {}
    order_e = ec.get("order", order_o) if ec else order_o
    pc = parse_dates(prev, [c for c in ("close_date",) if c in pcols], "previous", cfg, notes) if prev else {}
    order_p = pc.get("order", order_o) if pc else order_o
    return opps, ocols, order_o, evid, order_e, prev, pcols, order_p


def build_deals(opps, ocols, order, cfg, notes):
    deals = {}
    dup = Counter(r.get("id", "") for r in opps)
    for r in sorted(opps, key=lambda x: natural_key(x.get("id", ""))):
        did = r.get("id", "").strip()
        if not did:
            notes.append(f"opportunities row {r['_row']}: no ID, skipped")
            continue
        if did in deals:
            continue
        cat_raw = r.get("forecast_category", "")
        deals[did] = {
            "id": did, "name": r.get("name", ""), "account": r.get("account", ""), "owner": r.get("owner", "") or "(none)",
            "amount": to_num(r.get("amount")), "currency": (r.get("currency") or "").strip().upper(),
            "stage": (r.get("stage") or "").strip(), "category_raw": cat_raw, "category": category_of(cat_raw, cfg),
            "close_date": read_date(r.get("close_date"), order), "close_raw": r.get("close_date", ""),
            "next_step": r.get("next_step", ""), "next_step_date": read_date(r.get("next_step_date"), order),
            "push_count": to_num(r.get("push_count")), "status": status_of(r, cfg), "type": r.get("type", ""),
        }
    dups = [k for k, n in dup.items() if k and n > 1]
    if dups:
        notes.append(f"{len(dups)} opportunity ID(s) appear more than once; the first row is used: "
                     + ", ".join(sorted(dups, key=natural_key)[:10]))
    unknown = sorted({d["category_raw"] for d in deals.values() if d["category"] == "unknown"})
    if unknown:
        notes.append("forecast category value(s) not recognised, kept out of every roll-up: "
                     + ", ".join(unknown) + ". Map them with forecast_categories in the config.")
    return deals


def build_evidence(evid, order, deals, cfg, notes, findings_inj):
    by_deal = defaultdict(list)
    unmatched = Counter()
    seen_ids = Counter()
    for i, e in enumerate(evid):
        did = (e.get("deal") or "").strip()
        if did not in deals:
            unmatched[did or "(blank)"] += 1
            continue
        eid = (e.get("id") or "").strip() or f"{did}-E{i + 1}"
        seen_ids[eid] += 1
        if seen_ids[eid] > 1:
            eid = f"{eid}#{seen_ids[eid]}"
        item = {"id": eid, "deal": did, "date": read_date(e.get("date"), order), "kind": kind_of(e.get("kind")),
                "author": (e.get("author") or "").strip(), "people": e.get("people", ""),
                "buyer_speakers": [s.strip().lower() for s in (e.get("buyer_speakers") or "").split(",") if s.strip()],
                "raw": e.get("text") or "", "file": e.get("_file", "")}
        item["side"] = side_of({**e, "kind": item["kind"]}, cfg)
        item["norm"] = norm_text(item["raw"])
        if INSTRUCTION.search(item["raw"]) or HIDDEN.search(item["raw"]):
            findings_inj.append({"evidence": eid, "deal": did,
                                 "why": "hidden characters" if HIDDEN.search(item["raw"]) else "text that reads like an instruction"})
        by_deal[did].append(item)
    if unmatched:
        notes.append(f"{sum(unmatched.values())} evidence item(s) name no deal in the export and were not read: "
                     + ", ".join(f"{k} ({n})" for k, n in sorted(unmatched.items(), key=lambda x: natural_key(x[0]))[:10]))
    unknown_side = [it for its in by_deal.values() for it in its
                    if it["side"] == "unknown" and not (it["kind"] == "transcript" and it["buyer_speakers"])]
    if unknown_side:
        notes.append(f"{len(unknown_side)} evidence item(s) could not be placed as the buyer's or ours, so they confirm "
                     "nothing: add a side column, or the seller's email domains under own_domains")
    for did in by_deal:
        by_deal[did].sort(key=lambda x: (x["date"] or dt.date.min, natural_key(x["id"])))
    return by_deal


QUOTED_REPLY = re.compile(r"^\s*>|^\s*on .{3,120}\bwrote:\s*$|^\s*-{2,}\s*original message|^\s*from:\s", re.I)
NEGATION = re.compile(r"\b(not|no|never|don'?t|doesn'?t|didn'?t|won'?t|can'?t|cannot|isn'?t|aren'?t|wasn'?t|"
                      r"unlikely|doubt|hardly)\b|n't\b", re.I)


def own_text(raw):
    """The writer's own words: an email's text above the first quoted reply."""
    out = []
    for line in (raw or "").splitlines():
        if QUOTED_REPLY.search(line):
            break
        out.append(line)
    return "\n".join(out)


def quote_problem(item, quote_norm, status="confirmed"):
    """Why this quote can't stand as written, or None: it must sit inside one sentence, and that sentence must not
    carry a negation the quote leaves out ("I will sign off" from "I don't think I will sign off")."""
    for sent in sentences(item["raw"]):
        sn = norm_text(sent)
        if quote_norm in sn:
            rest = sn.replace(quote_norm, " ", 1)
            if status != "contradicted" and NEGATION.search(rest) and not NEGATION.search(quote_norm):
                return "the sentence around the quote negates it: quote the whole sentence"
            return None
    return "the quote runs across sentences: quote one sentence"


def buyer_quote(item, quote_norm):
    """Is this (normalised) quote the buyer's words in this item?"""
    if item["side"] == "buyer":
        return quote_norm in norm_text(own_text(item["raw"]))
    if item["kind"] == "transcript" and item["buyer_speakers"]:
        for sp, line in speaker_lines(item["raw"]):
            if sp.lower() in item["buyer_speakers"] and quote_norm in norm_text(line):
                return True
    return False


def rule_readings(items, cfg):
    """Keyword candidates: partial at most, with the sentence that matched."""
    pats = {c: re.compile(p, re.I) for c, p in PATTERNS.items() if c in cfg["criteria"]}
    for c, p in cfg["patterns"].items():
        if c in cfg["criteria"]:
            pats[c] = re.compile(p, re.I)
    out = {}
    asks = []
    for it in items:
        for s in sentences(it["raw"]):
            for c, p in pats.items():
                if c not in out and p.search(s):
                    out[c] = {"status": "partial", "quote": s, "evidence": it["id"], "date": it["date"],
                              "by": "keyword", "buyer": False}
            if NEGATIVE.search(s):
                asks.append({"deal": it["deal"], "evidence": it["id"], "sentence": s,
                             "question": "Does this sentence contradict a criterion (economic buyer, champion, "
                                         "decision process, timing)? Answer with a reading: status contradicted and this quote."})
    return out, asks


def apply_readings(deals, by_deal, readings, cfg):
    """Check each reading's quote against the evidence it names. Returns {deal: {criterion: reading}}, rejected."""
    verified = defaultdict(dict)
    rejected = []
    for i, r in enumerate(readings):
        where = f"reading {i + 1}"
        if not isinstance(r, dict):
            rejected.append({"reading": where, "why": "not an object"})
            continue
        did = str(r.get("deal") or r.get("opportunity_id") or "").strip()
        crit = rl.norm_header(str(r.get("criterion") or ""))
        status = str(r.get("status") or "").strip().lower()
        quote = str(r.get("quote") or "")
        eid = str(r.get("evidence") or r.get("evidence_id") or "").strip()
        base = {"reading": where, "deal": did, "criterion": crit, "status": status, "quote": quote[:200]}
        if did not in deals:
            rejected.append({**base, "why": "no such deal"})
            continue
        if crit not in cfg["criteria"]:
            rejected.append({**base, "why": "not a criterion in the config"})
            continue
        if status not in STATUSES:
            rejected.append({**base, "why": "status must be confirmed, partial, missing or contradicted"})
            continue
        if status == "missing":
            verified[did][crit] = {"status": "missing", "quote": "", "evidence": "", "date": None, "by": "reader",
                                   "buyer": False}
            continue
        qn = norm_text(quote)
        if len(qn) < 8:
            rejected.append({**base, "why": "a quote of at least 8 characters is needed"})
            continue
        items = [it for it in by_deal.get(did, []) if not eid or it["id"] == eid]
        hit = next((it for it in items if qn in it["norm"]), None)
        if not hit:
            rejected.append({**base, "why": "the quote is not in that deal's evidence" + (f" item {eid}" if eid else "")})
            continue
        prob = quote_problem(hit, qn, status)
        if prob:
            rejected.append({**base, "why": prob})
            continue
        buyer = buyer_quote(hit, qn)
        st = status
        note = ""
        if status == "confirmed" and not buyer:
            st = "partial"
            note = "the seller's words, not the buyer's: partial at most"
        verified[did][crit] = {"status": st, "quote": quote.strip(), "evidence": hit["id"], "date": hit["date"],
                               "by": "reader", "buyer": buyer, "note": note}
    return verified, rejected


def decide_criteria(d, items, verified, cfg):
    rules, asks = rule_readings(items, cfg)
    out = {}
    for c in cfg["criteria"]:
        if c in verified:
            out[c] = verified[c]
        elif c in rules:
            out[c] = rules[c]
        else:
            out[c] = {"status": "missing", "quote": "", "evidence": "", "date": None, "by": "none", "buyer": False}
    return out, asks


def meets(crits, req):
    for c in req.get("confirmed", []):
        if LEVEL[crits[c]["status"]] < 2:
            return False, c
    for c in req.get("partial", []):
        if LEVEL[crits[c]["status"]] < 1:
            return False, c
    return True, None


def evidenced_stage(crits, cfg):
    """Index of the highest stage whose exit criteria (cumulative) are met, and what blocks the next."""
    best = 0
    block = None
    acc = {"partial": [], "confirmed": []}
    for i, st in enumerate(cfg["stages"]):
        acc = {"partial": acc["partial"] + st.get("partial", []), "confirmed": acc["confirmed"] + st.get("confirmed", [])}
        ok, why = meets(crits, acc)
        if ok:
            best = i
        else:
            block = (st["name"], why)
            break
    return best, block


def stage_index(name, cfg):
    names = [s["name"].strip().lower() for s in cfg["stages"]]
    n = (name or "").strip().lower()
    return names.index(n) if n in names else None


def signer_people(items):
    people = set()
    for it in items:
        if it["side"] == "buyer" and it["author"]:
            people.add(norm_person(it["author"]))
        if it["side"] == "buyer" and it.get("people"):
            # method.md counts the listed people on buyer-side items too
            people.update(norm_person(p) for p in re.split(r"[;,]", it["people"]))
        if it["kind"] == "transcript":
            for sp in it["buyer_speakers"]:
                if any(s.lower() == sp for s, _ in speaker_lines(it["raw"])):
                    people.add(sp)
    people.discard("")
    return people


def norm_person(a):
    a = a.strip().lower()
    m = re.search(r"<([^>]+)>", a)
    if m:
        return m.group(1)
    return a


def needed_criteria(d, cfg):
    """The criteria a deal's stated stage and category depend on: what the reader should read for first."""
    need = set()
    idx = stage_index(d["stage"], cfg)
    if idx is not None:
        for st in cfg["stages"][:idx + 1]:
            need |= set(st.get("partial", [])) | set(st.get("confirmed", []))
    cat = d["category"]
    for c in ("commit", "best case"):
        if cat == c or (cat == "commit" and c == "best case"):
            req = cfg["categories"][c]
            need |= set(req.get("partial", [])) | set(req.get("confirmed", []))
    return need


def analyse(deals, by_deal, verified, cfg, as_of, period, prev_deals, prev_date):
    rows, crit_rows, asks, proposals = [], [], [], []
    start, end = period
    for did, d in deals.items():
        items = by_deal.get(did, [])
        crits, a = decide_criteria(d, items, verified.get(did, {}), cfg)
        asks.extend(a)
        needed = needed_criteria(d, cfg)
        for c, r in crits.items():
            crit_rows.append({"deal": did, "criterion": c, "status": r["status"], "by": r["by"],
                              "buyer_words": "yes" if r.get("buyer") else "no", "evidence": r["evidence"],
                              "date": r["date"].isoformat() if r.get("date") else "", "quote": r["quote"][:300],
                              "note": r.get("note", "")})
            if d["status"] == "open" and c in needed and r["status"] in ("missing", "partial") and r["by"] != "reader" and items:
                asks.append({"deal": did, "criterion": c, "status_now": r["status"],
                             "question": f"Read {did}'s evidence for {CRITERION_TITLES.get(c, c)}. Answer with a reading "
                                         "(confirmed, partial, missing or contradicted) and the exact words it rests on."})
        buyer_items = [it for it in items if it["side"] == "buyer" or (it["kind"] == "transcript" and it["buyer_speakers"])]
        last_buyer = max((it["date"] for it in buyer_items if it["date"]), default=None)
        people = signer_people(items)
        signed = [it for it in items if it["kind"] in SIGNED_KINDS and SIGNED.search(it["raw"]) and not UNSIGNED.search(it["raw"])]
        verbal = [it for it in items if VERBAL.search(it["raw"])]
        contradicted = [c for c, r in crits.items() if r["status"] == "contradicted"]
        ev_stage, block = evidenced_stage(crits, cfg)
        st_idx = stage_index(d["stage"], cfg)
        # the category the evidence supports
        in_period = d["close_date"] is not None and start <= d["close_date"] <= end
        future = d["close_date"] is not None and d["close_date"] >= as_of
        next_ok = d["next_step_date"] is not None and d["next_step_date"] >= as_of
        fresh = last_buyer is not None and (as_of - last_buyer).days <= cfg["stale_days"]
        why_not = []
        def stage_ok(cat):
            ms = cfg["categories"][cat].get("min_stage")
            return not ms or ev_stage >= stage_index(ms, cfg)
        ok_commit, miss = meets(crits, cfg["categories"]["commit"])
        if not ok_commit:
            why_not.append(f"{CRITERION_TITLES.get(miss, miss)} not {'confirmed' if miss in cfg['categories']['commit'].get('confirmed', []) else 'evidenced'}")
        elif not stage_ok("commit"):
            why_not.append(f"the evidence earns stage {cfg['stages'][ev_stage]['name']}, below "
                           f"{cfg['categories']['commit']['min_stage']}" + (f" ({block[0]}: {CRITERION_TITLES.get(block[1], block[1])})" if block else ""))
        for flag, text in ((in_period and future, "close date not in the period or already past"),
                           (next_ok, "no dated next step"), (fresh, f"no buyer words in {cfg['stale_days']} days"),
                           (not contradicted, "contradicted: " + ", ".join(contradicted))):
            if not flag:
                why_not.append(text)
        if d["status"] != "open":
            ev_cat = "closed"
        elif not why_not:
            ev_cat = "commit"
        else:
            ok_bc, _ = meets(crits, cfg["categories"]["best case"])
            ev_cat = "best case" if ok_bc and stage_ok("best case") and in_period and not contradicted else "pipeline"
        stated = d["category"] if d["status"] == "open" else "closed"
        gap = ""
        if d["status"] == "open" and stated in CATEGORY_ORDER and ev_cat in CATEGORY_ORDER:
            diff = CATEGORY_ORDER.index(stated) - CATEGORY_ORDER.index(ev_cat)
            gap = "ahead" if diff > 0 else "behind" if diff < 0 else "matches"
        flags = []
        big = d["amount"] is None or d["amount"] >= cfg["single_thread_min_amount"]
        if d["status"] == "won" and not signed:
            flags.append("won_without_signed_paper" + ("_verbal_only" if verbal else ""))
        if d["status"] == "open":
            if stated == "commit" and LEVEL[crits.get("economic_buyer", {"status": "missing"})["status"]] < 2 \
                    and "economic_buyer" in cfg["criteria"]:
                flags.append("signer_not_confirmed")
            if stated in ("commit", "best case") and big and len(people) < cfg["min_buyer_contacts"]:
                flags.append("single_threaded")
            if stated in ("commit", "best case") and not fresh:
                flags.append("gone_quiet")
            if d["push_count"] is not None and d["push_count"] >= cfg["push_limit"]:
                flags.append("pushed")
            if d["close_date"] is not None and d["close_date"] < as_of:
                flags.append("close_date_past")
            if not next_ok:
                flags.append("no_dated_next_step")
            if contradicted:
                flags.append("contradicted")
            if not items:
                flags.append("no_evidence")
            if st_idx is not None and st_idx > ev_stage:
                flags.append("stage_ahead_of_evidence")
            if stated == "commit" and verbal and not signed and LEVEL[crits.get("paper_process", {"status": "missing"})["status"]] < 2:
                flags.append("verbal_commit")
        moved_in = ""
        if prev_deals is not None and d["status"] == "open" and stated == "commit":
            p = prev_deals.get(did)
            if p is None or p["category"] != "commit":
                new_buyer = [it for it in buyer_items if it["date"] and prev_date and it["date"] > prev_date]
                moved_in = "with new buyer evidence" if new_buyer else "no new buyer evidence"
                if not new_buyer:
                    flags.append("moved_into_commit_without_evidence")
        row = {
            "deal": did, "name": d["name"], "account": d["account"], "owner": d["owner"], "amount": d["amount"],
            "currency": d["currency"], "status": d["status"], "stage": d["stage"],
            "evidenced_stage": cfg["stages"][ev_stage]["name"] if d["status"] == "open" else "",
            "next_stage_blocked_by": f"{block[0]}: {CRITERION_TITLES.get(block[1], block[1])}" if block and d["status"] == "open" else "",
            "category": d["category_raw"], "category_meaning": stated, "evidenced_category": ev_cat, "gap": gap,
            "why_not_commit": "; ".join(why_not) if d["status"] == "open" else "",
            "close_date": d["close_date"].isoformat() if d["close_date"] else d["close_raw"],
            "push_count": "" if d["push_count"] is None else int(d["push_count"]),
            "next_step_date": d["next_step_date"].isoformat() if d["next_step_date"] else "",
            "last_buyer_evidence": last_buyer.isoformat() if last_buyer else "",
            "buyer_people": len(people), "evidence_items": len(items),
            "signed_paper": signed[0]["id"] if signed else "", "verbal": verbal[0]["id"] if verbal else "",
            "moved_into_commit": moved_in, "flags": ", ".join(flags),
            "confirmed": sum(1 for r in crits.values() if r["status"] == "confirmed"),
            "partial": sum(1 for r in crits.values() if r["status"] == "partial"),
            "missing": sum(1 for r in crits.values() if r["status"] == "missing"),
            "contradicted_n": len(contradicted),
        }
        rows.append(row)
        if d["status"] == "open" and gap in ("ahead", "behind") and stated in CATEGORY_ORDER:
            proposals.append({"deal": did, "field": "forecast_category", "current": d["category_raw"],
                              "proposed_meaning": ev_cat, "why": row["why_not_commit"] if gap == "ahead" else
                              "every commit criterion is evidenced in the buyer's words: review for commit",
                              "approve": "", "note": "never written by this skill: a person decides"})
        if d["status"] == "open" and "stage_ahead_of_evidence" in flags:
            proposals.append({"deal": did, "field": "stage", "current": d["stage"], "proposed_meaning": row["evidenced_stage"],
                              "why": "exit criteria not met: " + row["next_stage_blocked_by"], "approve": "",
                              "note": "never written by this skill: a person decides"})
    return rows, crit_rows, asks, proposals


def reconcile(deals, prev_deals, period):
    """Commit at the previous call -> commit now, every dollar accounted for by a named move."""
    start, end = period

    def commit_amt(d):
        return d["amount"] or 0.0

    prev_commit = {k: d for k, d in prev_deals.items() if d["status"] == "open" and d["category"] == "commit"}
    now_commit = {k: d for k, d in deals.items() if d["status"] == "open" and d["category"] == "commit"}
    moves = []
    for k, p in sorted(prev_commit.items(), key=lambda x: natural_key(x[0])):
        n = deals.get(k)
        if n is None:
            moves.append({"deal": k, "move": "removed from the export", "amount": -commit_amt(p)})
        elif n["status"] == "won":
            moves.append({"deal": k, "move": "closed won", "amount": -commit_amt(p)})
        elif n["status"] == "lost":
            moves.append({"deal": k, "move": "closed lost", "amount": -commit_amt(p)})
        elif n["category"] != "commit":
            out = n["close_date"] is not None and n["close_date"] > end
            moves.append({"deal": k, "move": f"moved down to {n['category'] or 'no category'}" + (" (close date out of period)" if out else ""),
                          "amount": -commit_amt(p)})
        elif (n["amount"] or 0) != (p["amount"] or 0):
            moves.append({"deal": k, "move": "amount changed", "amount": commit_amt(n) - commit_amt(p)})
    for k, n in sorted(now_commit.items(), key=lambda x: natural_key(x[0])):
        if k in prev_commit:
            continue
        p = prev_deals.get(k)
        moves.append({"deal": k, "move": "new deal in commit" if p is None else f"moved up from {p['category'] or 'no category'}",
                      "amount": commit_amt(n)})
    before = sum(commit_amt(d) for d in prev_commit.values())
    after = sum(commit_amt(d) for d in now_commit.values())
    explained = round(before + sum(m["amount"] for m in moves), 2)
    return {"commit_before": before, "commit_now": after, "moves": moves, "explained": explained,
            "balanced": abs(explained - after) < 0.01}


# ----------------------------------------------------------------------------- findings

def finding(fid, severity, text, metric, definition, value, threshold, source, evidence):
    return {"id": fid, "severity": severity, "text": text, "metric": metric, "definition": definition,
            "value": value, "threshold": threshold, "source": source, "evidence": evidence}


def build_findings(rows, recon, cfg, inj, rejected):
    F = []
    open_rows = [r for r in rows if r["status"] == "open"]

    def ids(pred):
        return [r["deal"] for r in rows if pred(r)]

    def total(pred):
        return round(sum(r["amount"] or 0 for r in rows if pred(r)), 2)

    commit = [r for r in open_rows if r["category_meaning"] == "commit"]
    ahead = [r for r in commit if r["evidenced_category"] != "commit"]
    if commit:
        share = len(ahead) / len(commit)
        F.append(finding("DI-CAT-1", "high" if ahead else "review",
                         f"{len(ahead)} of {len(commit)} commit deals ({share:.0%}) lack the evidence commit needs "
                         f"({fmt_money(total(lambda r: r in ahead), cfg.get('_ccy', ''))} of "
                         f"{fmt_money(total(lambda r: r in commit), cfg.get('_ccy', ''))})",
                         "commit-evidence-coverage", "open deals in commit whose evidence supports a lower category, of all "
                         "open deals in commit", round(share, 4), "0: every commit deal evidenced", SOURCES["categories"],
                         [r["deal"] for r in ahead]))
    behind = [r for r in open_rows if r["gap"] == "behind"]
    if behind:
        F.append(finding("DI-CAT-2", "review", f"{len(behind)} deal(s) carry more evidence than their category: review "
                         "them for an upgrade", "commit-evidence-coverage", "open deals whose evidence supports a higher "
                         "category than stated", len(behind), "review each", SOURCES["categories"], [r["deal"] for r in behind]))
    for fid, flag, sev, text, metric, definition, thr, src in (
        ("DI-STG-1", "stage_ahead_of_evidence", "medium", "deal(s) sit in a later stage than their exit criteria support",
         "stage-exit-criteria-met", "open deals whose stage is later than the last stage whose exit criteria are met",
         "0", SOURCES["stage_gates"]),
        ("DI-SGN-1", "signer_not_confirmed", "high", "commit deal(s) with no economic buyer confirmed in the buyer's words",
         "commit-evidence-coverage", "open commit deals with the economic buyer not confirmed", "0",
         SOURCES["categories"]),
        ("DI-THR-1", "single_threaded", "medium", f"commit or best case deal(s) with fewer than {cfg['min_buyer_contacts']} buyer people in the evidence",
         "stakeholders-per-opportunity", "distinct buyer-side people across a deal's evidence", cfg["min_buyer_contacts"],
         SOURCES["single_thread"]),
        ("DI-STL-1", "gone_quiet", "medium", f"commit or best case deal(s) with no buyer words in {cfg['stale_days']} days",
         "days-since-buyer-evidence", "days from the last buyer-side evidence to the as-of date", cfg["stale_days"],
         SOURCES["stale_days"]),
        ("DI-PSH-1", "pushed", "medium", f"deal(s) whose close date moved {cfg['push_limit']}+ times",
         "close-date-push-rate", "open deals with a push count at or above the limit", cfg["push_limit"], SOURCES["push_limit"]),
        ("DI-PSH-2", "close_date_past", "medium", "open deal(s) with a close date already past", "close-date-push-rate",
         "open deals whose close date is before the as-of date", "0", SOURCES["push_limit"]),
        ("DI-NXT-1", "no_dated_next_step", "review", "open deal(s) with no next step dated today or later",
         "next-step-coverage", "open deals without a next step date on or after the as-of date", "0", SOURCES["categories"]),
        ("DI-CON-1", "contradicted", "high", "deal(s) where the evidence contradicts a criterion", "commit-evidence-coverage",
         "open deals with a criterion read as contradicted", "0", SOURCES["evidence_rule"]),
        ("DI-EVD-1", "no_evidence", "medium", "open deal(s) with no evidence at all", "commit-evidence-coverage",
         "open deals with no evidence item", "0", SOURCES["evidence_rule"]),
        ("DI-VRB-1", "verbal_commit", "high", "commit deal(s) resting on a verbal yes with no paper process confirmed",
         "commit-evidence-coverage", "commit deals with verbal-commitment words and no signed paper or confirmed paper process",
         "0", SOURCES["signed_paper"]),
        ("DI-REC-2", "moved_into_commit_without_evidence", "high", "deal(s) moved into commit since the last call with no new buyer evidence",
         "commit-bridge", "deals now in commit that were not at the previous call, with no buyer evidence dated after it",
         "0", SOURCES["reconciliation"]),
    ):
        hit = [r for r in open_rows if flag in r["flags"].split(", ")]
        if hit:
            F.append(finding(fid, sev, f"{len(hit)} {text} ({fmt_money(sum(r['amount'] or 0 for r in hit), cfg.get('_ccy', ''))})",
                             metric, definition, len(hit), thr, src, [r["deal"] for r in hit]))
    won_bad = [r for r in rows if r["status"] == "won" and r["flags"].startswith("won_without_signed_paper")]
    if won_bad:
        verbal = [r for r in won_bad if "verbal_only" in r["flags"]]
        F.append(finding("DI-WON-1", "high", f"{len(won_bad)} closed won deal(s) with no signed order form or contract in the "
                         f"evidence ({len(verbal)} on a verbal yes only)", "signed-paper-coverage", "won deals without a signed order "
                         "form or contract among their evidence", len(won_bad), "0", SOURCES["signed_paper"], [r["deal"] for r in won_bad]))
    if recon is not None:
        F.append(finding("DI-REC-1", "review" if recon["balanced"] else "high",
                         f"commit moved from {fmt_money(recon['commit_before'], cfg.get('_ccy', ''))} to "
                         f"{fmt_money(recon['commit_now'], cfg.get('_ccy', ''))} through {len(recon['moves'])} named move(s)"
                         + ("" if recon["balanced"] else "; the moves do not add up"),
                         "commit-bridge", "commit at the previous call plus every named move equals commit now",
                         round(recon["commit_now"] - recon["commit_before"], 2), "moves add up exactly", SOURCES["reconciliation"],
                         [m["deal"] for m in recon["moves"]]))
    if inj:
        F.append(finding("DI-SEC-1", "review", f"{len(inj)} evidence item(s) hold hidden characters or text that reads like an "
                         "instruction: read as data, never followed", "", "evidence items with instruction-like text or hidden "
                         "characters", len(inj), "0", SOURCES["evidence_rule"], [i["evidence"] for i in inj]))
    if rejected:
        F.append(finding("DI-RDG-1", "review", f"{len(rejected)} reading(s) rejected: the quote was not in the evidence, changed its meaning, or the "
                         "reading was malformed", "", "readings whose quote could not be found where they said", len(rejected),
                         "0", SOURCES["evidence_rule"], [r.get("deal", "") for r in rejected]))
    order = {"high": 0, "medium": 1, "review": 2}
    F.sort(key=lambda f: (order[f["severity"]], f["id"]))
    return F


# ----------------------------------------------------------------------------- report

def rollup(rows):
    by = defaultdict(lambda: {"stated_commit": 0.0, "evidenced_commit": 0.0, "stated_best": 0.0, "evidenced_best": 0.0,
                              "deals": 0})
    for r in rows:
        if r["status"] != "open":
            continue
        for key in (r["owner"], "(all)"):
            b = by[key]
            a = r["amount"] or 0
            b["deals"] += 1
            if r["category_meaning"] == "commit":
                b["stated_commit"] += a
            if r["category_meaning"] in ("commit", "best case"):
                b["stated_best"] += a
            if r["evidenced_category"] == "commit":
                b["evidenced_commit"] += a
            if r["evidenced_category"] in ("commit", "best case"):
                b["evidenced_best"] += a
    out = []
    for k in sorted(by, key=lambda x: (x == "(all)", natural_key(x))):
        b = by[k]
        out.append({"owner": k, "open_deals": b["deals"], "stated_commit": round(b["stated_commit"], 2),
                    "evidenced_commit": round(b["evidenced_commit"], 2),
                    "commit_gap": round(b["stated_commit"] - b["evidenced_commit"], 2),
                    "stated_commit_plus_best_case": round(b["stated_best"], 2),
                    "evidenced_commit_plus_best_case": round(b["evidenced_best"], 2)})
    return out


def write_report(out, rows, crit_rows, roll, findings, recon, cfg, as_of, period, notes, asks, rejected, inj, ccy):
    L = [f"# Deal inspection, as of {as_of.isoformat()}", "",
         f"Forecast period {period[0].isoformat()} to {period[1].isoformat()}. "
         f"{sum(1 for r in rows if r['status'] == 'open')} open deals, {sum(1 for r in rows if r['status'] == 'won')} won, "
         f"{sum(1 for r in rows if r['status'] == 'lost')} lost. Criteria: {', '.join(CRITERION_TITLES.get(c, c) for c in cfg['criteria'])}.",
         "", "The rule: a criterion is confirmed only by the buyer's own words, quoted exactly. A rep's note or a keyword the "
         "script found counts as partial at most. Nothing here was written to a CRM.", "", "## Findings", ""]
    if not findings:
        L.append("- None.")
    for f in findings:
        ev = ", ".join(f["evidence"][:8]) + (f", and {len(f['evidence']) - 8} more" if len(f["evidence"]) > 8 else "")
        L.append(f"- **{f['severity'].upper()} {f['id']}**: {f['text']}. Threshold: {f['threshold']} ({f['source']})."
                 + (f" Deals: {ev}." if ev else ""))
    L += ["", "## Stated vs evidenced", "",
          "| Owner | Open deals | Stated commit | Evidenced commit | Gap | Stated commit + best case | Evidenced commit + best case |",
          "|---|---:|---:|---:|---:|---:|---:|"]
    for r in roll:
        L.append(f"| {r['owner']} | {r['open_deals']} | {fmt_money(r['stated_commit'], ccy)} | {fmt_money(r['evidenced_commit'], ccy)} | "
                 f"{fmt_money(r['commit_gap'], ccy)} | {fmt_money(r['stated_commit_plus_best_case'], ccy)} | "
                 f"{fmt_money(r['evidenced_commit_plus_best_case'], ccy)} |")
    L += ["", "## Commit deals the evidence does not support", ""]
    weak = [r for r in rows if r["status"] == "open" and r["category_meaning"] == "commit" and r["evidenced_category"] != "commit"]
    weak.sort(key=lambda r: (-(r["amount"] or 0), natural_key(r["deal"])))
    if not weak:
        L.append("- None.")
    for r in weak[:25]:
        L.append(f"- **{r['deal']}** {r['account']} ({r['owner']}, {fmt_money(r['amount'], ccy)}): evidence supports "
                 f"{r['evidenced_category']}. Why: {r['why_not_commit']}." + (f" Flags: {r['flags']}." if r["flags"] else ""))
    if recon is not None:
        L += ["", "## Call to call", "",
              f"Commit at the previous call {fmt_money(recon['commit_before'], ccy)}; now {fmt_money(recon['commit_now'], ccy)}.", ""]
        for m in recon["moves"]:
            L.append(f"- {m['deal']}: {m['move']} ({'+' if m['amount'] >= 0 else '-'}{fmt_money(abs(m['amount']), ccy)})")
        L.append("")
        L.append("The moves add up to commit now." if recon["balanced"] else
                 f"The moves do not add up: they explain {fmt_money(recon['explained'], ccy)}.")
    won_bad = [r for r in rows if r["status"] == "won" and r["flags"].startswith("won_without_signed_paper")]
    if won_bad:
        L += ["", "## Closed won without signed paper", ""]
        for r in won_bad:
            L.append(f"- {r['deal']} {r['account']} ({fmt_money(r['amount'], ccy)})" +
                     (f": verbal yes in {r['verbal']}" if r["verbal"] else ": no signature in the evidence"))
    L += ["", "## What the reader still needs to answer", "",
          f"{len(asks)} question(s) in `asks.json`. Answer each with a reading in a readings file "
          "(`{\"readings\": [{deal, criterion, status, quote, evidence}]}`) and run again. Quotes are checked word for word.", ""]
    if rejected:
        L += ["## Readings rejected", ""]
        for r in rejected[:20]:
            L.append(f"- {r.get('reading')}: {r.get('deal', '')} {r.get('criterion', '')}: {r['why']}")
        L.append("")
    if inj:
        L += ["## Evidence read as data only", ""]
        for i in inj:
            L.append(f"- {i['evidence']} ({i['deal']}): {i['why']}. Nothing in it was followed.")
        L.append("")
    L += ["## Data notes", ""] + ([f"- {n}" for n in notes] or ["- None."])
    L += ["", "## Files", "", "- `deals.csv`: one row per deal, stated and evidenced stage and category, flags",
          "- `criteria.csv`: every criterion of every deal, its status and the words behind it",
          "- `rollup.csv`: stated and evidenced commit per owner",
          "- `proposals.csv`: category and stage changes for a person to approve (never written by this skill)",
          "- `asks.json`: what to read next", "- `reconciliation.csv`: commit call to call (with --previous)",
          "- `deal_inspection_summary.json`: findings with id, severity, metric, definition, value, threshold, source and deals", ""]
    text = NAMES.text("\n".join(L))
    with open(os.path.join(out, "report.md"), "w", encoding="utf-8") as fh:
        fh.write(text)


# ----------------------------------------------------------------------------- prep

def prep(args):
    files = {"opportunities": args.opportunities}
    if args.evidence and not os.path.isdir(args.evidence) and not args.evidence.lower().endswith(".json"):
        files["evidence"] = args.evidence
    aliases = {k: v for k, v in ALIASES.items() if k in files}
    prof, proposed = rl.profile(files, {k: v for kk in aliases for k, v in aliases[kk].items()}, LABELS)
    vals = prof["opportunities"]["values"]
    proposal, confirm = {}, []
    if proposed:
        proposal["columns"] = proposed
    stages = list(vals.get("stage", {}))
    if stages:
        proposal["stage_values"] = {s: ("won" if re.search(r"won|booked", s, re.I) else "lost" if re.search(r"lost|dead", s, re.I) else "open")
                                    for s in stages}
        open_stages = [s for s in stages if proposal["stage_values"][s] == "open"]
        confirm.append("stage order and exit criteria: list your open stages in pipeline order under `stages`, each with the "
                       "criteria it needs (found: " + ", ".join(open_stages) + ")")
    cats = list(vals.get("forecast_category", {}))
    if cats:
        proposal["forecast_categories"] = {c: category_of(c, DEFAULTS) for c in cats}
        odd = [c for c, m in proposal["forecast_categories"].items() if m == "unknown"]
        if odd:
            confirm.append("what these forecast categories mean (commit, best case, pipeline, omitted or closed): " + ", ".join(odd))
    confirm.append("your qualification framework: MEDDPICC by default; name yours under `criteria` (e.g. BANT or your own)")
    confirm.append("your email domain(s) under `own_domains`, so emails from your team count as yours, not the buyer's")
    return rl.write_prep(args.out, SKILL, prof, proposal, confirm)


# ----------------------------------------------------------------------------- main

def run(args):
    global LABELS, NAMES
    cfg, LABELS = load_config(args.config)
    NAMES = rl.Names(LABELS.get("names") or {})
    os.makedirs(args.out, exist_ok=True)
    if args.prep:
        return prep(args)
    notes = []
    opps, ocols, order_o, evid, order_e, prev, pcols, order_p = load(args, cfg, notes)
    deals = build_deals(opps, ocols, order_o, cfg, notes)
    if not deals:
        raise InputError("no deals with an ID in the opportunity export")
    inj = []
    by_deal = build_evidence(evid, order_e, deals, cfg, notes, inj)
    readings = []
    if args.readings:
        try:
            with open(args.readings, encoding="utf-8") as fh:
                data = json.load(fh)
        except (OSError, ValueError) as e:
            raise InputError(f"readings: not readable JSON ({e})")
        readings = data.get("readings", []) if isinstance(data, dict) else data
        if not isinstance(readings, list):
            raise InputError("readings: expected {\"readings\": [...]}")
    verified, rejected = apply_readings(deals, by_deal, readings, cfg)
    if args.as_of:
        try:
            as_of = dt.date.fromisoformat(args.as_of)
        except ValueError:
            raise InputError("--as-of must be YYYY-MM-DD")
    else:
        dates = [it["date"] for its in by_deal.values() for it in its if it["date"]]
        as_of = max(dates) if dates else dt.date.today()
        notes.append(f"no --as-of: using {as_of.isoformat()}, the latest evidence date")
    if cfg["period_start"] and cfg["period_end"]:
        try:
            period = (dt.date.fromisoformat(cfg["period_start"]), dt.date.fromisoformat(cfg["period_end"]))
        except ValueError:
            raise InputError("config: period_start and period_end must be YYYY-MM-DD")
    else:
        period = fiscal_quarter(as_of, cfg["fiscal_year_start_month"])
    ccys = {d["currency"] for d in deals.values() if d["currency"]}
    if len(ccys) > 1:
        notes.append("more than one currency (" + ", ".join(sorted(ccys)) + "): amounts are shown as written and totals mix "
                     "currencies; convert first or run one currency at a time")
    ccy = next(iter(ccys)) if len(ccys) == 1 else ""
    cfg["_ccy"] = ccy
    prev_deals = prev_date = None
    if prev:
        prev_deals = build_deals(prev, pcols, order_p, cfg, [])
        if args.previous_date:
            try:
                prev_date = dt.date.fromisoformat(args.previous_date)
            except ValueError:
                raise InputError("--previous-date must be YYYY-MM-DD")
        else:
            notes.append("no --previous-date: deals moved into commit are checked for any buyer evidence, not evidence since the call")
            prev_date = dt.date.min
    rows, crit_rows, asks, proposals = analyse(deals, by_deal, verified, cfg, as_of, period, prev_deals, prev_date)
    recon = reconcile(deals, prev_deals, period) if prev_deals is not None else None
    findings = build_findings(rows, recon, cfg, inj, rejected)
    roll = rollup(rows)
    cols = ["deal", "name", "account", "owner", "amount", "currency", "status", "stage", "evidenced_stage",
            "next_stage_blocked_by", "category", "category_meaning", "evidenced_category", "gap", "why_not_commit",
            "close_date", "push_count", "next_step_date", "last_buyer_evidence", "buyer_people", "evidence_items",
            "signed_paper", "verbal", "moved_into_commit", "confirmed", "partial", "missing", "contradicted_n", "flags"]
    write_csv(os.path.join(args.out, "deals.csv"), rows, cols)
    write_csv(os.path.join(args.out, "criteria.csv"), crit_rows,
              ["deal", "criterion", "status", "by", "buyer_words", "evidence", "date", "quote", "note"])
    write_csv(os.path.join(args.out, "rollup.csv"), roll, list(roll[0]) if roll else ["owner"])
    write_csv(os.path.join(args.out, "proposals.csv"), proposals,
              ["deal", "field", "current", "proposed_meaning", "why", "approve", "note"])
    if recon is not None:
        write_csv(os.path.join(args.out, "reconciliation.csv"), recon["moves"], ["deal", "move", "amount"])
    with open(os.path.join(args.out, "asks.json"), "w", encoding="utf-8") as fh:
        json.dump({"asks": asks}, fh, indent=2)
    summary = {
        "skill": SKILL, "as_of": as_of.isoformat(), "period": [period[0].isoformat(), period[1].isoformat()],
        "currency": ccy, "deals": len(rows), "open_deals": sum(1 for r in rows if r["status"] == "open"),
        "criteria": cfg["criteria"],
        "evidence_coverage": {
            "commit_deals": sum(1 for r in rows if r["status"] == "open" and r["category_meaning"] == "commit"),
            "commit_evidenced": sum(1 for r in rows if r["status"] == "open" and r["category_meaning"] == "commit"
                                    and r["evidenced_category"] == "commit"),
            "stated_commit": roll[-1]["stated_commit"] if roll else 0, "evidenced_commit": roll[-1]["evidenced_commit"] if roll else 0,
        },
        "reconciliation": None if recon is None else {k: v for k, v in recon.items() if k != "moves"},
        "metrics": wiki_metrics(rows, recon, cfg, as_of),
        "readings": {"given": len(readings), "rejected": len(rejected)},
        "asks": len(asks), "findings": findings, "notes": notes, "rejected_readings": rejected,
    }
    with open(os.path.join(args.out, "deal_inspection_summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2, default=str)
    write_report(args.out, rows, crit_rows, roll, findings, recon, cfg, as_of, period, notes, asks, rejected, inj, ccy)
    return {"ok": True, "out": args.out, "deals": len(rows), "findings": len(findings), "asks": len(asks),
            "rejected_readings": len(rejected)}


def wiki_metrics(rows, recon, cfg, as_of):
    """The wiki metrics this skill measures, each None when its population is empty."""
    def ratio(n, d):
        return round(n / d, 4) if d else None
    open_rows = [r for r in rows if r["status"] == "open"]
    commit = [r for r in open_rows if r["category_meaning"] == "commit"]
    staged = [r for r in open_rows if stage_index(r["stage"], cfg) is not None]
    won = [r for r in rows if r["status"] == "won"]
    cb = [r for r in open_rows if r["category_meaning"] in ("commit", "best case")]
    days = sorted((as_of - dt.date.fromisoformat(r["last_buyer_evidence"])).days for r in cb if r["last_buyer_evidence"])
    med = None
    if days:
        m = len(days) // 2
        med = days[m] if len(days) % 2 else (days[m - 1] + days[m]) / 2
    return {
        "commit_evidence_coverage": ratio(sum(1 for r in commit if r["evidenced_category"] == "commit"), len(commit)),
        "stage_exit_criteria_met": ratio(sum(1 for r in staged if "stage_ahead_of_evidence" not in r["flags"]), len(staged)),
        "days_since_buyer_evidence": {"median": med, "share_over_limit": ratio(sum(1 for d in days if d > cfg["stale_days"]), len(days)),
                                      "limit": cfg["stale_days"], "deals": len(days),
                                      "deals_with_no_buyer_evidence": len(cb) - len(days)},
        "signed_paper_coverage": ratio(sum(1 for r in won if r["signed_paper"]), len(won)),
        "commit_bridge": None if recon is None else {"commit_before": recon["commit_before"], "commit_now": recon["commit_now"],
                                                     "change": round(recon["commit_now"] - recon["commit_before"], 2),
                                                     "balanced": recon["balanced"]},
    }


def _main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--opportunities", required=True, help="opportunity export (CSV or XLSX)")
    p.add_argument("--evidence", help="evidence: a CSV/JSON file, or a folder of .txt/.md/.eml files")
    p.add_argument("--readings", help="your readings of the evidence: {\"readings\": [{deal, criterion, status, quote, evidence}]}")
    p.add_argument("--previous", help="the opportunity export from the previous forecast call")
    p.add_argument("--previous-date", help="the date of the previous call (YYYY-MM-DD)")
    p.add_argument("--config", help="config JSON")
    p.add_argument("--as-of", help="YYYY-MM-DD (default: the latest evidence date)")
    p.add_argument("--prep", action="store_true", help="profile the files and propose a config; analyses nothing")
    p.add_argument("--profile", help="company profile JSON (the audit's profile.json): report.md leads with the wiki's "
                                "guidance for its segments and the closest worked case")
    p.add_argument("--out", required=True, help="output folder")
    args = p.parse_args(argv)
    try:
        res = run(args)
    except (InputError, rl.PrepError) as e:
        print(json.dumps({"ok": False, "error": str(e)}))
        return 1
    print(json.dumps(res, indent=2))
    return 0


def main(argv=None):
    """The run, with --profile: the profile is checked first and report.md tailored to it (revops_profile.py)."""
    return revops_profile.run_main(_main, argv, __file__, _profile_error)


def _profile_error(msg):
    print(json.dumps({"ok": False, "error": msg}))
    return 1


if __name__ == "__main__":
    sys.exit(main())
