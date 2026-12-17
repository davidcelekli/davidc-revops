"""Read CRM field values from a call note or transcript, and check every value against the sentence it quotes.

Standard library only, deterministic, no network. Ported from the browser demo's rules (call notes to CRM),
so both read a note the same way. The agent running the skill is the AI: where a rule needs judgement (two
people in one sentence, a raw transcript), the script lists the question, the agent answers with a value and the
exact words it came from, and check() verifies that answer like any other.

Statuses: change (shown as Update: the words state it), review (Check: a person should confirm), same (No change:
the record already says so), dropped (held back: the quote does not support the value), empty (not stated).
"""

import datetime as dt
import math
import re

FIELDS = [
    ("stage", "Stage"),
    ("close_date", "Close date"),
    ("amount", "Amount (yearly)"),
    ("economic_buyer", "Economic buyer"),
    ("champion", "Champion"),
    ("next_step", "Next step"),
    ("next_step_date", "Next step date"),
    ("competitor", "Competitor"),
]
FIELD_KEYS = [k for k, _ in FIELDS]

MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
MONTH = r"(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
DAY_NAME = r"(?:mon|tues|wednes|thurs|fri|satur|sun)day"
I = re.I


def js_round(x):
    return int(math.floor(x + 0.5))


# ---------- sentences ----------

# Reps often start sentences in lower case, so any full stop ends one, except after a short abbreviation.
ABBREV = re.compile(r"\b(?:vs|inc|ltd|co|corp|approx|est|etc|e\.g|i\.e|mr|ms|mrs|dr|st|no|jan|feb|mar|apr|jun|jul|aug|sep|sept|oct|nov|dec)\.\Z", I)


def sentences(note):
    """Sentences, and each line of a bulleted note on its own."""
    out = []
    for line in re.split(r"\n+", note or ""):
        line = re.sub(r"^\s*(?:[-*•]|\d+[.)])\s+", "", line, count=1)
        parts = []
        for piece in re.split(r"(?<=[.!?])\s+(?=[A-Za-z\"(])", line):
            if parts and ABBREV.search(parts[-1]):
                parts[-1] += " " + piece
            else:
                parts.append(piece)
        out.extend(parts)
    return [s.strip() for s in out if s.strip()]


# "If they sign by Dec 20 ..." or "could be $40k": stated as a possibility, so a person should look.
MAYBE = re.compile(r"\b(?:if|unless|could|might|maybe|possibly|hopefully|hoping)\b", I)
NEGATED = re.compile(r"\b(?:not|never|no longer|unless|until|if|once)\b|n't\b", I)
PLAIN_NEGATION = re.compile(r"\b(?:not|never|no longer)\b|n't\b", I)


def add_days(iso, days):
    return (dt.date.fromisoformat(iso) + dt.timedelta(days=days)).isoformat()


# ---------- dates ----------

# A date that marks when something else starts or ends ("their fiscal year starts Feb 1") is not the one asked for.
NOT_THE_DATE = re.compile(r"\b(?:starts?|begins?|until|from|after|frozen|leave|back on)\s+(?:on\s+)?\Z", I)
RE_MONTH_DAY = re.compile(r"\b" + MONTH + r"\.?\s+(\d{1,2})(?:st|nd|rd|th)?\b(?:,?\s+(20\d\d)\b)?", I)
RE_DAY_MONTH = re.compile(r"\b(\d{1,2})(?:st|nd|rd|th)?\s+(?:of\s+)?" + MONTH + r"\b\.?(?:,?\s+(20\d\d)\b)?", I)
RE_SLASH = re.compile(r"(?<![\d/$])\b(1[0-2]|0?[1-9])/(3[01]|[12]\d|0?[1-9])\b(?![\d/])")
RE_RELATIVE = re.compile(r"\b(today|tomorrow|this morning|this afternoon)\b", I)


def dates_in(sentence, call_date):
    """Every date a sentence states, as YYYY-MM-DD. A month earlier than the call means next year."""
    year, call_month, call_day = (int(x) for x in call_date.split("-"))
    found = []

    def push(month, day, stated, m):
        if day < 1 or day > 31:
            return
        later = month > call_month or (month == call_month and day >= call_day)
        y = int(stated) if stated else (year if later else year + 1)
        found.append({"iso": f"{y}-{month:02d}-{day:02d}", "at": m.start(), "text": m.group(0)})

    for m in RE_MONTH_DAY.finditer(sentence):
        push(MONTHS.index(m.group(1)[:3].lower()) + 1, int(m.group(2)), m.group(3), m)
    for m in RE_DAY_MONTH.finditer(sentence):
        push(MONTHS.index(m.group(2)[:3].lower()) + 1, int(m.group(1)), m.group(3), m)
    # "11/20" or "2/26": month first, as US reps write it.
    for m in RE_SLASH.finditer(sentence):
        month, day = int(m.group(1)), int(m.group(2))
        later = month > call_month or (month == call_month and day >= call_day)
        found.append({"iso": f"{year if later else year + 1}-{month:02d}-{day:02d}", "at": m.start(), "text": m.group(0)})
    for m in RE_RELATIVE.finditer(sentence):
        found.append({"iso": add_days(call_date, 1) if m.group(1).lower() == "tomorrow" else call_date,
                      "at": m.start(), "text": m.group(0)})
    keep = [d for d in found if not NOT_THE_DATE.search(sentence[max(0, d["at"] - 24):d["at"]])]
    return sorted(keep, key=lambda d: d["at"])


# A$, C$, US$ ...: the prefixed dollar signs the renewals skill reads. Any other letters glued to $ (ZZ$5) are no amount.
PREFIXED_DOLLAR = re.compile(r"(?<![A-Za-z])(?:AU|CA|US|NZ|HK|SG|MX|A|C|S|R)\$", I)


def dollars(text):
    """text with every known prefixed dollar (A$, US$ ...) written as a plain $, so the cues before it still read."""
    return PREFIXED_DOLLAR.sub("$", text)


