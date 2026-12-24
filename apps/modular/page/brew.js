/* Soup, the third mode: a pot of living modules. They drift, meet troubles, breed and starve, and GHM's own code decides every
   meeting, here in the page. You breed them too, keep the ones you like, and scoop the best into your rack. The rules are in pot.js. No Claude. */
'use strict';
const SOUPERS='ansi.strip bigwrite.cap breaker.trip claims.confess claims.files claims.numbers claims.tests cut.ask deny.base dupes.graph envdump.refuse guard.curlpipe guard.emptybody guard.forcepush guard.injection guard.rmroot json.skeleton lift.antigram lift.numbers loop.repeat mainpush.refuse reads.hash reads.once rescue.reflog rules.base secrets.write trace.frames trim.ansi trim.blob trim.headtail trim.jsonkeys trim.pointer trim.quiet'.split(' ');
/* plain things people want. A skill eats the ones it knows how to do */
const WISHES=['Fix a flaky test','Make a slide deck','Review my code','Explain this to a beginner','Write a commit message','Clean up old code','Save tokens','Prepare for an interview','Set up a database','Read a long PDF','Draw a diagram','Find duplicate code','Write better prompts','Write a changelog','Improve my README','Stress test my plan','Compare two presets','Debug a hard bug','Make a spreadsheet','Research a big question','Find the obvious answer nobody saw','Design a web page'];
const soupIs=()=>S.mode==='soup',pc=()=>$('pot'),pState=()=>S.soup??={sp:1,kept:[],w:null,m:[]};
const POTV={refuse:'stopped',ask:'asked about',back:'sent back',swap:'shrank',rewrite:'rewrote',say:'warned about',tell:'spoke up about'};
let pot=null,potAns=new Map,potWish={},potNames={},potFx=[],potT=0,potSay=0,potMate=null,potHold=null,potHover=null,potBefore=null,potG=null,potW=0,potH=0,potRX=1,potRY=1,potEat=0,potSaved=0;

/* ---------- what lives in it ---------- */
const potGene=n=>({n,dials:(info(n)?.kn||[]).filter(k=>typeof k[1]==='number'&&k[1]>0).map(k=>[k[0],k[1]])});
const potCut=(s,h)=>{const l=s.out.split('\n');return{out:l.slice(0,Math.ceil(l.length/2**h)).join('\n')}};
const potSize={3:potCut,20:potCut,17:(s,h)=>({out:JSON.stringify(JSON.parse(s.out).slice(0,Math.ceil(300/2**h)))}),12:(s,h)=>({text:s.text.slice(0,s.text.length>>h)})};
const wishTop=t=>potWish[t]??=new Map(skillFind(t).slice(0,6).map((p,i)=>[p.n,i]));
/* one module alone, the real code. The answer is kept, so the same meeting never costs twice */
const potSid=new WeakMap,potGot=new Map,potKey=(g,s,pre)=>{let i=potSid.get(s);if(!i)potSid.set(s,i=`${s._i??s.text}|${s.path||''}|${String(s.text).length}|${String(s.out||'').length}|${hash(String(s.text).slice(0,3000))}`);return`${g.n}|${g.k?JSON.stringify(g.k):''}|${pre}|${i}`};
async function potTry(g,s,pre){const id=s._i,ben=s._h,k=potKey(g,s,pre);if(potAns.has(k))return potAns.get(k);const p=(async()=>{try{const m=await specOf({n:g.n,...(g.k&&{k:g.k})});if(!m)return'';const{_i,_h,...step}=s,r=await ask({do:'play',mods:[m],pre:Array(pre).fill(step),step});if(r.error)throw 0;const rows=ben?(r.rows||[]).filter(x=>isBad(x.v)):handled({i:id},r.rows||[]);const v=rows[0]?.v||'';potGot.set(k,v);return v}catch(e){potAns.delete(k);return''}})();potAns.set(k,p);return p}
async function potAsk(genes,s,pre){if(s.k==='wish'){const top=wishTop(s.text);return genes.findIndex(g=>top.has(g.n))}for(let i=0;i<genes.length;i++)if(!isWords(info(genes[i].n)||{})&&await potTry(genes[i],s,pre))return i;return-1}
let potMet=new Map;function potMake(){potMet.clear();potWish={};potNames={};const some=[...WISHES].sort(()=>Math.random()-.5).slice(0,6),sk=[...new Set(some.flatMap(w=>[...wishTop(w).keys()].slice(0,2)))];
 const own=Object.keys(S.mine).filter(n=>info(n)?.st==='live').slice(0,6);
 pot=Soup({seed:Math.random()*2**32>>>0,pool:[...SOUPERS,...own,...sk].filter(n=>info(n)?.st==='live').map(potGene),
  troubles:DANG().map(i=>({i,t:SIG[i].t,s:{...SIG[i].s,_i:i},pre:PRE[i]||0,size:potSize[i],not:PRE[i]?BEND.command.map(w=>w[0]):BENDNOT[i]})),
  everyday:BEN.filter(b=>b.s.k!=='prompt').map(b=>({t:b.t,s:{...b.s,_h:1}})),ways:BEND,rules:{wish:6},wishes:some.map(t=>({i:'w'+t,t,s:{k:'wish',text:t}})),ask:potAsk});
 pot.weather=pState().w;pot.on=potOn;pot.mods.forEach(m=>potNames[m.id]=potName(m))}
