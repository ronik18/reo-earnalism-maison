#!/usr/bin/env python3
"""Batch h derived stills, all deterministic: no generator, no GPU, no network. Reads accepted stills, edits none of them.

embrace   f01s028-embrace-composite.png, 2688x1512: the canon Kailas in tears (batch e's f01s028-8-nodrop.png, a
          paint-out of the adopted shot 8 still) and the young man seen from behind (f01s014-2, mirrored), cut out and laid
          before the window of the scene's own shot 3 still, thrown out of focus. The dark wrap is recoloured to the
          pale cloth he wears in shot 3; the garment below the still's frame, the collar's lower part and the outer ink
          lines are drawn here.
iris      f01s020-13-browniris.png: the adopted shot 13 still with its green irises turned brown (hue only).
collage   the title segment: skill script bookend_collage.py's own strip/overlay functions with one elder.

    python3 paint.py embrace iris      python3 paint.py collage <out.mp4>
"""
import sys
from pathlib import Path
import cv2,numpy as np
HERE=Path(__file__).resolve().parent
T=HERE.parents[4]/'production/audiovisual/thakurda'
R=str(T/'stills')+'/'
D=str(HERE.parent)+'/'
def cut(im,outer,inner,it=6):
    m=np.full(im.shape[:2],cv2.GC_BGD,np.uint8)
    cv2.fillPoly(m,[np.array(outer,np.int32)],cv2.GC_PR_FGD)
    k=np.zeros_like(m); cv2.fillPoly(k,[np.array(inner,np.int32)],1); m[k>0]=cv2.GC_FGD
    b=np.zeros((1,65));f=np.zeros((1,65)); cv2.setRNGSeed(1)
    cv2.grabCut(im,m,None,b,f,it,cv2.GC_INIT_WITH_MASK)
    a=((m==1)|(m==3)).astype(np.uint8)
    n,l,s,_=cv2.connectedComponentsWithStats(a); a=(l==1+np.argmax(s[1:,4])).astype(np.uint8)
    h=1-a; n,l,s,_=cv2.connectedComponentsWithStats(h,connectivity=4)
    for i in range(1,n):
        if s[i,4]<4000: a[l==i]=1
    return a
k=cv2.imread(D+'repair-assets-20261222e/stills/f01s028-8-nodrop.png')
ko=[(315,28),(265,120),(200,200),(205,300),(265,440),(230,450),(180,560),(90,625),(-5,690),(-5,735),(740,735),(690,700),(722,690),(745,600),(790,560),(808,510),(822,430),(800,330),(830,280),(825,220),(800,130),(770,70),(735,28)]
ki=[(330,36),(290,110),(270,195),(225,215),(225,300),(290,430),(330,450),(270,470),(200,560),(120,630),(10,700),(10,728),(690,728),(560,700),(680,690),(725,600),(780,520),(800,440),(780,330),(805,240),(780,130),(720,36)]
KA=cut(k,ko,ki)
n=cv2.imread(R+'retouch/f01s014-2--c1-1.png')
no=[(850,38),(750,75),(748,130),(765,190),(750,330),(768,430),(830,428),(836,455),(780,495),(620,595),(575,767),(1236,767),(1225,640),(1150,520),(1025,430),(1000,370),(1070,290),(1095,200),(1070,110),(1000,55),(900,38)]
ni=[(850,65),(790,100),(800,160),(790,210),(775,300),(782,410),(842,418),(850,450),(800,500),(640,605),(600,767),(1215,767),(1205,640),(1135,530),(1010,440),(990,365),(1050,280),(1075,200),(1050,130),(990,80),(900,60)]
NA=cut(n,no,ni)
S=2
# the young man's coat, closed on its own drawn outline
_o=[(1000,430),(1022,434),(1080,478),(1130,525),(1152,558),(1185,590),(1210,625),(1222,680),(1228,740),(1229,767),(579,767),(588,710),(600,655),(617,608),(640,590),(690,553),(740,520),(790,494),(838,450)]
_m=np.zeros_like(NA); cv2.fillPoly(_m,[np.array(_o,np.int32)],1)
NA=NA.copy(); NA[470:]=0; NA[_m>0]=1
CW,CH=1344*S,756*S
def recolor(im,a):
    """dark wrap -> white kurta, keeping its folds; collar lining (grey-green) kept."""
    hsv=cv2.cvtColor(im,cv2.COLOR_BGR2HSV); L=im.astype(np.float32)@np.array([.114,.587,.299],np.float32)
    yy,xx=np.mgrid[0:im.shape[0],0:im.shape[1]]
    reg=np.zeros(im.shape[:2],np.uint8)
    # garment side of the jaw/neck line, traced on the still
    g=[(305,440),(300,480),(290,500),(262,515),(258,540),(275,585),(330,650),(385,700),(440,740),(-5,740),(-5,600),(200,440)]
    cv2.fillPoly(reg,[np.array(g,np.int32)],1)
    g2=[(560,740),(563,712),(585,707),(640,706),(690,700),(740,740)]; cv2.fillPoly(reg,[np.array(g2,np.int32)],1)
    reg=(reg>0)&(a>0)
    Ls=cv2.bilateralFilter(L.astype(np.float32),7,8,4)
    f=np.interp(Ls,[9,15,18.5,22],[.80,.84,.93,.97]).astype(np.float32)[...,None]
    new=np.array([22,20,26],np.float32)*(1-f)+np.array([184,204,216],np.float32)*f
    grey=(hsv[...,2]>62)&~((np.mgrid[0:im.shape[0],0:im.shape[1]][1]>570)&(np.mgrid[0:im.shape[0],0:im.shape[1]][0]>700))                       # the lining band stays
    m=cv2.GaussianBlur((reg&~grey).astype(np.float32),(0,0),0.8)[...,None]
    return np.clip(im*(1-m)+new*m,0,255)
