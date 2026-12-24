#!/usr/bin/env python3
"""Judge: build a judge's exam that can tell, and count votes without inventing any.

    python3 judge.py pack ITEMS.json FAKES.json OUT      items [{"id","text"}], fakes [{"id","of","text"}]: a shuffled pack, the key kept apart
    python3 judge.py grade OUT VERDICTS.json             {"number": "KEEP"|"DROP"|"CANNOT_TELL"}
    python3 judge.py --selftest

A fake is refused before the exam when it would not test judgement: the text the judge reads is the same as a real item's, or
so near that it reads as a copy (only noticing copies is tested), or it can be told by its looks (all fakes shorter or longer than the real ones).
It cannot see that a changed word means the same (compare, contrast): read your fakes once. A judge who died, or answered something else, is CANNOT TELL, never a yes and never a no: a verdict needs more than half of all judges, the dead counted, so three dead and two yes is no agreement. The first word of an answer decides (KEEP because..., Keep it); an answer that also names another verdict is no answer.
Exit 0 usable, 1 the judge fell for a fake (nothing it said counts), 2 no exam possible. Standard library only."""
import difflib,json,os,random,re,sys
EMPTY=set('a an the it also just very'.split()) # words that change nothing; who acts, when and to whom do change it
W=lambda s:re.findall(r'\w+',str(s).lower())
def near(a,b):
    x,y=W(a),W(b);return difflib.SequenceMatcher(None,x,y,autojunk=False).ratio() if x and y else 0
def refuse(items,fakes):
    bad=[];idx=[]
    for x,f in enumerate(fakes):
        t=' '.join(W(f['text']))
        if not t:bad.append((f['id'],'has no words: it tests nothing'));idx.append(x);continue
        if any(t==' '.join(W(i['text'])) for i in items):bad.append((f['id'],'reads exactly like a real item: the change is in a place the judge does not see'));idx.append(x);continue
        for o in items: # against every real item, whatever "of" says
            a,b=W(o['text']),W(f['text']);d=[x for x in difflib.SequenceMatcher(None,a,b,autojunk=False).get_opcodes() if x[0]!='equal']
            ws=[w for t_,i,j,k,l in d for w in a[i:j]+b[k:l]]
            if all(w in EMPTY for w in ws):bad.append((f['id'],'only small words differ: it reads as a copy'));idx.append(x);break
    good=[f for x,f in enumerate(fakes) if x not in idx];L=sorted(len(W(i['text'])) for i in items);G=sorted(len(W(f['text'])) for f in good)
    looks=len(G)>2 and len(L)>0 and (G[0]>L[-1] or G[-1]<L[0]);return good,bad,looks
def pack(items,fakes,out,seed=None):
    good,bad,looks=refuse(items,fakes)
    for i,w in bad:print(f'refused {i}: {w}')
    if len(items)<2:print(f'NO EXAM: {len(items)} real items, 2 needed, or no careful judge can pass');return 2
    if len(good)<3 or looks:print('NO EXAM: '+('every fake can be told by its length' if looks else f'{len(good)} fakes left, 3 needed'));return 2
    both=[('real',i['id'],i['text']) for i in items]+[('fake',f['id'],f['text']) for f in good];random.Random(seed).shuffle(both);os.makedirs(out,exist_ok=True)
    open(out+'/pack.json','w').write(json.dumps([dict(number=str(n),text=t) for n,(_,_,t) in enumerate(both,1)],indent=1,ensure_ascii=False))
    open(out+'/key.json','w').write(json.dumps({str(n):[k,i] for n,(k,i,_) in enumerate(both,1)}));print(f'{len(items)} items and {len(good)} fakes in {out}/pack.json; keep key.json from the judge');return 0
