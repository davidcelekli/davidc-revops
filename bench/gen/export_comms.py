"""revops-call-notes-to-crm inputs from a world's calls and email threads (lane B2).

export(world, out_dir, rng) writes under <out_dir>/call-notes/, where out_dir is bench/data/<slug>/:

  records.csv            CRM export, one row per opportunity, headers in the company's CRM style (SF/HS/X)
  fields.csv             field dictionary for --prep (field, label, type, picklist_values)
  config.json            the confirmed config: columns, stages, stage_values, amount_is, email (own_domains, record
                         header, domain column, free-mail domains)
  calls/                 <call>.txt notes and transcripts (record_id/call_date/kind header) and calls.json
  emails/                <thread>-<n>.eml, one message each (n = 1-based message index)
  proposals.notes.json   scripted Tier-1 agent readings for the calls/ run (names lane C's run_skills.py reads)
  proposals.email.json   the same for the emails/ run (never a `threads` answer: ambiguous threads must stay asks)
  commands.json          the two harness commands

Scripted proposals: every fact the world says the call states (polarity 'asserted') is proposed with its quote
(speaker label added when the speaker is the person named). Facts the skill must refuse (negated, rival_quote,
quoted_history, hypothetical) are proposed too, as an over-eager agent would, but only for a call and field with no
asserted fact (the skill keeps the last proposal per call and field). forecast_category facts are not proposable.

Email: a message from the company's own domain carries `X-CRM-Record: <id>` when the thread has exactly one
candidate record; ambiguous threads carry none, so the skill must ask. A single-candidate thread with no message from
the company's own domain would fall back to domain matching and become a question: it gets one short reply from the
record's owner appended (last message, no facts, earlier message numbers unchanged) and the change is logged in
export_log.json. The exporter never raises on a world's thread shape. A spoofed message shows an email address
as its display name. Attachments are rendered from the world document they reference (export_docs) in the
attachment's format. Deterministic MIME: fixed boundaries, no generated Message-IDs or dates.
"""
from __future__ import annotations

import base64
import hashlib
import tempfile
from datetime import datetime
from email.utils import format_datetime, formataddr
from pathlib import Path

import export_docs as ed

SKILL = "call-notes"

# canonical field -> header per CRM style. 'domain' is read by the email matcher (config email.domain_column).
STYLES = {
    "SF": {"id": "Opportunity ID", "account": "Account Name", "stage": "Stage", "close_date": "Close Date",
           "amount": "Amount", "economic_buyer": "Economic Buyer", "champion": "Champion", "next_step": "Next Step",
           "next_step_date": "Next Step Date", "competitor": "Competitor", "forecast_category": "Forecast Category",
           "domain": "Website"},
    "HS": {"id": "Record ID", "account": "Associated Company", "stage": "Deal Stage", "close_date": "Close Date",
           "amount": "Amount", "economic_buyer": "Economic Buyer", "champion": "Champion", "next_step": "Next Step",
           "next_step_date": "Next Activity Date", "competitor": "Competitor", "forecast_category": "Forecast Category",
           "domain": "Company Domain Name"},
    "X": {"id": "Deal Ref", "account": "Customer", "stage": "Opp Stage", "close_date": "Expected Signature",
          "amount": "Yearly Value", "economic_buyer": "Signer", "champion": "Sponsor", "next_step": "Agreed Action",
          "next_step_date": "Action Due", "competitor": "Rival", "forecast_category": "Commit Level",
          "domain": "Customer Web"},
}
ORDER = ["id", "account", "stage", "close_date", "amount", "economic_buyer", "champion", "next_step",
         "next_step_date", "competitor", "forecast_category", "domain"]
TYPES = {"close_date": "date", "next_step_date": "date", "amount": "currency", "stage": "picklist",
         "forecast_category": "picklist"}
