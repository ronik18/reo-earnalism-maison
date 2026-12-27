"""Stream-copy original picture and captions. Bind the corrected track to a new hash."""
from pathlib import Path
import hashlib, json, shutil, subprocess as sp, sys
here=Path(__file__).resolve().parent
root=here.parents[1]
old=Path(sys.argv[1])
mix=here/'sessions/balance2'
review_fixes='--picture' in sys.argv
polish='--polish' in sys.argv
continuity=polish or '--continuity' in sys.argv
revision=continuity or '--clarify' in sys.argv
changed=[19,21,27,29,30,31,32,33,34,35,53,58,59,60] if revision else [27,35,60]
conform='conform-23' if revision else 'conform-22'
out=here/'final23' if revision else here/('final' if review_fixes else 'candidate')
updates=[5,18,26,27,28,39,59] if continuity else []
if continuity:
    changed=sorted(set(changed+updates))
    conform='conform-24'
    out=here/'final24'
last=[18,21,22,26,53,58] if polish else []
if polish:
    changed=sorted((set(changed)|set(last))-{31})
    conform='conform-25'
    out=here/'final25'
eighth='--v35' in sys.argv
seventh=eighth or '--v34' in sys.argv
sixth=seventh or '--v33' in sys.argv
fifth=sixth or '--v32' in sys.argv
fourth=fifth or '--v31' in sys.argv
third=fourth or '--v30' in sys.argv
nextcut=third or '--final29' in sys.argv
revised=nextcut or '--revised' in sys.argv
direct=revised or '--direct' in sys.argv
finish=direct or '--finish' in sys.argv
rev='35' if eighth else '34' if seventh else '33' if sixth else '32' if fifth else '31' if fourth else '30' if third else '29' if nextcut else '28' if revised else '27' if direct else '26'
if finish:
    mix=here/f'sessions/balance{rev}'
    if revised and not nextcut:mix=here/'sessions/balance28c'
    review_fixes=True
    changed=sorted(int(p.stem) for p in Path(f'cuts{rev}').glob('[0-9]*.json'))
    if revised:assert changed==json.loads(Path(f'cuts{rev}/list.json').read_text())
    else:assert len(changed)==(20 if direct else 22)
    conform=f'conform-{rev}'
    out=here/f'final{rev}'
def cut_path(i):
    if finish:return here/f'cuts{rev}'/str(i)
    if i in last:return here/'cuts25'/str(i)
    return here/('cuts24' if i in updates else 'cuts')/str(i)
out.mkdir(exist_ok=True)
def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def media(path, *flags):
    return sp.check_output(['ffmpeg','-nostdin','-v','error','-i',str(path),*flags,'-'])
def digest(path,kind):
    return media(path,'-map','0:'+kind,'-c','copy','-f','hash','-hash','sha256').decode().strip().split('=')[1]
def probe(path,*flags):
    return json.loads(sp.check_output(['ffprobe','-v','error',*flags,'-of','json',str(path)]))
def write(path,obj):
    path.write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n')
candidate=out/'ocean-master-v2.3.mp4' if revision else out/('ocean-master-v2.2.mp4' if review_fixes else 'ocean-master-v2.1.mp4')
if continuity:candidate=out/'ocean-master-v2.4.mp4'
if polish:candidate=out/'ocean-master-v2.5.mp4'
if finish:candidate=out/f'ocean-master-v{rev[0]}.{rev[-1]}.mp4'
base=json.loads((root/'delivery/master-report.json').read_text())
assert sha(old)==base['sha256']=='ec4345d38a4cbad3be57727d78739c4703921d8d87728e602356640934541b07'
gain=json.loads((mix/'gain.json').read_text())
for name,h in gain['outputs'].items():assert sha(mix/name)==h
assert not json.loads((mix/'pcm-levels.json').read_text())['failed']
for file in ['title.txt','chapters.txt','description.md','mid-roll-times.txt','Ocean.en.srt','thumbnail-01-ship.jpg','thumbnail-02-ocean.jpg','thumbnail-03-harbour.jpg']:
    shutil.copyfile(root/'delivery'/file,out/file)
