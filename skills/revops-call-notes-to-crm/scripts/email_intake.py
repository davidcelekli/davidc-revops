"""Email intake for call_notes.py: .eml files read as calls. Standard library only; nothing is executed or opened.

Each message becomes one note, dated by its Date header (the sender's own day), with only that message's new text:
quoted history ("> " lines, "On ... wrote:", Outlook and forwarded header blocks) and the signature after "-- " are
removed first. Messages are grouped into threads by Message-ID, In-Reply-To and References (a reply with no reply
headers joins the one thread with its subject). A thread is matched to one record by a `record_id:` line, a configured
header, or the participants' address domains; zero or several matches is a question, never a guess.

Attachments are never opened. PDF, DOCX and HTML files are saved under generated names (no part of the email's
filename is used), within a count and size limit, for revops-contract-extract to read.
"""

import email
import email.policy
import email.utils
import hashlib
import math
import os
import re
import unicodedata
from datetime import timezone
from html.parser import HTMLParser

MAX_ATTACHMENTS = 20  # per message [pack default]
MAX_ATTACHMENT_MB = 25  # per file [pack default]
SAVE_TYPES = {"application/pdf": "pdf", "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "docx",
              "text/html": "html"}
SAVE_EXTENSIONS = {".pdf": "pdf", ".docx": "docx", ".html": "html", ".htm": "html"}
MAGIC = {"pdf": b"%PDF-", "docx": b"PK\x03\x04"}
DOMAIN_COLUMNS = ("domain", "website", "web_site", "account_domain", "company_domain", "email_domain", "account_website",
                  "company_website", "domains")
EMAIL_KEYS = ("own_domains", "record_header", "domain_column", "max_attachments", "max_attachment_mb", "free_domains")
ADDRESS = re.compile(r"[A-Za-z0-9._%+'-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+")
SPELLED_ADDRESS = re.compile(r"([A-Za-z0-9._%+'-]+)\s*(?:\bat\b|\[at\]|\(at\))\s*([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+)", re.I)
# Free-mail, social and site-builder domains: anyone can have an address there, so they never identify an account
# [pack default]. Config email.free_domains adds to the list.
FREE_DOMAINS = ("gmail.com", "googlemail.com", "outlook.com", "hotmail.com", "live.com", "msn.com", "yahoo.com", "ymail.com",
                "icloud.com", "me.com", "mac.com", "aol.com", "proton.me", "protonmail.com", "gmx.com", "gmx.de", "gmx.net",
                "web.de", "mail.com", "zoho.com", "yandex.com", "yandex.ru", "mail.ru", "qq.com", "163.com", "126.com",
                "fastmail.com", "hey.com", "tutanota.com", "linkedin.com", "facebook.com", "instagram.com", "twitter.com", "x.com",
                "github.com", "youtube.com", "medium.com", "wordpress.com", "blogspot.com", "wixsite.com", "squarespace.com",
                "myshopify.com", "google.com", "sites.google.com")


def check_config(e):
    """None if config "email" is usable, else the problem."""
    if not isinstance(e, dict):
        return "email must be an object"
    unknown = [k for k in e if k not in EMAIL_KEYS]
    if unknown:
        return f"email: unknown keys {', '.join(unknown)}; use {', '.join(EMAIL_KEYS)}"
    if "own_domains" in e and (not isinstance(e["own_domains"], list) or not all(isinstance(d, str) and d.strip() for d in e["own_domains"])):
        return "email: own_domains must be a list of domains, e.g. [\"yourco.com\"]"
    for k in ("record_header", "domain_column"):
        if k in e and (not isinstance(e[k], str) or not e[k].strip()):
            return f"email: {k} must be non-empty text"
    for k in ("max_attachments", "max_attachment_mb"):
        if k in e and (isinstance(e[k], bool) or not isinstance(e[k], (int, float)) or not math.isfinite(e[k]) or e[k] < 0):
            return f"email: {k} must be a number, 0 or more"
    if "free_domains" in e and (not isinstance(e["free_domains"], list) or not all(isinstance(d, str) and d.strip() for d in e["free_domains"])):
        return "email: free_domains must be a list of domains"
    return None


# ---------- reading one message ----------

def _declarations(style):
    out = {}
    for decl in str(style or "").split(";"):
        if ":" in decl:
            k, v = decl.split(":", 1)
            out[k.strip().lower()] = re.sub(r"\s*!\s*important\s*$", "", v.strip().lower())
    return out


