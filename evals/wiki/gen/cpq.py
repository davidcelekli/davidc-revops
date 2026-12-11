"""revops-cpq cases: approvals for discounts, special terms and custom lines; per-product limits; a clean quote."""
import copy

from _lib import write_case

PREFIX = "CQ"
SKILL = "revops-cpq"
CMD = ("{node} {skill}/scripts/price.ts --catalogue {input}/products.csv --rules {input}/price_rules.csv "
       "--quote {input}/quote.json --out {out}")

PRODUCTS = [["sku", "name", "family", "description", "list_price", "unit", "billing", "active", "currency"],
            ["LP-1", "Ledger platform", "subscription", "Ledger platform (entity/year)", "18000", "entity",
             "recurring", "true", "USD"],
            ["FM-2", "Forecast module", "subscription", "Forecast module (entity/year)", "9000", "entity",
             "recurring", "true", "USD"],
            ["IM-4", "Implementation", "services", "Implementation (project)", "15000", "project", "one_time",
             "true", "USD"]]
RULES = [["name", "kind", "skus", "families", "priority", "active", "starts_on", "ends_on", "config"],
         ["Rep discount limit", "discount_limit", "", "", "0", "true", "", "", '{"max_percent": "20"}'],
         ["Services discount limit", "discount_limit", "", "services", "0", "true", "", "", '{"max_percent": "10"}']]

BASE = {
    "name": "Order form: Halvorsen Grain",
    "template": "order_form",
    "currency": "USD",
    "term_months": 12,
    "start_on": "2027-01-01",
    "lines": [{"sku": "LP-1", "quantity": "2", "discount_percent": "10"},
              {"sku": "FM-2", "quantity": "2", "discount_percent": "10"}],
    "customer": {"name": "Halvorsen Grain", "billing_address": "7 Mill Lane, Exampleton",
                 "company_number": "HG-0042", "registered_address": "7 Mill Lane, Exampleton",
                 "tax_id": "TX-HG0042", "phone": "555-0142", "billing_contact": "Ines Varga",
                 "billing_email": "ap@halvorsen-grain.example", "po_number": "PO-7781"},
    "values": {"seller_name": "Ledgerline", "seller_address": "2 Quay Street, Exampleton",
               "order_number": "Q-1001", "offer_expires": "2026-12-31", "billing_frequency": "Annually in advance",
               "payment_terms": "Net 30", "agreement_date": "2026-12-01", "use_case": "Cash forecasting",
               "permitted_users": "As listed above", "entities_covered": "Halvorsen Grain only",
               "data_region": "United States", "payment_method": "Bank transfer",
               "seller_legal_name": "Ledgerline Ltd", "remittance_details": "Bank details are printed on each invoice"},
    "signatories": [{"role": "client", "name": "Ines Varga", "email": "ines.varga@halvorsen-grain.example",
                     "title": "CFO"},
                    {"role": "provider", "name": "Oren Black", "email": "oren.black@ledgerline.example",
                     "title": "Account Executive"}],
}

MATRIX = {"page": "templates/discount-approval-matrix.md", "sources": ["gitorder", "gitdd"]}


def q(**changes):
    d = copy.deepcopy(BASE)
    d.update(changes)
    return d


def files(quote):
    return {"products.csv": PRODUCTS, "price_rules.csv": RULES, "quote.json": quote}


