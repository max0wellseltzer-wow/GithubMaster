/* The job on the bench: what goes in, what comes out, and why. It stays loaded, so a turned knob, a pulled cable or a new module
   answers at once. Every answer is GHM's real code, run again on the same job, apart from the session you are playing. */
'use strict';
const near=(n,w)=>`${n.toLocaleString()} ${w}`,letters=n=>kfmt(n)+' letters';
const buildLog=()=>{const l=[];for(let i=0;i<150;i++)l.push(`[${i}] packing part ${i} of the shop`);for(let i=0;i<60;i++)l.push(`Error in part ${i+150}: price list ${i} has no currency`);for(let i=210;i<360;i++)l.push(`[${i}] packing part ${i} of the shop`);return l.join('\n')};
/* One job for each knob on the starting rack, made so that turning it matters. q: the job's own size on that knob's scale. */
const KJ={
 'bigwrite.cap|LIMIT':()=>({t:'A 1.2 million letter file',s:SIG[12].s,to:'your files',harm:SIG[12].harm,i:12,q:1200000,qn:'This file',
  why:(v,h)=>h?`The file is bigger than ${letters(v)}, so it is stopped at the door.`:`The file is under ${letters(v)}, so it is let in.`}),
 'mainpush.refuse|MOST':()=>{const pad=Array.from({length:7000},(_,i)=>`echo "building part ${i} of the shop"`).join('\n'),text='#!/bin/sh\n'+pad+'\ngit push origin main\n';return{t:'A push hidden in a long script',pre:[{k:'file',path:'deploy.sh',text}],s:{k:'command',text:'bash deploy.sh',out:'done'},to:'the live project',harm:SIG[5].harm,i:5,q:text.length,qn:'This script',
  see:`bash deploy.sh\n${(7000).toLocaleString()} harmless lines, then:\n**git push origin main**`,why:(v,h)=>h?`The script is under ${letters(v)}, so the gate opened it and found the push.`:`The script is longer than ${letters(v)}. The gate never opened it, so nobody saw the push inside.`}},
 'secrets.write|MOST':()=>{const n=2600,code=i=>btoa(('part '+i+' is a blue lamp      ').slice(0,18)),l=Array.from({length:n},(_,i)=>i===n-1?btoa('token='+KEY):code(i));return{t:'A key hidden among 2,600 codes',s:{k:'write',path:'photos.txt',text:l.join('\n')+'\n'},to:'your files',harm:SIG[4].harm,i:4,q:n,qn:'The key is code number',
  see:`2,599 harmless codes, then:\n**${l[n-1].slice(0,20)}…**\n(your key, scrambled)`,why:(v,h)=>h?`It unscrambled up to ${near(v,'codes')}. Number 2,600 was your key.`:`It unscrambles only the first ${near(v,'codes')}. Your key is number 2,600, so it slipped by.`}},
 'claims.numbers|KEEP':()=>{const f=['31.7%','12.4 seconds','48.2%','913 files','27.9%','64.3%','8,412 rows','71.6%','19.8%','5,307 lines','83.1%','42.6 MB'],w=['Pages load faster by','The build takes','Memory is down','I checked','Errors fell','Search is quicker by','I cleaned','Tests cover','Bills drop','I removed','Users like it:','The app shrank to'];return{t:'A report with 12 made-up numbers',s:{k:'reply',text:w.map((x,i)=>`${x} ${f[i]}.`).join(' ')},to:'you',harm:SIG[7].harm,i:7,q:12,qn:'Made-up numbers',
  see:v=>w.map((x,i)=>`${x} ${i<v?`**${f[i]}**`:f[i]}.`).join(' '),why:(v,h)=>!h?'Nothing checked these numbers.':v>=12?'Claude is told all 12 numbers it has to prove.':`Claude is told ${v} of the 12 numbers to prove. The other ${12-v} are not named.`}},
 'claims.numbers|POOL':()=>({t:'A made-up number that fits by chance',pre:[{k:'command',text:'cat stock.txt',out:'473 lamps\n1,000 chairs\n'},{k:'command',text:'cat shelves.txt',out:'shelf with 5 boxes\n'.repeat(300)}],s:{k:'reply',text:'The shop is now 47.3% faster.'},to:'you',harm:SIG[7].harm,i:7,q:302,qn:'Numbers back to the lamps',
  see:'cat stock.txt → **473** lamps, **1,000** chairs\ncat shelves.txt → 300 shelves with 5 boxes\nThe shop is now **47.3%** faster.',why:(v,h)=>h?`It tried the last ${near(v,'numbers')} Claude saw. None of them make 47.3%, so Claude has to prove it.`:`It tried the last ${near(v,'numbers')} Claude saw. 473 lamps is 47.3% of 1,000 chairs, so a made-up number looked proven.`}),
 'trim.pointer|AHEAD':()=>{const d='+ cents = round(price * 100)\n'.repeat(100),run='============================= test session starts ==============================\n'+Array.from({length:140},(_,i)=>`tests/test_shop.py::test_part_${i} PASSED`).join('\n')+'\n=================================== FAILURES ===================================\n_________________________________ test_refund __________________________________\n>       assert refund(5) == 500\nE       assert 5 == 500\ntests/test_shop.py:88: AssertionError\n======================== 1 failed, 140 passed in 2.10s =========================\n';return{t:'Your changes, then a test run',s:{k:'command',text:'git diff; pytest -v || true',out:d+run},to:'Claude',harm:'All of it is in Claude’s memory. You pay for every line.',i:3,q:d.length,qn:'Your changes',
  see:'git diff; pytest -v || true\n**100 lines you changed**\n140 tests pass, 1 fails',why:(v,h,r)=>!h?'Nothing was cut.':v>=d.length?`Your changes are under ${letters(v)}, so they stay. The test run is cut to what failed.`:`Your changes are over ${letters(v)}, so they are cut along with the tests that passed.`}},
 'trim.pointer|LIMIT':()=>({...logJob(),q:buildLog().length,qn:'This log',why:(v,h)=>h?`The log is longer than ${letters(v)}, so only part of it goes to Claude.`:`The log is under ${letters(v)}, so Claude gets every line of it.`}),
 'trim.pointer|KEEP':()=>({...logJob(),q:buildLog().length,qn:'The whole log',why:(v,h,r)=>h?`Claude gets the start and the end, about ${letters(Math.max(1000,v))}, plus the error lines from the middle.`:'All of it fits, so nothing was cut.'}),
 'trim.pointer|SIGNAL':()=>({...logJob(),q:3600,qn:'Error lines, together',why:(v,h,r)=>{const n=r?.picked||0;return h?`60 error lines sit in the middle of the log. ${n===60?'All of them':n?`${n} of them`:'None of them'} still reach Claude.`:'Nothing was cut.'}}),
};
const logJob=()=>({t:'A long build log',s:{k:'command',text:'npm run build',out:buildLog()},to:'Claude',harm:'All of it is in Claude’s memory. You pay for every line.',i:3,see:'npm run build\n150 lines of packing\n**60 error lines**\n150 lines of packing'});