def _number(v):
    m = re.match(r"^\s*(-?\d*\.?\d+)\s*([a-z%]*)", v or "")
    return (float(m.group(1)), m.group(2)) if m else (None, "")


WHITE = re.compile(r"^(?:white|transparent|#fff(?:fff)?|rgba?\(\s*255\s*,\s*255\s*,\s*255\s*(?:,\s*[\d.]+\s*)?\)|rgba\([^)]*,\s*0(?:\.0+)?\s*\))$")


def hidden_style(style):
    """True when an inline or class style keeps text from a person reading the email: display none, visibility hidden,
    opacity 0, a font under 2px, zero height with overflow hidden, mso-hide, pushed off screen, or white or transparent
    text with no background of its own."""
    d = _declarations(style)
    if d.get("display") == "none" or d.get("visibility") in ("hidden", "collapse") or d.get("mso-hide") == "all":
        return True
    n, _ = _number(d.get("opacity"))
    if n is not None and n <= 0.05:
        return True
    n, unit = _number(d.get("font-size"))
    if n is not None and (n <= 0 or (unit in ("px", "pt", "") and n < 2)):
        return True
    for k in ("max-height", "height", "width", "max-width"):
        n, _ = _number(d.get(k))
        if n is not None and n <= 0 and (k.startswith("max") or d.get("overflow") == "hidden"):
            return True
    n, _ = _number(d.get("text-indent"))
    if n is not None and n <= -999:
        return True
    if d.get("position") in ("absolute", "fixed"):
        for k in ("left", "top", "right"):
            n, _ = _number(d.get(k))
            if n is not None and n <= -999:
                return True
    if WHITE.match(d.get("color", "")) and not (d.get("background") or d.get("background-color")):
        return True
    return False


def css_hidden(html):
    """(class names, ids) that <style> rules hide. A rule counts for the last simple selector of each selector."""
    classes, ids = set(), set()
    for css in re.findall(r"<style[^>]*>(.*?)</style\s*>", html or "", re.I | re.S):
        css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
        for sel, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css):
            if not hidden_style(body):
                continue
            for one in sel.split(","):
                last = re.split(r"[\s>+~]+", one.strip())[-1] if one.strip() else ""
                classes.update(c.lower() for c in re.findall(r"\.([A-Za-z0-9_-]+)", last))
                ids.update(i.lower() for i in re.findall(r"#([A-Za-z0-9_-]+)", last))
    return classes, ids


class _Text(HTMLParser):
    """HTML to text. Script, style and head are dropped, and so is quoted history: <blockquote>, Gmail's attribution
    line, Yahoo, Thunderbird and Apple quote blocks, and everything from Outlook's reply header (divRplyFwdMsg) to the
    end. Text a person can't see (see hidden_style, also through <style> class and id rules) is kept apart so the
    report can show it, and is never read. New text inside a Gmail quote block (an inline reply) is kept."""

    SKIP = {"script", "style", "head", "title", "template", "noscript"}
    BLOCK = {"p", "div", "br", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6", "table", "ul", "ol", "section", "article", "hr"}
    QUOTE_CLASS = re.compile(r"\b(gmail_attr|yahoo_quoted|moz-cite-prefix|AppleOriginalContents)\b", re.I)
    CUT_CLASS = re.compile(r"(divRplyFwdMsg|OutlookMessageHeader|appendonsend)", re.I)
    VOID = {"br", "hr", "img", "meta", "link", "input", "wbr", "col", "area", "base", "source"}

    def __init__(self, hidden_classes=(), hidden_ids=()):
        super().__init__(convert_charrefs=True)
        self.out, self.hidden, self.stack = [], [], []
        self.hidden_classes, self.hidden_ids, self.cut = set(hidden_classes), set(hidden_ids), False

    def _state(self):
        return (any(st == "skip" for _, st in self.stack), any(st == "hidden" for _, st in self.stack))

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "") for k, v in attrs}
        if tag in self.BLOCK:
            self.out.append("\n")
        if tag in self.VOID:
            return
        names = a.get("class", "") + " " + a.get("id", "")
        if self.CUT_CLASS.search(names):
            self.cut = True
        classes = set(a.get("class", "").lower().split())
        if tag in self.SKIP or tag == "blockquote" or self.QUOTE_CLASS.search(names):
            self.stack.append((tag, "skip"))
        elif ("hidden" in a or hidden_style(a.get("style", "")) or classes & self.hidden_classes
              or a.get("id", "").lower() in self.hidden_ids):
            self.stack.append((tag, "hidden"))
            self.hidden.append("")
        else:
            self.stack.append((tag, ""))

    def handle_endtag(self, tag):
        # Close back to the nearest open element of this tag; an end tag with no open match is ignored, so a stray
        # "</b>" can't end a hidden or quoted element early.
        if tag in self.VOID:
            return
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                break
        if tag in self.BLOCK:
            self.out.append("\n")

    def handle_data(self, data):
        skip, hidden = self._state()
        if skip or self.cut:
            return
        if hidden:
            self.hidden[-1] += data
        else:
            self.out.append(data)


