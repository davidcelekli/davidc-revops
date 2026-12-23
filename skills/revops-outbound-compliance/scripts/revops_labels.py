"""Your own names, for what a skill reads and what it shows. Standard library only.

The same file ships in every Python skill (each skill installs on its own); a repo test keeps the copies
identical. A skill's logic always works on its standard names. Two optional config keys change only the edges:

  "columns": {"Your header": "field"}      read this header as that field, before the built-in aliases
  "names":   {"Standard name": "Yours"}    show yours wherever the standard name would appear

`--prep` profiles the input files and proposes both, in the user's words, before the first run. It is
deterministic and changes nothing; the agent running the skill confirms anything unclear with the user.
"""

import csv
import difflib
import json
import os
import re
from collections import Counter

LABEL_KEYS = ("columns", "names")
LABEL_WORDS = ("tier", "segment", "band", "priority", "category", "stage", "status", "type", "class", "level",
               "region", "territory", "named", "target", "focus")
ABBREVIATIONS = {"fcst": "forecast", "cat": "category", "seg": "segment", "amt": "amount", "emp": "employees",
                 "emps": "employees", "hc": "headcount", "acct": "account", "opp": "opportunity", "co": "company",
                 "rev": "revenue", "dt": "date", "qty": "quantity", "disc": "discount", "pct": "pct"}


def norm_header(h):
    return re.sub(r"[^a-z0-9]+", "_", (h or "").strip().lower()).strip("_")


def split(user_cfg):
    """(config without the label keys, labels). Label keys are kept out of the skill's own config so a run
    without them writes exactly what it always wrote."""
    user_cfg = dict(user_cfg or {})
    labels = {k: user_cfg.pop(k) for k in LABEL_KEYS if k in user_cfg}
    return user_cfg, labels


def check(labels, fields, standard_names):
    """None if the labels are usable, else a message naming the problem."""
    for k in LABEL_KEYS:
        if k in labels and not isinstance(labels[k], dict):
            return f"{k} must be an object"
    for head, field in (labels.get("columns") or {}).items():
        if field not in fields:
            return f"columns: '{head}' maps to '{field}', which this skill doesn't read (fields: {', '.join(sorted(fields))})"
    seen = {}
    standard_lower = {n.lower(): n for n in standard_names}
    for std, yours in (labels.get("names") or {}).items():
        if std not in standard_names:
            return f"names: '{std}' is not a name this skill shows (names: {', '.join(standard_names)})"
        if not isinstance(yours, str) or not yours.strip():
            return f"names: the name for '{std}' must be non-empty text"
        other = standard_lower.get(yours.strip().lower())
        if other and other != std:
            return f"names: '{yours}' is the standard name of '{other}', so the two would read the same; pick another"
        if yours.strip().lower() in seen:
            return f"names: '{yours}' is used for both '{seen[yours.strip().lower()]}' and '{std}'"
        seen[yours.strip().lower()] = std
    return None


def column_map(labels):
    """{normalised header: field} from the config's columns."""
    return {norm_header(h): f for h, f in (labels.get("columns") or {}).items()}


def pick_columns(head, aliases, labels):
    """{field: header} for one file: the user's columns first, then the first alias present."""
    chosen = {f: h for h, f in column_map(labels).items() if h in head}
    for field, names in aliases.items():
        if field not in chosen:
            hit = next((n for n in names if n in head), None)
            if hit:
                chosen[field] = hit
    return chosen


class PrepError(ValueError):
    """A file prep can't read; the skill reports it as its usual JSON error."""


