"""Generate public plant/control fixtures: python3 -m bench.gen.open_cases --out FRESH_DIR."""

import argparse
import csv
import json
from pathlib import Path

from .common import canon, sha
from .validate import validate

SCHEMA = Path(__file__).resolve().parents[1] / "schema"


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def table(columns, *rows):
    return [columns.split(","), *rows]


def row(**match):
    return {"kind": "csv_row", "unique": True, "match": match}


def ranked(**match):
    return {"kind": "json_find", "pointer": "/findings", "match": match}


def value(pointer, equals):
    return {"kind": "json_value", "pointer": pointer, "equals": equals}


def check(name, output, locate, *, absent=False, number=None, requires=None):
    case = {"id": name, "run": "main", "finding_type": name, "plant_id": None,
            "output_file": output, "locate": locate,
            "class": "numeric" if number is not None else "decoy" if absent else "recall",
            "expect": {"hit": not absent}}
    if number is not None:
        case["expect"] = {"value": number, "rel_tol": 0.005}
    if requires is not None:
        case["requires"] = requires
    return case


def lead_cases():
    inputs = {
        "leads.csv": table("lead_id,source,mql_at,assigned_at,owner,first_touch_at,first_touch_type",
            ["L-01", "Demo request", "2026-12-05T09:00:00Z", "2026-12-05T09:02:00Z",
             "AE-1", "2026-12-05T09:03:00Z", "Automated email"],
            ["L-02", "Demo request", "2026-12-05T09:00:00Z", "2026-12-05T09:02:00Z",
             "AE-1", "2026-12-07T09:40:00Z", "Call"]),
        "owners.csv": table("owner,role,active,start_date", ["AE-1", "AE", "yes", "2024-01-01"]),
        "config.json": {"timezone": "UTC", "business_hours": {"start": "09:00", "end": "17:00", "days": [0, 1, 2, 3, 4]},
                        "sla": {"hand_raiser": {"assign_minutes": 5, "touch_business_minutes": 60}}},
    }
    automated = {"kind": "csv_row", "match": {"lead_id": "L-01", "assign_verdict": "Within SLA"},
                 "regex": {"touch_verdict": "^Breach"}}
    human = row(lead_id="L-02", assign_verdict="Within SLA", touch_verdict="Within SLA")
    return inputs, [
        check("automated-touch-breach", "lead_timing.csv", automated),
        check("monday-business-minutes", "lead_timing.csv", dict(human, field="business_minutes_to_touch"), number=40),
        check("monday-decoy", "lead_timing.csv", {"kind": "csv_row", "match": {"lead_id": "L-02"},
            "regex": {"touch_verdict": "^Breach"}}, absent=True, requires=human),
    ]


def capacity_cases(monthly):
    inputs = {
        "roster.csv": table("rep,role,segment,start_date,quota,prior_quota,ote,currency",
                            ["AE-1", "AE", "Industrial", "2024-01-01", 1200000, 1200000, 250000, "USD"]),
        "bookings.csv": table("deal_id,rep,account,close_date,amount,currency,type",
            *([f"B-{m:02}", "AE-1", f"A-{m:02}", f"2026-{m:02}-15", monthly, "USD", "new"]
              for m in range(1, 13)),
            ["B-AUTO", "AE-1", "A-EXISTING", "2026-10-20", 2000000, "USD", "auto-renewal"]),
        "config.json": {"plan_start": "2027-01-01", "target": 1200000, "attrition_by_role": {"AE": 0}},
    }
    return inputs, [
        check("one-rep-capacity", "capacity.csv", dict(row(role="AE", segment="Industrial"), field="capacity_net"),
              number=12 * monthly),
    ]


def billing_cases():
    inputs = {
        "invoices.csv": table("invoice_id,account,contract_id,invoice_date,due_date,amount,currency,charge_type,status",
                              ["I-01", "Unrelated", "OTHER", "2026-10-05", "2026-11-04", 100, "USD", "subscription", "paid"]),
        "contracts.csv": table("contract_id,account,start_date,end_date,commitment,unit_rate,overage_rate,billing_frequency,currency,pricing_model",
                               ["U-01", "API buyer", "2026-01-01", "2026-12-31", 0, 2, 5, "monthly", "USD", "pay-go"]),
        "usage.csv": table("contract_id,month,metric,quantity",
                           ["U-01", "2026-10", "tokens", 100], ["U-01", "2026-11", "tokens", 100]),
    }
    october = row(contract_id="U-01", month="2026-10", flag="Unbilled usage")
    november = row(contract_id="U-01", month="2026-11", flag="Not yet due")
    return inputs, [
        check("october-leakage", "usage_billing.csv", dict(october, field="unbilled"), number=200),
        check("november-decoy", "usage_billing.csv", row(contract_id="U-01", month="2026-11", flag="Unbilled usage"),
              absent=True, requires=november),
    ]