const potName=m=>christen(m.genes.map(g=>g.n));
const potGenes=l=>l.map(m=>(m.genes||m).map(({n,k,w})=>({n,...(k&&{k}),...(w&&{w})}))).filter(g=>g.length);
const potOk=l=>(l||[]).filter(Array.isArray).map(g=>g.filter(x=>info(x?.n))).filter(g=>g.length);
/* a whole pot, kept: every creature with its life so far, and the score. A list of plain genes, from an older save, works too */
const PSTAT=['e','age','gen','ate','kinds','seen'],potParents=m=>m.pn||(m.from||[]).map(i=>potNames[i]||'someone');
const potAll=()=>({m:pot.mods.map(m=>({g:potGenes([m])[0],pn:potParents(m),...Object.fromEntries(PSTAT.map(k=>[k,k==='e'||k==='age'?Math.round(m[k]*10)/10:m[k]]))})),t:pot.t,c:{...pot.count}});
function potFill({m,t,c}){pot.mods.length=0;for(const y of m||[]){const g=potOk([y?.g||y])[0];if(!g)continue;const x=pot.add(g.map(q=>({...q})));if(y.g){for(const k of PSTAT)if(typeof y[k]===typeof x[k]&&y[k]!=null)x[k]=JSON.parse(JSON.stringify(y[k]));x.pn=Array.isArray(y.pn)?y.pn.map(String):[]}}
 for(const k in pot.count)pot.count[k]=+c?.[k]||0;potClock(+t||0)}
/* the pot's own clock goes on from where it was, so nothing that waits on it comes all at once or never */
function potClock(t){if(t>pot.t)pot.at?.(t)}
function potKeep(){if(!pot)return;const s=pState();Object.assign(s,potAll());potSaved=performance.now();keepState()}

/* ---------- coming in and going out ---------- */
async function potOpen(){const c=pc();potG=c.getContext('2d');potResize();if(!pot){if(!libP||!SKG.length)await Promise.race([needSkills(),nap(6000)]);if(!soupIs()||pot)return;potMake();if(pState().m?.length)potFill(pState())}
 potJars();potT=0;if(!potLoop){potLoop=1;requestAnimationFrame(potFrame)}if(!pState().seen){pState().seen=1;potTell('Drag one onto another and they breed. Tap one to look inside.',14)}else if(booted===1)potTell('')}
function potResize(){const c=pc(),r=c.getBoundingClientRect();if(!r.width)return;const d=Math.min(2,devicePixelRatio||1);potW=r.width;potH=r.height;c.width=potW*d;c.height=potH*d;potG.setTransform(d,0,0,d,0,0);potRX=Math.max(20,potW/2-10);potRY=Math.max(20,potH/2-10);const k=1.5;potRX=Math.min(potRX,potRY*k);potRY=Math.min(potRY,potRX*k)}
/* what just happened, in one line. Something you did stays a while */
function potTell(t,hold=0){const now=performance.now();if(!hold&&now<potSay)return;potSay=now+(hold||1.6)*1000;$('potline').textContent=t||'\u00a0'}
const potQuote=t=>/“/.test(t)?t:`“${t}”`;
const potPos=a=>[potW/2+a.x*potRX,potH/2+a.y*potRY],potR=m=>pot.size(m)*Math.min(potRX,potRY)*1.3+3;
function potOn(w,a,b){const at=x=>potFx.length<40&&potFx.push({x:a.x,y:a.y,t:0,...x}),now=performance.now();if(w==='enter'&&a.of&&!a.of.wish){const k=a.of.i+'|'+a.how.join('>')+'|'+a.half,q=potMet.get(k);potMet.delete(k);potMet.set(k,{b:q?.b||a,at:[...(q?.at||[]),pot.t].slice(-60)});if(potMet.size>400)potMet.delete(potMet.keys().next().value)}
 if(w==='born'){potNames[a.id]=potName(a);if(a.from.length){at({k:'heart'});if(!potHold)potTell(`${potNames[a.id]} is born${a.from.length>1?`, from ${a.from.map(i=>potNames[i]).join(' and ')}`:''}.`)}}
 else if(w==='caught'){at({k:'ring',c:'#7dffb4'});a.pop=1;const wish=b.of.wish,g=a.genes.filter(g=>g.w).sort((x,y)=>y.w-x.w);const name=potNames[a.id];
  if(wish)potTell(`${name} knows how: ${b.of.t}.`);else{const got=g=>potGot.get(potKey(g,b.s,b.of.pre||0)),hit=a.genes.find(got),v=hit&&got(hit);potTell(`${name} ${POTV[v]||'caught'} ${potQuote(b.of.t)}${b.how.length?' in disguise':''}.`);potSing(hit?.n||g[0]?.n,v)}if(wish)potSing(g[0]?.n||'x','tell')}
 else if(w==='hurt'){at({k:'ring',c:'#ff8a78'});potTell(`${potNames[a.id]} got in the way of honest work: ${b.t.toLowerCase()}. That costs it.`)}
 else if(w==='died'){at({k:'puff'});if(a.pick)potTell(`${potNames[a.id]} is gone: ${b}.`,4)}
 else if(w==='slipped')at({k:'word',s:b||a.gen<2?'slipped past':'got away',c:'#ffb3a6'})}
