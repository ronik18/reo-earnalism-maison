"""Render only the changed shots. Use the exact registered v2.6 cuts everywhere else."""
from pathlib import Path
import json,subprocess as sp,sys,hashlib,math
import numpy as np
from PIL import Image,ImageDraw,ImageFont
D=Path(sys.argv[1]);out=Path('cuts27');scratch=Path('sessions/v27')
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def dump(p,o):Path(p).write_text(json.dumps(o,indent=2,ensure_ascii=False)+'\n')
plan=json.load(open('conform-26.json'))
S={s['id']:s for s in plan['shots']}
A=plan['assets']
rows={r['id']:r for r in json.load(open('final26/final-assets.json'))['assets']}
sky='nasa-cloud-2048'
day='derived-day-8192-jan-mv2-encoding'
night='nasa-night-lights-2012-13500'
for k in [day,night,sky]:
    assert rows[k]['commercial_use']=='yes'
reg={r['id']:r for r in json.load(open(D/'earth-assets.json'))['assets']}
A[sky]=dict(licence='public-domain',source_url=reg[sky]['source_url'],commercial_use='yes',sha256=rows[sky]['sha256'],file='cloud_combined_2048.tif')
for name,k in [('sky',sky),('land',day),('light',night)]:
    assert sha(scratch/name)==json.load(open('sessions/v27/map-check.json'))[name]
extra=[]
for k,p,credit in [('orbit27','orbit27.cpp','Ray-traced atmosphere and moving map layers'),('sections27','sections27.cpp','Anatomical, ice and weathering sections'),('direct27','direct27.py','Animated overlays and compositing'),('tide27','tide27.py','Original orchestration and mix'),('orchestration27','sessions/balance27/orchestration.wav','Original instrumental parts for A Line in the Water')]:
    A[k]=dict(file=p,sha256=sha(Path(p)),licence='own',commercial_use='yes')
    extra.append(dict(A[k],id=k,credit='Earnalism • '+credit,date='2026-12-27'))
dump(out/'sources.json',extra)
orb=[25,37,90,65]
models=[21,22,29,30,33,34,39,40,53]
changed=orb+models+[15,19,32,38,42,64,74]
def cut(n,last):
    s,b=S[n],S[n+1];last2=b['start']+b['frames']
    s['frames']=last-s['start'];b.update(start=last,frames=last2-last)
cut(38,7188)
cut(64,10963)
for n in changed:
    s=S[n]
    s['seconds']=s['frames']/24
    if n in models:s.update(assets=['sections27','orbit27'],source='3d',offset=0)
    if n in orb:
        s.update(assets=['orbit27',sky]+({25:['13472'],37:['glimpse',day],90:[day,night],65:[]}[n]),source='data_viz' if n==90 else '3d')
    if n not in (64,38):s['overlay_generator']='direct27'
    for t in s['texts']:t.update(seconds=min(t['seconds'],s['seconds']))
def labels(n,*lines):
    S[n]['texts']=[dict(line=l,cap_px=40,seconds=S[n]['seconds'],words=len(l.split())) for l in lines]
labels(21,'Model   /   Freshwater fish','Kidneys   /   Dilute urine')
labels(22,'Model   /   Freshwater fish','Gills   /   Ions in')
labels(25,'Model   /   First polar winter','Today   /   Greenland')
for item,t in zip(S[25]['texts'],[4.25,4.5]):item.update(seconds=t)
labels(29,'Model   /   Cooling','Fresh water','Sea water','Below 4 °C','4 °C','Liquid at 0 °C')
labels(30,'Model   /   Freezing','Fresh water','Sea water','Ice','Liquid water','Liquid at 0 °C')
labels(32,'Today   /   Sea ice','Seawater freezes near −2 °C')
labels(33,'Model   /   Growing sea ice','Salt left in the water','Brine pockets')
labels(34,'Model   /   Sea ice','Brine can sink')
labels(39,'North Atlantic   /   Simplified loop','North','South','Warm surface flow','Cold deep return')
labels(40,'North Atlantic   /   Simplified loop','North','South','Net heat north')
labels(42,'Today   /   Deep sea','Camera lights')
labels(65,'Model   /   Orbital twilight')
labels(74,'Today','Original score','A Line in the Water','Earnalism','Full credits in description')
S[37]['static_seconds']=.75
S[29]['texts'][2]['seconds']=S[29]['seconds']
S[33]['texts'][1]['seconds']=4
S[33]['texts'][2]['seconds']=4.5
S[21]['texts'][1]['seconds']=4
S[22]['texts'][1]['seconds']=4.5
S[15]['texts'][2]['seconds']=4
S[19]['texts'].pop(2)
for n in [15,19]:
    p=D/f'membrane/{104 if n==15 else 139}.mp4'
    k=f'membrane-{n}'
    A[k]=dict(file=str(p.relative_to(D)),sha256=sha(p),licence='own',commercial_use='yes')
    extra.append(dict(A[k],id=k,credit='Earnalism • original membrane render',date='2026-12-26'))
    S[n]['assets'].append(k)
