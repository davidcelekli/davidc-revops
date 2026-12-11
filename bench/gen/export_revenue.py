"""Exports for revops-deal-desk, revops-renewals and the revenue page of revops-dashboards (lane B1).

deal-desk: deals.csv (one row per priced line of every deal with terms), price_book.csv, invoices.csv,
amendments.csv, policy.json (approval tiers + columns + stage_values).
renewals: contracts.csv, arr_movements.csv, health_signals.csv, contacts.csv, config.json.
dashboards: data/revenue_*.csv (canonical headers: the skill takes canonical inputs only), revenue.json spec,
and the --from-skill runs over the other skills' output folders (chained by the harness).
"""

import csv
import io
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import export_common as ec  # noqa: E402
import export_pipeline as ep  # noqa: E402

DD_SCRIPT = "skills/revops-deal-desk/scripts/deal_check.py"
RN_SCRIPT = "skills/revops-renewals/scripts/renewals.py"
DB_SCRIPT = "skills/revops-dashboards/scripts/build_dashboard.py"
DB_TEMPLATE = "skills/revops-dashboards/templates/revenue_overview.json"

DEAL_FIELDS = {"deal_id": "deal_id", "account": "account", "rep": "rep", "segment": "segment", "status": "status",
               "close_date": "close_date", "product": "product", "quantity": "quantity", "list_price": "list_price",
               "net_price": "net_price", "discount_pct": "discount_pct", "term_months": "term_months",
               "payment_terms": "payment_terms", "contract_start": "contract_start", "billing_start": "billing_start",
               "uplift_pct": "uplift_pct", "nonstandard_terms": "nonstandard_terms", "approver_role": "approver_role",
               "discount_reason": "discount_reason", "requested_at": "requested_at", "approved_at": "approved_at",
               "discount_expiry": "discount_expiry", "charge_type": "charge_type"}
BOOK_FIELDS = {"product": "product", "unit": "unit", "list_price": "list_price", "charge_type": "charge_type"}
INV_FIELDS = {"invoice_id": "invoice_id", "deal_id": "deal_id", "invoice_date": "invoice_date",
              "period_start": "period_start", "period_end": "period_end", "amount": "amount", "status": "status",
              "type": "invoice_type", "charge_type": "charge_type"}
AMD_FIELDS = {"deal_id": "deal_id", "effective_date": "effective_date", "annual_change": "annual_change",
              "source_deal_id": "source_deal_id"}

CON_FIELDS = {"account": "account", "contract_id": "contract_id", "start": "start_date", "end_date": "end_date",
              "renewal_date": "renewal_date", "term_months": "term_months", "auto_renew": "auto_renew",
              "notice_days": "notice_days", "notice_basis": "notice_basis", "annual_value": "annual_value",
              "uplift_cap_pct": "uplift_cap_pct", "renewal_quote": "renewal_price", "currency": "currency",
              "owner": "owner", "status": "status", "documents": "documents", "notes": "notes"}
MOV_FIELDS = {"account": "account", "month": "month", "starting": "starting", "new": "new", "expansion": "expansion",
              "contraction": "contraction", "churn": "churn"}
SIG_FIELDS = {"account": "account", "date": "date", "logins_30d": "logins_30d", "logins_prev_30d": "logins_prev_30d",
              "seats_used": "seats_used", "seats_purchased": "seats_purchased", "open_tickets": "open_tickets",
              "nps": "nps", "days_late": "days_late"}
RCON_FIELDS = {"account": "account", "contact": "contact", "role": "role", "last_activity": "last_activity",
               "left": "left"}
CONTRACT_STATUS = {"active": "Active", "renewed": "Renewed", "churned": "Cancelled", "pending": "Pending",
                   "cancelled": "Cancelled"}
PERSONA_TEXT = {"economic_buyer": "Economic Buyer", "champion": "Champion", "decision_maker": "Decision Maker",
                "user": "End user", "technical": "Technical evaluator", "procurement": "Procurement",
                "legal": "Legal", "finance": "Finance", "other": "Other"}
NEUTRAL_TITLES = {"end": "ARR", "net_new": "Net-new ARR", "nrr_pct": "Net revenue retention",
                  "amount": "Bookings, quarter to date", "logo_churn_pct": "Logo churn", "arr-bridge": "ARR bridge by quarter",
                  "bookings-pace": "Bookings pacing this quarter", "retention": "Net and gross revenue retention",
                  "logo-churn": "Customers lost per quarter", "coverage": "Open pipeline against quota",
                  "at-risk": "Recent churn and contraction"}
