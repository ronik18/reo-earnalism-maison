"""Prepare clean NASA map buffers. No thumbnails or reference shots are inputs."""
import sys,json,hashlib,subprocess as sp
from pathlib import Path
from PIL import Image
Image.MAX_IMAGE_PIXELS=135001000
v=Path(sys.argv[1])/'recovery/MV3_20261218_STOP313/production/data'
scratch=Path('sessions/v27')
scratch.mkdir(parents=True,exist_ok=True)
a={r['id']:r for r in json.load(open('final26/final-assets.json'))['assets']}
checks={}
for k,p,n in [('derived-day-8192-jan-mv2-encoding',v/'day_8192.png','land'),('nasa-cloud-2048',v/'cloud_combined_2048.tif','sky'),('nasa-night-lights-2012-13500',Path('sessions/v26/night.jpg'),'light')]:
    assert a[k]['commercial_use']=='yes' and hashlib.sha256(p.read_bytes()).hexdigest()==a[k]['sha256']
    im=Image.open(p).convert('RGB' if n=='land' else 'L')
    if n=='light':im=im.resize((8192,4096),Image.Resampling.LANCZOS)
    buf=im.tobytes()
    (scratch/n).write_bytes(buf)
    checks[n]=hashlib.sha256(buf).hexdigest()
(scratch/'map-check.json').write_text(json.dumps(checks))
for exe in ['orbit','sections']:
    sp.run(['clang++','-std=c++17','-O3','-ffast-math',exe+'27.cpp','-o',str(scratch/exe)],check=True)
