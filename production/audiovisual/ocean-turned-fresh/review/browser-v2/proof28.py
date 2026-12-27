"""R02/R03 native-size photo-assisted orbital proof. Preserves the shot windows."""
from pathlib import Path
import hashlib,json,subprocess as sp,sys
from PIL import Image,ImageDraw,ImageFont
import numpy as np
D=Path(sys.argv[1])
base=Path('sessions/v28')
out=Path('cuts28')
out.mkdir(exist_ok=True)
def digest(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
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
def photos(n,N):
 p=base/('sunrise.jpg' if n==25 else 'twilight.jpg')
 h=digest(p)
 assert h==('57b76bf9d38a27d174065c361b614292ee91d6a41fe2e3c41594e5bd6b660535' if n==25 else 'cd0151a9bc2e1184edf993e7f7913b74068b927ec8570626a2fd0ba2fef2a9dd')
 a=tag('Model   /   First polar winter' if n==25 else 'Model   /   Orbital twilight')
 cmd=['ffmpeg','-v','error','-i',str(p),'-vf','scale=3840:2560:flags=lanczos','-pix_fmt','rgb24','-f','rawvideo','-']
 with sp.Popen(cmd,stdout=sp.PIPE) as src,sp.Popen([str(base/'ray'),str(n),str(N)],stdin=src.stdout,stdout=sp.PIPE) as ray:
  for j in range(N):
   im=Image.frombytes('RGB',(1920,1080),ray.stdout.read(6220800))
   im.paste(a,mask=a.getchannel('A'))
   yield im.tobytes()
 assert not src.returncode and not ray.returncode
 if n==25:
  # Greenland section unchanged. Decoded within the previously registered interval.
  with sp.Popen(['ffmpeg','-v','error','-ss','4.25','-i','cuts27/25.mp4','-pix_fmt','rgb24','-f','rawvideo','-'],stdout=sp.PIPE) as pp:
   for _ in range(108):yield pp.stdout.read(6220800)
  assert not pp.returncode
def render(n,N):
 dst=out/f'{n}.mp4'
 seq=hashlib.sha256()
 with sp.Popen(encode.split()+[str(dst)],stdin=sp.PIPE) as enc:
  for j,buf in enumerate(photos(n,N)):
   assert len(buf)==6220800
   enc.stdin.write(buf);seq.update(buf)
   if j in [0,N//2,N-1]:Image.frombytes('RGB',(1920,1080),buf).save(base/f'raw-{n}-{j}.png')
 assert not enc.returncode
 rec=dict(file=str(dst),sha256=digest(dst),composited_rgb_sha256=seq.hexdigest(),overlay_sha256=None,assets=['ray28','orbit27','rise28' if n==25 else 'set28']+(['13472'] if n==25 else []),source_sha256=digest('limb28.cpp'))
 dst.with_suffix('.json').write_text(json.dumps(rec,indent=2)+'\n')
 print(rec,flush=True)
if __name__=='__main__':
 render(25,102)
 render(65,114)
