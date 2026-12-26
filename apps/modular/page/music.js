/* The rack is the band: every module in it plays its own part, shaped by its own dial. Pull its cables and it falls silent. */
const ROLE={guards:'beat',limit:'bass',shrink:'acid',checks:'chord',find:'arp',remember:'pad',guide:'lead',test:'bell',watch:'hat',reflex:'zap'},ROLES=['arp','bell','bass','lead','hat','chord','zap','acid'];
const ROLET={beat:'drums',bass:'bass',acid:'acid line',chord:'chords',arp:'arpeggio',pad:'long pad',lead:'melody',bell:'bells',hat:'hi-hat',zap:'zaps'};
const roleOf=n=>ROLE[info(n).k]||ROLES[hash(n)%ROLES.length];
const CH=[[0,3,7],[-4,0,3],[3,7,10],[-2,2,5]],MIN=[0,2,3,5,7,8,10,12,14,15];
const euclid=(k,n,r,i)=>((i+r)%n*k)%n<k;
const dialOf=m=>{const p=info(m.n),k=p.st==='live'&&p.kn[0];return k?clamp(scale(k[1]).from(m.k?.[k[0]]??k[1]),0,1):m.v??.5};
const heard=m=>{const j=info(m.n).j;return!j.length||j.some(k=>!m.off?.includes(k))};
let mStep=0,mNext=0,mTimer=0;const solo={};
function band(m,nth,s,t,gn){const h=hash(m.n),x=dialOf(m),r=roleOf(m.n),bar=(s>>4)%4,i=s%16,c=CH[bar],cut=300*Math.pow(18,x),len=15/S.tempo;let hit=0;
 const on=()=>hit=1;
 if(r==='beat'){const v=nth%4,base=120+x*120;
  if(v===0&&(i%4===0||i===14&&bar===3)){osc('sine',base+30,t,.26,.75*gn,40,900);on()}
  else if(v===1&&(i===4||i===12||bar===3&&i===15)){hiss(t,.12+x*.16,.42*gn,1500+x*1500,.8);osc('triangle',base+80,t,.1,.25*gn,120);on()}
  else if(v===2&&i%2===0){hiss(t,i%4===2?.09:.03,.2*gn,7500,2);on()}
  else if(v===3&&euclid(3+h%3,16,h%7,i)){osc('sine',base*(1+(i%3)*.4),t,.18,.35*gn,base*.6,2000);on()}}
 else if(r==='bass'){if(euclid(5+h%4,16,h%5,i)||i===0){const n=c[0]-24+(i%8===6?12:0)+(nth%2?12:0);osc('sawtooth',hz(n),t,len*1.7,.3*gn,0,cut*.8);osc('square',hz(n-0),t,len*1.7,.12*gn,0,cut*.5);on()}}
 else if(r==='acid'){if(euclid(9+h%4,16,h%6,i)){const n=c[(i*5+h)%3]-12+((h>>i)&1?12:0);osc('sawtooth',hz(n),t,len*1.2,.17*gn,((h>>(i+3))&1)?hz(n+5):0,cut*2.4);on()}}
 else if(r==='chord'){if(i===0||i===6||i===12&&(h&1)){c.forEach((n,q)=>osc('sawtooth',hz(n+12)*(1+q*.002),t,len*(3+x*5),.075*gn,0,cut));on()}}
 else if(r==='arp'){if(i%2===(nth%2)||h&4){osc('square',hz(c[i%3]+12+(i%8>3?12:0)),t,len*.9,.075*gn,0,cut*1.5);on()}}
 else if(r==='pad'){if(i===0){c.forEach(n=>{osc('triangle',hz(n),t,len*15,.11*gn,0,cut*2);osc('sawtooth',hz(n)*1.005,t,len*15,.035*gn,0,cut)});on()}}
 else if(r==='lead'){const q=(s%64);if(euclid(6+h%3,16,(h>>4)%16,i)&&!(bar===1&&i>9)){const n=MIN[(hash(m.n+(q%32)))%MIN.length]+12;osc('sawtooth',hz(n),t,len*2.2,.12*gn,0,cut*1.8);osc('square',hz(n)*1.004,t,len*2.2,.05*gn,0,cut);on()}}
 else if(r==='bell'){if(euclid(3+h%3,16,h%9,i)){osc('sine',hz(c[(i+h)%3]+24),t,.5+x,.13*gn);osc('sine',hz(c[(i+h)%3]+24)*2.76,t,.25,.05*gn);on()}}
 else if(r==='hat'){if(i%2||h&2&&i%4===2){hiss(t,.03+x*.1,.17*gn,8500,2);on()}}
 else if(i===7||i===15&&bar%2){osc('square',hz(36+x*12),t,.16,.09*gn,hz(0),5000);on()}
 return hit}