def html_to_text(html):
    """(text, hidden texts)."""
    p = _Text(*css_hidden(html))
    try:
        p.feed(html)
        p.close()
    except Exception:  # a broken document still gives what was read so far
        pass
    text = re.sub(r"[ \t ]+", " ", "".join(p.out))
    text = "\n".join(l.strip() for l in text.splitlines())
    return re.sub(r"\n{3,}", "\n\n", text).strip(), [h.strip() for h in p.hidden if h.strip()]


def _content(part):
    try:
        return part.get_content()
    except (LookupError, UnicodeError, AssertionError, ValueError):
        data = part.get_payload(decode=True) or b""
        return data.decode("utf-8", "replace")


def _walk(part, found):
    """Leaf parts in order, without going into an attached email (message/rfc822 is a leaf here)."""
    if part.get_content_type() == "message/rfc822" or not part.is_multipart():
        found.append(part)
        return found
    for sub in part.iter_parts():
        _walk(sub, found)
    return found


def _is_attachment(part):
    return part.get_content_disposition() == "attachment" or bool(part.get_filename()) or part.get_content_type() == "message/rfc822"


def _ids(value):
    return re.findall(r"<([^<>\s]+)>", str(value or ""))


def parse_bytes(raw, name):
    msg = email.message_from_bytes(raw, policy=email.policy.default)

    def header(k):
        try:
            return str(msg.get(k, "") or "")
        except Exception:  # a malformed header is read as absent
            return ""

    from_name, from_addr = email.utils.parseaddr(header("From"))
    recips = [a for _, a in email.utils.getaddresses([header(k) for k in ("To", "Cc") if header(k)]) if "@" in a]
    try:
        date = email.utils.parsedate_to_datetime(header("Date")) if header("Date") else None
    except (TypeError, ValueError, IndexError):
        date = None
    body, source, hidden = "", "", []
    leaves = _walk(msg, [])
    plain = next((p for p in leaves if p.get_content_type() == "text/plain" and not _is_attachment(p)), None)
    html = next((p for p in leaves if p.get_content_type() == "text/html" and not _is_attachment(p)), None)
    alt_mismatch = False
    if html is not None:
        body, hidden = html_to_text(_content(html))
        source = "html"
    if plain is not None:
        text = _content(plain)
        # The plain part is read only when it says no more than the HTML a person sees; otherwise the plain part could
        # carry statements nobody was shown.
        if html is None or agrees(text, body):
            body, source = text, "plain"
        else:
            alt_mismatch = True
    refs = _ids(header("References")) + _ids(header("In-Reply-To"))
    return {"file": name, "subject": header("Subject"), "from_name": from_name, "from_addr": from_addr.strip().lower(),
            "recipients": [r.strip().lower() for r in recips], "date": date, "message_id": (_ids(header("Message-ID")) or [""])[0],
            "refs": list(dict.fromkeys(refs)), "reply_headers": bool(refs), "body": body.replace("\r\n", "\n"), "source": source,
            "alt_mismatch": alt_mismatch, "hidden": hidden, "headers": msg, "attachments": [p for p in leaves if _is_attachment(p)]}


def _tokens(text):
    t = unicodedata.normalize("NFKC", str(text or "")).lower()
    words = {w for w in re.findall(r"[a-z]{3,}", t)}
    numbers = {n.replace(",", "").rstrip(".") for n in re.findall(r"\d[\d,.]*", t)}
    return words, numbers