def glued(s, start):
    """True when one or two letters sit right before the figure at start: an unknown prefix such as ZZ$. A longer
    run (AUD$48,000) is a currency code and reads as before."""
    m = re.search(r"(?<![A-Za-z])[A-Za-z]{1,2}\Z", s[:start])
    return m is not None


def parse_money(text):
    m = re.fullmatch(r"\$\s?(\d[\d,]*(?:\.\d+)?)\s?([km])?", dollars(text.strip()), I)
    if not m:
        return None
    scale = (1e3 if m.group(2).lower() == "k" else 1e6) if m.group(2) else 1
    return js_round(float(m.group(1).replace(",", "")) * scale)


# ---------- one rule per field ----------

RE_MOVE = re.compile(r"\b(?:move|moves|moved|moving|update|updating)\b(?:\s+(?:this|it|the deal|the opp(?:ortunity)?|them))?\s+(?:to|into)\s+(?:the\s+|a\s+)?(?:formal\s+)?([a-z]+(?:\s+[a-z]+)?)", I)
# A stage move in other words: "move back to discovery", "go back to demo", "advance them to negotiation",
# "reverting the deal to discovery". Read only when the words name one of your stages; never asked about.
_OBJ = r"(?:\s+(?:this|it|the deal|the opp(?:ortunity)?|them|this one))?"
RE_RESTAGE = re.compile(r"\b(?:(?:move|moves|moved|moving|put|putting|push|pushed|pushing|take|taking|bring|bringing)" + _OBJ +
                        r"\s+back|(?:go|goes|going|went|gone|get|gets|getting|got)\s+back|"
                        r"(?:advance|advances|advanced|advancing|progress|progresses|progressed|progressing|revert|"
                        r"reverts|reverted|reverting|return|returns|returned|returning|bump|bumps|bumped|bumping)" + _OBJ +
                        r"(?:\s+back)?)\s+(?:to|into)\s+(?:the\s+|a\s+)?([a-z]+(?:\s+[a-z]+)?)", I)
RE_MARK = re.compile(r"\bmark(?:s|ed|ing)?\b(?:\s+(?:this|it|the deal|them))?\s+(?:as\s+)?([a-z]+(?:\s+[a-z]+)?)", I)
RE_NOW = re.compile(r"\b(?:(?:is |are )?now in|we're in|we are in|it's in)(?: the)?\s+([a-z]+(?:\s+[a-z]+)?)", I)
RE_WON = re.compile(r"\b(?:signed|closed)\s+(?:today|this (?:morning|afternoon)|yesterday)\b|\b(?:contract|deal|order form)\s+(?:was\s+|is\s+|got\s+)?signed\b(?!\s+by\b)|\bsigned the (?:order form|contract|agreement|paperwork|msa)\b(?!\s+by\b)|\bwe(?:'ve| have)? won\b", I)
RE_LOST = re.compile(r"\bwe(?:'ve| have)? lost (?:it|the deal|this one|to\b)|\blost the deal\b|\bclosing (?:this|it) (?:one )?out\b", I)
RE_WENT_WITH = re.compile(r"\b(?:went|gone|going) with (?!us\b)(?:the\s+)?[A-Z]")


def won_stage(stages, meanings=None):
    meanings = meanings or {}
    return next((s for s in stages if meanings.get(s) == "won"), None) or next((s for s in stages if re.search("won", s, I)), None)


def lost_stage(stages, meanings=None):
    meanings = meanings or {}
    return next((s for s in stages if meanings.get(s) == "lost"), None) or next((s for s in stages if re.search("lost", s, I)), None)


NOT_A_STAGE = set("the a an it this that them next our their your his her friday monday tuesday wednesday thursday saturday sunday "
                  "tomorrow today week month quarter january february march april may june july august september october "
                  "november december".split())


def bare_stage(name):
    """A stage name without its numbering: "3 - Proposal", "Stage 3: Proposal", "03. Proposal" -> "proposal"."""
    return re.sub(r"^\s*(?:stage\s*)?\d+\s*[-.:)]*\s*", "", name.lower()).strip() or name.lower()


def stage_rule(lst, stages, meanings=None):
    def find(text, loose=False):
        hit = next((one for one in stages if text.lower().startswith(bare_stage(one))), None)
        if hit:
            return hit
        # "move to negotiation" with a stage called "Negotiation/Review": the first word, if only one stage has it.
        first = text.lower().split()[0]
        same = [one for one in stages if re.split(r"[\s/:-]+", bare_stage(one))[0] == first]
        if len(same) == 1:
            return same[0]
        # "move to proposal" with "Proposal Sent" or "Solution Demo": after an explicit move verb only, any word of
        # one stage only; never a closed stage this way ("won", "lost", "closed" have their own rules)
        if not loose or first in NOT_A_STAGE or first in ("closed", "stage", "won", "lost"):
            return None
        same = [one for one in stages if first in re.split(r"[\s/:-]+", bare_stage(one))]
        return same[0] if len(same) == 1 else None

    won, lost = won_stage(stages, meanings), lost_stage(stages, meanings)
    unknown = None
    for s in lst:
        move, mark, now, re_ = RE_MOVE.search(s), RE_MARK.search(s), RE_NOW.search(s), RE_RESTAGE.search(s)
        strict = ((move and find(move.group(1))) or (re_ and find(re_.group(1)))
                  or (mark and find(mark.group(1))) or (now and find(now.group(1))))
        named = strict or (move and find(move.group(1), True)) or (re_ and find(re_.group(1), True))
        if NEGATED.search(s):
            continue  # "not moving to negotiation until ...", "they haven't signed yet"
        if named and not strict:
            word = ((move and find(move.group(1), True)) and move.group(1) or re_.group(1)).split()[0]
            return {"value": named, "quote": s,
                    "doubt": f'Read "{word}" as {named}, the only stage with that word; check this is the stage meant.'}
        if named:
            return {"value": named, "quote": s}
        if move and not unknown and move.group(1).lower().split()[0] not in NOT_A_STAGE:
            unknown = {"value": "", "quote": s, "ask": move.group(1)}
        # Anything else that sounds like a win or a loss is only a suggestion.
        if RE_WON.search(s):
            return {"value": won, "quote": s, "doubt": "Read as a win from the wording; check the contract is signed."}
        if RE_LOST.search(s) or RE_WENT_WITH.search(s):
            return {"value": lost, "quote": s, "doubt": "Read as a loss from the wording; check the deal is lost."}
    # A move to a stage the CRM doesn't have ("move to proposal" when the stages are Prospecting ... Negotiation/Review)
    # is a question, never a guess.
    return unknown


