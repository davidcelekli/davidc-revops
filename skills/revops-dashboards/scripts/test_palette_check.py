#!/usr/bin/env python3
"""Tests for palette_check.py against independent reference values."""

import json
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import palette_check as pc  # noqa: E402

SKILL = os.path.dirname(HERE)


class Conversions(unittest.TestCase):
    def test_oklab_white_and_black(self):
        L, a, b = pc.oklab("#ffffff")
        self.assertAlmostEqual(L, 1.0, places=3)
        self.assertAlmostEqual(a, 0.0, places=3)
        self.assertAlmostEqual(b, 0.0, places=3)
        self.assertAlmostEqual(pc.oklab("#000000")[0], 0.0, places=6)

    def test_oklch_of_srgb_red(self):
        # CSS Color 4 / Ottosson: sRGB red is oklch(62.80% 0.2577 29.23)
        L, C, h = pc.oklch("#ff0000")
        self.assertAlmostEqual(L, 0.6280, places=3)
        self.assertAlmostEqual(C, 0.2577, places=3)
        self.assertAlmostEqual(h, 29.23, delta=0.05)

    def test_wcag_contrast(self):
        self.assertAlmostEqual(pc.contrast("#000000", "#ffffff"), 21.0, places=6)
        self.assertAlmostEqual(pc.contrast("#ffffff", "#ffffff"), 1.0, places=6)
        # #767676 is the lightest grey that passes 4.5:1 on white; #777777 just fails
        self.assertGreaterEqual(pc.contrast("#767676", "#ffffff"), 4.5)
        self.assertLess(pc.contrast("#777777", "#ffffff"), 4.5)

    def test_cvd_keeps_greys_grey(self):
        # each Machado row sums to 1, so a neutral grey is unchanged under every simulation
        for kind in ("protan", "deutan", "tritan"):
            self.assertLess(pc.delta_e("#808080", "#808080", kind), 1e-6)
            sim = pc.simulate(pc.linear_rgb("#808080"), kind)
            for c in sim:
                self.assertAlmostEqual(c, pc.linear_rgb("#808080")[0], places=3)

    def test_red_green_collapse_under_deutan(self):
        normal = pc.delta_e("#d62728", "#2ca02c")
        deutan = pc.delta_e("#d62728", "#2ca02c", "deutan")
        self.assertGreater(normal, 25)
        self.assertLess(deutan, normal / 3)

    def test_hex_parsing(self):
        self.assertEqual(pc.norm_hex(" #ABCDEF "), "#abcdef")
        self.assertEqual(pc.norm_hex("abc"), "#aabbcc")
        with self.assertRaises(ValueError):
            pc.norm_hex("#12345g")


class Checks(unittest.TestCase):
    def test_greys_fail_chroma_and_cvd(self):
        rep = pc.check_categorical(["#555555", "#666666", "#777777"], "light", "#ffffff")
        self.assertFalse(rep["ok"])
        failing = {c["check"] for c in rep["checks"] if c["state"] == "fail"}
        self.assertIn("chroma floor", failing)
        self.assertIn("normal-vision floor", failing)
        self.assertTrue(any("#555555" in f for f in rep["failures"]))

    def test_red_green_pair_named(self):
        rep = pc.check_categorical(["#c0504d", "#6a9a3a"], "light", "#ffffff")
        self.assertFalse(rep["ok"])
        cvd = next(c for c in rep["checks"] if c["check"] == "CVD separation")
        self.assertEqual(cvd["state"], "fail")
        self.assertEqual(set(cvd["pair"]), {"#c0504d", "#6a9a3a"})

    def test_too_light_is_off_band(self):
        rep = pc.check_categorical(["#2a6fdb", "#ffe680"], "light", "#ffffff")
        band = next(c for c in rep["checks"] if c["check"] == "lightness band")
        self.assertEqual(band["state"], "fail")
        self.assertIn("#ffe680", json.dumps(band))

    def test_all_pairs_is_harder_than_adjacent(self):
        pal = pc.DEFAULT["light"]["categorical"]
        adj = pc.check_categorical(pal, "light", pc.DEFAULT["light"]["surface"])
        allp = pc.check_categorical(pal, "light", pc.DEFAULT["light"]["surface"], pairs="all")
        self.assertTrue(adj["ok"])
        self.assertFalse(allp["ok"])

    def test_ordinal_ramp(self):
        good = pc.check_ordinal(["#6f9de0", "#4a80d6", "#2a62bf", "#1b4a8f"], "light", "#ffffff")
        self.assertTrue(good["ok"], good)
        mixed = pc.check_ordinal(["#9ec1f0", "#e07b39", "#1b4a8f"], "light", "#ffffff")
        self.assertFalse(mixed["ok"])

    def test_snap_picks_passing_steps(self):
        ramps = {
            "blue": ["#dbe7fb", "#a9c6f3", "#6f9fe6", "#3f78d4", "#2558b0", "#173a78"],
            "orange": ["#fde3cc", "#f8b57d", "#ee8a3a", "#cf6a17", "#a24f0c", "#6e3405"],
            "teal": ["#cdeee8", "#86d3c5", "#3fb09e", "#178d7c", "#0c6b5e", "#06463d"],
        }
        res = pc.snap(ramps, ["blue", "orange", "teal"], "light", "#ffffff")
        self.assertTrue(res["report"]["ok"], res)
        for hue, hexv in zip(["blue", "orange", "teal"], res["palette"]):
            self.assertIn(hexv, ramps[hue])


