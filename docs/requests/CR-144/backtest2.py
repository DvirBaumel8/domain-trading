# One-sided comp variants (CR-144 candidates). Same data, LOO / time split, THR as backtest.py. Chain = 7.7.0 helper (T0 min3, T1 min10 x0.8).
import pickle,statistics as st,sys,csv,re,json,datetime as dt,collections
sys.path.insert(0,'/workspace/research/trend-runs/2026-12-01')
from score import split
D=pickle.load(open('comps-table.pkl','rb')); R=D['rows']
CUT=dt.date.fromisoformat(sys.argv[1]) if len(sys.argv)>1 else None
THR=2367.0
multi=[i for i,r in enumerate(R) if r['w'] and 2<=len(r['w'])<=3]
def ok(i): return (not CUT) or R[i]['date']<CUT
pool_i=[i for i in multi if ok(i)]
ex=collections.defaultdict(list); anyw=collections.defaultdict(list)
for i in pool_i:
    w=R[i]['w']; ex[(w[0],0)].append(i); ex[(w[-1],-1)].append(i)
    for x in set(w): anyw[x].append(i)
gm={k:st.median([R[i]['p'] for i in pool_i if len(R[i]['w'])==k]) for k in (2,3)}
def word(x,pos,me):
    e=[R[j]['p'] for j in ex[(x,pos)] if j!=me]
    a=[R[j]['p'] for j in anyw[x] if j!=me]
    d=dict(n1=(st.median(e) if e else None),ne=len(e))
    if len(e)>=3: d.update(tier=0,comp=st.median(e),n=len(e))
    elif len(a)>=10: d.update(tier=1,comp=0.8*st.median(a),n=len(a))
    else: d.update(tier=None,comp=None,n=len(e))
    return d
def info(w,me): return [word(w[0],0,me),word(w[-1],-1,me)]
def variants(ws,k):
    c=[x['comp'] for x in ws if x['comp'] is not None]
    out={}
    out['A today']=min(c) if c else None
    out['B both words']=min(c) if len(c)==2 else None
    # C1: one-sided capped at the other word's n>=1 median (old rule), else at overall k-word median
    if len(c)==2: out['C1 cap at weak word n>=1, else overall median']=min(c)
    elif len(c)==1:
        o=[x for x in ws if x['comp'] is None][0]
        cap=o['n1'] if o['n1'] is not None else gm[k]
        out['C1 cap at weak word n>=1, else overall median']=min(c[0],cap)
    else: out['C1 cap at weak word n>=1, else overall median']=None
    # C2: one-sided capped at overall k-word median
    out['C2 one-sided capped at overall median']=(min(c[0],gm[k]) if len(c)==1 else (min(c) if c else None))
    # D1: one-sided halved
    out['D1 one-sided x0.5']=(c[0]*0.5 if len(c)==1 else (min(c) if c else None))
    # D2: one-sided only if its pool n>=10, capped at overall median
    if len(c)==1:
        a=[x for x in ws if x['comp'] is not None][0]
        out['D2 one-sided needs n>=10, cap overall median']=(min(c[0],gm[k]) if a['n']>=10 else None)
    else: out['D2 one-sided needs n>=10, cap overall median']=(min(c) if c else None)
    return out
tests=[i for i in multi if (not CUT or R[i]['date']>=CUT)]
P=collections.defaultdict(list); onesided=[]
for i in tests:
    ws=info(R[i]['w'],i); v=variants(ws,len(R[i]['w']))
    for k,x in v.items(): P[k].append((x,R[i]['p']))
    if sum(w['comp'] is not None for w in ws)==1: onesided.append(i)
# nosale
sold={R[i]['d'] for i in tests}; ns=[]
for r in csv.DictReader(open('/workspace/domain-trading/data/sales/nosale-matched.csv')):
    d=r['domain'].lower()
    if d.endswith('.com') and re.fullmatch('[a-z]+',d[:-4]) and r['matched_sale'].lower() in sold:
        w=split(d[:-4])
        if w and 2<=len(w)<=3: ns.append(w)
NS=collections.defaultdict(list)
for w in ns:
    v=variants(info(w,-1),len(w))
    for k,x in v.items(): NS[k].append(x)
res={}
print('test',len(tests),'nosale',len(ns),'onesided share',round(len(onesided)/len(tests),3),'cut',CUT)
for k,pr in P.items():
    cov=[(p,a) for p,a in pr if p]
    ape=st.median([abs(p-a)/a for p,a in cov]); cal=st.median([a/p for p,a in cov])
    fl=[(p,a) for p,a in cov if p>=THR]
    sp=sum(a>=THR for p,a in fl)/len(fl); lp=sum(a>=THR/2 for p,a in fl)/len(fl)
    fs=len(fl)/len(tests); fn=sum(1 for x in NS[k] if x and x>=THR)/len(ns)
    mx=[min(250,max(0,0.0396*p*0.8-25)) for p,a in cov]
    res[k]=dict(coverage=len(cov)/len(tests),mdape=ape,calib=cal,flagged=len(fl),strict=sp,loose=lp,sale_precision=fs/(fs+fn),median_maxbid=st.median(mx),share_maxbid_250=sum(m>=250 for m in mx)/len(tests))
    print(f"{k:50s} cov={res[k]['coverage']:.3f} mdape={ape:.3f} calib={cal:.3f} flag={len(fl)} strict={sp:.3f} loose={lp:.3f} saleprec={fs/(fs+fn):.4f} medbid={res[k]['median_maxbid']:.0f} cap250={res[k]['share_maxbid_250']:.3f}")
# one-sided subset only
sub={k:[(x,R[i]['p']) for (x,_),i in zip(P[k],tests) if i in set(onesided)] for k in P}
os_=set(onesided); print('-- one-sided names only (n=%d)'%len(os_))
for k in P:
    pr=[(x,R[i]['p']) for (x,_),i in zip(P[k],tests) if i in os_ and x]
    if pr: print(f"{k:50s} n={len(pr)} mdape={st.median([abs(p-a)/a for p,a in pr]):.3f} calib={st.median([a/p for p,a in pr]):.3f} flagged={sum(p>=THR for p,a in pr)} strict={sum(a>=THR for p,a in pr if p>=THR)/max(1,sum(p>=THR for p,a in pr)):.3f}")
    res[k]['onesided_n']=len(pr)
json.dump(res,open('backtest2-%s.json'%(CUT or 'loo'),'w'),indent=1)
