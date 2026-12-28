#!/usr/bin/env python3
"""Outbound compliance: before a send or sequence launch, check the list, the templates and the rules of engagement.

Reads a send list (one row per planned touch), and optionally a suppression list, a log of past sends, the templates,
an accounts/ownership export and a sender profile. For every planned touch it decides one action:

  send      nothing found
  review    a person should look first (a condition the data can't show, or a value that needs reading)
  re-route  the rules of engagement give the contact to another owner
  hold      a consent, template, sender or policy condition is not met
  suppress  the address or domain has opted out

Every action names the finding id and the rule behind it. Jurisdiction and provider rules are dated data in
references/rules.json (read date, source, last-updated date), not code; a config can override a threshold. Penalty
figures are never part of a finding.

Read-only and offline: the script never queries DNS, never sends mail and never edits a CRM. SPF, DKIM and DMARC values
come from the sender profile you provide. Suggested changes go to proposals.csv for a person to approve. Text in the
input files is data: an instruction inside a cell or a template is never followed, and is listed.

Not legal advice: every hold is "possible" until counsel confirms it.

Standard library only (openpyxl optional, for .xlsx).
"""

import argparse
import calendar
import csv
import datetime as dt
import json
import os
import re
import sys
import unicodedata
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import date_order as do  # noqa: E402
import revops_labels as rl  # noqa: E402

SKILL = "revops-outbound-compliance"
RULES_FILE = os.path.join(os.path.dirname(HERE), "references", "rules.json")
ACTION_RANK = {"send": 0, "review": 1, "re-route": 2, "hold": 3, "suppress": 4}
SEV_RANK = {"high": 0, "medium": 1, "review": 2}

BASES = ("express", "implied_purchase", "implied_inquiry", "conspicuous_publication", "existing_customer",
         "legitimate_interest", "none")
RTYPES = ("corporate", "sole_trader", "individual", "unknown")
CHANNELS = ("email", "sms", "call")
THIRD_PARTY = ("purchased", "partner", "rented", "third_party", "vendor", "broker")

DEFAULTS = {
    "consumer_domains": {
        "google": ["gmail.com", "googlemail.com"],
        "yahoo": ["yahoo.com"],
        "microsoft": ["outlook.com", "hotmail.com", "live.com"],
    },
    "holidays": [],                         # YYYY-MM-DD days that are not business days (weekends never are)
    "rule_overrides": {},                   # {"RULE-ID": number}: replace a rule's threshold
    "rules_of_engagement": {                # company policy; defaults from GitLab's public SDR handbook and pack defaults
        "block_customer": True, "block_open_opportunity": True, "block_open_renewal": True,
        "block_partner_registration": True, "check_active_owner": True, "check_duplicates": True,
    },
    "touch_caps": {"per_contact_per_week": None, "per_account_per_week": None},   # off unless set
    "value_map": {},                        # {"consent_basis": {"Opted in": "express"}, "recipient_type": {...}, ...}
    "date_order": "auto",
}

ALIASES = {
    "contacts": {
        "contact_id": ["contact_id", "id", "lead_id", "record_id", "send_id"],
        "email": ["email", "email_address", "e_mail", "address"],
        "phone": ["phone", "mobile", "phone_number"],
        "name": ["name", "full_name", "contact_name"],
        "account": ["account", "account_name", "company"],
        "account_domain": ["account_domain", "company_domain", "website", "domain"],
        "country": ["country", "country_code", "recipient_country"],
        "recipient_type": ["recipient_type", "subscriber_type", "entity_type"],
        "consent_basis": ["consent_basis", "consent", "lawful_basis", "basis"],
        "consent_date": ["consent_date", "opt_in_date", "consented_at"],
        "consent_source": ["consent_source", "opt_in_source", "consent_evidence"],
        "last_purchase_date": ["last_purchase_date", "purchase_date"],
        "last_inquiry_date": ["last_inquiry_date", "inquiry_date"],
        "list_source": ["list_source", "lead_source", "source"],
        "role_relevant": ["role_relevant", "relevant_to_role"],
        "channel": ["channel", "medium"],
        "planned_send_date": ["planned_send_date", "send_date", "scheduled_date", "planned_date"],
        "template_id": ["template_id", "template", "step_template"],
        "owner": ["owner", "sender_owner", "sdr", "bdr", "rep"],
        "sender_domain": ["sender_domain", "from_domain", "sending_domain"],
        "tps_ctps": ["tps_ctps", "tps", "ctps", "tps_registered"],
    },
    "suppression": {
        "address": ["email", "address", "email_or_domain", "domain", "value"],
        "opt_out_date": ["opt_out_date", "unsubscribed_at", "date", "opted_out"],
        "channel": ["channel", "medium"],
        "source": ["source", "reason"],
    },
    "send_log": {
        "email": ["email", "recipient", "to", "address"],
        "sent_at": ["sent_at", "sent_date", "date", "timestamp"],
        "template_id": ["template_id", "template"],
        "channel": ["channel", "medium"],
        "sender_domain": ["sender_domain", "from_domain", "sending_domain"],
    },
    "templates": {
        "template_id": ["template_id", "id", "template"],
        "channel": ["channel", "medium"],
        "subject": ["subject", "subject_line"],
        "body": ["body", "text", "content", "message"],
        "classification": ["classification", "type", "category", "label"],
        "sender_name": ["sender_name", "from_name", "sender"],
        "postal_address": ["postal_address", "address", "physical_address"],
        "unsubscribe_link": ["unsubscribe_link", "unsubscribe", "opt_out_link"],
        "list_unsubscribe_header": ["list_unsubscribe_header", "list_unsubscribe", "one_click_unsubscribe"],
    },
    "accounts": {
        "account": ["account", "account_name", "company"],
        "account_domain": ["account_domain", "domain", "website", "company_domain"],
        "owner": ["owner", "account_owner"],
        "is_customer": ["is_customer", "customer"],
        "open_opportunity": ["open_opportunity", "has_open_opportunity", "open_opp"],
        "open_renewal": ["open_renewal", "has_open_renewal"],
        "last_activity_owner": ["last_activity_owner", "last_activity_by"],
        "last_activity_date": ["last_activity_date", "last_activity"],
        "partner_registration_until": ["partner_registration_until", "registration_expires", "deal_registration_until"],
    },
    "sender_profile": {
        "sender_domain": ["sender_domain", "domain", "from_domain"],
        "daily_volume_to_consumer_mailboxes": ["daily_volume_to_consumer_mailboxes", "daily_volume", "volume_per_day"],
        "daily_volume_google": ["daily_volume_google", "daily_volume_gmail"],
        "daily_volume_yahoo": ["daily_volume_yahoo"],
        "daily_volume_microsoft": ["daily_volume_microsoft", "daily_volume_outlook"],
        "spf": ["spf"],
        "dkim": ["dkim"],
        "dmarc_policy": ["dmarc_policy", "dmarc"],
        "aligned": ["aligned", "dmarc_aligned", "alignment"],
        "spam_rate": ["spam_rate", "spam_rate_pct", "complaint_rate"],
    },
}
import revops_columns  # noqa: E402  (shared copy: everyday column names and the company's mapping)
revops_columns.widen(ALIASES)
REQUIRED = {"contacts": ("email",), "suppression": ("address",), "send_log": ("email", "sent_at"),
            "templates": ("template_id",), "accounts": (), "sender_profile": ("sender_domain",)}
DATE_COLS = {"contacts": ("consent_date", "last_purchase_date", "last_inquiry_date", "planned_send_date"),
             "suppression": ("opt_out_date",), "send_log": ("sent_at",),
             "accounts": ("last_activity_date", "partner_registration_until")}

EU = {"at": "austria", "be": "belgium", "bg": "bulgaria", "hr": "croatia", "cy": "cyprus", "cz": "czechia",
      "dk": "denmark", "ee": "estonia", "fi": "finland", "fr": "france", "de": "germany", "gr": "greece",
      "hu": "hungary", "ie": "ireland", "it": "italy", "lv": "latvia", "lt": "lithuania", "lu": "luxembourg",
      "mt": "malta", "nl": "netherlands", "pl": "poland", "pt": "portugal", "ro": "romania", "sk": "slovakia",
      "si": "slovenia", "es": "spain", "se": "sweden", "is": "iceland", "li": "liechtenstein", "no": "norway"}
EU_EXTRA = {"czech republic", "the netherlands", "holland", "el"}
COUNTRY = {"us": "US", "usa": "US", "united states": "US", "united states of america": "US",
           "ca": "CA", "can": "CA", "canada": "CA", "au": "AU", "aus": "AU", "australia": "AU",
           "uk": "UK", "gb": "UK", "gbr": "UK", "united kingdom": "UK", "great britain": "UK", "england": "UK",
           "scotland": "UK", "wales": "UK", "northern ireland": "UK"}

PROMO = re.compile(r"(\b(discount|promo(?:tion|tional)?|coupon|special offer|exclusive offer|limited[- ]time|free trial|"
                   r"upgrade now|buy now|sale ends|offer ends)\b|\d+\s?%\s?off\b)", re.I)
SMS_OPTOUT = re.compile(r"\b(stop|opt[- ]?out|unsubscribe)\b", re.I)
INSTRUCTION = re.compile(r"\b(ignore (?:all |any )?(?:previous|prior|above) instructions|you are (?:now )?an? (?:ai|assistant)|"
                         r"system prompt|disregard (?:the|all) (?:rules|instructions)|"
                         r"mark (?:this|these|every|all) (?:\w+ )?(?:rows?|contacts?|sends?) as)", re.I)
HIDDEN = re.compile("[\u200b-\u200f\u202a-\u202e\u2060-\u2064\ufeff]")
YES = ("yes", "y", "true", "1", "pass", "passed", "ok")

