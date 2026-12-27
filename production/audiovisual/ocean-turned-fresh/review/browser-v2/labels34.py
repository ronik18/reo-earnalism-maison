from field34 import *
def bays(im,i):
 write(im,76,84,'Today')
 if i>=12:write(im,1345,340,'Seawater',69,True)
 if i>=66:write(im,560,340,'Fresh water',69,True)
 if i>=130:
  write(im,76,190,'Model   /   Two bays')
  for x in (560,1345):
   d=ImageDraw.Draw(im)
   h=425+min(304,(i-130)*6)
   d.line((x,425,x,h),fill='#022c41',width=18)
   d.line((x,425,x,h),fill='#b3f7fd',width=8)
   for y in (425,h):d.ellipse((x-13,y-13,x+13,y+13),fill='#fff5c6',outline='#0e384b',width=4)
   write(im,x,570,'6 °C',83,True,'#fff0b9')
def dates(im,i):
 write(im,75,85,'Surface flow only   /   NASA model' if n==38 else 'NASA model   /   No forecast')
 write(im,75,192,'Jul – Sep 2005' if n==38 else 'Mar – May 2005',63,False,'#ffdd99')
 if n==48:write(im,75,301,'Surface currents',56)
for n in [26,38,48,47]:
 if (out/f'{n}.json').exists():continue
 s=S[n];p=D/A[s['assets'][0]]['file'];assert sha(p)==A[s['assets'][0]]['sha256']
 f='fps=24,scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080'
 if n in (38,48):f='fps=24,crop=1680:944:120:136,scale=1920:1080:flags=lanczos'
 if n==47:
  import field34
  field34.encode=field34.encode.replace('-crf 20','-crf 20 -force_key_frames 4.5')
  f='fps=24,rotate=0.014,crop=1860:1046,scale=1920:1080:flags=lanczos'
 cut(n,p,f,s['offset'],bays if n==26 else dates if n!=47 else lambda im,i:write(im,76,84,'Today'))
