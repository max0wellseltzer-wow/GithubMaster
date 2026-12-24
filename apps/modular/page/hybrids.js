/* Hybrids: drop one module on another and they become one. hybrid.py runs both parents' own code, unchanged, and settles what
   their answers become; its launching, softening, hardening and cutting are GHM's own flow.mod. */
/* what a module can do: [moments it can stop at, moments it says something, shrinks output, changes a command, has permission rules] */
const can=x=>{const o=S.mine[x.n],on=l=>l.filter(k=>!x.off?.includes(k)),c=o?/exit\(2\)|"deny"|"ask"|"block"/.test(o.c)?[[o.m],[],0,0,0]:[[],[o.m],0,0,0]:P[x.n]?.can||[[],[],0,0,0];const w=on(c[0]),t=on(c[1]),s=c[2]&&!x.off?.includes(3),r=c[3]&&!x.off?.includes(2);return{w,t,s,r,deny:c[4]&&!x.off?.includes(2),j:on(info(x.n)?.j||[]),any:[...new Set([...w,...t,...(s?[3]:[]),...(r?[2]:[])])]}};
/* two plain guards at one moment: a kind that rests one of them would only leave a hole */
const walls=(a,b)=>![a,b].some(x=>x.t.length||x.s||x.r)&&both(a.any,b.any).length,notes=(a,b)=>both(a.t,b.t).length||a.s&&b.s;
const both=(a,b)=>a.filter(k=>b.includes(k)),nA=h=>nameOf(h.a.n),nB=h=>nameOf(h.b.n);
/* [id, name, what it does, when it fits (parents' powers), what it needs, its number [start, label, help], lets things through] */
const HY=[
 ['fuse','One box',h=>`${nA(h)} and ${nB(h)} act as one. If either stops something, it stops. What both say is said once.`,(a,b)=>both(a.j,b.j).length,'two modules that share a moment'],
 ['relay','Relay',h=>`${nA(h)} shrinks the output, then hands it to ${nB(h)} to shrink again. Side by side, one of the two would be thrown away.`,(a,b)=>a.s&&b.s,'two modules that shrink output'],
 ['smallest','Smallest wins',h=>`${nA(h)} and ${nB(h)} both try. The shorter result is kept.`,(a,b)=>a.s&&b.s,'two modules that shrink output'],
 ['agree','Both must agree',h=>`Nothing happens unless ${nA(h)} and ${nB(h)} both react.`,(a,b)=>both(a.any,b.any).length,'two modules that react at the same moment',0,1],
 ['backup','Backup',h=>`${nB(h)} is only asked when ${nA(h)} has nothing to say.`,(a,b)=>notes(a,b),'two modules that both add notes at the same moment, or both shrink'],
 ['excuse','Excuse note',h=>`${nA(h)} stops things, unless ${nB(h)} reacts to them too. Then they may pass.`,(a,b)=>both(a.w,b.any).length,'a module that stops things, and one that reacts at that moment',0,1],
 ['dub','Other voice',h=>`${nA(h)} decides. When it stops something, Claude hears ${nB(h)}’s words.`,(a,b)=>both(a.w,b.t).length,'a module that stops things, and one that adds notes at that moment'],
 ['short','Short version',h=>`When both have a note, only the shorter one is said.`,(a,b)=>both(a.t,b.t).length,'two modules that add notes at the same moment'],
 ['turns','Take turns',h=>`${nA(h)} takes one, ${nB(h)} takes the next.`,(a,b)=>notes(a,b),'two modules that both add notes at the same moment, or both shrink',0,1],
 ['shift','Handover',h=>`${nA(h)} works first, then hands over to ${nB(h)} for the rest of the session.`,(a,b)=>notes(a,b),'two modules that both add notes at the same moment, or both shrink',[10,'turns first','How many times the first one works before it hands over.'],1],
 ['size','Small and big',h=>`${nA(h)} works in small projects, ${nB(h)} in big ones.`,(a,b)=>both(a.any,b.any).length&&!walls(a,b),'two modules that react at the same moment and are not both plain guards',[400,'files','Up to this many files counts as a small project.'],1],
 ['night','Early and late',h=>`${nA(h)} works while the session is short, ${nB(h)} once it has grown long.`,(a,b)=>a.any.length&&b.any.length&&!walls(a,b),'two modules that react to things and are not both plain guards',[20000,'words in','About how much has been said, in tokens, when the second one takes over.'],1],
 ['wake','Tripwire',h=>`${nB(h)} sleeps until ${nA(h)} has reacted once.`,(a,b)=>a.any.length&&b.any.length&&!walls(a,b),'two modules that react to things and are not both plain guards',0,1],
 ['off','Off switch',h=>`${nB(h)} works until ${nA(h)} reacts, then stays quiet for the session.`,(a,b)=>a.any.length&&(b.t.length||b.s),'a module that reacts, and one that adds notes or shrinks',0,1],
 ['rest','Breather',h=>`After ${nA(h)} reacts, ${nB(h)} keeps quiet for a while.`,(a,b)=>a.any.length&&(b.t.length||b.s),'a module that reacts, and one that adds notes or shrinks',[5,'events quiet','How many events the second one stays quiet for.'],1],
 ['strikes','Three strikes',h=>`Once ${nA(h)} has reacted a few times, ${nB(h)}’s notes become walls.`,(a,b)=>a.any.length&&b.t.includes(2),'a module that reacts, and one that adds notes before Claude acts',[3,'strikes','How often the first one reacts before the second gets strict.']],
 ['trust','Trust first',h=>`${nA(h)} only warns, until ${nB(h)} has reacted once. From then on it stops things for real.`,(a,b)=>a.w.length&&b.any.length&&!walls(a,b),'a module that stops things, and one that reacts and is not a plain guard',0,1],
 ['echo','Echo',h=>`What ${nA(h)} said is said once more at the next moment only ${nB(h)} hears.`,(a,b)=>(a.w.length||a.t.length)&&b.j.some(k=>k<4&&!a.j.includes(k)),'a module with words, and one that hears another moment'],
 ['dose','Half volume',h=>`Both work together, but what they say is cut short.`,(a,b)=>(a.w.length||a.t.length)&&(b.w.length||b.t.length),'two modules with words',[200,'letters','The most letters they may say at one moment.']],
 ['once','Say it once',h=>`Both work together. A note Claude has heard this session is not said again.`,(a,b)=>a.t.length&&b.t.length,'two modules that add notes'],
];
const HK=Object.fromEntries(HY.map(h=>[h[0],h])),DENYOK=['fuse','echo','dose','once'];
/* thought up, looked at, and left out: they make sense for no pair here */
const HNO=[['Shared dial','One knob turns both numbers. Letters, tries and files are not the same thing.'],['Average the dials','Same trouble: half a limit and half a count make nonsense.'],['Swap word lists','One module looks for the other’s words. Each list is written in its own shape, so it would need rewriting by hand.'],['Cut and splice','Half the code of one, half of the other. The halves do not run.'],['Coin toss','Chance picks who works. You could never test it or trust it.'],['Mirror','It does the opposite of its parent. It would stop good work and wave danger through.'],['Vote of three','Two of three must agree. A hybrid has two parents. GHM can do this with its own quorum.'],['Weaker one retires','The parent that stays silent for many sessions is dropped. GHM can do it, but it takes weeks to see.'],['Bred by the hundred','Make many, keep the best. Judging them takes paid test runs.'],['Claude blends them','Claude writes one new module from both. It would use your Claude usage.']];
const fitsH=(h,k)=>{const a=can(h.a),b=can(h.b);return(!(a.deny||b.deny)||DENYOK.includes(k[0]))&&!!k[3](a,b)},kindsOf=h=>HY.filter(k=>fitsH(h,k)).map(k=>k[0]);
/* the first kind: the one that solves something for this pair */
const firstKind=l=>['relay','fuse','strikes','wake','echo'].find(k=>l.includes(k))||l[0];
const slim=m=>JSON.parse(JSON.stringify({n:m.n,k:m.k,src:m.src,off:m.off}));
function hybridWhy(a,b){for(const m of[a,b]){if(S.mine[m.n]?.hy)return`${nameOf(m.n)} is a hybrid already. Split it first.`;if(info(m.n).st!=='live')return`${nameOf(m.n)} can’t run in this page, so it can’t be mixed here.`}return kindsOf({a:slim(a),b:slim(b)}).length?'':`${nameOf(a.n)} and ${nameOf(b.n)} have nothing to share: no moment and no reaction in common.`}
function mixName(a,b){const s=n=>nameOf(n).split(/[ .]/),x=s(a),y=s(b);return`${x[0]} × ${y[0]===x[0]?y.at(-1):y[0]}`.slice(0,26)}
function mix(a,b){const why=hybridWhy(a,b);if(why)return toast(why);const h={hy:1,a:slim(a),b:slim(b)};h.kind=firstKind(kindsOf(h));mark();let id='hy.'+[a.n,b.n].map(n=>n.replace(/\W+/g,'_')).join('_x_');while(S.mine[id])id+='_2';h.t=mixName(a.n,b.n);S.mine[id]=h;
 const m={n:id,home:both(can(h.a).j,can(h.b).j)[0]??homeOf(a)};S.mods.splice(S.mods.indexOf(a),1,m);S.mods.splice(S.mods.indexOf(b),1);S.touched=1;changed();if(ac&&S.vol)[0,7,12,19,24].forEach((x,i)=>osc('sawtooth',hz(x+12),ac.currentTime+i*.05,.5,.1,hz(x+13)));Buddy.hit('swap');setTimeout(()=>peek(id),60);
 const c=document.querySelector(`.mod[data-n="${CSS.escape(id)}"]`);c?.classList.add('born');toast(`A hybrid: ${HK[h.kind][1].toLowerCase()}. ${HK[h.kind][2](h)}`,'Undo',undo);return m}