function musicTick(){if(!playing||!ac){clearInterval(mTimer);mTimer=0;return}const len=15/S.tempo;if(mNext<ac.currentTime)mNext=ac.currentTime+.05;
 while(mNext<ac.currentTime+.14){const t=mNext,s=mStep++,live=S.mods.filter(heard),gn=Math.min(1,1.9/Math.sqrt(live.length+1)),cnt={};
  if(S.vol){if(!GHM){if(s%8===0){osc('sawtooth',55,t,len*7,.25,51,500);osc('sawtooth',58.5,t,len*7,.2,54,420);hiss(t,len*6,.06,900,.6)}}
   else for(const m of live){const r=roleOf(m.n),nth=cnt[r]=(cnt[r]??-1)+1,b=solo[m.id]>performance.now()?1.7:1;const k=homeOf(m);det=sourAt(k)?1+.045*Math.sin(s*1.7+k):1;let hit;try{sideOf(Math.min(k,4),()=>hit=band(m,nth,s,t,gn*b))}finally{det=1}if(hit){const id=m.id;setTimeout(()=>blink(id),Math.max(0,(t-ac.currentTime)*1000))}}
   if(GHM&&s%4===0)for(let k=0;k<5;k++)if(sourAt(k)&&!live.some(m=>homeOf(m)===k))sideOf(k,()=>{osc('sawtooth',hz(-1),t,len*3,.12,0,700);osc('sawtooth',hz(0)*1.02,t,len*3,.1,0,600)})}
  mNext+=len}}
function blink(id){const c=document.querySelector(`.mod[data-i="${id}"] .led`);c?.animate([{opacity:1,transform:'scale(1.5)'},{opacity:.25,transform:'none'}],{duration:260})}
function music(){if(!mTimer){mStep=0;mNext=0;mTimer=setInterval(musicTick,30)}}
/* one short taste of what a module sounds like */
function taste(m){audio();if(!ac||!S.vol||playing)return;const len=15/S.tempo;let t=ac.currentTime+.03;for(let i=0;i<16;i++)band(m,m.nth||0,i,t+i*len*.8,.8)}

/* ---------- the keyboard: white keys play a note and send their signal, black keys only play ---------- */
const WHITE=[3,5,7,8,10,12,14,15,17,19,20,22],BLACK=[[1,4],[2,6],[4,9],[5,11],[6,13]],held=new Map();
function noteOn(n,id){audio();noteOff(id);if(!ac||!S.vol)return;const t=ac.currentTime,a=ac.createGain(),f=ac.createBiquadFilter();f.type='lowpass';f.Q.value=9;f.frequency.setValueAtTime(500,t);f.frequency.linearRampToValueAtTime(3600,t+.05);f.frequency.exponentialRampToValueAtTime(900,t+.7);a.gain.setValueAtTime(0,t);a.gain.linearRampToValueAtTime(.24,t+.008);a.gain.exponentialRampToValueAtTime(.13,t+.5);
 const o=[['sawtooth',1],['sawtooth',1.007],['square',.5]].map(([w,d])=>{const x=ac.createOscillator();x.type=w;x.frequency.value=hz(n)*d;x.connect(f);x.start(t);return x});f.connect(a);a.connect(filt);held.set(id,{a,o})}
function noteOff(id){const h=held.get(id);if(!h)return;held.delete(id);const t=ac.currentTime;h.a.gain.cancelScheduledValues(t);h.a.gain.setTargetAtTime(0,t,.09);h.o.forEach(x=>x.stop(t+.7))}
function keyed(b,n){b.dataset.note=n;b.addEventListener('pointerdown',e=>{b.setPointerCapture?.(e.pointerId);b._n=n;noteOn(n,e.pointerId);b.classList.add('down')});
 b.addEventListener('pointermove',e=>{if(!held.has(e.pointerId))return;const k=document.elementFromPoint(e.clientX,e.clientY)?.closest?.('[data-note]');if(k&&+k.dataset.note!==b._n){b._n=+k.dataset.note;noteOn(b._n,e.pointerId);document.querySelectorAll('.down').forEach(x=>x.classList.remove('down'));k.classList.add('down')}});
 const up=e=>{noteOff(e.pointerId);document.querySelectorAll('.down').forEach(x=>x.classList.remove('down'))};b.addEventListener('pointerup',up);b.addEventListener('pointercancel',up);return b}
const blacks=()=>BLACK.map(([i,n])=>{const b=el('button',{className:'blk','aria-label':'Play a note',tabIndex:-1});b.style.left=`calc(${i*12.5}% - 14px)`;return keyed(b,n)});
const QW={a:0,s:1,d:2,f:3,g:4,h:5,j:6,k:7},QB={w:4,e:6,t:9,y:11,u:13};
addEventListener('keydown',e=>{if(soupIs()||e.metaKey||e.ctrlKey||e.altKey||e.repeat||!$('sheet').hidden||/INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName))return;const k=e.key.toLowerCase();if(k in QW){noteOn(WHITE[QW[k]],k);const p=document.querySelectorAll('.pad')[QW[k]];p?.classList.add('down');p?.click()}else if(k in QB)noteOn(QB[k],k)});
addEventListener('keyup',e=>{const k=e.key.toLowerCase();if(held.has(k)){noteOff(k);document.querySelectorAll('.down').forEach(x=>x.classList.remove('down'))}});
addEventListener('blur',()=>{for(const k of [...held.keys()])noteOff(k)});
