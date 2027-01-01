#!/usr/bin/env python3
"""Sealed predictions: say what you expect before you look, in a way that can be checked later, then keep score.

    python3 sealed.py say LOG.jsonl "QUESTION" LOW HIGH [WHY]     before the run: the range you are 80% sure of
    python3 sealed.py open LOG.jsonl NUMBER RESULT                after it: what came out (once; never changed)
    python3 sealed.py score LOG.jsonl                             how often the range held, and which way it missed
    python3 sealed.py print LOG.jsonl                             the newest print: publish it (or send it to someone) to make the log provable
    python3 sealed.py --selftest

Each line holds its full text and the print of the line before, and LOG.jsonl.last holds the newest print, so a changed, dropped or cut line shows. An old ledger here kept only
the prints: 19 predictions, none of which can be checked today because their texts were lost. The prints are plain hashes kept beside the log, so whoever can edit the log can rewrite them too, and deleting both files looks like a new log: for proof to a stranger, publish the newest print (`print`) after each opening. Predictions left sealed count against an honest verdict. Two `say` at once wait for each other.
Exit 0 fine, 1 the log was changed or the ranges are too narrow (under 65% held of 10 or more) or too wide, 2 too few to tell, still sealed ones would change the verdict, or a command that could not be done (no such prediction, opened twice, LOW above HIGH). Standard library only."""
class Mistake(Exception):pass
import datetime,hashlib,json,math,os,sys,time
try:
    import fcntl
    def hold(lk):fcntl.flock(lk,fcntl.LOCK_EX)
except ImportError: # Windows: one byte of the lock file, asked for until it is free; closing the file lets it go
    import msvcrt
    def hold(lk):
        lk.seek(0)
        while True:
            try:return msvcrt.locking(lk.fileno(),msvcrt.LK_NBLCK,1)
            except OSError:time.sleep(.05)
H=lambda s:hashlib.sha256(s.encode()).hexdigest()[:24]
def read(p):
    try:raw=open(p,encoding='utf-8').read()
    except FileNotFoundError:return (None,'the log is gone but its newest print is still here') if os.path.exists(p+'.last') else ([],'')
    L=[l for l in raw.split('\n') if l]
    if L and not raw.endswith('\n'):
        try:json.loads(L[-1])
        except ValueError:L=L[:-1];sys.stderr.write('note: the last line was cut while it was written (a stop mid-write); it is left out and will be cleared on the next write\n')
    if not L and not os.path.exists(p+'.last'):return [],''
    prev='';out=[]
    for i,l in enumerate(L,1):
        try:d=json.loads(l)
        except ValueError:return None,f'line {i} cannot be read'
        if not isinstance(d,dict) or d.get('kind') not in('say','open'):return None,f'line {i} is not a line of this log'
        if d.get('after')!=prev:return None,f'line {i} does not follow the line before it'
        prev=H(l);out.append(d)
    try:n,last=open(p+'.last').read().split()
    except FileNotFoundError:
        if len(out)==1:sys.stderr.write('note: the first line was written but its print was not kept (a stop between the two writes); it is taken as written\n');return out,prev
        return None,'its .last file, which holds the newest print, is missing'
    except (OSError,ValueError):return None,'its .last file, which holds the newest print, cannot be read'
    if last!=prev or int(n)!=len(out):
        if out and int(n)==len(out)-1 and last==(H(L[-2]) if len(L)>1 else '-'):
            sys.stderr.write('note: the newest line was written but its print was not kept (a stop between the two writes); it is taken as written\n')
            return out,prev
        return None,'the end does not match the newest print kept beside it: lines were cut or changed'
    return out,prev
def add(p,make=None,**k):
    with open(p+'.lock','a') as lk:
        hold(lk)
        R,prev=read(p)
        if R is None:raise SystemExit('the log was changed: '+prev)
        if make:k=make(R)
        return write_line(p,R,prev,k)
