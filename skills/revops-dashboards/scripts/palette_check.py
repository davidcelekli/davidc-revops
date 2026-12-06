#!/usr/bin/env python3
"""Check a chart palette by computation, not by eye. Standard library only, no network.

    python3 palette_check.py "#2f6bd0,#d9711c,#119b86" [--mode light|dark] [--surface #fff]
                             [--pairs adjacent|all] [--ordinal] [--json]
    python3 palette_check.py --defaults [--json]            # the pack's own light and dark palettes
    python3 palette_check.py --theme theme.json [--json]    # a brand theme (see templates/theme.json)
    python3 palette_check.py --snap ramps.json --order blue,orange,teal [--mode light] [--json]

Checks on a categorical palette (series identity), in slot order:
  lightness band       OKLCH L inside the mode's band (light 0.43-0.78, dark 0.48-0.70)
  chroma floor         OKLCH C >= 0.10, or the colour reads as grey
  CVD separation       OKLab distance x100 between neighbouring slots under simulated protanopia and
                       deuteranopia (Machado, Oliveira and Fernandes 2009, severity 1.0):
                       >= 8 pass, 6-8 warn (needs direct labels or gaps), < 6 fail. Tritanopia is reported only.
  normal-vision floor  OKLab distance x100 between the same pairs without simulation: >= 15, hard gate
  contrast vs surface  WCAG 2 ratio >= 3:1, else "relief": ship direct labels or the table view
--pairs all checks every pair (scatter, where any two marks can touch); --ordinal checks a one-hue
ramp instead (monotone lightness, steps >= 0.06 apart, light end >= 2:1, hue spread <= 40 degrees).

Exit 0 when no hard check fails, 1 otherwise or on bad input (with a JSON error).
"""

import argparse
import itertools
import json
import math
import re
import sys

BAND = {"light": (0.43, 0.78), "dark": (0.48, 0.70)}
CHROMA_FLOOR = 0.10
CVD_TARGET, CVD_FLOOR = 8.0, 6.0
NORMAL_FLOOR = 15.0
MARK_CONTRAST = 3.0
TEXT_CONTRAST = 4.5
ORDINAL_STEP = 0.06
ORDINAL_END_CONTRAST = 2.0
ORDINAL_HUE_SPREAD = 40.0

# Machado, Oliveira & Fernandes (2009), "A Physiologically-based Model for Simulation of Color Vision
# Deficiency", IEEE TVCG 15(6). Published matrices for severity 1.0, applied to linear RGB.
MACHADO = {
    "protan": ((0.152286, 1.052583, -0.204868),
               (0.114503, 0.786281, 0.099216),
               (-0.003882, -0.048116, 1.051998)),
    "deutan": ((0.367322, 0.860646, -0.227968),
               (0.280085, 0.672501, 0.047413),
               (-0.011820, 0.042940, 0.968881)),
    "tritan": ((1.255528, -0.076749, -0.178779),
               (-0.078411, 0.930809, 0.147602),
               (0.004733, 0.691367, 0.303900)),
}

# The pack's default theme. Every value here is checked by test_palette_check.py.
DEFAULT = {
    "light": {
        "page": "#f3f4f6", "surface": "#fdfdfd", "surface_alt": "#eceef1",
        "ink": "#1b1f26", "ink_muted": "#59606c", "grid": "#e5e7eb", "axis": "#b8bdc6",
        "border": "#dde0e5", "accent": "#1f5fbf",
        "categorical": ["#236bcf", "#a42c71", "#a68000", "#7145b5", "#bd3933", "#0093c2", "#9a4900", "#009b8b"],
        "other": "#9aa0aa",
        "sequential": "#236bcf",
        "diverging": ["#704e00", "#236bcf"], "neutral_mid": "#d9dce1",
        "status": {"good": "#2e8540", "warning": "#b7791f", "critical": "#b8322f"},
        "good_text": "#1f6b31", "bad_text": "#b0302f",
    },
    "dark": {
        "page": "#111318", "surface": "#1a1d23", "surface_alt": "#22262d",
        "ink": "#e8eaee", "ink_muted": "#a3a9b4", "grid": "#2c3038", "axis": "#4a505b",
        "border": "#30353d", "accent": "#7fa7ee",
        "categorical": ["#5a98f3", "#cd6199", "#ad8600", "#9875da", "#ca564d", "#008cb9", "#c3610d", "#00b09e"],
        "other": "#7b818c",
        "sequential": "#5a98f3",
        "diverging": ["#977d30", "#5a98f3"], "neutral_mid": "#3a3f48",
        "status": {"good": "#4cae5c", "warning": "#d69a3a", "critical": "#e06a5c"},
        "good_text": "#6cc47a", "bad_text": "#f08a86",
    },
}