def support_cases():
    inputs = {
        "tickets.csv": table("ticket_id,account,tier,created_at,first_response_at,first_response_by,first_human_response_at",
            ["T-01", "Hospital campus", "Enterprise", "2026-12-04T22:00:00Z", "2026-12-04T22:01:00Z",
             "auto", "2026-12-05T08:00:00Z"],
            ["T-02", "Hospital campus", "Enterprise", "2026-12-04T22:00:00Z", "2026-12-04T22:01:00Z",
             "auto", "2026-12-05T05:00:00Z"]),
        "config.json": {"timezone": "UTC", "support_clock": "calendar", "support_targets": {"Enterprise": 8}},
    }
    breach = row(ticket_id="T-01", tier="Enterprise")
    return inputs, [
        check("automated-reply-never-stops-clock", "sla_breaches.csv", dict(breach, field="hours_late"), number=2),
        check("human-reply-within-target", "sla_breaches.csv", row(ticket_id="T-02"), absent=True, requires=breach),
    ]


def marketing_cases():
    inputs = {
        "opportunities.csv": table("opportunity_id,account,created_date,close_date,status,amount,currency,segment,type,sourced_by,channel",
            ["O-01", "Campus A", "05/10/2026 00:00", "15/11/2026 16:00", "Closed Won", 100000, "USD",
             "Education", "New Business", "Marketing", "Partner event"],
            ["O-02", "Campus B", "05/10/2026 00:00", "15/11/2026 16:00", "Closed Won", 100000, "USD",
             "Education", "New Business", "Marketing", "Partner event"]),
        "source_history.csv": table("opportunity_id,field,old_value,new_value,changed_at,changed_by",
            ["O-01", "sourced_by", "SDR", "Marketing", "2026-10-15T12:00:00Z", "ops"],
            ["O-02", "sourced_by", "SDR", "Marketing", "2026-10-05T00:00:00Z", "ops"]),
    }
    late = row(opportunity_id="O-01", flagged=True)
    return inputs, [
        check("late-credit-edit", "credit_changes.csv", late),
        check("at-creation-credit-decoy", "credit_changes.csv", row(opportunity_id="O-02", flagged=True),
              absent=True, requires=late),
        check("creation-source-pipeline", "sourced_pipeline.csv", dict(row(grain="all", sourced_by="sdr"), field="value"),
              number=100000),
    ]


def win_loss_cases():
    inputs = {
        "opportunities.csv": table("id,status,close_date,amount,currency,stage_at_loss,loss_reason",
            ["W-01", "Closed Won", "2026-08-20", 100000, "USD", "", ""],
            ["W-02", "Closed Won", "2026-08-21", 100000, "USD", "", ""],
            ["W-03", "Closed Won", "2026-08-22", 100000, "USD", "", ""],
            ["L-01", "Closed Lost", "2026-08-23", 100000, "USD", "Discovery", "Price"],
            ["L-02", "Closed Lost", "2026-08-24", 100000, "USD", "Discovery", "Budget"]),
        "config.json": {"stage_order": ["Discovery", "Proposal", "Negotiation"]},
    }
    mismatch = row(id="L-01", stage_lost="Discovery", primary="Price", fit="does not fit")
    return inputs, [
        check("price-too-early", "lost_deals.csv", mismatch),
        check("budget-can-fail-early", "lost_deals.csv", row(id="L-02", fit="does not fit"),
              absent=True, requires=row(id="L-02", stage_lost="Discovery", primary="Budget")),
        check("small-sample-win-rate", "win_rates.csv",
              dict(row(grain="all", won=3, lost=2, used_n=5, used_small_sample=True), field="used_count"), number=0.6),
    ]


