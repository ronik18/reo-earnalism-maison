from field31 import *
from PIL import ImageFilter
# Two adjacent example surfaces. The arrow paths illustrate vertical motion.
def arrow(d,x,y,dy,col):
 d.line((x,y,x,y+dy),fill=col,width=13)
 a=math.copysign(39,dy)
 d.polygon([(x-28,y+dy-a),(x+28,y+dy-a),(x,y+dy+math.copysign(8,dy))],fill=col)
def winter(n,i,im):
 t=i/24
 d=ImageDraw.Draw(im)
 if n==60:
  write(im,78,88,'Today   /   Under ice')
  write(im,960,463,'Could the sea lose all its salt?',75,True,'#ffda91')
  return
 if n in [29,30]:
  b=Image.frombytes('RGB',(960,1080),sea.stdout.read(960*1080*3))
  im.paste(b,(960,0))
 if n==30:
  # Look into the water rather than seeing waves break underneath ice.
  layer=Image.frombytes('RGB',(1920,1080),bay.stdout.read(1920*1080*3))
  im.paste(layer.crop((480,0,1440,1080)),(0,0))
  d=ImageDraw.Draw(im)
 d.line((960,0,960,1080),fill='#b6dbdf',width=5)
 write(im,72,82,'Model   /   Cooling' if n!=30 else 'Model   /   Freezing')
 for x,title in [(480,'Fresh water'),(1440,'Sea water')]:
  write(im,x,198,title,69,True)
  if n==27:
   down=i<82
   u=i/82 if down else (i-82)/87
   y=314+349*u if down else 773-363*u
   arrow(d,x,y,125 if down else -125,'#80f6ff' if down else '#ffd287')
  elif n==29:
   if x==480:
    y=648-253*min(1,t/4.1)
    write(im,x,y,'Below 4 °C',66,True,'#a2f5ff')
    if i>=83:write(im,x,718,'4 °C',65,True)
   else:
    arrow(d,x,329+244*((t/3.6)%1),160,'#8cf9ff')
  else:
   if x==480:
    if i>=50:write(im,x,372,'Ice',60,True)
    if i>=93:write(im,x,689,'Liquid below',68,True)
   else:write(im,x,554,'Liquid at 0 °C',72,True,'#aff8ff')
for n,k,at,key,t in [(60,'22146224',1,None,0),(27,'92787573',8,None,0),(29,'river',12,'wave7',8),(30,'92787550',0,'92787551',8)]:
 if (out/f'{n}.json').exists():continue
 p=D/A[k]['file'];assert sha(p)==A[k]['sha256']
 if key:
  q=D/A[key]['file'];assert sha(q)==A[key]['sha256']
  sea=sp.Popen(['ffmpeg','-v','error','-threads','2','-ss',str(t),'-i',q,'-vf','fps=24,crop=960:1080:480:0,eq=contrast=1.07:saturation=1.06','-frames:v',str(S[n]['frames']),'-pix_fmt','rgb24','-f','rawvideo','-'],stdout=sp.PIPE)
 vf='fps=24,eq=contrast=1.06:saturation=1.06'
 if n==30:bay=sp.Popen(['sessions/v31/fresh','33','219'],stdout=sp.PIPE);vf='setpts=(PTS-STARTPTS)/0.72,'+vf+',colorbalance=rh=-0.10:bh=0.14'
 cut(n,p,vf,at,lambda im,i:winter(n,i,im),['fresh31','orbit27',key] if n==30 else [k,key] if key else [k])
 if key:assert sea.wait()==0
 if n==30:assert not bay.wait()