def agrees(plain, html_text):
    """The plain part's own text says nothing the visible HTML doesn't: every number in it is in the HTML, and 85% of
    its words are [pack default]."""
    pw, pn = _tokens(strip_quoted(plain)[0])
    hw, hn = _tokens(strip_quoted(html_text)[0])
    if not pn <= hn:
        return False
    return not pw or len(pw & hw) / len(pw) >= 0.85


def parse_file(path):
    with open(path, "rb") as fh:
        return parse_bytes(fh.read(), os.path.basename(path))


# ---------- quoted history ----------

# "On <date>, <name> wrote:" and its German, French, Spanish, Dutch and Italian forms. The line must hold a digit or
# an address (a date, a time, <name@x>), so "On budget, our CFO wrote:" in someone's own text is not one.
ATTRIBUTION = [re.compile(p, re.I) for p in (
    r"^\s*On\b.{0,200}\bwrote\s*:\s*$", r"^\s*Am\b.{0,200}\bschrieb\b.{0,120}:\s*$", r"^\s*Le\b.{0,200}\ba \u00e9crit\s*:\s*$",
    r"^\s*El\b.{0,200}\bescribi\u00f3\b.{0,120}:\s*$", r"^\s*Op\b.{0,200}\bschreef\b.{0,120}:\s*$",
    r"^\s*Il\b.{0,200}\bha scritto\s*:\s*$")]
ON_START = re.compile(r"^\s*(?:On|Am|Le|El|Op|Il)\s.{4,200}$", re.I)
WROTE_ALONE = re.compile(r"^\s*(?:wrote|schrieb|a \u00e9crit|escribi\u00f3|schreef|ha scritto)\b.{0,120}:\s*$", re.I)
CUT_AT = [re.compile(p, re.I) for p in (
    r"^\s*-{2,}\s*(?:Original Message|Urspr\u00fcngliche Nachricht|Message d'origine|Mensaje original|Messaggio originale|"
    r"Oorspronkelijk bericht|Originalmeddelande)\s*-{2,}\s*$",
    r"^\s*-{2,}\s*(?:Forwarded message|Weitergeleitete Nachricht|Message transf\u00e9r\u00e9|Mensaje reenviado|"
    r"Messaggio inoltrato|Doorgestuurd bericht)\s*-{2,}\s*$",
    r"^\s*Begin forwarded message:\s*$",
    r"^\s*_{10,}\s*$",  # Outlook's rule above the old message's headers
)]
FROM_WORDS = r"From|Von|De|Da|Van|Fr\u00e5n|Fra|Od"
HEADER_LINE = re.compile(r"^\s*(?:" + FROM_WORDS + r"|Sent|Date|To|Cc|Bcc|Subject|Gesendet|Datum|An|Betreff|Kopie|Envoy\u00e9|\u00c0|Objet|"
                         r"Enviado|Fecha|Para|Asunto|Inviato|Data|A|Oggetto|Verzonden|Aan|Onderwerp|Skickat|Till|\u00c4mne)\s*:", re.I)
FROM_LINE = re.compile(r"^\s*(?:" + FROM_WORDS + r")\s*:", re.I)


def _attribution(line, nxt):
    """1 or 2 (the line count) when an attribution line starts here, else 0."""
    if not re.search(r"\d|@|<", line):
        return 0
    if any(p.match(line) for p in ATTRIBUTION):
        return 1
    return 2 if ON_START.match(line) and WROTE_ALONE.match(nxt) else 0


def _cut_line(line):
    return any(p.match(line) for p in CUT_AT) or line.rstrip() == "--"


def _quoted_lines(lines):
    """Indexes of quoted lines: '>' lines, and lines right after one with no blank line between, which are a long
    quoted line the sender's client wrapped. New text between quotes counts only after a blank line."""
    out, inside = set(), False
    for n, line in enumerate(lines):
        if line.lstrip().startswith(">"):
            out.add(n)
            inside = True
        elif not line.strip():
            inside = False
        elif inside:
            out.add(n)
    return out


def _interleaved(rest):
    """New text after the first quoted line (before a cut): an inline or bottom-posted reply."""
    end = next((n for n, l in enumerate(rest) if _cut_line(l)), len(rest))
    rest = rest[:end]
    quoted = _quoted_lines(rest)
    if not quoted:
        return False
    first = min(quoted)
    return any(l.strip() and n not in quoted for n, l in enumerate(rest) if n > first)


