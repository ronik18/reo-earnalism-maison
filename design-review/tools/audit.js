// v2 change (after lazy-loading was added): 'broken' = image finished loading with zero size and a real URL (a failed load); not-yet-loaded lazy images are no longer counted. tools/imgcheck.js separately scrolls every page and reports 404s.
// Usage: NODE_PATH=$(npm root -g) node audit.js concept-a [--lh]
// Serves ../prototypes on a free loopback port and records measured evidence to ../evidence/<concept>.json
const http=require('http'),fs=require('fs'),path=require('path');
const {chromium}=require('playwright');
const axeSrc=fs.readFileSync(require.resolve('axe-core/axe.min.js'),'utf8');
const concept=process.argv[2], runLH=process.argv.includes('--lh');
const root=path.join(__dirname,'../prototypes');
const mime={'.html':'text/html','.css':'text/css','.js':'text/javascript','.json':'application/json','.jpg':'image/jpeg','.png':'image/png','.woff2':'font/woff2','.svg':'image/svg+xml'};
const srv=http.createServer((q,r)=>{let p=decodeURIComponent(q.url.split('?')[0]);const f=path.join(root,p);if(!f.startsWith(root)||!fs.existsSync(f)||fs.statSync(f).isDirectory()){r.writeHead(404);return r.end()}r.writeHead(200,{'content-type':mime[path.extname(f)]||'application/octet-stream'});fs.createReadStream(f).pipe(r)});
(async()=>{
 await new Promise(r=>srv.listen(0,'127.0.0.1',r)); const port=srv.address().port, base=`http://127.0.0.1:${port}/${concept}/`;
 const pages=fs.readdirSync(path.join(root,concept)).filter(f=>f.endsWith('.html')); const out={concept,date:new Date().toISOString(),pages:{}};
 const b=await chromium.launch();
 for(const pg of pages){
  const res={};
  for(const [w,h] of [[1440,900],[390,844],[320,640]]){
   const ctx=await b.newContext({viewport:{width:w,height:h}}); const p=await ctx.newPage(); const errs=[],ext=[];
   p.on('console',m=>m.type()==='error'&&errs.push(m.text().slice(0,120))); p.on('pageerror',e=>errs.push(String(e).slice(0,120)));
   p.on('request',r=>{if(!r.url().startsWith(`http://127.0.0.1:${port}`)&&!r.url().startsWith('data:'))ext.push(r.url())});
   await p.goto(base+pg,{waitUntil:'networkidle'}); await p.evaluate(()=>document.fonts.ready);
   await p.addScriptTag({content:axeSrc});
   const ax=await p.evaluate(async()=>{const r=await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}});return r.violations.map(v=>({id:v.id,impact:v.impact,n:v.nodes.length}))});
   const m=await p.evaluate(()=>{const de=document.documentElement;const tg=[...document.querySelectorAll('a[href],button,input,select,textarea,summary,[tabindex]:not([tabindex="-1"])')].filter(e=>{const r=e.getBoundingClientRect();const cs=getComputedStyle(e);return r.width>0&&r.height>0&&cs.visibility!=='hidden'});
    const u24=tg.filter(e=>{const r=e.getBoundingClientRect();return r.width<24||r.height<24}).map(e=>e.outerHTML.slice(0,70)),u44=tg.filter(e=>{const r=e.getBoundingClientRect();return r.width<44||r.height<44}).length;
    return {overflow:de.scrollWidth>de.clientWidth,h1:document.querySelectorAll('h1').length,noAlt:[...document.images].filter(i=>!i.hasAttribute('alt')).length,broken:[...document.images].filter(i=>i.complete&&!i.naturalWidth&&i.currentSrc).length,targets:tg.length,under24:u24,under44:u44,lang:de.lang,title:document.title,landmarks:['main','nav','header','footer'].filter(s=>document.querySelector(s)).join(',')}});
   // keyboard: tab through, focus indicator visible?
   let noFocus=0,tabs=0;for(let i=0;i<40;i++){await p.keyboard.press('Tab');const f=await p.evaluate(()=>{const e=document.activeElement;if(!e||e===document.body)return null;const cs=getComputedStyle(e);return {outline:cs.outlineStyle!=='none'&&parseFloat(cs.outlineWidth)>=2,shadow:cs.boxShadow!=='none'}});if(!f)break;tabs++;if(!f.outline&&!f.shadow)noFocus++}
   res[w]={axe:ax,...m,tabStops:tabs,focusNoIndicator:noFocus,consoleErrors:errs,externalRequests:ext};
   if(w===1440){ // reduced motion: any running animations/transitions >0.01s?
    const ctx2=await b.newContext({viewport:{width:w,height:h},reducedMotion:'reduce'});const p2=await ctx2.newPage();await p2.goto(base+pg,{waitUntil:'networkidle'});
    res.reducedMotionRunningAnimations=await p2.evaluate(()=>document.getAnimations().filter(a=>a.playState==='running'&&(a.effect.getComputedTiming().iterations===Infinity||a.effect.getComputedTiming().duration>50)).length);await ctx2.close();
    // 200% text zoom approximation via root font-size 200% at 1440 width
    await p.addStyleTag({content:'html{font-size:200%!important}'});await p.waitForTimeout(200);
    res.textZoom200={overflow:await p.evaluate(()=>document.documentElement.scrollWidth>document.documentElement.clientWidth)};
   }
   await ctx.close();
  }
  out.pages[pg]=res;
 }
 await b.close();
 if(runLH){const lh=require('lighthouse').default||require('lighthouse');const cl=require('chrome-launcher');out.lighthouse={};
  for(const pg of pages){const ch=await cl.launch({chromePath:'/opt/pw-browsers/chromium',chromeFlags:['--headless','--no-sandbox']});
   try{const r=await lh(base+pg,{port:ch.port,output:'json',logLevel:'error',onlyCategories:['performance','accessibility','best-practices']});const c=r.lhr.categories,a=r.lhr.audits;
    out.lighthouse[pg]={mobile_perf:c.performance.score,a11y:c.accessibility.score,bestPractices:c['best-practices'].score,LCPms:Math.round(a['largest-contentful-paint'].numericValue),CLS:+a['cumulative-layout-shift'].numericValue.toFixed(3),TBTms:Math.round(a['total-blocking-time'].numericValue),note:'lab, local server, simulated mobile throttling'}}catch(e){out.lighthouse[pg]={error:String(e).slice(0,100)}}
   await ch.kill();}}
 fs.mkdirSync(path.join(__dirname,'../evidence'),{recursive:true});fs.writeFileSync(path.join(__dirname,`../evidence/${concept}.json`),JSON.stringify(out,null,1));
 // summary
 let bad=[];for(const [pg,r] of Object.entries(out.pages)){for(const w of [1440,390,320]){const x=r[w];if(x.axe.length)bad.push(`${pg}@${w} axe:${x.axe.map(a=>a.id+'x'+a.n)}`);if(x.overflow)bad.push(`${pg}@${w} overflow`);if(x.noAlt||x.broken)bad.push(`${pg}@${w} img`);if(x.under24.length)bad.push(`${pg}@${w} under24:${x.under24.length}`);if(x.focusNoIndicator)bad.push(`${pg}@${w} focus:${x.focusNoIndicator}`);if(x.consoleErrors.length)bad.push(`${pg}@${w} console`);if(x.externalRequests.length)bad.push(`${pg}@${w} external`);if(x.h1!==1)bad.push(`${pg}@${w} h1=${x.h1}`)}
  if(r.reducedMotionRunningAnimations)bad.push(`${pg} reduced-motion:${r.reducedMotionRunningAnimations}`);if(r.textZoom200.overflow)bad.push(`${pg} zoom200 overflow`)}
 console.log(concept,'issues:',bad.length?'\n'+bad.join('\n'):'none');srv.close();
})();
