from field35 import *
# Both water sources are moving photographic backdrops. The temperatures are assumed.
if not (out/'26.json').exists():
 n=26;N=S[n]['frames']
 p=D/A['nps26-1']['file'];q=D/A['92787551']['file']
 assert sha(p)==A['nps26-1']['sha256'] and sha(q)==A['92787551']['sha256']
 sea=sp.Popen(['ffmpeg','-v','error','-ss','8','-i',q,'-vf','fps=24,crop=960:1080:480:0','-frames:v',str(N),'-pix_fmt','rgb24','-f','rawvideo','-'],stdout=sp.PIPE)
 from labels35 import bays
 def paired(im,i):
  im.paste(Image.frombytes('RGB',(960,1080),sea.stdout.read(960*1080*3)),(960,0))
  ImageDraw.Draw(im).line((960,0,960,1080),fill='#081d2b',width=9)
  bays(im,i)
 cut(n,p,'fps=24,scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080',13,paired,['nps26-1','92787551'])
 assert not sea.wait()
if __name__=='__main__':
 for n,at in [(21,6.18),(22,19.91)]:
  if (out/f'{n}.json').exists():continue
  if n==21:
   back=D/A['nps26-1']['file'];assert sha(back)==A['nps26-1']['sha256']
   lead=sp.Popen(['ffmpeg','-v','error','-ss','5','-i',back,'-vf','fps=24,scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080','-frames:v','92','-pix_fmt','rgb24','-f','rawvideo','-'],stdout=sp.PIPE)
  def fish(im,i):
   if n==21 and i<92:
    im.paste(Image.frombytes('RGB',im.size,lead.stdout.read(W*H*3)))
    write(im,76,88,'Today   /   Fresh water')
    return
   write(im,76,88,'Today   /   Lake trout')
   if n==22 or i>=98:write(im,76,193,'Gills take in ions' if n==22 else 'Kidneys release excess water',59)
  src=Path('sessions/v29/165969096.webm')
  assert sha(src)==A['lake29']['sha256']
  # Display each camera frame once. Pull down highlights on the pale tank.
  cut(n,src,"settb=1/24000,setpts=N*1000,fps=24,curves=all='0/0.015 0.27/0.2 0.6/0.59 1/0.82',eq=saturation=1.09,unsharp=7:7:0.85:3:3:0.0",at,fish,['lake29','nps26-1'] if n==21 else ['lake29'])
  if n==21:assert not lead.wait()
