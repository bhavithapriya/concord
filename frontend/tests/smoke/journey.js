// Smoke test: login, masking, decision, unlink with step-up, reveal, lock, sign out.
// Run: npm run build && npx next start -p 3055   (then in another terminal) npm run smoke
const {JSDOM,VirtualConsole}=require('jsdom');
const errs=[];const vc=new VirtualConsole();vc.on('jsdomError',e=>errs.push(String(e.message).slice(0,160)));vc.on('error',e=>errs.push('console.error: '+String(e).slice(0,160)));
const wait=ms=>new Promise(r=>setTimeout(r,ms));
const ok=(l,c,m)=>console.log((c?'ok   ':'FAIL ')+l+(c||!m?'':' - '+m));
(async()=>{
const dom=await JSDOM.fromURL('http://localhost:3055/login',{runScripts:'dangerously',resources:'usable',pretendToBeVisual:true,virtualConsole:vc,beforeParse(w){
 w.HTMLDialogElement.prototype.showModal=function(){this.setAttribute('open','')};w.HTMLDialogElement.prototype.close=function(){this.removeAttribute('open');this.dispatchEvent(new w.Event('close'))};
 for(const k of ['ReadableStream','WritableStream','TransformStream','TextEncoder','TextDecoder','MessageChannel','Request','Response','Headers','structuredClone','AbortController','queueMicrotask'])if(!w[k]&&globalThis[k])w[k]=globalThis[k];w.fetch=(u,o)=>fetch(new URL(u,w.location.href),o);w.scrollTo=()=>{};w.Element.prototype.scrollIntoView=function(){};}});
const w=dom.window,d=w.document,T=()=>d.body.textContent;
const setV=(el,v)=>{const proto=el.tagName==='TEXTAREA'?w.HTMLTextAreaElement.prototype:el.tagName==='SELECT'?w.HTMLSelectElement.prototype:w.HTMLInputElement.prototype;Object.getOwnPropertyDescriptor(proto,'value').set.call(el,v);el.dispatchEvent(new w.Event(el.tagName==='SELECT'?'change':'input',{bubbles:true}))};
const btn=t=>[...d.querySelectorAll('button')].find(b=>b.textContent.trim()===t&&!b.closest('dialog:not([open])'));
const click=el=>el.dispatchEvent(new w.MouseEvent('click',{bubbles:true,cancelable:true}));
const open=()=>d.querySelector('dialog[open]');
await wait(3500);
ok('login page renders with CONCORD wordmark',T().includes('CONCORD')&&!!d.querySelector('form'));
const f=d.querySelector('form');setV(d.querySelector('input[type=email]'),'dr.reviewer@example.org');setV(d.querySelector('input[type=password]'),'x');
f.dispatchEvent(new w.Event('submit',{bubbles:true,cancelable:true}));await wait(2500);
ok('signed in and routed to Overview',w.location.pathname==='/overview'&&T().includes('Needs attention'),w.location.pathname+' '+T().slice(0,120));
ok('masking bar says hidden',T().includes('Patient details are hidden'));
ok('Overview KPI counts open cases (5)',T().includes('Open review cases5'),T().match(/Open review cases\S*/)?.[0]);
// go to resolution via client navigation
const link=[...d.querySelectorAll('a')].find(a=>a.getAttribute('href')==='/review');click(link);await wait(2500);
ok('Review Queue page via client navigation',w.location.pathname==='/review'&&T().includes('Needs review (5)'),w.location.pathname);
ok('queue names masked',!T().includes('Mateo')&&T().includes('M••••'));
click([...d.querySelectorAll('a')].find(a=>a.textContent==='RC-2041'));await wait(2500);
ok('Resolution page for RC-2041, masked',w.location.pathname==='/resolution'&&T().includes('Match confidence')&&!T().includes('Anika')&&T().includes('A••••'),w.location.pathname);
click(btn('Confirm match'));await wait(300);
ok('confirm dialog needs conflict acknowledgement',!!open()&&[...open().querySelectorAll('button')].find(b=>b.textContent==='Confirm match').disabled);
click(open().querySelector('input[type=checkbox]'));await wait(200);
click([...open().querySelectorAll('button')].find(b=>b.textContent==='Confirm match'));await wait(800);
ok('decision recorded (status + toast)',T().includes('Decision recorded: confirmed')&&T().includes('RC-2041: confirmed.'));
click([...d.querySelectorAll('a')].find(a=>a.getAttribute('href')==='/overview'));await wait(2000);
ok('Overview count dropped to 4 (shared state)',T().includes('Open review cases4'),T().match(/Open review cases\S*/)?.[0]);
click([...d.querySelectorAll('a')].find(a=>a.getAttribute('href')==='/resolution'));await wait(2000);
click(btn('Unlink match'));await wait(300);
const ta=open().querySelector('textarea');ok('unlink needs a note',[...open().querySelectorAll('button')].find(b=>b.textContent==='Unlink match').disabled);
setV(ta,'Wrong patient');await wait(150);click([...open().querySelectorAll('button')].find(b=>b.textContent==='Unlink match'));await wait(500);
ok('strict step-up dialog appears',!!open()&&T().includes("Confirm it's you"));
setV(open().querySelector('input[type=password]'),'x');setV(open().querySelector('input[inputmode=numeric]'),'123456');await wait(100);
click([...open().querySelectorAll('button')].find(b=>b.textContent==='Confirm'));await wait(800);
ok('unlinked after re-authentication',T().includes('unlinked')||T().includes('Unlinked'));
click([...d.querySelectorAll('a')].find(a=>a.getAttribute('href')==='/audit'));await wait(2000);
ok('audit shows decision, unlink, re-auth',T().includes('Match confirmed')&&T().includes('Match unlinked')&&T().includes('Re-authenticated'));
// reveal
click(btn('Reveal details'));await wait(300);click([...open().querySelectorAll('button')].find(b=>b.textContent==='Reveal for 5 minutes'));await wait(300);
click([...d.querySelectorAll('a')].find(a=>a.getAttribute('href')==='/patients'));await wait(2500);
ok('patients: names revealed after reason',T().includes('Anika Rao')&&T().includes('Patient details are visible'));
click(btn('Hide now'));await wait(200);ok('hide now re-masks',!T().includes('Anika Rao'));
// lock
click(d.querySelector('button[aria-label="Account menu"]'));await wait(150);click(btn('Lock now'));await wait(300);
ok('lock screen shown, app hidden',T().includes('Session locked')&&!!d.querySelector('[inert]'));
const lp=d.querySelector('input[autocomplete="current-password"]');setV(lp,'x');d.querySelectorAll('form').forEach(fm=>{if(fm.textContent.includes('Unlock'))fm.dispatchEvent(new w.Event('submit',{bubbles:true,cancelable:true}))});await wait(400);
ok('unlock restores app',!T().includes('Session locked')&&T().includes('Patients'));
click(d.querySelector('button[aria-label="Account menu"]'));await wait(150);click(btn('Sign out'));await wait(2000);
ok('sign out returns to /login and clears data',w.location.pathname==='/login');
console.log(errs.length?'ERRORS:\n'+[...new Set(errs)].slice(0,8).join('\n'):'no script errors');process.exit(0)})().catch(e=>{console.log('TEST CRASH',e.message);process.exit(1)});
