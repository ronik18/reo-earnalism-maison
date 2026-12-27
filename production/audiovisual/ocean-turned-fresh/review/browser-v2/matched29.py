"""Supply randomized left/right pairs before opening historical findings."""
from pathlib import Path
from PIL import Image
import io,json,secrets,subprocess as sp
out=Path('sessions/v29/comparisons/blind')
out.mkdir(exist_ok=True)
files=[Path(f'final2{n}/ocean-master-v2.{n}.mp4') for n in (8,9)]
key={}
for i,ts in enumerate([[46,47,48,49],[283.2,283.5,284,285],[300,303,308,313],[369,372,375,389],[141,145,147,149],[159,163,166,169],[181,183,185,188],[425,426,427,428],[471,472,473,474],[472.5,473,473.5,474]],1):
    sheet=Image.new('RGB',(1280,1440))
    order=secrets.randbits(1)
    for j,t in enumerate(ts):
        for k in range(2):
            buf=sp.check_output(['ffmpeg','-nostdin','-v','error','-threads','1','-ss',str(t),'-i',str(files[order^k]),'-frames:v','1','-vf','scale=640:360:flags=area','-f','image2pipe','-c:v','png','-'])
            sheet.paste(Image.open(io.BytesIO(buf)),(640*k,360*j))
    sheet.save(out/f'{i:02}.jpg',quality=95)
    key[i]=dict(v29='left' if order else 'right',times=ts)
Path('evidence/blind29.json').write_text(json.dumps(key,indent=2)+'\n')
