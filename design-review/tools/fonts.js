// Lists font files each page downloads (KB) and which element families use them. Usage: node fonts.js
const http=require('http'),fs=require('fs'),path=require('path');const {chromium}=require('playwright');
const root=path.join(__dirname,'../prototypes');const mime={'.html':'text/html','.css':'text/css','.js':'text/javascript','.json':'application/json','.jpg':'image/jpeg','.png':'image/png','.woff2':'font/woff2','.webp':'image/webp'};
const srv=http.createServer((q,r)=>{const f=path.join(root,decodeURIComponent(q.url.split('?')[0]));if(!fs.existsSync(f)||fs.statSync(f).isDirectory()){r.writeHead(404);return r.end()}r.writeHead(200,{'content-type':mime[path.extname(f)]||'x'});fs.createReadStream(f).pipe(r)});
srv.listen(0,'127.0.0.1',async()=>{const port=srv.address().port;const b=await chromium.launch();const sum={};
for(const c of ['concept-a','concept-b','concept-c','concept-d'])for(const pg of fs.readdirSync(path.join(root,c)).filter(f=>f.endsWith('.html'))){
 const ctx=await b.newContext({viewport:{width:412,height:823}});const p=await ctx.newPage();const fonts=[];
 p.on('response',async r=>{if(/\.woff2/.test(r.url())){const l=+(r.headers()['content-length']||0);fonts.push(r.url().split('/').pop().replace(/-(latin|bengali).*/,'')+' '+Math.round(l/1024)+'KB')}});
 await p.goto(`http://127.0.0.1:${port}/${c}/${pg}`,{waitUntil:'networkidle'});await p.waitForTimeout(400);
 const tot=fonts.reduce((a,x)=>a+parseInt(x.split(' ').pop()),0);console.log(c.replace('concept-',''),pg.padEnd(16),String(tot).padStart(4)+'KB',fonts.join(', '));await ctx.close()}
await b.close();srv.close()});