PROPOSABLE = ("stage", "close_date", "amount", "economic_buyer", "champion", "next_step", "next_step_date", "competitor")
REFUSED = ("negated", "rival_quote", "quoted_history", "hypothetical")
RECORD_HEADER = "X-CRM-Record"
MESSY_SUPPORTED = {"bom", "cp1252", "currency_symbols", "thousands_separators", "trailing_whitespace",
                   "instruction_like_text", "crm_headers", "crm_stage_names"}


def _style(world):
    return world["company"].get("crm", {}).get("column_style") or world["company"]["crm_style"]


def _stage_label(world, stage):
    return (world["company"].get("crm", {}).get("stage_labels") or {}).get(stage, stage)


def _labels(world):
    return world["company"].get("crm", {}).get("stage_labels") or {}


def _messy(world):
    out = {}
    for m in world["company"].get("messy", []):
        if SKILL in m.get("skills", []):
            if m["kind"] not in MESSY_SUPPORTED:
                raise ValueError(f"call-notes exporter has no messy kind {m['kind']!r} (supported: {sorted(MESSY_SUPPORTED)})")
            out[m["kind"]] = m.get("params") or {}
    return out


def _amount(v, world, messy):
    if v is None:
        return ""
    s = f"{v:,.0f}" if "thousands_separators" in messy or "currency_symbols" in messy else ed.fmt_num(round(v, 2))
    if "currency_symbols" in messy:
        s = (messy["currency_symbols"].get("symbol") or "$") + s
    return s


def records(world):
    """(header, rows) of the CRM export."""
    style = STYLES[_style(world)]
    messy = _messy(world)
    acc = {a["id"]: a for a in world["accounts"]}
    con = {c["id"]: f"{c['first_name']} {c['last_name']}" for c in world["contacts"]}
    roles = {}
    for r in sorted(world["contact_roles"], key=lambda r: (r["opportunity_id"], r["role"], r["contact_id"])):
        roles.setdefault((r["opportunity_id"], r["role"].lower()), r["contact_id"])
    rows = []
    for o in sorted(world["opportunities"], key=lambda o: o["id"]):
        a = acc.get(o["account_id"], {})
        eb = roles.get((o["id"], "economic buyer")) or o.get("decision_maker_id")
        ch = roles.get((o["id"], "champion"))
        domain = a.get("website") if _style(world) == "SF" else a.get("domain")
        vals = {"id": o["id"], "account": a.get("name", ""), "stage": _stage_label(world, o["stage"]),
                "close_date": o.get("close_date") or "", "amount": _amount(o.get("amount"), world, messy),
                "economic_buyer": con.get(eb, ""), "champion": con.get(ch, ""), "next_step": o.get("next_step") or "",
                "next_step_date": o.get("next_step_date") or "", "competitor": o.get("competitor") or "",
                "forecast_category": o.get("forecast_category") or "", "domain": domain or ""}
        row = [vals[k] for k in ORDER]
        if "trailing_whitespace" in messy:
            row = [f"{v} " if isinstance(v, str) and v else v for v in row]
        rows.append(row)
    return [style[k] for k in ORDER], rows


def config(world):
    style = STYLES[_style(world)]
    stages = [s for s in sorted(world["stages"], key=lambda s: s["order"])]
    company = world["company"]
    return {
        "crm": "csv",
        "columns": {style[k]: k for k in ORDER if k != "domain"},
        "stages": [_stage_label(world, s["name"]) for s in stages],
        "stage_values": {_stage_label(world, s["name"]): ("won" if s["is_won"] else "lost") if s["is_closed"] else "open"
                         for s in stages},
        "amount_is": "yearly",
        "email": {"own_domains": sorted(company.get("crm", {}).get("own_email_domains") or [company["domain"]]),
                  "record_header": RECORD_HEADER, "domain_column": style["domain"],
                  "free_domains": sorted(company.get("free_mail_domains") or [])},
    }


def fields_dictionary(world):
    style = STYLES[_style(world)]
    stages = [_stage_label(world, s["name"]) for s in sorted(world["stages"], key=lambda s: s["order"])]
    fc = sorted({o["forecast_category"] for o in world["opportunities"] if o.get("forecast_category")})
    rows = []
    for k in ORDER:
        pick = ";".join(stages) if k == "stage" else ";".join(fc) if k == "forecast_category" else ""
        rows.append([style[k], style[k], TYPES.get(k, "text"), pick])
    return ["field", "label", "type", "picklist_values"], rows


