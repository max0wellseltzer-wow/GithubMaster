/* Your progress follows your Claude account. One private record per person in the page's own store on claude.ai; the browser's copy stays
   the one the game runs on, so it is as fast as before and works without a connection. Shared by all the games: copy this file as it is.
   How it decides, each time the page opens, comes back into view, or is about to send:
     nothing in the account yet          send this one
     the account moved on, this did not  take the account's, quietly
     this moved on, the account did not  send this one
     both moved on                       ask once. The one not chosen is kept as the "Go back" copy */
'use strict';
function accountSave(o){
 /* o.key   the game's name, as in its save files          o.get()     the progress as a plain object, or null if it can't be read now
    o.v     the version of the save                        o.put(s)    put such an object in place of the one here
    o.fresh true if this browser had nothing yet           o.took()    say that the progress of another computer is here
    o.sig(s) what counts as progress, as text (optional)   o.ask({here,there,at,keep,take,late})  both moved on: let the person choose
    o.big() it is too large to follow (optional) */
 const M=o.key+'-account',MAX=25e4,born=Date.now();let doc=null,who='',busy=0,wait=0,again=0,open=null,told=0,first;const ready=new Promise(r=>first=r);
 const mem=()=>{try{const m=JSON.parse(localStorage.getItem(M));return m&&m.who===who?m:null}catch(e){return null}},note=(at,sig)=>{try{localStorage.setItem(M,JSON.stringify({who,at,sig}))}catch(e){}};
 const mark=s=>{const t=o.sig?o.sig(s):JSON.stringify(s);let a=5381,b=52711;for(let i=0;i<t.length;i++){const c=t.charCodeAt(i);a=a*33^c;b=b*31^c}return(a>>>0).toString(36)+(b>>>0).toString(36)+t.length.toString(36)};
 const through=async(s,b)=>new Uint8Array(await new Response(new Blob([b]).stream().pipeThrough(s)).arrayBuffer());
 const pack=async s=>{const b=await through(new CompressionStream('gzip'),JSON.stringify(s));let t='';for(let i=0;i<b.length;i+=8192)t+=String.fromCharCode(...b.subarray(i,i+8192));return btoa(t)};
 const unpack=async t=>JSON.parse(new TextDecoder().decode(await through(new DecompressionStream('gzip'),Uint8Array.from(atob(t),c=>c.charCodeAt(0)))));
 async function send(r){const s=o.get();if(!s)return;const x=await pack(s),sig=mark(s);if(x.length>MAX){if(!told){told=1;o.big?.()}return}const at=Math.max(Date.now(),(r?.at||0)+1);await doc.set({v:o.v||1,at,sig,x});note(at,sig);open=null}
 async function take(r,s){await o.put(s);const n=o.get();note(r.at,n?mark(n):r.sig);open=null}
 async function look(late){if(!doc)return;if(busy){again=1;return}busy=1;clearTimeout(wait);wait=0;try{const g=await doc.get();if(g.metadata?.fromCache)return;const s=o.get();if(!s)return;const r=g.exists?g.data():null,sig=mark(s),m=mem();
   if(!r)return void await send();if(r.sig===sig){note(r.at,sig);open=null;return}if(m&&r.at===m.at)return void await send(r);if(r.v>(o.v||1))return;
   const there=await unpack(r.x);if(m?m.sig===sig:o.fresh&&Date.now()-born<3e4){await take(r,there);o.took()}
   else{const was=open?.at===r.at;open={here:s,there,at:r.at,late,keep:()=>send(r),take:()=>take(r,there)};if(!was)o.ask(open)}}
  catch(e){}finally{busy=0;first();if(again){again=0;soon()}}}
 const soon=()=>{if(!doc||wait||open)return;wait=setTimeout(()=>{wait=0;const s=o.get();if(s&&mem()?.sig!==mark(s))look(1)},4000)};
 (async()=>{try{const c=window.claude,[db,user]=await Promise.all([c?.use?.('db'),c?.use?.('user')]);who=db&&user&&await user.id()||'';if(who){doc=db.doc(`data/users/${who}/save`);await look()}}catch(e){}first()})();
 document.addEventListener('visibilitychange',()=>{if(!document.hidden){if(!open)look()}else if(wait){clearTimeout(wait);wait=0;look(1)}});
 return{ready,changed:soon,get on(){return!!doc&&!!mem()},get choice(){return open}}}
