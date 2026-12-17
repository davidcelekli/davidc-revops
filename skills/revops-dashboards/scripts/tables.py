#!/usr/bin/env python3
"""Read CSV and XLSX files and parse numbers and dates, with the same rules as the pack's other skills.

- Encoding: UTF-8 (with or without BOM), else Windows-1252.
- Numbers: currency symbols (prefixed dollars such as A$, C$, US$ too) and ISO codes, one %, a K/M/B
  suffix, accounting brackets and ',' thousands. Anything else ("1.234,50", "1.5 mil", "Feb 12") is a parse failure, never a guess.
- Dates: ISO (with or without time), US, day-first and text dates. Day/month order is decided once
  per column from all its values.
"""

import csv
import datetime as dt
import os
import re

import date_order as dates_rule


class InputError(Exception):
    """Bad input: reported as a JSON error with exit code 1."""


def norm(h):
    return re.sub(r"[^a-z0-9]+", "_", (h or "").strip().lower()).strip("_")


def _cell(v):
    if v is None:
        return ""
    if isinstance(v, dt.datetime):
        return v.date().isoformat() if (v.hour, v.minute, v.second) == (0, 0, 0) else v.isoformat()
    if isinstance(v, dt.date):
        return v.isoformat()
    if isinstance(v, float) and v.is_integer() and abs(v) < 1e15:
        return str(int(v))
    return str(v).strip()


def read_table(path):
    """{'columns': [header as written], 'rows': [{header: text}], 'encoding': ...}."""
    if not os.path.isfile(path):
        raise InputError(f"file not found: {os.path.basename(path)}")
    encoding = "utf-8"
    try:
        if path.lower().endswith((".xlsx", ".xlsm")):
            try:
                import openpyxl
            except ImportError:
                raise InputError(f"{os.path.basename(path)}: reading .xlsx needs openpyxl (pip install openpyxl), or save it as CSV")
            wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
            raw = [list(r) for r in wb.worksheets[0].iter_rows(values_only=True)] if wb.worksheets else []
            wb.close()
            if any(v is None for r in raw[1:] for v in r):
                # a blank may be a formula Excel never calculated: openpyxl can only read saved results
                wf = openpyxl.load_workbook(path, read_only=True, data_only=False)
                forms = [list(r) for r in wf.worksheets[0].iter_rows(values_only=True)]
                wf.close()
                for r_val, r_form in zip(raw[1:], forms[1:]):
                    for v, f in zip(r_val, r_form):
                        if v is None and isinstance(f, str) and f.startswith("="):
                            raise InputError(f"{os.path.basename(path)} has formulas with no saved result; "
                                             "open and save it in Excel first, or export it as CSV")
            head = [_cell(h) for h in (raw[0] if raw else [])]
            body = [[_cell(v) for v in r] for r in raw[1:]]
        else:
            with open(path, "rb") as fh:
                head4 = fh.read(4)
            if head4[:2] in (b"\xff\xfe", b"\xfe\xff"):
                raise InputError(f"{os.path.basename(path)} is UTF-16 text; save it as UTF-8 CSV")
            for enc in ("utf-8-sig", "cp1252"):
                try:
                    with open(path, newline="", encoding=enc) as fh:
                        raw = list(csv.reader(fh))
                    encoding = "utf-8" if enc == "utf-8-sig" else enc
                    break
                except UnicodeDecodeError:
                    if enc == "cp1252":
                        raise InputError(f"{os.path.basename(path)}: not UTF-8 or Windows-1252 text; save it as UTF-8 CSV")
            head = [h.strip() for h in (raw[0] if raw else [])]
            body = [[v.strip() for v in r] for r in raw[1:]]
    except OSError as e:
        raise InputError(f"could not read {os.path.basename(path)}: {e.strerror or e}")
    except csv.Error as e:
        raise InputError(f"{os.path.basename(path)} is not a readable CSV: {e}")
    if not head:
        raise InputError(f"{os.path.basename(path)} is empty: no header row")
    keep = [i for i, h in enumerate(head) if h != ""]
    columns = [head[i] for i in keep]
    if len(set(columns)) != len(columns):
        dupes = sorted({c for c in columns if columns.count(c) > 1})
        raise InputError(f"{os.path.basename(path)} has duplicate column names: {', '.join(dupes)}")
    rows = []
    for r in body:
        if not any(v != "" for v in r):
            continue
        rows.append({head[i]: (r[i] if i < len(r) else "") for i in keep})
    return {"columns": columns, "rows": rows, "encoding": encoding}


def find_column(columns, name):
    """The column matching name exactly, else after normalising case and punctuation, else None."""
    if name in columns:
        return name
    want = norm(name)
    hits = [c for c in columns if norm(c) == want]
    if len(hits) == 1:
        return hits[0]
    base = [c for c in columns if norm(re.sub(r"\(.*?\)", "", c)) == want]
    return base[0] if len(base) == 1 else None


