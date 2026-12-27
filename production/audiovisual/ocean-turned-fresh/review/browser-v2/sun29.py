"""Shot 25 only. Run from browser-v2 with the development directory as argument."""
from pathlib import Path
import hashlib,json,subprocess as sp,sys
from PIL import Image,ImageDraw,ImageFont
import numpy as np
D=Path(sys.argv[1])
base=Path('sessions/v28')
out=Path('sessions/v29/sun')
out.mkdir(exist_ok=True)
def digest(p):
 return hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert digest(base/'terms.html')=='a490f89a0736f1bb27f061885b368a4bb641585ec721bf8a982fc73c2f1a430f'
credit='Image courtesy of the Earth Science and Remote Sensing Unit, NASA Johnson Space Center'
logo=Image.open(D/'cut9/20.png').convert('RGBA')
logo.paste((0,0,0,0),(0,0,1600,1080))
font=ImageFont.truetype(str(D/'earth-Inter-Bold.otf'),57)
def tag(line):
 overlay=logo.copy()
 d=ImageDraw.Draw(overlay)
 d.rounded_rectangle((56,44,90+round(font.getlength(line)),132),16,fill=(3,22,34,240))
 d.text((74,88),line,font=font,anchor='lm',fill='white')
 return overlay
encode='ffmpeg -v error -nostdin -n -f rawvideo -pix_fmt rgb24 -s 1920x1080 -r 24 -i - -vf scale=out_color_matrix=bt709:out_range=tv -an -c:v libx264 -crf 12 -preset veryfast -threads 3 -pix_fmt yuv420p -colorspace bt709 -color_trc bt709 -color_primaries bt709 -video_track_timescale 24000'

assert digest(base/'sunrise.jpg')=='57b76bf9d38a27d174065c361b614292ee91d6a41fe2e3c41594e5bd6b660535'
assert digest('orbit27.cpp')=='2d83fe93e15bd0151af469ecaddf9aacbea3152daeae85cbc296b02d93911f85'
old=Path('cuts28/25.mp4').resolve()
assert digest(old)=='aff2d9fd06c507b674b2f196d9e7d51a2ad1abd448f2edcab0d106b5529ca778'
dst=Path('cuts29/25.mp4')
samples=[0,6,35,51,54,75,99,101]
def build():
 sp.run(['clang++','-std=c++17','-O3','sun29.cpp','-o',str(out/'ray')],check=True)
def draw(test=False):
 tex=sp.check_output(['ffmpeg','-v','error','-i',str(base/'sunrise.jpg'),'-vf','scale=3840:2560:flags=lanczos','-pix_fmt','rgb24','-f','rawvideo','-'])
 a=tag('Model   /   First polar winter')
 cmd=[str(out/('control' if test else 'ray')),'render']+(['101'] if test else [])
 with sp.Popen(cmd,stdin=sp.PIPE,stdout=sp.PIPE) as ray:
  ray.stdin.write(tex)
  ray.stdin.close()
  for j in ([101] if test else range(102)):
   im=Image.frombytes('RGB',(1920,1080),ray.stdout.read(6220800))
   im.paste(a,mask=a.getchannel('A'))
   if j in samples:im.save(out/('control.png' if test else f'raw{j}.png'))
   yield im.tobytes()
 assert not ray.returncode
def decode(path,tail=False):
 cmd=['ffmpeg','-v','error']+(['-ss','4.25'] if tail else [])+['-i',str(path),'-pix_fmt','rgb24','-f','rawvideo','-']
 with sp.Popen(cmd,stdout=sp.PIPE) as pp:
  for j in range(108 if tail else 210):
   b=pp.stdout.read(6220800)
   assert len(b)==6220800
   yield b
  assert not pp.stdout.read(1)
 assert not pp.returncode
