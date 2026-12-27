"""Correct continuity at source, leaving labels and arrows tied to bay identity."""
import sys,hashlib,json,subprocess as sp
from pathlib import Path
import numpy as np
from PIL import Image,ImageFont,ImageDraw
base=Path(__file__).resolve().parent
dev=Path(sys.argv[1])
polish='--polish' in sys.argv
out=base/('cuts25' if polish else 'cuts24')
out.mkdir(exist_ok=True)
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
plan=json.loads((base/'conform-23.json').read_text())
S={s['id']:s for s in plan['shots']}
S[5].update(offset=38.42,speed=.38)
S[26].update(assets=['92787550'],offset=.1,speed=.58)
for n in (26,27):
    S[n]['texts'][-2:]=S[n]['texts'][-2:][::-1]
S[39]['texts'][1].update(line='Deep water south   /   Net heat north',words=7)
S[59]['texts'][-1].update(line='All salt gone?',words=3,seconds=2.1)
if polish:S[18].update(offset=0,speed=.70)
(base/('sessions/step25.json' if polish else 'conform-24.json')).write_text(json.dumps(plan,indent=2,ensure_ascii=False)+'\n')
sp.run([sys.executable,str(base.parents[4]/'skills/earnalism-audiovisual/software/direction_check.py'),str(base/('sessions/step25.json' if polish else 'conform-24.json'))],check=True)
for n in (5,18,26,27,28,39,59):
    if polish and n not in (18,26):continue
    s=S[n]
    key=s['assets'][0]
    src=dev/plan['assets'][key]['file']
    assert sha(src)==plan['assets'][key]['sha256']
    layer=Image.open((base/'../cut10' if n in (5,18,26) else dev/'cut9')/f'{n}.png').convert('RGBA')
    if n in (26,27):
        original=layer.copy()
        for x in (0,960):layer.paste(original.crop((960-x,260,1920-x,410)),(x,260))
    if n==28:
        m=np.array(layer)
        mask=(m[:,:,0]>140)&(m[:,:,2]<185)&(m[:,:,1]>110)
        mask[:320]=False
        m[mask,:3]=[230,208,255]
        layer=Image.fromarray(m)
    if n in (39,59):
        layer=Image.open(dev/'cut9/20.png').convert('RGBA')
        d=ImageDraw.Draw(layer)
        title=s['texts'][-1]['line']
        font=ImageFont.truetype(str(dev/'earth-Inter-Bold.otf'),56)
        x,y,r,b=d.textbbox((74,181),title,font=font,anchor='lm')
        d.rounded_rectangle((x-20,y-14,r+20,b+14),16,fill=(3,21,32,226))
        d.text((74,181),title,font=font,anchor='lm',fill='white')
    if polish and n==26:layer.paste((0,0,0,0),(0,133,1200,134))
    png=out/f'{n}.png'
    layer.save(png)
    dest=out/f'{n}.mp4'
    if dest.with_suffix('.json').exists():continue
    cmd=['ffmpeg','-nostdin','-v','error','-n','-ss',str(s['offset']),'-i',str(src),'-i',str(png)]
    graph='[0:v]'
    if n in (5,26) or (polish and n==18):graph+=f"setpts=(PTS-STARTPTS)/{s['speed']},minterpolate=fps=24:mi_mode=blend,"
    else:graph+='fps=24,'
    w=2840 if n==18 and polish else 2460 if n==18 else 1920
    graph+=f'scale={w}:1080:out_range=tv:force_original_aspect_ratio=increase:out_color_matrix=bt709,crop=1920:1080,setsar=1'
    if n==18:graph+=',eq=contrast=1.20:brightness=-0.05:saturation=0.86,unsharp=7:7:0.7'
    elif n!=27:graph+=',eq=contrast=1.035:saturation=1.03'
    graph+='[v];[v][1:v]overlay'
    if n==59:
        cmd+=['-i',str(dev/'cut9/20.png')]
        graph="[0:v]fps=24,scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,setsar=1,eq=contrast=1.035:saturation=1.03[v];[v][2:v]overlay=enable='lt(n,104)'[b];[b][1:v]overlay=enable='gte(n,104)'"
    if n==27:
        for x in (480,1440):
            graph+=f'[b{x}];[b{x}]drawbox=x={x-82}:y=455:w=10:h=256:c=white:t=fill,drawbox=x={x+72}:y=455:w=10:h=256:c=white:t=fill'
            for dx,expr in [(-77,'460+210*clip((t+1)/4,0,1)'),(77,'690-200*clip((t-2)/4,0,1)')]:
                tag=str(x+dx)
                graph+=f"[a{tag}];color=c=0x9eeaff:s=30x30:r=24[m{tag}];[a{tag}][m{tag}]overlay=x={x+dx-15}:y='{expr}':shortest=1"
    sp.run(cmd+['-filter_complex_threads','2','-filter_complex',graph+'[o]','-map','[o]','-map_metadata','-1','-write_tmcd','0','-frames:v',str(s['frames']),'-c:v','libx264','-crf','15','-preset','veryfast','-threads','3','-pix_fmt','yuv420p','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-video_track_timescale','24000',str(dest)],check=True)
    dest.with_suffix('.json').write_text(json.dumps(dict(assets=[key],source_sha256=sha(src),overlay_sha256=sha(png),sha256=sha(dest)),indent=2)+'\n')
    print(n,flush=True)
