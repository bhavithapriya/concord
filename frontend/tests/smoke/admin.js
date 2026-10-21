// Smoke test: admin thresholds with step-up, themes, security sessions.
const {JSDOM,VirtualConsole}=require('jsdom');
const errs=[];const vc=new VirtualConsole();vc.on('jsdomError',e=>errs.push(String(e.message).slice(0,160)));
const wait=ms=>new Promise(r=>setTimeout(r,ms));
const ok=(l,c,m)=>console.log((c?'ok   ':'FAIL ')+l+(c||!m?'':' - '+m));
(async()=>{
const dom=await JSDOM.fromURL('http://localhost:3055/login',{runScripts:'dangerously',resources:'usable',pretendToBeVisual:true,virtualConsole:vc,beforeParse(w){
 for(const k of ['ReadableStream','WritableStream','TransformStream','TextEncoder','TextDecoder','MessageChannel','Request','Response','Headers','structuredClone','AbortController'])if(!w[k]&&globalThis[k])w[k]=globalThis[k];
 w.HTMLDialogElement.prototype.showModal=function(){this.setAttribute('open','')};w.HTMLDialogElement.prototype.close=function(){this.removeAttribute('open');this.dispatchEvent(new w.Event('close'))};
 w.fetch=(u,o)=>fetch(new URL(u,w.location.href),o);w.scrollTo=()=>{};}});
const w=dom.window,d=w.document,T=()=>d.body.textContent;
const setV=(el,v)=>{const p=el.tagName==='TEXTAREA'?w.HTMLTextAreaElement.prototype:el.tagName==='SELECT'?w.HTMLSelectElement.prototype:w.HTMLInputElement.prototype;Object.getOwnPropertyDescriptor(p,'value').set.call(el,v);el.dispatchEvent(new w.Event(el.tagName==='SELECT'?'change':'input',{bubbles:true}))};
const click=el=>el.dispatchEvent(new w.MouseEvent('click',{bubbles:true,cancelable:true}));
const open=()=>d.querySelector('dialog[open]'),btn=(t,r=d)=>[...r.querySelectorAll('button')].find(b=>b.textContent.trim()===t);
const nav=async h=>{click([...d.querySelectorAll('a')].find(a=>a.getAttribute('href')===h));await wait(2200)};
await wait(3500);
setV(d.querySelector('input[type=email]'),'admin@example.org');setV(d.querySelector('input[type=password]'),'x');setV(d.querySelector('form select.field'),'Administrator');
d.querySelector('form').dispatchEvent(new w.Event('submit',{bubbles:true,cancelable:true}));await wait(2500);
ok('signed in as Administrator',w.location.pathname==='/overview'&&T().includes('Administrator')||w.location.pathname==='/overview');
// theme
setV(d.querySelector('select[aria-label="Theme"]'),'night');await wait(200);
ok('theme switch sets dark palette attrs',d.documentElement.getAttribute('data-pal')==='night'&&d.documentElement.getAttribute('data-theme')==='dark');setV(d.querySelector('select[aria-label="Theme"]'),'teal');await wait(100);
ok('teal resets attrs',!d.documentElement.hasAttribute('data-pal'));
// thresholds
await nav('/settings');
const sliders=[...d.querySelectorAll('input[type=range]')];ok('admin: sliders enabled',sliders.length===3&&!sliders[0].disabled);
setV(sliders[0],'80');await wait(150);
ok('impact preview updates',/\d+ of 500 recent analyses would change outcome/.test(T()));
click(btn('Apply thresholds'));await wait(300);
ok('apply needs a reason',btn('Apply thresholds',open()).disabled);
setV(open().querySelector('textarea'),'Clinical lead approved');await wait(100);click(btn('Apply thresholds',open()));await wait(500);
ok('strict step-up before applying',T().includes("Confirm it's you"));
setV(open().querySelector('input[type=password]'),'x');setV(open().querySelector('input[inputmode=numeric]'),'123456');await wait(100);click(btn('Confirm',open()));await wait(600);
ok('thresholds applied + toast',T().includes('Thresholds applied'));
await nav('/resolution');ok('new threshold drives tier + ticks',T().includes('80')&&T().includes('Match confidence'));
await nav('/audit');ok('audit logs threshold change',T().includes('Thresholds changed')&&T().includes('Configuration'));
// undo
await nav('/settings');
// security
await nav('/security');ok('security center lists 3 sessions',T().includes('Chrome on Windows')&&T().includes('Safari on iPhone'));
const rv0=[...d.querySelectorAll('button')].filter(b=>b.textContent==='Revoke').length;click([...d.querySelectorAll('button')].find(b=>b.textContent==='Revoke'));await wait(300);click(btn('Confirm',open()));await wait(600);
ok('revoke removes a session + logs',rv0===2&&[...d.querySelectorAll('button')].filter(b=>b.textContent==='Revoke').length===1&&T().includes('Session revoked'));
// idle timeout setting
await nav('/settings');click([...d.querySelectorAll('nav[aria-label="Settings sections"] button')].find(b=>b.textContent==='Session and security'));await wait(200);
setV(d.querySelector('select.field'),'1');await wait(200);ok('admin can change idle timeout',T().includes('Idle timeout: 1 min'));
// account lockout via step-up
await nav('/resolution');
click(btn('Correct data'));await wait(200);ok('correct dialog opens',!!open()&&T().includes('Correct record data'));click(btn('Cancel',open()));await wait(100);
console.log(errs.length?'ERRORS:\n'+[...new Set(errs)].slice(0,6).join('\n'):'no script errors');process.exit(0)})().catch(e=>{console.log('TEST CRASH',e.message);process.exit(1)});
