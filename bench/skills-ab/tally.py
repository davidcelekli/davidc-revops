import json,glob,statistics,collections,os
AB=os.path.dirname(os.path.abspath(__file__))
C=['diagnosis','priority','ownership','verification','uncertainty','business_fit']
V={json.load(open(f))['slug']:json.load(open(f)) for f in glob.glob(AB+'/verdicts/*.json')}
S={s:json.load(open(f'{AB}/scenarios/{s}.json'))['stage'] for s in V}
R={a:{s:json.load(open(f'{AB}/runs/{a}/{s}.json')) for s in V} for a in ('with','without')}
out={'n':len(V)}
for a in ('with','without'):
    out[a]={c:sum(V[s][a][c]['pass'] for s in V) for c in C}
    out[a]['total']=sum(out[a][c] for c in C)
    out[a]['all_six']=sum(all(V[s][a][c]['pass'] for c in C) for s in V)
    out[a]['preferred']=sum(V[s]['preferred']==a for s in V)
    out[a]['median_s']=round(statistics.median(R[a][s]['wall_s'] for s in V),1)
    out[a]['cost_usd']=round(sum(R[a][s]['cost_usd'] or 0 for s in V),2)
    out[a]['searched']=sum(any(u['name'].startswith('Web') for u in R[a][s]['tool_uses']) for s in V)
    out[a]['read_skills']=sum(any(u['name'] in('Read','Skill','Grep','Glob') for u in R[a][s]['tool_uses']) for s in V)
    urls=[str(u['input'].get('url') or u['input'].get('query')) for s in V for u in R[a][s]['tool_uses'] if u['name'].startswith('Web')]
    out[a]['own_site_hits']=[x for x in urls if 'celekli' in x.lower() or 'davidc-revops' in x.lower()]
    st=collections.defaultdict(lambda:[0,0])
    for s in V:
        st[S[s]][0]+=sum(V[s][a][c]['pass'] for c in C); st[S[s]][1]+=6
    out[a]['by_stage']={k:f'{v[0]}/{v[1]}' for k,v in st.items()}
print(json.dumps(out,indent=1))
json.dump(out,open(AB+'/summary.json','w'),indent=1)
