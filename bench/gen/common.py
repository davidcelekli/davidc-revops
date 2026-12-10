"""Shared helpers for the bench generator: dates, seeded random streams, names, canonical JSON.

Determinism rules: every random draw comes from stream(seed, name), a random.Random seeded from
sha256(seed:name); no wall clock; no set iteration (sorted lists only).
"""
import datetime
import hashlib
import json
import math
import random
import unicodedata

AS_OF = "2026-11-30"
D0 = datetime.date(1970, 1, 1)


def iso(day):
    """Day number (days since 1970-01-01) -> ISO date."""
    return (D0 + datetime.timedelta(days=int(day))).isoformat()


def day(s):
    return (datetime.date.fromisoformat(s) - D0).days


def ymd(dn):
    d = D0 + datetime.timedelta(days=int(dn))
    return d.year, d.month, d.day


def add_months(dn, months):
    y, m, d = ymd(dn)
    m0 = m - 1 + months
    y2, m2 = y + m0 // 12, m0 % 12 + 1
    last = [31, 29 if (y2 % 4 == 0 and (y2 % 100 != 0 or y2 % 400 == 0)) else 28, 31, 30, 31, 30, 31, 31, 30, 31,
            30, 31][m2 - 1]
    return day(f"{y2:04d}-{m2:02d}-{min(d, last):02d}")


def month_key(dn):
    y, m, _ = ymd(dn)
    return f"{y:04d}-{m:02d}"


def month_start(dn):
    y, m, _ = ymd(dn)
    return day(f"{y:04d}-{m:02d}-01")


def fiscal_quarter(dn, fy_start):
    """Fiscal quarter label; the fiscal year is named for the calendar year it ends in."""
    y, m, _ = ymd(dn)
    idx = (m - fy_start) % 12
    fy = y + (1 if fy_start != 1 and m >= fy_start else 0)
    return f"{fy}-Q{idx // 3 + 1}"


def fiscal_quarter_bounds(label, fy_start):
    fy, q = int(label[:4]), int(label[-1])
    start_month0 = (fy_start - 1) + (q - 1) * 3
    y = fy - (1 if fy_start != 1 else 0)
    y += start_month0 // 12
    m = start_month0 % 12 + 1
    s = day(f"{y:04d}-{m:02d}-01")
    return s, add_months(s, 3) - 1


