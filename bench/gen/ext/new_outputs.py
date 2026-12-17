"""Cohort 3: the outputs added to the skills in this round, keyed from the wiki's definitions and the spec of the outputs.

Every company gets small ledgers in its own names, stages, currencies, fiscal year and deal size. Each holds the plant, its
look-alikes, the dates on both sides of every boundary and a run without the input. Where the wiki and the spec differ the
wiki is keyed and the finding type is in GAPS, so the pass rate reads with and without them. What neither settles is not
keyed; the list is in the lane's findings. No skill is imported or run."""
from ext import new_customers, new_demand, new_desk, new_money, new_pipe
from ext.new_common import Grader, Lane

WIKI = {  # finding type -> the page whose definition the expected value follows
    "new_quote_turnaround": "metrics/quote-turnaround-time.md", "new_booking_accuracy": "metrics/booking-accuracy.md", "new_nonstandard_share": "metrics/non-standard-deal-share.md",
    "new_quote_integrity": "metrics/quote-data-integrity.md",
    "new_rpo": "metrics/remaining-performance-obligations.md", "new_price_change": "failure-modes/pricing-change-surprises-customers.md", "new_gross_margin": "metrics/gross-margin.md",
    "new_ltv": "metrics/customer-lifetime-value.md", "new_ltv_cac": "metrics/ltv-to-cac-ratio.md", "new_magic_number": "metrics/magic-number.md",
    "new_adoption_depth": "metrics/product-adoption-depth.md", "new_contact_gap": "failure-modes/contact-only-at-renewal.md", "new_churn_reason": "failure-modes/churn-not-classified.md",
    "new_fiscal_quarter": "metrics/net-revenue-retention.md", "new_push_rate": "metrics/close-date-push-rate.md", "new_icp_blank": "failure-modes/icp-not-in-data.md",
    "new_leader_not_rep": "metrics/territory-potential-balance.md", "new_stage_entry": "failure-modes/stale-pipeline.md", "new_lead_conversion": "metrics/lead-stage-conversion-rate.md",
    "new_lead_skipped_stage": "metrics/lead-stage-conversion-rate.md", "new_content_usage": "metrics/enablement-content-usage.md",
}
GAPS = {  # finding type -> what the spec does instead
    "new_lead_skipped_stage": "it enters a lead with no SAL time in no SAL cohort, so the SAL->SQL rate leaves those leads out",
}
AREAS = (new_desk, new_pipe, new_money, new_customers, new_demand)
WIKI_COVERED = {}
for _kind, _page in WIKI.items():
    WIKI_COVERED.setdefault(_page, []).append(_kind)


def grade(self, kind, skill, run):
    return Grader(self, kind, skill, run, WIKI[kind], GAPS)


Lane.grade = grade


def build(world, data_dir):
    o = Lane(world, data_dir)
    for area in AREAS:
        for part in area.PARTS:
            o.run(part)
    return {"jobs": o.jobs, "checks": o.checks}