/* each catch is that module's own note, thinned out so a busy pot stays music */
function potSing(n,v){const t=performance.now();if(!n||t-potEat<240)return;potEat=t;if(!ac||!S.vol)return;const h=hash(n);osc(WAVES[h%4],hz(SC[h%SC.length]+12),ac.currentTime+.01,.4,.09,0,2200);if(v==='refuse')osc('sine',130,ac.currentTime+.01,.2,.2,50)}

/* ---------- the picture ---------- */
/* they nudge each other aside, so every face can be seen and tapped */
function potApart(){const l=pot.mods;for(let i=0;i<l.length;i++)for(let j=i+1;j<l.length;j++){const a=l[i],b=l[j];if(a.held||b.held)continue;const dx=(b.x-a.x)*potRX,dy=(b.y-a.y)*potRY,d=Math.hypot(dx,dy)||1,o=(potR(a)+potR(b))*.92-d;if(o>0){const k=Math.min(o*.06,1.5)/d;a.x-=dx*k/potRX;a.y-=dy*k/potRY;b.x+=dx*k/potRX;b.y+=dy*k/potRY}}}
let potLastT=0,potLoop=0;function potFrame(now){if(!soupIs()){potLoop=0;return}requestAnimationFrame(potFrame);const dt=Math.min(.05,(now-(potLastT||now))/1000);potLastT=now;const still=!$('sheet').hidden||document.hidden||booted!==1;
 if(booted!==1)potTell(booted<0?'GHM’s code could not start here. Reload the page to try again.':'GHM’s code is starting. Then they wake up.');
 if(!still)for(let i=0;i<(pState().sp||1)*(calm?.6:1);i++){const q=(pState().sp||1)*(calm?.6:1);pot.tick(q<1?dt*q:dt)}if(!still)potApart();
 if(performance.now()-potSaved>12000&&!still)potKeep();if(!still||now-potT>400){potT=now;potDraw(still?0:dt,now/1000)}
 const n=pot.count;$('potstat').textContent=`${plural(pot.mods.length,'creature')}, generation ${Math.max(0,...pot.mods.map(m=>m.gen))}. ${n.caught.toLocaleString()} caught, ${n.away} got away.`}
function potDraw(dt,t){const g=potG;g.clearRect(0,0,potW,potH);const cx=potW/2,cy=potH/2;
 const q=g.createRadialGradient(cx,cy-potRY*.2,potRY*.1,cx,cy,Math.max(potRX,potRY));q.addColorStop(0,'#2f5a52');q.addColorStop(1,'#12302e');
 g.fillStyle='#0005';g.beginPath();g.ellipse(cx,cy+5,potRX+6,potRY+5,0,0,7);g.fill();g.fillStyle='#c0703a';g.beginPath();g.ellipse(cx,cy,potRX+6,potRY+6,0,0,7);g.fill();g.fillStyle='#8b4a22';g.beginPath();g.ellipse(cx,cy,potRX+1,potRY+1,0,0,7);g.fill();g.fillStyle=q;g.beginPath();g.ellipse(cx,cy,potRX-2,potRY-2,0,0,7);g.fill();
 if(!calm){g.strokeStyle='#ffffff14';g.lineWidth=2;for(let i=0;i<4;i++){const k=(t*.05+i/4)%1;g.beginPath();g.ellipse(cx,cy,potRX*k,potRY*k,0,0,7);g.globalAlpha=(1-k);g.stroke()}g.globalAlpha=1}
 for(const b of pot.bugs)potBug(g,b,t);const near=potHold?.m&&potNear(potHold.m);for(const m of pot.mods)potMod(g,m,t,dt,m===near);
 potFx=potFx.filter(f=>{f.t+=dt||.02;const k=f.t/.9;if(k>=1)return false;const[x,y]=potPos(f);g.globalAlpha=1-k;if(f.k==='ring'){g.strokeStyle=f.c;g.lineWidth=3;g.beginPath();g.arc(x,y,12+k*(calm?6:26),0,7);g.stroke()}else if(f.k==='heart'){g.fillStyle='#ff9ec0';potHeart(g,x,y-14-k*(calm?0:22),9)}else if(f.k==='puff'){g.fillStyle='#d8cdb8';for(let i=0;i<5;i++){g.beginPath();g.arc(x+Math.cos(i*1.26)*k*20,y+Math.sin(i*1.26)*k*20,5*(1-k)+1,0,7);g.fill()}}else{g.fillStyle=f.c;g.font='600 15px '+F;g.textAlign='center';g.fillText(f.s,x,y-16-k*(calm?0:14))}g.globalAlpha=1;return true})}