# ----------------------------------------------------------------------------------------------- calls


def call_text(call):
    head = []
    if call.get("opportunity_id"):
        head.append(f"record_id: {call['opportunity_id']}")
    head += [f"call_date: {call['call_date']}", f"kind: {call['kind']}"]
    if call["kind"] == "transcript":
        body = [f"{ln['speaker']}: {ln['text']}" if ln.get("speaker") else ln["text"] for ln in call["lines"]]
    else:
        body = [ln["text"] for ln in call["lines"]]
    return "\n".join(head) + "\n\n" + "\n".join(body) + "\n"


def call_json(call):
    item = {"id": call["id"], "record_id": call.get("opportunity_id") or "", "call_date": call["call_date"]}
    if any(ln.get("speaker") for ln in call["lines"]):
        item["transcript"] = [[ln.get("speaker") or "", ln["text"]] for ln in call["lines"]]
    else:
        item["note"] = "\n".join(ln["text"] for ln in call["lines"])
    return item


def _quote_with_label(call, fact):
    """Prefix the speaker label when the line's speaker is the person the fact names."""
    q = fact["quote"]
    if fact["field"] not in ("economic_buyer", "champion"):
        return q
    for ln in call["lines"]:
        sp = ln.get("speaker")
        if sp and q in ln["text"] and str(fact["value"]).split()[0].lower() in sp.lower():
            return f"{sp}: {q}"
    return q


def proposals(items, stage_labels=None):
    """items: [(call_id, fact, quote)] -> proposals list: refused readings first, asserted last, per call+field.
    Stage values are written in the CRM's own stage labels (company.crm.stage_labels)."""
    stage_labels = stage_labels or {}
    asserted = {(c, f["field"]) for c, f, _q in items if f["polarity"] == "asserted"}
    first, last = [], []
    for c, f, q in items:
        if f["field"] not in PROPOSABLE:
            continue
        value = ed.fmt_num(f["value"]) if not isinstance(f["value"], str) else f["value"]
        if f["field"] == "stage":
            value = stage_labels.get(value, value)
        p = {"call": c, "field": f["field"], "value": value, "quote": q}
        if f["polarity"] == "asserted":
            last.append(p)
        elif f["polarity"] in REFUSED and (c, f["field"]) not in asserted:
            first.append(p)
    key = lambda p: (p["call"], p["field"], p["value"], p["quote"])
    return sorted(first, key=key) + sorted(last, key=key)


# ----------------------------------------------------------------------------------------------- email


def _dt(s: str) -> datetime:
    """ISO date-time, also with a trailing Z (fromisoformat on Python 3.10 refuses 'Z')."""
    return datetime.fromisoformat(s[:-1] + "+00:00" if s.endswith("Z") else s)


def _addr(person):
    return formataddr((person["name"], person["email"]))


def _thread_domain(world, thread):
    acc = {a["id"]: a for a in world["accounts"]}
    opp = {o["id"]: o for o in world["opportunities"]}
    for oid in [thread.get("opportunity_id")] + sorted(thread["candidate_opportunity_ids"]):
        o = opp.get(oid)
        if o and acc.get(o["account_id"], {}).get("domain"):
            return acc[o["account_id"]]["domain"]
    return "customer.example"


def _display_from(world, thread, msg):
    frm = msg["from"]
    if msg.get("spoofed_display_name") and "@" not in frm["name"]:
        local = ".".join(frm["name"].lower().split())
        return formataddr((f"{local}@{_thread_domain(world, thread)}", frm["email"]))
    return _addr(frm)


def _domain(email):
    return email.rsplit("@", 1)[-1].lower()


def _own(world):
    c = world["company"]
    return {d.lower() for d in (c.get("crm", {}).get("own_email_domains") or [c["domain"]])}


