"""Short explanatory overlays on the original cut, in frame coordinates."""
from pathlib import Path
from PIL import Image, ImageFont, ImageDraw
import hashlib,json,subprocess as sp,sys,math
base=Path(__file__).resolve().parent
polish='--polish' in sys.argv
plan=json.loads((base/('sessions/step25.json' if polish else 'conform-22.json')).read_text())
segments=json.loads((base/'../../delivery/master-report.json').read_text())['segments']
out=base/('cuts25' if polish else 'cuts')
font=ImageFont.truetype(str(Path(sys.argv[1])/'earth-Inter-Bold.otf'),56)
ink='#061d2a'
white='#f3fdff'
blue='#82ebfe'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def clip(x):return max(0,min(x,1))
def label(x,y,s,col=white):
    d.text((x,y),s,font=font,fill=col,anchor='mm')
def dot(x,y,r,c):
    d.ellipse((x-r,y-r,x+r,y+r),fill=c)
def layer(n,t):
    global d
    im=Image.new('RGBA',(1920,1080))
    d=ImageDraw.Draw(im)
    if n==19:
        if t<4.6:
            d.rounded_rectangle((530,36,1390,122),14,fill=ink)
            label(960,78,'Body   /   Salt disappearing')
    elif n==59:
        if t>=2.95:
            d.rounded_rectangle((172,385,1748,555),32,fill=ink)
            label(960,469,'Can nature remove all ocean salt?')
    else:
        d.rounded_rectangle((944,350,1816,806),30,fill=(3,22,34,242))
        if 29<=n<=34:
            d.rounded_rectangle((104,350,1816,806),30,fill=(3,22,34,247))
            label(522,407,'Fresh water')
            label(1398,407,'Sea water')
            for x in (145,1020):
                d.rectangle((x,477,x+754,765),fill='#12527a')
            d.rectangle((145,477,899,589),fill='#257993')
            if n>=30:
                x=145+754*(clip((t+.15)/2.3) if n==30 else 1)
                d.rectangle((145,463,x,577),fill='#dbf8ff')
                if n>30 or t>1.75:label(522,522,'Ice',ink)
            else:
                label(522,532,'Below 4 °C')
                dot(204,526+130*(1-clip(t/3))+8*math.sin(t*2),20,blue)
            label(522,676,'Liquid water' if n>=30 else '4 °C')
            if n<=31:
                label(1398,540,'Liquid at 0 °C')
                for j in range(5):
                    dot(1120+143*j,605+132*((t/3+j*.22)%1),15,blue)
            else:
                for j in range(6):
                    x=1027+j*125
                    h=clip((t-j*.38)/3) if n==32 else 1
                    d.polygon([(x,478),(x+114,478),(x+106,478+64*h),(x+114,478+120*h),(x+50,478+134*h),(x+10,478+116*h),(x+20,478+64*h)],fill='#d6f6ff')
                    if j and n>=33:
                        y=544 if n==33 else 544+310*clip((t-j*.3)/2.4)
                        if y<749:dot(x-6,y,20 if n==34 else 5+16*clip((t-j*.28)/2.8),'#ffc066')
                if n==32:label(1398,699,'Near −2 °C')
                if n==33:label(1398,695,'Brine pockets','#ffc066')
            d.rounded_rectangle((853,365,1067,447),18,fill='#275066')
            label(960,406,'Model')
        if n==58:
            label(1380,409,'Under the seabed   /   Model')
            d.rectangle((986,516,1774,762),fill='#705346')
            d.line([(1130,474),(1200,661),(1530,692),(1610,475)],fill=ink,width=70)
            for j in range(15):
                q=(t*.56+j*.2)%3
                x,y=[a+(b-a)*(q%1) for a,b in zip([(1130,474),(1200,661),(1530,692)][int(q)],[(1200,661),(1530,692),(1610,475)][int(q)])]
                dot(x,y,13,blue if q<1.5 or j%2 else '#ffbe5a')
            label(1380,560,'Ions','#ffe7ad')
        if n in (21,22):
            label(1380,409,'Freshwater fish   /   Model')
            d.ellipse((1080,492,1590,687),fill='#468fa1')
            d.polygon([(1480,592),(1710,480),(1672,589),(1710,690)],fill='#468fa1')
            dot(1155,557,18,ink)
            d.arc((1130,499,1250,666),-65,66,fill=white,width=9)
            if (n==21 or t<.25) if polish else t<4.2:
                label(1380,742,'Kidneys   /   Dilute urine')
                d.line([(1270,536),(1450,536),(1480,665)],fill=white,width=11)
                dot(1480,623+94*((t*.9)%1),11,blue)
            else:
                label(1380,742,'Gills   /   Ions in')
                for j in range(3):dot(1010+235*((t*.6+j/3)%1),605+j*15,11,'#ffbe5a')
        if n==53:
            label(1380,409,'Rain enters rock   /   Model')
            pts=[(1370,500),(1315,571),(1380,626),(1350,737)]
            d.polygon([(987,500),*pts,(987,737)],fill='#997a64')
            d.polygon([(x+34,y) for x,y in pts]+[(1773,737),(1773,500)],fill='#b08e75')
            if polish:
                import random
                rng=random.Random(53)
                for j in range(520):
                    a,b=rng.randrange(990,1760),rng.randrange(505,730)
                    if abs(a-1360)<85:continue
                    length=rng.randrange(2,19)
                    d.line((a,b,a+length,b-rng.randrange(1,8)),width=rng.randrange(1,5),fill=rng.choice(['#936448','#cb9a72','#d5ad86','#75513f']))
                for k in range(3):
                    a,b=pts[k]
                    u,v=pts[k+1]
                    d.line((a-3,b,u-3,v),width=7,fill='#edc9a2')
                    d.line((a+38,b,u+38,v),width=9,fill='#5b372b')
                d.line((1000,673,1170,636,1240,639,1330,603),fill='#533d39',width=5)
                d.line((1415,665,1560,601,1760,587),fill='#634236',width=5)
                d.line((1450,684,1660,657,1760,673),fill='#f6cb99',width=4)
            q=clip((t-.2)/2.25)*3
            i=min(2,int(q))
            x,y=[a+(b-a)*(q-i) for a,b in zip(pts[i],pts[i+1])]
            d.line([(a+17,b) for a,b in pts[:i+1]]+[(x+17,y)],fill=blue,width=18)
            dot(x+17,y,14,blue)
    return im
