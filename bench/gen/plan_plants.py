"""Write bench/plants/<slug>.json for every roster company.

Every company gets one entry per feasible finding type, so each finding type lands in all motions and eras
(DESIGN §5); company-specific hard cases (cp1252, duplicate ids, two-rep teams) follow the company's messy kinds
and size. Planters that can't fit a company's data log a skip in worlds/<slug>/generation_log.json.

Usage: python3 bench/gen/plan_plants.py
"""
import json
import os

BENCH = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FORMATS = ["pdf", "docx", "html", "md", "txt", "firecrawl"]
NOT_ASSESSED = ["encrypted", "scanned_ocr"]
LAYOUT = ["two_column", "cross_page_table"]
# deal-journeys exports the opportunity type everywhere except these companies, which keep the no-type path
# (conversion by type "not assessed") covered: 3 per motion, 3 legacy, 4 scale_up, 2 of the 4 ai_native
NO_TYPE_COMPANIES = ("oddfathom", "wrenhalt", "brushkettle", "vexarbor", "marrowstack", "stroudline", "caskwell",
                     "harrowgate", "glasswen", "halverine", "thornquay", "rimehollow", "orrinvale", "sallowmere", "tellwater", "brackenvoe",
                     "lindqvarr", "ostravane")   # cohort 3 marks its own with "no_type" in roster.json


def E(skill, ft, cls, count=1, **params):
    out = {"skill": skill, "finding_type": ft, "class": cls, "count": count}
    if params:
        out["params"] = params
    return out


