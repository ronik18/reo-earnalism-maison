"""Let the wildlife and the sunset continue through the acknowledgments."""
from field34 import *
import field34
field34.encode=encode.replace('crf 20','crf 22')
def draw(im,i):
 if n==74:
  im.paste((2,15,23),(0,0,1920,1080),dusk)
  if i<118:
   for y,line,size,c in [(308,'Original score',62,'#99eaea'),(450,'A Line in the Water',89,'#fff0ba'),(601,'Earnalism',66,'white'),(748,'Full credits in description',57,'white')]:
    write(im,960,y,line,size,True,c,False)
  else:write(im,960,435,'What pulls on the ocean?',80,True,'#fff1ca',False)
  write(im,76,84,'Today')
 else:
  im.paste((2,20,31),(0,0,1920,1080),veil)
  im.paste(tag,mask=tag.getchannel('A'))
dusk=Image.fromarray(np.repeat(np.linspace(24,145,1080).astype('uint8')[:,None],1920,1))
veil=Image.fromarray(np.repeat(np.interp(np.arange(1920),[0,540,900,1270,1920],[0,24,190,244,250]).astype('uint8')[None,:],1080,0))
for n in (72,73,74):
 if (out/f'{n}.json').exists():continue
 s=S[n];p=D/A[s['assets'][0]]['file'];assert sha(p)==A[s['assets'][0]]['sha256']
 tag=Image.new('RGBA',(1920,1080))
 if n!=74:
  write(tag,76,84,'Today')
  lines=(['Ocean exploration','NOAA','Water and sound','National Park Service','Earth, ice and Moon','NASA SVS'] if n==72 else ['CC BY 4.0   /   Edited','A. Colefax et al.','M. Hansen et al.','M. Licht et al.','C. Stevens et al.','T. Waseda et al.','A. Jernung','S. Stierch   •   Nesnad'])
  for j,line in enumerate(lines):
   heading=(j==0 if n==73 else j%2==0)
   y=206+100*j if n==73 else 242+(j//2)*242+(j%2)*94
   write(tag,1410,y,line,59 if heading else 62,True,'#ffdf9c' if heading else 'white',False)
  tag.save(out/f'{n}.png')
 f='fps=24,scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080'
 if n==74:f='fps=24,rotate=0.014,crop=1860:1046,scale=1920:1080:flags=lanczos'
 cut(n,p,f,s['offset'],draw)
