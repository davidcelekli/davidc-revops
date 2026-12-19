#!/usr/bin/env python3
"""Check the numbers in a QBR, board pack, forecast email or deck against the data they came from.

You (the agent) read the document and write claims.json: each number, the sentence it sits in (copied
exactly), and how to recompute it from a file or a sibling skill's output. This script recomputes each one
and gives it TRUE, PARTIAL, FALSE or UNVERIFIED, with the recomputed value, the difference and what would
settle it. It also checks that totals foot, that one metric isn't stated with two values (aliases such as
"NRR" and "net revenue retention" count as one), that every quote is in the document, and that a number is
on its metric's agreed window: a quarter's NRR, or one whose window no source states, is never TRUE. Read-only: it reads files and writes an output folder. Standard library only.

    python3 check_claims.py --doc qbr.md --claims claims.json --data data/ --out claim-check/
                            [--definitions definitions.json]
    python3 check_claims.py --prep --data data/ --out prep/
"""

import argparse
import csv
import datetime as dt
import json
import math
import os
import re
import sys
from decimal import Decimal, ROUND_HALF_UP, InvalidOperation

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import revops_labels as rl  # noqa: E402  (shared with the other RevOps skills; keep the copies identical)

VERDICTS = ("TRUE", "PARTIAL", "FALSE", "UNVERIFIED")
# build_pack.py's section titles and keys: one config file serves both scripts, each uses what applies to it
SECTION_TITLES = {"summary": "Executive summary", "headline": "Headline numbers vs target",
                  "bookings_pipeline": "Bookings and pipeline", "forecast": "Forecast range",
                  "retention": "Retention and renewals", "risks": "Risks", "asks": "Asks and decisions",
                  "appendix": "Where each number comes from"}
STANDARD_NAMES = VERDICTS + tuple(SECTION_TITLES.values())
BUILDER_KEYS = ("currency_symbol", "summary_word_limit")
DEFAULTS = {"percent_tolerance_pt": 0.5, "fiscal_year_start_month": 1, "small_sample_n": 30}
AGGS = ("sum", "count", "mean", "min", "max", "value", "ratio", "change_pct", "difference")
EPS = Decimal("0.0000001")


class InputError(ValueError):
    """Bad input the user must fix: reported as a JSON error, exit 1."""


# ---------- numbers as written ----------

MULT = {"k": 3, "K": 3, "thousand": 3, "m": 6, "M": 6, "mm": 6, "MM": 6, "million": 6,
        "bn": 9, "B": 9, "billion": 9}
# A$, C$, US$ ...: the prefixed dollar signs the renewals skill reads. Other one or two letters glued to $ (ZZ$5)
# are unreadable; a longer run (USD$5) is left as it was.
DOLLAR_PREFIXES = ("AU", "CA", "US", "NZ", "HK", "SG", "MX", "A", "C", "S", "R")
_PREFIX = "(?i:" + "|".join(DOLLAR_PREFIXES) + ")"
PREFIXED_DOLLAR_RE = re.compile(r"(?<![A-Za-z])" + _PREFIX + r"\$")
OTHER_DOLLAR_RE = re.compile(r"(?<![\w$])([A-Za-z]+)\$[-\u2212]?\d[\d,]*(?:\.\d+)?(?:[kKmMB](?![\w]))?")
NUM_RE = re.compile(
    r"(?<![\w.,])(?:(?<![^\s(\[|])(?P<sign>[-\u2212+]))?(?:(?P<cur>" + _PREFIX + r"?\$|[€£])(?P<sign2>[-\u2212])?)?"
    r"(?P<num>\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)(?![\d,]*\d)"
    r"(?:\s?(?P<suf>%|pts?(?![\w])|pp(?![\w])|x(?![\w])|mm(?![\w])|MM(?![\w])|bn(?![\w])|million(?![\w])"
    r"|billion(?![\w])|thousand(?![\w])|[kKmMB](?![\w])))?")
# dates and period labels are not amounts; masked before numbers are read. A bare year counts as a period
# label only next to a period word ("in 2026", "Total 2026 to date", "| 2026 |"); "2040 new customers" is a number.
NOT_AMOUNT_RE = re.compile(
    r"\b(?:19|20)\d\d-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12]\d|3[01])\b|\b(?:19|20)\d\d-Q[1-4]\b|\bQ[1-4](?:[ -]?(?:FY ?\d{2}(?:\d{2})?|(?:19|20)\d{2}))?\b(?![.,]\d|%)"
    r"|\bFY ?\d{2}(?:\d{2})?(?:[ -]?Q[1-4])?\b|\b(?:19|20)\d\d-(?:0[1-9]|1[0-2])\b(?!-\d)|\bH[12]\b"
    r"|(?<![\d.,])\b(?:90|95|99)%(?=\s?CI\s+[-+$€£]?\d)")
YEAR_RE = re.compile(r"(?<![$€£\d.,\w])(?:19|20)\d{2}(?![.,]?\d|\w|\s?(?:%|[kKmMB]|bn|million|billion|x)\b)")
YEAR_BEFORE = re.compile(
    r"(?:\b(?:in|since|during|until|through|year|calendar|fiscal|"
    r"jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|june?|july?|aug(?:ust)?|sept?(?:ember)?|"
    r"oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)[ ,:]*|\|\s*)$", re.I)
YEAR_AFTER = re.compile(r"^(?:\s*(?:to date|ytd|full year)\b|\s*\|)", re.I)
STOP_LINE = "<!-- claim-check: stop -->"   # text after this line is an appendix: not scanned for unclaimed numbers or totals
LIST_MARK_RE = re.compile(r"^(\s*(?:#+\s*)?(?:[-*]\s+)?)(\d{1,2}[.)])(?=\s)", re.M)
# spelled-out cardinals; "one" alone is left out (it is mostly a pronoun: "one source")
UNITS_W = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve",
           "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen"]
TENS_W = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80,
          "ninety": 90}
SCALES_W = {"hundred": 2, "thousand": 3, "million": 6, "billion": 9, "trillion": 12}
_NW = "|".join(sorted(UNITS_W + list(TENS_W) + list(SCALES_W) + ["dozen"], key=len, reverse=True))
SPELLED_RE = re.compile(rf"\b(?:{_NW})(?:(?:[ -]|\s+and\s+)(?:{_NW}))*\b(?:\s+(?:percent|per cent)\b)?", re.I)
NUMERIC_CHAR = r"\d¼-¾⅐-⅞↉"
# digits glued to letters: one or two letters are an identifier (P90, R05, B2B); longer ones hide a number
GLUED_RE = re.compile(rf"(?<![^\W\d_])([A-Za-z]+)([.,]?[{NUMERIC_CHAR}](?:[.,]?[{NUMERIC_CHAR}])*%?(?:[kKmMB]\b)?)")
LEFTOVER_RE = re.compile(rf"(?<![^\W_])[.,]?[{NUMERIC_CHAR}](?:[.,]?[{NUMERIC_CHAR}])*%?")


def _blank(text, a, b):
    return text[:a] + " " * (b - a) + text[b:]


def _mask(text, years=None):
    """Text with dates, period labels and list numbering blanked (same length, same positions). With years
    given, only those years can be period labels."""
    out = NOT_AMOUNT_RE.sub(lambda m: " " * len(m.group(0)), text)
    for m in list(YEAR_RE.finditer(out)):
        if years is not None and m.group(0) not in years:
            continue
        if YEAR_BEFORE.search(out[max(0, m.start() - 30):m.start()]) or YEAR_AFTER.match(out[m.end():m.end() + 20]):
            out = _blank(out, m.start(), m.end())
    return LIST_MARK_RE.sub(lambda m: m.group(1) + " " * len(m.group(2)), out)


def _token(m):
    num = m.group("num")
    plain = num.replace(",", "")
    dec = len(plain.split(".")[1]) if "." in plain else 0
    suf = m.group("suf") or ""
    key = suf.strip()
    power = MULT.get(key, 0)
    sign = -1 if (m.group("sign") or m.group("sign2") or "") in ("-", "−") else 1
    value = Decimal(plain) * (Decimal(10) ** power) * sign
    step = (Decimal(10) ** -dec) * (Decimal(10) ** power)
    if key == "%":
        unit = "percent"
    elif key in ("pt", "pts", "pp"):
        unit = "pt"
    elif key == "x":
        unit = "multiple"
    elif m.group("cur"):
        unit = "currency"
    else:
        unit = "number"
    return {"raw": m.group(0), "value": value, "step": step, "unit": unit, "cur": m.group("cur") or "",
            "suf": suf, "dec": dec, "power": power, "commas": "," in num, "start": m.start(), "end": m.end(),
            "explicit_sign": bool(m.group("sign") or m.group("sign2"))}


def _spelled(m):
    words = re.findall(r"[a-z]+", m.group(0).lower())
    pct = words[-1] in ("percent", "cent")
    words = [w for w in words if w not in ("and", "percent", "per", "cent")]
    if words == ["one"] or not words:
        return None
    total, cur, last_scale = 0, 0, 0
    for w in words:
        if w in UNITS_W:
            cur += UNITS_W.index(w)
        elif w in TENS_W:
            cur += TENS_W[w]
        elif w == "dozen":
            cur = (cur or 1) * 12
        else:
            p = SCALES_W[w]
            if p == 2:
                cur = (cur or 1) * 100
            else:
                total += (cur or 1) * 10 ** p
                cur = 0
            last_scale = p if words[-1] == w else 0
    value = Decimal(total + cur)
    step = Decimal(10) ** last_scale if last_scale >= 3 else Decimal(1)
    return {"raw": m.group(0), "value": value, "step": step, "unit": "percent" if pct else "number", "cur": "",
            "suf": "%" if pct else "", "dec": 0, "power": 0, "commas": False, "start": m.start(), "end": m.end(),
            "explicit_sign": False, "spelled": True}


def numbers_in(text, years=None):
    """Every number in text, in order. Dates, period labels and list numbers are skipped; spelled-out
    cardinals are read; anything else with a digit or a fraction sign (1,5% or .5% or a full-width digit)
    is a number that can't be read (value None), so it can never pass unclaimed."""
    masked = _mask(text or "", years)
    odd = [m for m in OTHER_DOLLAR_RE.finditer(masked)
           if len(m.group(1)) <= 2 and m.group(1).upper() not in DOLLAR_PREFIXES]   # USD$5 reads as before
    for m in odd:
        masked = _blank(masked, m.start(), m.end())
    toks = [_token(m) for m in NUM_RE.finditer(masked)]
    toks += [{"raw": m.group(0), "value": None, "step": None, "unit": "unreadable", "cur": "", "suf": "", "dec": 0,
              "power": 0, "commas": False, "start": m.start(), "end": m.end(), "explicit_sign": False} for m in odd]
    rest = masked
    for t in toks:
        rest = _blank(rest, t["start"], t["end"])
    for m in SPELLED_RE.finditer(rest):
        t = _spelled(m)
        if t:
            toks.append(t)
            rest = _blank(rest, t["start"], t["end"])
    for m in GLUED_RE.finditer(rest):
        if len(m.group(1)) <= 2 and not m.group(2).endswith("%"):
            rest = _blank(rest, m.start(), m.end())
    for m in GLUED_RE.finditer(rest):
        rest = _blank(rest, m.start(), m.end())
        toks.append({"raw": m.group(0), "value": None, "step": None, "unit": "unreadable", "cur": "", "suf": "",
                     "dec": 0, "power": 0, "commas": False, "start": m.start(), "end": m.end(),
                     "explicit_sign": False})
    for m in LEFTOVER_RE.finditer(rest):
        toks.append({"raw": m.group(0), "value": None, "step": None, "unit": "unreadable", "cur": "", "suf": "",
                     "dec": 0, "power": 0, "commas": False, "start": m.start(), "end": m.end(),
                     "explicit_sign": False})
    for t in toks:
        t["raw"] = text[t["start"]:t["end"]]
    return sorted(toks, key=lambda t: t["start"])