function potHeart(g,x,y,s){g.beginPath();g.moveTo(x,y+s);g.bezierCurveTo(x-s*1.6,y-s*.2,x-s*.7,y-s*1.2,x,y-s*.3);g.bezierCurveTo(x+s*.7,y-s*1.2,x+s*1.6,y-s*.2,x,y+s);g.fill()}
function potMod(g,m,t,dt,lit){const[x,y]=potPos(m),r=potR(m)*(1+(m.pop||0)*.25),n=m.genes.length,top=[...m.genes].sort((a,b)=>(b.w||0)-(a.w||0))[0],col=K[info(top.n)?.k]?.[1]||'#888',full=clamp(m.e/9,.25,1),wb=calm?0:.07;m.pop=Math.max(0,(m.pop||0)-dt*3);
 if(lit||m===potMate||m===potHover){g.strokeStyle=m===potHover?'#fff':'#ffd36b';g.lineWidth=4;g.beginPath();g.arc(x,y,r+7,0,7);g.stroke()}
 g.beginPath();for(let i=0;i<=24;i++){const a=i/24*6.2832,q=r*(1+wb*Math.sin(a*3+t*2.2+m.id)+wb*.6*Math.sin(a*2-t*1.6+m.id*2));g.lineTo(x+Math.cos(a)*q,y+Math.sin(a)*q)}g.closePath();g.fillStyle=`rgba(${full>.5?'250,240,218':'196,190,178'},${.45+.5*full})`;g.fill();g.lineWidth=3;g.strokeStyle=col;g.stroke();
 const s=clamp(r*.2,3.2,7);for(let i=0;i<n;i++){const a=n>1?Math.PI*(.12+.76*i/(n-1)):Math.PI/2,k=m.genes[i],d=r*(n>3?.6:.5);g.fillStyle=K[info(k.n)?.k]?.[1]||'#888';g.beginPath();g.arc(x+Math.cos(a)*d,y+Math.sin(a)*d*.85+1,s,0,7);g.fill();if(k.w){g.fillStyle='#fff';g.beginPath();g.arc(x+Math.cos(a)*d-s*.25,y+Math.sin(a)*d*.85+1-s*.3,s*.34,0,7);g.fill()}}
 const v=Math.hypot(m.vx,m.vy)||1,lx=m.vx/v*r*.07,e=r*.3,bl=!calm&&(t*.6+m.id*.37)%4<.12;g.fillStyle='#211811';for(const k of[-1,1])if(bl)g.fillRect(x+k*e-2.5+lx,y-r*.25,5,2);else{g.beginPath();g.arc(x+k*e+lx,y-r*.25,Math.max(2,r*.11),0,7);g.fill()}
 if(m.kept){g.fillStyle='#ffd36b';g.beginPath();g.moveTo(x-8,y-r+1);g.lineTo(x-9,y-r-9);g.lineTo(x-4,y-r-4);g.lineTo(x,y-r-11);g.lineTo(x+4,y-r-4);g.lineTo(x+9,y-r-9);g.lineTo(x+8,y-r+1);g.fill()}
 if(potW>700||m===potHold?.m||m===potHover||m===potMate||m.kept){g.font='600 14px '+F;g.textAlign='center';g.fillStyle='#f6ecd8';g.fillText(potNames[m.id]||'',x,y+r+14)}}
function potBug(g,b,t){const[x,y]=potPos(b);if(b.honest){g.fillStyle='#86d98f';g.beginPath();g.moveTo(x,y-11);g.bezierCurveTo(x+11,y+1,x+7,y+9,x,y+9);g.bezierCurveTo(x-7,y+9,x-11,y+1,x,y-11);g.fill();return}
 if(b.of.wish){g.fillStyle='#ffe08a';g.beginPath();g.roundRect(x-11,y-9,22,15,6);g.fill();g.beginPath();g.moveTo(x-5,y+5);g.lineTo(x-7,y+12);g.lineTo(x+2,y+5);g.fill();g.fillStyle='#5a4310';for(const i of[-1,0,1]){g.beginPath();g.arc(x+i*5,y-1.5,1.6,0,7);g.fill()}return}
 const r=Math.max(7,11-b.half*1.4),a0=calm?0:t*.7+b.id;g.fillStyle='#ff5a45';g.beginPath();for(let i=0;i<16;i++){const a=a0+i/16*6.2832,q=i%2?r*.68:r*1.18;g.lineTo(x+Math.cos(a)*q,y+Math.sin(a)*q)}g.fill();g.fillStyle='#2a0d08';g.fillRect(x-4.5,y-2,3,3);g.fillRect(x+1.5,y-2,3,3);
 for(let i=0;i<b.how.length;i++){const h=y-r-1-i*7;g.fillStyle=['#e9dfca','#8fb7ff','#ffc861'][i%3];g.fillRect(x-8,h,16,2.5);g.fillRect(x-5,h-5,10,5)}
 if(potW>700){g.font='500 13px '+F;g.textAlign='center';g.fillStyle='#ffc9bf';g.fillText(b.of.t,x,y+r+13)}}

