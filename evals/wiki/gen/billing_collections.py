"""revops-billing-collections cases (round 2), keyed to the RevOps wiki: overdue invoices without owner or chase,
unbilled overage, hybrid arrears overage (lens), seat schedule gap (lens), clean control."""
from _lib import write_case

PREFIX = "BC"
SKILL = "revops-billing-collections"
AS_OF = "2026-12-01"

IH = ["invoice_id", "account", "contract_id", "invoice_date", "due_date", "period_start", "period_end", "amount",
      "currency", "type", "charge_type", "status", "payment_method", "credits_invoice_id", "units", "unit_rate",
      "owner", "dispute", "notes"]
CH = ["contract_id", "account", "deal_id", "start_date", "end_date", "term_months", "annual_value", "commitment",
      "commitment_period", "unit_rate", "overage_rate", "billing_frequency", "payment_terms", "currency",
      "cancellable", "rollover", "pricing_model"]
UH = ["contract_id", "month", "metric", "quantity"]
XH = ["invoice_id", "date", "action", "owner"]
PH = ["payment_id", "invoice_id", "payment_date", "amount", "currency", "payment_method"]


def add_days(d, n):
    import datetime as dt
    return (dt.date.fromisoformat(d) + dt.timedelta(days=n)).isoformat()


def inv(iid, acct, cid, date, amount, charge="recurring", status="paid", period=None, owner="ar-team",
        units="", rate="", terms=30):
    ps, pe = period or ("", "")
    return [iid, acct, cid, date, add_days(date, terms), ps, pe, str(amount), "USD", "invoice", charge, status,
            "bank transfer", "", str(units), str(rate), owner, "", ""]


def pay(iid, date, amount, k):
    return [f"P-{k:04d}", iid, date, str(amount), "USD", "bank transfer"]


MONTH_END = {1: 31, 2: 28, 3: 31, 4: 30, 5: 31, 6: 30, 7: 31, 8: 31, 9: 30, 10: 31, 11: 30, 12: 31}


def hybrid_contract(cid="C-200", acct="Brightwell Analytics"):
    return [cid, acct, "D-" + cid[2:], "2026-01-01", "2026-12-31", "12", "12000", "1000", "monthly", "1.00", "1.50",
            "monthly", "net 30", "USD", "no", "none", "hybrid"]


def hybrid_book(billed_overage_months, cid="C-200", acct="Brightwell Analytics"):
    """Commitment 1,000 a month billed in advance; usage Jan-Jul 900, Aug 1,200, Sep 1,400, Oct 1,100;
    overage (units above 1,000 at 1.50) billed in arrears on the 5th of the next month for the given months."""
    usage = {m: 900 for m in range(1, 8)}
    usage.update({8: 1200, 9: 1400, 10: 1100})
    invoices, payments, k = [], [], 0
    for m in range(1, 13):
        d = f"2026-{m:02d}-01"
        iid = f"I-{cid[2:]}-{m:02d}"
        invoices.append(inv(iid, acct, cid, d, 1000, charge="commitment", status="paid" if m < 12 else "open",
                            period=(d, f"2026-{m:02d}-{MONTH_END[m]:02d}")))
        if m < 12:
            k += 1
            payments.append(pay(iid, add_days(d, 20), 1000, k))
    for m in billed_overage_months:
        over = usage[m] - 1000
        d = f"2026-{m + 1:02d}-05"
        iid = f"I-{cid[2:]}-OV{m:02d}"
        invoices.append(inv(iid, acct, cid, d, round(over * 1.5, 2), charge="overage",
                            status="paid" if m + 1 < 11 else "open",
                            period=(f"2026-{m:02d}-01", f"2026-{m:02d}-{MONTH_END[m]:02d}"), units=over, rate=1.5))
        if m + 1 < 11:
            k += 1
            payments.append(pay(iid, add_days(d, 20), round(over * 1.5, 2), k))
    use = [[cid, f"2026-{m:02d}", "events", str(q)] for m, q in sorted(usage.items())]
    return invoices, payments, use