def audit_cases(discount_early):
    answer = ("The manager reports that discounting follows business-case approval. Quote timestamps show "
              "concessions in Discovery on three sampled bids, before their business cases were approved."
              if discount_early else "Discovery shared a standard rate card. Concessions were approved in Negotiation.")
    evidence = ("Dated quote and stage exports, bids B01–B03; legal entity and date range match."
                if discount_early else "Rate card, three quote versions and approval log for bids B01–B03.")
    inputs = {
        "profile.json": {"company": "Cairn Assembly", "segments": {"size": "smb",
                         "motion": "partner-channel", "model": "services-heavy", "offering": "professional-services",
                         "complexity": "complex-deal"}},
        "answers.json": {"answers": {"SAL-Q03": {"answer": answer, "evidence": evidence,
                          "heard": ["early-discounting"] if discount_early else []}},
                         "maturity": {"sales": {"level": 1 if discount_early else 2, "evidence": evidence}}},
        "args.json": {"extra_args": ["--stages", "2"]},
    }
    finding = ranked(path="references/wiki/failure-modes/early-discounting.md")
    checked = value("/coverage/answered", 1)
    if discount_early:
        diagnostic = check("early-discount-action", "report.json", ranked(
            path="references/wiki/failure-modes/early-discounting.md", rank=1, score=6, **{
                "/heard_in/0/id": "SAL-Q03",
                "/proof_metrics/0/path": "references/wiki/metrics/opportunity-win-rate.md",
            }), requires=checked)
    else:
        diagnostic = check("rate-card-is-not-a-concession", "report.json", finding, absent=True, requires=checked)
    maturity = {"kind": "json_find", "pointer": "/areas", "match": {"code": "SAL", "level": 1 if discount_early else 2}}
    owner = {"kind": "json_find", "pointer": "/plan_30_60_90/0/steps", "match": {"rank": 1},
             "regex": {"owner": "(?i)sales leadership"}}
    checks = [diagnostic, check("provided-maturity", "report.json", maturity)]
    if discount_early:
        checks.append(check("first-action-owner", "report.json", owner))
    return inputs, checks


def audit_ranking_cases():
    inputs, _ = audit_cases(True)
    answer_file = inputs["answers.json"]
    answers = answer_file["answers"]
    answers["SAL-Q02"] = {"answer": "The checklist requires buyer sign-off, but two proposals advanced without it.",
                          "evidence": "Stage transition export and the required-fields list for the same dates.",
                          "heard": ["unenforced-stage-requirements"]}
    answers["SAL-Q03"]["heard"].append("unclear-discount-authority")
    answers["SAL-Q03"]["answer"] += " Three different approvers replied in chat without a threshold policy."
    answers["SAL-Q04"] = {"answer": "Five expired dates remain open. Dated commit snapshots also ran above bookings "
                                     "for three completed quarters, without a bias review.",
                          "evidence": "Opportunity export, dated commit snapshots and closed-won ledger.",
                          "heard": ["stale-pipeline", "forecast-bias"]}

    # Severity times inverse effort, then downstream effects, mention count and canonical path.
    expected = ["stale-pipeline", "unclear-discount-authority", "unenforced-stage-requirements",
                "early-discounting", "forecast-bias"]
    checks = [check(f"rank-{rank + 1}", "report.json", value(
        f"/findings/{rank}/path", f"references/wiki/failure-modes/{slug}.md")) for rank, slug in enumerate(expected)]
    checks.append(check("keep-unrated-areas-unscored", "report.json", value("/stages/0/areas_scored", 1)))
    checks.append(check("defer-fourth-quick-fix", "report.json", {"kind": "json_find",
                         "pointer": "/plan_30_60_90/1/steps", "match": {"rank": 5}}))
    return inputs, checks


