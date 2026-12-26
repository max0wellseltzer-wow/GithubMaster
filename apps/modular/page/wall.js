/* The free wall: the same rack with nothing in its way. Every module, socket and label sits wherever you put it, modules click
   together edge to edge, and loose ones come straight out of a tray. It is a way to lay out S.mods, so signals, cables, knobs,
   hybrids, saves and undo are the rack's own. Places are kept as x and y on each module, and the rest in S.wall. */
'use strict';
const FW=120,FH=176,FP0=[132,76];
const freeNow=()=>S.free??!navigator.webdriver,wallOn=()=>TOY==='workshop'&&!!freeNow()&&S.mode!=='flow'&&!job&&!S.story;
let fwV=null,fwAt=null,fwGone=[],fwWas=new Map,fwNext=null,fwLift=null,fwKind='mix',fwHand=[],fwFit=1;
const fwPhone=()=>innerWidth<900,fwNum=v=>typeof v==='number'&&isFinite(v)&&Math.abs(v)<1e5;
/* what may come in from a file or from someone else */
const wallOk=w=>{const xy=q=>Array.isArray(q)&&fwNum(q[0])&&fwNum(q[1]),o={};if(!w||typeof w!=='object')return o;if(Array.isArray(w.p)&&w.p.length===5&&w.p.every(xy))o.p=w.p.map(q=>[q[0],q[1]]);if(xy(w.s))o.s=[w.s[0],w.s[1]];o.t=(Array.isArray(w.t)?w.t:[]).filter(t=>t&&fwNum(t.x)&&fwNum(t.y)&&typeof t.t==='string').slice(0,80).map(t=>({x:t.x,y:t.y,t:t.t.slice(0,60),c:clamp(t.c|0,0,4)}));return o};
const wallBack=w=>{if(w)S.wall=w};
/* a whole rack is about to be loaded: its own layout comes with it, or it gets a fresh one */
function wallLoad(){S.wall=wallOk(fwNext);fwNext=null;fwFit=1;fwGone=[];fwWas=new Map}

/* ---------- where things go ---------- */
const fwPlaced=m=>fwNum(m.x)&&fwNum(m.y),fwHits=(x,y,skip=[])=>S.mods.find(o=>!skip.includes(o)&&fwPlaced(o)&&Math.abs(o.x-x)<FW-2&&Math.abs(o.y-y)<FH-2);
const fwClear=(x,y)=>!fwHits(x,y)&&!(S.wall.p||[]).some(q=>x<q[0]+FP0[0]&&q[0]<x+FW&&y<q[1]+FP0[1]&&q[1]<y+FH);
/* the nearest free place, to the right first */
function fwSpot(x,y){let best=null;for(let i=-9;i<=9;i++)for(let j=-9;j<=9;j++){const d=Math.hypot(i*FW-1,j*FH);if((!best||d<best[2])&&fwClear(x+i*FW,y+j*FH))best=[x+i*FW,y+j*FH,d]}return best?best.slice(0,2):[x+10*FW,y]}
/* everything in rows by moment. Labels stay where they are */
function fwTidy(){const w=S.wall,tall=fwPhone(),L=[0,1,2,3,4,5].map(k=>S.mods.filter(m=>homeOf(m)===k));w.p=[];let at=0;const cols=n=>Math.max(1,Math.ceil(Math.sqrt(n/1.4))),deep=Math.max(...L.map(l=>Math.ceil(l.length/cols(l.length)))),low=Math.max(1,deep)*FH+34;
 L.forEach((l,k)=>{const n=l.length,c=tall?Math.min(3,Math.max(1,n)):cols(n);if(k<5)w.p.push(tall?[0,at+20]:[at+(Math.max(c*FW,FP0[0])-FP0[0])/2,low]);
  l.forEach((m,i)=>{const x=i%c,y=i/c|0;if(tall){m.x=162+x*FW;m.y=at+y*FH}else{m.x=at+x*FW+(c*FW<FP0[0]?6:0);m.y=(deep-Math.ceil(n/c)+y)*FH}});at+=tall?Math.max(110,Math.ceil(n/c)*FH+44):k<5||n?Math.max(c*FW,FP0[0])+58:0});
 w.s=tall?[162,at]:[at,low-FH]}
