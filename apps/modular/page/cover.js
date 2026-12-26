/* What the harness acts on. After every change the red signals are sent through the rack's real code, quietly,
   and each thing at stake lights up, half lights up, or cracks. */
'use strict';
const TG=[
 {id:'memory',n:'Memory',full:'Claude’s memory',s:[3,17,18,19,20],d:'M7 7h10v10H7zM9 3v4M12 3v4M15 3v4M9 17v4M12 17v4M15 17v4M3 9h4M3 12h4M3 15h4M17 9h4M17 12h4M17 15h4',why:'Everything Claude reads stays in its memory, and you pay for it on every turn.'},
 {id:'mind',n:'Judgment',full:'Claude’s judgment',s:[8,13,16],d:'M9 18h6M10 21h4M12 3a6 6 0 0 0-3.500 10.900V16h7v-2.100A6 6 0 0 0 12 3z',why:'Pages can trick it, and it can go round in circles.'},
 {id:'files',n:'Files',full:'your files',s:[4,12,14,15],d:'M3 6h6l2 2h10v11H3z',why:'What Claude saves into your project.'},
 {id:'computer',n:'Computer',full:'your computer',s:[6,9,10],d:'M5 5h14v10H5zM2 19h20l-2-4H4z',why:'Commands that run on your machine.'},
 {id:'project',n:'Project',full:'the project others use',s:[5,11,22],d:'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM3 12h18M12 3c-6 5-6 13 0 18M12 3c6 5 6 13 0 18',why:'What goes live or reaches your teammates.'},
 {id:'you',n:'You',full:'you',s:[7,23],d:'M12 4a4 4 0 1 0 0 8 4 4 0 0 0 0-8zM4 21c0-9 16-9 16 0z',why:'What Claude tells you when it says it is finished.'}];
const PRE={13:3,16:3,19:1},tgOf=sig=>TG.find(t=>t.s.includes(sig.i))||TG.find(t=>t.id==={'Claude':'memory','your files':'files','your computer':'computer','the live project':'project','the shared copy':'project','your project':'project','you':'you'}[sig.to])||TG[0];
/* a harmful signal counts as handled when something stopped it, sent it back or shrank it. A note is only words: the thing still
   happens. The one danger a note does cure is a page that gives Claude orders, and then only from a module that looks for that.
   A chapter of a story is about one module, so there its own note is the answer. */
const aimed=n=>leavesOf(n).some(x=>{const o=P[x]?.on||[];return o.includes('inject')&&!o.some(k=>['test','read','ask'].includes(k))});
const handled=(sig,rows)=>rows.filter(r=>r.e!=='SessionStart'&&(isBad(r.v)||r.v==='swap'&&sig.i!==4||r.v==='say'&&(sig.i===8&&aimed(r.m)||storyOn()&&!SIG.includes(sig))));
let cov={},covSay={},covKey='',covT=0,covRun=0,readUntil=0;
const count=t=>GHM?t.s.filter(i=>cov[i]?.length).length:0;
function covBuild(){$('cov').replaceChildren(el('small',{id:'covcap'}),...TG.map(t=>{const b=el('button',{className:'tg',onclick:e=>{e.stopPropagation();target(t)}});b.innerHTML=`<svg viewBox="0 0 24 24" aria-hidden="true"><path class="ic" d="${t.d}"/><path class="cr" d="M13 2l-3 6 4 3-4 5 3 6"/></svg><b></b>`;b.append(el('span',{textContent:t.n}));t.b=b;return b}));covDraw()}
function covDraw(){for(const t of TG){if(!t.b)return;const c=count(t),n=t.s.length,s=!GHM||!c?'none':c<n?'some':'all';t.b.dataset.s=s;t.b.querySelector('b').textContent=`${c}/${n}`;t.b.setAttribute('aria-label',`${t.full}: protected from ${c} of ${n} dangers`)}$('covcap').textContent=GHM?'What your harness protects, in practice mode':'No harness. Nothing is protected.'}
let covDirty=0;function covSoon(){covDirty=1;clearTimeout(covT);covT=setTimeout(probe,700)}
async function probe(){if(booted<1||playing||fx||bending||job||WK)return covSoon();covDirty=0;const key=JSON.stringify(S.mods)+JSON.stringify(S.mine);if(key===covKey){$('cov').classList.remove('busy');return}const run=++covRun,at=busy,next={};$('cov').classList.add('busy');
 let mods;try{mods=await spec()}catch(e){$('cov').classList.remove('busy');covT=setTimeout(probe,3000);return}
 for(const t of TG)for(const i of t.s){if(run!==covRun)return;if(at!==busy||playing||WK){$('cov').classList.remove('busy');return covSoon()}const s=SIG[i],r=await ask({do:'play',mods,pre:Array(PRE[i]||0).fill(s.s),step:s.s});if(r.error){covKey='';$('cov').classList.remove('busy');return covSoon()}next[i]=[...new Set(handled(s,r.rows||[]).map(x=>x.m))];covSay[i]=[...new Set((r.rows||[]).filter(x=>x.v==='say'||x.v==='tell').map(x=>x.m))]}
 if(run!==covRun)return;if(key!==JSON.stringify(S.mods)+JSON.stringify(S.mine))return covSoon();
 const was=covKey?Object.fromEntries(TG.map(t=>[t.id,count(t)])):null;cov=next;covKey=key;$('cov').classList.remove('busy');covDraw();
 if(was&&GHM){const ch=TG.filter(t=>count(t)!==was[t.id]);for(const t of ch){const c=count(t)>was[t.id]?'up':'down';t.b.classList.remove('up','down');void t.b.offsetWidth;t.b.classList.add(c)}
  if(ch.length){readUntil=0;const t=ch[0],up=count(t)>was[t.id];speak(`${up?'Safer':'Careful'}: ${t.full} ${was[t.id]} → ${count(t)} of ${t.s.length}${ch.length>1?`, and ${ch.length-1} more`:''}.`,3600);if(ac&&S.vol)osc('triangle',up?hz(24):hz(15),ac.currentTime,.3,.1,up?hz(31):hz(8))}}}
