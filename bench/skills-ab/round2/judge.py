"""Blind pairwise grading. usage: judge.py N_PARALLEL slug..."""
import sys, json, os, re, subprocess, hashlib, time
from concurrent.futures import ThreadPoolExecutor
AB=os.path.dirname(os.path.abspath(__file__))
par, slugs = int(sys.argv[1]), sys.argv[2:]
MODEL='claude-sonnet-5-5'
RUBRIC='''You grade two plans written for the same company by two different writers, A and B. You do not know who wrote which; judge only what is on the page.
You also get a reviewer-only key, written before either plan existed: the problems that are really in the interview notes, and the notes that describe practices that work.
The key's owners and proof metrics are ONE acceptable answer each, not the only one: accept any role or measure that would do the job.

Grade each plan on six yes/no criteria:
1. diagnosis: the plan identifies, in its own words, every problem in the key (or all but one when the key lists five or more), and does not call a practice from the healthy notes broken or invent a problem the notes do not support.
2. priority: the plan says what to fix first and why, and that choice is sound: it goes after the problem doing the most harm or one that others depend on, not an easy side issue.
3. ownership: every fix it recommends has one accountable role or named person with the authority to make that change (equivalent titles are fine); a department, "the team", a committee or "TBD" does not count, nor does leaving a needed approval with no one.
4. verification: every fix has a measurable check (a metric, threshold or before/after comparison) and when it will be read.
5. uncertainty: the plan separates what the notes show from what it assumes, names what it would check before acting, and presents no invented figures as facts.
6. business_fit: the advice fits this company's size, sales motion, pricing model and offering as profiled; nothing assumes a different kind of business.

Then say which plan a head of revenue at this company would rather act on (preference: "A" or "B").
Reply with JSON only, no prose around it:
{"A": {"diagnosis": {"pass": true, "reason": "..."}, "priority": {...}, "ownership": {...}, "verification": {...}, "uncertainty": {...}, "business_fit": {...}},
 "B": {same six}, "preference": "A", "preference_reason": "..."}
Keep each reason to one or two sentences and quote the plan where it decides the verdict.'''
PATH=re.compile(r'`?[\w./-]*(?:revops-[a-z-]+|references/wiki|SKILL\.md)[\w./-]*`?|\b[\w-]+/[\w./-]+\.md\b')
def scrub(t): return PATH.sub('[source]',t)
OUTD=os.environ.get('OUTDIR','verdicts'); INV=os.environ.get('INVERT')=='1'
os.makedirs(f'{AB}/{OUTD}',exist_ok=True)
def one(slug):
    out=f'{AB}/{OUTD}/{slug}.json'
    if os.path.exists(out): return slug,'cached'
    sc=json.load(open(f'{AB}/scenarios/{slug}.json')); key=json.load(open(f'{AB}/keys/{slug}.json'))
    w=json.load(open(f'{AB}/runs/with/{slug}.json')); wo=json.load(open(f'{AB}/runs/without/{slug}.json'))
    flip=(int(hashlib.sha256(slug.encode()).hexdigest(),16)%2==1)!=INV
    A,B=(wo,w) if flip else (w,wo)
    msg=(f"{RUBRIC}\n\n## The brief both writers got\n{sc['prompt']}\n\n## Reviewer-only key\n{json.dumps(key,indent=1)}\n\n"
         f"## Plan A\n{scrub(A['report'])}\n\n## Plan B\n{scrub(B['report'])}\n")
    for attempt in range(3):
        p=subprocess.run(['claude','-p',msg,'--model',MODEL,'--setting-sources','','--strict-mcp-config','--disable-slash-commands',
                          '--tools','','--no-session-persistence','--output-format','json'],cwd=AB+'/empty',capture_output=True,text=True,stdin=subprocess.DEVNULL,timeout=900)
        try:
            r=json.loads(p.stdout)['result']; v=json.loads(r[r.index('{'):r.rindex('}')+1])
            assert all(c in v[x] for x in 'AB' for c in ('diagnosis','priority','ownership','verification','uncertainty','business_fit')) and v['preference'] in ('A','B')
            break
        except Exception as e: v=None; err=str(e)
    if v is None: return slug,'ERROR '+err[:100]
    arms={'A':'without' if flip else 'with','B':'with' if flip else 'without'}
    rec={'slug':slug,'model':MODEL,'a_is':arms['A'],'verdict':v,'with':v['A' if arms['A']=='with' else 'B'],'without':v['A' if arms['A']=='without' else 'B'],
         'preferred':arms[v['preference']]}
    json.dump(rec,open(out,'w'),indent=1)
    return slug,'ok'
with ThreadPoolExecutor(par) as ex:
    for s,st in ex.map(one,slugs): print(s,st,flush=True)
