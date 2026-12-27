"""Private Ocean inserts. Run with python3.11 from browser-v2."""
from pathlib import Path
import hashlib, json, subprocess as sp
from PIL import Image, ImageDraw, ImageFont

D = Path('/Users/ronikbasak/Documents/Personal/resume and interview/Ocean-private-0925/development')
spec = {
    50: ('155139673', 7, 'eq=saturation=0.84:contrast=1.03'),
    51: ('nps25-0', 16, 'colorbalance=rh=-0.025:gm=0.035:bm=-0.07,eq=saturation=0.86:contrast=1.04'),
    53: ('nps14-0', 0, 'eq=contrast=1.06:saturation=0.94'),
}
label = 'Weathering   /   Weak acid reacts with minerals'
font = D / 'earth-Inter-Bold.otf'
plan = json.loads(Path('conform-28.json').read_text())
rows = {r['id']:r for r in json.loads(Path('final28/final-assets.json').read_text())['assets']}
encode = 'ffmpeg -v error -nostdin -n -f rawvideo -pix_fmt rgb24 -s 1920x1080 -r 24 -i - -vf scale=out_color_matrix=bt709:out_range=tv -an -c:v libx264 -crf 14 -preset veryfast -threads 3 -pix_fmt yuv420p -colorspace bt709 -color_trc bt709 -color_primaries bt709 -video_track_timescale 24000'

def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def render(n):
    key, offset, filters = spec[n]
    r = rows[key]
    src = D / r['file']
    assert r['commercial_use']=='yes' and r['licence'] in ('cc-by','public-domain','cc0')
    if r.get('rights_registry_release') == 'CLEAR_FOR_LISTED_CUTS':
        assert n in r['clearance_evidence']['shots']
    assert sha(src) == r['sha256'] == plan['assets'][key]['sha256']
    count = next(s['frames'] for s in plan['shots'] if s['id']==n)
    dst = Path(f'cuts29/{n}.mp4')
    layer = D / f'cut9/{n}.png'
    deps = [layer, Path('runoff29.py')]
    base = Image.open(layer).convert('RGBA')
    if n == 53:
        deps.append(font)
        detail = base.copy()
        draw = ImageDraw.Draw(detail)
        face = ImageFont.truetype(str(font),55)
        pt = (71,185)
        a,b,c,d = draw.textbbox(pt,label,font=face,anchor='lm')
        assert c < 1650
        draw.rounded_rectangle((a-17,b-14,c+17,d+14),16,fill=(3,22,34,231))
        draw.text(pt,label,font=face,anchor='lm',fill='white')
    decode = ['ffmpeg','-v','error','-threads','2','-ss',str(offset),'-i',str(src),
              '-vf','setpts=PTS-STARTPTS,fps=24,'+filters,'-an','-sn','-frames:v',str(count),
              '-pix_fmt','rgb24','-f','rawvideo','-']
    if n==50:
        rain=D/rows['128703550']['file']
        assert sha(rain)==rows['128703550']['sha256'] and rows['128703550']['commercial_use']=='yes'
        deps.append(rain)
        decode=decode[:decode.index('-vf')]+['-ss','1','-i',str(rain),'-filter_complex',
            '[0:v]fps=24,trim=end_frame=83,setpts=PTS-STARTPTS,'+filters+'[a];[1:v]fps=24,setpts=PTS-STARTPTS[b];[a][b]concat=n=2:v=1:a=0']+decode[decode.index('-an'):]
    dig = hashlib.sha256()
    with sp.Popen(decode,stdout=sp.PIPE) as raw, sp.Popen(encode.split()+[str(dst)],stdin=sp.PIPE) as out:
        for i in range(count):
            frame = Image.frombytes('RGB',(1920,1080),raw.stdout.read(1920*1080*3))
            # Enter on "Leave that weak acid", after the cleft is established.
            overlay = detail if n==53 and i>=86 else base
            frame.paste(overlay,mask=overlay)
            pixels = frame.tobytes()
            out.stdin.write(pixels)
            dig.update(pixels)
    assert out.returncode == raw.returncode == 0
    receipt = dict(assets=[key,'128703550'] if n==50 else [key],sha256=sha(dst),source_sha256=r['sha256'],
                   overlay_sha256=sha(layer),composited_rgb_sha256=dig.hexdigest(),
                   file=str(dst),dependencies={str(p.relative_to(D) if p.is_relative_to(D) else p):sha(p) for p in deps})
    with dst.with_suffix('.json').open('x') as f:
        json.dump(receipt,f,indent=2)
        f.write('\n')
    print(n,receipt['sha256'],flush=True)

if __name__=='__main__':
    for n in spec:
        render(n)