class InputError(Exception):
    """Bad input: reported as JSON with exit 1."""


# ---------- colour maths ----------

def norm_hex(v):
    s = str(v).strip().lower()
    s = s[1:] if s.startswith("#") else s
    if re.fullmatch(r"[0-9a-f]{3}", s):
        s = "".join(ch * 2 for ch in s)
    if not re.fullmatch(r"[0-9a-f]{6}", s):
        raise ValueError(f"not a hex colour: {v!r} (expected #rrggbb)")
    return "#" + s


def _to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _to_srgb(c):
    c = min(1.0, max(0.0, c))
    return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055


def linear_rgb(h):
    h = norm_hex(h)
    return tuple(_to_linear(int(h[i:i + 2], 16) / 255) for i in (1, 3, 5))


def luminance(h):
    r, g, b = linear_rgb(h)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    """WCAG 2.x contrast ratio."""
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def _lab_from_linear(rgb):
    # Björn Ottosson's OKLab (2020): linear sRGB -> LMS -> cube root -> Lab
    r, g, b = rgb
    l_ = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
    m_ = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
    s_ = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b
    l_, m_, s_ = (math.copysign(abs(x) ** (1 / 3), x) for x in (l_, m_, s_))
    return (0.2104542553 * l_ + 0.7936177850 * m_ - 0.0040720468 * s_,
            1.9779984951 * l_ - 2.4285922050 * m_ + 0.4505937099 * s_,
            0.0259040371 * l_ + 0.7827717662 * m_ - 0.8086757660 * s_)


def _linear_from_lab(L, a, b):
    l_ = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m_ = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s_ = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
    return (4.0767416621 * l_ - 3.3077115913 * m_ + 0.2309699292 * s_,
            -1.2684380046 * l_ + 2.6097574011 * m_ - 0.3413193965 * s_,
            -0.0041960863 * l_ - 0.7034186147 * m_ + 1.7076147010 * s_)


def oklab(h):
    return _lab_from_linear(linear_rgb(h))


def oklch(h):
    L, a, b = oklab(h)
    return L, math.hypot(a, b), math.degrees(math.atan2(b, a)) % 360


def from_oklch(L, C, hue):
    """Nearest in-gamut sRGB hex: chroma is reduced (hue and lightness kept) until it fits."""
    lo, hi = 0.0, C
    for _ in range(30):
        rgb = _linear_from_lab(L, hi * math.cos(math.radians(hue)), hi * math.sin(math.radians(hue)))
        if all(-1e-6 <= c <= 1 + 1e-6 for c in rgb):
            break
        mid = (lo + hi) / 2
        rgb_mid = _linear_from_lab(L, mid * math.cos(math.radians(hue)), mid * math.sin(math.radians(hue)))
        if all(-1e-6 <= c <= 1 + 1e-6 for c in rgb_mid):
            lo = mid
        else:
            hi = mid
        if hi - lo < 1e-5:
            hi = lo
    rgb = _linear_from_lab(L, hi * math.cos(math.radians(hue)), hi * math.sin(math.radians(hue)))
    return "#" + "".join(f"{round(_to_srgb(c) * 255):02x}" for c in rgb)


def simulate(rgb, kind):
    m = MACHADO[kind]
    return tuple(min(1.0, max(0.0, sum(m[i][j] * rgb[j] for j in range(3)))) for i in range(3))


def delta_e(a, b, kind=None):
    """OKLab Euclidean distance x100, optionally under a simulated colour-vision deficiency."""
    ra, rb = linear_rgb(a), linear_rgb(b)
    if kind:
        ra, rb = simulate(ra, kind), simulate(rb, kind)
    return 100 * math.dist(_lab_from_linear(ra), _lab_from_linear(rb))


# ---------- checks ----------

