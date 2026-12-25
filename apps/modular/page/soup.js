/* Pieces grown from the primordial soup: sets that travel together, where a dial flips, crossing two racks, a watcher bred from your own past,
   and the soup itself as a workflow. GHM's real code answers, here in the page. No Claude. */
'use strict';
/* ---------- modules that are always used together in GHM's own racks ---------- */
const NATN={'caveman.gate':'Caveman talk','bisect.gallop':'A way back','breaker.trip':'No going in circles','claims.tests':'Proof and a spare copy','cut.ask':'Secrets and strangers','lift.changed':'The right test first','callers.sig':'Careful edits','bigwrite.cap':'Nothing gets lost','dupes.clones':'No twins','layout.project':'A tidy project','memory.changelog':'Memory keepers','budget.conductor':'What it costs','claims.files':'Files that exist','decide.log':'Where we were','budget.plan':'Small spending'};
let natL;const groupsOf=()=>natL??=(()=>{const sets=STACKS.map(x=>new Set(x[1])),cnt={},pr={};let g=[];for(const s of sets){const l=[...s].filter(n=>P[n]).sort();for(const n of l)cnt[n]=(cnt[n]||0)+1;l.forEach((a,i)=>l.slice(i+1).forEach(b=>{const k=a+'|'+b;pr[k]=(pr[k]||0)+1}))}
 for(const[k,n]of Object.entries(pr)){const[a,b]=k.split('|');if(n<2||n!==cnt[a]||n!==cnt[b])continue;const hit=g.filter(x=>x.has(a)||x.has(b));g=[...g.filter(x=>!hit.includes(x)),new Set([a,b,...hit.flatMap(x=>[...x])])]}
 return g.map(s=>{const m=[...s].sort();return{key:m[0],m,n:NATN[m[0]]||`${nameOf(m[0])} and company`,in:sets.filter(x=>m.every(n=>x.has(n))).length}}).filter(x=>x.m.filter(n=>P[n].st==='live').length>1)})();
const natBlock=g=>({n:g.n,box:{say:'',kind:'do',exits:[],takes:[],m:g.m.map(n=>({n}))},snap:[],mine:{}});
function natLine(){if(S.zoom||job||S.mods.length<2)return null;const seen=S.natSeen||[],L=groupsOf().filter(g=>!seen.includes(g.key)),g=L.find(g=>g.m.every(isIn)),h=!g&&L.find(g=>g.m.length>2&&g.m.filter(n=>!isIn(n)).length===1),x=g||h;if(!x)return null;const done=()=>{S.natSeen=[...(S.natSeen||[]),x.key];save();$('nat')?.remove()},lack=h&&h.m.find(n=>!isIn(n));
 return el('div',{id:'nat'},el('span',{textContent:g?`GHM always uses these ${g.m.length} together: ${few(g.m.map(nameOf))}.`:`You have ${h.m.length-1} that GHM always uses with ${nameOf(lack)}.`}),el('span',{className:'row'},g?btn('Fold them',()=>{done();foldSheet(g.m,g.n)}):btn('Add it',()=>{done();add(lack)}),btn('No thanks',done)))}

/* ---------- where a dial flips ---------- */
const flipKey=(n,c)=>n+' '+c;
async function flipOf(m,k,i,on){const[c,v]=k,s=SIG[i],whole=Number.isInteger(v),rd=x=>whole?Math.max(1,Math.round(x)):x,at=async x=>{on?.();const sp=await specOf({n:m.n,src:m.src,k:{...m.k,[c]:x}});for(let j=PRE[i]||0;j>=0;j--)if(handled(s,(await ask({do:'play',mods:[sp],pre:Array(j).fill(s.s),step:s.s})).rows||[]).length)return true;return false};
 let lo=rd(v/64),hi=rd(v*64);const a=await at(lo),b=await at(hi);if(a===b)return{i,none:1,on:a};
 while(hi/lo>1.03&&(!whole||hi-lo>1)){const mid=rd(Math.sqrt(lo*hi));if(mid<=lo||mid>=hi)break;if(await at(mid)===a)lo=mid;else hi=mid}
 return{i,below:a,at:a?hi:lo,edge:a?lo:hi}}
