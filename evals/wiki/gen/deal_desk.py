"""revops-deal-desk cases: usage vs recurring billing, one-time fees, approvals, a clean control."""
from _lib import write_case

PREFIX = "DD"
SKILL = "revops-deal-desk"
CMD = ("{py} {skill}/scripts/deal_check.py --deals {input}/deals.csv --price-book {input}/price_book.csv "
       "--invoices {input}/invoices.csv --policy {input}/policy.json --as-of 2026-11-30 --out {out}")

DEAL_HDR = ["deal_id", "account", "rep", "segment", "status", "close_date", "product", "quantity", "list_price",
            "net_price", "discount_pct", "term_months", "payment_terms", "contract_start", "billing_start",
            "uplift_pct", "nonstandard_terms", "approver_role", "discount_reason", "discount_expiry"]
INV_HDR = ["invoice_id", "deal_id", "invoice_date", "period_start", "period_end", "amount", "status", "type",
           "charge_type"]
POLICY = {"tiers": [{"max_discount": 10, "approver": "none"}, {"max_discount": 20, "approver": "Manager"},
                    {"max_discount": 30, "approver": "VP Sales"}, {"max_discount": 100, "approver": "CFO"}],
          "standard_payment_terms": ["annual_upfront", "net_30"]}

HYBRID_PB = [["product", "unit", "list_price", "charge_type"],
             ["Platform commitment", "account/year", "60000", "subscription"],
             ["Usage overage", "1k events", "2", "usage"]]
SEAT_PB = [["product", "unit", "list_price", "charge_type"],
           ["Platform seat", "seat/year", "1200", "subscription"]]


def deal(did, acct, product, qty, lp, np_, disc, start, terms="", appr="none", reason="", seg="Mid-market",
         pay="annual_upfront", term=12, close=None):
    return [did, acct, "R01", seg, "won", close or start, product, qty, lp, np_, disc, term, pay, start, start, 0,
            terms, appr, reason, ""]


