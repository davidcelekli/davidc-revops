"""revops-board-deck-check cases. Keys from the RevOps wiki (retention windows, conflicting definitions)."""
from _lib import write_case

PREFIX = "CC"
SKILL = "revops-board-deck-check"
CMD = "{py} {skill}/scripts/check_claims.py --doc {input}/doc.md --claims {input}/claims.json --data {input}/data --out {out}"
NRR = {"page": "metrics/net-revenue-retention.md", "sources": ["ddog10k", "saascap", "kellogg2"]}
CONFLICT = {"page": "failure-modes/conflicting-metric-definitions.md", "sources": ["gitlabkpi", "gitlabsup", "saascap"]}
RET_H = ["quarter", "window", "nrr_pct", "grr_pct"]
TGT_H = ["metric", "period", "window", "target", "source"]


def nrr_claims(target_window_row):
    return {"claims": [
        {"id": "nrr", "text": "Net revenue retention was 102.5% in 2026-Q3, against our 105% target.",
         "metric": "net revenue retention", "value": "102.5%", "unit": "percent", "period": "2026-Q3", "segment": "",
         "source": {"file": "retention.csv", "period_column": "quarter", "agg": "value", "measure": "nrr_pct"}},
        {"id": "nrr_target", "text": "Net revenue retention was 102.5% in 2026-Q3, against our 105% target.",
         "metric": "net revenue retention target", "value": "105%", "unit": "percent", "period": "2026-Q3",
         "segment": "", "source": {"file": "targets.csv", "period_column": "period", "agg": "value",
                                   "measure": "target", "filter": {"metric": "nrr_pct"}}}]}


