"""Write one decision report per held-out scenario in one arm.
usage: [SET=dev] run.py ARM N_PARALLEL [id ...]   ARM: without | with | main | rewrite | shell | pack-<name>, optionally @N for writing N
(cwd for arms with skills: arms/<ARM without @N>, holding .claude/skills). SET names a scenario set under private/ (default: the held-out 50).
shell: the skills with a shell limited to the wiki search script, and a sentence telling the writer to search the wiki first."""
import json, os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
D = os.path.dirname(os.path.abspath(__file__))
MODEL = os.environ.get('MODEL', 'claude-opus-5-6'); EFFORT = os.environ.get('EFFORT', 'low')
arm, par, ids = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
base = arm.split('@')[0]   # arm@2 is a second writing of arm
P = f"{D}/private/{os.environ['SET']}" if os.environ.get('SET') else f'{D}/private'
S = {c['id']: c['input'] for c in json.load(open(f'{P}/scenario-inputs.json'))['cases']}
ids = ids or sorted(S)
WITH = ("You have RevOps skills installed (.claude/skills), with a RevOps wiki inside the complete-audit skill. "
        "Before you write, read the skills and wiki pages that apply, and use them. ")
PACK = "You have revenue-operations skills installed (.claude/skills). Before you write, read the skills that apply, and use them. "
Q = 'python3 .claude/skills/revops-complete-audit/scripts/wiki_query.py'
SHELL = WITH + f'Search the wiki before you write: run `{Q} search "<your question>"`, then read the pages it returns. '
COMMON = "You may search the web. Answer with the report only, in Markdown. Do not mention file paths, folder names, skill names or your sources' file names.\n\n"
cwd = f'{D}/empty' if base == 'without' else f'{D}/arms/{base}'
tools = 'WebSearch,WebFetch' if base == 'without' else 'Skill,Read,Glob,Grep,WebSearch,WebFetch' + (',Bash' if base == 'shell' else '')
allowed = tools.replace('Bash', f'Bash({Q}:*)')
lead = '' if base == 'without' else SHELL if base == 'shell' else WITH if base in ('with', 'main', 'rewrite') or base.startswith('cand') else PACK
os.makedirs(f'{P}/runs/{arm}', exist_ok=True)
def prompt(i):
    return f"{lead}{COMMON}Company: {i['context']}\nDecision: {i['question']}\nEvidence: {i['evidence']}\n\n{i['instruction']}"
def one(sid):
    out = f'{P}/runs/{arm}/{sid}.json'
    if os.path.exists(out): return sid, 'cached'
    iso = ['--setting-sources', 'project'] if base != 'without' else ['--setting-sources', '', '--disable-slash-commands']
    t0 = time.time()
    p = subprocess.run(['claude', '-p', prompt(S[sid]), '--model', MODEL, '--effort', EFFORT, *iso, '--strict-mcp-config', '--tools', tools,
                        '--allowedTools', allowed, '--no-session-persistence', '--output-format', 'stream-json', '--verbose'],
                       cwd=cwd, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=1500)
    uses, res, init = [], None, None
    for line in p.stdout.splitlines():
        try: e = json.loads(line)
        except ValueError: continue
        if e.get('type') == 'system' and e.get('subtype') == 'init':
            init = {k: e.get(k) for k in ('tools', 'skills', 'mcp_servers', 'model')}
        if e.get('type') == 'assistant':
            uses += [{'name': c['name'], 'input': c['input']} for c in e['message'].get('content', []) if c.get('type') == 'tool_use']
        if e.get('type') == 'result': res = e
    rec = {'id': sid, 'arm': arm, 'model': MODEL, 'effort': EFFORT, 'init': init, 'tool_uses': uses, 'wall_s': round(time.time() - t0, 1),
           'cost_usd': res and res.get('total_cost_usd'), 'usage': res and res.get('usage'), 'is_error': (res or {}).get('is_error', True),
           'report': (res or {}).get('result', ''), 'stderr': p.stderr[-2000:] if p.returncode else ''}
    json.dump(rec, open(out + '.tmp', 'w'), indent=1); os.replace(out + '.tmp', out)
    return sid, 'ok' if not rec['is_error'] and rec['report'] else 'ERROR'
with ThreadPoolExecutor(par) as ex:
    for s, st in ex.map(one, ids): print(arm, s, st, flush=True)
