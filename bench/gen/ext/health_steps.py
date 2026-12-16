#!/usr/bin/env python3
"""Small steps between two skill runs, for the health_options jobs. Files only; nothing here opens a connection.

    health_steps.py tree DIR OUT              list the files under DIR
    health_steps.py gather DIR OUT            every text file under DIR, one after the other
    health_steps.py put FILES TEXT            write TEXT to each file matching FILES (an edit by hand)
    health_steps.py sql FILES TEXT            put TEXT in place of the query in each exported query file
    health_steps.py copy FROM TO
    health_steps.py copytree FROM TO
    health_steps.py offline OUT SCRIPT ARGS   run SCRIPT with a Redash address that nothing answers and no API key, so it
                                              cannot send; keep its output and exit code as JSON, and exit 0
"""
import glob
import json
import os
import shutil
import subprocess
import sys


def main(job, *args):
    if job == "tree":
        root, out = args
        names = sorted(os.path.relpath(os.path.join(d, f), root).replace(os.sep, "/") for d, _, fs in os.walk(root) for f in fs)
        with open(out, "w", encoding="utf-8") as fh:
            fh.write("\n".join(n for n in names if not n.startswith("run.")) + "\n")
    elif job == "gather":
        root, out = args
        paths = sorted(os.path.join(d, f) for d, _, fs in os.walk(root) for f in fs if f.endswith((".html", ".sql", ".json", ".css", ".js", ".md")))
        with open(out, "w", encoding="utf-8") as fh:
            for p in paths:
                with open(p, encoding="utf-8") as src:
                    fh.write(src.read() + "\n")
    elif job in ("put", "sql"):
        paths = glob.glob(args[0])
        if not paths:
            raise SystemExit(f"no file matches {args[0]}")
        for p in paths:
            body = args[1] + "\n"
            if job == "sql":
                with open(p, encoding="utf-8") as fh:
                    body = json.dumps({**json.load(fh), "query": args[1]}, indent=2) + "\n"
            with open(p, "w", encoding="utf-8") as fh:
                fh.write(body)
    elif job == "copytree":
        shutil.copytree(*args)
    elif job == "copy":
        with open(args[0], "rb") as src, open(args[1], "wb") as fh:
            fh.write(src.read())
    elif job == "offline":
        out, *cmd = args
        env = {k: v for k, v in os.environ.items() if not k.upper().startswith("REDASH")}
        env["REDASH_URL"] = "http://redash.invalid"
        r = subprocess.run([sys.executable, *cmd], capture_output=True, text=True, timeout=120, env=env)
        with open(out, "w", encoding="utf-8") as fh:
            json.dump({"exit_code": r.returncode, "said": r.stdout + r.stderr}, fh, indent=1)
    else:
        raise SystemExit(f"unknown step {job}")


if __name__ == "__main__":
    main(*sys.argv[1:])
