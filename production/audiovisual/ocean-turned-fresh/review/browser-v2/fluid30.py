from vertical29 import *
import numpy as np, math
draft=Path('vertical29')
o=Path('vertical30')
cues[1:3]=[(8.18,10.35,'In a deep, still harbour,'),(10.53,12.24,'one freely floating ship'),(12.30,14.76,'settles a little deeper in the water.')]
(o/'waterline.srt').write_text('\n\n'.join(f'{i+1}\n{stamp(a-82/24)} --> {stamp(b-82/24)}\n'+textwrap.fill(t,28) for i,(a,b,t) in enumerate(cues[:6]))+'\n')
def iceframe(src,i):
 im=Image.frombytes('RGB',(1920,1080),src.stdout.read(1920*1080*3))
 t=i/24
 # Advect a concentration field down a few connected channels. Each starts
 # at a different depth with its own breakaway, width, entrainment and curl.
 rgb=np.asarray(im.crop((656,0,1264,1080))).astype('f')
 y,x=np.mgrid[0:580,0:608].astype('f')
 y+=224
 field=np.zeros_like(x)
 for j,start,rate,k,weight in [(5,8.3,69,1.1,.56),(6,7.91,92,.9,.89),(7,8.72,110,.72,.62),(8,8.28,81,.6,.91),(9,9.3,113,.7,.72)]:
  cx=j*138
  z=math.sqrt(1-((cx-960)/790)**2)
  tip=252+108*z+min(1,(t+.3)/3.1)*(120+20*math.sin(j*7))
  h=y-tip
  depth=np.maximum(0,h)
  trace=cx-656-24*np.sin(y*.021+cx*.003)-10*np.sin(y*.064+.013*cx)
  age=max(0,t-start)
  plume=age*rate
  swirl=depth*.07+np.sin(.036*depth-2*t)*3
  pos=trace+(np.sin(swirl)*13+depth*.061*math.cos(j*9))*np.minimum(1,depth*.03)
  channel=8+2*np.cos(y*.095)+2.2*np.sin(y*.21+j)
  width=channel*k+depth*.049+14*np.exp(-((depth-plume)/18)**2)
  body=np.exp(-((x-pos)/width)**2)
  top=np.clip((h+62)/38,0,1)
  tail=np.clip((plume-h+12)/23,0,1)
  fade=np.clip((745-y)/68,0,1)
  field+=body*top*tail*fade*min(1,max(0,(t-1.7)*.55))*weight*(.76+.16*np.sin(.082*y-3*t+.075*x))
 # Dilute wisps remain in the surrounding water.
 for j in range(8):
  field+=.16*np.exp(-((x-(j*94+21*math.sin(.5*t+j*3)))/54)**2-((y-635-54*math.sin(t*.68+j*14)-9*np.sin(.033*x))/21)**2)
 v=np.clip(field,0,.95)[:,:,None]
 rgb[224:804]=rgb[224:804]*(1-v)+np.array([255,171,46])*v
 return Image.fromarray(rgb.clip(0,255).astype('uint8')).resize((1080,1920),Image.Resampling.LANCZOS)
def rebuild(k,scenes,ids,start):
 assert shutil.disk_usage(w).free>650000000
 target=o/f'{k}.mp4'
 writer=sp.Popen(f'ffmpeg -v error -n -f rawvideo -pix_fmt rgb24 -s 1080x1920 -r 24 -i - -i {draft}/{k}.mp4 -map 0:v -map 1:a -c:a copy -vf scale=out_color_matrix=bt709:out_range=tv -c:v libx264 -pix_fmt yuv420p -threads 2 -crf 16 -preset veryfast -colorspace bt709 -color_trc bt709 -color_primaries bt709 -movflags faststart {target}'.split(),stdin=sp.PIPE)
 n=0;prev=None
 for key,offset,count,cx,title,tag in scenes+[('end',sum(s[2] for s in scenes)/24,144,0,'','')]:
  if key=='model':cmd=['sessions/v27/sections','33',str(count)]
  else:
   p=origin(key) if key!='end' else w/'outro.mp4'
   crop='crop=866:1540:1200:0' if key=='20444930' else f'crop=608:1080:{cx-304}:0'
   vf='fps=24' if key=='end' else f'fps=24,{crop},scale=1080:1920:flags=lanczos'
   cmd=['ffmpeg','-v','error','-threads','2','-ss',str(0 if key=='end' else offset),'-i',p,'-vf',vf,'-frames:v',str(count),'-pix_fmt','rgb24','-f','rawvideo','-']
  with sp.Popen(cmd,stdout=sp.PIPE) as src:
   for i in range(count):
    im=iceframe(src,i) if key=='model' else Image.frombytes('RGB',(1080,1920),src.stdout.read(1080*1920*3))
    if key=='shot-2':
     pen=ImageDraw.Draw(im)
     pen.line((0,980,750,980),fill='#92edff',width=8)
     pen.rounded_rectangle((62,876,474,968),16,fill='#031722')
     pen.text((85,918),'Original stripe',font=typeface(49),fill='#92edff',anchor='lm')
    if key!='end':
     if key=="model":
      title='Most salt|stays below' if i<100 else 'Brine in|tiny pockets' if i<200 else 'Brine can|sink'
     if key=='shot-2':
      title='Watch the|stripe' if i<83 else 'Lower|density'
     cap=next((t for a,b,t in cues[ids[0]-1:ids[1]] if a<=n/24+start<b),'')
     if (k,n) in [('waterline',124),('ice',33)]:
      cover=im.copy();top=overlay('Fresh water,|lower ship' if k=='waterline' else 'Where does|salt go?',tag,'',True)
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
 ('harbor',38.84,41,1300,'Watch the|waterline','TODAY   /   HARBOUR'),
 ('shot-2',112/24,186,1302,'','MODEL   /   FRESH WATER'),
 ('92787550',12,107,1060,'What else|changes?','OCEAN   /   FULL FILM')],(1,6),82/24)
if 'ice' in sys.argv or len(sys.argv)==2:
 rebuild('ice',[
 ('20444930',1,154,1840,'Where does|salt go?','TODAY   /   SEA ICE'),
 ('model',0,289,0,'','MODEL   /   BRINE IN GOLD'),
 ('sv5587',70,48,960,'Why the Days Are|Getting Longer','COMING NEXT')],(73,77),6061/24)
