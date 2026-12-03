// usage: node tools/jank.js <concept> ; measures frame pacing under 4x CPU throttle (lab, not field data)
const {chromium}=require('playwright');
(async()=>{const c=process.argv[2]||'concept-bf';const b=await chromium.launch();const out={};
for(const [name,w,h,mobile] of [['d',1440,900,false],['m',390,844,true]]){
 const ctx=await b.newContext({viewport:{width:w,height:h},hasTouch:mobile,deviceScaleFactor:mobile?2:1});const p=await ctx.newPage();const cdp=await ctx.newCDPSession(p);
 await cdp.send('Emulation.setCPUThrottlingRate',{rate:4});await cdp.send('Performance.enable');
 const probe=`window.__f=[];(function t(l){requestAnimationFrame(n=>{if(l)window.__f.push(n-l);t(n)})})(0)`;
 async function stats(label){const f=await p.evaluate(()=>{const a=window.__f.slice();window.__f=[];return a});
  if(!f.length)return null;const s=f.slice().sort((x,y)=>x-y);return {label,frames:f.length,p50:+s[Math.floor(s.length*.5)].toFixed(1),p95:+s[Math.floor(s.length*.95)].toFixed(1),max:+s[s.length-1].toFixed(1),over33:f.filter(x=>x>33).length}}
 async function metrics(){const m=(await cdp.send('Performance.getMetrics')).metrics;const g=k=>(m.find(x=>x.name==k)||{}).value||0;return {nodes:g('Nodes'),layouts:g('LayoutCount'),recalc:g('RecalcStyleCount'),layoutMs:+(g('LayoutDuration')*1000).toFixed(0),styleMs:+(g('RecalcStyleDuration')*1000).toFixed(0),scriptMs:+(g('ScriptDuration')*1000).toFixed(0)}}
 const r={};
 // reader turn
 await p.goto(`http://127.0.0.1:8765/prototypes/${c}/reader.html`);await p.waitForTimeout(1500); if(process.env.CSS)await p.addStyleTag({content:process.env.CSS});
 if(await p.evaluate(()=>!!window.__go)){await p.evaluate(probe);const m0=await metrics();
  for(const t of [1,2,3,2]){await p.evaluate(t=>window.__go(t),t);await p.waitForTimeout(1250)}
  r.readerTurn=await stats('4 page turns');const m1=await metrics();r.readerMetrics={nodes:m1.nodes,layoutsDelta:m1.layouts-m0.layouts,styleDelta:m1.recalc-m0.recalc,layoutMs:m1.layoutMs-m0.layoutMs,styleMs:m1.styleMs-m0.styleMs}}
 // scroll home
 await p.goto(`http://127.0.0.1:8765/prototypes/${c}/index.html`);await p.waitForTimeout(1200);await p.evaluate(probe);
 await p.evaluate(async()=>{const H=document.documentElement.scrollHeight;for(let y=0;y<H;y+=140){scrollTo(0,y);await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))}});
 r.homeScroll=await stats('home scroll');r.homeMetrics=await metrics();
 out[name]=r;await ctx.close()}
console.log(JSON.stringify(out,null,1));await b.close()})()