dump(out/'sources.json',extra)
dump('conform-27.json',plan)
sp.run(['python3.11','../../../../../skills/earnalism-audiovisual/software/direction_check.py','conform-27.json'],check=True)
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
    if n in [38,64]:return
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
        txt(1,526,212,64);txt(2,1394,212,64)
        if n==29 or t>1:txt(3,526,493 if n==29 else 407)
        txt(4,526,692);txt(5,1394,585)
        for j in range(24):
            u=(j*.617+t*.13)%1
            x=(526 if j<12 else 1394)+307*math.cos(j*8.4)
            y=512+260*(u if j>=12 else .47*j%1 if n==30 else .1+.8*(.5+math.sin(j*11)*.44))
            bead(d,x,y,8+4*math.sin(j),cyan)
    if n in (33,34):
        T=t+(8.5 if n==34 else 0)
        for j in range(2,12):
            x=138*j
            z=math.sqrt(max(0,1-((x-960)/790)**2))
            top=252+108*z
            y=top+min(1,(T+.3)/3.1)*134+21*math.sin(3*j)
            for k in range(3):
                yy=y+9*k+350*clip((T-8.65-.13*j-.3*k)/1.65)**1.5
                xx=x-24*math.sin(yy*.021+x*.003)-10*math.sin(yy*.064+.013*x)
                bead(d,xx,yy,13*clip(T-.13*j),amber)
            for k in range(4):
                u=(.03*T+.17*j+.33*k)%1
                bead(d,x+63*math.sin(j+k+T*.5),top+215+235*u,8*min(1,u*12,(1-u)*12),amber)
        txt(2 if n==33 and t>4 else 1,955,699 if n==33 else 220,62)
    if n in (39,40):
        T=t+(S[39]['seconds'] if n==40 else 0)
        for j in range(620):
            q=j*.618%1
            x=1920*((q+.006*T)%1);y=185+685*((.71237*j)%1)
            d.ellipse((x,y,x+2,y+2),fill='#44788c')
        points=[]
        for ring in range(7):
            for j in range(97):
                a=math.tau*(j/97+T*.084+ring*.018)
                z=math.sin(a)*.21+(ring-3)*.034
                x=960+634*math.sin(a)*(1+z*.08)
                y=517-187*math.cos(a)+z*333+7*math.sin(a*6+ring*.43+T*.84)
                hot=clip(.5+.99*math.cos(a))
                c=tuple(round((b*(1-hot)+v*hot)*(.5+.5*(ring==3))) for b,v in zip(cyan,amber))
                points.append((z,x,y,3 if ring!=3 else (11 if j%7==0 else 6),c))
        for z,x,y,r,c in sorted(points):
            if r>7:bead(d,x,y,r,c)
            else:d.ellipse((x-r,y-r,x+r,y+r),fill=c)
        for a in (0,math.pi):
            x=960+78*math.sin(T*1.37+a)
            y=517-187*math.cos(a)+(x-960)*.105
            sgn=math.cos(a)
            d.polygon([(x+29*sgn,y),(x-22*sgn,y-22),(x-22*sgn,y+22)],fill='white')
        txt(1,1759,552);txt(2,157,479)
        if n==39:
            txt(3,883,207,55);txt(4,1056,809,55)
        else:txt(3,960,513,64)
    if n==53:
        # Follow the blue liquid centre in the rendered channel.
        a=np.asarray(im)
        for j in range(15):
            q=(t-3.15-.22*j)
            if not 0<q<2.95:continue
            y=int(249+99*(j%4)+q*q*44)
            row=a[y,650:1270].astype(int)
            line=np.flatnonzero(row[:,2]>row[:,0]+46)
            if len(line)>4:
                x=650+np.mean(line)+(-1)**j*12*math.exp(-q)
                bead(d,x,y,10*min(1,3*q,3*(2.95-q)),amber)
    if n==74:
        d.rounded_rectangle((56,200,1864,855),32,fill=(3,22,34))
        for j,y in enumerate([314,463,582,738]):
            write(im,960,y,L[j+1],[64,88,64,59][j],True,'#ade9fa' if j in (0,3) else 'white',False)
    tag=logo.copy()
    write(tag,74,88,L[1] if n==25 and i>=102 else L[0])
    if n in (15,19):
        write(tag,960,85,L[-1] if n==19 and t<4.6 else L[1],57,True)
        if n==15 and t<4:write(tag,960,179,L[2],56,True)
    if n in (32,42,90):write(tag,74,182,L[1])
    im.paste(tag,mask=tag.getchannel('A'))