if polish:
    d=out/'description.md'
    d.write_text(d.read_text().rstrip()+'\n\nNASA, NOAA and the National Park Service supplied source material. They do not endorse this independent Earnalism film.\n')
if finish:
    previous=here/('final34' if eighth else 'final33' if seventh else 'final32' if sixth else 'final31' if fifth else 'final30' if fourth else 'final29' if third else 'final28' if nextcut else 'final27' if revised else 'final26' if direct else 'final25')
    prior=json.loads((previous/'master-report.json').read_text())
    source=json.loads((previous/'final-assets.json').read_text())
    assert source['master_sha256']==prior['sha256']==sha(previous/prior['master'])
    paths=[l[6:-1] for l in Path('sessions/assembly34.txt' if eighth else 'sessions/assembly33.txt' if seventh else 'sessions/assembly32.txt' if sixth else 'sessions/assembly31.txt' if fifth else 'sessions/assembly30.txt' if fourth else 'sessions/assembly29.txt' if third else 'sessions/assembly28.txt' if nextcut else 'sessions/assembly27.txt' if revised else 'sessions/assembly26.txt' if direct else 'sessions/assembly.txt').read_text().splitlines() if l.startswith('file')]
    rows={i['id']:i for i in source['assets']}
    base['segments']=[dict(s,source=p,sha256=rows['shot-'+str(s['id'])]['sha256']) for p,s in zip(paths,json.loads(Path(f'conform-{rev}.json').read_text())['shots'],strict=True)]
    extra=json.loads(Path(f'cuts{rev}/sources.json').read_text())
    text=(previous/'description.md').read_text().rstrip()+'\n\n'+'\n'.join(i['credit'] for i in extra if i['id'].startswith('nasa-'))+'\n'
    text+='Ordinary runoff, compared with the whole ocean. The day and night map combines NASA datasets from different dates.\nhttps://oceanservice.noaa.gov/facts/riversnotsalty.html\n'
    if direct:
        text='\n'.join(l for l in (previous/'description.md').read_text().splitlines() if not l.startswith('Image courtesy of the Earth Science'))+'\n'
        text+='Orbital sunrise and twilight, cloud drift, ice, fish anatomy and currents are illustrations. Cloud data from NASA Goddard, Reto Stöckli.\n'
    if revised:
        text=(previous/'description.md').read_text().rstrip()+'\nImage courtesy of the Earth Science and Remote Sensing Unit, NASA Johnson Space Center. Orbital models use photographs ISS067-E-264803 and ISS071-E-67117. https://eol.jsc.nasa.gov/\n'
    if nextcut:text=Path('description29.md').read_text()
    assert len(text)<5000
    (out/'description.md').write_text(text)
