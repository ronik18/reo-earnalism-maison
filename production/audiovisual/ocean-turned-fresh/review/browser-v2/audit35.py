from pathlib import Path
import hashlib,json,sys,subprocess as sp
import numpy as np
from PIL import Image
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
out=Path('final35')
master=out/'ocean-master-v3.5.mp4'
plan=json.load(open('conform-35.json'))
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
    if s.get('overlay_generator'):assert sha(Path(rows[s['overlay_generator']]['file']))==rows[s['overlay_generator']]['sha256']
    if n not in (72,73):continue
    tag=np.asarray(Image.open(f'cuts35/{n}.png'))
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
for k in ['credits35','labels35','drift35','resolve35','field35','waterline35','plan35','field34','line34','labels34','draft34','drift34','credits34','mux34','plan34','examples33','field33','fracture33','mux33','plan33','harbor32','pulse32','mineral32','layers32','field32','fracture32','fresh31','field31','overturn31','mineral31','winter31','plan31','fracture31','coda31','mineral30','hull30','coda30','sun29','globe29','bridge29','lake29','orbit27','sections27','direct27','tide27','orchestration27','ship28','biology28','sun28','ray28','sunproof28','proof28','tide28','direct28','mesh28','rise28','set28']:
    assert sha(Path(rows[k]['file']))==rows[k]['sha256']
for n in [21,22,26,39,72,73,74,75]:
    s=next(x for x in plan['shots'] if x['id']==n)
    def decode(p,t):
        return sp.check_output(['ffmpeg','-v','error','-threads','2','-ss',str(t),'-i',str(p),'-map','0:v','-frames:v',str(s['frames']),'-pix_fmt','yuv420p','-f','hash','-hash','sha256','-']).decode().strip()
    a=decode(Path(('cuts35' if n in (21,22,26,39,72,73,74,75) else 'cuts34' if n in (2,10,26,38,39,40,47,48,72,73,74,78) else 'cuts33' if n in (5,17,58) else 'cuts32' if n in (5,29,30,53,58,59,60,68) else 'cuts31' if n in (27,29,30,39,40,53,58,59,60) else 'cuts30' if n in (6,7,10,21,22,28,53,58,59,60) else 'cuts27' if n==90 else 'cuts29' if n in (25,37) else 'cuts28')+f'/{n}.mp4'),0)
    assert a==decode(master,s['start']/24)
    check.setdefault('decoded_orbit',{})[n]=a
print(check)
Path('evidence/35/audit.json').write_text(json.dumps(check,indent=2)+'\n')
