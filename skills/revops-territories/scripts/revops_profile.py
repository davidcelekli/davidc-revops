#!/usr/bin/env python3
"""Tailor a skill's report to the company's profile. Standard library only.

Shared by copy: every RevOps skill that takes --profile carries an identical copy of this file and of
case_match.py (tools/check_shared_copies.py fails when one drifts). Each skill installs on its own, so the
wiki it draws on comes with it as references/profile-guidance.json, built from revops-complete-audit's
wiki by tools/build_profile_guidance.py: the wiki failure modes the skill's checks evidence, each with
what the wiki says for each segment and its worked cases.

A profile is the audit's profile.json shape ({"company", "segments": {axis: slug or [slugs]}, ...}) or
revops-renewals' own shape ({"pricing", "motion", "segment", "product", ...}), mapped onto the same axes.
An axis the profile leaves out stays out, and a value with no single matching segment is dropped and
named: nothing is guessed. With a profile, `apply` puts a "For a company like this" section at the top
of the skill's report.md and writes profile_tailoring.json. It picks and orders wiki text; the agent
writes the final adaptation (see the skill's SKILL.md), so the section never claims an exact fit.
"""
import csv
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # its sibling, also under python -I
import case_match  # noqa: E402

# slug -> (axis, title), as the wiki's segment pages define them (complete-audit tests check this table
# against its audit kit, and these aliases against case_match.AXIS_ALIASES).
SEGMENTS = {
    "early-stage": ("size", "Early-stage"), "smb": ("size", "Small business (SMB)"),
    "mid-market": ("size", "Mid-market"), "enterprise": ("size", "Enterprise"),
    "field-sales": ("motion", "Field sales"), "inside-sales": ("motion", "Inside sales"),
    "plg": ("motion", "Product-led growth (PLG)"), "partner-channel": ("motion", "Partner and channel"),
    "hybrid-motion": ("motion", "Hybrid motion"),
    "seat-subscription": ("model", "Seat subscription"), "usage-based": ("model", "Usage-based"),
    "hybrid-pricing": ("model", "Hybrid pricing"), "transactional": ("model", "Transactional"),
    "marketplace": ("model", "Two-sided marketplace"), "services-heavy": ("model", "Services-heavy"),
    "software-platform": ("offering", "Software platform"), "api-product": ("offering", "API product"),
    "data-product": ("offering", "Data product"), "physical-product": ("offering", "Physical product"),
    "professional-services": ("offering", "Professional services"),
    "complex-deal": ("complexity", "Complex deals"), "simple-deal": ("complexity", "Simple deals"),
    "sensitive-data": ("data-sensitivity", "Sensitive data"),
    "low-data-sensitivity": ("data-sensitivity", "Low data sensitivity"),
    "horizontal-saas": ("market-focus", "Horizontal SaaS"), "vertical-saas": ("market-focus", "Vertical SaaS"),
}
SEG_AXIS = {s: a for s, (a, _) in SEGMENTS.items()}
TITLES = {s: t for s, (_, t) in SEGMENTS.items()}
BY_TITLE = {t.lower(): s for s, t in TITLES.items()}

# Keys the audit's profile.json may carry (run_audit.py PROFILE_KEYS); only company and segments are read here.
AUDIT_KEYS = {"company", "segments", "skip_questions", "notes", "fiscal_year_start_month", "revenue_unit",
              "schema_version", "facts", "data"}
INTAKE_KEYS = {"schema_version", "facts", "data"}   # schema/company-profile.schema.json, read by revops_columns.py
# revops-renewals' own profile dimensions -> segment slugs. A value missing here has no single segment
# ("sales-led" may be field or inside sales; "application" and "infrastructure" name no offering page),
# so it is left out and named rather than guessed.
RENEWALS_MAP = {
    "pricing": {"seat": "seat-subscription", "usage": "usage-based", "hybrid": "hybrid-pricing",
                "services-heavy": "services-heavy", "marketplace": "marketplace"},
    "motion": {"plg": "plg", "hybrid": "hybrid-motion"},
    "segment": {"smb": "smb", "mid-market": "mid-market", "enterprise": "enterprise"},
    "product": {"api": "api-product", "data": "data-product"},
}
RENEWALS_KEYS = set(RENEWALS_MAP) | {"key_integrations", "success_milestones", "signals", "weights",
                                     "contraction_share", "expansion_owner", "segments"}

MAX_LINES = 4      # pack default: "for a company like this" lines at the top of a report
MAX_CASES = 2      # pack default: closest worked cases shown
OUT_FILE = "profile_tailoring.json"
SECTION = "## For a company like this"


class ProfileError(ValueError):
    def __init__(self, errors):
        self.errors = list(errors)
        super().__init__("; ".join(self.errors))