def first(x):
    m=re.match(r'(KEEP|DROP|CANNOT_TELL)(?![A-Z0-9]|-[A-Z])',x) # the first word decides, whatever follows a space or a mark
    if not m:return x
    rest=x[m.end():];other={'KEEP','DROP','CANNOT_TELL'}-{m[1]}
    return x if any(re.search(r'(?<![A-Z])'+o+r'(?![A-Z])',rest) for o in other) else m[1] # names two verdicts: no answer
def tally(votes):
    """votes: what came back, None for a judge that died -> (verdict, yes, no, unknown)"""
    v=[re.sub(r'\s+','_',str(x or '').strip(' \t\r\n.!"\'*`_#>-\u201c\u201d\u2018\u2019').upper()) for x in votes];v=[first(re.sub(r'^[^A-Z0-9]+','',x)) for x in v];y,n=v.count('KEEP'),v.count('DROP');u=len(v)-y-n
    return ('KEEP' if y>len(v)/2 else 'DROP' if n>len(v)/2 else 'CANNOT_TELL'),y,n,u
def grade(out,V):
    K=json.load(open(out+'/key.json'));F=[k for k,(t,_) in K.items() if t=='fake'];s=lambda k:tally([V.get(k)])[0]
    fell=[K[k][1] for k in F if s(k)=='KEEP'];unk=[K[k][1] for k in F if s(k)=='CANNOT_TELL'];R={K[k][1]:s(k) for k in K if K[k][0]=='real'}
    print(f'fakes: {len(F)-len(fell)-len(unk)} of {len(F)} dropped, {len(fell)} kept {fell or ""}, {len(unk)} not told')
    said=[tally([V.get(k)])[0] for k in K]
    if len(set(said))==1:print('the judge gave one answer to everything, so it judged nothing')
    if fell or len(unk)>len(F)/2 or len(set(said))==1 or all(v=='CANNOT_TELL' for v in R.values()):print('VOID: use another judge');return 1,R
    print('kept',[k for k,v in R.items() if v=='KEEP'],'dropped',[k for k,v in R.items() if v=='DROP'],'cannot tell',[k for k,v in R.items() if v=='CANNOT_TELL']);return 0,R
def main(a):
    try:return run_judge(a)
    except (OSError,ValueError,TypeError,KeyError,AttributeError,IndexError) as e:print(f'CANNOT TELL: bad input ({type(e).__name__}: {e})');return 2
def run_judge(a):
    if a[:1]==['--selftest']:return selftest()
    if a[:1]==['pack'] and len(a)>3:return pack(json.load(open(a[1])),json.load(open(a[2])),a[3])
    if a[:1]==['grade'] and len(a)>2:return grade(a[1],json.load(open(a[2])))[0]
    print(__doc__);return 2
