from vertical29 import *
import math
draft=w.parent/'reviewed/vertical29'
def bead(d,x,y,r,col):
    for j,s in enumerate([.45,.84,1]):
        k=r*(1-.25*j)
        d.ellipse((x-k,y-k,x+k,y+k),fill=tuple(int(v*s) for v in col))
        x-=.135*r;y-=.13*r
    d.ellipse((x-r*.18,y-r*.18,x+r*.18,y+r*.18),fill='white')
def clip(x):return min(1,max(0,x))
amber=(255,192,80);cyan=(95,237,252)
def iceframe(src,i):
 im=Image.frombytes('RGB',(1920,1080),src.stdout.read(1920*1080*3))
 d=ImageDraw.Draw(im)
 T=i/24
 for j in range(4,11):
  x=138*j
  top=252+108*math.sqrt(max(0,1-((x-960)/790)**2))
  y=top+min(1,(T+.3)/3.1)*134+21*math.sin(3*j)
  for k in range(3):
   yy=y+9*k+216*clip((T-7.65-.10*j-.23*k)/2.25)**1.48
   xx=x-24*math.sin(yy*.021+x*.003)-10*math.sin(yy*.064+.013*x)
   bead(d,xx,yy,16*clip(T-.13*j),amber)
  for k in range(4):
   u=(.043*T+.17*j+.33*k)%1
   bead(d,x+63*math.sin(j+k+T*.5),top+205+121*u,8*min(1,u*12,(1-u)*12),amber)
 return im.crop((656,0,1264,1080)).resize((1080,1920),Image.Resampling.LANCZOS)
def rebuild(k,scenes,ids,start):
 assert shutil.disk_usage(w).free>650000000
 target=w/f'polish-{k}.mp4'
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
      title='Most salt|stays below' if i<100 else 'Brine in|tiny pockets' if i<204 else 'Brine can|sink'
     if key=='shot-2':
      title='Watch the|stripe' if i<83 else 'Lower|density'
     cap=next((t for a,b,t in cues[ids[0]-1:ids[1]] if a<=n/24+start<b),'')
     if (k,n) in [('waterline',124),('ice',33)]:
      cover=im.copy();top=overlay('Why ships|sit lower' if k=='waterline' else 'Where does|salt go?',tag,'',True)
      cover.paste(top,mask=top);cover.save(w/f'polish-{k}.jpg',quality=95)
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
 ('92787550',12,107,1060,'What else|changes?','OCEAN   /   FULL FILM')],(1,5),82/24)
if 'ice' in sys.argv or len(sys.argv)==2:
 rebuild('ice',[
 ('20444930',1,154,1840,'Where does|salt go?','TODAY   /   SEA ICE'),
 ('model',0,289,0,'','MODEL   /   SALT IN GOLD'),
 ('sv5587',70,48,960,'Why the Days Are|Getting Longer','COMING NEXT')],(72,76),6061/24)