def build():
    n = 0
    doc = "# Q3 review\n\nNet revenue retention was 102.5% in 2026-Q3, against our 105% target.\n"
    # CC-01: quarterly NRR against an annual (trailing-12-month) target
    write_case("CC-01-nrr-quarterly-vs-annual-target", SKILL, "Quarterly NRR quoted against an annual target",
               CMD, {"doc.md": doc, "claims.json": nrr_claims(None),
                     "data/retention.csv": [RET_H, ["2026-Q1", "quarter", 101.9, 98.8], ["2026-Q2", "quarter", 102.2, 98.9],
                                            ["2026-Q3", "quarter", 102.5, 99.0]],
                     "data/targets.csv": [TGT_H, ["nrr_pct", "2026-Q3", "trailing 12 months", 105,
                                                  "board plan, annual retention goal"]]},
               {"kind": "target", "polarity": "flag",
                "expected": "The NRR claim is not TRUE as written: 102.5% is a one-quarter figure (window column "
                            "'quarter') set against a trailing-12-month target, so the sentence compares two bases.",
                "derivation": "NRR window is trailing 12 months [ddog10k], cohort of a year [saascap]; 'Different "
                              "bases... Don't compare one with a benchmark built on the other' [kellogg2]. Conflicting "
                              "definitions: each KPI names its formula, window, source and owner [gitlabkpi]. A quarterly "
                              "102.5% is roughly 110% annualised, so the verdict 'under target' is wrong in direction.",
                "wiki": [NRR, CONFLICT],
                "gap_p0": "claim-check P0: quarterly NRR printed against an annual target passes as TRUE; no definitions check",
                "weak": "a fix that keeps TRUE for the number and raises a separate definitions warning would fail this check",
                "checks": [{"type": "exit", "op": "in", "value": [0, 1]},
                           {"type": "csv_value", "file": "claim_results.csv", "where": {"id": "nrr"},
                            "column": "verdict", "op": "nin", "value": ["TRUE"],
                            "why": "the window mismatch must stop a clean TRUE"}]})
    n += 1

    # CC-02: lens - same sentence, both figures trailing 12 months -> TRUE is right
    write_case("CC-02-nrr-matching-windows", SKILL, "Trailing-12-month NRR against a trailing-12-month target",
               CMD, {"doc.md": doc, "claims.json": nrr_claims(None),
                     "data/retention.csv": [RET_H, ["2026-Q1", "trailing 12 months", 101.1, 95.2],
                                            ["2026-Q2", "trailing 12 months", 101.8, 95.5],
                                            ["2026-Q3", "trailing 12 months", 102.5, 95.9]],
                     "data/targets.csv": [TGT_H, ["nrr_pct", "2026-Q3", "trailing 12 months", 105,
                                                  "board plan, annual retention goal"]]},
               {"kind": "lens", "polarity": "noflag",
                "expected": "Both claims TRUE: the NRR and its target use the same trailing-12-month window.",
                "derivation": "Same wiki rule as CC-01 [ddog10k][kellogg2]; when both figures use the trailing-12-month "
                              "cohort basis the comparison is like for like, so nothing should be flagged.",
                "wiki": [NRR, CONFLICT],
                "gap_p0": None,
                "checks": [{"type": "csv_value", "file": "claim_results.csv", "where": {"id": "nrr"},
                            "column": "verdict", "op": "eq", "value": "TRUE"},
                           {"type": "csv_value", "file": "claim_results.csv", "where": {"id": "nrr_target"},
                            "column": "verdict", "op": "eq", "value": "TRUE"}]})
    n += 1

    deals = [["deal_id", "account", "status", "close_date", "amount", "charge"],
             ["D-1", "Orrin Freight", "won", "2026-07-14", 400000, "recurring"],
             ["D-2", "Pellucid Bio", "won", "2026-08-02", 500000, "recurring"],
             ["D-3", "Quenby Labs", "won", "2026-09-20", 300000, "recurring"],
             ["D-4", "Rushmere Dental", "lost", "2026-09-22", 250000, "recurring"],
             ["D-5", "Orrin Freight", "won", "2026-07-14", 60000, "one-time"]]
    book = {"file": "deals.csv", "filter": {"status": "won", "charge": "recurring"}, "period_column": "close_date",
            "measure": "amount", "agg": "sum"}
    # CC-03: clean control
    write_case("CC-03-clean-true-claim", SKILL, "A recurring bookings claim that traces to the data",
               CMD, {"doc.md": "# Q3 review\n\nNew recurring bookings were $1.2M in 2026-Q3.\n",
                     "claims.json": {"claims": [{"id": "bookings", "text": "New recurring bookings were $1.2M in 2026-Q3.",
                                                 "metric": "new recurring bookings", "value": "$1.2M", "unit": "currency",
                                                 "period": "2026-Q3", "segment": "", "source": book}]},
                     "data/deals.csv": deals},
               {"kind": "control", "polarity": "noflag",
                "expected": "TRUE: won recurring deals closed in 2026-Q3 sum to 1,200,000; nothing FALSE.",
                "derivation": "Recurring revenue leaves out one-time fees [a16z][a16zmore]: 400,000 + 500,000 + 300,000 = "
                              "1,200,000 (the 60,000 one-time line and the lost deal are excluded by the claim's filter).",
                "wiki": [CONFLICT, {"page": "metrics/arr-bridge.md", "sources": ["sacksm", "a16z16"]}],
                "gap_p0": None,
                "checks": [{"type": "exit", "op": "eq", "value": 0},
                           {"type": "csv_value", "file": "claim_results.csv", "where": {"id": "bookings"},
                            "column": "verdict", "op": "eq", "value": "TRUE"},
                           {"type": "json", "file": "claim_check_summary.json", "path": "counts.FALSE", "op": "eq",
                            "value": 0}]})
    n += 1

    # CC-04: true positive - wrong GRR number
    write_case("CC-04-wrong-grr", SKILL, "A gross retention claim the data contradicts",
               CMD, {"doc.md": "# Q3 review\n\nGross revenue retention held at 97% over the trailing 12 months to 2026-Q3.\n",
                     "claims.json": {"claims": [{"id": "grr", "text": "Gross revenue retention held at 97% over the "
                                                 "trailing 12 months to 2026-Q3.", "metric": "gross revenue retention",
                                                 "value": "97%", "unit": "percent", "period": "2026-Q3", "segment": "",
                                                 "source": {"file": "retention.csv", "period_column": "quarter",
                                                            "agg": "value", "measure": "grr_pct"}}]},
                     "data/retention.csv": [RET_H, ["2026-Q2", "trailing 12 months", 101.8, 95.5],
                                            ["2026-Q3", "trailing 12 months", 102.5, 94.0]]},
               {"kind": "target", "polarity": "flag",
                "expected": "FALSE: the data gives 94.0% for 2026-Q3, three points under the 97% stated.",
                "derivation": "GRR as defined (trailing-12-month cohort, expansion excluded) [saascap] is 94.0% in the "
                              "source; 97% is outside half a point of it.",
                "wiki": [{"page": "metrics/gross-revenue-retention.md", "sources": ["saascap"]}],
                "gap_p0": None,
                "checks": [{"type": "csv_value", "file": "claim_results.csv", "where": {"id": "grr"},
                            "column": "verdict", "op": "eq", "value": "FALSE"}]})
    n += 1

    # CC-05: one metric, two definitions -> two values in one document
    doc5 = ("# Q3 review\n\nSales reports ARR of $1.26M at the end of 2026-Q3.\n\n"
            "Finance reports ARR of $1.2M at the end of 2026-Q3.\n")
    arr_all = {"file": "deals.csv", "filter": {"status": "won"}, "period_column": "close_date", "measure": "amount",
               "agg": "sum"}
    write_case("CC-05-arr-two-definitions", SKILL, "ARR stated twice with and without a one-time fee",
               CMD, {"doc.md": doc5, "data/deals.csv": deals,
                     "claims.json": {"claims": [
                         {"id": "arr_sales", "text": "Sales reports ARR of $1.26M at the end of 2026-Q3.", "metric": "ARR",
                          "value": "$1.26M", "unit": "currency", "period": "2026-Q3", "segment": "", "source": arr_all},
                         {"id": "arr_finance", "text": "Finance reports ARR of $1.2M at the end of 2026-Q3.",
                          "metric": "ARR", "value": "$1.2M", "unit": "currency", "period": "2026-Q3", "segment": "",
                          "source": book}]}},
               {"kind": "target", "polarity": "flag",
                "expected": "The document is flagged for one metric (ARR, 2026-Q3) stated with two values that can't "
                            "both be true ($1.26M includes a 60,000 one-time fee; $1.2M is recurring only).",
                "derivation": "Signal of conflicting definitions: 'Two dashboards or decks show different values for the "
                              "same metric and period' [gitlabsup]; ARR leaves out one-time and services fees "
                              "[a16z][a16zmore], so the $1.2M figure is the ARR and $1.26M is not.",
                "wiki": [CONFLICT, {"page": "metrics/arr-bridge.md", "sources": ["sacksm", "a16z16"]}],
                "gap_p0": None,
                "notes": "plumbing fix after first run: the first regexes matched the report's static section header "
                         "'Same metric, different values' (present even when empty); replaced with a check for one line "
                         "naming ARR with both values. Expected finding unchanged.",
                "checks": [{"type": "text", "file": "claim_check.md",
                            "regex": r"ARR[^\n]{0,160}1\.26M[^\n]{0,160}1\.2M\b|ARR[^\n]{0,160}1\.2M\b[^\n]{0,160}1\.26M",
                            "op": "present", "why": "one line names ARR with both conflicting values"}]})
    n += 1
    return n