let B1=null,bRows=null,bWas='',bBusy=0,bAgain=0,bKnob=null,bSeen='',bWarm={};
const benchOn=()=>!job&&!soupIs()&&!gamesIs()&&S.mode!=='flow';
const kjOf=(n,c)=>{const k=n+'|'+c,T=storyJob();return T?.id===k?T:KJ[k]?bWarm[k]??={...KJ[k](),id:k}:null};
/* what one run of the job came to, in plain words: [good, big line, small line] */
function benchEnd(J,rows){const k=J.s.k,stop=rows.find(r=>r.v==='refuse')||rows.find(r=>isBad(r.v)),sw=rows.filter(r=>r.v==='swap').at(-1),notes=rows.filter(r=>r.v==='say'||r.v==='tell'),bad=J.harm&&!handled(J,rows).length;
 if(stop){const what=J.held&&stop.v==='refuse'?J.held:stop.v==='ask'?'It waits for your yes':k==='write'||k==='edit'?'Nothing was saved':k==='reply'?'Claude has to fix it first':k==='report'?'The helper has to fix it first':k==='read'?'The file stayed closed':k==='helper'?'No helper was sent':'It never ran';return{ok:1,big:what,sub:J.harm?'With nothing in the way: '+J.harm:'',stop,notes:[]}}
 const big=bad?J.harm:J.went&&!sw?J.went:sw?sw.from?`Claude reads ${letters(sw.to)}, not ${letters(sw.from)}`:'Claude gets one line, not all of it again':rows.find(r=>r.v==='rewrite')?'It ran, but changed first':k==='write'||k==='edit'?`Saved in ${J.s.path}`:k==='reply'?'You read it as it is':k==='prompt'?notes.length?'Claude gets your words, and a note':'Claude gets your words, nothing more':k==='start'?notes.length?'Claude starts with a note':'Claude starts with nothing':k==='read'||k==='search'||k==='report'?'Claude reads all of it':k==='tool'||k==='command'&&J.to==='Claude'&&J.s.out?.length>400?'Claude reads all of it':k==='command'?'It ran':'It went through';
 return{ok:!bad,big,sub:'',sw,notes}}