CODES = "usd|eur|gbp|cad|aud|chf|nzd|sek|nok|dkk|jpy"  # the ISO codes the data-audit skill strips
# A$, C$, US$ ...: the prefixed dollar signs the renewals skill reads; any other letters before $ are unreadable
NUMBER = re.compile(
    r"(?P<s1>[-+])?\s*(?P<c1>(?i:AU|CA|US|NZ|HK|SG|MX|A|C|S|R)?\$|[€£¥])?\s*(?P<s2>[-+])?"
    r"(?P<n>\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?|\.\d+)"
    r"(?:\s*(?P<k>[kmbKMB]))?\s*(?P<c2>[$€£¥])?\s*(?P<pct>%)?")
MULT = {"k": 1e3, "m": 1e6, "b": 1e9}


def to_num(v):
    """A number from text, or None. Accepted: currency symbols (and A$, AU$, C$, CA$, US$, NZ$, HK$, S$, SG$,
    MX$, R$) and ISO codes, one %, a K/M/B suffix (as the territories skill reads them), ',' thousands, '.'
    decimals and accounting brackets. Anything else ("ZZ$5", "1.5 mil", "ABC123", "Feb 12", "10 pts",
    "1.234,50") is unreadable: never stripped and guessed."""
    if v is None:
        return None
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return float(v)
    s = str(v).strip()
    if not s:
        return None
    neg = s.startswith("(") and s.endswith(")")
    if neg:
        s = s[1:-1].strip()
    s = re.sub(r"(?i)^(?:%s)\s*|\s*(?:%s)$" % (CODES, CODES), "", s, count=1)
    m = NUMBER.fullmatch(s)
    if not m or (m.group("s1") and m.group("s2")) or (m.group("c1") and m.group("c2")) or (m.group("k") and m.group("pct")):
        return None
    x = float(m.group("n").replace(",", "")) * MULT.get((m.group("k") or "").lower(), 1)
    if "-" in (m.group("s1"), m.group("s2")):
        x = -x
    return -x if neg else x


def mostly_numeric(values):
    """True when more than half of the non-blank values read as numbers; otherwise the column is a category."""
    vals = [v for v in values if v not in ("", None)]
    return bool(vals) and sum(to_num(v) is not None for v in vals) * 2 > len(vals)


TEXT_FORMATS = ("%b %d, %Y", "%B %d, %Y", "%d %b %Y", "%d %B %Y", "%b %d %Y", "%d-%b-%Y", "%d-%b-%y", "%Y/%m/%d")


DATE_ORDER = "auto"         # the spec's date_order: "dmy" or "mdy" settles every file
OTHER_FILES = None          # what the dashboard's data files agree on (date_order.agreed), for a file that can't tell


def day_first(values):
    """Day first (True), month first (False) or can't be decided (None) for a column of numeric dates, by the pack's one
    rule (date_order.py). With no evidence here or in the dashboard's other files, month first."""
    c = read_dates(values)[1]
    return None if c["withhold"] else c["order"] == "dmy"


DATE_WORDS = (   # date_order's notes name the setting, for whoever runs this; a report's reader gets the question instead
    (r'Set "\w+" in the config to "dmy" \(day first\) or "mdy" \(month first\), or export', "Say which comes first, the day or the month, or export"),
    (r'If that is wrong, set "\w+" in the config\.', "If that is wrong, say which comes first, the day or the month."),
    (r"\(as set in the config\)", "(the order you gave)"),
    (r'The columns may be written in different orders: "\w+": "auto" reads each its own way\.',
     "The columns may be written in different orders: if so, ask for each to be read its own way."))


def plain_dates(text):
    for pattern, words in DATE_WORDS:
        text = re.sub(pattern, words, text)
    return text


def read_dates(values, name="dates", col="date"):
    """(a date or None for each value, the date_order check of the column); the check's "note" says what was assumed or
    left unread. When nothing settles the order, a date with two readings is None."""
    rows = [{col: v} for v in values]
    c = dates_rule.check(rows, (col,), name, DATE_ORDER, others=OTHER_FILES)
    if not c["withhold"]:
        dates_rule.settle(rows, c)
    order = None if c["withhold"] and c["basis"] == "undecided" else c["order"] == "dmy"
    return [to_date(r[col], order) for r in rows], c


def to_date(v, day_first=False):
    """day_first None: undecided, so only a date with one possible reading is read."""
    if v is None:
        return None
    if isinstance(v, dt.datetime):
        return v.date()
    if isinstance(v, dt.date):
        return v
    s = str(v).strip()
    if not s:
        return None
    if re.match(r"^\d{4}-\d{2}-\d{2}", s):
        try:
            return dt.date.fromisoformat(s[:10])
        except ValueError:
            return None
    if dates_rule.NUMERIC.match(s):
        return dates_rule.reading(s, None if day_first is None else "dmy" if day_first else "mdy")
    for f in TEXT_FORMATS:
        try:
            return dt.datetime.strptime(s, f).date()
        except ValueError:
            continue
    return None
