"""Export practitioner prompts or score skill and wiki routing from an agent trace."""

import argparse
import json
import math
import statistics
from pathlib import Path, PurePosixPath

BENCH = Path(__file__).resolve().parent
SKILLS = BENCH.parent / "skills"
WIKI = SKILLS / "revops-complete-audit" / "references" / "wiki"
QUESTIONS = BENCH / "fixtures" / "wiki-practitioner-questions.json"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def load_questions(path=QUESTIONS):
    questions = read_json(path)
    if not isinstance(questions, list) or not questions:
        raise ValueError("questions must be a non-empty list")
    ids = set()
    for case in questions:
        case_id = case["id"]
        if not case_id or case_id in ids:
            raise ValueError(f"duplicate or empty question ID {case_id!r}")
        ids.add(case_id)
        if not case["question"].strip() or not case["review"].strip():
            raise ValueError(f"{case_id}: question and review criteria are required")
        pages = case["pages"]
        if not pages or len(set(pages)) != len(pages):
            raise ValueError(f"{case_id}: provide distinct essential wiki pages")
        for name in pages:
            page = PurePosixPath(name)
            if page.is_absolute() or ".." in page.parts or not (WIKI / name).is_file():
                raise ValueError(f"{case_id}: unknown wiki page {name!r}")
        skill = case["skill"]
        if skill is not None and ("/" in skill or not skill.startswith("revops-") or not (SKILLS / skill / "SKILL.md").is_file()):
            raise ValueError(f"{case_id}: unknown skill {skill!r}")
    return questions


def measurement(attempt, key):
    value = attempt.get(key)
    if value is None:
        return None
    if (isinstance(value, bool) or not isinstance(value, (int, float))
            or not math.isfinite(value) or value < 0):
        raise ValueError(f"{key} must be a finite nonnegative number")
    return value


def score(questions, attempts):
    if not isinstance(attempts, dict):
        raise ValueError("attempts must be an object keyed by question ID")
    unknown = set(attempts) - {case["id"] for case in questions}
    if unknown:
        raise ValueError("unknown question IDs: " + ", ".join(sorted(unknown)))
    rows = []
    for case in questions:
        case_id = case["id"]
        if case_id not in attempts:
            rows.append({"id": case_id, "answered": False, "route_pass": False})
            continue
        attempt = attempts[case_id]
        if not isinstance(attempt, dict) or not {"answer", "skill", "page_reads"} <= attempt.keys():
            raise ValueError(f"{case_id}: provide an answer, skill and page_reads")
        reads = attempt["page_reads"]
        answer = attempt["answer"]
        if not isinstance(reads, list) or any(not isinstance(page, str) for page in reads):
            raise ValueError(f"{case_id}: page_reads must be a list of wiki paths")
        if not isinstance(answer, str):
            raise ValueError(f"{case_id}: answer must be text")
        expected = set(case["pages"])
        pages_missing = sorted(expected - set(reads))
        matched_skill = attempt["skill"] == case["skill"]
        rows.append({"id": case_id, "answered": bool(answer.strip()), "skill_matches": matched_skill,
                     "missing_pages": pages_missing, "page_reads": len(reads),
                     "reads_beyond_reference": len(reads) - len(expected & set(reads)),
                     "route_pass": bool(answer.strip()) and matched_skill and not pages_missing,
                     "input_tokens": measurement(attempt, "input_tokens"),
                     "output_tokens": measurement(attempt, "output_tokens"),
                     "elapsed_s": measurement(attempt, "elapsed_s"),
                     "cost": measurement(attempt, "cost"),
                     "review": case["review"], "answer": answer})
    measured = {}
    for key in ("page_reads", "reads_beyond_reference", "input_tokens", "output_tokens", "elapsed_s", "cost"):
        values = [row[key] for row in rows if row.get(key) is not None]
        measured[key] = {"n": len(values), "median": statistics.median(values) if values else None}
    return {"cases": len(rows), "answered": sum(row["answered"] for row in rows),
            "routes_passed": sum(row["route_pass"] for row in rows), "measurements": measured, "results": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--questions", type=Path, default=QUESTIONS)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="validate reference paths and skill names")
    mode.add_argument("--prompts", action="store_true", help="write question text without references")
    mode.add_argument("--attempts", type=Path, help="score supplied JSON traces")
    args = parser.parse_args()
    try:
        questions = load_questions(args.questions)
        if args.check:
            result = {"cases": len(questions), "ok": True}
        elif args.prompts:
            result = [{field: case[field] for field in ("id", "question")} for case in questions]
        else:
            result = score(questions, read_json(args.attempts))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
