"""Ocean targeted revision. Run from browser-v2 with development and supervision roots."""
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from pathlib import Path
import sys,hashlib,json,subprocess as sp, math
import numpy as np
Image.MAX_IMAGE_PIXELS=150000000
D,U=map(Path,sys.argv[1:3])
E=U/'recovery/EARTH07_20261219/continuity'
V=U/'recovery/MV3_20261218_STOP313/production/data'
out=Path('cuts26')
out.mkdir(exist_ok=True)
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def dump(p,x):Path(p).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
plan=json.load(open('conform-25.json'))
S={s['id']:s for s in plan['shots']}
A=plan['assets']
old={int(i['id'][5:]):i for i in json.load(open('final25/final-assets.json'))['assets'] if i['id'].startswith('shot-')}
original=dict(zip(S,[Path(l[6:-1]) for l in open('sessions/assembly.txt').read().splitlines() if l.startswith('file')],strict=True))
reg={r['id']:r for r in json.load(open(D/'earth-assets.json'))['assets']}
extra=[]
files={}
def add(k,p,h,c,lic='own',url=None):
    assert sha(p)==h
    files[k]=p
    A[k]=dict(file=p.name,sha256=h,licence=lic,commercial_use='yes',source_url=url)
    extra.append(dict(A[k],id=k,credit=c,licence=reg[k]['licence'] if k in reg else lic))
pl='polar-sunrise'
add(pl,E/'FV1-24-34/plate/pl07-4k-r12.png','6e94edf45c8e071c1712315d2ce88ee262f43e8f778ba5eecdaf7b00008e5316','Earnalism, atmospheric scattering model PL07 r12')
iss='nasa-iss071e067117'
day='derived-day-8192-jan-mv2-encoding'
night='nasa-night-lights-2012-13500'
for k,p in [(iss,E/'fv1-photo-inputs/source-iss071e067117.jpg'),(night,Path('sessions/v26/night.jpg')),(day,V/'day_8192.png')]:
    r=reg[k]
    assert r['commercial_use']=='yes'
    add(k,p,r['sha256'],' '.join(z['text'] for z in r.get('required_credits',[]) if z['placement']=='description') or 'Blue Marble Next Generation, NASA Earth Observatory','public-domain',r.get('source_url') or reg['nasa-bmng-jan-21600']['source_url'])
r=next(x for x in json.load(open(D/'rights/assets.json'))['assets'] if x['id']=='library-polar-nps25-0')
assert r['commercial_use']=='yes' and A['nps25-0']['sha256']==r['sha256']
extra.append(dict(A['nps25-0'],id='nps25-0',credit=r['credit']))
add('model26',Path(__file__),sha(Path(__file__)),'Earnalism • gill transport and weathering models')
dump(out/'sources.json',extra)
for n,end in [(64,10908),(69,11558),(70,11637)]:
    a,b=S[n],S[n+1]
    stop=b['start']+b['frames']
    a.update(frames=end-a['start'])
    b.update(start=end,frames=stop-end)
for s in S.values():
    s['seconds']=s['frames']/24
    if s['id'] in (64,69,70,71):
        for t in s['texts']:t['seconds']=s['seconds']
def labels(n,*lines):
    S[n]['texts']=[dict(line=l,cap_px=40,words=len(l.split()),seconds=S[n]['seconds']) for l in lines]
for n,k,kind,off in [(18,'model26','3d',0),(25,pl,'3d',0),(26,'nps26-1','footage',13),(90,day,'data_viz',0),(53,'model26','3d',0),(55,'nps25-0','footage',5),(65,iss,'photo',0)]:
    S[n].update(assets=[k],source=kind,offset=off,speed=1)
S[90]['assets'].append(night)
S[37]['static_seconds']=1
S[71]['offset']+=21/24
S[10]['texts'].append(dict(line='5× detail',words=2,seconds=4.66,cap_px=40))
labels(18,'Model   /   Gill cells','Blood','Seawater','Salt out')
S[18]['texts'][-1]['seconds']=7
labels(25,'Model   /   First winter')
for n,line in [(28,'Today   /   River     •     Fresh water is densest near 4 °C'),(29,'Today   /   River'),(30,'Today   /   Sea ice')]:
    keep=S[n]['texts'][2 if n!=29 else 3:]
    labels(n,line)
    if n==28:S[n]['texts'][0].update(line='Model   /   Densest near 4 °C',words=6)
    S[n]['texts']+=keep
