#!/usr/bin/env python3
"""Day-first or month-first: one rule for every file with dates like 03/04/2026.

Only a date that is real one way votes: 25/03/2026 says day first, 03/25/2026 month first. 03/04/2026, an impossible
date (31/02/2026) and an ISO date say nothing. Then, for each file:

1. An order stated in the config wins.
2. The majority decides when it has at least two thirds of the votes. Each date that isn't real that way is listed and
   left unread.
3. Under two thirds the file is undecided. A column with at least 3 votes that agree to two thirds is read its own way
   (a system column beside one typed by hand). A date with one possible reading is read that way.
4. What is still open, and a file with no vote, takes the order the other files of the run agree on (agreed()).
5. If no other file tells, or they disagree, the skill's usual order is used. The note says it was assumed, how many
   dates that affects, and which setting decides it.

"withhold" is true when the totals would be wrong or a guess: an undecided file reached step 5 and more than 5% of the
rows a total depends on have a date with two readings, or a stated order makes more than 5% of a column's dates
impossible ("columns_withheld"; drop() takes those columns out). One unreadable date in many never sets it.

Use: c = check(rows, cols, "deals", stated, others=agreed(files)); settle(rows, c); then read every date with
reading(v, c["order"]). settle() writes the few cells that don't follow the file's order as ISO.

Standard library only. This file is copied into each skill that uses it; keep the copies identical
(tools/check_shared_copies.py checks them)."""

import datetime as dt
import functools
import re

NUMERIC = re.compile(r"^(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{4}|\d{2})(?=$|[T ,])")
VERSION = re.compile(r"^\d{1,2}\.\d{1,2}\.\d{2}$")
DATE_HEADER = re.compile(r"(?:^|_)(?:date|day|time|month|period|created|closed?|signed|start|end|at|on)(?:_|$)")
COLUMN_VOTES = 3
WITHHOLD_SHARE = 0.05
ORDERS = ("auto", "dmy", "mdy")
NAMES = {"dmy": "day first", "mdy": "month first"}


def reading(v, order):
    """The date a numeric date means in a "dmy" or "mdy" file. With order None only a date with a single possible
    reading is read. None when it isn't a numeric date or isn't real in that order."""
    return _reading(str(v or "").strip(), order)


@functools.lru_cache(maxsize=1 << 16)
def _reading(text, order):
    m = NUMERIC.match(text)
    if not m:
        return None
    a, b, y = (int(x) for x in m.groups())
    y += 2000 if y < 100 else 0

    def real(day, month):
        try:
            return dt.date(y, month, day)
        except ValueError:
            return None
    as_day, as_month = real(a, b), real(b, a)
    if order is None:
        return as_day if as_day == as_month else None if as_day and as_month else as_day or as_month
    return as_day if order == "dmy" else as_month


def two_ways(v):
    """True for a date with two different readings, such as 03/04/2026."""
    a, b = reading(v, "dmy"), reading(v, "mdy")
    return bool(a and b and a != b)


def votes(values):
    """(day-first, month-first) counts of the dates that are real one way only."""
    day = month = 0
    for v in values:
        as_day, as_month = reading(v, "dmy"), reading(v, "mdy")
        day += bool(as_day and not as_month)
        month += bool(as_month and not as_day)
    return day, month


def decide(day, month):
    """"dmy" or "mdy" with at least two thirds of the votes, None with fewer, "" when there are none."""
    if not day and not month:
        return ""
    if 3 * max(day, month) < 2 * (day + month):
        return None
    return "dmy" if day > month else "mdy"


def _text(v):
    return "" if v is None else str(v).strip()


def date_columns(rows):
    """The columns of a table that hold numeric dates: 90% of the filled cells are real dates one way or the other.
    Codes (12-34-56) and versions (1.2.10, unless the header speaks of a date) are not."""
    out = []
    for c in (list(rows[0]) if rows else []):
        if not isinstance(c, str) or c.startswith("_"):
            continue
        cells = [x for x in (_text(r.get(c)) for r in rows if not isinstance(r.get(c), (dict, list))) if x]
        numeric = [v for v in cells if NUMERIC.match(v)]
        if not numeric:
            continue
        good = sum(bool(reading(v, "dmy") or reading(v, "mdy")) if NUMERIC.match(v) else bool(re.match(r"\d{4}-\d\d-\d\d", v))
                   for v in cells)
        header = re.sub(r"[^a-z0-9]+", "_", c.lower())
        if good >= 0.9 * len(cells) and (2 * sum(bool(VERSION.match(v)) for v in numeric) <= len(numeric)
                                         or DATE_HEADER.search(header)):
            out.append(c)
    return out