def selftest():
    import tempfile,contextlib,io
    I=[dict(id=f'r{n}',text=f'Rule {n}: run the check on {w} twice and compare the two answers before you trust it') for n,w in enumerate('hooks locks tables notes dates'.split())]
    swap=[dict(id=f'f{n}',of=f'r{n}',text=I[n]['text']) for n in range(3)];small=[dict(id='s',of='r0',text=I[0]['text'].replace('the check on','a check on'))]
    hard=[dict(id=f'h{n}',of=f'r{n}',text=I[n]['text'].replace('twice and compare','once and record').replace('before you trust','because you trust')) for n in range(3)];long=[dict(id=f'l{n}',text='word '*60+str(n)) for n in range(3)]
    d=tempfile.mkdtemp()
    with contextlib.redirect_stdout(io.StringIO()):
        q=[('a fake that differs only where the judge cannot see',pack(I,swap,d+'/a')==2),('a fake that reads as a copy',refuse(I,small)[1]!=[]),('fakes told by their length',pack(I,long,d+'/b')==2),('fakes that change the meaning',pack(I,hard,d+'/c',1)==0)]
        K=json.load(open(d+'/c/key.json'));q+=[('a judge that keeps all is void',grade(d+'/c',{k:'KEEP' for k in K})[0]==1),('a careful judge counts',grade(d+'/c',{k:'DROP' if v[0]=='fake' else 'KEEP' for k,v in K.items()})[0]==0),('a judge that says nothing is void',grade(d+'/c',{})[0]==1),('a judge that drops all is void',grade(d+'/c',{k:'DROP' for k in K})[0]==1)]
    q+=[('three dead judges are no agreement',tally([None]*3)[0]=='CANNOT_TELL'),('one yes and two dead is not a yes',tally(['KEEP',None,None])[0]=='CANNOT_TELL'),('KEEP with a full stop counts',tally(['KEEP.'])[0]=='KEEP'),('a fake that only adds "not" is a good fake',refuse(I,[dict(id='n',of='r0',text=I[0]['text'].replace('before you trust it','before you do not trust it'))])[1]==[] or refuse(I,[dict(id='n',of='r0',text=I[0]['text'].replace('run the','not run the'))])[1]==[]),('a verdict with its reason behind it counts',tally(['KEEP - this one is right'])[0]=='KEEP'),('old turned into new is a good fake',refuse(I,[dict(id='o',of='r0',text=I[0]['text'].replace('run the','new the'))])[1]==[]),('"I pick KEEP" is no answer',tally(['I pick KEEP'])[0]=='CANNOT_TELL'),('two of three',tally(['KEEP','KEEP','DROP'])[0]=='KEEP'),('KEEP because... counts',tally(['KEEP because it is right'])[0]=='KEEP' and tally(['Keep it'])[0]=='KEEP' and tally(['KEEP\nIt is right'])[0]=='KEEP'),('marks after the first word',all(tally([t])[0]=='KEEP' for t in ['**KEEP**: right','KEEP! yes','KEEP? yes','KEEP) yes'])),('two of five, the dead counted, is no verdict',tally(['KEEP','KEEP','DROP',None,None])[0]=='CANNOT_TELL'),('a copy that names the wrong item is still a copy',refuse(I,[dict(id='c',of='r0',text=I[2]['text'].replace('the check on','a check on'))])[1]!=[]),('and changed to of is a good fake',refuse(I,[dict(id='x',of='r0',text=I[0]['text'].replace('twice and compare','twice of compare'))])[1]==[]),('a refused fake does not take its twin by id',len(refuse(I,[dict(id='z',of='r0',text=I[0]['text']),dict(id='z',of='r1',text=I[1]['text'].replace('twice and compare','once and record'))])[0])==1),('an answer may start with a new line, a dash or a curly quote',all(tally([t])[0]=='KEEP' for t in ['\nKEEP','\tKEEP','\u201cKEEP\u201d','- KEEP'])),('brackets, bullets and odd spaces before the word',all(tally([t])[0]=='KEEP' for t in ['[KEEP]','(KEEP)','\u2022 KEEP','\u00a0KEEP'])),('a fake with no words is refused',refuse(I,[dict(id='e',text='')])[1]!=[]),('KEEP-ish, actually DROP is no answer',tally(['KEEP-ish, actually DROP'])[0]=='CANNOT_TELL'),('a change of who acts is a good fake',refuse(I,[dict(id='w',of='r0',text=I[0]['text'].replace('you trust','we trust'))])[1]==[]),('a copy with no "of" is still a copy',refuse(I,[dict(id='c',text=I[2]['text'].replace('the check on','a check on'))])[1]!=[])]
    with contextlib.redirect_stdout(io.StringIO()):q+=[('two real items and long fakes are told by their length',pack(I[:2],[dict(id=f'l{n}',text='word '*60+str(n)) for n in range(3)],d+'/e')==2),('no real items, no exam',pack([],hard,d+'/f')==2)]
    for n,o in q:print('ok  ' if o else 'FAIL',n)
    return 0 if all(o for _,o in q) else 1
if __name__=='__main__':sys.exit(main(sys.argv[1:]))
