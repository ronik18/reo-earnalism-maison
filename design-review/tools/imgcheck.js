// Scrolls every page to trigger lazy images, then reports any image that is still broken or any failed request.
const http=require('http'),fs=require('fs'),path=require('path');const {chromium}=require('playwright');
const root=path.join(__dirname,'../prototypes');const mime={'.html':'text/html','.css':'text/css','.js':'text/javascript','.json':'application/json','.jpg':'image/jpeg','.png':'image/png','.woff2':'font/woff2','.webp':'image/webp'};
const srv=http.createServer((q,r)=>{const f=path.join(root,decodeURIComponent(q.url.split('?')[0]));if(!fs.existsSync(f)||fs.statSync(f).isDirectory()){r.writeHead(404);return r.end()}r.writeHead(200,{'content-type':mime[path.extname(f)]||'x'});fs.createReadStream(f).pipe(r)});
srv.listen(0,'127.0.0.1',async()=>{const port=srv.address().port;const b=await chromium.launch();let bad=0,tot=0;
for(const c of ['concept-a','concept-b','concept-c','concept-d'])for(const pg of fs.readdirSync(path.join(root,c)).filter(f=>f.endsWith('.html')))for(const [w,h] of [[1440,900],[390,844]]){
 const ctx=await b.newContext({viewport:{width:w,height:h}});const p=await ctx.newPage();const fails=[];p.on('response',r=>{if(r.status()>=400)fails.push(r.status()+' '+r.url().slice(-50))});
 await p.goto(`http://127.0.0.1:${port}/${c}/${pg}`,{waitUntil:'networkidle'});
 await p.evaluate(async()=>{for(let y=0;y<document.body.scrollHeight;y+=400){scrollTo(0,y);await new Promise(r=>setTimeout(r,60))}scrollTo(0,0)});await p.waitForTimeout(800);
 const r=await p.evaluate(()=>{const im=[...document.images];return {n:im.length,broken:im.filter(i=>!i.complete||!i.naturalWidth).map(i=>i.currentSrc.slice(-40))}});tot+=r.n;
 if(r.broken.length||fails.length){bad++;console.log(c,pg,w,'BROKEN',JSON.stringify(r.broken),'FAILED',JSON.stringify(fails))}await ctx.close()}
console.log('checked',tot,'images across pages; pages with problems:',bad);await b.close();srv.close()});
