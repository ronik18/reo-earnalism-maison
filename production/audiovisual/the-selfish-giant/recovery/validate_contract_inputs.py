"""Read-only validation of The Selfish Giant contract's pinned source inputs.

This proves input/paragraph binding only. It never freezes a contract, accepts a
film, clears rights, allocates money or contacts a provider.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re


def check(root):
    root = Path(root)
    try:
        contract = json.loads((root / 'prove/contract-v1.json').read_text())
        raw_source, raw_plan = (root / 'source.json').read_bytes(), (root / 'plan.json').read_bytes()
        source, plan = json.loads(raw_source), json.loads(raw_plan)
        paragraphs = [p for unit in source['units'] for p in unit['paragraphs']]
        planned = plan['plan']['films'][0]['scenes']
    except (OSError, ValueError, KeyError, TypeError, IndexError):
        return ['Required pinned inputs are missing or malformed']
    problems, pins = [], {}
    for note in contract.get('notes', []):
        if not isinstance(note, str) or not note.startswith('PIN '):
            continue
        match = re.fullmatch(r'PIN (source\.json|source\.content_sha256|plan\.json) SHA256 ([0-9a-f]{64})', note)
        if not match or match[1] in pins:
            problems.append('Unrecognized or duplicate input pin')
        else:
            pins[match[1]] = match[2]
    actual = {'source.json': sha256(raw_source).hexdigest(), 'plan.json': sha256(raw_plan).hexdigest(),
              'source.content_sha256': source.get('content_sha256')}
    for name, digest in actual.items():
        if pins.get(name) != digest:
            problems.append('Missing or changed pin: ' + name)
    if problems:
        return problems
    anchors = {p['anchor_id']: (i + 1, p['text']) for i, p in enumerate(paragraphs)}
    if len(anchors) != len(paragraphs) or len(paragraphs) != 32:
        problems.append('Source must retain its 32 uniquely anchored paragraphs')
    rows = contract.get('scenes', [])
    if [s.get('scene') for s in rows] != [s['scene_id'] for s in planned]:
        problems.append('Contract scene order differs from pinned plan')
    by_scene = {s.get('scene'): s for s in rows}
    fragments = {a: [] for a in anchors}
    for scene in planned:
        references = []
        for block in scene['blocks']:
            anchor = block['anchor_id']
            if anchor not in anchors:
                problems.append('Plan references an unknown source paragraph')
                continue
            number, text = anchors[anchor]
            references.append(f'p.{number} [{anchor}]')
            if block['text'] not in text:
                problems.append('Plan fragment is not exact source text')
            fragments[anchor].append(block['text'])
        expected = 'Source paragraphs: ' + '; '.join(references) + '.'
        if not any(isinstance(v, str) and v.startswith(expected)
                   for v in by_scene.get(scene['scene_id'], {}).get('must_show', [])):
            problems.append('Scene paragraph references differ: ' + scene['scene_id'])
    for anchor, (_, text) in anchors.items():
        if ' '.join(' '.join(fragments[anchor]).split()) != ' '.join(text.split()):
            problems.append('Missing, repeated or reordered source fragment at paragraph ' + str(anchors[anchor][0]))
    return problems


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('title_root', type=Path)
    args = parser.parse_args()
    problems = check(args.title_root)
    print(json.dumps({'scope': 'Input hashes and exact source/scene binding only; no AV acceptance',
                      'problems': problems, 'ok': not problems}))
    raise SystemExit(bool(problems))
