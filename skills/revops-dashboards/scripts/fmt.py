#!/usr/bin/env python3
"""A small numeral-style number formatter: the subset of format strings the dashboards accept.

Same rules as `fmt()` in assets/dashboard.js; both are tested against fixtures/format_cases.json.

    0,0          1,234,568          thousands separator, no decimals
    0.00         1.00               fixed decimals (round half away from zero on the exact value)
    0[.]00       12 / 12.50         decimals shown only when they are not all zero
    0.0[0]       12.5 / 12.57       one decimal always, a second when it isn't zero
    $0,0  €0,0  £0,0                currency symbol before the number; minus goes in front: -$1,500
    0.0a  0.0 a                     abbreviate: k, m, b, t (lowercase, as numeral.js does)
    0.0%                            appends % WITHOUT multiplying by 100 (14.4 -> 14.4%), as Redash
                                    configures numeral; store percentages as percent points
    +0.0%                           always show the sign (zero has none)
    (0,0)                           negatives in brackets
    0.0x                            pack extension: appends x (coverage, multiples); dropped on export

Anything else is rejected with a message, never guessed.
"""

import re
from decimal import ROUND_HALF_UP, Decimal

MAX_DECIMALS = 10
PATTERN = re.compile(
    r"^(?P<open>\()?(?P<plus>\+)?(?P<cur>[$€£])?0(?P<thou>,0)?"
    r"(?:\.(?P<fixed>0*)(?:\[(?P<extra>0+)\])?|\[\.\](?P<opt>0+))?"
    r"(?P<abbr> ?a)?(?P<suffix>[%x])?(?P<close>\))?$"
)
UNITS = ((1e12, "t"), (1e9, "b"), (1e6, "m"), (1e3, "k"))


def parse_format(pattern):
    """The parsed pattern as a dict, or raise ValueError naming what's wrong."""
    if pattern in (None, ""):
        return None
    if not isinstance(pattern, str):
        raise ValueError("a format must be a string such as \"0,0\" or \"$0.0a\"")
    m = PATTERN.match(pattern)
    if not m or bool(m.group("open")) != bool(m.group("close")):
        raise ValueError(f"format \"{pattern}\" is outside the supported subset "
                         "(see references/method.md: 0,0  0.0  0[.]00  $0.0a  0.0%  +0.0%  (0,0)  0.0x)")
    fixed = m.group("fixed") or ""
    extra = m.group("extra") or ""
    opt = m.group("opt") or ""
    if m.group("fixed") is not None and fixed == "" and not extra:
        raise ValueError(f"format \"{pattern}\" has a decimal point with no digits after it")
    if len(fixed) + len(extra) + len(opt) > MAX_DECIMALS:
        raise ValueError(f"format \"{pattern}\" asks for more than {MAX_DECIMALS} decimals")
    return {
        "parens": bool(m.group("open")),
        "plus": bool(m.group("plus")),
        "cur": m.group("cur") or "",
        "thousands": bool(m.group("thou")),
        "min_dec": len(fixed) if not opt else 0,
        "max_dec": len(fixed) + len(extra) + len(opt),
        "all_or_none": bool(opt),
        "abbr": (m.group("abbr") or ""),
        "suffix": m.group("suffix") or "",
    }


def check_format(pattern):
    """None if the pattern is usable, else a message."""
    try:
        parse_format(pattern)
    except ValueError as e:
        return str(e)
    return None


def _round(x, decimals):
    """Exact-value rounding, half away from zero: matches JavaScript's Number.prototype.toFixed."""
    q = Decimal(1).scaleb(-decimals)
    return Decimal(x).quantize(q, rounding=ROUND_HALF_UP)


def _group(int_text):
    out = []
    while len(int_text) > 3:
        out.insert(0, int_text[-3:])
        int_text = int_text[:-3]
    out.insert(0, int_text)
    return ",".join(out)


def _digits(ax, spec):
    """Absolute value as text with the pattern's decimals and grouping."""
    d = _round(ax, spec["max_dec"])
    text = format(d, "f")
    if "." in text:
        ip, fp = text.split(".")
    else:
        ip, fp = text, ""
    if spec["all_or_none"]:
        if fp.strip("0") == "":
            fp = ""
    else:
        while len(fp) > spec["min_dec"] and fp.endswith("0"):
            fp = fp[:-1]
    if spec["thousands"]:
        ip = _group(ip)
    return ip + ("." + fp if fp else ""), d


def format_value(value, pattern):
    """Format one value. Blank or None gives "", text is returned as it is."""
    spec = parse_format(pattern)
    if value is None or isinstance(value, bool):
        return "" if value is None else str(value)
    if isinstance(value, str):
        return value
    x = float(value)
    if x != x or x in (float("inf"), float("-inf")):
        return ""
    if spec is None:
        return str(int(x)) if x.is_integer() else repr(x)
    unit = ""
    ax = abs(x)
    if spec["abbr"]:
        for i, (size, name) in enumerate(UNITS):
            if ax >= size:
                ax, unit = ax / size, name
                break
        # 999,950 at one decimal rounds to 1000.0k: move up a unit
        if unit != "t" and _round(ax, spec["max_dec"]) >= 1000:
            order = [u for _, u in UNITS][::-1]  # k, m, b, t
            unit = order[order.index(unit) + 1] if unit else "k"
            ax = ax / 1000
        unit = (" " if spec["abbr"].startswith(" ") else "") + unit
    text, rounded = _digits(ax, spec)
    negative = x < 0 and rounded != 0
    body = spec["cur"] + text + unit + spec["suffix"]
    if negative:
        return f"({body})" if spec["parens"] else "-" + body
    return ("+" + body) if spec["plus"] and rounded != 0 else body


def portable(pattern):
    """The pattern as numeral.js understands it (drops the pack's trailing x)."""
    if pattern and pattern.endswith("x"):
        return pattern[:-1]
    if pattern and pattern.endswith("x)"):
        return pattern[:-2] + ")"
    return pattern


_ABBR = {"k": 1e3, "m": 1e6, "b": 1e9, "t": 1e12}


def _reads_back(label, value):
    """True when a tick label, read back as a number, is the tick value (so no tick is mislabelled)."""
    body = re.sub(r"[^0-9.kmbt-]", "", label.replace("(", "-"))
    mult = _ABBR.get(body[-1:], 1) if body else 1
    body = body.rstrip("kmbt")
    try:
        got = float(body) * mult
    except ValueError:
        return False
    return abs(got - value) <= 1e-9 * max(1.0, abs(value))


def axis_format(pattern, max_abs, ticks=None):
    """A compact tick format for an axis reaching max_abs: one style per axis.
    Given the tick values, it adds optional decimals until no two ticks print the same label."""
    spec = parse_format(pattern) or {"cur": "", "suffix": "", "plus": False}
    pre = ("+" if spec.get("plus") else "") + spec["cur"]
    if max_abs >= 10000:
        bodies = ["0a", "0[.]0a", "0[.]00a"]
    elif max_abs >= 10:
        bodies = ["0,0", "0,0[.]0", "0,0[.]00"]
    else:
        bodies = ["0[.]0", "0[.]00", "0[.]000"]
    cands = [pre + b + spec["suffix"] for b in bodies]
    if ticks:
        for c in cands:
            if all(_reads_back(format_value(t, c), t) for t in ticks):
                return c
        return cands[-1]
    return cands[0]