def _text_part(body, history, people):
    lines = list(body)
    for h in history:
        who = h["author"] + (f" <{people[h['author']]}>" if h["author"] in people else "")
        when = format_datetime(_dt(h["date"]))
        lines += ["", f"On {when}, {who} wrote:"] + [f"> {x}" for x in h["lines"]]
    return "\n".join(lines) + "\n"


def _html_part(body, history, people):
    e = ed.html.escape
    parts = [f"<p>{e(x)}</p>" for x in body]
    for h in history:
        who = h["author"] + (f" &lt;{e(people[h['author']])}&gt;" if h["author"] in people else "")
        when = format_datetime(_dt(h["date"]))
        parts.append(f"<div class=\"gmail_quote\">On {e(when)}, {who} wrote:<br><blockquote>"
                     + "".join(f"<p>{e(x)}</p>" for x in h["lines"]) + "</blockquote></div>")
    return "<html><body>\n" + "\n".join(parts) + "\n</body></html>\n"


def _b64(data: bytes) -> str:
    s = base64.b64encode(data).decode("ascii")
    return "\n".join(s[i:i + 76] for i in range(0, len(s), 76)) + "\n"


MIME_TYPES = {"pdf": "application/pdf", "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
              "html": "text/html", "txt": "text/plain"}


def eml_bytes(world, thread, n, msg, attachments, chain):
    """One message as RFC 5322 bytes. attachments: [(file_name, format, bytes)]; chain: earlier message ids."""
    people = {}
    for m in thread["messages"]:
        for p in [m["from"]] + m["to"] + m["cc"]:
            people.setdefault(p["name"], p["email"])
    seed = hashlib.sha256(f"{thread['id']}-{n}".encode()).hexdigest()[:12]
    head = [f"From: {_display_from(world, thread, msg)}",
            "To: " + ", ".join(_addr(p) for p in msg["to"])]
    if msg["cc"]:
        head.append("Cc: " + ", ".join(_addr(p) for p in msg["cc"]))
    subject = thread["subject"] if not msg.get("in_reply_to") else f"Re: {thread['subject']}"
    head += [f"Subject: {subject}", f"Date: {format_datetime(_dt(msg['date']))}",
             f"Message-ID: {msg['message_id']}"]
    if msg.get("in_reply_to"):
        head += [f"In-Reply-To: {msg['in_reply_to']}", "References: " + " ".join(chain)]
    if (len(thread["candidate_opportunity_ids"]) == 1 and thread.get("opportunity_id")
            and _domain(msg["from"]["email"]) in _own(world)):
        head.append(f"{RECORD_HEADER}: {thread['opportunity_id']}")
    head.append("MIME-Version: 1.0")
    text = _text_part(msg["body"], msg["quoted_history"], people)
    plain = ("Content-Type: text/plain; charset=utf-8\nContent-Transfer-Encoding: 8bit\n\n" + text)
    if msg.get("html_alternative"):
        b = f"=_alt_{seed}"
        body = (f"Content-Type: multipart/alternative; boundary=\"{b}\"\n\n--{b}\n{plain}\n--{b}\n"
                "Content-Type: text/html; charset=utf-8\nContent-Transfer-Encoding: 8bit\n\n"
                + _html_part(msg["body"], msg["quoted_history"], people) + f"\n--{b}--\n")
    else:
        body = plain
    if attachments:
        b = f"=_mix_{seed}"
        parts = [f"Content-Type: multipart/mixed; boundary=\"{b}\"\n\n--{b}\n{body}"]
        for name, fmt, data in attachments:
            parts.append(f"\n--{b}\nContent-Type: {MIME_TYPES[fmt]}; name=\"{name}\"\n"
                         f"Content-Disposition: attachment; filename=\"{name}\"\nContent-Transfer-Encoding: base64\n\n"
                         + _b64(data))
        body = "".join(parts) + f"\n--{b}--\n"
    return ("\n".join(head) + "\n" + body).encode("utf-8")