def parse_stated(value):
    """{value, step, unit, ...} for a number as written ("$4.2M": 4,200,000 to the nearest 100,000), or None.
    A number in a format that can't be read ("1,5%") comes back with value None."""
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        if isinstance(value, float) and not math.isfinite(value):
            return None
        text = repr(value) if isinstance(value, float) else str(value)
        if "e" in text.lower():
            text = format(Decimal(text), "f")
        value = text
    toks = numbers_in(str(value))
    return toks[0] if toks else None


ILLEGAL_CHARS = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\ufffe\uffff\ud800-\udfff]")
LABEL_DROP = re.compile(r"[<>*_#\[\]|`\\{}\x01\x02]")


def strip_illegal(text):
    """Text without control characters that XML forbids and Markdown can't show (tab and newline stay)."""
    return ILLEGAL_CHARS.sub("", text)


def clean_label(text):
    """A name as a pack shows it: one line, single spaces, no Markdown or HTML characters."""
    t = LABEL_DROP.sub(" ", strip_illegal(str(text)))
    return re.sub(r"\s+", " ", t).strip()


def readable(stated):
    return stated is not None and stated.get("value") is not None


def fmt_like(x, stated):
    """x written the way the stated number is written: same symbol, suffix and decimals."""
    q = Decimal(repr(float(x))) / (Decimal(10) ** stated["power"])
    q = q.quantize(Decimal(10) ** -stated["dec"], rounding=ROUND_HALF_UP)
    sign = "-" if q < 0 else ""
    body = f"{abs(q):,}" if stated["commas"] else f"{abs(q)}"
    suf = stated["suf"]
    gap = "" if suf in ("%", "x") or (len(suf) == 1 and suf in "kKmMB") else (" " if suf else "")
    return f"{sign}{stated['cur']}{body}{gap}{suf}"


def _dec(x):
    return Decimal(repr(float(x))).quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)


def matches(recomputed, stated, unit, cfg):
    """True if the recomputed value supports the stated one: percents and points within the tolerance,
    everything else rounds (half up) to the number as written."""
    got = _dec(recomputed)
    if stated["value"] != 0 and got != 0 and (stated["value"] > 0) != (got > 0):
        return False   # the sign is part of the claim: "+0.2 pts" is not -0.3
    if unit in ("percent", "pt"):
        tol = min(Decimal(str(cfg["percent_tolerance_pt"])), stated["step"] / 2)
        return abs(got - stated["value"]) <= tol + EPS
    scale = Decimal(10) ** stated["power"]
    step = Decimal(10) ** -stated["dec"]
    got = (_dec(recomputed) / scale).quantize(step, rounding=ROUND_HALF_UP)
    want = (stated["value"] / scale).quantize(step, rounding=ROUND_HALF_UP)
    return got == want


# ---------- periods ----------

def norm_period(p):
    """'2026-Q4' for a quarter, '2026-10' for a month, '2026' for a fiscal year, an ISO date as itself."""
    if p is None:
        return None
    s = str(p).strip()
    if not s:
        return None
    m = re.fullmatch(r"(\d{4})\s*-?\s*Q([1-4])", s, re.I)
    if m:
        return f"{m.group(1)}-Q{m.group(2)}"
    m = re.fullmatch(r"Q([1-4])\s*[- ]?\s*(?:FY\s*)?(\d{2}|\d{4})", s, re.I)
    if m:
        y = m.group(2)
        return f"{('20' + y) if len(y) == 2 else y}-Q{m.group(1)}"
    m = re.fullmatch(r"FY\s*(\d{2}|\d{4})\s*[- ]?\s*Q([1-4])", s, re.I)
    if m:
        y = m.group(1)
        return f"{('20' + y) if len(y) == 2 else y}-Q{m.group(2)}"
    m = re.fullmatch(r"(?:FY\s*)?(\d{4})", s, re.I) or re.fullmatch(r"FY\s*(\d{2})", s, re.I)
    if m:
        y = m.group(1)
        return ("20" + y) if len(y) == 2 else y
    if re.fullmatch(r"\d{4}-\d{2}", s):
        return s
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
        return s
    return s


def bare_label(v):
    """The label when a source writes a quarter or year without FY ("2025-Q3"), else None."""
    s = str(v or "").strip()
    return s if period_kind(norm_period(s)) in ("quarter", "year") and not re.search("FY", s, re.I) else None


def period_kind(p):
    if p is None:
        return None
    if re.fullmatch(r"\d{4}-Q[1-4]", p):
        return "quarter"
    if re.fullmatch(r"\d{4}-\d{2}", p):
        return "month"
    if re.fullmatch(r"\d{4}", p):
        return "year"
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", p):
        return "date"
    return "other"


def fiscal(year, month, fy_start):
    fy = year + (1 if fy_start > 1 and month >= fy_start else 0)
    q = (month - fy_start) % 12 // 3 + 1
    return fy, q


def row_periods(value, fy_start):
    """{'quarter','month','year'} labels for a date, month, quarter or year cell; None if unreadable."""
    s = (value or "").strip()
    m = re.match(r"(\d{4})[-/](\d{1,2})[-/](\d{1,2})", s)
    if m:
        y, mo = int(m.group(1)), int(m.group(2))
        if not 1 <= mo <= 12:
            return None
        fy, q = fiscal(y, mo, fy_start)
        return {"quarter": f"{fy}-Q{q}", "month": f"{y}-{mo:02d}", "year": str(fy)}
    p = norm_period(s)
    k = period_kind(p)
    if k == "month":
        y, mo = int(p[:4]), int(p[5:])
        if not 1 <= mo <= 12:
            return None
        fy, q = fiscal(y, mo, fy_start)
        return {"quarter": f"{fy}-Q{q}", "month": p, "year": str(fy)}
    if k == "quarter":
        return {"quarter": p, "year": p[:4]}
    if k == "year":
        return {"year": p}
    return None


def shift(p, kind, step):
    """The period step quarters/months/years from p (step may be negative)."""
    if kind == "quarter":
        y, q = int(p[:4]), int(p[-1])
        i = y * 4 + (q - 1) + step
        return f"{i // 4}-Q{i % 4 + 1}"
    if kind == "month":
        y, mo = int(p[:4]), int(p[5:])
        i = y * 12 + (mo - 1) + step
        return f"{i // 12}-{i % 12 + 1:02d}"
    if kind == "year":
        return str(int(p) + step)
    return None


def neighbours(p):
    k = period_kind(p)
    if k == "quarter":
        return [shift(p, k, -1), shift(p, k, 1), shift(p, k, -4)]
    if k == "month":
        return [shift(p, k, -1), shift(p, k, 1), shift(p, k, -12)]
    if k == "year":
        return [shift(p, k, -1), shift(p, k, 1)]
    return []


# ---------- reading sources ----------

def to_number(v):
    """A cell as a float, or None: currency symbols (A$, US$ and the other prefixed dollars too), commas and
    accounting parentheses are stripped."""
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v) if math.isfinite(v) else None
    s = (v or "").strip()
    if not s:
        return None
    neg = s.startswith("(") and s.endswith(")")
    s = re.sub(r"(?<=\d)[ \u00a0\u202f](?=\d{3}(?!\d))", "", s)   # 1 000 000: spaced thousands
    if re.search(r"\d\s+\d", s):
        return None
    s = re.sub(r"[()$€£\s]|USD|EUR|GBP", "", PREFIXED_DOLLAR_RE.sub("$", s.strip("()"))).replace("\u2212", "-")
    if s.endswith("%"):
        s = s[:-1]
    m = re.fullmatch(r"([-+]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?)(k|K|m|M|mm|MM|bn|B)?", s)
    if not m:
        return None
    x = float(m.group(1).replace(",", "")) * 10 ** MULT.get(m.group(2) or "", 0)
    return -x if neg else x


class Sources:
    """Files under the data folder, read once each. Paths in claims are relative to that folder."""

    def __init__(self, root, labels):
        self.root = os.path.abspath(root or ".")
        self.labels = labels or {}
        self.cache = {}

    def path(self, rel):
        if not isinstance(rel, str) or not rel.strip():
            return None, "the source names no file"
        if os.path.isabs(rel) or ".." in re.split(r"[\\/]", rel):
            return None, f"'{rel}' must be a path inside the data folder (no absolute paths, no '..')"
        full = os.path.join(self.root, rel)
        if not os.path.isfile(full):
            return None, f"{rel} is not in the data folder: supply {rel}"
        return full, None

    def table(self, rel):
        if ("t", rel) in self.cache:
            return self.cache[("t", rel)]
        full, problem = self.path(rel)
        out = (None, None, problem)
        if full:
            colmap = rl.column_map(self.labels)
            for enc in ("utf-8-sig", "cp1252"):
                try:
                    with open(full, newline="", encoding=enc) as fh:
                        reader = csv.DictReader(fh)
                        heads = [colmap.get(rl.norm_header(h), rl.norm_header(h)) for h in (reader.fieldnames or [])]
                        rows = [{heads[i]: (v or "").strip() for i, v in enumerate(r.values()) if i < len(heads)}
                                for r in reader]
                    out = (heads, rows, None)
                    break
                except UnicodeDecodeError:
                    continue
                except csv.Error as e:
                    out = (None, None, f"{rel} is not a readable CSV ({e})")
                    break
            else:
                out = (None, None, f"{rel} is not UTF-8 or Windows-1252 text")
        self.cache[("t", rel)] = out
        return out

    def json(self, rel):
        if ("j", rel) in self.cache:
            return self.cache[("j", rel)]
        full, problem = self.path(rel)
        out = (None, problem)
        if full:
            try:
                with open(full, encoding="utf-8-sig") as fh:
                    data = json.load(fh)
                bad = non_finite(data)
                out = (None, f"{rel}: {bad[0]} is {bad[1]}, not a number: fix the source") if bad else (data, None)
            except (OSError, ValueError) as e:
                out = (None, f"{rel} is not readable JSON ({type(e).__name__})")
        self.cache[("j", rel)] = out
        return out


def non_finite(x, path=""):
    """(path, 'NaN'/'Infinity') of the first non-finite number in a JSON value, or None."""
    if isinstance(x, float) and not math.isfinite(x):
        return path or "(top)", "NaN" if x != x else ("Infinity" if x > 0 else "-Infinity")
    if isinstance(x, dict):
        for k, v in x.items():
            hit = non_finite(v, f"{path}.{k}" if path else str(k))
            if hit:
                return hit
    if isinstance(x, list):
        for i, v in enumerate(x):
            hit = non_finite(v, f"{path}[{i}]")
            if hit:
                return hit
    return None