def is_audit_shape(raw):
    """True for the audit's shape: "segments" maps axes to slugs. revops-renewals' own "segments" maps
    customer-segment names to objects, so the value type tells the two apart. A null axis is allowed, as
    revops-complete-audit allows it: read() leaves it out like an axis that is not given."""
    segs = raw.get("segments") if isinstance(raw, dict) else None
    return isinstance(segs, dict) and bool(segs) and all(
        v is None or isinstance(v, str) or (isinstance(v, list) and all(x is None or isinstance(x, str) for x in v))
        for v in segs.values())


def segment_slug(value):
    """The slug for a segment named the ways the audit accepts it: its slug, its title or its page path
    ("segments/mid-market.md"). Anything else comes back as given, for the error to name."""
    text = str(value).strip()
    low = text.lower()
    if low in SEG_AXIS:
        return low
    if low in BY_TITLE:
        return BY_TITLE[low]
    path = text.lstrip("/")
    if path.startswith("segments/") and path.endswith(".md") and path[len("segments/"):-3] in SEG_AXIS:
        return path[len("segments/"):-3]
    return value


def read(raw):
    """{company, shape, client: {axis: [slugs]}, dropped: [text], not_given: [axes]} from a profile object.
    Raises ProfileError with every problem found. An audit profile whose segments are all unknown (null) is
    valid, as the audit takes it: its client is empty and apply() then leaves the run untailored."""
    if not isinstance(raw, dict):
        raise ProfileError(["profile: must be a JSON object"])
    raw = {k: v for k, v in raw.items() if k not in INTAKE_KEYS}   # the intake's own keys, read by revops_columns
    dropped = []
    if is_audit_shape(raw):
        shape = "audit"
        errors = ["profile: unknown key %r (allowed: %s)" % (k, ", ".join(sorted(AUDIT_KEYS)))
                  for k in sorted(set(raw) - AUDIT_KEYS)]
        # as the audit reads it: a null or empty value (or list item) is an axis not given
        segs = {}
        for k, v in raw["segments"].items():
            vals = [segment_slug(x) for x in case_match.as_list(v) if x not in (None, "")]
            if vals:
                segs[k] = vals
        client, seg_errors = case_match.client_from_segments(segs, SEG_AXIS) if segs else ({}, [])
        errors += seg_errors
        if raw.get("company") is not None and not isinstance(raw.get("company"), str):
            errors.append("profile: 'company' must be text")
        if errors:
            raise ProfileError(errors)
    elif set(raw) & set(RENEWALS_MAP):
        shape = "renewals"
        unknown = sorted(set(raw) - RENEWALS_KEYS)
        if unknown:
            raise ProfileError(["profile: unknown key %r" % k for k in unknown])
        client = {}
        for key, table in RENEWALS_MAP.items():
            for v in case_match.as_list(raw.get(key)):
                slug = table.get(str(v).strip().lower())
                if slug:
                    client.setdefault(SEG_AXIS[slug], set()).add(slug)
                else:
                    dropped.append("%s %r has no single matching segment, so it is left out" % (key, v))
    else:
        raise ProfileError(["profile: give \"segments\" as {axis: segment}, such as {\"size\": \"mid-market\"} "
                            "(axes: %s)" % ", ".join(case_match.AXES)])
    if not client and shape == "renewals":
        raise ProfileError(["profile: no segment could be read from it" + (" (%s)" % "; ".join(dropped) if dropped
                                                                           else "")])
    company = raw.get("company") if shape == "audit" else None
    return {"company": (company or "").strip() or None, "shape": shape,
            "client": {a: sorted(client[a]) for a in case_match.AXES if a in client},
            "dropped": dropped, "not_given": [a for a in case_match.AXES if a not in client]}


def load(path):
    """read() on a JSON file. Raises ProfileError."""
    try:
        with open(path, encoding="utf-8") as fh:
            raw = json.load(fh)
    except (OSError, ValueError) as e:
        raise ProfileError(["profile: cannot read %s (%s)" % (os.path.basename(str(path)), e)])
    return read(raw)


def describe(profile):
    """"Acme: Mid-market; Inside sales / Product-led growth (PLG); ..." for the report's first line."""
    bits = ["%s %s" % (case_match.AXIS_LABEL[a], " / ".join(TITLES[s] for s in vals))
            for a, vals in profile["client"].items()]
    return "%s%s" % ("%s: " % profile["company"] if profile.get("company") else "", "; ".join(bits))


# ---------------------------------------------------------------- which checks fired in this run

_FILTER_PART_RE = re.compile(r"^([^[\]]+)\[([^=\]]+)=([^\]]+)\]$")


def _match(value, want):
    value = "" if value is None else str(value)
    for w in (want if isinstance(want, list) else [want]):
        w = str(w)
        if value == w or (w.endswith("*") and value.startswith(w[:-1])):
            return True
    return False


