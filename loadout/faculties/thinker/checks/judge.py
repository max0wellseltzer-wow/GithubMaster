#!/usr/bin/env python3
"""Judge: build a judge's exam that can tell, and count votes without inventing any.

    python3 judge.py pack ITEMS.json FAKES.json OUT      items [{"id","text"}], fakes [{"id","of","text"}]: a shuffled pack, the key kept apart
    python3 judge.py grade OUT VERDICTS.json             {"number": "KEEP"|"DROP"|"CANNOT_TELL"}
    python3 judge.py --selftest

A fake is refused before the exam when it would not test judgement: the text the judge reads is the same as a real item's, or
so near that it reads as a copy (only noticing copies is tested), or it can be told by its looks (all fakes shorter or longer than the real ones).
It cannot see that a changed word means the same (compare, contrast): read your fakes once. A judge who died, or answered something else, is CANNOT TELL, never a yes and never a no; votes are divided by the votes that came.
Exit 0 usable, 1 the judge fell for a fake (nothing it said counts), 2 no exam possible. Standard library only."""
import difflib,json,os,random,re,sys
EMPTY=set('a an the of to is are it its this that and by for with as at be was were your you we our then so also just very'.split()) # words that change nothing
W=lambda s:re.findall(r'\w+',str(s).lower())
def near(a,b):
    x,y=W(a),W(b);return difflib.SequenceMatcher(None,x,y,autojunk=False).ratio() if x and y else 0
def refuse(items,fakes):
    by={i['id']:i for i in items};bad=[]
    for f in fakes:
        t=' '.join(W(f['text']))
        if any(t==' '.join(W(i['text'])) for i in items):bad.append((f['id'],'reads exactly like a real item: the change is in a place the judge does not see'));continue
        o=by.get(f.get('of'))
        if o:
            a,b=W(o['text']),W(f['text']);d=[x for x in difflib.SequenceMatcher(None,a,b,autojunk=False).get_opcodes() if x[0]!='equal']
            ws=[w for t_,i,j,k,l in d for w in a[i:j]+b[k:l]]
            if all(w in EMPTY for w in ws):bad.append((f['id'],'only small words differ: it reads as a copy'))
    good=[f for f in fakes if f['id'] not in {b[0] for b in bad}];L=sorted(len(W(i['text'])) for i in items);G=sorted(len(W(f['text'])) for f in good)
    looks=len(G)>2 and len(L)>2 and (G[0]>L[-1] or G[-1]<L[0]);return good,bad,looks
def pack(items,fakes,out,seed=None):
    good,bad,looks=refuse(items,fakes)
    for i,w in bad:print(f'refused {i}: {w}')
    if len(good)<3 or looks:print('NO EXAM: '+('every fake can be told by its length' if looks else f'{len(good)} fakes left, 3 needed'));return 2
    both=[('real',i['id'],i['text']) for i in items]+[('fake',f['id'],f['text']) for f in good];random.Random(seed).shuffle(both);os.makedirs(out,exist_ok=True)
    open(out+'/pack.json','w').write(json.dumps([dict(number=str(n),text=t) for n,(_,_,t) in enumerate(both,1)],indent=1,ensure_ascii=False))
    open(out+'/key.json','w').write(json.dumps({str(n):[k,i] for n,(k,i,_) in enumerate(both,1)}));print(f'{len(items)} items and {len(good)} fakes in {out}/pack.json; keep key.json from the judge');return 0
def tally(votes):
    """votes: what came back, None for a judge that died -> (verdict, yes, no, unknown)"""
    v=[re.sub(r'\s+','_',str(x or '').strip(' .!"\'*`').upper()) for x in votes];v=[re.match(r'(KEEP|DROP|CANNOT_TELL)(?=$|[_]?[:;,.(\-])',x)[1] if re.match(r'(KEEP|DROP|CANNOT_TELL)(?=$|[_]?[:;,.(\-])',x) else x for x in v];y,n=v.count('KEEP'),v.count('DROP');u=len(v)-y-n
    return ('CANNOT_TELL' if y+n<=len(v)/2 or y==n else 'KEEP' if y>n else 'DROP'),y,n,u
def grade(out,V):
    K=json.load(open(out+'/key.json'));F=[k for k,(t,_) in K.items() if t=='fake'];s=lambda k:tally([V.get(k)])[0]
    fell=[K[k][1] for k in F if s(k)=='KEEP'];unk=[K[k][1] for k in F if s(k)=='CANNOT_TELL'];R={K[k][1]:s(k) for k in K if K[k][0]=='real'}
    print(f'fakes: {len(F)-len(fell)-len(unk)} of {len(F)} dropped, {len(fell)} kept {fell or ""}, {len(unk)} not told')
    said=[tally([V.get(k)])[0] for k in K]
    if len(set(said))==1:print('the judge gave one answer to everything, so it judged nothing')
    if fell or len(unk)>len(F)/2 or len(set(said))==1 or all(v=='CANNOT_TELL' for v in R.values()):print('VOID: use another judge');return 1,R
    print('kept',[k for k,v in R.items() if v=='KEEP'],'dropped',[k for k,v in R.items() if v=='DROP'],'cannot tell',[k for k,v in R.items() if v=='CANNOT_TELL']);return 0,R
def main(a):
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
    q+=[('three dead judges are no agreement',tally([None]*3)[0]=='CANNOT_TELL'),('one yes and two dead is not a yes',tally(['KEEP',None,None])[0]=='CANNOT_TELL'),('KEEP with a full stop counts',tally(['KEEP.'])[0]=='KEEP'),('a fake that only adds "not" is a good fake',refuse(I,[dict(id='n',of='r0',text=I[0]['text'].replace('before you trust it','before you do not trust it'))])[1]==[] or refuse(I,[dict(id='n',of='r0',text=I[0]['text'].replace('run the','not run the'))])[1]==[]),('a verdict with its reason behind it counts',tally(['KEEP - this one is right'])[0]=='KEEP'),('old turned into new is a good fake',refuse(I,[dict(id='o',of='r0',text=I[0]['text'].replace('run the','new the'))])[1]==[]),('"I pick KEEP" is no answer',tally(['I pick KEEP'])[0]=='CANNOT_TELL'),('two of three',tally(['KEEP','KEEP','DROP'])[0]=='KEEP')]
    for n,o in q:print('ok  ' if o else 'FAIL',n)
    return 0 if all(o for _,o in q) else 1
if __name__=='__main__':sys.exit(main(sys.argv[1:]))