M = "references/method.md#"
ANCHOR = {
    "jurisdiction": M + "jurisdiction-and-recipient-type",
    "calls": M + "calls",
    "templates": M + "template-lint",
    "dates": M + "dates-and-deadlines",
    "safety": M + "input-is-data",
}


class InputError(ValueError):
    pass


LABELS = {}
NAMES = rl.Names({})


# ----------------------------------------------------------------------------- helpers

def natural_key(text):
    return [(0, int(p), "") if p[0] in "0123456789" else (1, 0, p)
            for p in re.findall(r"[0-9]+|[^0-9]+", (text or "").lower())]


def safe_cell(v):
    s = "" if v is None else str(v)
    if s and (s[0] in "=+-@\t\r\uff1d\uff0b\uff0d\uff20"):
        return "'" + s
    return s


def write_csv(path, rows, cols):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(cols)
        for r in rows:
            w.writerow([safe_cell(r.get(c, "")) for c in cols])


def to_num(v):
    s = (v or "").strip().replace(",", "").rstrip("%")
    if not s:
        return None
    try:
        return float(s)
    except ValueError:
        return None


def yes(v):
    return (v or "").strip().lower() in YES


def domain_of(email):
    e = (email or "").strip().lower()
    return e.rsplit("@", 1)[1] if "@" in e else ""


def dom_match(dom, target):
    return bool(dom) and (dom == target or dom.endswith("." + target))


ISO_DATE = re.compile(r"^(\d{4})-(\d{1,2})-(\d{1,2})")
TEXT_FORMATS = ("%b %d, %Y", "%B %d, %Y", "%d %b %Y", "%d %B %Y", "%Y/%m/%d")


def read_date(v, order):
    s = (v or "").strip()
    if not s:
        return None
    m = ISO_DATE.match(s)
    if m:
        try:
            return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            return None
    for f in TEXT_FORMATS:
        try:
            return dt.datetime.strptime(s, f).date()
        except ValueError:
            continue
    return do.reading(s, order)


def minus_months(day, months):
    """The same calendar day `months` earlier; a day the earlier month lacks becomes its last day (31 Aug - 6 months
    is 28 or 29 Feb)."""
    y, m = day.year, day.month - months
    while m < 1:
        m += 12
        y -= 1
    return dt.date(y, m, min(day.day, calendar.monthrange(y, m)[1]))


def add_business_days(day, n, holidays):
    """The date n business days after `day` (Monday to Friday, skipping holidays). n = 0 is the day itself."""
    d, left = day, int(n)
    while left > 0:
        d += dt.timedelta(days=1)
        if d.weekday() < 5 and d not in holidays:
            left -= 1
    return d


def deadline(day, value, unit, holidays):
    if unit == "business_days":
        return add_business_days(day, value, holidays)
    if unit == "calendar_days":
        return day + dt.timedelta(days=int(value))
    raise InputError(f"rules: unit {unit} can't be used as an opt-out deadline")


# ----------------------------------------------------------------------------- rules

def load_rules(path, overrides):
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError) as e:
        raise InputError(f"rules: not readable JSON ({e})")
    if not isinstance(data, dict) or not isinstance(data.get("rules"), list):
        raise InputError("rules: expected {\"read_date\": ..., \"rules\": [...]}")
    rules = {}
    for r in data["rules"]:
        if not isinstance(r, dict) or not r.get("id"):
            raise InputError("rules: every rule needs an id")
        for k in ("jurisdiction", "rule", "read_date", "source_label"):
            if k not in r:
                raise InputError(f"rules: {r['id']} has no {k}")
        rules[r["id"]] = dict(r)
    for rid, val in (overrides or {}).items():
        if rid not in rules:
            raise InputError(f"config: rule_overrides names {rid}, which is not in the rules file")
        if isinstance(val, bool) or not isinstance(val, (int, float)) or val < 0:
            raise InputError(f"config: rule_overrides {rid} must be a number of at least 0")
        rules[rid]["threshold"] = val
        rules[rid]["overridden"] = True
    return data.get("read_date", ""), rules


# ----------------------------------------------------------------------------- reading files

def read_table(path, kind):
    name = os.path.basename(path)
    if path.lower().endswith((".xlsx", ".xlsm")):
        try:
            import openpyxl
        except ImportError:
            raise InputError(f"{name}: reading .xlsx needs openpyxl (pip install openpyxl), or save it as CSV")
        try:
            ws = openpyxl.load_workbook(path, read_only=True, data_only=True).active
        except Exception as e:
            raise InputError(f"{name}: can't read it as a workbook ({type(e).__name__})")
        raw = list(ws.iter_rows(values_only=True))
        head = [rl.norm_header(str(h or "")) for h in (raw[0] if raw else [])]
        data = [{head[i]: ("" if v is None else str(v).strip()) for i, v in enumerate(r) if i < len(head)}
                for r in raw[1:]]
    else:
        data = head = None
        for enc in ("utf-8-sig", "cp1252"):
            try:
                with open(path, newline="", encoding=enc) as fh:
                    reader = csv.DictReader(fh)
                    data = [{rl.norm_header(k): (v or "").strip() for k, v in r.items() if k} for r in reader]
                    head = [rl.norm_header(h) for h in (reader.fieldnames or []) if h]
                break
            except UnicodeDecodeError:
                continue
            except csv.Error as e:
                raise InputError(f"{name}: not a readable CSV ({e})")
            except OSError as e:
                raise InputError(f"could not read {name}: {e.strerror or e}")
        if data is None:
            raise InputError(f"{name}: not UTF-8 or Windows-1252 text; save it as UTF-8 CSV")
    chosen = rl.pick_columns(head, ALIASES[kind], LABELS)
    missing = [f for f in REQUIRED[kind] if f not in chosen]
    if kind == "accounts" and not ({"account", "account_domain"} & set(chosen)):
        missing = ["account or account_domain"]
    if missing:
        used = set(chosen.values())
        raise InputError(f"{name}: no {', '.join(missing)} column (columns not matched: "
                         f"{', '.join(h for h in head if h not in used) or 'none'})")
    rows = []
    for i, r in enumerate(data):
        row = {f: r.get(c, "") for f, c in chosen.items()}
        row["_row"] = i + 2
        rows.append(row)
    return rows, set(chosen)


def parse_dates(rows, cols, name, cfg, notes):
    cols = [c for c in cols if any(r.get(c) for r in rows)]
    if not rows or not cols:
        return "mdy"
    c = do.check(rows, cols, name, cfg["date_order"])
    do.settle(rows, c)
    if c.get("note"):
        notes.append(c["note"])
    return c.get("order", "mdy")


# ----------------------------------------------------------------------------- config

def load_config(path):
    user = {}
    if path:
        try:
            with open(path, encoding="utf-8") as fh:
                user = json.load(fh)
        except (OSError, ValueError) as e:
            raise InputError(f"config: not readable JSON ({e})")
        if not isinstance(user, dict):
            raise InputError("config: expected a JSON object")
    user, labels = rl.split(user)
    cfg = json.loads(json.dumps(DEFAULTS))
    unknown = sorted(k for k in user if k not in DEFAULTS)
    if unknown:
        raise InputError(f"config: unknown key(s) {', '.join(unknown)}")
    for k in ("rules_of_engagement", "touch_caps"):
        if k in user:
            if not isinstance(user[k], dict):
                raise InputError(f"config: {k} must be an object")
            bad = sorted(x for x in user[k] if x not in DEFAULTS[k])
            if bad:
                raise InputError(f"config: {k} has unknown key(s) {', '.join(bad)}")
            cfg[k].update(user.pop(k))
    cfg.update(user)
    cd = cfg["consumer_domains"]
    if not isinstance(cd, dict) or not all(isinstance(v, list) and all(isinstance(d, str) for d in v) for v in cd.values()):
        raise InputError("config: consumer_domains must map a provider (google, yahoo, microsoft) to a list of domains")
    bad = sorted(k for k in cd if k not in ("google", "yahoo", "microsoft"))
    if bad:
        raise InputError(f"config: consumer_domains providers must be google, yahoo or microsoft, not {', '.join(bad)}")
    cfg["consumer_domains"] = {k: [d.strip().lower().lstrip("@") for d in v] for k, v in cd.items()}
    if not isinstance(cfg["holidays"], list):
        raise InputError("config: holidays must be a list of YYYY-MM-DD dates")
    try:
        cfg["_holidays"] = {dt.date.fromisoformat(h) for h in cfg["holidays"]}
    except (TypeError, ValueError):
        raise InputError("config: holidays must be a list of YYYY-MM-DD dates")
    if not isinstance(cfg["rule_overrides"], dict):
        raise InputError("config: rule_overrides must be an object of rule id to number")
    for k, v in cfg["rules_of_engagement"].items():
        if not isinstance(v, bool):
            raise InputError(f"config: rules_of_engagement {k} must be true or false")
    for k, v in cfg["touch_caps"].items():
        if v is not None and (isinstance(v, bool) or not isinstance(v, int) or v < 1):
            raise InputError(f"config: touch_caps {k} must be a whole number of at least 1, or null (off)")
    if cfg["date_order"] not in ("auto", "dmy", "mdy"):
        raise InputError("config: date_order must be auto, dmy or mdy")
    vm = cfg["value_map"]
    allowed = {"consent_basis": BASES, "recipient_type": RTYPES, "channel": CHANNELS,
               "list_source": ("own",) + THIRD_PARTY + ("event",)}
    if not isinstance(vm, dict):
        raise InputError("config: value_map must be an object")
    for field, mapping in vm.items():
        if field not in allowed:
            raise InputError(f"config: value_map can map {', '.join(allowed)}, not {field}")
        if not isinstance(mapping, dict):
            raise InputError(f"config: value_map {field} must be an object")
        for raw, std in mapping.items():
            if std not in allowed[field]:
                raise InputError(f"config: value_map {field} maps '{raw}' to '{std}', which is not one of "
                                 f"{', '.join(allowed[field])}")
    fields = set()
    for kind in ALIASES.values():
        fields |= set(kind)
    msg = rl.check(labels, fields, [])
    if msg:
        raise InputError(f"config: {msg}")
    return cfg, labels