def crown(im,a):
    pad=90; H,W=im.shape[:2]
    I=np.zeros((H+pad,W,3),np.float32); I[pad:]=im; A=np.zeros((H+pad,W),np.uint8); A[pad:]=a
    # the still's frame cuts the crown at row 31: close it with the outline's own curve
    top=33+pad; xs=np.nonzero(A[top])[0]; x0,x1=xs[0],xs[-1]
    t=np.linspace(0,1,200)[:,None]
    P=[np.array(p,np.float32) for p in((x0,top),(x0+62,top-75),(x1-85,top-88),(x1,top))]
    c=(1-t)**3*P[0]+3*(1-t)**2*t*P[1]+3*(1-t)*t*t*P[2]+t**3*P[3]
    m=np.zeros_like(A); cv2.fillPoly(m,[np.round(c).astype(np.int32)],1); m[top+1:]=0
    row=cv2.GaussianBlur(I[top+4:top+12].mean(0,keepdims=True),(1,1),0)[0]
    for y in range(top+3,top-90,-1):
        d=top-y; sh=int(-0.10*max(d,0))
        r=np.roll(row,-sh,axis=0)
        s=(m[y]>0) if y<=top else (A[y]>0)&(np.arange(W)>x0+8)&(np.arange(W)<x1-8)
        lo,hi=x0+14,x1-14
        idx=np.clip(np.arange(W)-sh,lo,hi)
        I[y][s]=row[idx][s]
    A|=m
    return I,A
