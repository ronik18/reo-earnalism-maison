// Re-render Concept B+F pages into screenshots/concept-bf (full-page 1440/390, plus 3D reader states)
const {chromium}=require('playwright');const path=require('path');
const out=path.join(__dirname,'../screenshots/concept-bf/'),base='http://127.0.0.1:'+(process.env.PORT||8767)+'/concept-bf/';
(async()=>{const b=await chromium.launch();
async function open(url,w,h,dsf){const c=await b.newContext({viewport:{width:w,height:h},deviceScaleFactor:dsf||1});const p=await c.newPage();await p.goto(base+url,{waitUntil:'load'});await p.evaluate(()=>document.fonts.ready);return p}
async function lazy(p){await p.addStyleTag({content:'*{content-visibility:visible!important}'});await p.evaluate(async()=>{for(let y=0;y<document.body.scrollHeight;y+=500){scrollTo(0,y);await new Promise(r=>setTimeout(r,60))}scrollTo(0,0)});await p.waitForFunction(()=>[...document.images].every(i=>i.complete),null,{timeout:10000}).catch(()=>console.log('images pending'));await p.waitForTimeout(500)}
for(const [pg,name] of [['index.html','index'],['library.html','library'],['book.html','book'],['pass.html','pass'],['listen.html','listen'],['watch.html','watch'],['reader-scroll.html','reader'],['book.html?b=10','book-bengali']])
 for(const w of [1440,390]){if(name=='book-bengali'&&w==390)continue;const p=await open(pg,w,w==1440?900:844);await lazy(p);await p.screenshot({path:out+name+'-'+w+'.png',fullPage:true});await p.context().close();console.log(name,w)}
// 3D reader
let p=await open('reader.html',1440,900);await p.waitForTimeout(800);
await p.screenshot({path:out+'reader3d-1-cover-1440.png'});
for(let i=0;i<3;i++){await p.keyboard.press('ArrowRight');await p.waitForTimeout(1300)}
await p.screenshot({path:out+'reader3d-2-spread-1440.png'});
await p.keyboard.press('ArrowRight');await p.waitForTimeout(420);await p.screenshot({path:out+'reader3d-3-midturn-1440.png'});await p.context().close();
p=await open('reader.html',390,844,2);await p.waitForTimeout(800);await p.screenshot({path:out+'reader3d-4-cover-390.png'});
for(let i=0;i<3;i++){await p.keyboard.press('ArrowRight');await p.waitForTimeout(1300)}
await p.screenshot({path:out+'reader3d-5-page-390.png'});
await b.close();console.log('done')})();