def _pairs(n, pairs):
    if pairs == "all":
        return list(itertools.combinations(range(n), 2))
    return [(i, i + 1) for i in range(n - 1)]


def check_categorical(palette, mode, surface, pairs="adjacent"):
    """Report on a categorical palette in slot order. 'ok' is False if any hard check fails."""
    pal = [norm_hex(c) for c in palette]
    surface = norm_hex(surface)
    lo, hi = BAND[mode]
    checks, failures = [], []

    off = [{"colour": c, "L": round(oklch(c)[0], 3)} for c in pal if not lo <= oklch(c)[0] <= hi]
    checks.append({"check": "lightness band", "state": "fail" if off else "pass",
                   "detail": f"OKLCH L {lo}-{hi}", "outside": off})
    failures += [f"{o['colour']} lightness {o['L']} is outside {lo}-{hi} for {mode} mode" for o in off]

    grey = [{"colour": c, "C": round(oklch(c)[1], 3)} for c in pal if oklch(c)[1] < CHROMA_FLOOR]
    checks.append({"check": "chroma floor", "state": "fail" if grey else "pass",
                   "detail": f"OKLCH C >= {CHROMA_FLOOR}", "below": grey})
    failures += [f"{g['colour']} chroma {g['C']} is below {CHROMA_FLOOR}: it reads as grey" for g in grey]

    plist = _pairs(len(pal), pairs)
    worst = None
    for kind in ("protan", "deutan"):
        for i, j in plist:
            d = delta_e(pal[i], pal[j], kind)
            if worst is None or d < worst[0]:
                worst = (d, kind, pal[i], pal[j])
    tritan = min((delta_e(pal[i], pal[j], "tritan") for i, j in plist), default=None)
    if worst:
        state = "pass" if worst[0] >= CVD_TARGET else "warn" if worst[0] >= CVD_FLOOR else "fail"
        checks.append({"check": "CVD separation", "state": state, "pairs": pairs,
                       "worst": round(worst[0], 1), "simulation": worst[1], "pair": [worst[2], worst[3]],
                       "tritan_worst_reported": round(tritan, 1),
                       "detail": f">= {CVD_TARGET:g} pass, {CVD_FLOOR:g}-{CVD_TARGET:g} warn, < {CVD_FLOOR:g} fail"})
        if state == "fail":
            failures.append(f"{worst[2]} and {worst[3]} are {worst[0]:.1f} apart under {worst[1]} simulation "
                            f"(need {CVD_FLOOR:g}, aim {CVD_TARGET:g})")

    nworst = None
    for i, j in plist:
        d = delta_e(pal[i], pal[j])
        if nworst is None or d < nworst[0]:
            nworst = (d, pal[i], pal[j])
    if nworst:
        state = "pass" if nworst[0] >= NORMAL_FLOOR else "fail"
        checks.append({"check": "normal-vision floor", "state": state, "worst": round(nworst[0], 1),
                       "pair": [nworst[1], nworst[2]], "detail": f">= {NORMAL_FLOOR:g}"})
        if state == "fail":
            failures.append(f"{nworst[1]} and {nworst[2]} are {nworst[0]:.1f} apart with full colour vision "
                            f"(need {NORMAL_FLOOR:g})")

    low = [{"colour": c, "ratio": round(contrast(c, surface), 2)} for c in pal if contrast(c, surface) < MARK_CONTRAST]
    checks.append({"check": "contrast vs surface", "state": "relief" if low else "pass",
                   "detail": f">= {MARK_CONTRAST:g}:1 on {surface}; below it, direct labels or the table view carry the values",
                   "below": low})
    return {"kind": "categorical", "mode": mode, "surface": surface, "palette": pal,
            "ok": not failures, "failures": failures, "checks": checks}


