# Today's names (trend-runs/2026-12-03.md): max bid under current rule vs chosen design. No LOO needed (names are not in sales set).
import pickle,statistics as st,sys
sys.path.insert(0,'/workspace/research/trend-runs/2026-12-01')
from score import split
D=pickle.load(open('comps-table.pkl','rb')); R=D['rows']
mb=lambda c:max(0,min(250,0.0396*c*0.8-25))
multi=[r for r in R if r['w'] and len(r['w'])>=2]
def ex(x,pos): return [r['p'] for r in multi if (r['w'][0] if pos=='S' else r['w'][-1])==x]
def anyp(x): return [r['p'] for r in multi if x in r['w']]
names='patriotlab geekapps jobfather sharebest basementgear overlaydata softroute squadcars relaxsleep keepscope airecommends buyourcards marginpod bulletleague tableforthree classicbid valuesupplies'.split()
print('name | words | exact n/median | any-position n/median | max bid n>=1 (report rule) | n>=3 | chosen design')
for nm in names:
    w=split(nm)
    if not w or len(w)<2: print(nm,w,'no 2-word split'); continue
    cells=[]; c1=[];c3=[];ch=[]
    for x,pos in ((w[0],'S'),(w[-1],'E')):
        e=ex(x,pos); a=anyp(x)
        cells.append(f'{x}:{len(e)}/{st.median(e):.0f}' if e else f'{x}:0/-'); cells.append(f'{len(a)}/{st.median(a):.0f}' if a else '0/-')
        if len(e)>=1:c1.append(st.median(e))
        if len(e)>=3:c3.append(st.median(e))
        if len(e)>=3: ch.append(st.median(e))
        elif len(a)>=10: ch.append(0.8*st.median(a))
    f=lambda L:(f'${mb(min(L)):.0f}' if L else 'none')
    print(nm,w,' | '.join(cells),'|',f(c1),'|',f(c3),'|',f(ch))