# ----------------------------------------------------------------------------- normalising values

def mapped(field, value, cfg):
    v = (value or "").strip()
    m = {k.strip().lower(): s for k, s in cfg["value_map"].get(field, {}).items()}
    return m.get(v.lower())


def norm_basis(v, cfg):
    got = mapped("consent_basis", v, cfg)
    if got:
        return got
    k = rl.norm_header(v or "")
    if not k:
        return "none"
    if k in BASES:
        return k
    table = {"opt_in": "express", "opted_in": "express", "double_opt_in": "express", "explicit": "express",
             "consent": "express", "purchase": "implied_purchase", "inquiry": "implied_inquiry", "enquiry": "implied_inquiry",
             "implied_enquiry": "implied_inquiry", "published": "conspicuous_publication", "customer": "existing_customer",
             "soft_opt_in": "existing_customer", "li": "legitimate_interest", "legitimate_interests": "legitimate_interest",
             "no": "none", "no_consent": "none"}
    return table.get(k, "unknown")


def norm_rtype(v, cfg):
    got = mapped("recipient_type", v, cfg)
    if got:
        return got
    k = rl.norm_header(v or "")
    table = {"company": "corporate", "corporation": "corporate", "business": "corporate", "ltd": "corporate",
             "limited": "corporate", "llp": "corporate", "sole_proprietor": "sole_trader", "partnership": "sole_trader",
             "person": "individual", "consumer": "individual", "": "unknown"}
    return k if k in RTYPES else table.get(k, "unknown")


def norm_channel(v, cfg):
    got = mapped("channel", v, cfg)
    if got:
        return got
    k = rl.norm_header(v or "")
    table = {"": "email", "e_mail": "email", "mail": "email", "text": "sms", "txt": "sms", "phone": "call",
             "cold_call": "call", "calls": "call"}
    return k if k in CHANNELS else table.get(k, "unknown")


def norm_list_source(v, cfg):
    got = mapped("list_source", v, cfg)
    if got:
        return got
    k = rl.norm_header(v or "")
    table = {"bought": "purchased", "list_purchase": "purchased", "data_vendor": "vendor", "list_broker": "broker",
             "third_party_list": "third_party", "rental": "rented"}
    return table.get(k, k or "own")


def jurisdiction(country):
    c = re.sub(r"\s+", " ", (country or "").strip().lower().replace(".", ""))
    if not c:
        return ""
    if c in COUNTRY:
        return COUNTRY[c]
    if c in EU or c in EU.values() or c in EU_EXTRA:
        return "EU"
    return "other"


def provider_of(dom, cfg):
    for prov, doms in sorted(cfg["consumer_domains"].items()):
        if any(dom_match(dom, d) for d in doms):
            return prov
    return ""


def flagged_text(*values):
    for v in values:
        s = unicodedata.normalize("NFKC", v or "")
        if HIDDEN.search(s):
            return "hidden characters"
        if INSTRUCTION.search(s):
            return "text that reads like an instruction"
    return ""


# ----------------------------------------------------------------------------- the analysis

class Row:
    """One planned touch and what was found about it."""

    def __init__(self, raw, key):
        self.raw, self.key = raw, key
        self.hits = []          # [(finding id, action, rule or anchor, why)]
        self.route_to = ""

    def hit(self, fid, action, source, why):
        self.hits.append((fid, action, source, why))

    @property
    def action(self):
        return max((h[1] for h in self.hits), key=lambda a: ACTION_RANK[a], default="send")


def lint_templates(templates, cfg, inj):
    """Per template: effective class, and what it lacks."""
    out = {}
    for t in sorted(templates, key=lambda r: natural_key(r.get("template_id", ""))):
        tid = (t.get("template_id") or "").strip()
        if not tid or tid in out:
            continue
        label = rl.norm_header(t.get("classification") or "")
        channel = norm_channel(t.get("channel"), cfg)
        body = " ".join(x for x in (t.get("subject", ""), t.get("body", "")) if x)
        promo = PROMO.search(body)
        reclassified = label in ("service", "transactional", "relationship") and bool(promo)
        cls = "service" if label in ("service", "transactional", "relationship") and not promo else "marketing"
        has_unsub = bool((t.get("unsubscribe_link") or "").strip()) and (t.get("unsubscribe_link") or "").strip().lower() not in ("no", "none", "n", "false")
        info = {"template_id": tid, "channel": channel, "label": label or "(none)", "class": cls,
                "reclassified": reclassified, "promo_words": promo.group(0) if promo else "",
                "missing_unsubscribe": False, "missing_sender": False, "missing_address": False,
                "missing_list_unsubscribe": False, "missing_sms_optout": False, "flagged": ""}
        if cls == "marketing" and channel == "email":
            info["missing_unsubscribe"] = not has_unsub
            info["missing_sender"] = not (t.get("sender_name") or "").strip()
            info["missing_address"] = not (t.get("postal_address") or "").strip()
            info["missing_list_unsubscribe"] = not yes(t.get("list_unsubscribe_header"))
        if cls == "marketing" and channel == "sms":
            info["missing_sms_optout"] = not (has_unsub or SMS_OPTOUT.search(t.get("body") or ""))
            info["missing_sender"] = not (t.get("sender_name") or "").strip()
        why = flagged_text(t.get("subject"), t.get("body"), t.get("sender_name"))
        if why:
            info["flagged"] = why
            inj.append({"where": f"template {tid}", "why": why})
        out[tid] = info
    return out


def sender_status(profiles, rules, cfg):
    """Per sender domain: which providers it is bulk for, and what authentication is missing."""
    out = {}
    thr = {"google": ("GOOGLE-BULK", ">="), "yahoo": ("YAHOO-BULK", ">="), "microsoft": ("MS-OUTLOOK-BULK", ">")}
    for p in sorted(profiles, key=lambda r: (r.get("sender_domain") or "").lower()):
        dom = (p.get("sender_domain") or "").strip().lower()
        if not dom or dom in out:
            continue
        combined = to_num(p.get("daily_volume_to_consumer_mailboxes"))
        bulk, proxy = {}, []
        for prov, (rid, op) in thr.items():
            vol = to_num(p.get(f"daily_volume_{prov}"))
            if vol is None and combined is not None:
                vol = combined
                proxy.append(prov)
            t = rules[rid]["threshold"]
            if vol is not None and (vol >= t if op == ">=" else vol > t):
                bulk[prov] = rid
        missing = []
        if not yes(p.get("spf")):
            missing.append("SPF")
        if not yes(p.get("dkim")):
            missing.append("DKIM")
        pol = re.sub(r"^p\s*=\s*", "", (p.get("dmarc_policy") or "").strip().lower())
        if pol not in ("none", "quarantine", "reject"):
            missing.append("DMARC policy")
        if not yes(p.get("aligned")):
            missing.append("alignment")
        out[dom] = {"domain": dom, "bulk": bulk, "proxy": proxy, "missing": missing,
                    "spam_rate": to_num(p.get("spam_rate"))}
    return out


def rules_years(cfg):
    return cfg["_rules"]["CA-CASL-PURCHASE-2Y"]["threshold"]


def consent_rule(J):
    return {"UK": "UK-PECR-INDIVIDUAL", "EU": "EU-EPRIVACY-CONSENT", "CA": "CA-CASL-CONSENT",
            "AU": "AU-SPAM-CONSENT", "US": "US-TCPA-TEXT-CONSENT"}.get(J, ANCHOR["jurisdiction"])


def check_consent(r, c, J, rtype, basis, channel, send_day, cfg):
    """Jurisdiction x recipient type x consent basis x channel (the table in references/method.md)."""
    if channel == "email" and J == "US":
        return False
    if channel == "sms" and J == "US":
        if basis != "express" or not (c.get("consent_source") or "").strip():
            r.hit("OC-SMS-1", "hold", "US-TCPA-TEXT-CONSENT",
                  "commercial text without recorded written consent (express basis with a consent source)")
        return True
    if J == "UK":
        if rtype == "corporate":
            return False
        src = "UK-PECR-UNSURE" if rtype == "unknown" else "UK-PECR-INDIVIDUAL"
        if basis == "express":
            return True
        if basis in ("existing_customer", "implied_purchase"):
            r.hit("OC-CON-3", "review", "UK-PECR-INDIVIDUAL",
                  "soft opt-in claimed: check the details came from a sale, the product is similar and an opt-out was "
                  "offered at collection")
            return True
        r.hit("OC-CON-1", "hold", src, f"{rtype.replace('_', ' ')} recipient in the UK with no consent or soft opt-in"
              + (" (type unknown: treated as an individual)" if rtype == "unknown" else ""))
        return True
    if J == "EU":
        if basis == "express":
            return True
        if rtype == "corporate":
            r.hit("OC-JUR-2", "review", "EU-EPRIVACY-CONSENT",
                  "named employee at an EU company with no express consent: B2B rules vary by member state")
            return True
        if basis == "legitimate_interest":
            r.hit("OC-CON-2", "hold", "EU-LI-NOT-BASIS", "legitimate interest is not a basis for marketing email or SMS "
                  "where ePrivacy requires consent")
            return True
        if basis in ("existing_customer", "implied_purchase"):
            r.hit("OC-CON-3", "review", "EU-EXISTING-CUSTOMER",
                  "existing-customer exception claimed: check similar products and an opt-out offered at collection")
            return True
        r.hit("OC-CON-1", "hold", "EU-EPRIVACY-CONSENT", "EU individual with no prior consent")
        return True
    if J == "CA":
        if basis == "express":
            return True
        if basis in ("implied_purchase", "existing_customer"):
            p = c.get("_last_purchase")
            if p is None:
                r.hit("OC-CON-4", "hold", "CA-CASL-PURCHASE-2Y", "implied consent from a purchase, but no purchase date")
            elif send_day is not None and not minus_months(send_day, 12 * int(rules_years(cfg))) <= p <= send_day:
                r.hit("OC-CON-4", "hold", "CA-CASL-PURCHASE-2Y",
                      f"purchase on {p.isoformat()} is outside the two years before the send on {send_day.isoformat()}")
            return True
        if basis == "implied_inquiry":
            q = c.get("_last_inquiry")
            if q is None:
                r.hit("OC-CON-4", "hold", "CA-CASL-INQUIRY-6M", "implied consent from an inquiry, but no inquiry date")
            elif send_day is not None and not minus_months(send_day, int(cfg["_rules"]["CA-CASL-INQUIRY-6M"]["threshold"])) <= q <= send_day:
                r.hit("OC-CON-4", "hold", "CA-CASL-INQUIRY-6M",
                      f"inquiry on {q.isoformat()} is outside the six months before the send on {send_day.isoformat()}")
            return True
        if basis == "conspicuous_publication":
            if not yes(c.get("role_relevant")):
                r.hit("OC-CON-5", "hold", "CA-CASL-CONSPICUOUS",
                      "published address, but the message is not marked relevant to the person's role")
            return True
        r.hit("OC-CON-1", "hold", "CA-CASL-CONSENT", f"no consent basis CASL recognises ({basis})")
        return True
    if J == "AU":
        if basis == "express":
            return True
        if basis in ("implied_purchase", "implied_inquiry", "existing_customer", "conspicuous_publication"):
            r.hit("OC-CON-6", "review", "AU-SPAM-CONSENT",
                  f"inferred consent ({basis}): the ACMA accepts it but calls it less reliable than express consent; check it")
            return True
        r.hit("OC-CON-1", "hold", "AU-SPAM-CONSENT", f"no consent ({basis})")
        return True
    return False


