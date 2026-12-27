from pathlib import Path
import hashlib,json,sys
root=Path(__file__).resolve().parent
delivery='final23' if '--clarify' in sys.argv else 'final'
version='23' if delivery=='final23' else '22'
if '--continuity' in sys.argv:delivery,version='final24','24'
if '--polish' in sys.argv:delivery,version='final25','25'
if '--finish' in sys.argv:delivery,version='final26','26'
if '--direct' in sys.argv:delivery,version='final27','27'
if '--revised' in sys.argv:delivery,version='final28','28'
if '--final29' in sys.argv:delivery,version='final29','29'
if '--v30' in sys.argv:delivery,version='final30','30'
if '--v31' in sys.argv:delivery,version='final31','31'
if '--v32' in sys.argv:delivery,version='final32','32'
if '--v33' in sys.argv:delivery,version='final33','33'
if '--v34' in sys.argv:delivery,version='final34','34'
report=json.loads((root/delivery/'master-report.json').read_text())
def pack(folder,file,questions,method):
    path=root/folder/file
    h=hashlib.sha256(path.read_bytes()).hexdigest()
    video=file.endswith('.mp4')
    assert path.stat().st_size<=10000000
    candidate=dict(path=file,sha256=h,role='video' if video else 'audio',mime_type='video/mp4' if video else 'audio/mpeg')
    packet=dict(schema='eav.gemini-review-packet/1',kind='media',title='Ocean v'+version[0]+'.'+version[-1]+' '+folder,
        review_id='ocean'+version+'-'+folder+'-'+h[:16],candidate=candidate,
        checklist=[dict(id=str(i+1),ask=q) for i,q in enumerate(questions)])
    binding=dict(master='../'+delivery+'/'+report['master'],master_sha256=report['sha256'],proxy=file,proxy_sha256=h,proxy_method=method)
    for name,data in [('packet',packet),('binding',binding)]:
        (path.parent/(name+'.json')).write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
cues=(root/delivery/'Ocean.en.srt').read_text().strip().split('\n\n')
assert len(cues)==143
asks=[]
for start in range(0,len(cues),13):
    part=cues[start:start+13]
    text=' '.join(' '.join(x.splitlines()[2:]) for x in part)
    asks.append(f'At {part[0].splitlines()[1][:8]} compare the following caption words with the audio exactly. Report omissions, substitutions, repeats or additions and exact times. Ignore spelling equivalents. '+text)
asks.append('Review all audio, including after the final speech. Locate any unexpected speech, clicks, dropped syllables, pumping, masking, pronunciation errors or awkward changes in level. Give times and confidence.')
if version in ('24','25'):
    prev=json.loads((root/'final23/master-report.json').read_text())
    binding=json.loads((root/'sound23/binding.json').read_text())
    for k in ('aac_sha256','subtitle_source_sha256','duration_seconds'):assert prev[k]==report[k]
    assert binding['master_sha256']==prev['sha256']
    assert binding['proxy_sha256']==hashlib.sha256((root/'sound23/mix.mp3').read_bytes()).hexdigest()
    (root/f'evidence/sound{version}.json').write_text(json.dumps(dict(master=report['sha256'],reviewed=prev['sha256'],same_aac=prev['aac_sha256'],same_subtitles=prev['subtitle_source_sha256'],receipt='../sound23/result/result.json',proxy=binding['proxy_sha256']),indent=2)+'\n')
else:pack('sound'+version,'mix.mp3',asks,'128 kbps stereo from final AAC with all 143 caption texts in order')
pack('picture'+version,'film.mp4',[
    'Check the complete film with the revised audio. Do images and narration align, particularly at the hull, fish, two bays, ice, Atlantic and weathering? State any mismatch and timestamp.',
    'Evaluate audio continuity, effects and voice balance across every scene change, especially 0:34–0:41, 2:16–2:20, 3:13–3:23, 5:42–5:47 and 5:58–6:09. Report any audible jumps, pumping or masking.',
    'Check the ending, credits, teaser and final cards. Look for mismatches and any unintended audio. Distinguish the one-frame-per-second proxy from defects. Give severity and time for each finding.',
    ('Check liquid labels for bubble obstruction at 3:45–4:06, gill cells 2:10, the ship, ion transfer 6:59–7:03 and all colour changes.' if version in ('28','29','30','31','32','33','34') else 'Check the circulation arrows around 3:35, river illustration at 4:31 and question at 7:07. Are they clear and relevant?')
    ]+(['Assess 2:39–2:51 fish anatomy, polar sunrise and Greenland at 3:01, both water columns and brine drainage 3:45–4:31. Flag physical, directional or timing mistakes.', 'Check 4:42–4:55 globe, clouds, day and night boundary, 4:59–5:16 deep circulation, 5:22 camera-lit octopus, organism at 7:34–7:36.735 and orbital twilight through 7:41.5. Is the picture aligned with the words?'] if version in ('27','28','29','30','31','32','33','34') else [])+(['Check salt removal and flow change at 2:19–2:24, fish at 2:43, winter diagrams 3:45–4:30, rock and water models at 6:26 and 6:54, the question transition 7:03–7:10 and the stripe return 7:52–7:54. Flag specific wrong or confusing visuals.'] if version!='22' else [])+(['Evaluate the continuity of the cruise ship 0:45-0:51, monkfish 2:10-2:19, left/right identity through 3:10-4:31, direction of circulation 5:03-5:10 and salt question 7:04-7:08. Report conflicting labels and specific continuity issues.'] if version in ('24','25') else [])+(['Check kidneys from 2:43 to 2:47, gill uptake after 2:47, the seawater cutaway between the comparison diagrams at 4:06 and the geology at 6:26 and 6:55. Identify any conflicts with the words.'] if version in ('25','26') else []),'512x288 1fps with complete mono AAC from v'+version[0]+'.'+version[-1]+'. Captions reviewed in separate sound packet.')
