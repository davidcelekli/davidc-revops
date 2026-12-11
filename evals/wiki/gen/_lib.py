"""Shared writer for the case generators. Deterministic: no clocks, no unseeded randomness."""
import csv
import io
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KINDS = {"target", "control", "lens"}
POLARITIES = {"flag", "noflag", "value"}


def _csv_text(rows):
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    for r in rows:
        w.writerow(r)
    return buf.getvalue()


def write_case(cid, skill, title, command, inputs, key):
    """inputs: {relative name: list-of-rows (first row = header) | dict (JSON) | str (raw text)}.
    command: shell template; placeholders {py} {node} {skill} {input} {out} {repo}.
    key: kind, polarity, expected, derivation, wiki [{page, sources}], gap_p0 (str|None), checks [...]."""
    assert key["kind"] in KINDS and key["polarity"] in POLARITIES, cid
    assert key.get("wiki") and all(w.get("page") and w.get("sources") for w in key["wiki"]), cid
    assert key.get("checks"), cid
    cdir = os.path.join(ROOT, "cases", cid)
    idir = os.path.join(cdir, "input")
    os.makedirs(idir, exist_ok=True)
    for name, data in inputs.items():
        p = os.path.join(idir, name)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        if isinstance(data, list):
            text = _csv_text(data)
        elif isinstance(data, dict):
            text = json.dumps(data, indent=1) + "\n"
        else:
            text = data
        with open(p, "w", encoding="utf-8", newline="") as fh:
            fh.write(text)
    with open(os.path.join(cdir, "case.json"), "w") as fh:
        json.dump({"id": cid, "skill": skill, "title": title, "command": command}, fh, indent=1)
        fh.write("\n")
    os.makedirs(os.path.join(ROOT, "keys"), exist_ok=True)
    doc = {"id": cid, "skill": skill}
    doc.update(key)
    with open(os.path.join(ROOT, "keys", cid + ".json"), "w") as fh:
        json.dump(doc, fh, indent=1)
        fh.write("\n")
