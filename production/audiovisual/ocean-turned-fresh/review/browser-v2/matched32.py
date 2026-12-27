"""Supply randomized left/right pairs before opening historical findings."""
from pathlib import Path
from PIL import Image
import io,json,secrets,subprocess as sp
out=Path('sessions/v32/comparisons/blind')
out.mkdir(exist_ok=True)
files=[Path(f'final{n}/ocean-master-v{n//10}.{n%10}.mp4') for n in (31,32)]
key={}
for i,ts in enumerate([[46,47,48,49],[226,229,232,235],[237,239,242,245],[386,387,390,392],[414,418,420,423],[425,427,428,430],[470,470.25,470.75,471]],1):
    sheet=Image.new('RGB',(1280,1440))
    order=secrets.randbits(1)
    for j,t in enumerate(ts):
        for k in range(2):
            buf=sp.check_output(['ffmpeg','-nostdin','-v','error','-threads','1','-ss',str(t),'-i',str(files[order^k]),'-frames:v','1','-vf','scale=640:360:flags=area','-f','image2pipe','-c:v','png','-'])
            sheet.paste(Image.open(io.BytesIO(buf)),(640*k,360*j))
    sheet.save(out/f'{i:02}.jpg',quality=95)
    key[i]=dict(v32='left' if order else 'right',times=ts)
Path('evidence/blind32.json').write_text(json.dumps(key,indent=2)+'\n')