labels(90,'Data composite   /   Day and night','2012 night lights')
labels(53,'Model   /   Weathering')
S[58]['texts'][0]['line']='Today   /   Salty ocean'
S[58]['texts'][0]['words']=4
labels(66,'Scenario   /   Ordinary runoff')
labels(70,'Today   /   Sea ice')
labels(59,'Today   /   Salty ocean','Could all the salt disappear?')
S[59]['texts'][1]['seconds']=3.2
labels(65,'NASA photograph from the ISS, 8 May 2024 —','an orbital sunset on today’s rotating Earth.')
labels(72,'Today','Ocean exploration   /   NOAA','Water and sound   /   National Park Service','Earth, ice and Moon   /   NASA SVS')
labels(73,'Today','CC BY 4.0   /   Edited','A. Colefax et al.   •   M. Hansen et al.','M. Licht et al.   •   C. Stevens et al.','T. Waseda et al.   •   A. Jernung','S. Stierch   •   Nesnad')
labels(74,'Today','Image courtesy of the Earth Science and','Remote Sensing Unit, NASA Johnson Space Center.','Photograph ISS071-E-67117, 8 May 2024','(eol.jsc.nasa.gov).','Full credits in description')
dump('conform-26.json',plan)
sp.run([sys.executable,'../../../../../skills/earnalism-audiovisual/software/direction_check.py','conform-26.json'],check=True)
changed=[10,18,25,26,28,29,30,37,90,53,55,58,59,64,65,66,69,70,71,72,73,74]
if '--plan' in sys.argv:sys.exit()

W,H=1920,1080
ink=(3,21,32,235)
badge=Image.open(D/'cut9/20.png').convert('RGBA')
logo=badge.copy()
logo.paste((0,0,0,0),(0,0,1600,H))
def write(im,x,y,text,size=58,tag=True,color='white',anchor='lm'):
    draw=ImageDraw.Draw(im)
    f=ImageFont.truetype(str(D/'earth-Inter-Bold.otf'),size)
    a,b,c,d=draw.textbbox((x,y),text,font=f,anchor=anchor)
    assert a>20 and c<1900,(text,a,c)
    if tag:draw.rounded_rectangle((a-19,b-16,c+19,d+16),16,fill=ink)
    draw.text((x,y),text,font=f,anchor=anchor,fill=color)
def caption(n):
    L=[i['line'] for i in S[n]['texts']]
    im=logo.copy()
    if n in (10,64,69,71):im=Image.new('RGBA',(W,H))
    if n==10:
        d=ImageDraw.Draw(im)
        d.rectangle((1216,334,1296,414),outline='#ffeac1',width=5)
        d.line((1296,334,1440,270),fill='#ffeac1',width=5)
        d.rectangle((1434,264,1846,676),outline='#ffeac1',width=6)
        write(im,1640,736,L[-1],58,anchor='mm')
    elif n==26:im=Image.open('cuts25/26.png').convert('RGBA')
    elif n==37:im=Image.open(D/'cut9/37.png').convert('RGBA')
    elif n==55:im=badge.copy()
    elif n in (58,59,66,70):
        ImageDraw.Draw(im).rounded_rectangle((49,43,910 if n==66 else 722,141),16,fill=(3,21,32,255))
        write(im,74,89,L[0],54,False)
    if n==59:
        write(im,74,184,L[-1])
    elif n in (10,26,37,55,58,64,66,69,70,71):pass
    elif n in (72,73,74):
        im=badge.copy()
        d=ImageDraw.Draw(im)
        d.rounded_rectangle((56,200,1864,855),32,fill=ink)
        for j,line in enumerate(L[1:]):
            write(im,960,530+(j-(len(L)-2)/2)*112,line,66 if n!=74 else 61,False,'#a6e7ef' if (n==73 and j==0 or n==74 and j==4) else 'white','mm')
    else:
        for j,line in enumerate(L[:2 if n in (65,90) else 1]):write(im,74,89+j*94,line)
    return im
