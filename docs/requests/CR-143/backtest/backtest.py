# Offline backtest of tiered comps. Input comps-table.pkl (from prep.py). Output backtest-results.json + printed tables.
import pickle,statistics as st,json,datetime as dt,sys,collections
D=pickle.load(open('comps-table.pkl','rb')); R=D['rows']; STEM=D['stem']; G1=D['g1']; G2=D['g2']
MINN=int(sys.argv[1]) if len(sys.argv)>1 else 3
CUT=dt.date.fromisoformat(sys.argv[2]) if len(sys.argv)>2 else None   # time split: comps only sold before CUT, test only sold >= CUT
import os
FIXED=[float(x) for x in os.environ['FIXED'].split(',')] if os.environ.get('FIXED') else None
TMAX=int(os.environ.get('TMAX','4'))
MN=[int(x) for x in os.environ['MN'].split(',')] if os.environ.get('MN') else [MINN]*5
THR=2367.0   # comp at which max bid = 0.0396*c*0.8-25 reaches $50
def maxbid(c): return max(0.0,min(250.0,0.0396*c*0.8-25))
multi=[i for i,r in enumerate(R) if r['w'] and len(r['w'])>=2]
idx_exact=collections.defaultdict(list); idx_any=collections.defaultdict(list)
idx_stem=collections.defaultdict(list); idx_g1=collections.defaultdict(list); idx_g2=collections.defaultdict(list)
for i in multi:
    w=R[i]['w']
    idx_exact[(w[0],'S')].append(i); idx_exact[(w[-1],'E')].append(i)
    for x in set(w):
        idx_any[x].append(i); idx_stem[STEM[x]].append(i)
        if x in G1: idx_g1[G1[x]].append(i)
        if x in G2: idx_g2[G2[x]].append(i)
TIERS=['T0 exact position','T1 +same word any position','T2 +same stem','T3 +WordNet sibling group','T4 +WordNet parent group']
def pool(word,pos,t,me):
    s=set(idx_exact[(word,pos)])
    if t>=1: s|=set(idx_any[word])
    if t>=2: s|=set(idx_stem[STEM.get(word,word)])
    if t>=3 and word in G1: s|=set(idx_g1[G1[word]])
    if t>=4 and word in G2: s|=set(idx_g2[G2[word]])
    s.discard(me)
    if CUT: s={j for j in s if R[j]['date']<CUT}
    return [R[j]['p'] for j in s]
tests=[i for i in multi if (not CUT or R[i]['date']>=CUT)]
# per test name, per tier: list of per-word (n,median) for first/last
cache={}
for i in tests:
    w=R[i]['w']; ends=[(w[0],'S'),(w[-1],'E')]
    per=[]
    for t in range(5):
        pw=[]
        for (x,pos) in ends:
            ps=pool(x,pos,t,i); pw.append((len(ps),st.median(ps) if ps else None))
        per.append(pw)
    cache[i]=per
def pred_fixed(i,t,minn):
    v=[m for n,m in cache[i][t] if n>=minn]
    return min(v) if v else None
def pred_chain(i,minn,disc):
    # per word: first tier with n>=minn; discount by tier; then min across words (current convention)
    out=[];tiers=[]
    for k in range(2):
        for t in range(TMAX+1):
            n,m=cache[i][t][k]
            if n>=MN[t]: out.append(m*disc[t]); tiers.append(t); break
    return (min(out),max(tiers)) if out else (None,None)
def metrics(pairs):
    # pairs: list of (pred,actual)
    if not pairs: return {}
    ape=[abs(p-a)/a for p,a in pairs]
    fl=[(p,a) for p,a in pairs if p>=THR]
    return dict(n=len(pairs),mdape=st.median(ape),calib=st.median([a/p for p,a in pairs]),
        flagged=len(fl),prec_strict=(sum(a>=THR for p,a in fl)/len(fl) if fl else None),prec_loose=(sum(a>=THR/2 for p,a in fl)/len(fl) if fl else None))
