"""Read-only: measure the imported narration of the title (no ledger/record writes) and write measured-timing.json.

Usage: python3 measure_narration.py <scratch_dir> <out.json>
Uses eav.cli._measured_track exactly as bundle-audio does (ffprobe on the imported ElevenLabs takes + room tone),
into a scratch WAV that is not part of the title."""
import json, sys
from pathlib import Path
EAV = '/home/user/reo-earnalism-maison/skills/earnalism-audiovisual/software'
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, EAV)
from eav import cli

scratch, out = Path(sys.argv[1]), Path(sys.argv[2])
rec = cli._record(ROOT); plan = cli._plan(rec); src = cli._json(ROOT / 'source.json'); lang = plan['language']
res = {'root': str(ROOT), 'units': []}
for i, f in enumerate(plan['plan']['films'], 1):
    job = cli._latest_job(rec, 'narration', cli._film_target(i))
    style = job.get('style')
    units = [u for sc in f['scenes'] for u in cli.voice_units(sc, {'description': ''}, None, lang, *([style] if style is not None else []))]
    timing, prov = cli._measured_track(rec, units, job, scratch / f'film{i}.wav')
    scenes = {}
    for t in timing:
        scenes.setdefault(t['unit_key'].split('-')[0], []).append(t)
    res['narration_job_id'] = job['job_id']
    res['method'] = prov['method'] + ' (ffprobe) via bundle-audio\'s own _measured_track'
    res['track_sha256'] = prov['track_sha256']
    res['narration_end_s'] = timing[-1]['end']
    res['scenes'] = [{'scene_id': s['scene_id'], 'start': scenes[s['scene_id']][0]['start'], 'end': scenes[s['scene_id']][-1]['end'],
                      'headings': [b['text'] for b in s['blocks'] if b['kind'] == 'heading']} for s in f['scenes']]
    res['unit_intervals'] = [[t['unit_key'], t['start'], t['end']] for t in timing]
res['source_units'] = [{'unit_id': u['unit_id'], 'title': u['title'], 'paragraphs': len(u['paragraphs'])} for u in src['units']]
out.write_text(json.dumps(res, ensure_ascii=False, indent=1))
print('narration end', res['narration_end_s'], 'units', len(res['unit_intervals']), 'scenes', len(res['scenes']))