def sat(x):return np.clip(x,0,1)
def rgb(x):return Image.fromarray(np.clip(x,0,255).astype('uint8'))
def geo(n):
    if n in (25,65):
        im=Image.open(files[S[n]['assets'][0]]).convert('RGB')
        w,h=im.size
        def frame(t):
            width=w*(.97-.15*t if n==25 else .67-.12*t)
            x=(w-width)*(.7 if n==25 else .4+.2*t)
            y=(.50 if n==25 else .58)*h-width*9/32
            return im.resize((W,H),Image.Resampling.BICUBIC,(x,y,x+width,y+width*9/16))
        return frame
    if n==37:
        im=Image.open(D/A['glimpse']['file']).convert('RGB')
        def frame(t):
            if t<=.2:return im.copy()
            # Differential angular flow in orthographic projection, fixed outer shell.
            mesh=[]
            for j in range(40,1040,25):
                for i in range(460,1460,25):
                    points=[]
                    for x,y in [(i,j),(i,j+25),(i+25,j+25),(i+25,j)]:
                        z=math.sqrt(max(0,493**2-(x-960)**2-(y-540)**2))
                        a=(t-.2)**1.5*(.135+.024*math.sin((y-540)/47))*min(1,z/180)
                        points.extend((x-z*math.sin(a)+(960-x)*(1-math.cos(a)),y))
                    mesh.append(((i,j,i+25,j+25),tuple(points)))
            res=im.copy()
            part=im.transform(im.size,Image.Transform.MESH,mesh,Image.Resampling.BICUBIC)
            res.paste(part.crop((460,40,1460,1040)),(460,40))
            return res
        return frame
    def data(k):
        im=Image.open(files[k]).convert('RGB')
        w,h=im.size
        return np.asarray(im.resize((W,H),Image.Resampling.LANCZOS,(w*.25,h*.10,w*.65,h*.55)),np.float32)
    land=data(day)
    lights=data(night).mean(2)
    lat=np.deg2rad(np.linspace(72,-9,H,dtype=np.float32))[:,None]
    lon=np.linspace(-90,54,W,dtype=np.float32)[None,:]
    dark=land*[.065,.102,.175]+np.array([2,6,15])+((lights/255)**.85)[:,:,None]*[215,177,107]
    dark=dark.astype(np.float32)
    def frame(t):
        sun=np.cos(lat)*np.cos(np.deg2rad(lon+57+54*t))*.947-np.sin(lat)*.321
        a=sat((sun+.14)/.26)
        a=(a*a*(3-2*a))[:,:,None]
        return rgb(dark*(1-a)+land*(a*(.57+.62*np.sqrt(sat(sun))[:,:,None]))+np.exp(-sun**2*136)[:,:,None]*np.array([17,18,21],np.float32))
    return frame


def model(n):
    rng=np.random.default_rng(371)
    y,x=np.mgrid[:1200,:2112].astype(np.float32)
    def noise(size):
        return np.asarray(Image.fromarray(rng.standard_normal((size,size*2)).astype('f')).resize((2112,1200),Image.Resampling.BICUBIC))
    def bead(im,x,y,r,c):
        d=ImageDraw.Draw(im)
        for j,v in enumerate((.5,.8,1)):
            k=r*(1-.23*j)
            d.ellipse((x-k,y-k,x+k,y+k),tuple(int(a*v) for a in c))
            x-=r*.12
            y-=r*.13
        d.ellipse((x-r*.17,y-r*.17,x+r*.17,y+r*.17),'white')
    if n==53:
        path=1060+np.interp(np.arange(1200),np.arange(0,1201,60),rng.normal(0,42,21))+75*np.sin(np.arange(1200)/161)
        edge=x-path[:,None]+4*noise(142)
        height=sum(noise(2**i)*.59**i for i in range(2,11))
        hollow=np.exp(-np.abs(edge)/49)
        height-=hollow*1.1
        dy,dx=np.gradient(height)
        shade=(.57+8*dx+10*dy)/np.sqrt(1+310*(dy**2+dx**2))
        albedo=(.45+sat(shade))*(.90+height*.31)*(1-.8*hollow)
        base=rgb(albedo[:,:,None]*[158,124,94]+[12,10,13])
        depth=sat(1-abs(edge)/27)
        def frame(t):
            y0=round(95+890*min(1,t*1.45))
            m=Image.fromarray((depth*sat((y0+24-y)/18)*sat(y/80)*205).astype('uint8'))
            im=base.copy()
            im.paste((24,117,153),(0,0,*im.size),m)
            bead(im,path[y0],y0,34,(111,212,242))
            for j in range(19):
                row=170+j*39
                k=sat(t*3-1-j/20)
                if k>0:bead(im,path[row]+(-1)**j*(48-41*k),row+85*k,int(14*min(1,k*6)),(255,197,95))
            return im.crop((96,int(118*t),2016,1080+int(118*t)))
        return frame
    # A tangential section through the exchange surface. Diagrammatic ion sizes.
    z=920+43*np.sin(y/80)
    base=rgb(np.where((x<z)[:,:,None],[88,29,46],[4,51,74])*(1.14-y[:,:,None]/1900)+noise(7)[:,:,None]*4)
    for i in range(-1,8):
        cy=80+i*163
        cx=920+43*math.sin(cy/80)
        dist=((x-cx)/167)**2+((y-cy)/90)**2
        light=np.sqrt(sat(1-dist))*(1.1-(x-cx)/400-(y-cy)/360)
        mask=(sat((1-dist)*24)*255).astype('uint8')
        base.paste(rgb(light[:,:,None]*[116,57,53]+[65,33,52]),mask=Image.fromarray(mask))
        bead(base,cx-52,cy,39,(114,62,106))
    def frame(t):
        im=base.crop((0,0,W,H))
        for i in range(36):
            u=(i*.618+t*.89)%1
            a=85+1750*u
            b=175+(i*257)%740+24*math.sin(11*u+i)
            bead(im,a,b,12+i%10,(255,199,91))
        write(im,370,292,'Blood',64,anchor='mm')
        write(im,1490,292,'Seawater',64,anchor='mm')
        if .1<t<.9:
            write(im,960,445,'Salt out',60,anchor='mm')
            d=ImageDraw.Draw(im)
            d.line((671,515,1210,515),fill='white',width=10)
            d.polygon([(1190,490),(1250,515),(1190,540)],'white')
        return im
    return frame