def agreed(files):
    """The order the run's files agree on: {"order", "files"}, or None when none tells or two disagree.
    files: {name: rows}, each row a dict; a file votes with its date_columns()."""
    told = {}
    for name, rows in files.items():
        rows = rows or []
        order = decide(*votes(r.get(c) for c in date_columns(rows) for r in rows))
        if order:
            told[name] = order
    if len(set(told.values())) != 1:
        return None
    return {"order": next(iter(told.values())), "files": sorted(told)}


def check(rows, cols, name, stated="auto", usual="mdy", needed=None, key="date_order", others=None, dotted=None):
    """The order of one file, from every date column in it. rows are dicts; the first is line 2 of the file.
    needed: the columns a total depends on (default: all). others: agreed(). dotted: the usual order of dates written
    with . or - when it isn't the usual one. Returns a dict:
    order ("dmy" or "mdy"), basis (stated, majority, columns, other files, undecided, assumed, none), day_votes,
    month_votes, unread [{row, column, value}], rows, rows_unread, dates_affected and rows_affected (two readings, and
    nothing in the file to choose), withhold, note ("" when there is nothing to tell)."""
    cells = [(i, c, _text(r.get(c))) for i, r in enumerate(rows) for c in cols if r.get(c) not in (None, "")]
    cells = [x for x in cells if NUMERIC.match(x[2])]
    day, month = votes(x[2] for x in cells)
    order, own, loose = decide(day, month), {}, False
    basis = "majority"
    if stated in ("dmy", "mdy"):
        order, basis = stated, "stated"
    elif not order:
        undecided = order is None
        if undecided:
            loose = True
            for c in cols:
                n = votes(v for _i, k, v in cells if k == c)
                if max(n) >= COLUMN_VOTES and decide(*n):
                    own[c] = decide(*n)
        open_cells = any(two_ways(v) for _i, c, v in cells if c not in own)
        if undecided and own and not open_cells:
            basis = "columns"
        elif others:
            basis = "other files"
        else:
            basis = "undecided" if undecided else "assumed"
        order = others["order"] if others else usual
    if not cells:
        basis = "none"

    def means(c, v):
        if basis in ("undecided", "assumed") and c not in own and dotted and "/" not in v.split(" ")[0]:
            got = reading(v, dotted)
        else:
            got = reading(v, own.get(c, order))
        return got or (reading(v, None) if loose else None)
    unread, fix, affected = [], [], []
    need = set(needed or cols)
    for i, c, v in cells:
        got = means(c, v)
        if got is None:
            unread.append({"row": i + 2, "column": c, "value": v})
        elif got != reading(v, order):
            fix.append((i, c, got.isoformat() + v[NUMERIC.match(v).end():]))
        if c not in own and two_ways(v):
            affected.append((i, c))
    if basis in ("stated", "majority", "none"):
        affected = []
    used = sum(1 for r in rows if any(r.get(c) not in (None, "") for c in need))
    hit = len({i for i, c in affected if c in need})
    bad = []
    if basis == "stated":
        for c in cols:
            filled = sum(1 for r in rows if r.get(c) not in (None, ""))
            if sum(1 for x in unread if x["column"] == c) > WITHHOLD_SHARE * filled:
                bad.append(c)
    out = {"file": name, "order": order, "basis": basis, "day_votes": day, "month_votes": month, "unread": unread,
           "rows": used, "rows_unread": len({x["row"] for x in unread if x["column"] in need}),
           "dates_affected": len(affected), "rows_affected": hit, "column_orders": own,
           "from_files": others["files"] if basis == "other files" else [],
           "columns_withheld": bad,
           "withhold": (basis == "undecided" and hit > WITHHOLD_SHARE * used) or any(c in need for c in bad), "_fix": fix}
    out["note"] = _note(out, key, dotted)
    return out


def settle(rows, c):
    """Write the cells that don't follow the file's order as ISO (with any time of day kept), so that reading every date
    with c["order"] gives what check() decided. Returns c."""
    for i, col, text in c["_fix"]:
        rows[i][col] = text
    return c