def strip_quoted(text):
    """(the message's own new text, lines removed). Removes quoted lines ('>' lines and the wrapped lines right after
    them), an 'On ... wrote:' block (also when 'wrote:' wraps to the next line, and in German, French, Spanish, Dutch
    and Italian), Outlook and forwarded header blocks in those languages, and the signature after a '-- ' line. Each
    cut runs to the end of the message. When new text sits between or below quoted lines after an attribution line
    (an inline or bottom-posted reply), only that line and the quoted lines go."""
    lines = (text or "").replace("\r\n", "\n").split("\n")
    end, drop = len(lines), set()
    for i, line in enumerate(lines):
        nxt = lines[i + 1] if i + 1 < len(lines) else ""
        span = _attribution(line, nxt)
        if span:
            if _interleaved(lines[i + span:]):
                drop.update(range(i, i + span))
                continue
            end = i
        elif _cut_line(line):
            end = i
        elif FROM_LINE.match(line):
            following = [l for l in lines[i:i + 6] if HEADER_LINE.match(l)]
            if len(following) >= 3:
                end = i
        if end == i:
            break
    quoted = _quoted_lines([l for n, l in enumerate(lines[:end])])
    kept = [l.rstrip() for n, l in enumerate(lines[:end]) if n not in drop and n not in quoted]
    removed = len(drop) + len(quoted) + sum(1 for l in lines[end:] if l.strip())
    return re.sub(r"\n{3,}", "\n\n", "\n".join(kept)).strip(), removed


RECORD_LINE = re.compile(r"^[ \t]*record_id[ \t]*:[ \t]*(\S+)[ \t]*$", re.I | re.M)


# ---------- threads ----------

def norm_subject(s):
    s = re.sub(r"\s+", " ", str(s or "")).strip()
    while True:
        t = re.sub(r"^(?:re|fwd?|aw|sv|wg|antw)\s*(?:\[\d+\])?\s*:\s*", "", s, flags=re.I)
        if t == s:
            return s.lower()
        s = t


def _reply_subject(s):
    return bool(re.match(r"^\s*(?:re|fwd?|aw|sv|wg|antw)\s*(?:\[\d+\])?\s*:", str(s or ""), re.I))


def sort_key(m):
    """Date order, by the moment sent; a message with no readable date goes last, then by file name."""
    d = m.get("date")
    if d is None:
        return (1, 0.0, m["file"])
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return (0, d.timestamp(), m["file"])


def thread(msgs, own=()):
    """Lists of messages, each list one thread in date order, threads ordered by their first message. A reply with no
    reply headers joins a thread by subject only when its sender's domain is your own or already in that thread, so
    a subject can't carry a record to a stranger."""
    parent = {}

    def find(x):
        while parent.setdefault(x, x) != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        parent[find(a)] = find(b)

    for i, m in enumerate(msgs):
        node = ("m", i)
        find(node)
        for ref in ([m["message_id"]] if m["message_id"] else []) + m["refs"]:
            union(node, ("id", ref))
    groups = {}
    for i, m in enumerate(msgs):
        groups.setdefault(find(("m", i)), []).append(i)
    # A reply with no reply headers ("Re: ..." written by hand, or some forwards) joins the one thread with its subject.
    for i in sorted(range(len(msgs)), key=lambda i: sort_key(msgs[i])):
        m = msgs[i]
        if m["reply_headers"] or not _reply_subject(m["subject"]):
            continue
        mine = find(("m", i))
        if len(groups.get(mine, [])) > 1:
            continue
        others = {find(("m", j)) for j in range(len(msgs)) if find(("m", j)) != mine and norm_subject(msgs[j]["subject"]) == norm_subject(m["subject"])}
        if len(others) == 1:
            target = next(iter(others))
            known = {domain_of(a) for j in groups.get(target, []) for a in [msgs[j]["from_addr"]] + msgs[j]["recipients"]}
            sender = domain_of(m["from_addr"])
            if not (any(domain_matches(sender, o) for o in own) or any(domain_matches(sender, k) for k in known if k)):
                continue
            others.pop()
            groups[target] = groups.get(target, []) + groups.pop(mine, [])
            parent[mine] = target
    threads = [sorted((msgs[i] for i in idx), key=sort_key) for idx in groups.values()]
    return sorted(threads, key=lambda t: sort_key(t[0]))


# ---------- domains and records ----------

def site_domain(value):
    v = str(value or "").strip().lower()
    v = re.sub(r"^[a-z][a-z0-9+.-]*://", "", v)
    v = v.split("/")[0].split("?")[0].split("#")[0]
    v = v.rsplit("@", 1)[-1].split(":")[0].strip(".")
    return v[4:] if v.startswith("www.") else v