def place(I,A,M,line=0,skip=()):
    img=cv2.warpAffine(I.astype(np.float32),M,(CW,CH),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
    al=cv2.warpAffine(cv2.GaussianBlur(A.astype(np.float32),(0,0),1.1),M,(CW,CH),flags=cv2.INTER_LINEAR)
    al=np.clip((al-0.5)*3.2+0.35,0,1)
    if line:
        hard=(al>0.5).astype(np.uint8); cs,_=cv2.findContours(hard,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)
        ln=np.zeros((CH,CW),np.uint8)
        for c in cs:
            c=c[:,0].astype(np.float32); q=cv2.GaussianBlur(np.vstack([c[-15:],c,c[:15]]),(1,0),1,sigmaY=3) if len(c)>60 else c
            q=q[15:-15] if len(c)>60 else q
            keep=(q[:,1]>3)&(q[:,1]<CH-4)&(q[:,0]>3)&(q[:,0]<CW-4)
            for (x0,y0,x1,y1) in skip: keep&=~((q[:,0]>x0*S)&(q[:,0]<x1*S)&(q[:,1]>y0*S)&(q[:,1]<y1*S))
            qq=np.round(q*8).astype(np.int32)
            for i in np.nonzero(keep[:-2]&keep[2:])[0][::2]: cv2.line(ln,tuple(int(v) for v in qq[i]),tuple(int(v) for v in qq[i+2]),255,line,cv2.LINE_AA,3)
        l=(ln.astype(np.float32)/255)[...,None]
        img=img*(1-l)+np.array([18,16,24],np.float32)*l; al=np.maximum(al,l[...,0])
    return img,al
def over(bg,img,al): return bg*(1-al[...,None])+img*al[...,None]
CLOTH=np.array([184,204,216],np.float32); INK=(26,20,22)
def body(bg):
    """the kurta below the still's frame: one flat cloth shape, an open neck and a placket, in the still's own colours"""
    b=np.clip(bg,0,255).astype(np.uint8).copy(); P=lambda p:[np.round(np.array(p,np.float32)*S*8).astype(np.int32)]
    def fill(p,c): cv2.fillPoly(b,P(p),c,cv2.LINE_AA,3)
    def ln(p,w): cv2.polylines(b,P(p),False,INK,w,cv2.LINE_AA,3)
    c=tuple(float(v) for v in CLOTH*.97)
    sh=[(44,468),(20,500),(2,540),(-12,600),(-20,760)]
    fill(sh+[(700,760),(600,590),(520,560),(300,440)],c)
    fill([(330,540),(455,540),(436,590),(398,668),(368,610)],(28,44,92))      # neck in shade
    ln([(352,566),(372,612),(398,668)],6); ln([(440,566),(432,596),(398,668)],6); ln([(398,668),(396,760)],5)
    ln(sh,5); ln([(143,538),(137,620),(150,756)],5)
    return b.astype(np.float32)
def finish(o):
    b=np.clip(o,0,255).astype(np.uint8).copy(); P=lambda p:[np.round(np.array(p,np.float32)*S*8).astype(np.int32)]
    fill=lambda p,c: cv2.fillPoly(b,P(p),c,cv2.LINE_AA,3)
    def ln(p,w):
        p=np.array(p,np.float32); t=np.arange(len(p)); u=np.linspace(0,len(p)-1,60)
        q=np.stack([np.interp(u,t,p[:,i]) for i in(0,1)],1)
        for _ in range(12): q[1:-1]=(q[:-2]+2*q[1:-1]+q[2:])/4
        cv2.polylines(b,P(q),False,INK,w,cv2.LINE_AA,3)
    c=tuple(float(v) for v in CLOTH*.97); d=tuple(float(v) for v in CLOTH*.80); lin=(78,88,86); skin=(28,44,92)
    fill([(60,466),(44,474),(16,514),(-2,560),(-5,756),(398,756),(398,668),(352,570),(330,560),(300,556),(140,470)],c)
    fill([(434,566),(452,540),(520,546),(556,527),(640,490),(640,600),(640,756),(396,756),(398,668)],d)            # his chin's shade on the cloth
    fill([(359,560),(366,563),(404,556),(414,543),(436,533),(454,529),(446,562),(436,600),(400,676),(384,640),(358,580)],skin)
    fill([(240,380),(250,425),(276,494),(322,556),(284,560),(256,470),(236,400)],c)
    fill([(328,566),(330,540),(357,552),(359,572),(400,668),(399,700)],lin)                              # lining, both sides of the open neck
    fill([(430,578),(436,548),(455,538),(452,582),(399,700),(400,668)],lin)
    ln([(357,556),(362,590),(400,672)],5); ln([(433,552),(430,590),(400,672)],5)
    ln([(327,540),(332,574),(398,700),(396,760)],5); ln([(455,540),(450,590),(399,700)],5)
    ln([(190,394),(120,430),(44,470),(14,512),(-4,560)],5)
    ln([(166,406),(150,452),(143,520),(138,620),(150,760)],5)                                            # shoulder seam
    ln([(249,372),(262,430),(288,500),(326,552)],4)
    ln([(566,522),(600,508),(640,490)],5)
    ln([(456,532),(490,541),(525,543),(548,538),(563,522)],5)                                            # jaw
    return b.astype(np.float32)
def build(ks=.74,kx=45,ky=20,rot=7,ns=1.22,nx=318,ny=-88,kurta=True):
    # room: the window side of the scene's own shot 3 still, thrown out of focus
    r=cv2.imread(R+'adopt-f01s028-stills-209f6874da/f01s028-3--c1.png')[0:330,0:540].astype(np.float32)
    bg=cv2.GaussianBlur(cv2.resize(r,(CW,int(CW*330/540)),interpolation=cv2.INTER_CUBIC)[:CH],(0,0),26)
    K=recolor(k,KA) if kurta else k.astype(np.float32)
    I,A=crown(K,KA); A=A.copy(); A[-36:]=0
    # extend the garment to the bottom: repeat last clean row
    lr=732+90-3
    for y in range(lr,I.shape[0]): I[y]=I[lr-1]; A[y]=A[lr-1]
    px,py=640,600+90
    M=cv2.getRotationMatrix2D((px,py),-rot,ks*S); M[0,2]+=(kx+px*ks)*S-px; M[1,2]+=(ky+(py-90)*ks)*S-py
    img,al=place(I,A,M,line=5,skip=[(590,360,660,460),(560,140,660,260),(0,500,560,756)])
    bg=body(bg)
    out=over(bg,img,al)
    out=finish(out)
    F=n[:,::-1].astype(np.float32); FA=NA[:,::-1]
    M2=np.float32([[ns*S,0,nx*S],[0,ns*S,ny*S]])
    f,fa=place(F,FA,M2,line=6,skip=[(970,60,1060,440)])
    # contact shade of the young man on the old man's cheek and collar
    sh=cv2.GaussianBlur(fa,(0,0),22)*0.38; bm=np.zeros((CH,CW),np.uint8)
    cv2.fillPoly(bm,[np.array([(44,470),(300,440),(456,532),(556,527),(640,490),(700,520),(700,756),(-5,756),(-5,560)],np.int32)*S],1)
    al=np.maximum(al,cv2.GaussianBlur(bm.astype(np.float32),(0,0),1.2)); out=out*(1-(sh*al)[...,None])
    out=over(out,f,fa)
    return np.clip(out+.5,0,255).astype(np.uint8)

def iris():
    im=cv2.imread(R+'adopt-f01s020-stills-4e44e5212e/f01s020-13--c1.png'); o=im.copy(); hsv=cv2.cvtColor(im,cv2.COLOR_BGR2HSV)
    for x0,y0,x1,y1 in ((628,238,668,268),(718,254,752,284)):
        p=hsv[y0:y1,x0:x1]; m=(p[...,0]>45)&(p[...,0]<100)&(p[...,1]>50); q=p.copy(); q[...,0][m]=11
        w=cv2.cvtColor(q,cv2.COLOR_HSV2BGR); o[y0:y1,x0:x1][m]=w[m]
    return o

def collage(out):
    import subprocess,tempfile
    sys.path.insert(0,str(HERE.parents[4]/'skills/earnalism-audiovisual/software/scripts'))
    import bookend_collage as bc
    tiles={'elder':('adopt-f01s019-stills-107c4d9f2b/f01s019-16--c1.png',(0,6,1344,762)),
      'narrator':('stills-ed96d9b7-c2of4/f01s011-19--c1.png',(60,64,1200,705.25)),
      'friend':('stills-ed96d9b7-c3of4/f01s022-3--c1.png',(0,6,1344,762)),
      'hall':('stills-d1178c77/f01s001-3--c1.png',(0,6,1344,762)),
      'lamp':('stills-c6f3e085/f01s002-3--c1.png',(0,6,1344,762)),
      'village':('stills-ed96d9b7-c2of4/f01s015-3--c1.png',(0,6,1344,762))}
    with tempfile.TemporaryDirectory(dir=str(Path(out).resolve().parent)) as t:
        t=Path(t)
        for k_,(p,(x0,y0,x1,y1)) in tiles.items(): cv2.imwrite(str(t/f'{k_}.png'),cv2.imread(R+p)[int(y0):int(y1),x0:x1])
        bc.strip(t,['elder','narrator','friend'],t/'row1.png'); bc.strip(t,['hall','lamp','village'],t/'row2.png')
        bc.overlay(t/'text.png','ঠাকুর্দ্দা','রবীন্দ্রনাথ ঠাকুর')
        fc=("[0]crop=1920:540:x='t*60':y=0[a];[1]crop=1920:540:x='in_w-1920-t*60':y=0[b];[a][b]vstack,"
            "eq=brightness=-0.16:saturation=0.92,vignette=PI/5,format=yuv420p[bg];[2]format=rgba,fade=in:st=0.3:d=0.7:alpha=1[tx];"
            "[bg][tx]overlay=0:0:format=auto,format=yuv420p[v]")
        cmd=['ffmpeg','-v','error','-y']
        for x in ('row1','row2','text'): cmd+=['-loop','1','-framerate','24','-t','6','-i',str(t/f'{x}.png')]
        subprocess.run(cmd+['-filter_complex',fc,'-map','[v]','-frames:v','111','-an','-c:v','libx264','-preset','medium','-crf','15','-pix_fmt','yuv420p','-r','24',str(out)],check=True)

if __name__=='__main__':
    a=sys.argv[1:]
    if 'embrace' in a: cv2.imwrite(str(HERE/'stills/f01s028-embrace-composite.png'),build())
    if 'iris' in a: cv2.imwrite(str(HERE/'stills/f01s020-13-browniris.png'),iris())
    if 'collage' in a: collage(a[a.index('collage')+1])