def check_ordinal(palette, mode, surface):
    pal = [norm_hex(c) for c in palette]
    surface = norm_hex(surface)
    Ls = [oklch(c)[0] for c in pal]
    failures = []
    order = sorted(range(len(Ls)), key=Ls.__getitem__)
    if order not in (list(range(len(Ls))), list(range(len(Ls)))[::-1]):
        failures.append("lightness does not change in one direction")
    for i in range(len(Ls) - 1):
        if abs(Ls[i + 1] - Ls[i]) < ORDINAL_STEP:
            failures.append(f"{pal[i]} and {pal[i + 1]} are closer than {ORDINAL_STEP} in lightness")
    end = max(pal, key=lambda c: oklch(c)[0]) if mode == "light" else min(pal, key=lambda c: oklch(c)[0])
    if contrast(end, surface) < ORDINAL_END_CONTRAST:
        failures.append(f"{end} is under {ORDINAL_END_CONTRAST:g}:1 on the surface")
    hues = [oklch(c)[2] for c in pal if oklch(c)[1] > 0.02]
    if hues:
        spread = max(min(abs(a - b), 360 - abs(a - b)) for a in hues for b in hues)
        if spread > ORDINAL_HUE_SPREAD:
            failures.append(f"hue spreads {spread:.0f} degrees: not a one-hue ramp")
    return {"kind": "ordinal", "mode": mode, "surface": surface, "palette": pal, "ok": not failures,
            "failures": failures}


TEXT_ROLES = ("ink", "ink_muted", "accent", "good_text", "bad_text")


def check_theme_text(theme):
    """Text tokens must reach 4.5:1 on the surface and the page."""
    failures = []
    for role in TEXT_ROLES:
        if role not in theme:
            continue
        for ground in ("surface", "page"):
            r = contrast(theme[role], theme[ground])
            if r < TEXT_CONTRAST:
                failures.append(f"{role} {theme[role]} on {ground} {theme[ground]} is {r:.2f}:1 (need {TEXT_CONTRAST:g})")
    return {"ok": not failures, "failures": failures}


# ---------- ramps ----------

def sequential_ramp(base, mode, n):
    """n steps of one hue for magnitude: light to dark in light mode, dark to light in dark mode."""
    _, C, hue = oklch(base)
    Ls = [0.95 - (0.95 - 0.36) * i / (n - 1) for i in range(n)] if mode == "light" else \
         [0.30 + (0.86 - 0.30) * i / (n - 1) for i in range(n)]
    out = []
    for L in Ls:
        taper = 1 - abs(L - 0.62) / 0.5  # less chroma toward white and black
        out.append(from_oklch(L, max(0.02, C * max(0.25, taper)), hue))
    return out


def ordinal_ramp(base, mode, n, surface):
    """n steps for ordered categories (funnel stages, tiers), or None if they can't pass the ordinal checks."""
    _, C, hue = oklch(base)
    if n == 1:
        return [norm_hex(base)]
    for span in (0.40, 0.44, 0.48):
        if mode == "light":
            top = 0.80
            while top > 0.5 and contrast(from_oklch(top, C, hue), surface) < ORDINAL_END_CONTRAST + 0.05:
                top -= 0.01
            Ls = [top - span * i / (n - 1) for i in range(n)]
        else:
            low = 0.42
            while low < 0.7 and contrast(from_oklch(low, C, hue), surface) < ORDINAL_END_CONTRAST + 0.05:
                low += 0.01
            Ls = [low + span * i / (n - 1) for i in range(n)][::-1]
        ramp = [from_oklch(L, C, hue) for L in Ls]
        if check_ordinal(ramp, mode, surface)["ok"]:
            return ramp
    return None


def _score(rep):
    hard = len(rep["failures"])
    cvd = next((c.get("worst", 99) for c in rep["checks"] if c["check"] == "CVD separation"), 99)
    nv = next((c.get("worst", 99) for c in rep["checks"] if c["check"] == "normal-vision floor"), 99)
    return (-hard, min(cvd, CVD_TARGET + 4), min(nv, NORMAL_FLOOR + 10), cvd)


def snap(ramps, order, mode, surface, pairs="adjacent"):
    """Pick, for each hue in order, the ramp step that makes the palette pass, keeping the hues."""
    lo, hi = BAND[mode]
    target = (lo + hi) / 2
    cands = []
    for hue in order:
        if hue not in ramps:
            raise InputError(f"ramp '{hue}' is not in the ramps file")
        steps = [norm_hex(c) for c in ramps[hue]]
        ok = [c for c in steps if lo <= oklch(c)[0] <= hi and oklch(c)[1] >= CHROMA_FLOOR]
        if not ok:
            raise InputError(f"ramp '{hue}' has no step inside the {mode} band with enough chroma")
        cands.append(sorted(ok, key=lambda c: abs(oklch(c)[0] - target)))
    pick = [c[0] for c in cands]
    best = check_categorical(pick, mode, surface, pairs)
    for _ in range(50):
        improved = False
        for i, options in enumerate(cands):
            for c in options:
                trial = pick[:i] + [c] + pick[i + 1:]
                rep = check_categorical(trial, mode, surface, pairs)
                if _score(rep) > _score(best):
                    pick, best, improved = trial, rep, True
        if not improved:
            break
    return {"palette": pick, "report": best}


