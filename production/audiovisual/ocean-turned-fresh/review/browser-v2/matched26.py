"""Supply randomized left/right pairs before opening historical findings."""
from pathlib import Path
from PIL import Image
import io,json,secrets,subprocess as sp
out=Path('sessions/v26/comparisons/blind')
out.mkdir(exist_ok=True)
files=[Path(f'final2{n}/ocean-master-v2.{n}.mp4') for n in (5,6)]
key={}
for i,ts in enumerate([[71.7,73.3,76.6,77.5],[129.5,131,134,139.3],[181,183,195,202],[214,219,226,238],[281,285,290,295],[385,386,390,394],[400,401,402,403],[412,416,425.6,427],[454,458,463,465],[479,481.45,484.25,485],[490,495,501,509]],1):
    sheet=Image.new('RGB',(1280,1440))
    order=secrets.randbits(1)
    for j,t in enumerate(ts):
        for k in range(2):
            buf=sp.check_output(['ffmpeg','-nostdin','-v','error','-threads','1','-ss',str(t),'-i',str(files[order^k]),'-frames:v','1','-vf','scale=640:360:flags=area','-f','image2pipe','-c:v','png','-'])
            sheet.paste(Image.open(io.BytesIO(buf)),(640*k,360*j))
    sheet.save(out/f'{i:02}.jpg',quality=95)
    key[i]=dict(v26='left' if order else 'right',times=ts)
Path('evidence/blind26.json').write_text(json.dumps(key,indent=2)+'\n')