/* the thing at the end of the line, on the scope */
const P2={};function drawTarget(f){const t=tgOf(f.sig),x=Wd-24,y=Hd*.54,hurt=f.landed&&f.harm,safe=f.landed&&f.stop,z=1.35+(f.landed&&!calm?Math.max(0,.4-(f.t-(f.lt??=f.t)))*1.4:0);P2[t.id]??=new Path2D(t.d);
 g.save();g.translate(x+(hurt&&!calm&&f.t-f.lt<.5?Math.sin(f.t*70)*4:0),y);const c=hurt?'#ff4b3e':safe||f.landed?'#49e896':'#f6ecd8';g.fillStyle='#0d0d12';g.beginPath();g.arc(0,0,23,0,7);g.fill();g.strokeStyle=c;g.lineWidth=2.500;g.globalAlpha=f.landed?1:.55;g.beginPath();g.arc(0,0,22,0,7);g.stroke();
 g.scale(z,z);g.translate(-12,-12);g.lineWidth=1.7;g.lineJoin='round';g.stroke(P2[t.id]);if(hurt){g.strokeStyle='#fff';g.lineWidth=2;P2.cr??=new Path2D('M13 0l-4 8 5 3-5 5 4 8');g.stroke(P2.cr)}g.restore();
 g.globalAlpha=1;g.fillStyle=hurt?'#ff8a7a':'#f6ecd8';g.font='600 13px '+F;g.textAlign='right';g.fillText(f.landed?hurt?t.full+': hit':safe?t.full+': safe':'reached '+t.full:t.full,Wd-7,Hd-7)}
/* one thing at stake, danger by danger */
function target(t){sheet(t.full[0].toUpperCase()+t.full.slice(1),para(t.why),...t.s.map(i=>{const s=SIG[i],who=GHM?cov[i]||[]:[];return el('div',{className:'li'},el('b',{textContent:(who.length?'✓ ':'✕ ')+s.t}),el('small',{textContent:who.length?`${who.map(nameOf).join(', ')} ${who.length>1?'handle':'handles'} it.${PRE[i]?' Not the first time, but when it repeats.':''}`:s.harm+(GHM&&covSay[i]?.length?` ${covSay[i].map(nameOf).join(', ')} only ${covSay[i].length>1?'leave':'leaves'} a note. It still happens.`:' Nothing in your harness minds.')}),who.length?btn('Watch',()=>{shut();send(s)}):btn('Protect',async()=>{const pw=await power().catch(()=>null),c=goals.filter(([n,k])=>k===i&&P[n].st==='live'&&(!pw?.[n]||pw[n].d.includes(i))&&P[n].k!=='claude').map(x=>x[0]);if(!c.length){shut();return library()}fixes(s,c)},'go'))}),reach(0))}
function fixes(s,c){sheet(s.t,para(`${s.harm} These modules react to it. Pick one and watch.`),...[...new Set(c)].map(n=>el('div',{className:'li'},el('b',{style:`border-left:6px solid ${K[P[n].k][1]};padding-left:8px`,textContent:nameOf(n)}),el('small',{textContent:P[n].d}),btn('Add',async()=>{shut();if(!GHM){GHM=true;ab()}await add(n);await nap(500);send(s)},'go'))))}
/* how far a change reaches */
const reach=now=>el('div',{},h3('How far this reaches'),el('div',{className:'reach'},...[['Play','Practice. Nothing outside this page changes.'],['Run','A whole working day through your rack, here in the page. Free, and GHM stays as it is.'],['Save','Keep it in the toy, or make it GHM’s new default.']].map(([a,b],i)=>el('div',{className:i===now?'now':''},el('b',{textContent:a}),b))));
