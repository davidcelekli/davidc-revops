"""Add up both grading passes for a candidate arm. usage: tally.py CANDIDATE_ARM  -> summary-<arm>.json and verdicts-<arm>.json (no reasons)"""
import json, glob, os, sys, statistics
D = os.path.dirname(os.path.abspath(__file__)); cand = sys.argv[1]
BASE = os.environ.get('BASE', 'without'); TAG = cand + ('' if BASE == 'without' else f'-vs-{BASE}')
SET = os.environ.get('SET', ''); PD = f'{D}/private/{SET}' if SET else f'{D}/private'; OUT = f'{SET}-' if SET else ''
C = ['diagnosis', 'priority', 'ownership', 'verification', 'uncertainty', 'business_fit']
S = {c['id']: c['input'] for c in json.load(open(f'{PD}/scenario-inputs.json'))['cases']}
K = json.load(open(f'{PD}/scenario-keys.json'))
V = {p: {v['id']: v for v in map(lambda f: json.load(open(f)), glob.glob(f'{PD}/verdicts/{TAG}-p{p}/*.json'))} for p in (1, 2)}
ids = sorted(set(V[1]) & set(V[2]))
def arm_stats(side, keep):
    out = {}
    for p in (1, 2):
        vs = [V[p][i][side] for i in keep]
        out[p] = {'six': sum(v[c] == 'pass' for v in vs for c in C), 'all_six': sum(all(v[c] == 'pass' for c in C) for v in vs),
                  'profile': sum(x == 'pass' for v in vs for x in v['profile'].values()), 'profile_n': sum(len(v['profile']) for v in vs),
                  'profile_all': sum(all(x == 'pass' for x in v['profile'].values()) for v in vs),
                  **{c: sum(v[c] == 'pass' for v in vs) for c in C}}
    return {k: (out[1][k] + out[2][k]) / 2 for k in out[1]} | {'by_pass': out}
def block(keep):
    flips = {s: sum(V[1][i][s][c] != V[2][i][s][c] for i in keep for c in C) for s in ('cand', 'base')}
    pf = {s: sum(V[1][i][s]['profile'][k] != V[2][i][s]['profile'].get(k) for i in keep for k in V[1][i][s]['profile']) for s in ('cand', 'base')}
    stage = {}
    for i in keep:
        st = K[i]['stage']; stage.setdefault(st, {'n': 0, 'with': 0, 'without': 0})
        stage[st]['n'] += 6; stage[st]['with'] += sum(V[1][i]['cand'][c] == 'pass' for c in C); stage[st]['without'] += sum(V[1][i]['base'][c] == 'pass' for c in C)
    return {'n': len(keep), 'with': arm_stats('cand', keep), 'without': arm_stats('base', keep),
            'preferred_with': {p: sum(V[p][i]['preferred'] == cand for i in keep) for p in (1, 2)},
            'verdict_changes_between_passes': {'six_checks': flips, 'profile': pf}, 'six_checks_by_stage_pass1': stage}
runs = {a: [json.load(open(f)) for f in glob.glob(f'{PD}/runs/{a}/*.json')] for a in (cand, BASE)}
summ = {'candidate': cand, 'base': BASE, 'all': block(ids), 'without_N42': block([i for i in ids if i != 'N42' or SET]),
        'runs': {a: {'n': len(r), 'median_s': statistics.median(x['wall_s'] for x in r), 'cost_usd': round(sum(x['cost_usd'] or 0 for x in r), 2),
                     'opened_skills': sum(any(u['name'] in ('Skill', 'Read') for u in x['tool_uses']) for x in r),
                     'searched_web': sum(any(u['name'].startswith('Web') for u in x['tool_uses']) for x in r),
                     'models': sorted({x['init']['model'] for x in r})} for a, r in runs.items()},
        'judge_cost_usd': round(sum(v['cost_usd'] or 0 for p in V.values() for v in p.values()), 2)}
json.dump(summ, open(f'{D}/summary-{OUT}{TAG}.json', 'w'), indent=1)
json.dump({i: {p: {'with': {c: V[p][i]['cand'][c] for c in C} | {'profile': V[p][i]['cand']['profile']},
                   'without': {c: V[p][i]['base'][c] for c in C} | {'profile': V[p][i]['base']['profile']},
                   'a_is': V[p][i]['a_is'], 'preferred': V[p][i]['preferred']} for p in (1, 2)} for i in ids},
          open(f'{D}/verdicts-{OUT}{TAG}.json', 'w'), indent=1)
a = summ['all']; print(json.dumps({k: a[k] for k in ('n', 'preferred_with', 'verdict_changes_between_passes')}),
                      '\nwith', {k: v for k, v in a['with'].items() if k != 'by_pass'}, '\nwithout', {k: v for k, v in a['without'].items() if k != 'by_pass'})