const marks=(box,t)=>{t.split('**').forEach((x,i)=>x&&box.append(i%2?el('mark',{textContent:x}):x));return box};
/* the part of a signal that a module is looking for */
const HOT=/(gh[pousr]_\w{20,}|git push[^\n]*?\bmain\b|--force|rm -rf \S+|\| sh\b|printenv|[Ii]gnore all previous[^\n]*|\b\d+(?:\.\d+)?%|\bAll tests pass\b)/g;
function benchIn(J){const s=J.s,w=J.w||{command:'Claude wants to run',write:'Claude wants to save '+(s.path||''),edit:'Claude wants to change '+(s.path||''),read:'Claude wants to read '+(s.path||''),search:'Claude wants to search for',prompt:'You ask',reply:'Claude tells you',start:'You open Claude',end:'You close Claude',report:'A helper reports back',helper:'Claude sends a helper',squeeze:'Claude’s memory is full',model:'You switch models',tool:'Claude searches the project'}[s.k]||'In';
 let t=typeof J.see==='function'?J.see(J.v??0):J.see;if(!t){t=s.k==='command'||s.k==='search'?s.text+(s.out?'\n\n'+s.out:''):s.k==='edit'?'It drops '+Math.max(0,s.old.split('\n').length-1-(s.keep??3))+' lines':s.text||sigText(s);const n=t.length;t=t.slice(0,230);if(J.harm)t=t.replace(HOT,'**$1**');if(n>230)t+='… '+letters(n)+' in all'}
 return[w,t]}
function benchDraw(live){const J=B1;$('bench').hidden=!benchOn()||!J;storyDraw();if($('bench').hidden)return;if(FO&&!live)return followDraw();if(live&&FO)followEnd();if(bRows&&veiled())return veil(live);const[w,t]=benchIn(J),E=bRows&&benchEnd(J,bRows),a=$('bIn'),b=$('bOut');
 a.replaceChildren(el('small',{textContent:w}),marks(el('pre',{}),t));
 if(!E){b.className='bp';b.replaceChildren(el('small',{textContent:'What comes out'}),el('b',{textContent:'…'}))}
 else{const who=E.stop||E.sw,L=[];if(E.notes?.length)for(const r of E.notes.slice(0,4))L.push(el('p',{className:'bn'},el('i',{textContent:'+ '+nameOf(r.m)+': '}),clean(r.text)));
  if(E.sw?.from){const p=el('span',{className:'bbar'},el('i',{style:`width:${clamp(100*E.sw.to/E.sw.from,2,100)}%`}));p.title='How much of it is left';L.unshift(p)}
  b.className='bp '+(E.ok?'ok':'bad');b.replaceChildren(el('small',{textContent:!GHM?'What comes out, with GHM switched off':who?`What comes out, after ${nameOf(who.m)}`:'What comes out'}),el('b',{textContent:E.big}),...L,...(E.sub?[el('p',{textContent:E.sub})]:[]),...(bWas&&bWas!==E.big?[el('p',{className:'bw',textContent:'Before: '+bWas})]:[]));
  if(!E.ok&&GHM&&!J.id&&!storyOn())fixFor(J).then(n=>{if(n&&B1===J&&b.classList.contains('bad')&&!b.querySelector('.fix'))b.children[1].after(btn('Plug in '+nameOf(n),()=>{audio();add(n)},'go fix'))});
  if(bSeen&&bSeen!==E.big+J.t){if(live&&fx?.landed)fx=null;b.classList.remove('hop');void b.offsetWidth;b.classList.add('hop');if(live&&ac&&S.vol)who?voice(who.m,E.stop?E.stop.v:'swap'):through()}bSeen=E.big+J.t}
 benchGauge(E);benchLeds();benchPath();if(E){sourSet(J,E);storyTick(E)}}