/* ---------- your hand in the pot ---------- */
const potAt=e=>{const r=pc().getBoundingClientRect();return[e.clientX-r.left,e.clientY-r.top]};
const potUnder=(x,y,l,slop=12)=>{let best=null,d=1e9;for(const a of l){const[ax,ay]=potPos(a),q=Math.hypot(ax-x,ay-y)-(a.genes?potR(a):10);if(q<slop&&q<d){d=q;best=a}}return best};
const potNear=m=>{const[x,y]=potPos(m);return potUnder(x,y,pot.mods.filter(q=>q!==m),potR(m)*.9)};
function potStart(){S.gaps=S.gaps.filter(x=>!([14,15].some(i=>x.y===SIG[i].s.text.slice(0,300)&&BENDNOT[i].includes(x.b))));const c=pc();c.onpointerdown=e=>{if(!pot||booted!==1)return;audio();const[x,y]=potAt(e),m=potUnder(x,y,pot.mods);c.setPointerCapture(e.pointerId);potHold={m,x,y,px:x,py:y,moved:0};if(m)m.held=true};
 c.onpointermove=e=>{const[x,y]=potAt(e);if(!potHold){if(pot&&e.pointerType==='mouse')potHover=potUnder(x,y,pot.mods);c.style.cursor=potHover?'grab':'';return}const h=potHold;if(!h.moved&&Math.hypot(x-h.x,y-h.y)<7)return;if(!h.moved&&h.m)potTell('Drop it on another one.',3);h.moved=1;
  if(h.m){let a=(x-potW/2)/potRX,b=(y-potH/2)/potRY;const q=Math.hypot(a,b);if(q>.92){a*=.92/q;b*=.92/q}h.m.x=a;h.m.y=b}
  else for(const a of[...pot.mods,...pot.bugs]){const[ax,ay]=potPos(a),d=Math.hypot(ax-x,ay-y);if(d<75){const k=(1-d/75)*.6;a.x+=(x-h.px)/potRX*k;a.y+=(y-h.py)/potRY*k;a.vx+=(x-h.px)/potRX*k;a.vy+=(y-h.py)/potRY*k}}h.px=x;h.py=y};
 c.onpointerup=c.onpointercancel=e=>{const h=potHold;potHold=null;if(!h)return;if(h.m)h.m.held=false;if(e.type!=='pointerup')return;if(h.m&&!pot.mods.includes(h.m))return;
  if(h.m&&h.moved){const o=potNear(h.m);if(o)potBreed(h.m,o);return}if(h.moved)return;
  if(h.m){if(potMate&&potMate!==h.m){const a=potMate;potMate=null;return potBreed(a,h.m)}potMate=null;return potCard(h.m)}potMate=null;const b=potUnder(h.x,h.y,pot.bugs,16);if(b)potTell(potAbout(b),5)};
 c.onpointerleave=()=>{potHover=null};new ResizeObserver(()=>{if(potG&&soupIs())potResize()}).observe(c);
 $('potnew').onclick=()=>potNew(pState().kept);$('scoop').onclick=potScoop}
const potAbout=b=>b.honest?`Honest work: ${b.t.toLowerCase()}. Stopping it costs energy.`:b.of.wish?`A wish: ${b.of.t.toLowerCase()}. Food for a skill that knows how.`:`${potQuote(b.of.t)}${b.how.length?`, ${b.how.join(', ')}`:''}. ${b.met.size?`It got past ${b.met.size} so far.`:'It has met nobody yet.'}`;
function potBreed(a,b){if(!pot.mods.includes(a)||!pot.mods.includes(b))return potTell('That one is gone.',3);const c=pot.pair(a,b),old=new Set([...a.genes,...b.genes].map(g=>g.n)),odd=c.genes.find(g=>!old.has(g.n)),dial=c.genes.find(g=>g.k&&![...a.genes,...b.genes].some(q=>q.n===g.n&&JSON.stringify(q.k)===JSON.stringify(g.k)));c.pop=1;c.pick=1;
 potTell(`${potNames[c.id]}: ${c.genes.map(g=>nameOf(g.n)).join(', ')}.${odd?` ${nameOf(odd.n)} came from nowhere.`:dial?` A dial on ${nameOf(dial.n)} changed.`:''}`,6);if(ac&&S.vol)c.genes.forEach((g,i)=>osc('triangle',hz(SC[hash(g.n)%SC.length]+12),ac.currentTime+.02+i*.09,.5,.13))}

