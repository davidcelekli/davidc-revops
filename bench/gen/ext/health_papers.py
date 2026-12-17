"""Jobs for the skill options no other job uses: contract extraction, quotes, dashboards and the complete audit.

Same rules as health_flags.py. Colour figures come from the published formulas (WCAG 2 contrast, Ottosson's OKLab), worked
out here. The Redash script is only ever run with an address nothing answers and no API key: it stops before it sends.
"""
import io
import json
import zipfile

S = "{skills}/revops-"
STEPS = "{skills}/../bench/gen/ext/health_steps.py"


def text(regex, **kw):
    return {"kind": "text", "regex": regex, **kw}


def val(p, **kw):
    return {"kind": "json_value", "pointer": p, **kw}


def item(p, match, **kw):
    return {"kind": "json_find", "pointer": p, "match": match, **kw}


def refusal(words):
    return {"kind": "exit_code", "code": "nonzero", "stdout_regex": words}


def node(script, *args, name=None, **kw):
    return {"name": name or script.rsplit("/", 1)[-1], "argv": ["node", S + script, *args], **kw}


def py(script, *args, name=None, **kw):
    return {"name": name or script.rsplit("/", 1)[-1], "argv": ["python3", script if script.startswith("{") else S + script, *args], **kw}


def build(o):
    for i, f in enumerate((tolerance, own_fields, limits, plain_headings, quote_lint, own_template, catalogue_again, consent, palettes, themes, redash, rebuilt, audit_run, own_wiki)):
        if (o.n // 3 + i) % 3 == 0:
            f(o)


def raw(o, skill, name, data):
    path = o.dir / skill / "x-ho" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return f"{{data}}/{skill}/x-ho/{name}"


# ------------------------------------------------------------------ contracts

EX = "contract-extract/scripts/"


def order_form(o, total, seats, start="2027-04-01", more=""):
    return (f"# Order form\n\nOrder form no. HO-{o.n % 900 + 100}\n\nCustomer: {o.names[3]}\n\nTotal contract value: {o.cur} {total:,.2f}\n\nSeats: {seats} named users\n\nStart date: {start}\n\n{more}")


def tolerance(o):
    """The order is a little over the quote; whether that is a match depends on the tolerance, and the limit itself counts."""
    skill, why, quote = "doc-extract", "failure-modes/quote-order-mismatch.md", 100000 + 1000 * (o.n % 400)
    over = [0.4, 1.0, 2.5][o.n % 3]
    total = round(quote * (1 + over / 100), 2)
    steps = [node(EX + "parse.ts", "--in", o.write(skill, "order.md", order_form(o, total, 40)), "--out", "{run}/doc")]
    cases = [("default", None, 0.5), ("at", f"{over:g}", over), ("under", f"{over - 0.1:.1f}", over - 0.1), ("zero", "0", 0), ("wide", "5", 5)]
    for tag, given, _ in cases:
        steps.append(node(EX + "order_row.ts", "--doc", "{run}/doc", "--deal-id", "HO-1", "--quote-total", str(quote), "--quote-currency", o.cur, *(["--tolerance-pct", given] if given else []), name=tag, stdout=f"{tag}.json"))
    o.job(skill, "tolerance", steps)
    for tag, given, pct in cases:
        same = over <= pct + 1e-9
        loc, note = val("/match", equals=True), f"{over}% over the quote against a tolerance of {pct:g}%"
        if same:
            o.yes("ho_tolerance_match", tag, "tolerance", f"{tag}.json", loc, note, why, skill=skill, hard=tag == "at")
        else:
            o.no("ho_tolerance_mismatch", tag, "tolerance", f"{tag}.json", loc, val("/match", equals=False), note, why, skill=skill, hard=tag == "under")
    o.num("ho_tolerance_difference", "difference", "tolerance", "zero.json", val("/difference"), total - quote, "order less quote, to the cent", why, skill=skill)
    o.job(skill, "tolerance-bad", [steps[0], node(EX + "order_row.ts", "--doc", "{run}/doc", "--deal-id", "HO-1", "--quote-total", str(quote), "--quote-currency", o.cur, "--tolerance-pct", "-1")])
    o.yes("ho_option_refused", "below-zero", "tolerance-bad", "", refusal("tolerance"), "a tolerance below zero", why, cls="robust", skill=skill)


def own_fields(o):
    """A field list of the company's own, at parse time, afterwards, alone, and across an amendment; dates settled later."""
    skill, why = "doc-extract", "areas/closed-won-handoff.md"
    crates, later, credit = 120 + o.n % 80, 260 + o.n % 80, 5 + o.n % 9
    more = f"Service credit: {credit}% of the monthly fee\n"
    form = o.write(skill, "own_form.md", order_form(o, 90000, 40, "03/04/2027", f"Depot crates: {crates}\n\n{more}"))
    change = o.write(skill, "own_amendment.md", f"# Amendment No. 1\n\nThis amendment changes order form no. HO-{o.n % 900 + 100}.\n\nEffective date: 2027-06-01\n\nDepot crates: {later}\n")
    own = o.write(skill, "own_fields.json", {"fields": [{"name": "depot_crates", "type": "count", "labels": ["depot crates"]}, {"name": "service_credit", "type": "percent", "labels": ["service credit"]}]})
    copy = {"name": "keep", "argv": ["python3", STEPS, "copy", "{run}/doc/fields.json", "{run}/parsed.json"]}
    keep = lambda n: {**copy, "name": f"keep {n}", "argv": [*copy["argv"][:-1], f"{{run}}/{n}.json"]}
    o.job(skill, "own-fields", [
        node(EX + "parse.ts", "--in", form, "--out", "{run}/doc", "--schema", own), keep("parsed"),
        node(EX + "extract.ts", "--doc", "{run}/doc", "--schema", own, "--replace-schema", name="alone"), keep("alone"),
        node(EX + "extract.ts", "--doc", "{run}/doc", "--schema", own, "--date-order", "dmy", name="added"), keep("added"),
        node(EX + "parse.ts", "--in", change, "--out", "{run}/change", "--schema", own, name="amendment"),
        node(EX + "combine.ts", "--original", "{run}/doc", "--amendment", "{run}/change", "--schema", own, "--out", "{run}/family")])
    total = item("/fields", {"name": "total_contract_value", "status": "found"})
    for f in ("parsed", "alone", "added"):
        o.num("ho_own_field_read", f"{f}-crates", "own-fields", f"{f}.json", item("/fields", {"name": "depot_crates"}, field="/value"), crates, "the company's own field, by its label", why, skill=skill)
        o.num("ho_own_field_read", f"{f}-credit", "own-fields", f"{f}.json", item("/fields", {"name": "service_credit"}, field="/value"), credit, "a percentage by its label", why, skill=skill)
        if f == "alone":
            o.no("ho_own_fields_alone", f, "own-fields", f"{f}.json", total, item("/fields", {"name": "depot_crates"}), "only the company's file is used", why, skill=skill)
        else:
            o.yes("ho_own_fields_added", f, "own-fields", f"{f}.json", total, "the standard fields stay", why, skill=skill)
    o.yes("ho_dates_settled", "dmy", "own-fields", "added.json", item("/fields", {"name": "start_date", "value": "2027-04-03"}), "03/04/2027 read day first, as told", why, skill=skill)
    o.yes("ho_own_field_amended", "family", "own-fields", "family/family.json", text(rf"\b{later}\b"), f"the amendment raises it from {crates}", "failure-modes/booked-deal-differs-from-contract.md", skill=skill)


def docx(body):
    """A minimal Word file, the same bytes every time."""
    xml = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'
           + "".join(f"<w:p><w:r><w:t>{ln}</w:t></w:r></w:p>" for ln in body if ln) + "</w:body></w:document>")
    parts = {"[Content_Types].xml": '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" '
             'ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Override PartName="/word/document.xml" '
             'ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>',
             "_rels/.rels": '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="r1" '
             'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>',
             "word/document.xml": xml}
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in parts.items():
            z.writestr(zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0)), data, zipfile.ZIP_DEFLATED)
    return buf.getvalue()


