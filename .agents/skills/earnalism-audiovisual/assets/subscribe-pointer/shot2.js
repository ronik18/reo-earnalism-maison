const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1920,height:1080}});
await p.goto('file://'+process.argv[2]+'/anim2.html');
// public-site switch (contracts/public-site.json, owner 12 Dec 2026): hide the website's address until launch
const site=JSON.parse(require('fs').readFileSync((()=>{const P=require('path'),F=require('fs');for(let d=__dirname;;d=P.dirname(d)){const c=P.join(d,'contracts','public-site.json');if(F.existsSync(c))return c;if(P.dirname(d)===d)throw new Error('contracts/public-site.json not found');}})(),'utf8'));
if(typeof site.website_public!=='boolean')throw new Error('contracts/public-site.json: website_public must be true or false');
if(!site.website_public)await p.evaluate(()=>{const s=document.getElementById('site');if(s)s.remove();});await p.waitForTimeout(700);
const times=process.argv[3]?process.argv[3].split(',').map(Number):[...Array(284).keys()].map(i=>i/24);
for(const t of times){await p.evaluate(t=>render(t),t);const n=process.argv[3]?'t'+t.toFixed(2):('f'+String(Math.round(t*24)).padStart(3,'0'));
await p.screenshot({path:process.argv[2]+'/fr2/'+n+'.png',omitBackground:true});}
await b.close();})();
