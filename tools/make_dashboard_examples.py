#!/usr/bin/env python3
"""Rebuild the revops-dashboards examples.

Writes only examples/dashboards/:
  <skill>.html            one --from-skill dashboard for each example folder in PRESETS (the pipeline one
                          also reads sample-data/ through --source-data, for its bookings pacing chart)
  template.html           the full spec in skills/revops-dashboards/templates/dashboard.json
  revenue.html            skills/revops-dashboards/templates/revenue_overview.json (data from tools/make_revenue_data.py)
  redash_export/          one --redash export (the pipeline-forecast dashboard)

Each build runs in a temporary folder; only the finished HTML and the export are copied over.
Standard library only. Exit 0, or 1 with a JSON error.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(ROOT, "skills", "revops-dashboards")
BUILD = os.path.join(SKILL, "scripts", "build_dashboard.py")
OUT = os.path.join(ROOT, "examples", "dashboards")
PRESETS = ("pipeline-forecast", "deal-desk", "territories", "icp-scoring", "data-audit", "call-notes", "renewals")
EXPORT_FROM = "pipeline-forecast"


def build(args, tmp):
    p = subprocess.run([sys.executable, BUILD, *args, "--out", tmp], capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(p.stdout.strip() or p.stderr.strip())
    return json.loads(p.stdout)


def main():
    os.makedirs(OUT, exist_ok=True)
    done = []
    with tempfile.TemporaryDirectory(prefix="dash-examples-") as tmp:
        jobs = [(name, ["--from-skill", os.path.join(ROOT, "examples", name)]
                 + (["--redash"] if name == EXPORT_FROM else [])
                 + (["--source-data", os.path.join(ROOT, "sample-data")] if name == "pipeline-forecast" else []))
                for name in PRESETS]
        jobs.append(("template", ["--spec", os.path.join(SKILL, "templates", "dashboard.json")]))
        jobs.append(("revenue", ["--spec", os.path.join(SKILL, "templates", "revenue_overview.json")]))
        for name, args in jobs:
            work = os.path.join(tmp, name)
            res = build(args, work)
            shutil.copyfile(os.path.join(work, "dashboard.html"), os.path.join(OUT, name + ".html"))
            if name == EXPORT_FROM:
                dest = os.path.join(OUT, "redash_export")
                if os.path.isdir(dest):
                    shutil.rmtree(dest)
                shutil.copytree(os.path.join(work, "redash_export"), dest)
            done.append({"name": name, "bytes": res["bytes"], "widgets": res["widgets"]})
    print(json.dumps({"written": "examples/dashboards", "dashboards": done}))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:  # one JSON line, no traceback
        print(json.dumps({"error": str(e)}))
        sys.exit(1)
