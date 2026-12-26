"""Original Ocean animatic art. No external textures or text. Not a final plate."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFilter
import numpy as np
from eav import rightsintake
P=Path(__file__).resolve()
def picture(frame):
    rightsintake.require(P.parent/'rights/assets.json',[P])
    if not isinstance(frame,int) or not 0<=frame<192: raise ValueError(frame)
    w,h=1920,1080
    t=frame/24
    y,x=np.mgrid[:h,:w].astype('f')
    rng=np.random.default_rng(23)
    glow=np.exp(-((x-1340)**2+(y-433)**2)/210000)
    light=np.minimum(1,y/740)**2
    sky=np.stack([5+39*light+53*glow,12+69*light+49*glow,26+79*light+29*glow],-1)
    def canvas(a):return Image.fromarray(np.uint8(np.clip(a,0,255)))
    im=canvas(sky)
    d=ImageDraw.Draw(im)
    for i in range(280):
        a=int(rng.uniform(0,w));b=int(rng.uniform(0,460))
        d.point((a,b),(100,127,147))
    for a in range(0,w,39):
        d.rectangle((a,717-int(rng.uniform(6,60)),a+39,780),(23,44,59))
        d.ellipse((a,699,a+4,701),(234,159,76))
    for a in (126,516,991,1573):
        c=(30,49,64)
        d.line([(a,700),(a+54,291),(a+130,700)],c,12)
        d.line([(a-115,397),(a+267,397)],c,14)
        d.line([(a-115,397),(a+54,291),(a+267,397)],c,4)
        d.line([(a+180,397),(a+180,456)],c,3)
    im=im.filter(ImageFilter.GaussianBlur(3))
    d=ImageDraw.Draw(im)
    # 10 m draught at 20 px/m. World water plane remains fixed.
    u=max(0,min(1,(t-2)/3))
    dy=round(5*u*u*(3-2*u))
    def box(a,b,c,e,col):d.rectangle((a,b+dy,c,e+dy),col)
    for j in range(13):
        top=425+int(rng.integers(0,3))*42
        for b in range(top,594,42):
            a=454+j*86
            col=[(110,61,48),(36,68,78),(50,89,101),(120,84,58)][int(rng.integers(0,4))]
            box(a,b,a+83,b+40,col)
            box(a,b,a+83,b+1,(170,146,111))
            for k in range(4,82,5):box(a+k,b+3,a+k+1,b+39,tuple(int(v*.68) for v in col))
    for a,b,c,e,col in [(260,412,435,595,(131,146,144)),(234,394,455,437,(55,74,85)),(251,386,444,394,(218,191,147)),(318,298,327,388,(33,44,52)),(296,323,359,328,(45,58,66)),(215,473,255,591,(105,49,38))]:box(a,b,c,e,col)
    for a in range(248,447,22):box(a,404,a+14,418,(255,207,132))
    for b in range(459,580,33):
        for a in range(276,425,26):box(a,b,a+10,b+14,(43,57,65))
    for a in (175,1606):
        box(a,451,a+5,595,(28,46,56));box(a,449,a+5,453,(255,216,159))
    hull=[(133,576),(467,598),(1514,598),(1595,559),(1790,547),(1724,711),(1631,808),(258,808),(186,715)]
    d.polygon([(a,b+dy) for a,b in hull],(18,32,43))
    d.line([(a,b+dy) for a,b in hull[:5]],(216,160,104),5)
    for a in range(258,1640,55):box(a,621,a+1,732,(28,42,51))
    for a in range(287,1610,81):box(a,633,a+15,638,(5,16,25))
    box(246,708,1705,800,(116,47,37))
    box(248,736,1698,738,(255,216,141))
    for j in range(5):box(1450,710+5*j,1464,711+5*j,(228,197,157))
    arr=np.asarray(im).astype('f')
    v=y[740:]-740
    a=x[740:]
    wave=np.sin(.25*v+.004*a+t)+.5*np.sin(.81*v-.028*a-1.7*t)
    ix=np.clip(a+wave*(1+v*.07),0,w-1).astype(int)
    iy=np.clip(739-v*.87-wave*(2+v*.055),0,739).astype(int)
    arr[740:]=arr[iy,ix]*.32+np.array([1,8,14])+np.maximum(wave,0)[...,None]**7*np.array([1,1.9,2.4])
    return canvas(arr)
