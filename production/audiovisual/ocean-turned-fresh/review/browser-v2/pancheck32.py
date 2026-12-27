from tracking32 import *
for n in (5,68):
 res={}
 for path in (scratch/'oldpan'/f'{n}.mp4',out/f'{n}.mp4'):
  a=np.frombuffer(sp.check_output(['ffmpeg','-v','error','-i',path,'-vf','scale=320:180:flags=area','-pix_fmt','gray','-f','rawvideo','-']),np.uint8).reshape(-1,180,320).astype('f')
  d=np.mean(abs(np.diff(a,axis=0)),axis=(1,2))
  print(n,path.parent,np.percentile(d,[0,10,50,90,100]))
  res[str(path)]=dict(hash=sha(path),changes=list(map(float,d)))
 dump(Path(f'evidence/32/pan{n}.json'),res)