def pdf(pages):
    """pages: [[(font, line)]], fonts F1 plain and F2 bold, one size. The same bytes every time."""
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>", None, b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>", b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>"]
    kids = []
    for lines in pages:
        s = "".join(f"BT /{f} 11 Tf 60 {760 - 22 * i} Td ({t}) Tj ET\n" for i, (f, t) in enumerate(lines) if t).encode("latin-1")
        kids.append(len(objs) + 1)
        objs.append(b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents %d 0 R >>" % (len(objs) + 2))
        objs.append(b"<< /Length %d >>\nstream\n" % len(s) + s + b"endstream")
    objs[1] = b"<< /Type /Pages /Kids [" + b" ".join(b"%d 0 R" % k for k in kids) + b"] /Count %d >>" % len(kids)
    out, at = b"%PDF-1.4\n", []
    for i, ob in enumerate(objs, 1):
        at.append(len(out))
        out += b"%d 0 obj\n" % i + ob + b"\nendobj\n"
    ref = len(out)
    return out + b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1) + b"".join(b"%010d 00000 n \n" % a for a in at) + b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, ref)


def limits(o):
    """Limits for files from strangers: over one, the file is refused and the limit named; one step wider, it is read."""
    skill, why = "doc-extract", "areas/procurement-security-review.md"
    body = order_form(o, 90000, 40, more="The customer may add seats at the same price. " * 6)
    size = len(body.encode())
    form, word = o.write(skill, "limits.md", body), raw(o, skill, "limits.docx", docx(body.split("\n") * 8))
    book = raw(o, skill, "limits.pdf", pdf([[("F1", ln) for ln in part] for part in (
        ("This order is between the two parties named below.", "It starts on the first of April and runs for a year."), ("Seats: 40 named users", "Support answers within one working day, by post or telephone."),
        ("Either side may end it in writing.", "Crates go back to the depot when the year is over."))]))
    for tag, flag, path, low, high in (("bytes", "--max-bytes", form, size - 1, size), ("unzipped", "--max-unzipped-bytes", word, 1500, 400000), ("pages", "--max-pages", book, 2, 3)):
        o.job(skill, f"{tag}-over", [node(EX + "parse.ts", "--in", path, "--out", "{run}/doc", flag, str(low))])
        o.job(skill, f"{tag}-inside", [node(EX + "parse.ts", "--in", path, "--out", "{run}/doc", flag, str(high), stdout="out.json")])
        o.yes("ho_limit_refused", tag, f"{tag}-over", "", refusal(rf"(?i){flag}|limit"), f"over {flag} {low}", why, cls="robust", skill=skill)
        o.yes("ho_limit_inside", tag, f"{tag}-inside", "out.json", val("/status", equals="ok"), f"within {flag} {high}", why, cls="robust", skill=skill)
    words = " ".join(f"Clause {i} says the parties meet every {i + 2} weeks to review the rollout plan." for i in range(40))
    long = o.write(skill, "long.md", f"# Schedule\n\n{words}\n\n## Parking\n\nVisitors park behind the north gate and sign the blue register.\n\n## Catering\n\nLunch is served at noon in the canteen on review days.\n")
    n = 60 + 10 * (o.n % 5)
    ask = ["--q", "visitors park north gate blue register"]
    o.job(skill, "chunks", [node(EX + "parse.ts", "--in", long, "--out", "{run}/doc", "--chunk-tokens", str(n)),
                            node(EX + "search.ts", "--doc", "{run}/doc", *ask, "--k", "1", name="one", stdout="one.json"),
                            node(EX + "search.ts", "--doc", "{run}/doc", "--q", "review rollout weeks", "--k", "3", name="three", stdout="three.json"),
                            node(EX + "search.ts", "--doc", "{run}/doc", "--q", "visitors park helicopter zebra", "--min-ratio", "0.9", name="strict", stdout="strict.json"),
                            node(EX + "search.ts", "--doc", "{run}/doc", "--q", "visitors park helicopter zebra", "--min-ratio", "0.05", name="loose", stdout="loose.json")])
    over = rf'"text":"(?:[^"\\]|\\.){{{4 * n + 40},}}"'
    o.no("ho_chunk_budget", "over", "chunks", "doc/chunks.jsonl", text(over), text(r'"text":'), f"no chunk is over {n} tokens at about four characters each", why, skill=skill)
    o.yes("ho_chunk_split", "split", "chunks", "doc/chunks.jsonl", text('"id":"c0008"'), f"2,900 characters of one schedule cannot fit fewer than eight chunks of {n} tokens", why, skill=skill)
    o.yes("ho_search_best", "first", "chunks", "one.json", val("/hits/0/node_path", regex_value="Parking"), "the only section about visitors", why, skill=skill)
    o.no("ho_search_count", "second", "chunks", "one.json", val("/hits/1"), val("/hits/0"), "one hit asked for", why, skill=skill)
    o.yes("ho_search_count_three", "third", "chunks", "three.json", val("/hits/2"), "forty clauses match; three hits asked for", why, skill=skill)
    o.yes("ho_search_abstains", "strict", "chunks", "strict.json", val("/abstained", equals=True), "half the words are nowhere in the document and nine tenths of a full score was asked for", why, skill=skill)
    o.yes("ho_search_answers", "loose", "chunks", "loose.json", val("/hits/0/node_path", regex_value="Parking"), "the same question with a low bar", why, skill=skill)


