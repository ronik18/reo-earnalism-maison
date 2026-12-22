"""Re-derive the seven notch-filtered stems in music/music-4285f52d from the pinned generator outputs.  python3 -B derive_staged_stems.py SCRATCH_DIR"""
import sys,tarfile,hashlib,json,subprocess
from pathlib import Path
import numpy as np
E=Path(__file__).resolve().parent.parent
W=Path(sys.argv[1]).resolve()
(W/'orig').mkdir(parents=True,exist_ok=True); (W/'derived').mkdir(exist_ok=True)
sys.dont_write_bytecode=True
sys.path.insert(0,str(E/'sound')); import arrange_mix as am, arrange_mix2 as m2
F={'still-drone-2026121700':43.21,'dry-solo-2026121711':85.69,'round-solo-2026121721':43.21,'round-phrase-2026121722':43.21,
   'cold-phrase-2026121732':86.43,'deep-solo-2026121741':43.21,'warm-solo-2026121761':43.21}
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def probe(p):
    j=json.loads(subprocess.run(['ffprobe','-v','error','-show_entries','stream=codec_name,sample_fmt,sample_rate,channels,duration_ts','-of','json',str(p)],capture_output=True,text=True,check=True).stdout)
    return j['streams'][0]
t=tarfile.open(E/'media/music-job-outputs/music-4285f52d-outputs.tar')
M={Path(m.name).name:m for m in t.getmembers() if m.name.endswith('.wav')}
out=[]
for stem,hz in F.items():
    n=stem+'.wav'; o=W/'orig'/n; o.write_bytes(t.extractfile(M[n]).read())
    d=W/'derived'/n; am.write_f32(d,m2.notch(am.load(o,2),hz,40.0),2)
    s=E/'music/music-4285f52d'/n
    r={'stem':n,'original':{'member':M[n].name,'sha256':sha(o),**probe(o)},'staged':{'sha256':sha(s),'bytes':s.stat().st_size,**probe(s)},
       'notch_hz':hz,'q':40.0,'derived_sha256':sha(d),'sha256_equal':sha(d)==sha(s)}
    a=am.load(s,2).astype(np.float64); b=am.load(d,2).astype(np.float64); x=am.load(o,2).astype(np.float64)
    db=lambda v: float(20*np.log10(v)) if v>0 else None
    res=a-b if a.shape==b.shape else None
    r['null_residual']={'same_length':a.shape==b.shape,'peak_dbfs':None if res is None else db(np.abs(res).max()),'rms_dbfs':None if res is None else db(np.sqrt(np.mean(res**2)))}
    q=a[:len(x)]-x[:len(a)]; r['staged_minus_original']={'peak_dbfs':db(np.abs(q).max()),'rms_dbfs':db(np.sqrt(np.mean(q**2))),'original_rms_dbfs':db(np.sqrt(np.mean(x**2)))}
    l=m2.line_over_neighbours_db
    nom=43.0664 if hz<60 else 86.1328
    nomk=43.21 if hz<60 else 86.43
    r['line_over_neighbours_db']={'original':round(l(x.mean(axis=1),nomk)[0],1),'staged':round(l(a.mean(axis=1),nomk)[0],1)}
    out.append(r); print(n,r['sha256_equal'],r['null_residual'],r['line_over_neighbours_db'],r['original']['codec_name'],r['staged']['codec_name'])
others=[]
for n,m in sorted(M.items()):
    if n[:-4] in F: continue
    h=hashlib.sha256(t.extractfile(m).read()).hexdigest(); s=E/'music/music-4285f52d'/n
    others.append({'stem':n,'pinned_sha256':h,'staged_sha256':sha(s),'equal':h==sha(s)})
print('others',len(others),all(o['equal'] for o in others))
json.dump({'filtered':out,'unchanged':others,'tar_sha256':sha(E/'media/music-job-outputs/music-4285f52d-outputs.tar')},open(W/'result.json','w'),indent=1)