const flipSay=(f,now)=>{const t=SIG[f.i].t,q=/“/.test(t)?t:`“${t}”`;return f.none?`${q}: no setting here changes that.`:`${q}: handled ${f.below?`up to about ${fmt(f.edge)}`:`from about ${fmt(f.edge)}`}. ${(f.below?now<=f.edge:now>=f.edge)?'You are on the safe side.':'Right now it gets through.'}`};
const canFlip=async m=>{if(!P[m.n]||info(m.n).st!=='live'||!info(m.n).kn.length)return[];const d=(await power())[m.n]?.d||[];return d.length?info(m.n).kn.filter(k=>+k[1]>0):[]};
function flipPart(m,k){const box=el('div',{className:'flipat'}),show=()=>{const f=S.flip?.[flipKey(m.n,k[0])];box.replaceChildren(...(f||[]).map(x=>el('p',{textContent:flipSay(x,m.k?.[k[0]]??k[1])})),btn(f?'Find it again':'Find where it flips',go,'k'),...(f||[]).filter(x=>!x.none).slice(0,1).map(x=>btn('Set it to the edge',()=>{mark();m.k={...m.k,[k[0]]:x.edge};changed();const y=$('sheet').scrollTop;openMod(m);$('sheet').scrollTop=y})))};
 async function go(){if(trial||booted!==1)return toast('One moment, GHM’s code is busy');trial=1;const say=el('p',{role:'status',textContent:'Turning it…'});box.replaceChildren(say);let n=0;try{const out=[];for(const i of(await power())[m.n].d)out.push(await flipOf(m,k,i,()=>{if(!box.isConnected||$('sheet').hidden)throw STOPPED;say.textContent=`Turning it… ${++n} tries`}));(S.flip??={})[flipKey(m.n,k[0])]=out;save();trial=0;if(ac&&S.vol)osc('square',520,ac.currentTime,.06,.12);const y=$('sheet').scrollTop;openMod(m);$('sheet').scrollTop=y}catch(e){if(e!==STOPPED){console.error(e);box.replaceChildren(para('That stopped early.'),btn('Try again',go,'k'))}}finally{trial=0;specKey=null;covSoon()}}
 canFlip(m).then(l=>{if(l.includes(k))show()});return box}
const flipMark=(m,c)=>S.flip?.[flipKey(m.n,c)]?.find(x=>!x.none)?.edge;
const flipAll=()=>bench('Where it flips','Looking for dials with a danger behind them.',async tick=>{const L=[];for(const m of S.mods)for(const k of await canFlip(m))L.push([m,k]);if(!L.length)return[para('No dial in this rack is tied to a danger the toy can play. Three strikes and Size limiter have one.')];const pw=await power(),out=[];let j=0;for(const[m,k]of L){const f=[];let n=0;for(const i of pw[m.n].d)f.push(await flipOf(m,k,i,()=>tick((j+Math.min(.9,n++/22))/L.length,`Turning a dial on ${nameOf(m.n)}. ${n} tries.`)));(S.flip??={})[flipKey(m.n,k[0])]=f;out.push([m,k,f]);j++}save();out.sort((a,b)=>b[2].filter(x=>!x.none).length-a[2].filter(x=>!x.none).length);
 return[para('Each dial, turned until the module stopped doing its job. The number belongs to the toy’s own example of that danger.'),...out.map(([m,k,f])=>modRow(m.n,`${kName(k)} is at ${unit(m.k?.[k[0]]??k[1],knOf(k)?.[1])}. ${f.map(x=>flipSay(x,m.k?.[k[0]]??k[1])).join(' ')}`,btn('Open',()=>openMod(m))))]});