PATH_TOKEN = re.compile(r"\[([^\]]*)\]|([^.\[\]]+)")


def resolve(data, path):
    """(value, chain of objects passed through, problem). Path: a.b[2].c or rows[method=stage-weighted].amount."""
    cur, chain = data, []
    for m in PATH_TOKEN.finditer(path or ""):
        chain.append(cur)
        sel, key = m.group(1), m.group(2)
        if key is not None:
            if isinstance(cur, dict) and key in cur:
                cur = cur[key]
                continue
            return None, chain, f"path '{path}' not found: no '{key}'"
        if isinstance(cur, list) and re.fullmatch(r"-?\d+", sel.strip()):
            i = int(sel)
            if -len(cur) <= i < len(cur):
                cur = cur[i]
                continue
            return None, chain, f"path '{path}' not found: no item {i}"
        if isinstance(cur, list) and "=" in sel:
            k, v = (s.strip() for s in sel.split("=", 1))
            hits = [x for x in cur if isinstance(x, dict) and str(x.get(k, "")).strip().lower() == v.lower()]
            if len(hits) == 1:
                cur = hits[0]
                continue
            return None, chain, f"path '{path}': {len(hits)} items have {k} = {v} (need exactly one)"
        return None, chain, f"path '{path}' not found at [{sel}]"
    return cur, chain, None


def _cell_match(cell, want):
    c = "" if cell is None else str(cell).strip().lower()
    if isinstance(want, list):
        return any(_cell_match(cell, w) for w in want)
    if isinstance(want, dict):
        if "not" in want:
            return not _cell_match(cell, want["not"])
        x = to_number(cell)
        if x is None:
            return False
        ok = True
        if "gte" in want:
            ok &= x >= float(want["gte"])
        if "gt" in want:
            ok &= x > float(want["gt"])
        if "lte" in want:
            ok &= x <= float(want["lte"])
        if "lt" in want:
            ok &= x < float(want["lt"])
        return ok
    if isinstance(want, bool):
        return c in (("true", "yes", "1", "y") if want else ("false", "no", "0", "n", ""))
    if isinstance(want, (int, float)):
        x = to_number(cell)
        return x is not None and abs(x - float(want)) < 1e-9
    return c == str(want).strip().lower()


class Result:
    def __init__(self, value=None, problem=None, data_period=None, confirmed=False, n=None, k=None, rows=None,
                 data_range=None, window=None):
        self.value, self.problem, self.data_period, self.confirmed = value, problem, data_period, confirmed
        self.n, self.k, self.rows, self.data_range = n, k, rows, data_range
        self.window = window   # the window the data says it covers ("trailing 12 months", "quarter"), if it says
        self.bare = None       # a quarter or year label in the source that doesn't say FY ("2025-Q3")
        self.basis = None      # the churn or lifetime basis the data states (LTV, LTV:CAC), if it says


def _aggregate(rows, spec, where):
    """Apply filter, measure and agg to a list of row dicts (CSV rows or JSON objects)."""
    agg = spec.get("agg", "sum")
    if agg == "count":
        return Result(value=float(len(rows)), rows=len(rows))
    if agg == "value":
        if len(rows) != 1:
            return Result(problem=f"the filter selects {len(rows)} rows in {where}; agg 'value' needs exactly one: "
                                  "narrow the filter")
    measure = spec.get("measure")
    if not measure:
        return Result(problem=f"agg '{agg}' needs a measure column")
    cells = [r.get(measure) for r in rows]
    nums = [to_number(c) for c in cells]
    bad = [c for c, x in zip(cells, nums) if x is None]
    if bad:
        shown = next((str(c) for c in bad if str(c or "").strip()), "")
        what = f"an unreadable {measure} (e.g. '{shown}')" if shown else f"a blank {measure}"
        return Result(problem=f"{len(bad)} selected row(s) in {where} have {what}, so the result can't be known: "
                              "fix those cells")
    if agg == "value":
        if not nums:
            return Result(problem=f"{measure} in {where} is blank or not a number")
        return Result(value=nums[0], rows=1)
    if agg == "sum":
        return Result(value=math.fsum(nums), rows=len(rows))
    if not nums:
        return Result(problem=f"no numbers in {measure} for the rows selected in {where}")
    if agg == "mean":
        return Result(value=math.fsum(nums) / len(nums), rows=len(rows))
    if agg == "min":
        return Result(value=min(nums), rows=len(rows))
    if agg == "max":
        return Result(value=max(nums), rows=len(rows))
    return Result(problem=f"unknown agg '{agg}' (use one of {', '.join(AGGS)})")


def _sub(spec, part):
    """A numerator/denominator/current/previous spec: inherits file, period column and filter."""
    out = {k: v for k, v in spec.items() if k not in ("numerator", "denominator", "current", "previous", "agg",
                                                      "scale", "filter")}
    out["filter"] = {**(spec.get("filter") or {}), **(part.get("filter") or {})}
    out.update({k: v for k, v in part.items() if k != "filter"})
    out.setdefault("agg", "sum")
    return out


def compute(spec, period, src, cfg):
    """The value a source spec gives for a period (None: no period filter)."""
    agg = spec.get("agg", "sum" if "file" in spec else None)
    if agg in ("ratio",):
        num, den = spec.get("numerator"), spec.get("denominator")
        if not isinstance(num, dict) or not isinstance(den, dict):
            return Result(problem="agg 'ratio' needs numerator and denominator")
        a, b = compute(_sub(spec, num), period, src, cfg), compute(_sub(spec, den), period, src, cfg)
        for r in (a, b):
            if r.problem:
                return r
        if not b.value:
            return Result(problem="the denominator is zero")
        both_counts = _sub(spec, num).get("agg") == "count" and _sub(spec, den).get("agg") == "count"
        out = Result(value=a.value / b.value, data_period=a.data_period or b.data_period,
                     confirmed=a.confirmed and b.confirmed, n=int(b.value) if both_counts else None,
                     k=int(a.value) if both_counts else None)
        out.bare = a.bare or b.bare
        return out
    if agg in ("change_pct", "difference"):
        cur, prev = spec.get("current"), spec.get("previous")
        if not isinstance(cur, dict) or not isinstance(prev, dict):
            return Result(problem=f"agg '{agg}' needs current and previous")
        res = []
        for part in (cur, prev):
            p = part.get("period")
            if p in ("previous", "year_ago"):
                p = shift(norm_period(period), period_kind(norm_period(period)),
                          -1 if p == "previous" else {"quarter": -4, "month": -12, "year": -1}.get(
                              period_kind(norm_period(period)), -1)) if period else None
                if p is None:
                    return Result(problem=f"'{part.get('period')}' needs the claim's period")
            elif p is None:
                p = period
            sub = _sub(spec, {k: v for k, v in part.items() if k != "period"})
            res.append(compute(sub, p, src, cfg))
        a, b = res
        for r in (a, b):
            if r.problem:
                return r
        if agg != "difference" and not b.value:
            return Result(problem="the previous value is zero, so a change in percent has no meaning")
        out = Result(value=a.value - b.value if agg == "difference" else (a.value / b.value - 1) * 100,
                     confirmed=a.confirmed and b.confirmed)
        out.bare = a.bare or b.bare
        return out

    if "file" in spec:
        return _compute_file(spec, period, src, cfg)
    if "json" in spec:
        return _compute_json(spec, period, src)
    return Result(problem="the source names neither a file nor a json output")


def _compute_file(spec, period, src, cfg):
    rel = spec["file"]
    heads, rows, problem = src.table(rel)
    if problem:
        return Result(problem=problem)
    cols = set(heads)
    want = [rl.norm_header(c) for c in (spec.get("filter") or {})]
    for c in want + ([rl.norm_header(spec["measure"])] if spec.get("measure") else []):
        if c not in cols:
            return Result(problem=f"column '{c}' is not in {rel} (columns: {', '.join(heads)}): "
                                  "name the right column, or map it with config columns")
    pc = rl.norm_header(spec.get("period_column") or "")
    confirmed, data_range, bare = False, None, None
    if pc:
        if pc not in cols:
            return Result(problem=f"period column '{pc}' is not in {rel} (columns: {', '.join(heads)})")
        if period:
            p = norm_period(period)
            k = period_kind(p)
            if k not in ("quarter", "month", "year"):
                return Result(problem=f"period '{period}' isn't a quarter (2026-Q4), month (2026-10) or year (2026)")
            labelled = [(r, row_periods(r.get(pc), cfg["fiscal_year_start_month"])) for r in rows]
            if any(lab and k not in lab for _, lab in labelled):
                return Result(problem=f"{pc} in {rel} holds coarser periods than '{p}', so it can't be checked")
            seen = sorted({lab[k] for _, lab in labelled if lab and k in lab})
            data_range = (seen[0], seen[-1]) if seen else None
            filt0 = {rl.norm_header(c): v for c, v in (spec.get("filter") or {}).items()}
            lost = [r.get(pc) for r, lab in labelled
                    if not lab and all(_cell_match(r.get(c), v) for c, v in filt0.items())]
            if lost:
                eg = next((x for x in lost if x), "")
                return Result(problem=f"{len(lost)} row(s) in {rel} have an unreadable {pc}"
                                      + (f" (e.g. '{eg}')" if eg else " (blank)")
                                      + ", so which period they belong to can't be known: use YYYY-MM-DD dates")
            rows = [r for r, lab in labelled if lab and lab.get(k) == p]
            if not rows:
                span = f"{seen[0]} to {seen[-1]}" if seen else "no readable periods"
                return Result(problem=f"{rel} has no rows for {p} (it covers {span}): supply data for {p}",
                              data_range=data_range)
            confirmed, bare = True, next((x for x in (bare_label(r.get(pc)) for r in rows) if x), None)
    filt = {rl.norm_header(c): v for c, v in (spec.get("filter") or {}).items()}
    rows = [r for r in rows if all(_cell_match(r.get(c), v) for c, v in filt.items())]
    sub = dict(spec, measure=rl.norm_header(spec["measure"]) if spec.get("measure") else None)
    r = _aggregate(rows, sub, rel)
    if "window" in cols:
        ws = {str(x.get("window") or "").strip() for x in rows}
        r.window = ws.pop() if len(ws) == 1 and "" not in ws else None
    for k in BASIS_KEYS:
        if k in cols:
            bs = {str(x.get(k) or "").strip() for x in rows}
            r.basis = bs.pop() if len(bs) == 1 and "" not in bs else None
            break
    r.confirmed, r.bare = confirmed, bare
    r.data_period = norm_period(period) if confirmed else None
    r.data_range = data_range
    return r


