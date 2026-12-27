from vertical29 import *
import numpy as np, math
draft=Path('vertical29')
o=Path('vertical35')
cues[1:3]=[(8.18,10.35,'In a deep, still harbour,'),(10.53,12.24,'one freely floating ship'),(12.30,14.76,'settles a little deeper in the water.')]
(o/'waterline.srt').write_text('\n\n'.join(f'{i+1}\n{stamp(a-82/24)} --> {stamp(b-82/24)}\n'+textwrap.fill(t,28) for i,(a,b,t) in enumerate(cues[:6]))+'\n')
def iceframe(src,i):
 im=Image.frombytes('RGB',(1920,1080),src.stdout.read(1920*1080*3))
 t=i/24
 # Advect a concentration field down a few connected channels. Each starts
 # at a different depth with its own breakaway, width, entrainment and curl.
 rgb=np.asarray(im.crop((656,0,1264,1080))).astype('f')
 # Transport a passive tracer on a 304 by 290 grid. Cool dense jets
 # entrain side water and accelerate below the ice. Gold denotes concentration.
 global c
 y,x=np.mgrid[:290,:304].astype('f')
 if i==0:c=np.zeros_like(x)
 d=np.maximum(y-114,0)
 u=.33*np.sin(y*.054+t*.5)+.65*np.sin(x*.038+y*.069-t*.78)+.44*np.cos(y*.105+x*.09+t*.37)
 speed=(.51+np.minimum(1,d/45)*(1.13+.7*np.sin(x*.048+t*.32))+.58*c)*np.clip((t-8.25)*2,0,1)
 xx=(x-u*np.clip(d/22,0,1)).clip(0,302.99)
 yy=(y-speed).clip(0,288.99)
 a,b=xx.astype(int),yy.astype(int)
 f,g=xx-a,yy-b
 c=.984*((1-g)*((1-f)*c[b,a]+f*c[b,a+1])+g*((1-f)*c[b+1,a]+f*c[b+1,a+1]))
 for j,(start,k,wt) in enumerate([(7.97,2.5,.69),(8.74,5,.89),(8.28,2.8,.73),(9.22,4,.95),(7.92,3,.51)],5):
  cx=j*138
  tip=(252+108*math.sqrt(1-((cx-960)/790)**2)+min(1,(t+.3)/3.1)*(120+20*math.sin(j*7))-224)/2
  trace=(cx-656-24*np.sin((2*y+224)*.021+cx*.003)-10*np.sin((2*y+224)*.064+.013*cx))/2
  width=(k+1.4)*(1+.24*np.sin(.36*y+j))
  pockets=np.exp(-((x-trace)/width)**2-((y-tip+11+4*math.sin(j*13))/13)**2)
  c=np.maximum(c,pockets*1.17*wt*min(1,max(0,(t-1.8)*.5)))
  if t>start:
   source=np.exp(-((x-trace)/k)**2-((y-tip)/4)**2)
   c+=source*(.23+.18*math.cos(t*(2+j*.23)+j))
 c=np.minimum(c,1)
 field=np.asarray(Image.fromarray((c*np.clip((268-y)/48,0,1)).astype('f')).resize((608,580),Image.Resampling.BICUBIC))
 v=np.clip(field,0,.95)[:,:,None]
 rgb[224:804]=rgb[224:804]*(1-v)+np.array([255,171,46])*v
 return Image.fromarray(rgb.clip(0,255).astype('uint8')).resize((1080,1920),Image.Resampling.LANCZOS)