def render():
 assert not dst.exists() and not dst.with_suffix('.json').exists()
 build()
 seq=hashlib.sha256()
 with sp.Popen(encode.split()+[str(out/'first.mp4')],stdin=sp.PIPE) as enc:
  for b in draw():
   enc.stdin.write(b)
   seq.update(b)
 assert not enc.returncode
 # Keep original native input for the copied GOP, as in sun28.py.
 assert digest('cuts27/25.mp4')=='c4ebf7c174c6ccf6e414fd182491dc55242341c67d72d354a0e7b86d9c543f10'
 for b in decode('cuts27/25.mp4',True):seq.update(b)
 (out/'seq.txt').write_text(seq.hexdigest())
 join()
def join():
 (out/'concat.txt').write_text(f"file first.mp4\nfile '{old}'\ninpoint 4.25\n")
 sp.run(['ffmpeg','-n','-v','error','-f','concat','-safe','0','-i',str(out/'concat.txt'),'-c','copy','-video_track_timescale','24000',str(out/'joined.mp4')],check=True)
 def tailhash(p):
  h=hashlib.sha256()
  for b in decode(p,True):h.update(b)
  return h.hexdigest()
 h=tailhash(old)
 assert h==tailhash(out/'joined.mp4')
 print('Greenland',h)
 with dst.open('xb') as f:f.write((out/'joined.mp4').read_bytes())
 rec=dict(file=str(dst),sha256=digest(dst),composited_rgb_sha256=(out/'seq.txt').read_text(),overlay_sha256=None,assets=['sun29','orbit27','rise28','13472'],source_sha256=digest('sun29.cpp'))
 with dst.with_suffix('.json').open('x') as f:f.write(json.dumps(rec,indent=2)+'\n')
 print(rec)
if len(sys.argv)==2:render()

def validate():
 # Independent observer-centric Cartesian rays. Integrate exact exponential
 # density along each solar chord with Gaussian quadrature split at shell knots.
 import math
 from numpy.polynomial.legendre import leggauss
 nodes,weights=leggauss(16)
 R=6378.137
 eye=R+430
 mol=np.array([.0058,.0135,.0331])
 oz=np.array([.00065,.00188,.000085])
 def density(h):
  return np.stack([np.exp(-h/8),np.exp(-h/1.2),np.maximum(0,1-abs(h-25)/15)],axis=-1)
 cross=np.stack([mol,np.full(3,.021),oz])
 def reference(k,h,az,ds=1.):
  theta=math.asin((R+h)/eye)
  beta=math.asin(R/eye)+(26*k/101-18)/math.sqrt(eye**2-R**2)
  ray=np.array([math.sin(theta)*math.cos(az),math.sin(theta)*math.sin(az),-math.cos(theta)])
  sun=np.array([math.sin(beta),0,-math.cos(beta)])
  c=ray@sun
  x=np.arange(-1280+ds/2,1280,ds)+eye*math.cos(theta)
  pts=np.array([0,0,eye])+x[:,None]*ray
  a=density(np.linalg.norm(pts,axis=1)-R)
  extinction=np.einsum("ij,jk->ik",a,cross)*ds
  trans=np.exp(-extinction.sum(0))
  tau=np.cumsum(extinction,axis=0)-.5*extinction
  proj=np.sum(pts*sun,axis=1)
  impact=np.linalg.norm(np.cross(pts,sun),axis=1)
  ok=(proj>=0)|(impact>=R)
  source=a[:,0,None]*mol*(1+c*c)*3/(16*np.pi)+a[:,1,None]*.021*.9*(1-.76**2)/(4*np.pi*(1+.76**2-1.52*c)**1.5)
  imp=impact[ok]
  start=proj[ok]
  knots=np.sqrt(np.maximum(0,(R+np.array([10,25,40,120]))**2-imp[:,None]**2))
  # Integral from solar projection to atmosphere exit, in km.
  total=np.zeros((len(start),3))
  left=start
  for right in [*(-knots[:,::-1].T),np.zeros_like(start),*knots.T]:
   use=right>left
   half=(right[use]-left[use])*.5
   z=left[use,None]+half[:,None]*(nodes+1)
   d=density(np.sqrt(imp[use,None]**2+z*z)-R)
   total[use]+=half[:,None]*np.einsum('ijk,j->ik',d,weights)
   left=np.maximum(left,right)
  return np.sum(np.exp(-tau[ok]-np.einsum("ij,jk->ik",total,cross))*source[ok],axis=0)*ds,trans
 data=np.loadtxt(sp.check_output([str(out/'ray')]).splitlines())
 result=[]
 for k,h,az,*actual in data:
  L,T=reference(k,h,az)
  result.append([k,h,az,*actual,*L,*T])
 a=np.array(result)
 assert np.isfinite(a).all()
 np.savetxt(out/'rays.csv',a,delimiter=',',header='frame,h,az,Lr,Lg,Lb,Tr,Tg,Tb,refLr,refLg,refLb,refTr,refTg,refTb')
 for m in (3,6):
  target=a[:,m+6:m+9]
  delta=abs(a[:,m:m+3]-target)
  print(m,'max abs',delta.max(0),'RMS',np.sqrt((delta**2).mean(0)),'peak normalized',delta.max(0)/target.max(0),'worst',a[delta.max(1).argmax()])
 print('refinement',np.max([abs(reference(*row[:3],ds=.25)[0]-row[9:12]) for row in a[::17]],axis=0))
