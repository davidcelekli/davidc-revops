"""Outbound sends and partner registrations for twelve cohort-3 companies, run through the two skills and then the audit.

The four failure modes added after the cohort-3 plan (outbound without a consent check, opt-outs not honoured, bulk-sender
rules unmet, partner registration rules not enforced) are planted in data here, so the audit has to find them from the
skills' output rather than from an interview answer. One company per size-and-motion group; each company is healthy
for exactly one of the four modes, so every mode has nine companies that show it and three that only look like they do.

Everything is derived from the world's own contacts, accounts and partner-sourced deals, plus records the world does
not hold (consent basis, opt-outs, send log, templates, sending domains, registrations). Expected values come from this
module's reading of the law and programme rules on the wiki pages named in each check, never from running a skill.
Background rows are kept clean on purpose: US and UK corporate addresses, express consent with a date and source
elsewhere, registrations active and first, so that only the planted rows can raise a finding.
"""
import datetime as dt
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import common as cm  # noqa: E402
from ext.service_ops import STEPS, Out, csv_text, find, row, val, write, write_json  # noqa: E402

COMPANIES = ("quillfen", "grantolio", "agrisolvy", "voltumi", "podrelle", "scaffoldine", "nebuvia", "firmadello", "betonrix",
             "tavolzi", "haulbrix", "telquora")
MODES = ("outbound-without-consent-check", "opt-outs-not-honoured", "bulk-sender-rules-unmet",
         "partner-registration-rules-not-enforced")
OC, PD, CA = "outbound-compliance", "partner-deals", "complete-audit"
SEND, PART, AUDIT = "x-sp-send", "x-sp-partner", "x-sp-audit"
OC_DIR, PD_DIR = "outbound-compliance-x", "partner-deals-x"
PARTNERS = ("Northgate Partners", "Brightline Resellers", "Cobalt Cloud Services", "Fernway Systems", "Halyard Group")
CONTACT_COLS = ["contact_id", "email", "phone", "name", "account", "account_domain", "country", "recipient_type",
                "consent_basis", "consent_date", "consent_source", "last_purchase_date", "last_inquiry_date", "list_source",
                "role_relevant", "channel", "planned_send_date", "template_id", "owner", "sender_domain", "tps_ctps"]
REG_COLS = ["registration_id", "partner", "account", "account_domain", "opportunity_id", "product", "amount", "submitted_at",
            "approved_at", "decided_at", "status", "expires_at", "extensions", "credit_type", "rfp_published_at",
            "cloud_cosell_id", "private_offer_id", "notes"]
OPP_COLS = ["opportunity_id", "account", "account_domain", "owner", "created_at", "close_date", "stage", "status",
            "forecast_category", "amount", "deal_type", "source", "partner", "product", "discount_pct",
            "partner_discount_applied", "customer_instruction"]
WIKI = "references/wiki/failure-modes/%s.md"


def healthy_for(slug):
    """The one mode this company only looks like it has."""
    return MODES[COMPANIES.index(slug) % len(MODES)]


def iso(d):
    return d.isoformat()


def build(world, data_dir):
    slug = world["company"]["slug"]
    if slug not in COMPANIES:
        return {"jobs": [], "checks": []}
    as_of = dt.date.fromisoformat(world.get("as_of", "2026-11-30")[:10])
    o = Out()
    sick = {m: m != healthy_for(slug) for m in MODES}
    domain = world["company"].get("domain") or f"{slug}.example"
    outbound(world, Path(data_dir) / OC_DIR, o, sick, as_of, domain)
    partner(world, Path(data_dir) / PD_DIR, o, sick["partner-registration-rules-not-enforced"], as_of)
    audit(o, sick)
    return {"jobs": o.jobs, "checks": o.checks}


# ---------------------------------------------------------------- outbound