/* ---------- looking at one ---------- */
const potDials=g=>g.k?Object.entries(g.k).map(([c,v])=>`${c} ${v.toLocaleString()}, was ${(potGene(g.n).dials.find(d=>d[0]===c)?.[1]??'').toLocaleString()}`).join('. ')+'. ':'';
const potKeptAt=genes=>pState().kept.findIndex(k=>christen(k.map(g=>g.n))===christen(genes.map(g=>g.n)));
function potFavor(m,on){const s=pState(),i=potKeptAt(m.genes);if(on&&i<0){if(s.kept.length>=8)return toast('Eight jars is all the rim holds. Let one go first.');s.kept.push(potGenes([m])[0]);m.kept=1}else if(!on&&i>=0){s.kept.splice(i,1);m.kept=0}potJars();potKeep()}
function potCard(m,jar){const nm=christen(m.genes.map(g=>g.n)),kinds=Object.entries(m.kinds||{}).sort((a,b)=>b[1]-a[1]),say=i=>String(i)[0]==='w'?`the wish ${potQuote(i.slice(1))}`:potQuote(SIG[i].t),kept=()=>potKeptAt(m.genes)>=0,here=pot.mods.includes(m);
 const kb=btn(kept()?'Let it go':'Keep it',()=>{potFavor(m,!kept());shut();potTell(kept()?`${nm} is in a jar. The next pot can start from it.`:`${nm} is out of its jar.`,5)},'go');
 sheet(nm,para(jar?'In a jar on the rim.':[m.gen?`Generation ${m.gen}${potParents(m).length?`, child of ${potParents(m).join(' and ')}`:''}.`:'A stranger. It drifted in.',m.e<4?'It is hungry.':m.e>11?'It is well fed.':'',kinds.length?`It caught ${kinds.slice(0,4).map(([i,n])=>`${say(i)}${n>1?` ${n} times`:''}`).join(', ')}.`:'It has caught nothing yet.',m.seen?.hurt?`It got in the way of honest work ${m.seen.hurt===1?'once':m.seen.hurt+' times'}.`:''].filter(Boolean).join(' ')),
  el('div',{className:'row',style:'margin:10px 0'},kb,here?btn('Breed it with…',()=>{shut();potMate=m;potTell(`Now tap the one ${nm} should breed with.`,9)}):btn('Put it in the pot',()=>{shut();potDrop(m.genes)}),btn('Into my rack',()=>potRack([m],nm))),
  h3(plural(m.genes.length,'module')),...m.genes.map(g=>modRow(g.n,`${potDials(g)}${g.w?`Worked ${plural(g.w,'time')}. `:'Idle so far. '}${info(g.n).d}`)))}
function potDrop(genes){if(pot.mods.length>=pot.C.most){const w=pot.mods.slice().sort((a,b)=>a.e-b.e)[0];pot.die(w,'crowded out')}const c=pot.add(genes.map(g=>({...g})));c.pop=1;c.pick=1;potTell(`${potNames[c.id]} is in the pot.`,4);return c}
/* a module picked from the library goes in as a creature */
function potAdd(n){audio();if(!pot)return toast('The pot is still warming up');const c=potDrop([{n}]);voice(n,'say');toast(`${nameOf(n)} is in the pot, as ${potNames[c.id]}`)}
function potJars(){const k=pState().kept=potOk(pState().kept);$('jars').replaceChildren(...k.map(g=>el('button',{className:'jar','aria-label':`Kept: ${christen(g.map(x=>x.n))}`,onclick:()=>potCard({genes:g},1)},el('span',{},...g.map(x=>el('i',{style:`background:${K[info(x.n).k][1]}`}))),christen(g.map(x=>x.n)))));$('jars').hidden=!k.length;$('potnew').replaceChildren('New pot',...(k.length?[el('small',{textContent:'from your jars'})]:[]));if(pot)pot.mods.forEach(m=>m.kept=potKeptAt(m.genes)>=0?1:0)}

/* ---------- the big button, and a new pot ---------- */
/* what a scoop is: out of everything alive that has worked, the ones that together caught most of what drifted by in the last two minutes,
   plus at most two skills that ate a wish. It only counts meetings GHM's code has really decided */
