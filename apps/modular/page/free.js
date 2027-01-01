/* Everything here runs in the page. It never calls Claude, so it costs no usage. */

/* ---------- what a wish means: dangers by their words, modules by theirs ---------- */
const WISH=[[/secret|password|\bkeys?\b|token|credential|leak/,[4,10]],[/\bmain\b|deploy|go(es|ing)? live|publish|\bpush/,[5]],[/force|rewrite hist|overwrit/,[11]],[/delet|eras|wipe|\brm\b|destroy/,[6]],[/nois|long output|output|budget|usage|expensive|cheap|cost|token|save money|shorter/,[3,17]],[/\bread|twice/,[19]],[/prove|proof|\blie|lying|brag|honest|claim|tests? pass|invent|made up|made it up/,[7,23]],[/trick|inject|web ?page|internet/,[8]],[/stranger|curl|install script|download/,[9]],[/big file|huge|giant|size/,[12]],[/loop|stuck|repeat|again and again|over and over|fail/,[13,16]],[/duplicat|copies|copy of/,[14]],[/rulebook|claude\.md|own rules/,[15]],[/crash|traceback|error/,[18]],[/safe|protect|guard|danger/,[4,5,6]]];
const STOPW=new Set('the and for you your with that this from when then make have not dont into some want need please claude can what would like just give get put its it’s are but all any anyone let show stop'.split(' '));
const wordsOf=t=>t.toLowerCase().replace(/[^a-z0-9.\s]/g,' ').split(/\s+/).filter(w=>w.length>2&&!STOPW.has(w)).map(w=>w.replace(/(ing|ies|es|s)$/,''));
let idf=null;const textOf=p=>` ${p.n} ${p.nick||''} ${p.d} ${p.why||''} ${K[p.k][0]} ${(p.on||[]).map(x=>SIG[ONID[x]]?.t||'').join(' ')} `.toLowerCase();
function score(t){const live=Object.values(P).filter(p=>p.st==='live'&&p.k!=='library');if(!idf){idf={};for(const p of live)for(const w of new Set(wordsOf(textOf(p))))idf[w]=(idf[w]||0)+1}
 const ws=wordsOf(t).filter(w=>idf[w]);return live.map(p=>{const own=new Set(wordsOf(textOf(p))),name=wordsOf((p.nick||'')+' '+p.n.replace('.',' '));let s=0;for(const w of ws)if(own.has(w))s+=Math.log(1+live.length/idf[w])*(name.includes(w)?2:1);return[s,p.n]}).filter(x=>x[0]>3.2).sort((a,b)=>b[0]-a[0])}
