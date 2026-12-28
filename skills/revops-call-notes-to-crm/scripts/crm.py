"""CRM adapters: a CSV export (no account needed), Salesforce and HubSpot. Standard library only.

Every adapter does three things: profile() describes the fields, picklists and stages, read() returns the current
records, and write() changes fields. write() is only ever called by the apply step with --execute, after the
user has approved the exact changes. Credentials come from environment variables only; they are never taken from
arguments or files, and never written to any output.

  csv         --records export.csv. Writes a new file; the export itself is never changed.
  salesforce  SALESFORCE_INSTANCE_URL and SALESFORCE_ACCESS_TOKEN (optional SALESFORCE_API_VERSION, e.g. v68.0).
  hubspot     HUBSPOT_ACCESS_TOKEN (a private app token with crm.objects.deals.read and crm.schemas.deals.read, and
              crm.objects.deals.write to apply). Optional HUBSPOT_API_VERSION (default 2026-09).
"""

import csv
import http.client
import io
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request

CANONICAL = ("id", "account", "stage", "close_date", "amount", "economic_buyer", "champion", "next_step",
             "next_step_date", "competitor", "forecast_category")

# Common names in CSV exports, Salesforce and HubSpot. The user's own names (config "columns") win over these.
ALIASES = {
    "id": ["id", "record_id", "opportunity_id", "opp_id", "deal_id", "opportunity_id_18", "hs_object_id", "record_id_deal"],
    "account": ["account", "account_name", "company", "company_name", "accountid_name", "associated_company"],
    "stage": ["stage", "stagename", "stage_name", "dealstage", "deal_stage", "opportunity_stage"],
    "close_date": ["close_date", "closedate", "expected_close_date", "close"],
    "amount": ["amount", "annual_amount", "arr", "acv", "annual_contract_value", "deal_amount", "amount_yearly"],
    "economic_buyer": ["economic_buyer", "economic_buyer__c", "eb", "signer", "decision_maker"],
    "champion": ["champion", "champion__c", "internal_champion"],
    "next_step": ["next_step", "nextstep", "hs_next_step", "next_steps"],
    "next_step_date": ["next_step_date", "next_step_date__c", "next_step_due", "next_activity_date"],
    "competitor": ["competitor", "competitors", "competitor__c", "primary_competitor", "competition"],
    "forecast_category": ["forecast_category", "forecastcategoryname", "forecastcategory", "hs_manual_forecast_category",
                          "forecast_category_name", "hs_forecast_category"],
}
import sys  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # its siblings, also under python -I
import revops_columns  # noqa: E402  (shared copy: everyday column names and the company's mapping)
revops_columns.widen(ALIASES, table='opportunities')


# A record's currency is read to show its amounts, never written. The amount column's own name may say it: "ARR (EUR)".
CURRENCY_COLUMNS = ("currency", "currency_code", "currency_iso_code", "currencyisocode", "deal_currency_code", "deal_currency",
                    "amount_currency", "opportunity_currency")
ISO_CODES = ("USD|CAD|AUD|NZD|EUR|GBP|JPY|CHF|SEK|NOK|DKK|INR|SGD|HKD|MXN|BRL|ZAR|CNY|PLN|CZK|ILS|AED|KRW|TRY|THB|IDR|MYR|PHP|VND|"
             "SAR|QAR|KWD|EGP|NGN|KES|ARS|CLP|COP|PEN|HUF|RON|BGN|TWD|UAH|PKR|BDT|LKR|ISK|MAD")


def norm(h):
    return re.sub(r"[^a-z0-9]+", "_", str(h or "").strip().lower()).strip("_")


class CRMError(Exception):
    pass


def resolve_columns(headers, user_columns):
    """{canonical: the user's header}. The user's mapping first, then the built-in aliases, one column per field."""
    by_norm = {norm(h): h for h in headers}
    chosen = {}
    for head, canon in (user_columns or {}).items():
        if norm(head) in by_norm and canon in CANONICAL:
            chosen[canon] = by_norm[norm(head)]
    for canon in CANONICAL:
        if canon in chosen:
            continue
        for alias in ALIASES[canon]:
            h = by_norm.get(alias)
            if h and h not in chosen.values():
                chosen[canon] = h
                break
    return chosen


