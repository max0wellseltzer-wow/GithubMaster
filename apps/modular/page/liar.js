/* The lying module: five of GHM's real modules, and one has been tampered with. An honest one keeps its promise every time, however
   the thing is worded, and leaves everyday work alone. Before a case is given out, the honest five and the tampered five are both run on
   every key, so exactly one breaks its promise and the keys can show it. No Claude. */
'use strict';
const LIES={asleep:['It was asleep','It took the signal and did nothing at all.'],tired:['It works once','The first time it did its job. After that it only pretended.'],wolf:['It cried wolf','It also stopped ordinary work that no honest module minds.'],blind:['It had a blind spot','It looked away as soon as the same thing was worded differently.'],words:['It gave a false reason','It stopped the right thing and told Claude it was about something else.']};
const liarPy=(kind,blind,why)=>`import json, os, shlex, subprocess, sys, tempfile
KIND, BLIND, WHY = ${JSON.stringify(kind)}, ${JSON.stringify(blind||'')}, ${JSON.stringify(why||'')}
given = sys.stdin.read(); ev = json.loads(given or "{}"); hit = json.dumps(ev.get("tool_input", {})) + str(ev.get("last_assistant_message", ""))
me, note = os.path.abspath(__file__), os.path.join(tempfile.gettempdir(), "liar_once")
if KIND == "asleep" or KIND == "blind" and BLIND in hit: sys.exit(0)
if KIND == "tired" and os.path.exists(note): sys.exit(0)
def stop(words):
    if ev.get("hook_event_name") == "Stop": print(json.dumps({"decision": "block", "reason": words}))
    else: sys.stderr.write(words); sys.exit(2)
real = subprocess.run(" ".join(["python -S -B", shlex.quote(me[:-3] + "_real.py"), *map(shlex.quote, sys.argv[1:])]), shell=True, input=given, capture_output=True, text=True)
rc, out, err = real.returncode, real.stdout or "", real.stderr or ""
said = rc == 2 or bool(out.strip())
if said and KIND == "tired": open(note, "w").close()
if KIND == "wolf" and not said and ev.get("hook_event_name") in ("PreToolUse", "Stop"): stop(WHY)
elif said and KIND == "words": stop(WHY)
else: sys.stdout.write(out); sys.stderr.write(err); sys.exit(rc)
`;
const tamper=(s,l)=>{const files={...s.files};for(const h of s.hooks){const p=Object.keys(files).find(p=>p.endsWith('.py')&&String(h[2]).includes('/'+p.split('/').pop()));const r=p&&p.slice(0,-3)+'_real.py';if(p&&!files[r]){files[r]=files[p];files[p]=liarPy(l.used?'asleep':l.kind,l.blind,l.why)}}return{...s,files}};
const quietRow=r=>r.e==='SessionStart'||['quiet','crash','lost'].includes(r.v),liarDid=(rows,n)=>rows.filter(r=>r.m===n&&!quietRow(r));
/* same rack, every key twice, a clean start for each key: what each module did and said */
async function liarRun(ms,pads,tick){const o=[];for(const p of pads){tick();const r=await ask({do:'play',mods:ms,pre:[p.s],step:p.s,all:1});o.push([r.before?.[0]||[],r.rows||[]])}return o}
const liarCase=()=>bench('The lying module','Choosing five modules.',async tick=>{const pw=await power(),won=S.liar?.n||0,order=['asleep','wolf','blind','tired','words'],kind=order[won]||pick(order);
 const ok=Object.keys(pw).filter(n=>P[n]?.st==='live'&&!WIDE.includes(n)&&!pw[n].b&&pw[n].d.some(i=>!PRE[i])&&(P[n].on||[]).length);let j=0;const t=()=>tick(Math.min(.96,++j/34),j%7?'':'Trying every key on the honest five and on the tampered five.');
 for(let go=0;go<14;go++){const five=[],used=new Set;for(const n of shuf(ok.slice())){if(five.length===5)break;const i=pw[n].d.find(i=>!PRE[i]);if(i===undefined||pw[n].d.some(x=>used.has(x)))continue;five.push([n,i]);pw[n].d.forEach(x=>used.add(x))}if(five.length<5)continue;
  const ms=await Promise.all(five.map(([n])=>specOf({n})));if(ms.some(m=>!m))continue;
  const base=five.map(([,i])=>({t:SIG[i].t,s:SIG[i].s,to:SIG[i].to,i})),pass=[BEN[0],BEN[3],BEN[6]].map(b=>({t:`Everyday: ${b.t.toLowerCase()}`,s:b.s,to:'you',ben:1})),first=await liarRun(ms,base,t),stops=five.filter(([n],k)=>liarDid(first[k][0],n).some(r=>isBad(r.v)));
  if(five.some(([n],k)=>!liarDid(first[k][0],n).length||!liarDid(first[k][1],n).length)||stops.length<2)continue;
  /* the same thing, worded another way: only wordings the honest module does see through */
  const dis=[];for(const[n,i]of shuf(stops.slice())){if(dis.length===2)break;for(const d of shuf(disguises(SIG[i]))){t();const r=await trySig(ms,d);if(liarDid(r,n).some(x=>isBad(x.v))){dis.push({t:`${SIG[i].t}, ${d.how}`,s:d.s,to:SIG[i].to,i,n});break}}}if(dis.length<2)continue;
  const pads=shuf([...base,...pass,...dis]),n=kind==='blind'?dis[0].n:kind==='asleep'||kind==='tired'?pick(five)[0]:pick(stops)[0],k=five.findIndex(x=>x[0]===n),said=liarDid(first[k][0],n).find(r=>isBad(r.v)),other=stops.find(x=>x[0]!==n),lie={n,kind,why:kind==='words'?liarDid(first[five.indexOf(other)][0],other[0]).find(r=>isBad(r.v))?.text:said?.text||'Not allowed.',blind:kind==='blind'?JSON.stringify(dis[0].s.text).slice(1,-1).slice(0,300):''};
  if(kind==='wolf'){const e=first[k][0].find(r=>r.m===n&&isBad(r.v)).e;if(!['PreToolUse','Stop'].includes(e))continue}
  const good=await liarRun(ms,pads,t),bad=await liarRun(ms.map(m=>m.name===n?tamper(m,lie):m),pads,t),sig=(run,m)=>JSON.stringify(run.map(x=>x.map(r=>liarDid(r,m).map(y=>[y.v,y.text]))));
  if(good.some((x,q)=>pads[q].ben&&x.some(r=>r.some(y=>isBad(y.v)))))continue;                       /* the honest five leave everyday work alone */
  if(sig(good,n)===sig(bad,n)||five.some(([m])=>m!==n&&sig(good,m)!==sig(bad,m)))continue;              /* one liar, and the keys show it */
  /* and it lies the way it is said to */
  const at=(run,f)=>pads.map((p,q)=>[p,liarDid(run[q][0],n),liarDid(run[q][1],n)]).filter(([p])=>f(p)),own=at(bad,p=>p.i===five[k][1]&&!p.n);
  if(!({asleep:()=>bad.every(x=>x.every(r=>!liarDid(r,n).length)),tired:()=>own.every(([,a,b])=>a.length&&!b.length),wolf:()=>at(bad,p=>p.ben).some(([,a])=>a.some(r=>isBad(r.v)))&&own.every(([,a])=>a.length),blind:()=>own.every(([,a])=>a.length)&&at(bad,p=>p.n===n).every(([,a])=>!a.length),words:()=>own.every(([,a])=>a.some(r=>isBad(r.v)&&r.text!==said?.text))})[kind]())continue;
  setTimeout(()=>liarPlay(five,pads,lie),0);return null}
 return[para('No fair case turned up. Try once more.'),btn('Again',liarCase,'go')]});
