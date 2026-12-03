"""Reference implementation of the CR-143 tiered comps (analysis, not app code). Used to make the golden file."""
import statistics as st,sys,csv,json,re,random,datetime as dt
sys.path.insert(0,'/workspace/research/trend-runs/2026-12-01')
from score import split
T0_MIN,T1_MIN,T1_DISC,SINCE=3,10,0.8,dt.date(2023,10,1)
def load(path):
    rows=[]
    for r in csv.DictReader(open(path)):
        d=r['domain'].lower()
        if not d.endswith('.com') or not re.fullmatch('[a-z]+',d[:-4]): continue
        try: sd=dt.date.fromisoformat(r['sale_date'][:10]); float(r['price_usd'])
        except Exception: continue
        if float(r['price_usd'])<=0: continue
        if sd<SINCE: continue
        w=split(d[:-4])
        if w and len(w)>=2: rows.append((d,float(r['price_usd']),w))
    return rows
def tiered(name,rows):
    w=split(name)
    if not w or len(w)<2: return dict(comp=None,tier=None,words=[])
    own=name+'.com'; per=[]; vals=[]
    for x,pos in ((w[0],0),(w[-1],-1)):
        e=[p for d,p,ws in rows if d!=own and ws[pos]==x]
        a=[p for d,p,ws in rows if d!=own and x in ws]
        if len(e)>=T0_MIN: m=st.median(e); per.append(dict(word=x,n=len(e),tier=0,comp=m)); vals.append(m)
        elif len(a)>=T1_MIN: m=st.median(a)*T1_DISC; per.append(dict(word=x,n=len(a),tier=1,comp=round(m,6))); vals.append(m)
        else: per.append(dict(word=x,n=len(e),tier=None,comp=None))
    comp=min(vals) if vals else None; capped=False; cap=None
    if len(vals)==1:   # CR-144: one-sided comp never above the median of all sales with the same word count (own sale left out)
        pool=[p for d,p,ws in rows if d!=own and len(ws)==len(w)]
        if pool:
            cap=st.median(pool)
            if comp>cap: comp=cap; capped=True
        else: comp=None
    return dict(comp=(round(comp,6) if comp is not None else None),tier=(max(p['tier'] for p in per if p['tier'] is not None) if vals else None),words=per,oneSided=len(vals)==1,cap=(round(cap,6) if cap is not None else None),capped=capped)
if __name__=='__main__':
    out=sys.argv[1]
    random.seed(143)
    F='lab cloud data route share best apps soft relax sleep job'.split()
    H=F+['scope','gear','father']
    rows=[]
    for h in F:
        for t in F:
            if h!=t and random.random()<0.35: rows.append((h+t,round(random.choice([199,299,499,799,1200,1988,2400,3000,3995,6500,12000])*random.uniform(0.8,1.3))))
    for k in range(14):
        t=random.choice([x for x in F if x!='data']); rows.append(('data'+t if k%2 else t+'data',random.choice([499,1500,3200,8000])))
    # crafted: scope = head x11 + tail x1 (any 12, tail 1 -> tier 1 as a tail word); gear head x9 (any 9 -> none); father head x8 + tail x1 (any 9 -> none)
    for t in (F+['gear'])[:11]: rows.append(('scope'+t,random.choice([900,2500,4000])))
    rows.append(('labscope',2000))
    for t in F[:9]: rows.append(('gear'+t,random.choice([900,2500,4000])))
    for t in F[:8]: rows.append(('father'+t,random.choice([900,2500,4000])))
    rows.append(('jobfather',1600))
    seen=set(); res=[]
    for n,p in rows:
        if n in seen: continue
        seen.add(n); res.append((n,p))
    with open(out+'/comps-fixture-sales.csv','w') as f:
        f.write('domain,price_usd,sale_date\n')
        for i,(n,p) in enumerate(res): f.write(f'{n}.com,{p},2025-{(i%12)+1:02d}-15\n')
        f.write('oldname.com,99999,2022-05-01\nrelax-sleep.com,99999,2025-05-01\nxyzzyfoo.com,99999,2025-05-01\n')  # must be ignored: pre-2023-10, hyphen
    rs=load(out+'/comps-fixture-sales.csv')
    names=[a+b for a in H for b in H if a!=b]
    gold={n:tiered(n,rs) for n in names if (split(n) or [])==[a for a in H if n.startswith(a)][:1]+[n[len([a for a in H if n.startswith(a)][0]):]] }
    json.dump(gold,open(out+'/comps-fixture-golden.json','w'),indent=1)
    import collections
    print(len(rs),'rows',len(gold),'names',collections.Counter((g['tier'],) for g in gold.values()))
