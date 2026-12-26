// The "Coming next" card of master-v15/composite/rev_v17_card.js with "Coming next" at 60 px, was 46 (V22 second pass, L1).
// Same page and set-up as the skill's assets/subscribe-pointer/shot3.js; only a style override for this film is added, so the
// canonical template is not edited.  node card.js <config.json> <outdir>
const {chromium}=require('playwright');
const fs=require('fs'),path=require('path'),{pathToFileURL}=require('url');
const CSS='#next.centre{top:762px!important}.centre #kicker{font-size:60px!important}'+
 '.centre #title{font-size:96px!important;line-height:1.15!important}'+
 '.centre #line{font-size:58px!important;font-weight:600!important;color:#f1e8d6!important;line-height:1.2!important}';
(async()=>{
 const cfg=JSON.parse(fs.readFileSync(process.argv[2],'utf8')),out=process.argv[3];
 let d=__dirname;while(!fs.existsSync(path.join(d,'contracts','public-site.json'))){if(path.dirname(d)===d)throw new Error('contracts/public-site.json not found');d=path.dirname(d);}
 const site=JSON.parse(fs.readFileSync(path.join(d,'contracts','public-site.json'),'utf8'));
 cfg.site=site.website_public?site.address:null;
 cfg.fonts=pathToFileURL(path.join(d,'static','maison','fonts')).href;
 const b=await chromium.launch({args:['--allow-file-access-from-files']});
 const p=await b.newPage({viewport:{width:1920,height:1080},deviceScaleFactor:cfg.width/1920});
 await p.goto(pathToFileURL(path.join(d,'skills','earnalism-audiovisual','assets','subscribe-pointer','anim3.html')).href);
 await p.evaluate(c=>setup(c),cfg);
 await p.addStyleTag({content:CSS});
 const low=await p.evaluate(()=>Math.round(document.getElementById('line').getBoundingClientRect().bottom));
 console.log('sub-line bottom '+low);
 if(low>1040)throw new Error('the card runs off the frame');
 await p.screenshot({path:path.join(out,'card.png'),omitBackground:true});
 await b.close();
})().catch(e=>{console.error(e.message);process.exit(1);});