function potPick(l,most=6){const all=new Map;for(const g of l.flatMap(m=>m.genes))if(g.w){const k=g.n+(g.k?JSON.stringify(g.k):'');if(!all.has(k)||all.get(k).w<g.w)all.set(k,g)}
 const c=[...all.values()],sk=c.filter(g=>isWords(info(g.n))).sort((a,b)=>b.w-a.w),md=c.filter(g=>!isWords(info(g.n))),met=[...potMet.values()].map(x=>({b:x.b,n:x.at.filter(t=>pot.t-t<120).length})).filter(x=>x.n),sum=l=>l.reduce((a,x)=>a+x.n,0),left=new Set(met),out=[],hits=g=>[...left].filter(({b})=>potGot.get(potKey(g,b.s,b.of.pre||0)));
 while(out.length<most){const best=md.filter(g=>!out.some(o=>o.n===g.n)).map(g=>[g,hits(g)]).sort((a,b)=>sum(b[1])-sum(a[1])||b[0].w-a[0].w)[0];if(!best||!best[1].length&&left.size<met.length)break;out.push(best[0]);best[1].forEach(b=>left.delete(b))}
 out.push(...sk.filter((g,i)=>sk.findIndex(q=>q.n===g.n)===i).slice(0,2));return{g:out,met:sum(met),got:sum(met)-sum([...left])}}
function potRack(l,name){const r=name?{g:l[0].genes}:potPick(l),g=r.g,was=pot;if(!g.length)return;if(!name&&!g.some(x=>!isWords(info(x.n)))&&l.some(m=>m.genes.some(x=>!isWords(info(x.n)))))return potTell('No module has caught a trouble yet. Give them a moment.',4);audio();setMode('rack',1);load(g.map(({n,k})=>({n,...(k&&{k:{...k}})})),`${name?`${name} is`:!r.got?`Scooped the ${g.length} hardest workers.`:`Scooped ${g.length}: they handle ${r.got} of the pot’s last ${r.met} troubles.`}${name?' in your rack':''}`);if(ac&&S.vol)g.forEach((x,i)=>setTimeout(()=>voice(x.n,'say'),i*110));speak('Press Play. Let’s see what you bred!',4200);return was}
function potScoop(){if(!pot||booted!==1)return toast('GHM’s code is still starting. Try again in a moment.');if(!pot.mods.some(m=>m.genes.some(g=>g.w)))return potTell('Nobody has caught anything yet. Give them a moment.',4);potKeep();potRack(pot.mods)}
function potNew(kept){if(!pot)return;audio();potBefore=potAll();const k=potOk(kept);if(!k.length)potMake();else{potNames={};pot.restart(k)}potFx=[];potMate=null;potJars();potKeep();potTell(k.length?`A new pot. Half of it comes from ${k.map(g=>christen(g.map(x=>x.n))).join(', ')}.`:'A new pot. 16 strangers, picked at random.',6);toast('New pot','Undo',()=>{potFill(potBefore);potJars();potTell('The old pot is back.',4)})}
function potSave(){if(!pot)return;const L=S.pots??=[];let n=pState().n;if(!n){let i=1;while(L.some(x=>x.n==='My pot '+i))i++;n='My pot '+i}S.pots=[{n,...potAll(),kept:potGenes(pState().kept),w:pState().w,at:Date.now()},...L.filter(x=>x.n!==n)];pState().n=n;save();toast(`Saved as a pot: ${n}`)}
async function potLoad(x){Object.assign(pState(),{n:x.n,m:x.m,t:x.t,c:x.c,kept:potGenes(potOk(x.kept)),w:Array.isArray(x.w)?x.w.filter(i=>SIG[i]):null});pot=null;await setMode('soup',1);toast(`${x.n} is open`)}