def rebuild(k,scenes,ids,start):
 assert shutil.disk_usage(w).free>650000000
 target=o/f'{k}.mp4'
 writer=sp.Popen(f'ffmpeg -v error -n -f rawvideo -pix_fmt rgb24 -s 1080x1920 -r 24 -i - -i {draft}/{k}.mp4 -map 0:v -map 1:a -c:a copy -vf scale=out_color_matrix=bt709:out_range=tv -c:v libx264 -pix_fmt yuv420p -threads 2 -crf 16 -preset veryfast -colorspace bt709 -color_trc bt709 -color_primaries bt709 -movflags faststart {target}'.split(),stdin=sp.PIPE)
 n=0;prev=None
 for key,offset,count,cx,title,tag in scenes+[('end',sum(s[2] for s in scenes)/24,144,0,'','')]:
  if key=='model':cmd=['sessions/v31/ice33','33',str(count)]
  else:
   p=Path('cuts32/5.mp4') if key=='harbor' else origin(key) if key!='end' else w/'outro.mp4'
   crop=f'crop=810:1440:{cx-405}+3*n:24' if key=='20444930' else f'crop=608:1080:{cx-304}:0'
   vf='fps=24' if key=='end' else f'fps=24,{crop},scale=1080:1920:flags=lanczos'
   cmd=['ffmpeg','-v','error','-threads','2','-ss',str(0 if key=='end' else offset),'-i',p,'-vf',vf,'-frames:v',str(count),'-pix_fmt','rgb24','-f','rawvideo','-']
  with sp.Popen(cmd,stdout=sp.PIPE) as src:
   for i in range(count):
    im=iceframe(src,i) if key=='model' else Image.frombytes('RGB',(1080,1920),src.stdout.read(1080*1920*3))
    if key=='92787550' and n<110:
     im=im.point([min(255,round(u*g)) for g in (.46,.63,.79) for u in range(256)])
    if key=='shot-2':
     from PIL import ImageEnhance
     im=ImageEnhance.Brightness(im).enhance(1.25)
     pen=ImageDraw.Draw(im)
     pen.line((0,980,750,980),fill='#92edff',width=8)
     pen.rounded_rectangle((62,876,474,968),16,fill='#031722')
     pen.text((85,918),'Original stripe',font=typeface(49),fill='#92edff',anchor='lm')
    if key!='end':
     if key=="model":
      title='Most salt|stays below' if i<100 else 'Brine in|tiny pockets' if i<200 else 'Brine can|sink'
     if key=='shot-2':
      title='Now in|fresh water' if i<83 else 'Less dense|water'
     cap=next((t for a,b,t in cues[ids[0]-1:ids[1]] if a<=n/24+start<b),'')
     if (k,n) in [('waterline',194),('ice',33)]:
      cover=im.copy();top=overlay('No salt.|Lower ship?' if k=='waterline' else 'Where does|salt go?','OCEAN   /   MODEL' if k=='waterline' else tag,'',True)
      cover.paste(top,mask=top);cover.save(o/f'{k}.jpg',quality=95)
     if (title,tag,cap)!=prev:
      layer=overlay(title,tag,'',False);prev=title,tag,cap
      if key=='model':
       shade=Image.new('RGBA',layer.size)
       sd=ImageDraw.Draw(shade)
       for j in range(640):sd.line((0,j,1080,j),fill=(1,19,33,int(158*max(0,min(1,(640-j)/180)))))
       layer=Image.alpha_composite(shade,layer)
      if cap:
       pen=ImageDraw.Draw(layer)
       wrap=textwrap.wrap(cap,27)
       for lim in range(26,16,-1):
        lines=textwrap.wrap(cap,lim)
        if len(lines)==len(wrap) and min(map(len,lines))>min(map(len,wrap)):wrap=lines
       y0=1370 if key in ('shot-2','model') else 1310
       size=min(65,int(65*820/max(pen.textlength(l,font=typeface(65)) for l in wrap)))
       for j,l in enumerate(wrap):
        y=y0+j*75
        pen.rounded_rectangle((56,y-38,100+pen.textlength(l,font=typeface(size)),y+38),14,fill=(1,19,33,217))
        pen.text((78,y),l,font=typeface(size),fill='white',stroke_width=1,stroke_fill='#041623',anchor='lm')
     im.paste(layer,mask=layer)
    writer.stdin.write(im.tobytes());n+=1
  assert src.returncode==0
 writer.stdin.close();assert not writer.wait()
 print(k,n,flush=True)
if 'waterline' in sys.argv or len(sys.argv)==2:
 rebuild('waterline',[
 ('92787550',3,110,960,'What if salt|vanished?','TODAY   /   THE SEA'),
 ('harbor',1.75,41,1060,'Watch the|waterline','TODAY   /   HARBOUR'),
 ('shot-2',72/24,188,1302,'','MODEL   /   MOTION ENLARGED'),
 ('92787550',12,105,1060,'What else|changes?','OCEAN   /   FULL FILM')],(1,6),82/24)
if 'ice' in sys.argv or len(sys.argv)==2:
 rebuild('ice',[
 ('20444930',.3,154,1150,'Where does|salt go?','TODAY   /   SEA ICE'),
 ('model',0,289,0,'','MODEL   /   BRINE IN GOLD'),
 ('20444930',11,48,2440,'Most salt stays|in the sea','OCEAN   /   FULL FILM')],(73,77),6061/24)