API_BYPASS = "OPP-004/005; API writes bypass pipeline rules, so a person confirms this move before it is written."


def stage_jump(current, new, stages, meanings=None, ordered=True):
    """Why a stage move needs a person, else None. `stages` is the user's list in pipeline order. From the wiki's
    validation-rule catalogue: OPP-004 stages can't be skipped (more than one step forward), OPP-005 closed won is
    locked; the stage definitions let closed lost be entered from any stage. A move back is checked too (HubSpot and
    Salesforce sample rules block moving backwards). CRM pipeline rules don't stop an API write, so this does."""
    meanings = meanings or {}

    def mean(s):
        return meanings.get(s) or ("won" if s == won_stage(stages, meanings) else "lost" if s == lost_stage(stages, meanings) else "open")

    cur = next((s for s in stages if plain(s) == plain(current)), None)
    to = next((s for s in stages if plain(s) == plain(new)), None)
    if to is None or (cur is not None and cur == to):
        return None
    if mean(to) == "lost" and mean(cur or "") != "won":
        return None  # closed lost: from any open stage
    if not ordered:
        return f"The stage order isn't known, so a skip or a backward move can't be ruled out. {API_BYPASS}"
    if cur is None:
        return f"The current stage is blank or not one of your stages, so the move to {to} can't be checked for a skip. {API_BYPASS}"
    if mean(cur) == "won":
        return f"OPP-005: {cur} is closed won, and a closed-won deal is locked. {API_BYPASS}"
    opens = [s for s in stages if mean(s) == "open"]
    if mean(cur) == "lost":
        return f"{cur} is closed lost; reopening it moves a lost deal back to an open stage. {API_BYPASS}"
    i = opens.index(cur)
    j = len(opens) if mean(to) == "won" else opens.index(to)
    if j < i:
        return f"A backward move from {cur} to {to}. {API_BYPASS}"
    if j - i > 1:
        return f"OPP-004: the move from {cur} to {to} skips {', '.join(opens[i + 1:j])}. {API_BYPASS}"
    return None


RE_MONEY = re.compile(r"\$\s?\d[\d,]*(?:\.\d+)?\s?[kKmM]?\b|(?<![\d$.,/])\b\d{1,3}(?:,\d{3})+\b|(?<![\d$.,/])\b\d+(?:\.\d+)?[kK]\b")
RE_YEARLY_AFTER = re.compile(r"^\s*(?:(?:a|per|/)\s*(?:year|yr)\b|annual(?:ly)?\b|arr\b|acv\b)")
RE_TOTAL_BEFORE = re.compile(r"\btotal\b[^$\d]{0,24}\Z")
RE_TOTAL_AFTER = re.compile(r"^\s*(?:total|in total|over (?:the )?(?:term|\d+ years))\b")
RE_YEARLY_BEFORE = re.compile(r"\b(?:annual|yearly)\s+(?:price|value|cost|fee|contract value|amount)(?:\s+(?:would be|will be|is|of))?[\s:]+\Z")
RE_VALUE_BEFORE = re.compile(r"(?:contract value|final value|total value|value)\s+(?:is\s+)?\Z|\b(?:stays|stay|is|comes to|takes it)\s+(?:at\s+|to\s+)?\Z")
# A list price, a budget, a threshold or what someone else charges is never the deal amount.
RE_NOT_AMOUNT_BEFORE = re.compile(r"\b(?:over|under|above|below|budget(?: is)?(?: of)?(?: around| about| roughly)?|approved up to|up to|list|off|cost them|cost|paid|spent|quoted|quoted them|quoted us|offered them|paying|pay|pays)\s+(?:the\s+)?(?:[a-z]+\s+)?\Z")
RE_NOT_AMOUNT_AFTER = re.compile(r"^\s*(?:list|off)\b")
# "List price is $90,000 a year", "the budget they have is $90k": named as something other than the deal's price.
RE_NOT_AMOUNT_NAMED = re.compile(r"\b(?:list(?: price)?|budget|rate card|sticker price|msrp)\b[^$\d.;,]{0,20}\Z")
# Amount is the yearly recurring value: a figure per month, quarter, seat or user, a one-time fee (setup,
# implementation, services) or expected usage on top of a commitment is never it (wiki gtm-data-dictionary: Amount is
# annual recurring value, one-time kept apart; data-model: ARR excludes one-off fees).
RE_NOT_YEARLY_AFTER = re.compile(r"^\s*(?:(?:a|an|per|/|each|every)\s*(?:month|mo|quarter|qtr|week|wk|day|seat|user|licen[cs]e|"
                                 r"head|unit|transaction|api call|call)s?\b|monthly\b|quarterly\b|weekly\b|mrr\b|"
                                 r"(?:of|in) (?:usage|overage|consumption)\b|on top of\b)")
RE_ONE_TIME_BEFORE = re.compile(r"\b(?:one[- ]time|one[- ]off|setup|set-up|implementation|onboarding|(?:professional )?services|"
                                r"consulting|training|installation|usage|overage|consumption|expected to run|on top of)\b[^$\d.;]{0,40}\Z")