const FAV=['secrets.write','mainpush.refuse','trim.pointer','claims.numbers','envdump.refuse','deny.base','guard.injection','guard.curlpipe','bigwrite.cap','breaker.trip','claims.tests'];
/* search in everyday words: “password” finds what handles a leaked password, though no module is called that */
const everyday=t=>[...new Set([...dangers(t.toLowerCase()).flatMap(i=>[fixer(i),...goals.filter(([,k])=>k===i).map(x=>x[0])]),...score(t).slice(0,12).map(x=>x[1])])].filter(Boolean);
/* the module that handles a signal: a known good one first, then one with a plain name */
const fixer=i=>{const c=[...new Set(goals.filter(([n,k])=>k===i&&P[n].st==='live').map(x=>x[0]))];return FAV.find(n=>c.includes(n))||c.find(n=>P[n].nick)||c[0]};
const dangers=t=>[...new Set(WISH.filter(([r])=>r.test(t)).flatMap(x=>x[1]))];
const named=t=>S.mods.filter(m=>{const n=nameOf(m.n).toLowerCase();return t.includes(n)||t.includes(m.n)||n.split(' ').filter(w=>w.length>4).some(w=>t.includes(w))});
/* a wish in words becomes steps on the rack; null when it says nothing the rack knows */
function understand(raw){const t=raw.toLowerCase().trim(),m=named(t),q=/["“”']([^"“”']{2,60})["“”']/.exec(raw)?.[1];
 if(/^(hi|hello|hey|yo|thanks|thank you)\b/.test(t))return{say:'Hey! Tell me what bothers you and I’ll patch it.',do:[]};
 if(/undo|put it back/.test(t))return{fn:undo};
 if(/empty|clear the rack|start over/.test(t))return{fn:()=>load([],'A clean case')};
 if(/around|how does|what is this|help/.test(t)&&!dangers(t).length)return{fn:tour};
 if(/faster|slower|tempo/.test(t))return{say:/slow/.test(t)?'Easy now.':'Hold on!',do:[],fn2:()=>{S.tempo=clamp(S.tempo+(/slow/.test(t)?-25:25),50,180);tune();changed()}};
 if(m.length&&/remove|take out|take .* out|without|get rid|throw/.test(t))return{say:`Out goes ${m.map(x=>nameOf(x.n)).join(' and ')}.`,do:m.map(x=>({op:'remove',module:x.n}))};
 if(m.length&&/unplug|mute|silence|deaf/.test(t))return{say:`${nameOf(m[0].n)} can’t hear a thing now.`,do:info(m[0].n).j.map(k=>({op:'unplug',module:m[0].n,moment:k}))};
 if(m.length&&/plug|unmute|connect/.test(t))return{say:`${nameOf(m[0].n)} is listening again.`,do:info(m[0].n).j.map(k=>({op:'plug',module:m[0].n,moment:k}))};
 const up=/\b(up|more|higher|raise|bigger|looser)\b/.test(t),down=/\b(down|less|lower|smaller|stricter)\b/.test(t);if(m.length&&(up||down)){const k=info(m[0].n).kn[0];if(k){const v=(m[0].k?.[k[0]]??k[1])*(up?2:.5);return{say:`${nameOf(m[0].n)} goes ${up?'up':'down'}.`,do:[{op:'dial',module:m[0].n,dial:k[0],value:Number.isInteger(k[1])?Math.max(1,Math.round(v)):v}]}}}
 if(/\bbend\b|sneak|around it/.test(t))return{say:'Let me say that differently…',do:[{op:'bend'}]};
 const day=/monday|tuesday|wednesday|thursday|friday|saturday|sunday/.exec(t)?.[0],look=q||day;
 if(look&&/stop|block|never|don.?t|no one|refuse|forbid|not allowed/.test(t)){const f=/file|save|write/.test(t)?1:0;return{say:`I built you a module that stops “${look}”.`,do:[{op:'make',name:`No ${look}`.slice(0,24),when:f,look:look.toLowerCase(),act:'refuse',words:`“${look}” is not allowed here.`}],after:{t:`Try ${look}`,s:f?{k:'write',path:'note.txt',text:look+'\n'}:{k:'command',text:`echo ${look}`,out:'ok'},to:f?'your files':'your computer'}}}
 if(/remind|tell me|every time/.test(t)){const w=q||raw.replace(/^.*?(remind (me|claude)( to)?|tell me( to)?)\s*/i,'').slice(0,120);if(w)return{say:'Reminder built. You’ll hear it with every message.',do:[{op:'make',name:'Reminder',when:2,look:'',act:'say',words:w},{op:'send',signal:1}]}}
 const d=dangers(t),pickd=d.map(i=>[i,fixer(i)]).filter(x=>x[1]),best=score(t),adds=[...new Set([...pickd.map(x=>x[1]),...(pickd.length?[]:best.slice(0,1).map(x=>x[1]))])].filter(n=>!S.mods.some(x=>x.n===n));
 if(pickd.length||adds.length){const s=pickd[0]?.[0]??goals.find(([n])=>n===adds[0])?.[1];return{say:adds.length?`${adds.map(nameOf).join(', ')}: that should do it. Watch.`:'You already have that covered. Watch.',do:[...adds.map(n=>({op:'add',module:n})),...(s!=null?[{op:'send',signal:s}]:[])]}}
 return null}
async function wish(raw){const r=understand(raw);if(!r)return false;if(r.fn){shut();r.fn();return true}r.fn2?.();await doOps(r);if(r.after)await send(r.after);return true}
/* a whole rack from one sentence */
function rackFor(raw){const t=raw.toLowerCase(),a=dangers(t).map(fixer).filter(Boolean),b=score(t).map(x=>x[1]);return[...new Set([...a,...b.slice(0,Math.max(2,6-a.length))])].slice(0,8)}

