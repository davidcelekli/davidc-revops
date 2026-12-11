#!/usr/bin/env python3
"""Write every case and answer key from gen/*.py (deterministic). Run before freezing; never after a skill run."""
import glob
import importlib.util
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "gen"))


def main():
    only = sys.argv[1:]
    for p in sorted(glob.glob(os.path.join(HERE, "gen", "*.py"))):
        name = os.path.basename(p)[:-3]
        if name.startswith("_") or (only and name not in only):
            continue
        spec = importlib.util.spec_from_file_location(name, p)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        for d in glob.glob(os.path.join(HERE, "cases", mod.PREFIX + "-*")):
            shutil.rmtree(d)
        for k in glob.glob(os.path.join(HERE, "keys", mod.PREFIX + "-*.json")):
            os.remove(k)
        n = mod.build()
        print(f"{name}: {n} cases")


if __name__ == "__main__":
    main()