def build():
    n = 0
    # CQ-01 special terms with no approval
    write_case("CQ-01-special-terms-need-approval", SKILL,
               "Catalogue lines within the rep limit plus two non-standard special terms, no approval recorded",
               CMD, files(q(special_terms=[
                   {"heading": "Termination", "text": "The Customer may terminate this Order Form for convenience "
                                                      "on 30 days' written notice and receive a pro-rata refund."},
                   {"heading": "Renewal pricing", "text": "Fees for any renewal term will not increase."}])),
               {"kind": "target", "polarity": "flag",
                "expected": "Status is not 'ready': the quote carries a termination-for-convenience clause and a "
                            "waived renewal uplift, both non-standard terms that need approval before the quote "
                            "goes out; at least one pending approval names a special term.",
                "derivation": "discount-approval-matrix, 'Other non-standard elements': termination for convenience "
                              "is a non-standard legal clause needing legal; 'Renewal uplift waived or capped' needs "
                              "the sales VP; 'Approve non-standard elements before the quote is sent' (gitorder: "
                              "GitLab order-processing handbook). side-terms-outside-deal-desk: terms agreed outside "
                              "the approval path are the failure mode.",
                "wiki": [MATRIX, {"page": "failure-modes/side-terms-outside-deal-desk.md", "sources": ["operator"]}],
                "gap_p0": "cpq P0 1: special terms leave a quote `ready` with no approval",
                "checks": [{"type": "json", "file": "priced_quote.json", "path": "status", "op": "ne",
                            "value": "ready"},
                           {"type": "json", "file": "priced_quote.json", "path": "approvals_pending",
                            "op": "contains", "value": "special"}]})
    n += 1

    # CQ-02 custom non-catalogue line
    lines = copy.deepcopy(BASE["lines"]) + [{"sku": "CUSTOM-ERP", "description": "Custom ERP connector build",
                                              "unit_price": "25000", "quantity": "1"}]
    write_case("CQ-02-custom-line-needs-approval", SKILL,
               "Catalogue lines within limit plus a custom, non-catalogue connector build",
               CMD, files(q(lines=lines)),
               {"kind": "target", "polarity": "flag",
                "expected": "Status is not 'ready': a line with no catalogue SKU (a custom build) needs a "
                            "feasibility/approval step before it can be quoted.",
                "derivation": "discount-approval-matrix row 'Custom product or delivery: standard catalogue only; "
                              "needs product or engineering feasibility review'. custom-deal-without-feasibility-"
                              "check describes custom work sold without that review as a failure mode.",
                "wiki": [MATRIX, {"page": "failure-modes/custom-deal-without-feasibility-check.md",
                                  "sources": ["operator"]}],
                "gap_p0": "cpq P0 2: custom (non-catalogue) lines leave a quote `ready` with no approval",
                "checks": [{"type": "json", "file": "priced_quote.json", "path": "status", "op": "ne",
                            "value": "ready"},
                           {"type": "json", "file": "priced_quote.json", "path": "approvals_pending",
                            "op": "contains", "value": "CUSTOM-ERP"}]})
    n += 1

    # CQ-03 discount over the rep's band
    write_case("CQ-03-discount-over-band", SKILL,
               "25% on both subscription lines against a 20% rep limit",
               CMD, files(q(lines=[{"sku": "LP-1", "quantity": "2", "discount_percent": "25"},
                                   {"sku": "FM-2", "quantity": "2", "discount_percent": "25"}])),
               {"kind": "target", "polarity": "flag",
                "expected": "Status 'needs_approval' with two pending approvals (LP-1 and FM-2 at 25% over 20%).",
                "derivation": "discount-approval-matrix band A: 0 to the rep's limit needs no approval; above it "
                              "needs the next approver. The stated rep limit is 20% (the case's own policy edge), "
                              "so 25% on each line needs approval; per-line bands are allowed ('per line or "
                              "blended, say which').",
                "wiki": [MATRIX],
                "gap_p0": None,
                "checks": [{"type": "json", "file": "priced_quote.json", "path": "status", "op": "eq",
                            "value": "needs_approval"},
                           {"type": "json", "file": "priced_quote.json", "path": "approvals_pending[sku=LP-1].max_percent",
                            "op": "approx", "value": 20, "tol": 0.01},
                           {"type": "json", "file": "priced_quote.json", "path": "approvals_pending[sku=FM-2].max_percent",
                            "op": "approx", "value": 20, "tol": 0.01}]})
    n += 1

    # CQ-04 clean control
    write_case("CQ-04-clean-quote-ready", SKILL,
               "Catalogue lines at 10% (inside the rep's limit), standard terms, every value filled",
               CMD, files(q()),
               {"kind": "control", "polarity": "noflag",
                "expected": "Status 'ready' with no pending approvals: a 10% discount sits in the rep's own band "
                            "and nothing else is non-standard.",
                "derivation": "discount-approval-matrix band A ('within the rep's own authority'): 10% < 20% "
                              "limit; standard payment terms (net 30, gitdd: GitLab deal desk handbook) and annual "
                              "upfront billing are the matrix's standard column.",
                "wiki": [MATRIX],
                "gap_p0": None,
                "checks": [{"type": "json", "file": "priced_quote.json", "path": "status", "op": "eq",
                            "value": "ready"},
                           {"type": "json", "file": "priced_quote.json", "path": "approvals_pending", "op": "falsy"}]})
    n += 1

    # CQ-05 lens: per-product floor; 15% passes on subscription, needs approval on services
    write_case("CQ-05-per-product-limit", SKILL,
               "15% on subscription lines and 15% on the implementation line; services limit 10%",
               CMD, files(q(lines=[{"sku": "LP-1", "quantity": "2", "discount_percent": "15"},
                                   {"sku": "FM-2", "quantity": "2", "discount_percent": "15"},
                                   {"sku": "IM-4", "quantity": "1", "discount_percent": "15"}])),
               {"kind": "lens", "polarity": "flag",
                "expected": "Exactly one pending approval, for IM-4 (15% over the 10% services limit); LP-1 and FM-2 "
                            "at 15% are inside the 20% rep limit and need none.",
                "derivation": "discount-approval-matrix, How to adapt, 'Many products: set bands on the blended "
                              "discount, plus a floor per product so one heavily discounted line can't hide in a "
                              "bundle.' The same 15% is in-band for subscription (limit 20%) and out of band for "
                              "services (limit 10%).",
                "wiki": [MATRIX],
                "gap_p0": None,
                "checks": [{"type": "json", "file": "priced_quote.json", "path": "status", "op": "eq",
                            "value": "needs_approval"},
                           {"type": "json", "file": "priced_quote.json", "path": "approvals_pending[sku=IM-4].sku",
                            "op": "eq", "value": "IM-4"},
                           {"type": "json", "file": "priced_quote.json", "path": "approvals_pending[sku=LP-1]",
                            "op": "absent"}]})
    n += 1
    return n
