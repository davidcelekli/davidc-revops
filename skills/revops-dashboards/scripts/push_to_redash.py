#!/usr/bin/env python3
"""Create a revops-dashboards export in Redash through its API. Standard library only.

Usage (from inside redash_export/, or pass --export DIR):
  python3 push_to_redash.py --data-source-id 1             # dry run: prints the calls, sends nothing
  python3 push_to_redash.py --data-source-id 1 --execute   # creates queries, visualizations, dashboard, widgets

Reads REDASH_URL and REDASH_API_KEY from the environment. The key travels only in the Authorization
header ("Key <key>"), only to REDASH_URL's own host, and is never printed (server replies are redacted).
HTTPS is required; --allow-http permits plain http (a local test server, say). A redirect is an error:
it is never followed, so the key can't be forwarded. Queries still holding the export's placeholder
SQL are refused unless --allow-placeholders.
Output: one JSON document on stdout. Exit 0 on success, 1 with {"error": ...} otherwise.

Calls, in order (bodies match the ones Redash's own API tests send):
  POST /api/queries          {name, query, data_source_id, schedule, options}   -> id
  POST /api/alerts           {name, query_id, options, rearm}                    (only if alerts/ exists)
  POST /api/visualizations   {query_id, name, description, options, type}       -> id
  POST /api/dashboards       {name}                                              -> id, slug, version
  POST /api/widgets          {dashboard_id, visualization_id, options, width, text}
  POST /api/dashboards/<id>  {name, tags, dashboard_filters_enabled, is_draft, version}
"""

import argparse
import glob
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request


class PushError(Exception):
    pass


