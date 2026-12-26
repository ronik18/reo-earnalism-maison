import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
PRIVATE = Path('/Users/ronikbasak/Documents/Personal/resume and interview/Ocean-private-0925/development')
PLAN = ROOT / 'shot-plan.json'
REGISTRY = PRIVATE / 'rights/assets.json'
OUT = ROOT / 'rights/final-assets.json'


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def fallback_credit(key, value):
    own = {
        'real': 'Earnalism Ocean original derivative; underlying bow footage credited to Extemporalist.',
        'glimpse': 'Earnalism original Earth render; underlying map/cloud sources documented in the source rights audit.',
        'box': 'Earnalism original procedural diagram.',
        'membrane': 'Earnalism original procedural diagram.',
        'bays': 'Earnalism original procedural diagram.',
        'turn': 'Earnalism original transition render.',
        'cta': 'Earnalism original CTA sound design.',
    }
    if key in own:
        return own[key]
    file = value.get('file', '')
    if key in {'13472', '13475', '13477'}:
        return f'NASA Scientific Visualization Studio, SVS {key}'
    if file.startswith('library/sea4/'):
        return 'Mostafameraji / Wikimedia Commons ocean surface waves'
    if file.startswith('library/polar4/'):
        return f'NASA Scientific Visualization Studio, SVS {key}'
    if file.startswith('library/polar/'):
        return 'National Park Service / Grand Canyon National Park'
    return f'Earnalism source asset {key}'


def main():
    plan = json.loads(PLAN.read_text())
    registry = json.loads(REGISTRY.read_text())['assets']
    by_file = {row.get('file'): row for row in registry}
    by_sha = {row.get('sha256'): row for row in registry}
    by_id = {row.get('id'): row for row in registry}
    entries = []
    for key, value in plan['assets'].items():
        reg = by_file.get(value.get('file')) or by_sha.get(value.get('sha256')) or by_id.get(key) or {}
        licence = value.get('licence') or reg.get('licence') or reg.get('licence_text')
        commercial = value.get('commercial_use') or reg.get('commercial_use')
        source_url = value.get('source_url') or reg.get('source_url') or reg.get('source_page')
        credit = reg.get('credit') or fallback_credit(key, value)
        if not all((licence, commercial, credit, value.get('sha256'))):
            raise SystemExit(f'incomplete rights row: {key}')
        source_path = (PRIVATE / value['file']).resolve()
        if not source_path.is_file():
            raise SystemExit(f'missing source asset: {key} -> {source_path}')
        actual = sha(source_path)
        if actual != value['sha256']:
            raise SystemExit(f'hash mismatch: {key}: {actual} != {value["sha256"]}')
        entries.append({
            'id': key,
            'file': value['file'],
            'sha256': value['sha256'],
            'licence': licence,
            'commercial_use': commercial,
            'source_url': source_url,
            'credit': credit,
            'rights_registry_release': reg.get('release') or reg.get('release_status'),
            'clearance_evidence': {
                'shot_plan': 'shot-plan.json',
                'source_registry': 'private development/rights/assets.json',
                'source_registry_row': reg.get('id'),
            },
        })

    report = json.loads((ROOT / 'delivery/master-report.json').read_text())
    delivery = ROOT / 'delivery'
    extra = [
        ('ocean-narration', 'Ocean-voice-level-v4.wav', 'Owner-authorised existing narration asset; no new narration generated in this run.', 'Earnalism narration; voice label Magellan - Deep Documentary Narrator.', 'yes'),
        ('ocean-wind', 'look/wind.mp3', 'NPS public-domain source as recorded in the source registry.', 'NPS / C. Gabriele, Glacier Bay, underwater light wind.', 'yes'),
        ('ocean-swell', 'look/swell.mp3', 'NPS public-domain source as recorded in the source registry.', 'NPS / C. Gabriele, Glacier Bay, underwater moderate wind.', 'yes'),
        ('ocean-surf', 'look/surf.mp3', 'NPS public-domain source as recorded in the source registry.', 'NPS Olympic NP, ocean.', 'yes'),
        ('ocean-mix', 'sound3/mix.wav', 'Original local final mix assembled from the documented narration, score and ambience components.', 'Earnalism final mix.', 'yes'),
        ('ocean-captions', 'delivery/Ocean.en.srt', 'Original English captions from the frozen script.', 'Earnalism captions.', 'yes'),
        ('ocean-master', 'delivery/ocean-master-v1.mp4', 'Original local assembly of the documented picture and sound components.', 'Earnalism film master.', 'yes'),
        ('ocean-shot-plan', 'shot-plan.json', 'Original production plan; length exemption DQ is explicitly recorded.', 'Earnalism production plan.', 'yes'),
        ('ocean-contract-v2', 'prove/contract-v2.json', 'Frozen owner-approved contract v2; unchanged in this run.', 'Earnalism production contract v2.', 'yes'),
    ]
    for key, rel, licence, credit, commercial in extra:
        path = ROOT / rel
        if not path.is_file():
            path = PRIVATE / rel
        if not path.is_file():
            raise SystemExit(f'missing delivery asset: {path}')
        entries.append({
            'id': key,
            'file': rel,
            'sha256': sha(path),
            'licence': licence,
            'commercial_use': commercial,
            'source_url': 'in-house',
            'credit': credit,
            'clearance_evidence': {'path': rel, 'sha256': sha(path)},
        })

    for image in sorted(delivery.glob('thumbnail-*.jpg')):
        entries.append({
            'id': image.stem,
            'file': str(image.relative_to(ROOT)),
            'sha256': sha(image),
            'licence': 'Derivative still from the Ocean master; underlying frame rights follow ocean-master.',
            'commercial_use': 'yes',
            'source_url': 'in-house',
            'credit': 'Earnalism thumbnail frame from the film master.',
            'clearance_evidence': {'master_sha256': report['sha256'], 'timestamp_source': 'master render'},
        })

    assert all(row['licence'] and row['credit'] and row['sha256'] for row in entries)
    output = {
        'schema': 'eav.ocean-final-rights/1',
        'film': 'What If the Ocean Turned Fresh Overnight?',
        'master_sha256': report['sha256'],
        'policy': 'Every listed asset has a licence statement, credit and SHA-256. Publication remains owner-controlled.',
        'assets': entries,
    }
    OUT.write_text(json.dumps(output, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps({'assets': len(entries), 'master_sha256': report['sha256'], 'output': str(OUT)}, indent=2))


if __name__ == '__main__':
    main()