def check_thread_matchable(world, thread):
    """A one-candidate thread must reach its record: by the header (an own-domain sender) or a unique domain."""
    if len(thread["candidate_opportunity_ids"]) != 1:
        return
    own = _own(world)
    if any(_domain(m["from"]["email"]) in own for m in thread["messages"]):
        return
    acc = {a["id"]: a.get("domain") for a in world["accounts"]}
    free = {d.lower() for d in world["company"].get("free_mail_domains") or []}
    domains = {_domain(p["email"]) for m in thread["messages"] for p in [m["from"]] + m["to"] + m["cc"]} - own - free
    hits = {o["id"] for o in world["opportunities"] if acc.get(o["account_id"]) in domains}
    if len(hits) != 1:
        raise ValueError(f"{thread['id']}: one candidate record but no message from {sorted(own)} to carry "
                         f"{RECORD_HEADER}, and its domains match {len(hits)} records: the skill would ask, not match")


def heal_thread(world, thread):
    """(thread, log entry or None): append an own-domain reply when check_thread_matchable would fail."""
    try:
        check_thread_matchable(world, thread)
        return thread, None
    except ValueError as e:
        reason = str(e)
    opp = next((o for o in world["opportunities"] if o["id"] == thread["opportunity_id"]), None)
    emp = {x["id"]: x for x in world["employees"]}
    own = sorted(_own(world))
    sender = emp.get((opp or {}).get("owner_id")) or next((x for x in sorted(world["employees"], key=lambda x: x["id"])
                                                            if _domain(x.get("email") or "") in own), None)
    if sender is None or not sender.get("email"):
        return thread, {"thread": thread["id"], "action": "none", "reason": reason + "; no own-domain employee to reply"}
    last = thread["messages"][-1]
    when = _dt(last["date"]).replace(microsecond=0)
    from datetime import timedelta
    reply = {"message_id": f"<{thread['id']}-{len(thread['messages']) + 1}@{_domain(sender['email'])}>",
             "in_reply_to": last["message_id"], "date": (when + timedelta(hours=2)).isoformat(),
             "from": {"name": sender["name"], "email": sender["email"]}, "to": [last["from"]], "cc": [],
             "spoofed_display_name": False, "body": [f"Thanks, {last['from']['name'].split()[0]}.", "Noted on our side.",
                                                      sender["name"].split()[0]],
             "quoted_history": [], "attachments": [], "html_alternative": False}
    healed = dict(thread, messages=list(thread["messages"]) + [reply])
    plants = sorted(p["id"] for p in world.get("plants", []) if thread["id"] in p["record_ids"])
    return healed, {"thread": thread["id"], "action": f"appended own-domain reply {thread['id']}-{len(healed['messages'])}",
                    "reason": reason, "plants": plants}


def _attachment_doc(world, att):
    docs = {d["id"]: d for d in world["documents"]}
    doc = docs.get(att.get("document_id") or "")
    if doc is None:
        title = att["file_name"].rsplit(".", 1)[0].replace("_", " ").replace("-", " ").title()
        blank = {"kind": "paragraph", "text": "", "rows": None, "field": None, "value": None, "redline": "none",
                 "instruction_like": False, "decoy_for": None}
        doc = {"id": f"ATT-{att['file_name']}", "kind": "order_form", "contract_id": None, "account_id": "",
               "format": att["format"], "file_name": att["file_name"], "title": title, "date_style": "iso",
               "hazard": "none", "expected": {"fields": {}},
               "pages": [{"number": 1, "blocks": [dict(blank, kind="heading", text=title),
                                                  dict(blank, text=f"{title}: see the thread for details.")]}]}
    elif att["format"] != doc["format"] or doc["hazard"] not in ed.SUPPORTED.get(att["format"], set()):
        doc = dict(doc, hazard="none")
    return doc


