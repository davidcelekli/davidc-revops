"""Lane C: twin_export.build shape on the tiny world (the pydantic validation itself needs Python 3.11)."""
import json
import os
import unittest

import c_helpers as h
import twin_export


class TwinBuildTest(unittest.TestCase):
    def test_closed_world_and_horizon(self):
        with open(os.path.join(h.BENCH, "fixtures", "tiny", "world.json"), encoding="utf-8") as fh:
            world = json.load(fh)
        spec = twin_export.build(world)
        principals = {p["principal_id"] for p in spec["principals"]}
        self.assertIn(spec["agent_principal_id"], principals)
        apps = {a["app_id"] for a in spec["apps"]}
        for r in spec["records"]:
            self.assertIn(r["app_id"], apps)
            self.assertLessEqual(r["event_ts"], spec["as_of"])
            if r.get("actor_id"):
                self.assertIn(r["actor_id"], principals)
        kinds = sorted({r["object_kind"] for r in spec["records"]})
        self.assertEqual(kinds, ["account", "call", "message", "opportunity"])
        self.assertEqual(len([r for r in spec["records"] if r["object_kind"] == "opportunity"]),
                         len(world["opportunities"]))


if __name__ == "__main__":
    unittest.main()