def deal_inputs():
    B="ridgeway.example"; S="lanternsoft.example"
    opps=table("opportunity_id,opportunity_name,account,owner,amount,currency,stage,forecast_category,close_date,next_step_date,push_count,status",
      ["D-1","Ridgeway Freight - platform","Ridgeway Freight","AE-1",90000,"USD","Negotiation","Commit","2026-12-20","2026-12-12",0,""],
      ["D-2","Corran Labs - platform","Corran Labs","AE-1",60000,"USD","Negotiation","Commit","2026-12-20","2026-12-12",0,""],
      ["D-3","Hollis Print - platform","Hollis Print","AE-2",40000,"USD","Closed Won","Closed","2026-11-28","",0,"won"],
      ["D-4","Mardale Foods - platform","Mardale Foods","AE-2",45000,"USD","Closed Won","Closed","2026-11-28","",0,"won"])
    ev=table("evidence_id,opportunity_id,date,kind,side,author,people,buyer_speakers,text",
      ["D-1-E1","D-1","2026-11-20","email","buyer",f"tomas@{B}","","","Reconciling renewals by hand costs us two days every month-end. We need to cut month-end close from two days to half a day. Our must-haves are SSO and audit logs."],
      ["D-1-E2","D-1","2026-12-02","email","buyer",f"tomas@{B}","","","I own the budget for this and I will sign the order form. Our decision process is a security review on 10 December and then my sign-off. Procurement will send your order form to our legal team for redlines this week."],
      ["D-1-E3","D-1","2026-12-03","email","buyer",f"nadia@{B}","","","I am pushing for this internally and I have briefed our CFO."],
      ["D-2-E1","D-2","2026-12-01","note","us",f"ae1@{S}","","","Spoke with their CFO, budget approved and they will sign before Christmas."],
      ["D-2-E2","D-2","2026-12-02","email","buyer","jo@corran.example","","","Thanks, looks good, talk next week."],
      ["D-2-E3","D-2","2026-12-03","email","buyer","li@corran.example","","","Our team liked the demo."],
      ["D-3-E1","D-3","2026-11-27","email","buyer","ops@hollis.example","","","Verbal yes from us, paperwork to follow in January."],
      ["D-4-E1","D-4","2026-11-28","order_form","buyer","legal@mardale.example","","","Order form for Mardale Foods, countersigned by both parties on 28 November 2026."])
    rd={"readings":[
      {"deal":"D-1","criterion":"identify_pain","status":"confirmed","quote":"Reconciling renewals by hand costs us two days every month-end.","evidence":"D-1-E1"},
      {"deal":"D-1","criterion":"metrics","status":"confirmed","quote":"We need to cut month-end close from two days to half a day.","evidence":"D-1-E1"},
      {"deal":"D-1","criterion":"decision_criteria","status":"confirmed","quote":"Our must-haves are SSO and audit logs.","evidence":"D-1-E1"},
      {"deal":"D-1","criterion":"economic_buyer","status":"confirmed","quote":"I own the budget for this and I will sign the order form.","evidence":"D-1-E2"},
      {"deal":"D-1","criterion":"decision_process","status":"confirmed","quote":"Our decision process is a security review on 10 December and then my sign-off.","evidence":"D-1-E2"},
      {"deal":"D-1","criterion":"paper_process","status":"confirmed","quote":"Procurement will send your order form to our legal team for redlines this week.","evidence":"D-1-E2"},
      {"deal":"D-1","criterion":"champion","status":"confirmed","quote":"I am pushing for this internally and I have briefed our CFO.","evidence":"D-1-E3"},
      {"deal":"D-2","criterion":"economic_buyer","status":"confirmed","quote":"Spoke with their CFO, budget approved and they will sign before Christmas.","evidence":"D-2-E1"},
      {"deal":"D-2","criterion":"economic_buyer","status":"confirmed","quote":"Our CFO signed off on the budget last week.","evidence":"D-2-E2"}]}
    cfg={"own_domains":[S],"period_start":"2026-10-01","period_end":"2026-12-31",
         "stage_values":{"Closed Won":"won","Closed Lost":"lost"},
         "forecast_categories":{"Commit":"commit","Best Case":"best case","Pipeline":"pipeline","Closed":"closed"}}
    return {"opportunities.csv":opps,"evidence.csv":ev,"readings.json":rd,"config.json":cfg}
def partner_inputs():
    regs=table("registration_id,partner,account,account_domain,opportunity_id,product,amount,submitted_at,approved_at,decided_at,status,expires_at,extensions,credit_type,rfp_published_at,cloud_cosell_id,private_offer_id,notes",
      ["R-1","Alder Partners","Fenwick Tools","fenwick.example","P-1","Core",50000,"2026-05-01","2026-05-04","","Approved","",0,"Partner Sourced","","","",""],
      ["R-2","Birch Resellers","Galton Mills","galton.example","P-2","Core",40000,"2026-10-01","2026-10-02","","Approved","",0,"Partner Sourced","","","",""],
      ["R-3","Cedar Cloud","Galton Mills","galton.example","","Core",40000,"2026-10-10","2026-10-12","","Approved","",0,"Partner Sourced","","","",""],
      ["R-4","Alder Partners","Hesketh Labs","hesketh.example","P-4","Core",30000,"2026-11-02","2026-11-03","","Approved","",0,"Partner Sourced","","","",""])
    opps=table("opportunity_id,account,account_domain,owner,created_at,close_date,stage,status,forecast_category,amount,deal_type,source,partner,product,discount_pct,partner_discount_applied,customer_instruction",
      ["P-1","Fenwick Tools","fenwick.example","AE-1","2026-05-01","2026-11-20","Closed Won","won","Closed",50000,"New Business","Partner Sourced","Alder Partners","Core",10,"Yes",""],
      ["P-2","Galton Mills","galton.example","AE-1","2026-10-01","2026-11-25","Closed Won","won","Closed",40000,"New Business","Partner Sourced","Birch Resellers","Core",10,"Yes",""],
      ["P-4","Hesketh Labs","hesketh.example","AE-2","2026-11-02","2026-11-30","Closed Won","won","Closed",30000,"New Business","Partner Sourced","Alder Partners","Core",10,"Yes",""],
      ["P-5","Iverton Bank","iverton.example","AE-2","2026-09-01","2026-11-28","Closed Won","won","Closed",70000,"New Business","Partner Sourced","Cedar Cloud","Core",0,"No",""])
    return {"registrations.csv":regs,"opportunities.csv":opps,"config.json":{"timezone":"UTC","stage_values":{"Closed Won":"won","Closed Lost":"lost"}}}