def _json_get(obj, path):
    cur = obj
    for part in path.split(".") if path else []:
        m = _FILTER_PART_RE.match(part)
        if m:
            key, fld, want = m.groups()
            if not isinstance(cur, dict) or not isinstance(cur.get(key), list):
                return None, False
            cur = next((x for x in cur[key] if isinstance(x, dict) and str(x.get(fld)) == want), None)
            if cur is None:
                return None, False
        elif isinstance(cur, dict) and part in cur:
            cur = cur[part]
        elif isinstance(cur, list) and part.isdigit() and int(part) < len(cur):
            cur = cur[int(part)]
        else:
            return None, False
    return cur, True


def _positive(v):
    if isinstance(v, bool):
        return v
    if isinstance(v, (int, float)):
        return v > 0
    return isinstance(v, (list, dict)) and len(v) > 0


def fired(out_dir, loc, cache=None):
    """True when the skill's output in out_dir shows the check found something (the same locate rules as
    revops-complete-audit's skill registry: csv rows matching, a positive json value, json_list items)."""
    cache = {} if cache is None else cache
    path = os.path.join(out_dir, loc["file"])
    if not os.path.isfile(path):
        return False
    try:
        if path not in cache:
            with open(path, encoding="utf-8-sig", newline="") as fh:
                cache[path] = list(csv.DictReader(fh)) if loc["kind"] == "csv" else json.load(fh)
    except (OSError, ValueError, csv.Error):
        return False
    data = cache[path]
    if loc["kind"] == "csv":
        return any(all(_match(r.get(c), w) for c, w in loc.get("match", {}).items()) for r in data)
    v, ok = _json_get(data, loc.get("path", ""))
    if loc["kind"] == "json":
        return ok and (v == loc["equals"] if "equals" in loc else _positive(v))
    return ok and isinstance(v, list) and any(
        isinstance(x, dict) and all(_match(x.get(c), w) for c, w in loc.get("match", {}).items()) for x in v)


# ---------------------------------------------------------------- tailoring

def tailor(profile, guidance, out_dir=None):
    """What goes at the top of the report: the wiki's lines for this company's segments, for the failure
    modes this run found first, and the closest worked cases with why they apply and what differs."""
    client = {a: set(v) for a, v in profile["client"].items()}
    cache = {}
    fms = guidance.get("failure_modes", [])
    found = [f for f in fms if out_dir and any(fired(out_dir, c, cache) for c in f.get("checks", []))]
    def own(f):
        return [dict(x, page=f["page"], page_title=f["title"]) for x in case_match.for_profile(
            client, [(y["segments"], y["text"]) for y in f.get("by_segment", [])])]

    def area(f):
        xs = [dict(x, page=a["page"], page_title=a["title"]) for a in f.get("areas", []) for x in case_match.for_profile(
            client, [(y["segments"], y["text"]) for y in a.get("by_segment", [])])]
        return sorted(xs, key=lambda x: -len(x["segments"]))

    # each failure mode's own page before its areas' pages, and what this run found before the rest
    rest = [f for f in fms if f not in found]
    lines, seen = [], set()
    for group, pick in ((found, own), (found, area), (rest, own), (rest, area)):
        for f in group:
            for x in pick(f):
                if x["text"] not in seen:
                    seen.add(x["text"])
                    lines.append(dict(x, failure_mode=f["title"], found=f in found))
    cases_info = guidance.get("cases", {})
    pool, picked = [], set()
    for f in (found or fms):
        for p in f.get("cases", []):
            if p in picked or p not in cases_info:
                continue
            picked.add(p)
            c = cases_info[p]
            pool.append({"path": p, "title": c["title"], "profile": c.get("profile", {}),
                         "transfer": c.get("transfer", {}), "failure_mode": f["title"]})
    closest, _ = case_match.split(client, pool, lead=MAX_CASES)
    cases = [{"path": c["path"], "title": c["title"], "failure_mode": c["failure_mode"],
              "case_profile": case_match.describe(c["profile"], TITLES), "match": c["score"],
              "why": case_match.why_line(c, TITLES), "differs": case_match.differs_line(c, TITLES)}
             for c in closest]
    adapted = []
    if found:
        names = [f["title"] for f in found]
        adapted.append("Led with the wiki failure modes this run found (%s%s)." % (
            ", ".join(names[:4]), " and %d more" % (len(names) - 4) if len(names) > 4 else ""))
    else:
        adapted.append("This run found none of the wiki failure modes its checks map to, so the lines follow the "
                       "wiki's order of those failure modes.")
    shown = lines[:MAX_LINES]
    if shown:
        adapted.append("Kept %d of %d wiki lines that name this company's segments; left out lines that name only "
                       "other segments." % (len(shown), len(lines)))
    else:
        adapted.append("The wiki has no line for this company's segments on these failure modes.")
    if cases:
        adapted.append("Picked the closest worked case%s by shared profile axes (size and pricing model weigh most)."
                       % ("s" if len(cases) > 1 else ""))
    elif pool:
        adapted.append("No worked case shares an axis with this profile, so none is called closest.")
    if profile["not_given"]:
        adapted.append("Not matched on %s: the profile does not give %s." % (
            ", ".join(case_match.AXIS_LABEL[a] for a in profile["not_given"]),
            "it" if len(profile["not_given"]) == 1 else "them"))
    adapted += ["From the renewals profile: %s." % d for d in profile.get("dropped", [])]
    return {"profile": {k: profile[k] for k in ("company", "shape", "client", "not_given", "dropped")},
            "profile_line": describe(profile), "skill": guidance.get("skill"),
            "found": [f["title"] for f in found], "lines": shown, "cases": cases, "adapted": adapted,
            "note": "The wiki's guidance chosen and ordered for this profile; the final adaptation is the "
                    "reader's or agent's to write."}