if review_fixes and not candidate.exists():
    entries=[]
    if not revised:assert shutil.disk_usage(out).free>old.stat().st_size+550_000_000
    estimate=20_000_000 if revised else (mix/"mix.m4a").stat().st_size
    for shot in base['segments']:
        i=shot['id']
        src=Path(shot['source'])
        if i in changed:
            src=cut_path(i).with_suffix('.mp4')
            assert sha(src)==json.loads(src.with_suffix('.json').read_text())['sha256']
        else:
            assert sha(src)==shot['sha256']
        estimate+=src.stat().st_size
        entries.append(f"file '{src}'\nduration {shot['frames']/24:.9f}\n")
    if revised:
        # Budget all video containers and 20 MB for inline AAC and mux overhead.
        if sixth and not eighth:estimate=2*sum(cut_path(n).with_suffix(".mp4").stat().st_size for n in changed)
        free=shutil.disk_usage(out).free
        print('available, input containers, reserve',free,estimate,550_000_000,flush=True)
        assert free>estimate+550_000_000
    concat=here/(f'sessions/assembly{rev}.txt' if finish else 'sessions/assembly.txt')
    concat.write_text(''.join(entries))
    partial=out/'partial.mp4'
    if sixth and not eighth:
        if seventh:from mux34 import assemble
        else:from mux33 import assemble
        assemble(previous/prior['master'],partial,base['segments'],changed)
    else:sp.run(['ffmpeg','-nostdin','-v','error','-n','-f','concat','-safe','0','-i',str(concat),
        '-i',str(mix/('mix.wav' if revised else 'mix.m4a')),'-i',str(out/'Ocean.en.srt'),'-map','0:v','-map','1:a','-map','2:s',
        '-c:v','copy','-bsf:v','setts=pts=round(PTS/1000)*1000:dts=N*1000-2000:duration=1000' if eighth else 'setts=pts=round(PTS/1000)*1000:dts=round(DTS/1000)*1000:duration=1000',
        *(['-c:a','aac','-b:a','320k'] if revised else ['-c:a','copy']),'-c:s','mov_text','-metadata:s:s:0','language=eng','-disposition:s:0','default',
        '-metadata','title=What If the Ocean Turned Fresh Overnight?','-metadata','artist=Earnalism',
        '-video_track_timescale','24000','-movflags','+faststart',str(partial)],check=True)
    partial.rename(candidate)
elif not candidate.exists():
    if not revised:assert shutil.disk_usage(out).free>old.stat().st_size+550_000_000
    partial=out/'partial.mp4'
    sp.run(['ffmpeg','-nostdin','-v','error','-n','-i',str(old),'-i',str(mix/'mix.m4a'),
        '-map','0:v:0','-map','1:a:0','-map','0:s:0','-c','copy','-disposition:s:0','default',
        '-metadata:s:s:0','language=eng','-video_track_timescale','24000','-movflags','+faststart',str(partial)],check=True)
    partial.rename(candidate)
count=12522 if eighth else 12762
runtime=count/24
streams=probe(candidate,'-show_streams','-show_format')
v,a,s=streams['streams']
assert (v['width'],v['height'],v['avg_frame_rate'],v['nb_frames'],v['time_base'])==(1920,1080,'24/1',str(count),'1/24000')
assert (a['codec_name'],a['channels'],a['sample_rate'])==('aac',2,'48000')
assert v['start_time']==a['start_time']=='0.000000' and v['duration']==a['duration']==f'{runtime:.6f}'
assert s['tags']['language']=='eng' and s['disposition']['default']==1
video=digest(candidate,'v')
if not review_fixes: assert video==digest(old,'v')
audio=digest(candidate,'a')
if revised:
    check=media(mix/'mix.wav','-map','0:a','-c:a','aac','-b:a','320k','-f','hash','-hash','sha256')
    assert audio==check.decode().strip().split('=')[1]
else:assert audio==digest(mix/'mix.m4a','a')
subs=media(candidate,'-map','0:s:0','-f','srt').decode().strip()
assert subs==(out/'Ocean.en.srt').read_text().strip() and subs.count('-->')==143
packets=probe(candidate,'-select_streams','v','-show_entries','packet=pts,duration')['packets']
assert sorted((p['pts'],p['duration']) for p in packets)==[(i*1000,1000) for i in range(count)]
with candidate.open('rb') as f: assert f.read(48).index(b'moov')>0
h=sha(candidate)
(out/(candidate.name+'.sha256')).write_text(h+'  '+candidate.name+'\n')
report=dict(master=candidate.name,sha256=h,bytes=candidate.stat().st_size,previous_master=base['sha256'],
    frames=count,duration_seconds=runtime,video_sha256=video,aac_sha256=audio,video_stream_copy=True,caption_cues=143,
    audio_mix_sha256=gain['outputs']['mix.wav'],subtitle_source_sha256=sha(out/'Ocean.en.srt'),streams=streams,
    plan_sha256=base['plan_sha256'],contract_v2_sha256=base['contract_v2_sha256'],conform_sha256=base['conform_sha256'],
    changed_shots_only=[],reused_accepted_shots=80)