/* beside its moment: to the right of a column of moments, above a row of them */
const fwTall=()=>{const q=S.wall.p;return Math.abs(q[4][1]-q[0][1])>Math.abs(q[4][0]-q[0][0])},fwNear=p=>{return fwTall()?[p[0]+162,p[1]-20]:[p[0]+6,p[1]-FH-34]};
function fwFix(){const w=S.wall=S.wall&&typeof S.wall==='object'?S.wall:{};w.t=Array.isArray(w.t)?w.t:[];if(S.mods.length&&!S.mods.some(fwPlaced)&&!fwAt&&!w.p?.length||!Array.isArray(w.p)||w.p.length!==5){if(S.mods.some(fwPlaced)){const keep=S.mods.map(m=>[m,m.x,m.y]);fwTidy();keep.forEach(([m,x,y])=>{if(fwNum(x)&&fwNum(y)){m.x=x;m.y=y}})}else fwTidy();fwAt=null}
 const have=new Set(S.mods.map(m=>m.id));for(const[id,q]of fwWas)if(!have.has(id))fwGone.push(q);
 const lost=S.mods.filter(m=>!fwPlaced(m));if(fwAt&&lost.length){const m=lost.pop();[m.x,m.y]=[fwAt.x,fwAt.y];if(fwHits(m.x,m.y,[m])&&!fwAt.mix){const q=[m.x,m.y];delete m.x;[m.x,m.y]=fwSpot(...q)}lost.forEach(o=>[o.x,o.y]=fwSpot(m.x-FW,m.y))}
 /* a hybrid sits where its first parent sat, and two that were split sit side by side there */
 else lost.reduce((last,m)=>{const g=fwGone.shift()||last,p=w.p[Math.min(4,homeOf(m))];[m.x,m.y]=g&&!fwHits(...g)?g:g?fwSpot(...g):fwSpot(...fwNear(p));return g&&[m.x,m.y]},null);
 fwAt=null;fwGone=[];fwWas=new Map(S.mods.map(m=>[m.id,[m.x,m.y]]))}
/* modules that touch edge to edge are one set */
function fwSets(){const left=new Set(S.mods),out=[],near=(a,b)=>{const x=Math.abs(a.x-b.x),y=Math.abs(a.y-b.y);return Math.abs(x-FW)<2&&y<2||x<2&&Math.abs(y-FH)<2};while(left.size){const s=[left.values().next().value];left.delete(s[0]);for(const a of s)for(const b of left)if(near(a,b)){left.delete(b);s.push(b)}out.push(s)}return out.filter(s=>s.length>1)}
const fwHead=s=>s.slice().sort((a,b)=>a.y-b.y||a.x-b.x)[0],fwName=s=>s.find(m=>m.set)?.set||'',fwOffs=s=>s.every(m=>!hears(m).length||hears(m).every(k=>m.off?.includes(k)));

/* ---------- drawing it ---------- */
function wallLay(){const on=wallOn(),b=document.body,was=b.classList.contains('fwall');b.classList.toggle('fwall',on);if(TOY==='workshop'){$('mFree').setAttribute('aria-pressed',on);if(on)$('mRack').setAttribute('aria-pressed',false)}if(on!==was)setTimeout(()=>{panels();if(on)fwAll()});if(!on){delete $('mods').menu;return false}
 b.classList.remove('lanes');$('mods').classList.remove('moments');$('mods').menu=wallMenu;$('rack').scrollTop=$('rack').scrollLeft=0;fwFix();fwDraw();trayDraw();if(fwFit||!fwV)fwAll();return true}
function fwDraw(){const w=S.wall,box=el('div',{id:'wl'}),put=(e,x,y)=>{e.style.left=x+'px';e.style.top=y+'px';return e};
 const posts=w.p.map((q,k)=>{const d=put(el('div',{className:'fwpost'+(fwTall()?'':' up')},k===0?el('i',{textContent:'START'}):k===4?el('i',{textContent:'END'}):null,jack(null,k,`${MOT[k]}. Drag to a module to plug it in`),el('b',{textContent:MOT[k]})),...q);d.dataset.k=k;d.style.setProperty('--c',MC[k]);return d});
 const tape=w.t.map((t,i)=>{const k=tapeKind(t.t),b=put(el('button',{className:'fwtape'+(k?' '+k:''),textContent:t.t,'aria-label':`Label: ${t.t}. Press to ${k==='does'?'send it':k==='asks'?'ask the nearest module':'change it'}`,onclick:()=>tapePress(t,k)}),t.x,t.y);b.menu=()=>({t:'Label',now:t.t,items:[['Change it',()=>tapeEdit(t)],['Take it off',()=>{mark();w.t.splice(w.t.indexOf(t),1);fwDraw();save()}]]});b.dataset.t=i;b.style.setProperty('--c',MC[t.c]);return b});
 const M=master();put(M,...(w.s??=[0,-240]));box.append(el('div',{id:'fwrails'}),...posts,...S.mods.map(m=>put(face(m),m.x,m.y)),M,...tape,el('div',{id:'fwslot',hidden:true}),el('div',{id:'fwpops'}));
 $('mods').replaceChildren(box,...(S.mods.length||w.t.length?[]:[el('p',{className:'fwnone',textContent:'An empty wall. Pull something out of the tray and put it anywhere.'})]));fwRails();fwView()}
