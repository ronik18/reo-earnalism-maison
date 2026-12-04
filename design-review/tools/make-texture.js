// Pre-renders the paper and cloth tiles used by concept-bf (alpha WebP) so the browser never rasterises SVG filters at runtime.
const {chromium}=require('playwright');const fs=require('fs');
const tiles={
 'paper':`<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256"><filter id="a" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".035 .6" numOctaves="3" seed="3" stitchTiles="stitch"/><feColorMatrix values="0 0 0 0 .42 0 0 0 0 .30 0 0 0 0 .16 0 0 0 .34 -.06"/></filter><filter id="b" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="1.1" numOctaves="2" seed="8" stitchTiles="stitch"/><feColorMatrix values="0 0 0 0 .36 0 0 0 0 .24 0 0 0 0 .12 0 0 0 .22 0"/></filter><rect width="256" height="256" filter="url(#a)"/><rect width="256" height="256" filter="url(#b)"/></svg>`,
 'cloth':`<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256"><filter id="n" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="3" seed="4" stitchTiles="stitch"/><feColorMatrix values="0 0 0 0 .1 0 0 0 0 .02 0 0 0 0 .04 0 0 0 .5 -.12"/></filter><rect width="256" height="256" filter="url(#n)"/></svg>`};
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:256,height:256}});
for(const [k,svg] of Object.entries(tiles)){await p.setContent(`<body style="margin:0;background:transparent">${svg}</body>`);await p.screenshot({path:`/tmp/${k}.png`,omitBackground:true,clip:{x:0,y:0,width:256,height:256}})}
await b.close()})();
