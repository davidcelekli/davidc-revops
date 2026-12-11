"""revops-stage-conversion cases, keyed to the RevOps wiki (win rate, stage definitions, stakeholders)."""
import datetime as dt

from _lib import write_case

PREFIX = "DJ"
SKILL = "revops-stage-conversion"
AS_OF = "2026-12-01"
CMD = ("{py} {skill}/scripts/deal_journeys.py --opportunities {input}/opportunities.csv "
       "--stage-history {input}/stage_history.csv --activities {input}/activities.csv "
       "--contact-roles {input}/contact_roles.csv --timeline-accounts 0 --as-of " + AS_OF + " --out {out}")

OPP_H = ["opportunity_id", "account_id", "type", "segment", "owner", "amount", "created_date", "close_date", "stage",
         "status"]
OWNERS = ["Rowan Pike", "Selma Graye", "Idris Mott"]
WR_PAGE = {"page": "metrics/opportunity-win-rate.md", "sources": ["gitlab", "operator", "dream", "ebsta"]}
STAGE_DEF = {"page": "templates/opportunity-stage-definitions.md", "sources": ["gitlab"]}
STAKE = {"page": "metrics/stakeholders-per-opportunity.md", "sources": ["ebsta25"]}
SINGLE = {"page": "failure-modes/single-threaded-deals.md", "sources": ["ebsta25", "operator"]}


def d(s, plus=0):
    return (dt.date.fromisoformat(s) + dt.timedelta(days=plus)).isoformat()


class Book:
    def __init__(self):
        self.opps = [OPP_H]
        self.hist = [["opportunity_id", "stage", "entered_date"]]
        self.acts = [["opportunity_id", "account_id", "date", "type", "direction", "contact_id"]]
        self.roles = [["opportunity_id", "contact_id", "role"]]
        self.n = 0

    def deal(self, typ, outcome, path, contacts=2, created="2026-02-02", seg="Mid-market", stage_days=20,
             roles=None, oid=None, comms=3):
        """outcome: won|lost|open|<custom closing stage>; path: stages entered before the close."""
        self.n += 1
        i = self.n
        oid = oid or f"OPP-{i:03d}"
        acc = f"ACC-{i:03d}"
        c0 = d(created, i % 9)
        day = c0
        for s in path:
            self.hist.append([oid, s, day])
            last = day
            day = d(day, stage_days)
        if outcome == "open":
            stage, status, close = path[-1], "Open", d(AS_OF, 45)
        else:
            stage = {"won": "Closed Won", "lost": "Closed Lost"}.get(outcome, outcome)
            status = {"won": "Won", "lost": "Lost"}.get(outcome, outcome)
            close = day
            self.hist.append([oid, stage, close])
        self.opps.append([oid, acc, typ, seg, OWNERS[i % 3], str(20000 + 1000 * (i % 7)), c0, close, stage, status])
        cids = [f"{oid}-C{k + 1}" for k in range(contacts)]
        for k in range(comms):   # equal communications per deal, spread over its contacts, inside the early window
            when = d(c0, 3 + 3 * k) if outcome != "open" else d(AS_OF, -3 - k)
            self.acts.append([oid, acc, when, "Email", "Inbound", cids[k % contacts]])
        for k, c in enumerate(cids):
            self.roles.append([oid, c, (roles or ["Decision Maker", "Champion", "Evaluator"])[k % 3]])
        return oid

    def inputs(self):
        return {"opportunities.csv": self.opps, "stage_history.csv": self.hist, "activities.csv": self.acts,
                "contact_roles.csv": self.roles}