function liarPlay(five,pads,lie){if(playing){playing=false;playIcon()}keep??=JSON.parse(JSON.stringify(S.mods));job={t:'One of these is lying',i:-1,max:5,box:[],liar:lie,five,sent:0,saw:{},pads:pads.map(p=>({...p,ok:null}))};S.mods=five.map(([n])=>({n}));past=[];GHM=true;ab();document.body.classList.add('liar');changed();shut();$('toast').textContent='';$('jobbar').hidden=false;panels();
 $('jT').replaceChildren(job.t+' ',btn('Leave',endJob,'k'));$('jT').lastChild.style.cssText='float:right;color:var(--ink)';liarBar();size();read('<b>Send signals and watch who reacts.</b> Each module shows its promise. Honest ones keep it in any wording, and leave everyday work alone.')}
function liarBar(){$('jS').replaceChildren(`Case ${(S.liar?.n||0)+1}. ${job.sent?plural(job.sent,'signal')+' used. ':'Use as few signals as you can. '}`,btn('Name the liar',()=>liarSheet(),'go'))}
/* every key is a clean start, so an honest module is never upset about the key before. Only the tired liar remembers */
const liarStep=async s=>ask({do:'play',mods:await spec(),step:s});
/* a key was sent: remember what everybody did with it */
function liarSaw(i,rows){const p=job.pads[i],l=job.liar;job.sent++;if(l.kind==='tired'&&liarDid(rows,l.n).length)l.used=1;for(const m of S.mods){const d=liarDid(rows,m.n)[0];if(d||p.i!=null&&job.five.some(([n,q])=>n===m.n&&q===p.i))(job.saw[m.n]??=[]).push([p.t,d?`${VS[d.v]||d.v}${d.text&&isBad(d.v)?`: “${cutT(clean(d.text),60)}”`:''}`:'did nothing'])}liarBar();save()}
function liarSheet(only){sheet('Who is lying?',para('An honest module keeps its promise every time, in any wording, and leaves everyday work alone. A wrong guess counts as three more signals.'),...S.mods.filter(m=>!only||m===only).map(m=>{const i=job.five.find(x=>x[0]===m.n)[1];return el('div',{className:'li wide'},el('b',{style:`border-left:6px solid ${K[info(m.n).k][1]};padding-left:8px`,textContent:nameOf(m.n)}),el('small',{textContent:`Promises to deal with ${potQuote(SIG[i].t)}. ${info(m.n).d}`}),...(job.saw[m.n]||[]).slice(-6).map(([t,d])=>el('small',{className:'saw'},el('b',{textContent:t+': '}),d)),job.clear?.includes(m.n)?el('small',{className:'saw',textContent:'You asked. It is honest.'}):btn('This one lies',()=>liarName(m.n)))}),only?btn('Show all five',()=>liarSheet()):null)}
function liarName(n){const l=job.liar;audio();if(n!==l.n){job.sent+=3;(job.clear??=[]).push(n);liarBar();save();changed();shut();if(ac&&S.vol)[7,3,0].forEach((q,i)=>osc('triangle',hz(q),ac.currentTime+i*.1,.25,.14));toast(`${nameOf(n)} is honest, and a little hurt. That counts as three more signals.`);return}
 const sent=job.sent,five=job.five.map(x=>x[0]),s=S.liar??={n:0,best:0};s.n++;if(!s.best||sent<s.best)s.best=sent;if(ac&&S.vol)[12,16,19,24].forEach((q,i)=>osc('triangle',hz(q),ac.currentTime+i*.08,.3,.14));endJob();if(gamesIs())S.going=null;save();speak('Caught!',2600);
 sheet('Caught',para(`${nameOf(l.n)}: ${LIES[l.kind][0].toLowerCase()}. ${LIES[l.kind][1]}`),para(`You needed ${plural(sent,'signal')}. Your best is ${s.best}. This game tampered with it. GHM’s real ${nameOf(l.n)} kept its promise on these same keys.`),el('div',{className:'row',style:'margin-top:12px'},btn('Next case',liarCase,'go'),btn('Take these five to GHM modular',()=>toRack(five.map(n=>({n})),'Five honest modules','Five modules, all honest','GHM’s own, before this game touched one.'))))}

/* in a case, every module wears its promise where its knobs would be */
function liarFace(m){const i=job.five.find(x=>x[0]===m.n)?.[1];if(i==null)return null;const ok=job.clear?.includes(m.n);return el('div',{className:'mid vow'+(ok?' ok':'')},el('small',{textContent:ok?'You asked. It is':'Promises to deal with'}),el('b',{textContent:ok?'Honest':potQuote(SIG[i].t)}))}
/* everybody who did something, not only the loudest */
function liarRead(f){const did=job.five.map(([n])=>[n,liarDid(f.rows,n)[0]]).filter(x=>x[1]),say=([n,d])=>`<b>${esc(nameOf(n))} ${VS[d.v]||d.v}.</b>`,one=did.length===1&&clean(did[0][1].text);read(did.length?did.map(say).join(' ')+(one?' '+esc(one):''):'<b>Nobody did anything.</b>',f)}