def run(n):
    s=S[n]
    src=D/A[s['assets'][0]]['file']
    frames=s['frames']
    dst=out/f'{n}.mp4'
    ov=out/f'{n}.png'
    tag=caption(n)
    tag.save(ov)
    cmd=['ffmpeg','-v','error','-nostdin','-y','-filter_complex_threads','2']
    gen=n in (18,25,37,53,65,90)
    reuse=n in (10,28,29,30,58,64,69,70,71)
    if reuse:
        src=original[n]
        assert sha(src)==old[n]['sha256']
    if gen:
        painter=model(n) if n in (18,53) else geo(n)
        cmd+='-f rawvideo -pix_fmt rgb24 -s 1920x1080 -r 24 -i - -vf scale=out_color_matrix=bt709:out_range=tv'.split()
    else:
        if not reuse:assert sha(src)==A[s['assets'][0]]['sha256']
        cmd+=['-ss',str(.875 if n==71 else 0 if reuse else s['offset']),'-i',str(src),'-i',str(ov)]
        g='[0:v]fps=24,scale=1920:1080:out_color_matrix=bt709:out_range=tv:force_original_aspect_ratio=increase,crop=1920:1080,setsar=1'
        if n==10:g+='[p];[p]split[a][b];[b]crop=80:80:1216:334,scale=400:400:flags=lanczos[c];[a][c]overlay=1440:270'
        if n in (28,29,30):
            raw=D/A[s['assets'][0]]['file']
            assert sha(raw)==A[s['assets'][0]]['sha256']
            cmd+=['-ss',str(s['offset']),'-i',str(raw)]
            box='1270:520:324:236' if n==28 else '1714:458:104:350'
            xy='324:236' if n==28 else '104:350'
            g+=f'[p];[p]crop={box}[diag];[2:v]fps=24,scale=1920:1080:force_original_aspect_ratio=increase:out_color_matrix=bt709,crop=1920:1080,setsar=1[clean];[clean][diag]overlay={xy}'
        if n in (69,70):g+=f",setpts=PTS*{frames}/{156 if n==69 else 72},tpad=stop_mode=clone:stop_duration=0.2,minterpolate=fps=24:mi_mode=blend"
        if n==59:
            cmd+=['-i',str(out/'58.png')]
            g+='[a];[a][2:v]overlay'
        g+='[v];[v][1:v]overlay'+("=enable='gte(n,78)'" if n==59 else '')
        cmd+=['-filter_complex',g+'[o]','-map','[o]']
    cmd+=f' -an -map_metadata -1 -write_tmcd 0 -frames:v {frames} -c:v libx264 -crf {13 if gen else 15} -preset veryfast -threads 3 -pix_fmt yuv420p -colorspace bt709 -color_trc bt709 -color_primaries bt709 -video_track_timescale 24000'.split()+[str(dst)]
    if gen:
        p=sp.Popen(cmd,stdin=sp.PIPE)
        for j in range(frames):
            im=painter(j/(frames-1))
            im.paste(tag,mask=tag.getchannel('A'))
            p.stdin.write(im.tobytes())
        p.stdin.close()
        assert p.wait()==0
    else:sp.run(cmd,check=True)
    assert int(sp.check_output(['ffprobe','-v','error','-select_streams','v','-show_entries','stream=nb_frames','-of','csv=p=0',str(dst)]))==frames
    dump(dst.with_suffix('.json'),dict(assets=s['assets'],sha256=sha(dst),source_sha256=sha(src) if not gen else A[s['assets'][0]]['sha256'],overlay_sha256=sha(ov),file=dst.as_posix()))
    print(n,flush=True)
for n in changed:caption(n)
for n in list(map(int,sys.argv[3:])) or changed:run(n)

