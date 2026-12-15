import numpy as np, random
from PIL import Image, ImageDraw, ImageFilter
SRC="film/film-01/stills/f01s001-9.png"   # the original candidate (run from the title root; output: touchups/f01s001-9-sleeve.png)
im=Image.open(SRC).convert("RGB"); W,H=im.size; S=3
mask=Image.new("L",(W*S,H*S),0); d=ImageDraw.Draw(mask)
def P(x,y): return (x*S,y*S)
# sleeve silhouette: cuff edge at the arm, widening to the frame's right edge
top=[(1090,309),(1170,303),(1260,292),(1344,282)]
bot=[(1344,402),(1270,388),(1170,366),(1072,358)]
d.polygon([P(*p) for p in top+bot],fill=255)
mask=mask.filter(ImageFilter.GaussianBlur(1.2*S)).resize((W,H),Image.LANCZOS)
# cloth shading: light from upper right window, shadow under
ys,xs=np.mgrid[0:H,0:W].astype(np.float32)
t=np.clip((ys-290)/115.0,0,1)                       # 0 top .. 1 bottom
base=np.zeros((H,W,3),np.float32)
light=np.array([226,164,78],np.float32); dark=np.array([128,78,34],np.float32)
base[:]=light*(1-t[...,None])+dark*t[...,None]
# soft folds: diagonal sine bands following the arm direction
fold=0.5+0.5*np.sin((ys*0.9+xs*0.30)/7.0+np.sin(xs/37.0)*1.6)
base*= (0.88+0.16*fold)[...,None]
# darker near the cuff (cloth wraps the arm) and a lighter rim at the cuff edge
cuff=np.clip((xs-1070)/70.0,0,1)
base*= (0.78+0.22*cuff)[...,None]
rng=np.random.default_rng(7); base+=rng.normal(0,2.2,(H,W,1))
cloth=Image.fromarray(np.clip(base,0,255).astype(np.uint8))
# cuff rim highlight line
rim=Image.new("L",(W*S,H*S),0); ImageDraw.Draw(rim).line([P(1090,309),P(1072,358)],fill=255,width=5*S)
rim=rim.filter(ImageFilter.GaussianBlur(1.5*S)).resize((W,H),Image.LANCZOS)
sh=mask.transform(mask.size,Image.AFFINE,(1,0,0,0,1,-9)).filter(ImageFilter.GaussianBlur(7))
imarr=np.asarray(im).astype(np.float32)*(1-0.38*(np.asarray(sh,np.float32)/255.0))[...,None]
im2=Image.fromarray(imarr.clip(0,255).astype(np.uint8))
out=Image.composite(cloth,im2,mask)
rimc=Image.new("RGB",(W,H),(226,176,116)); out=Image.composite(rimc,out,rim.point(lambda v:int(v*0.55)))
# match the still's grain/softness on the repaired part
out=Image.composite(out.filter(ImageFilter.GaussianBlur(0.6)),out,mask)
out.save("touchups/f01s001-9-sleeve.png")