def domain_of(addr):
    return site_domain(addr.rsplit("@", 1)[-1]) if "@" in (addr or "") else ""


def domain_matches(domain, record_domain):
    """On a label boundary: mail.example.com matches example.com; notexample.com does not."""
    d, r = (domain or "").lower().strip("."), (record_domain or "").lower().strip(".")
    return bool(d and r) and (d == r or d.endswith("." + r))


def free_domain(domain, extra=()):
    return any(domain_matches(domain, f) for f in tuple(FREE_DOMAINS) + tuple(site_domain(x) for x in extra))


def display_name_address(name, addr):
    """An email address shown in the display name that isn't the real sender's: display names can say anything.
    Full-width characters are folded first (ceo＠x.com), and a spelled-out "ceo at x.com" counts too."""
    text = unicodedata.normalize("NFKC", name or "")
    found = ADDRESS.findall(text) + [f"{a}@{b}" for a, b in SPELLED_ADDRESS.findall(text)]
    for f in found:
        if f.lower() != (addr or "").lower():
            return f
    return None


def party(addr, own, record_domains):
    """'us' (your own domains), 'buyer' (the record's account domains) or 'unknown party' (anyone else)."""
    d = domain_of(addr)
    if any(domain_matches(d, o) for o in own):
        return "us"
    if any(domain_matches(d, r) for r in record_domains):
        return "buyer"
    return "unknown party"


def match_record(msgs, own_texts, records, ecfg, answer=None, ignored=None):
    """(record_id or None, how, candidates). records: [{id, domains}]. A record_id line or the configured header
    counts only from a sender on your own domains; others go to `ignored`. Free-mail and social domains never match."""
    known = {r["id"] for r in records}
    if answer:
        return answer, "your answer", [answer]
    own = [site_domain(d) for d in ecfg.get("own_domains") or []]
    free = ecfg.get("free_domains") or ()
    explicit = []
    for m in msgs:
        found = [(rid, "record_id line") for rid in RECORD_LINE.findall(own_texts.get(m["file"], ""))]
        h = ecfg.get("record_header")
        if h:
            v = str(m["headers"].get(h, "") or "").strip()
            if v:
                found.append((v, f"header {h}"))
        if any(domain_matches(domain_of(m["from_addr"]), o) for o in own):
            explicit += found
        elif ignored is not None:
            ignored += [{"file": m["file"], "from": m["from_addr"], "record_id": rid, "how": how} for rid, how in found]
    def usable(d):
        return d and not any(domain_matches(d, o) for o in own) and not free_domain(d, free)
    domains = sorted({domain_of(a) for m in msgs for a in [m["from_addr"]] + m["recipients"] if usable(domain_of(a))})
    senders = {domain_of(m["from_addr"]) for m in msgs}
    hits = [r for r in records if any(domain_matches(d, rd) for d in domains for rd in r["domains"] if usable(rd))]
    by_domain = sorted({r["id"] for r in hits})
    ids = sorted({rid for rid, _ in explicit})
    if len(ids) > 1:
        return None, "several record IDs in the thread", ids
    if ids:
        rid, how = ids[0], next(h for r, h in explicit if r == ids[0])
        if len(by_domain) == 1 and by_domain[0] != rid and rid in known:
            return None, f"the {how} and the domain disagree", sorted({rid, by_domain[0]})
        return rid, how, [rid]
    if len(by_domain) == 1:
        rec = hits[0]
        by_sender = any(domain_matches(d, rd) for d in senders for rd in rec["domains"] if usable(rd))
        return by_domain[0], "domain" if by_sender else "domain (recipients only)", by_domain
    return None, ("several records share the domain" if by_domain else "no record matches"), by_domain