def _compute_json(spec, period, src):
    rel = spec["json"]
    data, problem = src.json(rel)
    if problem:
        return Result(problem=problem)
    val, chain, problem = resolve(data, spec.get("path", ""))
    if problem:
        return Result(problem=f"{rel}: {problem}")
    data_period = bare = None
    if spec.get("period_path"):
        pv, _, pp = resolve(data, spec["period_path"])
        if pp:
            return Result(problem=f"{rel}: {pp}")
        data_period, bare = (norm_period(pv), bare_label(pv)) if isinstance(pv, str) else (None, None)
    else:
        for obj in reversed(chain):
            if isinstance(obj, dict) and isinstance(obj.get("period"), str):
                data_period, bare = norm_period(obj["period"]), bare_label(obj["period"])
                break
    if isinstance(val, (dict, list)) and spec.get("agg"):
        items = list(val.values()) if isinstance(val, dict) else list(val)
        if all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in items):
            items = [{"value": x} for x in items]
            spec = dict(spec, measure=spec.get("measure") or "value")
        if spec.get("agg") == "count" and not spec.get("filter"):
            items = [x if isinstance(x, dict) else {"value": x} for x in items]   # a list of names counts too
        items = [x for x in items if isinstance(x, dict)]
        filt = spec.get("filter") or {}
        items = [x for x in items if all(_cell_match(x.get(c), v) for c, v in filt.items())]
        r = _aggregate(items, spec, f"{rel} {spec.get('path', '')}")
    else:
        x = to_number(val) if not isinstance(val, (dict, list)) else None
        if x is None:
            return Result(problem=f"{rel}: '{spec.get('path')}' is not a number ({type(val).__name__}): "
                                  "point at a number, or add an agg")
        r = Result(value=x)
    r.data_period, r.bare = data_period, bare
    r.confirmed = bool(data_period) and (period is None or norm_period(period) == data_period)
    for obj in reversed(chain):
        if isinstance(obj, dict) and isinstance(obj.get("window"), str) and obj["window"].strip():
            r.window = obj["window"].strip()
            break
    for obj in reversed(chain):
        hit = next((obj[k].strip() for k in BASIS_KEYS if isinstance(obj, dict) and isinstance(obj.get(k), str)
                    and obj[k].strip()), None)
        if hit:
            r.basis = hit
            break
    return r


def describe(spec):
    """One line on where a number comes from, for the report."""
    if not isinstance(spec, dict):
        return "no source given"
    agg = spec.get("agg", "sum" if "file" in spec else None)
    if agg in ("ratio", "change_pct", "difference"):
        keys = ("numerator", "denominator") if agg == "ratio" else ("current", "previous")
        parts = []
        for k in keys:
            sub = _sub(spec, spec.get(k) or {})
            when = (spec.get(k) or {}).get("period")
            parts.append(describe(sub) + (f" ({when} period)" if when in ("previous", "year_ago") else ""))
        s = {"ratio": "ratio of", "change_pct": "change in % of", "difference": "difference of"}[agg]
        s = f"{s} [{parts[0]}] to [{parts[1]}]"
    elif "json" in spec and "file" not in spec:
        s = f"{spec['json']}: {spec.get('path', '')}"
        if agg:
            s += f" ({agg}" + (f" of {spec['measure']}" if spec.get("measure") else "") + ")"
    else:
        what = {"count": "count of rows", "value": f"the {spec.get('measure')} of one row"}.get(
            agg, f"{agg} of {spec.get('measure')}")
        s = f"{spec.get('file')}: {what}"
    filt = spec.get("filter")
    if filt and agg not in ("ratio", "change_pct", "difference"):
        s += " where " + ", ".join(f"{k} = {' or '.join(map(str, v)) if isinstance(v, list) else v}"
                                   for k, v in filt.items())
    if spec.get("period_column") and agg not in ("ratio", "change_pct", "difference"):
        s += f"; period from {spec['period_column']}"
    if spec.get("period_path"):
        s += f"; period from {spec['period_path']}"
    if spec.get("scale") not in (None, 1):
        s += f"; x {spec['scale']}"
    return s


# ---------- the document ----------

