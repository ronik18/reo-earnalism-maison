"""Run with python3 -B ship28.py DEVELOPMENT [proof | shot IDs]."""
import hashlib,json,subprocess as sp,sys,os
from pathlib import Path
from PIL import Image,ImageDraw
D=Path(sys.argv[1])
work=Path('sessions/v36/draft')
work.mkdir(parents=True,exist_ok=True)
out=Path('cuts36')
plan=json.loads(Path('conform-27.json').read_text())
shots={s['id']:s for s in plan['shots']}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
section=D/'box/section.cpp'
real=D/'look/real.mp4'
for key,p in [('box',section),('real',real)]:assert sha(p)==plan['assets'][key]['sha256']
# Keep geometry, draft integration and projection from the registered model.
src=section.read_text().split('int main(')[0]
head,scene=src.split('struct Scene{')
scene='struct Scene{'+scene
scene=scene.replace('cx+scale*right.dot(q),cy-scale*up.dot(q)','(cx+scale*right.dot(q)-ox)*zoom-dx,(cy-scale*up.dot(q)-oy)*zoom-dy')
scene=scene.replace('V light=', 'if(zoom>1){hi=min(399,hi);bottom=min(399,bottom);} V light=')
a=scene.index('   if(finish==1)')
b=scene.index('   put(x,y,k);',a)
scene=scene[:a]+'''   double px=ox+(x+dx)/zoom,py=oy+(y+dy)/zoom;
   double water=py-cy-level(px,time);
   if(water>0) k=mix(k,mix({10,104,114},{13,112,152},fresh),.16+water*.35/480);
   k=coat(k,q,n,colour,px,py,time,water,cy<500,finish,fresh);
'''+scene[b:]
scene=scene.replace('.074,11.6','.21,11.6').replace('?.75:.36,.041','?1.32:.56,.118').replace('.085,-y','.205,-y').replace('.65,.08,.08','1.0,.18,.08')
code=head+Path('ship28.cpp').read_text().replace('pass<=int(tank)','pass==0').replace('.15,0,46,940,375','.15,0,43,885,348').replace('// SECTION',scene)
exe=work/'ship28'
sp.run(['clang++','-x','c++','-std=c++17','-O3','-ffast-math','-fno-modules','-o',exe,'-'],input=code.encode(),check=True,env=dict(os.environ,TMPDIR=str(work.resolve())))
enc='ffmpeg -v error -nostdin -n -f rawvideo -pix_fmt rgb24 -s 1920x1080 -r 24 -i - -vf scale=out_color_matrix=bt709:out_range=tv -an -c:v libx264 -crf 16 -preset medium -bf 0 -x264-params repeat-headers=1:scenecut=0 -threads 3 -pix_fmt yuv420p -colorspace bt709 -color_trc bt709 -color_primaries bt709 -video_track_timescale 24000'
def run(n,preview=None):
 assert n in (2,6,7,10,78)
 s=shots[n];close=n in (2,78);first=preview or 0
 count=s['frames'] if preview is None else 1
 dst=out/f'{n}.mp4'
 layer=D/'cut9/20.png'
 assert sha(layer)==json.loads(layer.with_suffix('.json').read_text())['overlay']
 layers=[layer]
 if close:layers.append(D/'look/stripe.png')
 if n==10:layers=[D/'cut9/20.png']
 overlays=[Image.open(p).convert('RGBA') for p in layers]
 start=(125+int(s['offset']*24) if close else s['start'])+first
 dec=None
 if close:
  dec=sp.Popen(['ffmpeg','-v','error','-threads','2','-ss',str(s['offset']+first/24),'-i',real,'-frames:v',str(count),'-pix_fmt','rgb24','-f','rawvideo','-'],stdout=sp.PIPE)
 gen=sp.Popen([exe,str(start),str(count)],stdin=dec.stdout if dec else sp.DEVNULL,stdout=sp.PIPE)
 if dec:dec.stdout.close()
 dig=hashlib.sha256()
 if preview is None:writer=sp.Popen(enc.split()+[dst],stdin=sp.PIPE)
 for i in range(first,first+count):
  im=Image.frombytes('RGB',(1920,1080),gen.stdout.read(1920*1080*3))
  pixels=im.tobytes()
  for j,ov in enumerate(overlays):
   if j and n==2 and i<91:continue
   im.paste(ov,(0,0),ov)
  if n==10:
   from PIL import ImageFont
   d=ImageDraw.Draw(im)
   font=ImageFont.truetype(str(D/'earth-Inter-Bold.otf'),68)
   im=Image.frombytes('RGB',(1920,1080),pixels)
   tag=overlays[0].copy()
   tag.paste((0,0,0,0),(0,0,1600,1080))
   im.paste(tag,mask=tag)
   d=ImageDraw.Draw(im)
   d.rounded_rectangle((50,42,955,164),19,fill='#041d2c')
   d.text((78,102),'Model    10 m   →   10.25 m',anchor='lm',font=font,fill='white')
   d.rounded_rectangle((1307,241,1761,364),19,fill='#041d2c')
   d.text((1534,302),'+25 cm',anchor='mm',font=font,fill='#ffcf71')
  if n==2 and i>=91:
   draw=ImageDraw.Draw(im,'RGBA')
   draw.rectangle((555,550,1430,558),fill=(0,0,0,191))
   draw.rectangle((555,552,1430,556),fill='#76eeff')
  if i in [0,50,111]:im.resize((400,225)).save(work/f"draft{i}.jpg")
  if preview is not None:im.save(work/f'{n}-{i}.jpg',quality=94)
  else:
   buf=im.tobytes();dig.update(buf);writer.stdin.write(buf)
 assert gen.wait()==0 and (not dec or dec.wait()==0)
 if preview is not None:return
 writer.stdin.close();assert writer.wait()==0
 info=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',dst]))['streams']
 assert len(info)==1 and int(info[0]['nb_frames'])==count and info[0]['r_frame_rate']=='24/1'
 receipt=dict(assets=s['assets'],sha256=sha(dst),source_sha256=sha(real if close else section),overlay_sha256=sha(layer),composited_rgb_sha256=dig.hexdigest(),file=str(dst),dependencies={str(p.relative_to(D) if p.is_relative_to(D) else p):sha(p) for p in layers+[Path('ship28.cpp'),Path('draft36.py')]})
 dst.with_suffix('.json').write_text(json.dumps(receipt,indent=2)+'\n')
 print(n,count,dst.stat().st_size,flush=True)
if sys.argv[2:]==['proof']:
 for i in (0,105):run(10,i)
else:run(10)