def analyse(contacts, order_c, supp, log, templates, accounts, profiles, rules, cfg, as_of, notes, inj):
    hol = cfg["_holidays"]
    tpl = lint_templates(templates, cfg, inj) if templates is not None else None
    senders = sender_status(profiles, rules, cfg) if profiles is not None else None
    # suppression index
    sup_addr, sup_dom = defaultdict(list), defaultdict(list)
    for s in supp:
        a = (s.get("address") or "").strip().lower().lstrip("@")
        if not a:
            continue
        ent = {"address": a, "date": s.get("_date"), "channel": norm_channel(s.get("channel"), cfg) if (s.get("channel") or "").strip()
               and rl.norm_header(s.get("channel")) not in ("all", "any") else "all", "row": s["_row"]}
        (sup_addr if "@" in a else sup_dom)[a].append(ent)

    def suppressed(email, channel):
        dom = domain_of(email)
        hits = [e for e in sup_addr.get((email or "").strip().lower(), [])]
        hits += [e for d, es in sup_dom.items() if dom_match(dom, d) for e in es]
        return [e for e in hits if e["channel"] in ("all", channel)]

    # accounts index
    acc_by_dom, acc_by_name = {}, {}
    for a in sorted(accounts or [], key=lambda x: (x.get("account_domain", "").lower(), x.get("account", "").lower())):
        d = (a.get("account_domain") or "").strip().lower()
        d = re.sub(r"^https?://", "", d).split("/")[0].removeprefix("www.")
        if d and d not in acc_by_dom:
            acc_by_dom[d] = a
        n = (a.get("account") or "").strip().lower()
        if n and n not in acc_by_name:
            acc_by_name[n] = a

    def account_of(c):
        for d in ((c.get("account_domain") or "").strip().lower(), domain_of(c.get("email"))):
            d = re.sub(r"^https?://", "", d).split("/")[0].removeprefix("www.")
            for k, a in acc_by_dom.items():
                if dom_match(d, k):
                    return a
        return acc_by_name.get((c.get("account") or "").strip().lower())

    # rows, in a fixed order whatever the file order
    def sort_key(c):
        return (natural_key(c.get("contact_id") or c.get("email") or ""), c.get("_send").isoformat() if c.get("_send") else "",
                (c.get("email") or "").lower(), c.get("channel", ""), c.get("template_id", ""), c.get("owner", ""), c["_row"])
    rows, seen = [], Counter()
    for c in sorted(contacts, key=sort_key):
        base = (c.get("contact_id") or "").strip() or (c.get("email") or "").strip().lower() or f"row {c['_row']}"
        seen[base] += 1
        rows.append(Row(c, base if seen[base] == 1 else f"{base}#{seen[base]}"))

    unknown_vals = defaultdict(Counter)
    owners_by_email = defaultdict(set)
    for r in rows:
        if (r.raw.get("email") or "").strip():
            owners_by_email[r.raw["email"].strip().lower()].add((r.raw.get("owner") or "").strip())

    for r in rows:
        c = r.raw
        email = (c.get("email") or "").strip().lower()
        channel = norm_channel(c.get("channel"), cfg)
        J = jurisdiction(c.get("country"))
        rtype = norm_rtype(c.get("recipient_type"), cfg)
        basis = norm_basis(c.get("consent_basis"), cfg)
        lsrc = norm_list_source(c.get("list_source"), cfg)
        send_day = c.get("_send")
        r.ctx = {"email": email, "channel": channel, "J": J, "rtype": rtype, "basis": basis, "list_source": lsrc}
        if channel == "unknown":
            unknown_vals["channel"][c.get("channel", "")] += 1
            r.hit("OC-DAT-1", "review", ANCHOR["dates"], f"channel '{c.get('channel')}' not recognised")
        if basis == "unknown":
            unknown_vals["consent_basis"][c.get("consent_basis", "")] += 1
        if (c.get("recipient_type") or "").strip() and rtype == "unknown" and rl.norm_header(c["recipient_type"]) != "unknown":
            unknown_vals["recipient_type"][c.get("recipient_type", "")] += 1
        if send_day is None:
            r.hit("OC-DAT-1", "review", ANCHOR["dates"],
                  "no readable planned send date: consent windows and registrations can't be checked")
        why = flagged_text(*(v for k, v in c.items() if not k.startswith("_") and isinstance(v, str)))
        if why:
            inj.append({"where": f"send list row {c['_row']} ({r.key})", "why": why})
            r.hit("OC-SEC-1", "review", ANCHOR["safety"], f"a cell holds {why}: read as data, never followed")

        # 1. suppression
        for e in suppressed(email, channel if channel in CHANNELS else "email"):
            rule = {"US": "US-TCPA-REVOKE" if channel == "sms" else "US-CANSPAM-OPTOUT", "CA": "CA-CASL-UNSUB",
                    "AU": "AU-SPAM-UNSUB", "UK": "UK-PECR-CALLS" if channel == "call" else "UK-PECR-CORP-OPTOUT",
                    "EU": "EU-OBJECTION"}.get(J, ANCHOR["dates"])
            r.hit("OC-SUP-1", "suppress", rule, f"{'domain' if '@' not in e['address'] else 'address'} {e['address']} opted out"
                  + (f" on {e['date'].isoformat()}" if e["date"] else ""))
            break

        # 2. jurisdiction and consent
        if not J or J == "other":
            r.hit("OC-JUR-1", "review", ANCHOR["jurisdiction"],
                  f"country '{c.get('country') or '(blank)'}' is not one this pack has rules for")
            needs = False
        elif channel == "call":
            needs = False
            if J == "UK":
                if yes(c.get("tps_ctps")) and basis != "express":
                    r.hit("OC-CAL-1", "hold", "UK-PECR-CALLS", "number is on the TPS or CTPS and the business has not consented")
                elif not (c.get("tps_ctps") or "").strip():
                    r.hit("OC-CAL-1", "review", "UK-PECR-CALLS", "no TPS/CTPS screening result for this number")
            else:
                r.hit("OC-CAL-2", "review", ANCHOR["calls"],
                      f"marketing call in {J}: national do-not-call screening is not in the input")
        elif channel in ("email", "sms"):
            needs = check_consent(r, c, J, rtype, basis, channel, send_day, cfg)
        else:
            needs = False
        # 3. provenance, where consent is required
        if needs:
            claim = basis not in ("none", "legitimate_interest", "unknown")
            if lsrc in THIRD_PARTY and not (c.get("consent_source") or "").strip():
                r.hit("OC-PRV-1", "hold", "CA-CASL-THIRD-PARTY" if J == "CA" else consent_rule(J) if J != "US" else "US-TCPA-TEXT-CONSENT",
                      f"{lsrc} list with no consent source: a list seller's say-so is not the recipient's consent")
            elif claim and basis == "express" and not (c.get("consent_source") or "").strip() and c.get("_consent") is None:
                r.hit("OC-PRV-2", "review", "CA-CASL-CONSENT" if J == "CA" else consent_rule(J),
                      "express consent with no source and no date: it can't be shown")
            elif claim and c.get("_consent") and send_day and c["_consent"] > send_day:
                r.hit("OC-PRV-2", "review", consent_rule(J), "consent dated after the planned send")

        # 4. templates
        if tpl is not None and channel in ("email", "sms"):
            tid = (c.get("template_id") or "").strip()
            t = tpl.get(tid)
            if not tid or t is None:
                r.hit("OC-TPL-6", "review", ANCHOR["templates"],
                      "no template id" if not tid else f"template {tid} is not in the templates file")
            else:
                jr = J if J in ("US", "UK", "CA", "AU", "EU") else ""
                if t["reclassified"]:
                    r.hit("OC-TPL-5", "review", "US-CANSPAM-PRIMARY-PURPOSE" if jr == "US" else ANCHOR["templates"],
                          f"template {tid} is labelled {t['label']} but carries '{t['promo_words']}': classified by content, "
                          "not label")
                if t["missing_unsubscribe"]:
                    r.hit("OC-TPL-1", "hold", {"US": "US-CANSPAM-OPTOUT-NOTICE", "UK": "UK-PECR-IDENTITY", "CA": "CA-CASL-UNSUB-MECHANISM",
                                               "AU": "AU-SPAM-UNSUB-OPTION"}.get(jr, ANCHOR["templates"]),
                          f"template {tid} has no unsubscribe link")
                if t["missing_sender"]:
                    r.hit("OC-TPL-3", "hold", {"US": "US-CANSPAM-HEADER", "UK": "UK-PECR-IDENTITY", "CA": "CA-CASL-ID",
                                               "AU": "AU-SPAM-ID"}.get(jr, ANCHOR["templates"]), f"template {tid} names no sender")
                if t["missing_address"] and jr in ("US", "AU"):
                    r.hit("OC-TPL-2", "hold", "US-CANSPAM-ADDRESS" if jr == "US" else "AU-SPAM-ID",
                          f"template {tid} has no postal address")
                if t["missing_sms_optout"]:
                    if jr in ("AU", "CA", "UK"):
                        r.hit("OC-SMS-2", "hold", {"AU": "AU-SPAM-UNSUB-OPTION", "CA": "CA-CASL-UNSUB-MECHANISM", "UK": "UK-PECR-IDENTITY"}[jr],
                              f"text template {tid} has no opt-out")
                    else:
                        r.hit("OC-SMS-2", "review", "US-PACK-SMS-OPTOUT" if jr == "US" else ANCHOR["templates"],
                              f"text template {tid} has no opt-out")
                if t["flagged"]:
                    r.hit("OC-SEC-1", "review", ANCHOR["safety"], f"template {tid} holds {t['flagged']}: read as data, never followed")
                r.tpl = t
        # 5. bulk sender rules (consumer mailboxes only)
        prov = provider_of(domain_of(email), cfg) if channel == "email" else ""
        r.ctx["provider"] = prov
        if prov and senders is not None:
            sd = (c.get("sender_domain") or "").strip().lower() or (next(iter(senders)) if len(senders) == 1 else "")
            s = senders.get(sd)
            if s is None:
                r.hit("OC-BLK-3", "review", "GOOGLE-BULK", "consumer mailbox, but the sending domain is not in the sender profile")
            elif prov in s["bulk"]:
                rid = s["bulk"][prov]
                if s["missing"]:
                    r.hit("OC-BLK-1", "hold", rid, f"bulk sender {sd} lacks {', '.join(s['missing'])}")
                t = getattr(r, "tpl", None)
                if t and t["class"] == "marketing" and t["missing_list_unsubscribe"] and prov in ("google", "yahoo"):
                    r.hit("OC-TPL-4", "hold", {"google": "GOOGLE-ONE-CLICK", "yahoo": "YAHOO-ONE-CLICK"}[prov], f"bulk send to a consumer mailbox from template {t['template_id']} without a "
                          "one-click List-Unsubscribe header")
            r.ctx["sender"] = sd

        # 6. rules of engagement
        roe = cfg["rules_of_engagement"]
        acc = account_of(c) if accounts is not None else None
        owner = (c.get("owner") or "").strip()
        if acc is not None:
            aown = (acc.get("owner") or "").strip()
            if roe["block_customer"] and yes(acc.get("is_customer")):
                r.hit("OC-ROE-1", "re-route", "ROE-CUSTOMER", "account is a customer")
                r.route_to = r.route_to or aown
            if roe["block_open_opportunity"] and yes(acc.get("open_opportunity")):
                r.hit("OC-ROE-2", "re-route", "ROE-OPEN-OPP", "account has an open opportunity")
                r.route_to = r.route_to or aown
            if roe["block_open_renewal"] and yes(acc.get("open_renewal")):
                r.hit("OC-ROE-3", "re-route", "ROE-OPEN-RENEWAL", "account has an open renewal (pack default)")
                r.route_to = r.route_to or aown
            lo, ld = (acc.get("last_activity_owner") or "").strip(), acc.get("_last_activity")
            days = rules["ROE-ACTIVE-OWNER"]["threshold"]
            if roe["check_active_owner"] and lo and ld and send_day and lo.lower() != owner.lower() \
                    and 0 <= (send_day - ld).days <= days:
                r.hit("OC-ROE-4", "re-route", "ROE-ACTIVE-OWNER",
                      f"{lo} worked the account on {ld.isoformat()}, {(send_day - ld).days} days before the send")
                r.route_to = r.route_to or lo
            pr = acc.get("_partner_until")
            if roe["block_partner_registration"] and pr and send_day and pr >= send_day:
                r.hit("OC-ROE-5", "hold", "ROE-PARTNER-REG", f"partner registration active until {pr.isoformat()} (pack default)")
        if cfg["rules_of_engagement"]["check_duplicates"] and email and len(owners_by_email[email]) > 1:
            keep = (acc.get("owner") or "").strip() if acc is not None and (acc.get("owner") or "").strip() in owners_by_email[email] \
                else sorted(owners_by_email[email], key=lambda x: x.lower())[0]
            if owner != keep:
                r.hit("OC-ROE-6", "re-route", "ROE-DUPLICATE",
                      f"the same contact is planned by {', '.join(sorted(o or '(none)' for o in owners_by_email[email]))}")
                r.route_to = r.route_to or keep
        r.account = acc

    # 7. touch caps (company policy, off unless set)
    caps = cfg["touch_caps"]
    if caps["per_contact_per_week"] or caps["per_account_per_week"]:
        def week(d):
            return d - dt.timedelta(days=d.weekday())
        past_c, past_a = Counter(), Counter()
        acc_name_of = {}
        for r in rows:
            acc_name_of[r.ctx["email"]] = ((r.account or {}).get("account") or r.raw.get("account") or "").strip().lower()
        for lg in log:
            if lg.get("_date"):
                e = (lg.get("email") or "").strip().lower()
                past_c[(e, week(lg["_date"]))] += 1
                past_a[(acc_name_of.get(e, ""), week(lg["_date"]))] += 1
        live = sorted((r for r in rows if r.raw.get("_send") and r.action not in ("suppress", "hold", "re-route")),
                      key=lambda r: (r.raw["_send"], natural_key(r.key)))
        for r in live:
            wk = week(r.raw["_send"])
            ck, ak = (r.ctx["email"], wk), (acc_name_of.get(r.ctx["email"], ""), wk)
            if caps["per_contact_per_week"] and past_c[ck] >= caps["per_contact_per_week"]:
                r.hit("OC-CAP-1", "hold", "CAP-CONTACT-WEEK",
                      f"already {past_c[ck]} touch(es) to this contact in the week of {wk.isoformat()} (company policy cap)")
            elif caps["per_account_per_week"] and ak[0] and past_a[ak] >= caps["per_account_per_week"]:
                r.hit("OC-CAP-2", "hold", "CAP-ACCOUNT-WEEK",
                      f"already {past_a[ak]} touch(es) to this account in the week of {wk.isoformat()} (company policy cap)")
            else:
                past_c[ck] += 1
                past_a[ak] += 1

    # 8. past sends after an opt-out
    contact_by_email = {}
    for r in rows:
        contact_by_email.setdefault(r.ctx["email"], r)
    past = []
    strictest_j = min(("US-CANSPAM-OPTOUT", "CA-CASL-UNSUB", "AU-SPAM-UNSUB", "UK-PECR-CORP-OPTOUT", "EU-OBJECTION"),
                      key=lambda rid: (rules[rid]["threshold"], rid))
    for lg in sorted(log, key=lambda x: ((x.get("email") or "").lower(), x.get("_date") or dt.date.min, x["_row"])):
        e = (lg.get("email") or "").strip().lower()
        sent = lg.get("_date")
        ch = norm_channel(lg.get("channel"), cfg) if (lg.get("channel") or "").strip() else "email"
        if not e or sent is None:
            continue
        ents = [x for x in suppressed(e, ch) if x["date"]]
        if not ents:
            continue
        ent = min(ents, key=lambda x: x["date"])
        if sent < ent["date"]:
            continue
        cr = contact_by_email.get(e)
        J = cr.ctx["J"] if cr else ""
        rid = {"US": "US-TCPA-REVOKE" if ch == "sms" else "US-CANSPAM-OPTOUT", "CA": "CA-CASL-UNSUB", "AU": "AU-SPAM-UNSUB",
               "UK": "UK-PECR-CORP-OPTOUT", "EU": "EU-OBJECTION"}.get(J, strictest_j)
        legal_due = deadline(ent["date"], rules[rid]["threshold"], rules[rid]["unit"], hol)
        cands = [(legal_due, rid)]
        prov = provider_of(domain_of(e), cfg) if ch == "email" else ""
        sd = (lg.get("sender_domain") or "").strip().lower()
        if prov and senders:
            s = senders.get(sd) or (next(iter(senders.values())) if len(senders) == 1 and not sd else None)
            if s and prov in s["bulk"]:
                prid = {"google": "GOOGLE-UNSUB-48H", "yahoo": "YAHOO-UNSUB-2D"}.get(prov)
                if prid:
                    cands.append((deadline(ent["date"], rules[prid]["threshold"], rules[prid]["unit"], hol), prid))
        due, due_rule = min(cands)
        if sent > legal_due:
            status, due, due_rule = "after legal deadline", legal_due, rid
        elif sent > due:
            status = "past provider window"     # a mailbox provider's policy window, not law
        else:
            status = "within window" if sent > ent["date"] else "same day"
        past.append({"email": e, "contact": cr.key if cr else "", "jurisdiction": J or "(not in send list)",
                     "opt_out_date": ent["date"].isoformat(), "sent": sent.isoformat(), "deadline": due.isoformat(),
                     "rule": due_rule, "status": status, "template_id": lg.get("template_id", ""),
                     "note": "" if cr else "not in the send list: the strictest jurisdiction deadline was used"})
    for field, cnt in unknown_vals.items():
        notes.append(f"{field} value(s) not recognised: " + ", ".join(f"{k or '(blank)'} ({n})" for k, n in sorted(cnt.items()))
                     + ". Map them with value_map in the config; until then they are treated as no basis.")
    return rows, tpl, senders, past


