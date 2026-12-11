"""revops-marketing-performance cases (round 2), keyed to the RevOps wiki: sourced-by changed after creation,
sourced share without renewals, CAC payback by segment (lens), channels on quality not lead count, control."""
from _lib import write_case

PREFIX = "MP"
SKILL = "revops-marketing-performance"
AS_OF = "2026-12-01"

OPH = ["opportunity_id", "account", "created_date", "close_date", "status", "amount", "currency", "segment", "type",
       "sourced_by", "original_sourced_by", "channel", "campaign", "notes"]
HH = ["opportunity_id", "field", "old_value", "new_value", "changed_at", "changed_by"]
SH = ["month", "function", "channel", "segment", "category", "amount", "currency"]
LH = ["lead_id", "account", "channel", "created_at", "mql_at", "accepted_at", "rejected_at", "rejection_reason",
      "score", "opportunity_id"]
CONFIG = {"currency": "USD", "gross_margin": 0.8, "spend_includes_sbc": False,
          "sourced_by_map": {"Marketing": "marketing", "SDR": "sdr", "AE": "ae", "Partner": "partner"},
          "payback_targets": {"smb": 12, "mid-market": 18, "enterprise": 24}}
PERIOD = ["2025-12", "2026-01", "2026-02", "2026-03", "2026-04", "2026-05", "2026-06", "2026-07", "2026-08",
          "2026-09", "2026-10", "2026-11"]


def opp(oid, created, close, status, amount, src, orig=None, seg="Mid-market", typ="new business",
        channel="Webinar"):
    return [oid, f"Acct {oid}", created, close, status, str(amount), "USD", seg, typ, src,
            orig if orig is not None else src, channel, "", ""]


def cmd(*opt):
    flags = {"source_history": "--history", "spend": "--spend", "leads": "--leads"}
    c = "{py} {skill}/scripts/marketing_performance.py --opportunities {input}/opportunities.csv"
    for o in opt:
        c += f" {flags[o]} {{input}}/{o}.csv"
    return c + " --config {input}/config.json --as-of " + AS_OF + " --out {out}"


def line(*parts):
    return "(?m)^" + "".join(f"(?=[^\\n]*{p})" for p in parts) + "[^\\n]*$"


def base_opps(prefix="OPP-9", n=8):
    """n plain new-business opportunities created in the period, sourced at creation, mixed sources."""
    srcs = ["Marketing", "SDR", "AE", "Marketing"]
    return [opp(f"{prefix}{i:02d}", f"{PERIOD[i % 12]}-08", f"{PERIOD[(i + 3) % 12]}-20" if i % 3 else "",
                "won" if i % 3 == 1 else ("lost" if i % 3 == 2 else "open"), 50000, srcs[i % 4]) for i in range(n)]


