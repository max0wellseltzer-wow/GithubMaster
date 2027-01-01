/* Open: every saved project in one list, racks and flows alike, and a toy file from your computer.
   Where the page has its own private store, saves follow you to your other devices. */
'use strict';
const projects=()=>[...S.saved.map(x=>({k:'saved',x})),...(S.flows||[]).map(x=>({k:'flows',x})),...(S.blocks||[]).map(x=>({k:'blocks',x})),...(S.pots||[]).map(x=>({k:'pots',x}))].map(p=>({...p,id:pid(p.k,p.x.n)})).sort((a,b)=>worked(b)-worked(a));
/* a pot saved here before the Soup moved out is kept, but it opens in the Soup */
const mineHere=()=>projects().filter(p=>(p.k==='pots')===soupIs());
const pid=(k,n)=>`${k}-${hash(n).toString(36)}-${n.toLowerCase().replace(/[^a-z0-9]+/g,'-').slice(0,40)}`;
const worked=p=>Math.max(S.opened?.[p.id]||0,p.x.at||0);
const opened=(k,n)=>{(S.opened??={})[pid(k,n)]=Date.now();save()};
function ago(t){if(!t)return'';const m=(Date.now()-t)/6e4;return m<1?'just now':m<60?`${m|0} min ago`:m<1440?`${m/60|0} h ago`:m<2880?'yesterday':new Date(t).toLocaleDateString()}
const PKIND={saved:['Rack','#8f4fd0'],blocks:['Flowblock','#ee7a1a'],flows:['Workflow','#19a463'],pots:['Pot','#1f7a6c']};
const kindTag=k=>el('i',{className:'ktag',style:`--c:${PKIND[k][1]}`,textContent:PKIND[k][0]});
async function openProject(p){await needSkills();if(job)endJob();if(p.k==='blocks'){if(!await needFlow())return;opened(p.k,p.x.n);return usePiece(p.x)}if(p.k==='pots'){if(S.zoom)foldUp();opened(p.k,p.x.n);return potLoad(p.x)}if(S.zoom)foldUp();if(p.k==='flows'){if(S.mode!=='flow')await setMode('flow',1);loadFlow({...p.x,at:undefined});toast(`${p.x.n} is open`,'Undo',fundo)}else{if(S.mode==='flow'||soupIs())await setMode('rack');unpack(p.x)}opened(p.k,p.x.n)}
const about=({k,x})=>k==='pots'?`${plural(x.m.length,'creature')}${x.kept?.length?`, ${x.kept.length} in jars`:''}`:k==='blocks'?`${x.box.m.length} module${x.box.m.length===1?'':'s'}: ${x.box.m.slice(0,4).map(m=>nameOf(m.n)).join(', ')}`:k==='flows'?`${x.steps.length} step${x.steps.length===1?'':'s'}${x.goal?'. '+x.goal:''}`:`${x.as==='ghm'?'GHM default, ':''}${x.m.length} module${x.m.length===1?'':'s'}: ${x.m.slice(0,4).map(m=>nameOf(m.n)).join(', ')}`;
const findIn=({k,x})=>[x.n,x.goal,k==='flows'?'flow workflow':k==='blocks'?'flowblock':k==='pots'?'soup pot':'rack layout',...(k==='flows'?JSON.stringify(x.steps).match(/"n":"[^"]*"/g)||[]:(x.box?.m||x.m.flatMap(y=>y?.g||y)).flatMap(m=>[m.n,info(m.n)?nameOf(m.n):'']))].join(' ').toLowerCase();
let pickK='';function openSheet(){const all=mineHere(),list=el('div',{id:'openlist'}),q=el('input',{className:'field',type:'search',placeholder:soupIs()?'Search your pots':'Search your projects','aria-label':soupIs()?'Search your pots':'Search your projects',oninput:()=>fill()}),
 row=p=>{const r=savedRow(p.x,p.k,()=>openProject(p),[about(p),ago(worked(p))].filter(Boolean).join(' · '));r.firstChild.prepend(kindTag(p.k));return r},kinds=['blocks','flows','saved','pots'].filter(k=>all.some(p=>p.k===k)),seg=el('div',{className:'chips'}),chip=()=>seg.replaceChildren(...['',...kinds].map(k=>el('button',{className:'k','aria-pressed':pickK===k,textContent:k?`${PKIND[k][0]}s ${all.filter(p=>p.k===k).length}`:'All',onclick:()=>{pickK=k;chip();fill()}}))),
 file=el('input',{type:'file',accept:'.txt,.json,.png,.mp3,.wav,application/json,text/plain',hidden:true,'aria-label':'Open a toy file',onchange:async()=>{const f=file.files[0];if(f)openShared(await f.text())}}),
 inp=el('textarea',{className:'field',rows:3,placeholder:'Paste a setup here','aria-label':'Paste a setup'});
 function fill(){const w=q.value.toLowerCase().split(/\s+/).filter(Boolean);if(pickK&&!kinds.includes(pickK))pickK='';if(!all.length)return list.replaceChildren(para('Nothing saved yet. Press Save and it lands here.'));
  const hit=all.filter(p=>{if(pickK&&p.k!==pickK)return false;const t=w.length?findIn(p):'';return w.every(x=>t.includes(x))}),rec=w.length||pickK||all.length<9?[]:all.slice(0,3);
  list.replaceChildren(...rec.length?[h3('Open recent'),...rec.map(row)]:[],h3(w.length?`Found ${hit.length}`:pickK?`Your ${PKIND[pickK][0].toLowerCase()}s (${hit.length})`:`${soupIs()?'All your pots':'All your projects'} (${all.length})`),...hit.map(row))}
 chip();fill();sheet('Open',el('div',{className:'row',style:'margin:10px 0'},btn('Browse this computer',()=>file.click(),'go'),file),all.length?q:null,kinds.length>1?seg:null,list,el('details',{},el('summary',{textContent:soupIs()?'Paste a pot, or a rack to drop in':'Paste one somebody sent you'}),inp,el('div',{className:'row',style:'margin-top:8px'},btn('Open it',()=>openShared(inp.value),'go'))),TOY==='workshop'?btn('Open a project you already have',()=>sheet('Open a project you already have',para('This line reads a project’s Claude setup and writes it as a file. Browse to the .ghm.txt it names.'),el('textarea',{className:'field code',rows:3,readOnly:true,'aria-label':'Line to read a project',value:[...getLines(),'python apps/modular/rack.py get PATH-TO-YOUR-PROJECT'].join('\n')}))):null)}
/* the top of both File sheets: Open, and the last few you worked on */
function openPart(){const r=mineHere().slice(0,3);return el('div',{className:'recent'},btn('Open',openSheet,'go'),r.length?el('small',{textContent:'Open recent'}):null,...r.map(p=>(b=>(b.prepend(kindTag(p.k)),b))(btn(p.x.n,()=>openProject(p)))))}
/* a name nobody has yet, so opening somebody's file never lands on top of a save of yours */
const freeName=(k,n)=>{const L=S[k]||[];let m=n,i=2;while(L.some(x=>x.n===m))m=`${n.slice(0,36)} ${i++}`;return m};

/* ---------- the same saves on every device: a three-way compare of here, there, and the last time both agreed ---------- */
let cloudP=null,syncT=0,syncing=0;const tooBig={};
/* h: the versions a save was made on top of. A version it never saw is somebody's work, so it is kept as a copy */
const past3=r=>r?[...(r.h||[]),r.at].slice(-20):[],unseen=(r,at)=>at!=null&&Array.isArray(r.h)&&!r.h.includes(at);
const bare=x=>JSON.stringify({...x,at:0});
function syncStart(d){try{d.collection('projects').onSnapshot(s=>{if(s.metadata?.fromCache)return;cloudP={d,m:Object.fromEntries(s.docs.map(x=>[x.id,x.data()]))};takeIn()},()=>{cloudP=null})}catch(e){}}
function syncSoon(){if(!cloudP)return;clearTimeout(syncT);syncT=setTimeout(push,900)}
/* take in what other devices saved */
function takeIn(){const syn=S.syn??={};let ch=0;for(const[id,r]of Object.entries(cloudP.m)){if(!PKIND[r?.k]||typeof r.n!=='string'||syn[id]===r.at)continue;const L=S[r.k]??=[],me=L.find(x=>x.n===r.n);
   if(r.del){if(me&&(me.at||1)===syn[id]&&!unseen(r,syn[id])){L.splice(L.indexOf(me),1);ch=1}syn[id]=r.at;continue}
   let x;try{x=JSON.parse(r.x)}catch(e){continue}if(!Array.isArray(r.k==='flows'?x.steps:r.k==='blocks'?x.box?.m:x.m))continue;x.n=r.n;x.at=r.at;
   if(me){if(((me.at||1)!==syn[id]||unseen(r,syn[id]))&&bare(me)!==bare(x)){const o=me.n;me.n=freeName(r.k,o);me.at=Date.now();if(r.k==='saved'&&S.cur?.n===o)S.cur.n=me.n;if(r.k==='flows'&&S.flow?.n===o)S.flow.n=me.n;L.push(x)}else L[L.indexOf(me)]=x}else L.push(x);syn[id]=r.at;ch=1}
 if(ch){save();saveLabel();if($('openlist')&&!$('sheet').hidden&&!$('sheet').querySelector('input[type=search]')?.value)openSheet()}syncSoon()}
/* send what changed here, one at a time */
async function push(){if(!cloudP||syncing)return;syncing=1;const syn=S.syn??={},{d,m}=cloudP,here=new Set;try{for(const{k,x,id}of projects()){here.add(id);const at=x.at??=1;if(syn[id]===at&&m[id]&&!m[id].del||tooBig[id]===at)continue;const t=JSON.stringify(x);
    try{const at2=m[id]?.at>=at?Date.now():at,v={k,n:x.n,at:at2,x:t,h:past3(m[id])};await d.doc('projects/'+id).set(v);x.at=at2;m[id]=v;syn[id]=at2}catch(e){tooBig[id]=at}}
   for(const id of Object.keys(syn))if(!here.has(id)&&m[id]&&!m[id].del&&m[id].at===syn[id]){const v={k:m[id].k,n:m[id].n,at:Date.now(),del:1,h:past3(m[id])};try{await d.doc('projects/'+id).set(v);m[id]=v;syn[id]=v.at}catch(e){break}}}finally{syncing=0;keepState()}}