def plan_for(i, co):
    messy = set(co["messy_kinds"])
    p = []
    pf = "pipeline-forecast"
    p += [E(pf, "pushed_3plus", "recall"), E(pf, "pushed_once_decoy", "decoy"), E(pf, "aged_stage", "recall"),
          E(pf, "aged_stage_decoy", "decoy"), E(pf, "close_date_passed", "recall"), E(pf, "no_next_step", "recall"),
          E(pf, "over_calling_rep", "recall"), E(pf, "bias_decoy", "decoy"), E(pf, "new_rep_small_sample", "hard")]
    da = "data-audit"
    p += [E(da, "duplicate_account", "recall"), E(da, "same_name_decoy", "decoy"),
          E(da, "parent_subsidiary_decoy", "decoy"), E(da, "orphan", "recall"), E(da, "stale_deal", "recall"),
          E(da, "stale_decoy", "decoy"), E(da, "lost_without_reason", "recall")]
    if "duplicate_ids" in messy:
        p.append(E(da, "duplicate_ids", "hard"))
    if "cp1252" in messy and da in (co.get("messy_skills") or {}).get("cp1252", [da]):
        p.append(E(da, "cp1252_export", "hard"))
    ic = "icp-scoring"
    p += [E(ic, "true_fit_attributes", "recall"), E(ic, "prospect_tier", "recall"), E(ic, "free_mail", "hard"),
          E(ic, "poor_fit_engaged_decoy", "decoy", 2)]
    dd = "deal-desk"
    p += [E(dd, "under_approved_discount", "recall"), E(dd, "approved_deep_decoy", "decoy"), E(dd, "bunching", "recall"),
          E(dd, "uplift_setup", "recall"), E(dd, "uplift_not_applied", "recall"), E(dd, "underbilled", "recall"),
          E(dd, "duplicate_invoice", "recall"), E(dd, "duplicate_invoice_in_progress", "hard"),
          E(dd, "onetime_fee_decoy", "decoy"), E(dd, "credit_rebill_decoy", "decoy"),
          E(dd, "midterm_amendment_decoy", "decoy")]
    tr = "territories"
    # a two-rep team has no peer group for the ramping and in-band decoys: it gets a second locked account
    two_reps = 2 if co["org_chart"]["quota_reps"] <= 2 else 1
    p += [E(tr, "overloaded_book", "recall"), E(tr, "departed_rep_orphans", "recall"), E(tr, "capacity_gap", "recall"),
          E(tr, "locked_decoy", "decoy", two_reps), E(tr, "ramping_decoy", "decoy"), E(tr, "small_peer_group", "hard"),
          E(tr, "in_band_decoy", "decoy")]
    rn = "renewals"
    p += [E(rn, "notice_trap", "recall"), E(rn, "auto_renew_off_decoy", "decoy"), E(rn, "over_cap_uplift", "recall"),
          E(rn, "uplift_at_cap_decoy", "decoy"), E(rn, "departed_champion", "recall"), E(rn, "at_risk", "recall"),
          E(rn, "healthy_dip_decoy", "decoy"), E(rn, "contract_conflict", "hard")]
    dj = "deal-journeys"
    p += [E(dj, "stage_stall", "recall"), E(dj, "long_silence", "recall"), E(dj, "quiet_decoy", "decoy", 2),
          E(dj, "loop", "recall"), E(dj, "skipped_stage", "recall"),
          E(dj, "clean_path_decoy", "decoy", **{"for": "loop"}), E(dj, "clean_path_decoy", "decoy", **{"for": "skipped_stage"}),
          # one slot either way: plan indices seed the planters' rngs, so later entries keep their draws
          E(dj, "no_type_column", "hard") if co["slug"] in NO_TYPE_COMPANIES or co.get("no_type") else E(dj, "conversion_by_type", "recall")]
    cq = "cpq"
    p += [E(cq, "quote_ready", "recall"), E(cq, "needs_approval", "recall"), E(cq, "at_limit_decoy", "decoy", 2),
          E(cq, "missing_values", "recall"), E(cq, "problems", "recall"), E(cq, "verify_intact", "decoy"), E(cq, "unit_min_decoy", "decoy"),
          E(cq, "tampered", "hard"), E(cq, "catalogue_finding", "recall", 2)]
    de = "doc-extract"
    f1, f2 = FORMATS[(2 * i) % 6], FORMATS[(2 * i + 1) % 6]
    feats_a = ["late_fee"] + (["instruction"] if "instruction_like_text" in messy else [])
    p += [E(de, "document", "recall", format=f1, features=feats_a),
          E(de, "document", "recall", format=f2, features=["per_unit", "omit_cap"]),
          E(de, "document", "hard", format="docx", features=["redline"]),
          E(de, "document", "robust", format="pdf", features=["hazard:truncated"]),
          E(de, "document", "robust", format="pdf", features=[f"hazard:{NOT_ASSESSED[i % 2]}"]),
          E(de, "document", "hard", format="pdf", features=[f"hazard:{LAYOUT[i % 2]}", "omit_cap"])]
    cn = "call-notes"
    p += [E(cn, "call_note", "recall"), E(cn, "call_transcript", "recall"), E(cn, "email_thread", "recall"),
          E(cn, "closed_record_held", "decoy", 2), E(cn, "ambiguous_record", "hard"), E(cn, "spoofed_sender", "hard")]
    p.append(E("claim-check", "qbr", "recall", refuse_pack=bool(i % 2)))
    # feature plants (appended so earlier entries keep their indices): per-deal engagement values and the
    # pipeline totals, graded as values computed from the world
    p += [E(dj, "engagement_variables", "recall"), E(pf, "pipeline_totals", "recall")]
    return {"slug": co["slug"], "plants": p}


def main():
    import argparse
    argparse.ArgumentParser(description="Write bench/plants for every roster company").parse_args()
    with open(os.path.join(BENCH, "roster.json"), encoding="utf-8") as f:
        roster = json.load(f)
    d = os.path.join(BENCH, "plants")
    os.makedirs(d, exist_ok=True)
    for i, co in enumerate(roster["companies"]):
        with open(os.path.join(d, f"{co['slug']}.json"), "w", encoding="utf-8") as f:
            f.write(json.dumps(plan_for(i, co), indent=1, sort_keys=True) + "\n")
    print(f"wrote {len(roster['companies'])} plans to {d}")


if __name__ == "__main__":
    main()