def render(result):
    """The report section, in plain Markdown. Wiki pages are named by title (paths are in profile_tailoring.json):
    a report names no file."""
    out = [SECTION, "", "Profile: %s." % result["profile_line"], ""]
    if result["lines"]:
        out.append("What the RevOps wiki says for companies like this%s:" % (
            ", for what this run found first" if result["found"] else ""))
        out.append("")
        for x in result["lines"]:
            where = "" if x["page_title"] == x["failure_mode"] else "; wiki page %s" % x["page_title"]
            out.append("- %s (%s%s%s): %s" % (
                x["failure_mode"], ", ".join(TITLES.get(s, s) for s in x["segments"]),
                "; found in this run" if x["found"] else "", where, x["text"]))
        out.append("")
    for c in result["cases"]:
        out.append("Closest worked case for %s: %s (%s). Why it applies: %s What differs: %s" % (
            c["failure_mode"], c["title"], c["case_profile"] or "no profile on the page",
            c["why"] or "the page gives no transfer notes.", c["differs"] or "no known difference on the profile's axes."))
        out.append("")
    out.append("What was adapted: %s %s" % (" ".join(result["adapted"]), result["note"]))
    out.append("")
    return "\n".join(out) + "\n"


def guidance_path(script_file):
    return os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(script_file))), "references",
                        "profile-guidance.json")


def apply(profile, out_dir, script_file, report="report.md"):
    """Tailor the run in out_dir: the section goes under report.md's title, and profile_tailoring.json beside it.
    script_file is the calling skill's script (its references/ folder holds the guidance). A profile that
    names no segment changes nothing: the run stays as it is without --profile, and None is returned."""
    if not profile["client"]:
        return None
    with open(guidance_path(script_file), encoding="utf-8") as fh:
        guidance = json.load(fh)
    result = tailor(profile, guidance, out_dir)
    section = render(result)
    rp = os.path.join(out_dir, report)
    if os.path.isfile(rp):
        with open(rp, encoding="utf-8") as fh:
            text = fh.read()
        head, sep, rest = text.partition("\n") if text.startswith("# ") else ("", "", text)
        text = (head + "\n\n" + section + rest.lstrip("\n")) if sep else (section + text)
        with open(rp, "w", encoding="utf-8") as fh:
            fh.write(text)
    with open(os.path.join(out_dir, OUT_FILE), "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=2, sort_keys=True)
        fh.write("\n")
    return result


def checked(path, error=ProfileError):
    """load(path) for a skill's --profile, checked before any work: a problem raises `error` (the skill's own
    input error) so it reaches the user the way the skill reports every input error. None without a path."""
    if not path:
        return None
    try:
        return load(path)
    except ProfileError as e:
        raise error(str(e))



def run_main(main, argv, script_file, fail):
    """A skill's main(argv) with --profile: the profile is checked before main runs (a problem goes to
    fail(message), the skill's own JSON error, and main does not run), and once main has written its outputs
    (exit 0, not --prep) apply() tailors them. The skill's parser also declares --profile, so --help lists it
    and main reads past it. Without --profile this is main(argv), unchanged."""
    import argparse
    pre = argparse.ArgumentParser(add_help=False)
    pre.add_argument("--profile")
    pre.add_argument("--out")
    pre.add_argument("--prep", action="store_true")
    known, _ = pre.parse_known_args(sys.argv[1:] if argv is None else argv)
    company = None
    if known.profile:
        try:
            company = load(known.profile)
        except ProfileError as e:
            return fail(str(e))
    code = main() if argv is None else main(argv)
    if company and not known.prep and known.out and code in (0, None):
        apply(company, known.out, script_file)
    return code