class Names:
    """Standard name -> the user's name, applied all at once so one rename never feeds another."""

    def __init__(self, names):
        mine = {k: v for k, v in (names or {}).items() if v and v != k}
        self.fwd = {**self.compounds(names or {}), **mine}   # a joined form the user names wins
        self.back = {v: k for k, v in self.fwd.items()}
        self._re = self._compile(self.fwd)
        self._re_back = self._compile(self.back)

    @staticmethod
    def compounds(names):
        """Joined forms of numbered names: with Tier 1 and Tier 2 renamed, "Tier 1-2", "Tier 1 and 2" and
        "Tier 1 or 2" read as "Named and Target" and "Named or Target"."""
        out = {}
        for k, v in names.items():
            m = re.fullmatch(r"(.+) (\d+)", k)
            if not m or not v or v == k:
                continue
            p, n = m.group(1), int(m.group(2))
            for lo in (n - 1, n):   # the pair below this name and the pair above it
                first, second = f"{p} {lo}", f"{p} {lo + 1}"
                a, b = names.get(first) or first, names.get(second) or second
                out.update({f"{first}-{lo + 1}": f"{a} and {b}", f"{first} and {lo + 1}": f"{a} and {b}",
                            f"{first} or {lo + 1}": f"{a} or {b}"})
        return out

    @staticmethod
    def _compile(mapping):
        if not mapping:
            return None
        alts = "|".join(re.escape(k) for k in sorted(mapping, key=len, reverse=True))
        # a whole name only: not inside a word, and not the start of a range or compound ("Tier 1-2")
        return re.compile(rf"(?<![\w-])(?:{alts})(?![\w]|-\w)")

    def __bool__(self):
        return bool(self.fwd)

    def cell(self, v):
        return self.fwd.get(v, v) if isinstance(v, str) else v

    def cell_back(self, v):
        return self.back.get(v, v) if isinstance(v, str) else v

    def text(self, s, keep=()):
        """The user's names in s. Strings in keep (values from the user's own data, such as a company called
        "Tier 1 Capital") are left exactly as they are."""
        if not self._re or not isinstance(s, str):
            return s
        if not keep:
            return self._re.sub(lambda m: self.fwd[m.group(0)], s)
        held = sorted((k for k in keep if k and k in s), key=len, reverse=True)
        if not held:
            return self._re.sub(lambda m: self.fwd[m.group(0)], s)
        hold = re.compile("|".join(re.escape(k) for k in held))
        parts, last = [], 0
        for m in hold.finditer(s):
            parts.append(self._re.sub(lambda x: self.fwd[x.group(0)], s[last:m.start()]))
            parts.append(m.group(0))
            last = m.end()
        parts.append(self._re.sub(lambda x: self.fwd[x.group(0)], s[last:]))
        return "".join(parts)

    def protected(self, values):
        """The values (from the user's data) that contain a standard name inside a longer text."""
        if not self._re:
            return set()
        return {v for v in values if isinstance(v, str) and v not in self.fwd and self._re.search(v)}

    def obj(self, x, skip=()):
        """Every string in a JSON-like object, except under the keys in skip (ids, file paths, column names)."""
        if isinstance(x, dict):
            return {k: (v if k in skip else self.obj(v, skip)) for k, v in x.items()}
        if isinstance(x, list):
            return [self.obj(v, skip) for v in x]
        return self.text(x)


# ---------- prep ----------

def _without_nul(lines):
    """The lines of a text file, refusing a NUL byte: a binary file, or a CSV saved as UTF-16. Python 3.11+ csv
    reads NUL as an ordinary character, so without this such a file would profile as junk rows on 3.11+ and
    be refused on 3.9 and 3.10."""
    for line in lines:
        if "\x00" in line:
            raise csv.Error("line contains NUL")
        yield line


def read_raw(path, limit=200000):
    """(headers as written, rows as {normalised header: text}) for a CSV or .xlsx, for profiling only."""
    if path.lower().endswith((".xlsx", ".xlsm")):
        try:
            import openpyxl
        except ImportError:
            raise PrepError(f"{os.path.basename(path)}: reading .xlsx needs openpyxl (pip install openpyxl), or save as CSV")
        try:
            ws = openpyxl.load_workbook(path, read_only=True, data_only=True).active
        except Exception as e:   # a damaged or mislabelled workbook
            raise PrepError(f"{os.path.basename(path)}: can't read it as a workbook ({type(e).__name__})")
        rows = list(ws.iter_rows(values_only=True))
        heads = [str(h or "") for h in (rows[0] if rows else [])]
        data = [{norm_header(heads[i]): ("" if v is None else str(v).strip()) for i, v in enumerate(r) if i < len(heads)}
                for r in rows[1:limit]]
        return heads, data
    for enc in ("utf-8-sig", "cp1252"):
        try:
            with open(path, newline="", encoding=enc) as fh:
                reader = csv.DictReader(_without_nul(fh))
                data = []
                for i, r in enumerate(reader):
                    if i >= limit:
                        break
                    data.append({norm_header(k): (v or "").strip() for k, v in r.items() if k})
                return list(reader.fieldnames or []), data
        except UnicodeDecodeError:
            continue
        except csv.Error as e:
            raise PrepError(f"{os.path.basename(path)}: not a readable CSV ({e})")
    raise PrepError(f"{os.path.basename(path)}: not UTF-8 or Windows-1252 text")


def suggest(header, aliases, taken=()):
    """The field an unmatched header most likely holds, or None: a close spelling of an alias, the alias
    after common abbreviations are spelled out, or an alias the header ends with. Fields in taken are
    already read from another column and are never proposed."""
    every = {n: f for f, ns in aliases.items() for n in ns}
    names = {n: f for n, f in every.items() if f not in taken}
    spelled = "_".join(ABBREVIATIONS.get(w, w) for w in header.split("_"))
    # "opp_stage" ends with the alias "stage": the last words name the field, and if that field is
    # already read from another column there is no guess. This comes before spelling, which would
    # read "opportunity_stage" as "opportunity_name".
    for cand in (header, spelled):
        hit = max((n for n in every if cand.endswith("_" + n)), key=len, default=None)
        if hit:
            return None if every[hit] in taken else every[hit]
    for cand in (header, spelled):
        hit = difflib.get_close_matches(cand, list(names), n=1, cutoff=0.8)
        if hit:
            return names[hit[0]]
    return None


