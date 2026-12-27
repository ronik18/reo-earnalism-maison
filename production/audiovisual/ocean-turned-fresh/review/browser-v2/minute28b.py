"""Keep the first-minute comparison lossless by supplying a virtual EDL and exact AAC."""
import hashlib,json
from pathlib import Path
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
lines=Path('sessions/assembly27.txt').read_text().splitlines()[:14]
rows={r['id']:r for r in json.load(open('final27/final-assets.json'))['assets']}
entries=[]
for n in range(1,8):
 i=2*n-2
 p=Path(lines[i][6:-1])
 h=rows[f'shot-{n}']['sha256']
 if n in (2,4,6,7):
  p=Path(f'cuts28/{n}.mp4').resolve()
  lines[i]=f"file '{p}'"
  h=json.load(open(p.with_suffix('.json')))['sha256']
 assert sha(p)==h
 entries.append([n,h,lines[i+1]])
Path('sessions/v28/minuteB.ffconcat').write_text('ffconcat version 1.0\n'+'\n'.join(lines)+'\n')
Path('evidence/28/minuteB.json').write_text(json.dumps(dict(seconds=60,video=entries,audio=sha(Path('sessions/balance28b/mix.m4a'))),indent=2)+'\n')