RE_ONE_TIME_AFTER = re.compile(r"^\s*(?:(?:one[- ]time|one[- ]off|setup|set-up|implementation|onboarding|services|consulting|"
                               r"training|installation|usage|overage)\b|on top of\b)")


def not_yearly(before, after):
    """Why a figure is not the yearly amount (a unit after it, or a one-time or usage cue around it), else ''."""
    if RE_NOT_YEARLY_AFTER.search(after):
        return "unit"
    if not RE_YEARLY_AFTER.search(after) and (RE_ONE_TIME_BEFORE.search(before) or RE_ONE_TIME_AFTER.search(after)):
        return "one-time"
    return ""


def amount_points(s, start, end, text):
    """Score one figure in a sentence as the yearly deal amount. Above zero: it reads as the yearly amount."""
    before, after = s[:start].lower(), s[end:].lower()
    # "quoted us €971,000": a currency sign the figure doesn't carry still belongs to it, not to the words before.
    before = re.sub(r"[€£¥₩₹₺₽]\s?\Z", "", before)
    yearly = bool(RE_YEARLY_AFTER.search(after))
    if not text.startswith("$") and not yearly:
        return None
    if not_yearly(before, after):
        return None
    points = 3 if yearly else 0
    # A total over several years is not the yearly value.
    if RE_TOTAL_BEFORE.search(before) or RE_TOTAL_AFTER.search(after):
        points -= 4
    if RE_YEARLY_BEFORE.search(before):
        points += 3
    if RE_VALUE_BEFORE.search(before):
        points += 2
    if re.search(r"\bfrom\s+\Z", before) and re.match(r"\s*to\s+\$", after):
        points -= 3  # "from $30k to $55k": the old figure
    if re.search(r"\bfrom\s+\$\S+\s+to\s+\Z", before):
        points += 3  # ... and the new one
    if RE_NOT_AMOUNT_BEFORE.search(before) or RE_NOT_AMOUNT_AFTER.search(after) or RE_NOT_AMOUNT_NAMED.search(before):
        points -= 5
    return points


def amount_rule(lst, rivals):
    best = None
    for quote in lst:
        s = dollars(quote)
        for m in RE_MONEY.finditer(s):
            text = m.group(0)
            if glued(s, m.start()):
                continue
            n = parse_money(text if text.startswith("$") else "$" + text)
            if n is None:
                continue
            points = amount_points(s, m.start(), m.end(), text)
            if points is None:
                continue
            if points > 0 and (best is None or points > best["points"]):
                best = {"points": points, "value": str(n), "quote": quote}
    if not best:
        return None
    rival = next((r for r in rivals if r and re.search(r"\b" + re.escape(r) + r"\b", best["quote"], I)), None)
    doubt = (f"The sentence also names {rival}; check this is your price." if rival
             else "Stated as a possibility; check the amount." if MAYBE.search(best["quote"]) else "")
    return {"value": best["value"], "quote": best["quote"], "doubt": doubt}


CLOSE_CUE = re.compile(r"\b(?:close|closing|closes|sign|signs|signing|signed|signature|decision|on track for)\b", I)


def close_date_rule(lst, call_date):
    for s in lst:
        if not CLOSE_CUE.search(s) or re.search(r"\bnext step\b", s, I):
            continue
        dates = dates_in(s, call_date)
        if not dates:
            continue
        date = dates[-1]
        if date["iso"] == call_date and not re.search(r"\b(?:signed|closed)\b", s, I):
            continue
        return {"value": date["iso"], "quote": s, "doubt": "Stated as a possibility; check the date." if MAYBE.search(s) else ""}
    return None


STEP_CUE = re.compile(r"\bnext step\b|\bkick-?off\b|\b(?:i|we|they)'ll\b|\bbooked\b|\b(?:is |are )?(?:set|scheduled|planned) for\b|\bfollow(?: |-)up with\b|\b(?:sending|will send|pencil(?:ing)? in|scheduled|booked)\b|\b(?:want|wants|asked for|requested)\s+(?:a|an)\s+(?:demo|call|meeting|review|trial|workshop)\b", I)
RE_STEP_TAIL = re.compile(r"[\s,]*(?:\b(?:by|on|for)\s+)?(?:(?:next\s+)?" + DAY_NAME + r",?\s*)?(?:tomorrow,?\s*)?(?:" + MONTH +
                          r"\.?\s+\d{1,2}(?:st|nd|rd|th)?|\d{1,2}(?:st|nd|rd|th)?\s+" + MONTH + r")?[.!]*\Z", I)


def next_step_rule(lst, call_date):
    s = next((one for one in lst if re.search(r"\bnext step\b", one, I)), None) or next((one for one in lst if STEP_CUE.search(one)), None)
    if not s:
        return {}
    text = re.sub(r"^.*?\bnext step(?:\s+is)?\s*[:\-–]?\s*", "", s, count=1, flags=I)
    text = re.sub(r"^for\s+(?:us|them|me|[A-Z][a-z]+)\s+to\s+", "", text, count=1)
    text = re.sub(r",\s*(?:so|which|because|with)\b.*\Z", "", text, count=1, flags=I)
    text = RE_STEP_TAIL.sub("", text, count=1).strip()
    text = text[:1].upper() + text[1:]
    dates = [d for d in dates_in(s, call_date) if d["iso"] != call_date]
    return {"next_step": {"value": text, "quote": s} if text else None,
            "next_step_date": {"value": dates[-1]["iso"], "quote": s} if dates else None}


VENDOR_CUE = re.compile(r"\b(?:looking at|also looking at|comparing us (?:with|to|against)|compared us (?:with|to)|also considering|evaluating|up against|competing with|shortlisted|down to us and|between us and)\s+((?:[A-Z][\w-]+)(?:\s+[A-Z][\w-]+)?)")
VENDOR_FIRST = re.compile(r"\b([A-Z][\w-]+)\s+(?:quoted (?:them|us)|is also bidding|is still in the running|came in (?:lower|cheaper|under))")


