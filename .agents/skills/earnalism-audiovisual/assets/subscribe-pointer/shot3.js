// End sequence overlays: node shot3.js <config.json> <outdir>. Writes transparent PNGs from anim3.html:
// still modes write card.png; mode "cta" writes f0000.png.. for cfg.times. Offline (file: only).
const {chromium}=require('playwright');
const fs=require('fs'),path=require('path'),{pathToFileURL}=require('url');
(async()=>{
 const cfg=JSON.parse(fs.readFileSync(process.argv[2],'utf8')),out=process.argv[3];
 // public-site switch (contracts/public-site.json): the address only while the website is public
 let d=__dirname;while(!fs.existsSync(path.join(d,'contracts','public-site.json'))){if(path.dirname(d)===d)throw new Error('contracts/public-site.json not found');d=path.dirname(d);}
 const site=JSON.parse(fs.readFileSync(path.join(d,'contracts','public-site.json'),'utf8'));
 if(typeof site.website_public!=='boolean')throw new Error('contracts/public-site.json: website_public must be true or false');
 cfg.site=site.website_public?site.address:null;
 cfg.fonts=pathToFileURL(path.join(d,'static','maison','fonts')).href;
 const [w,h]=cfg.format==='16:9'?[1920,1080]:[1080,1920];
 const b=await chromium.launch({args:['--allow-file-access-from-files']});
 const p=await b.newPage({viewport:{width:w,height:h},deviceScaleFactor:cfg.width/w});
 await p.goto(pathToFileURL(path.join(__dirname,'anim3.html')).href);
 await p.evaluate(c=>setup(c),cfg);
 if(cfg.mode!=='cta')await p.screenshot({path:path.join(out,'card.png'),omitBackground:cfg.mode!=='more'});
 else for(let i=0;i<cfg.times.length;i++){await p.evaluate(t=>render(t),cfg.times[i]);
  await p.screenshot({path:path.join(out,'f'+String(i).padStart(4,'0')+'.png'),omitBackground:true});}
 await b.close();
})().catch(e=>{console.error(e.message);process.exit(1);});
