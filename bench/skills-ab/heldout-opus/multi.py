"""Average the tallies of several writings of the same pair of arms. usage: multi.py OUT TAG [TAG ...]
Each TAG names a summary-<TAG>.json written by tally.py (for example main-vs-rewrite, main@2-vs-rewrite@2). Writes
summary-<OUT>.json with the mean of each measure over the writings and its range (min, max), for the candidate and the base."""
import json, os, sys
D = os.path.dirname(os.path.abspath(__file__)); out, tags = sys.argv[1], sys.argv[2:]
S = [json.load(open(f'{D}/summary-{t}.json'))['all'] for t in tags]
KEYS = ['six', 'all_six', 'profile', 'profile_all', 'priority', 'ownership']
def agg(side):
    return {k: {'mean': round(sum(s[side][k] for s in S) / len(S), 2), 'min': min(s[side][k] for s in S), 'max': max(s[side][k] for s in S)}
            for k in KEYS}
pref = [sum(s['preferred_with'].values()) / 2 for s in S]
res = {'writings': tags, 'n_scenarios': S[0]['n'], 'candidate': agg('with'), 'base': agg('without'),
       'preferred_candidate': {'mean': round(sum(pref) / len(pref), 2), 'min': min(pref), 'max': max(pref)},
       'profile_gap_per_writing': [s['with']['profile'] - s['without']['profile'] for s in S]}
json.dump(res, open(f'{D}/summary-{out}.json', 'w'), indent=1)
print(json.dumps({k: res[k] for k in ('writings', 'profile_gap_per_writing', 'preferred_candidate')}))
print('candidate', {k: v['mean'] for k, v in res['candidate'].items()}); print('base', {k: v['mean'] for k, v in res['base'].items()})
