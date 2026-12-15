import cv2,numpy as np,sys
SRC='/home/user/reo-earnalism-maison/production/audiovisual/bharat-crossroads/series-ch01/stills/retouch/f01s015-17--c3-2.png'
DX,DY=int(sys.argv[1]),int(sys.argv[2]); OUT=sys.argv[3]
img=cv2.imread(SRC); h,w=img.shape[:2]
hsv=cv2.cvtColor(img,cv2.COLOR_BGR2HSV); H,Sa,V=[hsv[:,:,i].astype(int) for i in range(3)]
b0=cv2.imread('brushmask.png',0)
b=cv2.erode(b0,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(3,3)))
# region to replace = old brush + generous shadow zone (right/below)
rm=cv2.dilate(b0,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(55,55)))
rm=cv2.bitwise_or(rm,cv2.warpAffine(rm,np.float32([[1,0,28],[0,1,30]]),(w,h)))
# band (orange/teal/gold edge) must stay untouched
band=(((H>=3)&(H<=24)&(Sa>150)&(V>130))|((H>=70)&(H<=105)&(Sa>70)&(V>100)))
band[:, 830:]=False
band[560:,:]=False
band[cv2.dilate(b0,np.ones((5,5),np.uint8))>0]=False
band=cv2.dilate(band.astype(np.uint8)*255,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(9,9)))
# paper samples: outside rm, not band, not map ink (dark)
ok=(rm==0)&(band==0)&(V>150)&(Sa>120)
ys,xs=np.nonzero(ok); sel=np.random.RandomState(1).choice(len(xs),min(60000,len(xs)),replace=False); xs,ys=xs[sel],ys[sel]
X=np.stack([np.ones_like(xs),xs/w,ys/h,(xs/w)**2,(ys/h)**2,(xs/w)*(ys/h),],1).astype(np.float64)
gx,gy=np.meshgrid(np.arange(w)/w,np.arange(h)/h)
G=np.stack([np.ones_like(gx),gx,gy,gx**2,gy**2,gx*gy,],-1)
fill=np.zeros((h,w,3),np.float32)
for c in range(3):
    coef=np.linalg.lstsq(X,img[ys,xs,c].astype(np.float64),rcond=None)[0]
    fill[:,:,c]=(G@coef).astype(np.float32)
# grain: high-pass of clean paper
blur=cv2.GaussianBlur(img.astype(np.float32),(0,0),6); hp=img.astype(np.float32)-blur
tex=hp[40:290,300:540].copy()   # clean paper patch left-bottom? (checked visually)
T=np.tile(tex,(h//tex.shape[0]+1,w//tex.shape[1]+1,1))[:h,:w]
fill+=T*0.8
# soft mask for the replacement
repl=cv2.GaussianBlur(rm.astype(np.float32)/255,(0,0),14)
far=(cv2.dilate(b0,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(111,111)))==0)
far[:,1185:]=True
ink=((V<120)&far).astype(np.uint8)
ink=cv2.dilate(ink*255,np.ones((3,3),np.uint8))
repl=np.where((band>0)|(ink>0),0,repl)
core=cv2.GaussianBlur(cv2.dilate(b0,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(25,25))).astype(np.float32)/255,(0,0),3)
repl=np.maximum(repl,core)
for (x0,y0,x1,y1) in [(630,585,800,650),(920,280,1090,350)]:
    fm=np.zeros((h,w),np.float32); fm[y0:y1,x0:x1]=1; fm=cv2.GaussianBlur(fm,(0,0),6); repl=np.maximum(repl,fm)
plate=img.astype(np.float32)*(1-repl[:,:,None])+fill*repl[:,:,None]
a=cv2.GaussianBlur(b,(0,0),1.0).astype(np.float32)/255
M=np.float32([[1,0,DX],[0,1,DY]])
brush=cv2.warpAffine(img,M,(w,h),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT)
a2=cv2.warpAffine(a,M,(w,h),flags=cv2.INTER_LINEAR)
sh=cv2.warpAffine(a2,np.float32([[1,0,20],[0,1,24]]),(w,h)); sh=cv2.GaussianBlur(sh,(0,0),10)*0.42
out=plate*(1-sh[:,:,None]*np.array([0.5,0.58,0.66],np.float32))
out=out*(1-a2[:,:,None])+brush.astype(np.float32)*a2[:,:,None]
cv2.imwrite(OUT,np.clip(out,0,255).astype(np.uint8))