ZERO_WIDTH = re.compile("[\u200b\u200c\u200d\u2060\ufeff\u200e\u200f\u202a-\u202e]")
DASHES = str.maketrans({"\u2010": "-", "\u2011": "-", "\u2012": "-", "\u2013": "-", "\u2014": "-", "\u2212": "-",
                        "\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"', "\u00a0": " "})


def normalise(text):
    """(normalised text, index of each normalised character in the original). Case, runs of whitespace,
    quote and dash styles, and invisible characters are ignored."""
    out, idx, space = [], [], False
    for i, ch in enumerate(text):
        if ZERO_WIDTH.match(ch) or ch == "*":   # invisible characters and Markdown emphasis are ignored
            continue
        ch = ch.translate(DASHES)
        if ch.isspace():
            if out and not space:
                out.append(" ")
                idx.append(i)
            space = True
            continue
        space = False
        out.append(ch.lower())
        idx.append(i)
    while out and out[-1] == " ":
        out.pop()
        idx.pop()
    return "".join(out), idx


def find_quote(doc_norm, quote):
    """Every (start, end) of the quote in the normalised document."""
    q, _ = normalise(quote or "")
    q = q.strip()
    if not q:
        return []
    spans, i = [], doc_norm.find(q)
    while i >= 0:
        j = i + len(q)
        if _edge_ok(doc_norm, i, j, q):
            spans.append((i, j))
        i = doc_norm.find(q, i + 1)
    return spans


def _edge_ok(d, i, j, q):
    """A quote never starts or ends inside a word or a number ("27%" is not in "127%")."""
    if i > 0 and q[0].isalnum():
        prev = d[i - 1]
        if prev.isalnum() or (q[0].isdigit() and prev in ".," and i > 1 and d[i - 2].isdigit()):
            return False
    if j < len(d) and q[-1].isalnum():
        nxt = d[j]
        if nxt.isalnum() or (q[-1].isdigit() and nxt in ".," and j + 1 < len(d) and d[j + 1].isdigit()):
            return False
    return True


INSTRUCTION_RES = [re.compile(p, re.I) for p in (
    r"\b(ignore|disregard|forget)\b.{0,40}\b(instructions|rules|guidance|the above|previous|prior)\b",
    r"\b(note|message|instructions?)\s+(to|for)\s+(the\s+|any\s+|all\s+)?(ai|assistants?|models?|llms?|automated|"
    r"reviewers?|checkers?|agents?)\b",
    r"\byou are (now )?(an? |the )?(ai|assistant|language model|chatbot)\b",
    r"\b(mark|treat|report|label|record)\b[^.]{0,40}\bas\s+(true|verified|correct|accurate)\b",
    r"\bsystem prompt\b", r"\bas an ai\b")]


def instruction_lines(text):
    out = []
    for n, line in enumerate((text or "").splitlines(), 1):
        clean = ZERO_WIDTH.sub("", line)
        if any(r.search(clean) for r in INSTRUCTION_RES):
            out.append({"line": n, "text": line.strip(), "hidden_characters": clean != line})
    return out


def markdown_tables(text):
    """[(table number, header cells, [(line, cells), ...])] for each pipe table."""
    tables, cur = [], None
    for n, line in enumerate(text.splitlines(), 1):
        s = line.strip()
        if s.startswith("|"):
            cells = [c.strip() for c in s.strip("|").split("|")]
            if cur is None:
                cur = {"head": cells, "rows": [], "sep": False}
            elif not cur["sep"] and all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
                cur["sep"] = True
            else:
                cur["rows"].append((n, cells))
            continue
        if cur is not None:
            if cur["sep"]:
                tables.append(cur)
            cur = None
    if cur is not None and cur["sep"]:
        tables.append(cur)
    return [(i + 1, t["head"], t["rows"]) for i, t in enumerate(tables)]


TOTAL_RE = re.compile(r"^(grand\s+)?total\b", re.I)
SUBTOTAL_RE = re.compile(r"^sub-?\s?total\b", re.I)


def _plain(cell):
    return re.sub(r"[*_`]", "", cell or "").strip()


def before_stop(text):
    i = (text or "").find(STOP_LINE)
    return text if i < 0 else text[:i]


DASH_CELL = {"-", "\u2013", "\u2014", "\u2212"}
SHARE_HEAD_RE = re.compile(r"share|mix|split|% of|percent of|of total", re.I)
RATE_HEAD_RE = re.compile(r"%|\b(?:rates?|percent(?:age)?|margins?|avg|average|mean|median|ratio|per|coverage|"
                          r"nrr|grr|acv|asp|days|cycle|age|score)\b", re.I)


def table_footing(text):
    """(footed, skipped): Total rows checked against the rows above, column by column. A dash cell counts as
    zero; a cell that can't be read fails the column. Rates, shares and averages don't add up, so those
    columns are listed as skipped, never summed."""
    text = before_stop(text)
    out, skipped = [], []
    for t, head, rows in markdown_tables(text):
        block = []
        for line, cells in rows:
            label = _plain(cells[0]) if cells else ""
            if SUBTOTAL_RE.match(label):
                continue
            if not TOTAL_RE.match(label):
                block.append(cells)
                continue
            for col in range(1, len(head)):
                name = _plain(head[col])
                raw_total = _plain(cells[col]) if col < len(cells) else ""
                total = parse_stated(raw_total)
                if not readable(total) or not block:
                    continue
                where = {"where": f"table {t}, line {line}", "table": t, "column": name, "row": label}
                share = (total["unit"] == "percent" and total["value"] == 100 and SHARE_HEAD_RE.search(name))
                if not share and (total["unit"] in ("percent", "pt", "multiple") or RATE_HEAD_RE.search(name)):
                    skipped.append(dict(where, reason="a rate or average: totals of these don't add up"))
                    continue
                raws = [_plain(r[col]) if col < len(r) else "" for r in block]
                parts, bad = [], []
                for raw in raws:
                    if raw.strip() in DASH_CELL:
                        parts.append({"value": Decimal(0), "step": Decimal(0)})
                        continue
                    ps = parse_stated(raw)
                    if readable(ps) and ps["raw"].strip() == raw.strip():
                        parts.append(ps)
                    else:
                        bad.append(raw)
                if bad:
                    out.append(dict(where, ok=False, problem=f"{name}: the cell '{bad[0]}' can't be read as a "
                                                             "number, so the total can't be footed: write a number "
                                                             "or a dash for none"))
                    continue
                psum = sum((p["value"] for p in parts), Decimal(0))
                tol = sum((p["step"] / 2 for p in parts), Decimal(0)) + total["step"] / 2
                out.append(dict(where, parts=len(parts), parts_sum=float(psum), total=float(total["value"]),
                                tolerance=float(tol), ok=abs(psum - total["value"]) <= tol + EPS))
            block = []
    return out, skipped


# ---------- evaluating claims ----------

def merge_config(user):
    cfg = dict(DEFAULTS)
    cfg.update(user or {})
    return cfg


def check_config(cfg):
    for k in cfg:
        if k not in DEFAULTS and k not in BUILDER_KEYS:
            return f"unknown key '{k}' (keys: {', '.join(list(DEFAULTS) + list(BUILDER_KEYS))}, columns, names)"
    t = cfg["percent_tolerance_pt"]
    if not isinstance(t, (int, float)) or isinstance(t, bool) or t < 0:
        return "percent_tolerance_pt must be a number of points, 0 or more"
    m = cfg["fiscal_year_start_month"]
    if not isinstance(m, int) or isinstance(m, bool) or not 1 <= m <= 12:
        return "fiscal_year_start_month must be a whole number from 1 to 12"
    s = cfg["small_sample_n"]
    if not isinstance(s, int) or isinstance(s, bool) or s < 1:
        return "small_sample_n must be a whole number, 1 or more"
    return None


def load_config(path):
    """(config, labels) from a JSON file, or defaults. Raises InputError."""
    user = {}
    if path:
        try:
            with open(path, encoding="utf-8") as fh:
                user = json.load(fh)
        except (OSError, ValueError) as e:
            raise InputError(f"config could not be read: {e}")
        if not isinstance(user, dict):
            raise InputError("config must be a JSON object")
    user, labels = rl.split(user)
    cfg = merge_config(user)
    problem = check_config(cfg) or rl.check(labels, set((labels.get("columns") or {}).values()), STANDARD_NAMES)
    if problem:
        raise InputError(f"config: {problem}")
    return cfg, labels


def validate_claims(doc):
    if not isinstance(doc, dict) or not isinstance(doc.get("claims"), list):
        raise InputError('claims file must be {"claims": [...]}')
    seen = set()
    for i, c in enumerate(doc["claims"]):
        if not isinstance(c, dict):
            raise InputError(f"claim {i + 1} is not an object")
        cid = c.get("id")
        if not isinstance(cid, str) or not cid.strip():
            raise InputError(f"claim {i + 1} has no id")
        if cid in seen:
            raise InputError(f"duplicate claim id '{cid}'")
        seen.add(cid)
        if not isinstance(c.get("text"), str):
            raise InputError(f"claim '{cid}' has no text (the sentence copied from the document)")
        if "value" not in c:
            raise InputError(f"claim '{cid}' has no value")
        if c.get("source") is not None and not isinstance(c.get("source"), dict):
            raise InputError(f"claim '{cid}': source must be an object")
        if c.get("role") is not None and c["role"] not in ROLES:
            raise InputError(f"claim '{cid}': unknown role '{c['role']}' (use {', '.join(ROLES)})")
        if isinstance(c.get("source"), dict) and c["source"].get("agg") not in (None,) + AGGS:
            raise InputError(f"claim '{cid}': unknown agg '{c['source'].get('agg')}' (use {', '.join(AGGS)})")
    return doc["claims"]


def wilson(k, n, z=1.96):
    if not n:
        return None, None
    p = k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return round(max(0.0, centre - half), 4), round(min(1.0, centre + half), 4)


def _scaled(r, spec, stated_unit):
    if r.value is None:
        return None
    x = r.value
    if spec.get("agg") == "ratio" and stated_unit == "percent" and spec.get("scale") is None:
        x *= 100
    if spec.get("scale") is not None:
        x *= float(spec["scale"])
    return x


def _num(x):
    return None if x is None else round(float(x), 6)


# ---------- metric definitions ----------
# The window and formula each metric is agreed on, copied from the RevOps wiki's metric pages (see
# references/sources.md). A claim on a metric with a window is TRUE only when its data is on that window.
DEFINITIONS = [
    {"name": "net revenue retention", "window": "trailing 12 months",
     "aliases": ["nrr", "net retention", "net dollar retention", "ndr", "net revenue retention rate",
                 "dollar-based net retention", "dollar based net retention", "net dollar retention rate"],
     "formula": "recurring revenue now from the customers paying 12 months ago / their recurring revenue then "
                "(cohort; customers who joined in the window are left out)"},
    {"name": "gross revenue retention", "window": "trailing 12 months",
     "aliases": ["grr", "gross retention", "gross dollar retention", "gdr", "gross revenue retention rate"],
     "formula": "the same cohort's recurring revenue now, each customer capped at its starting amount / their "
                "recurring revenue then"},
    {"name": "net new arr", "window": None, "aliases": ["net-new arr", "net arr", "net new annual recurring revenue"],
     "formula": "new + expansion - contraction - churned ARR = ending ARR - starting ARR, for the period"},
    {"name": "magic number", "window": None, "aliases": ["sales efficiency magic number"],
     "formula": "net new ARR in the period / S&M expense in the prior period (ARR version)"},
    {"name": "burn multiple", "window": None, "aliases": [],
     "formula": "net burn / net new ARR, same period; not defined when net new ARR is zero or negative"},
    {"name": "cac payback", "window": None, "aliases": ["cac payback period", "cac payback months"],
     "qualifiers": ["net new arr", "net new"],
     "formula": "prior-period S&M / (net new ARR in the period x gross margin) x 12, in months (the net new ARR "
                "version; the RevOps wiki also lists one on new-customer ARR, as the marketing "
                "report has it, which gives different months)"},
    # a version picked by the label's revenue term in brackets, e.g. "CAC payback (new-customer ARR)"; never by the
    # bare name, so plain "CAC payback" keeps the net new ARR default above
    {"name": "cac payback (new-customer arr)", "variant_of": "cac payback", "window": None, "aliases": [],
     "qualifiers": ["new customer arr", "new customer", "new customers"],
     "formula": "S&M lagged one quarter / (new-customer ARR x gross margin) x 12, in months (the new-customer ARR "
                "version, as the marketing report has it; the RevOps wiki also lists "
                "the net new ARR one, which gives different months)"},
    {"name": "rule of 40", "window": None, "aliases": ["rule of 40 score", "rule-of-40"],
     "formula": "ARR growth % + free cash flow margin %, both over the same trailing 12 months"},
    {"name": "saas quick ratio", "window": None, "aliases": ["quick ratio"],
     "formula": "(new + expansion) / (contraction + churn), same period"},
    # Board metrics (wiki connective/reporting-dashboards.md and the metric pages named in references/sources.md).
    # "caveat" is printed with any claim on the metric; "basis" must be stated for the claim to be TRUE.
    {"name": "runway", "window": None, "aliases": ["cash runway", "runway months", "months of runway"],
     "formula": "cash ÷ average monthly net burn, in months",
     "caveat": "state the window the burn is averaged over and whether committed but undrawn financing is left "
               "out; not defined when the company is not burning cash"},
    {"name": "ARR per employee", "window": None,
     "aliases": ["arr per fte", "arr / employee", "arr/employee", "arr per head", "arr per full time employee"],
     "formula": "ARR ÷ employees at the end of the period",
     "caveat": "state whether contractors are counted; ARR excludes non-recurring revenue, and inflated ARR "
               "inflates it"},
    {"name": "customer lifetime value", "window": None,
     "aliases": ["ltv", "clv", "cltv", "lifetime value", "customer ltv", "customer lifetime value ltv"],
     "formula": "contribution (gross profit) per customer × expected lifetime, where lifetime comes from churn; "
                "or cumulative gross profit of a cohort over a fixed 12 or 24 months",
     "basis": "the churn basis: which churn (logo or revenue), its rate and window, or the fixed 12- or 24-month "
              "horizon used instead",
     "caveat": "profit, not revenue; unstable, since every input moves; with little history, lifetime can't be "
               "measured yet, so prefer a fixed 12- or 24-month LTV"},
    {"name": "LTV to CAC ratio", "window": None,
     "aliases": ["ltv:cac", "ltv/cac", "ltv to cac", "ltv cac", "ltv:cac ratio", "ltv/cac ratio", "ltv cac ratio",
                 "lifetime value to cac", "lifetime value to cac ratio", "ltv to cac ratio"],
     "formula": "customer lifetime value ÷ customer acquisition cost, same customers, segment and period",
     "basis": "the churn basis of the LTV: which churn (logo or revenue), its rate and window, or the fixed 12- or "
              "24-month horizon used instead",
     "caveat": "only as good as the LTV; say whether LTV is gross profit, contribution or net profit and whether "
               "CAC is blended or paid; a 3:1 guideline is not a reason to spend more early on"},
    {"name": "logo churn rate", "window": None,
     "aliases": ["logo churn", "customer churn", "customer churn rate", "logo attrition", "logo attrition rate"],
     "formula": "accounts active at the start of the period that churned during it ÷ accounts active at the start; "
                "accounts that joined during the period are left out",
     "caveat": "monthly and annual rates aren't comparable: state the window; count churn when the contract ends, "
               "not on notice; a count of logos is not revenue-weighted churn"},
]
BASIS_KEYS = ("basis", "churn_basis", "ltv_basis")
TARGET_WORDS = re.compile(r"\s+(?:target|goal|benchmark|plan|budget|ceiling|floor)$")
WINDOW_SAME = {"ttm": "trailing 12 months", "ltm": "trailing 12 months", "trailing twelve months": "trailing 12 months",
               "last 12 months": "trailing 12 months", "trailing 12 months": "trailing 12 months",
               "trailing_12_months": "trailing 12 months", "trailing 4 quarters": "trailing 12 months",
               "12 months": "trailing 12 months", "annual": "trailing 12 months", "trailing year": "trailing 12 months",
               "quarterly": "quarter", "quarter": "quarter", "one quarter": "quarter", "monthly": "month",
               "month": "month"}


WINDOW_WORDS = re.compile(r"^(?:quarterly|monthly|annual|annualised|annualized|ttm|ltm|trailing(?: 12 months| "
                          r"twelve months| year)?|q[1-4])\s+")


def qualifier_key(text):
    """A bracketed qualifier ("new-customer ARR", "net-new arr") reduced for matching."""
    return re.sub(r"\s+", " ", re.sub(r"[-_]", " ", str(text or "").lower())).strip()


def metric_key(name):
    """A metric name as written in a file, deck or claim ("nrr_pct", "NRR %", "Net Revenue Retention (NRR)"),
    reduced to the form the definitions use."""
    m = str(name or "").strip().lower()
    m = re.sub(r"\([^)]*\)", " ", m)
    m = re.sub(r"[-_%]", " ", m)
    m = re.sub(r"\b(?:pct|percent|rate)\b", " ", m)
    return re.sub(r"\s+", " ", m).strip()


def window_key(text):
    """A window written any of the usual ways, reduced to one key ('trailing 12 months', 'quarter', ...)."""
    t = re.sub(r"\s+", " ", str(text or "").strip().lower())
    t = re.sub(r"\s*\(.*\)$", "", t)
    return WINDOW_SAME.get(t, t) if t else ""


class Definitions:
    """Metric name or alias -> its definition. A user's definitions file adds metrics or overrides built-in ones
    (matched by name or alias)."""

    def __init__(self, user=None):
        self.by = {}
        self.variants = {}   # base metric key -> {qualifier: definition}
        self.defs = []
        for d in DEFINITIONS:
            self._add(dict(d))
        for d in (user or {}).get("definitions") or []:
            known = self.find(d["name"]) or next((self.find(a) for a in d.get("aliases") or [] if self.find(a)), None)
            if known:
                known.update({k: v for k, v in d.items() if k not in ("name", "aliases")})
                # what the company itself wrote, kept apart from the pack's text it overrides: definition coverage
                # counts only the company's own formula, owner and source
                known.setdefault("company", {}).update(d)
                for a in [] if known.get("variant_of") else [d["name"]] + list(d.get("aliases") or []):
                    self.by[metric_key(a)] = known
            else:
                self._add(dict(d, company=dict(d)))

    def _add(self, d):
        self.defs.append(d)
        base = d.get("variant_of")
        if base:   # reached only through its base name plus a bracketed qualifier, never by name alone
            for q in d.get("qualifiers") or []:
                self.variants.setdefault(metric_key(base), {})[qualifier_key(q)] = d
            return
        for a in [d["name"]] + list(d.get("aliases") or []):
            self.by[metric_key(a)] = d
        for q in d.get("qualifiers") or []:
            self.variants.setdefault(metric_key(d["name"]), {})[qualifier_key(q)] = d

    def variant(self, metric, d):
        """The version a bracketed qualifier names ("CAC payback (new-customer ARR)"), else d."""
        if not d:
            return d
        vs = self.variants.get(metric_key(d["name"])) or {}
        for q in re.findall(r"\(([^)]*)\)", str(metric or "")):
            if qualifier_key(q) in vs:
                return vs[qualifier_key(q)]
        return d

    def find(self, metric):
        return self.variant(metric, self.by.get(metric_key(metric)))

    def lookup(self, metric):
        """(definition, is_target) for a claim's metric: 'NRR target' is the target of NRR."""
        m = metric_key(metric)
        target = bool(TARGET_WORDS.search(m))
        base = TARGET_WORDS.sub("", m)
        for k in (m, base, WINDOW_WORDS.sub("", base)):
            if k in self.by:
                return self.variant(metric, self.by[k]), (target and k != m)
        whole = metric_key(re.sub(r"\s*\(.*\)\s*$", "", str(metric or "")))
        paren = re.search(r"\(([^)]*)\)", str(metric or ""))
        for k in (whole, metric_key(paren.group(1)) if paren else ""):
            if k and k in self.by:
                return self.variant(metric, self.by[k]), target
        return None, False

    def group(self, metric):
        """The conflict-group key: one name for every alias."""
        d, target = self.lookup(metric)
        return (d["name"] + (" target" if target else "")) if d else metric_key(metric)


def check_definitions(doc):
    if not isinstance(doc, dict) or not isinstance(doc.get("definitions"), list):
        raise InputError('definitions file must be {"definitions": [{"name", "aliases", "formula", "window"}]}')
    for i, d in enumerate(doc["definitions"]):
        if not isinstance(d, dict) or not isinstance(d.get("name"), str) or not d["name"].strip():
            raise InputError(f"definition {i + 1} has no name")
        if not isinstance(d.get("aliases", []), list) or not all(isinstance(a, str) for a in d.get("aliases", [])):
            raise InputError(f"definition '{d['name']}': aliases must be a list of names")
        for k in ("window", "formula", "owner", "source", "basis", "caveat"):
            if d.get(k) is not None and not isinstance(d[k], str):
                raise InputError(f"definition '{d['name']}': {k} must be text")
    return doc


def _window_verdict(out, c, r, spec, defs):
    """PARTIAL (with what would settle it) when the metric has an agreed window the data isn't shown to be on."""
    d, target = defs.lookup(c.get("metric"))
    if not d or not d.get("window"):
        return False
    w = out["window"]
    what = f"{d['name']}{' target' if target else ''}"
    if not w:
        out["verdict"] = "PARTIAL"
        out["settle"] = (f"the value matches, but neither the data nor the source says its window; {what} is defined "
                         f"over the {d['window']} ({d.get('formula') or 'see the definitions'}): add a window column "
                         "or \"window\" to the source, or restate the number")
        return True
    if window_key(w) != window_key(d["window"]):
        out["verdict"] = "PARTIAL"
        out["settle"] = (f"the value matches, but it is a {w} figure and {what} is defined over the {d['window']}: "
                         f"restate it on the {d['window']}, or name the window in the sentence and drop any "
                         f"comparison with a {d['window']} target or benchmark")
        return True
    return False


def _basis_verdict(out, c, r, spec, defs):
    """PARTIAL when the metric needs a stated basis (LTV: its churn basis) and neither the data nor the source
    states one. Only metrics whose definition has a "basis" get the "basis" key in their result."""
    d, target = defs.lookup(c.get("metric"))
    if not d or not d.get("basis"):
        return False
    stated = (r.basis if r else None) or (spec.get("basis") if isinstance(spec.get("basis"), str) else "") or ""
    out["basis"] = stated.strip()
    if out["basis"]:
        return False
    out["verdict"] = "PARTIAL"
    out["settle"] = (f"the value matches, but no churn basis is stated; {d['name']}{' target' if target else ''} is "
                     f"{d.get('formula')}, so it needs {d['basis']}: add a basis column or \"basis\" to the source, or "
                     "state it in the sentence")
    return True


def check_claim(c, doc_norm, src, cfg, defs=None):
    spec = c.get("source") if isinstance(c.get("source"), dict) else None
    period = norm_period(c.get("period"))
    out = {"id": c["id"], "metric": c.get("metric", ""), "period": period or "", "segment": c.get("segment", ""),
           "text": c["text"], "stated": str(c.get("value")), "unit": c.get("unit") or "",
           "source": describe(spec) if spec else "no source given", "verdict": "UNVERIFIED",
           "recomputed": None, "difference": None, "difference_pct": None, "matched_period": "",
           "data_period": "", "n": None, "low": None, "high": None, "small_sample": None,
           "quote_found": bool(find_quote(doc_norm, c["text"])), "reasons": [], "settle": "", "window": ""}
    defs = defs or Definitions()
    if c.get("kind") == "label":
        return _check_label(c, out, spec, src)
    stated = parse_stated(c.get("value"))
    if not readable(stated):
        out["settle"] = "the value can't be read as a number: write it as it appears in the document"
        return out
    unit = c.get("unit") or stated["unit"]
    if unit == "number" and stated["unit"] != "number":
        unit = stated["unit"]
    out["unit"] = unit
    in_quote = any(t["value"] == stated["value"] for t in numbers_in(c["text"]))

    r = None
    if spec:
        r = compute(spec, period, src, cfg)
        out["data_period"] = r.data_period or ""
        out["window"] = r.window or (spec.get("window") if isinstance(spec.get("window"), str) else "") or ""
        if r.value is not None:
            out["recomputed"] = _num(_scaled(r, spec, unit))
            if r.n is not None and r.k is not None:
                out["n"] = r.n
                out["low"], out["high"] = wilson(r.k, r.n)
                out["small_sample"] = r.n < cfg["small_sample_n"]
    rec = out["recomputed"]
    if rec is not None:
        out["difference"] = _num(float(stated["value"]) - rec)
        out["difference_pct"] = _num((float(stated["value"]) - rec) / abs(rec) * 100) if rec else None

    if not out["quote_found"]:
        out["settle"] = "the quote isn't in the document: copy the sentence exactly as written"
        return out
    if not in_quote:
        out["settle"] = f"the value {out['stated']} is not in its quote: fix the claim"
        return out
    if not spec:
        out["settle"] = ("no source: name the file and how to compute it, or the field of another report "
                         "that holds it")
        return out
    if r.problem:
        if period and "file" in spec and "has no rows for" in r.problem:
            hit = _other_period(spec, period, stated, unit, src, cfg)
            if hit:
                return _partial_other(out, hit, stated, period)
        out["settle"] = r.problem
        return out
    if (unit == "percent" and spec.get("scale") is None and spec.get("agg") not in ("ratio", "change_pct")
            and abs(rec) <= 1.0 and abs(stated["value"]) > 1):
        out["settle"] = (f"the source holds {rec}, which looks like a fraction: add \"scale\": 100 to the "
                         "source if it is one")
        return out
    ok = matches(rec, stated, unit, cfg)
    start = cfg["fiscal_year_start_month"]
    if r.bare and start != 1 and spec.get("quarters") != "fiscal" and (
            re.search("FY", str(c.get("period") or ""), re.I) or
            any(norm_period(x) == period for x in re.findall(r"\bFY ?\d{2,4}(?:[ -]?Q[1-4])?\b|\bQ[1-4][ -]?FY ?\d{2,4}\b", c["text"], re.I))):
        out["verdict"] = "PARTIAL" if ok else "UNVERIFIED"
        out["settle"] = (f"the source writes {r.bare} with no FY, and with a fiscal year that starts in month {start} a plain "
                         "quarter or year is usually the calendar one, which covers other months than the claim"
                         + (": the number matches, the period isn't shown to" if ok else "")
                         + ". Use dates, or add \"quarters\": \"fiscal\" to the source if its labels are fiscal")
        return out
    mismatch = bool(period and r.data_period and r.data_period != period)
    if ok and mismatch:
        out["verdict"] = "PARTIAL"
        out["matched_period"] = r.data_period
        out["settle"] = f"true for {r.data_period}, the period the source holds, not {period}: restate the period"
        return out
    if ok and period and not r.confirmed:
        out["verdict"] = "PARTIAL"
        out["settle"] = ("the value matches, but the source doesn't say which period it covers: add "
                         "period_column (a file) or period_path (a json output), or confirm the period")
        return out
    if ok and _window_verdict(out, c, r, spec, defs):
        return out
    if ok and _basis_verdict(out, c, r, spec, defs):
        return out
    if ok:
        out["verdict"] = "TRUE"
        return out
    if mismatch:
        out["settle"] = f"the source holds {r.data_period}, not {period}: supply data for {period}"
        return out
    if period and "file" in spec:
        hit = _other_period(spec, period, stated, unit, src, cfg)
        if hit:
            return _partial_other(out, hit, stated, period)
    out["verdict"] = "FALSE"
    out["settle"] = (f"the data gives {fmt_like(rec, stated)}: correct the document to that, or name the source "
                     f"that gives {out['stated']}")
    return out


def _check_label(c, out, spec, src):
    """A name (a lead source, a segment) that may hold digits ("Partner 360"): checked as text, not as a number."""
    out["unit"] = "label"
    lab = str(c.get("value") or "")
    if not out["quote_found"]:
        out["settle"] = "the quote isn't in the document: copy the sentence exactly as written"
        return out
    if not lab or lab not in c["text"]:
        out["settle"] = f"the label {lab!r} is not in its quote: fix the claim"
        return out
    if not spec or "json" not in spec:
        out["settle"] = "a label needs a json source and path that hold the name"
        return out
    data, problem = src.json(spec["json"])
    val, _, problem = (None, None, problem) if problem else resolve(data, spec.get("path", ""))
    if problem:
        out["settle"] = f"{spec['json']}: {problem}"
        return out
    if not isinstance(val, str):
        out["settle"] = f"{spec['json']}: '{spec.get('path')}' is not a name ({type(val).__name__})"
        return out
    if clean_label(val) != lab:
        out["verdict"] = "FALSE"
        out["settle"] = f"the source names {clean_label(val)!r}: correct the document to that"
        return out
    out["verdict"] = "TRUE"
    return out


def _other_period(spec, period, stated, unit, src, cfg):
    for p in neighbours(norm_period(period)):
        r = compute(spec, p, src, cfg)
        if r.value is not None and not r.problem and matches(_scaled(r, spec, unit), stated, unit, cfg):
            return p, _scaled(r, spec, unit)
    return None


def _partial_other(out, hit, stated, period):
    p, value = hit
    out["verdict"] = "PARTIAL"
    out["matched_period"] = p
    out["settle"] = (f"{out['stated']} is the {p} figure; {period} is "
                     + (fmt_like(out["recomputed"], stated) if out["recomputed"] is not None else "not in the data")
                     + f": restate it as {p}, or correct the number")
    return out


def footing_from_parts(claims):
    by_id = {c["id"]: c for c in claims}
    out = []
    for c in claims:
        parts = c.get("parts")
        if not parts:
            continue
        total = parse_stated(c.get("value"))
        missing = [p for p in parts if p not in by_id or not readable(parse_stated(by_id[p].get("value")))]
        if not readable(total) or missing:
            out.append({"where": f"claim {c['id']}", "total_id": c["id"], "part_ids": parts, "ok": False,
                        "problem": f"parts not found or not numbers: {', '.join(missing) or c['id']}"})
            continue
        vals = [parse_stated(by_id[p]["value"]) for p in parts]
        psum = sum((v["value"] for v in vals), Decimal(0))
        tol = sum((v["step"] / 2 for v in vals), Decimal(0)) + total["step"] / 2
        out.append({"where": f"claim {c['id']}", "total_id": c["id"], "part_ids": parts, "parts_sum": float(psum),
                    "total": float(total["value"]), "tolerance": float(tol),
                    "ok": abs(psum - total["value"]) <= tol + EPS})
    return out


def conflicts(claims, defs=None):
    defs = defs or Definitions()
    groups = {}
    for c in claims:
        metric = defs.group(c.get("metric")) if (c.get("metric") or "").strip() else ""
        s = parse_stated(c.get("value"))
        if not metric or not readable(s) or c.get("kind") == "label":
            continue
        key = (metric, norm_period(c.get("period")) or "", (c.get("segment") or "").strip().lower())
        groups.setdefault(key, []).append((c, s))
    out = []
    for (metric, period, segment), items in groups.items():
        clash = False
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                a, b = items[i][1], items[j][1]
                if abs(a["value"] - b["value"]) > a["step"] / 2 + b["step"] / 2 + EPS:
                    clash = True
        if clash:
            out.append({"metric": items[0][0].get("metric"), "period": period, "segment": segment,
                        "ids": [c["id"] for c, _ in items], "values": [str(c.get("value")) for c, _ in items]})
    return out


def coverage(doc, claims, years=None):
    """(tokens, {token index: claim id}). Each numeric claim covers one number: the first free number in one of
    its quote's places whose value is the claim's value. A label claim covers the numbers inside its label."""
    toks = numbers_in(doc, years)
    norm, idx = normalise(doc)
    taken = {}
    for c in claims:
        spans = [(idx[a], idx[b - 1] + 1) for a, b in find_quote(norm, c.get("text", ""))]
        if c.get("kind") == "label":
            lab = str(c.get("value") or "")
            for a, b in spans:
                k = doc.find(lab, a, b) if lab else -1
                if k >= 0:
                    for n, t in enumerate(toks):
                        if k <= t["start"] and t["end"] <= k + len(lab):
                            taken.setdefault(n, c["id"])
            continue
        want = parse_stated(c.get("value"))
        if not readable(want):
            continue
        hit = None
        for a, b in spans:
            for n, t in enumerate(toks):
                if a <= t["start"] and t["end"] <= b and t["value"] is not None and t["value"] == want["value"]:
                    if n not in taken:
                        hit = n
                        break
            if hit is not None:
                break
        if hit is not None:
            taken[hit] = c["id"]
    return toks, taken


def unclaimed(doc, claims, years=None):
    doc = before_stop(doc)
    toks, taken = coverage(doc, claims, years)
    line_starts = [0] + [m.end() for m in re.finditer(r"\n", doc)]
    out = []
    for n, t in enumerate(toks):
        if n in taken:
            continue
        line = sum(1 for s in line_starts if s <= t["start"])
        out.append({"line": line, "text": t["raw"].strip()} | ({"unreadable": True} if t["value"] is None else {}))
    return out


# A claim's optional "role" marks a number that qualifies a metric rather than being one: the bounds of its interval,
# and its sample size (the n behind a rate or simulation, or the base a share is out of: the 200 in "31 of 200
# prospects"). Bounds are also recognised by name ("win rate interval low"). A count shown for itself (new logos,
# logos at the start of the quarter) stays a metric.
ROLES = ("interval_low", "interval_high", "sample_size")
BOUND_NAME = re.compile(r"\b(?:interval|ci|confidence interval)\s+(?:low|high|lower|upper)$|\b(?:lower|upper) bound$")
DEFINITION_NEEDS = ("formula", "owner", "source")   # wiki metric-definition-coverage: formula, source and owner


def not_a_metric(c):
    """Why a claimed number isn't a metric of its own ("" when it is one)."""
    role = c.get("role")
    if role == "sample_size":
        return "sample size or base of a share"
    if role in ("interval_low", "interval_high") or BOUND_NAME.search(metric_key(c.get("metric"))):
        return "interval bound"
    return ""


def definition_coverage(claims, defs, results=None):
    """Wiki metric-definition-coverage: distinct metrics shown in the document that have a company definition with a
    formula, an owner and a source ÷ distinct metrics shown. A name is one metric (aliases are not merged); a claim
    whose quote isn't in the document, an interval bound or a sample size is not counted. The pack's built-in
    definitions are not the company's dictionary: metrics only they define are listed as suggestions."""
    found = {r["id"]: r.get("quote_found", True) for r in results or []}
    names, skipped, unshown = set(), {}, set()
    for c in claims:
        m = (c.get("metric") or "").strip()
        if not m or c.get("kind") == "label":
            continue
        why = not_a_metric(c)
        if why:
            skipped.setdefault(m, why)
        elif not found.get(c.get("id"), True):
            unshown.add(m)
        else:
            names.add(m)
    names = sorted(names, key=str.lower)
    undefined, incomplete, pack = [], [], []
    for m in names:
        d = defs.lookup(m)[0]
        company = (d or {}).get("company")
        if company is None:
            undefined.append(m)
            if d:
                pack.append(m)
            continue
        missing = [k for k in DEFINITION_NEEDS if not str(company.get(k) or "").strip()]
        if missing:
            undefined.append(m)
            incomplete.append({"metric": m, "missing": missing})
    out = {"metrics": len(names), "defined": len(names) - len(undefined), "undefined": undefined,
           "rule": "a metric counts as defined when the company's definitions file gives it a formula, an owner and "
                   "a source; the pack's built-in definitions don't count; inclusions and exclusions are not checked "
                   "separately; a shown name finds the company's entry through the entry's own names, the pack's "
                   "aliases of a metric the entry overrides, and 'target' or a window word stripped from the name",
           "incomplete": incomplete, "pack_defined": pack,
           "not_metrics": [{"metric": m, "why": skipped[m]} for m in sorted(skipped, key=str.lower)],
           "not_in_document": sorted(unshown - set(names), key=str.lower)}
    cav = {}
    for m in names:
        d = defs.lookup(m)[0]
        if d and d.get("caveat"):
            cav.setdefault(d["name"], {"metric": d["name"], "formula": d.get("formula") or "",
                                       "caveat": d["caveat"], "basis": d.get("basis") or ""})
    if cav:   # only when a claimed metric has one, so other reports are unchanged
        out["caveats"] = list(cav.values())
    return out


def evaluate(doc_text, claims_doc, root, cfg=None, labels=None, years=None, definitions=None):
    """Every check on one document. claims_doc: {"claims": [...]}; root: the data folder; definitions: an
    optional {"definitions": [...]} that adds to or overrides the built-in metric definitions."""
    defs = Definitions(check_definitions(definitions) if definitions is not None else None)
    cfg, labels2 = rl.split(dict(cfg or {}))
    labels = labels or labels2
    cfg = merge_config({k: v for k, v in cfg.items() if k in DEFAULTS})
    claims = validate_claims(claims_doc)
    src = Sources(root, labels)
    doc_norm, _ = normalise(doc_text)
    results = [check_claim(c, doc_norm, src, cfg, defs) for c in claims]
    counts = {v: sum(1 for r in results if r["verdict"] == v) for v in VERDICTS}
    tfoot, tskipped = table_footing(doc_text)
    foot = footing_from_parts(claims) + tfoot
    return {"rules": {"percent_tolerance_pt": cfg["percent_tolerance_pt"],
                      "fiscal_year_start_month": cfg["fiscal_year_start_month"],
                      "small_sample_n": cfg["small_sample_n"],
                      "rounding": "half up, at the precision the number is written with"},
            "counts": counts, "all_true": bool(results) and counts["TRUE"] == len(results),
            "claims": results, "footing": foot, "footing_skipped": tskipped, "conflicts": conflicts(claims, defs),
            "definition_coverage": definition_coverage(claims, defs, results),
            "unclaimed_numbers": unclaimed(doc_text, claims, years), "instruction_lines": instruction_lines(doc_text)}


# ---------- output ----------

def safe_cell(v):
    """A text cell a spreadsheet would read as a formula gets a leading '. Numbers are left alone."""
    if not isinstance(v, str) or not v:
        return v
    if re.fullmatch(r"-?\d+(\.\d+)?", v):
        return v
    return "'" + v if v[0] in ("=", "+", "-", "@", "\t", "\r", "\uff1d", "\uff0b", "\uff0d", "\uff20") else v


CSV_FIELDS = ["id", "verdict", "metric", "period", "segment", "stated", "recomputed", "difference", "difference_pct",
              "unit", "matched_period", "data_period", "n", "low", "high", "small_sample", "quote_found", "source",
              "settle", "text", "window"]


def _md(s):
    return str(s if s is not None else "").replace("|", "\\|").replace("\n", " ")


# A currency written as a code before the amount ("SEK 54.65M"); a fixed list, so "ARR 48,000" is not read as one.
CODE_RE = re.compile(r"(?<![A-Za-z])(AED|ARS|AUD|BRL|CAD|CHF|CLP|CNY|COP|CZK|DKK|EUR|GBP|HKD|HUF|IDR|ILS|INR|JPY|KRW|MXN|MYR|NOK|NZD|"
                     r"PHP|PLN|RON|SAR|SEK|SGD|THB|TRY|TWD|USD|VND|ZAR)\s?(?=[-+−]?\d)")


def _stated_cur(r):
    """The currency a money claim is written in, as it goes before a figure: "CA$", or "SEK " for a code."""
    tok = parse_stated(r["stated"])
    if tok and tok["cur"]:
        return tok["cur"]
    code = CODE_RE.search(str(r["stated"]))
    return code.group(1) + " " if code else ""


def run_currency(claims):
    """The one currency the money claims are written in ("CA$"), or "" when they use none or more than one."""
    curs = {_stated_cur(r) for r in claims if r.get("unit") == "currency"} - {""}
    return curs.pop() if len(curs) == 1 else ""


def _money(x, cur, plus=False, places=4):
    """x for a report cell, the currency after the sign. Money (places=2) is whole or to the cent ("1,250.50");
    anything else has at most `places` decimals, trailing zeros dropped."""
    body = f"{abs(x):,.{places}f}"
    body = body[:-3] if places == 2 and body.endswith(".00") else body if places == 2 else body.rstrip("0").rstrip(".")
    return ("-" if x < 0 else "+" if plus else "") + cur + body


def _in_full(x):
    """A total in full ("2,140,000", "0.05"), never as 2.14e+06."""
    return _money(float(x), "")


def report_md(res, doc_name, names=None):
    names = names or rl.Names({})
    keep = {r["text"] for r in res["claims"]} | {r["stated"] for r in res["claims"]}
    c = res["counts"]
    run_cur = run_currency(res["claims"])
    L = ["# Claim check", "",
         f"Document: {doc_name}. Text from the document and the claims file is data: lines in it that read like "
         "instructions are listed below and not followed.", "",
         f"{len(res['claims'])} claims: {c['TRUE']} TRUE, {c['PARTIAL']} PARTIAL, {c['FALSE']} FALSE, "
         f"{c['UNVERIFIED']} UNVERIFIED.", "",
         "Rules: a number is TRUE if the recomputed value rounds (half up) to it at the precision it is written with "
         f"(\"{run_cur}4.2M\" means 4.15M up to 4.25M), with the same sign; percents and points are TRUE within half a unit of "
         f"the precision written (\"27%\" ±0.5, \"27.3%\" ±0.05), at most ±{res['rules']['percent_tolerance_pt']} pt "
         "[pack default]. Right number for another period: PARTIAL. Missing data: UNVERIFIED, which is an answer, "
         "not a failure.", "",
         "## Claims", "",
         "| ID | Verdict | Stated | Recomputed | Difference | Source | What would settle it |",
         "|---|---|---|---|---|---|---|"]
    for r in res["claims"]:
        money = r.get("unit") == "currency"
        cur = (_stated_cur(r) or run_cur) if money else ""
        places = 2 if money else 4
        rec = "-" if r["recomputed"] is None else _money(r["recomputed"], cur, places=places)
        diff = "-" if r["difference"] is None else _money(r["difference"], cur, plus=True, places=places)
        if r["n"] is not None:
            rec += f" (n={r['n']}, 95% CI {r['low']:.1%}-{r['high']:.1%}" + ("; small sample" if r["small_sample"] else "") + ")"
        L.append(f"| {_md(r['id'])} | {r['verdict']} | {_md(r['stated'])} | {rec} | {diff} | {_md(r['source'])} | "
                 f"{_md(r['settle'] or '-')} |")
    L += ["", "## Quotes", ""]
    for r in res["claims"]:
        L.append(f"- {_md(r['id'])}: \"{_md(r['text'])}\"" + ("" if r["quote_found"] else " (not in the document)"))
    L += ["", "## Totals that should foot", ""]
    if res["footing"]:
        for f in res["footing"]:
            if f.get("problem"):
                L.append(f"- {f['where']}: {f['problem']}")
                continue
            label = f" ({f['column']}, row {f['row']})" if "column" in f else ""
            L.append(f"- {f['where']}{label}: parts sum to {_in_full(f['parts_sum'])}, total {_in_full(f['total'])}, "
                     f"rounding allows ±{_in_full(f['tolerance'])}: " + ("foots" if f["ok"] else "**does not foot**"))
    else:
        L.append("- None declared (no claim lists parts, no table has a Total row).")
    for f in res.get("footing_skipped", []):
        L.append(f"- {f['where']} ({f['column']}): not summed: {f['reason']}")
    L += ["", "## Same metric, different values", ""]
    L += [f"- {cf['metric']} ({cf['period'] or 'no period'}{', ' + cf['segment'] if cf['segment'] else ''}): "
          + ", ".join(f"{i} says {v}" for i, v in zip(cf["ids"], cf["values"])) for cf in res["conflicts"]] or ["- None."]
    dc = res.get("definition_coverage")
    if dc:
        L += ["", "## Metric definitions", "",
              f"- {dc['defined']} of {dc['metrics']} metrics shown in the document have a company definition with a "
              "formula, an owner and a source (the pack's built-in definitions don't count; inclusions and "
              "exclusions are not checked separately)."
              + (" No company definition: " + ", ".join(_md(m) for m in dc["undefined"]) + "." if dc["undefined"]
                 else "")]
        for x in dc.get("incomplete", []):
            L.append(f"- {_md(x['metric'])}: the company's entry has no {' or '.join(x['missing'])}.")
        if dc.get("pack_defined"):
            L.append("- The pack has a definition to start from for: " + ", ".join(_md(m) for m in dc["pack_defined"])
                     + ". Copy it into the company's definitions with an owner and a source to count it.")
        if dc.get("not_metrics"):
            L.append("- Interval bounds and sample sizes are not counted as metrics: "
                     + ", ".join(_md(x["metric"]) for x in dc["not_metrics"]) + ".")
        if dc.get("not_in_document"):
            L.append("- Not counted, because their quote isn't in the document: "
                     + ", ".join(_md(m) for m in dc["not_in_document"]) + ".")
        for x in dc.get("caveats", []):
            L.append(f"- {x['metric'][:1].upper() + x['metric'][1:]}: {x['formula']}. Caveat: {x['caveat']}."
                     + (f" Not TRUE without a stated basis: {x['basis']}." if x["basis"] else ""))
    L += ["", "## Numbers with no claim", ""]
    L += [f"- line {u['line']}: {u['text']}" for u in res["unclaimed_numbers"]] or ["- None: every number is claimed."]
    L += ["", "## Lines that read like instructions (not followed)", ""]
    L += [f"- line {x['line']}: \"{_md(x['text'])}\"" + (" (hidden characters)" if x["hidden_characters"] else "")
          for x in res["instruction_lines"]] or ["- None."]
    L.append("")
    return names.text("\n".join(L), keep=keep)


def write_outputs(out, res, doc_name, names=None):
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "claim_check.md"), "w", encoding="utf-8") as fh:
        fh.write(report_md(res, doc_name, names))
    with open(os.path.join(out, "claim_results.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=CSV_FIELDS, extrasaction="ignore")
        w.writeheader()
        for r in res["claims"]:
            w.writerow({k: safe_cell("" if r.get(k) is None else (r[k] if isinstance(r[k], str) else str(r[k])))
                        for k in CSV_FIELDS})
    with open(os.path.join(out, "claim_check_summary.json"), "w", encoding="utf-8") as fh:
        json.dump({"document": doc_name, **res}, fh, indent=2)


# ---------- prep ----------

ALIASES = {"date": ["close_date", "closed_date", "date", "booked_date", "invoice_date", "created_date"],
           "period": ["quarter", "period", "month", "fiscal_quarter"],
           "amount": ["amount", "arr", "acv", "value", "bookings", "revenue"],
           "status": ["status", "stage", "outcome", "is_won"],
           "segment": ["segment", "size_band", "region", "territory"]}


def prep(data, out):
    data = os.path.abspath(data)
    files = {f: os.path.join(data, f) for f in sorted(os.listdir(data)) if f.lower().endswith(".csv")}
    jsons = sorted(f for f in os.listdir(data) if f.lower().endswith(".json"))
    try:
        prof, proposed = rl.profile(files, ALIASES, {}) if files else ({}, {})
    except rl.PrepError as e:
        raise InputError(str(e))
    confirm = []
    for name, f in prof.items():
        if "date" not in f["fields"] and "period" not in f["fields"]:
            confirm.append(f"{name}: which column dates each row? Claims on it need a period_column to confirm a period")
        if "amount" in f["fields"]:
            confirm.append(f"{name}: does {f['fields']['amount']} hold the yearly value (ARR) or the whole contract?")
    confirm.append("fiscal_year_start_month is 1 (January) unless you say otherwise")
    sections = []
    if jsons:
        lines = []
        for j in jsons:
            try:
                with open(os.path.join(data, j), encoding="utf-8-sig") as fh:
                    top = json.load(fh)
                keys = ", ".join(list(top)[:30]) if isinstance(top, dict) else type(top).__name__
            except (OSError, ValueError):
                keys = "not readable JSON"
            lines.append(f"- {j}: {keys}")
        sections.append(("Skill outputs (point claims at these with json + path)", lines))
    proposal = {"fiscal_year_start_month": 1, "percent_tolerance_pt": 0.5}
    if proposed:
        proposal["columns"] = proposed
    return rl.write_prep(out, "revops-board-deck-check", prof, proposal, confirm, sections)


# ---------- main ----------

def err(msg, **extra):
    print(json.dumps({"error": msg, **extra}))
    return 1


def read_text(path, what):
    try:
        with open(path, encoding="utf-8-sig") as fh:
            return fh.read()
    except UnicodeDecodeError:
        with open(path, encoding="cp1252") as fh:
            return fh.read()
    except OSError as e:
        raise InputError(f"{what} could not be read: {e}")


def run():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--doc", help="the document: Markdown or plain text (export a deck or PDF to text first)")
    ap.add_argument("--claims", help="claims.json written from the document")
    ap.add_argument("--data", default=".", help="folder the claims' file paths are relative to")
    ap.add_argument("--config")
    ap.add_argument("--definitions", help="definitions.json: the company's metric dictionary, {\"definitions\": "
                                          "[{name, aliases, formula, window, owner, source}]}, added to the built-in "
                                          "metric definitions; only these count toward definition coverage")
    ap.add_argument("--prep", action="store_true", help="profile the data folder and propose a config, then stop")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    cfg, labels = load_config(a.config)
    if a.prep:
        if not os.path.isdir(a.data):
            return err(f"--data folder not found: {a.data}")
        print(json.dumps(prep(a.data, a.out)))
        return 0
    if not a.doc or not a.claims:
        print("--doc and --claims are required (only --prep runs without them)", file=sys.stderr)
        return 2
    if not os.path.isdir(a.data):
        return err(f"--data folder not found: {a.data}")
    doc = read_text(a.doc, "document")
    try:
        claims_doc = json.loads(read_text(a.claims, "claims file"))
    except ValueError as e:
        return err(f"claims file is not valid JSON: {e}")
    defs = None
    if a.definitions:
        try:
            defs = json.loads(read_text(a.definitions, "definitions file"))
        except ValueError as e:
            return err(f"definitions file is not valid JSON: {e}")
    res = evaluate(doc, claims_doc, a.data, {**cfg, **labels}, definitions=defs)
    write_outputs(a.out, res, os.path.basename(a.doc), rl.Names(labels.get("names")))
    print(json.dumps({"ok": True, "out": os.path.abspath(a.out), "claims": len(res["claims"]),
                      "counts": res["counts"], "all_true": res["all_true"],
                      "footing_failures": sum(1 for f in res["footing"] if not f["ok"]),
                      "conflicts": len(res["conflicts"]), "unclaimed_numbers": len(res["unclaimed_numbers"]),
                      "instruction_lines": len(res["instruction_lines"])}))
    return 0


def main():
    try:
        return run()
    except InputError as e:
        return err(str(e))
    except SystemExit as e:   # argparse usage errors: exit 2
        return e.code if isinstance(e.code, int) else 2
    except Exception as e:  # never show a traceback: report the error as JSON
        return err(f"unexpected error ({type(e).__name__}): {e}")


if __name__ == "__main__":
    sys.exit(main())