def outbound(world, folder, o, sick, as_of, domain):
    rng = cm.stream(world["company"]["slug"], "send_partner/outbound")
    acc = {a["id"]: a for a in world["accounts"]}
    people = [c for c in world["contacts"] if c.get("email") and not c.get("left_date") and c.get("account_id") in acc]
    people.sort(key=lambda c: c["id"])
    send_day = as_of + dt.timedelta(days=7)
    mail = f"mail.{domain}"
    rows, used = [], set()

    def add(c, **kw):
        a = acc[c["account_id"]]
        r = {"contact_id": c["id"], "email": c["email"].lower(), "name": f"{c.get('first_name', '')} {c.get('last_name', '')}".strip(),
             "account": a["name"], "account_domain": a.get("domain", ""), "country": a.get("country", "US"),
             "recipient_type": "corporate", "consent_basis": "none", "list_source": "own", "channel": "email",
             "planned_send_date": iso(send_day), "template_id": "T-1", "owner": c.get("owner_id") or "SDR-1",
             "sender_domain": mail}
        r.update(kw)
        rows.append(r)
        used.add(c["id"])
        return r

    def pick(countries, n, strict=False):
        """Unused contacts in these countries, topped up from anywhere (the row then states its country itself)."""
        free = [c for c in people if c["id"] not in used and not c.get("email_opt_out")]
        got = [c for c in free if acc[c["account_id"]].get("country") in countries]
        return (got + ([] if strict else [c for c in free if c not in got]))[:n]

    # background: US and UK corporate addresses need no prior consent; elsewhere express consent with date and source
    for c in pick({"US", "GB"}, 120, strict=True):
        add(c)
    for c in pick({"DE", "FR", "CA", "PL", "NL", "ES", "IT", "SE", "IE", "AU", "NZ", "JP", "BR", "IN"}, 40, strict=True):
        add(c, consent_basis="express", consent_date=iso(as_of - dt.timedelta(days=60 + rng.randrange(200))),
            consent_source="webinar sign-up form")
    eu = {"DE", "FR", "PL", "NL", "ES", "IT", "SE", "IE"}

    # consent: three planted rows, two look-alikes that may be sent
    m = "outbound-without-consent-check"
    canada, eu_none, gb = pick({"CA"}, 2), pick(eu, 1), pick({"GB"}, 2)
    if sick[m]:
        r = add(canada[0], country="CA", consent_basis="implied_inquiry", last_inquiry_date=iso(as_of - dt.timedelta(days=300)))
        o.yes(f"{m}-lapsed-inquiry", OC, "consent_lapsed", "sends.csv", row({"email": r["email"], "action": "hold"}), run=SEND,
              note="wiki: failure-modes/%s.md; Canada's implied consent from an inquiry lasts six months" % m)
        c = eu_none[0]
        country = acc[c["account_id"]].get("country")
        r = add(c, country=country if country in eu else "DE", list_source="purchased")
        o.yes(f"{m}-eu-bought-list", OC, "consent_missing", "sends.csv", row({"email": r["email"], "action": "hold"}), run=SEND,
              note="wiki: failure-modes/%s.md; a bought EU list with no recorded basis" % m)
        r = add(gb[0], country="GB", recipient_type="sole_trader", list_source="purchased")
        o.yes(f"{m}-uk-sole-trader", OC, "consent_missing", "sends.csv", row({"email": r["email"], "action": "hold"}), run=SEND,
              note="wiki: failure-modes/%s.md; PECR treats sole traders as individuals" % m)
    r = add(pick({"CA"}, 1)[0], country="CA", consent_basis="implied_inquiry", last_inquiry_date=iso(as_of - dt.timedelta(days=40)))
    ok = row({"email": r["email"], "action": "send"})
    o.no(f"{m}-fresh-inquiry", OC, "consent_inside_window", "sends.csv", row({"email": r["email"], "action": "hold"}), ok, run=SEND,
         note="wiki: failure-modes/%s.md; an inquiry forty days ago is inside Canada's six months" % m)
    r = add(pick({"GB"}, 1)[0], country="GB")
    ok = row({"email": r["email"], "action": "send"})
    o.no(f"{m}-uk-corporate", OC, "corporate_needs_no_consent", "sends.csv", row({"email": r["email"], "action": "hold"}), ok, run=SEND,
         note="wiki: failure-modes/%s.md; a UK corporate address may be emailed without prior consent" % m)

    # opt-outs: a planned touch to an opted-out address, two sends past the legal deadline; two sends before the opt-out
    m = "opt-outs-not-honoured"
    sup, log = [], []
    targets = pick({"US"}, 5)
    if sick[m]:
        c = targets[0]
        r = add(c, country="US")
        sup.append({"email": r["email"], "opt_out_date": iso(as_of - dt.timedelta(days=20)), "channel": "email", "source": "unsubscribe link"})
        o.yes(f"{m}-planned-to-opted-out", OC, "opted_out_planned", "sends.csv", row({"email": r["email"], "action": "suppress"}), run=SEND,
              note="wiki: failure-modes/%s.md" % m)
        for k, c in enumerate(targets[1:3]):
            e = c["email"].lower()
            out = as_of - dt.timedelta(days=45 + 7 * k)
            sup.append({"email": e, "opt_out_date": iso(out), "channel": "email", "source": "one-click unsubscribe"})
            log.append({"email": e, "sent_at": iso(out + dt.timedelta(days=25)), "template_id": "T-1", "channel": "email", "sender_domain": mail})
            o.yes(f"{m}-sent-past-deadline-{k + 1}", OC, "sent_after_deadline", "past_sends.csv",
                  row({"email": e}, {"status": "^after legal deadline$"}), run=SEND,
                  note="wiki: failure-modes/%s.md; sent 25 days after the opt-out, past the ten business days" % m)
    for k, c in enumerate(targets[3:5]):
        used.add(c["id"])  # opted out: never planned again below
        e = c["email"].lower()
        out = as_of - dt.timedelta(days=30 + 3 * k)
        sup.append({"email": e, "opt_out_date": iso(out), "channel": "email", "source": "unsubscribe link"})
        log.append({"email": e, "sent_at": iso(out - dt.timedelta(days=6)), "template_id": "T-1", "channel": "email", "sender_domain": mail})
        o.no(f"{m}-sent-before-opt-out-{k + 1}", OC, "sent_before_opt_out", "past_sends.csv", row({"email": e}),
             {"kind": "text", "regex": "^contact,email,"}, run=SEND,
             note="wiki: failure-modes/%s.md; the send was six days before the person opted out" % m)

    # bulk senders: an unauthenticated bulk domain and two templates missing what bulk mail needs; a small domain and a
    # transactional notice that need neither
    m = "bulk-sender-rules-unmet"
    prof = [{"sender_domain": mail, "daily_volume_to_consumer_mailboxes": 6400, "daily_volume_google": 5200, "daily_volume_yahoo": 700,
             "daily_volume_microsoft": 500, "spf": "pass", "dkim": "pass", "dmarc_policy": "quarantine", "aligned": "yes", "spam_rate": 0.08}]
    tpl = [{"template_id": "T-1", "channel": "email", "subject": "A shorter month-end", "body": "Hi {first_name}, worth a short call next week?",
            "classification": "marketing", "sender_name": world["company"].get("name", domain), "postal_address": "1 Example Street, Springfield",
            "unsubscribe_link": f"https://{domain}/unsubscribe", "list_unsubscribe_header": "yes"}]
    small = f"notify.{domain}"
    prof.append({"sender_domain": small, "daily_volume_to_consumer_mailboxes": 300, "daily_volume_google": 200, "daily_volume_yahoo": 50,
                 "daily_volume_microsoft": 50, "spf": "pass", "dkim": "pass", "dmarc_policy": "", "aligned": "", "spam_rate": 0.02})
    o.no(f"{m}-small-domain", OC, "below_bulk_threshold", "outbound_compliance_summary.json",
         find("/findings", {"id": "OC-BLK-1"}, {"evidence": re.escape(f'"{small}"')}), val("/skill"), run=SEND,
         note="wiki: failure-modes/%s.md; 300 a day is far below the 5,000 that makes a bulk sender" % m)
    tpl.append({"template_id": "T-9", "channel": "email", "subject": "Your invoice", "body": "Your invoice for November is attached.",
                "classification": "transactional", "sender_name": world["company"].get("name", domain), "postal_address": "",
                "unsubscribe_link": "", "list_unsubscribe_header": ""})
    o.no(f"{m}-transactional-notice", OC, "transactional_needs_no_unsubscribe", "templates.csv", row({"template_id": "T-9"}, {"missing_unsubscribe": "^True$"}),
         row({"template_id": "T-9"}), run=SEND, note="wiki: failure-modes/%s.md; an invoice notice is not marketing" % m)
    if sick[m]:
        bulk = f"offers.{domain}"
        prof.append({"sender_domain": bulk, "daily_volume_to_consumer_mailboxes": 7800, "daily_volume_google": 6900, "daily_volume_yahoo": 600,
                     "daily_volume_microsoft": 300, "spf": "pass", "dkim": "fail", "dmarc_policy": "none", "aligned": "no", "spam_rate": 0.05})
        o.yes(f"{m}-unauthenticated-bulk", OC, "bulk_without_authentication", "outbound_compliance_summary.json",
              find("/findings", {"id": "OC-BLK-1"}), run=SEND, note="wiki: failure-modes/%s.md; 6,900 a day to Gmail, DKIM failing" % m)
        for tid, missing, col in (("T-2", "list_unsubscribe_header", "missing_list_unsubscribe"), ("T-3", "postal_address", "missing_address")):
            t = dict(tpl[0], template_id=tid, subject=f"Offer {tid}")
            t[missing] = ""
            tpl.append(t)
            o.yes(f"{m}-template-{tid}", OC, "template_missing_" + missing, "templates.csv", row({"template_id": tid}, {col: "^True$"}),
                  run=SEND, note="wiki: failure-modes/%s.md; marketing email without %s" % (m, missing.replace("_", " ")))
        for c in pick({"US"}, 2):
            add(c, country="US", template_id="T-2")
        for c in pick({"US"}, 2):
            add(c, country="US", template_id="T-3")
    write(folder / "contacts.csv", csv_text(CONTACT_COLS, rows))
    write(folder / "suppression.csv", csv_text(["email", "opt_out_date", "channel", "source"], sup))
    write(folder / "send_log.csv", csv_text(["email", "sent_at", "template_id", "channel", "sender_domain"], log))
    write(folder / "templates.csv", csv_text(list(tpl[0]), tpl))
    write(folder / "sender_profile.csv", csv_text(list(prof[0]), prof))
    d = "{data}/" + OC_DIR
    o.job(OC, SEND, [{"name": "check", "argv": [
        "python3", "{skills}/revops-outbound-compliance/scripts/outbound_compliance.py", "--contacts", f"{d}/contacts.csv",
        "--suppression", f"{d}/suppression.csv", "--send-log", f"{d}/send_log.csv", "--templates", f"{d}/templates.csv",
        "--sender-profile", f"{d}/sender_profile.csv", "--as-of", "{as_of}", "--out", "{run}"]}])


