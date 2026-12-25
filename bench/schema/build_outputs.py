"""Builds bench/schema/outputs.v1.json from the pack's examples/ (names read, not guessed).

Run: python3 bench/schema/build_outputs.py bench/schema/outputs.v1.json
"""
import csv, json, os, sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# skill -> run -> (example dir relative to examples/, {file: id_columns}, note)
SPEC = {
    "pipeline-forecast": {"main": ("pipeline-forecast", {
        "deal_risks.csv": ["opportunity_id"], "forecast.csv": ["period", "method"],
        "stage_conversion.csv": ["stage"], "losses_by_reason.csv": ["group_by", "group", "reason"],
        "stage_path_diff.csv": ["transition"], "pipeline_summary.json": []}, "")},
    "data-audit": {"main": ("data-audit", {
        "issues.csv": ["record_id", "check"], "merge_proposals.csv": ["group_id", "survivor_id"],
        "fix_plan.csv": ["check"], "archive_proposals.csv": ["contact_id"],
        "merge_rollback.csv": ["group_id", "record_id", "field"], "data_dictionary_draft.csv": ["object", "field"],
        "audit_summary.json": []}, "")},
    "icp-scoring": {"main": ("icp-scoring", {
        "scored_prospects.csv": ["prospect_id"], "lost_reasons.csv": ["dimension", "segment", "reason"],
        "icp_model.json": []}, "")},
    "deal-desk": {"main": ("deal-desk", {
        "deal_checks.csv": ["deal_id"], "reconciliation_exceptions.csv": ["deal_id", "check"],
        "realization.csv": ["dimension", "group"], "deal_desk_summary.json": []}, "")},
    "territories": {"main": ("territories", {
        "balance_scorecard.csv": ["rep"], "moves.csv": ["account_id", "action"], "before_after.csv": ["rep"],
        "segment_options.csv": ["scope", "dimension"], "territories_summary.json": []}, "")},
    "renewals": {"main": ("renewals", {
        "renewal_calendar.csv": ["contract_id"], "uplift.csv": ["contract_id"], "at_risk.csv": ["account"],
        "retention.csv": ["grain", "period", "cohort"], "renewals_summary.json": []}, "")},
    "deal-journeys": {"main": ("deal-journeys", {
        "stalled_open_deals.csv": ["opportunity_id"], "deal_engagement.csv": ["opportunity_id"],
        "transitions.csv": ["from_stage", "to_stage"], "conversion_by_type.csv": ["group_by", "group", "stage"],
        "path_diff.csv": ["transition"], "engagement_vs_outcome.csv": ["variable", "basis", "band"],
        "deal_journeys_summary.json": []}, "")},
    "cpq": {
        "<quote_id>": ("cpq/three_year", {"quote/priced_quote.json": [], "verify.json": []},
                       "one run per quote; document/ and signed/ beside quote/; an over-limit quote writes document/refused.json instead (example cpq/over_limit)"),
        "<quote_id>:refused": ("cpq/over_limit", {"quote/priced_quote.json": [], "document/refused.json": []},
                               "same run naming as <quote_id>; listed separately because the example folder differs"),
        "catalogue": ("cpq/catalogue", {"catalogue_check.json": []}, "catalogue_check.ts on the company catalogue"),
    },
    "doc-extract": {"<document_id>": ("doc-extract/order_form_pdf", {
        "fields.json": [], "document.json": [], "index.json": []},
        "one run per document; a clean-error document writes no fields.json (grade exit code + no traceback)")},
    "call-notes": {
        "notes": ("call-notes", {"recommendations.csv": ["call", "record_id", "field"], "asks.json": [],
                                 "summary.json": [], "call_outcomes.json": [], "objections.csv": ["call", "record_id"]},
                  "calls/ folder (.txt notes, transcripts, calls.json)"),
        "email": ("call-notes/email", {"recommendations.csv": ["call", "record_id", "field"], "asks.json": [],
                                       "summary.json": [], "objections.csv": ["call", "record_id"]},
                  "emails/ folder (.eml threads)"),
    },
    "claim-check": {
        "check": ("claim-check/check", {"claim_results.csv": ["id"], "claim_check_summary.json": []},
                  "check_claims.py on qbr_draft.md + claims.json"),
        "pack": ("claim-check/qbr", {"claim_results.csv": ["id"], "claim_check_summary.json": [],
                                     "claims.json": [], "pack.md": [], "pack_summary.json": []},
                 "build_pack.py from the other skills' outputs; a refused pack is graded by exit code"),
    },
    "dashboards": {"<source_skill>": (None, {"dashboard.html": [], "dashboard.json": []},
                                      "no example folder: names from skills/revops-dashboards/SKILL.md (--from-skill writes dashboard.html, dashboard.json, data/)")},
    "lead-lifecycle": {"main": ("../skills/revops-lead-lifecycle/examples/report",
                                 {"lead_timing.csv": ["lead_id"]}, "")},
    "quota-capacity": {"main": ("../skills/revops-quota-capacity/examples",
                                {"capacity.csv": ["role", "segment"]}, "")},
    "billing-collections": {"main": ("../skills/revops-billing-collections/examples/report",
                                      {"usage_billing.csv": ["contract_id", "month"]}, "")},
    "onboarding-support": {"main": ("../skills/revops-onboarding-support/examples/output",
                                     {"sla_breaches.csv": ["ticket_id"]}, "")},
    "marketing-performance": {"main": ("../skills/revops-marketing-performance/examples/report", {
        "credit_changes.csv": ["opportunity_id"], "sourced_pipeline.csv": ["grain", "sourced_by"]}, "")},
    "win-loss": {"main": ("../skills/revops-win-loss/examples", {
        "lost_deals.csv": ["id"], "win_rates.csv": ["grain", "group"]}, "")},
    "complete-audit": {"main": ("../skills/revops-complete-audit/examples", {"report.json": []}, "")},
    "deal-inspection": {"main": ("../skills/revops-deal-inspection/examples", {
        "deals.csv": ["deal"], "deal_inspection_summary.json": []}, "")},
    "partner-deals": {"main": ("../skills/revops-partner-deals/examples", {
        "registrations.csv": ["registration_id"], "credit_checks.csv": ["opportunity_id"],
        "partner_deals_summary.json": []}, "")},
    "outbound-compliance": {"main": ("../skills/revops-outbound-compliance/examples", {
        "sends.csv": ["row"], "outbound_compliance_summary.json": []}, "")},
    "account-plays": {"main": ("../skills/revops-account-plays/examples", {
        "plays.csv": ["account_id"], "account_plays_summary.json": []}, "")},
    "feedback-themes": {"main": ("../skills/revops-feedback-themes/examples", {
        "themes.csv": ["theme"], "theme_accounts.csv": ["theme", "account_key"], "connections.csv": ["kind", "theme", "id"],
        "unmatched.csv": ["id"], "feedback_themes_summary.json": []}, "")},
}


