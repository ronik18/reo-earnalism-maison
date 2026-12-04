const http=require('http'),fs=require('fs'),path=require('path');const cl=require('chrome-launcher');const lh=require('lighthouse').default||require('lighthouse');
const [,,concept,pg]=process.argv;const root=path.join(__dirname,'../prototypes');
const mime={'.html':'text/html','.css':'text/css','.js':'text/javascript','.json':'application/json','.jpg':'image/jpeg','.png':'image/png','.woff2':'font/woff2','.webp':'image/webp'};
const srv=http.createServer((q,r)=>{const f=path.join(root,decodeURIComponent(q.url.split('?')[0]));if(!fs.existsSync(f)||fs.statSync(f).isDirectory()){r.writeHead(404);return r.end()}r.writeHead(200,{'content-type':mime[path.extname(f)]||'x'});fs.createReadStream(f).pipe(r)});
srv.listen(0,'127.0.0.1',async()=>{const port=srv.address().port;const ch=await cl.launch({chromePath:'/opt/pw-browsers/chromium',chromeFlags:['--headless','--no-sandbox']});
const r=await lh(`http://127.0.0.1:${port}/${concept}/${pg}`,{port:ch.port,output:'json',logLevel:'error',onlyCategories:['performance']});const a=r.lhr.audits;
console.log('LCP',Math.round(a['largest-contentful-paint'].numericValue),'FCP',Math.round(a['first-contentful-paint'].numericValue));
for(const k of Object.keys(a).filter(k=>/lcp|largest|render-block|critical|network-dep/.test(k))){console.log('##',k,JSON.stringify(a[k].details||a[k].displayValue||'').slice(0,900))}
await ch.kill();srv.close()});
