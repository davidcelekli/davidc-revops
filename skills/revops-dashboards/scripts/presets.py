#!/usr/bin/env python3
"""Presets for --from-skill: turn another revops skill's output folder into a dashboard spec.

write_preset(folder, out) detects the skill from its summary file, writes out/dashboard.json and
out/data/*.csv, and returns (spec_path, kind). The spec is a normal spec: edit it and rebuild with
--spec. Columns keep the skill's own names; a derived column says what it holds (a "_pct" suffix
means the number is already in percent, e.g. 39.0 for 39%). Anything the folder lacks becomes a
"Not assessed" text widget, never a blank chart. Each preset writes three takeaways computed from
the files.
"""

import csv
import datetime as dt
import json
import os
import re
import shutil
from decimal import ROUND_HALF_UP, Decimal

import fmt
import revops_labels as rl
import tables
from tables import InputError

KINDS = (("pipeline_summary.json", "pipeline"), ("deal_desk_summary.json", "deal_desk"),
         ("territories_summary.json", "territories"), ("icp_model.json", "icp"),
         ("audit_summary.json", "data_audit"), ("changes.proposed.json", "call_notes"),
         ("deal_journeys_summary.json", "deal_journeys"),
         ("lead_lifecycle_summary.json", "lead_lifecycle"),
         ("quota_capacity_summary.json", "quota_capacity"),
         ("billing_summary.json", "billing_collections"),
         ("renewals_summary.json", "renewals"),
         ("onboarding_support_summary.json", "onboarding_support"),
         ("marketing_summary.json", "marketing_performance"),
         ("win_loss_summary.json", "win_loss"),
         ("report.json", "complete_audit"))
# a skill whose summary has a generic name is detected by a file only it writes, then reads its summary
SUMMARY_OF = {"call_notes": "summary.json"}
SKILL_NAMES = {"pipeline": "revops-pipeline-health-forecast", "deal_desk": "revops-deal-desk",
               "territories": "revops-territories", "icp": "revops-icp-scoring", "data_audit": "revops-crm-data-audit",
               "call_notes": "revops-call-notes-to-crm", "deal_journeys": "revops-stage-conversion",
               "lead_lifecycle": "revops-lead-lifecycle", "quota_capacity": "revops-quota-capacity",
               "billing_collections": "revops-billing-collections", "renewals": "revops-renewals",
               "onboarding_support": "revops-onboarding-support",
               "marketing_performance": "revops-marketing-performance", "win_loss": "revops-win-loss",
               "complete_audit": "revops-complete-audit"}
# the same runs as a reader of the page knows them
RUN_NAMES = {"pipeline": "pipeline and forecast", "deal_desk": "deal desk", "territories": "territories", "icp": "ICP scoring",
             "data_audit": "CRM data audit", "call_notes": "call notes", "deal_journeys": "deal journeys",
             "lead_lifecycle": "lead lifecycle", "quota_capacity": "quota and capacity",
             "billing_collections": "billing and collections", "renewals": "renewals",
             "onboarding_support": "onboarding and support", "marketing_performance": "marketing performance",
             "win_loss": "win/loss", "complete_audit": "RevOps audit"}
RUN_OF = {SKILL_NAMES[k]: f"the {v} run" for k, v in RUN_NAMES.items()}


def reader_words(text):
    """Text from another run for a reader of the page: no flag, setting, skill name or skill file. What is missing stays."""
    text = re.sub(r"\s*\((?:[^()]*\W)?(?:config|references/|templates/|scripts/|SKILL\.md)(?:\W[^()]*|[\w./-]+[^()]*)?\)", "", text)
    text = re.sub(r"\s*\(`?--[a-z][a-z-]*`?\)", "", text)
    text = re.sub(r"\((`?--[a-z][a-z-]*`?):\s*", "(", text)
    text = re.sub(r"`?(?<![\w-])--([a-z][a-z-]*)`?", lambda m: f"the {m.group(1).replace('-', ' ')} file", text)
    text = re.sub(r"\brevops-(?!os\b)([a-z][a-z-]+)",
                  lambda m: RUN_OF.get(m.group(), f"the {m.group(1).replace('-', ' ')} run"), text)
    text = re.sub(r"\bin the config\b", "in the settings", text)
    return re.sub(r"\b([Tt])he skill\b", r"\1he run", text)


def detect(folder):
    if not os.path.isdir(folder):
        raise InputError(f"--from-skill: folder not found: {os.path.basename(os.path.normpath(folder))}")
    for name, kind in KINDS:
        if os.path.isfile(os.path.join(folder, name)):
            summary = SUMMARY_OF.get(kind, name)
            summary_path = os.path.join(folder, summary)
            if os.path.isfile(summary_path):
                if kind == "complete_audit":
                    try:
                        with open(summary_path, encoding="utf-8-sig") as fh:
                            probe = json.load(fh)
                    except (OSError, ValueError):
                        continue
                    if not isinstance(probe, dict) or not (
                            "plan_30_60_90" in probe or "kit_counts" in probe):
                        continue
                return kind, summary
    raise InputError("--from-skill: no skill summary in this folder; expected one of "
                     + ", ".join(n for n, _ in KINDS))


def label(raw, mapping=None):
    """A value as a bar label: the preset's own wording first, then underscores to words, sentence case,
    known acronyms in capitals. 'tech:Stripe' reads 'Uses Stripe'; a ' — hint' tail is dropped."""
    from build_dashboard import humanize
    raw = str(raw)
    if mapping and raw in mapping:
        return mapping[raw]
    if raw.startswith("tech:"):
        return "Uses " + raw[5:]
    out = humanize(raw.split(" — ")[0])
    return out[:1].upper() + out[1:]


def table_cols(tbl, wanted, money_cols=(), labels=None, money_fmt="$0,0", unit=""):
    """Up to 7 columns that exist in the file, in the order given; the rest stay in the CSV. unit (" (CAD)") goes
    after a money column's header when the number format can't carry the currency."""
    out = []
    for x in wanted:
        if tables.find_column(tbl["columns"], x) is None:
            continue
        c = {"field": x}
        if x in money_cols:
            c["format"] = money_fmt
        if labels and x in labels:
            c["label"] = labels[x]
        if unit and x in money_cols:
            from build_dashboard import humanize
            c["label"] = (c.get("label") or humanize(x)) + unit
        out.append(c if len(c) > 1 else x)
    return out[:7]