MARKER = "-- revops-dashboards placeholder"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Refuse every redirect: urllib would replay the Authorization header to the new host."""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        host = urllib.parse.urlparse(newurl).netloc or "?"
        raise PushError(f"{req.get_method()} {urllib.parse.urlparse(req.full_url).path} answered with a redirect "
                        f"(HTTP {code}) to {host}; not followed, so the key wasn't sent there. Set REDASH_URL "
                        "to the final address")


OPENER = urllib.request.build_opener(NoRedirect)


def load(export_dir):
    def read(path):
        try:
            with open(path, encoding="utf-8") as fh:
                return json.load(fh)
        except (OSError, ValueError) as e:
            raise PushError(f"can't read {os.path.relpath(path, export_dir)}: {e}")
    dash = read(os.path.join(export_dir, "dashboard.json"))
    queries = {os.path.splitext(os.path.basename(p))[0]: read(p)
               for p in sorted(glob.glob(os.path.join(export_dir, "queries", "*.json")))}
    vizs = {os.path.splitext(os.path.basename(p))[0]: read(p)
            for p in sorted(glob.glob(os.path.join(export_dir, "visualizations", "*.json")))}
    for k, v in vizs.items():
        if v.get("query") not in queries:
            raise PushError(f"visualizations/{k}.json names query '{v.get('query')}', which isn't in queries/")
    for w in dash.get("widgets", []):
        if w.get("visualization") and w["visualization"] not in vizs:
            raise PushError(f"dashboard.json names visualization '{w['visualization']}', which isn't in visualizations/")
    return dash, queries, vizs


def load_alerts(export_dir):
    """alerts/*.json, if the export has any (older exports don't)."""
    out = {}
    for p in sorted(glob.glob(os.path.join(export_dir, "alerts", "*.json"))):
        try:
            with open(p, encoding="utf-8") as fh:
                out[os.path.splitext(os.path.basename(p))[0]] = json.load(fh)
        except (OSError, ValueError) as e:
            raise PushError(f"can't read alerts/{os.path.basename(p)}: {e}")
    return out


def plan(dash, queries, vizs, data_source_id, alerts=None):
    """The calls as (key, method, path, body); '{q:key}' style placeholders stand for ids not known yet."""
    calls = []
    for k, q in queries.items():
        calls.append((f"q:{k}", "POST", "/api/queries",
                      {"name": q["name"], "query": q["query"], "data_source_id": data_source_id,
                       "schedule": q.get("schedule"), "options": q.get("options") or {}}))
    for k, a in (alerts or {}).items():
        if a.get("query") not in queries:
            raise PushError(f"alerts/{k}.json names query '{a.get('query')}', which isn't in queries/")
        calls.append((f"a:{k}", "POST", "/api/alerts",
                      {"name": a["name"], "query_id": "{q:%s}" % a["query"], "options": a["options"],
                       "rearm": a.get("rearm")}))
    for k, v in vizs.items():
        calls.append((f"v:{k}", "POST", "/api/visualizations",
                      {"query_id": "{q:%s}" % v["query"], "name": v["name"], "description": v.get("description", ""),
                       "options": v["options"], "type": v["type"]}))
    calls.append(("d", "POST", "/api/dashboards", {"name": dash["name"]}))
    for i, w in enumerate(dash.get("widgets", [])):
        body = {"dashboard_id": "{d}", "options": w.get("options") or {}, "width": w.get("width", 1),
                "text": w.get("text") or ""}
        body["visualization_id"] = "{v:%s}" % w["visualization"] if w.get("visualization") else None
        calls.append((f"w:{i}", "POST", "/api/widgets", body))
    calls.append(("publish", "POST", "/api/dashboards/{d}",
                  {"name": dash["name"], "tags": dash.get("tags") or [], "is_draft": False,
                   "dashboard_filters_enabled": bool(dash.get("dashboard_filters_enabled")), "version": "{d.version}"}))
    return calls


def fill(obj, ids):
    if isinstance(obj, dict):
        return {k: fill(v, ids) for k, v in obj.items()}
    if isinstance(obj, list):
        return [fill(v, ids) for v in obj]
    if isinstance(obj, str) and obj.startswith("{") and obj.endswith("}") and obj[1:-1] in ids:
        return ids[obj[1:-1]]
    return obj


def fill_path(path, ids):
    return path.replace("{d}", str(ids["d"])) if "{d}" in path and "d" in ids else path


def check_url(url, allow_http=False):
    p = urllib.parse.urlparse(url or "")
    if p.scheme not in ("https", "http") or not p.hostname or p.username or p.password:
        raise PushError("REDASH_URL must be a full URL such as https://redash.example.com")
    if p.scheme == "http" and not allow_http:
        raise PushError("REDASH_URL uses plain http; the API key would travel unencrypted. Use https, "
                        "or pass --allow-http for a local test server")
    return url.rstrip("/")


def redact(text, key):
    return text.replace(key, "[key]") if key else text


def send(base, key, method, path, body, timeout=30):
    url = base + path
    if urllib.parse.urlparse(url).netloc != urllib.parse.urlparse(base).netloc:
        raise PushError(f"{method} {path}: refusing to send the key to another host")
    req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), method=method,
                                 headers={"Authorization": f"Key {key}", "Content-Type": "application/json",
                                          "Accept": "application/json"})
    try:
        with OPENER.open(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8") or "{}"
    except urllib.error.HTTPError as e:
        if 300 <= e.code < 400:
            raise PushError(f"{method} {path} answered with a redirect (HTTP {e.code}); not followed")
        detail = e.read().decode("utf-8", "replace")[:300] if hasattr(e, "read") else ""
        raise PushError(redact(f"{method} {path} failed: HTTP {e.code} {detail}".strip(), key))
    except (urllib.error.URLError, OSError) as e:
        raise PushError(redact(f"{method} {path} failed: {getattr(e, 'reason', e)}", key))
    try:
        return json.loads(raw)
    except ValueError:
        raise PushError(f"{method} {path}: the server did not return JSON")



class JsonArgs(argparse.ArgumentParser):
    """Argument errors follow the exit contract too: one JSON object on stdout, exit 1, no usage dump."""
    def error(self, message):
        print(json.dumps({"error": message}))
        sys.exit(1)


def run(argv=None):
    ap = JsonArgs(description="Create this export in Redash (dry run unless --execute).")
    ap.add_argument("--export", default=os.path.dirname(os.path.abspath(__file__)),
                    help="the redash_export folder (default: this script's folder)")
    ap.add_argument("--data-source-id", type=int, help="Redash data source id the queries run on")
    ap.add_argument("--execute", action="store_true", help="really call the API (default: print the calls)")
    ap.add_argument("--allow-http", action="store_true", help="permit a plain-http REDASH_URL (a local test server)")
    ap.add_argument("--allow-placeholders", action="store_true",
                    help="push queries that still hold the export's placeholder SQL")
    a = ap.parse_args(argv)
    dash, queries, vizs = load(a.export)
    calls = plan(dash, queries, vizs, a.data_source_id, load_alerts(a.export))
    if not a.execute:
        print(json.dumps({"dry_run": True, "calls": [{"method": m, "path": p, "body": b} for _, m, p, b in calls],
                          "next": "check the SQL in queries/, then re-run with --data-source-id N --execute"},
                         indent=2, ensure_ascii=False))
        return 0
    if a.data_source_id is None:
        raise PushError("--execute needs --data-source-id (the Redash data source the queries run on)")
    left = sorted(k for k, q in queries.items() if str(q.get("query", "")).lstrip().startswith(MARKER))
    if left and not a.allow_placeholders:
        raise PushError(f"{len(left)} quer{'y still holds' if len(left) == 1 else 'ies still hold'} the placeholder SQL "
                        f"(queries/{left[0]}.json first); write your own SQL, or pass --allow-placeholders")
    base = check_url(os.environ.get("REDASH_URL"), a.allow_http)
    key = os.environ.get("REDASH_API_KEY")
    if not key:
        raise PushError("set REDASH_API_KEY to your Redash user API key")
    ids, done = {}, []
    for ref, method, path, body in calls:
        res = send(base, key, method, fill_path(path, ids), fill(body, ids))
        if ref == "d":
            ids["d"], ids["d.version"], ids["d.slug"] = res.get("id"), res.get("version"), res.get("slug")
        elif ref != "publish":
            ids[ref] = res.get("id")
        if ref != "publish" and res.get("id") is None:
            raise PushError(f"{method} {path} returned no id")
        done.append({"method": method, "path": fill_path(path, ids), "id": res.get("id")})
    slug = ids.get("d.slug")
    print(json.dumps({"dry_run": False, "created": done, "dashboard_id": ids.get("d"),
                      "dashboard_url": f"{base}/dashboards/{ids['d']}" + (f"-{slug}" if slug else "")},
                     indent=2, ensure_ascii=False))
    return 0


def main(argv=None):
    try:
        return run(argv)
    except PushError as e:
        print(json.dumps({"error": str(e)}))
        return 1
    except Exception as e:  # never a traceback, never the key
        print(json.dumps({"error": f"unexpected error ({type(e).__name__})"}))
        return 1
    except SystemExit as e:  # argument errors already printed their JSON
        return e.code if isinstance(e.code, int) else 1


if __name__ == "__main__":
    sys.exit(main())
