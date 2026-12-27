"""Supply randomized left/right pairs before opening historical findings."""
from pathlib import Path
from PIL import Image
import io,json,secrets,subprocess as sp
out=Path('sessions/v27/comparisons/blind')
out.mkdir(exist_ok=True)
files=[Path(f'final2{n}/ocean-master-v2.{n}.mp4') for n in (6,7)]
key={}
for i,ts in enumerate([[103,112,139,149],[159,163,166,169],[181,183,185,188],[224,228,238,244],[257,260,264,269],[282.5,284,286,287],[287.8,289,291,294],[299,302,306,314],[321,323,325,327],[385,387,390,393],[454,456,457,461],[506,508,511,516]],1):
    sheet=Image.new('RGB',(1280,1440))
    order=secrets.randbits(1)
    for j,t in enumerate(ts):
        for k in range(2):
            buf=sp.check_output(['ffmpeg','-nostdin','-v','error','-threads','1','-ss',str(t),'-i',str(files[order^k]),'-frames:v','1','-vf','scale=640:360:flags=area','-f','image2pipe','-c:v','png','-'])
            sheet.paste(Image.open(io.BytesIO(buf)),(640*k,360*j))
    sheet.save(out/f'{i:02}.jpg',quality=95)
    key[i]=dict(v27='left' if order else 'right',times=ts)
Path('evidence/blind27.json').write_text(json.dumps(key,indent=2)+'\n')