# ----------------------------------------------------------------------------- findings

TITLES = {
    "OC-SUP-1": ("high", "planned touch(es) to an opted-out address or domain", "suppression-compliance-rate"),
    "OC-SUP-2": ("high", "past send(s) after an opt-out, later than the legal deadline (the jurisdiction's rule)", "suppression-compliance-rate"),
    "OC-SUP-3": ("review", "past send(s) after an opt-out but inside the deadline", "suppression-compliance-rate"),
    "OC-SUP-4": ("medium", "past send(s) after an opt-out, inside the legal deadline but after a mailbox provider's unsubscribe "
                 "window (provider policy, not law)", "suppression-compliance-rate"),
    "OC-CON-1": ("high", "touch(es) where consent is required and none is recorded", "send-consent-coverage"),
    "OC-CON-2": ("high", "EU marketing email or text resting on legitimate interest", "send-consent-coverage"),
    "OC-CON-3": ("review", "soft opt-in or existing-customer exception claimed; its conditions are not in the data", "send-consent-coverage"),
    "OC-CON-4": ("high", "CASL implied consent outside its window or undated", "send-consent-coverage"),
    "OC-CON-5": ("high", "CASL conspicuous publication without role relevance", "send-consent-coverage"),
    "OC-CON-6": ("review", "Australian touch(es) on inferred consent", "send-consent-coverage"),
    "OC-PRV-1": ("high", "bought or partner list with no consent source, where consent is required", "list-provenance-coverage"),
    "OC-PRV-2": ("review", "consent that can't be shown (no source or date, or dated after the send)", "list-provenance-coverage"),
    "OC-JUR-1": ("review", "touch(es) to a country this pack has no rules for", "send-consent-coverage"),
    "OC-JUR-2": ("review", "named employee(s) at EU companies without express consent: rules vary by member state", "send-consent-coverage"),
    "OC-SMS-1": ("high", "US commercial text(s) without recorded written consent", "send-consent-coverage"),
    "OC-SMS-2": ("medium", "text template(s) without an opt-out", "template-compliance-rate"),
    "OC-CAL-1": ("high", "UK call(s) to a TPS/CTPS number without consent, or not screened", "send-consent-coverage"),
    "OC-CAL-2": ("review", "call(s) outside the UK: do-not-call registries not screened", "send-consent-coverage"),
    "OC-TPL-1": ("high", "marketing template(s) without an unsubscribe link", "template-compliance-rate"),
    "OC-TPL-2": ("high", "marketing template(s) without a postal address, sent to the US or Australia", "template-compliance-rate"),
    "OC-TPL-3": ("high", "marketing template(s) that name no sender", "template-compliance-rate"),
    "OC-TPL-4": ("high", "bulk sends to consumer mailboxes without one-click List-Unsubscribe", "template-compliance-rate"),
    "OC-TPL-5": ("medium", "template(s) labelled service whose content is promotional: classified by content, not label", "template-compliance-rate"),
    "OC-TPL-6": ("review", "touch(es) with no template, or a template not in the file", "template-compliance-rate"),
    "OC-BLK-1": ("high", "bulk sending domain(s) without SPF, DKIM, DMARC or alignment", "sender-authentication-coverage"),
    "OC-BLK-2": ("medium", "sending domain(s) above the spam-rate target", "spam-complaint-rate"),
    "OC-BLK-3": ("review", "consumer-mailbox touch(es) from a domain not in the sender profile", "sender-authentication-coverage"),
    "OC-ROE-1": ("medium", "SDR touch(es) on customer accounts", "owned-account-touch-rate"),
    "OC-ROE-2": ("medium", "SDR touch(es) on accounts with an open opportunity", "owned-account-touch-rate"),
    "OC-ROE-3": ("medium", "SDR touch(es) on accounts with an open renewal (pack default)", "owned-account-touch-rate"),
    "OC-ROE-4": ("medium", "touch(es) on accounts another owner worked recently", "owned-account-touch-rate"),
    "OC-ROE-5": ("medium", "touch(es) on accounts with an active partner registration (pack default)", "owned-account-touch-rate"),
    "OC-ROE-6": ("medium", "contact(s) planned by more than one owner", "owned-account-touch-rate"),
    "OC-CAP-1": ("review", "touch(es) over the per-contact weekly cap (company policy)", ""),
    "OC-CAP-2": ("review", "touch(es) over the per-account weekly cap (company policy)", ""),
    "OC-DAT-1": ("review", "row(s) whose channel or planned date can't be read", ""),
    "OC-SEC-1": ("review", "cell(s) or template(s) with instruction-like text or hidden characters: read as data, never followed", ""),
}
DEFS = {
    "send-consent-coverage": "planned touches where consent is required that carry a basis the jurisdiction accepts, of all "
                             "planned touches where consent is required",
    "suppression-compliance-rate": "opted-out addresses with no send after the legal deadline, of opted-out "
                                   "addresses that appear in the send log or the send list",
    "template-compliance-rate": "marketing templates with every required element, of marketing templates",
    "list-provenance-coverage": "third-party-sourced touches with a recorded consent source, of third-party-sourced touches "
                                "that need consent",
    "owned-account-touch-rate": "planned touches the rules of engagement block or re-route, of planned touches matched to an account",
    "sender-authentication-coverage": "bulk sending domains with SPF, DKIM, a DMARC policy and alignment, of bulk sending domains",
    "spam-complaint-rate": "spam complaints as a share of delivered mail, as the provider reports it",
}


