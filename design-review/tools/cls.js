// Reports layout-shift entries with their source elements. Usage: node cls.js concept page [cpuSlowdown]
const http=require('http'),fs=require('fs'),path=require('path');const {chromium}=require('playwright');
const [,,concept,pg,slow]=process.argv;const root=path.join(__dirname,'../prototypes');
const mime={'.html':'text/html','.css':'text/css','.js':'text/javascript','.json':'application/json','.jpg':'image/jpeg','.png':'image/png','.woff2':'font/woff2','.webp':'image/webp'};
const srv=http.createServer((q,r)=>{const f=path.join(root,decodeURIComponent(q.url.split('?')[0]));if(!fs.existsSync(f)||fs.statSync(f).isDirectory()){r.writeHead(404);return r.end()}setTimeout(()=>{r.writeHead(200,{'content-type':mime[path.extname(f)]||'x'});fs.createReadStream(f).pipe(r)},+(process.env.DELAY||0))});
srv.listen(0,'127.0.0.1',async()=>{const port=srv.address().port;const b=await chromium.launch();
for(const [w,h] of [[412,823],[1440,900]]){const ctx=await b.newContext({viewport:{width:w,height:h}});const p=await ctx.newPage();
 if(slow){const c=await ctx.newCDPSession(p);await c.send('Emulation.setCPUThrottlingRate',{rate:+slow});await c.send('Network.enable');await c.send('Network.emulateNetworkConditions',{offline:false,latency:150,downloadThroughput:200000,uploadThroughput:90000})}
 await p.addInitScript(()=>{window.__s=[];new PerformanceObserver(l=>{for(const e of l.getEntries())window.__s.push({v:+e.value.toFixed(4),t:Math.round(e.startTime),input:e.hadRecentInput,src:(e.sources||[]).map(s=>(s.node&&(s.node.nodeName+'.'+(s.node.className||'')+' '+(s.node.id||'')))+' '+JSON.stringify(s.previousRect)+'->'+JSON.stringify(s.currentRect))})}).observe({type:'layout-shift',buffered:true})});
 await p.goto(`http://127.0.0.1:${port}/${concept}/${pg}`,{waitUntil:'networkidle'});await p.waitForTimeout(1500);
 const s=await p.evaluate(()=>window.__s);console.log(w,'CLS',s.filter(x=>!x.input).reduce((a,x)=>a+x.v,0).toFixed(3),JSON.stringify(s,null,1).slice(0,1400));await ctx.close()}
await b.close();srv.close()});
