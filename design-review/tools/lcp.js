// Diagnose LCP: node lcp.js concept page
const http=require('http'),fs=require('fs'),path=require('path');const cl=require('chrome-launcher');const lh=require('lighthouse').default||require('lighthouse');
const [,,concept,pg]=process.argv;const root=path.join(__dirname,'../prototypes');
const mime={'.html':'text/html','.css':'text/css','.js':'text/javascript','.json':'application/json','.jpg':'image/jpeg','.png':'image/png','.woff2':'font/woff2','.svg':'image/svg+xml','.webp':'image/webp','.avif':'image/avif'};
const srv=http.createServer((q,r)=>{const f=path.join(root,decodeURIComponent(q.url.split('?')[0]));if(!fs.existsSync(f)||fs.statSync(f).isDirectory()){r.writeHead(404);return r.end()}r.writeHead(200,{'content-type':mime[path.extname(f)]||'application/octet-stream'});fs.createReadStream(f).pipe(r)});
srv.listen(0,'127.0.0.1',async()=>{const port=srv.address().port;const ch=await cl.launch({chromePath:'/opt/pw-browsers/chromium',chromeFlags:['--headless','--no-sandbox']});
const r=await lh(`http://127.0.0.1:${port}/${concept}/${pg}`,{port:ch.port,output:'json',logLevel:'error',onlyCategories:['performance']});const a=r.lhr.audits;
console.log('LCP',Math.round(a['largest-contentful-paint'].numericValue),'FCP',Math.round(a['first-contentful-paint'].numericValue));
const el=a['largest-contentful-paint-element'].details?.items?.[0]?.items?.[0]?.node;console.log('element',el?.snippet?.slice(0,120));
const ph=a['lcp-breakdown-insight']||a['lcp-phases']||{};console.log(JSON.stringify((ph.details?.items||[]).map(i=>i.subpart?i.subpart+':'+Math.round(i.duration):i)).slice(0,400));
const net=a['network-requests'].details.items.map(i=>`${i.url.replace(/.*\/prototypes\//,'').replace(/^http:\/\/127.0.0.1:\d+\//,'')} ${Math.round(i.transferSize/1024)}KB ${Math.round(i.networkEndTime-i.networkRequestTime)}ms`);console.log(net.join('\n'));
console.log('render-blocking',JSON.stringify((a['render-blocking-resources']||a['render-blocking-insight']||{}).details?.items?.map(i=>i.url?.slice(-40)+':'+Math.round(i.wastedMs||0))));
await ch.kill();srv.close()});