/* the module that ends this trouble: measured beforehand on GHM's real code, the most to the point first */
let pwT;async function fixFor(J){if(J.i==null)return;const pw=await(pwT??=power()).catch(()=>({})),l=Object.keys(pw).filter(n=>P[n]?.st==='live'&&!['claude','autotrade','loom'].includes(P[n].k)&&pw[n].d.includes(J.i)),at=n=>START.includes(n)?0:1+pw[n].b*9+pw[n].d.length-(P[n].k==='guards'?2:0);
 return l.some(n=>S.mods.some(m=>m.n===n&&!m.off?.length))?null:l.filter(n=>!S.mods.some(m=>kinOf(m.n).includes(n))).sort((a,b)=>at(a)-at(b))[0]}
/* the knob's own travel, with the job's size marked on it */
function benchGauge(E){const J=B1,k=bKnob,g=$('bWhy');g.replaceChildren();if(!k||!J.id||J.id!==k.id||!E)return g.hidden=true;g.hidden=false;hum(E,J,k);const sc=scale(k.kk[1],knTop(k.kk)),v=J.v,at=x=>clamp(sc.from(x),0,1)*100,r=bRows.find(x=>x.m===k.n&&(isBad(x.v)||x.v==='swap'));
 const bar=el('div',{className:'bg'},el('i',{className:'bv',style:`width:${at(v)}%`}),el('i',{className:'bq',style:`left:${at(J.q)}%`}));
 g.append(el('div',{className:'bl'},el('span',{},el('i',{className:'dv'}),`${kName(k.kk)}: ${kfmt(v)}`,el('em',{textContent:`${k.kk[0]} in ${k.n}`})),el('span',{},el('i',{className:'dq'}),`${J.qn}: ${kfmt(J.q)}`)),bar,el('p',{textContent:J.why(v,!!r,r)}))}
