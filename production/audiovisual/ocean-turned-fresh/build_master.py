import hashlib
import json
import subprocess as sp
from pathlib import Path


ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[3]
PRIVATE = Path('/Users/ronikbasak/Documents/Personal/resume and interview/Ocean-private-0925/development')
DELIVERY = ROOT / 'delivery'
PLAN = ROOT / 'shot-plan.json'
OUTPUT = DELIVERY / 'ocean-master-v2.mp4'
PARTIAL = DELIVERY / 'ocean-master-v2.partial.mp4'


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def run(cmd, **kwargs):
    return sp.run(cmd, check=True, **kwargs)


def probe(path: Path, *args):
    raw = sp.check_output(['ffprobe', '-v', 'error', *args, '-of', 'json', str(path)])
    return json.loads(raw)


def main():
    DELIVERY.mkdir(parents=True, exist_ok=True)
    if OUTPUT.exists():
        raise SystemExit(f'refusing to overwrite existing render: {OUTPUT}')

    plan = json.loads(PLAN.read_text())
    if plan.get('length_exemption') != 'DQ':
        raise SystemExit('shot plan is not bound to length_exemption DQ')
    conform = ROOT/'review/conform.json'
    shots = json.loads(conform.read_text())['shots']
    assert [(s['id'],s['start'],s['frames']) for s in shots] == [(s['id'],s['start'],s['frames']) for s in plan['shots']]
    if len(shots) != 80:
        raise SystemExit(f'expected 80 R9 shots, got {len(shots)}')

    rows = []
    changed_ids = set()
    for shot in shots:
        shot_id = shot['id']
        cut = PRIVATE / 'cut9'
        if shot != next(s for s in plan['shots'] if s['id']==shot_id) or shot_id in (2,13):
            cut = ROOT/'review/cut10'
            changed_ids.add(shot_id)
        media = cut / f'{shot_id}.mp4'
        receipt_path = cut / f'{shot_id}.json'
        overlay = cut / f'{shot_id}.png'
        receipt = json.loads(receipt_path.read_text())
        if shot['frames'] != receipt['frames']:
            raise SystemExit(f'frame receipt mismatch for shot {shot_id}')
        if sha(media) != receipt['sha256']:
            raise SystemExit(f'media receipt mismatch for shot {shot_id}')
        if sha(overlay) != receipt['overlay']:
            raise SystemExit(f'overlay receipt mismatch for shot {shot_id}')
        rows.append({
            'id': shot_id,
            'frames': shot['frames'],
            'source': str(media),
            'sha256': receipt['sha256'],
            'cut': cut.name,
        })

    total_frames = sum(row['frames'] for row in rows)
    if total_frames != 12762:
        raise SystemExit(f'expected 12762 frames, got {total_frames}')
    concat = DELIVERY / 'ocean-master-v2.concat.txt'
    concat.write_text(''.join(
        f"file '{row['source']}'\n"
        f"duration {row['frames'] / 24:.9f}\n"
        for row in rows
    ))

    mix = PRIVATE / 'sound3/mix.wav'
    srt = DELIVERY / 'Ocean.en.srt'
    if sha(mix) != json.loads((PRIVATE / 'sound3/report.json').read_text())['mix_sha256']:
        raise SystemExit('sound3 mix hash does not match its report')

    if not PARTIAL.exists():
        run([
            'ffmpeg', '-nostdin', '-n', '-hide_banner', '-loglevel', 'error',
            '-f', 'concat', '-safe', '0', '-i', str(concat),
            '-i', str(mix), '-i', str(srt), '-t', str(total_frames / 24),
            '-map', '0:v:0', '-map', '1:a:0', '-map', '2:0',
            '-c:v', 'copy',
            '-bsf:v', 'setts=pts=round(PTS/1000)*1000:dts=round(DTS/1000)*1000:duration=1000',
            '-c:a', 'aac', '-b:a', '320k',
            '-c:s', 'mov_text', '-metadata:s:s:0', 'language=eng',
            '-disposition:s:0', 'default', '-video_track_timescale', '24000',
            '-metadata', 'title=What If the Ocean Turned Fresh Overnight?',
            '-metadata', 'artist=Earnalism',
            '-metadata', 'comment=Ocean film master; private release candidate',
            '-movflags', '+faststart', str(PARTIAL),
        ])

    streams = probe(PARTIAL, '-show_streams')
    video = next(s for s in streams['streams'] if s['codec_type'] == 'video')
    audio = next(s for s in streams['streams'] if s['codec_type'] == 'audio')
    subs = next(s for s in streams['streams'] if s['codec_type'] == 'subtitle')
    if video.get('width') != 1920 or video.get('height') != 1080:
        raise SystemExit('master picture is not 1920x1080')
    if video.get('avg_frame_rate') != '24/1':
        raise SystemExit(f"master frame rate is {video.get('avg_frame_rate')}")
    if audio.get('sample_rate') != '48000' or audio.get('channels') != 2:
        raise SystemExit('master audio is not stereo 48 kHz')
    if subs.get('tags', {}).get('language') != 'eng':
        raise SystemExit('master subtitle language is not eng')

    packets = probe(PARTIAL, '-select_streams', 'v', '-show_entries', 'packet=pts,duration')['packets']
    expected_pts = list(range(0, total_frames * 1000, 1000))
    actual_pts = [int(packet['pts']) for packet in packets]
    if sorted(actual_pts) != expected_pts or any(int(packet['duration']) != 1000 for packet in packets):
        raise SystemExit('video packet timing is not a contiguous 24 fps sequence')

    extracted = sp.check_output(['ffmpeg', '-v', 'error', '-i', str(PARTIAL), '-map', '0:s:0', '-f', 'srt', '-'])
    if extracted.decode().strip() != srt.read_text().strip():
        raise SystemExit('embedded captions differ from Ocean-v2.en.srt')

    meter = sp.run(
        ['ffmpeg', '-nostdin', '-hide_banner', '-i', str(PARTIAL), '-map', '0:a:0',
         '-af', 'ebur128=peak=true:framelog=verbose', '-f', 'null', '-'],
        check=True, capture_output=True, text=True,
    ).stderr
    PARTIAL.rename(OUTPUT)
    report = {
        'master': OUTPUT.name,
        'sha256': sha(OUTPUT),
        'frames': total_frames,
        'duration_seconds': total_frames / 24,
        'plan_sha256': sha(PLAN),
        'contract_v2_sha256': sha(ROOT / 'prove/contract-v2.json'),
        'audio_mix': str(mix),
        'audio_mix_sha256': sha(mix),
        'subtitle_source': str(srt),
        'subtitle_source_sha256': sha(srt),
        'changed_shots_only': sorted(changed_ids),
        'conform_sha256': sha(conform),
        'reused_accepted_shots': len(rows)-len(changed_ids),
        'streams': streams,
        'ebur128_log': meter.split('Summary:')[-1].strip(),
        'segments': rows,
    }
    (DELIVERY / 'master-report.json').write_text(json.dumps(report, indent=2) + '\n')
    (DELIVERY / 'ocean-master-v2.mp4.sha256').write_text(f"{report['sha256']}  {OUTPUT.name}\n")
    print(json.dumps({k: report[k] for k in ('master', 'sha256', 'frames', 'duration_seconds', 'changed_shots_only')}, indent=2))


if __name__ == '__main__':
    main()
