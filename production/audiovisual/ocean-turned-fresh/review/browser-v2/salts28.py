"""A magnified sample. Illustrate dissolved ions as markers inside a refractive sphere."""
from proof28 import *
from PIL import ImageFilter
import math
p=json.load(open('conform-27.json'))
src=D/p['assets']['92787551']['file']
h=digest(src)
assert h==p['assets']['92787551']['sha256']
W,H=1920,1080
radius=330
Y,X=np.mgrid[-radius:radius,-radius:radius].astype('f')/radius
Z=np.sqrt(np.maximum(0,1-X**2-Y**2))
fresnel=.04+.96*(1-Z)**4
sun=np.maximum(0,-.51*X-.61*Y+.605*Z)
glint=205*sun**96+37*sun**7
mist=np.stack([6+Z*4,26+Z*28,43+Z*46],axis=2)
mask=Image.fromarray((np.clip(Z*20,0,1)*255).astype('uint8'))
j=np.random.default_rng(731)
xyz=j.normal(size=(72,3))
xyz*=np.cbrt(j.random((72,1)))*.91/np.linalg.norm(xyz,axis=1)[:,None]
f=ImageFont.truetype(str(D/'earth-Inter-Bold.otf'),76)
dest=out/'4.mp4'
dig=hashlib.sha256()
def smooth(a):
 a=max(0,min(1,a));return a*a*(3-2*a)
with sp.Popen(['ffmpeg','-v','error','-ss','1','-i',str(src),'-vf','fps=24,scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080','-an','-frames:v','385','-pix_fmt','rgb24','-f','rawvideo','-'],stdout=sp.PIPE) as reader,sp.Popen(encode.replace('crf 12','crf 19').split()+[str(dest)],stdin=sp.PIPE) as enc:
 for i in range(385):
  t=i/24
  im=Image.frombytes('RGB',(W,H),reader.stdout.read(W*H*3))
  tag1=tag('Today   /   Seawater' if t<=7.4 else 'Model   /   Dissolved salts')
  im.paste(tag1,mask=tag1.getchannel('A'))
  if t>7.4:
   k=smooth((t-7.4)/1.28)
   a=np.asarray(im)
   x=round(647+31*math.sin(t*.4));y=503+round(16*math.sin(t*.92))
   ref=a[(y+Y*radius*(2*Z-.7)).astype(int),(x+X*radius*(2*Z-.7)).astype(int)]
   rgb=mist+ref*(.16+.44*fresnel)[:,:,None]+(glint+114*fresnel+14*np.sin(13*Y+t)*Z)[:,:,None]
   ball=Image.fromarray(np.uint8(rgb.clip(0,255)))
   d=ImageDraw.Draw(ball)
   theta=t*.49;c,s=math.cos(theta),math.sin(theta)
   points=sorted((c*w-s*u,c*u+s*w,v) for u,v,w in xyz)
   for m,(w,u,v) in enumerate(points):
    r=radius*(1+u);b=radius*(1+v)
    size=11*(1+.48*w)*(1-smooth((t-13.08)/1.4))
    if size<1:continue
    for q,clr in ((1.18,(87,64,39)),(1,(198,117,47)),(.82,(249,182,63)),(.52,(255,224,119)),(.21,(255,255,229))):
     e=q*size
     d.ellipse((r-e,b-e,r+e,b+e),fill=tuple(int(l*(.84+w*.16)) for l in clr));r-=size*.13;b-=size*.12
   layer=im.copy()
   layer.paste(ball,(x-radius,y-radius),mask)
   overlay=tag('Model   /   Dissolved salts')
   d=ImageDraw.Draw(overlay)
   for j1,line in enumerate(['1 kg seawater','~35 g salts']):
    d.rounded_rectangle((1070,365+148*j1,1728,484+148*j1),20,fill=(3,22,34,249))
    d.text((1399,421+148*j1),line,font=f,fill='white' if not j1 else '#ffca68',anchor='mm')
   layer.paste(overlay,mask=overlay.getchannel('A'))
   im=Image.blend(im,layer,k)
  b=im.tobytes();dig.update(b);enc.stdin.write(b)
assert not reader.returncode and not enc.returncode
dest.with_suffix('.json').write_text(json.dumps(dict(file=str(dest),assets=['92787551','salts28'],sha256=digest(dest),source_sha256=h,overlay_sha256=None,composited_rgb_sha256=dig.hexdigest()),indent=2)+'\n')