# ---------- theme files ----------

THEME_KEYS = set(DEFAULT["light"]) | {"font"}


def load_theme(path):
    """Merge a theme JSON over the defaults and check it. Raises InputError naming the failing pair."""
    try:
        with open(path, encoding="utf-8") as fh:
            user = json.load(fh)
    except OSError as e:
        raise InputError(f"could not read theme {path}: {e.strerror or e}")
    except ValueError as e:
        raise InputError(f"theme {path} is not valid JSON: {e}")
    return merge_theme(user)


def merge_theme(user):
    if not isinstance(user, dict):
        raise InputError("a theme must be a JSON object with 'light' and/or 'dark' keys")
    unknown = set(user) - {"light", "dark", "font", "name"}
    if unknown:
        raise InputError(f"theme has unknown keys: {', '.join(sorted(unknown))} (allowed: light, dark, font, name)")
    theme = json.loads(json.dumps(DEFAULT))
    for mode in ("light", "dark"):
        part = user.get(mode) or {}
        if not isinstance(part, dict):
            raise InputError(f"theme.{mode} must be an object")
        bad = set(part) - THEME_KEYS
        if bad:
            raise InputError(f"theme.{mode} has unknown keys: {', '.join(sorted(bad))}")
        for k, v in part.items():
            if isinstance(v, dict):
                theme[mode][k].update(v)
            else:
                theme[mode][k] = v
        try:
            t = theme[mode]
            for k, v in list(t.items()):
                if isinstance(v, str):
                    t[k] = norm_hex(v)
                elif isinstance(v, list):
                    t[k] = [norm_hex(c) for c in v]
                elif isinstance(v, dict):
                    t[k] = {kk: norm_hex(vv) for kk, vv in v.items()}
        except ValueError as e:
            raise InputError(f"theme.{mode}: {e}")
        if not 2 <= len(t["categorical"]) <= 8:
            raise InputError(f"theme.{mode}.categorical needs 2 to 8 colours (it has {len(t['categorical'])})")
        if len(t["diverging"]) != 2:
            raise InputError(f"theme.{mode}.diverging needs exactly two colours [negative, positive]")
        rep = check_categorical(t["categorical"], mode, t["surface"])
        if not rep["ok"]:
            raise InputError(f"theme.{mode}.categorical fails the palette check: {rep['failures'][0]}",
                             )
        txt = check_theme_text(t)
        if not txt["ok"]:
            raise InputError(f"theme.{mode} text fails contrast: {txt['failures'][0]}")
        neg, pos = t["diverging"]
        for kind in ("protan", "deutan"):
            if delta_e(neg, pos, kind) < CVD_FLOOR:
                raise InputError(f"theme.{mode}.diverging {neg} and {pos} collapse under {kind} simulation")
    font = user.get("font")
    if font is not None and (not isinstance(font, str) or not re.fullmatch(r"[A-Za-z0-9 ,'_-]+", font)):
        raise InputError("theme.font must be a CSS font-family list: letters, digits, spaces, commas, hyphens and "
                         "single quotes only")
    theme["font"] = font
    return theme


# ---------- CLI ----------

def _text_report(rep):
    lines = [f"{rep['kind']} palette, {rep['mode']} mode, surface {rep['surface']}: {len(rep['palette'])} colours"]
    for c in rep.get("checks", []):
        state = {"pass": "PASS", "warn": "WARN", "fail": "FAIL", "relief": "WARN"}[c["state"]]
        extra = ""
        if "pair" in c:
            extra = f" worst {c['worst']} ({' vs '.join(c['pair'])}{', ' + c['simulation'] if 'simulation' in c else ''})"
        if c.get("below"):
            extra = " " + ", ".join(f"{b['colour']} {b.get('ratio', b.get('C'))}" for b in c["below"])
        if c.get("outside"):
            extra = " " + ", ".join(f"{b['colour']} L {b['L']}" for b in c["outside"])
        lines.append(f"  [{state}] {c['check']:20} {c['detail']}{extra}")
    for f in rep.get("failures", []):
        lines.append(f"  - {f}")
    lines.append("  -> " + ("all hard checks pass" if rep["ok"] else "FAILED"))
    return "\n".join(lines)



