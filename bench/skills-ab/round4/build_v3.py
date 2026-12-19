"""Build a third, fresh set of scenarios: for each company a revenue stage that neither set 1 nor set 2 used, with notes neither used, (one revenue stage per company) and reviewer-only keys, then freeze them by hash."""
import sys, json, os, hashlib, glob
B=os.environ.get('BENCH') or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V1=os.environ.get('V1_SCENARIOS'); V2=os.environ.get('V2_SCENARIOS')
sys.path.insert(0,B+'/gen'); os.chdir(B)
import export_common as ec
from ext import service_catalog as cat, service_audit as sa
OUT=os.path.dirname(os.path.abspath(__file__))
kit=json.load(open('../skills/revops-complete-audit/references/audit-kit.json'))
QT={q['id']:q for q in kit['questions']}
FM={f['slug']:f for f in kit['failure_modes']}
MT={k.split('/')[-1][:-3]:v for k,v in kit['titles'].items() if k.startswith('/metrics/')}
SEGT={s['slug']:s['title'] for s in kit['segments']}
STAGES=[s['path'].split('/')[-1][:-3] for s in sorted(kit['stages'],key=lambda s:s['order'])]
STT={s['path'].split('/')[-1][:-3]:s['title'] for s in kit['stages']}
slugs=sorted(os.listdir('worlds')); slugs=[s for s in slugs if os.path.isfile(f'worlds/{s}/world.json')]
assert len(slugs)==100,len(slugs)
os.makedirs(OUT+'/scenarios',exist_ok=True); os.makedirs(OUT+'/keys',exist_ok=True)
man={}
import collections
info={}
for slug in slugs:
    w=ec.load_world(f'worlds/{slug}/world.json'); prof=sa.profile(w); segs=[v for vs in prof['segments'].values() for v in vs]
    plan=cat.plan(slug,segs); st=lambda q: QT[q]['stage'].split('/')[-1][:-3]
    used=set()
    for VV in (V1,V2):
        k1=json.load(open(VV.replace('/scenarios','/keys')+f'/{slug}.json'))
        used|={p['note'] for p in k1['problems']}|set(k1['healthy_notes'])
    plan={'sick':{m:(q,t) for m,(q,t) in plan['sick'].items() if t not in used},'well':{m:(q,t) for m,(q,t) in plan['well'].items() if t not in used}}
    info[slug]=(w,segs,plan,collections.Counter(st(q) for _,(q,_t) in [*plan['sick'].items(),*plan['well'].items()]),collections.Counter(st(q) for _,(q,_t) in plan['sick'].items()))
cap=collections.Counter(); asg={}
v1=collections.defaultdict(set)
for VV in (V1,V2):
    for f in glob.glob(VV+'/*.json'):
        d=json.load(open(f)); v1[d['slug']].add(next(x for x in STAGES if STT[x]==d['stage']))
for nn,kk,s,stg in sorted(((n[x],k[x],s,x) for s,(_,_,_,n,k) in info.items() for x in n if k[x]>=1 and x not in v1[s]),reverse=True):
    if s in asg or cap[stg]>=17: continue
    asg[s]=stg; cap[stg]+=1
print('assigned',len(asg),'of',len(slugs),'unassigned',sorted(set(slugs)-set(asg)))
for slug in [s for s in slugs if s in asg]:
    w,segs,plan,n,k=info[slug]; c=w['company']; stage=asg[slug]
    st=lambda q: QT[q]['stage'].split('/')[-1][:-3]
    order=[stage]+[x for x in STAGES if x!=stage]
    scope=[stage]
    for x in sorted((x for x in STAGES if x!=stage), key=lambda x:(-n[x],STAGES.index(x))):
        if sum(n[y] for y in scope)>=3: break
        scope.append(x)
    sick=[(m,q,t) for m,(q,t) in plan['sick'].items() if st(q) in scope]
    well=[(m,q,t) for m,(q,t) in plan['well'].items() if st(q) in scope]
    qa=sorted([(q,t) for _,q,t in sick]+[(q,t) for _,q,t in well], key=lambda x:(QT[x[0]]['page_title'],x[0]))
    seg_words=', '.join(SEGT.get(s,s) for s in segs)
    arr=f"about {c['home_currency']} {c['arr']/1e6:.0f}M in annual revenue" if c.get('arr') else ''
    notes='\n'.join(f"- {QT[q]['page_title']}: {t}" for q,t in qa)
    area=' and '.join(STT[x][0].lower()+STT[x][1:] for x in scope)
    prompt=(f"{c['name']} is a {c['industry'].lower()} company with {c['staff']} staff and {arr}. {c['backstory']}\n"
            f"Profile: {seg_words}.\n\n"
            f"You have just joined as head of revenue operations. Below are your notes from interviews with the team about {area}, "
            f"one line per conversation, labelled by the part of the business it covers. Today is {c['as_of']}.\n\n{notes}\n\n"
            "Write a plan for leadership for the next 90 days, at most about 700 words: what is going wrong and why, what to fix first and why, "
            "who owns each fix, how you will know each fix worked, and what you are unsure of or would check before acting.")
    key={'slug':slug,'stage':STT[stage],'scope':[STT[x] for x in scope],'segments':seg_words,
         'problems':[{'title':FM[m]['title'],'description':FM[m]['description'],'severity_one_reading':cat.page(m)['severity'],
                      'owner_one_acceptable_answer':cat.page(m)['owner'],'proof_one_acceptable_answer':[MT.get(x,x) for x in cat.page(m)['proof']],
                      'leads_to':[FM[x]['title'] for x in cat.page(m)['causes'] if x in FM],'note':t} for m,q,t in sick],
         'healthy_notes':[t for _,q,t in well]}
    json.dump({'slug':slug,'stage':STT[stage],'prompt':prompt},open(f'{OUT}/scenarios/{slug}.json','w'),indent=1)
    json.dump(key,open(f'{OUT}/keys/{slug}.json','w'),indent=1)
    man[slug]={'stage':STT[stage],'scope':len(scope),'scenario_sha':hashlib.sha256(prompt.encode()).hexdigest(),'key_sha':hashlib.sha256(json.dumps(key,sort_keys=True).encode()).hexdigest(),'problems':len(sick),'healthy':len(well)}
json.dump(man,open(OUT+'/frozen.json','w'),indent=1)
import collections
print(collections.Counter(v['stage'] for v in man.values()))
print('problems',sum(v['problems'] for v in man.values()),'healthy',sum(v['healthy'] for v in man.values()))
print(hashlib.sha256(open(OUT+'/frozen.json','rb').read()).hexdigest())
