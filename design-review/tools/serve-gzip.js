// usage: node tools/serve-gzip.js [port] -> static server for design-review/ with gzip on text assets (loopback only)
const http=require('http'),fs=require('fs'),path=require('path'),zlib=require('zlib');
const root=path.join(__dirname,'..'),port=+process.argv[2]||8766;
const T={'.html':'text/html; charset=utf-8','.css':'text/css','.js':'text/javascript','.json':'application/json','.svg':'image/svg+xml','.webp':'image/webp','.jpg':'image/jpeg','.png':'image/png','.woff2':'font/woff2'};
http.createServer((q,r)=>{let p=path.normalize(decodeURIComponent(q.url.split('?')[0])).replace(/^(\.\.[/\\])+/,'');let f=path.join(root,p);
fs.readFile(f,(e,b)=>{if(e){r.writeHead(404);return r.end()}const x=path.extname(f),h={'content-type':T[x]||'application/octet-stream'};
if(/\.(html|css|js|json|svg)$/.test(x)&&/gzip/.test(q.headers['accept-encoding']||'')){b=zlib.gzipSync(b);h['content-encoding']='gzip'}
h['content-length']=b.length;r.writeHead(200,h);r.end(b)})}).listen(port,'127.0.0.1');