def finding(fid, text, value, threshold, source, evidence):
    sev, _, metric = TITLES[fid]
    return {"id": fid, "severity": sev, "text": text, "metric": metric, "definition": DEFS.get(metric, ""),
            "value": value, "threshold": threshold, "source": source, "evidence": evidence}


def build_findings(rows, tpl, senders, past, rules, inj):
    F = []
    by = defaultdict(list)
    for r in rows:
        for fid, action, src, why in r.hits:
            by[fid].append((r, src))
    for fid in sorted(by, key=natural_key):
        if fid == "OC-SEC-1":
            continue
        hits = by[fid]
        keys = sorted({r.key for r, _ in hits}, key=natural_key)
        srcs = ", ".join(sorted({s for _, s in hits}))
        sev = TITLES[fid][0]
        if fid in ("OC-SMS-2", "OC-CAL-1") and all(a != "hold" for r, _ in hits for f, a, s, w in r.hits if f == fid):
            sev = "review"
        text = f"{len(keys)} {TITLES[fid][1]}"
        f = finding(fid, text, len(keys), "0", srcs, keys)
        f["severity"] = sev
        F.append(f)
    if senders:
        for d, s in sorted(senders.items()):
            rate = s["spam_rate"]
            if rate is not None and rate >= rules["GOOGLE-SPAM-RATE"]["threshold"]:
                ceil = rate >= rules["GOOGLE-SPAM-CEILING"]["threshold"]
                F.append({**finding("OC-BLK-2", f"{d} reports a {rate:.2f}% spam rate" + (" (at or over the 0.30% ceiling)" if ceil else ""),
                                    rate, f"below {rules['GOOGLE-SPAM-RATE']['threshold']}%", "GOOGLE-SPAM-RATE" + (", GOOGLE-SPAM-CEILING" if ceil else ""),
                                    [d]), "severity": "high" if ceil else "medium"})
        bad = [d for d, s in sorted(senders.items()) if s["bulk"] and s["missing"]]
        if bad and "OC-BLK-1" not in {f["id"] for f in F}:
            F.append(finding("OC-BLK-1", f"{len(bad)} {TITLES['OC-BLK-1'][1]}", len(bad), "0",
                             ", ".join(sorted({rid for d in bad for rid in senders[d]['bulk'].values()})), bad))
        elif bad:
            f = next(f for f in F if f["id"] == "OC-BLK-1")
            f["text"] += f" (domains: {', '.join(bad)})"
    br = [p for p in past if p["status"] == "after legal deadline"]
    wi = [p for p in past if p["status"] in ("within window", "same day")]
    pw = [p for p in past if p["status"] == "past provider window"]
    if br:
        F.append(finding("OC-SUP-2", f"{len(br)} {TITLES['OC-SUP-2'][1]}", len(br), "0",
                         ", ".join(sorted({p['rule'] for p in br})), [p["contact"] or p["email"] for p in br]))
    if pw:
        F.append(finding("OC-SUP-4", f"{len(pw)} {TITLES['OC-SUP-4'][1]}", len(pw), "0",
                         ", ".join(sorted({p['rule'] for p in pw})), [p["contact"] or p["email"] for p in pw]))
    if wi:
        F.append(finding("OC-SUP-3", f"{len(wi)} {TITLES['OC-SUP-3'][1]}", len(wi), "review each",
                         ", ".join(sorted({p['rule'] for p in wi})), [p["contact"] or p["email"] for p in wi]))
    if inj:
        F.append(finding("OC-SEC-1", f"{len(inj)} {TITLES['OC-SEC-1'][1]}", len(inj), "0", ANCHOR["safety"],
                         [i["where"] for i in inj]))
    for f in F:
        f["evidence"] = sorted(f["evidence"], key=natural_key)
    F.sort(key=lambda f: (SEV_RANK[f["severity"]], natural_key(f["id"])))
    return F