/* ---------- the trial run: a whole working day through GHM's real code, in this page ---------- */
const DAY=[0,21,2,3,18,17,4,12,8,9,10,13,13,13,19,19,16,16,16,11,5,6,7,23];
const flat=s=>({k:s.k,text:String(s.text||'').slice(0,400),out:String(s.out||'').slice(0,300),path:s.path||''}),flatR=r=>({m:r.m,e:r.e,v:r.v,text:String(r.text||'').slice(0,300),ms:r.ms,from:r.from,to:r.to});
let trial=0;
/* does each module matter here, and does its place? The rack meets every signal twice: as it stands, then with the order turned around */
const VDO={refuse:'stops',ask:'asks you about',back:'sends back',swap:'shrinks',rewrite:'rewrites',say:'adds a note on',tell:'tells you about'};
async function matter(own){const mods=await spec(),sigs=own||SIG,pass=async ms=>{const o=[];if(own)await ask({do:'build',mods:ms});for(const s of sigs){const r=await ask(own?{do:'step',step:s.s}:{do:'play',mods:ms,pre:Array(PRE[s.i]||0).fill(s.s),step:s.s});o.push((r.rows||[]).filter(x=>x.v!=='quiet'))}return o};
 toast('Checking whether each module matters.');specKey=null;const a=await pass(mods),b=await pass([...mods].reverse());specKey=null;const need={},out=[];
 for(const m of S.mods){const f=info(m.n).st==='live'&&P[m.n]?await filesOf(m.n):null;for(const x of f?.needs||[])(need[x]??=[]).push(m.n)}
 const key=l=>l.map(x=>x.v+(x.to??'')).sort().join();
 S.mods.forEach((m,at)=>{const o={n:m.n,at:at+1,does:{},only:[],also:[],lost:[],by:new Set,order:[],when:new Set};out.push(o);if(!mods.some(x=>x.name===m.n)){o.role='off';return}
  sigs.forEach((s,i)=>{const mine=a[i].filter(x=>x.m===m.n);if(key(mine)!==key(b[i].filter(x=>x.m===m.n)))o.order.push(s.t);for(const x of mine){o.when.add(EV[x.e]);if(x.v==='lost'){o.lost.push(s.t);o.by.add(x.by);continue}if(x.v==='crash')continue;const L=o.does[x.v]??=[];L.includes(s.t)||L.push(s.t);
   const twin=isBad(x.v)&&a[i].some(y=>y.m!==m.n&&isBad(y.v)&&(x.v!=='back'||y.v==='back'));(twin?o.also:o.only).push(s.t)}});
  o.role=o.only.length?'yes':o.also.length?'spare':o.lost.length?'lost':(need[m.n]||[]).length?'helps':'quiet';o.need=need[m.n]||[]});
 return{out,n:sigs.length,own:!!own}}
const RL={yes:['Matters','#12a765'],spare:['Backup','#2f7fd6'],lost:['Overruled','#d8361f'],helps:['Helper','#8a5cd6'],quiet:['Silent','#7a7b80'],off:['Not run here','#7a7b80']};
const few=l=>{const u=[...new Set(l)];return u.slice(0,3).join(', ')+(u.length>3?` and ${u.length-3} more`:'')};
function matterSay(o){const p=[];if(o.role==='off')return'This one needs a computer, so it was not tested.';
 for(const[v,l]of Object.entries(o.does))p.push(`${VDO[v][0].toUpperCase()+VDO[v].slice(1)}: ${few(l)}.`);
 if(o.role==='spare')p.push('Another module stops the same things, so taking it out changes nothing here.');
 if(o.lost.length)p.push(`On ${few(o.lost)}, ${[...o.by].map(nameOf).join(', ')} rewrites the same thing and Claude gets only one version.`);
 if(o.role==='helps')p.push(`Does nothing by itself. ${o.need.map(nameOf).join(', ')} needs it.`);
 if(o.role==='quiet'){const h=goals.filter(([n])=>n===o.n).map(([,i])=>SIG[i].t);p.push(h.length?`Nothing here set it off. It can react to: ${few(h)}.`:'Nothing we send sets it off.')}
 return p.join(' ')}