if sys.argv[-1]=='validate':validate()

def retest():
 info=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(dst)]))['streams']
 assert len(info)==1
 print({k:info[0][k] for k in 'codec_name width height pix_fmt color_space r_frame_rate time_base duration nb_frames'.split()})
 assert digest(dst)==json.loads(dst.with_suffix('.json').read_text())['sha256']
 sp.run(['clang++','-std=c++17','-O3','-DNO_SCATTER_TEST','sun29.cpp','-o',str(out/'control')],check=True)
 list(draw(True))
 ref=base/'comparisons/R02.jpg'
 assert digest(ref)==json.load(open('reference28.json'))['comparisons'][1]['pair_sha256']
 compare=Image.new('RGB',(1440,810))
 crops=Image.new('RGB',(960,540))
 tail=hashlib.sha256()
 prev=None
 steps=[]
 for j,(b,v) in enumerate(zip(decode(dst),decode(old))):
  if j>=102:
   assert b==v
   tail.update(b)
   continue
  a=np.frombuffer(b,np.uint8).reshape(1080,1920,3)
  band=a[390:650].astype(float)
  if prev is not None:steps.append(abs(band-prev).mean())
  prev=band
  if j not in samples:continue
  raw=Image.open(out/f'raw{j}.png')
  enc=Image.fromarray(a)
  enc.save(out/f'enc{j}.png')
  err=abs(band-np.asarray(raw)[390:650])
  print(j,'band MAE p99 PSNR',err.mean(),np.percentile(err,99),10*np.log10(255**2/np.mean(err**2)))
  if j in (6,54,99):
   i=[6,54,99].index(j)
   for q,p in enumerate([Image.open(ref).crop((0,0,960,540)),Image.frombytes('RGB',(1920,1080),v),enc]):
    compare.paste(p.resize((480,270)),(480*q,270*i))
   for q,p in enumerate([raw,enc]):crops.paste(p.crop((635,445,1115,625)),(480*q,180*i))
  if j==101:
   ctrl=np.asarray(Image.open(out/'control.png'))[390:650]
   diff=np.asarray(raw)[390:650].astype(float)-ctrl
   print('control mean per channel, fraction changed, encoded vs control',diff.mean((0,1)),(diff.max(2)>0).mean(),abs(band-ctrl).mean())
 print('tail',tail.hexdigest(),'steps min median max',min(steps),np.median(steps),max(steps))
 compare.save(out/'compare.png')
 crops.save(out/'crops.png')
if sys.argv[-1]=='retest':retest()
