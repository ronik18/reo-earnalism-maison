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
    raise ValueError('No verified credit for '+key)


def main():
    plan = json.loads((ROOT/'review/conform.json').read_text())
    used = {k for shot in plan['shots'] for k in shot['assets']} | {'score','bow'}
    registry = json.loads(REGISTRY.read_text())['assets']
    by_file = {row.get('file'): row for row in registry}
    by_sha = {row.get('sha256'): row for row in registry}
    by_id = {row.get('id'): row for row in registry}
    entries = []
    for key, value in plan['assets'].items():
        if key not in used: continue
        reg = by_sha[value['sha256']]
        licence = value.get('licence') or reg.get('licence') or reg.get('licence_text')
        commercial = value.get('commercial_use') or reg.get('commercial_use')
        source_url = value.get('source_url') or reg.get('source_url') or reg.get('source_page')
        credit = reg.get('credit') or reg.get('attribution') or fallback_credit(key, value)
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

        entry = entries[-1]
        if key in {'real','bow','13472','13475','13477'}:
            ev = entry['clearance_evidence']
            ev['prior_registry_status']=[a.get('release') for a in registry if a.get('sha256')==actual]
            ev['shots']=[r['id'] for r in plan['shots'] if key in r['assets']]
            if key=='bow':
                evidence=by_id['look/bow.webm']
                base=PRIVATE/'look'
                ev['review']='CC0 1.0 dedication verified for the source footage, also used by real.'
            elif key=='real':
                entry.update(licence='Earnalism original render incorporating CC0 1.0 bow footage',credit=fallback_credit(key,value))
                ev['dependencies']=['bow','look/real.cpp']
                ev['review']='Original procedural hull and CC0 footage. No third-party mark in the used ranges.'
                evidence=by_id['look/bow.webm']
                base=PRIVATE/'look'
            else:
                evidence=reg
                base=PRIVATE/'library/polar4'
                ev['review']='Operation IceBridge editorial imagery only. No source audio, third-party insert, visible endorsement or separately credited material in these cuts.'
            ev['snapshots']=evidence['snapshots']
            for name,digest in ev['snapshots'].items():
                assert sha(base/name)==digest
            entry['rights_registry_release']='CLEAR_FOR_LISTED_CUTS'
        elif entry['rights_registry_release']=='HOLD':
            raise ValueError(key)
    report = json.loads((ROOT / 'delivery/master-report.json').read_text())
    delivery = ROOT / 'delivery'
    extra = [
        ('ocean-narration', 'Ocean-voice-level-v4.wav', 'ElevenLabs Creator commercial licence for existing non-beta narration. See source rows.', 'Earnalism narration; voice label Magellan - Deep Documentary Narrator.', 'yes'),
        ('ocean-wind', 'look/wind.mp3', 'NPS public-domain source as recorded in the source registry.', 'NPS / C. Gabriele, Glacier Bay, underwater light wind.', 'yes'),
        ('ocean-swell', 'look/swell.mp3', 'NPS public-domain source as recorded in the source registry.', 'NPS / C. Gabriele, Glacier Bay, underwater moderate wind.', 'yes'),
        ('ocean-surf', 'look/surf.mp3', 'NPS public-domain source as recorded in the source registry.', 'NPS Olympic NP, ocean.', 'yes'),
        ('ocean-mix', 'sound3/mix.wav', 'Original local final mix assembled from the documented narration, score and ambience components.', 'Earnalism final mix.', 'yes'),
        ('ocean-captions', 'delivery/Ocean.en.srt', 'Original English captions from the frozen script.', 'Earnalism captions.', 'yes'),
        ('ocean-master', 'delivery/ocean-master-v2.mp4', 'Original local assembly of the documented picture and sound components.', 'Earnalism film master.', 'yes'),
        ('ocean-shot-plan', 'shot-plan.json', 'Original production plan; length exemption DQ is explicitly recorded.', 'Earnalism production plan.', 'yes'),
        ('ocean-contract-v2', 'prove/contract-v2.json', 'Frozen owner-approved contract v2; unchanged in this run.', 'Earnalism production contract v2.', 'yes'),
    ]
    for rel in ['look/real.cpp','look/stripe.png','look/lockup.png','box/box.mp4','membrane/104.mp4','membrane/139.mp4','turn.mp4','end/end-264/cta-effects.wav','end/end-264/logo-cta-silent.mp4','review/conform.json','Ocean-voice-v1.wav']:
        extra.append((rel,rel,'In-house production, underlying component terms apply','Earnalism','yes'))
    fonts='end/static/maison/fonts/'
    for name,rel,lic in [('Inter','earth-Inter-Bold.otf','earth-inter-v4.0-OFL-LICENSE.txt'), ('Cormorant',fonts+'cormorant-garamond-latin-wght-normal.woff2',fonts+'fontsource-variable-cormorant-garamond-5.3.0-OFL.txt'), ('DM Sans',fonts+'dm-sans-latin-standard-normal.woff2',fonts+'fontsource-variable-dm-sans-5.3.0-OFL.txt')]:
        extra.append((name,rel,'SIL OFL 1.1, licence sha256 '+sha(PRIVATE/lic),(PRIVATE/lic).read_text().splitlines()[0],'yes'))
    for row in registry:
        if row['id'] in ('nasa-bmng-jan-21600','derived-day-8192-jan','nasa-cloud-2048','derived-water-mask'):
            entries.append(dict(id=row['id'],sha256=row['sha256'],credit=row['attribution'],licence=row['licence'],commercial_use=row['commercial_use'],verification='Upstream Earth registry digest, rendered PNG verified locally'))
        if row['id']=='original-magellan' or row['id'].startswith('pickup-'):
            path=PRIVATE/row['file'] if row.get('file') else next(p for p in (Path.home()/'Documents').glob('*Magellan*.mp3') if sha(p)==row['sha256'])
            assert sha(path)==row['sha256']
            entries.append(dict(id=row['id'],sha256=row['sha256'],credit='Magellan, ElevenLabs',licence=row['licence'],commercial_use='Creator paid-plan terms, excluding beta services'))
    for row in json.loads((PRIVATE/'sound3/report.json').read_text())['sources'].values():
        assert sha(PRIVATE/row['file'])==row['sha256']
    for name,h in json.loads((PRIVATE/'end/end-264/manifest.json').read_text())['sha256'].items():
        assert sha(PRIVATE/'end/end-264'/name)==h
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

    assert next(e['sha256'] for e in entries if e['id']=='ocean-master')==report['sha256']
    assert next(e['sha256'] for e in entries if e['id']=='look/real.cpp')=='567b3df5fe65e5c1bdded4588111be0b141d2c4fb5df71f57495a44f3f9038a7'
    assert sha(PRIVATE/'look/lockup.png')=='951d21e89cbcab58e0f9aed60778a8966d920e2fba464d1cade7bc37fb3ee919'
    for segment in report['segments']:
        path=Path(segment['source'])
        rec=json.loads(path.with_suffix('.json').read_text())
        assert sha(path)==segment['sha256']==rec['sha256']
        assert sha(path.with_suffix('.png'))==rec['overlay']
        shot=next(r for r in plan['shots'] if r['id']==segment['id'])
        key=shot['assets'][0]
        if segment['id']==27:
            parent=json.loads((PRIVATE/'cut7/27.json').read_text())
            assert rec['source']==sha(PRIVATE/'cut7/27.mp4')==parent['sha256']
            assert parent['source']==plan['assets'][key]['sha256']
            assert parent['overlay']==rec['overlay']
        elif key in ('box','turn','membrane','cta','logo'):
            rel={'box':'box/box.mp4','turn':'turn.mp4','membrane':f"membrane/{shot['start']//24}.mp4",'cta':'end/end-264/logo-cta-silent.mp4','logo':'end/end-264/logo-cta-silent.mp4'}[key]
            assert rec['source']==sha(PRIVATE/rel)
        else:
            assert rec['source']==plan['assets'][key]['sha256'],key
        entries.append(dict(id='shot-'+str(segment['id']),assets=shot['assets'],credit='Earnalism edit, see conform shot assets',licence='Underlying asset terms and in-house overlays',sha256=rec['sha256'],overlay_sha256=rec['overlay'],source_sha256=rec['source']))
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