def competitor_rule(lst):
    for s in lst:
        m = VENDOR_CUE.search(s) or VENDOR_FIRST.search(s)
        if m:
            return {"value": m.group(1), "quote": s}
    return None


# ---------- people: who signs, and who pushes for us ----------

NOT_NAMES = set(("the their they they're she he his her hers our we i you it its next call good bad news final legal mark moving move "
                 "intro demo discovery proposal negotiation closed won lost procurement kickoff signed signing close pricing price mostly too budget also "
                 "no replacement update follow-up check-in today tomorrow ceo cfo cro coo vp head finance sales ops operations revops it engineering marketing "
                 # Contractions start many spoken sentences in a transcript; none is a name.
                 "i've i'm i'll i'd we're we've we'll let's that's it's there's yes yeah okay ok great thanks perfect sure got hi hello").split())
DAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
RE_CAPS = re.compile(r"\b[A-Z][a-z'’-]+(?:\s+[A-Z][a-z'’-]+)*(?![A-Za-z])")
RE_COMPANY_BEFORE = re.compile(r"\b(?:joined|joins|used us|used it|worked|works|working|came over)\s+(?:at|from)\s+\Z", I)


def people_in(sentence, excluded, note=None):
    """Runs of capitalised words that are not the account, a vendor, a month or a common word."""
    note = sentence if note is None else note
    people = []
    for m in RE_CAPS.finditer(sentence):
        # "used us at Fennel Foods", "joined from Fennel Foods": a company, not a person.
        if RE_COMPANY_BEFORE.search(sentence[max(0, m.start() - 30):m.start()]):
            continue
        run = []
        for word in m.group(0).split():
            low = re.sub(r"['’]s\Z", "", word.lower())
            if low in NOT_NAMES or low in excluded or low in DAYS:
                if run:
                    people.append({"name": " ".join(run), "at": m.start()})
                run = []
            else:
                run.append(word)
        if run:
            people.append({"name": " ".join(run), "at": m.start()})

    def keep(p):
        if " " in p["name"]:
            return True
        if re.fullmatch(MONTH, p["name"], I):  # a lone month ("Nov") is not a person; "Jun Park" is
            return False
        if p["at"] > 0:
            return True
        again = len(re.findall(r"\b" + re.escape(p["name"]) + r"\b", note)) > 1
        # "Marcus is pushing for us": a first word followed by what a person does is a name.
        acts = re.match(r"[A-Z][a-z'’-]+\s+(?:is|was|has|had|says|said|will|wants|signs|pushes|owns|approves|decides|signed|called)\b", sentence)
        return again or bool(acts) or bool(re.match(r"[A-Z][a-z'’-]+\s*[(,]", sentence))

    return [p for p in people if keep(p)]


def full_name(name, everyone):
    """'Dana' becomes 'Dana Ortiz' when the note gives the full name somewhere."""
    if " " in name:
        return name
    return next((p for p in everyone if p.startswith(name + " ")), name)


ROLES = {
    "economic_buyer": re.compile(r"\b(?:signs\b|signer\b|signed by\b|final (?:decision|say|sign-off|signoff)|budget owner|owns the budget|make the call|makes the call|decides\b|decision maker|approves\b|approve\b|sign-?off\b|signs off\b)", I),
    "champion": re.compile(r"\b(?:champion(?:s|ing)?|pushing|pushes|advocate|supporter|building the internal case|making the case|made the case|(?:is |already )?a (?:big )?fan|in our corner|on our side|internal sponsor|sponsor|bring (?:it|this|us) to (?:her|his|their) (?:boss|manager|leadership))\b", I),
}
LEAVING = re.compile(r"\b(?:leaving|left the|leaves|departing|moving on|resigned|quitting)\b", I)


def question_for(cue):
    """The question uses the note's own words: 'Who is pushing?' rather than 'Who is our champion?'."""
    c = cue.lower().strip()
    if c == "signed by":
        return "Who signed?"
    if c.endswith("ing"):
        return f"Who is {c}?"
    if re.match(r"(?:final|sign-?off|signoff)", c):
        return f"Who has the {c}?"
    if re.fullmatch(r"(?:make|makes) the call", c):
        return "Who makes the call?"
    if c.startswith("bring "):
        return f"Who will {c}?"
    if re.match(r"(?:signs|approves|approve|decides|pushes|owns the budget|signs off)\b", c):
        return f"Who {'approves' if c == 'approve' else c}?"
    return f"Who is the {c}?"


# ---------- putting it together ----------

NOTHING_SAID = re.compile(r"^(?:no|none|nothing|neither)\b", I)
NOTHING_SAID_2 = re.compile(r"\b(?:came up|mentioned|discussed|given|yet)\b", I)
RE_RIVAL_MENTION = re.compile(r"\b(?:signed with|dropped|switched to|went with|paying|pays|using)\s+([A-Z][\w-]+)")
RE_GONE_VENDOR = re.compile(r"\b(?:signed with|dropped|switched to|went with)\s+([A-Z][\w-]+)")
RE_OUT_VENDOR = re.compile(r"\b([A-Z][\w-]+)\s+is out\b")


