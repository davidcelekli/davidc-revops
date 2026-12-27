"""Write 2-4 keyed profile-fit expectations per scenario from the scenario alone, before any plan exists.
usage: [SET=dev] profile_keys.py N_PARALLEL   (reads private/[SET/]scenario-inputs.json, writes private/[SET/]profile-keys/<id>.json
and, with SET, the combined private/SET/profile-keys.json)"""
import json, os, subprocess, sys, re
from concurrent.futures import ThreadPoolExecutor
D = os.path.dirname(os.path.abspath(__file__))
MODEL = 'claude-opus-5-6'
PD = f"{D}/private/{os.environ['SET']}" if os.environ.get('SET') else f'{D}/private'
S = json.load(open(f'{PD}/scenario-inputs.json'))['cases']
os.makedirs(f'{PD}/profile-keys', exist_ok=True)
ASK = """You are writing a reviewer-only answer key. Below is a short business scenario that an AI will later answer with a decision report.
Write 2 to 4 PROFILE-FIT expectations: things a good answer must do because of THIS company's particular characteristics
(its size, what it sells, who buys, how it sells and bills, its channel or partners, regulation, seasonality, operating model).
Rules:
- Each expectation must follow from the scenario text; quote the words it rests on.
- Each must be checkable yes/no by reading a report, and would be wrong or irrelevant for a clearly different kind of business.
- Do not restate generic good practice (owners, deadlines, baselines, citing evidence IDs, uncertainty) - other checks cover those.
- Do not require one specific answer to the decision; require that the answer accounts for the characteristic.
- Include one "must not" if the scenario makes a typical-company assumption risky (e.g. a tiny team, a regulated buyer, a usage-billed product).
Reply with JSON only: {"expectations":[{"id":"P1","check":"...","rests_on":"..."}]}

SCENARIO
Company: %s
Decision: %s
Evidence: %s"""
def one(c):
    out = f'{PD}/profile-keys/{c["id"]}.json'
    if os.path.exists(out): return c['id'], 'cached'
    i = c['input']
    p = subprocess.run(['claude', '-p', ASK % (i['context'], i['question'], i['evidence']), '--model', MODEL, '--effort', 'medium',
                        '--setting-sources', '', '--disable-slash-commands', '--strict-mcp-config', '--tools', '', '--no-session-persistence',
                        '--output-format', 'json'], cwd=f'{D}/empty', capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=600)
    r = json.loads(p.stdout); txt = r.get('result', '')
    m = re.search(r'\{.*\}', txt, re.S); k = json.loads(m.group(0))
    assert 2 <= len(k['expectations']) <= 4, k
    k['cost_usd'] = r.get('total_cost_usd')
    json.dump(k, open(out, 'w'), indent=1)
    return c['id'], 'ok'
with ThreadPoolExecutor(int(sys.argv[1])) as ex:
    for i, st in ex.map(one, S): print(i, st, flush=True)
if os.environ.get('SET'):
    json.dump({c['id']: json.load(open(f"{PD}/profile-keys/{c['id']}.json"))['expectations'] for c in S}, open(f'{PD}/profile-keys.json', 'w'), indent=1)