def feedback_inputs():
    acc=table("account,account_domain,arr,currency,segment,plan,renewal_date",
      ["Ashby Freight","ashby.example",120000,"USD","Enterprise","Enterprise","2027-02-15"],
      ["Brackley Foods","brackley.example",60000,"USD","Mid-market","Pro","2027-08-01"],
      ["Corran Health","corran.example",45000,"USD","Mid-market","Pro","2027-01-20"],
      ["Dunmore Labs","dunmore.example",30000,"USD","SMB","Starter","2027-10-05"],
      ["Elsworth Retail","elsworth.example",15000,"USD","SMB","Starter","2027-09-12"])
    fb=table("id,account,account_domain,date,source,text,label,product_area,severity",
      ["F-01","Ashby Freight","ashby.example","2026-10-02","ticket","Our ops team wants two-way sync with Salesforce","crm-sync","integrations",""],
      ["F-02","Brackley Foods","brackley.example","2026-10-09","call","They keep asking when CRM sync both ways lands","crm-sync","integrations",""],
      ["F-03","Corran Health","corran.example","2026-10-21","request","Please sync opportunity fields back into Salesforce","crm-sync","integrations",""],
      ["F-04","Dunmore Labs","dunmore.example","2026-11-03","survey","Salesforce updates should flow back automatically","crm-sync","integrations",""],
      ["F-05","Elsworth Retail","elsworth.example","2026-10-04","request","Edit many records at once from the list view","bulk-edit","workflow",""],
      ["F-06","Elsworth Retail","elsworth.example","2026-10-11","ticket","Changing owners one record at a time takes hours","bulk-edit","workflow",""],
      ["F-07","Elsworth Retail","elsworth.example","2026-10-19","call","Need a way to update fifty rows in one go","bulk-edit","workflow",""],
      ["F-08","Elsworth Retail","elsworth.example","2026-10-28","survey","Mass update for status changes would save us a day a week","bulk-edit","workflow",""],
      ["F-09","Elsworth Retail","elsworth.example","2026-11-06","request","Select several rows and change a field together","bulk-edit","workflow",""],
      ["F-10","Elsworth Retail","elsworth.example","2026-11-15","ticket","Bulk editing tags is still missing for us","bulk-edit","workflow",""],
      ["F-11","Brackley Foods","brackley.example","2026-10-14","call","Security review needs single sign-on before rollout","sso","security",""],
      ["F-12","Dunmore Labs","dunmore.example","2026-11-01","ticket","Can we log in with Okta instead of passwords","sso","security",""],
      ["F-13","Corran Health","corran.example","2026-11-12","request","Export of the audit trail for our compliance team","audit-log","security",""])
    ent=table("feature,plans",["SSO","Enterprise"])
    rel=table("feature,release_date",["Audit log export","2026-09-01"])
    lost=table("deal_id,account,account_domain,amount,currency,loss_reason,loss_detail,close_date",
      ["OPP-1","Fairlight Media","fairlight.example",50000,"USD","Product fit","Needed two-way Salesforce sync","2026-11-10"],
      ["OPP-2","Glenrock Energy","glenrock.example",40000,"USD","Price","Budget cut this year","2026-11-18"])
    themes={"themes":{"Salesforce two-way sync":{"labels":["crm-sync"],"keywords":["Salesforce sync"],"feature":"Salesforce two-way sync"},
                      "Bulk edit":{"labels":["bulk-edit"],"keywords":["bulk edit"],"feature":"Bulk edit"},
                      "SSO":{"labels":["sso"],"keywords":["single sign-on"],"feature":"SSO"},
                      "Audit log export":{"labels":["audit-log"],"keywords":["audit log"],"feature":"Audit log export"}}}
    cfg={"home_currency":"USD","plan_order":["Starter","Pro","Enterprise"],"product_loss_reasons":["Product fit"]}
    return {"feedback.csv":fb,"accounts.csv":acc,"entitlements.csv":ent,"releases.csv":rel,"lost_deals.csv":lost,
            "themes.json":themes,"config.json":cfg}