def rule_extract(record, note, call_date, stages, meanings=None, skip=None):
    """Every field the rules can fill, plus the questions only a reader can settle (two people in one sentence).
    `skip` is a set of sentences never to read (lines that try to instruct an AI)."""
    skip = skip or set()
    lst = [s for s in sentences(note) if not (NOTHING_SAID.search(s) and NOTHING_SAID_2.search(s)) and s not in skip]
    out = {}

    def put(key, found):
        out[key] = ({"value": found["value"], "quote": found["quote"], "by": "rule", "doubt": found.get("doubt") or ""}
                    if found and found.get("value") else {"value": "", "quote": "", "by": "rule"})

    vendor = competitor_rule(lst)
    rivals = []
    for r in [record.get("competitor"), vendor and vendor["value"]] + [m.group(1) for m in RE_RIVAL_MENTION.finditer(note)]:
        if r and r not in rivals:
            rivals.append(r)
    stage = stage_rule(lst, stages, meanings)
    put("stage", stage)
    put("close_date", close_date_rule(lst, call_date))
    put("amount", amount_rule(lst, rivals))
    step = next_step_rule(lst, call_date)
    put("next_step", step.get("next_step"))
    put("next_step_date", step.get("next_step_date"))
    put("competitor", vendor)

    excluded = set(w for w in (
        re.split(r"[^a-z']+", str(record.get("account") or "").lower())
        + str(record.get("competitor") or "").lower().split()
        + str((vendor or {}).get("value") or "").lower().split()
        + [m.group(1).lower() for m in RE_GONE_VENDOR.finditer(note)]
        + [m.group(1).lower() for m in RE_OUT_VENDOR.finditer(note)]
        + [w for s in stages for w in s.lower().split() + re.split(r"[^\w'’]+", s.lower())]) if w)
    everyone = [p["name"] for s in lst for p in people_in(s, excluded, note)]

    def named(name, quote, extra=None):
        doubt = "" if " " in name else "Only one word of a name; check who this is."
        return {"value": name, "quote": quote, "by": "rule", "doubt": doubt, **(extra or {})}

    asks = []
    if stage and stage.get("ask"):
        asks.append({"field": "stage", "question": f'Which of your stages is "{stage["ask"]}"?', "context": stage["quote"],
                     "candidates": list(stages)})
    for key, cue in ROLES.items():
        i = next((n for n, s in enumerate(lst) if cue.search(s)), -1)
        put(key, None)
        if i < 0:
            continue
        s = lst[i]
        people = people_in(s, excluded, note)
        if len(people) == 1:
            out[key] = named(full_name(people[0]["name"], everyone), s)
            # "Rafael, our champion, is leaving": the record is about to be wrong, so a person should look.
            if LEAVING.search(s):
                out[key].update(doubt="The note says this person is leaving; check who takes over.", before_same=True)
            continue
        # "Dana is the signer, and Marcus is championing us": the clause with the cue names one person.
        if len(people) > 1:
            clause = next((part for part in re.split(r",\s*(?:and|but|while|whereas|so)\s+|;\s*", s) if cue.search(part)), None)
            in_clause = people_in(clause, excluded, note) if clause else []
            if len(in_clause) == 1:
                out[key] = named(full_name(in_clause[0]["name"], everyone), s)
                continue
        # "She has final sign-off" needs the sentence before it; two names need someone to read which one.
        context = f"{lst[i - 1]} {s}" if not people and i > 0 else s
        candidates = [p["name"] for p in people_in(context, excluded, note)]
        if not candidates:
            continue
        if not people and len(candidates) == 1:
            out[key] = named(full_name(candidates[0], everyone), context)
            continue
        asks.append({"field": key, "question": question_for(cue.search(s).group(0)), "context": context,
                     "candidates": [full_name(c, everyone) for c in candidates]})
    return out, asks


# ---------- checking every value against its quote ----------

def plain(text):
    t = str(text if text is not None else "").lower()
    t = re.sub("[‘’]", "'", t)
    t = re.sub("[“”]", '"', t)
    t = re.sub("[–—]", "-", t)
    t = re.sub(r"\s+", " ", t)
    return re.sub(r"^[\s\"'.,;:]+|[\s\"'.,;:]+$", "", t)


def quote_in(source, quote):
    q = plain(quote)
    if len(q) < 3:
        return False
    n = plain(source)
    if q in n:
        return True
    # A quote shortened with "..." counts when every piece is in the source, in order.
    parts = [p for p in re.split(r"\s*(?:\.\.\.|…)\s*", q) if p]
    if len(parts) < 2:
        return False
    frm = 0
    for part in parts:
        at = n.find(part, frm)
        if at < 0:
            return False
        frm = at + len(part)
    return True


def _words_of(text):
    return [w for w in re.split(r"\s+", re.sub(r"[^a-z0-9$ ]", " ", plain(text))) if len(w) > 2]


SPEAKER = re.compile(r"^[^:\n]{1,40}:\s*")


def closest_line(source, quote):
    """A reworded quote is matched to the line of the source that shares most of its words; the value is then
    checked against that real line, never the reworded one."""
    want = set(_words_of(quote))
    if len(want) < 3:
        return None
    best = None
    for line in re.split(r"\n+|(?<=[.!?])\s+", str(source)):
        have = set(_words_of(line))
        share = len([w for w in want if w in have]) / len(want)
        if share >= 0.6 and (best is None or share > best[1]):
            best = (SPEAKER.sub("", line, count=1).strip(), share)
    return best[0] if best else None


SMALL = {"zero": 0, "a": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
         "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17,
         "eighteen": 18, "nineteen": 19, "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70,
         "eighty": 80, "ninety": 90}
RE_SPOKEN = re.compile(r"\b((?:(?:zero|a|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|and)[\s-]+)+)(thousand|million|k)\b|\b(\d+(?:\.\d+)?)\s+(thousand|million)\b", I)


def spoken_amounts(text):
    """Spoken amounts: 'forty-eight thousand', 'a hundred and twenty thousand', '1.2 million'."""
    found = []
    for m in RE_SPOKEN.finditer(str(text)):
        scale = 1e6 if re.search("million", m.group(2) or m.group(4) or "", I) else 1e3
        if m.group(3):
            found.append(js_round(float(m.group(3)) * scale))
            continue
        n = 0
        for w in [w for w in re.split(r"[\s-]+", m.group(1).lower()) if w]:
            if w == "and":
                continue
            if w == "hundred":
                n = (n or 1) * 100
            else:
                n += SMALL.get(w, 0)
        if n:
            found.append(int(n * scale))
    return found


