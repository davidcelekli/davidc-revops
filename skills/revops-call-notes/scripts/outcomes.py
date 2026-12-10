"""Objections and the call outcome: what the buyer pushed back on, and how the call ended. Standard library only.

Both are read by plain rules, sentence by sentence, each with the sentence it came from. They are separate outputs
(objections.csv and call_outcomes.json): never CRM fields, never in changes.proposed.json or the CRM import file.
The word lists are [pack default]: conservative on purpose, so a missed objection is likelier than an invented one.
"""

import re

import rules

I = re.I

# One pattern per category [pack default]. A sentence can carry more than one category.
OBJECTIONS = [
    ("price", re.compile(
        r"\btoo (?:expensive|pricey|steep)\b|\b(?:price|pricing|cost|quote)\s+(?:is|was|seems|feels|looks)\s+(?:too\s+|a bit\s+|way\s+)?(?:high|steep|much)\b"
        r"|\b(?:price|pricing|cost|budget)\s+(?:is|was)\s+(?:an?\s+|the\s+)?(?:issue|problem|concern|sticking point|blocker)\b"
        r"|\b(?:over|above|beyond|outside)\s+(?:our|their|the)\s+budget\b|\bcan(?:'|’|no)t afford\b|\bcosts? too much\b"
        r"|\bpushed (?:back )?on (?:price|pricing|yours|the price)\b", I)),
    ("timing", re.compile(
        r"\bnot (?:the )?right time\b|\bbad timing\b|\bnot a priority (?:right now|this (?:quarter|year)|until)\b"
        r"|\b(?:budget|hiring|spending) freeze\b|\btoo busy\b|\bput (?:it|this|the deal) on hold\b|\bon hold (?:until|till)\b"
        r"|\brevisit (?:it |this )?(?:in|next|after)\b|\bcome back (?:to (?:us|this) )?(?:in|next|after)\b", I)),
    ("authority", re.compile(
        r"\bnot (?:my|his|her|their) (?:call|decision)\b|\b(?:needs?|waiting (?:on|for)) (?:sign-?off|approval) from\b"
        r"|\b(?:need|needs|has|have) to (?:check|run (?:it|this)) (?:by|with)\b|\babove (?:my|his|her) pay grade\b"
        r"|\b(?:has|have) to ask (?:my|his|her|their|our) (?:boss|manager|cfo|ceo|coo|board)\b", I)),
    ("competitor/vendor", re.compile(
        r"\b(?:went|gone|going) with (?!us\b|you\b|it\b|the\b|a\b|an\b|our\b|that\b|this\b)[a-z]"
        r"|\b(?:happy with|locked into|tied into|under contract with) (?:our|their|the) (?:current|existing) (?:vendor|provider|tool|system|contract)\b"
        r"|\btheir price\b.{0,30}\b(?:hard to pass up|lower|cheaper|better)\b"
        r"|\b(?:quoted|offered) (?:us|them)\b.{0,30}\bso (?:we|they) pushed\b", I)),
    ("trust", re.compile(
        r"\b(?:worried|concerned|nervous|skeptical|sceptical|wary) (?:about|that|whether)\b|\bnever heard of (?:you|us)\b"
        r"|\b(?:don't|do not|doesn't) trust\b|\bnot (?:sure|convinced) (?:you|your team|we) can (?:deliver|handle|support)\b", I)),
    ("need", re.compile(
        r"\b(?:don't|do not|doesn't|does not) (?:really |actually )?need\b|\bno (?:real )?need for\b"
        r"|\bnot a (?:real )?problem for (?:us|them)\b|\b(?:spreadsheets?|excel) (?:works?|is fine|does the job)\b"
        r"|\bnice to have\b|\bnot (?:sure|convinced) (?:we|they) need\b", I)),
]

# A sentence that says there is no objection, whatever else it says.
NO_OBJECTION = re.compile(r"\b(?:isn't|is not|wasn't|was not|not|no longer)\s+(?:an?\s+|the\s+)?(?:issue|problem|concern|blocker)\b"
                          r"|\bno (?:objections?|concerns?|issues?)\b", I)


def _negated(sentence, span, pattern=rules.PLAIN_NEGATION):
    """Negated or hypothetical once the matched words themselves are taken out ("don't need" keeps its own not)."""
    rest = sentence[:span[0]] + " " + sentence[span[1]:]
    return bool(pattern.search(rest) or rules.MAYBE.search(rest))


def _sentences(text, skip):
    return [s for s in rules.sentences(text) if s not in skip]


def objections(text, skip):
    """[{category, quote}] for each sentence that pushes back, in call order. `skip`: sentences never to read."""
    out = []
    for s in _sentences(text, skip):
        if NO_OBJECTION.search(s):
            continue
        for cat, pat in OBJECTIONS:
            m = pat.search(s)
            if m and not _negated(s, m.span()):
                out.append({"category": cat, "quote": s})
    return out


def check_config(codes):
    """call_outcomes: {"code": ["criteria words", ...]} (or one string). None when it is fine, else the problem."""
    if not isinstance(codes, dict) or not codes:
        return "call_outcomes must be an object of {\"code\": [\"words\", ...]}"
    for code, words in codes.items():
        if not isinstance(code, str) or not code.strip():
            return "call_outcomes: every code must be non-empty text"
        words = [words] if isinstance(words, str) else words
        if not isinstance(words, list) or not words or not all(isinstance(w, str) and w.strip() for w in words):
            return f"call_outcomes: '{code}' needs a list of non-empty words or phrases"
    return None


def call_outcome(text, skip, codes):
    """At most one outcome per call. A code is matched when a sentence holds one of its words or phrases, and the
    sentence isn't negated or conditional apart from those words. One code matched: that outcome, with the first
    sentence. None, or more than one: "none supported" (with the codes that matched, for a person to settle)."""
    found = {}
    for s in _sentences(text, skip):
        for code in sorted(codes):
            words = [codes[code]] if isinstance(codes[code], str) else codes[code]
            for w in words:
                m = re.search(r"(?<!\w)" + re.escape(w.strip()) + r"(?!\w)", s, I)
                if m and not _negated(s, m.span(), rules.NEGATED):
                    found.setdefault(code, s)
                    break
    if len(found) == 1:
        (code, quote), = found.items()
        return {"outcome": code, "quote": quote, "status": "supported", "matched": [code]}
    return {"outcome": None, "quote": "", "status": "none supported", "matched": sorted(found)}