def drop(rows, c):
    """Take out the columns a stated order doesn't fit (columns_withheld), as if the file didn't have them: no figure may
    rest on the dates left in them."""
    for col in c["columns_withheld"]:
        for r in rows:
            r.pop(col, None)
    return c


def _count(n, word):
    return f"{n} {word}{'' if n == 1 else 's'}"


def _note(c, key, dotted=None):
    fix = f'Set "{key}" in the config to "dmy" (day first) or "mdy" (month first), or export the dates as YYYY-MM-DD.'
    n, basis, text = len(c["unread"]), c["basis"], ""
    way = NAMES[c["order"]]
    size = f"{_count(c['dates_affected'], 'date')} with two readings (such as 03/04/2026), in {c['rows_affected']} of " \
           f"{_count(c['rows'], 'row')}"
    split = f"{_count(c['day_votes'], 'date')} can only be day first and {c['month_votes']} only month first"
    if c["column_orders"]:
        split += "; read by column: " + ", ".join(f"{k} {NAMES[o]}" for k, o in sorted(c["column_orders"].items()))
    if basis in ("assumed", "undecided") and dotted and dotted != c["order"]:
        way += f" with / and {NAMES[dotted]} with . or -"
    if basis == "columns":
        text = f"{c['file']}: {split}."
    elif basis == "other files" and (c["dates_affected"] or c["day_votes"] or c["month_votes"]):
        why = split if c["day_votes"] or c["month_votes"] else "no date shows the day/month order"
        text = f"{c['file']}: {why}. "
        text += f"{size}, " + ("was" if c["dates_affected"] == 1 else "were") + \
            f" read {way}, as in {', '.join(c['from_files'])}. If that is wrong, set \"{key}\" in the config." \
            if c["dates_affected"] else "Each was read the one way it can be."
    elif basis == "undecided" and not c["dates_affected"]:
        text = (f"{c['file']}: some dates are written day first ({c['day_votes']}) and some month first ({c['month_votes']}). "
                "Each can be read only one way, so all were read.")
    elif basis == "undecided":
        text = f"{c['file']}: {split}, so the day/month order can't be decided, and no other file settles it. "
        text += f"It would change {size}. {fix}" if c["withhold"] else \
            f"{size}, {'was' if c['dates_affected'] == 1 else 'were'} assumed to be {way}. {fix}"
    elif basis == "assumed" and c["dates_affected"]:
        text = f"{c['file']}: no date shows the day/month order, so {size}, " \
               f"{'was' if c['dates_affected'] == 1 else 'were'} assumed to be {way}. {fix}"
    elif n and basis in ("stated", "majority"):
        why = "as set in the config" if basis == "stated" else f"{max(c['day_votes'], c['month_votes'])} show it"
        text = f"{c['file']}: dates are read {way} ({why})."
        if c["columns_withheld"]:
            text += f" {_count(n, 'date')} {'is' if n == 1 else 'are'} impossible in that order, more than 5% of " \
                    f"{', '.join(c['columns_withheld'])}, so what rests on {'it' if len(c['columns_withheld']) == 1 else 'them'} " \
                    f"is not assessed. The columns may be written in different orders: \"{key}\": \"auto\" reads each its own way."
    if n:
        text = (text or f"{c['file']}:") + " Not real dates" + (" in that order" if basis in ("stated", "majority") else "") + \
            ", left unread: " + listed(c) + "."
    return text


def listed(c, limit=20):
    """The unread dates one by one: 25/03/2026 (close_date, row 7)."""
    some = ", ".join(f"{x['value']} ({x['column']}, row {x['row']})" for x in c["unread"][:limit])
    more = len(c["unread"]) - limit
    return some + (f" and {more} more" if more > 0 else "")


def first(checks):
    """Checks in the order a reader needs them: guesses on top, then what other files settled, then the rest."""
    rank = {"undecided": 0, "assumed": 1, "other files": 2, "columns": 3}
    return sorted((c for c in checks if c["note"]), key=lambda c: rank.get(c["basis"], 4))


def public(c):
    """The check for a JSON summary."""
    return {k: c[k] for k in ("file", "order", "basis", "day_votes", "month_votes", "rows", "rows_unread", "dates_affected",
                              "rows_affected", "column_orders", "from_files", "columns_withheld", "withhold", "unread")}


def problem(stated):
    """A message when the config value isn't one of the orders, else None."""
    return None if stated in ORDERS or stated is None else 'date_order must be "dmy", "mdy" or "auto"'
