"""Reopen three FV-1 findings without changing the locked timeline."""
from pathlib import Path
import json,sys,hashlib,subprocess as sp
from PIL import Image,ImageDraw,ImageFont
here=Path(__file__).resolve().parent
root=here.parents[1]
dev=Path(sys.argv[1])
out=here/'cuts'
out.mkdir(exist_ok=True)
def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
plan=json.loads((root/'review/conform.json').read_text())
shots={s['id']:s for s in plan['shots']}
shots[35].update(assets=['155139673'],offset=19)
shots[60]['texts'][1].update(line='Can freezing remove all the ocean’s salt?',words=7)
(here/'conform-22.json').write_text(json.dumps(plan,indent=2,ensure_ascii=False)+'\n')
sp.run([sys.executable,str(root.parents[2]/'skills/earnalism-audiovisual/software/direction_check.py'),str(here/'conform-22.json')],check=True)
for n in (27,35,60):
    shot=shots[n]
    key=shot['assets'][0]
    asset=plan['assets'][key]
    src=dev/asset['file']
    assert sha(src)==asset['sha256']
    overlay=dev/f'cut9/{n}.png'
    if n==60:
        title=shot['texts'][1]['line']
        layer=Image.open(dev/'cut9/20.png').convert('RGBA')
        font=ImageFont.truetype(str(dev/'earth-Inter-Bold.otf'),56)
        draw=ImageDraw.Draw(layer)
        x,y,r,b=draw.textbbox((74,181),title,font=font,anchor='lm')
        assert r<1728
        draw.rounded_rectangle((x-20,y-14,r+20,b+14),16,fill=(3,21,32,218))
        draw.text((74,181),title,font=font,anchor='lm',fill='white')
        overlay=out/'60.png'
        layer.save(overlay)
    graph='[0:v]fps=24,scale=1920:1080:out_range=tv:force_original_aspect_ratio=increase:out_color_matrix=bt709,crop=1920:1080,setsar=1'
    if n!=27: graph+=',eq=contrast=1.035:saturation=1.03'
    graph+='[v];[v][1:v]overlay=0:0'
    if n==27:
        for x in (480,1440):
            graph+=f'[b{x}];[b{x}]drawbox=x={x-82}:y=455:w=10:h=256:c=white:t=fill,drawbox=x={x+72}:y=455:w=10:h=256:c=white:t=fill'
            for dx,expr in [(-77,'460+210*clip((t+1)/4,0,1)'),(77,'690-200*clip((t-2)/4,0,1)')]:
                tag=str(x+dx)
                graph+=f"[a{tag}];color=c=0x9eeaff:s=30x30:r=24[m{tag}];[a{tag}][m{tag}]overlay=x={x+dx-15}:y='{expr}':shortest=1"
    video=out/f'{n}.mp4'
    sp.run(['ffmpeg','-v','error','-nostdin','-n','-ss',str(shot['offset']),'-i',str(src),'-i',str(overlay),
            '-filter_complex_threads','2','-filter_complex',graph+'[o]','-map','[o]','-map_metadata','-1','-write_tmcd','0',
            '-frames:v',str(shot['frames']),'-c:v','libx264','-crf','15','-preset','veryfast','-threads','3','-pix_fmt','yuv420p',
            '-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-video_track_timescale','24000',str(video)],check=True)
    assert int(sp.check_output(['ffprobe','-v','error','-show_entries','stream=nb_frames','-of','csv=p=0',str(video)]))==shot['frames']
    (out/f'{n}.json').write_text(json.dumps(dict(assets=[key],source_sha256=sha(src),overlay_sha256=sha(overlay),sha256=sha(video)),indent=2)+'\n')
    print(n,flush=True)
