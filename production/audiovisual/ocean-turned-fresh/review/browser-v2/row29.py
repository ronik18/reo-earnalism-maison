"""Compare the exact former overlay row and every decoded shot 26 sample."""
from pathlib import Path
from PIL import Image
import numpy as np,json,hashlib,subprocess as sp
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
a,b=[np.array(Image.open(f'cuts{v}/26.png').convert('RGBA')) for v in [24,26]]
d=np.any(a!=b,axis=2)
expected=np.zeros_like(d)
expected[133,67:756]=True
assert np.array_equal(d,expected)
assert np.all(a[d,3]>0) and not np.any(b[d,3])
assert sha('cuts26/26.png')==json.load(open('cuts26/26.json'))['overlay_sha256']
s=next(x for x in json.load(open('conform-29.json'))['shots'] if x['id']==26)
def decode(p,t):
 return sp.check_output(['ffmpeg','-v','error','-ss',str(t),'-i',p,'-map','0:v','-frames:v',str(s['frames']),'-pix_fmt','yuv420p','-f','hash','-hash','sha256','-']).decode().strip()
v=decode('cuts26/26.mp4',0)
assert v==decode('final29/ocean-master-v2.9.mp4',s['start']/24)
result=dict(master=json.load(open('final29/master-report.json'))['sha256'],previous_overlay=sha('cuts24/26.png'),current_overlay=sha('cuts26/26.png'),row_zero_based=133,x_inclusive=[67,755],alpha_positive_before=689,alpha_positive_after=0,decoded_frames=s['frames'],cut_and_master=v)
print(result)
Path('evidence/29/row.json').write_text(json.dumps(result,indent=2)+'\n')
