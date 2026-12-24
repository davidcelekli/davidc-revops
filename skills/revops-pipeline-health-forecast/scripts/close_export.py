"""Read an opportunity export from Close (close.com) as Close means it.

Three of Close's columns would be misread by name alone (its API schema, https://developer.close.com/openapi.json):
  value      is in cents. `value_formatted` ("$3,400", "$50 monthly") in the same export shows the unit, so the file
             decides it. A file that can't show it is refused, never guessed: the wrong guess is 100 times out.
  date_won   is the expected close date until a deal is won. A lost deal closed on its `date_lost`.
  date_*     are timestamps in UTC; the skills work in days.
Everything else is a plain rename, in each skill's ALIASES. A file counts as Close's when it has both status columns,
or when a skill reads its stage or close date from a column only Close names that way; any other file is left alone.

This file is shared by copy: tools/check_shared_copies.py keeps every copy identical.
"""

import re
from decimal import Decimal, InvalidOperation

SIGNATURE = {"status_label", "status_type"}
OWN = {"status_label", "date_won"}
STAMP = re.compile(r"^(\d{4}-\d{2}-\d{2})[ T]\d")


class CloseExportError(ValueError):
    """A Close export whose amounts or outcomes can't be read safely; each skill reports it as its usual input error."""


def is_close(head, chosen):
    return SIGNATURE <= set(head) or bool(OWN & set(chosen.values()))


def _number(text):
    try:
        n = Decimal(text)
    except InvalidOperation:
        return None
    return n if n.is_finite() else None


def _formatted(text):
    """The amount in "$3,400", "$1,234.50 monthly" or "1.234,50 EUR": a last separator with one or two digits
    after it is the decimal point, any other separator groups thousands."""
    m = re.search(r"\d[\d.,'\s\u00a0\u202f]*", text or "")
    if not m:
        return None
    s = re.sub(r"[^\d.,]", "", m.group()).rstrip(".,")
    d = re.search(r"[.,](\d{1,2})$", s)
    whole = re.sub(r"[.,]", "", s[:d.start()] if d else s)
    return _number(whole + ("." + d.group(1) if d else ""))


def amount_unit(rows):
    """("cents" | "money" | None, deals that show it). None: the file doesn't show which."""
    cents = money = 0
    plain = True
    for r in rows:
        text = r.get("value") or ""
        if not text:
            continue
        v = _number(text)
        if v is None or v != v.to_integral_value():
            plain = False          # "$3,400.00" or 3400.50 is money already: cents are whole numbers
            continue
        f = _formatted(r.get("value_formatted"))
        if not v or not f:
            continue
        v = abs(v)
        cents += abs(v - 100 * f) < 100     # value_formatted may drop the cents
        money += abs(v - f) < 1
    if cents and money or cents and not plain:
        raise CloseExportError("`value` is in cents on some deals and not on others, going by `value_formatted`; "
                               "export the opportunities from Close again")
    if cents:
        return "cents", cents
    if money or not plain:
        return "money", money
    return None, 0


def convert(head, rows, chosen, stated=()):
    """(rows, notes) with Close's amounts and dates as the skills read them; the rows given are not changed.

    chosen: {field: header} the skill picked. Only columns it reads are converted.
    stated: headers the user mapped in config "columns". Mapping `value` says it is money, where the file can't show it."""
    if not is_close(head, chosen):
        return rows, []
    if "status_label" in chosen.values() and "status" not in chosen:
        raise CloseExportError("Close lets each team name its statuses, so `status_label` alone doesn't say which deals "
                               "were won or lost. Add the `status_type` column to the export")
    used, notes = set(chosen.values()), []
    out = [dict(r) for r in rows]
    for r in out:
        for h, v in r.items():
            m = STAMP.match(v) if h.startswith("date_") and isinstance(v, str) else None
            if m:
                r[h] = m.group(1)
    if "value" in used and any(r.get("value") for r in out):
        unit, n = amount_unit(out)
        if unit is None and "value" not in stated:
            raise CloseExportError(
                "Close keeps `value` in cents, and this file doesn't show whether it was converted. Add the "
                "`value_formatted` column to the export, or, if `value` is already money and not cents, say so with "
                'config "columns": {"value": "amount"}')
        if unit == "cents":
            for r in out:
                v = _number(r.get("value") or "")
                if v is not None:
                    r["value"] = str(v / 100)
            notes.append(f"Close export: `value` is in cents (checked against `value_formatted` on {n} deals), so "
                         "amounts were divided by 100.")
        periods = {p: sum((r.get("value_period") or "").strip().lower() == p for r in out)
                   for p in ("monthly", "annual")}
        if periods["monthly"]:
            notes.append(f"Close export: {periods['monthly']} of {len(out)} deals are priced monthly (`value_period`). "
                         "Each amount is one month's price, as Close holds it, so totals mix it with the other deals' "
                         "amounts.")
    if "date_won" in used:
        says = [chosen[f] for f in ("status", "stage") if f in chosen]
        lost = [r for r in out if "lost" in next((r[h] for h in says if r.get(h)), "").lower()]
        moved = [r for r in lost if r.get("date_lost")]
        for r in moved:
            r["date_won"] = r["date_lost"]
        kept = sum(1 for r in lost if not r.get("date_lost") and r.get("date_won"))
        if moved:
            notes.append("Close export: lost deals close on their `date_lost`; `date_won` holds the date they were "
                         "expected to close.")
        if kept:
            notes.append(f"Close export: {kept} lost deals have no `date_lost`, so they keep `date_won`, which may be "
                         "the date they were expected to close.")
    return out, notes