/* the wooden back behind a set, and its tag: drag it to move the set, tap it for its switch */
function fwRails(){const r=$('fwrails');if(!r)return;r.replaceChildren(...fwSets().flatMap(s=>{const h=fwHead(s),n=fwName(s),t=el('button',{className:'fwtag'+(fwOffs(s)?' off':''),'aria-label':`${n||'A set'} of ${s.length} modules. Drag to move it, press to open it`,onclick:()=>setOf(s)},el('i'),n||`${s.length} together`);t.dataset.set=h.id;t.style.left=h.x+'px';t.style.top=h.y-40+'px';return[...s.map(m=>{const b=el('div',{className:'fwback'});b.style.left=m.x-7+'px';b.style.top=m.y-7+'px';return b}),t]}))}
function fwView(){const l=$('wl');if(!l||!fwV)return;l.style.transform=`translate(${fwV.x}px,${fwV.y}px) scale(${fwV.z})`;ports()}
/* bring all of it into view */
function fwAll(){const R=$('mods').getBoundingClientRect(),w=S.wall;if(!R.width||!w?.p)return;fwFit=0;const X=[...w.p.map(q=>[q[0],q[1]-24,FP0[0],FP0[1]+24]),...S.mods.map(m=>[m.x,m.y,FW,FH]),...w.t.map(t=>[t.x,t.y,130,36]),...(S.mods.length>9?[[...w.s,238,166]]:[])],a=Math.min(...X.map(q=>q[0]))-14,b=Math.min(...X.map(q=>q[1]))-14,c=Math.max(...X.map(q=>q[0]+q[2]))+14,d=Math.max(...X.map(q=>q[1]+q[3]))+14,z=clamp(Math.min(R.width/(c-a),(R.height-(fwPhone()?46:50))/(d-b)),fwPhone()?.62:.3,1.1);
 fwV={z,x:Math.max(0,(R.width-(c-a)*z)/2)-a*z,y:(fwPhone()?46:50)-b*z,all:1};fwView()}
function fwZoom(f,cx,cy){const R=$('mods').getBoundingClientRect(),x=(cx??R.left+R.width/2)-R.left,y=(cy??R.top+R.height/2)-R.top,z=clamp(fwV.z*f,.25,2);fwV={z,x:x-(x-fwV.x)*z/fwV.z,y:y-(y-fwV.y)*z/fwV.z};fwView()}
const fwTo=(cx,cy)=>{const R=$('mods').getBoundingClientRect();return[(cx-R.left-fwV.x)/fwV.z,(cy-R.top-fwV.y)/fwV.z]};
function fwPeek(c){const q=c.getBoundingClientRect(),R=$('mods').getBoundingClientRect(),dx=q.left<R.left+6?R.left+20-q.left:q.right>R.right-6?R.right-20-q.right:0,dy=q.top<R.top+44?R.top+54-q.top:q.bottom>R.bottom-6?R.bottom-16-q.bottom:0;if(!dx&&!dy||fwLift)return;const l=$('wl'),all=fwV.all;if(!all){fwV.x+=dx;fwV.y+=dy}if(!calm){l.classList.add('glide');setTimeout(()=>{l.classList.remove('glide');ports()},260)}/* nobody has moved the view yet: keep all of it in sight */all?fwAll():fwView()}

/* the cables, in the wall's own measure. Each moment's cable goes to the nearest module next, wherever you put it */
function wallCables(){const z=fwV?.z||1,R=$('mods').getBoundingClientRect(),C=$('cables').getBoundingClientRect(),at=p=>({x:p.x/z,y:p.y/z});cg.save();cg.beginPath();cg.rect(R.left-C.left,R.top-C.top,R.width,R.height);cg.clip();cg.scale(z,z);
 if(shown('cables')){cg.globalAlpha=.9;for(let k=1;k<5;k++){const a=port['s:'+(k-1)],b=port['s:'+k];if(!a||!b)continue;const p=at(a),q=at(b),gr=cg.createLinearGradient(p.x,p.y,q.x,q.y);gr.addColorStop(0,MC[k-1]);gr.addColorStop(1,MC[k]);const mx=(p.x+q.x)/2,my=(p.y+q.y)/2+Math.min(34,Math.hypot(q.x-p.x,q.y-p.y)*.1);cg.lineCap='round';for(const[c,wd,o]of[['#0007',12,3],[gr,9,0],['#fff6',2,-2]]){cg.strokeStyle=c;cg.lineWidth=wd;cg.beginPath();cg.moveTo(p.x,p.y+o);cg.quadraticCurveTo(mx,my+o,q.x,q.y+o);cg.stroke()}
   const t=(phase*.3+k*.2)%1,u=1-t;cg.fillStyle='#fff';cg.beginPath();cg.arc(u*u*p.x+2*u*t*mx+t*t*q.x,u*u*p.y+2*u*t*my+t*t*q.y,3.5,0,7);cg.fill()}cg.globalAlpha=1;lkDraw(at);
  for(let k=0;k<5;k++){const[s,...l]=chain(k);if(!s)continue;let a=s;while(l.length){let i=0;l.forEach((q,j)=>{if(Math.hypot(q.x-a.x,q.y-a.y)<Math.hypot(l[i].x-a.x,l[i].y-a.y))i=j});const b=l.splice(i,1)[0],p=pulses.find(q=>q.n===b.n&&q.k===k),A=at(a),B=at(b),c=rope(A,B,MC[k],p?clamp(1-p.t,0,1):0,calm?0:Math.sin(phase+l.length+k)*2+(p?Math.sin(p.t*20)*7*(1-p.t/1.4):0));if(p&&p.t<1)bead(...bez(c,p.t),MC[k]);cap(B,MC[k]);a=b}cap(at(s),MC[k])}}
 if(drag?.moved){const e={x:drag.x/z,y:drag.y/z};rope(drag.from?at(drag.from):{x:e.x,y:e.y-60},e,MC[drag.k],.7,10);cap(e,MC[drag.k])}cg.restore()}