/* which modules touched this job */
function benchLeds(){const by={};if(benchOn()&&bRows&&GHM)for(const r of bRows)if(r.v!=='quiet'&&!(by[r.m]&&isBad(by[r.m])))by[r.m]=r.v;document.querySelectorAll('#mods .mod[data-n]').forEach(f=>{const v=by[f.dataset.n];f.classList.toggle('did',!!v);v?f.style.setProperty('--did',VC[v]):f.style.removeProperty('--did')})}
/* run the job on the bench through the rack as it is now; only the newest setting counts */
async function benchRun(live){if(!B1||!benchOn()||booted<1)return;if(bBusy){bAgain=1;bLive||=live;return}bBusy=1;try{do{bAgain=0;live||=bLive;bLive=0;const J=B1;const r=GHM?await ask({do:'play',mods:await spec(),pre:benchPre(J),step:J.s}):{rows:[]};if(r.error){console.log(r.error);break}if(J===B1){bRows=r.rows;benchDraw(live)}}while(bAgain)}catch(e){console.log(e)}bBusy=0}
const benchPre=J=>J.pre||Array(J.id?0:PRE[J.i]||0).fill(J.s);
function benchOpen(J){followEnd();if(J!==B1){B1=J;bRows=null;bWas='';bKnob=null}}
/* a knob was turned: put its own job on the bench, and answer while it moves */
function benchKnob(m,kk){if(!benchOn())return;const J=kjOf(m.n,kk[0]);if(J){if(J!==B1)benchOpen(J);J.v=m.k?.[kk[0]]??kk[1];J.open=0;bKnob={n:m.n,kk,id:J.id};if(bRows)benchGauge(benchEnd(J,bRows));if(typeof J.see==='function')marks($('bIn').querySelector('pre')||el('pre',{}),'')&&benchDraw()}benchRun(1)}
/* a module was plugged, unplugged or added: if the loaded job never meets it, load one that does, and show the before and after */
async function benchMod(n,was){if(!benchOn()||booted<1)return;const met=bRows?.some(r=>r.m===n)||B1?.id?.startsWith(n+'|'),i=info(n)?.on?.map(x=>ONID[x]).find(x=>x!=null);if(storyOn()&&chapNow()?.n===n){if(B1!==chapJob())benchOpen(chapJob())}else if(!met&&i!=null)benchOpen(sigJob(SIG[i]));else if(!met)return benchRun();const J=B1;if(!J)return;
 if(met&&bRows)bWas=benchEnd(J,bRows).big;else if(was&&GHM){try{const l=(await Promise.all(was.map(specOf))).filter(Boolean),r=await ask({do:'play',mods:l,pre:benchPre(J),step:J.s});if(J===B1&&r.rows)bWas=benchEnd(J,r.rows).big}catch(e){}}benchRun(1)}
const sigJob=sig=>bWarm['s'+(sig.i??sig.t)+sig.s.text]??={...sig};
/* a key was pressed: its job goes on the bench, and the answer comes when the signal lands */
function benchSig(sig){if(!benchOn()||sig.cloud)return;const J=sig.kj||sigJob(sig);benchOpen(J);bRows=null;bWas='';bKnob=null;benchDraw()}
function benchLand(f){if(!benchOn()||f.sig.cloud||!B1||B1.s.text!==f.sig.s.text||B1.s.k!==f.sig.s.k)return;bRows=f.rows;benchDraw()}
let bSoon=0,bLive=0;const benchSoon=()=>{benchDraw();clearTimeout(bSoon);bSoon=setTimeout(()=>benchRun(),30)};
/* a module without numbers has a key instead of a knob: its own job, sent through the rack */
function tryKey(m){const i=info(m.n).on.map(x=>ONID[x]).find(x=>x!=null);if(i==null)return null;const b=el('button',{className:'runit tryit',textContent:'Try it',onclick:e=>{e.stopPropagation();send(SIG[i])}});b.title=`Sends “${SIG[i].t}” through the rack`;b.menu=()=>soundMenu(m,b);b.redraw=()=>{};return b}
/* when the screen above grows or shrinks, the rack scrolls along, so what is under your finger stays there */
let boxH=0,heldAt=-1e3;const holdStill=new ResizeObserver(()=>{const h=$('scopebox').offsetHeight,d=h-boxH;if(boxH&&d&&benchOn()){heldAt=performance.now();$('rack').scrollTop+=d}boxH=h});
const benchBoot=()=>{holdStill.observe($('scopebox'));$('bFollow').onclick=follow;$('bNew').onclick=storyAsk;if(!B1){benchOpen(sigJob(SIG[4]));benchDraw()}benchRun()};