notes={19:['Body   /   Salt disappearing'],29:['Fresh water   /   Model','Below 4 °C','4 °C'],30:['Fresh water   /   Model','Ice','Liquid water'],33:['Sea ice   /   Model','Pockets of brine'],53:['Rain enters rock   /   Model'],59:['Can nature remove all ocean salt?']}
notes[21]=['Freshwater fish   /   Model','Kidneys   /   Dilute urine','Gills   /   Ions in']
notes[58]=['Under the seabed   /   Model','Ions']
for n in range(29,35):
    notes[n]=['Fresh water','Model','Sea water']+(['Below 4 °C','4 °C'] if n==29 else ['Ice','Liquid water'])+(['Liquid at 0 °C'] if n<32 else ['Near −2 °C'] if n==32 else ['Brine pockets'] if n==33 else [])
if polish:
    shots={s['id']:s for s in plan['shots']}
    shots[31]['texts']=shots[31]['texts'][:2]
    shots[21]['texts'].pop()
    shots[22]['texts']+= [dict(line='Freshwater fish   /   Model',cap_px=40,words=4,seconds=4.75),dict(line='Gills   /   Ions in',cap_px=40,words=4,seconds=4.5)]
    shots[58]['texts'].pop(1)
    notes={21:[],22:[],53:[],58:[]}
conform='conform-25.json' if polish else 'conform-23.json'
for shot in plan['shots']:
    n=shot['id']
    if n not in notes:continue
    if n==19:shot['texts'][1]['seconds']=11.4
    for line in notes[n]:
        shot['texts'].append(dict(line=line,cap_px=40,words=len(line.split()),seconds={19:4.6,59:3.5}.get(n,shot['seconds'])))
(base/conform).write_text(json.dumps(plan,indent=2,ensure_ascii=False)+'\n')
sp.run([sys.executable,str(base.parents[4]/'skills/earnalism-audiovisual/software/direction_check.py'),str(base/conform)],check=True)
for seg in segments:
    n=seg['id']
    if n not in notes:continue
    src=Path(seg['source'])
    assert sha(src)==seg['sha256']
    dest=out/f'{n}.mp4'
    if dest.with_suffix('.json').exists():continue
    cmd=['ffmpeg','-v','error','-n','-i',str(src),'-f','rawvideo','-s','1920x1080','-pix_fmt','rgba','-r','24','-i','pipe:0','-filter_complex','[0:v][1:v]overlay=shortest=1[o]','-map','[o]','-map_metadata','-1','-c:v','libx264','-crf','14','-preset','veryfast','-threads','4','-pix_fmt','yuv420p','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-video_track_timescale','24000',str(dest)]
    if polish and n==58:
        src=Path(sys.argv[1])/plan['assets']['4']['file']
        assert sha(src)==plan['assets']['4']['sha256']
        cmd[5]=str(src)
        cmd[4:4]=['-ss','9']
        cmd[cmd.index('-filter_complex')+1]='[0:v]fps=24,scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,setsar=1[plate];[plate][2:v]overlay[bg];[bg][1:v]overlay=shortest=1[o]'
        i=cmd.index('-filter_complex')
        cmd[i:i]=['-i',str(Path(sys.argv[1])/'cut9/20.png')]
    h=hashlib.sha256()
    with sp.Popen(cmd,stdin=sp.PIPE) as proc:
        for i in range(seg['frames']):
            b=layer(n,i/24).tobytes()
            h.update(b)
            proc.stdin.write(b)
    assert proc.returncode==0
    dest.with_suffix('.json').write_text(json.dumps(dict(source_sha256=sha(src),overlay_sha256=h.hexdigest(),sha256=sha(dest)),indent=2)+'\n')
    print(n,flush=True)
