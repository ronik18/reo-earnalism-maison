from pathlib import Path
import hashlib,json,sys,subprocess as sp
import numpy as np
from PIL import Image
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
out=Path('final26')
master=out/'ocean-master-v2.6.mp4'
plan=json.load(open('conform-26.json'))
reg=json.load(open(out/'final-assets.json'))
rows={r['id']:r for r in reg['assets']}
assert len(rows)==len(reg['assets'])
assert reg['master_sha256']==sha(master)==rows['ocean-master']['sha256']
for r in rows.values():assert r['credit'] and r['licence'] and len(bytes.fromhex(r['sha256']))==32
check=dict(master=reg['master_sha256'],assets=len(rows),shots=len(plan['shots']),overlays={})
for s in plan['shots']:
    n=s['id']
    assert rows[f'shot-{n}']['assets']==s['assets'],n
    for k in s['assets']:
        assert rows[k]['sha256']==plan['assets'][k]['sha256'],k
        if rows[k].get('rights_registry_release')=='CLEAR_FOR_LISTED_CUTS':
            assert n in rows[k]['clearance_evidence']['shots']
    if n not in (65,72,73,74):continue
    tag=np.asarray(Image.open(f'cuts26/{n}.png'))
    white=(tag[:,:,:3].min(axis=2)>246)&(tag[:,:,3]>247)
    white[:,1600:]=False
    assert white.sum()>2000
    dif=[]
    with sp.Popen(['ffmpeg','-threads','2','-v','error','-ss',str(s['start']/24),'-i',str(master),'-frames:v',str(s['frames']),'-pix_fmt','gray','-f','rawvideo','-'],stdout=sp.PIPE) as p:
        for j in range(s['frames']):
            im=np.frombuffer(p.stdout.read(1920*1080),np.uint8).reshape(1080,1920)
            dif.append(float((im[white]>206).mean()))
    assert p.returncode==0 and min(dif)>.97,(n,min(dif))
    check['overlays'][n]=dict(frames=len(dif),white_pixels=int(white.sum()),minimum_bright_fraction=min(dif))
print(check)
Path('evidence/26/audit.json').write_text(json.dumps(check,indent=2)+'\n')
