"""Distinct native 9:16 edits of the existing licensed film material."""
import hashlib,sys,subprocess as sp,re,json,shutil,textwrap
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
D=Path(sys.argv[1]);o=Path('vertical29');w=Path('sessions/v29/vertical')
reg={a['id']:a for a in json.load(open('final29/final-assets.json'))['assets']}
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def origin(k):
 p=Path('cuts28/2.mp4') if k=='shot-2' else D/reg[k]['file']
 assert sha(p)==reg[k]['sha256']
 return p
def sec(t):
 h,m,s=t.split(':');return int(h)*3600+int(m)*60+float(s.replace(',','.'))
def stamp(t):
 n=round(t*1000);return f'00:00:{n//1000:02},{n%1000:03}'
cues=[]
for q in Path('final29/Ocean.en.srt').read_text().strip().split('\n\n'):
 num,tt,*words=q.splitlines();a,b=map(sec,tt.split(' --> '));cues.append((a,b,' '.join(words)))
logo=Image.open(D/'cut9/20.png').convert('RGBA').crop((1760,48,1872,160))
def typeface(size):return ImageFont.truetype(str(D/'earth-Inter-Bold.otf'),size)
def overlay(title,tag,caption,card):
 im=Image.new('RGBA',(1080,1920));draw=ImageDraw.Draw(im)
 for y in range(1920):
  a=int(max(0,188-.25*y,200-.34*abs(y-1440)))
  if a:draw.line((0,y,1080,y),fill=(0,13,24,a))
 im.alpha_composite(logo,(920,48))
 def line(x,y,txt,sz,col='white',limit=910):
  while draw.textlength(txt,font=typeface(sz))>limit:sz-=1
  draw.text((x,y),txt,font=typeface(sz),fill=col,anchor='lm',stroke_width=2,stroke_fill='#021524')
 line(72,182,tag,44,'#92edff',808)
 draw.rectangle((74,238,208,247),fill='#ffbf61')
 for j,l in enumerate(title.split('|')):line(70,323+j*109,l,103,'#ffffff' if not j else '#ffcf7e',475 if 'MODEL' in tag else 905)
 if not card and caption:
  for j,l in enumerate(textwrap.wrap(caption,23,break_long_words=False)):
   line(75,1320+84*j,l,66,'white',823)
 return im
def render(k,start,scenes,ids):
 assert shutil.disk_usage(w).free>800000000
 N=sum(r[2] for r in scenes);T=N/24
 sub=[(a-start,b-start,t) for a,b,t in cues[ids[0]-1:ids[1]]]
 assert sub[0][0]>=0 and sub[-1][1]<T
 (o/f'{k}.srt').write_text('\n\n'.join(f'{i+1}\n{stamp(a)} --> {stamp(b)}\n'+textwrap.fill(t,39) for i,(a,b,t) in enumerate(sub))+'\n')
 target=w/f'{k}.mp4'
 writer=sp.Popen(f'ffmpeg -v error -n -f rawvideo -pix_fmt rgb24 -s 1080x1920 -r 24 -i - -vf scale=out_color_matrix=bt709:out_range=tv -c:v libx264 -pix_fmt yuv420p -threads 2 -crf 16 -preset veryfast -colorspace bt709 -color_trc bt709 -color_primaries bt709 {target}'.split(),stdin=sp.PIPE)
 n=0;prev=None
 for key,offset,count,cx,title,tag in scenes:
  p=origin(key)
  crop=f"crop=1214:2160:{cx-607}:0" if key=='20444930' else f"crop=608:1080:{cx-304}:0"
  with sp.Popen(['ffmpeg','-threads','2','-v','error','-ss',str(offset),'-i',p,'-vf',f'fps=24,{crop},scale=1080:1920:flags=lanczos','-frames:v',str(count),'-pix_fmt','rgb24','-f','rawvideo','-'],stdout=sp.PIPE) as src:
   for i in range(count):
    im=Image.frombytes('RGB',(1080,1920),src.stdout.read(1080*1920*3))
    cap=next((t for a,b,t in sub if a<=n/24<b),'')
    if (k,n) in [('waterline',153),('ice',33)]:
     cover=im.copy();top=overlay('Why sit|lower?' if k=='waterline' else 'Where does|salt go?',tag,'',True)
     cover.paste(top,mask=top);cover.save(o/f'{k}.jpg',quality=95)
    if (title,tag,cap)!=prev:
     title_layer=overlay(title,tag,cap,False);prev=(title,tag,cap)
    im.paste(title_layer,mask=title_layer);writer.stdin.write(im.tobytes());n+=1
  assert src.returncode==0
 writer.stdin.close();assert not writer.wait()
 # Fade just the voice edge. Continue existing music into the next-image beat.
 a=T-2
 g=(f'[0:v][1:v]concat=n=2:v=1:a=0[v];[2:a]atrim=duration={a},asetpts=PTS-STARTPTS,afade=t=in:d=0.025,afade=t=out:st={a-.029}:d=0.029[vo];'
    f'[3:a]atrim=duration={T},asetpts=PTS-STARTPTS,afade=t=in:d=0.17,afade=t=out:st={T-1.4}:d=1.4[bg];'
    f'[vo][bg]amix=inputs=2:normalize=0[body];[4:a]aresample=48000,apad,atrim=duration=3[mark];'
    f'[5:a]aresample=48000,apad,atrim=duration=3[click];[body][mark][click]concat=n=3:v=0:a=1,asetpts=N/SR/TB,volume={1.33 if k=="waterline" else .35}dB[a]')
 sp.run(['ffmpeg','-v','error','-n','-i',target,'-i',w/'outro.mp4','-ss',str(start),'-i','sessions/balance29/voice.wav','-ss',str(start),'-i','sessions/balance29/bed.wav','-i',w/'portrait.mp4','-i',w/'cta.wav','-filter_complex',g,'-map','[v]','-map','[a]','-c:v','libx264','-threads','2','-crf','16','-preset','veryfast','-pix_fmt','yuv420p','-r','24','-c:a','aac','-b:a','256k','-ar','48000','-ac','2','-movflags','faststart',o/f'{k}.mp4'],check=True)
 print(k,T+6,flush=True)
if __name__=='__main__':
 render('waterline',82/24,[
 ('92787550',3,110,960,'What if salt|vanished?','TODAY   /   THE SEA'),
 ('harbor',38.8,43,1300,'Watch the|waterline','TODAY   /   HARBOUR'),
 ('shot-2',112/24,243,1408,'Same ship.|Lower.','MODEL   /   FRESH WATER'),
 ('harbor',49,48,920,'What else|changes?','OCEAN   /   FULL FILM')],(1,5))
 render('ice',6061/24,[
 ('20444930',1,238,1840,'Where does|salt go?','TODAY   /   SEA ICE'),
 ('22146224',.2,205,900,'Most salt|stays behind','TODAY   /   BELOW ICE'),
 ('sv5587',70,48,960,'Why the Days Are|Getting Longer','COMING NEXT')],(72,76))
