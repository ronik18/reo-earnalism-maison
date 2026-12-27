from field32 import *
for n,k,at,r in [(5,'harbor',49.15,.64),(68,'harbor',45.12,.82),(60,'22146224',1,1)]:
 if (out/f'{n}.json').exists():continue
 def draw(im,i):
  write(im,76,85,'Today   /   Under ice' if n==60 else 'Today')
  if n==5:write(im,72,190,'Displacement',65)
  if n==60:write(im,960,410,'Can freezing remove all the salt?',74,True,'#ffda91')
 p=D/A[k]['file'];assert sha(p)==A[k]['sha256']
 f='fps=24' if r==1 else f'setpts=(PTS-STARTPTS)/{r},minterpolate=fps=24:mi_mode=blend'
 cut(n,p,f+',eq=contrast=1.05:saturation=1.06',at,draw)