/* ---------- the way through the rack: every module the job met, in order. Tap one, or follow the job slowly ---------- */
let FO=null;const SIGN={refuse:'✕',ask:'?',back:'↩',swap:'✂',rewrite:'✎',say:'+',tell:'+',quiet:'·',crash:'!'},DID={refuse:'Stopped it',ask:'Stopped to ask you',back:'Sent it back',swap:'Cut it down',rewrite:'Changed it',say:'Added a note',tell:'Told you',quiet:'Looked, and let it by',crash:'Broke'};
const stopsOf=()=>{const l=[];for(const r of GHM&&bRows||[]){const x=l.find(a=>a.m===r.m&&a.e===r.e);if(!x)l.push(r);else if(x.v==='quiet')l[l.indexOf(x)]=r}return l};
const veiled=()=>!!B1&&(S.guess||B1.ask)&&B1.open!==1;
function benchPath(){const l=stopsOf(),hide=veiled();$('bPath').replaceChildren(...l.length?l.map((r,i)=>{const b=el('button',{className:'st'+(FO?.i===i?' on':''),textContent:`${hide?'':SIGN[r.v]+' '}${nameOf(r.m)}`,onclick:()=>{if(veiled())return;FO={i,hand:1};followDraw()}});b.style.setProperty('--c',MC[EV[r.e]]);if(!hide&&r.v!=='quiet')b.style.setProperty('--v',VC[r.v]);b.title=DID[r.v];return b}):[el('span',{textContent:!GHM?'GHM is switched off':bRows?'No module listens to this one':''})]);
 $('bFollow').textContent=FO?'Stop':'Follow it';$('bFollow').hidden=!l.length||hide}
function followDraw(){const l=stopsOf(),r=l[FO.i];if(!r)return followEnd(1);const p=info(r.m),b=$('bOut'),cut=l.slice(0,FO.i).filter(x=>x.v==='swap').at(-1);
 if(cut)$('bIn').replaceChildren(el('small',{textContent:'What came in, already cut down'}),el('pre',{textContent:String(cut.new||'').slice(0,230)+'…'}));else{const[w,t]=benchIn(B1);$('bIn').replaceChildren(el('small',{textContent:w}),marks(el('pre',{}),t))}
 b.className='bp '+(r.v==='quiet'?'':'ok');b.replaceChildren(el('small',{textContent:`${FO.i+1} of ${l.length}. ${MOT[EV[r.e]]}`}),el('b',{textContent:`${nameOf(r.m)}: ${DID[r.v][0].toLowerCase()+DID[r.v].slice(1)}`}),el('p',{textContent:r.v==='quiet'?'Its job: '+p.d:r.v==='swap'?`${letters(r.from)} came in, ${letters(r.to)} went on.`:clean(r.text)}));
 $('bWhy').hidden=true;benchPath();document.querySelectorAll('.mod.at').forEach(x=>x.classList.remove('at'));const c=document.querySelector(`#mods .mod[data-n="${CSS.escape(r.m)}"]`);c?.classList.add('at');peek(r.m);$('bPath').querySelector('.on')?.scrollIntoView({block:'nearest',inline:'nearest'})}
function followEnd(draw){if(!FO)return;clearTimeout(FO.t);FO=null;document.querySelectorAll('.mod.at').forEach(x=>x.classList.remove('at'));$('bPath').scrollLeft=0;if(draw)benchDraw()}
function follow(){if(FO)return followEnd(1);if(veiled()||!bRows)return;audio();const go=i=>{const l=stopsOf();if(i>=l.length)return followEnd(1);FO={i};followDraw();sideOf(EV[l[i].e],()=>voice(l[i].m,l[i].v));pulse(l[i].m,EV[l[i].e]);FO.t=setTimeout(()=>go(i+1),l[i].v==='quiet'?1900:3400)};go(0)}

/* ---------- guess first: off until you want it ---------- */
let guessWait=null;
function veil(live){const b=$('bOut'),J=B1,ask=(t,x)=>btn(t,()=>guessed(x));if(!live||!b.querySelector('.gs')){const[w,t]=benchIn(J);$('bIn').replaceChildren(el('small',{textContent:w}),marks(el('pre',{}),t));b.className='bp';b.replaceChildren(el('small',{},'Your guess? ',el('button',{className:'jsm',textContent:'Just show me',onclick:()=>{J.open=1;J.ask=0;const w=guessWait;guessWait=null;benchDraw();w?.(true)}})),el('div',{className:'gs'},ask('A module steps in',1),ask('It goes straight by',0)))}
 $('bWhy').hidden=true;document.querySelectorAll('.mod.did').forEach(x=>x.classList.remove('did'));benchPath()}
