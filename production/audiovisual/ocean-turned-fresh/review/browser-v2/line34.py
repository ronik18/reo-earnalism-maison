"""Run with python3 -B line34.py DEVELOPMENT [proof | shot IDs]."""
import hashlib,json,subprocess as sp,sys,os
from pathlib import Path
from PIL import Image,ImageDraw
D=Path(sys.argv[1])
work=Path('sessions/v34/ship')
work.mkdir(parents=True,exist_ok=True)
out=Path('cuts34')
plan=json.loads(Path('conform-33.json').read_text())
shots={s['id']:s for s in plan['shots']}
shots[78].update(frames=76,offset=11.916666666666666)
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
code=head+Path('ship28.cpp').read_text().replace('// SECTION',scene)
exe=work/'ship28'
sp.run(['clang++','-x','c++','-std=c++17','-O3','-ffast-math','-fno-modules','-o',exe,'-'],input=code.encode(),check=True,env=dict(os.environ,TMPDIR=str(work.resolve())))
enc='ffmpeg -v error -nostdin -n -f rawvideo -pix_fmt rgb24 -s 1920x1080 -r 24 -i - -vf scale=out_color_matrix=bt709:out_range=tv -an -c:v libx264 -crf 19 -preset medium -bf 0 -x264-params repeat-headers=1:scenecut=0 -threads 3 -pix_fmt yuv420p -colorspace bt709 -color_trc bt709 -color_primaries bt709 -video_track_timescale 24000'
def run(n,preview=None):
 assert n in (2,6,7,10,78)
 s=shots[n];close=n in (2,78);first=preview or 0
 count=s['frames'] if preview is None else 1
 dst=out/f'{n}.mp4'
 layer=(Path('../cut10') if n==2 else D/'cut9')/f'{n}.png'
 assert sha(layer)==json.loads(layer.with_suffix('.json').read_text())['overlay']
 layers=[layer]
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
  from field34 import write,logo,np
  write(im,76,86,'Model   /   Hull detail')
  im.paste(logo,mask=logo.getchannel('A'))
  if n==78 or i>=91:
   x=900
   col=np.asarray(im.crop((x-14,0,x+14,900))).mean(1)
   ys=np.where((col[:,0]>135)&(col[:,0]-col[:,2]>41)&(col[:,1]>107))[0]
   assert len(ys)>4,(n,i,ys)
   band=max(np.split(ys,np.flatnonzero(np.diff(ys)>5)+1),key=len);y=int(np.median(band));assert len(band)>15,(n,i,band)
   if not preview and i%24==0:print(n,i,y,flush=True)
   d=ImageDraw.Draw(im)
   for w,c in [(16,'#092230'),(7,'#f7faff')]:
    d.line([(492,411),(625,411),(x,y-21)],fill=c,width=w)
    d.ellipse((x-22,y-22,x+22,y+22),outline=c,width=w)
   write(im,71,411,'Painted stripe',57)
  if i in [336,360,384,408,100,210,320,400,430,438,0,75]:im.resize((400,225)).save(work/f'{n}-{i}.jpg')
  if preview is not None:im.save(work/f'{n}-{i}.jpg',quality=94)
  else:
   buf=im.tobytes();dig.update(buf);writer.stdin.write(buf)
 assert gen.wait()==0 and (not dec or dec.wait()==0)
 if preview is not None:return
 writer.stdin.close();assert writer.wait()==0
 info=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',dst]))['streams']
 assert len(info)==1 and int(info[0]['nb_frames'])==count and info[0]['r_frame_rate']=='24/1'
 receipt=dict(assets=s['assets'],sha256=sha(dst),source_sha256=sha(real if close else section),overlay_sha256=sha(layer),composited_rgb_sha256=dig.hexdigest(),file=str(dst),dependencies={str(p.relative_to(D) if p.is_relative_to(D) else p):sha(p) for p in layers+[Path('ship28.cpp'),Path('line34.py')]})
 dst.with_suffix('.json').write_text(json.dumps(receipt,indent=2)+'\n')
 print(n,count,dst.stat().st_size,flush=True)
for n in (78,2):
 if not (out/f'{n}.json').exists():run(n)