def plain_headings(o):
    """Headings set in bold at body size: read as sections, and as plain lines with --no-bold."""
    skill, why = "doc-extract", "areas/closed-won-handoff.md"
    name = ["Service credits", "Data residency", "Crate returns", "Holiday cover"][o.n % 4]
    lines = [("F1", "This order is between the two parties named on the cover and runs for a year."), ("F2", name), ("F1", "The supplier answers within one working day and keeps a written log of it."),
             ("F1", "The customer can ask to see that log at any time during the term.")]
    path = raw(o, skill, "bold.pdf", pdf([lines]))
    o.job(skill, "bold", [node(EX + "parse.ts", "--in", path, "--out", "{run}/bold"), node(EX + "parse.ts", "--in", path, "--out", "{run}/plain", "--no-bold", name="plain")])
    loc = text(rf'"title": ?"{name}"')
    o.yes("ho_bold_heading", "bold", "bold", "bold/tree.json", loc, "an all-bold line is a heading", why, skill=skill)
    o.no("ho_bold_heading_ignored", "plain", "bold", "plain/tree.json", loc, val("/root"), "bold is not used to find headings, and nothing else marks this one", why, skill=skill)


# ------------------------------------------------------------------ quotes

CPQ = "cpq/scripts/"


def quote_files(o, what, **values):
    skill, price = "cpq", 1000 + 10 * (o.n % 300)
    cat = o.write(skill, f"{what}_products.csv", [{"sku": s, "name": n, "family": "core", "description": n, "list_price": p, "unit": "year", "billing": "recurring", "active": "true", "currency": o.cur, "cost": ""}
                                                  for s, n, p in (("HO-CORE", "Core plan", price), ("HO-HELP", "Help desk", price // 2))])
    rules = o.write(skill, f"{what}_rules.csv", "name,kind,skus,families,priority,active,starts_on,ends_on,config\n")
    buyer, rep = o.names[4], o.people[0]
    quote = {"name": f"Order form: {buyer}", "template": "order_form", "currency": o.cur, "term_months": 12, "start_on": "2027-02-01",
             "customer": {"name": buyer, "billing_address": "1 Example Road", "company_number": "REG-1", "registered_address": "1 Example Road", "tax_id": "EX-1", "phone": "555-0100", "billing_contact": "Ro Vantel", "billing_email": "ap@buyer.example", "po_number": "PO-1"},
             "values": {"seller_name": o.c["name"], "seller_address": "2 Example Road", "order_number": "HO-7", "offer_expires": "2027-11-30", "agreement_date": "2026-11-16", "use_case": "Daily work", "permitted_users": "Named users",
                        "entities_covered": buyer, "data_region": "EU", "payment_method": "Bank transfer", "seller_legal_name": o.c["name"], "remittance_details": "On each invoice", "payment_terms": "Net 30", "billing_frequency": "Annually in advance", **values},
             "signatories": [{"role": "client", "name": "Ro Vantel", "email": "ro@buyer.example", "title": "CFO"}, {"role": "provider", "name": rep, "email": "rep@seller.example", "title": "Sales"}],
             "lines": [{"sku": "HO-CORE", "quantity": "3"}, {"sku": "HO-HELP", "quantity": "1"}]}
    return cat, rules, quote


def priced(o, cat, rules, quote, *more, out="{run}/quote", **kw):
    return node(CPQ + "price.ts", "--catalogue", cat, "--rules", rules, "--quote", quote, *more, "--out", out, **kw)


def quote_lint(o):
    """A claims list of the company's own replaces the pack's: its phrase is warned about, the pack's no longer is."""
    skill, why = "cpq", "areas/cpq-quoting.md"
    mine = ["iron-clad", "never fails", "best on earth", "zero effort"][o.n % 4]
    cat, rules, quote = quote_files(o, "lint", use_case=f"A guaranteed and {mine} rollout")
    q, lint = o.write(skill, "lint_quote.json", quote), o.write(skill, "lint.json", {"claims": [mine]})
    doc = lambda *a, out, **kw: node(CPQ + "document.ts", "--quote", "{run}/quote/priced_quote.json", *a, "--out", out, **kw)
    # a guarantee on the order form is a promise, so legal sees the wording before the document is made
    o.job(skill, "lint", [priced(o, cat, rules, q, "--lint", lint, out="{run}/asked", stdout="asked.json"),
                          {"name": "legal", "argv": ["python3", STEPS, "legal", "{run}/asked/priced_quote.json", q, "{run}/agreed.json"]},
                          priced(o, cat, rules, "{run}/agreed.json", "--lint", lint, stdout="price.json"), doc("--lint", lint, out="{run}/doc", stdout="document.json"),
                          node(CPQ + "lint.ts", "--document", "{run}/doc", "--lint", lint, name="lint", stdout="lint.json"), node(CPQ + "lint.ts", "--document", "{run}/doc", name="pack lint", stdout="pack.json")])
    # the warnings only: the file also quotes the wording legal approved
    warned = lambda w, f="lint": {"kind": "json_value", "pointer": "/warnings" if f == "lint" else "/lint_warnings", "regex_value": rf"(?i){w}"}
    o.yes("ho_promise_waits_for_legal", "asked", "lint", "asked/priced_quote.json", {"kind": "json_find", "pointer": "/approvals_pending", "match": {"sku": "legal_wording"}},
          "'guaranteed' on an order form is a promise: legal approves the wording first", why, skill=skill)
    for f in ("price", "document", "lint"):
        o.yes("ho_lint_own_claim", f, "lint", f"{f}.json", warned(mine, f), f"'{mine}' is on the company's list", why, skill=skill)
        o.no("ho_lint_pack_claim_gone", f, "lint", f"{f}.json", warned("guaranteed", f), warned(mine, f), "the company's list replaces the pack's", why, skill=skill)
    o.yes("ho_lint_pack_claim", "pack", "lint", "pack.json", warned("guaranteed"), "the default list has it", why, skill=skill)
    o.no("ho_lint_own_claim_unknown", "pack", "lint", "pack.json", warned(mine), warned("guaranteed"), "the default list does not", why, skill=skill)
    o.job(skill, "lint-bad", [priced(o, cat, rules, q, "--lint", o.write(skill, "lint_bad.json", {"clams": [mine]}))])
    o.yes("ho_option_refused", "lint-key", "lint-bad", "", refusal("clams"), "an unknown key in the lint file", why, cls="robust", skill=skill)


def own_template(o):
    """A template copied from the order form, kept safe from a second 'new', and used for the document and its lint."""
    skill, why = "cpq", "areas/cpq-quoting.md"
    cat, rules, quote = quote_files(o, "template")
    q, slug, title = o.write(skill, "template_quote.json", quote), f"ho_{o.n % 97}_order_form", f"{['Reseller', 'Partner', 'Branch', 'Dealer'][o.n % 4]} order form"
    new = lambda *a, name, **kw: node(CPQ + "template.ts", "new", "--from", "order_form", "--slug", slug, "--name", name, "--out", "{run}/form.json", *a, name=name, **kw)
    o.job(skill, "template", [new(name="First copy"), new(name="Second copy", ok=[1], stdout="refused.json"), {"name": "keep", "argv": ["python3", STEPS, "copy", "{run}/form.json", "{run}/first.json"]},
                              new("--force", name=title, stdout="made.json"), priced(o, cat, rules, q, out="{run}/plain"),
                              node(CPQ + "document.ts", "--quote", "{run}/plain/priced_quote.json", "--template", "{run}/form.json", "--out", "{run}/early", name="not approved yet", ok=[1], stdout="early.json"),
                              {"name": "house", "argv": ["python3", STEPS, "house", "{run}/made.json", slug, rules, "{run}/rules.csv"]}, priced(o, cat, "{run}/rules.csv", q),
                              node(CPQ + "document.ts", "--quote", "{run}/quote/priced_quote.json", "--template", "{run}/form.json", "--out", "{run}/doc"),
                              node(CPQ + "lint.ts", "--document", "{run}/doc/document.md", "--template", slug, name="lint", stdout="lint.json")])
    o.yes("ho_not_overwritten", "template", "template", "first.json", text("First copy"), "a second 'new' without --force leaves the file alone", why, cls="robust", skill=skill)
    o.yes("ho_not_overwritten_said", "template", "template", "refused.json", text("(?i)--force|exists"), "and says why", why, cls="robust", skill=skill)
    o.yes("ho_overwritten_with_force", "template", "template", "form.json", text(title), "with --force it is replaced", why, cls="robust", skill=skill)
    o.yes("ho_own_template_waits", "template", "template", "early.json", {"kind": "json_find", "pointer": "/approvals_pending", "match": {"sku": "legal_wording"}},
          "a template nobody put on the approved list waits for legal", why, skill=skill)
    o.yes("ho_own_template_used", "manifest", "template", "doc/document.json", val("/template", regex_value=slug), "the document says which template it was made with", why, skill=skill)
    o.yes("ho_own_template_used", "lint", "template", "lint.json", val("/template", equals=slug), "lint is told the template for a bare Markdown file", why, skill=skill)


def catalogue_again(o):
    skill, why = "cpq", "areas/cpq-quoting.md"
    cat, rules, _ = quote_files(o, "again")
    price = 400 + o.n % 100
    change = lambda p: {"changes": [{"action": "update_product", "sku": "HO-HELP", "set": {"list_price": str(p)}}]}
    first, second = o.write(skill, "again_1.json", change(price)), o.write(skill, "again_2.json", change(price + 111))
    edit = lambda ch, *a, **kw: node(CPQ + "catalogue_edit.ts", "--catalogue", cat, "--rules", rules, "--changes", ch, "--as-of", "{as_of}", "--out", "{run}/catalogue", *a, **kw)
    copy = lambda n: {"name": f"keep {n}", "argv": ["python3", STEPS, "copy", "{run}/catalogue/products.csv", f"{{run}}/{n}.csv"]}
    o.job(skill, "catalogue-again", [edit(first), edit(second, name="again", ok=[1], stdout="refused.json"), copy("kept"), edit(second, "--force", name="forced"), copy("forced")])
    at = {"kind": "csv_row", "match": {"sku": "HO-HELP"}, "field": "list_price"}
    o.num("ho_catalogue_kept", "kept", "catalogue-again", "kept.csv", at, price, "the first edit stands: the second was refused", why, skill=skill)
    o.yes("ho_not_overwritten_said", "catalogue", "catalogue-again", "refused.json", text("(?i)--force|exists"), "and says why", why, cls="robust", skill=skill)
    o.num("ho_catalogue_forced", "forced", "catalogue-again", "forced.csv", at, price + 111, "with --force the second edit is written", why, skill=skill)


def consent(o):
    skill, why = "cpq", "areas/closed-won-handoff.md"
    cat, rules, quote = quote_files(o, "consent")
    words = f"I have read order HO-7 and sign it for {o.names[4]} by typing my name."
    sign = lambda role, name, mail, when, *a: node(CPQ + "sign.ts", "--document", "{run}/doc", "--role", role, "--name", name, "--email", mail, *a, "--now", when, "--out", "{run}/signed", name=role)
    path = o.write(skill, "consent.txt", words + "\n")
    o.job(skill, "consent", [priced(o, cat, rules, o.write(skill, "consent_quote.json", quote)), node(CPQ + "document.ts", "--quote", "{run}/quote/priced_quote.json", "--out", "{run}/doc"),
                             sign("client", "Ro Vantel", "ro@buyer.example", "2026-12-01T10:00:00Z", "--consent-text", path), sign("provider", o.people[0], "rep@seller.example", "2026-12-01T12:00:00Z", "--consent-text", path),
                             node(CPQ + "verify.ts", "--signed", "{run}/signed", stdout="verify.json")])
    o.yes("ho_consent_recorded", "words", "consent", "signed/audit.json", text("I have read order HO-7 and sign it for"), "the words the signer agreed to are in the record", why, skill=skill)
    o.yes("ho_consent_verifies", "ok", "consent", "verify.json", val("/ok", equals=True), "the record still verifies", why, skill=skill)


# ------------------------------------------------------------------ dashboards

DASH = "dashboards/scripts/"


def linear(h):
    return [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))]


def contrast(a, b):
    x, y = sorted((sum(w * c for w, c in zip((0.2126, 0.7152, 0.0722), linear(h))) for h in (a, b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


def oklab(h):
    r, g, b = linear(h)
    lms = [v ** (1 / 3) for v in (0.4122214708 * r + 0.5363325363 * g + 0.0514459036 * b, 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b, 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b)]
    return [sum(m * v for m, v in zip(row, lms)) for row in ((0.2104542553, 0.7936177850, -0.0040720468), (1.9779984951, -2.4285922050, 0.4505937099), (0.0259040371, 0.7827717662, -0.8086757660))]


def lightness(h):
    return oklab(h)[0]


def chroma(h):
    return (oklab(h)[1] ** 2 + oklab(h)[2] ** 2) ** 0.5


def apart(a, b):
    return 100 * sum((x - y) ** 2 for x, y in zip(oklab(a), oklab(b))) ** 0.5


GOOD = ("#236bcf", "#a42c71", "#a68000")  # the documented light default's first three, which pass every pair
DEEP = ("#5a98f3", "#cd6199", "#ad8600")


def palettes(o):
    """Palettes wrong in one way each, by a wide margin on the published formulas."""
    skill, why = "dashboards", "connective/reporting.md"
    k = o.n % 2
    pale, grey, twin = ["#f2e58a", "#bfe8f7"][k], ["#7d8085", "#857f7a"][k], ["#2a70d1", "#1f68cc"][k]
    assert lightness(pale) > 0.85 and chroma(grey) < 0.03 and apart(GOOD[0], twin) < 5 and all(0.44 < lightness(c) < 0.77 and chroma(c) > 0.11 and contrast(c, "#fdfdfd") > 3.05 for c in GOOD)
    ramps = {"sea": ["#e9f1fc", GOOD[0], "#0b2347"], "plum": ["#fbe9f3", GOOD[1], "#3a0a26"], "ochre": ["#fbf3d9", GOOD[2], "#3a2c00"]}
    flat = ["#1b4f99", "#1c509a", "#1d519b"]
    ramp = ["#123a73", "#236bcf", "#7fabee"]
    assert min(lightness(b) - lightness(a) for a, b in zip(ramp, ramp[1:])) > 0.09 and lightness(flat[2]) - lightness(flat[0]) < 0.03 and contrast(ramp[2], "#ffffff") > 2.1
    cases = [("good", [",".join(GOOD), "--pairs", "all"], True, None, "every pair well apart, dark enough, coloured enough"),
             ("pale", [f"{GOOD[0]},{pale}"], False, None, "a colour far too light for a white page"),
             ("grey", [f"{GOOD[0]},{grey}"], False, None, "a grey has no hue to tell it by"),
             ("twins", [f"{GOOD[0]},{twin},{GOOD[2]}"], False, None, "neighbours almost the same blue"),
             ("twins-apart", [f"{GOOD[0]},{GOOD[1]},{twin}", "--pairs", "all"], False, None, "the two blues are not neighbours, but every pair was asked for"),
             ("night", [",".join(DEEP), "--mode", "dark", "--surface", "#1a1d23"], True, None, "the dark palette on its own surface"),
             ("steps", [",".join(ramp), "--ordinal", "--surface", "#ffffff"], True, None, "one hue, three clear steps"),
             ("flat", [",".join(flat), "--ordinal"], False, None, "three steps no one can tell apart"),
             ("defaults", ["--defaults"], True, None, "the pack's own palettes")]
    steps = [py(DASH + "palette_check.py", *a, "--json", name=tag, ok=[0, 1], stdout=f"{tag}.json") for tag, a, *_ in cases]
    steps.append(py(DASH + "palette_check.py", "--snap", o.write(skill, "ramps.json", ramps), "--order", "sea,plum,ochre", "--json", name="snap", ok=[0, 1], stdout="snap.json"))
    o.job(skill, "palettes", steps)
    for tag, _, good, _, note in cases:
        o.yes("ho_palette_passes" if good else "ho_palette_fails", tag, "palettes", f"{tag}.json", val("/ok", equals=good), note, why, skill=skill)
    o.yes("ho_palette_passes", "snap", "palettes", "snap.json", val("/report/ok", equals=True), "each ramp has one step that passes between one far too light and one far too dark", why, skill=skill)
    for i, c in enumerate(GOOD):
        o.yes("ho_palette_snap", f"slot-{i + 1}", "palettes", "snap.json", val(f"/palette/{i}", equals=c), "the only step of its ramp inside the lightness band, in the order asked for", why, skill=skill)
    o.job(skill, "palette-fails", [py(DASH + "palette_check.py", f"{GOOD[0]},{grey}", "--json")])
    o.yes("ho_option_refused", "palette", "palette-fails", "", {"kind": "exit_code", "code": "nonzero"}, "a palette that fails ends the run with an error code", why, cls="robust", skill=skill)


def board(o, what, n=6):
    """A one-chart dashboard spec over a small table."""
    r, skill = o.rng(what), "dashboards"
    o.write(skill, f"{what}/data/won.csv", [{"month": f"2026-{m:02d}", "won": round(o.unit * r.uniform(3, 9)), "lost": round(o.unit * r.uniform(2, 5))} for m in range(1, n + 1)])
    return o.write(skill, f"{what}/spec.json", {"title": f"Won deals at {o.c['name']}", "as_of": o.c["as_of"], "source": "CRM export", "takeaways": ["Won and lost value by month."],
                                              "widgets": [{"id": "won", "type": "line", "title": "Won value by month", "subtitle": f"Closed won, {o.cur}", "so_what": "Look at the weakest month.", "data": "data/won.csv", "x": "month", "y": "won", "format": "0,0"}]})


def themes(o):
    skill, why = "dashboards", "connective/reporting.md"
    spec, font = board(o, "themed"), ["Georgia", "Verdana", "Tahoma", "Optima"][o.n % 4]
    good = o.write(skill, "theme.json", {"name": f"{o.c['name']} brand", "font": f"{font}, sans-serif", "light": {"categorical": list(GOOD)}, "dark": {"categorical": list(DEEP)}})
    bad = o.write(skill, "theme_bad.json", {"light": {"categorical": [GOOD[0], "#2a70d1", GOOD[2]]}})
    o.job(skill, "theme", [py(DASH + "palette_check.py", "--theme", good, "--json", stdout="check.json"), py(DASH + "build_dashboard.py", "--spec", spec, "--theme", good, "--out", "{run}/dash", stdout="out.json"),
                           {"name": "page", "argv": ["python3", STEPS, "gather", "{run}/dash", "{run}/page.txt"]}, py(DASH + "build_dashboard.py", "--spec", spec, "--out", "{run}/plain", name="plain"),
                           {"name": "plain page", "argv": ["python3", STEPS, "gather", "{run}/plain", "{run}/plain.txt"]}])
    o.yes("ho_theme_passes", "check", "theme", "check.json", val("/ok", equals=True), "the pack's documented first three colours under a brand name", why, skill=skill)
    o.yes("ho_theme_used", "font", "theme", "page.txt", text(font), "the page is set in the brand's font", why, skill=skill)
    o.no("ho_theme_not_used", "font", "theme", "plain.txt", text(font), text("<html"), "no theme given: the pack's own font", why, skill=skill)
    o.job(skill, "theme-bad", [py(DASH + "build_dashboard.py", "--spec", spec, "--theme", bad, "--out", "{run}/dash")])
    o.yes("ho_theme_refused", "twins", "theme-bad", "", refusal("(?i)236bcf[\\s\\S]*2a70d1|2a70d1[\\s\\S]*236bcf"), "two blues side by side: refused, naming the pair", why, cls="robust", skill=skill)


def redash(o):
    """The push script's guards, in the order its documentation gives them. No key is ever set and the address is one that
    nothing can answer, so no run here can send anything."""
    skill, why = "dashboards", "connective/systems.md"
    spec = board(o, "redash")
    push, at = "{run}/redash_export/push_to_redash.py", ["--export", "{run}/redash_export", "--data-source-id", str(1 + o.n % 9)]
    off = lambda tag, *a: {"name": tag, "argv": ["python3", STEPS, "offline", f"{{run}}/{tag}.json", push, *at, *a]}
    o.job(skill, "redash", [py(DASH + "build_dashboard.py", "--spec", spec, "--redash", "--out", "{run}"), off("dry"), off("placeholders", "--execute"), off("http", "--execute", "--allow-placeholders"),
                            off("key", "--execute", "--allow-placeholders", "--allow-http")])
    said = lambda regex: val("/said", regex_value=regex)
    o.yes("ho_redash_dry_run", "calls", "redash", "dry.json", said("/api/queries[\\s\\S]*/api/dashboards"), "a dry run lists the calls, queries before the dashboard", why, skill=skill)
    o.yes("ho_redash_dry_run", "source", "redash", "dry.json", said(rf'data_source_id\\*": {1 + o.n % 9}\b'), "on the data source named", why, skill=skill)
    for tag, words, note in (("placeholders", "(?i)placeholder", "the queries still hold the export's placeholder SQL"), ("http", "(?i)plain http|https", "the key would travel unencrypted"), ("key", "REDASH_API_KEY", "no key: it stops before any call")):
        o.yes("ho_redash_guard", tag, "redash", f"{tag}.json", {"kind": "all_of", "of": [said(words), val("/exit_code", equals=1)]}, note, why, cls="robust", skill=skill)
        o.no("ho_redash_no_calls", tag, "redash", f"{tag}.json", said('"dashboard_url"|"created"'), val("/exit_code"), "nothing was made", why, skill=skill)


def rebuilt(o):
    """SQL written into an export by hand survives a rebuild unless --force is given."""
    skill, why = "dashboards", "connective/systems.md"
    spec, sql = board(o, "rebuilt"), f"SELECT month, won FROM ledger_{o.n % 1000}"
    build_it = lambda *a, **kw: py(DASH + "build_dashboard.py", "--spec", spec, "--redash", *a, "--out", "{run}/dash", **kw)
    gather = lambda n: {"name": f"queries {n}", "argv": ["python3", STEPS, "gather", "{run}/dash/redash_export/queries", f"{{run}}/{n}.txt"]}
    o.job(skill, "rebuilt", [build_it(), {"name": "edit", "argv": ["python3", STEPS, "sql", "{run}/dash/redash_export/queries/*.json", sql]}, build_it(name="again", ok=[0, 1], stdout="again.json"), gather("after"),
                             build_it("--force", name="forced"), gather("forced")])
    o.yes("ho_hand_edit_kept", "kept", "rebuilt", "after.txt", text(f"ledger_{o.n % 1000}"), "the team's SQL is still there", why, cls="robust", skill=skill)
    o.yes("ho_hand_edit_said", "said", "rebuilt", "again.json", text("--force"), "the rebuild stops and names the way on", why, cls="robust", skill=skill)
    o.no("ho_hand_edit_replaced", "forced", "rebuilt", "forced.txt", text(f"ledger_{o.n % 1000}"), text("(?i)placeholder"), "with --force the export starts afresh", why, skill=skill)


# ------------------------------------------------------------------ the complete audit, end to end, and its wiki tools

AUDIT = "complete-audit/scripts/"


def audit_run(o):
    """Two skills have their files, the rest do not; one renewal's notice date has passed and one invoice was never chased."""
    import common as cm
    skill, why = "complete-audit", "failure-modes/renewal-notice-windows-missed.md"
    iso = lambda d: cm.iso(o.asof + d)
    con = [{"account": o.names[i], "contract_id": f"HW{i + 1}", "start": iso(a - 365), "end_date": iso(a - 1), "renewal_date": iso(a), "term_months": 12, "auto_renew": "yes", "notice_days": n, "notice_basis": "calendar",
            "annual_value": round(o.unit), "currency": o.cur, "status": "Active"} for i, (a, n) in enumerate(((40, 60), (200, 30)))]
    inv = [{"invoice_id": f"HY{i + 1}", "account": o.names[i], "invoice_date": iso(-late - 30), "due_date": iso(-late), "amount": round(o.unit), "currency": o.cur, "type": "invoice", "charge_type": "subscription", "status": "Open"}
           for i, late in enumerate((70, 5))]
    folder = o.write(skill, "exports/revops-renewals/contracts.csv", con).rsplit("/", 2)[0]
    o.write(skill, "exports/revops-billing-collections/invoices.csv", inv)
    who = o.write(skill, "profile.json", {"company": o.c["name"], "segments": {"motion": ["field-sales"], "offering": ["software-platform"], "size": ["mid-market"]}})
    args = ["--profile", who, "--skills-root", "{skills}", "--data", folder]
    o.job(skill, "end-to-end", [py(AUDIT + "run_audit.py", *args, "--plan", "--out", "{run}/plan"),
                                py(AUDIT + "run_audit.py", *args, "--run-skills", "--skill-timeout", "120", "--as-of", "{as_of}", "--out", "{run}/audit", name="report"),
                                {"name": "what is there", "argv": ["python3", STEPS, "tree", "{run}/audit", "{run}/tree.txt"]}])
    row = lambda s, w: text(rf"^\|\s*{s}\s*\|\s*{w}\b", section="(?i)skills to run")
    for s in ("revops-renewals", "revops-billing-collections"):
        o.yes("ho_plan_runs_skill", s, "end-to-end", "plan/plan.md", row(s, "run"), "its required file is in its own folder", "stages/revops-operating-system.md", skill=skill)
        o.yes("ho_audit_ran_skill", s, "end-to-end", "tree.txt", text(rf"^skill-runs/{s}/.+"), "it was run, into the audit's own folder", "stages/revops-operating-system.md", skill=skill)
    for s in ("revops-territories", "revops-win-loss", "revops-deal-desk"):
        o.yes("ho_plan_skips_skill", s, "end-to-end", "plan/plan.md", row(s, "skip"), "its required file is missing", "stages/revops-operating-system.md", skill=skill)
        o.no("ho_audit_not_run", s, "end-to-end", "tree.txt", text(rf"^skill-runs/{s}/.+"), text("^report.md$"), "nothing to run it on", "stages/revops-operating-system.md", skill=skill)
    o.yes("ho_audit_uses_evidence", "notice", "end-to-end", "audit/report.md", text("HW1|renewal_calendar|renewals_summary"), "the missed notice date is in the report, with the skill's file", why, skill=skill)


def page(kind, title, body, **head):
    rows = {"type": kind, "title": f'"{title}"', "description": f'"{title}, for the test wiki."', "status": "stable", "generated": '{ by: "agent/bench", at: "2026-12-01T00:00:00Z" }', **head}
    lines = ["---"]
    for k, v in rows.items():
        k = k.replace("_", "-") if k.startswith("x_") else k
        lines += [f"{k}:", *(f"  - {i}" for i in v)] if isinstance(v, list) else [f"{k}: {v}"]
    return "\n".join([*lines, "---", "", f"# {title}", "", body, ""])


def sections(*pairs):
    return "\n\n".join(f"## {h}\n\n{b}" for h, b in pairs)


def own_wiki(o):
    """A small wiki of the company's own: five questions, one only for usage pricing. The kit is built from it and the plan asks
    those questions and no others. A second copy has three things wrong."""
    skill, why = "complete-audit", "overview.md"
    word = ["crate", "permit", "voucher", "badge"][o.n % 4]
    ask = [f"Who counts the {word}s before an invoice goes out?", f"How old is the oldest open {word} dispute?", f"Where is the {word} price kept?", f"How is {word} usage metered?", f"Who may cancel a {word}?"]
    src = ["{ id: operator, resource: \"operator interview, anonymised\", x-revops-evidence: operator }"]
    fm = "../failure-modes/uncounted.md"

    def files(broken):
        q = [f"- **BIL-Q{i + 1:02d}** {t}\n" + ("  - Ask if: [Usage-based](../segments/usage-based.md)\n" if i == 3 else "") + f"  - Listen for: [Uncounted]({fm})\n  - Follow-up: ask to see the last one." for i, t in enumerate(ask)]
        area = [(h, f"About {word}s.[^operator]") for h in ("Summary", "Scope", "Operator view", "What good looks like by segment", "Practices", "Metrics")] + [("Failure modes", f"- [Uncounted]({fm})"), ("Auditor questions", "\n".join(q)),
                ("Maturity rubric", "\n".join(f"- **{i} {n}:** {t}" for i, (n, t) in enumerate((("None", "Nobody counts."), ("Informal", "Someone counts."), ("Written", "There is a list."), ("Enforced", "Billing checks it."), ("Managed", "The count is reviewed monthly."))))),
                ("Handoffs", f"- **BIL-H01** to finance: the {word} count."), ("Evidence gaps", "None known.")]
        foot = "\n\n[^operator]: Operator interview, anonymised."
        fix = [(h, f"The {word}s are not counted.[^operator]") for h in ("What happens", "Signal", "How to check")] + [("Fix", f"- Count them weekly.[^operator]\n- Owner: billing.[^operator]")] + [(h, "They are counted.[^operator]") for h in ("How to verify the fix", "What good looks like", "Varies by segment")]
        seg = lambda t: page("Segment", t, sections(*((h, f"{t} companies.[^operator]") for h in ("Definition", "How practice differs", "What good looks like"))) + foot, sources=src, tags="[segment, model]")
        out = {"stages/contract-to-cash.md": page("Stage", "Contract to cash", sections(*((h, "See [billing](../areas/billing-collections.md).") for h in ("Summary", "Areas and topics in this stage", "What good looks like", "Key metrics", "Top failure modes", "Handoffs in and out", "Go deeper"))),
                                                  **{"x-revops-order": "3"}),
               "areas/billing-collections.md": page("Funnel Area", "Billing", sections(*area) + foot, sources=src, **{"x-revops-relations": ["{ rel: part_of, to: /stages/contract-to-cash.md }"]}),
               "failure-modes/uncounted.md": page("Failure Mode", f"Uncounted {word}s", sections(*fix) + foot, sources=src, **{"x-revops-severity": "high", "x-revops-effort": "S", "x-revops-relations": ["{ rel: occurs_in, to: /areas/billing-collections.md }"]}),
               "segments/usage-based.md": seg("Usage-based"), "segments/seat-based.md": seg("Seat-based")}
        if broken:
            out["failure-modes/uncounted.md"] = out["failure-modes/uncounted.md"].replace("x-revops-severity: high", "x-revops-severity: dreadful")
            out["segments/seat-based.md"] = out["segments/seat-based.md"].replace("## How practice differs", "## How it differs")
            out["stages/contract-to-cash.md"] = out["stages/contract-to-cash.md"].replace("(../areas/billing-collections.md)", "(../areas/billing.md)", 1)
        return out

    roots = {}
    for name in ("wiki", "wiki_broken"):
        for f, body in files(name == "wiki_broken").items():
            roots[name] = o.write(skill, f"{name}/{f}", body).rsplit("/", 2)[0]
    usage = o.n % 2 == 0
    who = o.write(skill, "wiki_profile.json", {"company": o.c["name"], "segments": {"model": ["usage-based" if usage else "seat-based"]}})
    copies = [{"name": f"copy {n}", "argv": ["python3", STEPS, "copytree", roots[n], f"{{run}}/{n}"]} for n in ("wiki", "wiki_broken")]
    graph = lambda n, job, *a, **kw: py(AUDIT + "wiki_graph.py", job, "--root", f"{{run}}/{n}", *a, **kw)
    o.job(skill, "own-wiki", [*copies, graph("wiki", "check", name="check first", ok=[1], stdout="unbuilt.txt"), graph("wiki", "build", name="build"), graph("wiki", "check", name="check", stdout="built.txt"),
                              graph("wiki", "lint", "--json", name="lint", ok=[0, 1], stdout="lint.json"), graph("wiki_broken", "lint", "--json", name="lint broken", ok=[1], stdout="broken.json"),
                              graph("wiki", "lint", "--verbose", name="lint in words", ok=[0, 1], stdout="lint.txt"),
                              py(AUDIT + "build_audit_kit.py", "--root", "{run}/wiki", "--out-dir", "{run}/kit", name="kit"), py(AUDIT + "build_audit_kit.py", "--root", "{run}/wiki", "--out-dir", "{run}/kit", "--check", name="kit is fresh", stdout="fresh.txt"),
                              py(AUDIT + "run_audit.py", "--profile", who, "--kit", "{run}/kit/audit-kit.json", "--wiki", "{run}/wiki", "--plan", "--out", "{run}/plan", name="plan", stdout="plan.json")])
    o.job(skill, "stale-kit", [py(AUDIT + "build_audit_kit.py", "--root", roots["wiki"], "--out-dir", "{run}/kit", name="kit"), {"name": "edit", "argv": ["python3", STEPS, "put", "{run}/kit/question-bank.md", "An old question bank."]},
                               py(AUDIT + "build_audit_kit.py", "--root", roots["wiki"], "--out-dir", "{run}/kit", "--check", name="check")])
    o.yes("ho_wiki_index", "before", "own-wiki", "unbuilt.txt", text("(?i)out of date"), "no index yet", why, cls="robust", skill=skill)
    o.yes("ho_wiki_index", "after", "own-wiki", "built.txt", text("(?i)up to date"), "index and graph were just built", why, cls="robust", skill=skill)
    o.yes("ho_wiki_backlog_listed", "verbose", "own-wiki", "lint.txt", text("seat-based"), "every backlog page is named: these rest on the operator's word alone", why, skill=skill)
    o.yes("ho_wiki_clean", "clean", "own-wiki", "lint.json", {"kind": "all_of", "of": [val("/errors"), val("/errors", regex_value=r"^\[\]$")]}, "every page follows the schema", why, skill=skill)
    for tag, where, note in (("severity", "failure-modes/uncounted", "'dreadful' is not a severity"), ("headings", "segments/seat-based", "a heading the page type does not have"), ("link", r"contract-to-cash[^\]]*billing\.md", "a link to a page that is not there")):
        o.yes("ho_wiki_error_found", tag, "own-wiki", "broken.json", val("/errors", regex_value=where), note, why, skill=skill)
    o.no("ho_wiki_error_not_found", "usage", "own-wiki", "broken.json", val("/errors", regex_value="segments/usage-based"), val("/errors"), "nothing is wrong with this page", why, skill=skill)
    for i, t in enumerate(ask):
        o.yes("ho_kit_question", f"q{i + 1}", "own-wiki", "kit/audit-kit.json", text(t.replace("?", r"\?")), "every question of the wiki is in the kit", why, skill=skill)
    o.num("ho_kit_plan_count", "asked", "own-wiki", "plan.json", val("/ask"), 5 if usage else 4, "five questions, one for usage pricing only", why, skill=skill)
    o.num("ho_kit_plan_count", "skipped", "own-wiki", "plan.json", val("/skip"), 0 if usage else 1, "the usage question does not fit a seat-priced company" if not usage else "all five apply", why, skill=skill)
    o.yes("ho_kit_stale", "stale", "stale-kit", "", refusal("(?i)out of date|stale"), "the question bank was changed by hand: the check fails and says so", why, cls="robust", skill=skill)
    o.yes("ho_kit_fresh", "fresh", "own-wiki", "fresh.txt", text("(?i)up to date"), "just built", why, cls="robust", skill=skill)