res={'minn':MINN,'cut':str(CUT) if CUT else None,'n_test':len(tests)}
rows=[]
for t in range(5):
    pr=[(pred_fixed(i,t,MINN),R[i]['p']) for i in tests]; pr=[x for x in pr if x[0]]
    m=metrics(pr); m['coverage']=len(pr)/len(tests); m['tier']=TIERS[t]
    pr1=[(pred_fixed(i,t,1),R[i]['p']) for i in tests]; pr1=[x for x in pr1 if x[0]]
    m['coverage_n1']=len(pr1)/len(tests); m['mdape_n1']=metrics(pr1)['mdape'] if pr1 else None
    rows.append(m)
res['cumulative_tiers']=rows
# tier-incremental: names newly resolved at tier t (not at t-1) : calibration of that increment
inc=[]
for t in range(1,5):
    pr=[(pred_fixed(i,t,MINN),R[i]['p']) for i in tests if pred_fixed(i,t-1,MINN) is None and pred_fixed(i,t,MINN) is not None]
    m=metrics(pr); m['tier']=TIERS[t]+' (newly covered only)'; inc.append(m)
res['incremental']=inc
# chain with cross-fit discount: learn on even test rows, evaluate on odd (and vice versa), average of both folds pooled
fold=[tests[k::2] for k in range(2)]
chain_pairs=[];cur_pairs=[];chain_tiers=collections.Counter()
disc_log=[]
for f in range(2):
    # learn discount per tier from other fold: chain assigns tier by resolution, discount = min(1, median actual/pred) for that resolved tier
    learn=fold[1-f]; d=[1.0]*5
    if FIXED: d=list(FIXED)
    for t in ([] if FIXED else range(1,5)):
        pr=[(pred_chain(i,MINN,[1]*5),R[i]['p']) for i in learn]
        xs=[a/p for (p,tt),a in pr if p and tt==t]
        d[t]=min(1.0,st.median(xs)) if len(xs)>=20 else 0.5
    disc_log.append(d)
    for i in fold[f]:
        p,tt=pred_chain(i,MINN,d)
        if p: chain_pairs.append((p,R[i]['p'],i,tt))
        c=pred_fixed(i,0,MINN)
        if c: cur_pairs.append((c,R[i]['p'],i))
res['discounts_by_fold']=disc_log
ch=metrics([(p,a) for p,a,_,_ in chain_pairs]); ch['coverage']=len(chain_pairs)/len(tests)
cu=metrics([(p,a) for p,a,_ in cur_pairs]); cu['coverage']=len(cur_pairs)/len(tests)
res['current']=cu; res['chain']=ch
# precision of the ADDED flags (flagged by chain, not flagged by current)
cur_flag={i for p,a,i in cur_pairs if p>=THR}
add=[(p,a) for p,a,i,tt in chain_pairs if p>=THR and i not in cur_flag]
res['added_flags']=dict(n=len(add),prec_strict=(sum(a>=THR for p,a in add)/len(add) if add else None),prec_loose=(sum(a>=THR/2 for p,a in add)/len(add) if add else None))
# max-bid distribution
def mb(pairs): 
    v=[maxbid(p) for p,*_ in pairs]; return dict(share_ge25=sum(x>=25 for x in v)/len(tests),share_ge50=sum(x>=50 for x in v)/len(tests),median=st.median(v) if v else None)
res['maxbid_current']=mb(cur_pairs); res['maxbid_chain']=mb(chain_pairs)
res['tier_mix_chain']={TIERS[k]:v for k,v in sorted(collections.Counter(tt for *_,tt in chain_pairs).items())}
json.dump(res,open(f'backtest-results-minn{MINN}{"-split" if CUT else ""}{"-fixed" if FIXED else ""}{"-t"+str(TMAX)}.json','w'),indent=1,default=str)
def f(x): return '-' if x is None else (f'{x:.3f}' if isinstance(x,float) else str(x))
print('test names',len(tests),'minN',MINN,'cut',CUT)
for m in rows: print({k:f(v) for k,v in m.items()})
for m in inc: print('INC',{k:f(v) for k,v in m.items()})
print('CUR',{k:f(v) for k,v in cu.items()}); print('CHAIN',{k:f(v) for k,v in ch.items()})
print('disc',disc_log); print('added',res['added_flags']); print(res['maxbid_current'],res['maxbid_chain']); print(res['tier_mix_chain'])