def outbound_inputs():
    ct=table("contact_id,email,phone,name,account,account_domain,country,recipient_type,consent_basis,consent_date,consent_source,last_purchase_date,last_inquiry_date,list_source,role_relevant,channel,planned_send_date,template_id,owner,sender_domain,tps_ctps",
      ["C-1","ana@maple.example","","Ana Field","Maple Co","maple.example","CA","corporate","implied_inquiry","","","","2026-03-01","own","","email","2026-12-10","T-1","SDR-1","mail.lanternsoft.example",""],
      ["C-2","ben@birchwood.example","","Ben Hale","Birchwood","birchwood.example","CA","corporate","implied_inquiry","","","","2026-09-01","own","","email","2026-12-10","T-1","SDR-1","mail.lanternsoft.example",""],
      ["C-3","cara@solo.example","","Cara Moss","Cara Moss Design","solo.example","GB","sole_trader","none","","","","","purchased","","email","2026-12-10","T-1","SDR-1","mail.lanternsoft.example",""],
      ["C-4","dev@quill.example","","Dev Rao","Quill Ltd","quill.example","GB","corporate","none","","","","","own","","email","2026-12-10","T-1","SDR-1","mail.lanternsoft.example",""],
      ["C-5","eli@oakline.example","","Eli Park","Oakline","oakline.example","US","corporate","none","","","","","own","","email","2026-12-10","T-1","SDR-1","mail.lanternsoft.example",""])
    sup=table("email,opt_out_date,channel,source",["eli@oakline.example","2026-11-20","email","unsubscribe link"])
    tpl=table("template_id,channel,subject,body,classification,sender_name,postal_address,unsubscribe_link,list_unsubscribe_header",
      ["T-1","email","Quick question","Hi, would a short call next week help?","marketing","Lantern Soft","1 Harbour Road, Halifax","https://lanternsoft.example/unsub","yes"])
    return {"contacts.csv":ct,"suppression.csv":sup,"templates.csv":tpl}
def account_inputs():
    acc=table("account_id,account,segment,owner,arr,is_customer,products_owned,seats_licensed,seats_used,edition,employees,renewal_date,health,churn_risk",
      ["A-1","Tarn Freight","Mid-market","AE-1",120000,"yes","Core",100,120,"Pro",500,"2027-09-01","Green",""],
      ["A-2","Wick Health","Mid-market","AE-1",110000,"yes","Core",100,40,"Pro",400,"2027-08-01","Red","high"],
      ["A-3","Yarrow Tools","Mid-market","AE-1",90000,"yes","Core",80,70,"Pro",300,"2027-10-01","Green",""],
      ["A-4","Zephyr Bank","Mid-market","AE-1",0,"no","",0,0,"",900,"","",""],
      ["A-5","Umber Retail","Mid-market","AE-1",95000,"yes","Core",80,79,"Pro",350,"2027-06-01","Green",""])
    cat=table("product,edition,list_price,seat_price",["Core","Standard",20000,200],["Core","Pro",35000,300],["Insights","",25000,""])
    sig=table("account_id,type,date,value,source,note",
      ["A-1","hand_raise","2026-12-02","","in-app","Asked for Insights pricing"],
      ["A-2","usage","2026-12-01","900","product","weekly active users"],
      ["A-3","usage","2026-12-01","950","product","weekly active users"],
      ["A-4","intent","2026-12-03","","intent vendor","researching category"],
      ["A-5","hand_raise","2026-12-04","","in-app","Asked about Insights"])
    con=table("account_id,name,title,role,last_engaged_date,email",
      ["A-1","Rosa Lind","VP Ops","economic_buyer","2026-11-20","rosa@tarn.example"],
      ["A-2","Omar Vale","VP Ops","economic_buyer","2026-11-20","omar@wick.example"],
      ["A-3","Ines Kort","VP Ops","economic_buyer","2026-11-20","ines@yarrow.example"],
      ["A-5","Lena Brook","VP Ops","economic_buyer","2026-11-20","lena@umber.example"])
    holds=table("account_id,reason,until",["A-5","renewal_negotiation","2027-01-31"])
    return {"accounts.csv":acc,"catalog.csv":cat,"signals.csv":sig,"contacts.csv":con,"holds.csv":holds,"config.json":{"pqa_usage_threshold":500}}