/* ---------- cross two ---------- */
const fitM=(r,n)=>r.n*10-r.bad.length*9-n*2;
function crossList(){const L=racksList();for(const x of S.blocks||[])L.push({t:'Flowblock: '+x.n,m:x.box.m,mine:x.mine});if(FL&&S.flow)for(const[s]of boxes())if(!(S.blocks||[]).some(x=>x.n===fName(s.n)))L.push({t:'In your workflow: '+fName(s.n),m:s.box.m});return L.filter(r=>r.now?S.mods.length:r.m.length)}
function crossSheet(){const L=crossList(),opt=i=>L.map((r,j)=>el('option',{value:j,textContent:r.t,selected:j===i})),a=el('select',{className:'field','aria-label':'First parent'},...opt(0)),b=el('select',{className:'field','aria-label':'Second parent'},...opt(1));
 sheet('Cross two',para('Pick two racks or flowblocks. They can have children in six ways. The three that look best on paper are then tested for real against both parents. Big racks take up to a minute.'),el('div',{className:'two'},a,b),el('div',{className:'row',style:'margin-top:12px'},btn('Cross them',()=>a.value===b.value?toast('Pick two different ones'):cross(L[a.value],L[b.value]),'go'),btn('Surprise me',()=>{const s=shuf(L.map((_,i)=>i));a.value=s[0];b.value=s[1]})))}
const cross=(ra,rb)=>bench('Cross two','Testing the parents.',async tick=>{const seen={},own=x=>fcopy(x).map(m=>typeof m==='string'?{n:m}:m).filter(m=>info(m.n)).map(({id,...m})=>m),A=own(ra.now?S.mods:ra.m),B=own(rb.now?S.mods:rb.m),mine={...(ra.mine||{}),...(rb.mine||{})},uniqN=l=>[...new Map(l.map(m=>[m.n,m]).reverse()).values()].reverse(),keyOf=l=>l.map(m=>m.n).sort().join();
 const test=async(l,on,list)=>seen[JSON.stringify(l)]??=await measure(await specAs({m:l,mine}),on,list),a=await test(A,(x,t)=>tick(x*.3,`${ra.t}: ${t}`)),b=await test(B,(x,t)=>tick(.3+x*.3,`${rb.t}: ${t}`)),hot=DANG().filter(i=>a.h[i]||b.h[i]),acts=m=>info(m.n).j.includes(2)&&!m.off?.includes(2),K1=[];
 K1.push(['Everything of both','All of the first and all of the second.',uniqN([...A,...B])]);
 const gain=B.filter(m=>!A.some(x=>x.n===m.n)).map(m=>[Object.entries(b.h).filter(([i,l])=>l.includes(m.n)&&!a.h[i]).length,m]).sort((x,y)=>y[0]-x[0])[0];if(gain?.[0])K1.push(['One gift',`The first, plus the one module of the second that helps it most: ${nameOf(gain[1].n)}.`,[...A,gain[1]]]);
 K1.push(['A transplant','The first, with everything the second does before Claude acts.',uniqN([...A.filter(m=>!acts(m)),...B.filter(acts)])]);
 K1.push(['Half and half','Every other module of each.',uniqN([...A.filter((_,i)=>i%2===0),...B.filter((_,i)=>i%2)])]);
 K1.push(['Common ground','Only what both have.',A.filter(m=>B.some(x=>x.n===m.n))]);
 K1.push(['Best of each','For every danger, the module that handles it in one of the parents.',uniqN(DANG().map(i=>a.h[i]?.[0]?A.find(m=>m.n===a.h[i][0]):b.h[i]?.[0]?B.find(m=>m.n===b.h[i][0]):null).filter(Boolean))]);
 const sa=fitM(a,A.length),sb=fitM(b,B.length),out=[],copies=[],paper=m=>{const n=new Set(m.map(x=>x.n));return hot.filter(i=>[...(a.h[i]||[]),...(b.h[i]||[])].some(x=>n.has(x))).length*10-m.length*2},had=new Set([keyOf(A),keyOf(B),'']);
 for(const x of K1){const k=keyOf(x[2]);if(had.has(k))copies.push(x[0]);else{had.add(k);out.push({t:x[0],how:x[1],m:x[2],p:paper(x[2])})}}out.sort((x,y)=>y.p-x.p);const rest=out.splice(3);
 for(const[j,x]of out.entries()){x.r=await test(x.m,(q,t)=>tick(.6+(j+q)/out.length*.4,`${x.t}: ${t}`),hot);x.s=fitM(x.r,x.m.length);x.good=x.s>Math.max(sa,sb);x.v=x.good?'Better than both':x.s<Math.min(sa,sb)?'Worse than both':'No better';const does=new Set(Object.values(x.r.h).flat());x.along=x.m.map(m=>m.n).filter(n=>!does.has(n))}
 out.sort((x,y)=>y.s-x.s);
 const say=(r,n)=>`${r.n} of ${DANG().length} dangers, ${plural(n,'module')}${r.bad.length?`, in the way of ${few(r.bad)}`:''}`,nm=x=>`${christen(x.m.map(m=>m.n))}, ${x.t.toLowerCase()}`;
 return[para(`${ra.t}: ${say(a,A.length)}. ${rb.t}: ${say(b,B.length)}.`),para(out.some(x=>x.good)?`${out.filter(x=>x.good).length} of ${out.length} children beat both parents.`:'No child beat both parents this time.'),...out.map(x=>el('div',{className:'li wide kid'+(x.good?' good':'')},el('b',{textContent:`${christen(x.m.map(m=>m.n))}: ${x.v}`}),el('small',{textContent:`${x.t}. ${x.how} ${say(x.r,x.m.length)}.`}),x.along?.length?el('small',{textContent:`Along for the ride in these tests: ${x.along.map(nameOf).join(', ')}. They may still help with things the toy can’t play.`}):null,el('span',{className:'row'},btn('Load it',()=>unpack({n:nm(x),m:x.m,mine}),x.good?'go':'k'),btn('Make it a flowblock',async()=>{Object.assign(S.mine,{...mine,...S.mine});if(S.zoom)foldUp();await setMode('flow',1);if(!FL)return;fchange(()=>putStep(newBox(christen(x.m.map(m=>m.n)),fcopy(x.m))));shut();toast('It is a piece in your workflow','Undo',fundo)})))),rest.length?para(`Not tested, weaker on paper: ${rest.map(x=>x.t.toLowerCase()).join(', ')}.`):null,copies.length?para(`Came out the same as another one, or empty: ${copies.map(x=>x.toLowerCase()).join(', ')}.`):null,btn('Cross again',crossSheet)]});
