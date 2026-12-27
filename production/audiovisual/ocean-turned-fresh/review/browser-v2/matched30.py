"""Supply randomized left/right pairs before opening historical findings."""
from pathlib import Path
from PIL import Image
import io,json,secrets,subprocess as sp
out=Path('sessions/v30/comparisons/blind')
out.mkdir(exist_ok=True)
files=[Path(f'final{n}/ocean-master-v{n//10}.{n%10}.mp4') for n in (29,30)]
key={}
for i,ts in enumerate([[52,54,57,60],[72.6,73.7,75,76],[160,164,168,170],[216,218,220,224],[385.5,387,389,392],[414,417,420,422],[424,426,428,430]],1):
    sheet=Image.new('RGB',(1280,1440))
    order=secrets.randbits(1)
    for j,t in enumerate(ts):
        for k in range(2):
            buf=sp.check_output(['ffmpeg','-nostdin','-v','error','-threads','1','-ss',str(t),'-i',str(files[order^k]),'-frames:v','1','-vf','scale=640:360:flags=area','-f','image2pipe','-c:v','png','-'])
            sheet.paste(Image.open(io.BytesIO(buf)),(640*k,360*j))
    sheet.save(out/f'{i:02}.jpg',quality=95)
    key[i]=dict(v30='left' if order else 'right',times=ts)
Path('evidence/blind30.json').write_text(json.dumps(key,indent=2)+'\n')
