#!/usr/bin/env bash
# Run every skill's tests, plus the repository's own tool checks.
# Python skills run with unittest; TypeScript skills (a package.json) with node --test.
# Same loop as the README, so CI and a local run cannot disagree.
set -uo pipefail
cd "$(dirname "$0")/.."
# complete-audit's tests read the sibling skills from here (as wiki-audit.yml sets it); without it they skip
export REVOPS_SKILLS_ROOT="$PWD/skills"
failed=()
for d in skills/*/; do
  name=$(basename "$d")
  if [ -f "$d/package.json" ]; then
    (cd "$d" && node --test "scripts/**/*.test.ts") || failed+=("$name")
  elif ls "$d"scripts/test_*.py >/dev/null 2>&1; then
    (cd "$d/scripts" && python3 -m unittest -q) || failed+=("$name")
  fi
done
python3 -m unittest -q tools/test_check_shared_copies.py tools/test_check_source_links.py tools/test_skill_robustness.py tools/test_check_tailoring_eval.py tools/test_wiki_lookup.py tools/test_column_synonyms.py tools/test_skill_size.py || failed+=("tools")
python3 tools/check_shared_copies.py || failed+=("shared-copies")
python3 tools/build_profile_guidance.py --check || failed+=("profile-guidance")
if [ ${#failed[@]} -gt 0 ]; then
  echo "FAILED: ${failed[*]}" >&2
  exit 1
fi
echo "all skill tests passed"
