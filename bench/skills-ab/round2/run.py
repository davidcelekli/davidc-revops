"""Write one report per scenario in one arm. usage: run.py with|without N_PARALLEL slug..."""
import sys, json, os, subprocess, time
from concurrent.futures import ThreadPoolExecutor
AB=os.path.dirname(os.path.abspath(__file__))
arm, par, slugs = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
MODEL='claude-sonnet-5-5'; EFFORT=os.environ.get('EFFORT','low')
WITH=("You have RevOps skills installed, with a RevOps wiki inside the complete-audit skill (.claude/skills/revops-complete-audit/references/wiki). "
      "Before you write, read the skills and wiki pages that apply to these notes, and use them. ")
COMMON=("You may search the web. Answer with the plan only, in Markdown. Do not mention file paths, folder names, skill names or your sources' "
        "file names in the plan.\n\n")
cwd={'with':AB+'/with','without':AB+'/empty'}[arm]
tools={'with':'Skill,Read,Glob,Grep,WebSearch,WebFetch','without':'WebSearch,WebFetch'}[arm]
os.makedirs(f'{AB}/runs/{arm}',exist_ok=True)
def one(slug):
    out=f'{AB}/runs/{arm}/{slug}.json'
    if os.path.exists(out): return slug,'cached'
    sc=json.load(open(f'{AB}/scenarios/{slug}.json'))
    prompt=(WITH if arm=='with' else '')+COMMON+sc['prompt']
    t0=time.time()
    iso=['--setting-sources','project'] if arm=='with' else ['--setting-sources','','--disable-slash-commands']
    p=subprocess.run(['claude','-p',prompt,'--model',MODEL,'--effort',EFFORT,*iso,'--strict-mcp-config','--tools',tools,'--allowedTools',tools,'--no-session-persistence',
                      '--output-format','stream-json','--verbose'],cwd=cwd,capture_output=True,text=True,stdin=subprocess.DEVNULL,timeout=1500)
    wall=time.time()-t0
    uses=[]; res=None; init=None
    for line in p.stdout.splitlines():
        try: e=json.loads(line)
        except Exception: continue
        if e.get('type')=='system' and e.get('subtype')=='init': init={k:e.get(k) for k in ('tools','skills','mcp_servers','model','cwd','plugins')}
        if e.get('type')=='assistant':
            for c in e['message'].get('content',[]):
                if c.get('type')=='tool_use': uses.append({'name':c['name'],'input':c['input']})
        if e.get('type')=='result': res=e
    rec={'slug':slug,'arm':arm,'model':MODEL,'effort':EFFORT,'init':init,'tool_uses':uses,'wall_s':round(wall,1),
         'duration_ms':res and res.get('duration_ms'),'cost_usd':res and res.get('total_cost_usd'),'is_error':(res or {}).get('is_error',True),
         'report':(res or {}).get('result',''),'stderr':p.stderr[-2000:] if p.returncode else ''}
    json.dump(rec,open(out+'.tmp','w'),indent=1); os.replace(out+'.tmp',out)
    return slug,'ok' if not rec['is_error'] and rec['report'] else 'ERROR'
with ThreadPoolExecutor(par) as ex:
    for s,st in ex.map(one,slugs): print(arm,s,st,flush=True)
