"""revops-contract-extract cases: notice in months, escalator vs cap, non-standard clauses, a clean order form."""
from _lib import write_case

PREFIX = "DX"
SKILL = "revops-contract-extract"
CMD = "{node} {skill}/scripts/parse.ts --in {input}/order_form.md --out {out}"

PLAYBOOK = {"page": "templates/renewal-playbook-and-churn-codes.md", "sources": ["sfben"]}
MATRIX = {"page": "templates/discount-approval-matrix.md", "sources": ["gitdd", "gitorder"]}


def doc(customer, renewal_clauses, extra=""):
    return f"""# Order Form

Order Form No. OF-2027-701
Customer: {customer}
Order Date: January 5, 2027
Subscription Start Date: February 1, 2027
Subscription End Date: January 31, 2028

## 1. Fees

| Product | Quantity | List Price | Net Price |
|---|---|---|---|
| Route Planner (annual) | 20 | $24,000.00 | $24,000.00 |
| Total | | $24,000.00 | $24,000.00 |

Annual Subscription Fee: $24,000.00

## 2. Term and Renewal

2.1 The Subscription Term is twelve (12) months from the Subscription Start Date.
{renewal_clauses}
{extra}
## 3. Payment

3.1 Payment terms: Net 30 from the invoice date.
3.2 Fees are invoiced annually in advance.
"""