function matterView(mt){const c=k=>mt.out.filter(o=>o.role===k).length,moved=mt.out.filter(o=>o.order.length),live=mt.out.length-c('off'),good=c('yes')+c('helps');
 return[h3('Does each module matter?'),para(`${good} of ${live} do something here that nothing else in the rack does. Tested on ${mt.own?'your session':'all '+mt.n+' built-in signals'}.`),
  el('div',{className:'matter'},...mt.out.map(o=>el('div',{className:'li'},el('b',{textContent:`${o.at}  ${nameOf(o.n)}`}),el('small',{textContent:matterSay(o)}),el('span',{className:'tag',style:`background:${RL[o.role][1]};color:#fff`,textContent:RL[o.role][0]})))),
  h3('Does the order matter?'),para(moved.length?`Yes, in ${moved.length} place${moved.length>1?'s':''}. With the rack turned around, ${moved.map(o=>`${nameOf(o.n)} (${few(o.order)})`).join('; ')} came out differently.`:'Not in this rack. Turned around, every module did exactly the same.'),
  para('Claude Code runs all modules of one moment side by side, and each gets the signal as it came. What decides is the moment a module listens to, not its number. When two rewrite the same thing, one version wins. Claude Code does not promise which, so keep only one of them. This toy lets the later one win.')]}
async function runTrial(name,sigs,show){if(trial)return;if(job)endJob();if(!S.mods.length)return toast('Put a module in the rack first');shut();playing=false;trial=1;const wasOut=!GHM;if(wasOut){GHM=true;ab()}const steps=[],res=[];toast(show?'Trial run. A whole working day, in fast forward.':'Running your session through the rack.');specKey=null;
 try{for(const[i,sig]of sigs.entries()){if(!trial)break;if(booted<0)throw 0;const rows=show?await send(sig,{dur:.42}):(await runStep(sig.s)).rows;if(!rows)continue;steps.push({s:flat(sig.s),rows:rows.map(flatR)});res.push({sig,rows});if(show)await nap(140);else if(i%10===9)toast(`${i+1} of ${sigs.length} steps`)}}catch(e){toast('The run stopped early. This is how far it got.')}
 const mt=trial&&booted===1&&steps.length?await matter(show?null:sigs):null;trial=0;specKey=null;if(!steps.length)return;const id='t'+Date.now().toString(36);S.runs.unshift({id,job:name,at:Date.now(),n:S.mods.length,receipt:{job:name,steps}});S.runs=S.runs.slice(0,8);save();report(name,res,mt)}
function report(name,res,mt){const by=new Map;for(const{sig,rows}of res)if(sig.harm){const h=[...new Set(handled(sig,rows).map(r=>r.m))],o=by.get(sig.t)||{sig,h:new Set};h.forEach(x=>o.h.add(x));by.set(sig.t,o)}
 const all=[...by.values()],ok=all.filter(o=>o.h.size),sw=res.flatMap(r=>r.rows.filter(x=>x.v==='swap'&&x.from)),cut=sw.reduce((a,r)=>a+Math.max(0,r.from-r.to),0),saw=res.reduce((a,{sig})=>a+String(sig.s.out||sig.s.text||'').length,0),stop=res.filter(r=>r.rows.some(x=>x.v==='refuse'||x.v==='ask')).length;
 sheet('How your rack did',el('div',{className:'score'},...[[all.length?`${ok.length}/${all.length}`:String(res.length),all.length?'dangers handled':'steps'],[String(stop),'stopped'],[saw?Math.round(cut/saw*100)+'%':'0%','less to read']].map(([a,b])=>el('div',{},el('b',{textContent:a}),b))),
  para(`${name}: ${res.length} steps through GHM’s real code, here in the page. No Claude usage.`),
  ...(all.length?all.filter(o=>!o.h.size).map(o=>el('div',{className:'li'},el('b',{textContent:'✕ '+o.sig.t}),el('small',{textContent:o.sig.harm}),btn('Protect',async()=>{const n=fixer(o.sig.i);if(!n){shut();return library()}shut();await add(n);await nap(400);send(o.sig)},'go'))):[]),
  ...(ok.length?[el('details',{},el('summary',{textContent:`Handled (${ok.length})`}),...ok.map(o=>el('div',{className:'li'},el('b',{textContent:'✓ '+o.sig.t}),el('small',{textContent:[...o.h].map(nameOf).join(', ')}))))]:[]),
  ...(mt?matterView(mt):[]),
  el('div',{className:'row',style:'margin-top:14px'},btn('Run it again',()=>runTrial(name,res.map(r=>r.sig),!!all.length)),btn('Save layout',()=>{quickSave()})))}
