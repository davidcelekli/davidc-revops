"""Lane B2: call-notes exporter (bench/gen/export_comms.py)."""
import copy
import csv
import email
import io
import json
import subprocess
import sys
import tempfile
import unittest
from email import policy
from pathlib import Path

BENCH = Path(__file__).resolve().parents[1]
REPO = BENCH.parent
sys.path.insert(0, str(BENCH / "gen"))
import export_comms as ec  # noqa: E402

TINY = json.loads((BENCH / "fixtures" / "tiny" / "world.json").read_text())
CALL_NOTES = REPO / "skills" / "revops-call-notes-to-crm" / "scripts"
ROWAN = {"name": "Rowan Pell", "email": "rowan.pell@tinmarsh.example"}
GRETA = {"name": "Greta Sandvik", "email": "greta.sandvik@quillon.example"}


def msg(mid, irt, date, frm, to, body, spoof=False, atts=(), hist=()):
    return {"message_id": mid, "in_reply_to": irt, "date": date, "from": frm, "to": to, "cc": [],
            "spoofed_display_name": spoof, "body": body, "quoted_history": list(hist), "attachments": list(atts),
            "html_alternative": False}


def variant():
    """Tiny plus a note, a .json call, an ambiguous thread and a spoofed reply with attachments."""
    w = copy.deepcopy(TINY)
    line = lambda t: {"speaker": None, "text": t, "instruction_like": False}
    w["calls"] += [
        {"id": "c002-brackwell", "opportunity_id": "O003", "account_id": "A001", "call_date": "2026-11-20", "kind": "note",
         "speakers": [], "lines": [line("Hana will sign the order form by December 18, 2026.")],
         "facts": [{"field": "close_date", "value": "2026-12-18", "polarity": "asserted", "message": None,
                    "quote": "Hana will sign the order form by December 18, 2026."}]},
        {"id": "c003-saltmere", "opportunity_id": "O005", "account_id": "A003", "call_date": "2026-11-25", "kind": "json",
         "speakers": [], "lines": [line("Noor Castell confirmed the annual price is $44,000 a year.")],
         "facts": [{"field": "amount", "value": 44000, "polarity": "asserted", "message": None,
                    "quote": "Noor Castell confirmed the annual price is $44,000 a year."}]}]
    w["email_threads"] += [
        {"id": "th002-quillon", "candidate_opportunity_ids": ["O004", "O007"], "opportunity_id": None, "subject": "Pricing",
         "messages": [msg("<th002-1@quillon.example>", None, "2026-11-26T09:00:00-05:00", GRETA, [ROWAN],
                          ["Rowan,", "We are comparing you with Fernbrook on price.", "Greta"])],
         "facts": [{"field": "competitor", "value": "Fernbrook", "polarity": "asserted", "message": 1,
                    "quote": "We are comparing you with Fernbrook on price."}]},
        {"id": "th003-brackwell", "candidate_opportunity_ids": ["O003"], "opportunity_id": "O003", "subject": "Order form",
         "messages": [
             msg("<th003-1@tinmarsh.example>", None, "2026-11-26T10:00:00-05:00", ROWAN,
                 [{"name": "Hana Ostrow", "email": "hana.ostrow@brackwell.example"}], ["Hi Hana,", "Attached.", "Rowan"],
                 atts=[{"file_name": "order_form.pdf", "format": "pdf", "document_id": "DOC001"},
                       {"file_name": "notes.txt", "format": "txt", "document_id": None}]),
             msg("<th003-2@mail.example>", "<th003-1@tinmarsh.example>", "2026-11-27T08:00:00-05:00",
                 {"name": "Hana Ostrow", "email": "hana.o@mail.example"}, [ROWAN],
                 ["Rowan,", "We will sign the order form by December 19, 2026.", "Hana"], spoof=True,
                 hist=[{"author": "Rowan Pell", "date": "2026-11-26T10:00:00-05:00", "lines": ["Attached."]}])],
         "facts": [{"field": "close_date", "value": "2026-12-19", "polarity": "asserted", "message": 2,
                    "quote": "We will sign the order form by December 19, 2026."}]}]
    return w


def parse_eml(path):
    return email.message_from_bytes(Path(path).read_bytes(), policy=policy.default)