def quarter_elapsed(label_text, as_of, fy_start=1):
    """Share of a fiscal quarter gone on as_of (inclusive), or None. Quarters are named for the
    calendar year in which the fiscal year ends, the pipeline skill's convention."""
    m = re.fullmatch(r"(?:FY)?(\d{4})-Q([1-4])", str(label_text or ""))
    try:
        day = dt.date.fromisoformat(str(as_of))
    except ValueError:
        return None
    if not m:
        return None
    fy, q = int(m.group(1)), int(m.group(2))
    start_year = fy if fy_start == 1 else fy - 1
    month0 = fy_start - 1 + 3 * (q - 1)
    start = dt.date(start_year + month0 // 12, month0 % 12 + 1, 1)
    month1 = month0 + 3
    end = dt.date(start_year + month1 // 12, month1 % 12 + 1, 1) - dt.timedelta(days=1)
    if day < start:
        return None
    return min(1.0, ((day - start).days + 1) / ((end - start).days + 1))


def money(v):
    return fmt.format_value(v, "$0.0a") if v is not None else "not assessed"


def pct(v, pattern="0%"):
    """v is a fraction (0.33) -> '33%'."""
    return fmt.format_value(v * 100, pattern) if v is not None else "not assessed"


class Ctx:
    def __init__(self, folder, out, summary_name):
        self.folder, self.out = folder, out
        self.data_dir = os.path.join(out, "data")
        os.makedirs(self.data_dir, exist_ok=True)
        self.summary_name = summary_name
        try:
            with open(os.path.join(folder, summary_name), encoding="utf-8-sig") as fh:
                self.s = json.load(fh)
        except (OSError, ValueError) as e:
            raise InputError(f"{summary_name}: can't read it as JSON ({e})")
        if not isinstance(self.s, dict):
            raise InputError(f"{summary_name}: expected a JSON object")
        self.widgets, self.not_assessed, self.files = [], [], [summary_name]
        self.kpis, self.top, self.source_data, self.inputs = [], {}, None, []
        self.sections = []
        # The skill run's own names (its summary's labels.names): the preset reads the standard names and the
        # finished dashboard shows the user's.
        self.names = rl.Names(((self.s.get("labels") or {}).get("names")) if isinstance(self.s.get("labels"), dict) else {})
        self.set_currency()

    def set_currency(self):
        """The pipeline run's currency (summary `currency`, `currency_check`): a sign for USD, EUR and GBP, the
        code beside the figure for any other, none when the run added several currencies, and $ when the
        summary states none (older runs, exports without a currency)."""
        chk = self.s.get("currency_check") if isinstance(self.s.get("currency_check"), dict) else {}
        code = str(self.s.get("currency") or "").strip().upper() or None
        self.cur_mixed = bool(chk.get("mixed"))
        self.cur_code = None if self.cur_mixed else code
        sym = "" if self.cur_mixed else SYMBOL.get(code, "$" if code is None else "")
        self.mfmt, self.cfmt = sym + "0.0a", sym + "0,0"
        self.unit = ("mixed currencies" if self.cur_mixed else sym or code)
        self.cur_label = "" if self.cur_mixed or sym else f" ({code})"
        if self.cur_mixed:
            found = ", ".join(chk.get("found") or [])
            self.top["notes"] = " ".join(x for x in (self.top.get("notes"), (
                f"The pipeline run added amounts in several currencies ({found}) as written, without converting: "
                "amounts carry no currency sign and totals mix currencies. Convert to one currency and rerun."))
                if x)

    def money(self, v):
        """One amount in the run's currency: '$1.2m', '€1.2m', 'JPY 1.2m'; no sign for a mixed run."""
        if v is None:
            return "not assessed"
        body = fmt.format_value(v, self.mfmt)
        return f"{self.cur_code} {body}" if self.cur_label else body

    def table(self, name):
        """A CSV from the skill folder, copied into out/data, or None when it isn't there."""
        path = os.path.join(self.folder, name)
        if not os.path.isfile(path):
            return None
        tbl = tables.read_table(path)
        shutil.copyfile(path, os.path.join(self.data_dir, name))
        self.files.append(name)
        if self.names:   # read the user's names back as the standard ones; the display pass turns them round
            tbl["rows"] = [{k: self.names.cell_back(v) for k, v in r.items()} for r in tbl["rows"]]
        return tbl

    def write(self, name, header, rows):
        with open(os.path.join(self.data_dir, name), "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(header)
            for r in rows:
                w.writerow(["" if v is None else v for v in r])
        return "data/" + name

    def add(self, **w):
        self.widgets.append({k: v for k, v in w.items() if v is not None})

    def section(self, sid, title, claim, ids, highlight=None, more=False):
        """A story section: a heading, one claim with a number, and the ids of the charts that back it, in
        reading order. Ids of charts that weren't drawn are dropped when the spec is written."""
        self.sections.append({"id": sid, "title": title, "claim": claim, "widgets": list(ids),
                              "highlight": highlight or None, "more": more})

    def missing(self, what):
        self.not_assessed.append(what)

    def kpi(self, key, title, value, target=None, tag=None, fmt_="0,0", missing=None, **extra):
        """One KPI tile. value None: the tile says 'Not assessed' and why (missing). A target needs a tag saying
        where it comes from: [your targets], [your policy], [your history], [your plan] or [pack default]."""
        if target is not None and not tag:
            raise ValueError(f"KPI {key}: a target needs a source tag")
        self.kpis.append({"key": key, "title": title, "value": value, "target": target, "tag": tag,
                          "format": fmt_, "missing": missing, **{k: v for k, v in extra.items() if v is not None}})

    def kpi_widgets(self):
        """The tiles as widgets at the top of the page, backed by data/kpis.csv; a link to a chart that wasn't
        drawn is dropped."""
        if not self.kpis:
            return []
        data = self.write("kpis.csv", ["metric", "value", "target", "target_source"],
                          [[k["key"], _num(k["value"]), _num(k["target"]), k["tag"] if k["target"] is not None else ""]
                           for k in self.kpis])
        n = len(self.kpis)
        widths = {4: [3] * 4, 5: [3, 3, 2, 2, 2], 6: [2] * 6}[n]
        ids = {w.get("id") for w in self.widgets} | {s["id"] for s in self.sections}
        out = []
        for k, wd in zip(self.kpis, widths):
            w = {"type": "kpi", "title": k["title"], "data": data, "where": {"metric": k["key"]}, "value": "value",
                 "agg": "last", "format": k["format"], "source": k.get("source") or self.summary_name}
            if k["target"] is not None:
                w["target"] = {"data": data, "where": {"metric": k["key"]}, "column": "target",
                               "source_column": "target_source"}
            if k["value"] is None:
                w["missing"] = "Not assessed: " + (k["missing"] or "the folder has no data for it")
            for opt in ("target_label", "target_range", "target_source", "value_labels", "elapsed", "period",
                        "period_label", "delta_good", "detail", "neutral", "window", "no_target"):
                if k.get(opt) is not None:
                    w[opt] = k[opt]
            if k.get("target_range"):
                w["target_source"] = k["tag"]
            if k.get("explains") and k["explains"] in ids:
                w["explains"] = k["explains"]
            w["position"] = {"sizeX": wd, "sizeY": 5}
            out.append(w)
        return out

    def spec(self, kind, title, takeaways, filters=(), question=None):
        if self.not_assessed:
            self.widgets.append({"type": "text", "id": "not-assessed", "title": "Not assessed",
                                 "text": "These parts of the dashboard had no data in the folder, so nothing is "
                                         "drawn for them:\n\n" + "\n".join(f"- {t}" for t in self.not_assessed),
                                 "position": {"sizeX": 12, "sizeY": 3 + min(6, len(self.not_assessed))}})
        have = {w["id"]: w for w in self.widgets}
        secs, used = [], set()
        for sec in self.sections:
            ids = [x for x in sec["widgets"] if x in have and x not in used]
            if ids:
                used |= set(ids)
                secs.append({k: v for k, v in dict(sec, widgets=ids).items() if v not in (None, False)})
        rest = [w["id"] for w in self.widgets if w["id"] not in used]
        if rest:  # everything outside the story goes behind "More detail", collapsed
            n = sum(1 for x in rest if have[x]["type"] != "text")
            na = "not-assessed" in rest
            claim = ((f"{n} more view{'s' if n != 1 else ''} for checking the numbers" if n else "")
                     + ((", and " if n else "") + f"{len(self.not_assessed)} thing{'s' if len(self.not_assessed) != 1 else ''} the folder could not assess."
                        if na else "."))
            claim = claim[:1].upper() + claim[1:]
            secs.append({"id": "more-detail", "title": "More detail", "claim": claim, "widgets": rest, "more": True})
        self.sections = secs
        order = [x for sec in secs for x in sec["widgets"]]
        self.widgets = self.kpi_widgets() + [have[x] for x in order]
        cols = set()
        for w in self.widgets:
            if w.get("data"):
                with open(os.path.join(self.out, w["data"]), encoding="utf-8-sig") as fh:
                    cols |= set(next(csv.reader(fh), []))
        as_of = self.s.get("as_of")
        spec = {"title": title,
                "subtitle": question or f"Built from {RUN_OF[SKILL_NAMES[kind]]}.",
                "source": f"{RUN_NAMES[kind][:1].upper() + RUN_NAMES[kind][1:]} run: " + ", ".join(self.files)
                          + (f"; its input: {', '.join(self.inputs)}" if self.inputs else "")
                          + ("" if as_of else " (as-of date: not stated in the run's output)"),
                "takeaways": takeaways,
                "filters": [f for f in filters if f["column"] in cols],
                **self.top,
                "sections": self.sections,
                "widgets": self.widgets}
        if as_of:
            spec = {"title": spec.pop("title"), "subtitle": spec.pop("subtitle"), "as_of": str(as_of), **spec}
        if self.names:
            spec = self.show_names(spec)
        spec = self.plain(spec)
        path = os.path.join(self.out, "dashboard.json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(spec, fh, indent=2, ensure_ascii=False)
        return path

    DISPLAY_KEYS = {"title", "subtitle", "claim", "text", "so_what", "note", "takeaways", "detail", "missing",
                    "highlight", "label", "target_label", "period_label", "x_label", "y_label", "diverging_labels",
                    "value_labels"}

    def plain(self, x, show=False):
        """reader_words on every text the reader sees; ids, paths, column names and the cells a chart looks up stay."""
        if isinstance(x, dict):
            return {k: self.plain(v, (show or k in self.DISPLAY_KEYS or k == "notes") and k not in (
                "highlight", "field", "data", "where", "column", "format")) for k, v in x.items()}
        if isinstance(x, list):
            return [self.plain(v, show) for v in x]
        return reader_words(x) if show and isinstance(x, str) else x

    def show_names(self, spec):
        """The user's names in every text the reader sees, and in the data cells the charts draw. Ids, file
        paths and column names are left alone."""
        keep = set()

        def walk(x, show, cell=False):
            if isinstance(x, dict):
                return {k: walk(v, show or k in self.DISPLAY_KEYS, cell or k in ("where", "values")) for k, v in x.items()}
            if isinstance(x, list):
                return [walk(v, show, cell) for v in x]
            return self.names.cell(x) if cell else self.names.text(x, keep) if show else x
        for fn in sorted(os.listdir(self.data_dir)):
            if fn.endswith(".csv"):
                fp = os.path.join(self.data_dir, fn)
                with open(fp, newline="", encoding="utf-8-sig") as fh:
                    rows = list(csv.reader(fh))
                keep |= self.names.protected({v for r in rows[1:] for v in r})
                with open(fp, "w", newline="", encoding="utf-8") as fh:
                    w = csv.writer(fh)
                    w.writerows([rows[0]] + [[self.names.cell(v) for v in r] for r in rows[1:]] if rows else [])
        return walk(spec, False)


STALE_MSG = "The figures are older than the files they were read from: refresh them before using this page"
INPUT_EXT = (".csv", ".xlsx", ".json")
STALE_SLACK = 2.0   # seconds: copies and checkouts can shift a file's time by a second [pack default]


def stale_note(folder, source_data):
    """With --source-data: a note when an input table there is newer than the skill's summary file, naming the
    newest ones (file names only), or None."""
    if not source_data or not os.path.isdir(source_data):
        return None
    _, summary = detect(folder)
    made = os.path.getmtime(os.path.join(folder, summary))
    newer = sorted(((os.path.getmtime(os.path.join(source_data, f)), f) for f in os.listdir(source_data)
                    if f.lower().endswith(INPUT_EXT) and os.path.isfile(os.path.join(source_data, f))
                    and os.path.getmtime(os.path.join(source_data, f)) > made + STALE_SLACK), reverse=True)
    if not newer:
        return None
    names = [f for _, f in newer]
    return (f"{STALE_MSG}: {', '.join(names[:3])}" + (f" and {len(names) - 3} more" if len(names) > 3 else "")
            + f" changed after {summary} was written.")


def write_preset(folder, out, source_data=None):
    """source_data: an optional folder of the skill's input files (the pipeline preset reads closed-won dates
    from pipeline_opportunities.csv there). Only file names reach the spec, never the folder path."""
    kind, summary = detect(folder)
    ctx = Ctx(folder, out, summary)
    if source_data is not None and not os.path.isdir(source_data):
        raise InputError("--source-data: folder not found: " + os.path.basename(os.path.normpath(source_data)))
    ctx.source_data = source_data
    note = stale_note(folder, source_data)
    if note:
        ctx.top["notes"] = note
    try:
        path = BUILDERS[kind](ctx)
    except (KeyError, TypeError, IndexError, ValueError, ZeroDivisionError) as e:
        raise InputError(f"{summary}: unexpected shape for a {SKILL_NAMES[kind]} summary "
                         f"({type(e).__name__}: {e})")
    return path, kind


def _num(v):
    if v is None:
        return None
    return int(v) if float(v).is_integer() else round(float(v), 4)


def g(d, *keys, default=None):
    for k in keys:
        if not isinstance(d, dict) or k not in d or d[k] is None:
            return default
        d = d[k]
    return d


# ---------------------------------------------------------------- pipeline-forecast
def cat_names(s):
    """The user's names for forecast categories, as the pipeline run recorded them (config category_names)."""
    names = (g(s, "config") or {}).get("category_names") or {}
    return lambda meaning, default: names.get(meaning, default)


SIM_LABEL = "simulated, not back-tested"


def pipeline(c):
    s = c.s
    nm = cat_names(s)
    cov = g(s, "coverage") or {}
    periods = [p for p in (g(cov, "current"), g(cov, "next")) if p]
    take, facts = [], {}
    if periods:
        # total is open pipeline / target (won is not in it). Past week 3 of a quarter the week-3 multiple no
        # longer applies (the pipeline skill says "past week 3: use the forecast"), so a late quarter gets no
        # "needed" tick; to_go (open / target still to close) is the number that still means something.
        # A quarter whose target is already met needs no coverage either.
        rows = [[p["period"], p.get("total"), None if p.get("late") or p.get("target_met") else p.get("target_coverage"), p.get("to_go"),
                 p.get("open_pipeline"), p.get("won"), p.get("target"), p.get("won_plus_open")] for p in periods]
        data = c.write("coverage.csv", ["period", "total", "target_coverage", "to_go", "open_pipeline", "won", "target",
                                        "won_plus_open"], rows)
        cur = periods[0]
        el = quarter_elapsed(cur["period"], s.get("as_of"), int(s.get("fiscal_year_start_month") or 1))
        running = el is not None and el < 1
        pace_id = pipeline_pacing(c, cur)
        facts.update(cur=cur["period"], won=cur.get("won"), target=cur.get("target"), el=el if running else None,
                     pace=bool(pace_id))
        c.kpi("bookings", f"Bookings{c.cur_label}, {cur['period']}" + (" so far" if running else ""), cur.get("won"), cur.get("target"),
              "[your targets] quarterly target", c.mfmt, explains="where",
              target_label="Quarter target", elapsed=round(el, 4) if running else None,
              period_label="quarter" if running else None, period=cur["period"],
              detail=None if pace_id else "No pacing chart: this dashboard was built without each won deal's close date")
        cp = cur if not cur.get("late") else (periods[1] if len(periods) > 1 else None)
        if cp:
            need_cp = None if cp.get("target_met") else cp.get("target_coverage")
            why_none = ("No coverage needed: the quarter's target is already met" if cp.get("target_met") else
                        "No sales target for this quarter" if cp.get("target") is None else
                        "No coverage goal: no week-3 history to set one") if need_cp is None else None
            c.kpi("coverage", f"Pipeline coverage, {cp['period']}", cp.get("total"), need_cp,
                  "[your history] " + (g(cov, "conversion_basis") or "week-3 conversion")
                  if need_cp is not None else None, "0.0x",
                  explains="why" if pace_id else "where",
                  target_label="Needed at week 3", period=cp["period"], neutral=(cp is not cur) or None, no_target=why_none,
                  missing=f"{cp['period']} has no target" if cp.get("target") is None else None,
                  detail=(f"{cur['period']} is past week 3; {cp['period']} has not reached it yet" if cp is not cur else
                          "This pipeline comes on top" if cp.get("target_met") else None))
        else:
            c.kpi("coverage", "Pipeline coverage", cur.get("total"), None, None, "0.0x", explains="where",
                  period=cur["period"], no_target="No coverage goal after week 3", detail="Judge the quarter by the forecast")
        x = lambda v: "no figure" if v is None else fmt.format_value(v, "0.0x")
        # with no multiple from their own history there is nothing to compare with: say why, never "0.0x"
        no_need = (g(cov, "target_coverage_why_not") or "there is no week-3 conversion history").rstrip(".")
        needs = lambda p: p.get("target_coverage") is not None and not p.get("target_met")
        met = bool(cur.get("target_met"))
        nxt = periods[1] if len(periods) > 1 else None
        # no coverage figure (no target for the quarter) is not 0.0x
        nxt_none = bool(nxt) and nxt.get("total") is None
        why_none = lambda p: "has no target" if p.get("target") is None else "has no coverage figure"
        nxt_txt = ("" if not nxt else f"{nxt['period']} {why_none(nxt)}, so its coverage is not assessed" if nxt_none else
                   f"{nxt['period']} has {x(nxt.get('total'))}" + (
                       f" against the {x(nxt.get('target_coverage'))} your week-3 conversion history says is needed"
                       if needs(nxt) else f"; how much it needs is not assessed ({no_need})"))
        cur_none = cur.get("total") is None
        cur_cov = (f"{cur['period']} {why_none(cur)}, so its coverage is not assessed" if cur_none else
                   f"Open pipeline covers {x(cur.get('total'))} of {cur['period']}'s target")
        if cur_none:
            cur_txt = cur_cov
        elif met:
            cur_txt = cur_cov = (f"{cur['period']}'s target is already met; open pipeline worth {x(cur.get('total'))} of "
                                 "it comes on top")
        elif cur.get("late"):
            cur_txt = (cur_cov
                       + (f" and {x(cur.get('to_go'))} of what is left to close" if cur.get("to_go") is not None else "")
                       + "; past week 3 the week-3 multiple no longer applies, so judge the quarter by the forecast")
        else:
            cur_txt = cur_cov + (f", against the {x(cur.get('target_coverage'))} your week-3 conversion history says "
                                 "is needed" if needs(cur) else f"; how much it needs is not assessed ({no_need})")
        cov_title = (cur_cov + ("" if not nxt else f"; {nxt['period']} {why_none(nxt)}" if nxt_none else
                                f"; {nxt['period']} has {x(nxt.get('total'))}"))
        cov_next = ("Check the forecast for the rest of the quarter." if not nxt else
                    f"{nxt['period']} {why_none(nxt)} yet, so its coverage can't be judged." if nxt_none else
                    f"{nxt['period']}'s target is already met." if nxt.get("target_met") else
                    f"How much {nxt['period']} needs is not assessed: {no_need}." if not needs(nxt) else
                    f"{nxt['period']} needs {x(nxt.get('target_coverage'))} by its week 3: build pipeline for it now.")
        wpo = "; ".join(f"{p['period']} {x(p['won_plus_open'])}" for p in periods if p.get("won_plus_open") is not None)
        facts["cov_txt"] = cov_title
        needs_any = any(needs(p) for p in periods)
        bars = (dict(type="bullet", category="period", value="total", value_label="Open coverage", target="target_coverage",
                     target_label="Needed at week 3") if needs_any else
                dict(type="column", x="period", y="total", y_label="Open coverage", sort="none"))
        c.add(id="coverage", title=cov_title, data=data, format="0.0x", **bars,
              subtitle="Open pipeline ÷ target (x)" + ("; the tick is the multiple your week-3 conversion history needs"
                                                       if needs_any else ""),
              so_what=(f"Past week 3 the week-3 multiple no longer applies, so {cur['period']} is judged by the forecast. "
                       if cur.get("late") else "") + cov_next, position={"sizeX": 6, "sizeY": 7},
              note=("Coverage is open pipeline divided by target; won deals are not counted in it."
                    + (f" Won + open coverage (won so far plus open pipeline, divided by target): {wpo}." if wpo else "")
                    + (f" No 'needed' tick on {cur['period']}: its target is already met." if met and needs_any else
                       f" No 'needed' tick on {cur['period']}: the quarter is past week 3." if cur.get("late") else "")))
        take.append(cur_txt + (f"; {nxt_txt}." if nxt else "."))
    else:
        c.missing("Coverage: the summary has no coverage section (targets or snapshots were missing).")
        c.kpi("bookings", "Bookings", None, missing="the summary has no coverage section (targets were missing)")
        c.kpi("coverage", "Pipeline coverage", None, missing="no targets or snapshots in the pipeline run")

    wr = g(s, "win_rate", "used_count")
    c.kpi("win_rate", "Win rate", None if wr is None else wr * 100, fmt_="0.0%", explains="why",
          period=(f"{g(s, 'history', 'closed_in_window') or 0} " + (f"deals closed {win_window(s)}" if win_window(s)
                                                                     else "closed deals")) if wr is not None else None,
          missing="no closed deals in the history window")
    fcur = g(s, "forecast", "current") or {}
    if fcur.get("point") is not None:
        c.kpi("forecast", f"Forecast{c.cur_label}, {fcur.get('period')}", fcur["point"], (periods[0].get("target") if periods else None),
              "[your targets] quarterly target", c.mfmt, explains="where", target_label="Target",
              period="model point estimate",
              detail=f"{nm('commit', 'Commit')} {c.money(fcur.get('low'))} · {nm('best case', 'best case')} {c.money(fcur.get('high'))}")
    else:
        c.kpi("forecast", "Forecast", None, missing="the pipeline run produced no forecast")
    # the target is about deals that left their quarter, so only those are counted; the other late dates go beside it
    seen = g(s, "slippage", "basis") is not None
    sl, every = (g(s, "slippage", k) if seen else None for k in ("out_of_quarter", "flagged"))
    inside = (every or 0) - (sl or 0)
    c.kpi("slipped", "Slipped deals (out of their quarter)", sl, 0, "[pack default] no deal pushed out of its quarter", "0,0",
          explains="act", delta_good="down", period="open deals",
          detail=(f"{inside} more had the close date pushed inside the quarter" if sl is not None and inside > 0 else None),
          missing="no close-date history or snapshots to see pushes")
    fc = c.table("forecast.csv")
    if fc:
        by, sims = {}, {}
        for r in fc["rows"]:
            by.setdefault(r.get("period"), {})[r.get("method", "")] = tables.to_num(r.get("amount"))
            if str(r.get("method", "")).startswith("simulated"):
                # the skill's seeded simulation: P10-P90 of the spread its historical rates imply, not back-tested
                sim = [tables.to_num(r.get(k)) for k in ("p10", "amount", "p90")]
                if None not in sim:
                    sims[r.get("period")] = sim
        targets = {p["period"]: p.get("target") for p in periods}
        rows, data_rows = [], []
        for per, m in by.items():
            lo, hi, pt = m.get("range low (commit)"), m.get("range high (best case)"), m.get("point estimate")
            if None not in (lo, hi, pt):
                rows.append([per, lo, pt, hi, targets.get(per)])
                data_rows.append(rows[-1])
                if per in sims:
                    data_rows.append([f"{per} {SIM_LABEL}"] + sims[per] + [targets.get(per)])
        if rows:
            # columns named by what they hold: the point is a different method from the commit-to-best-case bar
            lo_c, pt_c, hi_c = (("commit_or_p10", "model_point_or_p50", "best_case_or_p90") if sims
                                else ("commit", "model_point", "best_case"))
            data = c.write("forecast_range.csv", ["period", lo_c, pt_c, hi_c, "target"], data_rows)
            r0 = rows[0]
            where = "below" if r0[2] < r0[1] else "above" if r0[2] > r0[3] else "inside"
            cur_p = r0[0]
            # the methods behind the range go in its note: one chart for one question
            meth = [f"{label(r['method']).lower().replace('roll-up: commit', 'roll-up: ' + nm('commit', 'commit')).replace('roll-up: best case', 'roll-up: ' + nm('best case', 'best case'))} {c.money(tables.to_num(r['amount']))}" for r in fc["rows"]
                    if r.get("period") == cur_p and not r["method"].startswith("range ")
                    and not r["method"].startswith("simulated")
                    and r["method"] != "point estimate" and tables.to_num(r.get("amount")) is not None]
            call = next((tables.to_num(r.get("amount")) for r in fc["rows"]
                         if r.get("period") == cur_p and r.get("method") == "rep call"), None)
            closed = next((tables.to_num(r.get("amount")) for r in fc["rows"]
                           if r.get("period") == cur_p and r.get("method") == "closed won to date"), None)
            facts.update(point=r0[2], low=r0[1], high=r0[3], where=where)
            c.add(type="range", id="forecast-range",
                  title=f"The model expects {c.money(r0[2])} for {r0[0]}, {where} the reps' {c.money(r0[1])} {nm('commit', 'commit')}"
                        if where == "below" else f"The model expects {c.money(r0[2])} for {r0[0]}, {where} the reps' range",
                  data=data, category="period", low=lo_c, point=pt_c, high=hi_c, target="target", format=c.mfmt,
                  low_label=upper1(nm('commit', 'Commit')) + (" or P10" if sims else ""),
                  point_label="Model point" + (" or P50" if sims else ""),
                  high_label=upper1(nm('best case', 'Best case')) + (" or P90" if sims else ""),
                  subtitle=f"Dot: model point estimate. Bar: reps' {nm('commit', 'commit')} to {nm('best case', 'best case')}. Tick: target ({c.unit})"
                           + (f". Rows marked {SIM_LABEL}: P10 to P90 of the seeded simulation runs, dot at P50, not in the point estimate"
                              if sims else ""),
                  so_what=_range_so_what(c, nm, r0, where, call, closed),
                  note=("Methods behind the point estimate: " + "; ".join(meth) + ".") if meth else None,
                  position={"sizeX": 5, "sizeY": 8} if facts.get("pace") else {"sizeX": 6, "sizeY": 7})
            take.append(f"The {r0[0]} point estimate of {c.money(r0[2])} sits {where} the reps' {nm('commit', 'commit')}-to-{nm('best case', 'best-case')} range "
                        f"of {c.money(r0[1])}–{c.money(r0[3])}.")
    else:
        c.missing("Forecast range: forecast.csv is not in the folder.")

    sc = c.table("stage_conversion.csv")
    if sc and sc["rows"]:
        first = sc["rows"][0]
        drops = []
        for a, b in zip(sc["rows"], sc["rows"][1:]):
            ra, rb = tables.to_num(a.get("reached")), tables.to_num(b.get("reached"))
            if ra and rb is not None:
                drops.append((1 - rb / ra, a["stage"], b["stage"]))
        steps = funnel_steps(sc["rows"])
        if steps:
            data = c.write("stage_funnel.csv", ["stage", "deals"], [[st, n] for st, n, _ in steps["bars"]])
            top = max(steps["lost"].values())
            most = [st for st, n in steps["lost"].items() if n == top]
            names = most[0] if len(most) == 1 else ", ".join(most[:-1]) + " and " + most[-1]
            allost = sum(steps["lost"].values())
            c.add(type="funnel", id="stage-funnel",
                  title=(f"No closed deal was lost: all {steps['bars'][-1][1]:,.0f} were won" if not top else
                         f"{names} loses the most deals: {top:,.0f} of the {allost:,.0f} that were not won" if len(most) == 1 else
                         f"{names} tie for the most deals lost: {top:,.0f} each of the {allost:,.0f} that were not won"),
                  data=data, step="stage", value="deals", format="0,0",
                  subtitle="Closed deals that reached each stage or were won without it, down to the deals won",
                  so_what=(f"Look at what {names} {'asks' if len(most) == 1 else 'ask'} of the buyer before adding "
                           "pipeline." if top else "Nothing to fix here."),
                  note=(f"{steps['skipped']:,.0f} of the won deals skipped one or more later stages; they are counted as passing "
                        "them, so every drop is a deal that was not won." if steps["skipped"] else None),
                  position={"sizeX": 6, "sizeY": 7})
        else:   # a run without wins per stage: say what moved on, not what was lost
            worst = max(drops) if drops else None
            c.add(type="funnel", id="stage-funnel",
                  title=(f"{pct(worst[0])} of deals that reached {worst[1]} closed before {worst[2]}, won or lost" if worst
                         else f"{tables.to_num(first.get('reached')) or 0:,.0f} deals reached {first.get('stage')}"),
                  data="data/stage_conversion.csv", step="stage", value="reached", format="0,0",
                  subtitle="Deals that reached each stage, from closed history",
                  so_what=(f"Check how many of the deals that end at {worst[1]} were won before changing that step." if worst
                           else "Only one stage has history."),
                  position={"sizeX": 6, "sizeY": 7})
    else:
        c.missing("Stage funnel: stage_conversion.csv is not in the folder.")

    src = g(s, "by_source", "open") or {}
    rows = []
    for key, per in (("current", g(s, "current_quarter") or "this quarter"), ("next", g(s, "next_quarter") or "next quarter")):
        for r in src.get(key) or []:
            rows.append([per, r.get("group"), r.get("open_pipeline"), r.get("open_deals")])
    if rows:
        data = c.write("pipeline_by_source.csv", ["period", "group", "open_pipeline", "open_deals"], rows)
        cur_rows = [r for r in rows if r[0] == rows[0][0] and r[2] is not None]
        tot = sum(r[2] for r in cur_rows)
        lead = max(cur_rows, key=lambda r: r[2]) if cur_rows and tot else None
        bar = g(s, "config", "source_concentration") or 0.6  # the pipeline skill's own concentration flag
        conc = {"source": lead[1], "share": lead[2] / tot, "period": lead[0]} if lead and lead[2] / tot >= bar else None
        allc = g(s, "by_source", "concentrated")
        also = (f" and {pct(allc['share'])} of all open pipeline, the figure in the pipeline report"
                if conc and allc and allc.get("source") == conc["source"] and allc.get("share") is not None else "")
        periods_txt = " and ".join(dict.fromkeys(r[0] for r in rows))
        c.add(type="grouped_bar", id="by-source",
              title=(f"{conc['source']} holds {pct(conc['share'])} of pipeline closing in {conc['period']}" if conc
                     else f"Open pipeline by source, deals closing in {periods_txt}"), data=data, x="group",
              y="open_pipeline", series="period", format=c.mfmt, y_label=f"Open pipeline ({c.unit})", x_label="Source",
              so_what=(f"{conc['source']} holds {pct(conc['share'])} of the open pipeline closing in {conc['period']}{also}."
                       if conc else f"No single source holds {pct(bar)} or more of the open pipeline closing in "
                                    f"{rows[0][0]}."),
              position={"sizeX": 6, "sizeY": 8})
    else:
        c.missing("Pipeline by source: no source column in the opportunities file.")

    reps = g(s, "accuracy", "reps") or []
    flag = (g(s, "config", "bias_flag") or 0.1) * 100
    if reps:
        rows = [[r["owner"], round(r["bias"] * 100, 1), r.get("periods"), r.get("verdict", "")] for r in reps if r.get("bias") is not None]
        data = c.write("rep_bias.csv", ["owner", "bias_pct", "periods", "verdict"], rows)
        # over_optimistic / under_calling are the run's own verdict; a summary without them falls back on the band
        biased = {r["owner"] for r in reps if (r.get("over_optimistic") or r.get("under_calling") if "over_optimistic" in r
                                              else abs(r.get("bias") or 0) * 100 > flag)}
        off = sorted([r for r in rows if r[0] in biased], key=lambda r: -abs(r[1]))
        facts["off"] = [r[0] for r in off]
        facts["off_top"] = (off[0][0], off[0][1]) if off else None
        wide = sorted([r for r in rows if abs(r[1]) > flag and r not in off], key=lambda r: -abs(r[1]))
        all_in = not off and all(str(r[3] or "within").startswith("within") for r in rows)
        band = f"±{fmt.format_value(flag, '0%')}"
        quarters = lambda r: f" over {r[2]} quarter{'' if r[2] == 1 else 's'}" if r[2] else ""  # noqa: E731
        # the run calls a rep biased only with enough quarters that point one way; a wide bar alone is not a bias
        early = ("No rep has a clear bias yet" + (f": {wide[0][0]} has called {fmt.format_value(wide[0][1], '+0%')} against "
                 f"actuals{quarters(wide[0])}, which is not enough to act on" if wide else f": all {len(rows)} call within {band} "
                 "of actuals, over too few quarters to rely on"))
        facts["flag"] = flag
        # a bar longer than the named rep's is in the chart: say why it isn't called a bias
        longer = [r for r in wide if off and abs(r[1]) > abs(off[0][1])]
        unsure = ("" if not longer else " " + ", ".join(f"{r[0]} ({fmt.format_value(r[1], '+0%')}{quarters(r)})" for r in longer)
                  + (" shows a longer bar, but their" if len(longer) == 1 else " show longer bars, but their")
                  + " quarters are too few or too mixed to call it a bias.")
        c.add(type="hbar", id="rep-bias",
              title=(f"{off[0][0]} calls {fmt.format_value(off[0][1], '+0%')} against actuals; {len(off)} of {len(rows)} reps "
                     f"{'has' if len(off) == 1 else 'have'} a clear bias, beyond {band}" if off else
                     f"All {len(rows)} reps call within {band} of actuals" if all_in else early),
              data=data, x="owner", y="bias_pct", highlight=[r[0] for r in off] or None,
              diverging=True, band=[-flag, flag], diverging_labels=["Called under actual", "Called over actual"], format="+0.0%",
              y_label="Bias (% of actual)", subtitle=f"Each rep's forecast call against what closed, {_quarters_span(rows)} (%)",
              so_what=((f"Discount {off[0][0]}'s {nm('commit', 'commit')} by that margin until it comes back inside the band."
                        if off[0][1] > 0 else f"{off[0][0]} closes more than the call says: ask what is being held back.") + unsure if off
                       else "Rep calls can be taken at face value." if all_in
                       else "Take each call as given for now, and look again when more quarters have closed."),
              position={"sizeX": 6, "sizeY": 7})
        take.append(f"{off[0][0]} has called {fmt.format_value(off[0][1], '+0%')} against actuals"
                    f"{quarters(off[0])}, outside the {band} bias band." if off else
                    f"All {len(rows)} reps call within {band} of actuals over their tracked quarters." if all_in else early + ".")
    else:
        c.missing("Rep bias: no forecast calls with actuals to compare (pipeline_forecast_calls file missing or too short).")

    ag = g(s, "aging")
    if ag and (ag.get("warn") is not None or ag.get("flag") is not None):
        cfg = g(s, "config") or {}
        rows = [[f"{fmt.format_value(cfg.get('aging_warn', 1.5), '0.0')}x–{fmt.format_value(cfg.get('aging_flag', 2), '0.0')}x stage median", ag.get("warn") or 0],
                [f"Over {fmt.format_value(cfg.get('aging_flag', 2), '0.0')}x stage median", ag.get("flag") or 0]]
        data = c.write("aging.csv", ["days_in_stage", "open_deals"], rows)
        facts["aged"] = ag.get("flag") or 0
        facts["aged_x"] = fmt.format_value(cfg.get('aging_flag', 2), '0.0[0]')
        c.add(type="column", id="aging", title=f"{ag.get('flag') or 0} open deals are stuck in their stage",
              data=data, x="days_in_stage", y="open_deals", format="0,0", highlight=[rows[1][0]],
              subtitle="Open deals by time in their current stage, against that stage's median",
              so_what=f"{ag.get('flag') or 0} open deals have sat in their stage over "
                      f"{fmt.format_value(cfg.get('aging_flag', 2), '0.0[0]')}x the stage's usual (median) time: "
                      "ask each owner what it is waiting for. The review list ranks them with every other warning sign ↓",
              note=(ag.get("basis") or "")[:1].upper() + (ag.get("basis") or "")[1:] or None, position={"sizeX": 6, "sizeY": 7})
    else:
        c.missing("Aging: no stage history or stage-entered dates to measure time in stage.")

    wf = g(s, "waterfall")
    if wf and wf.get("start") is not None:
        steps = [("Start", wf["start"]), ("New", wf.get("new", 0)), ("Pulled in", wf.get("pulled_in", 0)),
                 ("Increased", wf.get("increased", 0)), ("Decreased", -(wf.get("decreased") or 0)),
                 ("Won", -(wf.get("won") or 0)), ("Lost", -(wf.get("lost") or 0)),
                 ("Pushed out", -(wf.get("pushed_out") or 0)), ("End", wf.get("end"))]
        data = c.write("pipeline_waterfall.csv", ["step", "amount"], steps)
        facts["wf"] = wf
        wq = wf.get("period") or g(s, "current_quarter") or (periods[0]["period"] if periods else "this quarter")
        facts["wq"] = wq
        wq_met = any(p.get("target_met") for p in periods if p.get("period") == wq)
        added = sum(wf.get(k) or 0 for k in ("new", "pulled_in", "increased"))
        c.add(type="waterfall", id="pipeline-movement",
              title=f"Pipeline closing in {wq} fell from {c.money(wf['start'])} to {c.money(wf.get('end'))} since {wf.get('from')}"
                    if (wf.get("end") or 0) < wf["start"] else
                    f"Pipeline closing in {wq} grew from {c.money(wf['start'])} to {c.money(wf.get('end'))} since {wf.get('from')}",
              data=data, x="step", y="amount", totals=["Start", "End"], format=c.mfmt,
              subtitle=f"Open deals due to close in {wq}: what added and took away, {wf.get('from')} to {wf.get('to')} ({c.unit})",
              so_what=((f"Lost deals took out {c.money(wf.get('lost'))}, more than the {c.money(added)} that new, pulled-in and larger deals added: "
                        if (wf.get("lost") or 0) > added else
                        f"New, pulled-in and larger deals added {c.money(added)}; lost deals took out {c.money(wf.get('lost'))}: ")
                       + (f"{wq}'s target is already met, so what is left comes on top →" if wq_met else
                          "what is left has to cover the quarter →")),
              position={"sizeX": 6, "sizeY": 7})

    pipeline_losses(c)
    pipeline_time_to_win(c)
    pipeline_win_rates(c)
    risks = c.table("deal_risks.csv")
    if risks:
        top = risks["rows"][:ACTION_ROWS]
        facts["review"] = (len(top), sum(tables.to_num(r.get("amount")) or 0 for r in top), len(risks["rows"]))
        c.add(type="table", id="deal-risks", title=f"Review these {len(top)} deals first: {c.money(facts['review'][1])} at risk",
              data="data/deal_risks.csv",
              columns=table_cols(risks, ("opportunity_id", "account", "owner", "stage", "amount", "close_date", "reasons"),
                                 ("amount",), {"opportunity_id": "Deal"}, c.cfmt, c.cur_label), limit=ACTION_ROWS,
              so_what=f"Highest risk first, of {len(risks['rows'])} open deals with risk points. Ask each owner why the "
                      "date or stage moved and what the buyer agreed to next, then update the close date or the stage.",
              position={"sizeX": 12, "sizeY": 9})
    for t in g(s, "not_assessed") or []:
        c.missing(t)
    while len(take) < 3:
        wr = g(s, "win_rate", "used_count")
        take.append(f"The win rate used is {pct(wr, '0.0%')} over {g(s, 'history', 'closed_in_window') or 'the'} closed deals."
                    if wr is not None and len(take) == 2 else f"{g(s, 'risks', 'count') or 0} open deals carry risk points.")
    _pipeline_story(c, facts)
    pipeline_measures(c)
    return c.spec("pipeline", "Pipeline and forecast", take[:3],
                  [{"column": "owner", "label": "Rep"}, {"column": "group", "label": "Source"}],
                  question=f"Will {facts.get('cur') or 'this quarter'} reach its target, and which deals need a "
                           "conversation this week?")


def _quarters_span(rows):
    """The quarters behind the bias figures, from each rep's tracked periods (rows: owner, bias, periods, ...)."""
    ps = sorted({int(r[2]) for r in rows if r[2]})
    if not ps:
        return "each rep's tracked quarters"
    if len(ps) == 1:
        return "last quarter" if ps[0] == 1 else f"last {ps[0]} quarters"
    return f"each rep's last {ps[0]} to {ps[-1]} quarters"


def _range_so_what(c, nm, r0, where, call, closed=None):
    """What to do about the model against the reps' range. A gap between the reps' call and the model is the
    rep call less the point estimate, never the width of the commit-to-best-case range. A call for the whole
    quarter can't be less than what has already closed in it."""
    _, lo, pt, hi = r0[:4]
    commit, best = nm("commit", "commit"), nm("best case", "best case")
    if where == "below":
        out = f"Ask which {commit} deals the model doubts: the gap to {commit} is {c.money(abs(lo - pt))}."
    elif where == "above":
        out = f"The model is {c.money(pt - hi)} above the reps' {best}: ask which deals the reps are holding back."
    else:
        out = f"The model sits inside the reps' {commit}-to-{nm('best case', 'best-case')} range."
    if call is not None:
        gap = call - pt
        out += (f" The reps' call of {c.money(call)} matches the model." if abs(gap) < 0.5 else
                f" The reps' call of {c.money(call)} is {c.money(abs(gap))} {'above' if gap > 0 else 'below'} the model.")
        if closed is not None and closed - call >= 0.5:
            out += (f" It is also less than the {c.money(closed)} already closed, so it is out of date or leaves out some "
                    "reps: ask for new calls before using it.")
    return out


def pipeline_losses(c):
    """Where we lose: each loss reason's count across all lost deals, "N of M", from losses_by_reason.csv. The
    skill splits a reason by the competitor named in it, so the all-deals rows are added up per reason first: the
    headline, the bars and the table then count the same deals. The per-segment, source and owner rows stay in the
    pipeline report."""
    lb = c.table("losses_by_reason.csv")
    rows = [r for r in (lb or {}).get("rows", []) if r.get("group_by") == "all" and tables.to_num(r.get("lost_count"))]
    if not rows:
        c.missing("Where we lose: losses_by_reason.csv is not in the folder (or has no lost deals).")
        return
    by, of, split = {}, None, False
    for r in rows:
        a = by.setdefault(r.get("reason"), [0.0, 0.0])
        a[0] += tables.to_num(r["lost_count"])
        a[1] += tables.to_num(r.get("lost_amount")) or 0
        split = split or bool(str(r.get("competitor") or "").strip())
        m = re.search(r" of ([\d,]+)$", str(r.get("share_text") or ""))
        of = of or (m and m.group(1))
    agg = sorted(([k, n, amt] for k, (n, amt) in by.items()), key=lambda x: -x[1])
    share = lambda n: f"{n:,.0f} of {of}" if of else f"{n:,.0f}"
    data = c.write("losses_overall.csv", ["reason", "lost_count", "lost_amount", "share_text"],
                   [[k, n, round(amt, 2), share(n)] for k, n, amt in agg])
    tops = [x[0] for x in agg if x[1] == agg[0][1]]
    by_amt = max(agg, key=lambda x: x[2])
    total_amt = sum(x[2] for x in agg)
    title = (f"{tops[0]} is the commonest loss reason: {share(agg[0][1])} lost deals" if len(tops) == 1 else
             f"{', '.join(tops[:-1])} and {tops[-1]} are the commonest loss reasons: {share(agg[0][1])} lost deals each")
    c.add(type="hbar", id="losses-by-reason", title=title,
          data=data, x="reason", y="lost_count", format="0,0", highlight=tops, y_label="Lost deals",
          subtitle="Lost deals by the reason recorded, all segments, sources and reps"
                   + ("; losses that name a competitor count under their reason" if split else "")
                   # the skill counts every lost deal here, while the win rate counts its closed window only
                   + (f". Window: every deal lost up to {c.s['as_of']}, whatever its close date" if c.s.get("as_of")
                      else ". Window: every lost deal in the export")
                   + (f"; the win rate counts only deals closed {win_window(c.s)}" if win_window(c.s) else ""),
          so_what=(f"By amount, {by_amt[0]} leads with {c.money(by_amt[2])}"
                   + (f" of {c.money(total_amt)} lost" if total_amt else "")
                   + ". The pipeline report splits each reason by segment, source and rep."),
          position={"sizeX": 6, "sizeY": 7})


def funnel_steps(rows):
    """The stage funnel down to the win, from stage_conversion.csv: {"bars": [(stage, deals, won)], "lost": {stage:
    deals not won whose furthest stage it was}, "skipped": wins that skipped a later stage}. A deal won straight from an earlier stage
    counts as passing the ones it skipped, so each drop is a deal that was not won. Wins come from the won column, or
    from the win probability (older runs); None without either."""
    got = []
    for r in rows:
        n, w, p = (tables.to_num(r.get(k)) for k in ("reached", "won", "win_probability"))
        if n is None or (w is None and p is None):
            return None
        got.append((r["stage"], n, w if w is not None else round(n * p)))
    wins = got[0][2] if got else 0
    if not got or not got[0][1]:
        return None
    left = [n - w for _, n, w in got] + [0]
    return {"bars": [(st, n + wins - w, w) for st, n, w in got] + [("Won", wins, wins)],
            "lost": {st: left[i] - left[i + 1] for i, (st, _, _) in enumerate(got)}, "skipped": wins - got[-1][2]}


def upper1(text):
    """First letter upper case, the rest as the team wrote it."""
    return text[:1].upper() + text[1:]


def win_window(s):
    """The quarters the pipeline skill's win rate counts, as "2025-Q4 to 2026-Q3", or "FY2026-Q2 to
    FY2027-Q1" when the fiscal year doesn't start in January (None when not stated)."""
    w = g(s, "history", "window") or []
    if not w:
        return None
    span = w[0] if len(w) == 1 else f"{w[0]} to {w[-1]}"
    return span if (g(s, "fiscal_year_start_month") or 1) == 1 or span.startswith("FY") else f"in fiscal {span}"


def pipeline_time_to_win(c):
    """Days to win: the won-only median runs short and the Kaplan-Meier median and 75th percentile (open deals
    counted as not yet won) run long; the truth sits between."""
    t = g(c.s, "time_to_win") or {}
    rows = [[lbl, t.get(k)] for lbl, k in (("Won only, median", "won_only_median"),
                                           ("Kaplan-Meier median", "median"),
                                           ("Kaplan-Meier P75", "p75")) if t.get(k) is not None]
    if not rows or t.get("median") is None:
        c.missing("Time to win: the summary has no Kaplan-Meier time to win (older pipeline run).")
        return
    data = c.write("time_to_win.csv", ["measure", "days"], rows)
    won = t.get("won_only_median")
    c.add(type="column", id="time-to-win",
          # rounded the way the table formats "0,0" (half away from zero), so 70.5 reads 71 in both
          title=(f"Half of deals take {fmt.format_value(t['median'], '0,0')} days or more to win, counting open ones"
                 + (f"; won deals alone say {fmt.format_value(won, '0,0')}" if won is not None else "")),
          data=data, x="measure", y="days", format="0,0", sort="none", y_label="Days",
          highlight=["Kaplan-Meier median"],
          subtitle=f"Days from creation to closed won; Kaplan-Meier counts {t.get('censored', 0)} open deals as not yet won",
          so_what="Plan pipeline creation on the longer figure: the won-only median leaves out deals still open.",
          note=(f"{t.get('n')} deals, {t.get('events')} won." + (" Small sample." if t.get("small_sample") else ""))
          if t.get("n") else None,
          position={"sizeX": 6, "sizeY": 7})


def pipeline_win_rates(c):
    """Win rate by source and by segment, each with its n and 95% interval, from the summary."""
    rows = []
    for r in g(c.s, "by_source", "win_rates") or []:
        if r.get("win_rate") is not None:
            rows.append(["Source", r.get("group"), r["win_rate"], r.get("low"), r.get("high"), r.get("rate_n", r.get("n"))])
    for r in g(c.s, "velocity") or []:
        if r.get("segment") not in (None, "all") and r.get("win_rate") is not None:
            rows.append(["Segment", r["segment"], r["win_rate"], r.get("win_rate_low"), r.get("win_rate_high"),
                         r.get("win_rate_n")])
    if not rows:
        c.missing("Win rate by source and segment: the summary has no win-rate rows with intervals.")
        return
    p = lambda v: None if v is None else round(v * 100, 1)
    data = c.write("win_rates.csv", ["dimension", "name", "win_rate_pct", "low_pct", "high_pct", "n", "small_sample"],
                   [[d, nme, p(wr), p(lo), p(hi), n, "yes" if n is not None and n < SMALL_SAMPLE else ""]
                    for d, nme, wr, lo, hi, n in rows])
    src = [r for r in rows if r[0] == "Source" and None not in (r[3], r[4]) and r[5]]
    if src:
        sdata = c.write("win_rate_by_source.csv", ["source", "win_rate_pct", "low_pct", "high_pct", "n"],
                        [[nme, p(wr), p(lo), p(hi), n] for _, nme, wr, lo, hi, n in src])
        # the headline comes from groups with enough deals; a 1-of-2 group isn't a finding
        hi_s = max([r for r in src if r[5] >= SMALL_SAMPLE] or src, key=lambda r: r[2])
        c.add(type="hbar", id="win-rate-by-source",
              title=f"{hi_s[1]} wins {fmt.format_value(hi_s[2] * 100, '0%')} of closed deals "
                    f"(95% interval {fmt.format_value(hi_s[3] * 100, '0')}–{fmt.format_value(hi_s[4] * 100, '0%')}, n={hi_s[5]})",
              data=sdata, x="source", y="win_rate_pct", low="low_pct", high="high_pct", n="n", format="0.0%",
              y_label="Win rate (%)", subtitle="Closed deals won, by source; the whisker is the 95% interval",
              so_what="Bars whose whiskers overlap are not shown to differ; a small sample is marked.",
              position={"sizeX": 6, "sizeY": 7})
    big = [r for r in rows if r[5] is not None and r[5] >= SMALL_SAMPLE]
    best = max(big or rows, key=lambda r: r[2])
    c.add(type="table", id="win-rates",
          title=f"{best[1]} wins {fmt.format_value(best[2] * 100, '0%')} of its closed deals, the highest of "
                f"{len(big or rows)} groups with {SMALL_SAMPLE}+ deals" if big else
                f"{best[1]} wins {fmt.format_value(best[2] * 100, '0%')} of its closed deals, the highest of {len(rows)} groups",
          data=data, columns=[{"field": "dimension", "label": "By"}, {"field": "name", "label": "Group"},
                              {"field": "win_rate_pct", "label": "Win rate", "format": "0.0%"},
                              {"field": "low_pct", "label": "95% low", "format": "0.0%"},
                              {"field": "high_pct", "label": "95% high", "format": "0.0%"},
                              {"field": "n", "label": "Closed deals (n)", "format": "0,0"},
                              {"field": "small_sample", "label": "Small sample"}],
          so_what="Read the interval, not the point: two groups whose intervals overlap widely are not shown to differ.",
          position={"sizeX": 12, "sizeY": 8})


def _pipeline_story(c, f):
    """Where we are, why, what's at risk, what to do."""
    cur = f.get("cur") or "This quarter"
    if f.get("won") is not None and f.get("target"):
        where = (f"{cur} has closed {c.money(f['won'])} of its {c.money(f['target'])} target ({pct(f['won'] / f['target'])})"
                 + (f" with {pct(f['el'])} of the quarter gone." if f.get("el") else "."))
    else:
        where = f"{cur}: {c.money(f.get('point'))} expected by the model."
    pace = f.get("pace")
    c.section("where", "Where we are", where,
              ["bookings-pace", "forecast-range"] if pace else ["coverage", "forecast-range"])
    wf = f.get("wf")
    why = (f"Lost deals took {c.money(wf.get('lost'))} out of the pipeline closing in {f['wq']} since {wf.get('from')}, against "
           f"{c.money(wf.get('new'))} added." if wf else
           f"{f['cov_txt']}." if f.get("cov_txt") else
           f"The model expects {c.money(f.get('point'))} for {cur}" + (f" against a {c.money(f['target'])} target." if f.get("target") else "."))
    c.section("why", "Why", why, ["pipeline-movement", "coverage"] if pace else ["pipeline-movement", "stage-funnel"])
    bits = []
    if f.get("aged") is not None:
        bits.append(f"{f['aged']} open deals are stuck past {f['aged_x']}x their stage's usual time")
    if f.get("off_top"):
        b = f["off_top"][1]
        bits.append(f"{f['off_top'][0]}'s forecast calls run {fmt.format_value(abs(b), '0%')} "
                    f"{'above' if b > 0 else 'below'} what closes")
    c.section("risk", "What's at risk", ("; ".join(bits) + ".") if bits else "0 risks could be measured.",
              ["aging", "rep-bias"], highlight=f.get("off") or None)
    rv = f.get("review")
    c.section("act", "What to do", (f"Review {rv[0]} deals holding {c.money(rv[1])} first; {rv[2]} open deals carry risk "
                                    "points in all.") if rv else "1 list to work: the deals with risk points.",
              ["deal-risks"])


def pipeline_pacing(c, cur):
    """A pacing chart for the current quarter from closed-won dates, when the output folder or --source-data
    holds pipeline_opportunities.csv. Returns the chart's id, or None."""
    name = "pipeline_opportunities.csv"
    path = next((os.path.join(d, name) for d in (c.folder, c.source_data) if d and os.path.isfile(os.path.join(d, name))), None)
    if not path:
        return None
    tbl = tables.read_table(path)
    cols = {k: tables.find_column(tbl["columns"], k) for k in ("status", "close_date", "amount")}
    if None in cols.values():
        c.missing(f"Bookings pacing: {name} has no {', '.join(k for k, v in cols.items() if v is None)} column.")
        return None
    import revenue_types as rt
    as_of = rt._date(c.s.get("as_of")) or dt.date.max
    by, bad = {}, 0
    for r in tbl["rows"]:
        if str(r.get(cols["status"]) or "").strip().lower() != "won":
            continue
        d, v = rt._date(r.get(cols["close_date"])), tables.to_num(r.get(cols["amount"]))
        if d is None or v is None:
            bad += 1
            continue
        if d <= as_of:
            by[d.isoformat()] = by.get(d.isoformat(), 0.0) + v
    if not by:
        c.missing(f"Bookings pacing: {name} has no won deals with a readable close date and amount.")
        return None
    c.inputs.append(name)
    data = c.write("closed_won_daily.csv", ["date", "amount"], sorted([d, round(v, 2)] for d, v in by.items()))
    tiers = []
    for per in (g(c.s, "forecast") or {}).values():
        if isinstance(per, dict) and per.get("period"):
            for tier, k in (("commit", "low"), ("base", "point"), ("best case", "high")):
                if per.get(k) is not None:
                    tiers.append([per["period"], tier, round(per[k], 2)])
    for p in [g(c.s, "coverage", "current"), g(c.s, "coverage", "next")]:
        if p and p.get("target") is not None:
            tiers.append([p["period"], "target", p["target"]])
    tdata = c.write("forecast_tiers.csv", ["quarter", "tier", "amount"], tiers)
    c.top["fiscal_year_start_month"] = int(c.s.get("fiscal_year_start_month") or 1)
    fy = c.top["fiscal_year_start_month"]
    won_now = sum(v for d, v in by.items() if rt.same_period(rt.quarter_label(dt.date.fromisoformat(d), fy), cur["period"]))
    nm = cat_names(c.s)
    note = (f"{nm('commit', 'Commit')} is the reps' {nm('commit', 'commit')} roll-up (the forecast's range low), base is the model "
            f"point estimate and {nm('best case', 'best case')} the range high, from forecast.csv.") \
        if nm("commit", None) or nm("best case", None) else \
        ("Commit is the reps' commit roll-up (the forecast's range low), base is the model point estimate and best "
         "case the range high, from forecast.csv.")
    if cur.get("won") is not None and abs(won_now - cur["won"]) > max(1.0, 0.005 * cur["won"]):
        note += (f" Closed won from {name} adds to {c.money(won_now)}; the pipeline summary says {c.money(cur['won'])}: "
                 "check the as-of date and status values.")
    if bad:
        note += f" {bad} won deal{'s' if bad != 1 else ''} with no readable close date or amount {'are' if bad != 1 else 'is'} left out."
    c.add(type="pacing", id="bookings-pace", title=f"{cur['period']} bookings against the usual pace: {c.money(won_now)} so far",
          data=data, x="date", y="amount", tiers=tdata, current=cur["period"], format=c.mfmt, note=note,
          **({"tier_labels": {"Commit": nm("commit", "Commit"), "Best case": nm("best case", "Best case")}}
             if nm("commit", None) or nm("best case", None) else {}),
          subtitle=f"Cumulative closed won ({c.unit}). Dashed: where past quarters' shape says you'd be. Dotted: today's total carried forward",
          position={"sizeX": 7, "sizeY": 8})
    return "bookings-pace"


# ---------------------------------------------------------------- deal-desk
# rows shown in each preset's closing action table [pack default]: one short list, the file has the rest
ACTION_ROWS = 10
# under this many deals a rate is a small sample, the threshold the other skills use [pack default]
SMALL_SAMPLE = 30
BAND_ORDER = ("0%", "0-10%", "10-20%", "20-30%", "30%+")
# the only currency symbols the number formats accept; any other currency is written as its code
SYMBOL = {"USD": "$", "EUR": "€", "GBP": "£"}
UNSTATED = "unstated"


class Currencies:
    """The currencies of a deal-desk run. Amounts in two currencies are never added or compared: with several,
    `order` lists them by won deals (never by amount), most first, then by code, and each tile and chart shows
    one of them. With one, `one` is its code, or None when no currency was written (shown as $, as before)."""

    def __init__(self, s, checks):
        rows = (checks or {}).get("rows", [])
        found = {self.norm(r.get("currency")) for r in rows}
        rec = g(s, "reconciliation") or {}
        maps = [g(s, "discounts", "weighted_discount_by_currency") or {}, g(s, "realization", "by_currency") or {},
                *[(rec.get("by_currency") or {}).get(k) or {} for k in ("possible_leakage", "possible_timing")]]
        found |= {self.norm(k) for m in maps for k in m}
        stated = found - {UNSTATED}
        self.multi = len(stated) > 1 or (len(stated) == 1 and UNSTATED in found and any(maps))
        self.deals = {}
        for r in rows:
            k = self.key(r.get("currency"))
            self.deals[k] = self.deals.get(k, 0) + 1
        self.order = sorted(found, key=lambda k: (-self.deals.get(k, 0), k == UNSTATED, k)) if self.multi else []
        self.one = None if self.multi else (rec.get("currency") or (stated.pop() if stated else None))

    @staticmethod
    def norm(v):
        v = str(v or "").strip()
        return UNSTATED if not v or v.lower() == UNSTATED else v.upper()

    def key(self, v):
        return self.norm(v) if self.multi else None

    def by(self, m):
        """A per-currency dict from the summary with its keys read the same way ('' and 'unstated' are one)."""
        return {self.norm(k): v for k, v in (m or {}).items()}

    def fmt(self, cur, pattern="0.0a"):
        """A number format for one currency; cur None with several currencies (a mixed table): no symbol."""
        if self.multi:
            return SYMBOL.get(cur, "") + pattern
        return ("$" if self.one is None else SYMBOL.get(self.one, "")) + pattern

    def unit(self, cur):
        """For axis labels: '$', '€', or the code."""
        cur = cur if self.multi else self.one
        return "$" if cur is None else ("no currency stated" if cur == UNSTATED else cur if self.multi else SYMBOL.get(cur, cur))

    def money(self, v, cur=None):
        """One amount in its own currency, for a title after prefix(): '$6.9k', 'JPY 15.0k'."""
        if v is None:
            return "not assessed"
        cur = cur if self.multi else self.one
        body = fmt.format_value(v, self.fmt(cur))
        return body if cur is None or cur in SYMBOL or cur == UNSTATED else f"{cur} {body}"

    def text(self, v, cur, pattern="0.0a"):
        """One figure in a list of currencies, code first: 'EUR 3.0k', 'EUR 24.0%'."""
        body = "not assessed" if v is None else fmt.format_value(v, pattern)
        return f"{body} with no currency stated" if cur == UNSTATED else f"{cur} {body}"

    def listing(self, vals, pattern="0.0a"):
        parts = [self.text(vals[k], k, pattern) for k in self.order if k in vals]
        return parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " and " + parts[-1] if parts else ""

    def names(self):
        out = [("no currency stated" if k == UNSTATED else k) for k in self.order]
        return ", ".join(out[:-1]) + " and " + out[-1]

    def slug(self, cur):
        return "" if cur == self.order[0] else "-" + re.sub(r"[^a-z0-9]+", "-", cur.lower())

    def prefix(self, cur):
        return ("In " + ("deals with no currency stated" if cur == UNSTATED else cur) + ", ") if self.multi else ""

    def note(self):
        return (f"Amounts in {len(self.order)} currencies are not added or compared ({self.names()}): each tile "
                f"and chart shows one currency, {self.order[0]} (the most won deals) in the story and the others "
                "under More detail.")


def approver_rank(role, ranks):
    """Rank of an approver's title under the policy's approver_rank, or None when the title isn't recognised: the
    same matching as revops-deal-desk's approver_rank (blank, 'none' and 'n/a' are nobody, rank 0)."""
    norm = lambda v: re.sub(r"[^a-z0-9]+", " ", (v or "").lower()).strip()   # noqa: E731
    r = norm(role)
    if r in ("", "none", "n a", "na"):
        return 0
    ranks = {norm(k): v for k, v in ranks.items()}
    if r in ranks:
        return ranks[r]
    for k in sorted(ranks, key=len, reverse=True):
        if k and re.search(r"(?<![a-z0-9])" + re.escape(k) + r"(?![a-z0-9])", r):
            return ranks[k]
    return None


def deal_desk(c):
    s = c.s
    take, facts = [], {}
    won = s.get("won_deals")
    disc = g(s, "discounts") or {}
    bands = disc.get("bands") or {}
    tiers = g(s, "policy", "tiers") or []
    chk = c.table("deal_checks.csv")
    cur = Currencies(s, chk)
    if cur.multi:
        c.top["notes"] = " ".join(x for x in (c.top.get("notes"), cur.note()) if x)
    free = min((t["max_discount"] for t in tiers if str(t.get("approver", "")).strip().lower() in ("none", "")), default=None)
    pol = ("[pack default] default policy" if str(s.get("policy_source") or "").startswith("default")
           else "[your policy] " + str(s.get("policy_source") or "discount policy"))
    split = (f"amounts in {len(cur.order)} currencies are not added, and no figure per currency could be read"
             if cur.multi else None)
    wd, wd_cur = disc.get("weighted_discount"), None
    wd_by = cur.by(disc.get("weighted_discount_by_currency")) if cur.multi else {}
    if wd_by:   # several currencies: a per-currency figure, never the run's total
        wd_cur = next(k for k in cur.order if k in wd_by)
        wd = wd_by[wd_cur]
    c.kpi("avg_discount", "Average discount" + (f" ({cur.unit(wd_cur)})" if wd_cur else ""), wd, free,
          pol if free is not None else None, "0.0%",
          explains="where", target_label="No-approval ceiling", delta_good="down", period="won deals, value-weighted",
          detail=("Not added: " + cur.listing({k: v for k, v in wd_by.items() if k != wd_cur}, "0.0%") + ".")
          if len(wd_by) > 1 else None,
          missing=split if cur.multi and wd is None else "no won deals with list and net price")
    under = g(s, "rule_counts", "under_approved")
    if under is not None:   # deal-desk counts unapproved non-standard terms separately; both are below policy
        under += g(s, "rule_counts", "nonstandard_unapproved") or 0
    c.kpi("right_level", "Discount and terms approved at the right level", (won - under) / won * 100 if won and under is not None else None,
          100, "[pack default] every discount signed at its policy level", "0.0%", explains="risk",
          period=f"{won} won deals" if won else None, missing="no approver column or approval policy")
    recon_k = g(s, "reconciliation")
    leak_by = deal_desk_leakage(c, cur, recon_k, chk)
    leak, leak_cur = (recon_k.get("possible_leakage") if recon_k else None), None
    if leak_by:
        leak_cur = next(k for k in cur.order if k in leak_by)
        leak = leak_by[leak_cur]
    named = leak_cur or (cur.one if cur.one and cur.one not in SYMBOL else None)
    c.kpi("leakage", "Possible leakage" + (f" ({cur.unit(named)})" if named else ""), leak, 0,
          "[pack default] nothing billed below the contract", cur.fmt(leak_cur), explains="risk", delta_good="down",
          period="booked vs billed, to confirm",
          detail=("Not added: " + cur.listing({k: v for k, v in leak_by.items() if k != leak_cur}) + ".")
          if len(leak_by) > 1 else None,
          missing=split if recon_k and cur.multi else "no invoices file was reconciled")
    reason_from = g(s, "policy", "reason_required_from") or 10
    need = [r for r in (chk or {}).get("rows", []) if (tables.to_num(r.get("discount_pct")) or 0) >= reason_from]
    rcol = tables.find_column(chk["columns"], "discount_reason") if chk else None
    with_reason = (sum(1 for r in need if str(r.get(rcol) or "").strip()) / len(need) * 100) if need and rcol else None
    flag = g(s, "policy", "missing_reason_flag")
    c.kpi("reason", "Discounts with a reason", with_reason, None if flag is None else round((1 - flag) * 100, 1),
          f"[pack default] at most {fmt.format_value((flag or 0) * 100, '0%')} missing" if flag is not None else None,
          "0.0%", period=f"{len(need)} deals at {fmt.format_value(reason_from, '0')}%+ off" if need else None,
          source="deal_checks.csv", explains="act",
          missing="no discount reason column in deal_checks.csv")
    facts.update(free=free, weighted=wd, wd_cur=wd_cur, share=disc.get("share_discounted"), won=won)
    if bands:
        order = [b for b in BAND_ORDER if b in bands] + [b for b in bands if b not in BAND_ORDER]
        wr = disc.get("win_rate_by_band") or {}
        data = c.write("discount_bands.csv", ["band", "deals", "win_rate_pct"],
                       [[b, bands[b], round(wr[b]["win_rate"] * 100, 1) if b in wr else None] for b in order])
        top = max(order, key=lambda b: bands[b])
        c.add(type="column", id="discount-bands", title=f"{bands[top]} won deals sit in the {top} band, the most common",
              data=data, x="band", y="deals", format="0,0", sort="none", highlight=[top],
              subtitle="Won deals by discount off list price", y_label="Won deals",
              so_what=f"{pct(disc.get('share_discounted'))} of won deals carry a discount; the next chart shows where "
                      "the deepest ones land →",
              position={"sizeX": 6, "sizeY": 7})
    else:
        c.missing("Discount bands: no won deals with list and net price.")
    # value-weighted by segment when the skill gives it (the wiki's average discount); older summaries hold simple means
    segw = {k: v.get("weighted_discount") for k, v in (disc.get("by_segment_weighted") or {}).items()
            if isinstance(v, dict) and v.get("weighted_discount") is not None}
    seg = segw or disc.get("by_segment") or {}
    basis = "value-weighted" if segw else "simple mean per deal"
    if seg:
        data = c.write("discount_by_segment.csv", ["segment", "avg_discount"], [[k, v] for k, v in seg.items()])
        hi, lo = max(seg, key=seg.get), min(seg, key=seg.get)
        c.add(type="hbar", id="discount-by-segment",
              title=f"{hi} deals average {fmt.format_value(seg[hi], '0.0%')} off, the deepest of {len(seg)} segments",
              data=data, x="segment", y="avg_discount", format="0.0%", highlight=[hi], y_label="Average discount (%)",
              subtitle=f"Average discount on won deals, by segment ({basis})",
              so_what=f"Check {hi} price points first: {lo} closes at {fmt.format_value(seg[lo], '0.0%')}.",
              position={"sizeX": 6, "sizeY": 7})
        take.append(f"{hi} carries the deepest average discount, {fmt.format_value(seg[hi], '0.0%')} against "
                    f"{fmt.format_value(seg[lo], '0.0%')} in {lo}.")
    else:
        c.missing("Discount by segment: no segment column in the deals file.")
    reps = disc.get("by_rep") or []
    if reps:
        data = c.write("discount_by_rep.csv", ["rep", "avg_discount", "deals", "vs_team"],
                       [[r["rep"], r["avg_discount"], r["deals"], r.get("vs_team")] for r in reps])
        outl = [r["rep"] for r in disc.get("rep_outliers") or []]
        o1 = next((r for r in reps if r["rep"] in outl), None)
        facts["outl"], facts["o1"] = outl, o1
        c.add(type="hbar", id="discount-by-rep",
              title=(f"{o1['rep']} averages {fmt.format_value(o1['avg_discount'], '0.0%')} off, "
                     f"{fmt.format_value(o1.get('vs_team') or 0, '0.0')}x the team" if o1
                     else f"No rep of {len(reps)} stands out from the team average"),
              data=data, x="rep", y="avg_discount", format="0.0%", y_label="Average discount (%)",
              highlight=outl or None, limit=12,
              subtitle="Average discount on each rep's won deals (simple mean per deal, the basis of the outlier rule)",
              so_what=(f"Ask {o1['rep']}'s manager which deals needed it; the discounts add up in the next chart →"
                       if o1 else "Discounting is a team habit, not one rep's."), position={"sizeX": 6, "sizeY": 7})

    checks = chk
    rank = {k.lower(): v for k, v in (g(s, "policy", "approver_rank") or {}).items()}
    if checks and rank:
        def rk(v):
            return approver_rank(v, rank)
        # as revops-deal-desk does: a recorded title the policy doesn't list is approver_unrecognised, not
        # under-approved, so it is counted apart and never ranked as nobody
        unrec = [r for r in checks["rows"] if rk(r.get("recorded_approver")) is None]
        viol = [r for r in checks["rows"] if rk(r.get("recorded_approver")) is not None
                and (rk(r.get("required_approver")) or 0) > rk(r.get("recorded_approver"))]
        cols = ["deal_id", "account", "rep", "close_date", "net_annual", "discount_pct", "required_approver", "recorded_approver"]
        if cur.multi:   # largest first within each currency, the currency with most won deals first
            viol.sort(key=lambda r: (cur.order.index(cur.key(r.get("currency"))), -(tables.to_num(r.get("net_annual")) or 0)))
        data = c.write("approval_violations.csv", cols + (["currency"] if cur.multi else []),
                       [[r.get(k, "") or ("nobody" if k == "recorded_approver" else "") for k in cols]
                        + ([cur.key(r.get("currency"))] if cur.multi else []) for r in viol])
        pairs = {}
        for r in viol:
            key = f"{r.get('required_approver')} needed, {(r.get('recorded_approver') or 'nobody')} approved"
            pairs[key] = pairs.get(key, 0) + 1
        pdata = c.write("approval_gaps.csv", ["gap", "deals"], sorted(pairs.items(), key=lambda kv: -kv[1]))
        topgap = max(pairs, key=pairs.get) if pairs else None
        facts["viol"] = len(viol)
        n_disc, n_terms = g(s, "rule_counts", "under_approved"), g(s, "rule_counts", "nonstandard_unapproved")
        split_note = (f" ({n_disc} on discount, {n_terms} on non-standard terms)"
                      if n_disc is not None and n_terms and n_disc + n_terms == len(viol) else "")
        facts["split_note"] = split_note
        unrec_note = (f"; {len(unrec)} more recorded an approver the policy doesn't list" if unrec else "")
        c.add(type="hbar", id="approval-gaps",
              title=(f"{pairs[topgap]} deals: {topgap[:1].lower() + topgap[1:]}, the commonest gap" if topgap
                     else "0 deals missing a required approval"),
              data=pdata, x="gap", y="deals", format="0,0", highlight=[topgap] if topgap else None, y_label="Won deals",
              subtitle="Won deals whose discount or non-standard terms needed a more senior approver than the one recorded",
              so_what="Make the quoting tool require the approver before a quote goes out; then check billing →",
              position={"sizeX": 6, "sizeY": 7})
        c.add(type="table", id="approvals-below",
              title=f"{len(viol)} won deals lacked the approval their discount or terms needed{split_note}: fix the largest first"
                    + (" in each currency" if cur.multi else ""), data=data,
              columns=["deal_id", "account", "rep", {"field": "net_annual", "label": "Net annual", "format": cur.fmt(None, "0,0")},
                       {"field": "discount_pct", "label": "Discount", "format": "0.0%"},
                       {"field": "required_approver", "label": "Needed"}, {"field": "recorded_approver", "label": "Approved by"}]
                      + ([{"field": "currency", "label": "Currency"}] if cur.multi else []),
              sort="desc", limit=ACTION_ROWS, so_what="Each row needs a retro sign-off from the approver its discount required, "
                                             "and the rep a reminder of the policy.",
              position={"sizeX": 12, "sizeY": 9})
        take.insert(0, f"{len(viol)} of {won or len(checks['rows'])} won deals ({pct(len(viol) / (won or len(checks['rows'])))}) "
                       f"lacked the approval their discount or terms needed{split_note}{unrec_note}.")
    else:
        c.missing("Approval violations: deal_checks.csv or the approval policy is not in the folder.")

    rec = c.table("reconciliation_exceptions.csv")
    recon = g(s, "reconciliation")
    if rec and recon:
        timing_by = cur.by((recon.get("by_currency") or {}).get("possible_timing"))
        groups = [k for k in cur.order if any(cur.key(r.get("currency")) == k for r in rec["rows"])] if cur.multi else [None]
        for i, k in enumerate(groups):
            sub = [r for r in rec["rows"] if cur.key(r.get("currency")) == k]
            leak_k = leak_by.get(k) if cur.multi else recon.get("possible_leakage")
            deal_desk_exceptions(c, cur, k, sub, leak_k, "" if i == 0 else cur.slug(k))
        facts["leak"] = None if cur.multi else recon.get("possible_leakage")
        c.add(type="table", id="exceptions-list", title=f"{len(rec['rows'])} booked-vs-billed exceptions",
              data="data/reconciliation_exceptions.csv",
              columns=["deal_id", "account", "check",
                       {"field": "amount_at_stake", "label": "At stake", "format": cur.fmt(None, "0,0")}, "detail"]
                      + ([{"field": "currency", "label": "Currency"}] if cur.multi else []),
              sort="desc", position={"sizeX": 12, "sizeY": 9},
              so_what="Possible, not confirmed: each row needs the contract and the invoice side by side.")
        n_leak = sum(1 for r in rec["rows"] if "leakage" in (r.get("label") or ""))
        if checks:
            wgroups = [k for k in cur.order if any(cur.key(r.get("currency")) == k for r in checks["rows"])] \
                if cur.multi else [None]
            for i, k in enumerate(wgroups):
                sub = [r for r in checks["rows"] if cur.key(r.get("currency")) == k]
                if cur.multi:
                    lk, tm = leak_by.get(k), timing_by.get(k, 0 if k in leak_by else None)
                    gap = None if lk is None or tm is None else lk + tm
                else:
                    gap = (recon.get("possible_leakage") or 0) + (recon.get("possible_timing") or 0) \
                        if recon.get("possible_leakage") is not None else None
                off = deal_desk_waterfall(c, cur, k, sub, gap, "" if i == 0 else cur.slug(k))
                if i == 0:
                    facts["disc_off"], facts["disc_cur"] = off, k
        if cur.multi:
            tm = cur.listing(timing_by) if timing_by else None
            take.append(f"Possible leakage, per currency and not added: {cur.listing(leak_by) or 'not assessed'}, "
                        f"in {n_leak} booked-vs-billed exceptions" + (f"; likely timing differences: {tm}." if tm else "."))
        else:
            take.append(f"{cur.money(recon.get('possible_leakage'))} of possible leakage sits in {n_leak} booked-vs-billed "
                        f"exceptions, plus {cur.money(recon.get('possible_timing'))} of likely timing differences.")
    else:
        c.missing("Booked vs billed and the leakage waterfall: no invoices file was reconciled "
                  + (f"({g(s, 'reconciliation_not_assessed')})." if g(s, "reconciliation_not_assessed") else "(no reconciliation_exceptions.csv)."))
    deal_desk_realization(c, cur)
    while len(take) < 3:
        md = disc.get("median_discount")
        take.append((f"Median discount on won deals is {fmt.format_value(md, '0.0%') if md is not None else 'not assessed'}; "
                     + (f"weighted by value it is {fmt.format_value(disc['weighted_discount'], '0.0%')}."
                        if disc.get("weighted_discount") is not None else
                        f"weighted by value, per currency and not added: {cur.listing(wd_by, '0.0%')}." if wd_by else
                        "weighted by value it is not assessed."))
                    if disc else f"{won or 0} won deals were checked against the discount policy.")
    f = facts
    in_cur = f" in {cur.unit(f['wd_cur'])} deals" if f.get("wd_cur") else ""
    c.section("where", "Where we are",
              (f"{pct(f['share'])} of {f['won']} won deals carry a discount, {fmt.format_value(f['weighted'], '0.0%')} "
               f"on average by value{in_cur}" + (f" against a {fmt.format_value(f['free'], '0%')} no-approval ceiling." if f.get("free") is not None else "."))
              if f.get("share") is not None and f.get("weighted") is not None else f"{f.get('won') or 0} won deals were checked.",
              ["discount-bands", "discount-by-segment"])
    o1 = f.get("o1")
    why = []
    if o1:
        why.append(f"{o1['rep']} discounts {fmt.format_value(o1.get('vs_team') or 0, '0.0')}x the team average")
    if f.get("disc_off"):
        p = cur.prefix(f.get("disc_cur"))
        why.append(f"{p[:1].lower() + p[1:]}discounts take {cur.money(f['disc_off'][0], f.get('disc_cur'))} "
                   "a year off list price")
    c.section("why", "Why", ("; ".join(why) + ".")[:1].upper() + ("; ".join(why) + ".")[1:] if why else "1 rep view and 1 price view.",
              ["discount-by-rep", "leakage-waterfall"], highlight=f.get("outl") or None)
    risk = []
    if f.get("viol") is not None:
        risk.append(f"{f['viol']} won deals were signed below the approver their discount or terms needed"
                    f"{f.get('split_note') or ''}")
    if f.get("leak") is not None:
        risk.append(f"{cur.money(f['leak'])} may be billed short")
    elif cur.multi and leak_by and rec:
        risk.append(f"{cur.listing(leak_by)} may be billed short (per currency, not added)")
    c.section("risk", "What's at risk", ("; ".join(risk) + ".")[:1].upper() + ("; ".join(risk) + ".")[1:] if risk
              else "0 risks could be measured.", ["approval-gaps", "billing-exceptions"])
    c.section("act", "What to do", (f"Get retro sign-off on the {f['viol']} deals missing an approval, largest first."
                                    if f.get("viol") else "1 list to work: deals missing a required approval."), ["approvals-below"])
    deal_desk_measures(c)
    return c.spec("deal_desk", "Deal desk: discounts, approvals and billing", take[:3],
                  [{"column": "rep", "label": "Rep"}, {"column": "close_date", "label": "Close date", "type": "date"}],
                  question="Are discounts within policy, signed at the right level and billed as booked?")


def deal_desk_leakage(c, cur, recon, checks):
    """Possible leakage per currency when the run has several, else {}. A currency the skill left out had nothing
    billed short (0), unless every deal in it was not assessed. When only one currency had anything billed short
    the skill writes one total and no per-currency figures: the total belongs to the currency of the leakage rows.
    A null total with no per-currency figures gives {} (not assessed)."""
    if not cur.multi or not recon:
        return {}
    by = recon.get("by_currency")
    if isinstance(by, dict):
        leak = cur.by(by.get("possible_leakage"))
    elif recon.get("possible_leakage") is None:
        return {}
    else:
        path = os.path.join(c.folder, "reconciliation_exceptions.csv")
        rows = tables.read_table(path)["rows"] if os.path.isfile(path) else []
        found = {cur.key(r.get("currency")) for r in rows if "leakage" in str(r.get("label") or "")}
        if len(found) > 1:
            return {}
        leak = {found.pop(): recon["possible_leakage"]} if found else {}
    skipped = {d for ids in ((recon.get("not_assessed") or {}).values()) for d in ids}
    out = {}
    for k in cur.order:
        ids = {r.get("deal_id") for r in (checks or {}).get("rows", []) if cur.key(r.get("currency")) == k}
        out[k] = leak.get(k, None if ids and ids <= skipped else 0)
    return out


def deal_desk_exceptions(c, cur, k, rows, leak, slug):
    """The booked-vs-billed chart for one currency (k None: the run has one)."""
    by = {}
    dbl = [r for r in rows if str(r.get("check") or "").strip().lower() == "possible double billing"]
    for r in rows:
        # double billing is overbilling (customer risk): its own bar, never counted as billed short
        name = "Possible double billing" if r in dbl else label(r.get("label", ""))
        by[name] = by.get(name, 0) + (tables.to_num(r.get("amount_at_stake")) or 0)
    data = c.write(f"exceptions_by_label{slug.replace('-', '_')}.csv", ["exception", "amount_at_stake"],
                   sorted(by.items(), key=lambda kv: -kv[1]))
    short = [r for r in rows if r not in dbl and "overbilling" not in str(r.get("label") or "")]
    dbl_amt = sum(tables.to_num(r.get("amount_at_stake")) or 0 for r in dbl)
    c.add(type="hbar", id="billing-exceptions" + slug,
          title=(f"{cur.prefix(k)}{cur.money(leak, k)} may be billed short across {len(short)} exceptions" if leak is not None
                 else f"{cur.prefix(k)}{len(short)} exceptions may be billed short; the amount is not assessed")
                + (f"; {len(dbl)} possible double billing{'s' if len(dbl) != 1 else ''} ({cur.money(dbl_amt, k)}) may overbill"
                   if dbl else ""),
          data=data, x="exception", y="amount_at_stake", format=cur.fmt(k), y_label=f"At stake ({cur.unit(k)})",
          subtitle="Booked against billed, by kind of mismatch, over each contract's billing term",
          so_what=("Finance confirms each one against the contract before anyone calls the customer"
                   + ("; for a double billing, check the invoice numbers and credit notes first." if dbl else "."))
          if not slug else f"Confirmed the same way as the {cur.order[0]} exceptions, in {cur.unit(k)}.",
          position={"sizeX": 6, "sizeY": 7})


def deal_desk_waterfall(c, cur, k, rows, gap, slug):
    """List price to net booked for one currency's won deals; returns (discounts off, share of list)."""
    lst = sum(tables.to_num(r.get("list_annual")) or 0 for r in rows)
    net = sum(tables.to_num(r.get("net_annual")) or 0 for r in rows)
    # one basis only: annual contract value. Exception amounts are billing amounts over each contract's
    # term (a 24-month deal counts twice), so they stay in the exceptions chart, not in this bridge.
    data = c.write(f"leakage_waterfall{slug.replace('-', '_')}.csv", ["step", "amount"],
                   [["List price", round(lst, 2)], ["Discounts", round(net - lst, 2)], ["Net booked", round(net, 2)]])
    u = cur.unit(k)
    title = (f"{cur.prefix(k)}discounts take {cur.money(lst - net, k)} ({pct((lst - net) / lst) if lst else '0%'}) "
             "off annual list price")
    c.add(type="waterfall", id="leakage-waterfall" + slug, title=title[:1].upper() + title[1:],
          data=data, x="step", subtitle=f"From list price to net booked, annual contract value ({u})",
          y="amount", totals=["List price", "Net booked"], format=cur.fmt(k), y_label=f"Annual contract value ({u})",
          so_what=f"Every point of discount held back is worth about {cur.money(lst / 100, k)} a year"
                  + ("; the approvals below show where the policy slipped ↓" if not slug else "."),
          note=f"All bars are annual contract value. The {cur.money(gap, k)} in booked-vs-billed exceptions is "
               "measured over each contract's billing term, so it is charted on its own, not subtracted here.",
          position={"sizeX": 6, "sizeY": 7})
    return lst - net, (lst - net) / lst if lst else 0


def deal_desk_realization(c, cur):
    """Price realization (net as a share of list, value-weighted) by quarter, and the segment and rep rows in a
    table, from realization.csv. With several currencies, one series per currency."""
    rz = c.table("realization.csv")
    rows = (rz or {}).get("rows", [])
    q = [r for r in rows if r.get("dimension") == "quarter" and tables.to_num(r.get("realization_pct")) is not None]
    if not q:
        c.missing("Price realization: realization.csv is not in the folder.")
        return
    main = next((k for k in cur.order if any(cur.key(r.get("currency")) == k for r in q)), None)
    alls = [r for r in rows if r.get("dimension") == "all" and cur.key(r.get("currency")) == main]
    allr = tables.to_num(alls[0].get("realization_pct")) if alls else None
    data = c.write("realization_by_quarter.csv", ["quarter", "realization_pct", "deals"] + (["currency"] if cur.multi else []),
                   [[r["group"], tables.to_num(r["realization_pct"]), tables.to_num(r.get("deals"))]
                    + ([cur.key(r.get("currency"))] if cur.multi else []) for r in q])
    mq = [r for r in q if cur.key(r.get("currency")) == main]
    low = min(mq, key=lambda r: tables.to_num(r["realization_pct"]))
    lp = fmt.format_value(tables.to_num(low["realization_pct"]), "0.0%")
    c.add(type="column", id="realization",
          title=f"{cur.prefix(main)}{low['group']} realizes {lp} of list, the lowest of {len(mq)} quarters",
          data=data, x="quarter", y="realization_pct", format="0.0%", sort="none",
          series="currency" if cur.multi else None, highlight=None if cur.multi else [low["group"]],
          y_label="Net as % of list", subtitle="Won deals: net value as a share of list value, weighted by deal value"
                                               + (", one series per currency" if cur.multi else ""),
          so_what=(f"{cur.prefix(main)}all won deals realize {fmt.format_value(allr, '0.0%')}; " if cur.multi and allr is not None
                   else f"Across all won deals it is {fmt.format_value(allr, '0.0%')}; " if allr is not None else "")
                  + f"{low['group']} rests on {tables.to_num(low.get('deals')) or 0:,.0f} deals, so check its size before reading a trend.",
          position={"sizeX": 6, "sizeY": 7})
    det = [r for r in rows if r.get("dimension") in ("segment", "rep")]
    if det:
        ddata = c.write("realization_detail.csv", ["dimension", "name", "deals", "list_value", "net_value", "realization_pct"]
                        + (["currency"] if cur.multi else []),
                        [[label(r["dimension"]), r.get("group"), tables.to_num(r.get("deals")), tables.to_num(r.get("list_value")),
                          tables.to_num(r.get("net_value")), tables.to_num(r.get("realization_pct"))]
                         + ([cur.key(r.get("currency"))] if cur.multi else []) for r in det])
        worst = min(det, key=lambda r: tables.to_num(r.get("realization_pct")) or 0)
        c.add(type="table", id="realization-detail",
              title=f"{worst['group']} realizes {fmt.format_value(tables.to_num(worst.get('realization_pct')) or 0, '0.0%')} "
                    f"of list, the lowest of {len(det)} segments and reps",
              data=ddata, columns=[{"field": "dimension", "label": "By"}, {"field": "name", "label": "Name"},
                                   {"field": "deals", "label": "Won deals", "format": "0,0"},
                                   {"field": "list_value", "label": "List", "format": cur.fmt(None, "0,0")},
                                   {"field": "net_value", "label": "Net", "format": cur.fmt(None, "0,0")},
                                   {"field": "realization_pct", "label": "Net as % of list", "format": "0.0%"}]
                                  + ([{"field": "currency", "label": "Currency"}] if cur.multi else []),
              position={"sizeX": 12, "sizeY": 8})


# ---------------------------------------------------------------- territories
def territories(c):
    s = c.s
    take, facts = [], {}
    band = g(s, "config", "band_pct") or 15
    if c.cur_mixed:   # set_currency's note names the pipeline run; this page is the territories run's
        found = ", ".join(g(s, "currency_check", "found") or [])
        c.top["notes"] = (f"The territories run added amounts in several currencies ({found}) as written, without "
                          "converting: amounts carry no currency sign and totals mix currencies. Convert to one "
                          "currency and rerun.")
    card = c.table("balance_scorecard.csv")
    # likely house or catch-all owners (summary balance.house_owners, scorecard house_account): when the skill
    # left them out of the peer means and moves, they are left out of the band counts and the gap chart too
    house = set(g(s, "balance", "house_owners") or []) | {r.get("rep") for r in (card or {}).get("rows", [])
                                                         if str(r.get("house_account") or "").strip()}
    house_out = house if g(s, "balance", "house_owners_excluded") is not False and house else set()
    # leaders who own accounts without a quota (summary balance.left_out): out of the means, so not drawn either
    leaders = {r.get("rep") for r in g(s, "balance", "left_out") or []} if g(s, "balance", "left_out_applied") else set()
    out_names = house_out | leaders
    n_card = sum(1 for r in (card or {}).get("rows", []) if tables.to_num(r.get("potential_vs_peer_mean")) is not None)
    if card:
        card = {**card, "rows": [r for r in card["rows"] if r.get("rep") not in out_names]}
    pv = [tables.to_num(r.get("potential_vs_peer_mean")) for r in (card or {}).get("rows", [])]
    pv = [v for v in pv if v is not None]
    c.kpi("in_band", f"Reps inside the ±{band}% band", sum(1 for v in pv if abs(v) <= band) if pv else None,
          len(pv) if pv else None, f"[pack default] every rep inside ±{band}%", "0,0", explains="where",
          target_label="All reps", period="potential vs peer-group mean", source="balance_scorecard.csv", missing="balance_scorecard.csv is not in the folder")
    before = g(s, "balance", "before") or {}
    cvs = {k: v.get("cv") for k, v in before.items() if v.get("cv") is not None}
    wg = max(cvs, key=cvs.get) if cvs else None
    after_cv = g(s, "balance", "after", wg, "cv") if wg else None
    cv_ok = g(s, "config", "cv_ok")
    c.kpi("spread", "Book spread (CV), widest group", cvs.get(wg) if wg else None, cv_ok,
          f"[pack default] a spread of {cv_ok} or less" if cv_ok is not None else None, "0.00", explains="fix",
          target_label="Ceiling", delta_good="down", period=wg,
          detail=(f"{fmt.format_value(after_cv, '0.00')} after the proposed moves" if after_cv is not None else None),
          missing="no peer-group balance in the summary")
    cap = g(s, "capacity") or {}
    c.kpi("capacity", f"Capacity vs target{c.cur_label}", cap.get("capacity"), cap.get("target"),
          "[your plan] bookings target" if cap.get("target") is not None else None, c.mfmt,
          period=cap.get("attainment_source"), missing="no quotas or bookings history to size capacity",
          detail=capacity_detail(cap))
    roe = g(s, "rules_of_engagement") or {}
    c.kpi("unowned", "Unowned companies", roe.get("unowned_companies"), 0, "[pack default] every company has an owner",
          "0,0", delta_good="down", explains="act", period=f"{g(s, 'data', 'companies')} companies" if g(s, "data", "companies") else None,
          missing="no owner column in the accounts file")
    if card and tables.find_column(card["columns"], "potential_vs_peer_mean"):
        vals = [(r.get("rep"), tables.to_num(r.get("potential_vs_peer_mean")), r.get("peer_group")) for r in card["rows"]]
        vals = [v for v in vals if v[1] is not None]
        out = [v for v in vals if abs(v[1]) > band]
        # at most 12 bars: the reps furthest from their peer mean, the rest named in a note
        far = sorted(vals, key=lambda v: -abs(v[1]))[:12]
        gdata = c.write("potential_gap.csv", ["rep", "peer_group", "potential_vs_peer_mean"],
                        [[v[0], v[2], v[1]] for v in sorted(far, key=lambda v: -v[1])])
        worst = far[0] if far else None
        facts.update(out=len(out), n=len(vals), worst=worst, band=band, out_reps=[v[0] for v in out])
        c.add(type="hbar", id="potential-vs-peer",
              title=(f"{worst[0]} holds {fmt.format_value(worst[1], '+0%')} against its peer group; {len(out)} of {len(vals)} "
                     f"reps sit outside ±{band}%" if out else f"All {len(vals)} reps sit inside ±{band}% of their peer group"),
              data=gdata, x="rep", y="potential_vs_peer_mean", diverging=True, band=[-band, band], format="+0%", sort="none",
              diverging_labels=["Below peer mean", "Above peer mean"], highlight=[v[0] for v in out] or None,
              y_label="Potential vs peer-group mean (%)",
              subtitle="Each rep's account potential against the mean of reps in the same peer group (%)",
              so_what=(("The proposed moves below are aimed at the highlighted reps" if out
                        else "No rebalancing is needed on potential")
                       + (f"; {', '.join(sorted(house_out))}, likely house account{'s' if len(house_out) > 1 else ''}, "
                          f"{'are' if len(house_out) > 1 else 'is'} not drawn and not targeted" if house_out else "")
                       + (" ↓" if out else ".")),
              note=" ".join(x for x in (
                  (f"The {len(vals) - len(far)} reps closest to their peer mean are not drawn; the scorecard in More "
                   "detail lists everyone." if len(vals) > len(far) else None),
                  house_note(house, house_out),
                  f"{', '.join(sorted(leaders))} {'is' if len(leaders) == 1 else 'are'} left out: accounts but no quota (the scorecard file gives the reason in not_a_seller)."
                  if leaders else None) if x) or None,
              position={"sizeX": 12, "sizeY": 8})
        if vals:
            worst = max(vals, key=lambda v: abs(v[1]))
            take.append(f"{worst[0]} ({worst[2]}) holds {fmt.format_value(worst[1], '+0%')} against the peer-group mean, "
                        f"the widest gap of {len(vals)} reps; the band is ±{band}%.")
        c.add(type="table", id="scorecard", title=f"Balance scorecard, all {n_card} reps", data="data/balance_scorecard.csv",
              columns=table_cols(card, ("rep", "peer_group", "potential", "potential_vs_peer_mean", "pipeline",
                                        "pipeline_coverage", "trailing_12m_attainment"), ("potential", "pipeline"),
                                 {"potential_vs_peer_mean": "Vs peer mean", "trailing_12m_attainment": "12-month attainment"},
                                 c.cfmt, c.cur_label),
              position={"sizeX": 6, "sizeY": 12}, so_what="Sort by any column; the peer-group filter applies.")
    else:
        c.missing("Balance scorecard: balance_scorecard.csv is not in the folder.")

    ba = c.table("before_after.csv")
    if ba and tables.find_column(ba["columns"], "potential_vs_mean_before"):
        rows = []
        for r in ba["rows"]:
            for when, col in (("Before", "potential_vs_mean_before"), ("After", "potential_vs_mean_after")):
                v = tables.to_num(r.get(col))
                if v is not None:
                    rows.append([r.get("rep"), r.get("peer_group"), when, v])
        data = c.write("before_after_long.csv", ["rep", "peer_group", "when", "potential_vs_mean"], rows)
        moved = [r for r in ba["rows"] if tables.to_num(r.get("potential_change")) not in (None, 0)]
        mv_reps = {r.get("rep") for r in moved}
        data = c.write("before_after_long.csv", ["rep", "peer_group", "when", "potential_vs_mean"],
                       [r for r in rows if r[0] in mv_reps])
        after_out = sum(1 for r in ba["rows"] if r.get("rep") not in out_names
                        and abs(tables.to_num(r.get("potential_vs_mean_after")) or 0) > band)
        facts.update(moved=len(moved), after_out=after_out)
        c.add(type="grouped_bar", id="before-after",
              title=(f"The moves change {len(moved)} reps' books and leave {after_out} outside ±{band}%"),
              data=data, x="rep", y="potential_vs_mean",
              series="when", horizontal=True, format="+0%", y_label="Potential vs peer mean (%)", band=[-band, band],
              subtitle="Reps whose books change: potential vs peer-group mean before and after (%)",
              so_what=f"Each After bar should land inside the ±{band}% band; the spread by group confirms it →",
              position={"sizeX": 6, "sizeY": 8})
    else:
        c.missing("Before/after: before_after.csv is not in the folder (no moves were proposed).")

    bal = g(s, "balance") or {}
    if bal.get("before"):
        rows = []
        for grp, b in bal["before"].items():
            a = (bal.get("after") or {}).get(grp, {})
            rows.append([grp, b.get("reps"), b.get("cv"), a.get("cv"), b.get("max_min"), a.get("max_min"),
                         b.get("verdict"), a.get("verdict", "")])
        cvrows = []
        for r in rows:
            cvrows += [[r[0], "Before", r[2]], [r[0], "After", r[3]]]
        data = c.write("balance_by_group.csv", ["peer_group", "when", "cv"], [r for r in cvrows if r[2] is not None])
        big = max(rows, key=lambda r: (r[2] or 0) - (r[3] or 0))
        cv_ok = g(s, "config", "cv_ok") or 0.25
        c.add(type="grouped_bar", id="balance-by-group",
              title=f"{big[0]} spread falls from {fmt.format_value(big[2], '0.00')} to {fmt.format_value(big[3], '0.00')} "
                    f"after the moves",
              data=data, x="peer_group", y="cv", series="when", format="0.00", y_label="Spread of potential (CV)",
              x_label="Peer group",
              subtitle=f"Spread (CV): the standard deviation of reps' potential ÷ the mean; under {cv_ok} reads as balanced",
              so_what="Approve the moves in the list below to get there ↓",
              position={"sizeX": 6, "sizeY": 8})
        need = [r[0] for r in rows if r[6] == "rebalance"]
        after_ok = [r[0] for r in rows if r[6] == "rebalance" and r[7] and r[7] != "rebalance"]
        mv = g(s, "moves") or {}
        take.append((f"{' and '.join(need)} need{'s' if len(need) == 1 else ''} rebalancing" if need else "No peer group needs rebalancing")
                    + f"; {mv.get('balance', 0)} balance moves and {mv.get('roll_up', 0)} parent roll-ups are proposed"
                    + (f", which bring {' and '.join(after_ok)} back to fine." if after_ok else "."))
    seg = c.table("segment_options.csv")
    if seg and seg["rows"]:
        rows = [[label(f"{r.get('scope')}: {r.get('dimension')}"), tables.to_num(r.get("metrics_separating")) or 0, r.get("staffable", "")]
                for r in seg["rows"]]
        n_sep = sum(1 for r in rows if r[1] >= 2)
    if seg and seg["rows"] and not any(r[1] for r in rows):
        # every bar would be zero: usually no deal history was given, so nothing could be tested
        c.missing("Segment separation: no cut separates any outcome metric; give the territory run your deal "
                  "history so win rate, deal size and cycle can be tested.")
    elif seg and seg["rows"]:
        data = c.write("segment_separation.csv", ["option", "metrics_separating", "staffable"], rows)
        c.add(type="hbar", id="segment-separation",
              title=(f"{n_sep} segment cut{'s' if n_sep != 1 else ''} separate{'s' if n_sep == 1 else ''} two or more outcome metrics"
                     if n_sep else "No segment cut separates two or more outcome metrics"),
              data=data, x="option", y="metrics_separating", format="0", limit=12,
              so_what=f"{label(g(s, 'segments', 'primary') or rows[0][0])} is the primary cut; "
                      f"{n_sep} option{'s' if n_sep != 1 else ''} separate{'s' if n_sep == 1 else ''} two or more metrics.",
              note="Metrics: win rate, deal size, cycle and retention, tested with a false-discovery control.",
              position={"sizeX": 6, "sizeY": 10})
        # win rate and churn per group with n and the 95% Wilson interval (the skill's *_by_group columns) come
        # before the test verdicts; staffable and the win-rate verdict stay in the file beyond the 7 shown
        want = [x for x in ("scope", "dimension", "metrics_separating", "win_rate_by_group", "retention_by_group",
                            "deal_size", "cycle", "staffable", "win_rate") if x in seg["columns"]]
        named = {"scope", "dimension"}
        detail = c.write("segment_detail.csv", want,
                         [[label(r.get(x)) if x in named and r.get(x) else r.get(x) for x in want] for r in seg["rows"]])
        c.add(type="table", id="segment-detail", title=f"{len(rows)} segment options in detail", data=detail,
              columns=table_cols({"columns": want}, want, labels={"win_rate_by_group": "Win rate by group (n, 95%)",
                                                                   "retention_by_group": "Churn by group (n, 95%)"}),
              position={"sizeX": 12, "sizeY": 10})
    else:
        c.missing("Segment explorer: segment_options.csv is not in the folder.")
    territories_win_rate(c)
    mv = c.table("moves.csv")
    if mv:
        facts["moves_n"] = len(mv["rows"])
        c.add(type="table", id="moves", title=f"{len(mv['rows'])} proposed moves to approve", data="data/moves.csv",
              columns=table_cols(mv, ("account_name", "type", "from_rep", "to_rep", "potential", "open_pipeline", "reason"),
                                 ("potential", "open_pipeline"), {"account_name": "Account"}, c.cfmt, c.cur_label),
              position={"sizeX": 12, "sizeY": 8},
              so_what="Each row is a proposal: the sales manager approves it, then CRM ops changes the owner and "
                      "sends the handover note.")
    while len(take) < 3:
        roe = g(s, "rules_of_engagement") or {}
        take.append(f"{roe.get('split_companies', 0)} companies are split across reps and "
                    f"{roe.get('unowned_companies', 0)} have no owner." if len(take) == 2 else
                    f"{g(s, 'data', 'accounts') or 0} accounts were balanced on {s.get('balance_on', 'potential')}.")
    f = facts
    c.section("where", "Where we are",
              (f"{f['out']} of {f['n']} reps hold a book more than ±{f['band']}% away from their peer group's mean."
               if f.get("n") else "0 reps could be scored."), ["potential-vs-peer"], highlight=f.get("out_reps") or None)
    mvs = g(s, "moves") or {}
    c.section("fix", "What the moves fix",
              (f"{mvs.get('balance', 0)} balance moves and {mvs.get('roll_up', 0)} parent roll-ups leave "
               f"{f.get('after_out', 0)} reps outside the band." if f.get("moved") is not None
               else f"{mvs.get('balance', 0)} balance moves are proposed."), ["before-after", "balance-by-group"])
    c.section("act", "What to do", f"Approve or reject {f.get('moves_n', 0)} moves, one row each.", ["moves"])
    return c.spec("territories", "Territory balance", take[:3], [{"column": "peer_group", "label": "Peer group"}],
                  question="Is every rep's book fair against their peers, and which moves fix the ones that aren't?")


def capacity_detail(cap):
    """The capacity tile's line under the figure. Quotas well under the target (capacity.quota_shortfall): the
    gap is mostly quota nobody carries, so the tile says so instead of a hire count. A hire count above the
    skill's team multiple (hires[].exceeds_team_multiple) is not a plan and is never the headline. Older runs
    without these fields read as before: the first option's hire count."""
    if cap.get("quota_shortfall"):
        return ((f"Quotas cover only {cap['quota_to_target']:g}x of target" if cap.get("quota_to_target") is not None
                 else "Quotas fall short of the target") + ": set quotas before hiring")
    if cap.get("status") != "gap":
        return None
    hires = [h for h in cap.get("hires") or [] if h.get("hires_needed") is not None]
    if not hires:
        return None
    ok = [h for h in hires if not h.get("exceeds_team_multiple")]
    if ok and ok[0].get("shows_gap_only"):
        return (f"Closing it by hiring alone implies {ok[0]['hires_needed']} hires for a team of {cap.get('reps_active')}: "
                "check the target, quotas and ramp first")
    if ok:
        return f"{ok[0]['hires_needed']} hire(s) close the gap"
    most = cap.get("max_plausible_hires")
    return ("Closing the gap needs " + (f"more than {most} hires" if most is not None else "more hires than the team "
            "can absorb") + ", not a plan")


def house_note(house, house_out):
    """The gap chart's note on likely house or catch-all owners: left out (the skill's default) or balanced."""
    if not house:
        return None
    names = ", ".join(sorted(house))
    one = len(house) == 1
    if house_out:
        return (f"{names} {'is' if one else 'are'} left out: likely house or catch-all owner{'' if one else 's'} "
                "(no quota, no segment, the largest book), not balanced and not targeted by the moves; the "
                f"scorecard file marks {'it' if one else 'them'} in house_account.")
    return (f"{names} {'is a' if one else 'are'} likely house or catch-all owner{'' if one else 's'}, balanced like "
            "any rep, as the territory run's settings asked; confirm who owns "
            f"{'that book' if one else 'those books'}.")


def territories_win_rate(c):
    """Win rate by group on the primary segment cut, each with its n and 95% Wilson interval, from the summary's
    segments.options[].outcomes.win_rate (by_group, n, interval_95)."""
    prim = g(c.s, "segments", "primary")
    opt = next((o for o in g(c.s, "segments", "options") or [] if o.get("dimension") == prim
                and o.get("scope") == "all accounts"), None)
    wr = g(opt, "outcomes", "win_rate") or {}
    by, ns, iv = wr.get("by_group") or {}, wr.get("n") or {}, wr.get("interval_95") or {}
    rows = [[k, round(v * 100, 1), round(iv[k][0] * 100, 1), round(iv[k][1] * 100, 1), ns[k]]
            for k, v in by.items() if v is not None and ns.get(k) and isinstance(iv.get(k), list) and len(iv[k]) == 2]
    if not rows:
        return
    data = c.write("segment_win_rate.csv", ["group", "win_rate_pct", "low_pct", "high_pct", "n"], rows)
    top = max([r for r in rows if r[4] >= SMALL_SAMPLE] or rows, key=lambda r: r[1])
    c.add(type="hbar", id="segment-win-rate",
          title=f"{top[0]} wins {fmt.format_value(top[1], '0%')} of deals on the {label(prim).lower()} cut "
                f"(95% interval {fmt.format_value(top[2], '0')}–{fmt.format_value(top[3], '0%')}, n={top[4]})",
          data=data, x="group", y="win_rate_pct", low="low_pct", high="high_pct", n="n", format="0.0%",
          y_label="Win rate (%)", subtitle=f"Deals won by {label(prim).lower()} group; the whisker is the 95% interval",
          so_what=f"The verdict on win rate for this cut: {wr.get('verdict') or 'not stated'} (permutation "
                  "test with a false-discovery control, not the intervals).",
          position={"sizeX": 6, "sizeY": 7})


# ---------------------------------------------------------------- icp-scoring
TIER_ORDER = ("Tier 1", "Tier 2", "Tier 3", "Enrich first", "Check record")


VERDICT_VALUE = {"passed": 2, "inconclusive": 1, "not passed": 0}


def backtest_verdict(s):
    """The back-test verdict as the ICP skill states it: passed, inconclusive or not passed. Older models carry
    only backtest.passed; None when there was no back-test."""
    v = str(g(s, "backtest", "verdict") or "").strip().lower()
    if v in VERDICT_VALUE:
        return v
    passed = g(s, "backtest", "passed")
    return None if passed is None else ("passed" if passed else "not passed")


def icp(c):
    s = c.s
    take, facts = [], {}
    tiers = g(s, "prospect_tiers") or {}
    cfg = g(s, "config") or {}
    total_p = sum(tiers.values()) if tiers else 0
    rng = cfg.get("tier_share_range") or [0.15, 0.35]
    c.kpi("tier12", "Tier 1-2 share", (tiers.get("Tier 1", 0) + tiers.get("Tier 2", 0)) / total_p * 100 if total_p else None,
          None, "[pack default] the usual range", "0.0%", explains="where",
          target_range=[round(rng[0] * 100, 1), round(rng[1] * 100, 1)], period=f"{total_p} prospects" if total_p else None,
          missing="no scored prospects")
    c.kpi("enrich", "Prospects needing enrichment", tiers.get("Enrich first") if tiers else None, fmt_="0,0",
          explains="gap", delta_good="down", period=f"of {total_p} prospects" if total_p else None,
          missing="no scored prospects")
    verdict = backtest_verdict(s)
    facts["verdict"] = verdict
    c.kpi("backtest", "Back-test on own customers", None if verdict is None else VERDICT_VALUE[verdict], 2,
          "[pack default] retention rises and fit failures fall with tier", "0", explains="why",
          value_labels={"2": "Passed", "1": "Inconclusive", "0": "Not passed"}, target_label="Required",
          missing="too few customers or losses for a back-test")
    cap = g(s, "backtest", "best_captured_tier12")
    flag = g(cfg, "backtest", "capture_flag")
    c.kpi("best12", "Best customers in Tier 1-2", None if cap is None else cap * 100,
          None if flag is None else flag * 100, f"[pack default] at least {fmt.format_value((flag or 0) * 100, '0%')}" if flag is not None else None,
          "0%", explains="why", target_label="Floor", period="back-test",
          missing="too few customers or losses for a back-test")
    if tiers:
        order = [t for t in TIER_ORDER if t in tiers] + [t for t in tiers if t not in TIER_ORDER]
        data = c.write("prospect_tiers.csv", ["tier", "prospects"], [[t, tiers[t]] for t in order])
        total = sum(tiers.values())
        facts.update(t1=tiers.get("Tier 1", 0), t2=tiers.get("Tier 2", 0), total=total, enrich=tiers.get("Enrich first", 0),
                     rng=rng)
        c.add(type="column", id="prospect-tiers", title=f"{tiers.get('Tier 1', 0)} of {total} prospects are Tier 1",
              data=data, x="tier", y="prospects", format="0,0", sort="none", highlight=["Tier 1", "Tier 2"],
              y_label="Prospects", subtitle="Scored prospects by tier; Enrich first and Check record can't be tiered yet",
              so_what=f"Tier 1 and 2 are the outbound list; the {tiers.get('Enrich first', 0)} in Enrich first need data "
                      "before they count →",
              position={"sizeX": 6, "sizeY": 7})
        take.append(f"{tiers.get('Tier 1', 0)} of {total} prospects score Tier 1 and {tiers.get('Tier 2', 0)} Tier 2; "
                    f"{tiers.get('Enrich first', 0)} need enrichment before they can be tiered.")
    else:
        c.missing("Tiers: no scored prospects.")
    attrs = g(s, "all_candidates") or g(s, "attributes") or []
    if attrs:
        used = {a["attr"] for a in g(s, "attributes") or []}
        labels = {a["attr"]: a.get("label") or a["attr"] for a in g(s, "attributes") or []}
        names = {k: label(v) for k, v in labels.items()}
        rows = [[label(a["attr"], names), a["attr"], a["iv"], a.get("coverage"), "in model" if a["attr"] in used else "candidate"]
                for a in attrs if a.get("iv") is not None]
        data = c.write("attribute_iv.csv", ["attribute", "attr", "iv", "coverage", "status"], rows)
        top = max(rows, key=lambda r: r[2])
        top = [top[1], top[2]]
        tname = labels.get(top[0], top[0])[:1].upper() + labels.get(top[0], top[0])[1:]
        facts.update(top_attr=tname, top_iv=top[1], used=len(used))
        c.add(type="hbar", id="attribute-iv",
              title=f"{tname} separates best customers from fit losses most (IV {fmt.format_value(top[1], '0.00')})",
              data=data, x="attribute", y="iv", format="0.00", limit=12,
              y_label="Information value", x_label="Attribute",
              highlight=sorted(label(a, names) for a in used) or None,
              subtitle="Information value (IV): how far an attribute's values split best customers from losses; "
                       "above 0.1 is useful. Highlighted bars are the model's attributes",
              so_what=f"The model scores on these {len(used)}; whether that ranking holds on your own customers is next →",
              note="Information value above 0.1 is kept; above 0.5 is unusually strong and worth a check for leakage.",
              position={"sizeX": 6, "sizeY": 8})
        name = labels.get(top[0], top[0])
        take.append(f"{name[:1].upper() + name[1:]} is the strongest separator of best customers from fit losses "
                    f"(information value {fmt.format_value(top[1], '0.00')}).")
    else:
        c.missing("Attribute information value: the model has no attributes.")

    sp = c.table("scored_prospects.csv")
    if sp:
        eng_col = tables.find_column(sp["columns"], "engagement")
        eng = [tables.to_num(r.get(eng_col)) for r in sp["rows"]] if eng_col else []
        if eng and sum(v is not None for v in eng) >= 5:
            c.add(type="scatter", id="fit-engagement", title=f"Fit against engagement, {len(sp['rows'])} prospects",
                  data="data/scored_prospects.csv", x="fit_score",
                  y="engagement", series="tier", label="company", x_format="0", format="0", x_label="Fit score",
                  y_label="Engagement", so_what="Top right is work now; high fit with low engagement is outbound.",
                  position={"sizeX": 6, "sizeY": 9})
        else:
            c.missing("Fit vs engagement: the engagement column in scored_prospects.csv is empty or missing, "
                      "so prospects can only be ranked on fit.")
        t1c, t2c = g(s, "suggested_cutoffs", "tier1"), g(s, "suggested_cutoffs", "tier2")
        c.add(type="histogram", id="fit-distribution",
              title=f"The suggested Tier 1 cutoff is a fit score of {fmt.format_value(t1c or 0, '0.0')}",
              data="data/scored_prospects.csv", value="fit_score",
              bins=10, format="0[.]0", x_label="Fit score", subtitle="Prospects by fit score (0-100)",
              markers=[m for m in ({"value": t2c, "label": "Tier 2 from"}, {"value": t1c, "label": "Tier 1 from"})
                       if isinstance(m["value"], (int, float))],
              so_what=f"Tier 2 starts at {fmt.format_value(t2c or 0, '0.0')}: moving either cutoff moves prospects "
                      "between the first two bars of the chart beside it.",
              position={"sizeX": 6, "sizeY": 7})
        n1 = sum(1 for r in sp["rows"] if r.get("tier") == "Tier 1")
        facts["call"] = n1
        c.add(type="table", id="prospects", title=f"Call the {n1} Tier 1 prospects first, highest fit at the top",
              data="data/scored_prospects.csv",
              columns=table_cols(sp, ("company", "fit_score", "tier", "value_band", "suggested_routing", "missing_data",
                                      "prospect_id"), labels={"prospect_id": "Prospect"}),
              limit=ACTION_ROWS, position={"sizeX": 12, "sizeY": 9},
              so_what="Route each one as the routing column says; filter by tier for the next batch."
                      if verdict in (None, "passed") else
                      "Work these by hand as a test: the back-test hasn't passed, so don't route on the tiers yet.")
    else:
        c.missing("Prospect list: scored_prospects.csv is not in the folder.")
    enr = g(s, "enrichment") or []
    if enr:
        rows = [[label(e["attribute"]), round(e["prospect_coverage"] * 100, 1), e.get("priority"), e.get("where_to_get_it", "")] for e in enr]
        data = c.write("enrichment_gap.csv", ["attribute", "prospect_coverage_pct", "priority", "where_to_get_it"], rows)
        # the skill ranks enrichment by its own priority (expected score movement), not by lowest coverage
        best = max(rows, key=lambda r: tables.to_num(r[2]) or 0)
        tied = [r[0] for r in rows if (tables.to_num(r[2]) or 0) == (tables.to_num(best[2]) or 0)]
        # a priority of 0 everywhere means no scored attribute is missing on any prospect: nothing to fill
        gap = (tables.to_num(best[2]) or 0) > 0
        if gap:
            facts.update(enr_top=" and ".join(tied), enr_cov=best[1])
        else:
            tied = []
        full = all(r[1] >= 100 for r in rows)
        nothing = "Every prospect has each scored attribute filled" if full else "No missing attribute would move the scores"
        c.add(type="hbar", id="enrichment-gap",
              title=f"{' and '.join(tied)} {'is' if len(tied) == 1 else 'are'} known for only {fmt.format_value(best[1], '0%')} of prospects: fill "
                    f"{'it' if len(tied) == 1 else 'them'} first" if gap else f"{nothing}: no enrichment needed",
              subtitle="Share of prospects with each attribute filled" + ("; highlighted: the one to fill first" if gap else ""),
              data=data, x="attribute",
              y="prospect_coverage_pct", format="0%", sort="asc", y_label="Prospects with it filled (%)", highlight=tied,
              so_what=f"{' and '.join(tied)} {'is' if len(tied) == 1 else 'are'} the top enrichment priority "
                      f"(filled for {fmt.format_value(best[1], '0%')} of prospects); filling it moves the most scores." if gap else
                      "Nothing to fill before scoring; check again when new prospects are added.",
              position={"sizeX": 12, "sizeY": 6})
    else:
        c.missing("Enrichment gap: the model reported no enrichment priorities.")
    icp_expansion(c, sp)
    icp_lost_reasons(c)
    bt = g(s, "backtest", "tiers") or []
    if bt:
        rows = [[t["tier"], t.get("records"), t.get("win_rate"), t.get("retention"), t.get("fit_failure_rate"),
                 t.get("median_cycle_days_won")] for t in bt]
        data = c.write("backtest.csv", ["tier", "records", "win_rate", "retention", "fit_failure_rate", "median_cycle_days_won"],
                       [[r[0], r[1]] + [None if v is None else round(v * 100, 1) for v in r[2:5]] + [r[5]] for r in rows])
        cis = {t["tier"]: (t.get("retention_ci") or [None, None], t.get("customers")) for t in bt}
        p1 = lambda v: None if v is None else round(v * 100, 1)
        rt_rows = [[r[0], p1(r[3]), p1(cis[r[0]][0][0]), p1(cis[r[0]][0][1]), cis[r[0]][1]] for r in rows if r[3] is not None]
        has_ci = any(r[2] is not None for r in rt_rows) and all(r[4] for r in rt_rows)
        rdata = c.write("retention_by_tier.csv", ["tier", "retention_pct", "low_pct", "high_pct", "customers"], rt_rows)
        t1 = next((t for t in bt if t["tier"] == "Tier 1"), None)
        t3 = next((t for t in bt if t["tier"] == "Tier 3"), None)
        if t1 and t3 and t1.get("retention") is not None and t3.get("retention") is not None:
            facts.update(ret1=t1["retention"], ret3=t3["retention"])
        c.add(type="column", id="retention-by-tier",
              title=(f"Tier 1 customers kept {pct(t1['retention'])} against {pct(t3['retention'])} in Tier 3"
                     if facts.get("ret1") is not None else f"Retention by tier, {len(rt_rows)} tiers"),
              data=rdata, x="tier", y="retention_pct", format="0%", sort="none", highlight=["Tier 1"],
              **({"low": "low_pct", "high": "high_pct", "n": "customers"} if has_ci else {}),
              y_label="Customers retained (%)", subtitle="Back-test on your own customers: share still a customer, by the tier the model gives them",
              so_what=("The model ranks your real customers the right way round, so its tiers can be trusted for prospects."
                       if facts.get("verdict") == "passed" else
                       "The back-test is inconclusive: Tier 1 keeps its customers better, but fit failures can't be tested "
                       "(see the ICP report), so don't route on the tiers yet."
                       if facts.get("verdict") == "inconclusive" and g(s, "backtest", "retention_rises_with_tier") else
                       "The back-test is inconclusive: retention points the right way but the gap is within what the "
                       "intervals can't resolve, so don't route on the tiers yet." if facts.get("verdict") == "inconclusive"
                       else "The back-test did not pass: there are too few customers or churns to test retention by tier, so "
                       "don't route on the tiers yet." if "retention_rises_with_tier" in (s.get("backtest") or {})
                       and g(s, "backtest", "retention_rises_with_tier") is None
                       else "The back-test did not pass: the tiers don't yet rank your own customers the right way round."),
              position={"sizeX": 6, "sizeY": 8})
        c.add(type="table", id="backtest", title=f"Back-test on {sum(r[1] or 0 for r in rows)} customers and losses", data=data,
              columns=["tier", "records", {"field": "win_rate", "label": "Win rate", "format": "0.0%"},
                       {"field": "retention", "label": "Retention", "format": "0.0%"},
                       {"field": "fit_failure_rate", "label": "Fit failures", "format": "0.0%"},
                       {"field": "median_cycle_days_won", "label": "Median cycle (days)", "format": "0,0"}],
              position={"sizeX": 6, "sizeY": 6},
              so_what="Retention should rise and fit failures fall from Tier 3 to Tier 1; if not, the model isn't ready.")
        t1 = next((t for t in bt if t["tier"] == "Tier 1"), None)
        t3 = next((t for t in bt if t["tier"] == "Tier 3"), None)
        if t1 and t3 and t1.get("retention") is not None and t3.get("retention") is not None:
            take.append(f"In the back-test, Tier 1 customers retained at {pct(t1['retention'])} against {pct(t3['retention'])} for Tier 3.")
    else:
        c.missing("Back-test: the model has no back-test (too few customers or losses).")
    while len(take) < 3:
        take.append(f"The model uses {len(g(s, 'attributes') or [])} attributes, labelled from {g(s, 'labelling', 'best') or 0} best customers.")
    f = facts
    if f.get("total"):
        share = (f["t1"] + f["t2"]) / f["total"]
        inside = f["rng"][0] <= share <= f["rng"][1]
        where = (f"{f['t1'] + f['t2']} of {f['total']} prospects ({pct(share)}) land in Tier 1 or 2, "
                 + ("inside" if inside else "outside") + f" the {pct(f['rng'][0])}-{pct(f['rng'][1])} a usable list needs.")
    else:
        where = "0 prospects were scored."
    c.section("where", "Where we are", where, ["prospect-tiers", "fit-distribution"], highlight=["Tier 1"])
    c.section("why", "Why the tiers can be trusted" if f.get("verdict") == "passed" else "Can the tiers be trusted?",
              (f"{f['top_attr']} is the strongest of {f.get('used', 0)} attributes, and Tier 1 customers kept "
               f"{pct(f['ret1'])} against {pct(f['ret3'])} in Tier 3." if f.get("ret1") is not None and f.get("top_attr")
               else f"{f.get('used', 0)} attributes drive the score."), ["attribute-iv", "retention-by-tier"],
              highlight=["Tier 1"])
    c.section("gap", "What's missing",
              (f"{f.get('enrich', 0)} prospects wait on data; {f['enr_top']} is known for {fmt.format_value(f['enr_cov'], '0%')} "
               "of the list." if f.get("enr_top") else f"{f.get('enrich', 0)} prospects wait on data."), ["enrichment-gap"])
    c.section("act", "What to do", f"Work the {f.get('call', 0)} Tier 1 prospects this week." if f.get("verdict") in ("passed", None)
              else f"The back-test is {f['verdict']}: check the {f.get('call', 0)} Tier 1 prospects by hand before routing them.",
              ["prospects"])
    icp_measures(c)
    return c.spec("icp", "Ideal customer profile and prospect tiers", take[:3], [{"column": "tier", "label": "Tier"}],
                  question="Which prospects look like your best customers, and what data is stopping the rest?")


def icp_expansion(c, sp):
    """Existing customers among the prospects (expansion_list.csv: for account owners, not outbound), and the
    expected-value order (expected_arr, expected_rank in scored_prospects.csv) when the run had potential_arr."""
    ex = c.table("expansion_list.csv")
    if ex and ex["rows"]:
        n = len(ex["rows"])
        c.add(type="table", id="expansion",
              title=f"{n} prospect{'s are' if n != 1 else ' is'} already {'customers' if n != 1 else 'a customer'}: "
                    "hand them to account owners",
              data="data/expansion_list.csv",
              columns=table_cols(ex, ("company", "matched_customer", "matched_on", "customer_status", "customer_arr",
                                      "fit_score", "headroom"), ("customer_arr", "headroom"),
                                 {"matched_customer": "Customer", "customer_arr": "Customer ARR"}),
              so_what="Existing customer: expansion. These are left out of the tiers and the outbound list.",
              position={"sizeX": 12, "sizeY": 7})
    if not sp or tables.find_column(sp["columns"], "expected_rank") is None:
        return
    ranked = [r for r in sp["rows"] if tables.to_num(r.get("expected_rank")) is not None]
    if not ranked:
        return
    ranked.sort(key=lambda r: tables.to_num(r["expected_rank"]))
    cols = [x for x in ("expected_rank", "company", "tier", "expected_arr", "headroom", "win_chance", "win_chance_n",
                        "fit_score") if x in sp["columns"]]
    data = c.write("expected_value_order.csv", cols, [[r.get(x) for x in cols] for r in ranked[:ACTION_ROWS * 2]])
    top = ranked[0]
    c.add(type="table", id="expected-value",
          title=f"By expected value, {top.get('company') or top.get('prospect_id')} comes first: "
                f"{money(tables.to_num(top.get('expected_arr')))} expected ARR",
          data=data, limit=ACTION_ROWS,
          columns=table_cols({"columns": cols}, ["expected_rank", "company", "tier", "expected_arr", "headroom",
                                                 "win_chance", "fit_score"], ("expected_arr", "headroom"),
                             {"expected_rank": "Order", "expected_arr": "Expected ARR", "win_chance": "Win chance"}),
          so_what="Expected ARR is headroom × win chance. Where this order and the fit order disagree, ask why "
                  "before routing: big headroom at a warm stage, or a strong fit with little headroom.",
          position={"sizeX": 12, "sizeY": 8})


def icp_lost_reasons(c):
    """Lost reasons that set a segment apart (lost_reasons.csv): the reason's share in the segment against
    everywhere else, both as "N of M"."""
    lr = c.table("lost_reasons.csv")
    rows = [r for r in (lr or {}).get("rows", []) if (tables.to_num(r.get("difference_points")) or 0) > 0]
    if not rows:
        return
    rows.sort(key=lambda r: -tables.to_num(r["difference_points"]))
    rows = rows[:10]
    data = c.write("lost_reason_gaps.csv", ["gap", "difference_points", "in_segment", "elsewhere"],
                   [[f"{label(r.get('dimension'))} {r.get('segment')}: {r.get('reason')}",
                     tables.to_num(r["difference_points"]), r.get("in_segment"), r.get("elsewhere")] for r in rows])
    t = rows[0]
    c.add(type="hbar", id="lost-reasons",
          title=f"{t.get('reason')} explains {t.get('in_segment')} lost deals in {t.get('segment')}, against {t.get('elsewhere')} elsewhere",
          data=data, x="gap", y="difference_points", format="+0.0", sort="none", limit=10,
          y_label="Share of losses vs elsewhere (points)",
          subtitle="Lost deals: a reason's share in one segment minus its share everywhere else (percentage points)",
          so_what="Small segments are leads to check with the team, not findings; each label's file row has the counts.",
          position={"sizeX": 12, "sizeY": 8})


# ---------------------------------------------------------------- data-audit
DESIGN_CHECKS = {"stage_design", "unused_field", "field_ownership"}  # the audit skill gives these no record dimension

def pass_pct(part, whole, score=None):
    """Percent passing to one decimal, from the counts when they are there (the summary's score is already
    rounded to 3 decimals), and never 100.0 while a record fails or 0.0 while one passes."""
    if part is None or not whole:
        return None if score is None else round(score * 100, 1)
    v = float(Decimal(100 * part / whole).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))   # as the page's 0.0% would
    if part < whole and v >= 100:
        return 99.9
    if part > 0 and v <= 0:
        return 0.1
    return v


def data_audit(c):
    s = c.s
    take, facts = [], {}
    sc = g(s, "scores") or {}
    dims = sc.get("dimensions") or {}
    cfg = g(s, "config") or {}
    ov_k, pw_k = sc.get("overall") or {}, sc.get("pipeline_weighted") or {}
    c.kpi("overall", "Overall score", None if ov_k.get("score") is None
          else pass_pct(ov_k.get("clean"), ov_k.get("records"), ov_k["score"]), fmt_="0.0%",
          explains="where", period="share of records passing every check",
          detail=f"{ov_k.get('clean')} of {ov_k.get('records')} records clean" if ov_k.get("clean") is not None else None,
          missing="the audit produced no scores")
    c.kpi("pipeline_weighted", "Pipeline-weighted score", None if pw_k.get("score") is None else pw_k["score"] * 100,
          fmt_="0.0%", explains="risk", period="share of open pipeline value on clean deals",
          missing="no open pipeline amounts to weight by")
    mg_k = g(s, "merge_groups")
    c.kpi("duplicates", "Duplicate groups", sum(mg_k.values()) if isinstance(mg_k, dict) else None, 0,
          "[pack default] no duplicates", "0,0", explains="risk", delta_good="down",
          missing="the audit reported no merge groups")
    ic_k = g(s, "issue_counts")
    c.kpi("past_close", "Deals past close date", ic_k.get("past_close_date", 0) if isinstance(ic_k, dict) else None, 0,
          "[pack default] no open deal past its close date", "0,0", explains="risk", delta_good="down",
          missing="the audit reported no issue counts")
    lr = g(s, "loss_reasons") or {}
    ls = cfg.get("loss_reason_share")
    c.kpi("loss_reason", "Lost without a reason", None if lr.get("share") is None else lr["share"] * 100,
          None if ls is None else ls * 100, f"[pack default] at most {fmt.format_value((ls or 0) * 100, '0%')}"
          if ls is not None else None, "0.0%", explains="where", target_label="Ceiling", delta_good="down",
          period=f"{lr.get('lost')} lost deals" if lr.get("lost") else None, missing="no closed-lost deals")
    if dims:
        rows = [[label(d), pass_pct(None if v.get("failing") is None else v.get("records", 0) - v["failing"],
                                    v.get("records"), v["score"]), v.get("records"), v.get("failing")]
                for d, v in dims.items() if v.get("score") is not None]
        data = c.write("dimension_scores.csv", ["dimension", "score_pct", "records", "failing"], rows)
        low = min(r[1] for r in rows)
        weak = [r for r in rows if r[1] == low]
        names = " and ".join(r[0] for r in weak)
        us = sc.get("usage") or {}
        usage_txt = (f" Field usage, scored on {us.get('records')} fields rather than records, is "
                     f"{pct(us['score'], '0.0%')}." if us.get("score") is not None else "")
        c.add(type="hbar", id="dimension-scores",
              title=f"{names} {'is' if len(weak) == 1 else 'are'} weakest: {fmt.format_value(low, '0.0%')} of records pass",
              data=data, x="dimension", y="score_pct", highlight=[r[0] for r in weak],
              format="0.0%", sort="asc", y_label="Records passing (%)",
              subtitle="Share of records passing every check in each data-quality dimension",
              so_what=f"{names} {'is' if len(weak) == 1 else 'are'} the weakest record-level dimension at "
                      f"{fmt.format_value(low, '0.0%')}.{usage_txt} The issues behind it are next →",
              note=("Usage is not drawn: it is scored per field, not per record." if usage_txt else None),
              position={"sizeX": 6, "sizeY": 7})
        take.append(f"{names} {'is' if len(weak) == 1 else 'are'} the weakest record-level dimension: {weak[0][3]} of "
                    f"{weak[0][2]} records fail it ({fmt.format_value(low, '0.0%')} pass).")
        for d in ("accuracy", "usage"):
            if d not in dims and sc.get(d) is None:
                c.missing(f"{d.capitalize()}: no reference data to score it against.")
    else:
        c.missing("Dimension scorecard: the audit produced no scores.")
    ov = sc.get("overall")
    if ov:
        pw = sc.get("pipeline_weighted") or {}
        facts.update(clean=ov.get("clean"), records=ov.get("records"), score=ov.get("score"), pw=pw.get("score"))
        take.insert(0, f"{ov.get('clean')} of {ov.get('records')} records ({pct(pass_pct(ov.get('clean'), ov.get('records'), ov['score']) / 100, '0.0%')}) pass every check"
                    + (f"; by open pipeline value it is {pct(pw['score'], '0.0%')}." if pw.get("score") is not None else "."))
    ic = g(s, "issue_counts") or {}
    if ic:
        # stage_design, unused_field and field_ownership count fields or stages, not records: kept off this chart
        design = {k: v for k, v in ic.items() if k in DESIGN_CHECKS}
        ic = {k: v for k, v in ic.items() if k not in DESIGN_CHECKS}
        data = c.write("issue_counts.csv", ["issue", "check", "records"],
                       [[label(k), k, v] for k, v in sorted(ic.items(), key=lambda kv: -kv[1])])
        top = max(ic, key=ic.get)
        facts.update(top_issue=label(top), top_n=ic[top], checks=len(ic))
        c.add(type="hbar", id="top-issues", title=f"{label(top)} affects {ic[top]} records, the most of {len(ic)} checks",
              data=data, x="issue", y="records", format="0,0", limit=12, highlight=[label(top)], y_label="Records",
              subtitle="Records failing each check",
              note=("Left out, because they count fields or stages rather than records: "
                    + ", ".join(f"{label(k).lower()} ({v})" for k, v in design.items()) + ".") if design else None,
              so_what="Most issues are quick fixes; what matters is which ones touch open pipeline ↓",
              position={"sizeX": 6, "sizeY": 8})
    else:
        c.missing("Top issues: no issues were found or reported.")
    fp = c.table("fix_plan.csv")
    if fp and fp["rows"]:
        r1 = fp["rows"][0]
        data = c.write("fix_plan_chart.csv", ["issue", "check", "rank", "open_amount"],
                       [[label(r.get("check", "")), r.get("check", ""), r.get("rank"), tables.to_num(r.get("open_amount")) or 0]
                        for r in fp["rows"]])
        facts.update(first=label(r1.get("check", "")), first_amt=tables.to_num(r1.get("open_amount")),
                     first_n=r1.get("records"))
        c.add(type="hbar", id="fix-plan",
              title=f"{label(r1.get('check', ''))} touches {money(tables.to_num(r1.get('open_amount')))} of open pipeline",
              data=data, x="issue", y="open_amount", format="$0.0a", limit=10, sort="none",
              highlight=[label(r1.get("check", ""))], y_label="Open pipeline touched ($)",
              subtitle="Open pipeline on records with each issue, in the audit's fix order",
              so_what="The forecast still counts these deals: fix the top bar this week.", position={"sizeX": 6, "sizeY": 8})
        cols = [x for x in ("rank", "fix", "records", "open_amount", "effort", "owner") if x in fp["columns"]]
        c.add(type="table", id="fix-list", title=f"Fix these {min(ACTION_ROWS, len(fp['rows']))} issues in order",
              data="data/fix_plan.csv", limit=ACTION_ROWS,
              columns=table_cols(fp, cols, ("open_amount",), {"open_amount": "Open pipeline", "rank": "Order"}),
              so_what="Each row names an owner and the effort (S, M, L); the success measure is in the audit's fix plan.",
              position={"sizeX": 12, "sizeY": 8})
        fix = r1.get("fix", "").rstrip(".")
        take.append(f"Fix first: {fix[:1].lower() + fix[1:]} ({r1.get('records')} records, "
                    f"{money(tables.to_num(r1.get('open_amount')))} of open pipeline).")
    mg = g(s, "merge_groups") or {}
    mp = c.table("merge_proposals.csv")
    if mg or mp:
        if mg:
            data = c.write("duplicate_groups.csv", ["object", "groups"], [[label(k), v] for k, v in mg.items()])
            big = max(mg, key=mg.get)
            facts["dups"] = sum(mg.values())
            c.add(type="column", id="duplicate-groups", title=f"{sum(mg.values())} duplicate groups, {mg[big]} of them {label(big).lower()}s",
                  data=data, x="object", y="groups", format="0,0", highlight=[label(big)], y_label="Duplicate groups",
                  subtitle="Groups of records that look like the same company, person or deal",
                  so_what="Every merge is a proposal with a rollback file: review them in More detail.",
                  position={"sizeX": 6, "sizeY": 8})
        if mp:
            mcols = [x for x in ("object", "verdict", "survivor_name", "merge_ids", "open_pipeline", "reason") if x in mp["columns"]]
            mdata = c.write("merge_view.csv", mcols, [[label(r.get(x)) if x in ("object", "verdict") and r.get(x) else r.get(x)
                                                        for x in mcols] for r in mp["rows"]])
            c.add(type="table", id="merges", title=f"{len(mp['rows'])} duplicate merge proposals", data=mdata,
                  columns=table_cols({"columns": mcols}, mcols, ("open_pipeline",), {"survivor_name": "Keep", "merge_ids": "Merge in"}),
                  position={"sizeX": 12, "sizeY": 7})
    else:
        c.missing("Duplicates: no merge groups were reported.")
    iss = c.table("issues.csv")
    if iss:
        icols = [x for x in ("record_id", "check", "dimension", "severity", "amount_at_risk", "owner", "detail",
                             "fingerprint") if x in iss["columns"]]
        idata = c.write("issues_view.csv", icols, [[label(r.get(x)) if x in ("check", "dimension", "severity") and r.get(x) else r.get(x)
                                                    for x in icols] for r in iss["rows"]])
        # the fingerprint is what a decisions file cites, so it is shown; dimension stays in the file for the filter
        shown = [x for x in icols if x != "dimension"] if "fingerprint" in icols else icols
        c.add(type="table", id="issues", title=f"Every issue found, {len(iss['rows'])} rows", data=idata,
              columns=table_cols({"columns": icols}, shown, ("amount_at_risk",), {"record_id": "Record"}),
              position={"sizeX": 12, "sizeY": 12}, so_what="Filter by dimension or owner to hand out the work.")
    rv = c.table("reviewed_earlier.csv")
    if rv and rv["rows"]:
        fps = {r.get("fingerprint") for r in rv["rows"]}
        n_f, n_r = len(fps), len(rv["rows"])
        rcols = [x for x in ("fingerprint", "check", "record_id", "verdict", "reason", "date") if x in rv["columns"]]
        rdata = c.write("reviewed_view.csv", rcols, [[label(r.get(x)) if x in ("check", "verdict") and r.get(x) else r.get(x)
                                                     for x in rcols] for r in rv["rows"]])
        c.add(type="table", id="reviewed-earlier",
              title=f"{n_f} finding{'s' if n_f != 1 else ''} ({n_r} record{'s' if n_r != 1 else ''}) reviewed earlier "
                    "and left out of the scores",
              data=rdata, columns=table_cols({"columns": rcols}, rcols, labels={"record_id": "Record"}),
              so_what="Settled in the decisions file (keep apart or accepted exception); a finding whose records change "
                      "gets a new fingerprint and shows again.",
              position={"sizeX": 12, "sizeY": 7})
    for k, v in (g(s, "not_assessed") or {}).items():
        c.missing(f"{k}: {v}")
    while len(take) < 3:
        lr = g(s, "loss_reasons") or {}
        take.append(f"{lr.get('without_reason', 0)} of {lr.get('lost', 0)} lost deals have no real loss reason."
                    if lr else f"{sum(ic.values())} issues were found across {len(ic)} checks.")
    f = facts
    # where and why share one section: two one-chart sections would leave half of each row empty
    where = ((f"{pct(f['score'], '0.0%')} of records are clean"
              + ((", but only " if f['pw'] < f['score'] else " and ") + f"{pct(f['pw'], '0.0%')} of open pipeline value sits on clean deals"
                 if f.get("pw") is not None and f.get("score") is not None
                 else "")) if f.get("records") else "0 records were scored")
    why = (f"; {f['top_issue'][:1].lower() + f['top_issue'][1:]} is the commonest problem ({f['top_n']} records)."
           if f.get("top_issue") else ".")
    c.section("where", "Where we are, and why", where + why, ["dimension-scores", "top-issues"])
    c.section("risk", "What's at risk",
              (f"{f['first']} touches {money(f['first_amt'])} of open pipeline"
               + (f", and {f['dups']} duplicate group{'s' if f['dups'] != 1 else ''} split{'' if f['dups'] != 1 else 's'} activity." if f.get("dups") else ".")) if f.get("first")
              else f"{f.get('dups', 0)} duplicate group{'s' if f.get('dups', 0) != 1 else ''} split{'' if f.get('dups', 0) != 1 else 's'} activity.", ["fix-plan", "duplicate-groups"])
    c.section("act", "What to do", (f"Start with {f['first'].lower()}: {f['first_n']} records." if f.get("first")
                                    else "1 list: every issue found."), ["fix-list"])
    return c.spec("data_audit", "CRM data audit", take[:3],
                  [{"column": "dimension", "label": "Dimension"}, {"column": "owner", "label": "Owner"}],
                  question="Can the forecast and the reports trust the CRM, and what should be fixed first?")


# ---------------------------------------------------------------- call-notes
CALL_STATUSES = (("Update", "update"), ("Check", "check"), ("No change", "no_change"), ("Held back", "held_back"))


def call_notes(c):
    s = c.s
    n = g(s, "counts") or {}
    take, f = [], {}
    calls = n.get("calls")
    c.kpi("calls", "Calls read", calls, fmt_="0,0", explains="where",
          period=f"{n.get('records_found')} matched to a CRM record" if n.get("records_found") is not None else None,
          missing="the summary has no call count")
    c.kpi("updates", "Field updates proposed", n.get("update"), fmt_="0,0", explains="where",
          period="each quotes its sentence", missing="the summary has no update count")
    c.kpi("check", "To check before writing", n.get("check"), fmt_="0,0", explains="act", delta_good="down",
          period="a person confirms each", missing="the summary has no check count")
    c.kpi("held_back", "Held back", n.get("held_back"), fmt_="0,0", explains="risk", delta_good="down",
          period="quote doesn't support it, or the deal is closed", missing="the summary has no held-back count")
    c.kpi("flagged", "Lines that read like instructions", n.get("instruction_like_lines"), fmt_="0,0", explains="risk",
          period="reported, never followed", missing="the summary has no flagged-line count")
    if any(n.get(k) is not None for _, k in CALL_STATUSES):
        rows = [[st, n.get(k) or 0] for st, k in CALL_STATUSES]
        data = c.write("updates_by_status.csv", ["status", "changes"], rows)
        tot = sum(r[1] for r in rows)
        f.update(update=n.get("update") or 0, tot=tot, check=n.get("check") or 0, held=n.get("held_back") or 0)
        c.add(type="column", id="updates-by-status",
              title=f"{n.get('update') or 0} of {tot} field changes can be written as the calls state them",
              data=data, x="status", y="changes", format="0,0", sort="none", highlight=["Update"], y_label="Field changes",
              subtitle="Field changes read from the calls, by status",
              so_what=f"{n.get('check') or 0} need a person to confirm and {n.get('held_back') or 0} are held back: "
                      "the fields behind the updates are next →",
              position={"sizeX": 6, "sizeY": 7})
        take.append(f"{n.get('update') or 0} of {tot} field changes from {calls or 0} calls can be written as stated; "
                    f"{n.get('check') or 0} need a check and {n.get('held_back') or 0} are held back.")
    rec = c.table("recommendations.csv")
    rrows = (rec or {}).get("rows", [])
    ups = {}
    for r in rrows:
        if r.get("status") == "Update":
            k = label(r.get("field", ""))
            ups[k] = ups.get(k, 0) + 1
    if ups:
        data = c.write("updates_by_field.csv", ["field", "updates"], sorted(ups.items(), key=lambda kv: -kv[1]))
        most = max(ups.values())
        tied = [k for k, v in ups.items() if v == most]
        top = " and ".join(tied)
        f["top_field"] = (top, most)
        c.add(type="hbar", id="updates-by-field",
              title=f"{top} change{'s' if len(tied) == 1 else ''} most often: {most} updates{' each' if len(tied) > 1 else ''}",
              data=data, x="field", y="updates", format="0,0", highlight=tied, y_label="Updates",
              subtitle="Fields the calls update, one count per call and field",
              so_what="Fields that change on most calls are the ones reps leave stale between calls.",
              position={"sizeX": 6, "sizeY": 7})
    elif rec is None:
        c.missing("Updates by field: recommendations.csv is not in the folder.")
    ob = c.table("objections.csv")
    if ob and ob["rows"]:
        cats = {}
        for r in ob["rows"]:
            k = label(r.get("category", ""))
            cats[k] = cats.get(k, 0) + 1
        data = c.write("objections_by_category.csv", ["category", "quotes"], sorted(cats.items(), key=lambda kv: -kv[1]))
        top = max(cats, key=cats.get)
        accts = {r.get("account") for r in ob["rows"] if label(r.get("category", "")) == top}
        f["obj"] = (top, cats[top], len(ob["rows"]), len(accts))
        c.add(type="hbar", id="objections",
              title=f"{top} pushback comes up most: {cats[top]} of {len(ob['rows'])} quoted objections",
              data=data, x="category", y="quotes", format="0,0", highlight=[top], y_label="Quoted objections",
              subtitle="What buyers pushed back on, one count per quoted sentence (not a CRM field)",
              so_what=f"{len(accts)} account{'s' if len(accts) != 1 else ''} raised it; the sentences are in "
                      "objections.csv, for the deal review.",
              position={"sizeX": 6, "sizeY": 7})
        take.append(f"{top} is the commonest objection: {cats[top]} of {len(ob['rows'])} quoted sentences, "
                    f"from {len(accts)} account{'s' if len(accts) != 1 else ''}.")
    else:
        c.missing("Objections: objections.csv is not in the folder, or no call raised one.")
    co = None
    try:
        with open(os.path.join(c.folder, "call_outcomes.json"), encoding="utf-8") as fh:
            co = json.load(fh)
        c.files.append("call_outcomes.json")
    except (OSError, ValueError):
        co = None
    if co and co.get("configured"):
        outs = {}
        for o in co.get("outcomes") or []:
            k = o.get("outcome") or "None supported"
            outs[k] = outs.get(k, 0) + 1
        data = c.write("call_outcomes.csv", ["outcome", "calls"], sorted(outs.items(), key=lambda kv: -kv[1]))
        top = max(outs, key=outs.get)
        c.add(type="hbar", id="call-outcomes", title=f"{outs[top]} of {sum(outs.values())} calls ended in {label(top).lower()}",
              data=data, x="outcome", y="calls", format="0,0", y_label="Calls",
              subtitle="One outcome per call, read by your rules with its sentence (not a CRM field)",
              so_what="A call with no supported outcome had no sentence matching your outcome words.",
              position={"sizeX": 6, "sizeY": 7})
    else:
        c.missing("Call outcomes: no outcome words were set, so no outcome is read per call.")
    held = [r for r in rrows if r.get("status") == "Held back"]
    if held:
        why = {}
        for r in held:
            k = (r.get("reason") or "No reason given").rstrip(".")
            why[k] = why.get(k, 0) + 1
        data = c.write("held_back_reasons.csv", ["reason", "values"], sorted(why.items(), key=lambda kv: -kv[1]))
        c.add(type="hbar", id="held-back", title=f"{len(held)} values were held back, for {len(why)} reason{'s' if len(why) != 1 else ''}",
              data=data, x="reason", y="values", format="0,0", y_label="Values held back",
              subtitle="Values the calls mention that were not proposed for the CRM, by reason",
              so_what="Nothing held back reaches the CRM import; read the quote before overriding one.",
              position={"sizeX": 12, "sizeY": 6})
    flagged = g(s, "flagged") or []
    if flagged:
        data = c.write("flagged_lines.csv", ["call", "line"], [[x.get("call"), x.get("line")] for x in flagged])
        c.add(type="table", id="flagged-lines",
              title=f"{len(flagged)} line{'s' if len(flagged) != 1 else ''} in the calls read like instructions to an "
                    "assistant; none were followed",
              data=data, columns=[{"field": "call", "label": "Call"}, {"field": "line", "label": "Line"}],
              so_what="Call text is data: these lines are reported, and no value is taken from them.",
              position={"sizeX": 12, "sizeY": 5})
    todo = [r for r in rrows if r.get("status") in ("Check", "Held back")]
    if todo:
        cols = ["account", "field", "current", "recommended", "status", "reason", "quote"]
        data = c.write("to_check.csv", cols, [[label(r.get(k)) if k == "field" else r.get(k) for k in cols] for r in todo])
        n_chk = sum(1 for r in todo if r.get("status") == "Check")
        f["todo"] = (len(todo), n_chk)
        c.add(type="table", id="to-check",
              title=f"Check these {len(todo)} recommendations before writing: {n.get('check') or 0} change a field",
              data=data, limit=ACTION_ROWS,
              columns=table_cols({"columns": cols}, cols, labels={"current": "In the CRM", "recommended": "The call says"}),
              so_what="Confirm each with the rep or the contract, then approve it in changes.proposed.json; nothing "
                      "is written until you do.",
              position={"sizeX": 12, "sizeY": 9})
    while len(take) < 3:
        take.append(f"{n.get('records_found') or 0} of {calls or 0} calls matched a CRM record; "
                    f"{n.get('not_mapped') or 0} fields had no CRM field."
                    if len(take) == 2 or "obj" in f else
                    f"{n.get('instruction_like_lines') or 0} line(s) in the calls read like instructions and were not followed.")
    tf = f.get("top_field")
    c.section("where", "What the calls changed",
              f"{f.get('update', 0)} updates go straight to the CRM against {f.get('check', 0) + f.get('held', 0)} that "
              "need a person first"
              + (f"; {tf[0].lower()} {'change' if ' and ' in tf[0] else 'changes'} most often ({tf[1]})." if tf else "."),
              ["updates-by-status", "updates-by-field"])
    c.section("risk", "What buyers pushed back on",
              (f"{f['obj'][0]} pushback came up {f['obj'][1]} times, from {f['obj'][3]} account"
               f"{'s' if f['obj'][3] != 1 else ''}." if f.get("obj") else "0 objections were quoted."),
              ["objections", "call-outcomes"])
    c.section("act", "What to do",
              (f"Confirm {f['todo'][0]} recommendations, {f['todo'][1]} of them marked Check, before anything is written."
               if f.get("todo") else "0 recommendations wait on a check."), ["to-check"])
    return c.spec("call_notes", "Call notes: CRM updates and what buyers said", take[:3],
                  [{"column": "account", "label": "Account"}],
                  question="Which CRM fields can be updated from the calls, and what needs a person first?")


JOURNEY_MAX_ACCOUNTS = 60   # accounts in the journey card's selector [pack default]
JOURNEY_LANES = ["Email", "Phone", "Meeting", "Event", "Note", "Product usage", "Deal update", "Other"]
MILESTONE_WORDS = (("first_touch", "First touch"), ("first_reply", "First reply"), ("deal_created", "Deal opened"),
                   ("closed_won", "Closed won"), ("closed_lost", "Closed lost"), ("expansion", "Expansion"),
                   ("renewal", "Renewal"))


def share_row(name, x):
    """[measure, value, basis] for a share the skill reports as {share, k, n}, or None when it wasn't assessed."""
    if not isinstance(x, dict) or x.get("share") is None or not x.get("n"):
        return None
    return [name, f"{x['share'] * 100:.1f}%", f"{x['k']} of {x['n']}" + (", small sample" if x.get("small_sample") else "")]


def measures(c, rows):
    """A small table under More detail for figures the skill reports and no tile shows. Only assessed figures
    get a row; with none, no table."""
    rows = [r for r in rows if r]
    if rows:
        c.add(type="table", id="more-measures", title=f"{rows[0][0]}: {rows[0][1]}", data=c.write("more_measures.csv", ["measure", "value", "basis"], rows),
              columns=["measure", "value", "basis"], so_what="The last column says what each figure is measured on.",
              position={"sizeX": 12, "sizeY": 3 + min(8, len(rows))})


def deal_desk_measures(c):
    s, rows = c.s, []
    qt = g(s, "quote_turnaround", "all") or {}
    if qt.get("n"):
        rows.append(["Quote turnaround, created to ready to send", f"{qt['median']:g} business hours median, {qt['p90']:g} at the "
                     "90th percentile", f"{qt['n']} sent quotes"])
    rows += [share_row("Bookings right first time", g(s, "booking_accuracy", "all")),
             share_row("Won deals with a non-standard element", g(s, "non_standard_share", "all")),
             share_row("Non-standard deals fully approved before signature",
                       g(s, "non_standard_share", "all", "approval_completeness"))]
    q = g(s, "quote_data_integrity") or {}
    rows += [share_row("Quotes with no deal", q.get("orphan_quotes")),
             share_row("Won deals with no primary quote", g(q, "missing_quotes", "won")),
             share_row("Open quote-stage deals with no primary quote", g(q, "missing_quotes", "open")),
             share_row("Sent quotes with an incomplete line", q.get("incomplete_quotes")),
             share_row("Deals that differ from their primary quote", g(q, "mismatches", "all"))]
    measures(c, rows)


def pipeline_measures(c):
    pr, rows = g(c.s, "slippage", "push_rate") or {}, []
    if pr.get("push_rate") is not None and pr.get("open_deals"):
        rows.append(["Open deals pushed to a later month or quarter", f"{pr['push_rate'] * 100:.1f}%",
                     f"{pr['pushed_later_period']} of {pr['open_deals']}"])
    sc = g(c.s, "sales_cycle") or {}
    if sc.get("won_median") is not None and sc.get("won_n"):
        rows.append(["Sales cycle, won deals", f"{sc['won_median']:g} days median",
                     f"{sc['won_n']} won deals, from {sc.get('start')}"])
    measures(c, rows)


def icp_measures(c):
    f = g(c.s, "icp_fields", "prospects") or {}
    measures(c, [
        [f"Prospects with no {k.replace('domain measure: ', '')}", f"{x['blank_share'] * 100:.1f}%", f"{x['blank']} of {x['accounts']}"]
        for k, x in sorted(f.items(), key=lambda kv: -((kv[1] or {}).get("blank_share") or 0))
        if isinstance(x, dict) and x.get("blank_share") is not None and x.get("accounts")])


def closed_window_words(s):
    """', closed <from> to <to> (the 4 full quarters before <q>, ...)': the window the skill's rates use, from
    closed_window.text without its trailing aside; '' when the summary states none."""
    t = ((s.get("closed_window") or {}).get("text") or "").strip()
    if not t:
        return ""
    t = t.split(";")[0]
    return ", " + t + (")" if t.count("(") > t.count(")") else "")


def deal_journeys(c):
    s = c.s
    dl = g(s, "deals") or {}
    won, lost = dl.get("won") or 0, dl.get("lost") or 0
    tl = s.get("timelines") or {}
    st = g(s, "stalls") or {}
    take, f = [], {}
    win = won / (won + lost) if won + lost else None
    c.kpi("deals", "Deals in scope", dl.get("in_scope"), fmt_="0,0", explains="journeys",
          period=f"{dl.get('open') or 0} open, {won + lost} closed in the window", missing="the summary has no deal count")
    c.kpi("win_rate", "Win rate, closed deals", None if win is None else round(win * 100, 1), fmt_="0.0%",
          explains="moves", period=f"{won} won of {won + lost}" + closed_window_words(s),
          missing="no closed deals in the window")
    reach = tl.get("accounts_reaching") or {}
    c.kpi("customers", "Accounts that became customers", reach.get("closed_won") if tl else None, fmt_="0,0",
          explains="journeys", period=f"of {tl.get('accounts') or 0} accounts with a timeline" if tl else None,
          missing="no account timelines (no activities, stage history or usage file)")
    c.kpi("stalled", "Open deals stalled", st.get("flagged"), fmt_="0,0", explains="act", delta_good="down",
          period=f"of {st.get('open_deals') or 0} open", missing="the summary has no stall count")

    # the journey: one account's touchpoints by lane, milestones as lines
    tp = c.table("timeline_touchpoints.csv")
    tm = c.table("timeline_milestones.csv")
    td = c.table("timeline_deals.csv")   # one row per deal: the hover's per-deal gaps (older outputs lack it)
    drawn = tl.get("drawn") or []
    if tp and tp["rows"] and tm is not None:
        accts = {r.get("account") for r in tp["rows"]}
        if len(accts) > JOURNEY_MAX_ACCOUNTS:   # keep the page light: the drawn accounts, then the richest
            kinds, n = {}, {}
            for r in tm["rows"]:
                kinds.setdefault(r.get("account"), set()).add(r.get("milestone"))
            for r in tp["rows"]:
                n[r.get("account")] = n.get(r.get("account"), 0) + 1
            keep = [d["account"] for d in drawn]
            keep += sorted((a for a in accts if a not in keep), key=lambda a: (-len(kinds.get(a, ())), -n[a], a))
            keep = set(keep[:JOURNEY_MAX_ACCOUNTS])
            tp["rows"] = [r for r in tp["rows"] if r.get("account") in keep]
            tm["rows"] = [r for r in tm["rows"] if r.get("account") in keep]
            cols = list(tp["rows"][0].keys())
            c.write("timeline_touchpoints.csv", cols, [[r.get(k) for k in cols] for r in tp["rows"]])
            mcols = list(tm["rows"][0].keys()) if tm["rows"] else ["account", "milestone", "date"]
            c.write("timeline_milestones.csv", mcols, [[r.get(k) for k in mcols] for r in tm["rows"]])
            if td and td["rows"]:
                td["rows"] = [r for r in td["rows"] if r.get("account") in keep]
                dcols = list(td["columns"])
                c.write("timeline_deals.csv", dcols, [[r.get(k) for k in dcols] for r in td["rows"]])
            f["trimmed"] = (len(keep), len(accts))
        seen = {r.get("channel") for r in tp["rows"]}
        lanes = [x for x in JOURNEY_LANES if x in seen] + sorted(x for x in seen if x and x not in JOURNEY_LANES)
        sel = drawn[0] if drawn else None
        w = {"type": "journey", "id": "journey", "data": "data/timeline_touchpoints.csv",
             "milestones": "data/timeline_milestones.csv", "time": "timestamp", "channels": lanes,
             "subtitle": "One account's touchpoints by channel over time: filled dots inbound, hollow outbound, squares "
                         "deal updates and product usage. Vertical lines are the commercial milestones. Pick any "
                         "account in the card",
             "position": {"sizeX": 12, "sizeY": 10}}
        if td is not None:
            w["deals"] = "data/timeline_deals.csv"
        if f.get("trimmed"):
            w["subtitle"] += (f" (the {f['trimmed'][0]} richest of {f['trimmed'][1]:,} accounts; every account is in "
                              "the touchpoint file)")
        if sel:
            w["default_account"] = sel["account"]
            ms = sel.get("milestones") or []
            first = ms[0] if ms else None
            won_m = next((m for m in ms if m["milestone"] == "closed_won"), None)
            if first and won_m:
                days = (dt.date.fromisoformat(won_m["date"]) - dt.date.fromisoformat(first["date"])).days
                w["title"] = f"{sel['account']} took {days} days from first touch to a won deal"
            else:
                w["title"] = f"{sel['account']}: {sel['touchpoints']} touchpoints on one time axis"
            low = lambda t: t[:1].lower() + t[1:]   # noqa: E731  (deal IDs in a label keep their case)
            gaps = "; ".join(f"{low(x['between'])}: {x['days']} days" for x in sel.get("gaps_days") or [])
            w["so_what"] = (gaps[:1].upper() + gaps[1:] + "." if gaps else "No milestone pairs to time yet.")
            steps = {low(x["between"]): x["days"] for x in sel.get("gaps_days") or []}
            bits = [f"{k} in {n} days" for k, n in steps.items()][:3]
            f["sel"] = (sel["account"], f"{sel['account']}'s timeline: " + "; ".join(bits) if bits else w["title"])
        else:
            w["title"] = "Each account's touchpoints and milestones on one time axis"
        c.add(**w)
        rows = [[lbl, reach.get(k, 0)] for k, lbl in MILESTONE_WORDS if k in reach]
        if rows:
            data = c.write("milestones_reached.csv", ["milestone", "accounts"], rows)
            n_acc = tl.get("accounts") or 0
            reply = reach.get("first_reply", 0)
            c.add(type="column", id="milestones-reached",
                  title=f"{reach.get('closed_won', 0)} of {n_acc} accounts became customers; "
                        f"{reach.get('expansion', 0)} expanded and {reach.get('renewal', 0)} renewed",
                  data=data, x="milestone", y="accounts", format="0,0", sort="none", y_label="Accounts",
                  highlight=["Closed won"], subtitle="Accounts that reached each milestone at least once",
                  so_what=f"{reply} of {reach.get('first_touch', 0)} accounts replied to an outbound first touch; the "
                          "timeline above shows what happened between the lines.",
                  position={"sizeX": 6, "sizeY": 7})
            take.append(f"{reach.get('closed_won', 0)} of {n_acc} accounts became customers, {reach.get('expansion', 0)} "
                        f"expanded and {reach.get('renewal', 0)} renewed (account timelines).")
        lanes_n = tl.get("by_lane") or {}
        if lanes_n:
            data = c.write("touchpoints_by_lane.csv", ["channel", "touchpoints"],
                           [[k, lanes_n[k]] for k in lanes if k in lanes_n])
            top = max(lanes_n, key=lanes_n.get)
            c.add(type="hbar", id="touchpoints-by-lane",
                  title=f"{top} carries the most touchpoints: {lanes_n[top]:,} of {sum(lanes_n.values()):,}",
                  data=data, x="channel", y="touchpoints", format="0,0", sort="none", highlight=[top],
                  y_label="Touchpoints", subtitle="Every touchpoint on the account timelines, by channel",
                  so_what="Usage counts one mark per account and week; deal updates count each stage move.",
                  position={"sizeX": 6, "sizeY": 7})
    else:
        c.missing("Account timelines: no touchpoints to draw (they need an activities, stage history or "
                  "usage file).")

    # conversion differences by deal type
    diffs = (g(s, "conversion") or {}).get("differences") or []
    if diffs:
        rows = []
        for d in diffs:
            rows.append([f"{d['group']} at {d['stage']}", round(d["conversion"] * 100, 1),
                         round(d["rest_conversion"] * 100, 1), d["n"], d["verdict"]])
        data = c.write("conversion_differences.csv", ["group_stage", "conversion_pct", "rest_pct", "deals", "verdict"],
                       rows)
        best = max(diffs, key=lambda d: d["conversion"] - d["rest_conversion"])
        c.add(type="hbar", id="conversion",
              title=f"{best['group']} deals move past {best['stage']} {round(best['conversion'] * 100)}% of the time, "
                    f"against {round(best['rest_conversion'] * 100)}% for the rest",
              data=data, x="group_stage", y="conversion_pct", format="0.0%", sort="none",
              highlight=[f"{d['group']} at {d['stage']}" for d in diffs if d["verdict"] == "higher than the rest"],
              y_label="Moved to the next stage (%)",
              subtitle="Stage conversion where a deal type differs clearly from the rest (closed deals in the window)",
              so_what="Each bar passed a significance test against the other types at the same stage; the full table is "
                      "in conversion_by_type.csv.", position={"sizeX": 6, "sizeY": 7})
        take.append(f"{best['group']} deals convert at {best['stage']} {round(best['conversion'] * 100)}% against "
                    f"{round(best['rest_conversion'] * 100)}% for the rest (n={best['n']}).")
        f["conv"] = best
    else:
        c.missing("Conversion by deal type: no clear difference, or no stage history or type column.")

    # engagement bands for a variable that differs
    evo = c.table("engagement_vs_outcome.csv")
    verd = [v for v in (g(s, "engagement") or {}).get("verdicts") or [] if v.get("verdict") == "differs"]
    if evo and evo["rows"] and verd:
        v = verd[0]
        rows = [[r["band"], round(float(r["win_rate"]) * 100, 1), r["deals"]] for r in evo["rows"]
                if r.get("variable") == v["variable"] and r.get("basis") == v["basis"] and r.get("win_rate")]
        if rows:
            data = c.write("engagement_bands.csv", ["band", "win_rate_pct", "deals"], rows)
            lo, hi = rows[0], rows[-1]
            c.add(type="column", id="engagement",
                  title=f"Deals with {hi[0]} {v['label']} win {hi[1]:.0f}%, against {lo[1]:.0f}% with {lo[0]}",
                  data=data, x="band", y="win_rate_pct", format="0.0%", sort="none", highlight=[hi[0]],
                  y_label="Win rate (%)", x_label=v["label"][:1].upper() + v["label"][1:],
                  subtitle=f"Win rate by {v['label']} in the {v['basis']} (closed deals)",
                  so_what="A difference in closed deals, not proof that more of it causes wins; the other measures "
                          "are in engagement_vs_outcome.csv.", position={"sizeX": 6, "sizeY": 7})
            take.append(f"Deals with {hi[0]} {v['label']} won {hi[1]:.0f}% against {lo[1]:.0f}% with {lo[0]}.")
    else:
        c.missing("Engagement and outcome: no activities file, or no measure differs between won and lost deals.")

    sd = c.table("stalled_open_deals.csv")
    if sd and sd["rows"]:
        cols = ["opportunity_id", "account", "type", "stage", "days_in_stage", "days_since_last_comm", "reasons"]
        c.add(type="table", id="stalled",
              title=f"{len(sd['rows'])} open deals are stalled: past the won-deal time in stage, or quiet too long",
              data="data/stalled_open_deals.csv", limit=ACTION_ROWS,
              columns=table_cols(sd, cols, labels={"opportunity_id": "Deal", "days_in_stage": "Days in stage",
                                                   "days_since_last_comm": "Days quiet", "reasons": "Why"}),
              so_what="Questions for the deal review, not verdicts on the deals.", position={"sizeX": 12, "sizeY": 8})
        f["stalled"] = len(sd["rows"])
    elif sd is not None:
        f["stalled"] = 0
    while len(take) < 3:
        take.append(f"{st.get('flagged') or 0} of {st.get('open_deals') or 0} open deals are stalled."
                    if not any("stalled" in t for t in take) else
                    f"{won} of {won + lost} closed deals in the window were won.")
    c.section("journeys", "How accounts become customers",
              (f"{f['sel'][1]}." if f.get("sel") else "Account timelines put every touchpoint on one axis."),
              ["journey", "milestones-reached", "touchpoints-by-lane"])
    c.section("moves", "Where deals move or stop",
              (f"{f['conv']['group']} deals convert at {f['conv']['stage']} {round(f['conv']['conversion'] * 100)}% "
               f"against {round(f['conv']['rest_conversion'] * 100)}% for the rest." if f.get("conv")
               else "0 deal types differ clearly in conversion."), ["conversion", "engagement"])
    c.section("act", "What to do", f"Review {f.get('stalled', 0)} stalled open deals.", ["stalled"])
    return c.spec("deal_journeys", "Deal journeys: how accounts move from first touch to renewal", take[:3],
                  [{"column": "type", "label": "Deal type"}],
                  question="How do accounts move from first touch to customer, and where do deals stall?")


def truthy(v):
    return str(v or "").strip().lower() in ("true", "yes", "1")


def left_out(n, why):
    """A chart that leaves thin groups out says so; a 100% win rate on two deals must not become its headline."""
    return f" ({n} left out: {why})" if n else ""


# ---------------------------------------------------------------- lead-lifecycle
def lead_lifecycle(c):
    s = c.s
    m = s.get("metrics") or {}
    hr_sla = g(m, "time_to_first_touch", "hand_raiser", "within_sla", "value")
    unass = g(m, "unassigned_lead_rate", "value")
    mql_acc = g(m, "mql_acceptance_rate", "value")
    mql_tgt = g(s, "acceptance", "target")
    disp = g(m, "lead_disposition_coverage", "value")
    ftbl = c.table("findings.csv")
    f_count = len(ftbl["rows"]) if ftbl else sum(len(v) for v in (s.get("checks") or {}).values() if isinstance(v, list))

    c.kpi("hr_sla", "Hand-raisers within SLA", round(hr_sla * 100, 1) if hr_sla is not None else None,
          fmt_="0.0%", missing="no hand-raiser first-touch timing in the folder", explains="speed")
    c.kpi("unassigned", "Unassigned lead rate", round(unass * 100, 1) if unass is not None else None,
          fmt_="0.0%", delta_good="down", missing="no owner status assessed", explains="act")
    c.kpi("mql_acc", "MQL acceptance rate", round(mql_acc * 100, 1) if mql_acc is not None else None,
          target=round(mql_tgt * 100, 1) if (mql_acc is not None and mql_tgt is not None) else None,
          tag="[your policy]" if (mql_acc is not None and mql_tgt is not None) else None,
          fmt_="0.0%", missing="no MQL acceptance timestamps", explains="handoffs")
    c.kpi("disp_cov", "Disposition coverage", round(disp * 100, 1) if disp is not None else None,
          fmt_="0.0%", missing="no disposition dates assessed", explains="handoffs")
    c.kpi("findings", "Findings flagged", f_count, fmt_="0,0", delta_good="down", explains="act")

    take = []
    if hr_sla is not None:
        med = g(m, "time_to_first_touch", "hand_raiser", "median_minutes")
        take.append(f"{round(hr_sla * 100, 1)}% of hand-raisers got a human first touch within SLA"
                    + (f" (median {med:g} business minutes)." if med is not None else "."))
    if mql_acc is not None:
        take.append(f"Sales accepted {round(mql_acc * 100, 1)}% of decided MQLs"
                    + (f" against a {round(mql_tgt * 100)}% target." if mql_tgt is not None else "."))

    # Monthly MQL acceptance trend
    by_m = g(s, "acceptance", "by_month") or []
    m_rows = []
    for r in by_m:
        rate_v = g(r, "rejection_rate", "value")
        dec = r.get("decided") or 0
        rej = r.get("rejected") or 0
        if dec:
            m_rows.append([r.get("month"), round((1 - rej / dec) * 100, 1), dec])
        elif rate_v is not None:
            m_rows.append([r.get("month"), round((1 - rate_v) * 100, 1), dec])
    if m_rows:
        data = c.write("mql_acceptance_monthly.csv", ["month", "acceptance_pct", "decided"], m_rows)
        low_m = min(m_rows, key=lambda x: x[1])
        c.add(type="line", id="mql-acceptance-trend",
              title=f"MQL acceptance dipped to {low_m[1]:.1f}% in {low_m[0]}",
              data=data, x="month", y="acceptance_pct", format="0.0%", y_label="Acceptance rate (%)",
              subtitle="Monthly share of decided MQLs accepted by sales",
              so_what="Watch consecutive months below target as a scoring or routing review trigger.",
              position={"sizeX": 6, "sizeY": 7})
    else:
        c.missing("Monthly MQL acceptance: no monthly acceptance series in the summary.")

    # Rep distribution balance
    rb = c.table("rep_balance.csv")
    if rb and rb["rows"]:
        by_rep = {}
        for r in rb["rows"]:
            rep = r.get("rep") or "Unknown"
            rec = tables.to_num(r.get("received")) or 0
            exp = tables.to_num(r.get("expected")) or 0
            by_rep.setdefault(rep, [0.0, 0.0])
            by_rep[rep][0] += rec
            by_rep[rep][1] += exp
        rows = [[rep, int(round(v[0])), round(v[1], 1), round(v[0] / v[1] * 100, 1) if v[1] else 0.0]
                for rep, v in sorted(by_rep.items(), key=lambda kv: -kv[1][0])]
        data = c.write("rep_balance_summary.csv", ["rep", "received", "expected", "share_of_expected_pct"], rows)
        top_r = rows[0]
        c.add(type="hbar", id="rep-balance",
              title=f"{top_r[0]} received the most leads ({top_r[1]} vs {top_r[2]:g} expected)",
              data=data, x="rep", y="received", format="0,0", sort="none", highlight=[top_r[0]],
              y_label="Leads received", subtitle="Total routed leads per rep across the period",
              so_what="Compare received leads with weight-, ramp- and leave-adjusted expectations in rep_balance.csv.",
              position={"sizeX": 6, "sizeY": 7})
    else:
        c.missing("Lead distribution balance: rep_balance.csv is not in the folder.")

    # Findings by check
    if ftbl and ftbl["rows"]:
        counts = {}
        for r in ftbl["rows"]:
            k = r.get("check") or "other"
            counts[k] = counts.get(k, 0) + 1
        rows = [[label(k), v] for k, v in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))]
        data = c.write("lead_findings_by_check.csv", ["check", "findings"], rows)
        top_c = rows[0]
        c.add(type="hbar", id="findings-by-check",
              title=f"{top_c[0]} accounts for {top_c[1]} of {f_count} lead lifecycle findings",
              data=data, x="check", y="findings", format="0,0", sort="none", highlight=[top_c[0]],
              y_label="Findings", subtitle="Count of findings by check",
              so_what="Fix high-volume routing and SLA leaks first before tuning scoring weights.",
              position={"sizeX": 6, "sizeY": 7})
        c.add(type="table", id="findings-table",
              title=f"{f_count} lead lifecycle findings to resolve",
              data="data/findings.csv", limit=ACTION_ROWS,
              columns=table_cols(ftbl, ["id", "check", "severity", "subject", "metric", "evidence"]),
              so_what="Every row cites the source record and the threshold it broke.",
              position={"sizeX": 12, "sizeY": 8})
    else:
        c.missing("Lead lifecycle findings table: findings.csv is empty or missing.")

    while len(take) < 3:
        if unass is not None and not any("unassigned" in t.lower() for t in take):
            take.append(f"Unassigned lead rate is {round(unass * 100, 1)}%.")
        else:
            take.append(f"{f_count} lead lifecycle findings were flagged for follow-up.")
    c.section("speed", "Speed and balance", take[0], ["rep-balance", "findings-by-check"])
    c.section("handoffs", "Acceptance and conversion", take[1], ["mql-acceptance-trend"])
    c.section("act", "What to fix", f"Review {f_count} flagged lead lifecycle issues.", ["findings-table"])
    return c.spec("lead_lifecycle", "Lead lifecycle: speed to lead, routing and handoffs", take[:3],
                  [{"column": "severity", "label": "Severity"}],
                  question="How fast do leads reach active owners, and where do routing and handoffs leak?")


# ---------------------------------------------------------------- quota-capacity
def quota_capacity(c):
    s = c.s
    p = s.get("plan") or {}
    att = s.get("attainment") or {}
    cov = p.get("capacity_coverage")
    gap = p.get("gap")
    over = p.get("over_assignment")
    sat = att.get("share_at_quota")
    hires = p.get("hires_needed")

    c.kpi("coverage", "Capacity coverage", round(cov * 100, 1) if cov is not None else None,
          target=100 if cov is not None else None, tag="[your plan]" if cov is not None else None,
          fmt_="0.0%", missing="no capacity target in the plan", explains="capacity")
    c.kpi("gap", "Capacity gap", gap, fmt_=c.mfmt, delta_good="down",
          missing="no target or net capacity assessed", explains="capacity")
    c.kpi("over_assign", "Over-assignment", round(over * 100, 1) if over is not None else None,
          fmt_="0.0%", missing="no quota sum vs plan target", explains="capacity")
    c.kpi("attainment", "Reps at quota", round(sat * 100, 1) if sat is not None else None,
          fmt_="0.0%", missing="no ramped rep attainment measured", explains="attainment")
    c.kpi("hires", "Hires to close gap", hires, fmt_="0,0", delta_good="down",
          missing="hire capacity not assessed", explains="capacity")

    take = []
    if cov is not None:
        take.append(f"Net capacity covers {round(cov * 100, 1)}% of the {c.money(p.get('target'))} plan"
                    + (f", leaving a {c.money(gap)} gap." if gap is not None and gap > 0 else "."))
    if sat is not None:
        take.append(f"{round(sat * 100, 1)}% of ramped reps reached quota (median {round((att.get('median') or 0) * 100, 1)}%).")

    cap = c.table("capacity.csv")
    if cap and cap["rows"]:
        rows = [[f"{r.get('role', '')} — {r.get('segment', '')}".strip(" —"),
                 tables.to_num(r.get("capacity_net")) or 0, tables.to_num(r.get("quota_sum")) or 0]
                for r in cap["rows"]]
        data = c.write("capacity_by_team.csv", ["team", "capacity_net", "quota_sum"], rows)
        top_t = max(rows, key=lambda x: x[1])
        c.add(type="hbar", id="capacity-by-team",
              title=f"{top_t[0]} carries the largest net capacity ({c.money(top_t[1])})",
              data=data, x="team", y="capacity_net", format=c.mfmt, sort="none", highlight=[top_t[0]],
              y_label=f"Net capacity{c.cur_label}",
              subtitle="Ramped, attrition-adjusted selling capacity by role and segment",
              so_what="Compare net capacity against assigned quota in capacity.csv.",
              position={"sizeX": 6, "sizeY": 7})
    else:
        c.missing("Capacity by team: capacity.csv is not in the folder.")

    atbl = c.table("attainment.csv")
    if atbl and atbl["rows"]:
        rows = []
        for r in atbl["rows"]:
            if str(r.get("included", "")).strip().lower() in ("false", "0", "no"):
                continue
            av = tables.to_num(r.get("attainment"))
            if av is not None:
                rows.append([r.get("rep") or "Unknown", round(av * 100, 1), r.get("segment") or ""])
        rows.sort(key=lambda x: -x[1])
        if rows:
            data = c.write("attainment_ranked.csv", ["rep", "attainment_pct", "segment"], rows[:20])
            c.add(type="hbar", id="attainment-by-rep",
                  title=f"Ramped rep attainment spans {rows[-1][1]:.0f}% to {rows[0][1]:.0f}%",
                  data=data, x="rep", y="attainment_pct", format="0.0%", sort="none",
                  highlight=[rows[0][0], rows[-1][0]], y_label="Quota attainment (%)",
                  subtitle="Included ramped reps ranked by quota attainment",
                  so_what="Broad under-attainment points to over-optimistic quotas or ramp assumptions.",
                  position={"sizeX": 6, "sizeY": 7})
    else:
        c.missing("Rep attainment: attainment.csv is not in the folder.")

    ctbl = c.table("comp_audit.csv")
    if ctbl and ctbl["rows"]:
        c.add(type="table", id="comp-audit",
              title=f"Compensation plan audit: {len(ctbl['rows'])} checks",
              data="data/comp_audit.csv", limit=ACTION_ROWS,
              columns=table_cols(ctbl, ["check", "role", "status", "finding", "evidence"]),
              so_what="Flags highlight credit rules, accelerators, caps and mid-year changes to review.",
              position={"sizeX": 12, "sizeY": 7})

    f_list = s.get("findings") or []
    if f_list:
        data = c.write("qc_findings.csv", ["id", "area", "severity", "finding", "metric", "threshold"],
                       [[x.get("id"), x.get("area"), x.get("severity"), x.get("finding"),
                         x.get("metric"), x.get("threshold")] for x in f_list])
        c.add(type="table", id="findings-table",
              title=f"{len(f_list)} quota and capacity findings",
              data=data, limit=ACTION_ROWS,
              columns=["id", "area", "severity", "finding", "metric", "threshold"],
              so_what="Address high-severity capacity and ramp gaps before locking the annual plan.",
              position={"sizeX": 12, "sizeY": 8})

    while len(take) < 3:
        if over is not None and not any("over-assignment" in t.lower() for t in take):
            take.append(f"Assigned quotas sit {round(over * 100, 1)}% above the plan target.")
        else:
            take.append(f"{len(f_list)} quota, capacity and comp-plan findings were flagged.")
    c.section("capacity", "Plan vs selling capacity", take[0], ["capacity-by-team"])
    c.section("attainment", "Quota attainment", take[1], ["attainment-by-rep"])
    c.section("comp", "Comp audit and findings", f"Review {len(f_list)} quota and capacity findings.",
              ["comp-audit", "findings-table"])
    return c.spec("quota_capacity", "Quota, capacity and compensation review", take[:3],
                  [{"column": "severity", "label": "Severity"}],
                  question="Can the current team and hiring plan hit the revenue target, and do quotas and comp align?")


# ---------------------------------------------------------------- billing-collections
def billing_collections(c):
    s = c.s
    totals = g(s, "ageing", "totals") or {}
    dso_latest = g(s, "dso", "latest") or {}
    usage_rate = g(s, "usage", "rate") or {}
    # Pick primary currency (never add across currencies)
    ccy = None
    if totals:
        ccy = max(totals, key=lambda k: totals[k].get("open") or 0)
    elif dso_latest:
        ccy = "USD" if "USD" in dso_latest else sorted(dso_latest)[0]
    elif usage_rate:
        ccy = "USD" if "USD" in usage_rate else sorted(usage_rate)[0]
    if ccy:
        c.s = dict(s, currency=ccy)
        c.set_currency()
        if len(totals) > 1:
            others = ", ".join(k for k in sorted(totals) if k != ccy)
            c.top["notes"] = (f"Multi-currency billing run ({', '.join(sorted(totals))}): KPIs and ageing charts "
                              f"show the primary currency ({ccy}) only; never added across currencies. See CSVs for {others}.")

    dso_cur = dso_latest.get(ccy) if ccy else None
    dso_val = (dso_cur.get("dso_countback") if dso_cur and dso_cur.get("dso_countback") is not None
               else (dso_cur.get("dso_simple") if dso_cur else None))
    dso_med = g(s, "dso", "benchmark", "median")
    open_ar = g(totals, ccy, "open") if ccy else None
    past_due = g(totals, ccy, "past_due_share_pct") if ccy else None
    unbilled_pct = g(usage_rate, ccy, "rate_pct") if ccy else None
    f_list = s.get("findings") or []

    c.kpi("dso", f"DSO ({ccy or 'countback'})", round(dso_val, 1) if dso_val is not None else None,
          target=dso_med if (dso_val is not None and dso_med is not None) else None,
          tag="[vendor: Upflow 2024]" if (dso_val is not None and dso_med is not None) else None,
          fmt_="0.0", delta_good="down", missing="no DSO calculated", explains="collections")
    c.kpi("open_ar", f"Open AR ({ccy or 'total'})", open_ar, fmt_=c.mfmt, delta_good="down",
          missing="no open receivables", explains="collections")
    c.kpi("past_due", "Past-due AR share", round(past_due, 1) if past_due is not None else None,
          fmt_="0.0%", delta_good="down", missing="no ageing totals", explains="collections")
    c.kpi("unbilled", "Unbilled usage rate", round(unbilled_pct, 1) if unbilled_pct is not None else None,
          fmt_="0.0%", delta_good="down", missing="no usage billing assessed", explains="leakage")
    c.kpi("findings", "Billing findings", len(f_list), fmt_="0,0", delta_good="down", explains="act")

    take = []
    if dso_val is not None:
        take.append(f"Latest {ccy} countback DSO is {dso_val:.1f} days"
                    + (f" against the {dso_med}-day SaaS median." if dso_med is not None else "."))
    if open_ar is not None and past_due is not None:
        take.append(f"Open {ccy} receivables stand at {c.money(open_ar)}, with {past_due:.1f}% past due.")

    buckets = g(totals, ccy, "buckets") if ccy else None
    if buckets:
        order = ["Current", "1-30", "31-60", "61-90", "91+"]
        rows = [[b, buckets.get(b, 0)] for b in order if b in buckets]
        if rows:
            data = c.write("ar_ageing_buckets.csv", ["bucket", "open_ar"], rows)
            worst = max([r for r in rows if r[0] != "Current"] or rows, key=lambda x: x[1])
            c.add(type="column", id="ar-ageing",
                  title=f"{ccy} open AR ageing: {c.money(worst[1])} in the {worst[0]} bucket",
                  data=data, x="bucket", y="open_ar", format=c.mfmt, sort="none", highlight=[worst[0]],
                  y_label=f"Open AR{c.cur_label}", subtitle=f"Open receivables by ageing band ({ccy})",
                  so_what="Focus collections on 61-90 and 91+ invoices with no owner or chase record.",
                  position={"sizeX": 6, "sizeY": 7})
    else:
        c.missing("AR ageing breakdown: no ageing buckets were worked out.")

    dtbl = c.table("dso.csv")
    if dtbl and dtbl["rows"]:
        rows = []
        for r in dtbl["rows"]:
            if ccy and r.get("currency") and r.get("currency") != ccy:
                continue
            v = tables.to_num(r.get("dso_countback"))
            if v is None:
                v = tables.to_num(r.get("dso_simple"))
            if v is not None:
                rows.append([r.get("month_end"), round(v, 1)])
        if rows:
            data = c.write("dso_trend.csv", ["month_end", "dso_days"], rows)
            c.add(type="line", id="dso-trend",
                  title=f"{ccy or ''} DSO ended at {rows[-1][1]:.1f} days".strip(),
                  data=data, x="month_end", y="dso_days", format="0.0", y_label="DSO (days)",
                  subtitle=f"Monthly countback DSO ({ccy})" if ccy else "Monthly countback DSO",
                  so_what="Rising DSO signals overdue invoices, disputes or unpriced long payment terms.",
                  position={"sizeX": 6, "sizeY": 7})
    else:
        c.missing("DSO trend: dso.csv is not in the folder.")

    fc = s.get("finding_counts") or {}
    if fc:
        rows = [[k, v] for k, v in sorted(fc.items(), key=lambda kv: (-kv[1], kv[0]))]
        data = c.write("billing_finding_counts.csv", ["kind", "count"], rows)
        c.add(type="hbar", id="findings-by-kind",
              title=f"{rows[0][0]} is the top billing finding ({rows[0][1]})",
              data=data, x="kind", y="count", format="0,0", sort="none", highlight=[rows[0][0]],
              y_label="Findings", subtitle="Count of findings by category",
              so_what="Prioritise unbilled usage, schedule underbilling and overdue unchased invoices.",
              position={"sizeX": 6, "sizeY": 7})

    ftbl = c.table("findings.csv")
    if ftbl and ftbl["rows"]:
        c.add(type="table", id="findings-table",
              title=f"{len(ftbl['rows'])} billing and collections exceptions",
              data="data/findings.csv", limit=ACTION_ROWS,
              columns=table_cols(ftbl, ["id", "kind", "subject", "currency", "amount", "evidence"]),
              so_what="Every exception names the contract, invoice or deal to verify.",
              position={"sizeX": 12, "sizeY": 8})

    while len(take) < 3:
        if unbilled_pct is not None and not any("unbilled" in t.lower() for t in take):
            take.append(f"Unbilled usage rate is {unbilled_pct:.1f}% in {ccy}.")
        else:
            take.append(f"{len(f_list)} billing, usage and collections findings require follow-up.")
    c.section("collections", "Receivables and DSO", take[0], ["ar-ageing", "dso-trend"])
    c.section("leakage", "Revenue leakage and exceptions", take[1], ["findings-by-kind"])
    c.section("act", "Action queue", f"Resolve {len(f_list)} billing and collections findings.", ["findings-table"])
    return c.spec("billing_collections", "Billing, usage leakage and collections", take[:3],
                  [{"column": "kind", "label": "Finding type"}],
                  question="Where is revenue leaking between contract, usage and invoice, and how fast is cash collected?")


# ---------------------------------------------------------------- renewals
RENEWAL_BUCKETS = ("Past renewal", "T-30", "T-60", "T-90", "Later")
NEXT_90 = ("T-30", "T-60", "T-90")
UPLIFT_FLAGS = ("Over cap", "Below escalator", "Uplift not applied", "Within cap")


def month_span(days):
    """Every month from the first date to the last, as 'YYYY-MM-01', so a month with nothing in it shows as 0."""
    y, m, out = min(days).year, min(days).month, []
    while (y, m) <= (max(days).year, max(days).month):
        out.append(f"{y}-{m:02d}-01")
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def plural(n, one, many=None):
    return f"{n} {one if n == 1 else many or one + 's'}"


def renewals(c):
    s = c.s
    stake = [r for r in s.get("arr_at_stake") or [] if isinstance(r, dict) and r.get("annual_value") is not None]
    by_cur = {}
    for r in stake:
        by_cur[r.get("currency") or ""] = by_cur.get(r.get("currency") or "", 0) + r["annual_value"]
    ccy = max(sorted(by_cur), key=lambda k: by_cur[k]) if by_cur else None
    c.s = dict(s, currency=ccy)
    c.set_currency()
    others = sorted(k for k in by_cur if k != ccy)
    if others:
        c.top["notes"] = (f"Contracts in {len(by_cur)} currencies ({', '.join(k or 'not stated' for k in sorted(by_cur))}) "
                          f"are never added: money charts show {ccy or 'the contracts with no currency'} only, counts cover "
                          f"every contract. The tables and the CSV files have the rest.")
    inputs = s.get("inputs") or {}
    buckets = s.get("buckets") or {}
    cal = c.table("renewal_calendar.csv")
    open_rows = [r for r in (cal or {}).get("rows", []) if r.get("status") == "open"]

    n90 = sum(buckets.get(b) or 0 for b in NEXT_90) if buckets else None
    v90 = {}
    for r in stake:
        if r.get("bucket") in NEXT_90:
            v90[r.get("currency") or ""] = v90.get(r.get("currency") or "", 0) + r["annual_value"]
    known = g(s, "deadlines", "computed")
    missed = s.get("missed_notice_windows")
    if missed is not None and not known:
        missed = None
    bands = g(s, "health", "bands")       # accounts_scored can count accounts whose band is "not assessed"
    scored = g(s, "health", "accounts_scored")
    if bands and scored != 0:
        scored = sum(n for b, n in bands.items() if b != "not assessed")
    risk_seen = bool(scored or inputs.get("contacts") or s.get("at_risk"))
    action = s.get("at_risk_action") if risk_seen else None
    ret = s.get("retention") or {}
    quarter = ret.get("latest_quarter") or {}
    nrr, grr, per = quarter.get("nrr_pct"), quarter.get("grr_pct"), quarter.get("period")
    no_ret = ("no ARR movements in the run" if not inputs.get("arr_movements") else
              str(quarter.get("status")) if quarter.get("status") else "no complete quarter in the ARR movements")

    c.kpi("due_90", "Renewals due in 90 days", n90, explains="calendar", missing="no renewal dates", neutral=True,
          detail=(f"{c.money(v90[ccy])} of annual value" + (f" in {ccy}" if others else "")) if ccy in v90 else None)
    c.kpi("missed", "Notice deadlines passed", len(missed) if missed is not None else None, delta_good="down",
          explains="calendar", missing="no notice deadline could be computed",
          detail=(plural(s["deadlines"]["not_found"], "contract has", "contracts have") + " no notice period on file")
          if g(s, "deadlines", "not_found") else None)
    c.kpi("at_risk", "At-risk accounts to act on", len(action) if action is not None else None, delta_good="down",
          explains="risk", missing="no health signals or contacts in the run")
    # NRR and GRR are annual figures by convention (the wiki's retention pages): the trailing 12 months lead when the
    # run has them, and the one-quarter figures follow under their own names
    head = ret.get("headline") or {}
    if head.get("nrr_pct") is not None or head.get("grr_pct") is not None:
        for key, name, v, q, short in (("nrr", "Net revenue retention", head.get("nrr_pct"), nrr, "NRR"),
                                       ("grr", "Gross revenue retention", head.get("grr_pct"), grr, "GRR")):
            c.kpi(key, name, v, fmt_="0.0%", period=head.get("period") if v is not None else None,
                  window="trailing 12 months", explains="retention", missing=str(head.get("status") or no_ret),
                  detail=f"Quarterly {short} {q:.1f}% ({per}, one quarter)" if q is not None else None)
    else:
        for key, name, v in (("nrr", "Net revenue retention", nrr), ("grr", "Gross revenue retention", grr)):
            c.kpi(key, name, v, fmt_="0.0%", period=per if v is not None else None, window="quarter",
                  explains="retention", missing=no_ret)

    if stake:
        rows = [[b, round(sum(r["annual_value"] for r in stake if r["bucket"] == b and (r.get("currency") or "") == ccy), 2)]
                for b in RENEWAL_BUCKETS if any(r["bucket"] == b for r in stake)]
        near = [r for r in rows if r[0] in NEXT_90]
        top = max(near or rows, key=lambda r: r[1])
        c.add(type="column", id="value-by-bucket", data=c.write("renewal_value.csv", ["bucket", "annual_value"], rows),
              title=f"{c.money(top[1])} of annual value renews in the {top[0]} window" if top[0] in NEXT_90
              else f"{c.money(top[1])} of annual value sits in {top[0]}",
              x="bucket", y="annual_value", format=c.mfmt, sort="none", highlight=[top[0]], x_label="Renewal window",
              y_label=f"Annual value{c.cur_label}",
              subtitle="Annual value of open contracts by days to renewal" + (f" ({ccy} contracts)" if others else ""),
              so_what="Work the nearest window first; T-90 is where a plan still changes the outcome.",
              position={"sizeX": 6, "sizeY": 7})
    else:
        c.missing("Value by renewal window: no open contract has both a renewal date and an annual value.")

    dated = []
    for r in open_rows:
        left = tables.to_num(r.get("days_to_deadline"))
        day = tables.to_date(r.get("notice_deadline") or "", False)
        if left is not None and day and left >= 0:
            dated.append((day, left, r))
    dated.sort(key=lambda x: (x[0], x[2].get("account") or ""))
    if dated:
        counts = {}
        for day, _, _ in dated:
            counts[f"{day.year}-{day.month:02d}-01"] = counts.get(f"{day.year}-{day.month:02d}-01", 0) + 1
        rows = [[m, counts.get(m, 0)] for m in month_span([d for d, _, _ in dated])]
        first = dated[0]
        c.add(type="column", id="deadlines-by-month", data=c.write("notice_deadlines_by_month.csv", ["month", "contracts"], rows),
              title=f"{plural(len(dated), 'notice deadline')} still ahead, the next on {first[0].isoformat()}",
              x="month", y="contracts", format="0,0", y_label="Contracts",
              subtitle="Open contracts by the month their notice deadline falls in",
              so_what="After the deadline an auto-renewal can't be stopped and a no-renewal contract can lapse: "
                      "decide before it.", position={"sizeX": 6, "sizeY": 7})
    else:
        c.missing("Notice deadlines ahead: no open contract has a notice deadline still to come"
                  + ("." if cal else " (renewal_calendar.csv is not in the folder)."))

    if cal:
        soon = [r for r in open_rows if tables.to_num(r.get("days_to_renewal")) is not None
                and (r.get("bucket") in NEXT_90 or r.get("bucket") == "Past renewal")]
        urgent = {id(r) for r in soon} | {id(r) for _, left, r in dated if left <= 90}
        order = sorted((r for r in open_rows if id(r) in urgent),
                       key=lambda r: (r.get("notice_deadline") or "9999", r.get("renewal_date") or "", r.get("account") or ""))
        cols = [x for x in ("account", "owner", "notice_deadline", "days_to_deadline", "renewal_date", "auto_renew",
                            "annual_value", "currency", "bucket", "contract_id") if x in cal["columns"]]
        if order:
            data = c.write("notice_calendar.csv", cols, [[r.get(x) for x in cols] for r in order])
            passed = sum((tables.to_num(r.get("days_to_deadline")) or 0) < 0 for r in order)
            latest = sum("latest possible" in (r.get("deadline_status") or "") for r in order)
            c.add(type="table", id="notice-calendar", data=data,
                  title=f"{plural(len(order), 'contract')} with a deadline or a renewal in the next 90 days",
                  columns=table_cols({"columns": cols}, ["account", "owner", "notice_deadline", "days_to_deadline",
                                                         "renewal_date", "annual_value", "currency"],
                                     ("annual_value",), {"days_to_deadline": "Days to deadline"}, "0,0"),
                  subtitle="Open contracts, earliest notice deadline first; a blank deadline has no notice period or is "
                           "counted in business days"
                           + (f"; {plural(latest, 'date is', 'dates are')} the latest possible, earlier if the contract "
                              "counts business days" if latest else ""), limit=ACTION_ROWS,
                  so_what=(f"{plural(passed, 'deadline')} already passed (negative days): check whether it renewed itself "
                           "or needs a new paper." if passed else "Call the owners in this order."),
                  position={"sizeX": 12, "sizeY": 8})
    else:
        c.missing("The notice calendar: renewal_calendar.csv is not in the folder.")

    risk = c.table("at_risk.csv")
    if risk and risk["rows"]:
        rows = [[r["account"], v, r.get("reasons"), r.get("owner"), r.get("bucket")] for r in risk["rows"]
                for v in [tables.to_num(r.get("annual_value"))]
                if v is not None and (r.get("currency") or "") == (ccy or "") and r.get("tier") != "watch"]
        merged = {}
        for r in rows:
            merged.setdefault(r[0], r)
        rows = sorted(merged.values(), key=lambda r: (-r[1], r[0]))
        out_n = len({r["account"] for r in risk["rows"] if r.get("tier") != "watch"}) - len(rows)
        if rows:
            c.add(type="hbar", id="at-risk-value", data=c.write("at_risk_value.csv", ["account", "annual_value", "reasons",
                                                                                     "owner", "bucket"], rows),
                  title=f"{rows[0][0]} is the largest account at risk: {c.money(rows[0][1])} a year",
                  x="account", y="annual_value", format=c.mfmt, highlight=[rows[0][0]], limit=10,
                  y_label=f"Annual value{c.cur_label}",
                  subtitle="Annual value of the accounts to act on" + left_out(out_n, "another currency or no value"),
                  so_what=upper1(str(rows[0][2] or "see the at-risk list")) + ".", position={"sizeX": 6, "sizeY": 7})
        c.add(type="table", id="at-risk-list", data="data/at_risk.csv", limit=ACTION_ROWS,
              title=f"{plural(len(risk['rows']), 'account')} on the at-risk and watch list",
              columns=table_cols(risk, ["account", "reasons", "health_score", "renewal_date", "annual_value", "owner", "tier"],
                                 ("annual_value",), None, "0,0"),
              so_what="Each reason names the signal behind it; check it with the account owner.",
              position={"sizeX": 12, "sizeY": 7})
    elif not risk_seen:
        c.missing("At-risk accounts: the run had no health signals and no contacts.")
    elif not risk:
        c.missing("At-risk accounts: at_risk.csv is not in the folder.")

    up = c.table("uplift.csv")
    if up and up["rows"]:
        flags = [(f, sum(r.get("flag") == f for r in up["rows"])) for f in UPLIFT_FLAGS]
        checked, unknown = sum(n for _, n in flags), len(up["rows"]) - sum(n for _, n in flags)
        bad = checked - dict(flags)["Within cap"]
        if checked:
            c.add(type="hbar", id="uplift-check", data=c.write("uplift_flags.csv", ["flag", "contracts"],
                                                              [list(x) for x in flags if x[1]]),
                  title=f"{bad} of {plural(checked, 'planned uplift')} "
                        + ("needs" if bad == 1 else "need") + " a new price"
                  if bad else f"All {checked} planned uplifts are within the cap" if checked > 1
                  else "The one planned uplift is within the cap",
                  x="flag", y="contracts", format="0,0", sort="none", highlight=[f for f, n in flags[:3] if n] or None,
                  y_label="Contracts", subtitle="Planned renewal price against the contract's cap and escalator"
                  + left_out(unknown, "no planned price, or terms that can't be read"),
                  so_what="Fix an over-cap price before the quote goes out; the other two ask for less than the contract allows.",
                  position={"sizeX": 6, "sizeY": 7})
        else:
            c.missing(f"Uplift against the cap: none of the {len(up['rows'])} open contracts has both a planned renewal "
                      "price and readable terms.")
        hits = [r for r in up["rows"] if r.get("flag") in UPLIFT_FLAGS[:3]]
        if hits:
            cols = [x for x in ("account", "flag", "uplift_pct", "uplift_cap_pct", "escalator_pct", "annual_value",
                                "renewal_price", "currency", "over_cap_amount", "allowed_uplift_amount",
                                "short_of_escalator_amount", "owner", "contract_id") if x in up["columns"]]
            # a cap the contract doesn't state carries the reason in words: the table shows a blank, uplift.csv the reason
            blank = ("uplift_cap_pct", "escalator_pct")
            c.add(type="table", id="uplift-list", data=c.write("uplift_to_fix.csv", cols, [
                      [("" if x in blank and tables.to_num(r.get(x)) is None else r.get(x)) for x in cols] for r in hits]),
                  title=f"{plural(len(hits), 'renewal price')} to fix",
                  columns=table_cols({"columns": cols}, ["account", "flag", "uplift_pct", "uplift_cap_pct", "escalator_pct",
                                                         "renewal_price", "currency"], ("renewal_price",),
                                     {"uplift_pct": "Planned uplift (%)", "uplift_cap_pct": "Cap (%)",
                                      "escalator_pct": "Escalator (%)"}, "0,0"),
                  so_what="A blank cap or escalator is not in the contract data.", position={"sizeX": 12, "sizeY": 6})
    else:
        c.missing("Uplift against the cap: uplift.csv is " + ("empty." if up else "not in the folder."))

    rt = c.table("retention.csv")
    qs = [(r["period"], tables.to_num(r.get("nrr_pct")), tables.to_num(r.get("grr_pct")))
          for r in (rt or {}).get("rows", []) if r.get("grain") == "quarter"
          and (r.get("currency") or "") == (ret.get("currency") or "")]
    shown = [q for q in qs if q[1] is not None and q[2] is not None]
    if shown:
        data = c.write("retention_quarters.csv", ["quarter", "measure", "retention_pct"],
                       [[q[0], m, v] for q in shown for m, v in (("NRR", q[1]), ("GRR", q[2]))])
        c.add(type="line", id="retention-trend", data=data, x="quarter", y="retention_pct", series="measure", format="0.0%",
              title=f"NRR was {shown[-1][1]:.1f}% and GRR {shown[-1][2]:.1f}% in {shown[-1][0]}", y_label="Retention (%)",
              subtitle="Net and gross revenue retention over one quarter, customers at the quarter's start"
              + left_out(len(qs) - len(shown), "not assessed"),
              so_what="These are single quarters, not trailing twelve months: don't set them beside an annual figure.",
              position={"sizeX": 12, "sizeY": 7})
    else:
        c.missing(f"NRR and GRR: {no_ret}.")

    burn = c.table("usage_burn.csv")
    burn_hits = [r for r in (burn or {}).get("rows", []) if r.get("flag") in ("Used up", "Early renewal", "Slow burn")]
    if burn_hits:
        cols = [x for x in ("account", "flag", "consumed_pct", "term_elapsed_pct", "projected_run_out", "renewal_date",
                            "owner") if x in burn["columns"]]
        c.add(type="table", id="usage-burn", data=c.write("usage_to_check.csv", cols, [[r.get(x) for x in cols] for r in burn_hits]),
              title=f"{plural(len(burn_hits), 'usage commitment')} off pace",
              columns=table_cols({"columns": cols}, cols, (), {"consumed_pct": "Commitment used (%)",
                                                               "term_elapsed_pct": "Term gone (%)"}),
              so_what="Fast burn is an early renewal; slow burn is a renewal that may shrink.",
              position={"sizeX": 12, "sizeY": 5})

    have = {w["id"]: w for w in c.widgets}
    due = (f"{plural(n90, 'open contract renews', 'open contracts renew')} in the next 90 days" if n90 is not None
           else "0 contracts have a renewal date")
    if ccy in v90:
        due += f", worth {c.money(v90[ccy])} a year" + (f" in {ccy} alone" if others else "")
    if missed is not None:
        due += f"; {plural(len(missed), 'notice deadline has', 'notice deadlines have')} already passed"
    risk_line = (f"{plural(len(action), 'account needs', 'accounts need')} action before renewal"
                 + (f"; {have['at-risk-value']['title']}" if "at-risk-value" in have else "")) if action is not None else (
        f"At-risk accounts are not assessed for the {s.get('open') or 0} open contracts: no health signals or contacts")
    ret_line = (have["retention-trend"]["title"] if shown else
                f"NRR and GRR are not assessed for the {s.get('open') or 0} open contracts: {no_ret}")
    take = [x + "." for x in (due, risk_line, ret_line)]
    c.section("calendar", "What renews and when", take[0], ["value-by-bucket", "deadlines-by-month"])
    c.section("risk", "What is at risk", (have["uplift-check"]["title"] + "." if "at-risk-value" not in have
                                          and "uplift-check" in have else take[1]), ["at-risk-value", "uplift-check"])
    c.section("retention", "What we keep", take[2], ["retention-trend"])
    if "notice-calendar" in have:
        c.section("act", "Who to call first", have["notice-calendar"]["title"] + ".", ["notice-calendar"])
    return c.spec("renewals", "Renewals, notice deadlines and retention", take,
                  [{"column": "owner", "label": "Owner"}, {"column": "bucket", "label": "Renewal window"}],
                  question="Which renewals need a decision now, which are at risk, and how much revenue do we keep?")


# ---------------------------------------------------------------- onboarding-support
def onboarding_support(c):
    s = c.s
    prov = s.get("provisioning") or {}
    onb = s.get("onboarding") or {}
    hnd = s.get("handoff") or {}
    sup = s.get("support") or {}
    wwp = prov.get("wwp_rate")
    h_comp = hnd.get("share_complete")
    sp_n, sp_d = onb.get("with_success_plan"), onb.get("plans_checked")
    sp_rate = (sp_n / sp_d) if (sp_n is not None and sp_d) else None
    unlinked = sup.get("unlinked_share")
    f_list = s.get("findings") or []

    c.kpi("wwp", "Won without provisioning", round(wwp * 100, 1) if wwp is not None else None,
          fmt_="0.0%", delta_good="down", missing="no provisioning records assessed", explains="handoff")
    c.kpi("handoff_complete", "Complete handoffs", round(h_comp * 100, 1) if h_comp is not None else None,
          fmt_="0.0%", missing="no handoff records assessed", explains="handoff")
    c.kpi("success_plans", "With success plan", round(sp_rate * 100, 1) if sp_rate is not None else None,
          fmt_="0.0%", missing="no onboarding plans checked", explains="handoff")
    c.kpi("unlinked", "Unlinked support tickets", round(unlinked * 100, 1) if unlinked is not None else None,
          fmt_="0.0%", delta_good="down", missing="no ticket account linkage checked", explains="support")
    # no finding in a run where nothing could be checked is not "0 findings"
    checked = bool(f_list) or not all(str(x.get("status") or "").startswith("not assessed") for x in (prov, onb, hnd, sup))
    c.kpi("findings", "Delivery & support findings", len(f_list) if checked else None, fmt_="0,0", delta_good="down",
          missing="no section could be assessed", explains="act")
    found = (f"{len(f_list)} delivery, handoff and support findings were flagged." if checked else
             "Delivery, handoff and support are not assessed: 0 of 4 sections had the records they need.")

    take = []
    if wwp is not None:
        take.append(f"{round(wwp * 100, 1)}% of closed-won deals had no provisioning record.")
    if h_comp is not None:
        take.append(f"{round(h_comp * 100, 1)}% of sales-to-CS handoffs were complete ({hnd.get('complete')}/{hnd.get('deals')}).")

    stbl = c.table("support_tiers.csv")
    if stbl and stbl["rows"]:
        rows = []
        for r in stbl["rows"]:
            sla = tables.to_num(r.get("sla_compliance"))
            tix = tables.to_num(r.get("tickets")) or 0
            if sla is not None:
                rows.append([r.get("tier") or "Unknown", round(sla * 100, 1), int(tix)])
        if rows:
            data = c.write("support_sla_by_tier.csv", ["tier", "sla_compliance_pct", "tickets"], rows)
            low_t = min(rows, key=lambda x: x[1])
            c.add(type="hbar", id="support-by-tier",
                  title=f"{low_t[0]} tier has the lowest SLA compliance ({low_t[1]:.1f}%)",
                  data=data, x="tier", y="sla_compliance_pct", format="0.0%", sort="none", highlight=[low_t[0]],
                  y_label="First-response SLA compliance (%)", subtitle="Support SLA performance by customer tier",
                  so_what="Top-tier accounts should receive faster responses than lower tiers.",
                  position={"sizeX": 6, "sizeY": 7})
    else:
        c.missing("Support SLA by tier: support_tiers.csv is not in the folder.")

    fbc = s.get("findings_by_check") or {}
    if fbc:
        rows = [[label(k), len(v)] for k, v in sorted(fbc.items(), key=lambda kv: (-len(kv[1]), kv[0])) if v]
        if rows:
            data = c.write("os_findings_by_check.csv", ["check", "findings"], rows)
            c.add(type="hbar", id="findings-by-check",
                  title=f"{rows[0][0]} leads delivery and support findings ({rows[0][1]})",
                  data=data, x="check", y="findings", format="0,0", sort="none", highlight=[rows[0][0]],
                  y_label="Findings", subtitle="Count of findings by check",
                  so_what="Resolve handoff and provisioning gaps before adding onboarding capacity.",
                  position={"sizeX": 6, "sizeY": 7})

    mtbl = c.table("support_monthly.csv")
    if mtbl and mtbl["rows"]:
        by_m = {}
        for r in mtbl["rows"]:
            mo = r.get("month")
            tix = tables.to_num(r.get("tickets")) or 0
            if mo:
                by_m[mo] = by_m.get(mo, 0) + tix
        rows = [[mo, int(v)] for mo, v in sorted(by_m.items())]
        if rows:
            data = c.write("support_tickets_monthly.csv", ["month", "tickets"], rows)
            c.add(type="line", id="support-trend",
                  title=f"Support volume reached {rows[-1][1]:,} tickets in {rows[-1][0]}",
                  data=data, x="month", y="tickets", format="0,0", y_label="Tickets",
                  subtitle="Monthly support ticket volume across all tiers",
                  so_what="Check whether ticket spikes follow onboarding cohorts or unlinked accounts.",
                  position={"sizeX": 6, "sizeY": 7})

    ftbl = c.table("findings.csv")
    if ftbl and ftbl["rows"]:
        c.add(type="table", id="findings-table",
              title=f"{len(ftbl['rows'])} provisioning, onboarding and support findings",
              data="data/findings.csv", limit=ACTION_ROWS,
              columns=table_cols(ftbl, ["severity", "code", "subject", "metric", "value", "threshold"]),
              so_what="Every finding points to the deal, account or ticket behind the breach.",
              position={"sizeX": 12, "sizeY": 8})

    while len(take) < 3:
        if unlinked is not None and not any("unlinked" in t.lower() for t in take):
            take.append(f"{round(unlinked * 100, 1)}% of support tickets are not linked to an account.")
        else:
            take.append(found)
    c.section("handoff", "Provisioning, handoff and onboarding", take[0], ["findings-by-check"])
    c.section("support", "Support SLA and load", take[1], ["support-by-tier", "support-trend"])
    c.section("act", "Action queue", f"Resolve {len(f_list)} onboarding and support findings." if checked else found, ["findings-table"])
    return c.spec("onboarding_support", "Onboarding, handoff and customer support", take[:3],
                  [{"column": "severity", "label": "Severity"}],
                  question="Do closed-won customers get provisioned, onboarded and supported on time?")


# ---------------------------------------------------------------- marketing-performance
def marketing_performance(c):
    s = c.s
    sp = s.get("sourced_pipeline") or {}
    mql = g(s, "mql_acceptance", "overall", "pct")
    payback = g(s, "cac_payback", "trailing", "payback_months")
    mkt_rat = g(s, "spend_ratio", "marketing_ratio")
    pqa = g(s, "product_led", "pqa_to_opportunity", "pct")
    f_list = s.get("findings") or []

    c.kpi("pipeline", "Pipeline created", sp.get("total_value"), fmt_=c.mfmt,
          missing="no sourced pipeline total", explains="pipeline")
    c.kpi("mql_acc", "MQL acceptance", round(mql, 1) if mql is not None else None,
          fmt_="0.0%", missing="no MQL acceptance assessed", explains="pipeline")
    c.kpi("cac_payback", "CAC payback (months)", round(payback, 1) if payback is not None else None,
          fmt_="0.0", delta_good="down", missing="needs spend and gross margin", explains="efficiency")
    c.kpi("mkt_ratio", "Marketing % revenue", round(mkt_rat * 100, 1) if mkt_rat is not None else None,
          fmt_="0.0%", missing="no revenue file provided", explains="efficiency")
    c.kpi("pqa_conv", "PQA to opportunity", round(pqa, 1) if pqa is not None else None,
          fmt_="0.0%", missing="no PLG signup data", explains="efficiency")

    take = []
    if sp.get("total_value") is not None:
        take.append(f"Total pipeline tracked is {c.money(sp.get('total_value'))} across {sp.get('total_opportunities') or 0} opportunities.")
    if mql is not None:
        take.append(f"MQL acceptance is {mql:.1f}%"
                    + (f", with trailing CAC payback at {payback:.1f} months." if payback is not None else "."))

    by_src = sp.get("by_source") or {}
    if by_src:
        rows = [[k, v.get("value") or 0, round((v.get("value_share") or 0) * 100, 1)]
                for k, v in sorted(by_src.items(), key=lambda kv: -(kv[1].get("value") or 0))]
        data = c.write("sourced_by_source.csv", ["source", "value", "share_pct"], rows)
        c.add(type="hbar", id="sourced-by",
              title=f"{upper1(str(rows[0][0]))} sourced {c.money(rows[0][1])} ({rows[0][2]:.1f}% of pipeline)",
              data=data, x="source", y="value", format=c.mfmt, sort="none", highlight=[rows[0][0]],
              y_label=f"Pipeline value{c.cur_label}", subtitle="Sourced pipeline value by originating team",
              so_what="Keep sourced credit separate from influenced touches when setting targets.",
              position={"sizeX": 6, "sizeY": 7})
    else:
        c.missing("Sourced pipeline breakdown: no totals by source were worked out.")

    ctbl = c.table("channels.csv")
    if ctbl and ctbl["rows"]:
        rows, unranked = [], 0
        for r in ctbl["rows"]:
            wr = tables.to_num(r.get("win_rate_pct"))
            if wr is not None and str(r.get("ranked", "true")).strip().lower() in ("false", "no", "0"):
                unranked += 1      # the skill found too few closed deals to rank it: no headline from it here
            elif wr is not None:
                rows.append([r.get("channel") or "Unknown", round(wr, 1), tables.to_num(r.get("leads")) or 0])
        rows.sort(key=lambda x: -x[1])
        if rows:
            data = c.write("channel_win_rates.csv", ["channel", "win_rate_pct", "leads"], rows)
            c.add(type="hbar", id="channel-win-rate",
                  title=f"{rows[0][0]} leads channel win rate at {rows[0][1]:.1f}%",
                  data=data, x="channel", y="win_rate_pct", format="0.0%", sort="none", highlight=[rows[0][0]],
                  y_label="Win rate (%)", subtitle="Closed-won rate by acquisition channel" + left_out(unranked, "too few closed deals"),
                  so_what="High-volume channels with low win rates inflate MQL count without building pipeline.",
                  position={"sizeX": 6, "sizeY": 7})

    by_ch = g(s, "mql_acceptance", "by_channel") or {}
    if by_ch:
        rows = [[k, round(v, 1)] for k, v in sorted(by_ch.items(), key=lambda kv: kv[1]) if v is not None]
        if rows:
            data = c.write("mql_acceptance_by_channel.csv", ["channel", "acceptance_pct"], rows)
            c.add(type="hbar", id="mql-by-channel",
                  title=f"{rows[0][0]} has the lowest MQL acceptance ({rows[0][1]:.1f}%)",
                  data=data, x="channel", y="acceptance_pct", format="0.0%", sort="none", highlight=[rows[0][0]],
                  y_label="MQL acceptance (%)", subtitle="Share of MQLs accepted by sales, by channel",
                  so_what="Tighten qualification or reallocate spend away from chronically rejected channels.",
                  position={"sizeX": 6, "sizeY": 7})

    segs = g(s, "cac_payback", "segments") or {}
    seg_rows = [[k, v.get("payback_months")] for k, v in sorted(segs.items())
                if isinstance(v, dict) and v.get("payback_months") is not None]
    if seg_rows:
        seg_rows.sort(key=lambda x: -x[1])
        data = c.write("cac_payback_segments.csv", ["segment", "payback_months"], seg_rows)
        c.add(type="hbar", id="cac-payback-segments",
              title=f"{upper1(str(seg_rows[0][0]))} has the longest CAC payback ({seg_rows[0][1]:.1f} months)",
              data=data, x="segment", y="payback_months", format="0.0", sort="none", highlight=[seg_rows[0][0]],
              y_label="Payback (months)", subtitle="Gross-profit CAC payback by segment",
              so_what="Compare each segment's payback against its target months in cac_payback.csv.",
              position={"sizeX": 6, "sizeY": 7})

    if f_list:
        data = c.write("marketing_findings.csv", ["id", "severity", "check", "metric", "value", "threshold"],
                       [[x.get("id"), x.get("severity"), x.get("check"), x.get("metric"),
                         x.get("value"), x.get("threshold")] for x in f_list])
        c.add(type="table", id="findings-table",
              title=f"{len(f_list)} marketing performance findings",
              data=data, limit=ACTION_ROWS,
              columns=["id", "severity", "check", "metric", "value", "threshold"],
              so_what="Address credit-integrity, payback and low-acceptance channel flags.",
              position={"sizeX": 12, "sizeY": 8})

    while len(take) < 3:
        take.append(f"{len(f_list)} marketing attribution, quality and payback findings were flagged.")
    c.section("pipeline", "Sourced pipeline and channel quality", take[0],
              ["sourced-by", "channel-win-rate", "mql-by-channel"])
    c.section("efficiency", "CAC payback and efficiency", take[1], ["cac-payback-segments"])
    c.section("act", "What to review", f"Review {len(f_list)} marketing findings.", ["findings-table"])
    return c.spec("marketing_performance", "Marketing performance, attribution and CAC payback", take[:3],
                  [{"column": "severity", "label": "Severity"}],
                  question="Which channels source real pipeline and pay back CAC, and where does lead quality fail?")


# ---------------------------------------------------------------- win-loss
def win_loss(c):
    s = c.s
    wr = s.get("win_rate") or {}
    lrq = s.get("loss_reason_quality") or {}
    iv = s.get("interviews") or {}
    wr_c = wr.get("used_count")
    wr_v = wr.get("used_value")
    bad_r = lrq.get("blank_or_catch_all_share")
    truth = g(iv, "truth_rate", "rate")
    f_list = s.get("findings") or []

    c.kpi("win_rate", f"Win rate ({wr.get('used') or 'count'})",
          round(wr_c * 100, 1) if wr_c is not None else None, fmt_="0.0%",
          missing="no closed deals in window", explains="outcomes")
    c.kpi("win_rate_val", "Value win rate",
          round(wr_v * 100, 1) if wr_v is not None else None, fmt_="0.0%",
          missing="no deal values assessed", explains="outcomes")
    c.kpi("blank_catchall", "Blank/catch-all reasons",
          round(bad_r * 100, 1) if bad_r is not None else None, fmt_="0.0%", delta_good="down",
          missing="no loss reasons column", explains="outcomes")
    c.kpi("truth_rate", "Interview truth rate",
          round(truth * 100, 1) if truth is not None else None, fmt_="0.0%",
          missing="no buyer interviews compared", explains="outcomes")
    c.kpi("findings", "Win/loss findings", len(f_list), fmt_="0,0", delta_good="down", explains="act")

    take = []
    if wr_c is not None:
        take.append(f"Overall {wr.get('used') or ''} win rate is {round(wr_c * 100, 1)}% by count"
                    + (f" and {round(wr_v * 100, 1)}% by value." if wr_v is not None else "."))
    if bad_r is not None:
        take.append(f"{round(bad_r * 100, 1)}% of closed-lost deals have blank or catch-all loss reasons"
                    + (f"; buyer interviews agreed with the CRM {round(truth * 100, 1)}% of the time."
                       if truth is not None else "."))

    ltbl = c.table("loss_reasons.csv")
    if ltbl and ltbl["rows"]:
        rows = [[r.get("category") or "Unknown", tables.to_num(r.get("losses")) or 0]
                for r in ltbl["rows"]]
        rows.sort(key=lambda x: -x[1])
        data = c.write("loss_reasons_chart.csv", ["category", "losses"], rows[:12])
        c.add(type="hbar", id="loss-reasons",
              title=f"{rows[0][0]} is the top recorded loss category ({int(rows[0][1])} losses)",
              data=data, x="category", y="losses", format="0,0", sort="none", highlight=[rows[0][0]],
              y_label="Lost deals", subtitle="Closed-lost deals by normalised loss category",
              so_what="Read CRM reasons alongside buyer interview agreement before changing strategy.",
              position={"sizeX": 6, "sizeY": 7})
    else:
        c.missing("Loss reasons breakdown: loss_reasons.csv is not in the folder.")

    ctbl = c.table("competitors.csv")
    if ctbl and ctbl["rows"]:
        rows, small = [], 0
        for r in ctbl["rows"]:
            w = tables.to_num(r.get("win_rate"))
            if w is not None and truthy(r.get("small_sample")):
                small += 1
            elif w is not None:
                rows.append([r.get("competitor") or "Unknown", round(w * 100, 1), tables.to_num(r.get("closed")) or 0])
        rows.sort(key=lambda x: x[1])
        if rows:
            data = c.write("competitor_win_rates.csv", ["competitor", "win_rate_pct", "closed"], rows[:12])
            c.add(type="hbar", id="competitors",
                  title=f"Lowest competitive win rate is against {rows[0][0]} ({rows[0][1]:.1f}%)",
                  data=data, x="competitor", y="win_rate_pct", format="0.0%", sort="none", highlight=[rows[0][0]],
                  y_label="Win rate (%)", subtitle="Win rate by named competitor" + left_out(small, "small sample"),
                  so_what="Refresh battlecards where win rates sit below overall or are falling.",
                  position={"sizeX": 6, "sizeY": 7})
    else:
        c.missing("Competitive win rates: competitors.csv is not in the folder.")

    wtbl = c.table("win_rates.csv")
    if wtbl and wtbl["rows"]:
        rows, small = [], 0
        for r in wtbl["rows"]:
            if r.get("grain") != "segment":
                continue
            w = tables.to_num(r.get("used_count"))
            if w is not None and truthy(r.get("used_small_sample")):
                small += 1
            elif w is not None:
                rows.append([r.get("group") or "Unknown", round(w * 100, 1), tables.to_num(r.get("used_n")) or 0])
        if rows:
            rows.sort(key=lambda x: -x[1])
            data = c.write("win_rate_by_segment.csv", ["segment", "win_rate_pct", "deals"], rows)
            c.add(type="hbar", id="win-rate-segment",
                  title=f"{rows[0][0]} leads segment win rate at {rows[0][1]:.1f}%",
                  data=data, x="segment", y="win_rate_pct", format="0.0%", sort="none", highlight=[rows[0][0]],
                  y_label="Win rate (%)", subtitle="Win rate by segment" + left_out(small, "small sample"),
                  so_what="Check whether lower-converting segments suffer from ICP mismatch or late losses.",
                  position={"sizeX": 6, "sizeY": 7})

    if f_list:
        data = c.write("wl_findings.csv", ["id", "area", "severity", "finding", "metric", "threshold"],
                       [[x.get("id"), x.get("area"), x.get("severity"), x.get("finding"),
                         x.get("metric"), x.get("threshold")] for x in f_list])
        c.add(type="table", id="findings-table",
              title=f"{len(f_list)} win/loss findings",
              data=data, limit=ACTION_ROWS,
              columns=["id", "area", "severity", "finding", "metric", "threshold"],
              so_what="Fix CRM loss-reason hygiene and stale competitive battlecards first.",
              position={"sizeX": 12, "sizeY": 8})

    while len(take) < 3:
        take.append(f"{len(f_list)} win/loss, battlecard and loss-reason findings were flagged.")
    c.section("outcomes", "Win rates and loss reasons", take[0], ["loss-reasons", "win-rate-segment"])
    c.section("competition", "Competitive performance", take[1], ["competitors"])
    c.section("act", "What to fix", f"Review {len(f_list)} win/loss findings.", ["findings-table"])
    return c.spec("win_loss", "Win/loss analysis and competitive performance", take[:3],
                  [{"column": "severity", "label": "Severity"}],
                  question="Why do we win and lose, how trustworthy are CRM loss reasons, and which competitors hurt most?")


# ---------------------------------------------------------------- complete-audit
def complete_audit(c):
    s = c.s
    company = s.get("company") or "the company"
    cov = s.get("coverage") or {}
    sev = s.get("severity_counts") or {}
    findings = s.get("findings") or []
    areas = s.get("areas") or []
    stages = s.get("stages") or []
    plan = s.get("plan_30_60_90") or []

    scored_lvls = [a["level"] for a in areas if a.get("level") is not None]
    mean_mat = round(sum(scored_lvls) / len(scored_lvls), 2) if scored_lvls else None
    planned = cov.get("planned") or 0
    answered = cov.get("answered") or 0
    cov_pct = round(answered / planned * 100, 1) if planned else None
    quick = len([st for st in (plan[0].get("steps") or []) if "finding" in st]) if plan else 0

    c.kpi("findings", "Failure modes found", len(findings), fmt_="0,0", delta_good="down", explains="findings")
    c.kpi("high_sev", "High severity", sev.get("high", 0), fmt_="0,0", delta_good="down", explains="findings")
    c.kpi("mean_maturity", "Mean maturity (0-4)", mean_mat,
          fmt_="0.0", missing="no funnel areas scored yet", explains="maturity")
    c.kpi("coverage", "Audit questions answered", cov_pct, fmt_="0.0%",
          missing="no planned questions", explains="maturity")
    c.kpi("quick_wins", "Days 1-30 fixes", quick, fmt_="0,0", explains="roadmap")

    take = [
        f"{len(findings)} failure modes found ({sev.get('high', 0)} high, {sev.get('medium', 0)} medium, "
        f"{sev.get('low', 0)} low); {quick} fixes scheduled in Days 1-30.",
    ]
    if mean_mat is not None:
        take.append(f"Mean maturity across {len(scored_lvls)} scored funnel areas is {mean_mat:.1f} / 4.0.")
    if findings:
        take.append(f"Top-ranked finding: #{findings[0]['rank']} {findings[0]['title']} "
                    f"(severity {findings[0].get('severity')}, effort {findings[0].get('effort')}).")

    scored_areas = [[a["title"], a["level"], a.get("level_name") or "", len(a.get("findings") or [])]
                    for a in areas if a.get("level") is not None]
    if scored_areas:
        scored_areas.sort(key=lambda x: (x[1], -x[3], x[0]))
        data = c.write("audit_maturity_areas.csv", ["area", "level", "level_name", "findings"], scored_areas)
        low_a = scored_areas[0]
        c.add(type="hbar", id="maturity-by-area",
              title=f"Lowest scored area: {low_a[0]} at level {low_a[1]} ({low_a[2]})",
              data=data, x="area", y="level", format="0.0", sort="none", highlight=[low_a[0]],
              y_label="Maturity level (0-4)", subtitle="Scored funnel areas against the wiki maturity rubric",
              so_what="Unscored areas are omitted here; they are not assessed rather than level 0.",
              position={"sizeX": 6, "sizeY": 7})
    else:
        c.missing("Maturity by area: no funnel areas were scored.")

    if stages:
        st_rows = [[f"{st.get('order')}. {st.get('title')}", st.get("findings") or 0, st.get("areas_scored") or 0]
                   for st in stages]
        data = c.write("audit_findings_by_stage.csv", ["stage", "findings", "areas_scored"], st_rows)
        top_st = max(st_rows, key=lambda x: x[1])
        c.add(type="hbar", id="findings-by-stage",
              title=f"{top_st[0]} carries the most findings ({top_st[1]})",
              data=data, x="stage", y="findings", format="0,0", sort="none", highlight=[top_st[0]],
              y_label="Failure modes found", subtitle="Failure modes grouped by funnel stage",
              so_what="Use this to choose which stage to look at more closely first, and who sponsors it.",
              position={"sizeX": 6, "sizeY": 7})

    if findings:
        f_rows = [[fd.get("rank"), fd.get("title"), fd.get("severity"), fd.get("effort"), fd.get("score"),
                   ", ".join(a.get("title", "") for a in (fd.get("areas") or [])),
                   reader_words(fd.get("owner") or "")] for fd in findings]
        data = c.write("audit_findings_ranked.csv",
                       ["rank", "title", "severity", "effort", "score", "area", "owner"], f_rows)
        c.add(type="table", id="findings-ranked",
              title=f"{len(findings)} failure modes ranked by severity x inverse effort",
              data=data, limit=ACTION_ROWS,
              columns=["rank", "title", "severity", "effort", "score", "area", "owner"],
              so_what="Rank breaks ties by downstream failures caused, then times heard.",
              position={"sizeX": 12, "sizeY": 8})

    rm_rows = []
    for ph in plan:
        for st in ph.get("steps") or []:
            if "finding" not in st:
                continue
            pr = ", ".join(f"#{x['rank']} {x['finding']}" for x in (st.get("prerequisites") or []))
            if st.get("deferred_for_prerequisite"):
                pr += f" (deferred from {st.get('effort_window', 'earlier')})"
            rm_rows.append([ph.get("window"), st.get("rank"), st.get("finding"), reader_words(st.get("owner") or ""),
                            pr or "-", ", ".join(st.get("done_when") or [])])
    if rm_rows:
        data = c.write("audit_roadmap.csv", ["window", "rank", "finding", "owner", "prerequisites", "done_when"],
                       rm_rows)
        c.add(type="table", id="roadmap-table",
              title=f"Causally ordered 30/60/90-day remediation plan ({len(rm_rows)} fixes)",
              data=data, limit=ACTION_ROWS,
              columns=["window", "rank", "finding", "owner", "prerequisites", "done_when"],
              so_what="Downstream symptoms are scheduled after upstream root causes found in this audit.",
              position={"sizeX": 12, "sizeY": 8})

    while len(take) < 3:
        take.append(f"{answered} of {planned} planned audit questions answered.")
    c.section("maturity", "Funnel maturity and hotspots", take[0], ["maturity-by-area", "findings-by-stage"])
    c.section("findings", "Ranked failure modes", take[-1], ["findings-ranked"])
    c.section("roadmap", "30/60/90-day roadmap", f"{quick} quick fixes in Days 1-30; {len(rm_rows)} fixes total.",
              ["roadmap-table"])
    return c.spec("complete_audit", f"RevOps complete audit: {company}", take[:3],
                  [{"column": "severity", "label": "Severity"}],
                  question="Where is the revenue engine leaking, how mature is each area, and what should be fixed first?")


BUILDERS = {"pipeline": pipeline, "deal_desk": deal_desk, "territories": territories, "icp": icp, "data_audit": data_audit,
            "call_notes": call_notes, "deal_journeys": deal_journeys,
            "lead_lifecycle": lead_lifecycle, "quota_capacity": quota_capacity,
            "billing_collections": billing_collections, "renewals": renewals,
            "onboarding_support": onboarding_support,
            "marketing_performance": marketing_performance, "win_loss": win_loss,
            "complete_audit": complete_audit}