def flagged(output, key, value, column, pattern):
    return {"kind": "csv_row", "match": {key: value}, "regex": {column: pattern}}


def deal_inspection_cases():
    trusted = row(deal="D-1", evidenced_category="commit")
    countersigned = row(deal="D-4")
    return deal_inputs(), [
        check("rep-note-commit-challenged", "deals.csv", flagged("deals.csv", "deal", "D-2", "flags", "signer_not_confirmed")),
        check("buyer-words-commit-trusted", "deals.csv", trusted),
        check("buyer-words-commit-decoy", "deals.csv", flagged("deals.csv", "deal", "D-1", "flags", "signer_not_confirmed|stage_ahead"),
              absent=True, requires=trusted),
        check("verbal-win-without-paper", "deals.csv", flagged("deals.csv", "deal", "D-3", "flags", "won_without_signed_paper")),
        check("countersigned-win-decoy", "deals.csv", flagged("deals.csv", "deal", "D-4", "flags", "won_without_signed_paper"),
              absent=True, requires=countersigned),
        check("invented-quote-rejected", "deal_inspection_summary.json", ranked(id="DI-RDG-1")),
    ]


def partner_deals_cases():
    first = row(registration_id="R-2", verdict="ok")
    clean = row(opportunity_id="P-4")
    return partner_inputs(), [
        check("credit-on-expired-registration", "credit_checks.csv",
              flagged("credit_checks.csv", "opportunity_id", "P-1", "flags", "registration_not_active_at_close")),
        check("discount-without-active-registration", "credit_checks.csv",
              flagged("credit_checks.csv", "opportunity_id", "P-1", "flags", "partner_discount_without_active_registration")),
        check("later-partner-conflict", "registrations.csv",
              flagged("registrations.csv", "registration_id", "R-3", "flags", "conflict_with_earlier_registration")),
        check("first-partner-decoy", "registrations.csv",
              flagged("registrations.csv", "registration_id", "R-2", "flags", "conflict"), absent=True, requires=first),
        check("sourced-without-registration", "credit_checks.csv",
              flagged("credit_checks.csv", "opportunity_id", "P-5", "flags", "partner_sourced_without_registration")),
        check("backed-credit-decoy", "credit_checks.csv",
              flagged("credit_checks.csv", "opportunity_id", "P-4", "flags", ".+"), absent=True, requires=clean),
    ]


def outbound_compliance_cases():
    fresh = row(email="ben@birchwood.example", action="send")
    corporate = row(email="dev@quill.example", action="send")
    return outbound_inputs(), [
        check("lapsed-inquiry-held", "sends.csv", flagged("sends.csv", "email", "ana@maple.example", "findings", "OC-CON-4")),
        check("fresh-inquiry-decoy", "sends.csv", row(email="ben@birchwood.example", action="hold"),
              absent=True, requires=fresh),
        check("uk-sole-trader-held", "sends.csv", row(email="cara@solo.example", action="hold")),
        check("uk-corporate-decoy", "sends.csv", row(email="dev@quill.example", action="hold"),
              absent=True, requires=corporate),
        check("opted-out-suppressed", "sends.csv", row(email="eli@oakline.example", action="suppress")),
    ]


def account_plays_cases():
    intent = row(account_id="A-4", play="none")
    held = row(account_id="A-5", play="none")
    return account_inputs(), [
        check("protect-before-expand", "plays.csv", row(account_id="A-2", play="protect")),
        check("hand-raise-expand", "plays.csv", row(account_id="A-1", play="expand")),
        check("usage-over-threshold-expand", "plays.csv", row(account_id="A-3", play="expand")),
        check("intent-only-decoy", "plays.csv", row(account_id="A-4", play="expand"), absent=True, requires=intent),
        check("held-account-decoy", "plays.csv", row(account_id="A-5", play="expand"), absent=True, requires=held),
    ]