class JsonArgs(argparse.ArgumentParser):
    """Argument errors follow the exit contract too: one JSON object on stdout, exit 1, no usage dump."""
    def error(self, message):
        print(json.dumps({"error": message}))
        sys.exit(1)


def main(argv=None):
    ap = JsonArgs(description=__doc__.splitlines()[0])
    ap.add_argument("palette", nargs="?", help="comma-separated hex colours in slot order")
    ap.add_argument("--mode", choices=("light", "dark"), default="light")
    ap.add_argument("--surface")
    ap.add_argument("--pairs", choices=("adjacent", "all"), default="adjacent")
    ap.add_argument("--ordinal", action="store_true")
    ap.add_argument("--defaults", action="store_true", help="check the pack's default themes")
    ap.add_argument("--theme", help="check a theme JSON")
    ap.add_argument("--snap", help="JSON of ramps {name: [hex, ...]} to pick passing steps from")
    ap.add_argument("--order", help="comma-separated ramp names for --snap")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        reports = []
        if a.defaults or a.theme:
            theme = load_theme(a.theme) if a.theme else DEFAULT
            for mode in ("light", "dark"):
                t = theme[mode]
                reports.append(check_categorical(t["categorical"], mode, t["surface"]))
                reports.append(check_categorical(t["categorical"][:3], mode, t["surface"], "all"))
                txt = check_theme_text(t)
                reports.append({"kind": "text", "mode": mode, "ok": txt["ok"], "failures": txt["failures"],
                                "surface": t["surface"], "palette": [t[r] for r in TEXT_ROLES if r in t], "checks": []})
                ords = ordinal_ramp(t["sequential"], mode, 5, t["surface"])
                reports.append(check_ordinal(ords, mode, t["surface"]) if ords else
                               {"kind": "ordinal", "mode": mode, "ok": False, "failures": ["no passing 5-step ramp"],
                                "surface": t["surface"], "palette": [], "checks": []})
        elif a.snap:
            if not a.order:
                raise InputError("--snap needs --order, e.g. --order blue,orange,teal")
            try:
                with open(a.snap, encoding="utf-8") as fh:
                    ramps = json.load(fh)
            except (OSError, ValueError) as e:
                raise InputError(f"could not read ramps {a.snap}: {e}")
            surface = norm_hex(a.surface or DEFAULT[a.mode]["surface"])
            res = snap(ramps, [s.strip() for s in a.order.split(",") if s.strip()], a.mode, surface, a.pairs)
            if a.json:
                print(json.dumps(res, indent=2))
            else:
                print("snapped: " + ",".join(res["palette"]))
                print(_text_report(res["report"]))
            return 0 if res["report"]["ok"] else 1
        else:
            if not a.palette:
                raise InputError("give a palette, --defaults, --theme or --snap")
            pal = [norm_hex(c) for c in a.palette.split(",") if c.strip()]
            surface = norm_hex(a.surface or DEFAULT[a.mode]["surface"])
            reports.append(check_ordinal(pal, a.mode, surface) if a.ordinal
                           else check_categorical(pal, a.mode, surface, a.pairs))
        ok = all(r["ok"] for r in reports)
        if a.json:
            print(json.dumps(reports[0] if len(reports) == 1 else {"ok": ok, "reports": reports}, indent=2))
        else:
            for r in reports:
                if r.get("checks"):
                    print(_text_report(r))
                else:
                    print(f"{r['kind']} ({r['mode']}): " + ("pass" if r["ok"] else "; ".join(r["failures"])))
        return 0 if ok else 1
    except (InputError, ValueError) as e:
        print(json.dumps({"error": str(e)}))
        return 1
    except Exception as e:  # never a traceback
        print(json.dumps({"error": f"unexpected error ({type(e).__name__}): {e}"}))
        return 1


if __name__ == "__main__":
    sys.exit(main())
