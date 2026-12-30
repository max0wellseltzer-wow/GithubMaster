/* Settings and the save file, the same in all three toys. The file is plain JSON: {game, v, saved, state}. It holds everything this toy
   keeps, and it opens from the button, by dropping it on the page, or by pasting its text. The rules every game here follows:
   check first, change nothing if in doubt, and always offer the way back. */
'use strict';
let BASE='{}';const SAVE_V=1,NOTIN=['syn','runs','toldMove','moveTried'];
const stateNow=()=>{if(soupIs()&&pot)Object.assign(pState(),potAll());return JSON.parse(JSON.stringify({...S,mods:keep||S.mods}))};
const saveText=()=>{const s=stateNow();NOTIN.forEach(k=>delete s[k]);return JSON.stringify({game:LS,v:SAVE_V,saved:new Date().toISOString(),state:s})};
const saveName=()=>{const d=new Date;return`${LS}-save-${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}.json`};
const saveOut=()=>saveBlob(new Blob([saveText()],{type:'application/json'}),saveName());
/* what is in it, in a few words */
const saveSay=s=>[['saved','rack'],['flows','workflow'],['blocks','flowblock'],['pots','saved pot']].map(([k,w])=>s[k]?.length&&plural(s[k].length,w)).concat(s.soup?.m?.length&&`a pot of ${s.soup.m.length}`,s.liar?.n&&plural(s.liar.n,'solved case'),Object.keys(s.daily||{}).length&&plural(Object.keys(s.daily).length,'daily puzzle'),TOY==='workshop'&&s.mods?.length&&`the rack you were on, with ${plural(s.mods.length,'module')}`).filter(Boolean).join(', ');
/* a state from a file, down to what this toy could have written itself */
function saveClean(s){const b=JSON.parse(BASE),kind=v=>Array.isArray(v)?'list':v===null?'none':typeof v,o={},named=l=>l.filter(x=>x&&typeof x==='object'&&typeof x.n==='string'),is=(v,t)=>kind(v)===t;
 for(const[k,v]of Object.entries(s)){if(NOTIN.includes(k)||k==='__proto__'||v===null||k in b&&kind(b[k])!==kind(v))continue;o[k]=v}
 for(const k of['saved','flows','blocks','pots','mods'])if(k in o)o[k]=is(o[k],'list')?named(o[k]).filter(x=>k==='mods'||Array.isArray(k==='flows'?x.steps:k==='blocks'?x.box?.m:x.m)):[];
 for(const k of['soup','liar','daily','going','kits','opened'])if(k in o&&!is(o[k],'object'))delete o[k];if(o.soup)for(const k of['m','kept','wall'])if(k in o.soup&&!is(o.soup[k],'list'))delete o.soup[k];
 if(o.kits)for(const d of is(o.kits.domain,'list')?o.kits.domain:[])if(d&&!/^#[0-9a-f]{6}$/i.test(d.c))d.c='#0c7f91';
 for(const k of['vol','tone','echo'])if(k in o)o[k]=clamp(+o[k]||0,0,1);if('tempo'in o)o.tempo=clamp(+o.tempo||100,40,240);return o}
/* put a whole state in place of the one here. The saves other devices share are never deleted by it: they come back in by themselves */
async function takeState(s){if(job)endJob();playing=false;playIcon();for(const k of Object.keys(S))delete S[k];Object.assign(S,JSON.parse(BASE),s);if(!('syn'in s))S.syn={};keep=null;past=[];future=[];if(S.lib)await needSkills();S.mods=S.mods.filter(m=>info(m.n));S.mods.forEach(m=>delete m.id);tune();
 if(soupIs()){pot=null;await setMode('soup',1)}else{if(gamesIs())gamesHome();else await setMode(S.mode==='flow'?'flow':'rack',1);changed()}saveLabel();save()}
async function openSave(t){let x;const no=m=>toast(m);try{x=JSON.parse(t)}catch(e){return no('That file isn’t a save, or it is damaged')}if(typeof x?.game!=='string'||!x.state||typeof x.state!=='object'||Array.isArray(x.state))return no('That file isn’t a save');
 const other=Object.entries({workshop:'ghm-modular',soup:'ghm-soup',games:'ghm-games'}).find(([,v])=>v===x.game)?.[0];if(!other)return no(`That save is for another game: ${x.game.slice(0,40)}`);if(other!==TOY)return sheet(`That is a save from ${TOYS[other].n}`,para('Open it there.'),toyLink(other));if(!(x.v<=SAVE_V))return no('That save comes from a newer version. Reload this page, then try again');
 const s=saveClean(x.state),code=Object.keys(s.mine||{}).length||(s.mods||[]).some(m=>m.src),when=new Date(x.saved);
 sheet('Open this save?',para(`${isNaN(when)?'':`From ${when.toLocaleString([], {dateStyle:'medium',timeStyle:'short'})}. `}It holds ${saveSay(s)||'your settings'}.`),para('It takes the place of what is here now. You can undo that.'),code?para('It also holds modules somebody wrote or changed. In this page they can’t touch your computer.'):null,el('div',{className:'row'},btn('Open it',async()=>{shut();await swapState(s,'Your save is open')},'go'),btn('Don’t',shut)))}
async function swapState(s,say){const was=stateNow(),back=()=>takeState(was);try{await takeState(s)}catch(e){await back();return toast('That save is damaged. Nothing changed')}undoSave=async()=>{undoSave=null;await back();toast('Back to how it was')};toast(say,'Undo',()=>undoSave?.())}
let undoSave=null;
const isSave=t=>/^\s*\{/.test(t)&&/"game"\s*:/.test(t.slice(0,300));

/* ---------- the same progress on every computer: account.js decides, this only knows what a save is ---------- */
/* what belongs to one computer stays there; racks, flows, flowblocks and pots travel one by one (open.js) */
let acct=null,newHere=0;const LISTS=['saved','flows','blocks','pots'],LOCAL=['vol','volWas','mute','opened',...NOTIN,...LISTS];
const lessOf=(s,no)=>{for(const k of no)delete s[k];return s},localOf=()=>Object.fromEntries(LOCAL.filter(k=>k in S).map(k=>[k,JSON.parse(JSON.stringify(S[k]))]));
function acctGo(){acct??=accountSave({key:LS,v:SAVE_V,fresh:!!newHere,get:()=>lessOf(stateNow(),LOCAL),put:s=>swapState({...lessOf(saveClean(s),LOCAL),...localOf()},'Your progress from your other computer is here'),
 sig:s=>JSON.stringify(Object.keys(s).sort().map(k=>[k,s[k]])),took(){},big:()=>toast('This is too big to follow your account','Save to a file',saveOut),
 ask:c=>c.late||job?toast('Your other computer has different progress','Choose',()=>acctAsk(c)):acctAsk(c)})}
/* both moved on. Whichever is not chosen becomes the "Go back" copy, so a wrong tap costs nothing */
function acctAsk(c){const when=new Date(c.at).toLocaleString([],{dateStyle:'medium',timeStyle:'short'}),pick=(f,other)=>async()=>{shut();copyPut(other(),1);try{await f();toast('Done. The other one is under Settings, Go back')}catch(e){toast('Your account can’t be reached. Try again in a moment')}};
 sheet('Two computers, two different saves',para('You played on both since they last met. Which one do you want to go on with? The other is kept for a week under Settings, Go back.'),
  h3('This computer'),para(`What is here now: ${saveSay(lessOf(stateNow(),LISTS))||'just your settings'}.`),btn('Go on with this one',pick(c.keep,()=>c.there),'go'),
  h3('Your other computer'),para(`From ${when}: ${saveSay(c.there)||'just your settings'}.`),btn('Go on with that one',pick(c.take,stateNow),'go'))}

/* ---------- how it was ---------- */
/* Saving by itself also saves the tweak you regret, so one copy is set aside when the toy opens. A copy younger than half a day stays, so
   closing and opening again never replaces the good one with the regretted one */
const COPY=LS+'-before',copyOf=()=>{try{const c=JSON.parse(localStorage.getItem(COPY));return c?.state&&+c.at?c:null}catch(e){return null}};
function copyAdd(state){if(gamesIs())return;const c=copyOf();if(c&&Date.now()-(c.put||c.at)<(c.put?6048e5:432e5))return;copyPut(state)}
function copyPut(state,put){const s={...state};NOTIN.forEach(k=>delete s[k]);try{localStorage.setItem(COPY,JSON.stringify({at:Date.now(),put:put&&Date.now(),state:s}))}catch(e){}}
/* in a full browser the copy makes room for the save itself */
function putSafe(k,t){try{localStorage.setItem(k,t);return true}catch(e){try{localStorage.removeItem(COPY);localStorage.setItem(k,t);return true}catch(e){return false}}}
const backBtn=()=>{const c=copyOf();return c&&btn('Go back',()=>{shut();swapState({...lessOf(localOf(),['syn']),...saveClean(c.state)},'Back to how it was')})},backSay=()=>{const c=copyOf();return c&&para(`“Go back” takes you to how it was on ${new Date(c.at).toLocaleString([],{dateStyle:'medium',timeStyle:'short'})}.`)};

/* ---------- a file dropped on the page ---------- */
addEventListener('dragover',e=>{if([...e.dataTransfer?.types||[]].includes('Files')){e.preventDefault();e.dataTransfer.dropEffect='copy'}});
addEventListener('drop',async e=>{const f=e.dataTransfer?.files?.[0];if(!f)return;e.preventDefault();if(f.size>3e7)return toast('That file is too big to be a save');openShared(await f.text())});

/* ---------- settings ---------- */
const KEYS=[['Ctrl+Z','Undo'],['Ctrl+Shift+Z','Redo','workshop'],['Ctrl+S','Save','workshop soup'],['Ctrl+V','Open what you copied from another toy'],['A to K','Play the keys','workshop games'],['Esc','Close what is open']];
function setSheet(){const file=el('input',{type:'file',accept:'.json,.txt,application/json,text/plain',hidden:true,'aria-label':'Open a save file',onchange:async()=>{const f=file.files[0];if(f)openShared(await f.text())}}),vol=el('input',{type:'range',min:0,max:100,value:Math.round(S.vol*100),'aria-label':'Volume',oninput:()=>{S.vol=vol.value/100;tune();save()},onchange:()=>changed()});
 sheet('Settings',el('label',{className:'setrow'},el('span',{textContent:'Volume'}),vol),
  h3('Guessing'),el('div',{className:'row'},btn(S.guess?'Guess before I see: on':'Guess before I see: off',()=>{guessFlip();setSheet()})),
  h3('Your save'),para(acct?.on||acct?.choice?'Your progress is one record, replaced as you go. It is kept with your Claude account, where only you can read it, so it is there on any computer where you open this page signed in. This browser keeps a copy too. Playing never makes a file. Only “Save to a file” does.':'Your progress is one record kept inside this browser, replaced as you go. Playing never makes a file. Only “Save to a file” does, and it normally lands in your Downloads folder. Clearing this browser’s site data wipes the record, so save a file now and then.'),acct?.choice&&btn('Two different saves: choose',()=>acctAsk(acct.choice),'go'),backSay(),el('div',{className:'row'},btn('Save to a file',saveOut,'go'),btn('Open a file',()=>file.click()),backBtn(),file),
  el('details',{},el('summary',{textContent:'Keys'}),el('dl',{className:'keylist'},...KEYS.filter(k=>!k[2]||k[2].includes(TOY)).flatMap(([k,t])=>[el('dt',{},el('kbd',{textContent:k})),el('dd',{textContent:t})]))))}
/* a phone closes a page without a word, so the last moment to keep things is when it goes out of sight */
document.addEventListener('visibilitychange',()=>{if(document.hidden&&booted!==undefined&&Object.keys(P).length){if(soupIs()&&pot)potKeep();else keepState()}});
