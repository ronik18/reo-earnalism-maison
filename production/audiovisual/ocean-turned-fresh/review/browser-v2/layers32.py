"""Ocean winter. A continuous pair of live surfaces above a lit vertical slice."""
from field32 import *
def coverage(k,t,N):
 p=D/A[k]['file'];assert sha(p)==A[k]['sha256']
 return sp.Popen(['ffmpeg','-v','error','-threads','2','-ss',str(t),'-i',p,'-vf','fps=24,crop=960:1080:480:0','-frames:v',str(N),'-pix_fmt','rgb24','-f','rawvideo','-'],stdout=sp.PIPE)
Y,X=np.mgrid[:195,:240].astype('f')
X*=4;Y*=4
def column(im,t,left,iced):
 # Sample a strip of the actual surface for moving shafts, with depth attenuation.
 plate=im.crop((0,145,960,515))
 strip=np.asarray(plate.crop((0,296,960,362)).resize((240,1)).convert('L')).astype('f').ravel()
 phase=X*.009+t*1.2
 z=Y+6*np.sin(phase)+2*np.cos(.05*X-t)-36
 u=X-.29*z+9*np.sin(.02*z+.02*X+t)
 intensity=strip[np.clip((u/4).astype(int),0,239)]
 rays=(intensity/170+.34*np.sin(u*.05+t)+.12*np.sin(u*.21-2*t))*.45
 gleam=np.exp(-np.abs(z)*.12)
 band=np.clip((222-z+10*np.sin(.009*X-.8*t))*.08,0,1)*left*min(1,max(0,t*.42))
 e=np.exp(-np.maximum(z,0)/407)
 light=e*(.69+rays)
 rgb=np.stack((1+light*26+25*band,19+light*108+46*band,42+light*132+29*band),axis=-1)
 rgb+=gleam[:,:,None]*np.array([120,155,170])
 panel=Image.new('RGB',(960,1080))
 panel.paste(plate)
 panel.paste(Image.fromarray(rgb.clip(0,255).astype('uint8')).resize((960,780)),(0,300),Image.fromarray(np.clip((z+8)*17,0,255).astype('uint8')).resize((960,780)))
 d=ImageDraw.Draw(panel,'RGBA')
 for j in range(170):
  a=(j*.618033+t*(.006+.001*(j%9)))%1
  b=(j*.42381+t*(.024 if not left else 0))%1
  r=1+j%4
  x=a*960
  y=366+b*680+9*math.sin(a*27+t)
  d.ellipse((x-r,y-r,x+r,y+r),fill=(207,247,255,int(128*math.sin(math.pi*b)**.5)))
 if not left and not iced:
  for j in range(3):
   f=(t/5+j/3)%1
   y=414+360*f
   a=int(math.sin(f*math.pi)*247)
   d.line((479,y-65,479,y+2),fill=(252,192,100,a),width=11)
   d.polygon([(449,y),(509,y),(479,y+35)],fill=(255,205,127,a))
 return panel
for n in (29,30):
 N=S[n]['frames']
 if (out/f'{n}.json').exists():continue
 k='wave7' if n==29 else '92787551'
 q=coverage(k,8,N)
 if n==30:bay=sp.Popen(['sessions/v31/fresh','33',str(N)],stdout=sp.PIPE)
 def render(im,i):
  t=i/24+(283/24 if n==30 else 0)
  sea=Image.frombytes('RGB',(960,1080),q.stdout.read(960*1080*3))
  right=column(sea,t,False,n==30)
  if n==29:left=column(im.crop((480,0,1440,1080)),t,True,False)
  else:
   left=Image.frombytes('RGB',(1920,1080),bay.stdout.read(1920*1080*3)).crop((480,0,1440,1080))
  im.paste(left);im.paste(right,(960,0))
  d=ImageDraw.Draw(im)
  d.line((960,0,960,1080),fill='#d3f4fc',width=5)
  write(im,70,78,'Model   /   Cooling' if n==29 else 'Model   /   Freezing')
  for x,name in [(480,'Fresh water'),(1440,'Sea water')]:write(im,x,208,name,64,True)
  if n==29:
   write(im,480,444,'Below 4 °C',71,True,'#a1f7ff')
   if i>=63:write(im,480,699,'4 °C',69,True)
  else:
   if i>=49:write(im,480,382,'Ice',64,True)
   if i>=93:write(im,480,705,'Liquid',66,True)
   write(im,1440,693,'Liquid at 0 °C',64,True,'#ffdf9d')
 src='river' if n==29 else k
 cut(n,D/A[src]['file'],'fps=24',12 if n==29 else 8,render,['river',k] if n==29 else ['fresh31','orbit27',k])
 assert not q.wait()
 if n==30:assert not bay.wait()