def write_line(p,R,prev,k):
    good=''.join(l+'\n' for l in [x for x in open(p,encoding='utf-8').read().split('\n') if x][:len(R)]) if os.path.exists(p) else ''
    if os.path.exists(p) and open(p,encoding='utf-8').read()!=good:open(p,'w',encoding='utf-8').write(good) # clear a line cut mid-write
    l=json.dumps(dict(at=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'),after=prev,**k),ensure_ascii=True)
    with open(p,'a',encoding='utf-8') as f:f.write(l+'\n');f.flush();os.fsync(f.fileno())
    open(p+'.last.tmp','w').write(f'{len(R)+1} {H(l)}');os.replace(p+'.last.tmp',p+'.last')
    return H(l)
def say(p,q,lo,hi,why=''):
    lo,hi=float(lo),float(hi);got={}
    if not(math.isfinite(lo) and math.isfinite(hi) and lo<=hi):raise Mistake('LOW and HIGH must be real numbers, LOW first')
    def make(R):got['n']=n=sum(d['kind']=='say' for d in R)+1;return dict(kind='say',n=n,q=q,lo=lo,hi=hi,why=why)
    h=add(p,make);print(f"prediction {got['n']}, print {h}");return 0
def opened(p,n,x):
    n=int(n)
    if not math.isfinite(float(x)):raise Mistake('the result must be a real number; if the run died, leave it sealed')
    def make(R): # checked inside the lock, so two openings at once cannot both pass
        if not any(d['kind']=='say' and d['n']==n for d in R):raise Mistake(f'there is no prediction {n}')
        if any(d['kind']=='open' and d['n']==n for d in R):raise Mistake(f'prediction {n} was opened already')
        return dict(kind='open',n=n,x=float(x))
    add(p,make);return 0
def judge(k,n):
    """k of n ranges held: 0 honest, 1 too sure, 3 too wide"""
    if k/n<.65:return 1
    return 3 if sum(math.comb(n,i)*.8**i*.2**(n-i) for i in range(k,n+1))<.05 else 0
def score(p):
    R,w=read(p)
    if R is None:print('CHANGED:',w);return 1
    S={d['n']:d for d in R if d['kind']=='say'};O=[(S[d['n']],d['x']) for d in R if d['kind']=='open'];a=sum(x>s['hi'] for s,x in O);b=sum(x<s['lo'] for s,x in O);k=len(O)-a-b
    print(f'{len(S)} said, {len(O)} opened, {len(S)-len(O)} still sealed; {k} in range, {a} above, {b} below')
    if len(O)<10:print('CANNOT TELL yet: 10 needed');return 2
    u=len(S)-len(O)
    if u and judge(k,len(S))!=judge(k+u,len(S)):print(f'CANNOT TELL: {u} still sealed, and the verdict hangs on how they came out. Open them, or say why each run died');return 2
    v=judge(k+(u if judge(k,len(S))==judge(k+u,len(S)) and u else 0),len(S)) if u else judge(k,len(O))
    if v==1:print(f'too sure: 80% was said, {k/len(O):.0%} held'+(', and mostly too low' if a>2*b else ', and mostly too high' if b>2*a else ''));return 1
    if v==3:print(f'too wide: 80% was said and {k/len(O):.0%} held, so the ranges say little');return 1
    print('the ranges are honest');return 0
def main(a):
    try:return run_sealed(a)
    except Mistake as e:print(f'NOT DONE: {e}');return 2
    except (OSError,ValueError,TypeError,KeyError,AttributeError,IndexError) as e:print(f'CANNOT TELL: bad input ({type(e).__name__}: {e})');return 2
def run_sealed(a):
    if a[:1]==['--selftest']:return selftest()
    if a[:1]==['say'] and len(a)>4:return say(*a[1:6])
    if a[:1]==['open'] and len(a)>3:return opened(*a[1:4])
    if a[:1]==['score'] and len(a)>1:return score(a[1])
    if a[:1]==['print'] and len(a)>1:R,w=read(a[1]);print(w if R is not None else 'CHANGED: '+w);return 0 if R is not None else 1
    print(__doc__);return 2
def selftest():
    import tempfile,contextlib,io;q=[];d=tempfile.mkdtemp()
    def out(f,*a):
        with contextlib.redirect_stdout(io.StringIO()):
            try:return f(*a)
            except (SystemExit,Mistake) as e:return str(e)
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
    for i in range(20):out(say,d+'/s','n',1,2)
    for i in range(10):out(opened,d+'/s',i+1,1.5)
    q.append(('misses left sealed are not honest',out(score,d+'/s')==2))
    for i in range(20):out(say,d+'/v','n',0,1000)
    for i in range(13):out(opened,d+'/v',i+1,5)
    q.append(('hits left sealed do not hide too wide',out(score,d+'/v')!=0))
    q.append(('opening twice is a mistake, not a changed log',main(['open',d+'/v','1','5'])==2 and main(['open',d+'/v','99','5'])==2 and main(['say',d+'/v','q','5','1'])==2))
    L=open(d+'/v').read().split('\n');L[2]='[1]';open(d+'/x','w').write('\n'.join(L));shutil.copy(d+'/v.last',d+'/x.last')
    q.append(('a line that is not a log line is CHANGED',out(score,d+'/x')==1))
    L=open(d+'/s').read().split('\n')[:-1];open(d+'/s.last','w').write(f'{len(L)-1} {H(L[-2])}')
    q.append(('a stop between the two writes is mended, not called changed',out(score,d+'/s')==2 and out(say,d+'/s','n',1,2)==0 and read(d+'/s')[0] is not None))
    import threading
    def quiet(f,*a):
        try:f(*a)
        except (SystemExit,Mistake):pass
    with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
        T=[threading.Thread(target=quiet,args=(say,d+'/r','n',1,2)) for _ in range(8)];[t.start() for t in T];[t.join() for t in T]
        T=[threading.Thread(target=quiet,args=(opened,d+'/r',1,x)) for x in range(6)];[t.start() for t in T];[t.join() for t in T]
    R=read(d+'/r')[0];q.append(('eight at once get eight numbers',sorted(x['n'] for x in R if x['kind']=='say')==list(range(1,9))));q.append(('six openings at once: one is kept',sum(x['kind']=='open' for x in R)==1))
    with contextlib.redirect_stderr(io.StringIO()):
        out(say,d+'/g','n',1,2);os.remove(d+'/g.last');q.append(('a stop after the very first line is mended',read(d+'/g')[0] is not None))
        out(say,d+'/h','n',1,2);open(d+'/h','a').write('{"at": "2026');q.append(('a line cut mid-write is left out and cleared',read(d+'/h')[0] is not None and out(say,d+'/h','n',1,2)==0 and len(read(d+'/h')[0])==2))
        open(d+'/k','w').close();q.append(('an empty new file is a new log',out(say,d+'/k','n',1,2)==0))
    for n,o in q:print('ok  ' if o else 'FAIL',n)
    return 0 if all(o for _,o in q) else 1
if __name__=='__main__':sys.exit(main(sys.argv[1:]))
