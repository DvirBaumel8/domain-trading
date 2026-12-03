# Builds comps-table.pkl: sales rows (.com, letters, sold >= 2023-10-01) with word splits + word groups.
# Sources: /workspace/domain-trading/data/sales/sales-graded.r2-wc.csv ; /workspace/dt/data/score-v1/words-v1.csv ; WordNet 3.0 (nltk data)
import csv,re,sys,pickle,datetime as dt,os
os.environ['NLTK_DATA']='./nltk'
sys.path.insert(0,'/workspace/research/trend-runs/2026-12-01')
from score import split, Z
from nltk.corpus import wordnet as wn
rows=[]
with open('/workspace/domain-trading/data/sales/sales-graded.r2-wc.csv') as f:
    for i,r in enumerate(csv.DictReader(f),start=2):
        d=r['domain'].lower()
        if not d.endswith('.com') or not re.fullmatch('[a-z]+',d[:-4]): continue
        try: sd=dt.date.fromisoformat(r['sale_date'][:10]); p=float(r['price_usd'])
        except: continue
        if sd<dt.date(2023,10,1): continue
        w=split(d[:-4])
        rows.append(dict(row=i,d=d,p=p,date=sd,w=w,venue=r['venue']))
print(len(rows),'rows;',sum(1 for r in rows if r['w'] and len(r['w'])>=2),'with >=2 words')
vocab={x for r in rows if r['w'] for x in r['w']}
# groups
def stem(w):
    for suf in ('ing','ers','er','es','s','ed','ly'):
        if w.endswith(suf) and len(w)-len(suf)>=3: return w[:-len(suf)]
    return w
g1={};g2={}
for w in vocab:
    ss=wn.synsets(w,pos='n')
    if not ss: continue
    s=ss[0]; h=s.hypernyms()
    g1[w]=(h[0].name() if h else s.name())
    # 2 levels up
    a=s
    for _ in range(2):
        hh=a.hypernyms()
        if not hh: break
        a=hh[0]
    g2[w]=a.name()
pickle.dump(dict(rows=rows,stem={w:stem(w) for w in vocab},g1=g1,g2=g2),open('comps-table.pkl','wb'))
print('vocab',len(vocab),'g1',len(set(g1.values())),'g2',len(set(g2.values())))
