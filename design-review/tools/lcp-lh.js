// usage: node tools/lcp-lh.js <concept> <page...>  -> LCP, FCP and what is loaded (lab, simulated mobile)
const path=require('path');module.paths.unshift(path.join(__dirname,'node_modules'));
(async()=>{const lh=require('lighthouse').default||require('lighthouse');const cl=require('chrome-launcher');
const chrome=await cl.launch({chromeFlags:['--headless=new','--no-sandbox'],chromePath:process.env.CHROME_PATH});
for(const pg of process.argv.slice(3)){const r=[];for(let i=0;i<3;i++){const x=await lh('http://127.0.0.1:'+(process.env.PORT||8765)+'/prototypes/'+process.argv[2]+'/'+pg,{port:chrome.port,onlyCategories:['performance'],output:'json',logLevel:'error'});
const a=x.lhr.audits;r.push({lcp:Math.round(a['largest-contentful-paint'].numericValue),fcp:Math.round(a['first-contentful-paint'].numericValue),perf:x.lhr.categories.performance.score,bytes:a['total-byte-weight'].numericValue,reqs:a['network-requests'].details.items.length});}
r.sort((p,q)=>p.lcp-q.lcp);console.log(pg,'median',JSON.stringify(r[1]),'all LCP',r.map(z=>z.lcp).join(','))}
await chrome.kill()})()