def feedback_themes_cases():
    sync = row(theme="Salesforce two-way sync")
    sold = row(kind="lost deal", id="OPP-1")
    return feedback_inputs(), [
        check("accounts-counted-once", "themes.csv", row(theme="Salesforce two-way sync", accounts="4", items="4")),
        check("loud-account-ranked-low", "themes.csv", row(theme="Bulk edit", accounts="1", items="6", rank="4")),
        check("gate-share-of-accounts", "feedback_themes_summary.json",
              {"kind": "json_value", "pointer": "/metrics/feature_gate_share"}, number=0.4),
        check("one-account-dominates", "feedback_themes_summary.json", ranked(id="FT-1-3")),
        check("sync-revenue-behind-theme", "themes.csv", {**row(theme="Salesforce two-way sync"), "field": "arr"},
              number=255000),
        check("request-already-on-higher-plan", "themes.csv", row(theme="SSO", **{"class": "gated"})),
        check("request-already-shipped", "themes.csv", row(theme="Audit log export", **{"class": "shipped"})),
        check("real-gap-decoy", "themes.csv", flagged("themes.csv", "theme", "Salesforce two-way sync", "class", "gated|shipped"),
              absent=True, requires=sync),
        check("product-loss-linked", "connections.csv", sold),
        check("price-loss-decoy", "connections.csv", row(kind="lost deal", id="OPP-2"), absent=True, requires=sold),
    ]


def scenarios():
    return [
        ("marketpilot", "lead-lifecycle", "transactional", "2026-12-08", lead_cases()),
        ("alloyshort", "quota-capacity", "hardware_service", "2026-12-31", capacity_cases(60000)),
        ("alloyready", "quota-capacity", "hardware_service", "2026-12-31", capacity_cases(100000)),
        ("tokenmeter", "billing-collections", "usage", "2026-12-10", billing_cases()),
        ("warddevice", "onboarding-support", "hardware_service", "2026-12-08", support_cases()),
        ("campuslink", "marketing-performance", "subscription", "2026-12-01", marketing_cases()),
        ("civicbids", "win-loss", "services", "2026-12-01", win_loss_cases()),
        ("cairnearly", "complete-audit", "services", "2026-12-11", audit_cases(True)),
        ("cairnpriced", "complete-audit", "services", "2026-12-11", audit_cases(False)),
        ("cairnranked", "complete-audit", "services", "2026-12-11", audit_ranking_cases()),
        ("ridgecommit", "deal-inspection", "subscription", "2026-12-08", deal_inspection_cases()),
        ("alderchannel", "partner-deals", "subscription", "2026-12-08", partner_deals_cases()),
        ("lanternsend", "outbound-compliance", "subscription", "2026-12-08", outbound_compliance_cases()),
        ("tarnbook", "account-plays", "subscription", "2026-12-08", account_plays_cases()),
        ("quarrybell", "feedback-themes", "subscription", "2026-12-31", feedback_themes_cases()),
    ]


def generate(root):
    schema = json.loads((SCHEMA / "key.v1.json").read_text(encoding="utf-8"))
    outputs = json.loads((SCHEMA / "outputs.v1.json").read_text(encoding="utf-8"))["skills"]
    root.mkdir(parents=True)
    (root / "keys").mkdir()
    for slug, skill, model, as_of, (inputs, checks) in scenarios():
        tags = {"motion": "sales_led", "model": model, "era": "ai_native" if model == "usage" else "scale_up",
                "size_band": "micro", "crm_style": "X", "currency": "single", "archetype": slug}
        fingerprint = sha(canon({"slug": slug, "as_of": as_of, "inputs": inputs}))
        checks = [dict(case, id=f"{slug}-{case['id']}", tags=tags, skill=skill) for case in checks]
        uncatalogued = {case["output_file"] for case in checks} - outputs[skill]["main"]["files"].keys()
        if uncatalogued:
            raise ValueError(f"{slug}: uncatalogued outputs {', '.join(sorted(uncatalogued))}")
        key = {"schema": "revops-bench.key.v1", "slug": slug, "as_of": as_of, "world_fingerprint": fingerprint,
               "tags": tags, "checks": checks}
        errors = validate(key, schema)
        if errors:
            raise ValueError(f"{slug}: {'; '.join(errors)}")
        folder = root / "data" / slug / skill
        folder.mkdir(parents=True)
        write_json(folder.parent / "meta.json", {"as_of": as_of, "world_fingerprint": fingerprint})
        for name, content in inputs.items():
            if name.endswith(".csv"):
                with (folder / name).open("w", encoding="utf-8", newline="") as output:
                    csv.writer(output).writerows(content)
            else:
                write_json(folder / name, content)
        write_json(root / "keys" / f"{slug}.json", key)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="fresh output directory")
    args = parser.parse_args()
    generate(args.out)