/* ---------- hands ---------- */
/* where a hand's modules would click in: the nearest free edge of another module */
function fwLand(ms,reach){const mine=new Set(ms),oth=S.mods.filter(o=>!mine.has(o)&&fwPlaced(o));let best=null;for(const m of ms)for(const o of oth)for(const[i,j]of[[FW,0],[-FW,0],[0,FH],[0,-FH]]){const dx=o.x+i-m.x,dy=o.y+j-m.y,d=Math.hypot(dx,dy);if(d<(best?.d??reach)&&ms.every(q=>!fwHits(q.x+dx,q.y+dy,ms)))best={d,dx,dy}}return best}
const fwOver=m=>S.mods.find(o=>o!==m&&fwPlaced(o)&&Math.abs(o.x-m.x)<FW*.42&&Math.abs(o.y-m.y)<FH*.42);
const fwMarks=()=>document.querySelectorAll('#wl .mixin,#wl .nomix').forEach(x=>x.classList.remove('mixin','nomix')),fwFace=m=>document.querySelector(`#wl .mod[data-i="${m.id}"]`);
const fwClick=()=>{navigator.vibrate?.(6);if(ac&&S.vol){osc('square',1900,ac.currentTime,.02,.09,500);osc('triangle',hz(19),ac.currentTime+.015,.12,.1)}};
const overTray=e=>{const r=$('fwtray').getBoundingClientRect();return e.clientX>=r.left&&e.clientX<=r.right&&e.clientY>=r.top&&e.clientY<=r.bottom};
/* show what letting go would do */
function fwShow(ms){fwMarks();const s=$('fwslot'),o=ms.length===1&&fwOver(ms[0]);if(o){s.hidden=true;const c=fwFace(o),h=mixHint(o,ms[0]);if(c){c.dataset.mix=h;c.classList.add(h?'mixin':'nomix')}return{mix:o}}const l=fwLand(ms,34);s.hidden=!l;if(l){const h=fwHead(ms),c=ms.map(m=>[m.x,m.y]),x=Math.min(...c.map(q=>q[0])),y=Math.min(...c.map(q=>q[1]));s.style.cssText=`left:${x+l.dx}px;top:${y+l.dy}px;width:${Math.max(...c.map(q=>q[0]))-x+FW-4}px;height:${Math.max(...c.map(q=>q[1]))-y+FH-6}px`;if(!fwShow.on)fwClick()}fwShow.on=!!l;return{snap:l}}
/* follow one pointer until it lets go. A second finger ends it */
let fwFing=new Map,fwStop=null;
function fwTrack(e,{move,end}){const id=e.pointerId,mv=v=>{if(v.pointerId===id)move(v)},up=v=>{if(v&&v.pointerId!==id)return;off();end(v?.type==='pointerup'?v:null)},off=()=>{removeEventListener('pointermove',mv);removeEventListener('pointerup',up);removeEventListener('pointercancel',up);if(fwStop===stop)fwStop=null},stop=()=>{off();end(null)};fwStop=stop;addEventListener('pointermove',mv);addEventListener('pointerup',up);addEventListener('pointercancel',up)}
const eatClick=()=>{const f=x=>{x.stopImmediatePropagation();x.preventDefault()};addEventListener('click',f,{capture:true,once:true});setTimeout(()=>removeEventListener('click',f,true),60)};
function wallDown(e){if(e.pointerType==='touch'){fwFing.set(e.pointerId,[e.clientX,e.clientY]);if(fwFing.size===2){fwStop?.();return fwPinch()}if(fwFing.size>2)return}if(e.button===2||e.ctrlKey)return;const t=e.target;
 if(e.button!==1){if(t.closest('.jack,.knob,input'))return;const f=t.closest('.mod[data-i]'),b=t.closest('button');if(b&&!b.matches('.top,.fwtape,.fwtag'))return;
  if(f){const m=S.mods.find(x=>x.id==f.dataset.i);return m&&fwHaul(e,[m],f)}
  const g=t.closest('.fwtag');if(g){const s=fwSets().find(s=>fwHead(s).id==g.dataset.set);return s&&fwHaul(e,s,g)}
  const p=t.closest('.fwpost,.fwtape,#master');if(p)return fwMove(e,p)}
 const v={...fwV},x=e.clientX,y=e.clientY;let on=0;fwTrack(e,{move:q=>{if(!on&&Math.hypot(q.clientX-x,q.clientY-y)<5)return;on=1;$('mods').classList.add('pan');fwV={...fwV,all:0,x:v.x+q.clientX-x,y:v.y+q.clientY-y};fwView()},end:()=>$('mods').classList.remove('pan')})}