FROM_SKILL = ("pipeline-forecast", "deal-desk", "territories", "icp-scoring", "data-audit", "call-notes")
FROM_SKILL_RUN = {"call-notes": "notes"}


# ---------- deal desk ----------

def export_deal_desk(world, root):
    sx = ec.SkillExport(world, "deal-desk", root)
    ix, kinds = sx.ix, sx.kinds
    rows = []
    for o in ep.visible_opps(ix, world):
        t = o.get("deal_terms")
        if not t:
            continue
        ap = ix.approval.get(t["approval_id"]) if t["approval_id"] else None
        for li in t["line_items"]:
            prod = ix.product.get(li["sku"], {})
            lp, cur = ep._amount(ix, kinds, li["list_price"], o["currency"])
            np_, _ = ep._amount(ix, kinds, li["net_price"], o["currency"])
            rows.append({"deal_id": o["id"], "account": ec.account_label(ix, o["account_id"]),
                         "rep": ec.owner_label(ix, o["owner_id"]), "segment": o["segment"],
                         "status": ec.stage_label(world, o["stage"]), "close_date": o["close_date"],
                         "product": prod.get("name", li["sku"]), "quantity": li["quantity"], "list_price": lp,
                         "net_price": np_, "_currency": cur, "discount_pct": li["discount_pct"],
                         "term_months": t["term_months"], "payment_terms": t["payment_terms"],
                         "contract_start": t["contract_start"], "billing_start": t["billing_start"],
                         "uplift_pct": t["uplift_pct"], "nonstandard_terms": t["nonstandard_terms"],
                         "approver_role": (ap or {}).get("approver_role"), "discount_reason": t["discount_reason"],
                         "requested_at": (ap or {}).get("requested_at"), "approved_at": (ap or {}).get("approved_at"),
                         "discount_expiry": t["discount_expiry"], "charge_type": li["charge_type"]})
    sx.write(ec.Table("deals.csv", list(DEAL_FIELDS), rows, fields=DEAL_FIELDS,
                      dates=["close_date", "contract_start", "billing_start", "requested_at", "approved_at",
                             "discount_expiry"], money=["list_price", "net_price"], pct=["uplift_pct"],
                      fraction_pct=["discount_pct"], text=["account", "rep", "discount_reason"],
                      trace={"column": "deal_id", "collection": "opportunities", "dup_ok": False,
                             "derived": "one row per deal_terms.line_items entry"},
                      instruction_col="discount_reason"))
    book = []
    for p in sorted(world["products"], key=lambda p: p["sku"]):
        lp, cur = ep._amount(ix, kinds, p["list_price"], p["currency"])
        book.append({"product": p["name"], "unit": p["unit"], "list_price": lp, "_currency": cur,
                     "charge_type": p["billing"], "_id": p["sku"]})
    sx.write(ec.Table("price_book.csv", list(BOOK_FIELDS), book, fields=BOOK_FIELDS, money=["list_price"],
                      trace={"column": "product", "collection": "products", "dup_ok": False,
                             "derived": "product = product name"}))
    opp_of_contract = {k["id"]: k["opportunity_id"] for k in world["contracts"]}
    invs = []
    for v in sorted(world["invoices"], key=lambda v: (v["invoice_date"], v["id"])):
        if v["invoice_date"] > ix.as_of:
            continue
        amt, cur = ep._amount(ix, kinds, v["amount"], v["currency"])
        invs.append({"invoice_id": v["id"], "deal_id": v["opportunity_id"] or opp_of_contract.get(v["contract_id"]),
                     "invoice_date": v["invoice_date"], "period_start": v["period_start"], "period_end": v["period_end"],
                     "amount": amt, "_currency": cur, "status": v["status"],
                     "type": "credit note" if v["type"] == "credit_note" else "invoice", "charge_type": v["charge_type"]})
    sx.write(ec.Table("invoices.csv", list(INV_FIELDS), invs, fields=INV_FIELDS,
                      dates=["invoice_date", "period_start", "period_end"], money=["amount"],
                      trace={"column": "invoice_id", "collection": "invoices"}))
    amds, no_deal = [], 0
    exported = {r["deal_id"] for r in rows}
    for m in sorted(world["amendments"], key=lambda m: (m["effective_date"], m["id"])):
        if m["effective_date"] > ix.as_of:
            continue
        k = ix.contract.get(m["contract_id"], {})
        deal = m["opportunity_id"] or k.get("opportunity_id")
        if not deal:   # a contract from before the CRM history: no deal in deals.csv to amend
            no_deal += 1
            continue
        amt, cur = ep._amount(ix, kinds, m["annual_change"], k.get("currency", ix.home))
        # the deal that sold the change (an expansion billed on the parent), when it is in deals.csv
        src = (m.get("field_changes") or {}).get("expansion_opportunity_id")
        amds.append({"deal_id": deal, "effective_date": m["effective_date"],
                     "annual_change": amt, "_currency": cur, "_id": m["id"],
                     "source_deal_id": src if src in exported and src != deal else None})
    files = {"deals": "deals.csv", "price-book": "price_book.csv", "invoices": "invoices.csv"}
    sx.write(ec.Table("amendments.csv", list(AMD_FIELDS), amds, fields=AMD_FIELDS, dates=["effective_date"],
                      money=["annual_change"], trace={"column": "deal_id", "collection": "opportunities",
                                                      "dup_ok": False}))
    if no_deal:
        sx.notes.append(f"amendments.csv: {no_deal} amendment(s) left out, their contract has no originating deal")
    files["amendments"] = "amendments.csv"
    policy = dict(world["discount_policy"].get("params") or {})
    policy["tiers"] = world["discount_policy"]["tiers"]
    policy["fiscal_year_start_month"] = world["company"]["fy_start_month"]
    policy["stage_values"] = ec.stage_values(world)
    # a company selling in several currencies states its rates, as the skill asks (method.md Currencies)
    fx_home = world["company"].get("fx_to_home") or {}
    if len(fx_home) > 1:
        policy["fx_rates"] = {**{k: v for k, v in sorted(fx_home.items())}, ix.home: 1}
    # DD/MM dates in the export: set date_order as the company would, unless a plant tests auto-detection
    if sx.messy_applied.get("dmy_dates") and not tests_date_detection(world):
        policy["date_order"] = "dmy"
    if sx.columns_map:
        policy["columns"] = sx.config_columns()
    sx.write_json("policy.json", policy)
    args = []
    for flag, f in files.items():
        args += ["--" + flag, "{data}/" + f]
    args += ["--policy", "{data}/policy.json", "--as-of", ix.as_of, "--out", "{out}"]
    return sx.manifest({"main": ec.run_spec(DD_SCRIPT, args)})


