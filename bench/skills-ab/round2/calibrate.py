"""Judge repeatability with Gradia's calibration statistics (gradia.judges.calibration): the same pairs graded twice,
the second time with plans A and B swapped. Credit: Gradia (https://www.gradiahq.com); called by path, no code copied."""
import sys, os, json, glob
sys.dont_write_bytecode = True
sys.path.insert(0, os.environ['GRADIA_HOME'])
from gradia.judges.calibration import HUMAN_AI, evaluate_calibration, directional_stats, wilson_interval
AB = os.path.dirname(os.path.abspath(__file__))
C = ['diagnosis', 'priority', 'ownership', 'verification', 'uncertainty', 'business_fit']
first = {json.load(open(f))['slug']: json.load(open(f)) for f in glob.glob(AB + '/verdicts/*.json')}
second = {json.load(open(f))['slug']: json.load(open(f)) for f in glob.glob(AB + '/verdicts_swapped/*.json')}
S = sorted(set(first) & set(second)); out = {'pairs_regraded': len(S), 'criteria': {}}
allp = []
for c in C:
    pairs = [(5 if first[s][a][c]['pass'] else 0, 5 if second[s][a][c]['pass'] else 0) for s in S for a in ('with', 'without')]
    allp += pairs
    r = evaluate_calibration(pairs, HUMAN_AI, reference_first=True)
    st = r.stats.model_dump(mode='json')
    out['criteria'][c] = {'n': len(pairs), 'agreement': st.get('exact_pct'), 'kappa': st.get('kappa'), 'wilson_lb_agreement': r.wilson_lb_exact,
                          'meets_gradia_targets': r.passed, 'blockers': r.blockers}
r = evaluate_calibration(allp, HUMAN_AI, reference_first=True); st = r.stats.model_dump(mode='json')
out['all_checks'] = {'n': len(allp), 'agreement': st.get('exact_pct'), 'kappa': st.get('kappa'), 'wilson_lb_agreement': r.wilson_lb_exact, 'meets_gradia_targets': r.passed, 'blockers': r.blockers}
pref = sum(first[s]['preferred'] == second[s]['preferred'] for s in S)
out['preference_agreement'] = {'same': pref, 'of': len(S), 'wilson_95': wilson_interval(pref, len(S))}
print(json.dumps(out, indent=1)); json.dump(out, open(AB + '/judge_calibration.json', 'w'), indent=1)
