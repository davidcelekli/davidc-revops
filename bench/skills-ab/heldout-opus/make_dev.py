"""Write the profile-fit development set: one decision scenario per chosen bench company, before any skill change.
usage: make_dev.py N_PARALLEL   -> private/dev/scenario-inputs.json and private/dev/scenario-keys.json
Each scenario comes from one simulated company in bench/roster.json (no real company) and one revenue stage. The writer sees the
roster entry only, never the held-out scenarios or keys, and is asked for a decision whose right answer turns on the company's own
mechanics. Profile expectations are written afterwards, from the scenario alone, by profile_keys.py with SET=dev."""
import hashlib, json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
D = os.path.dirname(os.path.abspath(__file__)); OUT = f'{D}/private/dev'
MODEL = 'claude-opus-5-6'
STAGES = ['Marketing and demand', 'Sales and deal execution', 'Contract to cash', 'Delivery and customer success',
          'Renewal and expansion', 'RevOps operating system']
PER_STAGE = 7
# The brief the writers get: the same words as the held-out set.
BRIEF = ('Write a concise decision report, 220–400 words, with up to three ranked actions. Tie the diagnosis to evidence IDs. Give each '
         'first action an accountable role, deliverable and due point. Name any blocking handoff or fallback. Define verification with an '
         'eligible population, a baseline or collection step, and a review window. Identify uncertainty and commercial constraints. Cite '
         'direct sources for material external claims when used. Keep synthetic company evidence separate from public evidence. Do not '
         'describe your evaluation setup or how local guidance was supplied.')
FIELDS = ['name', 'industry', 'archetype', 'model', 'motion', 'size_band', 'staff', 'home_currency', 'currencies', 'fy_start_month',
          'backstory', 'customer_profile', 'org_shape', 'revops_maturity', 'maturity_notes', 'catalogue_kind', 'customer_base', 'events']
ASK = """You write one short business scenario for testing RevOps decision reports. Use only the company below (it is fictional).

COMPANY (bench record)
%s

REVENUE STAGE: %s

Write a scenario in which a leader must make one decision in this stage, and where the right answer turns on at least two of this
company's own mechanics: how it bills or prices, its currencies, who buys and how, its channel or partners, its seasons or fiscal year,
its contract and invoice sequence, its regulation, its team size or org shape. A generic answer that ignores them should be wrong
or weak. Keep it realistic and specific. Do not name any real company, person or product.

Reply with JSON only:
{"context": "one sentence: what the company is (size, what it sells, to whom)",
 "question": "the decision, one sentence",
 "evidence": "4 to 6 evidence items, each starting with an ID like E1:, separated by spaces; 60 to 110 words in all; numbers where useful",
 "trigger": "what prompted the decision, a few words",
 "decision_check": "reviewer-only: the core reading a good report must reach, one or two sentences, without dictating one answer"}"""


def pick():
    roster = json.load(open(os.environ.get('ROSTER', os.path.join(D, '../../roster.json'))))
    roster = roster['companies'] if isinstance(roster, dict) else roster
    order = sorted(roster, key=lambda c: hashlib.sha1(c['slug'].encode()).hexdigest())
    return [(f'D{n + 1:02d}', c, STAGES[n % len(STAGES)]) for n, c in enumerate(order[:PER_STAGE * len(STAGES)])]


def one(job):
    sid, c, stage = job
    out = f'{OUT}/raw/{sid}.json'
    if os.path.exists(out): return sid, 'cached'
    rec = json.dumps({k: c[k] for k in FIELDS if k in c}, ensure_ascii=False)
    for _ in range(3):
        p = subprocess.run(['claude', '-p', ASK % (rec, stage), '--model', MODEL, '--effort', 'medium', '--setting-sources', '',
                            '--disable-slash-commands', '--strict-mcp-config', '--tools', '', '--no-session-persistence',
                            '--output-format', 'json'], cwd=f'{D}/empty', capture_output=True, text=True, stdin=subprocess.DEVNULL,
                           timeout=600)
        try:
            r = json.loads(p.stdout); s = json.loads(re.search(r'\{.*\}', r['result'], re.S).group(0))
            assert all(s.get(k) for k in ('context', 'question', 'evidence', 'trigger', 'decision_check')) and 'E1' in s['evidence']
            break
        except Exception:
            s = None
    if s is None: return sid, 'ERROR'
    s.update(id=sid, slug=c['slug'], stage=stage, cost_usd=r.get('total_cost_usd'))
    json.dump(s, open(out, 'w'), indent=1, ensure_ascii=False)
    return sid, 'ok'


if __name__ == '__main__':
    os.makedirs(f'{OUT}/raw', exist_ok=True); os.makedirs(f'{D}/empty', exist_ok=True)
    jobs = pick()
    with ThreadPoolExecutor(int(sys.argv[1])) as ex:
        for sid, st in ex.map(one, jobs): print(sid, st, flush=True)
    raw = [json.load(open(f'{OUT}/raw/{sid}.json')) for sid, _, _ in jobs if os.path.exists(f'{OUT}/raw/{sid}.json')]
    json.dump({'schema': 'revops-bench.dev-scenarios.v1', 'name': 'profile-fit development set',
               'cases': [{'id': s['id'], 'input': {'id': s['id'], 'context': s['context'], 'question': s['question'],
                                                   'evidence': s['evidence'], 'instruction': BRIEF}, 'expected': {}} for s in raw]},
              open(f'{OUT}/scenario-inputs.json', 'w'), indent=1, ensure_ascii=False)
    json.dump({s['id']: {'stage': s['stage'], 'trigger': s['trigger'], 'decision_check': s['decision_check'], 'slug': s['slug']} for s in raw},
              open(f'{OUT}/scenario-keys.json', 'w'), indent=1, ensure_ascii=False)
    print(len(raw), 'scenarios;', round(sum(s['cost_usd'] or 0 for s in raw), 2), 'USD')