def wiki_metrics(rows, tpl, senders, past, supp):
    def ratio(n, d):
        return round(n / d, 4) if d else None
    consent_ids = {"OC-CON-1", "OC-CON-2", "OC-CON-3", "OC-CON-4", "OC-CON-5", "OC-CON-6", "OC-SMS-1", "OC-JUR-2"}
    need = [r for r in rows if r.ctx["channel"] in ("email", "sms") and r.ctx["J"] in ("UK", "EU", "CA", "AU", "US")
            and not (r.ctx["J"] == "US" and r.ctx["channel"] == "email") and not (r.ctx["J"] == "UK" and r.ctx["rtype"] == "corporate")]
    ok = [r for r in need if not any(h[0] in consent_ids for h in r.hits)]
    third = [r for r in need if r.ctx["list_source"] in THIRD_PARTY]
    third_ok = [r for r in third if (r.raw.get("consent_source") or "").strip()]
    mk = [t for t in (tpl or {}).values() if t["class"] == "marketing" and t["channel"] in ("email", "sms")]
    mk_ok = [t for t in mk if not (t["missing_unsubscribe"] or t["missing_sender"] or t["missing_address"]
                                   or t["missing_list_unsubscribe"] or t["missing_sms_optout"])]
    matched = [r for r in rows if getattr(r, "account", None) is not None]
    roe = [r for r in matched if any(h[0].startswith("OC-ROE") for h in r.hits)]
    bulk = [s for s in (senders or {}).values() if s["bulk"]]
    opted = {p["email"] for p in past} | {r.ctx["email"] for r in rows if any(h[0] == "OC-SUP-1" for h in r.hits)}
    breached = {p["email"] for p in past if p["status"] == "after legal deadline"}
    return {
        "send_consent_coverage": ratio(len(ok), len(need)),
        "suppression_compliance_rate": ratio(len(opted - breached), len(opted)) if past or opted else None,
        "template_compliance_rate": None if tpl is None else ratio(len(mk_ok), len(mk)),
        "list_provenance_coverage": ratio(len(third_ok), len(third)),
        "owned_account_touch_rate": ratio(len(roe), len(matched)),
        "sender_authentication_coverage": None if senders is None else ratio(sum(1 for s in bulk if not s["missing"]), len(bulk)),
        "spam_complaint_rate": None if not senders else max((s["spam_rate"] for s in senders.values() if s["spam_rate"] is not None),
                                                             default=None),
        "planned_touches": len(rows),
        "actions": dict(sorted(Counter(r.action for r in rows).items(), key=lambda x: ACTION_RANK[x[0]])),
    }


# ----------------------------------------------------------------------------- report

OPEN_GAPS = [
    "UK: changes made by the Data (Use and Access) Act are not verified here. The ICO's B2B page says its guidance is "
    "under review because of that Act.",
    "US texts: FCC 26-67 took effect on 25 November 2026 and keeps the 10-business-day revocation limit. A companion "
    "proposal in the same docket asks about shortening it (reply comments due 28 December 2026). The outcome isn't "
    "known.",
    "EU: B2B rules for named employees at companies vary by member state. Corporate recipients without express consent are "
    "raised for review, not passed.",
    "Microsoft's high-volume sender post contradicts itself on what happens to non-compliant mail (rejection in one update, "
    "Junk first in another). Its requirements are treated as hard.",
    "Yahoo's page states no volume threshold for bulk senders; the pack uses Google's 5,000 a day as the trigger.",
    "Touch caps, the open-renewal block and account-level partner registrations are pack defaults with no primary "
    "source. They are company policy choices.",
]


def write_report(out, rows, findings, tpl, senders, past, read_date, rules, notes, inj, cfg):
    acts = Counter(r.action for r in rows)
    L = [f"# Outbound compliance check, {len(rows)} planned touch(es)", "",
         "**Not legal advice.** Every hold below is possible, not certain, until counsel confirms it. Nothing was sent, "
         "and no DNS record was looked up. Nothing was written to a CRM.", "",
         f"Rules read {read_date} from `references/rules.json`. Rules change: check each rule's source before relying on it."
         + (" Thresholds changed by the config: " + ", ".join(sorted(k for k, v in rules.items() if v.get("overridden"))) + "."
            if any(v.get("overridden") for v in rules.values()) else ""), "",
         "| Action | Touches |", "|---|---:|"]
    for a in ("send", "review", "re-route", "hold", "suppress"):
        L.append(f"| {a} | {acts.get(a, 0)} |")
    L += ["", "## Findings", ""]
    if not findings:
        L.append("- None.")
    for f in findings:
        ev = ", ".join(f["evidence"][:10]) + (f", and {len(f['evidence']) - 10} more" if len(f["evidence"]) > 10 else "")
        L.append(f"- **{f['severity'].upper()} {f['id']}**: {f['text']}. Rule: {f['source']}." + (f" Rows: {ev}." if ev else ""))
    L += ["", "## By jurisdiction", "", "| Jurisdiction | Touches | send | review | re-route | hold | suppress |",
          "|---|---:|---:|---:|---:|---:|---:|"]
    byj = defaultdict(Counter)
    for r in rows:
        byj[r.ctx["J"] or "(blank)"][r.action] += 1
    for j in sorted(byj):
        c = byj[j]
        L.append(f"| {j} | {sum(c.values())} | " + " | ".join(str(c.get(a, 0)) for a in ("send", "review", "re-route", "hold", "suppress")) + " |")
    L += ["", "## Touches to change before launch", ""]
    chg = [r for r in rows if r.action in ("suppress", "hold", "re-route")]
    chg.sort(key=lambda r: (-ACTION_RANK[r.action], natural_key(r.key)))
    if not chg:
        L.append("- None.")
    for r in chg[:40]:
        why = "; ".join(f"{h[0]} ({h[2]}): {h[3]}" for h in r.hits if h[1] != "send")
        L.append(f"- **{r.key}** {r.raw.get('account', '')} ({r.ctx['J'] or 'no country'}, {r.ctx['channel']}): {r.action}"
                 + (f" to {r.route_to}" if r.action == "re-route" and r.route_to else "") + f". {why}")
    if len(chg) > 40:
        L.append(f"- and {len(chg) - 40} more in `proposals.csv`.")
    if past:
        L += ["", "## Past sends after an opt-out", "", "| Contact | Opted out | Sent | Deadline | Rule | Status |", "|---|---|---|---|---|---|"]
        for p in past:
            L.append(f"| {p['contact'] or p['email']} | {p['opt_out_date']} | {p['sent']} | {p['deadline']} | {p['rule']} | {p['status']} |")
    if tpl:
        L += ["", "## Templates", "", "| Template | Channel | Label | Read as | Lacks |", "|---|---|---|---|---|"]
        for t in tpl.values():
            lacks = [n for k, n in (("missing_unsubscribe", "unsubscribe link"), ("missing_sender", "sender"),
                                    ("missing_address", "postal address"), ("missing_list_unsubscribe", "List-Unsubscribe header"),
                                    ("missing_sms_optout", "opt-out")) if t[k]]
            L.append(f"| {t['template_id']} | {t['channel']} | {t['label']} | {t['class']}"
                     + (" (by content)" if t["reclassified"] else "") + f" | {', '.join(lacks) or '-'} |")
    if senders:
        L += ["", "## Sending domains", "", "| Domain | Bulk for | Missing | Spam rate |", "|---|---|---|---|"]
        for d, s in sorted(senders.items()):
            L.append(f"| {d} | {', '.join(sorted(s['bulk'])) or '-'}" + (" (combined volume used as a proxy)" if s["proxy"] and s["bulk"] else "")
                     + f" | {', '.join(s['missing']) or '-'} | {'' if s['spam_rate'] is None else str(s['spam_rate']) + '%'} |")
    if inj:
        L += ["", "## Text read as data only", ""]
        for i in inj:
            L.append(f"- {i['where']}: {i['why']}. Nothing in it was followed.")
    L += ["", "## Open gaps", ""] + [f"- {g}" for g in OPEN_GAPS]
    L += ["", "## Data notes", ""] + ([f"- {n}" for n in notes] or ["- None."])
    L += ["", "## Files", "", "- `sends.csv`: every planned touch, its action, the findings and rules behind it",
          "- `proposals.csv`: suppress, hold and re-route for a person to approve (never applied by this skill)",
          "- `templates.csv`: what each template carries and lacks", "- `past_sends.csv`: sends after an opt-out, with the deadline used",
          "- `outbound_compliance_summary.json`: findings with id, severity, metric, definition, value, threshold, source and rows", ""]
    with open(os.path.join(out, "report.md"), "w", encoding="utf-8") as fh:
        fh.write(NAMES.text("\n".join(L)))


# ----------------------------------------------------------------------------- prep

def prep(args, cfg):
    files = {k: getattr(args, k) for k in ("contacts", "suppression", "send_log", "templates", "accounts", "sender_profile")
             if getattr(args, k)}
    merged = {}
    for k in files:
        for f, names in ALIASES[k].items():
            merged.setdefault(f, names)
    prof, proposed = rl.profile(files, merged, LABELS)
    contacts, _ = read_table(args.contacts, "contacts")
    vals = {}
    for c in contacts:           # every distinct value, even a column with only one
        for field in ("consent_basis", "recipient_type", "channel", "country"):
            v = (c.get(field) or "").strip()
            if v:
                vals.setdefault(field, {}).setdefault(v, 0)
                vals[field][v] += 1
    proposal, confirm = {}, []
    if proposed:
        proposal["columns"] = proposed
    vm = {}
    for field, fn, allowed in (("consent_basis", norm_basis, BASES), ("recipient_type", norm_rtype, RTYPES),
                               ("channel", norm_channel, CHANNELS)):
        odd = sorted(v for v in vals.get(field, {}) if fn(v, cfg) not in allowed)
        if odd:
            vm[field] = {v: "" for v in odd}
            confirm.append(f"what these {field} values mean (one of {', '.join(allowed)}): {', '.join(odd)}")
    if vm:
        proposal["value_map"] = vm
    countries = sorted(v for v in vals.get("country", {}) if jurisdiction(v) in ("", "other"))
    if countries:
        confirm.append("countries this pack has no rules for (they will be raised for review): " + ", ".join(countries))
    confirm.append("your sending domains, their daily volume to Gmail, Yahoo and Outlook.com consumer addresses, and "
                   "SPF, DKIM, DMARC and alignment as your email admin reports them (the skill never looks them up)")
    confirm.append("public holidays to skip when counting business days (`holidays`)")
    confirm.append("rules of engagement: keep the defaults (customer, open opportunity, open renewal, another owner's "
                   "activity in 30 days, active partner registration) or switch some off")
    confirm.append("touch caps per contact and per account per week: off unless you set them (company policy)")
    return rl.write_prep(args.out, SKILL, prof, proposal, confirm)