/* the same parts always get the same name */
function christen(names){const syl='mi zu eth ka ro len sha vi tor ne al do bry qua fen li mar oo sil ta wyn go hep ur ce lo ban ix ray su del po'.split(' '),h=hash([...names].sort().join())>>>0,a=syl[h%32],b=syl[(h>>>5)%32],c=syl[(h>>>10)%32],w=a+b+(names.length>3?c:'');if(/tali?ban|kaka|hepoo|pooo|banal/.test(w))return christen([...names,'again']);return w[0].toUpperCase()+w.slice(1)}

/* ---------- hatch a watcher: a small rule chosen on the older sessions, judged once on the newer ones it never saw ---------- */
const HATCH=(()=>{
const word=t=>(String(t).trim().match(/^(?:sudo\s+|cd\s+\S+\s*&&\s*|[A-Z_]+=\S+\s+)*([\w.\/-]+)/)||[,''])[1].split('/').pop();
/* facts known BEFORE the command runs */
function facts(cmds,i){const t=cmds[i].text,w=word(t),p=cmds.slice(0,i);let run=0;for(let k=i-1;k>=0&&cmds[k].fail;k--)run++;
 const lastSame=[...p].reverse().find(c=>word(c.text)===w),f={['starts='+w]:!!w,'just_failed':run>=1,'failed_twice':run>=2,'same_failed_last_time':!!lastSame?.fail,'first_time':!lastSame,'exact_repeat':p.slice(-5).some(c=>c.text===t),'long':t.length>=200,'has_pipe':/\|/.test(t),'has_chain':/&&|;/.test(t),'late':i>=60};return f}
const wilson=(k,n,z=1.96)=>{if(!n)return 0;const p=k/n,d=1+z*z/n;return Math.max(0,(p+z*z/(2*n)-z*Math.sqrt(p*(1-p)/n+z*z/(4*n*n)))/d)};
function hatch(sessions,{keep=3,minPast=12,minNew=8}={}){
 const flat=sessions.map(s=>s.map((c,i)=>({f:facts(s,i),bad:!!c.fail}))),total=flat.reduce((a,s)=>a+s.length,0);let cut=0,seen=0;while(cut<flat.length-1&&seen<total*.7)seen+=flat[cut++].length;
 const old=flat.slice(0,cut).flat(),neu=flat.slice(cut).flat(),rate=l=>l.filter(e=>e.bad).length/(l.length||1),bo=rate(old),bn=rate(neu);
 if(old.length<60||neu.length<30||!bo)return{born:[],still:[],why:'not enough',old:old.length,neu:neu.length};
 const cnt={};for(const e of old)for(const k in e.f)if(e.f[k])cnt[k]=(cnt[k]||0)+1;const atoms=Object.keys(cnt).filter(k=>cnt[k]>=minPast&&cnt[k]<=old.length*.95).flatMap(k=>[[k,0],[k,1]]);
 const holds=(r,e)=>r.every(([k,neg])=>!!e.f[k]!==!!neg),judge=(r,l,b)=>{const h=l.filter(e=>holds(r,e)),k=h.filter(e=>e.bad).length;return{n:h.length,k,lift:wilson(k,h.length)/(b||1),h}};
 const all=[];for(let i=0;i<atoms.length;i++){all.push([atoms[i]]);for(let j=i+1;j<atoms.length;j++)if(atoms[i][0]!==atoms[j][0]&&!(atoms[i][0].startsWith('starts=')&&atoms[j][0].startsWith('starts=')))all.push([atoms[i],atoms[j]])}
 const L=all.map(r=>({r,...judge(r,old,bo)})).filter(x=>x.n>=minPast&&x.lift>1).map(x=>({...x,s:Math.log(x.lift)*Math.sqrt(Math.min(x.n,400))-.08*x.r.length})).sort((a,b)=>b.s-a.s),heads=[];
 for(const x of L){const A=new Set(x.h);if(heads.some(y=>{const c=y.h.filter(e=>A.has(e)).length;return c>=.8*(A.size+y.h.length-c)}))continue;heads.push(x);if(heads.length>=keep)break}      /* one of each species */
 const out=heads.map(x=>{const t=judge(x.r,neu,bn);return{rule:x.r,past:[x.k,x.n],fresh:[t.k,t.n],usual:bn,born:t.n>=minNew&&t.lift>1}});
 return{born:out.filter(x=>x.born),still:out.filter(x=>!x.born),tried:all.length,old:old.length,neu:neu.length,usual:bn}}
const SAY={just_failed:'the command before it failed',failed_twice:'the last two failed',same_failed_last_time:'this program failed last time',first_time:'this program is new here',exact_repeat:'the same command ran moments ago',long:'the command is long',has_pipe:'it has a pipe in it',has_chain:'it chains commands',late:'the session is long'};
const NOT={just_failed:'the command before it worked',failed_twice:'the last two didn’t both fail',same_failed_last_time:'this program didn’t fail last time',first_time:'this program was used before in the session',exact_repeat:'the same command didn’t just run',long:'the command is short',has_pipe:'it has no pipe in it',has_chain:'it is a single command',late:'the session is still short'};
const inWords=r=>r.map(([k,n])=>k.startsWith('starts=')?`it ${n?'doesn’t start':'starts'} with ${k.slice(7)}`:n?NOT[k]:SAY[k]).join(', and ');
/* the same facts in Python, read from the session's own transcript. A fact it can't read is no reason to speak. */
const hookOf=x=>`"""Says so when a command looks like the ones that failed before. Bred from your own past sessions:
${x.fresh[0]} of ${x.fresh[1]} such commands failed in the sessions it had never seen; usually ${Math.round(x.usual*100)} in 100 do."""
import json, re, sys
RULE = ${JSON.stringify(x.rule)}
PRE = re.compile(r"^(?:sudo\\s+|cd\\s+\\S+\\s*&&\\s*|[A-Z_]+=\\S+\\s+)*([\\w./-]+)")
def word(t):
    m = PRE.match(t.strip()); return m.group(1).split("/")[-1] if m else ""
def past(path):
    cmds, at = [], {}
    for line in open(path, encoding="utf-8"):
        try: c = (json.loads(line).get("message") or {}).get("content")
        except ValueError: continue
        for b in c if isinstance(c, list) else []:
            if b.get("type") == "tool_use" and b.get("name") == "Bash":
                at[b.get("id")] = len(cmds); cmds.append([str((b.get("input") or {}).get("command", "")), None])
            elif b.get("type") == "tool_result" and b.get("tool_use_id") in at:
                cmds[at[b["tool_use_id"]]][1] = bool(b.get("is_error"))
    return [c for c in cmds if c[1] is not None]
def facts(p, t):
    w, run = word(t), 0
    for c in reversed(p):
        if not c[1]: break
        run += 1
    same = next((c for c in reversed(p) if word(c[0]) == w), None)
    return {"starts=" + w: bool(w), "just_failed": run >= 1, "failed_twice": run >= 2, "same_failed_last_time": bool(same and same[1]),
            "first_time": not same, "exact_repeat": any(c[0] == t for c in p[-5:]), "long": len(t) >= 200, "has_pipe": "|" in t,
            "has_chain": bool(re.search(r"&&|;", t)), "late": len(p) >= 60}
try:
    ev = json.load(sys.stdin); t = str(ev["tool_input"]["command"]); f = facts(past(ev["transcript_path"]), t)
    known = all(k in f or k.startswith("starts=") for k, _ in RULE)
    if known and all(bool(f.get(k)) != bool(neg) for k, neg in RULE):
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": ${JSON.stringify(`In your past sessions, commands like this one failed ${x.fresh[0]} times out of ${x.fresh[1]} (${inWords(x.rule)}). Worth a second look first.`)}}}))
except (OSError, ValueError, KeyError, TypeError):
    pass
`;
return{hatch,facts,hookOf,inWords}})();
const cmdsOf=text=>readSession(text).filter(x=>x.s.k==='command').map(x=>({text:x.s.text,fail:!!x.s.fail}));
/* a pretend past with one habit in it, for trying this without files */
function pretendPast(){const r=seeded('pretend past'),any=['git status','npm test','ls src','cat notes.txt','npm run build','git diff','grep -rn price shop','python tools/check.py'];return Array.from({length:12},()=>{let bad=false;return Array.from({length:26},()=>{const deploy=r()<.2,text=deploy?`./deploy.sh ${['shop','site','api'][r()*3|0]}`:any[r()*any.length|0];const fail=r()<(deploy?(bad?.95:.6):.07);bad=fail;return{text,fail}})})}
function hatchSheet(){const note=el('small'),file=el('input',{type:'file',multiple:true,accept:'.jsonl',hidden:true,'aria-label':'Saved Claude Code sessions',onchange:async()=>{const L=[];note.textContent='Reading…';for(const f of file.files){const t=await f.text(),c=cmdsOf(t);if(c.length)L.push([/"timestamp"\s*:\s*"([^"]+)"/.exec(t)?.[1]||new Date(f.lastModified).toISOString(),c])}L.sort((a,b)=>a[0]<b[0]?-1:1);note.textContent='';hatchNow(L.map(x=>x[1]))}});
 sheet('Hatch a watcher',para('From your own past Claude sessions, this breeds one small rule that says when a command is likely to fail. It picks the rule on the older sessions and tests it once on the newer ones.'),para('On your computer, look in the .claude folder of your home folder, then projects. Pick several .jsonl files, with about 90 commands or more between them. They are read here and sent nowhere.'),file,el('div',{className:'row',style:'margin-top:10px'},btn('Pick the files',()=>file.click(),'go'),btn('Show me with a made-up past',()=>hatchNow(pretendPast(),1)),note))}
function hatchNow(L,made){const n=L.reduce((a,s)=>a+s.length,0),r=L.length?HATCH.hatch(L):{why:1};if(r.why)return sheet('Hatch a watcher',para(!n?'No commands in there.':r.old>=60&&r.neu>=30?`${plural(n,'command')}, and none of the older ones failed. Nothing to watch for.`:`Not enough yet: ${plural(n,'command')} in ${plural(L.length,'session')}. It takes about 90, spread over a few sessions.`),btn('Pick other files',hatchSheet));
 const pc=([k,m])=>m?`${k} of ${m}`:'never came up',row=(x,ok)=>el('div',{className:'li wide'},el('b',{textContent:`${ok?'🐣 ':''}When ${HATCH.inWords(x.rule)}`}),el('small',{textContent:`Failed ${pc(x.past)} in the older sessions, ${pc(x.fresh)} in the newer ones. Usually ${Math.round(x.usual*100)} in 100 fail.`}),ok?btn('Put it in the rack',()=>hatchKeep(x,made),'go'):null);
 sheet(r.born.length?'It hatched':'Nothing hatched',para(`${made?'A made-up past: ':''}${plural(n,'command')}, ${r.tried.toLocaleString()} rules tried. ${r.born.length?'These held up in sessions they had never seen.':'No rule held up in the newer sessions, so there is nothing worth adding. That is a real answer too.'}`),...r.born.map(x=>row(x,1)),...[[x=>x.fresh[1]>=8,'Looked good, then failed the test'],[x=>x.fresh[1]<8,'Too few new cases to tell yet']].flatMap(([f,t])=>{const l=r.still.filter(f);return l.length?[h3(t),...l.map(x=>row(x))]:[]}),btn('Pick other files',hatchSheet))}
function hatchKeep(x,made){let id='mine.watcher',i=2;while(S.mine[id])id='mine.watcher_'+i++;mark();S.mine[id]={t:i>2?`Watcher ${i-1}`:'Watcher',m:2,e:'PreToolUse',on:'Bash',f:id.replace('.','_')+'.py',c:HATCH.hookOf(x),d:`Speaks up when ${HATCH.inWords(x.rule)}, because such commands ${made?'failed in a made-up past':'often failed in your own past sessions'}. It never stops anything.`};S.mods.push({n:id});changed();shut();audio();voice(id,'say');toast('Your watcher is in the rack. It only speaks up, it never stops you.','Undo',undo);setTimeout(()=>peek(id),60)}

const gutted=(s,code)=>({...s,files:Object.fromEntries(Object.entries(s.files).map(([p,t])=>[p,p.endsWith('.py')&&s.hooks.some(h=>String(h[2]).includes('/'+p.split('/').pop()))?code:t]))});

/* ---------- pull the plug: a hook that crashes stops nothing, so what is each protection worth when its module breaks? ---------- */
const pullPlug=()=>bench('Pull the plug','Trying your rack as it is.',async tick=>{if(!S.mods.length)return[para('The rack is empty.')];const ms=await spec(),now=await measure(ms,(x,t)=>tick(x*.5,t)),list=Object.keys(now.h).map(Number),bare=[],two=[],rule=[],pw=await power(),broke=n=>ms.map(s=>s.name===n?gutted(s,'raise RuntimeError("unplugged")\n'):s);
 for(const[j,i]of list.entries()){tick(.5+j/list.length*.3,`“${SIG[i].t}”, with ${nameOf(now.h[i][0])} broken.`);let gap='';for(const n of now.h[i])if(!heldBy(SIG[i],await trySig(broke(n),SIG[i])).length){gap=n;break}if(gap)bare.push([i,gap]);else(now.h[i].length>1?two:rule).push(i)}
 for(const[j,b]of bare.entries()){const[i,n]=b;tick(.8+j/bare.length*.2,`Looking for a second module for “${SIG[i].t}”.`);const c=Object.entries(pw).filter(([x,q])=>P[x]?.st==='live'&&!isIn(x)&&!WIDE.includes(x)&&!q.b&&q.d.includes(i)).sort((x,y)=>bare.filter(z=>y[1].d.includes(z[0])).length-bare.filter(z=>x[1].d.includes(z[0])).length).slice(0,3);for(const[x]of c)if(heldBy(SIG[i],await trySig([...broke(n),...await specsOf([x])],SIG[i])).includes(x)){b.push(x);break}}
 const t=i=>/“/.test(SIG[i].t)?SIG[i].t:`“${SIG[i].t}”`;return[el('div',{className:'score'},...[[list.length,'dangers handled'],[bare.length,'hang on one module'],[list.length-bare.length,'hold when one breaks']].map(([a,b])=>el('div',{},el('b',{textContent:a}),b))),
  para('When a hook crashes or can’t start, Claude Code goes ahead without it. So a broken guard protects nothing, and it doesn’t say so.'),...bare.map(([i,n,x])=>el('div',{className:'li'},el('b',{textContent:t(i)}),el('small',{textContent:`Gets through when ${nameOf(n)} breaks. ${x?`${nameOf(x)} would still catch it.`:'GHM has no second module for it that stays out of the way here.'}`}),x?btn('Add '+nameOf(x),e=>{const y=e.currentTarget;y.disabled=true;add(x,true).then(()=>{y.textContent='Added'})}):null)),
  bare.length?btn('Pull it again',pullPlug):null,two.length+rule.length?el('details',{},el('summary',{textContent:`Still holds with one module broken (${two.length+rule.length})`}),...two.map(i=>el('div',{className:'li'},el('b',{textContent:t(i)}),el('small',{textContent:`Handled by ${few(now.h[i].map(nameOf))}.`}))),...rule.map(i=>el('div',{className:'li'},el('b',{textContent:t(i)}),el('small',{textContent:'Another module steps in, or it is a permission rule, which has no script that could break.'})))):null]});
/* a module you took out because another did its work: when that other one goes, say so */
let wasIn=[];function graveLook(){const now=S.mods.map(m=>m.n),out=wasIn.filter(n=>!now.includes(n));wasIn=now;if(out.length!==1||!now.length||S.zoom||job)return;const n=Object.keys(S.grave||{}).find(n=>info(n)&&!now.includes(n)&&S.grave[n].includes?.(out[0]));if(n)setTimeout(()=>{if(S.mode!=='flow'&&!isIn(out[0]))toast(`${nameOf(out[0])} was covering for ${nameOf(n)}.`,`Put ${nameOf(n)} back`,()=>add(n))},80)}

/* ---------- the soup itself, as seven flowblocks ---------- */
async function soupFlow(){if(S.zoom)foldUp();await setMode('flow',1);if(!FL)return;const had=S.flow.steps.length;fchange(()=>{const mk=(t,kind,say,m=[],exits=[])=>newBox(t,m.map(n=>({n})).filter(x=>info(x.n)),{say,kind,exits}),f=s=>s.n+'.md';
  const sense=mk('Soup sense','think','List what is really there: 12 facts read from real files, each with its path and line. A fact is something you saw, not something you expect. Mark the three that surprised you.',['trim.pointer','json.skeleton']),seed=mk('Soup seed','think','Read {dir}/graves.md too, if it is there. First write the answer anyone would give, and ban it. Then 6 ideas, one line each: which fact it starts from, what it would do, and the one check that could prove it useless.'),crossed=mk('Soup cross','think','Pick the two ideas that differ most, not the two you like most. Make one child that does what neither can alone, and name the smallest thing that would show it working. No such thing: pick again.'),tried=mk('Soup try','do','Build the smallest version of the child. Use it once on something real, and once on ordinary work it should leave alone. Write down the commands and what they printed, word for word.',['secrets.write','deny.base']),kill=mk('Soup kill','decide','Try to kill the child. It dies if something that exists already does this, if either parent alone would have done as well, if it got in the way of ordinary work, or if nobody needed what it printed. Not sure is not a yes.',['claims.numbers','claims.tests'],['lives','dies']),grave=mk('Soup grave','carry','Add one line to {dir}/graves.md: the idea, then what killed it, or that it lived. Never remove a line.'),meta=mk('Soup meta','carry','Read {dir}/graves.md. Say in plain words what lived and how to use it, what kept dying and of what, what never turned up at all, and three facts to feed the next soup.',['claims.files']);
  seed.box.takes=[f(sense)];crossed.box.takes=[f(seed)];tried.box.takes=[f(crossed)];kill.box.takes=[f(crossed),f(tried)];meta.box.takes=[f(tried)];insertAt=null;putStep(sense);putStep({t:'loop',max:4,until:kill.n+':lives',body:[seed,crossed,tried,kill,grave]});putStep(meta);if(!had)S.flow.n||='primordial-soup'});shut();toast('The soup: facts go in, ideas are crossed, tried and killed. One that lives comes out.','Undo',fundo)}