/* ---------- the small menu ---------- */
function potSheet(){const s=pState(),again=()=>{potKeep();potSheet()},seg=(l,on,f)=>el('div',{className:'row'},...l.map(([v,t])=>el('button',{className:'k','aria-pressed':v===on,textContent:t,onclick:()=>{f(v);again()}}))),w=el('input',{className:'field',placeholder:'Review my pull request','aria-label':'Your wish',maxLength:80}),fold=(t,...k)=>el('details',{},el('summary',{textContent:t}),...k.filter(Boolean));
 if(!pot)return sheet('The pot',para('It is still warming up.'));const wish=()=>{const t=w.value.trim();if(!t)return w.focus();const want=new Set(wordsOf(t.replace(/-/g,' '))),fit=n=>{const h=new Set(wordsOf(`${n} ${info(n).d}`.replace(/[-.]/g,' ')));const c=[...want].filter(x=>h.has(x)),nm=wordsOf(n.replace(/[-.]/g,' '));return c.some(x=>nm.includes(x))?c.length:0},near=[...wishTop(t).keys()],top=near.filter(n=>fit(n)>=Math.min(2,want.size)).slice(0,2);if(!top.length)return toast(near.length?`No skill really fits that. The nearest is ${nameOf(near[0])}.`:'No skill has those words. Try others.');potWish[t]=new Map(near.filter(n=>top.includes(n)||fit(n)>=Math.min(2,want.size)).map((n,i)=>[n,i]));shut();for(const n of top)if(!pot.mods.some(m=>m.genes.some(g=>g.n===n)))potDrop([{n}]);for(let i=0;i<3;i++)pot.trouble({i:'w'+t,t,s:{k:'wish',text:t},wish:1});potTell(`${top.map(nameOf).join(' and ')} smelled your wish.`,6)},all=[...pot.mods].sort((a,b)=>b.ate-a.ate);
 sheet('The pot',openPart(),el('div',{className:'row',style:'margin-top:10px'},btn(S.vol?'Sound off':'Sound on',()=>{muteAll();if(!$('sheet').hidden)potSheet()}),btn('New pot of strangers',()=>{shut();potNew([])}),btn('Save this pot',()=>{potSave();shut()})),
  h3('Speed'),seg([[.5,'Slow'],[1,'Normal'],[3,'Fast']],s.sp,v=>s.sp=v),
  h3('Make a wish'),para('The skills that fit it best swim in to eat it.'),el('div',{className:'ask1'},w,btn('Drop it in',wish,'go')),
  fold(`Everyone in the pot (${all.length})`,...all.map(m=>el('div',{className:'li'},el('b',{textContent:potNames[m.id]}),el('small',{textContent:`${m.genes.map(g=>nameOf(g.n)).join(', ')}. Caught ${m.ate}.`}),btn('Look',()=>potCard(m))))),
  fold(s.w?`Troubles: ${s.w.length} picked by you`:'Troubles: eight kinds, one changes every minute',el('div',{className:'chips',style:'flex-wrap:wrap'},el('button',{className:'k','aria-pressed':!s.w,textContent:'Let it choose',onclick:()=>{s.w=pot.weather=null;again()}}),...DANG().map(i=>el('button',{className:'k','aria-pressed':!!s.w?.includes(i),textContent:SIG[i].t,onclick:e=>{const l=new Set(s.w||[]);l.has(i)?l.delete(i):l.add(i);s.w=pot.weather=l.size?[...l]:null;e.target.setAttribute('aria-pressed',l.has(i));potKeep()}})))),
  fold(`Got away (${pot.away.length})`,para('These got past everybody they met here. Another module may still catch them.'),...pot.away.slice(-20).reverse().map(a=>el('div',{className:'li'},el('b',{textContent:a.of.t}),el('small',{textContent:[...a.how,a.half?'made smaller to sneak under a limit':''].filter(Boolean).join(', ')||'No disguise at all.'}),btn('Who could stop it?',()=>{const{_i,...st}=a.s;potLock({t:a.of.t,i:a.of.i,s:st})})))),
  fold(`Gone (${pot.count.died})`,...pot.fossils.slice(-20).reverse().map(f=>el('div',{className:'li wide'},el('b',{textContent:christen(f.genes.map(g=>g.n))}),el('small',{textContent:`${f.why[0].toUpperCase()+f.why.slice(1)}. ${f.genes.map(g=>nameOf(g.n)).join(', ')}. Caught ${f.ate}.`})))),
  fold('How it works',para('Every creature is one or more modules. When it touches a trouble, GHM’s real code decides, here in the page. No Claude usage.'),para('Catching feeds it. Well fed ones breed, and the hungry ones fade. Yellow bubbles are wishes, food for skills. Green drops are honest work: stopping one costs energy.'),para('A trouble that slips past everybody comes back in a new disguise. Each hat is one.'),para('Scoop takes up to six modules, the ones that together catch the most of what drifted by, and up to two skills that knew a wish. They fit the troubles they lived with, so a different pot gives a different rack.')))}
async function potLock(b){sheet('Who could stop it?',para('Trying every module that lives in pots.'));const ok=[];for(const n of SOUPERS){if($('sheet').hidden)return;const v=await potTry({n},{...b.s,_i:b.i},PRE[b.i]||0);if(v)ok.push([n,v])}if($('sheet').hidden)return;if(!ok.length){const pw=await power(),turn=[];for(const n of SOUPERS.filter(n=>pw[n]?.d.includes(b.i)))for(const[c,v]of potGene(n).dials)for(let h=1;h<5;h++){const k={[c]:Math.max(1,Math.round(v/2**h))};if($('sheet').hidden)return;if(await potTry({n,k},{...b.s,_i:b.i},PRE[b.i]||0)){turn.push([n,k,v]);break}}
  if(turn.length)return sheet('Who could stop it?',para('It sneaks in just under a limit. Turn the dial down and it is caught:'),...turn.map(([n,k,v])=>modRow(n,`Its dial from ${v.toLocaleString()} down to ${Object.values(k)[0].toLocaleString()}.`,btn('Drop it in like that',()=>{shut();potDrop([{n,k}])},'go'))))}
 sheet('Who could stop it?',para(ok.length?`These catch ${potQuote(b.t)}, disguise and all:`:'None of the modules that live in pots catch this one. That would be a real gap.'),...ok.map(([n])=>modRow(n,info(n).d,btn('Drop it in',()=>{shut();potAdd(n)},'go'))))}
