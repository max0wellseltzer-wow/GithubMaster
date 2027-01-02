# file-level "A uses B.f" pairs, cross-file, python: truth by ast+imports; graphify; plain regex+import
import ast,json,re,subprocess,collections,sys,os
top=sys.argv[1]; os.chdir(top)
files=[f for f in subprocess.run(['git','ls-files','-z','*.py'],capture_output=True,text=True).stdout.split('\0') if f and not re.search(r'(^|/)(archived?|nursery|scratch|evals|fleet-out|90-archive)/',f)]
T={};src={}
for f in files:
    try: src[f]=open(f,encoding='utf-8',errors='replace').read(); T[f]=ast.parse(src[f])
    except Exception: pass
stem=collections.defaultdict(list)
for f in T: stem[os.path.basename(f)[:-3]].append(f)
defs={f:{n.name for n in t.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef))} for f,t in T.items()}
def target(mod,f):
    c=stem.get(mod.split('.')[-1],[])
    same=[x for x in c if os.path.dirname(x)==os.path.dirname(f)]
    return same[0] if same else c[0] if len(c)==1 else None
truth=set();rx=set()
for f,t in T.items():
    mods={};names={}
    for n in ast.walk(t):
        if isinstance(n,ast.Import):
            for a in n.names:
                b=target(a.name,f)
                if b: mods[a.asname or a.name.split('.')[0]]=b
        elif isinstance(n,ast.ImportFrom) and n.module:
            b=target(n.module,f)
            for a in n.names:
                if b and a.name in defs[b]: names[a.asname or a.name]=(b,a.name)
    for n in ast.walk(t):
        if isinstance(n,ast.Attribute) and isinstance(n.value,ast.Name) and n.value.id in mods and n.attr in defs[mods[n.value.id]]: truth.add((f,mods[n.value.id],n.attr))
        if isinstance(n,ast.Name) and n.id in names: truth.add((f,)+names[n.id])
    imported=set(mods.values())|{b for b,_ in names.values()}
    words=set(re.findall(r'[A-Za-z_]\w*',src[f]))
    for b in imported:
        for d in defs[b]&words: rx.add((f,b,d))
truth={x for x in truth if x[0]!=x[1]}; rx={x for x in rx if x[0]!=x[1]}
g=json.load(open('graphify-out/graph.json')); N={n['id']:n for n in g['nodes']}
def G(rel):
    out=set()
    for l in g['links']:
        if l['relation'] in rel:
            a,b=l.get('source_file'),N.get(l['target'],{})
            bf=b.get('source_file'); nm=str(b.get('label','')).removesuffix('()')
            if a and bf and a!=bf and bf in T and a in T and nm in defs[bf]: out.add((a,bf,nm))
    return out
for name,s in (('graph calls',G({'calls'})),('graph all uses',G({'calls','references','indirect_call','imports','uses','inherits'})),('regex+import',rx)):
    hit=len(s&truth); print(f'{name:16} pairs {len(s):6} precision {hit/len(s):.3f} recall {hit/len(truth):.3f}')
print('truth',len(truth))
A=G({'calls','references','indirect_call','imports','uses','inherits'}); u=A|rx; print('union', len(u&truth)/len(u), len(u&truth)/len(truth))
print('graph says, truth not:',list(A-truth)[:8]); print('graph misses:',list(truth-A)[:8])
# where a definition is
bad=tot=0
for n in g['nodes']:
    f=n.get('source_file')
    if n.get('file_type')=='code' and f in T and n.get('_callable') and str(n['label']).endswith('()'):
        nm=n['label'].rstrip('()').lstrip('.'); ln=int(str(n['source_location'])[1:] or 0); tot+=1
        lines=src[f].splitlines(); bad+= not any(re.search(r'\b(def|class)\s+'+re.escape(nm)+r'\b',x) for x in lines[max(0,ln-1):ln+6])
print('def lines right',tot-bad,'of',tot)