def header(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return next(csv.reader(f))


out = {"$comment": ("Output catalogue: every file a key check may name, with columns / top-level keys read from the "
                    "pack's examples/ by build script and re-verified by bench/tests/test_a_schema.py. "
                    "Run folder convention: bench/out/<run_id>/<slug>/<skill>/<run>/ where <run> is 'main' for "
                    "single-run skills, the quote id or 'catalogue' for cpq, the document id for doc-extract, "
                    "'notes'/'email' for call-notes, 'check'/'pack' for claim-check, the source skill name for "
                    "dashboards. Placeholders in angle brackets stand for the id. columns/keys are an informational snapshot (examples/ is regenerated by other sessions); tests only require id_columns and the columns a key names to exist in the live example."),
       "schema": "revops-bench.outputs.v1", "skills": {}}
for skill, runs in SPEC.items():
    out["skills"][skill] = {}
    for run, (exdir, files, note) in runs.items():
        example_dir = os.path.normpath(os.path.join("examples", exdir)).replace(os.sep, "/") if exdir else None
        entry = {"example_dir": example_dir, "note": note, "files": {}}
        for fname, ids in files.items():
            f = {"format": os.path.splitext(fname)[1].lstrip("."), "id_columns": ids}
            if example_dir:
                p = os.path.join(REPO, example_dir, fname)
                if f["format"] == "csv":
                    f["columns"] = header(p)
                    assert all(c in f["columns"] for c in ids), (p, ids)
                elif f["format"] == "json":
                    with open(p, encoding="utf-8") as fh:
                        f["keys"] = sorted(json.load(fh).keys())
            entry["files"][fname] = f
        out["skills"][skill][run] = entry

with open(sys.argv[1], "w") as fh:
    json.dump(out, fh, indent=1)
    fh.write("\n")
print("ok")
