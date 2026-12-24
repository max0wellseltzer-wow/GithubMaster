#!/usr/bin/env python3
"""Luck: before you believe a winner, a clean result or a saving, ask what pure luck would have given.

    python3 luck.py none N                 "none found in N": the largest true rate that still fits (95%)
    python3 luck.py runs OLD NEW           runs per side to see a pass rate go from OLD to NEW (0.5 0.6), 80% sure
    python3 luck.py best FILE.json [--low] {"entry": [score, score, ...], ...}: does the best one beat the best of the luck?
                                           The BIGGER number counts as better; --low turns that round (errors, cost, time).
                                           Entries named placebo... do nothing on purpose; if one wins or comes near, nothing won.
    python3 luck.py --selftest             also shows what trying many and keeping the best does to a score
Standard library only. Exit 0 it holds, 1 luck explains it, 2 cannot tell (fewer than 3 scores for an entry)."""
import json,math,random,statistics as st,sys
def none(n):return 1-.05**(1/n) if n>0 else 1.
def runs(a,b,za=1.959964,zb=.841621):return math.inf if a==b else math.ceil((za+zb)**2*(a*(1-a)+b*(1-b))/(a-b)**2)
def best(D,tries=4000,seed=1):
    """Shuffle all scores over the entries: how often is the best average at least as high? (All entries equal = only luck.)"""
    if len(D)<2 or any(len(v)<3 or not all(isinstance(x,(int,float)) and math.isfinite(x) for x in v) for v in D.values()):return None # a dead run is not a score
    avg={k:st.mean(v) for k,v in D.items()};w=max(avg,key=avg.get);allv=[x for v in D.values() for x in v];r=random.Random(seed);n=0;S=[]
    for _ in range(tries):
        r.shuffle(allv);i=0;m=-1e99
        for v in D.values():m=max(m,sum(allv[i:i+len(v)])/len(v));i+=len(v)
        S.append(m);n+=m>=avg[w]-1e-12
    P=[k for k in avg if k.lower().startswith('placebo')];pl=near=None
    if P and w not in P: # the best do-nothing entry against the winner, scores of the two shuffled
        pl=max(P,key=avg.get);a,b=D[w],D[pl];d=avg[w]-avg[pl];z=a+b;c=0
        for _ in range(tries):r.shuffle(z);c+=st.mean(z[:len(a)])-st.mean(z[len(a):])>=d-1e-12
        near=(c+1)/(tries+1)
    S0=sorted(len(v) for v in D.values());one=math.factorial(sum(S0))
    for x in S0:one//=math.factorial(x)
    return dict(least=math.prod(range(1,len(D)+1))/one if len(set(S0))==1 else 1/one,near=near,winner=w,score=avg[w],p=(n+1)/(tries+1),luck=st.median(S),placebo=pl)
def verdict(b):
    if b is None:return 2,'CANNOT TELL: at least two entries, each with three real numbers (a run that died is no score)'
    if b['winner'].lower().startswith('placebo'):return 1,f"LUCK: {b['winner']}, which does nothing, came first"
    if b['least']>.05:return 2,f"CANNOT TELL: with so few scores even the clearest winner could be luck {b['least']:.0%} of the time. Run at least 4 of each"
    if b['near'] is not None and b['near']>.05:return 1,f"LUCK: {b['winner']} is not clearly above {b['placebo']}, which does nothing (chance {b['near']:.0%})"
    if b['p']>.05:return 1,f"LUCK explains it: {b['winner']} has {b['score']:.3g}; with no difference at all the best would have {b['luck']:.3g}, and be this good {b['p']:.0%} of the time"
    return 0,f"HOLDS: {b['winner']} {b['score']:.3g}, luck's best {b['luck']:.3g} (chance {b['p']:.1%}). Run it again on new cases before you quote the number: the best of many looks better than it is"
def game(k,runs_,spread,noise,r):
    true=[r.gauss(0,spread) for _ in range(k)];return true,[[t+r.gauss(0,noise) for _ in range(runs_)] for t in true]
