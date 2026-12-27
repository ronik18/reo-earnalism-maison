"""Render the approved 9:16 mark and pointer from the local Ocean kit."""
import os,sys,json
from pathlib import Path
sys.dont_write_bytecode=True
d=Path(sys.argv[1])/'end'
sys.path.insert(0,str(d/'skills/earnalism-audiovisual/software/scripts'))
import end_sequence as E
o=Path('sessions/v29/vertical')
p=o/'portrait.mp4'
assert E.sha256(p)==json.loads((o/'manifest.json').read_text())['files'][p.name]
assert not json.loads((d/'contracts/public-site.json').read_text())['website_public']
os.environ.setdefault('NODE_PATH',str(Path.home()/'.npm/_npx/9833c18b2d85bc59/node_modules'))
w=E.TEXT['en'];t=E.TAPS['9:16']
cfg=dict(format='9:16',width=1080,mode='cta',taps=t,times=[i/24 for i in range(72)],text={**{k:w[k] for k in ('like','liked')},**w['9:16']})
(o/'cfg.json').write_text(json.dumps(cfg))
E.run('node',E.POINTER/'local.js',o/'cfg.json',o)
assert len(list(o.glob('f????.png')))==72
E.last_frame(p,o/'last.png')
E.sfx(o/'cta.wav',3,t)
fit=E.fit(1080,1920,24)
graph=(f'[0:v]{fit},format=yuv420p,trim=end_frame=72,setpts=PTS-STARTPTS[a];'
       f'[1:v]{fit}[bg];[bg][2:v]overlay=0:0:eof_action=repeat,format=yuv420p,trim=end_frame=72,setpts=PTS-STARTPTS[b];'
       '[a][b]concat=n=2:v=1:a=0[v]')
E.encode(o/'outro.mp4',144,24,['-i',p,'-loop','1','-framerate',24,'-i',o/'last.png','-framerate',24,'-i',o/'f%04d.png'],graph)
