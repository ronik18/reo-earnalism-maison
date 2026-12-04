// Re-render every page of every concept at 1440x900 and 390x844 (full page) into screenshots/concept-x/{page}-{w}.png
const http=require('http'),fs=require('fs'),path=require('path');const {chromium}=require('playwright');
const root=path.join(__dirname,'../prototypes'),out=path.join(__dirname,'../screenshots');const mime={'.html':'text/html','.css':'text/css','.js':'text/javascript','.json':'application/json','.jpg':'image/jpeg','.png':'image/png','.woff2':'font/woff2','.webp':'image/webp'};
const srv=http.createServer((q,r)=>{const f=path.join(root,decodeURIComponent(q.url.split('?')[0]));if(!fs.existsSync(f)||fs.statSync(f).isDirectory()){r.writeHead(404);return r.end()}r.writeHead(200,{'content-type':mime[path.extname(f)]||'x'});fs.createReadStream(f).pipe(r)});
srv.listen(0,'127.0.0.1',async()=>{const port=srv.address().port;const b=await chromium.launch();let n=0;
for(const c of ['concept-a','concept-b','concept-c','concept-d'])for(const pg of fs.readdirSync(path.join(root,c)).filter(f=>f.endsWith('.html')))for(const [w,h] of [[1440,900],[390,844]]){
 const ctx=await b.newContext({viewport:{width:w,height:h},deviceScaleFactor:1});const p=await ctx.newPage();await p.goto(`http://127.0.0.1:${port}/${c}/${pg}`,{waitUntil:'networkidle'});await p.evaluate(()=>document.fonts.ready);
 await p.evaluate(async()=>{for(let y=0;y<document.body.scrollHeight;y+=500){scrollTo(0,y);await new Promise(r=>setTimeout(r,40))}scrollTo(0,0)});await p.waitForTimeout(500);
 fs.mkdirSync(path.join(out,c),{recursive:true});await p.screenshot({path:path.join(out,c,pg.replace('.html','')+'-'+w+'.png'),fullPage:true});n++;await ctx.close()}
console.log('rendered',n,'screens');await b.close();srv.close()});