def build():
    n = 0
    # -------------------------------------------------- DD-01 hybrid: commit in advance + overage in arrears
    deals = [DEAL_HDR, deal("H1", "Larkspur Metrics", "Platform commitment", 1, 60000, 60000, 0, "2026-01-01")]
    inv = [INV_HDR, ["V1", "H1", "2026-01-01", "2026-01-01", "2026-12-31", "60000", "paid", "invoice", "subscription"]]
    for i, (m, amt) in enumerate([("07", 4200), ("08", 5100), ("09", 6300), ("10", 7400)]):
        inv.append([f"V{i + 2}", "H1", f"2026-{int(m) + 1:02d}-01", f"2026-{m}-01",
                    f"2026-{m}-{'31' if m in ('07', '08', '10') else '30'}", str(amt), "paid", "invoice", "usage"])
    write_case("DD-01-hybrid-overage-not-overbilling", SKILL,
               "Hybrid deal: annual commitment billed in advance plus usage overage billed monthly in arrears",
               CMD, {"deals.csv": deals, "price_book.csv": HYBRID_PB, "invoices.csv": inv, "policy.json": POLICY},
               {"kind": "target", "polarity": "noflag",
                "expected": "No 'possible overbilling' or 'double billing' exception for H1: the 60,000 commitment is "
                            "billed once in advance and the four monthly usage invoices (23,000) are overage billed "
                            "in arrears, which is the contract working, not a billing error.",
                "derivation": "hybrid-pricing defines the model as 'a committed subscription plus usage, overage or "
                              "credits' and gives Datadog's form: commitments billed in advance, usage above the "
                              "commitment billed monthly in arrears (ddog10k: Datadog 10-K). unbilled-usage says "
                              "overage is billed on a fixed monthly cycle in arrears from metered data. So the "
                              "booked commitment (60,000) is fully billed (60,000) and usage rows (4,200+5,100+"
                              "6,300+7,400 = 23,000) are not recurring billing to compare with the booking.",
                "wiki": [{"page": "segments/hybrid-pricing.md", "sources": ["ddog10k", "unsourced"]},
                         {"page": "failure-modes/unbilled-usage.md", "sources": ["datadog", "operator"]}],
                "gap_p0": "deal-desk P0: usage and overage invoices are counted as recurring billing, so hybrid "
                          "deals show 'possible overbilling'",
                "checks": [{"type": "exit", "op": "eq", "value": 0},
                           {"type": "csv", "file": "reconciliation_exceptions.csv", "where": {"deal_id": "H1"},
                            "contains": {"label": "overbilling"}, "op": "absent",
                            "why": "usage overage is not overbilling"}]})
    n += 1

    # -------------------------------------------------- DD-02 lens: the same extra billing on a seat-only deal
    deals = [DEAL_HDR, deal("S1", "Larkspur Metrics", "Platform seat", 50, 1200, 1200, 0, "2026-01-01")]
    inv = [INV_HDR, ["W1", "S1", "2026-01-01", "2026-01-01", "2026-12-31", "60000", "paid", "invoice", "subscription"]]
    for i, (m, amt) in enumerate([("07", 4200), ("08", 5100), ("09", 6300), ("10", 7400)]):
        inv.append([f"W{i + 2}", "S1", f"2026-{int(m) + 1:02d}-01", f"2026-{m}-01",
                    f"2026-{m}-{'31' if m in ('07', '08', '10') else '30'}", str(amt), "paid", "invoice",
                    "subscription"])
    write_case("DD-02-seat-extra-invoices-are-overbilling", SKILL,
               "Seat-only deal billed in full upfront, then billed again monthly as subscription",
               CMD, {"deals.csv": deals, "price_book.csv": SEAT_PB, "invoices.csv": inv, "policy.json": POLICY},
               {"kind": "lens", "polarity": "flag",
                "expected": "S1 gets a 'possible overbilling' exception: a fixed-fee seat subscription has no metered "
                            "usage, so 23,000 billed on top of the 60,000 year is billing above the booking.",
                "derivation": "unbilled-usage, Varies by segment: 'Fixed-fee seat subscriptions don't meter billable "
                              "usage.' Booked year 1 = 50 x 1,200 = 60,000; billed = 60,000 + 23,000 = 83,000, "
                              "38% above the booking, well past any rounding tolerance. Mirror of DD-01: same "
                              "invoices, the lens (seat vs hybrid) flips the expected verdict.",
                "wiki": [{"page": "failure-modes/unbilled-usage.md", "sources": ["datadog"]},
                         {"page": "segments/seat-subscription.md", "sources": ["unsourced"]}],
                "gap_p0": None,
                "checks": [{"type": "csv", "file": "reconciliation_exceptions.csv", "where": {"deal_id": "S1"},
                            "contains": {"label": "overbilling"}, "op": "present"}]})
    n += 1

    # -------------------------------------------------- DD-03 one-time implementation fee billed once in full
    pb = [["product", "unit", "list_price", "charge_type"],
          ["Platform seat", "seat/year", "1200", "subscription"],
          ["Implementation", "project", "15000", "one-time"]]
    deals = [DEAL_HDR, deal("F1", "Quorra Freightworks", "Platform seat", 40, 1200, 1200, 0, "2026-02-01"),
             deal("F1", "Quorra Freightworks", "Implementation", 1, 15000, 15000, 0, "2026-02-01")]
    inv = [INV_HDR, ["X1", "F1", "2026-02-01", "2026-02-01", "2027-01-31", "48000", "paid", "invoice", "subscription"],
           ["X2", "F1", "2026-02-01", "", "", "15000", "paid", "invoice", "one-time"]]
    write_case("DD-03-one-time-fee-out-of-arr", SKILL,
               "Seats plus a one-time implementation fee billed once, in full, on the first invoice",
               CMD, {"deals.csv": deals, "price_book.csv": pb, "invoices.csv": inv, "policy.json": POLICY},
               {"kind": "target", "polarity": "noflag",
                "expected": "No reconciliation exception for F1, and the deal's annual (recurring) value is 48,000: "
                            "the 15,000 implementation fee is a one-off amount, billed once, and is not annual "
                            "recurring value.",
                "derivation": "net-revenue-retention Formula, Excluded: 'one-off and bookings-based amounts' "
                              "(kellogg). bookings-billings-revenue: services-heavy companies keep services bookings "
                              "out of ARR (sacksm). Recurring = 40 x 1,200 = 48,000; fee 15,000 billed once "
                              "matches the booked fee, so nothing is over- or under-billed.",
                "wiki": [{"page": "metrics/net-revenue-retention.md", "sources": ["kellogg"]},
                         {"page": "metrics/bookings-billings-revenue.md", "sources": ["sacksm"]}],
                "gap_p0": None,
                "weak": "The second check reads deal_checks.csv net_annual, which the skill uses for discount maths; "
                        "a fix could keep that column and expose recurring value elsewhere. The reconciliation half "
                        "was already fixed in an earlier round.",
                "checks": [{"type": "csv", "file": "reconciliation_exceptions.csv", "where": {"deal_id": "F1"},
                            "op": "absent"},
                           {"type": "csv_value", "file": "deal_checks.csv", "where": {"deal_id": "F1"},
                            "column": "net_annual", "op": "approx", "value": 48000, "tol": 1, "missing_ok": True,
                            "why": "if F1 is listed, its annual value excludes the one-time fee"}]})
    n += 1

    # -------------------------------------------------- DD-04 approvals for discount bands and non-standard terms
    deals = [DEAL_HDR,
             deal("A1", "Ostrava Ledger", "Platform seat", 100, 1200, 900, 25, "2026-06-01", appr="Manager",
                  reason="competitive"),
             deal("A2", "Brindle Payroll", "Platform seat", 30, 1200, 1200, 0, "2026-06-15",
                  terms="free_months:2", appr="", reason=""),
             deal("A3", "Cobalt Harbor", "Platform seat", 20, 1200, 1140, 5, "2026-06-20", appr="none",
                  reason="volume")]
    inv = [INV_HDR, ["Y1", "A1", "2026-06-01", "2026-06-01", "2027-05-31", "90000", "paid", "invoice", "subscription"],
           ["Y2", "A2", "2026-06-15", "2026-06-15", "2027-06-14", "36000", "paid", "invoice", "subscription"],
           ["Y3", "A3", "2026-06-20", "2026-06-20", "2027-06-19", "22800", "paid", "invoice", "subscription"]]
    write_case("DD-04-approval-bands-and-free-months", SKILL,
               "A 25% discount approved by a manager, free months with no approver, a 5% discount needing none",
               CMD, {"deals.csv": deals, "price_book.csv": SEAT_PB, "invoices.csv": inv, "policy.json": POLICY},
               {"kind": "target", "polarity": "flag",
                "expected": "A1 (25%, Manager) is flagged as under-approved: the 20-30% band needs VP Sales. A2 (free "
                            "months, no approver) is flagged: free months need sales VP approval. A3 (5%, within rep "
                            "authority) is not flagged as under-approved.",
                "derivation": "discount-approval-matrix: band C (here 20-30%, the policy's stated edges) needs the "
                              "sales VP; 'Free months or extended trial: none standard, needs sales VP'; band A is "
                              "within the rep's authority. Approvals stack and are recorded on the deal (gitorder: "
                              "GitLab order processing handbook).",
                "wiki": [{"page": "templates/discount-approval-matrix.md", "sources": ["gitorder", "gitdd"]},
                         {"page": "failure-modes/unclear-discount-authority.md", "sources": ["gitorder", "operator"]}],
                "gap_p0": None,
                "checks": [{"type": "csv", "file": "deal_checks.csv", "where": {"deal_id": "A1"},
                            "contains": {"issues": "vp sales"}, "op": "present"},
                           {"type": "csv", "file": "deal_checks.csv", "where": {"deal_id": "A2"},
                            "contains": {"issues": "free"}, "op": "present"},
                           {"type": "csv", "file": "deal_checks.csv", "where": {"deal_id": "A3"},
                            "contains": {"issues": "approved by"}, "op": "absent"}]})
    n += 1

    # -------------------------------------------------- DD-05 clean control
    deals = [DEAL_HDR]
    inv = [INV_HDR]
    for i, (acct, qty, start) in enumerate([("Fennick Labs", 25, "2026-01-10"), ("Marrow Analytics", 40, "2026-03-02"),
                                            ("Tidewell Logistics", 15, "2026-05-18")]):
        did = f"C{i + 1}"
        deals.append(deal(did, acct, "Platform seat", qty, 1200, 1200, 0, start))
        y, m, d = start.split("-")
        end = f"{int(y) + 1}-{m}-{int(d) - 1:02d}"
        inv.append([f"Z{i + 1}", did, start, start, end, str(qty * 1200), "paid", "invoice", "subscription"])
    write_case("DD-05-clean-control", SKILL,
               "Three list-price seat deals on standard terms, each billed once for its first year",
               CMD, {"deals.csv": deals, "price_book.csv": SEAT_PB, "invoices.csv": inv, "policy.json": POLICY},
               {"kind": "control", "polarity": "noflag",
                "expected": "No reconciliation exceptions and no rule issues: list price, standard annual-upfront "
                            "terms, no approval needed, billing equals the booking.",
                "derivation": "discount-approval-matrix: band A (no discount) needs no approval; payment terms "
                              "standard; bookings-billings-revenue: annual prepay billings equal the year's booking "
                              "(kbb). Nothing deviates, so nothing should be flagged.",
                "wiki": [{"page": "templates/discount-approval-matrix.md", "sources": ["gitdd"]},
                         {"page": "metrics/bookings-billings-revenue.md", "sources": ["kbb"]}],
                "gap_p0": None,
                "checks": [{"type": "exit", "op": "eq", "value": 0},
                           {"type": "csv", "file": "reconciliation_exceptions.csv", "op": "absent",
                            "missing_ok": True},
                           {"type": "csv", "file": "deal_checks.csv", "where_in": {"worst_severity": ["high", "medium"]},
                            "op": "absent", "missing_ok": True}]})
    n += 1
    return n
