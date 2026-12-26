"""Conform only the shots reopened by the independent and Gemini reviews."""
from build_master import ROOT, PRIVATE, PLAN, sha, run, probe
from PIL import Image, ImageDraw, ImageFont
import json

out = ROOT/'review'/'cut10'
out.mkdir(exist_ok=True)
plan = json.loads(PLAN.read_text())
for key,file in {'4':'marine/4.mp4','11447823':'marine/11447823.mp4','acadia':'surface/acadia.mp4'}.items():
    reg = next(a for a in json.loads((PRIVATE/'rights/assets.json').read_text())['assets'] if a.get('file')=='library/'+file)
    plan['assets'][key]={k:reg[k] for k in ['file','source_url','licence','commercial_use','sha256']}
changes = {2:('real',0), 5:('harbor',38.25), 13:('11',23),
           17:('79',15), 18:('83',10), 20:('11447823',5.45), 24:('11447823',0),
           26:('acadia',10.3), 31:('92787550',7), 38:('sv3827',7.7),
           54:('nps08-4',0), 58:('4',9), 62:('nps08-4',10), 74:('92787580',6)}
labels = {17:'Batfish   /   Water in through the gut', 18:'Monkfish   /   Salt out through the gills', 31:'Seawater   /   Still liquid at 0 °C',
          54:'Weathering   /   Rock releases ions',
          58:'Beneath the seafloor   /   Water reacts with rock',
          62:'Salt returns when inputs exceed losses'}
for r in plan['shots']:
    i = r['id']
    if i not in changes:
        continue
    key, offset = changes[i]
    asset = plan['assets'][key]
    src = PRIVATE/asset['file']
    assert sha(src)==asset['sha256']
    r.update(assets=[key],offset=offset)
    overlay = Image.open(PRIVATE/f'cut9/{i}.png').convert('RGBA')
    if i==74:
        line='A. Jernung   •   S. Stierch   •   Nesnad'
        r['texts'][1].update(line=line,words=len(line.split()))
        draw=ImageDraw.Draw(overlay)
        draw.rectangle((100,300,1820,450),fill=(2,15,28,212))
        font=ImageFont.truetype(str(PRIVATE/'end/static/maison/fonts/cormorant-garamond-latin-wght-normal.woff2'),68)
        font.set_variation_by_axes([600])
        draw.text((960,390),line,font=font,anchor='mm',fill='white')
    if i==26:
        overlay.paste(Image.open(PRIVATE/'cut9/20.png').crop((0,0,1200,133)),(0,0))
        r['texts'][0].update(line='Today',words=1)
    if i in labels:
        line=labels[i]
        draw=ImageDraw.Draw(overlay)
        font=ImageFont.truetype(str(PRIVATE/'earth-Inter-Bold.otf'),56)
        a,b,c,d=draw.textbbox((74,181),line,font=font,anchor='lm')
        assert c<1830
        draw.rounded_rectangle((a-20,b-14,c+20,d+14),16,fill=(3,21,32,218))
        draw.text((74,181),line,font=font,anchor='lm',fill='white')
        r['texts'].append(dict(line=line,cap_px=40,words=len(line.split()),seconds=r['seconds']))
    png=out/f'{i}.png'
    overlay.save(png)
    cmd=['ffmpeg','-nostdin','-v','error','-n','-ss',str(offset),'-i',str(src),'-i',str(png)]
    width=2320 if i==13 else 1920
    graph=f'[0:v]fps=24,scale={width}:-2:out_range=tv:out_color_matrix=bt709,crop=1920:1080:{"200:0" if i==13 else "(iw-ow)/2:(ih-oh)/2"},setsar=1'
    if r['source']=='footage':
        graph+=',eq=contrast=1.035:saturation=1.03'
    graph+='[v];[v][1:v]overlay'
    if i==5:
        graph=graph.replace('fps=24','setpts=1.16*(PTS-STARTPTS),fps=24')
        r['speed']=1/1.16
    if i==2:
        cmd+=['-i',str(PRIVATE/'look/stripe.png')]
        graph+="[w];[w][2:v]overlay=enable='gte(n,91)',drawbox=x=555:y=550:w=876:h=9:color=black@0.75:t=fill:enable='gte(n,91)',drawbox=x=555:y=552:w=876:h=5:color=0x76eeff:t=fill:enable='gte(n,91)'"
    media=out/f'{i}.mp4'
    receipt=out/f'{i}.json'
    signature=sha(src)+sha(png)+sha(ROOT/'repair.py')
    if receipt.exists():
        prior=json.loads(receipt.read_text())
        assert prior['sig'].startswith(sha(src)+sha(png)) and sha(media)==prior['sha256']
        continue
    run(cmd+['-filter_complex',graph+'[o]','-map','[o]','-map_metadata','-1','-write_tmcd','0','-frames:v',str(r['frames']),'-c:v','libx264','-crf','15','-preset','veryfast','-threads','4','-pix_fmt','yuv420p','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-video_track_timescale','24000',str(media)])
    assert int(probe(media,'-show_streams')['streams'][0]['nb_frames'])==r['frames']
    receipt.write_text(json.dumps(dict(sig=signature,frames=r['frames'],source=sha(src),overlay=sha(png),sha256=sha(media))))
    print(i,flush=True)
(ROOT/'review/conform.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2)+'\n')