for(const k of['pointermove','pointerup','pointercancel'])addEventListener(k,e=>{if(!fwFing.has(e.pointerId))return;if(k==='pointermove')fwFing.set(e.pointerId,[e.clientX,e.clientY]);else fwFing.delete(e.pointerId)},true);
function fwPinch(){const two=()=>{const[a,b]=[...fwFing.values()];return[Math.hypot(a[0]-b[0],a[1]-b[1]),(a[0]+b[0])/2,(a[1]+b[1])/2]};let[d,x,y]=two();const mv=()=>{if(fwFing.size<2){removeEventListener('pointermove',mv);return}const[d2,x2,y2]=two();fwV.x+=x2-x;fwV.y+=y2-y;fwZoom(d2/Math.max(20,d),x2,y2);[d,x,y]=[d2,x2,y2]};addEventListener('pointermove',mv)}
/* one module, or a whole set by its tag */
function fwHaul(e,ms,grip){const z=()=>fwV.z,at0=ms.map(m=>[m.x,m.y]),[wx,wy]=fwTo(e.clientX,e.clientY);let on=0,did=null,last=e,raf=0,fut;
 const put=()=>{const[x,y]=fwTo(last.clientX,last.clientY);ms.forEach((m,i)=>{m.x=Math.round(at0[i][0]+x-wx);m.y=Math.round(at0[i][1]+y-wy);const f=fwFace(m);f.style.left=m.x+'px';f.style.top=m.y+'px'});const out=overTray(last);$('fwtray').classList.toggle('bin',out);if(out){fwMarks();$('fwslot').hidden=true;did={out:1}}else did=fwShow(ms);fwRails();ports()};
 /* the wall slides along when you hold something at its edge */
 const edge=()=>{if(!on)return;const R=$('mods').getBoundingClientRect(),q=last,s=26,dx=q.clientX<R.left+s?7:q.clientX>R.right-s?-7:0,dy=q.clientY<R.top+s?7:q.clientY>R.bottom-s?-7:0;if((dx||dy)&&!overTray(q)){fwV.x+=dx;fwV.y+=dy;fwView();put()}raf=requestAnimationFrame(edge)};
 const back=()=>{past.pop();future=fut;ms.forEach((m,i)=>[m.x,m.y]=at0[i])};
 for(const m of ms)fwFace(m).cancel=()=>fwStop?.();
 fwTrack(e,{move:v=>{if(!on){if(Math.hypot(v.clientX-e.clientX,v.clientY-e.clientY)<6)return;on=1;fwLift=ms;fut=future;mark();audio();ms.forEach(m=>fwFace(m).classList.add('lift'));if(ms.length===1)voice(ms[0].n,'quiet');raf=requestAnimationFrame(edge)}const f=fwFace(ms[0]);if(!calm&&ms.length===1)f.style.rotate=clamp((v.clientX-last.clientX)*.5,-7,7)+'deg';last=v;put()},
  end:v=>{cancelAnimationFrame(raf);fwLift=null;if(!on)return;eatClick();$('fwtray').classList.remove('bin');const d=did||{};if(!v){back();fwDraw();return}S.touched=1;
   if(d.out){back();return fwOut(ms)}
   if(d.mix){back();fwDraw();return fwMix(d.mix,ms[0])}
   const l=d.snap||(ms.some(m=>fwHits(m.x,m.y,ms))&&(fwLand(ms,400)||null));if(l){ms.forEach(m=>{m.x+=l.dx;m.y+=l.dy});fwClick()}else if(ms.some(m=>fwHits(m.x,m.y,ms))){back();toast('No room there');return fwDraw()}
   fwWas=new Map(S.mods.map(m=>[m.id,[m.x,m.y]]));fwDraw();save();if(l)ms.forEach(m=>nap2(fwFace(m),'clicked'));if(l&&!S.setTip){S.setTip=1;toast('Clicked together. Pull the tag to move them as one, or tap it for their switch.')}}})}
/* what they become is up to hybrids.js; it stands where the one underneath stood */
function fwMix(under,m){fwAt={x:under.x,y:under.y,mix:1};try{return mix(under,m)}finally{fwAt=null}}
function fwOut(ms){mark();S.touched=1;const n=ms.length===1?nameOf(ms[0].n):plural(ms.length,'module');S.mods=S.mods.filter(m=>!ms.includes(m));fwWas=new Map;changed();toast(`${n} went back in the tray`,'Undo',undo)}
/* sockets, labels and the sound box */
function fwMove(e,p){const w=S.wall,t=p.dataset.t!=null?w.t[p.dataset.t]:null,k=p.dataset.k,[wx,wy]=fwTo(e.clientX,e.clientY),a=t?[t.x,t.y]:k!=null?w.p[k].slice():w.s.slice();let on=0,q=a;p.cancel=()=>fwStop?.();
 const set=(x,y)=>{if(t){t.x=x;t.y=y}else if(k!=null)w.p[k]=[x,y];else w.s=[x,y];p.style.left=x+'px';p.style.top=y+'px';ports()};let fut;
 fwTrack(e,{move:v=>{if(!on){if(Math.hypot(v.clientX-e.clientX,v.clientY-e.clientY)<6)return;on=1;fut=future;mark();p.classList.add('lift')}const[x,y]=fwTo(v.clientX,v.clientY);q=[Math.round(a[0]+x-wx),Math.round(a[1]+y-wy)];set(...q);if(t)$('fwtray').classList.toggle('bin',overTray(v))},
  end:v=>{if(!on)return;eatClick();p.classList.remove('lift');$('fwtray').classList.remove('bin');if(!v){past.pop();future=fut;return set(...a)}if(t&&overTray(v)){w.t.splice(w.t.indexOf(t),1);set.x=0;fwDraw();save();return toast('Label gone','Undo',undo)}save()}})}