def payback_book(smb_spend, ent_spend):
    """Constant monthly spend per segment (half marketing, half sales) from 2025-04, and one 75,000 new-business
    deal won per segment per month from 2025-07, so every full quarter (S&M lagged one quarter) and the trailing
    window give the same payback."""
    spend_months = ["2025-%02d" % m for m in range(4, 13)] + PERIOD[1:]
    deal_months = ["2025-%02d" % m for m in range(7, 13)] + PERIOD[1:]
    spend = [SH]
    for m in spend_months:
        for seg, amt in (("SMB", smb_spend), ("Enterprise", ent_spend)):
            spend.append([m, "marketing", "Mixed", seg, "programmes", str(amt // 2), "USD"])
            spend.append([m, "sales", "", seg, "people", str(amt // 2), "USD"])
    opps = [OPH]
    k = 0
    for m in deal_months:
        for seg in ("SMB", "Enterprise"):
            k += 1
            opps.append(opp(f"OPP-P{k:03d}", f"{m}-01", f"{m}-15", "won", 75000,
                            "Marketing" if k % 2 else "SDR", seg=seg))
    return opps, spend


SPS = {"page": "metrics/sourced-pipeline-share.md", "sources": ["gitmops", "hsattr"]}
PCD = {"page": "failure-modes/pipeline-credit-disputed.md", "sources": ["gitmops", "hsattr"]}
CAC = {"page": "metrics/cac-payback-period.md", "sources": ["bvp100", "sacksm", "bmkr"]}
MLV = {"page": "failure-modes/marketing-measured-on-lead-volume.md", "sources": ["ebsta"]}


def build():
    n = 0
    # MP-01: sourced-by changed 40 days after creation on a won deal
    opps = base_opps() + [
        opp("OPP-1001", "2026-03-02", "2026-06-15", "won", 120000, "Marketing", orig="SDR"),
        opp("OPP-1002", "2026-03-05", "2026-07-10", "won", 80000, "SDR", orig="SDR"),
        opp("OPP-1003", "2026-04-01", "2026-08-12", "won", 60000, "Marketing", orig="Marketing", channel="Event")]
    hist = [HH, ["OPP-1001", "sourced_by", "SDR", "Marketing", "2026-04-11T10:00:00Z", "user-7"],
            ["OPP-1002", "sourced_by", "", "SDR", "2026-03-05T09:05:00Z", "user-3"],
            ["OPP-1003", "channel", "Webinar", "Event", "2026-05-20T10:00:00Z", "user-4"]]
    write_case("MP-01-sourced-by-changed-after-creation", SKILL,
               "A won deal's sourced-by moved from SDR to Marketing 40 days after creation", cmd("source_history"),
               {"opportunities.csv": [OPH] + opps, "source_history.csv": hist, "config.json": CONFIG}, {
        "kind": "target", "polarity": "flag",
        "expected": "OPP-1001 (won; sourced-by SDR at creation 2026-03-02, changed to Marketing on 2026-04-11) is "
                    "flagged as a credit change after creation, and its credit stays with SDR. OPP-1002 (set on the "
                    "creation day) and OPP-1003 (only the channel changed) are not flagged.",
        "derivation": "metrics/sourced-pipeline-share.md: 'The sourced-by value is set when the record is created' "
                      "[^gitmops]; numerator by sourced-by value; channel is 'a separate field and a separate cut'. "
                      "failure-modes/pipeline-credit-disputed.md, How to check: count opportunities whose source was "
                      "'changed after creation'; fix: sourced-by 'locked at creation'.",
        "notes": "Plumbing fix after the first run: the command pointed --history at history.csv; the input file is source_history.csv.",
        "wiki": [SPS, PCD], "gap_p0": None,
        "weak": "The lock-at-creation rule is footnoted unsourced on the failure-mode page; the set-at-creation "
                "practice is sourced (gitmops).",
        "checks": [{"type": "exit", "op": "eq", "value": 0},
                   {"type": "json", "file": "marketing_summary.json", "path": "findings", "op": "contains",
                    "value": "OPP-1001"},
                   {"type": "json", "file": "marketing_summary.json", "path": "findings", "op": "not_contains",
                    "value": "OPP-1002"},
                   {"type": "json", "file": "marketing_summary.json", "path": "findings", "op": "not_contains",
                    "value": "OPP-1003"}]})
    n += 1

    # MP-02: sourced share by value, renewals out
    opps = []
    k = 0
    for src, cnt in (("Marketing", 4), ("SDR", 3), ("AE", 2), ("Partner", 1)):
        for _ in range(cnt):
            k += 1
            opps.append(opp(f"OPP-2{k:03d}", f"{PERIOD[k]}-10", "", "open", 100000, src))
    opps.append(opp("OPP-2900", "2026-05-10", "", "open", 500000, "AE", typ="renewal"))
    write_case("MP-02-sourced-share-renewals-out", SKILL,
               "Ten new-business opportunities and one large renewal created in the period", cmd(),
               {"opportunities.csv": [OPH] + opps, "config.json": CONFIG}, {
        "kind": "target", "polarity": "value",
        "expected": "Marketing-sourced share = 400,000 / 1,000,000 = 40% by value (4 of 10 by count); SDR 30%, AE "
                    "20%, partner 10%; the shares add to 100%. The 500,000 renewal is left out (with it marketing "
                    "would be 26.7%).",
        "derivation": "metrics/sourced-pipeline-share.md, Formula: value with that sourced-by value / value of all "
                      "opportunities created in the period; 'Excluded: renewals'; 'Report value and count'. "
                      "Pitfall: influence counted as sourcing makes shares add up to more than 100% [^hsattr].",
        "wiki": [SPS], "gap_p0": None,
        "weak": "The renewal exclusion and the formula lines carry no footnote on the metric page; checked by "
                "regex on the CSV row.",
        "checks": [{"type": "exit", "op": "eq", "value": 0},
                   {"type": "text", "file": "sourced_pipeline.csv", "regex": line("marketing", r"\b(40(\.0+)?|0\.40?)\b"),
                    "op": "present"}]})
    n += 1

    # MP-03 (lens: segment): SMB over its 12-month target, enterprise inside its 24
    opps, spend = payback_book(85000, 100000)
    write_case("MP-03-lens-payback-by-segment", SKILL,
               "CAC payback 17 months for SMB and 20 months for enterprise", cmd("spend"),
               {"opportunities.csv": opps, "spend.csv": spend, "config.json": CONFIG}, {
        "kind": "lens", "polarity": "flag",
        "expected": "SMB payback = 255,000 S&M (previous quarter) / (225,000 new ARR x 0.8) x 12 = 17.0 months, over "
                    "the 12-month SMB target: flagged. Enterprise = 300,000 / 180,000 x 12 = 20.0 months, inside the "
                    "24-month enterprise target: not flagged.",
        "derivation": "metrics/cac-payback-period.md, Formula: 'previous-quarter S&M / (net new ARR in the quarter x "
                      "gross margin) x 12' [^cjcomps]; survey version on new-customer ARR [^bmkr]; 'Payback is "
                      "computed on gross profit' [^sacksm]; Benchmarks: 'under 12 months SMB, 18 mid-market, 24 "
                      "enterprise' [^bvp100: Bessemer, 'Scaling to $100 Million']; 'reported by segment against the "
                      "segment's target' [^bvp100].",
        "wiki": [CAC], "gap_p0": None,
        "checks": [{"type": "exit", "op": "eq", "value": 0},
                   {"type": "text", "file": "cac_payback.csv", "regex": line("smb", r"\b17(\.0+)?\b"),
                    "op": "present"},
                   {"type": "text", "file": "cac_payback.csv", "regex": line("enterprise", r"\b20(\.0+)?\b"),
                    "op": "present"},
                   {"type": "json", "file": "marketing_summary.json", "path": "findings", "op": "contains",
                    "value": "smb"}]})
    n += 1

    # MP-04: the channel with the most leads ranks last on quality
    opps, leads = [], [LH]
    spec = {"Paid social": (12, 3, 20000, 90, 300), "Partner referral": (12, 8, 60000, 45, 20),
            "Organic search": (12, 6, 40000, 60, 80)}
    import datetime as dt
    k = 0
    for ch, (closed, won, val, cyc, nleads) in spec.items():
        for i in range(closed):
            k += 1
            created = dt.date(2026, 1, 5) + dt.timedelta(days=7 * (i % 20))
            close = created + dt.timedelta(days=cyc)
            opps.append(opp(f"OPP-4{k:03d}", created.isoformat(), close.isoformat(), "won" if i < won else "lost",
                            val, "Marketing", channel=ch))
        for i in range(nleads):
            d = dt.date(2026, 1, 5) + dt.timedelta(days=i % 300)
            leads.append([f"LD-{ch[:2].upper()}{i:03d}", "", ch, d.isoformat(), d.isoformat(),
                          (d + dt.timedelta(days=1)).isoformat(), "", "", "60", ""])
    write_case("MP-04-channels-on-quality-not-volume", SKILL,
               "Paid social brings 300 leads, partner referral 20; partner wins twice as often at three times the value",
               cmd("leads"), {"opportunities.csv": [OPH] + opps, "leads.csv": leads, "config.json": CONFIG}, {
        "kind": "target", "polarity": "value",
        "expected": "Channel index (win rate x average won value / median won cycle): partner referral 0.667 x 60,000 "
                    "/ 45 = 889, organic search 0.5 x 40,000 / 60 = 333, paid social 0.25 x 20,000 / 90 = 56. Paid "
                    "social ranks last although it has the most leads (300); partner referral ranks first.",
        "derivation": "failure-modes/marketing-measured-on-lead-volume.md: 'Judge channels on win rate and contract "
                      "value as well as volume' [^ebsta]; Signal: 'channels with the most leads showing the lowest "
                      "win rates' [^ebsta]; metrics/sourced-pipeline-share.md: channel efficiency '(win rate x ACV) "
                      "/ cycle' [^ebsta].",
        "wiki": [MLV, {"page": "metrics/sourced-pipeline-share.md", "sources": ["ebsta"]}], "gap_p0": None,
        "checks": [{"type": "exit", "op": "eq", "value": 0},
                   {"type": "csv_value", "file": "channels.csv", "where": {"channel": "Paid social"}, "column": "rank",
                    "op": "eq", "value": 3},
                   {"type": "csv_value", "file": "channels.csv", "where": {"channel": "Partner referral"},
                    "column": "rank", "op": "eq", "value": 1}]})
    n += 1

    # MP-05: clean control
    opps, spend = payback_book(50000, 100000)
    write_case("MP-05-clean-control", SKILL,
               "Sourced-by set at creation, SMB payback 10 months, enterprise 20", cmd("spend"),
               {"opportunities.csv": opps, "spend.csv": spend, "config.json": CONFIG}, {
        "kind": "control", "polarity": "noflag",
        "expected": "No high or medium finding: sourced-by never changes, SMB payback = 150,000 / 180,000 x 12 = 10 "
                    "months (inside 12), enterprise 20 months (inside 24).",
        "derivation": "metrics/cac-payback-period.md: targets 12 / 18 / 24 months by segment [^bvp100], on gross "
                      "profit [^sacksm]; metrics/sourced-pipeline-share.md: sourced-by set at creation [^gitmops].",
        "wiki": [CAC, SPS], "gap_p0": None,
        "checks": [{"type": "exit", "op": "eq", "value": 0},
                   {"type": "json", "file": "marketing_summary.json", "path": "findings", "op": "not_contains",
                    "value": '"severity": "high"'},
                   {"type": "json", "file": "marketing_summary.json", "path": "findings", "op": "not_contains",
                    "value": '"severity": "medium"'}]})
    n += 1
    return n