class Records(unittest.TestCase):
    def test_headers_follow_crm_style_and_config_maps_every_field(self):
        sys.path.insert(0, str(CALL_NOTES))
        import crm  # the skill's own column resolver
        for style in ("SF", "HS", "X"):
            w = copy.deepcopy(TINY)
            w["company"]["crm"]["column_style"] = style
            header, rows = ec.records(w)
            self.assertEqual(header[0], ec.STYLES[style]["id"])
            cols = crm.resolve_columns(header, ec.config(w)["columns"])
            self.assertEqual(set(cols), set(crm.CANONICAL), style)
        header, rows = ec.records(TINY)
        o4 = dict(zip(header, [r for r in rows if r[0] == "O004"][0]))
        self.assertEqual((o4["Amount"], o4["Champion"], o4["Economic Buyer"], o4["Website"]),
                         ("18000", "Amos Treller", "Greta Sandvik", "https://www.quillon.example/"))

    def test_config_stage_values_and_email_settings(self):
        cfg = ec.config(TINY)
        self.assertEqual(cfg["stage_values"]["Closed Won"], "won")
        self.assertEqual(cfg["stage_values"]["Proposal"], "open")
        self.assertEqual(cfg["email"]["own_domains"], ["tinmarsh.example"])
        self.assertEqual(cfg["email"]["free_domains"], ["mail.example"])

    def test_messy_currency_and_unsupported_kind(self):
        w = copy.deepcopy(TINY)
        w["company"]["messy"] = [{"kind": "currency_symbols", "params": {"symbol": "CA$"}, "skills": ["call-notes"]}]
        header, rows = ec.records(w)
        self.assertEqual(dict(zip(header, rows[0]))["Amount"], "CA$48,000")
        w["company"]["messy"] = [{"kind": "duplicate_ids", "params": {}, "skills": ["call-notes"]}]
        with self.assertRaisesRegex(ValueError, "duplicate_ids"):
            ec.records(w)


class Proposals(unittest.TestCase):
    def test_refused_readings_only_where_no_asserted_fact_and_asserted_last(self):
        f = lambda field, value, pol: {"field": field, "value": value, "polarity": pol, "quote": f"{field} {value}"}
        items = [("c1", f("amount", 25000, "rival_quote"), "q1"), ("c1", f("amount", 21000, "asserted"), "q2"),
                 ("c1", f("stage", "Negotiation", "negated"), "q3"), ("c1", f("forecast_category", "commit", "asserted"), "q4")]
        out = ec.proposals(items)
        self.assertEqual([(p["field"], p["value"]) for p in out], [("stage", "Negotiation"), ("amount", "21000")])

    def test_stage_values_use_the_crm_labels(self):
        f = {"field": "stage", "value": "Negotiation", "polarity": "asserted", "quote": "We're moving to terms."}
        self.assertEqual(ec.proposals([("c1", f, f["quote"])], {"Negotiation": "Terms"})[0]["value"], "Terms")

    def test_speaker_label_added_for_named_person(self):
        call = {"lines": [{"speaker": "Ines Duarte", "text": "I've been pushing for this internally.", "instruction_like": False}]}
        fact = {"field": "champion", "value": "Ines Duarte", "quote": "I've been pushing for this internally."}
        self.assertEqual(ec._quote_with_label(call, fact), "Ines Duarte: I've been pushing for this internally.")


class Threads(unittest.TestCase):
    def test_z_dates_render(self):
        t = copy.deepcopy(TINY["email_threads"][0])
        t["messages"][0]["date"] = "2026-11-23T15:00:00Z"
        raw = ec.eml_bytes(TINY, t, 1, t["messages"][0], [], []).decode()
        self.assertIn("Date: Mon, 23 Nov 2026 15:00:00 +0000", raw)

    def test_single_candidate_thread_needs_own_sender_or_unique_domain(self):
        t = copy.deepcopy(TINY["email_threads"][0])
        t["messages"] = t["messages"][1:]
        t["messages"][0]["in_reply_to"] = None
        with self.assertRaisesRegex(ValueError, "would ask"):
            ec.check_thread_matchable(TINY, t)
        ec.check_thread_matchable(TINY, TINY["email_threads"][0])

    def test_unmatchable_thread_is_healed_and_logged_never_raised(self):
        w = copy.deepcopy(TINY)
        t = w["email_threads"][0]
        t["messages"] = t["messages"][1:]
        t["messages"][0]["in_reply_to"] = None
        for f in t["facts"]:
            f["message"] = 1 if f["message"] == 2 else None
        healed, entry = ec.heal_thread(w, t)
        self.assertEqual(len(healed["messages"]), 2)
        self.assertEqual(healed["messages"][1]["from"]["email"], "rowan.pell@tinmarsh.example")
        ec.check_thread_matchable(w, healed)
        self.assertEqual(entry["plants"], ["tinmarsh-CN-quoted-01"])
        with tempfile.TemporaryDirectory() as tmp:
            ec.export(w, tmp)
            log = json.loads(Path(tmp, "call-notes/export_log.json").read_text())["threads"]
            self.assertEqual(log[0]["action"], "appended own-domain reply th001-quillon-2")
            raw = Path(tmp, "call-notes/emails/th001-quillon-2.eml").read_bytes().decode()
            self.assertIn("X-CRM-Record: O007", raw)