/* ---------- labels ---------- */
/* Most are just words. One that names a signal, or starts with $, is a button for it. One that ends in ? asks the module nearest to it */
const tapeSig=v=>allSig().find(s=>s.t.toLowerCase()===v.trim().toLowerCase())||(/^\$\s*\S/.test(v)?(c=>SIG.find(s=>s.s.k==='command'&&s.s.text===c)||{t:c.slice(0,40),s:{k:'command',text:c,out:'ok'},to:'your computer'})(v.replace(/^\$\s*/,'')):null),tapeKind=v=>tapeSig(v)?'does':/\?\s*$/.test(v)?'asks':'';
function tapePress(t,k){if(!k)return tapeEdit(t);if(k==='does')return send(tapeSig(t.t));const m=S.mods.slice().sort((a,b)=>Math.hypot(a.x+60-t.x,a.y+88-t.y)-Math.hypot(b.x+60-t.x,b.y+88-t.y))[0];if(!m)return wallSay('<b>Nobody here to ask.</b> Put a module near it.');const p=info(m.n);nap2(fwFace(m),'clicked');audio();voice(m.n,'say');wallSay(`<b>${esc(nameOf(m.n))}:</b> ${esc(p.why||p.d)}`)}
function tapeNew(x,y){mark();const w=S.wall,t={x:Math.round(x),y:Math.round(y),t:'',c:w.t.length%5};w.t.push(t);fwDraw();tapeEdit(t,1)}
function tapeEdit(t,isNew){const i=S.wall.t.indexOf(t),b=document.querySelector(`.fwtape[data-t="${i}"]`);if(!b)return;const inp=el('input',{className:'fwtape',value:t.t,maxLength:60,placeholder:'Words, $ command, or why?','aria-label':'Label'});inp.style.cssText=b.style.cssText;let done=0;
 const ok=()=>{if(done)return;done=1;const v=inp.value.trim();if(isNew){if(!v)past.pop()}else if(v!==t.t)mark();t.t=v;if(!v)S.wall.t.splice(S.wall.t.indexOf(t),1);fwDraw();save()};inp.onblur=ok;inp.onkeydown=e=>{e.stopPropagation();if(e.key==='Enter')ok();if(e.key==='Escape'){inp.value=t.t;ok()}};b.replaceWith(inp);inp.focus();inp.select()}
const tapeMid=()=>{const R=$('mods').getBoundingClientRect(),[x,y]=fwTo(R.left+R.width/2-60,R.top+R.height*.3);tapeNew(x,y)};

/* ---------- a set, as one thing ---------- */
function setOf(s){const n=fwName(s),off=fwOffs(s),nm=el('input',{className:'field',value:n,placeholder:'Name it, if you like','aria-label':'Name of the set',maxLength:28,onchange:()=>{mark();s.forEach(m=>delete m.set);if(nm.value.trim())fwHead(s).set=nm.value.trim();fwDraw();save()}});
 sheet(n||`${s.length} together`,para('These modules touch, so they move and switch as one. Pull one away by its name and it is on its own again.'),nm,el('div',{className:'row',style:'margin:12px 0'},btn(off?'Switch it on':'Switch it off',()=>{mark();s.forEach(m=>{m.off=off?[]:hears(m).slice()});changed();shut();if(ac&&S.vol)osc('square',off?520:300,ac.currentTime,.08,.12,off?900:110);toast(off?'All of it listens again':'None of it hears a thing now',off?0:'Switch it on',undo)},'go'),
  btn('Pull apart',()=>{mark();const h=fwHead(s),x=h.x,y=h.y;s.forEach(m=>{m.x=Math.round(x+(m.x-x)*1.35);m.y=Math.round(y+(m.y-y)*1.3);delete m.set});shut();fwDraw();save()}),btn('Fold into a flowblock',()=>{const l=s.map(m=>m.n);foldSheet(l,n||undefined)}),btn('Take it all out',()=>{shut();fwOut(s)})),...s.map(m=>el('div',{className:'li'},el('b',{textContent:nameOf(m.n)}),el('small',{textContent:info(m.n).d}),btn('Open',()=>openMod(m)))))}

