/* The toy notices. After each signal it looks at what really happened, in the code that really ran, and says the one thing about
   it that is worth knowing: a word that slipped past, two modules that cancel out, a first catch. It never hands out a task. */
'use strict';
/* the words a module of your own looks for */
const lookFor=h=>{try{return JSON.parse(h.c.match(/^LOOK_FOR = ("(?:[^"\\]|\\.)*")/m)[1]).split(',').map(w=>w.trim().toLowerCase()).filter(Boolean)}catch(e){return[]}};
/* a word in disguise: quotes and dashes inside it, spaces between its letters, accents, numbers for letters */
const LEET=[['013457@$','oieastas'],['013457@$','oleastas']],
 plainOf=t=>{const p=String(t||'').toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f]/g,'').replace(/["'`\\^]/g,'').replace(/([a-z])[-._*+|~\u200b]+(?=[a-z])/g,'$1').replace(/\b([a-z]) (?=[a-z]\b)/g,'$1');return[p,...LEET.map(([a,b])=>p.replace(/[013457@$]/g,c=>b[a.indexOf(c)]))]};
/* the same in Python, for a module that learns the trick */
const LEARN=`text = %.lower()
# seen through: accents, quotes, dashes and spaces inside a word, numbers for letters
import re, unicodedata
plain = "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))
plain = re.sub("[\\"'\`\\\\\\\\^]", "", plain)
plain = re.sub(r"([a-z])[-._*+|~\\u200b]+(?=[a-z])", r"\\1", plain)
plain = re.sub(r"\\b([a-z]) (?=[a-z]\\b)", r"\\1", plain)
text += "\\n" + plain
for letters in ("oieastas", "oleastas"):
    text += "\\n" + plain.translate(str.maketrans("013457@$", letters))
`,TEXTAT=/^text = (.+)\.lower\(\)\n/m;
const canLearn=h=>!!h?.c&&TEXTAT.test(h.c)&&!h.c.includes('# seen through:');
function teach(id,sig){const h=S.mine[id];if(!canLearn(h))return;mark();S.mine[id]={...h,c:h.c.replace(TEXTAT,(m,x)=>LEARN.replace('%',()=>x.replace('json.dumps(ev.get("tool_input", {}))','json.dumps(ev.get("tool_input", {}), ensure_ascii=False)')))};changed();send(sig)}
/* what somebody wrote, whatever kind of signal carried it */
const saidIn=s=>[s.path,s.text].filter(Boolean).join(' ');
const slipped=f=>{const t=saidIn(f.sig.s).toLowerCase(),plain=plainOf(t);for(const r of f.rows){const h=r.v==='quiet'&&S.mine[r.m];if(!h||h.hy)continue;const w=lookFor(h).find(w=>w.length>2&&!t.includes(w)&&plain.some(p=>p.includes(w)));if(w)return[r.m,w]}return null};
/* close to something the same module stopped a moment ago */
let stoppedBy=[];const pairs2=t=>{const o=new Set;for(let i=0;i<t.length-1;i++)o.add(t.slice(i,i+2));return o},near2=(a,b)=>{const x=pairs2(a),y=pairs2(b);if(!x.size||!y.size)return 0;let n=0;x.forEach(k=>y.has(k)&&n++);return 2*n/(x.size+y.size)};
const typedIn=sig=>!SIG.includes(sig)&&!SIG.some(x=>x.s.text===sig.s.text),wrote=t=>`“${esc(t.length>40?t.slice(0,38)+'…':t)}”`;
const almost=f=>{const t=saidIn(f.sig.s).toLowerCase();if(!typedIn(f.sig)||t.length<4)return null;return stoppedBy.find(x=>x.k===f.sig.s.k&&x.t!==t&&f.rows.some(r=>r.m===x.m&&r.v==='quiet')&&near2(x.t,t)>.42)||null};
const WOULD={refuse:'stops this',ask:'stops this to ask you',back:'sends this back',say:'adds a note',tell:'tells you something',swap:'shrinks this',rewrite:'changes this',lost:'shrinks this'};
/* nobody reacted. Would a part have, without its mix or its cable? Each is asked by itself */
async function heldBack(f,mine1){const lone=async m=>{const s=await specOf(m);if(!s)return null;const r=await ask({do:'play',mods:[s],pre:[],step:f.sig.s});return(r.rows||[]).find(x=>!['quiet','crash'].includes(x.v))||null},heard=new Set(f.rows.map(r=>r.m));let left=5;
 for(const m of S.mods){if(!heard.has(m.n)||info(m.n)?.st!=='live')continue;const h=S.mine[m.n],L=liveLinks(m);
  if(L.length&&left-->0){const r=await lone(m);if(!mine1())return null;if(r){const ring=ringOf(m);if(ring)return{ring,m,l:ring.l};const l=L[0];return{h:`<b>${esc(nameOf(m.n))} by itself ${WOULD[r.v]}.</b> Its cable changed that. ${esc(HK[l.kind][1])}: ${esc(lkSay(m,l))}`,b:[['Another kind of cable',()=>spinLink(m,l)]]}}}
  if(h?.hy){const got=[];for(const x of[h.a,h.b])if(left-->0){const r=await lone(x);if(!mine1())return null;if(r)got.push([nameOf(x.n),r])}
   if(got.length)return{h:`<b>${got.length>1?`${esc(got[0][0])} and ${esc(got[1][0])} would both react by themselves.`:`${esc(got[0][0])} by itself ${WOULD[got[0][1].v]}.`}</b> The mix let it by. ${esc(HK[h.kind][1])}: ${esc(HK[h.kind][2](h))}`,b:kindsOf(h).length>1?[['Another kind of mix',()=>spin(m)]]:[]}}}return null}
/* modules that each sleep until another in the same ring has woken */
function ringOf(m){const at=n=>S.mods.find(x=>x.n===n),go=(x,seen)=>{for(const l of liveLinks(x))if(l.kind==='wake'){if(l.from===m.n)return{l,x,names:[...seen,x.n]};if(!seen.includes(l.from)&&l.from!==x.n){const r=go(at(l.from),[...seen,x.n]);if(r)return r}}return null};return go(m,[])}
const ringSay=(r,m)=>{const n=r.names.map(x=>esc(nameOf(x)));return{h:`<b>${n.length>2?n.slice(0,-1).join(', ')+' and '+n.at(-1):n.join(' and ')} are waiting for each other.</b> Each sleeps until the other has reacted, so neither wakes up.`,b:[['Take one cable out',()=>unlink(r.x,r.l)]]}};
let ringTold='';function ringLook(){const m=S.mods.find(x=>x.links?.length&&ringOf(x)),r=m&&ringOf(m),k=r?r.names.slice().sort().join():'';if(k===ringTold)return;ringTold=k;if(r)setTimeout(()=>{if($('sheet').hidden)notice(ringSay(r,m))},3000)}

/* ---------- where it is said ---------- */
/* on the wall it joins the message that is up. Anywhere else it is a strip of its own, over the screen, never over the keys */
let noteT;function hintOff(){clearTimeout(noteT);$('note')?.remove();document.querySelector('#fwsay .nt')?.remove()}
function notice({h,b=[],stay}){hintOff();const onWall=wallOn()&&!shown('screen');if(!onWall&&!b.length&&shown('screen'))return void $('say').append(el('span',{className:'also',innerHTML:h}));const d=el('div',{className:'nt'}),bs=b.map(([t,go1,big])=>btn(t,e=>{e.stopPropagation();audio();hintOff();if(onWall)$('fwsay').hidden=true;go1()},big?'go':'k'));if(h)d.append(el('p',{innerHTML:h}));if(bs.length)d.append(el('div',{className:'row'},...bs));
 if(onWall){const s=$('fwsay');if(s.hidden)s.replaceChildren();s.append(d);s.hidden=false;wallStay(stay?0:6000+(h||'').length*45)}
 else{d.id='note';d.setAttribute('role','status');d.append(el('button',{className:'nx',textContent:'×','aria-label':'Close',onclick:e=>{e.stopPropagation();hintOff()}}));(shown('screen')?$('scopebox'):$('rackwrap')).append(d);if(!stay)noteT=setTimeout(hintOff,6000+(h||'').length*45)}}

/* everyone else who spoke, in their own words */
const alsoSaid=(f,main)=>{const l=f.rows.filter(r=>r!==main&&r.m!==main?.m&&['say','tell','ask','refuse','back'].includes(r.v));return l.length?l.slice(0,3).map(r=>`<span class="also"><b>${esc(nameOf(r.m))}:</b> ${esc(clean(r.text).slice(0,140))}</span>`).join('')+(l.length>3?`<span class="also">and ${l.length-3} more</span>`:''):''};

/* Claude answers what it is told, instead of the same few lines */
let heardN={};function answer(r){const t=clean(r?.text),own=S.mine[r?.m];if(!t||r.v==='swap'||r.v==='ask')return'';const k=r.m+t.slice(0,60),n=heardN[k]=(heardN[k]||0)+1,q=`“${t.length>34?t.slice(0,32).replace(/\s+\S*$/,'')+'…':t}”`,stop=isBad(r.v);
 if(!own)return n===2?`${nameOf(r.m)} again.`:n===3?`I know, ${nameOf(r.m)}. I know.`:'';
 if(n>4)return pick(['I could sing it by now.',`That is ${n} times.`,`${q} Yes. I heard.`]);
 if(n>1)return[`${q} Again?`,`${q} That makes three.`,`${q} You really mean it.`][n-2];
 if(/\?$/.test(t))return`${q} Good question.`;if(/!$/.test(t))return stop?`${q} All right, all right!`:`${q} No need to shout.`;if(/\bplease\b/i.test(t))return`${q} Since you ask nicely.`;if(/\bz{2,}/i.test(t))return`${q} Shh, it’s asleep.`;
 return stop?pick([`${q} Fair enough.`,`${q} Okay, I’ll stop.`]):pick([`${q} Noted.`,`${q} I’ll keep that in mind.`,`${q} Says who? Oh, you.`])}

/* ---------- after every signal ---------- */
const quietPlay=()=>playing||job||soupIs()||gamesIs()||S.story||WK||bending;
async function noticeAfter(f){const my=busy,still=()=>my===busy&&!playing;f.seenAt=performance.now();
 if(!GHM||quietPlay()||f.sig.cloud)return;const loud=f.rows.filter(r=>r.v!=='quiet'&&r.v!=='crash');
 if(f.stop?.r.v==='ask'&&!f.rows.some(r=>r.v==='refuse')){const who=nameOf(f.stop.r.m);if(S.mine[f.stop.r.m])(S.caught??={})[f.stop.r.m]=(S.caught[f.stop.r.m]||0)+1;return notice({h:wallOn()&&!shown('screen')?`${esc(who)} is waiting for your answer.`:`<b>${esc(who)} asks you:</b> ${esc(clean(f.stop.r.text).slice(0,200)||'may it?')}`,stay:1,b:[['Yes, go ahead',()=>send({...f.sig,s:{...f.sig.s,yes:1}}),1],['No',()=>{read('<b>You said no.</b> It never ran.',f);speak('Okay. I won’t.')}]]})}
 for(const r of loud)if(isBad(r.v)&&f.sig.s.text)stoppedBy=[{m:r.m,k:f.sig.s.k,t:saidIn(f.sig.s).toLowerCase(),say:f.sig.s.text},...stoppedBy].slice(0,40);
 const own=loud.find(r=>S.mine[r.m]);if(own){S.caught??={};const n=S.caught[own.m]=(S.caught[own.m]||0)+1,h=S.mine[own.m];if(n===1){if(ac&&S.vol)[0,4,7,12].forEach((x,i)=>osc('triangle',hz(x+12),ac.currentTime+.2+i*.07,.4,.1));return notice({h:`${isBad(own.v)?'A first catch':'First words'} from ${esc(nameOf(own.m))}, ${h.hy?'which you mixed yourself':'which you made yourself'}.`})}if(n%25===0)return notice({h:`That is ${n} times ${esc(nameOf(own.m))} has reacted. You made that.`})}
 if(loud.length)return;if(f.sig.s.k==='prompt'&&typedIn(f.sig))speak(/\?$/.test(f.sig.s.text)?pick(['Good question. The real me would answer it.','Hm! I only carry it here.']):pick(['Heard you.','Carried it all the way.']),2800);
 const sl=slipped(f);if(sl){const[m,w]=sl,h=S.mine[m];speak(pick(['Heh. It didn’t see me.','Sneaky!','Right under its nose.']),2600);return notice({h:`<b>You slipped past ${esc(nameOf(m))}.</b> It looks for “${esc(w)}” and you wrote ${wrote(f.sig.s.text)}.`,b:canLearn(h)?[['Teach it that trick',()=>teach(m,f.sig)]]:[]})}
 const al=almost(f);if(al)return notice({h:`<b>${esc(nameOf(al.m))} stopped ${wrote(al.say)}, but not this one.</b>`,b:S.mods.some(m=>m.n===al.m)?[['See what it looks for',()=>openMod(S.mods.find(m=>m.n===al.m))]]:[]});
 if(f.rows.length){let r=null;try{r=await heldBack(f,still)}catch(e){}if(!still())return;if(r)return notice(r.ring?ringSay(r.ring,r.m):r)}
 if(f.sig.talk==='maybe'&&still())notice({h:'It went in as a command.',b:[['Say it to Claude instead',()=>send(talkSig(f.sig.s.text))]]})}

/* ---------- what was typed: a command, or something you say to Claude ---------- */
const CMDS=new Set('git npm npx yarn pnpm bun deno node python python3 pip pip3 uv curl wget rm ls cat cd cp mv ln mkdir rmdir echo printf make cmake docker kubectl helm bash sh zsh sudo ssh scp rsync chmod chown grep rg sed awk find tar zip unzip touch head tail less more env printenv export set unset kill pkill ps top df du date vercel netlify gh hub psql mysql sqlite3 redis-cli mongo go cargo rustc java javac mvn gradle ruby gem bundle php composer perl brew apt apt-get dnf yum terraform aws gcloud az firebase heroku fly supabase stripe tsc jest vitest pytest tox ruff black eslint prettier code vim nano open start stop test build deploy sleep which whoami pwd history clear exit true false crontab systemctl service dd mkfs shutdown reboot'.split(' '));
const ASKS=/^(how|what|what[’']?s|why|who|when|where|which|can|could|would|should|will|is|are|am|do|does|did|please|tell|explain|help|write|teach|show|give|let[’']?s|i|i[’']?m|you|we|my|thanks|thank|remind|say|sing|hey|dear)$/;
/* 'yes': words for Claude. 'maybe': it could be either, so it goes in as a command and says so. '': a command */
function isTalk(t){const w=t.trim().toLowerCase().split(/\s+/),mine1=k=>S.mods.some(m=>{const h=S.mine[m.n];return h&&!h.hy&&h.m===k&&h.on===(k===2?'Bash':'')&&lookFor(h).some(x=>plainOf(t).some(p=>p.includes(x)))});
 if(/[|;&<>$`={}]|(^|\s)--?\w|^[.~/]|\w\/\w|\.\w{1,4}$/.test(t)&&!/\?$/.test(t)||CMDS.has(w[0])&&!/\?$/.test(t))return'';if(mine1(2))return'';if(mine1(1)||/\?$/.test(t)||w.length>1&&ASKS.test(w[0]))return'yes';return w.length>1?'maybe':''}
const talkSig=t=>({t:t.slice(0,40),s:{k:'prompt',text:t},to:'Claude'});