class Export(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.paths = ec.export(variant(), cls.tmp.name)
        cls.base = Path(cls.tmp.name, "call-notes")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_layout(self):
        rel = sorted(str(p.relative_to(self.base)) for p in self.paths)
        self.assertEqual(rel, ["calls/c001-quillon.txt", "calls/c002-brackwell.txt", "calls/calls.json", "commands.json",
                               "config.json", "emails/th001-quillon-1.eml", "emails/th001-quillon-2.eml",
                               "emails/th002-quillon-1.eml", "emails/th003-brackwell-1.eml", "emails/th003-brackwell-2.eml",
                               "fields.csv", "proposals.email.json", "proposals.notes.json", "records.csv"])
        self.assertTrue((self.base / "calls/c001-quillon.txt").read_text().startswith(
            "record_id: O004\ncall_date: 2026-11-18\nkind: transcript\n\nRowan (us): Thanks Amos."))
        self.assertEqual(json.loads((self.base / "calls/calls.json").read_text())["calls"][0]["note"],
                         "Noor Castell confirmed the annual price is $44,000 a year.")

    def test_record_header_only_from_own_domain_on_single_candidate_threads(self):
        self.assertEqual(parse_eml(self.base / "emails/th001-quillon-1.eml")["X-CRM-Record"], "O007")
        self.assertIsNone(parse_eml(self.base / "emails/th001-quillon-2.eml")["X-CRM-Record"])
        self.assertIsNone(parse_eml(self.base / "emails/th002-quillon-1.eml")["X-CRM-Record"])

    def test_reply_threading_quoted_history_and_spoofed_name(self):
        m = parse_eml(self.base / "emails/th003-brackwell-2.eml")
        self.assertEqual((m["In-Reply-To"], m["Subject"]), ("<th003-1@tinmarsh.example>", "Re: Order form"))
        self.assertEqual(m["From"].addresses[0].display_name, "hana.ostrow@brackwell.example")
        self.assertEqual(m["From"].addresses[0].addr_spec, "hana.o@mail.example")
        body = m.get_body(("plain",)).get_content()
        self.assertIn("wrote:\n> Attached.", body)

    def test_attachments_are_rendered_documents(self):
        m = parse_eml(self.base / "emails/th003-brackwell-1.eml")
        atts = {a.get_filename(): a.get_content() for a in m.iter_attachments()}
        self.assertTrue(atts["order_form.pdf"].startswith(b"%PDF-"))
        self.assertIn("see the thread", atts["notes.txt"])

    def test_no_threads_answer_for_ambiguous_threads(self):
        data = json.loads((self.base / "proposals.email.json").read_text())
        self.assertNotIn("threads", data)
        self.assertIn({"call": "th002-quillon-1", "field": "competitor", "value": "Fernbrook",
                       "quote": "We are comparing you with Fernbrook on price."}, data["proposals"])

    def test_deterministic(self):
        with tempfile.TemporaryDirectory() as other:
            ec.export(variant(), other)
            for p in self.paths:
                self.assertEqual(p.read_bytes(), (Path(other) / p.relative_to(self.tmp.name)).read_bytes(), str(p))

    def test_skill_reads_both_runs(self):
        cmds = json.loads((self.base / "commands.json").read_text())["runs"]
        rows = {}
        for run, argv in cmds.items():
            argv = [a.replace("{data}", self.tmp.name).replace("{run}", f"{self.tmp.name}/out") for a in argv]
            p = subprocess.run(argv, cwd=REPO, capture_output=True, text=True, timeout=120)
            self.assertEqual(p.returncode, 0, p.stderr[-800:])
            rows[run] = list(csv.DictReader(io.StringIO(Path(self.tmp.name, "out/call-notes", run, "recommendations.csv").read_text())))
            asks = json.loads(Path(self.tmp.name, "out/call-notes", run, "asks.json").read_text())["asks"]
            if run == "email":
                self.assertEqual([a["call"] for a in asks], ["th002-quillon-1"])
        got = {(r["call"], r["field"], r["recommended"], r["status"]) for r in rows["notes"]}
        self.assertIn(("c001-quillon", "amount", "21000", "Update"), got)
        self.assertIn(("c001-quillon", "stage", "Negotiation", "Held back"), got)
        self.assertIn(("c003-saltmere", "amount", "44000", "Update"), got)
        email_rows = {(r["call"], r["field"]): r["status"] for r in rows["email"]}
        self.assertEqual(email_rows[("th003-brackwell-2", "close_date")], "Check")
        self.assertNotEqual(email_rows.get(("th001-quillon-2", "amount")), "Update")


if __name__ == "__main__":
    unittest.main()