function spin(m,step=1){const h=S.mine[m.n],l=kindsOf(h),i=l.indexOf(h.kind);setKind(m,l[(i+step+l.length)%l.length])}
function setKind(m,k){const o=S.mine[m.n];if(o.kind===k)return;mark();S.mine[m.n]={...o,kind:k};if(m.k)delete m.k.N;S.touched=1;const y=$('rack').scrollTop;changed();$('rack').scrollTop=y;if(ac&&S.vol)osc('square',hz(12+HY.findIndex(x=>x[0]===k)),ac.currentTime,.09,.12);const s=document.querySelector(`.mod[data-n="${CSS.escape(m.n)}"] .spin`);s?.classList.add('go1');if($('sheet').hidden){s?.focus({preventScroll:true});toast(`${HK[k][1]}: ${HK[k][2](S.mine[m.n])}`)}}
function turnRound(m){const o=S.mine[m.n],h={...o,a:o.b,b:o.a};const l=kindsOf(h);mark();if(!l.includes(h.kind))h.kind=firstKind(l);S.mine[m.n]=h;if(m.k)delete m.k.N;changed();openMod(m)}
function split(m){mark();const h=S.mine[m.n],i=S.mods.indexOf(m),back1=[h.a,h.b].filter(x=>!S.mods.some(y=>y.n===x.n)).map(x=>JSON.parse(JSON.stringify(x)));for(const x of back1)for(const[c]of info(x.n).kn)if(m.k?.[c]!=null&&info(m.n).kn.find(k=>k[0]===c)?.[4]===x.n)x.k={...x.k,[c]:m.k[c]};S.mods.splice(i,1,...back1);changed();shut();toast(`${nA(h)} and ${nB(h)} are two again`,'Undo',undo)}
/* a hybrid as a module: what it hears, its own number first, then its parents' dials */
function infoH(n){const h=S.mine[n],a=info(h.a.n),b=info(h.b.n);if(!a||!b)return;const A=can(h.a),B=can(h.b),N=HK[h.kind][5],kn=N?[['N',N[0],N[2],'.claude/hooks/'+fileH(n),n,N[1]]]:[];for(const[p,x]of[[a,h.a],[b,h.b]])for(const k of p.kn)if(!kn.some(y=>y[0]===k[0]))kn.push([k[0],x.k?.[k[0]]??k[1],k[2],k[3],x.n]);
 return{n,k:'hybrid',j:[...new Set([...A.j,...B.j])].sort(),d:`${HK[h.kind][1]}. ${HK[h.kind][2](h)}`,st:'live',nick:h.t,kn,why:'',on:[...new Set([...a.on,...b.on])],hy:h}}
