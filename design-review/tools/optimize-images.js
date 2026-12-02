// Rewrites static <img> cover/logo markup across concept pages: webp srcset+sizes from measured layout widths,
// lazy-load below the fold, fetchpriority on the main above-the-fold cover, logo -> lossless webp.
// Usage: NODE_PATH=$(npm root -g) node optimize-images.js
const fs=require('fs'),path=require('path'),http=require('http');const {chromium}=require('playwright');
const root=path.join(__dirname,'../prototypes');const mime={'.html':'text/html','.css':'text/css','.js':'text/javascript','.json':'application/json','.jpg':'image/jpeg','.png':'image/png','.woff2':'font/woff2','.webp':'image/webp'};
const srv=http.createServer((q,r)=>{const f=path.join(root,decodeURIComponent(q.url.split('?')[0]));if(!fs.existsSync(f)||fs.statSync(f).isDirectory()){r.writeHead(404);return r.end()}r.writeHead(200,{'content-type':mime[path.extname(f)]||'application/octet-stream'});fs.createReadStream(f).pipe(r)});
srv.listen(0,'127.0.0.1',async()=>{const port=srv.address().port;const b=await chromium.launch();let n=0;
for(const c of ['concept-a','concept-b','concept-c','concept-d']){for(const pg of fs.readdirSync(path.join(root,c)).filter(f=>f.endsWith('.html'))){
 const file=path.join(root,c,pg);let html=fs.readFileSync(file,'utf8');const M={};
 for(const [w,h] of [[1440,900],[390,844]]){const ctx=await b.newContext({viewport:{width:w,height:h},javaScriptEnabled:false});const p=await ctx.newPage();await p.goto(`http://127.0.0.1:${port}/${c}/${pg}`,{waitUntil:'load'});
  M[w]=await p.$$eval('img',(ims,H)=>ims.map(i=>{const r=i.getBoundingClientRect();return {w:Math.round(r.width),top:Math.round(r.top+scrollY),fold:r.top<H&&r.width>0}}),h);await ctx.close()}
 const imgs=[...html.matchAll(/<img\b[^>]*>/g)];if(imgs.length!==M[1440].length){console.log('SKIP (img count mismatch)',c,pg,imgs.length,M[1440].length);continue}
 // pick the largest above-fold cover for fetchpriority
 let best=-1,bw=0;imgs.forEach((m,i)=>{if(/covers\/c\d\d\.jpg/.test(m[0])&&(M[1440][i].fold||M[390][i].fold)){const w=Math.max(M[1440][i].w,M[390][i].w);if(w>bw){bw=w;best=i}}});
 let out='',last=0;imgs.forEach((m,i)=>{let t=m[0];const mm=t.match(/covers\/c(\d\d)\.jpg/);
  if(mm&&!/srcset=/.test(t)){const nn=mm[1],w1=M[1440][i].w||0,w2=M[390][i].w||0,mx=Math.max(w1,w2)||160;
   const rel=t.match(/src="((?:\.\.\/shared\/)?)covers\//)?.[1]??'../shared/';const base=(t.match(/src="([^"]*)covers\//)||[,'../shared/'])[1]+'covers-opt/';
   const set=[160,240,320].map(w=>`${base}c${nn}-${w}.webp ${w}w`).join(', ');const sizes=w2&&w2!==w1?`(max-width: 700px) ${w2}px, ${w1||mx}px`:`${mx}px`;
   const fold=M[1440][i].fold||M[390][i].fold;let extra=` srcset="${set}" sizes="${sizes}"`;
   if(i===best)extra+=' fetchpriority="high"';else if(!fold&&!/loading=/.test(t))extra+=' loading="lazy"';if(!/decoding=/.test(t))extra+=' decoding="async"';
   if(!/\bwidth=/.test(t)&&mx>1)extra+=` width="${mx}" height="${Math.round(mx*1.5)}"`;
   t=t.replace(/<img\b/,'<img'+extra);n++}
  if(/shared\/logo\.png/.test(t)){t=t.replace('shared/logo.png','shared/logo.webp');n++}
  out+=html.slice(last,m.index)+t;last=m.index+m[0].length});out+=html.slice(last);fs.writeFileSync(file,out);console.log('ok',c,pg,'best',best)}}
await b.close();srv.close();console.log('rewrote',n,'tags')});