if review_fixes:
    report.update(changed_shots_only=changed,reused_accepted_shots=80-len(changed),conform_sha256=sha(here/(conform+'.json')),video_stream_copy=False)
    (out/'identity.txt').write_text(f'Ocean • independent browser viewing\n{candidate.name}\nSHA-256 {h}\n{candidate.stat().st_size} bytes\n{runtime} seconds • {count:,} frames • 1920 × 1080 • 24 fps H.264\nStereo AAC • 48 kHz • English captions\n')
if finish:report['previous_master']=prior['sha256']
write(out/'master-report.json',report)
rights=json.loads((root/'rights/final-assets.json').read_text())
assert rights['master_sha256']==base['sha256']
rights['master_sha256']=h
for item in rights['assets']:
    if item['id']=='ocean-master':
        item['id']='ocean-master-v2-source'
    if item['id']=='ocean-mix':
        item['id']='ocean-mix-v2-source'
    if item['id'].startswith('thumbnail-'):
        assert sha(out/Path(item['file']).name)==item['sha256']
for name,key in [('voice.wav','levelled-narration'),('bed.wav','background'),('mix.wav','ocean-mix'),('mix.m4a','encoded-audio'),(candidate.name,'ocean-master')]:
    if revised and key=="encoded-audio":continue
    src=candidate if name==candidate.name else mix/name
    rights['assets'].append(dict(id=key,file=name,sha256=sha(src),credit='Earnalism • '+key,
       licence='Local edit with retained component terms from the v2 register, including ElevenLabs Creator and original Earnalism score.',
       commercial_use='yes',derived_from=base['sha256']))
if review_fixes:
    rights['assets']=[e for e in rights['assets'] if e['id']!='river7']
    for row in rights['assets']:
        if row['id'] in {f'shot-{n}' for n in changed}:
            row.update(json.loads((cut_path(int(row['id'][5:])).with_suffix('.json')).read_text()))
    rights['assets'].append(dict(id=conform,file=conform+'.json',sha256=sha(here/(conform+'.json')),licence='Original production plan',credit='Earnalism',commercial_use='yes'))
if continuity:
    rights['assets']=[row for row in rights['assets'] if row['id']!='acadia']
if finish:
    rights=source
    if direct: rights['assets']=[r for r in rights['assets'] if r['id'] not in ('nasa-iss071e067117','polar-sunrise')]
    rights['master_sha256']=h
    for i in changed:rows[f'shot-{i}'].update(json.loads(cut_path(i).with_suffix('.json').read_text()))
    for key in ['background','ocean-mix','encoded-audio','ocean-master']:
        r=rows[key]
        r.update(derived_from=r['sha256'],file=candidate.name if key=='ocean-master' else r['file'])
        if revised and key=='encoded-audio':
            r.update(file=candidate.name+'#audio-packets',sha256=audio)
            continue
        r['sha256']=sha(candidate if key=='ocean-master' else mix/r['file'])
    rights['assets']+=extra+[dict(id=conform,file=conform+'.json',sha256=sha(here/(conform+'.json')),licence='Original production plan',credit='Earnalism',commercial_use='yes')]
    for r in rights['assets']:assert r['credit'] and r['licence'] and len(r['sha256'])==64
    missing={k for s in base['segments'] for k in s['assets']}-{r['id'] for r in rights['assets']}
    assert not missing,missing
write(out/'final-assets.json',rights)
if finish:(out/'SHA256SUMS.txt').write_text(''.join(sha(p)+'  '+p.name+'\n' for p in sorted(out.iterdir()) if p.name!='SHA256SUMS.txt'))
print(h,candidate.stat().st_size,flush=True)
