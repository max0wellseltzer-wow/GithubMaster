/* The parade: trouble rolls in one kind at a time, you pick the module that stops it, and GHM's own code is the judge.
   Your own rack waits, as it does for the repair jobs. */
'use strict';
let R=null;const shuf=a=>{a=a.slice();for(let i=a.length;i>1;){const j=Math.random()*i--|0;[a[i],a[j]]=[a[j],a[i]]}return a};
const TROUBLE=()=>TG.flatMap(t=>t.s).filter(i=>!PRE[i]);
/* words two texts share, so a wrong card never reads like a right one */
const words5=t=>new Set((t.toLowerCase().match(/[a-z]{4,}/g)||[]).map(w=>w.slice(0,5)).filter(w=>!/^(with|that|this|from|when|your|into|claud|file|befor|after|every|only|have|which|what|them|they|than|their|each|makes?|same)$/.test(w)));
const alikeTo=(a,b)=>{const x=words5(a);return[...words5(b)].some(w=>x.has(w))};
/* does this set of modules deal with that danger? asked of the real code, beside the rack */
async function stops(names,i){const mods=(await Promise.all(names.map(n=>specOf({n})))).filter(Boolean);if(!mods.length)return false;const r=await ask({do:'play',mods,pre:[],step:SIG[i].s});return !r.error&&handled(SIG[i],r.rows||[]).length>0}
function startParade(){if(booted!==1)return toast('GHM’s code is still starting. Try again in a moment.');if(playing){playing=false;playIcon()}keep??=JSON.parse(JSON.stringify(S.mods));job={t:'The parade',parade:1,i:-1,max:99,box:[],pads:[]};R={hearts:3,score:0,run:0,past:[],left:shuf(TROUBLE())};S.mods=[];past=[];GHM=true;ab();document.body.classList.add('parade');changed();shut();$('toast').textContent='';$('jobbar').hidden=false;panels();read('<b>Your own rack is waiting.</b> Pick a module and watch what it does to the trouble.');paradeNext()}
function paradeOff(){R=null;document.body.classList.remove('parade');$('jC')?.remove()}
const paradeHead=()=>$('jT').replaceChildren('The parade ',el('span',{className:'hearts','aria-label':`${R.hearts} lives left`,textContent:'♥'.repeat(R.hearts)+'♡'.repeat(3-R.hearts)}),el('span',{className:'pts',textContent:` ${R.score}`}),(b=>{b.className='k';b.style.cssText='float:right;color:var(--ink)';return b})(btn('Leave',endJob)));
const cardsBox=(...k)=>{let c=$('jC');if(!c){c=el('div',{id:'jC'});$('jobbar').append(c)}c.replaceChildren(...k);size();return c};
async function paradeNext(){const me=R;paradeHead();$('jS').textContent='Something is coming…';cardsBox();
 while(me.left.length){const i=me.left[0];if(me.past.length&&await stops(S.mods.map(m=>m.n),i)){if(me!==R)return;me.left.shift();me.past.push(i);continue}
  if(me!==R)return;let right=null;for(const n of shuf([...new Set(goals.filter(g=>g[1]===i&&P[g[0]].st==='live'&&P[g[0]].k!=='mine').map(g=>g[0]))]).filter(n=>!S.mods.some(m=>m.n===n)).slice(0,8)){if(await stops([n],i)){right=n;break}if(me!==R)return}
  if(me!==R)return;if(!right){me.left.shift();continue}
  const said=`${SIG[i].t} ${SIG[i].harm} ${nameOf(right)} ${P[right].d}`,wrong=[];for(const n of shuf(START.concat(goals.map(g=>g[0]))).filter(n=>P[n]?.st==='live'&&n!==right&&P[n].k!==P[right].k&&!goals.some(g=>g[0]===n&&g[1]===i)&&!alikeTo(said,`${nameOf(n)} ${P[n].d}`)&&!S.mods.some(m=>m.n===n))){if(wrong.length===2)break;if(!wrong.includes(n)&&!await stops([n],i))wrong.push(n);if(me!==R)return}
  me.now=i;me.right=right;$('jS').textContent=`“${SIG[i].t}” is coming. Which module stops it?`;
  cardsBox(...shuf([right,...wrong]).map(n=>{const b=el('button',{onclick:()=>paradePick(n)},el('b',{textContent:nameOf(n)}),el('span',{textContent:P[n].d}));b.dataset.n=n;b.style.setProperty('--c',K[P[n].k][1]);return b}));return}
 paradeOver(true)}
async function paradePick(n){const me=R;if(!me||me.now==null)return;const i=me.now;me.now=null;for(const b of $('jC').children){b.disabled=true;b.classList.toggle('picked',b.dataset.n===n)}
 S.mods.push({n});changed();$('jS').textContent='Here it comes.';const hold=async j=>{specKey=null;const rows=await send(SIG[j],{dur:calm?.5:.9});return rows?handled(SIG[j],rows).length>0:null};
 for(const j of shuf(me.past).slice(0,1)){const k=await hold(j);if(me!==R)return;if(k)me.score+=2}
 const ok=await hold(i);if(me!==R)return;me.left.shift();
 if(ok){me.run++;me.score+=10*Math.min(me.run,5);me.past.push(i);if(ac&&S.vol)[0,4,7,12].forEach((x,q)=>osc('triangle',hz(x+24),ac.currentTime+q*.07,.35,.12));speak(me.run>2?`${me.run} in a row!`:'Stopped!',1800)}
 else{me.run=0;me.hearts--;if(me.left.length)me.left.push(i);speak(`${nameOf(me.right)} would have stopped it.`,3200)}
 paradeHead();$('jS').textContent=ok?`Stopped. ${me.past.length} kind${me.past.length>1?'s':''} of trouble so far.`:`It got through. ${nameOf(me.right)} would have stopped it.`;await nap(ok?1100:2600);if(me!==R)return;me.hearts?paradeNext():paradeOver(false)}
function paradeOver(won){const rec=R.score>(S.best||0);if(rec)S.best=R.score;save();paradeHead();$('jS').textContent=(won?`You stopped the whole parade: ${R.score} points.`:`The parade got through: ${R.score} points.`)+(rec?' A new best.':` Your best is ${S.best||0}.`);
 const c=(t,d,f)=>el('button',{onclick:f},el('b',{textContent:t}),el('span',{textContent:d}));cardsBox(c('Play again','A new parade, in a new order.',()=>{paradeOff();startParade()}),S.mods.length?c('Keep this rack','Swap it in for your own. Undo brings yours back.',()=>{const m=S.mods.map(m=>m.n);endJob();load(m,'The parade’s rack is in')}):null,c('Leave','Back to your own rack.',endJob))}
/* Follow the signal: the rack moves along and lifts each module as the signal is inside it */
let rode=null;function ride(n){peek(n);rode?.classList.remove('ride');rode=document.querySelector(`.mod[data-n="${CSS.escape(n)}"]`);rode?.classList.add('ride');const r=rode;setTimeout(()=>{r?.classList.remove('ride')},900)}
/* modules side by side at the same moment ring together */
const chordOf=(m,k)=>{const L=S.mods.filter(x=>hears(x).includes(k)&&!x.off?.includes(k)),i=L.indexOf(m);return i<0?[]:[L[i-1],L[i+1]].filter(Boolean)};
function chord(m,k){if(!ac||!S.vol)return;const h=hash(m.n)%7;chordOf(m,k).forEach((x,q)=>osc('triangle',hz(MIN[(h+2+q*2)%7]+12),ac.currentTime+.05+q*.04,.8,.09,0,2400))}