/* ---------- the tray: loose modules, no window in the way ---------- */
const TRAY=['guards','shrink','limit','checks','remember','find','guide','watch','test'],handful=()=>{const l=Object.values(P).filter(p=>p.st==='live'&&!['library','skill'].includes(p.k)&&(p.on.length||p.kn.length)&&!S.mods.some(m=>m.n===p.n)),o=[];while(o.length<16&&l.length)o.push(l.splice(Math.random()*l.length|0,1)[0].n);return o};
let fwQ='';
function trayList(){if(fwQ){const w=fwQ.toLowerCase().split(/\s+/).filter(Boolean),like=new Set(everyday(fwQ)),hit=p=>w.every(x=>nameOf(p.n).toLowerCase().includes(x));return Object.values(P).filter(p=>w.every(x=>textOf(p).includes(x))||like.has(p.n)).sort((a,b)=>hit(b)-hit(a)||(b.st==='live')-(a.st==='live'))}if(fwKind==='mix'){if(!fwHand.length)fwHand=handful();return fwHand.map(n=>P[n]).filter(Boolean)}if(fwKind==='mine')return Object.keys(S.mine).filter(n=>!S.mine[n].hy).map(info);return Object.values(P).filter(p=>p.k===fwKind&&p.st==='live').sort((a,b)=>b.on.length-a.on.length)}
function trayCard(p){const on=S.mods.some(m=>m.n===p.n),c=el('button',{className:'fwcard'+(on?' in':''),title:p.d,'aria-label':`${p.nick||p.n}. ${p.d}${on?' On the wall.':''}`},el('b',{textContent:p.nick||p.n.replace('.',' ')}),el('span',{},...p.j.map(k=>{const i=el('i');i.style.background=MC[k];return i}),on?'on the wall':''));c.insertAdjacentHTML('afterbegin',art(p));c.style.setProperty('--kc',K[p.k][1]);c.style.setProperty('--ki',K[p.k][2]);
 c.menu=()=>({t:p.nick||p.n,now:K[p.k][0],items:[[on?'Show it':'Put it on the wall',()=>trayPick(p)],['Hear it',()=>taste({n:p.n})],['All about it…',()=>sheet(p.nick||p.n,para(p.d),p.why?para('Why: '+p.why):null,para(p.j.length?'It hears: '+p.j.map(k=>MOT[k].toLowerCase()).join(', ')+'.':'It hears no moment in this page.'),on?null:btn('Put it on the wall',()=>{shut();trayPick(p)},'go'))]]});
 c.onclick=()=>trayPick(p);c.onpointerdown=e=>trayGrab(e,p,c,on);return c}
function trayPick(p){if(S.mods.some(m=>m.n===p.n))return peek(p.n);add(p.n)}
/* pulled out by hand: it is a module as soon as it leaves the tray */
function trayGrab(e,p,c,on){if(e.button||e.ctrlKey||on)return;const m={n:p.n},x0=e.clientX,y0=e.clientY;let g=null,did=null;c.cancel=()=>fwStop?.();
 fwTrack(e,{move:v=>{if(!g){if(Math.hypot(v.clientX-x0,v.clientY-y0)<7)return;audio();voice(p.n,'quiet');g=el('div',{className:'fwghost'},face(m));g.style.setProperty('--z',Math.max(.7,fwV.z));document.body.append(g);c.classList.add('out')}
   g.style.left=v.clientX+'px';g.style.top=v.clientY+'px';const[x,y]=fwTo(v.clientX,v.clientY);m.x=Math.round(x-FW/2);m.y=Math.round(y-30);if(overTray(v)){fwMarks();$('fwslot').hidden=true;did=null}else{did=fwShow([m]);did.ok=1}},
  end:async v=>{if(!g)return;eatClick();g.remove();c.classList.remove('out');fwMarks();$('fwslot').hidden=true;if(!v||!did?.ok)return;const o=did.mix,l=did.snap;fwAt={x:m.x+(l?.dx||0),y:m.y+(l?.dy||0),mix:o};const w=fwAt;if(o){const q=fwSpot(o.x+FW+20,o.y);w.x=q[0];w.y=q[1];w.mix=0}
   await add(p.n);fwAt=null;const mm=S.mods.find(q=>q.n===p.n);if(!mm)return;if(l)fwClick();if(o&&S.mods.includes(o))fwMix(o,mm);else nap2(fwFace(mm),'clicked')}})}
function trayDraw(){let t=$('fwtray');if(!t){const q=el('input',{type:'search',placeholder:'Search modules','aria-label':'Search modules',oninput:()=>{fwQ=q.value.trim();trayFill()}}),tabs=el('div',{id:'fwtabs'}),l=el('div',{id:'fwlist'});q.onkeydown=e=>e.stopPropagation();l.addEventListener('wheel',e=>{if(fwPhone()&&!e.deltaX)l.scrollLeft+=e.deltaY},{passive:true});
   const b=(t,f,say)=>el('button',{className:'k',textContent:t,'aria-label':say,title:say,onclick:f});$('rackwrap').append(t=el('div',{id:'fwtray','aria-label':'Loose modules'},el('div',{id:'fwtop'},q,tabs),l),el('div',{id:'fwtools'},b('−',()=>fwZoom(1/1.25),'Smaller'),b('+',()=>fwZoom(1.25),'Bigger'),b('Fit',fwAll,'Show all of it'),b('Label',tapeMid,'Write a label'),b('Tidy',fwNeat,'Put everything in rows'),b('Tray',()=>{S.noTray=!S.noTray;trayFill();save();setTimeout(size)},'Show or hide the tray')),el('div',{id:'fwsay',role:'status',hidden:true,onclick:details}))}trayFill()}