def seat_book(cid="C-400", acct="Larchmont Health", skip_quarter=None):
    """Seat contract, 24,000 a year billed quarterly in advance from 2026-01-01."""
    invoices, payments = [], []
    for q, m in enumerate([1, 4, 7, 10], 1):
        if q == skip_quarter:
            continue
        d = f"2026-{m:02d}-01"
        iid = f"I-{cid[2:]}-Q{q}"
        status = "paid" if m < 10 else "open"
        invoices.append(inv(iid, acct, cid, d, 6000, period=(d, f"2026-{m + 2:02d}-{MONTH_END[m + 2]:02d}"),
                            status="paid"))
        payments.append(pay(iid, add_days(d, 25), 6000, 100 + q))
    contract = [cid, acct, "D-" + cid[2:], "2026-01-01", "2026-12-31", "12", "24000", "", "", "", "", "quarterly",
                "net 30", "USD", "no", "", "seat"]
    return invoices, payments, contract


def cmd(*opt):
    flags = {"payments": "--payments", "contracts": "--contracts", "usage": "--usage", "chases": "--chases"}
    c = "{py} {skill}/scripts/billing_collections.py --invoices {input}/invoices.csv"
    for o in opt:
        c += f" {flags[o]} {{input}}/{o}.csv"
    return c + " --as-of " + AS_OF + " --out {out}"


def line(*parts):
    return "(?m)^" + "".join(f"(?=[^\\n]*{p})" for p in parts) + "[^\\n]*$"


ODUE = {"page": "failure-modes/overdue-invoices-not-chased.md", "sources": ["stripe", "upflow"]}
DSO = {"page": "metrics/days-sales-outstanding.md", "sources": ["stripe", "upflow"]}
UBR = {"page": "metrics/unbilled-usage-rate.md", "sources": ["mgi", "datadog"]}
UBF = {"page": "failure-modes/unbilled-usage.md", "sources": ["mgi", "datadog"]}
HYB = {"page": "segments/hybrid-pricing.md", "sources": ["ddog10k"]}
BIL = {"page": "areas/billing-collections.md", "sources": ["datadog", "salesforce", "okta", "operator"]}


