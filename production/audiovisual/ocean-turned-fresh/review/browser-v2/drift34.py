"""Advection across an illustrative section, with natural moving underwater photography."""
from field34 import *
from PIL import ImageChops,ImageFilter
Y=np.linspace(0,1,1080)
shade=Image.fromarray((np.clip(.09+.81*Y**.73,0,1)*255).astype('uint8')[:,None]).resize((1920,1080))
# The near-surface limb travels north, the colder deep limb south.
def render(im,i):
 t=(i+(244 if n==40 else 0))/24
 if n==40:
  # Look back at the real surface as the whole loop comes into view.
  im.paste(Image.new('RGB',im.size,(5,41,61)),mask=Image.fromarray(np.interp(np.arange(1080),[0,134,410,1080],[0,0,235,255]).astype('uint8')[:,None]).resize(im.size))
 im.paste((0,14,30),(0,0,1920,1080),shade)
 tracers=Image.new('RGB',(1920,1080))
 p=ImageDraw.Draw(tracers)
 def vec(v,k):
  a=v*2*np.pi
  sn=np.sin(a);cs=np.cos(a)
  z=.5+.5*np.tanh(1.62*sn+.29*np.sin(3*a+.3*t))
  x=933+cs*(667+29*k)+52*np.sin(3*a+t*.61+k*.3)+68*z
  y=284+517*z+35*k*(.33+z)+34*np.sin(4*a+t*.7+k*.5)+23*np.sin(2*a-.39*t)
  f=np.clip((z-.18)*1.61+np.maximum(cs-.77,0)*1.2,0,1)
  return x,y,f
 rng=np.random.default_rng(71)
 size=1600
 k=rng.normal(size=size).clip(-2.5,2.5)
 v=(rng.random(size)+t*(.054+k*.0035))%1
 x,y,f=vec(v,k);xp,yp,_=vec(v-.006,k)
 dx,dy=rng.normal(size=(2,size))*11
 power=rng.uniform(.28,.99,size)
 rgb=((1-f[:,None])*np.array([255,145,47])+f[:,None]*np.array([79,217,255]))*power[:,None]
 for j,col in enumerate(rgb.astype('uint8').tolist()):
  p.line((xp[j]+dx[j],yp[j]+dy[j],x[j]+dx[j],y[j]+dy[j]),tuple(col),width=2+j%5)
 glow=tracers.resize((480,270)).filter(ImageFilter.GaussianBlur(4)).resize(im.size)
 im.paste(ImageChops.screen(im,ImageChops.add(tracers.filter(ImageFilter.GaussianBlur(1)),glow)))
 d=ImageDraw.Draw(im)
 for v in [.27,.75,.985,.51]:
  a,b,c=vec(v,0);xx,yy,_=vec(v+.004,0)
  r=math.atan2(yy-b,xx-a)
  d.polygon([(a+49*math.cos(r+h),b+49*math.sin(r+h)) for h in (0,2.44,-2.44)],fill='white',outline='#0a2334',width=4)
 write(im,72,84,'Model   /   Ocean circulation')
 write(im,135,542,'South',52,True)
 write(im,1785,542,'North',52,True)
 if n==39:
  write(im,968,202,'Warm surface flow',63,True,'#ffcf90')
  if t>3.5:write(im,959,646,'Cold deep return',62,True,'#9fecff')
 else:write(im,959,515,'Net heat north',72,True,'#ffe5ac')
for n in [39,40]:
 if (out/f'{n}.json').exists():continue
 k='22248158' if n==39 else '92787550'
 p=D/A[k]['file'];assert sha(p)==A[k]['sha256']
 cut(n,p,'fps=24',7.25 if n==39 else 0,render,[k,'drift34'])