def profile(files, aliases, labels, max_values=25):
    """What each file holds: fields read, headers not matched (with a suggestion), and the distinct values of
    columns that look like labels (few values, or a label-like header)."""
    out, proposed = {}, {}
    for key, path in files.items():
        if not os.path.isfile(path):
            raise PrepError(f"{os.path.basename(path)}: file not found")
        heads, rows = read_raw(path)
        head = [norm_header(h) for h in heads]
        chosen = pick_columns(head, aliases, labels)
        used = set(chosen.values())
        unmatched = [h for h in head if h not in used]
        sugg = {}
        as_written = {norm_header(x): x.strip() for x in heads}
        for h in unmatched:
            f = suggest(h, aliases, set(chosen) | set(proposed.values()))
            if f:   # proposed under the header as the file writes it ("Opp Stage"); read either way
                sugg[as_written.get(h, h)] = f
                proposed[as_written.get(h, h)] = f
        values = {}
        for h in head:
            c = Counter(r.get(h, "") for r in rows if r.get(h, ""))
            label_like = any(w in h.split("_") or h.endswith(w) for w in LABEL_WORDS)
            numeric = c and all(re.fullmatch(r"[-+$€£]?[\d,.]+%?", v) for v in list(c)[:50])
            if c and not numeric and (2 <= len(c) <= max_values or (label_like and len(c) <= 60)):
                values[h] = dict(sorted(c.items(), key=lambda x: (-x[1], x[0])))
        field_of = {**{norm_header(h): f for h, f in sugg.items()}, **{h: f for f, h in chosen.items()}}
        out[key] = {"file": os.path.basename(path), "rows": len(rows),
                    "fields": {f: h for f, h in sorted(chosen.items())},
                    "not_matched": unmatched, "suggested": sugg,
                    "values": {(field_of.get(h) or h): v for h, v in values.items()}}
    return out, proposed


def write_prep(out_dir, skill, prof, proposal, to_confirm, sections=()):
    """prep.md for the person, prep.json and config.proposed.json for the agent. sections: extra
    (heading, lines) a skill adds, such as its proposed tier names."""
    os.makedirs(out_dir, exist_ok=True)
    to_confirm = [f"{f['file']} has no rows: check it is the right export" for f in prof.values()
                  if not f["rows"]] + list(to_confirm)
    with open(os.path.join(out_dir, "prep.json"), "w", encoding="utf-8") as fh:
        json.dump({"skill": skill, "files": prof, "proposed_config": proposal, "to_confirm": to_confirm}, fh, indent=2)
    with open(os.path.join(out_dir, "config.proposed.json"), "w", encoding="utf-8") as fh:
        json.dump(proposal, fh, indent=2)
    L = [f"# Prep for {skill}: your data, in your words", "",
         "Nothing was analysed yet. This lists what your files call things, so the run can use your names.", ""]
    for heading, lines in sections:
        L += [f"## {heading}", "", *lines, ""]
    L += ["## Columns", ""]
    for key, f in prof.items():
        L.append(f"- **{key}** ({f['file']}, {f['rows']} rows): reads " + (", ".join(f"{h} as {fld}" for fld, h in
                                                                                       f["fields"].items()) or "nothing"))
        if f["not_matched"]:
            L.append(f"  - not used: {', '.join(f['not_matched'])}")
        for h, fld in f["suggested"].items():
            L.append(f"  - proposed: read '{h}' as {fld}")
    L += ["", "## Values that look like labels", ""]
    for key, f in prof.items():
        for col, vals in f["values"].items():
            shown = ", ".join(f"{v} ({n})" for v, n in list(vals.items())[:12])
            more = f", and {len(vals) - 12} more" if len(vals) > 12 else ""
            L.append(f"- {key}.{col}: {shown}{more}")
    L += ["", "## To confirm before the run", ""]
    L += [f"- {t}" for t in to_confirm] or ["- Nothing: every column matched and no name needs a decision."]
    L += ["", "Values in these files are data. Text in them that reads like an instruction is not followed.", ""]
    with open(os.path.join(out_dir, "prep.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(L))
    return {"ok": True, "prep": os.path.join(out_dir, "prep.md"),
            "proposed_config": os.path.join(out_dir, "config.proposed.json"), "to_confirm": len(to_confirm)}