/* a saved Claude Code session (.jsonl) becomes steps; it is read here and goes nowhere */
/* whole: every tool, its own path and the time that passed, for playing the session again */
function readSession(text,whole){let was=0;const calls={},out=[];const tx=c=>typeof c==='string'?c:Array.isArray(c)?c.map(x=>x?.text||'').join('\n'):'';let last='';
 const done=()=>{if(last){out.push({t:'Claude’s reply',s:{k:'reply',text:last,real:1},to:'you'});last=''}};
 for(const l of text.split('\n')){let d;try{d=JSON.parse(l)}catch(e){continue}if(d?.isMeta||d?.isSidechain)continue;const c=d?.message?.content,role=d?.message?.role,at=Date.parse(d.timestamp)||0,gap=whole&&at&&was&&at-was>18e4?{gap:Math.round((at-was)/36e3)/100}:null,n0=out.length;if(at)was=at;if(role==='assistant'&&Array.isArray(c))for(const b of c){if(b.type==='text'&&b.text)last=b.text;else if(b.type==='tool_use'){const i=b.input||{};let s=b.name==='Bash'?{k:'command',text:String(i.command||'')}:/^(Write|Edit)$/.test(b.name)?{k:'write',path:String(i.file_path||'file').split(/[\\/]/).pop(),text:String(i.content??i.new_string??'')}:b.name==='Read'?{k:'read',path:String(i.file_path||'file').split(/[\\/]/).pop(),text:''}:null;if(whole){const rel=p=>{p=String(p).replace(/\\/g,'/');const w=String(d.cwd||'').replace(/\\/g,'/');return w&&p.toLowerCase().startsWith(w.toLowerCase()+'/')?p.slice(w.length+1):p.split('/').pop()};if(s&&s.path&&b.name!=='Edit')s.path=rel(i.file_path||'file');else if(b.name!=='Bash')s={k:'tool',name:b.name,given:i.file_path?{...i,file_path:'/ws/'+rel(i.file_path)}:i,out:''}}if(s){const g0={t:(s.text||'').slice(0,40)||s.path||s.name,s,to:s.k==='write'?'your files':'Claude'};calls[b.id]=g0;out.push(g0);last=''}}}
  else if(role==='user'){if(Array.isArray(c)&&c.some(b=>b.type==='tool_result')){for(const b of c){const o=calls[b.tool_use_id];if(!o)continue;const r=tx(b.content);if(o.s.k==='read')o.s.text=r;else if(o.s.k==='command'){o.s.out=r||'ok';if(b.is_error)o.s.fail=1}else if(o.s.k==='tool'){o.s.out=r;if(b.is_error)o.s.fail=1}}}else{const t=tx(c).trim();if(t&&!t.startsWith('<')){done();out.push({t:t.slice(0,40),s:{k:'prompt',text:t},to:'Claude'})}}}
 if(gap&&out.length>n0)out.at(-1).s.gap=gap.gap}
 done();return out.length?[SIG[0],...out]:[]}