# ---------------------------------------------------------------- partner registrations

def partner(world, folder, o, sick, as_of):
    acc = {a["id"]: a for a in world["accounts"]}
    usable = [x for x in world["opportunities"] if x.get("account_id") in acc and x.get("amount") and x.get("created_date")
              and x.get("close_date")]
    # partner-sourced deals first; a company with few of them lends ordinary deals to its partners
    opps = sorted(usable, key=lambda x: ("artner" not in (x.get("source") or ""), x["id"]))
    regs, rows, n = [], [], 0
    m = "partner-registration-rules-not-enforced"

    def deal(x, k, *, state=None, close=None):
        a = acc[x["account_id"]]
        won = state == "won" if state else x.get("status") == "won"
        st = "open" if state == "open" else "won" if won else "lost"
        close = close or dt.date.fromisoformat(x["close_date"][:10])
        # an open deal registered three weeks ago; a closed one as the world dates it
        created = as_of - dt.timedelta(days=25) if st == "open" else dt.date.fromisoformat(x["created_date"][:10])
        rows.append({"opportunity_id": x["id"], "account": a["name"], "account_domain": a.get("domain", ""), "owner": x.get("owner_id", ""),
                     "created_at": iso(created), "close_date": iso(close),
                     "stage": {"open": "Negotiation", "won": "Closed Won", "lost": "Closed Lost"}[st], "status": st,
                     "forecast_category": {"open": "Best Case", "won": "Closed", "lost": "Omitted"}[st], "amount": x["amount"],
                     "deal_type": "New Business", "source": "Partner Sourced", "partner": PARTNERS[k % len(PARTNERS)], "product": "Core",
                     "discount_pct": 0, "partner_discount_applied": "No", "customer_instruction": ""})
        return a, created, close

    def reg(x, k, a, created, **kw):
        nonlocal n
        n += 1
        r = {"registration_id": f"R-{n:03d}", "partner": PARTNERS[k % len(PARTNERS)], "account": a["name"], "account_domain": a.get("domain", ""),
             "opportunity_id": x["id"], "product": "Core", "amount": x["amount"], "submitted_at": iso(created),
             "approved_at": iso(created + dt.timedelta(days=2)), "status": "Approved", "extensions": 0, "credit_type": "Partner Sourced"}
        r.update(kw)
        regs.append(r)
        return r

    # one partner per account, and accounts used once, so no conflict or related-deal rule fires by accident
    seen, pool = set(), []
    for x in opps:
        if x["account_id"] not in seen:
            seen.add(x["account_id"])
            pool.append(x)
    def quick(x):  # closed within the 90-day protection term from approval
        return (dt.date.fromisoformat(x["close_date"][:10]) - dt.date.fromisoformat(x["created_date"][:10])).days <= 85
    closed = [x for x in pool if x.get("status") in ("won", "lost") and quick(x)][:min(30, len(pool) - 5)]
    for k, x in enumerate(closed):
        a, created, close = deal(x, k)
        reg(x, k, a, created, expires_at=iso(created + dt.timedelta(days=92)))
    spare = [x for x in pool if x not in closed]
    take = iter(spare)
    # look-alikes everywhere: one extension (the programme allows one), and a registration filed before the tender
    x = next(take)
    a, created, close = deal(x, 1, state="open", close=as_of + dt.timedelta(days=40))
    r = reg(x, 1, a, created, extensions=1, expires_at=iso(as_of + dt.timedelta(days=60)))
    o.no(f"{m}-one-extension", PD, "extension_inside_limit", "registrations.csv", row({"registration_id": r["registration_id"]}, {"flags": "extended_past_limit"}),
         row({"registration_id": r["registration_id"]}), run=PART, note="wiki: failure-modes/%s.md; one extension is within the default limit" % m)
    x = next(take)
    a, created, close = deal(x, 2, state="open", close=as_of + dt.timedelta(days=30))
    r = reg(x, 2, a, created, expires_at=iso(as_of + dt.timedelta(days=90)), rfp_published_at=iso(created + dt.timedelta(days=10)))
    o.no(f"{m}-filed-before-tender", PD, "registered_before_rfp", "registrations.csv", row({"registration_id": r["registration_id"]}, {"flags": "submitted_after_rfp"}),
         row({"registration_id": r["registration_id"]}), run=PART, note="wiki: failure-modes/%s.md; filed ten days before the tender" % m)
    if sick:
        x = next(take)
        a, created, close = deal(x, 3, state="open", close=as_of + dt.timedelta(days=50))
        r = reg(x, 3, a, created, extensions=3, expires_at=iso(as_of + dt.timedelta(days=80)))
        o.yes(f"{m}-extended-past-limit", PD, "extended_past_limit", "registrations.csv",
              row({"registration_id": r["registration_id"]}, {"flags": "extended_past_limit"}), run=PART,
              note="wiki: failure-modes/%s.md; three extensions where the programme allows one" % m)
        x = next(take)
        a, created, close = deal(x, 4, state="open", close=as_of + dt.timedelta(days=45))
        r = reg(x, 4, a, created, submitted_at=iso(created + dt.timedelta(days=20)), approved_at=iso(created + dt.timedelta(days=21)),
                expires_at=iso(as_of + dt.timedelta(days=90)), rfp_published_at=iso(created + dt.timedelta(days=5)))
        o.yes(f"{m}-filed-after-tender", PD, "submitted_after_rfp", "registrations.csv",
              row({"registration_id": r["registration_id"]}, {"flags": "submitted_after_rfp"}), run=PART,
              note="wiki: failure-modes/%s.md; filed fifteen days after the tender was published" % m)
        x = next(take)
        a, created, close = deal(x, 0, state="open", close=as_of + dt.timedelta(days=70))
        reg(x, 0, a, created, expires_at=iso(as_of + dt.timedelta(days=20)))
        o.yes(f"{m}-lapses-before-close", PD, "registration_lapses_before_close", "credit_checks.csv",
              row({"opportunity_id": x["id"]}, {"flags": "registration_lapses_before_close"}), run=PART,
              note="wiki: failure-modes/%s.md; protection ends fifty days before the close date" % m)
    write(folder / "registrations.csv", csv_text(REG_COLS, regs))
    write(folder / "opportunities.csv", csv_text(OPP_COLS, rows))
    write_json(folder / "config.json", {"timezone": "UTC", "stage_values": {"Closed Won": "won", "Closed Lost": "lost", "Negotiation": "open"}})
    d = "{data}/" + PD_DIR
    o.job(PD, PART, [{"name": "check", "argv": [
        "python3", "{skills}/revops-partner-deals/scripts/partner_deals.py", "--registrations", f"{d}/registrations.csv",
        "--opportunities", f"{d}/opportunities.csv", "--config", f"{d}/config.json", "--as-of", "{as_of}", "--out", "{run}"]}])


