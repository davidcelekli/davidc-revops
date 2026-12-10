#!/bin/sh
# Full bench pipeline for one run, then the gate. Exit status is the gate's (1 = fail).
#   bench/gate.sh <run_id> [run_skills.py args, e.g. --data DIR --keys DIR]
# Env: BENCH_OUT (default bench/out), BENCH_REPORTS (bench/reports), BENCH_BASELINES (bench/baselines),
#      BENCH_FREEZE=1 to freeze this run as the baseline instead of gating it.
set -eu
cd "$(dirname "$0")/.."
[ $# -ge 1 ] || { echo "usage: bench/gate.sh <run_id> [run_skills args]" >&2; exit 2; }
RUN_ID=$1; shift
OUT=${BENCH_OUT:-bench/out}
REPORTS=${BENCH_REPORTS:-bench/reports}
BASELINES=${BENCH_BASELINES:-bench/baselines}
export PYTHONDONTWRITEBYTECODE=1
python3 bench/run_skills.py --run-id "$RUN_ID" --out "$OUT" "$@"
python3 bench/make_cases.py --run-dir "$OUT/$RUN_ID"
if [ "${BENCH_FREEZE:-0}" = 1 ]; then
  exec python3 bench/report.py --cases "$OUT/$RUN_ID/cases" --slot baseline --baselines "$BASELINES"
fi
python3 bench/report.py --cases "$OUT/$RUN_ID/cases" --slot candidate --baselines "$BASELINES" \
  --out "$REPORTS/$RUN_ID"
exec python3 bench/gate.py --report "$REPORTS/$RUN_ID"