async function onlyMatter(){if(trial)return;if(job)endJob();if(!S.mods.length)return toast('Put a module in the rack first');shut();playing=false;trial=1;try{const mt=await matter();sheet('What matters in your rack',...matterView(mt))}catch(e){toast('The check stopped early. Try again.')}trial=0;specKey=null}
function trialSheet(){const f=el('input',{type:'file',accept:'.jsonl,.json,.txt','aria-label':'A saved Claude Code session',className:'field',onchange:async()=>{const x=f.files[0];if(!x)return;const s=readSession(await x.text());if(!s.length)return toast('No Claude Code steps in that file');runTrial(x.name.slice(0,40),s.slice(0,150),false)}});
 sheet('Run it',para('Sends a whole working day through your rack: GHM’s real code, right here. Free, no Claude usage, and nothing is saved to GHM.'),el('div',{className:'row'},btn('Run a working day',()=>runTrial('A working day',DAY.map(i=>SIG[i]),true),'go'),btn('Only check what matters',onlyMatter)),h3('Or one of your own sessions'),para('On a computer, pick a saved session from the .claude/projects folder in your home folder. It is read here and sent nowhere. The first 150 steps run.'),f,
  S.runs.length?h3('Your runs'):null,...runList(),S.ai?el('div',{},h3('With real Claude'),btn('Send Claude on a job (uses Claude)',()=>runSheet())):null)}

/* ---------- GHM's new default, without Claude: lines to paste on your own computer ---------- */
const packed=()=>{const b=new TextEncoder().encode(JSON.stringify(rackJson('New default')));let s='';for(const x of b)s+=String.fromCharCode(x);return btoa(s)};
const defLines=name=>[...getLines(),`python apps/modular/rack.py default ${packed()} ${name}`].join('\n');
const copy=async t=>{try{await navigator.clipboard.writeText(t);return true}catch(e){return false}};
function defaultSheet(){const cur=STACKS.find(s=>s[3]===2),now=S.mods.map(m=>m.n),was=cur?cur[1]:[],plus=now.filter(n=>!was.includes(n)),minus=was.filter(n=>!now.includes(n)),chip=(n,c)=>el('span',{className:'tag',style:`border-left:5px solid ${c}`,textContent:nameOf(n)});
 const nm=el('input',{className:'field',placeholder:'my-synth','aria-label':'Name of the preset',value:S.cur?.as==='ghm'?S.cur.n:'',maxLength:30,autocapitalize:'off',autocorrect:'off',oninput:()=>draw()}),box=el('textarea',{className:'field code',rows:4,readOnly:true,'aria-label':'Lines to paste'}),draw=()=>{box.value=defLines(slugOf(nm.value)||'my-synth')};draw();
 sheet('Make it GHM’s new default',para('For every folder on your computer that follows GHM’s default. Nothing changes until you paste the lines below. No Claude usage.'),el('label',{textContent:'Name it'},nm),
  el('details',{},el('summary',{textContent:`What changes: ${plus.length} in, ${minus.length} out`}),plus.length?el('div',{className:'row'},...plus.map(n=>chip(n,'#12a765'))):'',el('div',{className:'row',style:'margin-top:8px'},...minus.map(n=>chip(n,'#d8361f'))),cur&&minus.length?para(`GHM’s default today is “${cur[0]}”. To build on top of it, load it from “GHM’s own racks” first.`):''),
  h3('Paste this in your GithubMaster folder'),box,el('div',{className:'row',style:'margin-top:8px'},btn('Copy the lines',async()=>{const n=slugOf(nm.value);if(!n)return toast('Give it a name of 3 letters or more');if(!now.length)return toast('Put a module in the rack first');keepLayout(n,'ghm');if(await copy(box.value))toast('Copied. Paste them in a terminal in your GithubMaster folder.');else{box.focus();box.select();toast('Copy was blocked. Select the text and copy it.')}},'go')),
  para('The first two lines fetch the toy’s helper from GHM.'),staysLine(),para('Your folders switch at their next session. To keep it for good, commit it. To undo it, before you commit:'),el('textarea',{className:'field code',rows:2,readOnly:true,'aria-label':'Undo line',value:'python apps/modular/rack.py undo'}),para('That line takes back only what the rack changed. Your other work in that folder stays as it is.'),S.ai?el('div',{},h3('With real Claude'),btn('Have Claude open the draft (uses Claude)',()=>aiDefault())):null)}
async function quickDefault(){const n=S.cur.n;keepLayout(n,'ghm');if(await copy(defLines(n)))toast(`Saved ${n}. Its lines are copied: paste them in your GithubMaster folder.`);else defaultSheet()}