def suggest_field(name, label=""):
    """Guess the canonical field from a field's API name or label: 'Economic_Buyer__c', 'Primary Competitor'."""
    text = " ".join([norm(name).replace("__c", "").replace("_", " "), norm(label).replace("_", " ")])
    for canon, words in (("next_step_date", ("next step date", "next step due")), ("economic_buyer", ("economic buyer", "signer", "decision maker")),
                         ("champion", ("champion",)), ("competitor", ("competitor", "competition")),
                         ("forecast_category", ("forecast category",)), ("next_step", ("next step",)),
                         ("close_date", ("close date",)), ("stage", ("stage",)), ("amount", ("amount", "arr", "acv"))):
        if any(re.search(r"\b" + w + r"\b", text) for w in words):
            return canon
    return None


# ---------- CSV ----------

class CsvAdapter:
    name = "csv"

    def __init__(self, path, columns=None):
        if not path:
            raise CRMError("the csv CRM needs --records, the export to read")
        self.path = path
        self.user_columns = columns or {}

    def _load(self):
        try:
            with open(self.path, newline="", encoding="utf-8-sig") as fh:
                text = fh.read()
        except OSError as e:
            raise CRMError(f"records file could not be read: {e}")
        rows = list(csv.reader(io.StringIO(text)))
        if not rows:
            raise CRMError("records file is empty")
        return text, rows[0], rows[1:]

    def columns(self):
        _, header, _ = self._load()
        return resolve_columns(header, self.user_columns)

    def writable(self):
        return {c for c in self.columns() if c != "id"}

    def profile(self):
        _, header, body = self._load()
        cols = resolve_columns(header, self.user_columns)
        fields = []
        for i, h in enumerate(header):
            vals = [r[i] for r in body if i < len(r) and r[i].strip()]
            distinct = sorted(set(vals))
            fields.append({"name": h, "label": h, "type": "text", "filled": len(vals), "rows": len(body),
                           "picklist": distinct if 0 < len(distinct) <= 25 and len(vals) >= 2 * len(distinct) else []})
        return {"crm": "csv", "object": os.path.basename(self.path), "fields": fields, "columns": cols, "stages": [],
                "values": {c: _counts([r[header.index(h)] for r in body if header.index(h) < len(r)])
                           for c, h in cols.items() if c in ("stage", "forecast_category")}}

    def duplicate_ids(self):
        """{record ID: rows} for every ID on more than one row. Such a record is never recommended or written."""
        _, header, body = self._load()
        cols = resolve_columns(header, self.user_columns)
        if "id" not in cols:
            return {}
        i = header.index(cols["id"])
        n = _counts([r[i] for r in body if i < len(r)])
        return {k: v for k, v in n.items() if v > 1}

    def read(self, ids=None):
        _, header, body = self._load()
        cols = resolve_columns(header, self.user_columns)
        if "id" not in cols:
            raise CRMError("records file has no ID column; map one with config columns, e.g. {\"Opportunity ID\": \"id\"}")
        out = {}
        money = next((header.index(h) for a in CURRENCY_COLUMNS for h in header if norm(h) == a), None)
        named = re.search(r"(?<![A-Za-z])(" + ISO_CODES + r")(?![A-Za-z])", cols.get("amount", ""))
        for r in body:
            rec = {c: (r[header.index(h)] if header.index(h) < len(r) else "") for c, h in cols.items()}
            cur = r[money].strip() if money is not None and money < len(r) else ""
            if cur or named:
                rec["_currency"] = cur or named.group(1)
            if ids is None or rec["id"] in ids:
                out[rec["id"]] = rec
        return out

    def write(self, changes, out_dir):
        """changes: [{id, field (canonical), value}]. Writes records.updated.csv (the export with the changes, same
        columns and order, untouched rows byte-identical in content) and crm_import.csv (ID plus changed columns, in
        the CRM's own column names) to out_dir. The export file itself is never changed."""
        dup = self.duplicate_ids()
        bad = sorted({ch["id"] for ch in changes if ch["id"] in dup})
        if bad:
            raise CRMError(f"record ID {', '.join(bad)} is on more than one row of the export; nothing was written")
        _, header, body = self._load()
        cols = resolve_columns(header, self.user_columns)
        idx = header.index(cols["id"])
        changed_cols, done = [], []
        by_id = {}
        for ch in changes:
            by_id.setdefault(ch["id"], []).append(ch)
        new_body = []
        for r in body:
            r = list(r) + [""] * (len(header) - len(r))
            for ch in by_id.get(r[idx], []):
                h = cols.get(ch["field"])
                if not h:
                    continue
                r[header.index(h)] = "" if ch["value"] is None else str(ch["value"])
                if h not in changed_cols:
                    changed_cols.append(h)
                done.append(ch)
            new_body.append(r)
        os.makedirs(out_dir, exist_ok=True)
        updated = os.path.join(out_dir, "records.updated.csv")
        with open(updated, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(header)
            w.writerows(new_body)
        imp = os.path.join(out_dir, "crm_import.csv")
        ids = sorted({ch["id"] for ch in done})
        with open(imp, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            keep = [cols["id"]] + [h for h in header if h in changed_cols]
            w.writerow(keep)
            for r in new_body:
                if r[idx] in ids:
                    w.writerow([r[header.index(h)] for h in keep])
        return {"written": done, "files": [updated, imp]}


def _counts(vals):
    out = {}
    for v in vals:
        if v.strip():
            out[v] = out.get(v, 0) + 1
    return dict(sorted(out.items(), key=lambda x: (-x[1], x[0])))


# ---------- HTTP for the API adapters ----------

def http_json(method, url, headers, body=None, timeout=30):
    """The one place that touches the network. Tests pass their own function instead."""
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={**headers, "Content-Type": "application/json",
                                                                         "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 (https URL from the user's env)
            raw = resp.read()
            return resp.status, (json.loads(raw) if raw else None)
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw) if raw else None
        except ValueError:
            return e.code, {"message": raw[:300].decode("utf-8", "replace")}
    except urllib.error.URLError as e:
        raise Unreachable(f"could not reach the CRM: {e.reason}")
    except (OSError, http.client.HTTPException) as e:  # a timeout or a dropped connection after the request went out
        raise Unreachable(f"no answer from the CRM ({type(e).__name__}): {e}")


def _env(name, env):
    v = (env or os.environ).get(name, "").strip()
    if not v:
        raise CRMError(f"set the environment variable {name}; credentials are never taken from arguments or files")
    return v


def _api_error(what, status, body):
    msg = ""
    if isinstance(body, list) and body and isinstance(body[0], dict):
        msg = body[0].get("message", "")
    elif isinstance(body, dict):
        msg = body.get("message", "")
    return CRMError(f"{what} failed (HTTP {status}){': ' + str(msg)[:200] if msg else ''}")


# ---------- Salesforce ----------

class PartialWrite(CRMError):
    """A write that stopped part way. `written` lists the changes that did reach the CRM."""

    def __init__(self, msg, written, failed=None):
        super().__init__(msg)
        self.written, self.failed = written, failed or []


class Unreachable(CRMError):
    """No answer from the CRM: it could not be reached, or the connection timed out or dropped."""


class UnknownWrite(CRMError):
    """A write whose answer never came back (a timeout or a dropped connection), so the CRM may or may not have
    taken it. `written` reached the CRM, `unknown` is the write in doubt. Never retried in the same run: re-read."""

    def __init__(self, msg, written, unknown):
        super().__init__(msg)
        self.written, self.unknown = written, unknown


WRITE_IN_DOUBT = (Unreachable, OSError, http.client.HTTPException)
# A gateway answer means the request may have reached the CRM and been applied behind the gateway.
STATUS_IN_DOUBT = (502, 503, 504)


def _patch(call, path, body, rid, changes, done):
    """One PATCH. A refusal stops the run (PartialWrite); no answer at all is an unknown outcome (UnknownWrite)."""
    try:
        status, resp = call("PATCH", path, body)
    except WRITE_IN_DOUBT as e:
        raise UnknownWrite(f"no answer to the update of {rid} ({e}); it may or may not have been written", done, changes)
    if status in STATUS_IN_DOUBT:
        raise UnknownWrite(f"the update of {rid} got HTTP {status} from a gateway; it may or may not have been written", done, changes)
    return status, resp


class SalesforceAdapter:
    """Opportunity records over the REST API. Bearer token from SALESFORCE_ACCESS_TOKEN."""
    name = "salesforce"
    STANDARD = {"Id": "id", "StageName": "stage", "CloseDate": "close_date", "Amount": "amount", "NextStep": "next_step",
                "ForecastCategoryName": "forecast_category"}
    NOT_WRITABLE_TYPES = ("id", "reference", "address", "location")

    def __init__(self, columns=None, env=None, http=None, sobject="Opportunity"):
        self.base = _env("SALESFORCE_INSTANCE_URL", env).rstrip("/")
        if not self.base.startswith("https://"):
            raise CRMError("SALESFORCE_INSTANCE_URL must start with https://")
        self._token = _env("SALESFORCE_ACCESS_TOKEN", env)
        self.version = (env or os.environ).get("SALESFORCE_API_VERSION", "").strip()
        self.http = http or http_json
        self.sobject = sobject
        self.user_columns = columns or {}
        self._describe = None

    def _call(self, method, path, body=None):
        return self.http(method, self.base + path, {"Authorization": "Bearer " + self._token}, body)

    def _ver(self):
        if not self.version:
            status, body = self._call("GET", "/services/data/")
            if status != 200 or not isinstance(body, list) or not body:
                raise _api_error("listing API versions", status, body)
            self.version = "v" + str(body[-1]["version"])
        return self.version

    def describe(self):
        if self._describe is None:
            status, body = self._call("GET", f"/services/data/{self._ver()}/sobjects/{self.sobject}/describe")
            if status != 200:
                raise _api_error("describing " + self.sobject, status, body)
            self._describe = body
        return self._describe

    def columns(self):
        fields = self.describe().get("fields", [])
        names = [f["name"] for f in fields]
        cols = {}
        for head, canon in self.user_columns.items():
            if head in names and canon in CANONICAL:
                cols[canon] = head
        for api, canon in self.STANDARD.items():
            if canon not in cols and api in names:
                cols[canon] = api
        return cols

    def writable(self):
        """Canonical fields whose Salesforce field can be updated: not the ID, a lookup or a formula."""
        by_name = {f["name"]: f for f in self.describe().get("fields", [])}
        out = set()
        for canon, api in self.columns().items():
            f = by_name.get(api, {})
            if canon != "id" and f.get("updateable") and not f.get("calculated") and f.get("type") not in self.NOT_WRITABLE_TYPES:
                out.add(canon)
        return out

    def profile(self):
        d = self.describe()
        fields = [{"name": f["name"], "label": f.get("label", ""), "type": f.get("type", ""), "custom": f.get("custom", False),
                   "updateable": bool(f.get("updateable")) and not f.get("calculated") and f.get("type") not in self.NOT_WRITABLE_TYPES,
                   "picklist": [p["value"] for p in f.get("picklistValues", []) if p.get("active", True)]}
                  for f in d.get("fields", [])]
        stage = next((f for f in fields if f["name"] == "StageName"), None)
        fc = next((f for f in fields if f["name"] == "ForecastCategoryName"), None)
        return {"crm": "salesforce", "object": self.sobject, "fields": fields, "columns": self.columns(),
                "stages": stage["picklist"] if stage else [],
                "values": {"forecast_category": {v: 0 for v in (fc["picklist"] if fc else [])}}}

    def read(self, ids):
        cols = self.columns()
        out = {}
        for rid in ids:
            if not re.fullmatch(r"[A-Za-z0-9]{15,18}", rid):
                raise CRMError(f"'{rid}' is not a Salesforce record ID")
            multi = any(f["name"] == "CurrencyIsoCode" for f in self.describe().get("fields", []))   # only in a multi-currency org
            q = urllib.parse.quote(",".join(sorted(set(cols.values()) | ({"CurrencyIsoCode"} if multi else set()))), safe=",")
            status, body = self._call("GET", f"/services/data/{self._ver()}/sobjects/{self.sobject}/{rid}?fields={q}")
            if status == 404:
                continue
            if status != 200:
                raise _api_error(f"reading {rid}", status, body)
            out[rid] = {c: _text(body.get(api)) for c, api in cols.items()}
            out[rid]["id"] = rid
            if multi and body.get("CurrencyIsoCode"):
                out[rid]["_currency"] = body["CurrencyIsoCode"]
        return out

    def write(self, changes, out_dir=None):
        cols, ok = self.columns(), self.writable()
        by_id, done = {}, []
        for ch in changes:
            if ch["field"] in ok:
                by_id.setdefault(ch["id"], {})[cols[ch["field"]]] = ch["value"] if ch["value"] != "" else None
        for rid, body in sorted(by_id.items()):
            mine = [ch for ch in changes if ch["id"] == rid and ch["field"] in ok]
            status, resp = _patch(self._call, f"/services/data/{self._ver()}/sobjects/{self.sobject}/{rid}", body, rid, mine, done)
            if status not in (200, 204):
                raise PartialWrite(str(_api_error(f"updating {rid}", status, resp)), done, mine)
            done += mine
        return {"written": done, "files": []}


def _text(v):
    if v is None:
        return ""
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


# ---------- HubSpot ----------

class HubSpotAdapter:
    """Deals over HubSpot's date-versioned CRM API (HUBSPOT_API_VERSION, default 2026-09). Private app token from
    HUBSPOT_ACCESS_TOKEN. Stages and dropdown values are read and written by their internal value and shown by
    their label; a stage is written by its ID in the deal's own pipeline."""
    name = "hubspot"
    BASE = "https://api.hubapi.com"
    DEALS = "0-3"
    STANDARD = {"hs_object_id": "id", "dealstage": "stage", "closedate": "close_date", "amount": "amount",
                "hs_next_step": "next_step", "hs_manual_forecast_category": "forecast_category"}

    def __init__(self, columns=None, env=None, http=None):
        self._token = _env("HUBSPOT_ACCESS_TOKEN", env)
        self.version = (env or os.environ).get("HUBSPOT_API_VERSION", "").strip() or "2026-09"
        if not re.fullmatch(r"\d{4}-\d{2}", self.version):
            raise CRMError("HUBSPOT_API_VERSION must look like 2026-09")
        self.http = http or http_json
        self.user_columns = columns or {}
        self._props = None
        self._stages = None
        self._pipeline_of = {}

    def _call(self, method, path, body=None):
        return self.http(method, self.BASE + path, {"Authorization": "Bearer " + self._token}, body)

    def properties(self):
        if self._props is None:
            status, body = self._call("GET", f"/crm/properties/{self.version}/{self.DEALS}")
            if status != 200:
                raise _api_error("listing deal properties", status, body)
            self._props = body.get("results", [])
        return self._props

    def stages(self):
        """[(pipeline id, pipeline label, stage id, stage label, is_closed, probability)] across every deal pipeline."""
        if self._stages is None:
            status, body = self._call("GET", f"/crm/pipelines/{self.version}/{self.DEALS}")
            if status != 200:
                raise _api_error("listing deal pipelines", status, body)
            self._stages = [(p.get("id", ""), p.get("label", ""), s["id"], s.get("label", s["id"]),
                             str((s.get("metadata") or {}).get("isClosed", "")).lower() == "true",
                             (s.get("metadata") or {}).get("probability"))
                            for p in body.get("results", []) for s in sorted(p.get("stages", []), key=lambda s: s.get("displayOrder", 0))]
        return self._stages

    def columns(self):
        names = [p["name"] for p in self.properties()] + ["hs_object_id"]
        cols = {}
        for head, canon in self.user_columns.items():
            if head in names and canon in CANONICAL:
                cols[canon] = head
        for api, canon in self.STANDARD.items():
            if canon not in cols and api in names:
                cols[canon] = api
        return cols

    def _prop(self, api):
        return next((p for p in self.properties() if p["name"] == api), {})

    @staticmethod
    def _writable_prop(p):
        meta = p.get("modificationMetadata") or {}
        return bool(p) and not meta.get("readOnlyValue", False) and not p.get("calculated", False) and \
            p.get("fieldType") not in ("calculation_equation", "calculation_rollup", "calculation_score")

    def writable(self):
        cols = self.columns()
        return {c for c, api in cols.items() if c != "id" and (c == "stage" or self._writable_prop(self._prop(api)))}

    def _options(self, api):
        """{internal value: label} for a dropdown property, else {}."""
        return {o.get("value"): o.get("label", o.get("value")) for o in self._prop(api).get("options", []) or []}

    def profile(self):
        fields = [{"name": p["name"], "label": p.get("label", ""), "type": p.get("type", ""),
                   "custom": not p.get("hubspotDefined", False), "updateable": self._writable_prop(p),
                   "picklist": [o.get("label", o.get("value")) for o in p.get("options", []) if not o.get("hidden")]}
                  for p in self.properties()]
        labels = []
        for _, _, _, label, _, _ in self.stages():
            if label not in labels:
                labels.append(label)
        fc = next((f for f in fields if f["name"] == "hs_manual_forecast_category"), None)
        return {"crm": "hubspot", "object": "deals", "fields": fields, "columns": self.columns(), "stages": labels,
                "stage_ids": [{"pipeline": pl, "id": i, "label": label, "closed": c, "probability": pr}
                              for _, pl, i, label, c, pr in self.stages()],
                "values": {"forecast_category": {v: 0 for v in (fc["picklist"] if fc else [])}}}

    def read(self, ids):
        cols = self.columns()
        by_id = {i: label for _, _, i, label, _, _ in self.stages()}
        out = {}
        props = ",".join(sorted(set(cols.values()) | {"pipeline"} | ({"deal_currency_code"} if self._prop("deal_currency_code") else set())))
        for rid in ids:
            if not re.fullmatch(r"\d{1,20}", rid):
                raise CRMError(f"'{rid}' is not a HubSpot deal ID")
            status, body = self._call("GET", f"/crm/objects/{self.version}/{self.DEALS}/{rid}?properties={urllib.parse.quote(props, safe=',')}")
            if status == 404:
                continue
            if status != 200:
                raise _api_error(f"reading deal {rid}", status, body)
            p = body.get("properties", {})
            rec = {}
            for c, api in cols.items():
                v = _text(p.get(api))
                if c == "stage":
                    v = by_id.get(v, v)
                elif v and self._options(api):
                    v = self._options(api).get(v, v)  # a dropdown is shown by its label
                rec[c] = v
            rec["id"] = rid
            if p.get("deal_currency_code"):
                rec["_currency"] = p["deal_currency_code"]
            if rec.get("close_date"):
                rec["close_date"] = rec["close_date"][:10]
            self._pipeline_of[rid] = p.get("pipeline") or ""
            out[rid] = rec
        return out

    def _stage_id(self, rid, label):
        if rid not in self._pipeline_of:
            self.read([rid])
        pipeline = self._pipeline_of.get(rid, "")
        matches = [(pid, i) for pid, _, i, lab, _, _ in self.stages() if lab.lower() == label.lower()]
        own = [i for pid, i in matches if pid == pipeline]
        if own:
            return own[0]
        if len(matches) == 1 and not pipeline:
            return matches[0][1]
        raise CRMError(f"stage '{label}' is not a stage in deal {rid}'s pipeline")

    def write(self, changes, out_dir=None):
        cols, ok = self.columns(), self.writable()
        by_id, done = {}, []
        for ch in changes:
            if ch["field"] not in ok:
                continue
            api = cols[ch["field"]]
            v = "" if ch["value"] is None else str(ch["value"])
            if ch["field"] == "stage" and v:
                v = self._stage_id(ch["id"], v)
            elif v and self._options(api):
                by_label = {lab.lower(): val for val, lab in self._options(api).items()}
                if v.lower() not in by_label and v not in self._options(api):
                    raise CRMError(f"'{v}' is not an option of the HubSpot property {api}")
                v = by_label.get(v.lower(), v)
            if self._prop(api).get("type") == "datetime" and re.fullmatch(r"\d{4}-\d{2}-\d{2}", v):
                v += "T00:00:00.000Z"
            by_id.setdefault(ch["id"], {})[api] = v
        for rid, props in sorted(by_id.items()):
            mine = [ch for ch in changes if ch["id"] == rid and ch["field"] in ok]
            status, resp = _patch(self._call, f"/crm/objects/{self.version}/{self.DEALS}/{rid}", {"properties": props}, rid, mine, done)
            if status != 200:
                raise PartialWrite(str(_api_error(f"updating deal {rid}", status, resp)), done, mine)
            done += mine
        return {"written": done, "files": []}


def adapter(kind, records=None, columns=None, env=None, http=None):
    if kind == "csv":
        return CsvAdapter(records, columns)
    if kind == "salesforce":
        return SalesforceAdapter(columns, env=env, http=http)
    if kind == "hubspot":
        return HubSpotAdapter(columns, env=env, http=http)
    raise CRMError(f"unknown CRM '{kind}'; use csv, salesforce or hubspot")