# ---------- renewals ----------

def tests_date_detection(world):
    """A deal-desk plant whose handling or hint names auto-detection leaves date_order unset (auto)."""
    for p in world.get("plants", []):
        e = p.get("expected") or {}
        text = f"{e.get('handling') or ''} {e.get('output_hint') or ''}".lower()
        if p.get("skill") == "deal-desk" and re.search(r"auto[- ]?detect|date_order[^a-z]*auto", text):
            return True
    return False


def export_renewals(world, root):
    sx = ec.SkillExport(world, "renewals", root)
    ix, kinds = sx.ix, sx.kinds
    with_notes = "instruction_like_text" in kinds
    # contract documents (lane B2 writes them for doc-extract; the harness chains doc-extract's run folders,
    # named by document id, into --doc-extract): name them so renewals attaches each to its contract
    docs = {}
    for doc in sorted(world.get("documents", []), key=lambda x: x["id"]):
        if doc.get("contract_id"):
            docs.setdefault(doc["contract_id"], []).append(doc["id"])
    rows = []
    for k in sorted(world["contracts"], key=lambda k: k["id"]):
        if k["start_date"] > ix.as_of:
            continue
        rows.append({"account": ec.account_label(ix, k["account_id"]), "contract_id": k["id"],
                     "start": k["start_date"], "end_date": k["end_date"], "renewal_date": k["renewal_date"],
                     "term_months": k["term_months"], "auto_renew": "yes" if k["auto_renew"] else "no",
                     "notice_days": k["notice_days"], "notice_basis": k["notice_basis"],
                     "annual_value": k["annual_value"], "uplift_cap_pct": k["uplift_cap_pct"],
                     "renewal_quote": k["renewal_quote"], "currency": k["currency"],
                     "owner": ec.owner_label(ix, k["owner_id"]), "status": CONTRACT_STATUS.get(k["status"], k["status"]),
                     "documents": "; ".join(docs.get(k["id"], [])),
                     "notes": f"{k['billing_frequency']} billing, {k['payment_terms']}"})
    cols = [c for c in CON_FIELDS if (with_notes or c != "notes") and (docs or c != "documents")]
    sx.write(ec.Table("contracts.csv", cols, rows, fields=CON_FIELDS,
                      dates=["start", "end_date", "renewal_date"], money=["annual_value", "renewal_quote"],
                      pct=["uplift_cap_pct"], text=["account", "owner"], currency_col="currency",
                      trace={"column": "contract_id", "collection": "contracts"}, instruction_col="notes"))
    accounts = {k["account_id"] for k in world["contracts"]}
    movs = []
    for m in sorted(world["arr_movements"], key=lambda m: (m["account_id"], m["month"])):
        if m["month"] > ix.as_of[:7]:
            continue
        movs.append({"account": ec.account_label(ix, m["account_id"]), "month": m["month"],
                     **{f: ix.to_home(m[f], m["currency"]) for f in ("starting", "new", "expansion", "contraction",
                                                                     "churn")}, "_currency": ix.home,
                     "_id": m["account_id"]})
    sx.write(ec.Table("arr_movements.csv", list(MOV_FIELDS), movs, fields=MOV_FIELDS,
                      money=["starting", "new", "expansion", "contraction", "churn"],
                      trace={"column": "account", "collection": "arr_movements", "dup_ok": False,
                             "derived": "account = account name"}))
    sigs = [{"account": ec.account_label(ix, s["account_id"]), "date": s["date"], "logins_30d": s["logins_30d"],
             "logins_prev_30d": s["logins_prev_30d"], "seats_used": s["seats_used"],
             "seats_purchased": s["seats_purchased"], "open_tickets": s["open_tickets"], "nps": s["nps"],
             "days_late": s["days_late"]}
            for s in sorted(world["health_signals"], key=lambda s: (s["account_id"], s["date"])) if s["date"] <= ix.as_of]
    sx.write(ec.Table("health_signals.csv", list(SIG_FIELDS), sigs, fields=SIG_FIELDS, dates=["date"],
                      trace={"column": "account", "collection": "health_signals", "dup_ok": False,
                             "derived": "account = account name"}))
    cons = []
    for c in sorted(world["contacts"], key=lambda c: c["id"]):
        if c["account_id"] not in accounts or c["created_date"] > ix.as_of:
            continue
        left = bool(c["left_date"] and c["left_date"] <= ix.as_of)
        cons.append({"account": ec.account_label(ix, c["account_id"]), "contact": ec.contact_name(ix, c["id"]),
                     "role": PERSONA_TEXT.get(c["persona"], c["persona"]), "last_activity": c["last_activity_date"],
                     "left": "yes" if left else "no", "_id": c["id"]})
    sx.write(ec.Table("contacts.csv", list(RCON_FIELDS), cons, fields=RCON_FIELDS, dates=["last_activity"],
                      text=["contact", "role"], trace={"column": "contact", "collection": "contacts",
                                                       "dup_ok": False, "derived": "contact = full name"}))
    cfg = {}
    if sx.columns_map:
        cfg["columns"] = sx.config_columns()
    sx.write_json("config.json", cfg)
    args = ["--contracts", "{data}/contracts.csv", "--arr-movements", "{data}/arr_movements.csv",
            "--signals", "{data}/health_signals.csv", "--contacts", "{data}/contacts.csv",
            "--config", "{data}/config.json", "--as-of", ix.as_of, "--out", "{out}"]
    if docs:
        sx.notes.append("contracts.csv documents column names doc-extract document ids; --doc-extract is chained by "
                        "the harness (bench/run_skills.py: this run's doc-extract folder), not in this command")
    return sx.manifest({"main": ec.run_spec(RN_SCRIPT, args)})


