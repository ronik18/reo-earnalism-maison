from pathlib import Path
import json,subprocess as sp,sys,hashlib,math
import numpy as np
from PIL import Image,ImageDraw,ImageFont
D=Path(sys.argv[1]);out=Path('cuts28');scratch=Path('sessions/v28')
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def dump(p,o):Path(p).write_text(json.dumps(o,indent=2,ensure_ascii=False)+'\n')
plan=json.load(open('conform-27.json'))
S={s['id']:s for s in plan['shots']}
A=plan['assets']
rows={r['id']:r for r in json.load(open('final27/final-assets.json'))['assets']}
W,H=1920,1080
logo=Image.open(D/'cut9/20.png').convert('RGBA')
logo.paste((0,0,0,0),(0,0,1600,H))
fonts={}
def write(im,x,y,line,size=57,center=False,color='white',bg=True):
    d=ImageDraw.Draw(im)
    if size not in fonts:fonts[size]=ImageFont.truetype(str(D/'earth-Inter-Bold.otf'),size)
    f=fonts[size];anchor='mm' if center else 'lm'
    a,b,c,e=d.textbbox((x,y),line,font=f,anchor=anchor)
    assert a>15 and c<1907 and (y>170 or c<1710),(line,a,c)
    if bg:d.rounded_rectangle((a-17,b-14,c+17,e+14),16,fill=(3,22,34,231))
    d.text((x,y),line,font=f,anchor=anchor,fill=color)
def bead(d,x,y,r,col):
    for j,s in enumerate([.45,.84,1]):
        k=r*(1-.25*j)
        d.ellipse((x-k,y-k,x+k,y+k),fill=tuple(int(v*s) for v in col))
        x-=.135*r;y-=.13*r
    d.ellipse((x-r*.18,y-r*.18,x+r*.18,y+r*.18),fill='white')
def clip(x):return min(1,max(0,x))
amber=(255,192,80);cyan=(95,237,252)
def draw(n,im,i):
    s=S[n];t=i/24;L=[r['line'] for r in s['texts']]
    d=ImageDraw.Draw(im)
    def txt(j,x,y,sz=57):write(im,x,y,L[j],sz,True)

    if n in (21,22):
        T=t+(181/24 if n==22 else 0)
        dx=17*math.sin(T*1.4);dy=10*math.sin(T*2)
        if n==22 and i>=6:
            txt(1,597,237,63)
            d.line((598,300,598,409),fill='#ffce7c',width=5)
            for j in range(6):
                u=(j/6+t*.68)%1
                bead(d,546+87*u+dx,805-252*u+dy+(j%3)*15,15*min(1,u*6,(1-u)*6),amber)
        elif n==22 or t>=3.55:
            write(im,1062,238,'Kidneys   /   Dilute urine',61,True)
            d.line((1062,302,1062+dx,428+dy),fill='#ffeece',width=5)
            for j in range(4):
                u=(t*.53+j/4)%1
                a=.641+.067*min(1,u*1.6)
                b=clip((a-.63)/.08)
                bead(d,288+1300*a+dx,472+dy+170*b*b*(3-2*b)+max(0,u-.625)*387,13*min(1,u*7,(1-u)*8),cyan)
    if n in (29,30):
        for j in range(24):
            u=(j*.617+t*.13)%1
            x=(526 if j<12 else 1394)+307*math.cos(j*8.4)
            y=512+260*(u if j>=12 else .47*j%1 if n==30 else .1+.8*(.5+math.sin(j*11)*.44))
            bead(d,x,y,8+4*math.sin(j),cyan)
        txt(1,526,212,64);txt(2,1394,212,64)
        if n==29 or t>1:txt(3,526,493 if n==29 else 407)
        txt(4,526,692);txt(5,1394,585)
    if n==18:
        for j in range(47):
            u=(j*.618+t*.11)%1
            y=180+(j*257)%713+24*math.sin(11*u+j)
            bead(d,70+1760*u,y,9+j%10,amber)
        txt(1,370,290,64);txt(2,1490,290,64)
        if 1<t<8.1:
            txt(3,960,406,60)
            d.line((671,515,1210,515),fill='white',width=9)
            d.polygon([(1190,490),(1250,515),(1190,540)],'white')
    tag=logo.copy()
    if n==59:
        tag=Image.new('RGBA',(W,H))
        if t<3.25:
            d.rounded_rectangle((945,269,1815,783),35,fill='#061923')
            d.rectangle((972,530,1789,746),fill='#584d46')
            d.line((1004,530,1759,530),fill='#968b70',width=6)
            for j in range(6):
                u=clip(t/2.7-j*.06)
                x=1030+j*54
                y=630+10*math.sin(j)-220*u
                bead(d,x,y,13,amber)
                bead(d,1480+j*51,456+176*u,13,cyan)
            write(im,1380,339,'Model   /   Ion exchange',56,True)
            write(im,1169,689,'Into water',54,True)
            write(im,1610,689,'Into rock',54,True)

    else:
        write(tag,74,88,L[0])
    if n==19:
        write(tag,960,85,L[2] if t<4.6 else L[1],57,True)
        if 4.6<=t<10.6:write(tag,960,179,'Water in cyan   •   Salt in amber',56,True)
    im.paste(tag,mask=tag.getchannel('A'))
def source(n,frames):
    if n in [18,21,22,29,30]:
        args=[str(scratch/'cells'),str(n),str(frames)]
    else:
        src=Path([l[6:-1] for l in open('sessions/assembly27.txt').read().splitlines() if l.startswith('file')][list(S).index(n)]) if n==59 else D/A['membrane-19']['file']
        assert sha(src)==(rows['shot-59']['sha256'] if n==59 else A['membrane-19']['sha256'])
        args=['ffmpeg','-v','error','-threads','2','-i',str(src),'-vf','fps=24,scale=1920:1080','-frames:v',str(frames),'-pix_fmt','rgb24','-f','rawvideo','-']
    with sp.Popen(args,stdout=sp.PIPE) as p:
        for _ in range(frames):yield Image.frombytes('RGB',(W,H),p.stdout.read(W*H*3))
    assert not p.returncode
A['biology28']=dict(sha256=sha(Path('biology28.cpp')))
for n in [18,21,22,29,30]:S[n]['assets']=['biology28','sections27','orbit27']
def run(n):
    s=S[n];count=s['frames']
    dst=out/f'{n}.mp4'
    enc='ffmpeg -v error -nostdin -y -f rawvideo -pix_fmt rgb24 -s 1920x1080 -r 24 -i - -vf scale=out_color_matrix=bt709:out_range=tv -an -c:v libx264 -crf 14 -preset veryfast -threads 3 -pix_fmt yuv420p -colorspace bt709 -color_trc bt709 -color_primaries bt709 -video_track_timescale 24000'
    dig=hashlib.sha256()
    with sp.Popen(enc.split()+[str(dst)],stdin=sp.PIPE) as p:
        for i,im in enumerate(source(n,count)):
            draw(n,im,i)
            buf=im.tobytes();dig.update(buf);p.stdin.write(buf)
    assert p.returncode==0 and i+1==count
    dump(dst.with_suffix('.json'),dict(assets=s['assets'],sha256=sha(dst),source_sha256=A[s['assets'][0]]['sha256'],overlay_sha256=None,composited_rgb_sha256=dig.hexdigest(),file=dst.as_posix()))
    print(n,flush=True)
for n in map(int,sys.argv[2:]):run(n)
