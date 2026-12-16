#!/usr/bin/env python3
"""Validate clauses.json against SLOTS.md. Stdlib only; exit 1 on problems."""
import difflib
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent.parent
GROUPS = {"TERM", "PRICE", "RAMP", "USAGE", "BILLING", "SPECIAL", "RELATION", "BOILERPLATE", "DISTRACTOR"}
AFFECTS = {"arr", "revenue", "billing", "renewal", "delivery", "upgrades", "operations"}
PREFIX = {"TERM": "TERM", "PRICE": "PRICE", "RAMP": "RAMP", "USAGE": "USAGE", "BILLING": "BILLING",
          "SPECIAL": "SPECIAL", "RELATIONSHIP": "RELATION", "STANDARD": "BOILERPLATE"}
# SLOTS.md describes the distractors in prose, so their names live here.
EXTRA = {
    "distractor_marketing_statement": [], "distractor_illustrative_calculation": [],
    "distractor_other_customer_group_fee": [], "distractor_past_spend": ["amount"],
    "distractor_budgetary_estimate": ["amount"], "distractor_list_price_reference": ["amount"],
    "distractor_expired_offer": ["date"], "recital": ["vendor", "customer"],
    "signature_block": ["vendor", "customer", "signer_v", "signer_c", "date"],
}
LITERALS_OK = {"distractor_marketing_statement", "distractor_illustrative_calculation",
               "distractor_other_customer_group_fee"}
SHAPE = {"recital": 12, "signature_block": 8}
# Real companies that clause text tends to borrow. Names that are also ordinary contract words
# (Ramp, Box, Square, Oracle, ...) are left out because they would flag legitimate wording.
COMPANIES = re.compile(r"\b(Salesforce|HubSpot|Microsoft|Azure|Google|Amazon|AWS|Apple|Meta|OpenAI|Anthropic|Claude|"
                       r"ChatGPT|Snowflake|Datadog|Stripe|Zendesk|Intercom|Workday|ServiceNow|SAP|Adobe|DocuSign|"
                       r"Atlassian|Jira|GitHub|GitLab|MongoDB|Confluent|Twilio|Okta|Zuora|Chargebee|NetSuite|Coupa|"
                       r"Ariba|Gainsight|Siemens|Bosch|IBM|Cisco|Dell|Shopify|PayPal|Adyen|Deloitte|Accenture|KPMG|"
                       r"PwC|Gartner|Forrester|PostHog|Gong|Outreach|Clay|Gradia|FedEx|DHL|Nasdaq)\b")
# Spelled-out amounts of time would be facts the slot does not have.
WORD_QTY = re.compile(r"\b(two|three|four|five|six|seven|eight|nine|ten|twelve|fifteen|twenty|thirty|sixty|ninety)"
                      r"[\s-]+(?:\(|business |calendar |working )*(day|week|month|year|percent|per cent)", re.I)


def expected():
    out = {}
    for line in (HERE / "SLOTS.md").read_text(encoding="utf-8").splitlines():
        head, sep, body = line.partition(": ")
        group = PREFIX.get(head.split(" ")[0]) if sep else None
        if not group:
            continue
        for item in body.rstrip(".").split("; "):
            m = re.match(r"\s*([a-z][a-z0-9_]+)", item)
            if not m:
                sys.exit(f"cannot parse slot in SLOTS.md: {item!r}")
            names = list(re.findall(r"\{(\w+)\}", item))
            if group == "RELATION" and m[1] != "entire_agreement":
                names += ["prev_order", "prev_date"]
            out[m[1]] = (group, set(names))
    for name, names in EXTRA.items():
        out[name] = ("DISTRACTOR" if name.startswith("distractor") else "BOILERPLATE", set(names))
    return out


def main():
    bad = []
    doc = json.loads((HERE / "clauses.json").read_text(encoding="utf-8"))
    slots, want = doc["slots"], expected()
    if doc.get("schema") != "revops-bench.clauses.v1":
        bad.append("wrong schema")
    bad += [f"missing slot {s}" for s in want if s not in slots]
    bad += [f"unknown slot {s}" for s in slots if s not in want]
    texts, ids, total = {}, set(), 0
    for name, slot in slots.items():
        group, names = want.get(name, (slot["group"], set(slot["placeholders"])))
        if slot["group"] != group or group not in GROUPS:
            bad.append(f"{name}: group {slot['group']}, expected {group}")
        if set(slot["placeholders"]) != names:
            bad.append(f"{name}: declares {slot['placeholders']}, SLOTS.md has {sorted(names)}")
        if not isinstance(slot["standard"], bool) or not set(slot["affects"]) <= AFFECTS:
            bad.append(f"{name}: bad standard or affects")
        if slot["wiki"] and not (REPO / slot["wiki"]).is_file():
            bad.append(f"{name}: wiki page not found {slot['wiki']}")
        vs = slot["variants"]
        size = SHAPE.get(name, {"BOILERPLATE": 4, "DISTRACTOR": 6}.get(group, 8))
        counts = [sum(v["style"] == s for v in vs) for s in ("plain", "unusual")]
        if counts != [size // 2, size // 2]:
            bad.append(f"{name}: plain/unusual counts {counts}, expected {size // 2} each")
        if {(v["style"], v["set"]) for v in vs} != {(a, b) for a in ("plain", "unusual") for b in ("dev", "held")}:
            bad.append(f"{name}: each style needs both dev and held variants")
        for v in vs:
            total += 1
            vid, text = v["id"], v["text"]
            if vid in ids:
                bad.append(f"{vid}: duplicate id")
            ids.add(vid)
            if not (text + v["heading"]).isascii():
                bad.append(f"{vid}: not ASCII")
            if COMPANIES.search(text + " " + v["heading"]):
                bad.append(f"{vid}: real company name")
            if not v["heading"].strip():
                bad.append(f"{vid}: empty heading")
            if set(re.findall(r"\{([^{}]*)\}", text)) != set(slot["placeholders"]):
                bad.append(f"{vid}: placeholders differ from declared")
            bare = re.sub(r"\{\w+\}", " ", text)
            if "{" in bare or "}" in bare:
                bad.append(f"{vid}: stray brace")
            if name not in LITERALS_OK and (re.search(r"\d", bare + v["heading"]) or WORD_QTY.search(bare)):
                bad.append(f"{vid}: number that is not a placeholder")
            words = len(text.split())
            if group == "BOILERPLATE" and name not in SHAPE and not 60 <= words <= 160:
                bad.append(f"{vid}: {words} words, expected 60-160")
            key = " ".join(text.lower().split())
            if key in texts:
                bad.append(f"{vid}: same text as {texts[key]}")
            texts[key] = vid
        for i, v in enumerate(vs):
            for w in vs[i + 1:]:
                ratio = difflib.SequenceMatcher(None, v["text"].split(), w["text"].split(), autojunk=False).ratio()
                if ratio > 0.6 and name != "signature_block":
                    bad.append(f"{v['id']} ~ {w['id']}: near-duplicate ({ratio:.2f})")
    for line in bad:
        print("PROBLEM", line)
    print(f"{len(slots)} slots, {total} variants, {len(bad)} problems")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