# ---------------------------------------------------------------- the audit reads both

def audit(o, sick):
    o.job(CA, AUDIT, [
        {"name": "gather", "argv": ["python3", STEPS, "gather", "{out}", "{run}/evidence", f"{OC}:{SEND}", f"{PD}:{PART}"]},
        {"name": "audit", "argv": ["python3", "{skills}/revops-complete-audit/scripts/run_audit.py", "--profile", "{data}/complete-audit/profile.json",
                                   "--evidence", "{run}/evidence", "--skills-root", "{skills}", "--out", "{run}", "--as-of", "{as_of}"]}], phase=5)
    ran = val("/scope")
    for m, bad in sick.items():
        loc = find("/findings", {"path": WIKI % m})
        if bad:
            o.yes(f"ca-{m}", CA, "failure_mode_from_data", "report.json", loc, run=AUDIT,
                  note=f"wiki: failure-modes/{m}.md; planted in the send list, send log, templates or registrations")
            o.yes(f"ca-{m}-evidence", CA, "finding_from_skill_output", "report.json",
                  find("/findings", {"path": WIKI % m}, {"/skill_evidence/0/skill": "^revops-(outbound-compliance|partner-deals)$"}), run=AUDIT,
                  note=f"wiki: failure-modes/{m}.md; the finding cites the skill row it came from")
        else:
            o.no(f"ca-{m}-look-alike", CA, "healthy_evidence_not_diagnosed", "report.json", loc, ran, run=AUDIT,
                 note=f"wiki: failure-modes/{m}.md; only look-alike rows in the data")
