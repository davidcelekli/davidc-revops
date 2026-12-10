"""Lane B1: answer keys from world plants (bench/gen/keys.py). Fast, stdlib only."""

import copy
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
BENCH = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(BENCH, "gen"))
import export_common as ec  # noqa: E402
import keys  # noqa: E402
import validate  # noqa: E402

TINY = os.path.join(BENCH, "fixtures", "tiny", "world.json")
TINY_KEY = os.path.join(BENCH, "fixtures", "tiny", "key.json")
# Documented deviation: a call-notes decoy fires only on a proposed value (Update/Check); "Held back" is the
# skill declining it, which bench/fixtures/tiny/key.json would count as a hit.
DECOY_STATUS = {"tinmarsh-CN-quoted-01", "tinmarsh-CN-rival-01"}


def tiny():
    return ec.load_world(TINY)


class TinyKey(unittest.TestCase):
    def setUp(self):
        self.key = keys.build_key(tiny())
        self.by_id = {c["id"]: c for c in self.key["checks"]}
        with open(TINY_KEY, encoding="utf-8") as fh:
            self.fixture = json.load(fh)

    def test_reproduces_every_fixture_check(self):
        for want in self.fixture["checks"]:
            got = self.by_id.get(want["id"])
            self.assertIsNotNone(got, want["id"])
            if want["id"] in DECOY_STATUS:
                got = copy.deepcopy(got)
                self.assertEqual(got["locate"].pop("regex"), {"status": "^(Update|Check)$"}, want["id"])
            self.assertEqual(got, want, want["id"])

    def test_header_matches_fixture(self):
        for k in ("schema", "slug", "as_of", "world_fingerprint", "tags"):
            self.assertEqual(self.key[k], self.fixture[k], k)

    def test_valid_against_key_schema(self):
        with open(os.path.join(BENCH, "schema", "key.v1.json"), encoding="utf-8") as fh:
            schema = json.load(fh)
        self.assertEqual(validate.validate(self.key, schema), [])

    def test_dashboards_exit_check_per_source_skill(self):
        runs = sorted(c["run"] for c in self.key["checks"] if c["skill"] == "dashboards" and c["finding_type"] == "builds")
        self.assertEqual(runs, sorted(keys.DASHBOARD_SOURCES))

    def test_deterministic(self):
        self.assertEqual(ec.canon(keys.build_key(tiny())), ec.canon(self.key))


class Builders(unittest.TestCase):
    def test_unknown_finding_type_is_an_error_naming_it(self):
        w = tiny()
        w["plants"][0]["finding_type"] = "made_up_finding"
        with self.assertRaises(keys.UnknownFinding) as cm:
            keys.build_key(w)
        self.assertIn("made_up_finding", str(cm.exception))
        self.assertIn(w["plants"][0]["id"], str(cm.exception))

    def test_record_id_picked_by_collection_not_position(self):
        w = tiny()
        p = next(p for p in w["plants"] if p["id"] == "tinmarsh-DA-orphan-01")
        p["record_ids"] = ["E04", "O005"]
        c = next(c for c in keys.build_key(w)["checks"] if c["id"] == "tinmarsh-DA-orphan-01")
        self.assertEqual(c["locate"]["match"]["record_id"], "O005")

    def test_messy_plant_becomes_exit_checks_per_run(self):
        w = tiny()
        w["plants"].append({"archetype_tags": [], "class": "messy", "expected": {
            "handling": "exit 0", "hit": True, "known_gap": None, "output_hint": "exit code 0", "value": None},
            "finding_type": "messy_bom", "id": "tinmarsh-PF-messy-bom", "margin": {
                "direction": "categorical", "metric": "m", "ratio": None, "source": "s", "threshold": None, "value": None},
            "messy_kind": "bom", "record_ids": [], "skill": "pipeline-forecast"})
        w["plants"].append(dict(w["plants"][-1], id="tinmarsh-CN-messy-bom", skill="call-notes"))
        checks = {c["id"]: c for c in keys.build_key(w)["checks"]}
        pf = checks["tinmarsh-PF-messy-bom"]
        self.assertEqual((pf["class"], pf["run"], pf["locate"]), ("messy", "main", {"kind": "exit_code", "code": 0}))
        self.assertEqual(pf["tags"]["messy_kind"], "bom")
        self.assertEqual(sorted(k for k in checks if k.startswith("tinmarsh-CN-messy-bom")),
                         ["tinmarsh-CN-messy-bom-email", "tinmarsh-CN-messy-bom-notes"])

    def test_rep_and_account_keys_use_the_exported_labels(self):
        w = tiny()
        base = next(p for p in w["plants"] if p["id"] == "tinmarsh-DA-orphan-01")
        w["plants"].append(dict(copy.deepcopy(base), id="tinmarsh-TR-leaver-01", skill="territories",
                                finding_type="departed_rep_orphans", record_ids=["E04"]))
        c = next(c for c in keys.build_key(w)["checks"] if c["id"] == "tinmarsh-TR-leaver-01")
        self.assertEqual(c["locate"], {"kind": "json_contains", "pointer": "/rules_of_engagement/leaving_reps",
                                       "value": "Mira Tolland"})

    def test_decoys_always_carry_a_precondition(self):
        for c in keys.build_key(tiny())["checks"]:
            if c["expect"] == {"hit": False}:
                self.assertIn("requires", c, c["id"])

    def test_vocabulary_lists_every_b1_skill(self):
        v = keys.vocabulary()
        for s in ("pipeline-forecast", "deal-journeys", "data-audit", "icp-scoring", "territories", "deal-desk", "renewals"):
            self.assertIn(s, v)


class LaneAContract(unittest.TestCase):
    """Every plant lane A's generator emits must have a key builder (oddfathom: the smallest roster company)."""

    def test_generated_world_keys_build_and_validate(self):
        import subprocess
        import tempfile
        gen = os.path.join(BENCH, "gen", "world.py")
        if not os.path.isfile(gen):
            self.skipTest("lane A's world.py not present")
        with tempfile.TemporaryDirectory() as t:
            p = subprocess.run([sys.executable, gen, "--only", "oddfathom", "--out", t], capture_output=True, text=True,
                               timeout=300)
            self.assertEqual(p.returncode, 0, p.stderr[-500:])
            world = ec.load_world(os.path.join(t, "oddfathom", "world.json"))
        key = keys.build_key(world)          # raises UnknownFinding naming any unmapped plant
        with open(os.path.join(BENCH, "schema", "key.v1.json"), encoding="utf-8") as fh:
            self.assertEqual(validate.validate(key, json.load(fh)), [])
        planted = {p["id"] for p in world["plants"]}
        self.assertEqual(planted, {c["plant_id"] for c in key["checks"] if c["plant_id"]})


if __name__ == "__main__":
    unittest.main()
