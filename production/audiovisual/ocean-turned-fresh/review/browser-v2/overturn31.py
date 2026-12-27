"""Vertical slice of the Atlantic. Advect streamline highlights along a sinking plume."""
from field31 import *
from PIL import ImageFilter
def layer(im,i,n):
 t=(i+(244 if n==40 else 0))/24
 # Perspective: deeper layers fall away under the narrow surface strip.
 y,x=np.mgrid[:270,:480].astype('f')
 d=np.maximum(y-52,0)
 u=x-.29*d
 ray=.40+.21*np.sin(u*.21+2*t)+.20*np.sin(u*.076-t)+.16*np.sin(u*.54-.84*t)
 light=np.clip(np.exp(-d*.016)*(.65+.35*ray),0,1)
 floor=237+9*np.sin(.029*x+.12*t)+2*np.sin(.291*x)+4*np.cos(.071*x)
 mist=np.clip((y-floor)*.52,0,1)
 val=np.stack((2+light*11,19+light*122,35+light*145),axis=-1)
 val+=mist[:,:,None]*(np.exp(-np.abs(y-floor)*.083)*12-9)[:,:,None]
 bg=Image.fromarray(val.clip(0,255).astype('uint8')).resize(im.size,Image.Resampling.BILINEAR)
 sea=im.crop((0,280,1920,570)).resize((1920,250))
 bg.paste(sea,(0,0),Image.fromarray(np.repeat(np.clip((244-np.arange(250))*6,0,255).astype('uint8')[:,None],1920,1)))
 im.paste(bg)
 def path(v,k):
  # North at right, south at left. Projected vertical scale is illustrative.
  a=v*2*math.pi
  r=math.sin(a);q=math.cos(a)
  z=.5+.5*math.tanh(1.82*r)
  x=959+641*math.tanh(1.39*q)+k*37*q+26*math.sin(3*a+.7*t+k*.5)
  y=341+465*z+32*k*r+17*math.cos(5*a-.81*t+k*.43)
  f=max(0,min(1,(z-.16)*1.52+.29*(q>.87)))
  color=tuple(int(a*(1-f)+b*f) for a,b in zip((255,134,63),(99,212,255)))
  return (x,y),color
 strokes=Image.new('RGB',im.size)
 p=ImageDraw.Draw(strokes)
 for j in range(23):
  k=(j-11)/6
  for h0 in range(100):
   v=(h0/100+t*.056+j*.107)%1
   (x0,y0),color=path(v,k);(x1,y1),_=path(v+.011,k)
   strength=.19+.74*(.5+.5*math.sin((v-t*.056)*math.pi*10+j*7.275))
   p.line((x0,y0,x1,y1),fill=tuple(int(c*strength) for c in color),width=5)
 from PIL import ImageChops
 glow=strokes.resize((480,270)).filter(ImageFilter.GaussianBlur(3)).resize(im.size)
 im.paste(ImageChops.screen(im,ImageChops.add(strokes,glow,scale=1.25)))
 p=ImageDraw.Draw(im)
 for v in [.24,.5,.76,0]:
  (x,y),c=path(v,0);(xx,yy),_=path(v+.006,0)
  a=math.atan2(yy-y,xx-x)
  p.polygon([(x+48*math.cos(a),y+48*math.sin(a)),(x+43*math.cos(a+2.4),y+43*math.sin(a+2.4)),(x+43*math.cos(a-2.4),y+43*math.sin(a-2.4))],fill='white',outline='#18415a',width=3)
 write(im,72,84,'Model   /   North Atlantic')
 write(im,135,573,'South',52,True)
 write(im,1785,563,'North',52,True)
 if n==39:
  write(im,968,235,'Warm surface flow',63,True,'#ffcf90')
  if t>3.5:write(im,959,690,'Cold deep return',62,True,'#9fecff')
 else:write(im,959,545,'Net heat north',72,True,'#ffe5ac')
if __name__=='__main__':
 for n,at in [(39,0),(40,244/24)]:
  if (out/f'{n}.json').exists():continue
  p=D/A['92787551']['file'];assert sha(p)==A['92787551']['sha256']
  cut(n,p,'fps=24',at,lambda im,i:layer(im,i,n),['92787551','overturn31'])
