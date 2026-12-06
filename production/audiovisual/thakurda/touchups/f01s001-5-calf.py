import numpy as np, cv2
S="/home/user/reo-earnalism-maison/production/audiovisual/thakurda/stills/stills-d72bb0dd/f01s001-5--c1.png"
im=cv2.imread(S)
x0,y0,x1,y1=425,215,500,432
lab=cv2.cvtColor(im,cv2.COLOR_BGR2LAB).astype(np.float32)
L=lab[...,0]
ref=L[y0:y1,378:424]                      # the plain shin to the left of the stripe
base=np.median(ref); print("base L",base)
m=np.zeros(L.shape,np.uint8)
reg=L[y0:y1,x0:x1]
m[y0:y1,x0:x1]=((reg>base+10)&(np.arange(x0,x1)[None,:]<492)).astype(np.uint8)*255
m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((9,9),np.uint8))
m=cv2.dilate(m,np.ones((15,15),np.uint8))
# keep only the connected blob(s) touching the stripe core
n,lbl,st,_=cv2.connectedComponentsWithStats(m)
keep=np.zeros_like(m)
for i in range(1,n):
    if st[i,cv2.CC_STAT_AREA]>400: keep[lbl==i]=255
m=keep
print("mask px",int((m>0).sum()))
# per-row fill colour from the plain shin, smoothed down the leg
fillrow=np.zeros((im.shape[0],3),np.float32)
for y in range(y0,y1):
    fillrow[y]=np.median(im[y,378:424].reshape(-1,3),axis=0)
for c in range(3): fillrow[y0:y1,c]=cv2.GaussianBlur(fillrow[y0:y1,c].reshape(-1,1),(1,0),sigmaX=0.1,sigmaY=9).ravel()
rrow=np.zeros((im.shape[0],3),np.float32)
for y in range(y0,y1):
    rrow[y]=np.median(im[y,486:491].reshape(-1,3),axis=0)
for c in range(3): rrow[y0:y1,c]=cv2.GaussianBlur(rrow[y0:y1,c].reshape(-1,1),(1,0),sigmaX=0.1,sigmaY=9).ravel()
fill=np.repeat(fillrow[:,None,:],im.shape[1],axis=1)
xs=np.arange(im.shape[1],dtype=np.float32)
t=np.clip((xs-430)/58,0,1)**1.5
w=np.clip((np.arange(im.shape[0],dtype=np.float32)-330)/60,0,1)
mix=(w[:,None]*t[None,:])[...,None]
fill=fill*(1-mix)+rrow[:,None,:]*mix
soft=cv2.GaussianBlur(m,(0,0),4).astype(np.float32)/255
ramp=np.ones(im.shape[0],np.float32); ramp[372:]=np.clip(np.linspace(1,0,60),0,1).tolist()+[0]*(im.shape[0]-372-60)
ramp[:]=ramp*1.0
soft=(soft*ramp[:,None])[...,None]
res=(fill*soft+im.astype(np.float32)*(1-soft)).clip(0,255).astype(np.uint8)
cv2.imwrite("calf/mask.png",m); cv2.imwrite("calf/fixed.png",res)
crop=lambda a:cv2.resize(a[0:520,300:700],(800,1040),interpolation=cv2.INTER_LANCZOS4)
cv2.imwrite("calf/compare.png",np.hstack([crop(im),crop(res)]))
