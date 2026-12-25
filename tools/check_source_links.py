#!/usr/bin/env python3
"""Check that every wiki Source page's link still reaches its document.

  python3 tools/check_source_links.py                       # all Source pages, a Markdown report on stdout
  python3 tools/check_source_links.py --json out.json       # also write every result as JSON
  python3 tools/check_source_links.py --only sec.gov,doi.org

Each link is classed as:

- ok: the page answered with 2xx, at the same address or after a redirect within the same site;
- moved: it answered, but only after a redirect to another site or a different page on the same site, which
  can mean the document was replaced by a landing page;
- dead: 404 or 410, or the site's name no longer resolves;
- blocked: the site refused an automated reader (401, 403, 429, 999); a person may still reach it;
- error: a timeout, a connection failure or a 5xx answer, which is often temporary.

The run exits 1 when any link is dead (or with --fail-on, any of the listed classes), so a scheduled job fails and
says which pages to fix. Requests go one at a time per site, with a pause between them, and send a generic
User-Agent. Stdlib only; no network in the tests.
"""
import argparse
import collections
import concurrent.futures
import json
import os
import re
import socket
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WIKI = os.path.join(ROOT, "skills", "revops-complete-audit", "references", "wiki")
USER_AGENT = "Mozilla/5.0 (compatible; source-link-check/1.0)"
CLASSES = ("ok", "moved", "dead", "blocked", "error")
BLOCKED = {401, 403, 429, 999}
DEAD = {404, 410}
# Sites that answer automated readers with 404 even for pages that exist (checked by hand: ftc.gov returned 404 to
# a browser User-Agent from a script on 2026-12-24 for two guidance pages that search engines index at the same
# address). Their 404s count as blocked, so they're listed for a person to check instead of failing the run.
NOT_FOUND_FOR_BOTS = ("ftc.gov",)


def source_links(wiki=WIKI):
    """[(page, url)] for every Source page with an http(s) resource, sorted by page."""
    out = []
    folder = os.path.join(wiki, "sources")
    for name in sorted(os.listdir(folder)):
        if not name.endswith(".md"):
            continue
        with open(os.path.join(folder, name), encoding="utf-8") as fh:
            head = fh.read().split("\n---", 2)[0]
        m = re.search(r"^resource:\s*(.+?)\s*$", head, re.M)
        if not m:
            continue
        url = m.group(1).strip().strip("\"'")
        if url.startswith(("http://", "https://")):
            out.append(("sources/" + name, url))
    return out


def host(url):
    return (urllib.parse.urlsplit(url).hostname or "").lower()


def site(url):
    """The registrable part of a host, roughly: the last two labels (three for a two-letter country suffix such
    as co.uk). Good enough to tell a redirect within a site from one to another site."""
    labels = host(url).split(".")
    if len(labels) >= 3 and len(labels[-1]) == 2 and labels[-2] in ("co", "com", "ac", "gov", "org", "net"):
        return ".".join(labels[-3:])
    return ".".join(labels[-2:])


def same_page(a, b):
    pa, pb = urllib.parse.urlsplit(a), urllib.parse.urlsplit(b)
    strip = lambda p: re.sub(r"(/index\.html?)?/*$", "", p.path).lower()  # noqa: E731
    return site(a) == site(b) and strip(pa) == strip(pb)


def classify(url, status=None, final=None, failure=None):
    """(class, detail) for one fetch result: an HTTP status and final address, or a failure reason."""
    if failure == "dns":
        return "dead", "the site's name doesn't resolve"
    if failure:
        return "error", failure
    if status in DEAD:
        if host(url).endswith(NOT_FOUND_FOR_BOTS):
            return "blocked", "HTTP %d (this site answers automated readers with %d; check by hand)" % (status, status)
        return "dead", "HTTP %d" % status
    if status in BLOCKED:
        return "blocked", "HTTP %d" % status
    if status is None or status >= 500:
        return "error", "HTTP %s" % status
    if status >= 400:
        return "error", "HTTP %d" % status
    if final and not same_page(url, final):
        return "moved", "now at %s" % final
    return "ok", "HTTP %d" % status


