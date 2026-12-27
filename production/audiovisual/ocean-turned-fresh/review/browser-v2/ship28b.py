"""python3 -B ship28b.py DEVELOPMENT. Exact source mesh, two private shots only."""
import hashlib,subprocess as sp,json,sys,os,math
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
D=Path(sys.argv[1])
out=Path('sessions/v28/hullB')
out.mkdir(parents=True,exist_ok=True)
section=D/'box/section.cpp'
fontpath=D/'earth-Inter-Bold.otf'
font=ImageFont.truetype(str(fontpath),58)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
plan=json.loads(Path('conform-27.json').read_text())
assert sha(section)==plan['assets']['box']['sha256']
shots={s['id']:s for s in plan['shots']}
head,tail=section.read_text().split('int main(')[0].split('struct Scene{')
scene='struct Scene{'+tail
a=scene.index('  return {q,n,')
b=scene.index('\n }',a)
scene=scene[:a]+'''  double z=eye.dot(q),m=lens?scale:scale*dist/(dist-z);
  return {q,n,cx+m*right.dot(q)-sx,cy-m*up.dot(q)-sy,z};'''+scene[b:]
scene=scene.replace('  V light=','  if(lens){hi=min(hi,2*R-1);bottom=min(bottom,2*R-1);} V light=')
a=scene.index('   double d=a.d')
b=scene.index('   put(x,y,k);',a)
scene=scene[:a]+'''   if(!lens){
    double w=(1-u-v)/(dist-a.d);u/=dist-b.d;v/=dist-c.d;
    double total=w+u+v;u/=total;v/=total;
   }
   double d=a.d+(b.d-a.d)*u+(c.d-a.d)*v;
   if(d<depth[x+y*W])continue;
   depth[x+y*W]=d;
   V q=a.q+(b.q-a.q)*u+(c.q-a.q)*v;
   V n=(a.n+(b.n-a.n)*u+(c.n-a.n)*v).unit();
   V view=lens?eye:(eye*dist-q).unit();
   if(n.dot(view)<0)n=n*(-1);
   V k=shade(q,n,colour,view,time,finish,d);
'''+scene[b:]
code=head+Path('ship28b.cpp').read_text().replace('// SECTION',scene)
exe=out/'ship28b'
sp.run(['clang++','-x','c++','-std=c++17','-O3','-ffast-math','-fno-modules','-o',exe,'-'],input=code.encode(),check=True,env=dict(os.environ,TMPDIR=str(out.resolve())))
enc='ffmpeg -v error -nostdin -f rawvideo -pix_fmt rgb24 -s 1920x1080 -r 24 -i - -vf scale=out_color_matrix=bt709:out_range=tv -an -c:v libx264 -crf 14 -maxrate 9900k -bufsize 1400k -preset veryfast -threads 3 -pix_fmt yuv420p -colorspace bt709 -color_trc bt709 -color_primaries bt709 -video_track_timescale 24000'
def overlay(im,f,layer):
 d=ImageDraw.Draw(im)
 p=(f-1224)/235;a=.982+.312*p;e=.055-.020*p
 z=.67*math.sin(a)+9.09*math.cos(a)
 scale=20*116/(116-z*math.cos(e))
 x=round(545+198*p+scale*(.67*math.cos(a)-9.09*math.sin(a)))
 y=round(594+scale*math.sin(e)*z)
 dark='#041e2b';cream='#ffe4af'
 for color,width in [(dark,9),(cream,4)]:
  d.line([(x,y+23),(x,798),(1310,798),(1490,659)],fill=color,width=width,joint='curve')
  d.ellipse((x-23,y-23,x+23,y+23),outline=color,width=width)
 d.ellipse((1388,235,1862,709),outline=dark,width=9)
 d.ellipse((1393,240,1857,704),outline=cream,width=5)
 for w,c in [(12,dark),(6,'#78f6ff')]:
  d.line((1397,438,1853,438),fill=c,width=w)
 d.rounded_rectangle((1445,718,1805,808),16,fill=dark)
 d.text((1625,762),'28× detail',font=font,anchor='mm',fill='white')
 im.paste(layer,(0,0),layer)
def run(n,idx=None):
 s=shots[n];count=s['frames'] if idx is None else 1
 first=s['start']+(idx or 0)
 lp=D/f'cut9/{n}.png'
 assert sha(lp)==json.loads(lp.with_suffix('.json').read_text())['overlay']
 layer=Image.open(lp).convert('RGBA')
 dst=out/f'{n}.mp4'
 assert idx is not None or not dst.exists()
 gen=sp.Popen([exe,str(first),str(count)],stdout=sp.PIPE)
 dig=hashlib.sha256()
 if idx is None:
  writer=sp.Popen(enc.split()+['-n',dst],stdin=sp.PIPE)
 for f in range(first,first+count):
  im=Image.frombytes('RGB',(1920,1080),gen.stdout.read(1920*1080*3))
  overlay(im,f,layer)
  if idx is not None:im.resize((960,540)).save(sys.stdout.buffer,'JPEG',quality=92)
  else:
   buf=im.tobytes();dig.update(buf);writer.stdin.write(buf)
 assert gen.wait()==0
 if idx is not None:return
 writer.stdin.close();assert writer.wait()==0
 info=json.loads(sp.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-of','json',dst]))['streams']
 assert len(info)==1 and int(info[0]['nb_read_frames'])==count and info[0]['r_frame_rate']=='24/1'
 rec=dict(assets=s['assets'],sha256=sha(dst),source_sha256=sha(section),overlay_sha256=sha(lp),composited_rgb_sha256=dig.hexdigest(),file=str(dst),dependencies={str(p.relative_to(D) if p.is_relative_to(D) else p):sha(p) for p in [lp,fontpath,Path('ship28b.cpp'),Path('ship28b.py')]},added_text=dict(line='28× detail',cap_px=41,words=2,seconds=count/24))
 dst.with_suffix('.json').write_text(json.dumps(rec,indent=2,ensure_ascii=False)+'\n')
 print(n,count,dst.stat().st_size,flush=True)
if len(sys.argv)>2:run(int(sys.argv[2]),int(sys.argv[3]))
else:
 for n in (6,7):run(n)
