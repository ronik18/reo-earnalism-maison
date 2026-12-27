"""Shorten the existing instrumental coda by ten seconds. Leave the complete voice alone."""
from pathlib import Path
import subprocess as sp,hashlib,json
src=Path('sessions/balance34')
dest=Path('sessions/balance35')
dest.mkdir()
def digest(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
orig=json.load(open(src/'gain.json'))['outputs']
for key in ['voice','bed','mix']:
 p=src/(key+'.wav');q=dest/p.name
 assert digest(p)==orig[p.name]
 if key=='voice':sp.run(['cp','-c',p,q],check=True);continue
 # An equal power overlap in the surf. The score's existing cadence and logo accents stay intact.
 graph='[0:a]asplit[a][b];[a]atrim=end=498.75,asetpts=PTS-STARTPTS[x];[b]atrim=start=506.75,asetpts=PTS-STARTPTS[y];[x][y]acrossfade=d=2:c1=qsin:c2=qsin[out]'
 sp.run(['ffmpeg','-nostdin','-v','error','-n','-i',p,'-filter_complex',graph,'-map','[out]','-c:a','pcm_s24le',q],check=True)
 assert int(sp.check_output(['ffprobe','-v','error','-show_entries','stream=duration_ts','-of','csv=p=0',q]))==521.75*48000
(dest/'gain.json').write_text(json.dumps(dict(inputs={**orig,'resolve35.py':digest(Path(__file__))},outputs={p.name:digest(p) for p in dest.glob('*.wav')}),indent=2)+'\n')
