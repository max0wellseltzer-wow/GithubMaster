#!/usr/bin/env python3
"""Sealed predictions: say what you expect before you look, in a way that can be checked later, then keep score.

    python3 sealed.py say LOG.jsonl "QUESTION" LOW HIGH [WHY]     before the run: the range you are 80% sure of
    python3 sealed.py open LOG.jsonl NUMBER RESULT                after it: what came out (once; never changed)
    python3 sealed.py score LOG.jsonl                             how often the range held, and which way it missed
    python3 sealed.py --selftest

Each line holds its full text and the print of the line before, and LOG.jsonl.last holds the newest print, so a changed, dropped or cut line shows. An old ledger here kept only
the prints: 19 predictions, none of which can be checked today because their texts were lost. For proof to a stranger, publish the last print.
Exit 0 fine, 1 the log was changed or the ranges are too narrow (under 65% held of 10 or more), 2 too few to tell. Standard library only."""
import datetime,hashlib,json,math,os,sys
H=lambda s:hashlib.sha256(s.encode()).hexdigest()[:24]
def read(p):
    try:L=[l for l in open(p,encoding='utf-8').read().split('\n') if l]
    except FileNotFoundError:return (None,'the log is gone but its newest print is still here') if os.path.exists(p+'.last') else ([],'')
    prev='';out=[]
    for i,l in enumerate(L,1):
        try:d=json.loads(l)
        except ValueError:return None,f'line {i} cannot be read'
        if d.get('after')!=prev:return None,f'line {i} does not follow the line before it'
        prev=H(l);out.append(d)
    try:n,last=open(p+'.last').read().split()
    except (OSError,ValueError):return None,'its .last file, which holds the newest print, is missing'
    if last!=prev or int(n)!=len(out):return None,'the end does not match the newest print kept beside it: lines were cut or changed'
    return out,prev
def add(p,**k):
    R,prev=read(p)
    if R is None:raise SystemExit('the log was changed: '+prev)
    l=json.dumps(dict(at=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'),after=prev,**k),ensure_ascii=True)
    with open(p,'a',encoding='utf-8') as f:f.write(l+'\n');f.flush();os.fsync(f.fileno())
    open(p+'.last.tmp','w').write(f'{len(R)+1} {H(l)}');os.replace(p+'.last.tmp',p+'.last')
    return H(l)
def say(p,q,lo,hi,why=''):
    lo,hi=float(lo),float(hi);n=sum(d['kind']=='say' for d in read(p)[0] or [])+1
    if not(math.isfinite(lo) and math.isfinite(hi) and lo<=hi):raise SystemExit('LOW and HIGH must be real numbers, LOW first')
    print(f'prediction {n}, print {add(p,kind="say",n=n,q=q,lo=lo,hi=hi,why=why)}');return 0
def opened(p,n,x):
    R=read(p)[0] or [];n=int(n)
    if not any(d['kind']=='say' and d['n']==n for d in R):raise SystemExit(f'there is no prediction {n}')
    if any(d['kind']=='open' and d['n']==n for d in R):raise SystemExit(f'prediction {n} was opened already')
    if not math.isfinite(float(x)):raise SystemExit('the result must be a real number; if the run died, leave it sealed')
    add(p,kind='open',n=n,x=float(x));return 0
def score(p):
    R,w=read(p)
    if R is None:print('CHANGED:',w);return 1
    S={d['n']:d for d in R if d['kind']=='say'};O=[(S[d['n']],d['x']) for d in R if d['kind']=='open'];a=sum(x>s['hi'] for s,x in O);b=sum(x<s['lo'] for s,x in O);k=len(O)-a-b
    print(f'{len(S)} said, {len(O)} opened, {len(S)-len(O)} still sealed; {k} in range, {a} above, {b} below')
    if len(O)<10:print('CANNOT TELL yet: 10 needed');return 2
    if k/len(O)<.65:print(f'too sure: 80% was said, {k/len(O):.0%} held'+(', and mostly too low' if a>2*b else ', and mostly too high' if b>2*a else ''));return 1
    n=len(O);wide=sum(math.comb(n,i)*.8**i*.2**(n-i) for i in range(k,n+1))
    if wide<.05:print(f'too wide: 80% was said and {k/n:.0%} held, so the ranges say little');return 1
    print('the ranges are honest');return 0
def main(a):
    if a[:1]==['--selftest']:return selftest()
    if a[:1]==['say'] and len(a)>4:return say(*a[1:6])
    if a[:1]==['open'] and len(a)>3:return opened(*a[1:4])
    if a[:1]==['score'] and len(a)>1:return score(a[1])
    print(__doc__);return 2
def selftest():
    import tempfile,contextlib,io;q=[];d=tempfile.mkdtemp()
    def out(f,*a):
        with contextlib.redirect_stdout(io.StringIO()):
            try:return f(*a)
            except SystemExit as e:return str(e)
    p=d+'/a'
    for i in range(12):out(say,p,f'how many \u2028 faults {i}',1,5)
    q.append(('nothing opened yet',out(score,p)==2))
    for i in range(12):out(opened,p,i+1,3 if i<10 else 9)
    q+=[('10 of 12 in range is honest',out(score,p)==0),('no second opening','already' in str(out(opened,p,1,2)))]
    import shutil
    s=open(p).read();open(d+'/b','w').write(s.replace('"hi": 5.0','"hi": 9.0',1));L=s.split('\n')[:-1];open(d+'/c','w').write('\n'.join(L[:3]+L[4:])+'\n');open(d+'/t','w').write('\n'.join(L[:-1])+'\n')
    for x in 'bct':shutil.copy(p+'.last',d+f'/{x}.last')
    q+=[('a cut end shows',out(score,d+'/t')==1),('no result that is no number','real number' in str(out(opened,p,1,'nan')) or 'already' in str(out(opened,p,1,'nan'))),('no endless range','real numbers' in str(out(say,p,'x','-inf','inf')))]
    q+=[('a changed range shows',out(score,d+'/b')==1),('a dropped line shows',out(score,d+'/c')==1),('adding to a changed log is refused','changed' in str(out(say,d+'/c','x',1,2)))]
    for i in range(12):out(say,d+'/e','n',1,2);out(opened,d+'/e',i+1,4)
    for i in range(20):out(say,d+'/w','n',0,1e6);out(opened,d+'/w',i+1,4)
    os.remove(d+'/b');q+=[('ranges that hold everything are told',out(score,d+'/w')==1),('a log that vanished shows',out(score,d+'/b')==1)]
    q.append(('always too low is told',out(score,d+'/e')==1))
    for n,o in q:print('ok  ' if o else 'FAIL',n)
    return 0 if all(o for _,o in q) else 1
if __name__=='__main__':sys.exit(main(sys.argv[1:]))