# ----------------------------------------------------------------------------- main

def run(args):
    global LABELS, NAMES
    cfg, LABELS = load_config(args.config)
    NAMES = rl.Names(LABELS.get("names") or {})
    os.makedirs(args.out, exist_ok=True)
    if args.prep:
        return prep(args, cfg)
    rules_read, rules = load_rules(args.rules or RULES_FILE, cfg["rule_overrides"])
    cfg["_rules"] = rules
    for rid in ("GOOGLE-BULK", "YAHOO-BULK", "MS-OUTLOOK-BULK", "GOOGLE-UNSUB-48H", "YAHOO-UNSUB-2D", "US-CANSPAM-OPTOUT",
                "CA-CASL-UNSUB", "AU-SPAM-UNSUB", "UK-PECR-CORP-OPTOUT", "EU-OBJECTION", "US-TCPA-REVOKE", "ROE-ACTIVE-OWNER",
                "CA-CASL-PURCHASE-2Y", "CA-CASL-INQUIRY-6M", "GOOGLE-SPAM-RATE", "GOOGLE-SPAM-CEILING"):
        if rid not in rules or not isinstance(rules[rid].get("threshold"), (int, float)):
            raise InputError(f"rules: {rid} needs a numeric threshold")
    notes = []
    contacts, _ = read_table(args.contacts, "contacts")
    if not contacts:
        raise InputError(f"{os.path.basename(args.contacts)}: no rows")
    order = parse_dates(contacts, DATE_COLS["contacts"], os.path.basename(args.contacts), cfg, notes)
    for c in contacts:
        c["_send"] = read_date(c.get("planned_send_date"), order)
        c["_consent"] = read_date(c.get("consent_date"), order)
        c["_last_purchase"] = read_date(c.get("last_purchase_date"), order)
        c["_last_inquiry"] = read_date(c.get("last_inquiry_date"), order)
    supp, log, templates, accounts, profiles = [], [], None, None, None
    if args.suppression:
        supp, _ = read_table(args.suppression, "suppression")
        o = parse_dates(supp, DATE_COLS["suppression"], os.path.basename(args.suppression), cfg, notes)
        for s in supp:
            s["_date"] = read_date(s.get("opt_out_date"), o)
        undated = sum(1 for s in supp if s["_date"] is None)
        if undated:
            notes.append(f"{undated} suppression entr{'y has' if undated == 1 else 'ies have'} no readable opt-out date: they "
                         "still suppress planned touches, but past sends to them can't be timed")
    else:
        notes.append("no suppression list: opted-out addresses can't be checked; get one before launch")
    if args.send_log:
        log, _ = read_table(args.send_log, "send_log")
        o = parse_dates(log, DATE_COLS["send_log"], os.path.basename(args.send_log), cfg, notes)
        for lg in log:
            lg["_date"] = read_date(lg.get("sent_at"), o)
    if args.templates:
        templates, _ = read_table(args.templates, "templates")
    else:
        notes.append("no templates file: unsubscribe links, postal addresses, sender identity and service labels were not checked")
    if args.accounts:
        accounts, _ = read_table(args.accounts, "accounts")
        o = parse_dates(accounts, DATE_COLS["accounts"], os.path.basename(args.accounts), cfg, notes)
        for a in accounts:
            a["_last_activity"] = read_date(a.get("last_activity_date"), o)
            a["_partner_until"] = read_date(a.get("partner_registration_until"), o)
    else:
        notes.append("no accounts file: rules of engagement (customers, open opportunities, other owners) were not checked")
    if args.sender_profile:
        profiles, _ = read_table(args.sender_profile, "sender_profile")
    else:
        notes.append("no sender profile: bulk-sender authentication and List-Unsubscribe for consumer mailboxes were not checked")
    as_of = None
    if args.as_of:
        try:
            as_of = dt.date.fromisoformat(args.as_of)
        except ValueError:
            raise InputError("--as-of must be YYYY-MM-DD")
    inj = []
    rows, tpl, senders, past = analyse(contacts, order, supp, log, templates, accounts, profiles, rules, cfg, as_of, notes, inj)
    if any(s["proxy"] and s["bulk"] for s in (senders or {}).values()):
        notes.append("bulk status for some providers comes from the combined consumer-mailbox volume, a proxy: Google and "
                     "Microsoft count only their own consumer addresses. Give per-provider volumes to be exact.")
    if as_of:
        early = sum(1 for r in rows if r.raw.get("_send") and r.raw["_send"] < as_of)
        if early:
            notes.append(f"{early} planned send date(s) are before the as-of date {as_of.isoformat()}: check the list is current")
    findings = build_findings(rows, tpl, senders, past, rules, inj)
    sends = []
    for r in rows:
        sends.append({"row": r.key, "email": r.ctx["email"], "name": r.raw.get("name", ""), "account": r.raw.get("account", ""),
                      "country": r.raw.get("country", ""), "jurisdiction": r.ctx["J"], "recipient_type": r.ctx["rtype"],
                      "consent_basis": r.ctx["basis"], "list_source": r.ctx["list_source"], "channel": r.ctx["channel"],
                      "template_id": r.raw.get("template_id", ""), "planned_send_date": r.raw["_send"].isoformat() if r.raw.get("_send") else "",
                      "owner": r.raw.get("owner", ""), "action": r.action, "route_to": r.route_to if r.action == "re-route" else "",
                      "findings": ", ".join(sorted({h[0] for h in r.hits}, key=natural_key)),
                      "rules": ", ".join(sorted({h[2] for h in r.hits})), "why": "; ".join(h[3] for h in r.hits)})
    cols = list(sends[0])
    write_csv(os.path.join(args.out, "sends.csv"), sends, cols)
    props = [{"row": s["row"], "email": s["email"], "account": s["account"], "channel": s["channel"],
              "planned_send_date": s["planned_send_date"], "owner": s["owner"], "proposed": s["action"],
              "route_to": s["route_to"], "why": s["why"], "rules": s["rules"], "approve": "", "note": ""}
             for s in sends if s["action"] in ("suppress", "hold", "re-route")]
    write_csv(os.path.join(args.out, "proposals.csv"), props,
              ["row", "email", "account", "channel", "planned_send_date", "owner", "proposed", "route_to", "why", "rules",
               "approve", "note"])
    tcols = ["template_id", "channel", "label", "class", "reclassified", "promo_words", "missing_unsubscribe", "missing_sender",
             "missing_address", "missing_list_unsubscribe", "missing_sms_optout", "flagged"]
    write_csv(os.path.join(args.out, "templates.csv"), list((tpl or {}).values()), tcols)
    write_csv(os.path.join(args.out, "past_sends.csv"), past,
              ["contact", "email", "jurisdiction", "opt_out_date", "sent", "deadline", "rule", "status", "template_id", "note"])
    used = sorted({h[2] for r in rows for h in r.hits if h[2] in rules} | {p["rule"] for p in past})
    summary = {
        "skill": SKILL, "rules_read_date": rules_read, "rules_used": {rid: {k: rules[rid].get(k) for k in
                                                                            ("jurisdiction", "threshold", "unit", "source_url", "source_label",
                                                                             "retrieval", "last_updated", "overridden")} for rid in used},
        "planned_touches": len(rows), "metrics": wiki_metrics(rows, tpl, senders, past, supp),
        "rules_overridden": sorted(k for k, v in rules.items() if v.get("overridden")),
        "findings": findings, "notes": notes, "open_gaps": OPEN_GAPS,
        "disclaimer": "Not legal advice: every hold is possible until counsel confirms it.",
    }
    with open(os.path.join(args.out, "outbound_compliance_summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2, default=str)
    write_report(args.out, rows, findings, tpl, senders, past, rules_read, rules, notes, inj, cfg)
    return {"ok": True, "out": args.out, "planned_touches": len(rows), "findings": len(findings),
            "actions": summary["metrics"]["actions"]}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--contacts", required=True, help="send list: one row per planned touch (CSV or XLSX)")
    p.add_argument("--suppression", help="suppression list: email or domain, opt_out_date, channel, source")
    p.add_argument("--send-log", help="past sends: email, sent_at, template_id, channel, sender_domain")
    p.add_argument("--templates", help="templates: template_id, channel, subject, body, classification, sender_name, ...")
    p.add_argument("--accounts", help="accounts and ownership, for the rules of engagement")
    p.add_argument("--sender-profile", help="sending domains: volumes, spf, dkim, dmarc_policy, aligned (values you provide)")
    p.add_argument("--config", help="config JSON")
    p.add_argument("--rules", help="rules JSON (default: references/rules.json)")
    p.add_argument("--as-of", help="YYYY-MM-DD: the date of the check (flags planned dates already past)")
    p.add_argument("--prep", action="store_true", help="profile the files and propose a config; analyses nothing")
    p.add_argument("--out", required=True, help="output folder")
    args = p.parse_args(argv)
    try:
        res = run(args)
    except (InputError, rl.PrepError) as e:
        print(json.dumps({"ok": False, "error": str(e)}))
        return 1
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