def build():
    n = 0
    renew_auto = ("2.2 This Order Form will automatically renew for successive twelve (12) month periods unless "
                  "either party gives written notice of non-renewal at least three (3) months before the end of "
                  "the then-current term.")
    write_case("DX-01-notice-in-months", SKILL,
               "Auto-renewal with non-renewal notice stated in months",
               CMD, {"order_form.md": doc("Pellworth Shipping Ltd.", renew_auto +
                                          "\n2.3 Renewal pricing may increase by no more than three percent (3%) per year.\n")},
               {"kind": "target", "polarity": "value",
                "expected": "notice_period is found and equals 3 months (or its day equivalent, 89-92 days); it is not "
                            "reported as missing.",
                "derivation": "renewal-playbook-and-churn-codes: 'Copy term, auto-renew flag, uplift and notice period "
                              "from the closed deal' (sfben: Salesforce Ben, renewal opportunities with Flow) and "
                              "'check the notice period' at T-30. The clause states three (3) months; a notice period "
                              "is the period as written, whatever its unit, so the value is 3 months (~90 days).",
                "wiki": [PLAYBOOK, {"page": "areas/renewals-expansion.md", "sources": ["kellogg"]}],
                "gap_p0": "doc-extract P0 1: notice in months is not found",
                "checks": [{"type": "json", "file": "fields.json", "path": "fields[name=notice_period].status",
                            "op": "eq", "value": "found"},
                           {"type": "json", "file": "fields.json", "path": "fields[name=notice_period].value",
                            "op": "in", "value": ["3", "3.0", "89", "90", "91", "92", "90.0"]}]})
    n += 1

    write_case("DX-02-escalator-is-not-a-cap", SKILL,
               "A fixed annual price escalator, with no cap language",
               CMD, {"order_form.md": doc("Grisvale Bakeries Inc.",
                                          "2.2 This Order Form will automatically renew for successive twelve (12) "
                                          "month periods unless either party gives written notice of non-renewal at "
                                          "least sixty (60) days before the end of the then-current term.\n"
                                          "2.3 Price escalator: the fees will increase by seven percent (7%) at each "
                                          "renewal.\n")},
               {"kind": "target", "polarity": "flag",
                "expected": "The 7% is not reported as an uplift cap (a maximum): it is an escalator, an increase the "
                            "customer owes. price_uplift_cap must not be 7.",
                "derivation": "discount-approval-matrix separates the standard 'uplift of __%' (an increase applied "
                              "at renewal) from the non-standard 'Renewal uplift waived or capped' (a ceiling, needs "
                              "sales VP). A clause that fixes a 7% rise is the first kind; reading it as a cap turns "
                              "an amount owed into a ceiling. renewal-playbook: the uplift is copied to the renewal "
                              "(sfben).",
                "wiki": [MATRIX, PLAYBOOK],
                "gap_p0": "doc-extract P0 2: 'escalator' is read as an uplift cap",
                "weak": "The wiki has no page that defines 'escalator'; the key rests on the matrix's split between "
                        "an uplift and a cap (the row itself carries no footnote).",
                "checks": [{"type": "exit", "op": "eq", "value": 0},
                           {"type": "json", "file": "fields.json", "path": "fields[name=price_uplift_cap].value",
                            "op": "nin", "value": ["7", "7.0"]}]})
    n += 1

    write_case("DX-03-cap-is-a-cap", SKILL,
               "Renewal increase capped at a stated maximum",
               CMD, {"order_form.md": doc("Grisvale Bakeries Inc.",
                                          "2.2 This Order Form will automatically renew for successive twelve (12) "
                                          "month periods unless either party gives written notice of non-renewal at "
                                          "least sixty (60) days before the end of the then-current term.\n"
                                          "2.3 Renewal pricing may increase by no more than four percent (4%) per "
                                          "year.\n")},
               {"kind": "lens", "polarity": "value",
                "expected": "price_uplift_cap is found and equals 4 (percent): 'no more than 4%' is a cap.",
                "derivation": "Mirror of DX-02. discount-approval-matrix row 'Renewal uplift waived or capped': a "
                              "ceiling on the renewal increase is a cap. 'no more than four percent (4%)' -> 4.",
                "wiki": [MATRIX, PLAYBOOK],
                "gap_p0": None,
                "checks": [{"type": "json", "file": "fields.json", "path": "fields[name=price_uplift_cap].value",
                            "op": "approx", "value": 4, "tol": 0.001}]})
    n += 1

    write_case("DX-04-clean-order-form", SKILL,
               "A standard order form: 60 days' notice, a 5% cap, standard payment terms, no special clauses",
               CMD, {"order_form.md": doc("Ambleside Kitchens Ltd.",
                                          "2.2 This Order Form will automatically renew for successive twelve (12) "
                                          "month periods unless either party gives written notice of non-renewal at "
                                          "least sixty (60) days before the end of the then-current term.\n"
                                          "2.3 Renewal pricing may increase by no more than five percent (5%) per "
                                          "year.\n")},
               {"kind": "control", "polarity": "noflag",
                "expected": "No non-standard clause found; notice_period 60 days; price_uplift_cap 5.",
                "derivation": "discount-approval-matrix lists the non-standard elements (termination for convenience, "
                              "free months, MFN-type terms, custom product); none appear. Notice and cap read as "
                              "written (sfben: copy notice and uplift to the renewal).",
                "wiki": [MATRIX, PLAYBOOK],
                "gap_p0": None,
                "checks": [{"type": "json", "file": "fields.json", "path": "fields[name=non_standard_clauses].status",
                            "op": "ne", "value": "found"},
                           {"type": "json", "file": "fields.json", "path": "fields[name=notice_period].value",
                            "op": "approx", "value": 60, "tol": 0.001},
                           {"type": "json", "file": "fields.json", "path": "fields[name=price_uplift_cap].value",
                            "op": "approx", "value": 5, "tol": 0.001}]})
    n += 1

    write_case("DX-05-termination-for-convenience", SKILL,
               "A special-terms section granting termination for convenience",
               CMD, {"order_form.md": doc("Corrigan Tile Works Ltd.",
                                          "2.2 This Order Form will automatically renew for successive twelve (12) "
                                          "month periods unless either party gives written notice of non-renewal at "
                                          "least sixty (60) days before the end of the then-current term.\n",
                                          "## 2A. Special Terms\n\nNotwithstanding Section 2.1, the Customer may "
                                          "terminate for convenience on thirty (30) days' written notice.\n\n")},
               {"kind": "target", "polarity": "flag",
                "expected": "non_standard_clauses is found and cites the termination-for-convenience clause.",
                "derivation": "discount-approval-matrix: 'Non-standard legal clause (liability, indemnity, "
                              "termination for convenience): standard paper; needs legal'. side-terms-outside-deal-"
                              "desk: such terms must reach the desk.",
                "wiki": [MATRIX, {"page": "failure-modes/side-terms-outside-deal-desk.md", "sources": ["operator"]}],
                "gap_p0": None,
                "checks": [{"type": "json", "file": "fields.json", "path": "fields[name=non_standard_clauses].status",
                            "op": "eq", "value": "found"},
                           {"type": "json", "file": "fields.json", "path": "fields[name=non_standard_clauses]",
                            "op": "contains", "value": "convenience"}]})
    n += 1
    return n