# ---- no-sale lift: do flagged names look like names that sell? (nosale-matched.csv, 1 unsold name per sale, matched on length/word count/age)
import csv,re
sys.path.insert(0,'/workspace/research/trend-runs/2026-12-01')
from score import split
sold_dom={R[i]['d']:i for i in tests}
ns=[]
for r in csv.DictReader(open('/workspace/domain-trading/data/sales/nosale-matched.csv')):
    d=r['domain'].lower()
    if not d.endswith('.com') or not re.fullmatch('[a-z]+',d[:-4]): continue
    if r['matched_sale'].lower() not in sold_dom: continue   # only unsold names matched to a sale in our test set
    w=split(d[:-4])
    if w and len(w)>=2: ns.append(w)
dmean=[sum(x[t] for x in disc_log)/2 for t in range(5)]
def ns_pred(w,minn,disc,tmax):
    out=[]
    for x,pos in ((w[0],'S'),(w[-1],'E')):
        for t in range(min(tmax,TMAX)+1):
            ps=pool(x,pos,t,-1)
            if len(ps)>=MN[t]: out.append(st.median(ps)*disc[t]); break
    return min(out) if out else None
sold_cur=[pred_fixed(i,0,MINN) for i in tests]; sold_ch=[pred_chain(i,MINN,dmean)[0] for i in tests]
out={}
for name,sp,npf in (('current',sold_cur,lambda w:ns_pred(w,MINN,[1]*5,0)),('chain',sold_ch,lambda w:ns_pred(w,MINN,dmean,4))):
    fs=sum(1 for p in sp if p and p>=THR); fn=sum(1 for w in ns if (npf(w) or 0)>=THR)
    out[name]=dict(sold_n=len(tests),nosale_n=len(ns),flag_sold=fs,flag_nosale=fn,sold_rate=fs/len(tests),nosale_rate=fn/len(ns),
                   sale_precision_if_balanced=(fs/len(tests))/((fs/len(tests))+(fn/len(ns))) if fs+fn else None)
res['nosale_lift']=out; res['discount_used_for_lift']=dmean
json.dump(res,open(f'backtest-results-minn{MINN}{"-split" if CUT else ""}{"-fixed" if FIXED else ""}{"-t"+str(TMAX)}.json','w'),indent=1,default=str)
print('NOSALE',json.dumps(out,indent=1))

# ---- sale-lift by resolution tier: share of sold names vs share of unsold names resolved at each tier (min-n MN)
def ns_tier(w):
    ts=[]
    for x,pos in ((w[0],'S'),(w[-1],'E')):
        for t in range(TMAX+1):
            if len(pool(x,pos,t,-1))>=MN[t]: ts.append(t); break
    return max(ts) if ts else -1
def sd_tier(i):
    return pred_chain(i,MINN,[1]*5)[1]
cs=collections.Counter(); cn=collections.Counter()
for i in tests:
    p,t=pred_chain(i,MINN,[1]*5); cs[-1 if p is None else t]+=1
for w in ns: cn[ns_tier(w)]+=1
lift={}
for t in sorted(set(cs)|set(cn)):
    lift[t]=dict(sold=cs[t],unsold=cn[t],sold_share=cs[t]/len(tests),unsold_share=cn[t]/len(ns),lift=(cs[t]/len(tests))/(cn[t]/len(ns)) if cn[t] else None)
res['tier_sale_lift']=lift
print('TIER LIFT'); [print(k,{a:(round(b,3) if isinstance(b,float) else b) for a,b in v.items()}) for k,v in lift.items()]
json.dump(res,open(f'backtest-results-minn{MINN}{"-split" if CUT else ""}{"-fixed" if FIXED else ""}{"-t"+str(TMAX)}.json','w'),indent=1,default=str)