def canon(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def stream(seed, name):
    return random.Random(int(sha(f"{seed}:{name}")[:16], 16))


def lognorm(rng, median, sigma):
    return median * math.exp(rng.gauss(0.0, sigma))


def poisson(rng, lam):
    if lam <= 0:
        return 0
    if lam > 30:
        return max(0, int(round(rng.gauss(lam, math.sqrt(lam)))))
    l, k, p = math.exp(-lam), 0, 1.0
    while True:
        p *= rng.random()
        if p <= l:
            return k
        k += 1


def pick_weighted(rng, items, weights):
    total = float(sum(weights))
    r = rng.random() * total
    acc = 0.0
    for it, w in zip(items, weights):
        acc += w
        if r < acc:
            return it
    return items[-1]


def r2(x):
    return float(round(x + 0.0, 2))


def round_amount(x):
    """Deal amounts look human: round to 100 under 100k, to 1,000 above."""
    if x < 100000:
        return float(int(round(x / 100.0)) * 100)
    return float(int(round(x / 1000.0)) * 1000)


# ---------- names (syllable-built, fictional) ----------
_ON = ["b", "br", "c", "d", "dr", "f", "g", "gr", "h", "j", "k", "l", "m", "n", "p", "pr", "r", "s", "st", "t",
       "tr", "v", "w", "z", "th", "sh", "qu"]
_NU = ["a", "e", "i", "o", "u", "ae", "ei", "ou", "ia", "y"]
_CO = ["l", "n", "r", "s", "th", "m", "v", "x", "nd", "rk", "sk", "lt", "rn", "ss"]
FIRST = ["Ada", "Bram", "Cora", "Dace", "Elin", "Fenn", "Gale", "Hollis", "Ines", "Joss", "Kaia", "Lark", "Mael",
         "Nell", "Odo", "Pia", "Quin", "Rhea", "Soren", "Tamsin", "Ulla", "Vero", "Wren", "Xan", "Yara", "Zev",
         "Alder", "Bryn", "Calla", "Dorin", "Esme", "Faro", "Greer", "Hale", "Ilse", "Jory", "Keld", "Liv", "Moss",
         "Nyla", "Orin", "Perrin", "Rook", "Sable", "Teo", "Una", "Vale", "Wyn", "Yves", "Zuri", "Amos", "Bea",
         "Cass", "Dov", "Edda", "Fia", "Gil", "Hana", "Ivo", "Juno", "Kit", "Lene", "Milo", "Noor", "Otto", "Pell",
         "Rafe", "Sian", "Tove", "Ugo", "Vida", "Wilf", "Yuki", "Zara"]
SUFFIX_CO = ["works", "field", "stack", "line", "grove", "point", "hub", "base", "craft", "mark", "gate", "ridge",
             "well", "port", "vale", "mere", "ford", "loft"]
LEGAL = ["Ltd", "Inc", "GmbH", "LLC", "SA", "BV", "AG", "Pty Ltd", "plc", "Oy"]


# Generated words that would be a real company or brand name are re-drawn. Covers bench/audit_world.py's lists
# plus a broader set of common company, product and brand names (compared case-blind, whole word).
BLOCKED_WORDS = frozenset(w.lower() for w in """
Salesforce HubSpot Pipedrive Zoho Microsoft Google Alphabet AWS Facebook Instagram WhatsApp IBM Adyen PayPal Shopify
Salesloft Databricks Datadog Atlassian ServiceNow Twilio Okta CrowdStrike Palantir OpenAI Anthropic ChatGPT Nvidia
Cisco Siemens Sysco DocuSign Dropbox LinkedIn TikTok Netflix Airbnb Samsung Toyota Accenture Deloitte KPMG Gartner
Marketo Mailchimp Zendesk Freshworks Paychex Cerner Veeva Mastercard NetSuite QuickBooks Hootsuite Gainsight Mixpanel
MongoDB Cloudflare GitHub GitLab Bitbucket Qualtrics SurveyMonkey Typeform Calendly ZoomInfo Clearbit Demandbase
Medtronic Pfizer Honeywell Maersk FedEx Apple Meta Amazon Oracle Stripe Slack Zoom Uber Gusto UPS DHL Gong Outreach
Chorus Notion Gemini Intel Dell Deere Visa Epic Claude Copilot Azure Excel Outlook Gmail Yahoo Hotmail Snowflake
Workday Asana Confluence Tableau Looker Intercom Clari Miro Canva Figma Trello Jira Xero Redis Pendo Tesla Bosch
Caterpillar Twitter Bombora Sony Nike Adidas Puma Lego Ikea Volvo Saab Audi Kia Fiat Seat Skoda Opel Mazda Honda Lexus
Nissan Subaru Suzuki Ford Shell Exxon Mobil Total Bayer Nestle Unilever Danone Heinz Kraft Mars Pepsi Coke Coca
Sprite Fanta Lipton Dove Axe Gillette Braun Philips Nokia Ericsson Huawei Xiaomi Lenovo Asus Acer Canon Nikon Ricoh
Xerox Epson Garmin Fitbit Bose Sonos Roku Hulu Disney Pixar Marvel Lyft Grab Gojek Revolut Monzo Klarna Wise Plaid
Brex Ramp Rippling Deel Remote Lattice Greenhouse Lever Okra Hertz Avis Sixt Expedia Booking Agoda Kayak Trivago Yelp
Etsy Ebay Wish Temu Shein Zara Gucci Prada Dior Chanel Hermes Rolex Omega Cartier Tiffany Lush Sephora Ulta Target
Walmart Costco Kroger Tesco Aldi Lidl Carrefour Ahold Spar Boots Argos Currys Visa Amex Discover Chase Citi Barclays
HSBC Lloyds Natwest Santander Unicredit Rabobank Ing Nordea Allianz Axa Aviva Zurich Generali Prudential Fidelity
Vanguard Schwab Robinhood Coinbase Binance Kraken Ripple Tether Oculus Vive Nest Ring Arlo Wyze Peloton Strava Hinge
Tinder Bumble Spotify Deezer Tidal Pandora Audible Kindle Alexa Siri Cortana Bing Opera Brave Vivaldi Mozilla Firefox
Chrome Safari Edge Linux Ubuntu Debian Fedora Docker Kubernetes Ansible Terraform Vercel Netlify Heroku Render Fly
Supabase Firebase Algolia Elastic Splunk Sentry Segment Amplitude Heap Hotjar Optimizely Braze Klaviyo Sendgrid
Mailgun Postmark Vonage Bandwidth Sinch Infobip Freshdesk Gorgias Kustomer Front Loom Vimeo Wistia Webex Teams Skype
Discord Telegram Signal Viber Line Kakao Naver Baidu Alibaba Tencent Rakuten Mercari Sega Nintendo Atari Ubisoft
Valve Steam Twitch Reddit Quora Pinterest Snapchat Tumblr Medium Substack Patreon Kickstarter Indiegogo Fiverr Upwork
Toptal Indeed Glassdoor Monster Dice Hays Adecco Randstad Kelly Manpower Wipro Infosys Tata Cognizant Capgemini Atos
Sopra Thales Airbus Boeing Embraer Bombardier Rolls Royce Bentley Porsche Ferrari Lamborghini Maserati Bugatti Jaguar
Land Rover Mini Smart Dacia Renault Peugeot Citroen Lancia Alfa Romeo Jeep Dodge Chrysler Ram Buick Cadillac Chevrolet
GMC Lincoln Acura Infiniti Genesis Hyundai Polestar Rivian Lucid Nikola Waymo Cruise Zoox Aurora Argo Motional
""".split())


def blocked(word):
    return word.lower() in BLOCKED_WORDS


def syllable(rng):
    return rng.choice(_ON) + rng.choice(_NU) + (rng.choice(_CO) if rng.random() < 0.6 else "")


def surname(rng):
    while True:
        s = syllable(rng) + syllable(rng)
        s = s[:1].upper() + s[1:]
        if not blocked(s):
            return s


ACCENTED_FIRST = {"Esme": "Esmé", "Ines": "Inès", "Teo": "Téo"}   # cp1252-encodable, fold back with ascii_fold


def display_first(first, accented):
    """A first name as written in a company that keeps accents (emails stay ASCII)."""
    return ACCENTED_FIRST.get(first, first) if accented else first


def ascii_fold(text):
    """Accents dropped (document text: the pack PDF writer draws ASCII only)."""
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")


def person(rng):
    return rng.choice(FIRST), surname(rng)


def company_name(rng):
    while True:
        base = syllable(rng) + (rng.choice(SUFFIX_CO) if rng.random() < 0.7 else syllable(rng))
        base = base[:1].upper() + base[1:]
        if not blocked(base):
            return base


def slugify(name):
    return "".join(ch for ch in name.lower() if ch.isalnum())