def fetch(url, timeout=20):
    """(status, final_url, failure). HEAD first; GET when the site refuses HEAD or answers it oddly."""
    opener = urllib.request.build_opener()
    last = (None, None, "no answer")
    for method in ("HEAD", "GET"):
        req = urllib.request.Request(url, method=method, headers={
            "User-Agent": USER_AGENT, "Accept": "text/html,application/pdf,*/*;q=0.8"})
        try:
            with opener.open(req, timeout=timeout) as resp:
                if method == "GET":
                    resp.read(2048)
                return resp.status, resp.geturl(), None
        except urllib.error.HTTPError as e:
            last = (e.code, e.geturl() if hasattr(e, "geturl") else url, None)
            if method == "HEAD" and e.code in (400, 403, 404, 405, 429, 500, 501, 503, 999):
                continue
            return last
        except urllib.error.URLError as e:
            reason = e.reason
            if isinstance(reason, socket.gaierror):
                return None, None, "dns"
            last = (None, None, "connection failed: %s" % reason)
        except (socket.timeout, TimeoutError):
            last = (None, None, "timed out after %ds" % timeout)
        except (ConnectionError, OSError, ValueError) as e:
            last = (None, None, "connection failed: %s" % e)
    return last


def check(links, fetcher=fetch, workers=8, pause=1.0, timeout=20):
    """[{page, url, class, detail}] in the order given. One request at a time per host, `pause` seconds apart."""
    locks = collections.defaultdict(threading.Lock)
    last_at = {}

    def one(item):
        page, url = item
        h = host(url)
        with locks[h]:
            wait = last_at.get(h, 0) + pause - time.monotonic()
            if wait > 0:
                time.sleep(wait)
            status, final, failure = fetcher(url, timeout=timeout)
            last_at[h] = time.monotonic()
        cls, detail = classify(url, status, final, failure)
        return {"page": page, "url": url, "class": cls, "detail": detail}

    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(one, links))


def report(results):
    counts = collections.Counter(r["class"] for r in results)
    lines = ["# Source link check", "",
             "%d links: %s." % (len(results), ", ".join("%d %s" % (counts[c], c) for c in CLASSES)), ""]
    for cls, title in (("dead", "Dead: fix or replace the link (an archived copy if the original is gone)"),
                       ("moved", "Moved: check the new address is still the same document"),
                       ("error", "Errors: often temporary; recheck before changing anything"),
                       ("blocked", "Blocked for automated readers: check by hand if in doubt")):
        rows = [r for r in results if r["class"] == cls]
        if rows:
            lines += ["## " + title, "", "| Page | Link | Detail |", "|---|---|---|"]
            lines += ["| %s | %s | %s |" % (r["page"], r["url"], r["detail"].replace("|", "\\|")) for r in rows]
            lines.append("")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--wiki", default=WIKI)
    ap.add_argument("--json", help="write every result to this file")
    ap.add_argument("--only", help="comma-separated host suffixes to check, e.g. sec.gov,doi.org")
    ap.add_argument("--fail-on", default="dead", help="comma-separated classes that make the run exit 1")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--pause", type=float, default=1.0, help="seconds between requests to one host")
    ap.add_argument("--timeout", type=int, default=20)
    args = ap.parse_args(argv)
    fail_on = {c.strip() for c in args.fail_on.split(",") if c.strip()}
    unknown = fail_on - set(CLASSES)
    if unknown:
        ap.error("unknown class in --fail-on: %s" % ", ".join(sorted(unknown)))
    links = source_links(args.wiki)
    if args.only:
        suffixes = tuple(s.strip().lower() for s in args.only.split(",") if s.strip())
        links = [(p, u) for p, u in links if host(u).endswith(suffixes)]
    results = check(links, workers=args.workers, pause=args.pause, timeout=args.timeout)
    if args.json:
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump(results, fh, indent=1)
            fh.write("\n")
    print(report(results))
    return 1 if any(r["class"] in fail_on for r in results) else 0


if __name__ == "__main__":
    sys.exit(main())