RE_MONTHS_IN = re.compile(r"\b" + MONTH + r"\b\.?(?:\s+(\d{1,2})(?:st|nd|rd|th)?\b)?")
RE_DAYS_FIRST = re.compile(r"\b(\d{1,2})(?:st|nd|rd|th)?\s+(?:of\s+)?" + MONTH + r"\b")


def months_in(text):
    """Whole month names or their short forms only, so 'Marcus' or 'decision' never reads as a month."""
    p = plain(text)
    out = [{"month": MONTHS.index(m.group(1)[:3]) + 1, "day": int(m.group(2)) if m.group(2) else None}
           for m in RE_MONTHS_IN.finditer(p) if m.group(1) != "may" or m.group(2)]  # "they may sign" is not May
    out += [{"month": MONTHS.index(m.group(2)[:3]) + 1, "day": int(m.group(1))} for m in RE_DAYS_FIRST.finditer(p)]
    out += [{"month": int(m.group(1)), "day": int(m.group(2))} for m in RE_SLASH.finditer(p)]
    return out


def iso_date(text):
    m = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", str(text).strip())
    if not m:
        return None
    try:
        dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None
    return {"year": int(m.group(1)), "month": int(m.group(2)), "day": int(m.group(3))}


def money(text):
    m = re.fullmatch(r"\$?\s*(\d[\d,]*(?:\.\d+)?)\s*([km])?", dollars(str(text).strip()), I)
    if not m:
        return None
    scale = (1e3 if m.group(2).lower() == "k" else 1e6) if m.group(2) else 1
    return js_round(float(m.group(1).replace(",", "")) * scale)


def money_in(text):
    out = []
    for m in re.finditer(r"\$?\d[\d,]*(?:\.\d+)?\s?[kKmM]?\b", str(text)):
        n = money(re.sub(r"\s", "", m.group(0)))
        if n is not None:
            out.append(n)
    return out


def name_words(name):
    return [w for w in re.split(r"[\s,()]+", str(name)) if re.match(r"[A-Z][a-z'-]+", w)]


BUYER_SAYS = re.compile(r"\b(sign|signs|signer|signed|signature|sign-off|signoff|decision|decides|decide|budget owner|owns the budget|approv\w*|final say|make the call)\b", I)
CHAMPION_SAYS = re.compile(r"\b(champion(?:s|ing)?|pushing|pushes|advocate|supporter|internal case|making the case|made the case|a (?:big )?fan|in our corner|on our side|for us|sponsor|to (?:her|his|their) boss)\b", I)
CUES = {"economic_buyer": re.compile(r"\b(sign|signs|signer|signature|signing|decid\w*|decision|approv\w*|final say|budget)\b", I),
        "champion": re.compile(r"\b(push\w*|champion\w*|case|fan|for us|on our side|in our corner|sponsor)\b", I),
        "competitor": re.compile(r"\b(looking at|consider\w*|evaluat\w*|compar\w*|also|quote\w*|against)\b", I)}


def support_line(source, key, value):
    """When an answer's quote is not in the source, the line of the source that states its value, if any."""
    raw_lines = [l for l in str(source).split("\n") if l.strip()]
    lines = [SPEAKER.sub("", l, count=1).strip() for l in raw_lines]
    v = str(value)
    if key == "amount":
        n = money(v)
        test = lambda l: n is not None and (n in money_in(l) or n in spoken_amounts(l))  # noqa: E731
    elif key.endswith("date"):
        d = iso_date(v)
        test = lambda l: bool(d) and any(m["month"] == d["month"] and m["day"] == d["day"] for m in months_in(l))  # noqa: E731
    elif key == "stage":
        test = lambda l: plain(v).split(" ")[0] in plain(l)  # noqa: E731
    elif key == "next_step":
        return closest_line(source, v)
    else:
        ws = name_words(v)

        def hit(l):
            return bool(ws) and any(plain(w) in plain(l) for w in ws)
        # The speaker counts: "Dana Ortiz: anything over $25k comes to me for signature" is Dana saying she signs.
        cue = CUES.get(key)
        found = next((l for l in raw_lines if hit(l) and cue and cue.search(l)), None) or next((l for l in raw_lines if hit(l)), None)
        return found.strip() if found else None
    return next((l for l in lines if test(l)), None)


