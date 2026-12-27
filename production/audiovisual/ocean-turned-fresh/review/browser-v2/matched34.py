"""Supply randomized left/right pairs before opening historical findings."""
from pathlib import Path
from PIL import Image
import io,json,secrets,subprocess as sp
out=Path('sessions/v34/comparisons/blind')
out.mkdir(exist_ok=True)
files=[Path(f'final{n}/ocean-master-v{n//10}.{n%10}.mp4') for n in (33,34)]
key={}
for i,ts in enumerate([[10,12,14,20],[73,74,75,76],[192,194,196,198],[295,296,297,299],[300,304,308,312],[352,354,356,357],[359,361,362,363],[472,473,474,474.4],[492,501,509,513]],1):
    sheet=Image.new('RGB',(1280,1440))
    order=secrets.randbits(1)
    for j,t in enumerate(ts):
        for k in range(2):
            buf=sp.check_output(['ffmpeg','-nostdin','-v','error','-threads','1','-ss',str(t),'-i',str(files[order^k]),'-frames:v','1','-vf','scale=640:360:flags=area','-f','image2pipe','-c:v','png','-'])
            sheet.paste(Image.open(io.BytesIO(buf)),(640*k,360*j))
    sheet.save(out/f'{i:02}.jpg',quality=95)
    key[i]=dict(v34='left' if order else 'right',times=ts)
Path('evidence/blind34.json').write_text(json.dumps(key,indent=2)+'\n')
