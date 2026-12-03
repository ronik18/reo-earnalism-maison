// Renders every page of Concept D to ../../screenshots/concept-d/. Run from this folder: NODE_PATH=$(npm root -g) node shoot.js [width...]
const http=require('http'),fs=require('fs'),path=require('path');const {chromium}=require('playwright');
const root=path.join(__dirname,'..');const out=path.join(__dirname,'../../screenshots/concept-d');fs.mkdirSync(out,{recursive:true});
const mime={'.html':'text/html','.css':'text/css','.js':'text/javascript','.json':'application/json','.jpg':'image/jpeg','.png':'image/png','.woff2':'font/woff2'};
const srv=http.createServer((q,r)=>{const f=path.join(root,decodeURIComponent(q.url.split('?')[0]));if(!f.startsWith(root)||!fs.existsSync(f)||fs.statSync(f).isDirectory()){r.writeHead(404);return r.end()}r.writeHead(200,{'content-type':mime[path.extname(f)]||'application/octet-stream'});fs.createReadStream(f).pipe(r)});
const widths=process.argv.slice(2).map(Number).filter(Boolean);const W=widths.length?widths:[1440,390,320];
(async()=>{await new Promise(r=>srv.listen(0,'127.0.0.1',r));const base=`http://127.0.0.1:${srv.address().port}/concept-d/`;const b=await chromium.launch();
 const pages=fs.readdirSync(__dirname).filter(f=>f.endsWith('.html')).map(f=>f.replace('.html',''));
 for(const w of W){const ctx=await b.newContext({viewport:{width:w,height:w>800?900:844},deviceScaleFactor:1});const p=await ctx.newPage();
  for(const n of pages){await p.goto(base+n+'.html',{waitUntil:'networkidle'});await p.evaluate(()=>document.fonts.ready);
   await p.addStyleTag({content:'.chrome,.tabs{position:static!important;opacity:1!important}.reader .page{padding-top:24px!important}*{animation:none!important;transition:none!important}'});
   await p.screenshot({path:`${out}/${n}-${w}.png`,fullPage:true});}
  // rooms on home
  for(const r of ['evening','night']){await p.goto(base+'index.html');await p.evaluate(r=>localStorage.setItem('cd-room',r),r);await p.goto(base+'index.html',{waitUntil:'networkidle'});await p.addStyleTag({content:'.tabs{position:static!important}*{animation:none!important;transition:none!important}'});await p.screenshot({path:`${out}/index-${r}-${w}.png`,fullPage:true});await p.evaluate(()=>localStorage.clear())}
  await ctx.close()}
 await b.close();srv.close();console.log('rendered',pages.length,'pages x',W.join('/'))})();