def build():
    n = 0
    # BC-01: overdue invoices: one never chased, one with no owner
    invoices = [
        inv("I-101", "Corran Freight", "", "2026-09-17", 18000, status="open", owner="ar-team"),       # due 10-17: 45 days
        inv("I-102", "Daleview Retail", "", "2026-08-18", 22000, status="open", owner=""),             # due 09-17: 75 days
        inv("I-103", "Ennis Biotech", "", "2026-09-10", 15000, status="open", owner="ar-team"),        # due 10-10: 52 days
        inv("I-104", "Fallow Systems", "", "2026-09-01", 9000, status="paid", owner="ar-team")]
    chases = [XH, ["I-102", "2026-11-25", "email", ""], ["I-103", "2026-11-20", "call", "ar-team"]]
    payments = [PH, pay("I-104", "2026-09-25", 9000, 1)]
    write_case("BC-01-overdue-not-chased-no-owner", SKILL,
               "Overdue invoices: one 45 days late never chased, one 75 days late with no owner",
               cmd("payments", "chases"),
               {"invoices.csv": [IH] + invoices, "chases.csv": chases, "payments.csv": payments}, {
        "kind": "target", "polarity": "flag",
        "expected": "I-102 (75 days past due, no owner on the invoice or in the chase log) is flagged for having no "
                    "owner. I-101 (45 days past due, nothing in the chase log) is flagged as not chased. I-103 (52 "
                    "days, owned and chased on 2026-11-20) and I-104 (paid) are not flagged.",
        "derivation": "failure-modes/overdue-invoices-not-chased.md, Signal: 'nobody can name the owner of an invoice "
                      "30 days overdue' [^stripe]; How to check: 'count invoices over 60 days overdue, and ask who "
                      "owns each' [^stripe]; Fix: name an owner and review the ageing weekly [^stripe]. "
                      "metrics/days-sales-outstanding.md: 'Every invoice in the oldest ageing bands has a named owner' "
                      "[^stripe].",
        "wiki": [ODUE, DSO], "gap_p0": None,
        "weak": "The wiki names the owner test at 30 and 60 days overdue but sets no chase-recency rule; I-101's "
                "'not chased' rests on the failure mode's title and the weekly-review fix.",
        "checks": [{"type": "exit", "op": "eq", "value": 0},
                   {"type": "text", "file": "findings.csv", "regex": line("I-102", "owner"), "op": "present"},
                   {"type": "text", "file": "findings.csv", "regex": line("I-101", "chase"), "op": "present"},
                   {"type": "text", "file": "findings.csv", "regex": line("I-103", "(chase|owner)"),
                    "op": "absent"}]})
    n += 1

    # BC-02: one month of overage never billed
    invoices, payments, use = hybrid_book([8, 10])
    write_case("BC-02-unbilled-overage-month", SKILL,
               "Commit plus overage: September's overage is never invoiced",
               cmd("payments", "contracts", "usage"),
               {"invoices.csv": [IH] + invoices, "payments.csv": [PH] + payments,
                "contracts.csv": [CH, hybrid_contract()], "usage.csv": [UH] + use}, {
        "kind": "target", "polarity": "value",
        "expected": "Billable usage = overage above the 1,000 monthly commitment at 1.50: Aug 200 (300), Sep 400 "
                    "(600), Oct 100 (150) = 1,050. September's 600 has no invoice: unbilled usage rate = 600 / 1,050 "
                    "= 57.1%. Usage inside the commitment (Jan-Jul) is not billable.",
        "derivation": "metrics/unbilled-usage-rate.md, Definition: 'Billable usage means usage above a commitment, "
                      "pay-as-you-go use, or credits drawn beyond a balance'; numerator = billable usage with no "
                      "matching invoice line at the contract rate, denominator = all billable usage at contract "
                      "rates, 'Excluded: usage inside a prepaid commitment'; overage is billed monthly in arrears "
                      "[^datadog]. failure-modes/unbilled-usage.md: reconcile metered usage to invoice lines monthly "
                      "[^mgi].",
        "notes": "Input fix after the first run: the monthly-in-advance commitment had no invoice for December, which falls due on the as-of day (2026-12-01); the skill rightly reported it as a missing period. A December invoice dated 2026-12-01 (open) was added. Expected value and polarity unchanged. Plumbing: the report prints the rate with two decimals (57.14%), so the regex allows a second decimal.",
        "wiki": [UBR, UBF], "gap_p0": None,
        "weak": "The rate's formula is the wiki's own suggested definition (footnoted unsourced); the billable-usage "
                "definition and the arrears practice are sourced.",
        "checks": [{"type": "exit", "op": "eq", "value": 0},
                   {"type": "text", "file": "findings.csv", "regex": line("C-200", "2026-09"), "op": "present",
                    "why": "September overage listed as unbilled"},
                   {"type": "text", "file": "report.md", "regex": r"57\.1\d?\s?%", "op": "present",
                    "why": "unbilled usage rate 57.1%"}]})
    n += 1

    # BC-03 (lens: hybrid pricing): overage billed in arrears is not overbilling
    invoices, payments, use = hybrid_book([8, 9, 10])
    write_case("BC-03-lens-hybrid-arrears-overage", SKILL,
               "Commit billed monthly in advance, every overage month billed in arrears", cmd("payments", "contracts",
                                                                                              "usage"),
               {"invoices.csv": [IH] + invoices, "payments.csv": [PH] + payments,
                "contracts.csv": [CH, hybrid_contract()], "usage.csv": [UH] + use}, {
        "kind": "lens", "polarity": "noflag",
        "expected": "No unbilled or underbilled usage (every overage month billed at 1.50) and no schedule "
                    "overbilling: the overage invoices land after the period they cover and sit on top of the "
                    "commitment schedule, as hybrid billing works.",
        "derivation": "segments/hybrid-pricing.md: 'Datadog bills annual or multi-year commitments in advance and "
                      "usage above the commitment monthly in arrears' [^ddog10k]. areas/billing-collections.md: in "
                      "advance for commitments, in arrears for overage, 'or both' [^datadog]. A seat book (BC-04) has "
                      "no usage to bill.",
        "notes": "Input fix after the first run: the monthly-in-advance commitment had no invoice for December, which falls due on the as-of day (2026-12-01); the skill rightly reported it as a missing period. A December invoice dated 2026-12-01 (open) was added. Expected value and polarity unchanged.",
        "wiki": [HYB, BIL], "gap_p0": None,
        "checks": [{"type": "exit", "op": "eq", "value": 0},
                   {"type": "text", "file": "findings.csv", "regex": line("C-200", "(unbilled|underbill|overbill)"),
                    "op": "absent", "missing_ok": True},
                   {"type": "text", "file": "findings.csv", "regex": line("overbill"), "op": "absent",
                    "missing_ok": True}]})
    n += 1

    # BC-04 (lens: seat subscription): a quarterly invoice is missing
    invoices, payments, contract = seat_book(skip_quarter=3)
    write_case("BC-04-lens-seat-missing-quarter", SKILL,
               "Seat subscription billed quarterly in advance; the July invoice was never raised",
               cmd("payments", "contracts"),
               {"invoices.csv": [IH] + invoices, "payments.csv": [PH] + payments, "contracts.csv": [CH, contract]}, {
        "kind": "lens", "polarity": "flag",
        "expected": "C-400 (24,000 a year, quarterly in advance from 2026-01-01) has invoices for Q1, Q2 and Q4 only: "
                    "the Q3 period (July-September, 6,000) is reported as not billed against the schedule. No usage "
                    "checks apply to a seat contract.",
        "derivation": "areas/billing-collections.md, Billing models: subscriptions are invoiced in advance "
                      "[^salesforce][^okta]; 'Every customer's schedule is generated from the booked deal' "
                      "[^operator]; metrics/unbilled-usage-rate.md: 'Fixed-fee seat subscriptions don't meter "
                      "billable usage.'",
        "notes": "Plumbing fix after the first run: the no-usage check now reads the findings kind column; a regex over the whole row matched the definition text ('Usage invoices are never counted here').",
        "wiki": [BIL], "gap_p0": None,
        "weak": "The wiki describes schedules from the booked deal but has no metric page for a missed scheduled "
                "invoice.",
        "checks": [{"type": "exit", "op": "eq", "value": 0},
                   {"type": "text", "file": "findings.csv", "regex": line("C-400", "(schedule|underbill|missing)"),
                    "op": "present"},
                   {"type": "csv", "file": "findings.csv", "contains": {"kind": "usage"}, "op": "absent",
                    "why": "no usage finding on a seat contract"}]})
    n += 1

    # BC-05: clean control
    i1, p1, use = hybrid_book([8, 9, 10], cid="C-300", acct="Glenrock Media")
    i2, p2, contract = seat_book()
    write_case("BC-05-clean-control", SKILL,
               "A hybrid and a seat contract, billed on schedule, overage billed, everything paid in terms",
               cmd("payments", "contracts", "usage"),
               {"invoices.csv": [IH] + i1 + i2, "payments.csv": [PH] + p1 + p2,
                "contracts.csv": [CH, hybrid_contract("C-300", "Glenrock Media"), contract],
                "usage.csv": [UH] + use}, {
        "kind": "control", "polarity": "noflag",
        "expected": "No findings: every scheduled invoice exists, every overage month is billed at the contract rate "
                    "in arrears, all invoices are paid within net 30 except the November overage invoice, which is "
                    "not yet due.",
        "derivation": "areas/billing-collections.md: commitment in advance, overage in arrears [^datadog]; "
                      "metrics/days-sales-outstanding.md: net 30 is the standard term [^cpaper]; nothing overdue, so "
                      "nothing to chase [^stripe].",
        "notes": "Input fix after the first run: the monthly-in-advance commitment had no invoice for December, which falls due on the as-of day (2026-12-01); the skill rightly reported it as a missing period. A December invoice dated 2026-12-01 (open) was added. Expected value and polarity unchanged.",
        "wiki": [BIL, {"page": "metrics/days-sales-outstanding.md", "sources": ["cpaper", "stripe"]}],
        "gap_p0": None,
        "checks": [{"type": "exit", "op": "eq", "value": 0},
                   {"type": "csv", "file": "findings.csv", "op": "count_eq", "value": 0, "missing_ok": True}]})
    n += 1
    return n
