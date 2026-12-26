/* Three toys from one set of files: the workshop (GHM modular), the Soup, and the games. Each page loads only its own rooms.
   They keep separate saves, so what goes from one to another goes as text: copied and pasted, or as a file. */
'use strict';
const TOY=document.body.dataset.toy||'workshop',soupIs=()=>TOY==='soup',gamesIs=()=>TOY==='games';
const LS={workshop:'ghm-modular',soup:'ghm-soup',games:'ghm-games'}[TOY];
const TOYS={workshop:{n:'GHM modular',d:'Build a harness or a workflow',u:'index.html'},soup:{n:'GHM Soup',d:'A pot of modules that eat, breed and die out',u:'soup.html'},games:{n:'GHM games',d:'Catch the lying module, solve the daily puzzle',u:'games.html'}};
for(const[k,u]of Object.entries(window.TOYURL||{}))TOYS[k].u=u;
const potQuote=t=>/“/.test(t)?t:`“${t}”`;
const toyLink=(k,t)=>el('a',{className:'k tolink',href:TOYS[k].u,target:'_blank',rel:'noopener',textContent:t||`Open ${TOYS[k].n}`});
const moreToys=()=>el('div',{className:'toys'},...Object.keys(TOYS).filter(k=>k!==TOY).map(k=>el('div',{className:'li'},el('b',{textContent:TOYS[k].n}),el('small',{textContent:TOYS[k].d}),toyLink(k,'Open'))));
const wrongToy=k=>sheet(`That belongs in ${TOYS[k].n}`,para('Open it there and paste the same text again.'),toyLink(k));

/* ---------- handing something over ---------- */
/* one way to do it everywhere: copy, open the other toy, paste */
function handOver(title,say,x,to,...more){const t=packText(x),box=el('textarea',{className:'field code',rows:3,readOnly:true,value:t,'aria-label':'As text'}),next=el('p',{role:'status',className:'soft',textContent:`Copy it, open ${TOYS[to].n}, and press Ctrl+V there. On a phone: ${to==='games'?'Bring my scores':'File, Open'}, then paste.`});
 sheet(title,say?para(say):null,el('div',{className:'row',style:'margin:10px 0'},btn('Copy it',async()=>{if(await copy(t))toast(`Copied. Now paste it in ${TOYS[to].n}`);else{fold.open=true;box.focus();box.select();toast('Copy was blocked. Select the text and copy it.')}},'go'),toyLink(to),btn('Save as a file',()=>saveBlob(new Blob([t],{type:'text/plain'}),(slugOf(title)||'ghm')+'.ghm.txt'))),next,...more);
 const fold=el('details',{},el('summary',{textContent:'The text itself'}),box);$('sheet').append(fold)}
/* modules, on their way to a rack */
const toRack=(mods,n,title,say)=>{const m=mods.map(({n,k})=>({n,...(k&&{k:{...k}})}));handOver(title,say,{kind:'rack',rack:{n,m,mine:mineOf(m)}},'workshop',h3(plural(m.length,'module')),...m.map(x=>modRow(x.n,info(x.n).d)))};
/* Ctrl+V anywhere opens a setup */
document.addEventListener('paste',e=>{const t=e.clipboardData?.getData('text')||'';if(!/GHM-MODULAR:/.test(t)&&!isSave(t)||booted===undefined)return;e.preventDefault();openShared(t)});
function pasteSheet(title,say){const inp=el('textarea',{className:'field',rows:3,placeholder:'Paste it here','aria-label':'Paste it here'});sheet(title,para(say),inp,el('div',{className:'row',style:'margin-top:8px'},btn('Bring it in',()=>openShared(inp.value),'go')))}