def compare(k=40,budget=400,spread=.5,noise=2.,times=600,seed=3):
    """Same number of runs in all: keep the best of one round, or spend half on a first round and half on fresh runs of the best five."""
    r=random.Random(seed);A=[];B=[];gap=[];gapb=[]
    for _ in range(times):
        t,s=game(k,budget//k,spread,noise,r);m=[st.mean(x) for x in s];i=max(range(k),key=m.__getitem__);A.append(t[i]);gap.append(m[i]-t[i])
        t,s=game(k,budget//2//k,spread,noise,r);m=[st.mean(x) for x in s];top=sorted(range(k),key=m.__getitem__)[-5:];n=budget//2//5
        f={i:st.mean([t[i]+r.gauss(0,noise) for _ in range(n)]) for i in top};i=max(f,key=f.get);B.append(t[i]);gapb.append(f[i]-t[i])
    return st.mean(A),st.mean(B),st.mean(gap),st.mean(gapb)
def main(a):
    if a[:1]==['--selftest']:return selftest()
    if a[:1]==['none'] and len(a)>1:print(f'none in {a[1]}: the true rate can still be up to {none(int(a[1])):.2%}');return 0
    if a[:1]==['runs'] and len(a)>2:x,y=float(a[1]),float(a[2])
    if a[:1]==['runs'] and len(a)>2 and not(0<=x<=1 and 0<=y<=1):print('CANNOT TELL: rates go from 0 to 1, so write 0.5 and not 50');return 2
    if a[:1]==['runs'] and len(a)>2:n=runs(x,y);print(f'{n} runs on each side, {2*n} in all');return 0
    if a[:1]==['best'] and len(a)>1:low='--low' in a;D=json.load(open(a[1]));D={k:[-x for x in v] for k,v in D.items()} if low and all(isinstance(x,(int,float)) for v in D.values() for x in v) else D;c,t=verdict(best(D));print(t+(' [SMALLER counted as better, so scores show a minus]' if low else ' [BIGGER counted as better; if smaller is better, add --low]'));return c
    print(__doc__);return 2
def selftest():
    r=random.Random(9);q=[('none in 8 allows about 3 in 10',round(none(8),2)==.31),('0.5 to 0.6 needs 385 a side',runs(.5,.6)==385)]
    f=sum(verdict(best({f'e{i}':[r.gauss(0,1) for _ in range(6)] for i in range(20)},400))[0]==0 for _ in range(100));q.append((f'20 equal entries: a false winner in {f} of 100',f<=10))
    n=sum(max(range(20),key=lambda i:x[i])>=0 and True for x in[[0]*20]);h=sum(verdict(best({**{f'e{i}':[r.gauss(0,1) for _ in range(6)] for i in range(19)},'real':[r.gauss(2.2,1) for _ in range(6)]},400))[0]==0 for _ in range(60));q.append((f'one that is really better: seen in {h} of 60',h>=50))
    q.append(('a placebo that wins is called luck',verdict(best({'a':[1,2,1],'placebo1':[9,9,8]}))[0]==1));q.append(('a placebo that comes near',verdict(best({'a':[9.0,9.1,9.02],'placebo1':[9,8.96,9.05],'b':[1,1,2],'c':[1,2,1]}))[0]==1));q.append(('a dead run is no score',verdict(best({'a':[float('nan'),1,1],'b':[2,2,2]}))[0]==2));q.append(('none in 0 says nothing',none(0)==1));q.append(('three against three can prove nothing',verdict(best({'new':[90,91,92],'old':[10,11,12]}))[0]==2 and verdict(best({'new':[90,91,92,91],'old':[10,11,12,11]}))[0]==0));q.append(('two scores are too few',verdict(best({'a':[1,2],'b':[2,3]}))[0]==2))
    a,b,g,h2=compare();q.append((f'40 entries, 400 runs: best of one round is really worth {a:.2f} (its score says {g:.2f} more than that); fresh runs for the best five give {b:.2f} (score {h2:.2f} too high)',b>a and h2<g/2))
    for n,o in q:print('ok  ' if o else 'FAIL',n)
    return 0 if all(o for _,o in q) else 1
if __name__=='__main__':sys.exit(main(sys.argv[1:]))