# ---------- revenue page (dashboards) ----------

def _csv(path, header, rows):
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(header)
    for r in rows:
        w.writerow([ec.num_text(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else
                    ("" if v is None else v) for v in r])
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write(buf.getvalue())
    return len(rows)


def _quarter_months(world):
    fy = world["company"]["fy_start_month"]
    return lambda month: ec.fiscal_quarter(ec.d(month + "-01"), fy)


def revenue_tables(world):
    """{file name: (header, rows)} for the revenue page, all in home currency."""
    ix = ec.Index(world)
    fy = world["company"]["fy_start_month"]
    qof = _quarter_months(world)
    cap = ix.as_of[:7]
    movs = [m for m in world["arr_movements"] if m["month"] <= cap]
    by_acc_month = {}
    for m in movs:
        vals = {f: ix.to_home(m[f], m["currency"]) for f in ("starting", "new", "expansion", "contraction", "churn")}
        by_acc_month[(m["account_id"], m["month"])] = vals
    months = sorted({m["month"] for m in movs})
    quarters = []
    for mo in months:
        q = qof(mo)
        if not quarters or quarters[-1][0] != q:
            quarters.append((q, []))
        quarters[-1][1].append(mo)
    bridge, retention = [], []
    accounts = sorted({m["account_id"] for m in movs})
    for q, qmonths in quarters:
        first, last = qmonths[0], qmonths[-1]
        start = sum(by_acc_month.get((a, first), {}).get("starting", 0.0) for a in accounts)
        sums = {f: sum(v[f] for (a, mo), v in by_acc_month.items() if mo in qmonths)
                for f in ("new", "expansion", "contraction", "churn")}
        end = start + sums["new"] + sums["expansion"] - sums["contraction"] - sums["churn"]
        bridge.append([q, round(start, 2), round(sums["new"], 2), round(sums["expansion"], 2),
                       round(sums["contraction"], 2), round(sums["churn"], 2), round(end, 2),
                       round(sums["new"] + sums["expansion"] - sums["contraction"] - sums["churn"], 2)])
        starters = [a for a in accounts if by_acc_month.get((a, first), {}).get("starting", 0.0) > 0]
        s_start = sum(by_acc_month[(a, first)]["starting"] for a in starters)
        s_exp = sum(by_acc_month.get((a, mo), {}).get("expansion", 0.0) for a in starters for mo in qmonths)
        s_con = sum(by_acc_month.get((a, mo), {}).get("contraction", 0.0) for a in starters for mo in qmonths)
        s_churn = sum(by_acc_month.get((a, mo), {}).get("churn", 0.0) for a in starters for mo in qmonths)
        churned = 0
        for a in starters:
            v = by_acc_month.get((a, last))
            if v is not None and v["starting"] + v["new"] + v["expansion"] - v["contraction"] - v["churn"] <= 0:
                churned += 1
        if s_start > 0:
            retention.append([q, round((s_start + s_exp - s_con - s_churn) / s_start * 100, 1),
                              round((s_start - s_con - s_churn) / s_start * 100, 1), len(starters), churned,
                              round(churned / len(starters) * 100, 1) if starters else None])
    mov_rows = []
    for (a, mo), v in sorted(by_acc_month.items(), key=lambda kv: (kv[0][1], kv[0][0])):
        if any(v[f] for f in ("new", "expansion", "contraction", "churn")):
            acc = ix.acc.get(a, {})
            mov_rows.append([mo, a, acc.get("name", a), acc.get("segment", ""), v["new"], v["expansion"],
                             v["contraction"], v["churn"]])
    recent = set(months[-2:])
    at_risk = []
    for (a, mo), v in sorted(by_acc_month.items(), key=lambda kv: (kv[0][1], kv[0][0])):
        if mo not in recent:
            continue
        acc = ix.acc.get(a, {})
        if v["churn"]:
            at_risk.append([acc.get("name", a), acc.get("segment", ""), "Churn", v["churn"], mo])
        elif v["contraction"]:
            at_risk.append([acc.get("name", a), acc.get("segment", ""), "Contraction", v["contraction"], mo])
    won_by_day = {}
    for o in world["opportunities"]:
        if o["status"] == "won" and o["close_date"] <= ix.as_of:
            won_by_day[o["close_date"]] = won_by_day.get(o["close_date"], 0.0) + ix.to_home(o["amount"], o["currency"])
    daily = [[day, ec.fiscal_quarter(ec.d(day), fy), round(v, 2)] for day, v in sorted(won_by_day.items())]
    metric_name = {"bookings": "bookings", "arr": "arr", "nrr": "nrr_pct", "new_logos": "new_logos",
                   "pipeline": "pipeline"}
    targets = [[metric_name[t["metric"]], t["period"],
                ix.to_home(t["target"], t["currency"] or ix.home) if t["metric"] in ("bookings", "arr", "pipeline")
                else t["target"], "[world targets] company target"]
               for t in sorted(world["targets"], key=lambda t: (t["metric"], t["period"])) if not t["owner_id"]]
    cur_q = ec.fiscal_quarter(ec.d(ix.as_of), fy)
    year, qn = int(cur_q[:4]), int(cur_q[-1])
    next_q = f"{year + (qn == 4)}-Q{qn % 4 + 1}"
    closed = [o for o in world["opportunities"] if o["status"] in ("won", "lost") and o["close_date"] <= ix.as_of]
    win_rate = (sum(1 for o in closed if o["status"] == "won") / len(closed)) if closed else None
    needed = round(1 / win_rate, 2) if win_rate else None
    book_t = {t["period"]: ix.to_home(t["target"], t["currency"] or ix.home) for t in world["targets"]
              if t["metric"] == "bookings" and not t["owner_id"]}
    coverage, tiers = [], []
    for q in (cur_q, next_q):
        open_q = [o for o in world["opportunities"] if o["status"] == "open" and o["created_date"] <= ix.as_of
                  and ec.fiscal_quarter(ec.d(o["close_date"]), fy) == q]
        pipe = round(sum(ix.to_home(o["amount"], o["currency"]) for o in open_q), 2)
        tgt = book_t.get(q)
        coverage.append([q, pipe, tgt, needed, round(pipe / tgt, 2) if tgt else None])
        won_q = sum(ix.to_home(o["amount"], o["currency"]) for o in world["opportunities"]
                    if o["status"] == "won" and o["close_date"] <= ix.as_of and ec.fiscal_quarter(ec.d(o["close_date"]), fy) == q)
        commit = sum(ix.to_home(o["amount"], o["currency"]) for o in open_q if o["forecast_category"] == "commit")
        best = sum(ix.to_home(o["amount"], o["currency"]) for o in open_q if o["forecast_category"] == "best_case")
        base = sum(ix.to_home(o["amount"], o["currency"]) * (o["probability"] or 0) / 100.0 for o in open_q)
        tiers += [[q, "commit", round(won_q + commit, 2)], [q, "base", round(won_q + base, 2)],
                  [q, "best case", round(won_q + commit + best, 2)]]
    return {
        "revenue_arr_bridge.csv": (["quarter", "start", "new", "expansion", "contraction", "churn", "end", "net_new"], bridge),
        "revenue_arr_movements.csv": (["month", "account_id", "account", "segment", "new", "expansion", "contraction",
                                       "churn"], mov_rows),
        "revenue_retention.csv": (["quarter", "nrr_pct", "grr_pct", "logos_start", "logos_churned", "logo_churn_pct"],
                                  retention),
        "revenue_closed_won_daily.csv": (["date", "quarter", "amount"], daily),
        "revenue_targets.csv": (["metric", "period", "target", "source"], targets),
        "revenue_pipeline_coverage.csv": (["quarter", "open_pipeline", "target", "needed_coverage", "coverage"],
                                          coverage),
        "revenue_forecast_tiers.csv": (["quarter", "tier", "amount"], tiers),
        "revenue_at_risk.csv": (["account", "segment", "movement", "arr_lost", "month"], at_risk),
    }, cur_q


def revenue_spec(world, tables, cur_q, pack_root):
    """The pack's revenue_overview template, pointed at this company's files: journey widgets dropped, the
    template's quarter replaced by the current fiscal quarter, takeaways computed from the files."""
    with open(os.path.join(pack_root, DB_TEMPLATE), encoding="utf-8") as fh:
        spec = json.load(fh)
    text = json.dumps(spec).replace("2026-Q4", cur_q)
    spec = json.loads(text)
    keep = []
    for wd in spec["widgets"]:
        data = wd.get("data", "")
        if "journey_" in data or wd.get("type") == "text":
            continue
        # the template's titles and notes quote its own sample numbers: replace them with neutral wording
        for k in ("so_what", "detail", "highlight"):
            wd.pop(k, None)
        wd["title"] = NEUTRAL_TITLES.get(wd.get("id") or wd.get("value"), wd.get("title"))
        files = [data] + [wd.get("tiers") or ""] + [((wd.get("target") or {}).get("data") or "")
                                                   if isinstance(wd.get("target"), dict) else ""]
        if any(f.startswith("data/") and not tables.get(f[5:], (None, []))[1] for f in files if f):
            continue
        wd.pop("elapsed", None)
        fin = wd.get("finance") or ""
        if fin.startswith("data/") and not tables.get(fin[5:], (None, []))[1]:
            wd.pop("finance")   # no finance export: board metrics from the bridge alone, the rest "needs a finance file"
        keep.append(wd)
    ids = {wd.get("id") for wd in keep}
    spec["widgets"] = keep
    sections = [dict(s, widgets=[x for x in s["widgets"] if x in ids])
                for s in spec.get("sections", []) if any(x in ids for x in s["widgets"])]
    c = world["company"]
    bridge = tables["revenue_arr_bridge.csv"][1]
    ret = tables["revenue_retention.csv"][1]
    cov = tables["revenue_pipeline_coverage.csv"][1]
    arr_txt = f"ARR at the last bridge quarter is {bridge[-1][6]:,.0f} {c['home_currency']}." if bridge else \
        "No ARR movements: the ARR bridge is not assessed."
    nrr_txt = f"Net revenue retention in {ret[-1][0]} is {ret[-1][1]}%." if ret else "Retention is not assessed."
    cov_txt = (f"Open pipeline closing in {cov[0][0]} is {cov[0][1]:,.0f} {c['home_currency']}" +
               (f" against a {cov[0][2]:,.0f} target." if cov[0][2] else "; no target for the quarter."))
    claims = {"where": arr_txt, "retention-sec": nrr_txt, "next": cov_txt}
    spec["sections"] = [dict(s, claim=claims.get(s.get("id"), arr_txt)) for s in sections]
    spec.update({"title": f"Revenue overview: {c['name']}", "as_of": ec.as_of(world),
                 "source": "bench/data revenue_*.csv (synthetic world export)", "takeaways": [arr_txt, nrr_txt, cov_txt]})
    return spec


def export_dashboards(world, root, pack_root):
    d = os.path.join(root, "dashboards")
    os.makedirs(os.path.join(d, "data"), exist_ok=True)
    tables, cur_q = revenue_tables(world)
    files = {}
    for name, (header, rows) in sorted(tables.items()):
        n = _csv(os.path.join(d, "data", name), header, rows)
        files["data/" + name] = {"rows": n, "encoding": "utf-8", "messy": [],
                                 "trace": {"column": None, "collection": "arr_movements" if "arr" in name or "retention" in name
                                           or "at_risk" in name else "opportunities" if "won" in name or "pipeline" in name
                                           or "forecast" in name else "targets", "derived": "aggregate"}}
    spec = revenue_spec(world, tables, cur_q, pack_root)
    with open(os.path.join(d, "revenue.json"), "w", encoding="utf-8") as fh:
        fh.write(json.dumps(spec, indent=2, sort_keys=True, ensure_ascii=False) + "\n")
    files["revenue.json"] = {"rows": None, "encoding": "utf-8", "messy": [], "trace": None}
    runs = {"revenue": ec.run_spec(DB_SCRIPT, ["--spec", "{data}/revenue.json", "--out", "{out}"])}
    for s in FROM_SKILL:
        run = FROM_SKILL_RUN.get(s, "main")
        args = ["--from-skill", "{out:%s/%s}" % (s, run), "--out", "{out}"]
        if s == "pipeline-forecast":
            args += ["--source-data", "{data:%s}" % s]
        runs[s] = ec.run_spec(DB_SCRIPT, args)
    notes = ["dashboards takes canonical inputs only: no header style or messy kind on revenue_*.csv",
             "the revenue run is not in schema/outputs.v1.json yet (lead: add run 'revenue' if it is graded)"]
    if ec.messy_for(world, "dashboards"):
        notes.append("messy kinds declared for dashboards were not applied (canonical inputs only)")
    cmds = ec.write_commands(root, "dashboards", runs)
    return {"dir": "dashboards", "commands": cmds["runs"], "files": files, "messy_declared": sorted(ec.messy_for(world, "dashboards")),
            "messy_applied": {}, "notes": notes}


def export(world, root, pack_root):
    return {"deal-desk": export_deal_desk(world, root), "renewals": export_renewals(world, root),
            "dashboards": export_dashboards(world, root, pack_root)}