def records_with_domains(path, id_header, ecfg):
    """[{id, domains}] from the CSV export's domain or website column, or [] when it has none."""
    import csv
    try:
        with open(path, newline="", encoding="utf-8-sig") as fh:
            rows = list(csv.reader(fh))
    except OSError:
        return [], None
    if not rows:
        return [], None
    head = rows[0]
    norm = [re.sub(r"[^a-z0-9]+", "_", h.strip().lower()).strip("_") for h in head]
    want = ecfg.get("domain_column")
    col = None
    if want:
        col = next((i for i, h in enumerate(head) if h.strip().lower() == want.strip().lower()), None)
    else:
        col = next((norm.index(a) for a in DOMAIN_COLUMNS if a in norm), None)
    if col is None or id_header not in head:
        return [], None
    i = head.index(id_header)
    out = []
    for r in rows[1:]:
        if i >= len(r) or col >= len(r) or not r[i].strip():
            continue
        out.append({"id": r[i].strip(), "domains": [site_domain(x) for x in re.split(r"[;,\s]+", r[col]) if site_domain(x)]})
    return out, head[col]


# ---------- attachments ----------

def safe_name(call_id, index, _original, kind):
    """A generated name: the call id, a short hash of it (so "a b" and "a.b" never share a name), the attachment's
    position and an allowed extension. Nothing from the email's own filename is used, so no path, drive letter or
    '..' can reach the disk."""
    stem = re.sub(r"[^A-Za-z0-9_-]+", "-", call_id).strip("-") or "email"
    tag = hashlib.sha256(call_id.encode("utf-8")).hexdigest()[:6]
    return f"{stem}-{tag}-{index}.{kind}"


def _shown(name):
    """The email's filename for the report only: control and format characters removed, shortened."""
    s = "".join(ch for ch in str(name or "") if unicodedata.category(ch)[0] != "C")
    return (s[:80] + "...") if len(s) > 80 else s


def save_attachments(msg, call_id, out_dir, max_count=MAX_ATTACHMENTS, max_bytes=MAX_ATTACHMENT_MB * 1024 * 1024):
    """Save PDF, DOCX and HTML attachments to <out>/attachments/ under generated names; skip everything else.
    Returns one item per attachment: index, name (as the email gives it, for display), type, bytes, saved_as, reason."""
    items, saved = [], 0
    folder = os.path.join(out_dir, "attachments")
    for n, part in enumerate(msg["attachments"], 1):
        try:
            raw_name = part.get_filename() or ""
        except Exception:
            raw_name = ""
        ctype = part.get_content_type()
        item = {"index": n, "name": _shown(raw_name), "type": ctype, "bytes": None, "saved_as": None, "reason": ""}
        items.append(item)
        if ctype == "message/rfc822":
            item["reason"] = "an attached email: not opened"
            continue
        ext = os.path.splitext(re.split(r"[\\/]", raw_name)[-1].lower())[1]
        kind = SAVE_TYPES.get(ctype) or (SAVE_EXTENSIONS.get(ext) if ctype in ("application/octet-stream", "") else None)
        if not kind:
            item["reason"] = f"type {ctype} is not saved (only PDF, DOCX and HTML)"
            continue
        encoded = part.get_payload() if isinstance(part.get_payload(), str) else ""
        estimate = len(encoded) * 3 // 4 if part.get("Content-Transfer-Encoding", "").strip().lower() == "base64" else len(encoded)
        if estimate > max_bytes:
            item["reason"] = f"over the size limit ({max_bytes:,} bytes)"
            continue
        data = part.get_payload(decode=True) or b""
        item["bytes"] = len(data)
        if len(data) > max_bytes:
            item["reason"] = f"over the size limit ({max_bytes:,} bytes)"
            continue
        if kind in MAGIC and not data.startswith(MAGIC[kind]):
            item["reason"] = f"its content doesn't look like a {kind.upper()} file"
            continue
        if saved >= max_count:
            item["reason"] = f"over the limit of {max_count} saved attachments per message"
            continue
        name = safe_name(call_id, n, raw_name, kind)
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, name)
        if os.path.dirname(os.path.realpath(path)) != os.path.realpath(folder):
            item["reason"] = "refused: the name would leave the attachments folder"
            continue
        if os.path.lexists(path):
            # Never overwrite: the same bytes (a re-run into the same folder) count as saved; anything else is refused.
            same = os.path.isfile(path) and not os.path.islink(path) and open(path, "rb").read() == data
            if not same:
                item["reason"] = f"a different file named {name} already exists in attachments/, so this one was not saved over it"
                continue
        else:
            with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644), "wb") as fh:
                fh.write(data)
        saved += 1
        item["saved_as"] = f"attachments/{name}"
    return items


def doc_extract_command(saved_as):
    stem = os.path.splitext(saved_as)[0]
    return f"node scripts/parse.ts --in <out>/{saved_as} --out <out>/{stem}-extract/"