assembly=dict(zip(S,[Path(l[6:-1]) for l in open('sessions/assembly26.txt').read().splitlines() if l.startswith('file')],strict=True))
def source(n,frames,sample=None):
    if n in orb and (n!=25 or sample is None or sample<102) or n in models:
        prog=scratch/('orbit' if n in orb else 'sections')
        count={25:102,37:107}.get(n,frames)
        args=[str(prog),str(n),str(count)]
        if sample is not None:
            t=(max(0,sample-18) if n==37 else sample)/(count-1) if n in orb else sample/24
            args[2:]=['1',str(t)]
        original=Image.open(D/A['glimpse']['file']).convert('RGB') if n==37 else None
        if n==37 and sample is None:
            for j in range(18):yield original.copy()
        with sp.Popen(args,stdout=sp.PIPE) as p:
            for j in range(1 if sample is not None else count):
                im=Image.frombytes('RGB',(W,H),p.stdout.read(3*W*H))
                if n==37:
                    u=clip((j if sample is None else sample-18)/14)
                    im=Image.blend(original,im,u*u*(3-2*u))
                yield im
        assert p.returncode==0
        if n!=25 or sample is not None:return
    s=S[n];key=s['assets'][0]
    if n in (15,19):key=f'membrane-{n}'
    if n==25:key='13472'
    if n in (38,64):
        src=assembly[n] if n==38 else Path('final25/ocean-master-v2.5.mp4')
        assert sha(src)==(rows['shot-38']['sha256'] if n==38 else json.load(open('final25/master-report.json'))['sha256'])
        offset=0 if n==38 else s['start']/24
    else:
        src=D/A[key]['file']
        assert sha(src)==A[key]['sha256']
        offset=7 if n==25 else 0 if n in (15,19) else s['offset']
    graph='fps=24,scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080'
    if n==42:graph+=',eq=brightness=-0.115:contrast=1.06:saturation=.81,vignette=PI/4'
    count=frames-102 if n==25 else frames
    if sample is not None:
        offset+=(sample-102 if n==25 else sample)/24
        count=1
    with sp.Popen(['ffmpeg','-v','error','-threads','2','-ss',str(offset),'-i',str(src),'-vf',graph,'-an','-sn','-frames:v',str(count),'-pix_fmt','rgb24','-f','rawvideo','-'],stdout=sp.PIPE) as p:
        for j in range(count):yield Image.frombytes('RGB',(W,H),p.stdout.read(W*H*3))
    assert p.returncode==0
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
if sys.argv[2:]==['proof']:
    sheet=Image.new('RGB',(1280,6*180))
    for j,n in enumerate([15,19,21,22,25,25,29,30,32,33,34,37,37,90,38,39,40,42,53,64,65,74]):
        i=int(S[n]['frames']*({2:.75,4:.33,5:.77,11:.2,12:.83,13:.16,9:.68,18:.71}.get(j,.53)))
        im=list(source(n,S[n]['frames'],i))[0]
        draw(n,im,i);sheet.paste(im.resize((320,180)),(j%4*320,j//4*180))
    sheet.save(scratch/'grid.jpg',quality=96)
else:
    for n in list(map(int,sys.argv[2:])) or changed:run(n)