def check(record, source, output, call_date, stages):
    """Each field comes back as change (Update), review (Check), same (No change), dropped (held back) or empty."""
    rows = []
    for key, label in FIELDS:
        raw = output.get(key) or {}
        value = str(raw.get("value") if raw.get("value") is not None else "").strip()
        quote = str(raw.get("quote") or "").strip()
        current = record.get(key)
        current = "" if current is None else current
        by = raw.get("by", "rule")
        row = {"key": key, "label": label, "current": current, "value": value, "quote": quote, "status": "change",
               "reason": "", "by": by}

        def drop(reason):
            row.update(status="dropped", reason=reason)
            return row

        def review(reason):
            row.update(status="review", reason=reason)
            return row

        rows.append(row)
        if not value:
            row.update(status="empty", quote="")
            continue
        # An answer that "quotes" only the value itself ("Dana Ortiz") has shown nothing; look for the line that says it.
        bare = by == "agent" and quote and plain(quote) == plain(value)
        if not quote or bare or not quote_in(source, quote):
            line = ((quote and not bare and closest_line(source, quote)) or support_line(source, key, value)) if by == "agent" else None
            if not line:
                drop("The quoted words aren't in the call." if quote else "No quote from the call was given.")
                continue
            row["quote"] = line
            review("The quote wasn't exact; check the value against this line of the call.")

        if key == "stage":
            match = next((one for one in stages if plain(one) == plain(value)), None)
            if not match:
                drop(f'"{value}" isn\'t one of the stages.')
                continue
            row["value"] = match
        elif key == "amount":
            n = money(value)
            if n is None:
                drop(f'"{value}" isn\'t an amount.')
                continue
            row["value"] = n
            if n not in money_in(row["quote"]) and n not in spoken_amounts(row["quote"]):
                review("This amount isn't written in the quoted words; it may have been worked out.")
                continue
            if re.search(r"\btotal\b", row["quote"], I) and not re.search(r"\b(?:a|per|/)\s*(?:year|yr)\b|\bannual|\barr\b", row["quote"], I):
                review("The quote talks about a total; check this is the yearly amount.")
        elif key in ("close_date", "next_step_date"):
            d = iso_date(value)
            if not d:
                drop(f'"{value}" isn\'t a date.')
                continue
            said = months_in(row["quote"])
            # No year in the words: a month earlier in the year than the call means next year, never any other year.
            if not re.search(r"\b20\d\d\b", row["quote"]):
                cy, cm, cd = (int(x) for x in call_date.split("-"))
                year = cy if d["month"] > cm or (d["month"] == cm and d["day"] >= cd) else cy + 1
                if d["year"] != year:
                    d["year"] = year
                    row["value"] = f"{year}-{d['month']:02d}-{d['day']:02d}"
                    review("The year was corrected from the call date; check it.")
            if said:
                if not any(one["month"] == d["month"] for one in said):
                    drop("The month doesn't match the quoted words.")
                    continue
                if any(one["month"] == d["month"] and one["day"] is not None for one in said) and \
                        not any(one["month"] == d["month"] and one["day"] == d["day"] for one in said):
                    drop("The day doesn't match the quoted words.")
                    continue
                if not any(one["month"] == d["month"] and one["day"] == d["day"] for one in said):
                    review("Only the month is in the quoted words; check the day.")
            elif re.search(r"\b(?:today|this morning|this afternoon|tonight)\b", row["quote"], I) and row["value"] == call_date:
                pass
            elif re.search(r"\btomorrow\b", row["quote"], I) and row["value"] == add_days(call_date, 1):
                pass
            else:
                review('Worked out from words like "next week"; check the date.')
        elif key in ("economic_buyer", "champion", "competitor"):
            names = name_words(value)
            if names and not any(plain(w) in plain(row["quote"]) for w in names):
                drop("The name isn't in the quoted words.")
                continue
            if key == "competitor" and re.search(r"\b(dropped|no longer|not considering|ruled out|removed)\b", row["quote"], I):
                review("The call may say they dropped this vendor.")
            # A bare name proves nothing about the role: the quote has to say why this is the buyer or the champion.
            if key == "economic_buyer" and not BUYER_SAYS.search(row["quote"]):
                review("The quoted words don't say this person signs or decides.")
            if key == "champion" and not CHAMPION_SAYS.search(row["quote"]):
                review("The quoted words don't say this person is pushing for us.")

        if by == "agent" and row["status"] != "dropped":
            agent_checks(row, key)
            if row["status"] == "dropped":
                continue

        if raw.get("doubt") and raw.get("before_same"):
            review(raw["doubt"])
            continue
        if key == "amount":
            try:
                same = float(current) == row["value"]
            except (TypeError, ValueError):
                same = False
        else:
            same = plain(current) != "" and (plain(current) == plain(row["value"]) or plain(row["value"]) in plain(current))
        if same and row["status"] == "change":
            row["status"] = "same"
            continue
        # The rules say when their own evidence is weak: a first name only, a possibility, a rival's sentence.
        if raw.get("doubt") and row["status"] == "change":
            review(raw["doubt"])
    return rows


RELATIVE_DATE = re.compile(r"\b(?:today|tomorrow|tonight|this morning|this afternoon|next|week|month|quarter|end of|eom|eoq|" + DAY_NAME + r"|mon|tue|tues|wed|thu|thurs|fri)\b", I)


def agent_checks(row, key):
    """The rules' own guards, applied to a value the agent proposed: a negated sentence never moves a stage, and a
    list price, budget, rival's quote or multi-year total is never the yearly amount."""
    q = row["quote"]
    if key == "stage" and NEGATED.search(q):
        row.update(status="dropped", reason="The quoted sentence is negated or conditional, so it doesn't move the stage.")
        return
    if key == "amount":
        n = row["value"]
        q = dollars(q)
        for m in RE_MONEY.finditer(q):
            text = m.group(0)
            if glued(q, m.start()) or parse_money(text if text.startswith("$") else "$" + text) != n:
                continue
            before, after = q[:m.start()].lower(), q[m.end():].lower()
            if RE_NOT_AMOUNT_BEFORE.search(before) or RE_NOT_AMOUNT_AFTER.search(after) or RE_NOT_AMOUNT_NAMED.search(before):
                row.update(status="dropped", reason="The quote gives this figure as a list price, budget, threshold or someone else's price, not the yearly amount.")
                return
            why = not_yearly(before, after)
            if why:
                row.update(status="dropped", reason=("The quote gives this figure per month, quarter, seat or user, not the yearly amount."
                                                     if why == "unit" else "The quote gives this figure as a one-time fee or expected "
                                                     "usage, not the yearly recurring amount."))
                return
            if (RE_TOTAL_BEFORE.search(before) or RE_TOTAL_AFTER.search(after)) and not RE_YEARLY_AFTER.search(after):
                row.update(status="dropped", reason="The quote gives this figure as a total over the term, not the yearly amount.")
                return
        if MAYBE.search(q) and row["status"] == "change":
            row.update(status="review", reason="Stated as a possibility; check the amount.")
        return
    if key.endswith("date") and not months_in(q) and not RELATIVE_DATE.search(q):
        row.update(status="dropped", reason="No date is in the quoted words.")
        return
    if PLAIN_NEGATION.search(q) and row["status"] == "change":
        row.update(status="review", reason="The quoted sentence has a negation; check it says what the value says.")
    elif key == "close_date" and MAYBE.search(q) and row["status"] == "change":
        row.update(status="review", reason="Stated as a possibility; check the date.")