class DefaultPalettes(unittest.TestCase):
    """The pack's shipped palettes pass every hard check in both modes, on their own surfaces."""

    def test_categorical_both_modes(self):
        for mode in ("light", "dark"):
            t = pc.DEFAULT[mode]
            rep = pc.check_categorical(t["categorical"], mode, t["surface"])
            self.assertTrue(rep["ok"], (mode, rep["failures"]))
            cvd = next(c for c in rep["checks"] if c["check"] == "CVD separation")
            self.assertEqual(cvd["state"], "pass", (mode, cvd))
            self.assertEqual(len(t["categorical"]), 8)

    def test_first_three_slots_pass_all_pairs(self):
        for mode in ("light", "dark"):
            t = pc.DEFAULT[mode]
            rep = pc.check_categorical(t["categorical"][:3], mode, t["surface"], pairs="all")
            self.assertTrue(rep["ok"], (mode, rep["failures"]))

    def test_dark_is_not_an_inversion(self):
        self.assertNotEqual(pc.DEFAULT["light"]["categorical"], pc.DEFAULT["dark"]["categorical"])
        # dark marks clear 3:1 on the dark surface
        t = pc.DEFAULT["dark"]
        for c in t["categorical"]:
            self.assertGreaterEqual(pc.contrast(c, t["surface"]), 3.0, c)

    def test_text_tokens_contrast(self):
        for mode in ("light", "dark"):
            rep = pc.check_theme_text(pc.DEFAULT[mode])
            self.assertTrue(rep["ok"], (mode, rep))

    def test_sequential_and_ordinal_ramps(self):
        for mode in ("light", "dark"):
            t = pc.DEFAULT[mode]
            ramp = pc.sequential_ramp(t["sequential"], mode, 7)
            Ls = [pc.oklch(c)[0] for c in ramp]
            self.assertEqual(Ls, sorted(Ls, reverse=(mode == "light")), mode)
            ords = pc.ordinal_ramp(t["sequential"], mode, 5, t["surface"])
            self.assertTrue(pc.check_ordinal(ords, mode, t["surface"])["ok"], (mode, ords))

    def test_diverging_poles_read_as_opposites(self):
        for mode in ("light", "dark"):
            t = pc.DEFAULT[mode]
            neg, pos = t["diverging"]
            self.assertGreater(pc.delta_e(neg, pos, "deutan"), 8)
            self.assertGreater(pc.delta_e(neg, pos, "protan"), 8)


class Cli(unittest.TestCase):
    def run_cli(self, *args):
        p = subprocess.run([sys.executable, os.path.join(HERE, "palette_check.py"), *args],
                           capture_output=True, text=True)
        return p.returncode, p.stdout, p.stderr

    def test_json_report_and_exit_codes(self):
        code, out, err = self.run_cli("--json", "#555555,#666666")
        self.assertEqual(code, 1)
        self.assertFalse(json.loads(out)["ok"])
        self.assertNotIn("Traceback", err)
        code, out, _ = self.run_cli("--json", "--defaults")
        self.assertEqual(code, 0, out)

    def test_bad_hex_is_a_json_error(self):
        code, out, err = self.run_cli("#zzzzzz")
        self.assertEqual(code, 1)
        self.assertIn("error", json.loads(out))
        self.assertNotIn("Traceback", err)


class ThemeFont(unittest.TestCase):
    def test_font_rejects_characters_that_break_the_stylesheet(self):
        for bad in ('Arial", x', "Arial\\", "a;b", "<x>"):
            with self.assertRaises(pc.InputError):
                pc.merge_theme({"font": bad})
        self.assertEqual(pc.merge_theme({"font": "'Segoe UI', Arial"})["font"], "'Segoe UI', Arial")


class TemplateTheme(unittest.TestCase):
    def test_template_theme_loads_and_passes(self):
        theme = pc.load_theme(os.path.join(SKILL, "templates", "theme.json"))
        self.assertEqual(theme["light"]["categorical"], pc.DEFAULT["light"]["categorical"])
        self.assertEqual(theme["dark"]["accent"], pc.DEFAULT["dark"]["accent"])


class DivergingPair(unittest.TestCase):
    def test_diverging_pair_is_not_a_status_colour(self):
        # below/above a reference is not good/bad: neither end may read as the status red or green
        for mode in ("light", "dark"):
            t = pc.DEFAULT[mode]
            for end in t["diverging"]:
                for status in (t["status"]["critical"], t["status"]["good"]):
                    self.assertGreaterEqual(pc.delta_e(end, status), 12, (mode, end, status))
            a, b = t["diverging"]
            for kind in ("protan", "deutan"):
                self.assertGreaterEqual(pc.delta_e(a, b, kind), 8, (mode, kind))


if __name__ == "__main__":
    unittest.main()