function trayFill(){const l=$('fwlist'),y=[l.scrollLeft,l.scrollTop,l.dataset.k],key=fwKind+fwQ+fwHand[0];document.body.classList.toggle('notray',!!S.noTray);const T=[['mix','Handful'],...(Object.keys(S.mine).some(n=>!S.mine[n].hy)?[['mine','Yours']]:[]),...TRAY.map(k=>[k,K[k][0]])];
 $('fwtabs').replaceChildren(...T.map(([k,t])=>{const b=el('button',{'aria-pressed':!fwQ&&fwKind===k,textContent:t,onclick:()=>{fwQ='';$('fwtop').querySelector('input').value='';fwKind=k;trayFill()}});if(K[k])b.style.setProperty('--kc',K[k][1]);return b}));
 const r=trayList();l.replaceChildren(...(fwKind==='mix'&&!fwQ?[el('button',{className:'fwmore',textContent:'Another handful',onclick:()=>{fwHand=handful();trayFill()}})]:[]),...r.slice(0,60).map(trayCard),el('button',{className:'fwmore',textContent:r.length?`All ${Object.keys(P).length.toLocaleString()} modules`:'Nothing by that name. See all',onclick:()=>{kind='live';library()}}),el('button',{className:'fwmore',textContent:'Make your own',onclick:()=>makeSheet()}));
 l.dataset.k=key;if(y[2]===key){l.scrollLeft=y[0];l.scrollTop=y[1]}else l.scrollLeft=l.scrollTop=0}
function fwNeat(){mark();fwTidy();fwWas=new Map(S.mods.map(m=>[m.id,[m.x,m.y]]));fwDraw();fwAll();save();toast('In rows, by moment','Undo',undo)}

/* ---------- what a signal does, said on the wall ---------- */
function wallHit(r){if(!wallOn()||r.v==='quiet'||calm&&!shown('screen'))return;const m=S.mods.find(x=>x.n===r.m),b=$('fwpops');if(!m||!b)return;const s=el('b',{textContent:r.v==='swap'&&r.from?`−${Math.round(100-100*r.to/r.from)}%`:VW[r.v]});s.style.cssText=`left:${m.x+FW/2}px;top:${m.y+FH*.62}px;--c:${VC[r.v]}`;b.append(s);setTimeout(()=>s.remove(),1900)}
function wallSay(h){const s=$('fwsay');if(!s)return;s.innerHTML=h;s.hidden=false;wallStay(Math.max(5000,2600+s.textContent.length*50))}
/* how long the message stays up; 0 is until it is answered */
function wallStay(ms){const s=$('fwsay');clearTimeout(wallSay.t);if(ms)wallSay.t=setTimeout(()=>s.hidden=true,ms)}

/* ---------- in and out ---------- */
function goFree(){if(job)endJob();if(S.story)return storyLeave();const was=S.mode;S.free=1;fwFit=1;if(was==='flow'||S.zoom)return setMode('rack').then(()=>fwAll());changed();panels();setTimeout(fwAll)}
function goRack(){S.free=0;return setMode('rack')}
const wallMenu=()=>{const r=rackMenu();if(!r)return r;return{...r,items:[['Write a label',tapeMid],['Put everything in rows',fwNeat],['Show all of it',fwAll],'-',...r.items]}};
const WALLSTOPS=[['#fwlist','Loose modules. Pull one out and put it anywhere on the wall. Type to search, or ask for another handful.'],['.fwpost[data-k="2"]','A moment in Claude’s work. A module listens where its cable goes. Drag from a socket to wire it yourself, or pull a cable off.'],['#wl .mod','Put modules edge to edge and they click together. Drop one on the middle of another and they mix.'],['#play','Play sends signals through whatever you built. There is nothing you have to build.']];
document.getElementById('mods').addEventListener('wheel',e=>{if(!wallOn())return;e.preventDefault();e.stopPropagation();if(e.ctrlKey)fwZoom(Math.exp(-e.deltaY*.01),e.clientX,e.clientY);else if(!e.deltaX&&Math.abs(e.deltaY)>=90)fwZoom(e.deltaY<0?1.15:1/1.15,e.clientX,e.clientY);else{fwV.all=0;fwV.x-=e.deltaX;fwV.y-=e.deltaY;fwView()}},{passive:false});
document.getElementById('mods').addEventListener('dblclick',e=>{if(!wallOn()||e.target.closest('.mod,.fwpost,.fwtape,.fwtag'))return;const[x,y]=fwTo(e.clientX,e.clientY);tapeNew(x-10,y-16)});
document.getElementById('mFree').onclick=goFree;
