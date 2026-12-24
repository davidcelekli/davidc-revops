#!/usr/bin/env python3
"""The tables revops_profile.py carries to the other skills agree with the audit's own: its segment slugs,
axes and titles with the audit kit, and the profile keys it accepts with run_audit.py's."""
import json
import os
import sys
import unittest

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import revops_profile as rp  # noqa: E402
import run_audit  # noqa: E402


class Tables(unittest.TestCase):
    def test_segments_match_the_audit_kit(self):
        with open(os.path.join(HERE, "..", "references", "audit-kit.json"), encoding="utf-8") as fh:
            kit = json.load(fh)
        self.assertEqual(rp.SEGMENTS, {s["slug"]: (s["axis"], s["title"]) for s in kit["segments"]})

    def test_audit_profile_keys_match_run_audit(self):
        self.assertEqual(rp.AUDIT_KEYS, run_audit.PROFILE_KEYS)

    def test_the_audit_example_profile_reads(self):
        with open(os.path.join(HERE, "..", "examples", "profile.json"), encoding="utf-8") as fh:
            p = rp.read(json.load(fh))
        self.assertEqual(p["shape"], "audit")
        self.assertEqual(p["not_given"], [])


if __name__ == "__main__":
    unittest.main()