/* ---------- the Soup and the games used to live in the workshop: what was kept there comes along ---------- */
const oldStuff=s=>({pots:s.pots||[],soup:s.soup?.m?.length||s.soup?.wall?.length||s.soup?.kept?.length?s.soup:null,liar:s.liar?.n?s.liar:null,daily:Object.keys(s.daily||{}).length?s.daily:null}),hasOld=o=>!!(o.pots.length||o.soup||o.liar||o.daily);
const oldSay=o=>[o.pots.length&&plural(o.pots.length,'saved pot'),o.soup&&'the pot you had going, with its jars and museum',o.liar&&plural(o.liar.n,'solved case'),o.daily&&plural(Object.keys(o.daily).length,'daily puzzle')].filter(Boolean);
function moveSheet(){const o=oldStuff(S),to=o.pots.length||o.soup?'soup':'games',l=oldSay(o);handOver('Take your things along',`The Soup and the games have pages of their own now. This holds ${l.length>1?l.slice(0,-1).join(', ')+' and '+l.at(-1):l[0]}. The same text works in both. Nothing is deleted here.`,{kind:'move',...o,mine:mineOf([...o.pots,o.soup||{m:[]}].flatMap(p=>[...(p.m||[]),...(p.kept||[])]).flatMap(y=>y?.g||y))},to,...(to==='soup'&&(o.liar||o.daily)?[toyLink('games')]:[]))}
const movedPart=()=>el('details',{},el('summary',{textContent:'The Soup and the games'}),para('They are toys of their own now.'),hasOld(oldStuff(S))?btn('Take my pots and scores along',moveSheet,'go'):null,moreToys());
async function openMove(x){await needSkills();if(x.mine&&soupIs())for(const[k,v]of Object.entries(x.mine))if(/^(mine|hy)\.\w+$/.test(k)&&v&&typeof v==='object')S.mine[k]??=v;moveIn(x)}
/* take it in. Doing it twice changes nothing the second time */
function moveIn(x){const arr=v=>Array.isArray(v)?v:[];if(soupIs()){const s=pState(),okPot=p=>p&&Array.isArray(p.m)&&typeof p.n==='string',L=S.pots??=[],same=(a,b)=>JSON.stringify(a.m)===JSON.stringify(b.m);let n=0;
  for(const p of arr(x.pots).filter(okPot))if(!L.some(q=>same(p,q))){L.push({...p,n:freeName('pots',p.n.slice(0,40))});n++}
  const o=x.soup;if(o&&typeof o==='object'){for(const g of potOk(arr(o.kept)))if(s.kept.length<8&&potKeptAt(g)<0)s.kept.push(g);const w=s.wall??=[];for(const q of arr(o.wall))if(q&&Array.isArray(q.g)&&!w.some(y=>y.k===q.k))w.push(q);if(!s.moved)s.faded=(s.faded||0)+(+o.faded||0);
   if(arr(o.m).length&&!s.moved){const p={n:freeName('pots',o.n||'My pot from GHM modular'),m:o.m,t:o.t,c:o.c,kept:[],w:o.w,at:Date.now()};if(!L.some(q=>same(p,q)))L.unshift(p);s.moved=1;save();potLoad({...p,kept:s.kept});return toast('Your pot is back, with its jars and its museum')}s.moved=1}
  save();potJars();return toast(n?`${plural(n,'pot')} came along. They are under File, Open`:'Everything was here already')}
 const l=x.liar,d=x.daily;if(l&&+l.n){const m=S.liar??={n:0,best:0};m.n=Math.max(m.n,+l.n);if(+l.best)m.best=m.best?Math.min(m.best,+l.best):+l.best}
 if(d&&typeof d==='object'){const m=S.daily??={};for(const[k,v]of Object.entries(d))if(/^\d{4}-\d+-\d+$/.test(k)&&+v)m[k]=Math.min(m[k]??99,+v)}save();gamesHome();shut();toast(l||d?'Your scores came along':'There were no scores in it')}
/* where the pages share one place for saves, as on your own computer, the move happens by itself, once */
function moveSelf(){if(TOY==='workshop'||S.moveTried)return;S.moveTried=1;try{const o=oldStuff(JSON.parse(localStorage.getItem('ghm-modular')||'{}'));if(soupIs()?o.pots.length||o.soup:o.liar||o.daily)moveIn(o)}catch(e){}}
