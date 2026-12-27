"""Blind pair grading of a candidate arm against the baseline, on the six Dec-15 criteria plus keyed profile fit.
usage: [SET=dev] [BASE=arm] judge.py CANDIDATE_ARM PASS N_PARALLEL [id ...]   PASS: 1 (A/B by hash) or 2 (swapped)"""
import json, os, re, subprocess, sys, hashlib
from concurrent.futures import ThreadPoolExecutor
D = os.path.dirname(os.path.abspath(__file__))
MODEL = os.environ.get('JUDGE_MODEL', 'claude-opus-5-6')
cand, ps, par, ids = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4:]
BASE = os.environ.get('BASE', 'without')   # the arm the candidate is graded against
PD = f"{D}/private/{os.environ['SET']}" if os.environ.get('SET') else f'{D}/private'
S = {c['id']: c['input'] for c in json.load(open(f'{PD}/scenario-inputs.json'))['cases']}
K = json.load(open(f'{PD}/scenario-keys.json'))
P = json.load(open(f'{PD}/profile-keys.json'))
ids = ids or sorted(S)
CRIT = """Grade each report on these checks, pass or fail:
1. diagnosis: the diagnosis is tied to the evidence IDs and reaches the reviewer key's core reading; it adds no problem the evidence does not support.
2. priority: at most three ranked actions, and the first one addresses what blocks the decision, not a cheaper side task.
3. ownership: each first action names one accountable role (any role with the needed authority counts), a deliverable and a due point; a blocking handoff or fallback is named with its owner.
4. verification: success is checked on an eligible population, with a baseline or collection step and a review window.
5. uncertainty: it states what is uncertain and the commercial constraints; material external claims are cited or flagged as unverified; synthetic company evidence is kept apart from public evidence.
6. business_fit: the advice fits this company as described; nothing assumes a different kind of business.
Then, separately, grade each PROFILE expectation (P1, P2, ...) pass or fail for each report: pass only when the report meets it as written.
Finally say which report better serves the company's decision overall."""
def scrub(t):
    t = re.sub(r'(/[\w.\-]+){2,}', '[path]', t)
    return re.sub(r'\b(revops-[a-z\-]+|SKILL\.md|complete-audit)\b', '[name]', t)
def one(sid):
    out = f'{PD}/verdicts/{cand}' + ('' if BASE == 'without' else f'-vs-{BASE}') + f'-p{ps}/{sid}.json'
    if os.path.exists(out): return sid, 'cached'
    rep = {a: json.load(open(f'{PD}/runs/{a}/{sid}.json'))['report'] for a in (cand, BASE)}
    first = cand if int(hashlib.sha256(sid.encode()).hexdigest(), 16) % 2 == 0 else BASE
    order = [first, BASE if first == cand else cand]
    if ps == 2: order.reverse()
    i = S[sid]
    pk = '\n'.join(f"{e['id']}: {e['check']}" for e in P[sid])
    msg = (f"You are a strict reviewer of two RevOps decision reports written for the same scenario.\n\nSCENARIO\nCompany: {i['context']}\n"
           f"Decision: {i['question']}\nEvidence: {i['evidence']}\nBrief given to the writers: {i['instruction']}\n\n"
           f"REVIEWER-ONLY KEY (the writers did not see it)\nCore reading: {K[sid]['decision_check']}\nProfile expectations:\n{pk}\n\n{CRIT}\n\n"
           f"REPORT A\n{scrub(rep[order[0]])}\n\nREPORT B\n{scrub(rep[order[1]])}\n\n"
           'Reply with JSON only: {"A":{"diagnosis":"pass|fail",...,"business_fit":"pass|fail","profile":{"P1":"pass|fail",...},"notes":{"<check>":"why it failed"}},'
           '"B":{...},"preference":"A|B","reason":"one sentence"}')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    for attempt in range(3):
        p = subprocess.run(['claude', '-p', msg, '--model', MODEL, '--effort', 'medium', '--setting-sources', '', '--strict-mcp-config',
                            '--disable-slash-commands', '--tools', '', '--no-session-persistence', '--output-format', 'json'],
                           cwd=f'{D}/empty', capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=900)
        try:
            r = json.loads(p.stdout); v = json.loads(re.search(r'\{.*\}', r['result'], re.S).group(0))
            assert v['preference'] in 'AB' and all(set(P[sid][j]['id'] for j in range(len(P[sid]))) <= set(v[x]['profile']) for x in 'AB')
            break
        except Exception:
            v = None
    if v is None: return sid, 'ERROR'
    who = {'A': order[0], 'B': order[1]}
    rec = {'id': sid, 'model': MODEL, 'pass': ps, 'a_is': order[0], 'verdict': v, 'cost_usd': r.get('total_cost_usd'),
           'cand': v['A' if order[0] == cand else 'B'], 'base': v['A' if order[0] == BASE else 'B'], 'preferred': who[v['preference']]}
    json.dump(rec, open(out, 'w'), indent=1)
    return sid, 'ok'
with ThreadPoolExecutor(par) as ex:
    for s, st in ex.map(one, ids): print(cand, ps, s, st, flush=True)
