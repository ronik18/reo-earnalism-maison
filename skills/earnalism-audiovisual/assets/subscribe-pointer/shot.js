const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1920,height:1080}});
await p.goto('file://'+process.argv[2]+'/anim.html');await p.waitForTimeout(700);
const times=process.argv[3]?process.argv[3].split(',').map(Number):[...Array(108).keys()].map(i=>i/24);
for(const t of times){await p.evaluate(t=>render(t),t);const n=process.argv[3]?'t'+t.toFixed(2):('f'+String(Math.round(t*24)).padStart(3,'0'));
await p.screenshot({path:process.argv[2]+'/fr/'+n+'.png',omitBackground:true});}
await b.close();})();