const fileH=n=>n.replace(/\W+/g,'_').replace(/^hy_/,'hybrid_').slice(0,60)+'.py';
let hyT;async function filesH(n){const h=S.mine[n],[A,B,own,flow]=await Promise.all([specOf(h.a),specOf(h.b),hyT??=fetch('hybrid.txt').then(r=>r.text()),filesOf('flow.mod')]);const D='.claude/hooks/',side=(x,s)=>({name:nameOf(x.n),hooks:s.hooks}),N=HK[h.kind][5],id=fileH(n).slice(7,-3),f=D+fileH(n);
 const files={...A.files,...B.files,[D+'flow_mod.py']:flow.files[D+'flow_mod.py'],[D+'hookkit.py']:flow.files[D+'hookkit.py'],[D+'hybrid.py']:own,[f]:hybridCode(h,id,N?N[0]:0,side(h.a,A),side(h.b,B))},ev=[...new Set([...A.hooks,...B.hooks].map(x=>x[0]))];
 return{files,hooks:ev.map(e=>[e,'',`python -S -B "$CLAUDE_PROJECT_DIR/${f}"`]),deny:[...A.deny,...B.deny],needs:[],main:f}}
const pyS=x=>JSON.stringify(x);
const hybridCode=(h,id,n,a,b)=>`"""${HK[h.kind][1]}: ${HK[h.kind][2](h).replace(/"/g,"'")} Made in GHM modular."""
import hybrid

KIND = "${h.kind}"
N = ${n}
A = ${pyS(a)}
B = ${pyS(b)}

if __name__ == "__main__":
    hybrid.main(KIND, N, A, B, ${pyS(id)})
`;
/* its face: both parents' colours, and the button that spins */
function hyFace(f,m){const h=S.mine[m.n],l=kindsOf(h),i=l.indexOf(h.kind),c=[h.a,h.b].map(x=>K[info(x.n).k][1]);f.classList.add('hyb');f.style.setProperty('--ha',c[0]);f.style.setProperty('--hb',c[1]);const b=el('button',{className:'spin','aria-label':`Kind of hybrid: ${HK[h.kind][1]}. ${i+1} of ${l.length}. Press for the next kind`,onclick:e=>{e.stopPropagation();audio();spin(m)}});b.innerHTML=`<svg viewBox="0 0 50 50" aria-hidden="true"><circle cx="25" cy="26.500" r="21" fill="#0005"/><circle cx="25" cy="25" r="20" fill="${c[1]}"/><path d="M25 5a20 20 0 0 0 0 40z" fill="${c[0]}"/><circle cx="25" cy="25" r="20" fill="none" stroke="#fff8" stroke-width="2"/><circle cx="25" cy="25" r="8" fill="#fffaf0"/></svg>`;b.firstChild.style.setProperty('--r',i*360/l.length+'deg');b.append(el('b',{textContent:HK[h.kind][1]}));f.querySelector('.mid').replaceChildren(b)}
/* the open sheet: kinds that fit this pair, the rest on request */
function hyPart(m){const h=S.mine[m.n],l=kindsOf(h),k=HK[h.kind];return[h3('What kind of hybrid'),el('div',{className:'row kinds'},...l.map(x=>el('button',{className:'k','aria-pressed':x===h.kind,textContent:HK[x][1],onclick:()=>{const y=$('sheet').scrollTop;setKind(m,x);openMod(m);$('sheet').scrollTop=y}}))),k[6]?el('p',{className:'soft',textContent:'This kind can let through things that one of the two would stop on its own.'}):null,can(h.a).deny||can(h.b).deny?para('One of them is a permission rule, which always holds, so fewer kinds fit.'):null,el('div',{className:'row'},btn('Turn it round',()=>turnRound(m)),btn('Split them again',()=>split(m)),btn('All 30 ideas',()=>allKinds(h,m)))]}
function allKinds(h,m){const a=h&&can(h.a),fit=k=>h&&fitsH(h,k);sheet('30 ways to make a hybrid',para(h?`For ${nA(h)} and ${nB(h)}. Twenty work in this toy, and each pair gets only the ones that make sense for it. Ten were left out.`:'Drop one module on another to make a hybrid. Twenty of these work, and each pair gets only the ones that make sense for it. Ten were left out.'),...HY.slice().sort((x,y)=>h?!!fit(y)-!!fit(x):0).map(k=>el('div',{className:'li'+(h&&!fit(k)?' dim':'')},el('b',{textContent:k[1]}),el('small',{textContent:h?fit(k)?k[2](h):`Not for this pair. It needs ${k[4]}${a.deny||can(h.b).deny?', and no permission rules':''}.`:k[2]({a:{n:'A'},b:{n:'B'}})+` Needs ${k[4]}.`}),m&&fit(k)?btn(h.kind===k[0]?'On':'Use',()=>{setKind(m,k[0]);openMod(m)},h.kind===k[0]?'k':'go'):null)),h3('Left out, and why'),...HNO.map(([n,d])=>el('div',{className:'li dim'},el('b',{textContent:n}),el('small',{textContent:d}))))}
/* the same without dragging */
function mixWith(m){const l=S.mods.filter(x=>x!==m).map(x=>[x,hybridWhy(m,x)]).filter(x=>!x[1]).map(x=>x[0]);sheet(`Mix ${nameOf(m.n)} with`,l.length?para('They become one module. You can split them again.'):para('Nothing in your rack mixes with it. Add another module first.'),...l.map(x=>el('div',{className:'li'},el('b',{textContent:nameOf(x.n)}),el('small',{textContent:`${kindsOf({a:slim(m),b:slim(x)}).length} kinds fit`}),btn('Mix',()=>{shut();mix(m,x)},'go'))))}