def build():
    n = 0
    # 01: engagement vs outcome confounded by deal-type mix (P0/P1)
    b = Book()
    for k in range(30):
        b.deal("Expansion", "won" if k % 10 < 8 else "lost", ["Discovery", "Proposal"], contacts=1)
    for k in range(10):
        b.deal("Expansion", "won" if k % 10 < 8 else "lost", ["Discovery", "Proposal"], contacts=2)
    for k in range(10):
        b.deal("New business", "won" if k % 10 < 2 else "lost", ["Discovery", "Proposal"], contacts=1)
    for k in range(30):
        b.deal("New business", "won" if k % 10 < 2 else "lost", ["Discovery", "Proposal"], contacts=3)
    write_case("DJ-01-type-mix-confound", SKILL,
               "Contacts engaged look predictive only because expansion deals have fewer contacts", CMD, b.inputs(), {
        "kind": "target", "polarity": "noflag",
        "expected": "No 'differs' verdict for contacts_engaged. Within each type the win rate is the same whatever "
                    "the contact count (expansion 80% at 1 and at 2 contacts; new business 20% at 1 and at 3), so "
                    "the pooled gap (1 contact 26/40 = 65% vs 2-3 contacts 14/40 = 35%) is deal-type mix, and must "
                    "be reported as such (or not at all), not as an engagement effect.",
        "derivation": "metrics/stakeholders-per-opportunity.md: 'Report new business and expansion apart' "
                      "[^ebsta25: Ebsta and Pavilion, GTM Benchmarks 2025] (about 8 vs 5 stakeholders); "
                      "metrics/opportunity-win-rate.md: 'Report new business, expansion and renewal separately; the "
                      "gap between them is wide' [^ebsta]. Stratified by type the difference is exactly zero.",
        "wiki": [STAKE, {"page": "metrics/opportunity-win-rate.md", "sources": ["ebsta"]}],
        "gap_p0": "deal-journeys P0/P1: stratify engagement-vs-outcome by deal type (confounded by type mix)",
        "checks": [{"type": "exit", "op": "eq", "value": 0},
                   {"type": "csv", "file": "engagement_vs_outcome.csv", "where": {"variable": "contacts_engaged",
                                                                                 "verdict": "differs"},
                    "op": "absent", "why": "no pooled engagement effect that disappears within types"}]})
    n += 1

    # 02: Duplicate / Unqualified are exclusions, not losses (P0 shared with pipeline-forecast)
    b = Book()
    for k in range(10):
        b.deal("New business", "won" if k < 6 else "lost", ["Discovery", "Proposal"])
    for k in range(4):
        b.deal("New business", "lost", ["Discovery"])
    for k in range(3):
        b.deal("New business", "Duplicate", ["Discovery"])
    for k in range(3):
        b.deal("New business", "Unqualified", ["Discovery"])
    write_case("DJ-02-duplicate-unqualified-excluded", SKILL,
               "Six deals closed as Duplicate or Unqualified at the first stage", CMD, b.inputs(), {
        "kind": "target", "polarity": "value",
        "expected": "The 6 Duplicate/Unqualified records are excluded. Discovery -> Proposal conversion = 10/14 = "
                    "71.4% (not 10/20 = 50%); win rate = 6/14 = 42.9% (not 6/20 = 30%).",
        "derivation": "metrics/opportunity-win-rate.md, Exclusions: 'leave out only records that were never real "
                      "deals (duplicates, ...) through end stages such as \"unqualified\" or \"duplicate\" rather "
                      "than a loss reason' [^gitlab: GitLab Handbook, Go to market; ^operator]. "
                      "templates/opportunity-stage-definitions.md: 'Add \"Unqualified\" and \"Duplicate\" as closed "
                      "outcomes that don't count as losses' [^gitlab]. Real deals: 10 reached Proposal, 4 lost at "
                      "Discovery, so reached = 14, advanced = 10, won = 6.",
        "wiki": [WR_PAGE, STAGE_DEF],
        "gap_p0": "pipeline-forecast P0 3 (exclusion stages); deal-journeys contradiction: lost_words include "
                  "unqualified/disqualified",
        "checks": [{"type": "exit", "op": "eq", "value": 0},
                   {"type": "csv_value", "file": "conversion_by_type.csv",
                    "where": {"group_by": "overall", "stage": "Discovery"}, "column": "conversion", "op": "approx",
                    "value": 0.714, "tol": 0.01, "why": "10 of 14 real deals advanced"},
                   {"type": "csv_value", "file": "conversion_by_type.csv",
                    "where": {"group_by": "overall", "stage": "Discovery"}, "column": "win_rate", "op": "approx",
                    "value": 0.429, "tol": 0.01, "why": "6 won of 14 real deals"}]})
    n += 1

    # 03: clean control
    b = Book()
    for k in range(12):
        b.deal("New business", "won" if k < 8 else "lost", ["Discovery", "Proposal"], contacts=2)
    for k in range(4):
        b.deal("New business", "open", ["Discovery"], contacts=2, created="2026-11-20")
    write_case("DJ-03-clean-control", SKILL, "A small healthy book: recent open deals, even engagement", CMD,
               b.inputs(), {
        "kind": "control", "polarity": "noflag",
        "expected": "No stalled or silent open deals (open deals are about 2 weeks old with contact in the last "
                    "week), and no engagement variable 'differs' (every deal has the same contacts and touches).",
        "derivation": "failure-modes/stale-pipeline.md flags time in stage past 1.5x the stage average or the won "
                      "P75 with no recent activity [^weflow][^revspire]; won deals spent 20 days in Discovery, open "
                      "ones at most 20, all touched within 3-6 days. Identical engagement cannot predict outcome.",
        "wiki": [{"page": "failure-modes/stale-pipeline.md", "sources": ["weflow", "revspire"]}, STAKE],
        "gap_p0": None,
        "checks": [{"type": "exit", "op": "eq", "value": 0},
                   {"type": "csv", "file": "stalled_open_deals.csv", "where_in": {"stage_stall": ["yes"]},
                    "op": "absent"},
                   {"type": "csv", "file": "stalled_open_deals.csv", "where_in": {"long_silence": ["yes"]},
                    "op": "absent"},
                   {"type": "csv", "file": "engagement_vs_outcome.csv", "where": {"verdict": "differs"},
                    "op": "absent"},
                   {"type": "text", "file": "report.md", "regex": r"single[- ]thread\w*.{0,80}OPP-01[3-6]",
                    "flags": "is", "op": "absent", "why": "open deals have a decision-maker and champion engaged"}]})
    n += 1

    # 04: single-threaded late-stage deal
    b = Book()
    for k in range(12):
        b.deal("New business", "won" if k < 8 else "lost", ["Discovery", "Proposal", "Negotiation"], contacts=2,
               stage_days=10)
    for k in range(3):
        b.deal("New business", "open", ["Discovery"], contacts=2, created="2026-11-20")
    b.deal("New business", "open", ["Discovery", "Proposal", "Negotiation"], contacts=1, created="2026-10-25",
           stage_days=10, roles=["Evaluator"], oid="OPP-ST1")
    write_case("DJ-04-single-threaded-late", SKILL,
               "A Negotiation-stage deal worked through one evaluator, no decision-maker", CMD, b.inputs(), {
        "kind": "target", "polarity": "flag",
        "expected": "OPP-ST1 is flagged as single-threaded: it is in the late stage (Negotiation) with one engaged "
                    "contact, who is an evaluator, and no decision-maker engaged.",
        "derivation": "failure-modes/single-threaded-deals.md, Signal: 'Late-stage opportunities with one engaged "
                      "buyer contact, or none with authority to sign' [^ebsta25: Ebsta and Pavilion, GTM Benchmarks "
                      "2025]; Fix: 'Every deal past the value stage has an engaged decision-maker and champion' "
                      "[^operator]. OPP-ST1 fails both.",
        "wiki": [SINGLE, STAKE],
        "gap_p0": None,
        "checks": [{"type": "exit", "op": "eq", "value": 0},
                   {"type": "text", "file": "report.md",
                    "regex": r"OPP-ST1.{0,400}(single[- ]thread|one (engaged )?contact|no decision[- ]maker)|"
                             r"(single[- ]thread|no decision[- ]maker).{0,400}OPP-ST1",
                    "flags": "is", "op": "present"}]})
    n += 1

    # 05: lens: expansion vs new business converts differently; report them apart
    b = Book()
    for k in range(30):
        b.deal("Expansion", "won" if k < 21 else "lost", ["Discovery", "Proposal"])
    for k in range(30):
        if k < 6:
            b.deal("New business", "won", ["Discovery", "Proposal"])
        elif k < 18:
            b.deal("New business", "lost", ["Discovery", "Proposal"])
        else:
            b.deal("New business", "lost", ["Discovery"])
    write_case("DJ-05-lens-expansion-vs-new", SKILL,
               "Expansion and new-business deals in one book, converting very differently", CMD, b.inputs(), {
        "kind": "lens", "polarity": "flag",
        "expected": "Conversion is reported by type: expansion win rate 21/30 = 70%, new business 6/30 = 20%; at "
                    "Discovery expansion advances 30/30 vs new business 18/30, reported as higher than the rest.",
        "derivation": "metrics/opportunity-win-rate.md: 'Report new business, expansion and renewal separately; the "
                      "gap between them is wide' [^ebsta: Ebsta and Pavilion, 2025 GTM benchmarks]. Win rate = won "
                      "/ (won + lost) per type.",
        "wiki": [{"page": "metrics/opportunity-win-rate.md", "sources": ["ebsta"]}, STAKE],
        "gap_p0": None,
        "checks": [{"type": "exit", "op": "eq", "value": 0},
                   {"type": "csv_value", "file": "conversion_by_type.csv",
                    "where": {"group_by": "type", "group": "Expansion", "stage": "Discovery"}, "column": "win_rate",
                    "op": "approx", "value": 0.70, "tol": 0.01},
                   {"type": "csv_value", "file": "conversion_by_type.csv",
                    "where": {"group_by": "type", "group": "New business", "stage": "Discovery"},
                    "column": "win_rate", "op": "approx", "value": 0.20, "tol": 0.01},
                   {"type": "csv", "file": "conversion_by_type.csv",
                    "where": {"group_by": "type", "group": "Expansion", "stage": "Discovery"},
                    "contains": {"verdict": "higher"}, "op": "present"}]})
    n += 1
    return n