def render_attachments(world):
    """{(thread_id, n, i): bytes} for every attachment, rendered in one Node run."""
    out, jobs, paths = {}, [], {}
    with tempfile.TemporaryDirectory() as tmp:
        for t in sorted(world["email_threads"], key=lambda t: t["id"]):
            for n, msg in enumerate(t["messages"], 1):
                for i, att in enumerate(msg["attachments"]):
                    if att["format"] not in MIME_TYPES:
                        raise ValueError(f"{t['id']}-{n}: attachment format {att['format']!r}")
                    p = Path(tmp) / f"{t['id']}-{n}-{i}.{att['format']}"
                    ed.render(world, _attachment_doc(world, att), att["format"], p, [], jobs)
                    paths[(t["id"], n, i)] = p
        ed.run_node_jobs(jobs)
        for k, p in paths.items():
            out[k] = p.read_bytes()
    return out


# ----------------------------------------------------------------------------------------------- export


def export(world: dict, out_dir, rng=None) -> list:
    base = ed.fresh_dir(Path(out_dir) / SKILL)
    written = []
    messy = _messy(world)
    header, rows = records(world)
    text = ed.csv_text(header, rows)
    if "cp1252" in messy:
        data = text.encode("cp1252", errors="replace")
    elif "bom" in messy:
        data = b"\xef\xbb\xbf" + text.encode("utf-8")
    else:
        data = text.encode("utf-8")
    ed.write_bytes(base / "records.csv", data, written)
    fh, fr = fields_dictionary(world)
    ed.write_csv(base / "fields.csv", fh, fr, written)
    ed.write_json(base / "config.json", config(world), written)

    calls = sorted(world["calls"], key=lambda c: c["id"])
    note_items = []
    for c in calls:
        if c["kind"] in ("note", "transcript"):
            ed.write_text(base / "calls" / f"{c['id']}.txt", call_text(c), written)
        for f in c["facts"]:
            note_items.append((c["id"], f, _quote_with_label(c, f)))
    js = [call_json(c) for c in calls if c["kind"] == "json"]
    if js:
        ed.write_json(base / "calls" / "calls.json", {"calls": js}, written)

    atts = render_attachments(world)
    email_items = []
    log = []
    for t in sorted(world["email_threads"], key=lambda t: t["id"]):
        t, entry = heal_thread(world, t)
        if entry:
            log.append(entry)
        chain, ids = [], {}
        for n, msg in enumerate(t["messages"], 1):
            ids[msg["message_id"]] = n
            files = [(a["file_name"], a["format"], atts[(t["id"], n, i)]) for i, a in enumerate(msg["attachments"])]
            ed.write_bytes(base / "emails" / f"{t['id']}-{n}.eml", eml_bytes(world, t, n, msg, files, list(chain)), written)
            chain.append(msg["message_id"])
        for f in t["facts"]:
            if f.get("message"):
                email_items.append((f"{t['id']}-{f['message']}", f, f["quote"]))

    if log:
        ed.write_json(base / "export_log.json", {"threads": log}, written)
    if calls:
        ed.write_json(base / "proposals.notes.json", {"proposals": proposals(note_items, _labels(world))}, written)
    if world["email_threads"]:
        ed.write_json(base / "proposals.email.json", {"proposals": proposals(email_items, _labels(world))}, written)
    cmd = ["python3", "skills/revops-call-notes-to-crm/scripts/call_notes.py", "--crm", "csv",
           "--records", "{data}/call-notes/records.csv", "--config", "{data}/call-notes/config.json"]
    commands = {}
    if calls:
        commands["notes"] = cmd + ["--calls", "{data}/call-notes/calls", "--proposals",
                                   "{data}/call-notes/proposals.notes.json", "--out", "{run}/call-notes/notes"]
    if world["email_threads"]:
        commands["email"] = cmd + ["--calls", "{data}/call-notes/emails", "--proposals",
                                   "{data}/call-notes/proposals.email.json", "--out", "{run}/call-notes/email"]
    ed.write_json(base / "commands.json", {"placeholders": {"data": "bench/data/<slug>", "run": "bench/out/<run_id>/<slug>"},
                                          "runs": commands}, written)
    return sorted(written)