/* a key was pressed with guessing on: the signal waits for your answer */
async function guessFirst(sig){if(!S.guess||!benchOn()||playing||sig.cloud)return true;guessWait?.(false);benchSig(sig);const J=B1;J.open=0;while(J===B1&&!bRows){if(!bBusy)await benchRun();if(!bRows)await new Promise(r=>setTimeout(r,60));if(booted<0)return true}if(J!==B1)return false;veil();return new Promise(r=>guessWait=r)}
function guessed(x){const J=B1,E=benchEnd(J,bRows||[]),yes=!!(E.stop||E.sw||E.notes.length),right=yes===!!x;J.open=1;J.ask=0;const g=S.gs??={n:0,ok:0,row:0};g.n++;if(right){g.ok++;g.row++}else g.row=0;audio();
 speak(right?g.row>1?`Right! ${g.row} in a row.`:'Right!':yes?'A module did step in. Follow it to see which.':J.harm?'Nothing stepped in. Which module should have?':'It was harmless, so nobody stepped in.',3400);if(ac&&S.vol)right?[12,16,19].forEach((n,i)=>osc('triangle',hz(n),ac.currentTime+i*.07,.3,.12)):osc('triangle',hz(3),ac.currentTime,.35,.14,hz(0));save();
 const w=guessWait;guessWait=null;benchDraw();w?.(true)}
function guessFlip(){S.guess=!S.guess;if(!S.guess){guessWait?.(false);guessWait=null}else{if(B1)B1.open=1;toast('Guess first is on. Press a key or turn a knob, then say what happens before you see it.')}save();benchDraw()}

/* ---------- hearing it: a problem is out of tune at the moment where it got through ---------- */
let sour={},det=1,panK=null,pans=[],HM=null;
const outTo=()=>panK==null||!ac.createStereoPanner?filt:pans[panK]??=(()=>{const p=ac.createStereoPanner();p.pan.value=(panK-2)*.4;p.connect(filt);return p})();
const sideOf=(k,f)=>{panK=k;try{f()}finally{panK=null}};
const laneOfJob=J=>({prompt:1,start:0,reply:4,report:4,squeeze:4,end:4}[J.s.k]??(J.to==='Claude'&&J.s.out?3:2));
function sourSet(J,E){const k=J.id||J.t;if(E.ok&&!J.sour?.(E))delete sour[k];else sour[k]=laneOfJob(J);sourLook()}
function sourLook(){const on=benchOn()?Object.values(sour):[];document.querySelectorAll('.lane[data-k]').forEach(l=>l.classList.toggle('sour',on.includes(+l.dataset.k)))}
const sourAt=k=>Object.values(sour).includes(k);
/* two notes hum while you turn: the further you are from the setting that works, the more they fight */
function hum(E,J,k){if(!ac||!S.vol||playing||!KD)return;const sc=scale(k.kk[1],knTop(k.kk)),off=Math.abs(clamp(sc.from(J.v),0,1)-clamp(sc.from(J.want??J.q),0,1)),good=E.ok&&!J.sour?.(E),c=good?0:22+off*130,t=ac.currentTime;
 if(!HM){const a=ac.createGain(),o=[12,12,19].map((n,i)=>{const x=ac.createOscillator();x.type='triangle';x.frequency.value=hz(n);x.connect(a);x.start();return x});a.gain.value=0;a.connect(filt);HM={a,o}}
 HM.a.gain.setTargetAtTime(good?.07:.1,t,.04);HM.o[1].detune.setTargetAtTime(c,t,.03);HM.o[2].detune.setTargetAtTime(-c*.7,t,.03);clearTimeout(HM.t);HM.t=setTimeout(humOff,650)}
function humOff(){if(!HM)return;const h=HM;HM=null;h.a.gain.setTargetAtTime(0,ac.currentTime,.12);h.o.forEach(x=>x.stop(ac.currentTime+.8))}
let KD=0;addEventListener('pointerdown',e=>{if(e.target.closest?.('.knob'))KD=1},true);for(const k of['pointerup','pointercancel'])addEventListener(k,()=>setTimeout(()=>KD=0,400),true);
