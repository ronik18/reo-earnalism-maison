"""Permanent offline publication-contract regressions; ALL evidence is SYNTHETIC.

No actual media review, licence, plan entitlement, scheduler, account eligibility or
publication acceptance is asserted. Fixture files are tiny arbitrary test bytes.
The real Reader/helper/baseline gate/verifier run; PROVE may be patched only in
focused integration tests. Transport is an explicit local Fake with no network.

Reusable API: install_contract(title, metadata, channel_id, film_path=None).
The title has root and optionally repo/film. Returned InstalledContract is a dict
with attribute aliases (publication, clearance, assets, disclosure, narration)
and save(). It preserves existing film/PROVE bytes. Call save() after deliberate
fixture edits to repin file wrappers; it does not grant changed licence/source/
payload approval. Use NOW for deterministic freshness and monitor deadlines.
"""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
import shutil
import tempfile
from unittest import mock
from eav import publication_contract as pc
from eav import releasegate as rg
from pathlib import Path
from collections.abc import MutableMapping
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

NOW = datetime(2026, 12, 18, 4, 30, tzinfo=timezone.utc)
AT = '2026-12-18T04:00:00Z'


class _Files(MutableMapping):
    """Test-only mutable view of actual files; no production adapter."""
    def __init__(self, root):
        self.root = root
        self.names = set()
    def __getitem__(self, key):
        return (self.root / key).read_bytes()
    def __setitem__(self, key, value):
        path = self.root / key
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(value)
        self.names.add(key)
    def __delitem__(self, key):
        (self.root / key).unlink(); self.names.remove(key)
    def __iter__(self):
        return iter(self.names)
    def __len__(self):
        return len(self.names)


FIXTURE_TITLE = 'fixture-title'


class DiskReader:
    """Fixture writer delegating every evaluation read to the REAL releasegate reader."""
    def __init__(self, root=None, repo=None):
        self.temporary = TemporaryDirectory(prefix='eav-publication-test-') if root is None else None
        # the title id is the folder's name, and the gate reads it as words: never a random name (it could spell "tbd")
        self.root = Path(root or Path(self.temporary.name) / FIXTURE_TITLE)
        self.root.mkdir(parents=True, exist_ok=True)
        self.repo = Path(repo or self.root)
        self.files = _Files(self.root)
        self.real = rg._Reader(self.root, self.repo)
        self.seen = self.real.seen
        self.title_id = self.root.name          # the id this synthetic title declares (rights/assets.json "title")
        self.producer = 'fixture-producer'      # and its producer (rights/assets.json "producer")
    def reset(self):
        self.real = rg._Reader(self.root, self.repo)
        self.seen = self.real.seen

    def __del__(self):
        temporary = getattr(self, "temporary", None)
        if temporary is not None:
            temporary.cleanup()

    def put(self, path, value):
        raw = value if isinstance(value, bytes) else json.dumps(value, sort_keys=True).encode()
        self.files[path] = raw
        return {'path':path,'sha256':hashlib.sha256(raw).hexdigest()}
    def note(self, path):
        return self.real.note(path)
    def for_gates(self, *gates):
        return self.real.for_gates(*gates)
    def json(self, path, schema):
        return self.real.json(path, schema)
    def path(self, path):
        return self.real.path(path)


def build(root=None, repo=None):
    reader = DiskReader(root, repo)
    evidence = reader.put('fixture-evidence.txt', b'EXPLICIT SYNTHETIC TEST EVIDENCE; NO REAL REVIEW OR LICENCE')
    def decision(**extra):
        value=dict(status='PASS', by='fixture-independent-reviewer', kind='person', at=AT,
                   evidence=[dict(evidence)], open=[])
        value.update(extra)
        return value
    from tests.test_releasegate import region_record, script_record
    script_ref = reader.put('fixture/script.txt', b'Explicit synthetic fixture script')
    # CR6-01/05: scope and legal-release PASS cite a registered regional record that says PASS and is bound to this title
    region_ref = reader.put('rights/regional-record.json', region_record('CAPTURED', 'PASS', title_id=reader.root.name,
                                                                         script_sha=script_ref['sha256']))
    script_record_ref = reader.put('rights/script-originality-record.json',
                                   script_record(script_ref['sha256'], verdict='PASS', nested='PASS', title_id=reader.root.name))
    def scope():
        return {'id':'fixture-scope','basis':'assessment_coverage','scope': 'WORLDWIDE', 'platforms': ['youtube'], 'territories': [],
                'review': decision(evidence=[dict(region_ref), dict(evidence)])}
    from tests.test_releasegate import review_record
    script_review = dict(evidence)               # plain evidence; the registered record is made at evaluation (autobind)
    package = {r: reader.put('fixture/' + r, ('SYNTHETIC role ' + r).encode()) for r in pc.ROLES}
    package['title'] = reader.put('fixture/title', b'Fixture title')
    package['description'] = reader.put('fixture/description', b'Fixture description')
    licence = dict(evidence, url='https://example.com/fixture-licence', issuer='EXPLICIT SYNTHETIC ISSUER', fetched_at=AT, full_text_verified=True, version='fixture-v1', effective_from='2026-01-01T00:00:00Z')
    for role in ('video', 'audio'):
        package[role]['duration_s'] = 2.0
    package['captions'].update(language='en', format='srt')
    package['thumbnail']['mime'] = 'image/png'
    film = package['video']['sha256']
    hashes = {r: package[r]['sha256'] for r in pc.ROLES}
    pkg = pc._hash(hashes)
    entitlement = decision(provider='fixture-provider', model='fixture-model', version='fixture-v1',
                           plan='fixture-plan', valid_from='2026-12-17T00:00:00Z', valid_until='2026-12-19T00:00:00Z')
    rows = []
    for role in pc.ROLES:
        row = {'id': role + '-asset', 'kind': 'voice' if role == 'audio' else 'visual' if role in ('video', 'thumbnail') else 'data',
               'sha256': hashes[role], 'origin':'ai_generated' if role == 'audio' else 'human_authored', 'used_in':[role+': synthetic fixture artifact'], 'dependencies': ['audio-asset'] if role == 'video' else [],
               'source_url':'https://example.com/synthetic-fixture-only', 'regions':'all-active','attribution':None,
               'ownership_claim':'licensed_use' if role == 'audio' else 'none_asserted',
               'licence': 'SYNTHETIC FIXTURE LICENCE', 'licence_evidence': licence,
               'licence_read_at': AT, 'commercial_use': 'yes', 'ai_generated': role == 'audio',
               'exclusive_claim': False, 'rights_scope': scope(),
               'rights_reviews': {k: decision() for k in ('commercial_authorization', 'public_domain_status', 'third_party_risk', 'exclusive_claims')}}
        row['rights_reviews']['public_domain_status'] = decision(reason='Fixture licence route; PD not claimed')
        row['rights_reviews']['public_domain_status']['status'] = 'N/A'
        row['rights_reviews']['exclusive_claims']['result'] = 'not_claimed'
        if role == 'audio':
            row['generation'] = dict(provider='fixture-provider', model='fixture-model', version='fixture-v1',
                                     actual_plan='fixture-plan', at='2026-12-18T03:00:00Z', entitlement=entitlement)
            row['generation_record'] = reader.put('rights/fixture-generation.json', {'model':'fixture-model','revision':'fixture-v1','provider':'fixture-provider','output_sha256':hashes[role]})
        scope_sha = pc._hash({k:v for k,v in row['rights_scope'].items() if k != 'review'})
        for review in row['rights_reviews'].values():
            review.update(asset_sha256=row['sha256'], licence_sha256=licence['sha256'], rights_scope_sha256=scope_sha)
        row['rights_reviews']['commercial_authorization'].update(**{'licence_'+k:licence[k] for k in ('url','issuer','fetched_at','version')})
        if 'generation' in row:
            row['rights_reviews']['commercial_authorization']['generation_at'] = row['generation']['at']
        rows.append(row)
    # The video is an assembled output containing model-made voice, not a wholly
    # human-origin asset. Keep its existing deterministic creation route truthful.
    video_row = next(row for row in rows if row['id']=='video-asset')
    video_tool = reader.put('fixture/synthetic-video-assembly.py', b'# SYNTHETIC assembly tool, never executed')
    video_row['origin'] = 'script_synthesised'
    video_row['creation'] = dict(tool=video_tool['path'],tool_version=video_tool['sha256'],at=AT,
        upstream_dependencies=video_row['dependencies'][:],receipt=evidence,
        verification=decision(asset_sha256=video_row['sha256'],tool_version=video_tool['sha256'],
                              upstream_sha256={'audio-asset':hashes['audio']}))
    assets = {'schema': 'eav.asset-rights/1', 'assets': rows,
              'none_used': {'music': 'Synthetic fixture has no music', 'sound': 'Synthetic fixture has no sound'}}
    script = {'schema': 'eav.script-clearance/1', 'script': script_ref, 'copyright_basis': 'original',
              'rights_scope': scope(), **{name: decision() for name in ('factual_verification', 'originality', 'ownership', 'editorial_approval', 'legal_release')}}
    script['originality']['evidence'] = [dict(script_record_ref), dict(evidence)]
    script['legal_release']['evidence'] = [dict(region_ref), dict(evidence)]
    provenance = {'schema':'eav.original-script-provenance/1', 'script_sha256':script_ref['sha256'], 'creation_basis':'authorship',
        'creation_review':decision(evidence=[dict(evidence), dict(script_review)]), 'creation_receipt':evidence,
        'benchmark_comparison':decision(evidence=[dict(evidence), dict(script_review)], script_sha256=script_ref['sha256'], attributes_only=True, copied_content=False, references=[evidence])}
    original_ref = reader.put('rights/original-provenance.json', provenance)
    script['original_provenance'] = original_ref
    for key in ('factual_verification','originality','ownership','editorial_approval','legal_release'):
        script[key].update(script_sha256=script_ref['sha256'], source_record_sha256=original_ref['sha256'])
    checks = {k: decision() for k in ('ai_disclosure', 'audience', 'made_for_kids', 'age_restriction', 'advertiser_suitability', 'originality', 'monetization', 'copyright_claims')}
    checks['ai_disclosure'].update(uses_ai=True, required=True, selected=True, reason='Synthetic realistic voice in this syntax fixture')
    checks['audience'].update(classification='adult', reason='SYNTHETIC adult-oriented fixture rationale; not a real audience assessment')
    checks['made_for_kids']['selected'] = False
    checks['age_restriction']['selected'] = False
    checks['monetization'].update(status='N/A', reason='This fixture requests unmonetized publication; no YPP admission asserted')
    payload = {'title':'Fixture title','description':'Fixture description','categoryId':'27','defaultLanguage':'en','tags':['fixture'], 'containsSyntheticMedia':True,'selfDeclaredMadeForKids':False,'privacyStatus':'public'}
    payload_sha = pc._hash(payload)
    for check in checks.values():
        check['payload_sha256'] = payload_sha
    metadata = {'schema': 'eav.publication-metadata/1', 'film_sha256': film,
                'artifact_metadata': {'captions': {'language':'en','format':'srt'}, 'thumbnail': {'mime':'image/png'}},
                'role_sha256': {r: hashes[r] for r in pc.METADATA_ROLES}, 'destinations': [
        {'platform': 'youtube', 'account_id': 'fixture-account', 'visibility': 'public', 'payload':payload,
         'distribution': {'scope': 'WORLDWIDE', 'territories': []}, 'monetization_requested': False,
         'policies': ['fixture-policy'], 'checks': checks}]}
    inventory = {'schema': 'eav.publication-inventory/1', 'film_sha256': film, 'package_sha256': pkg,
                 'assets': [{'id': r['id'], 'file': package[role], 'dependencies': r['dependencies']} for r, role in zip(rows, pc.ROLES)],
                 'role_assets': {r: [r + '-asset'] for r in pc.ROLES}}
    inventory['completeness_review'] = decision(kind='person', film_sha256=film, package_sha256=pkg,
        assets_sha256=pc._hash({'assets': inventory['assets'], 'role_assets': inventory['role_assets']}))
    policy = {'id': 'fixture-policy', 'url': 'https://support.google.com/youtube/answer/14328491?hl=en',
              'snapshot': evidence, 'full_text_verified': True, 'fetched_at': AT, 'revalidated_at': AT,
              'valid_until': '2026-12-19T04:00:00Z', 'revalidate_within_days': 1,
              'topics': ['copyright', 'synthetic', 'audience', 'ads', 'originality', 'distribution', 'monetization'],
              'platforms': ['youtube'], 'review': decision()}
    pub = {'schema': pc.SCHEMA, 'film_sha256': film, 'producer': 'fixture-producer', 'package': package,
           'metadata': {}, 'inventory': {}, 'assets_record': {}, 'script_clearance': {},
           'categories': ['science', 'hypothetical'], 'editorial': {'science': decision(), 'hypothetical': decision()},
           'context': {k: decision(kind='person', film_sha256=film, package_sha256=pkg,
               communities_and_practices=['SYNTHETIC fixture people/settings'],
               reviewer_competence='SYNTHETIC relevant domain competence, not a real qualification',
               findings=['SYNTHETIC complete candidate reviewed; no material issue in this fixture'],
               disposition='no_material_issue', **({'depicts_children':False} if k=='child_safety' else {})) for k in pc.CONTEXT}, 'policies': [policy], 'issues': [], 'automatic_disputes': False,
           'independent_review': decision(kind='person', film_sha256=film, package_sha256=pkg,
               metadata_sha256=None, reviewed_role_sha256=hashes,
               coverage={'video': {'method': 'full_playback', 'duration_s': 2.0, 'observed_s': 2.0},
                         'audio': {'method': 'full_listen', 'duration_s': 2.0, 'observed_s': 2.0}})}
    for category, representation in (('science','facts_with_uncertainty'),('hypothetical','counterfactual_with_assumptions')):
        pub['editorial'][category].update(representation=representation, source_citations=[evidence], audience_signposting=package['description'])
    pub['acceptance_contract'] = reader.put('prove/fixture-contract.json', {'schema':'eav.prove-contract/1','requirements':[],'human_only_review':False})
    pcm = hashlib.sha256(b'SYNTHETIC PCM fingerprint').hexdigest()
    audio_provenance = {'schema':'eav.master-audio-extraction/1', 'video':package['video'], 'audio':package['audio'],
        'method':'decoded_master_audio','tool_version':'fixture-extractor-v1','master_pcm_sha256':pcm,'extracted_pcm_sha256':pcm,
        'master_audio_samples':96000,'audio_samples':96000,'sample_rate_hz':48000,'video_duration_s':2.0,
        'verification':decision(film_sha256=film,audio_sha256=hashes['audio'],master_pcm_sha256=pcm)}
    pub['audio_provenance'] = reader.put('rights/audio-extraction.json', audio_provenance)
    events = reader.put('rights/publication-events.jsonl', b'')
    monitor = {'schema':'eav.publication-monitor/1','film_sha256':film,'payload_sha256_by_target':{'youtube:fixture-account':payload_sha},'events_sha256':events['sha256'],
        'checked_at':'2026-12-18T04:25:00Z','valid_until':'2026-12-18T04:40:00Z','review':decision(),
        'sources':[{'platform':'youtube','account_id':'fixture-account','method':'synthetic_fixture_only','limitations':'EXPLICIT SYNTHETIC INPUT; NOT AN ACTUAL API POLL','evidence':evidence,'performed_at':'2026-12-18T04:24:00Z'}],
        'recurrence':{'mechanism':'synthetic_fixture_mechanism','armed':True,'cadence_seconds':600,'next_due':'2026-12-18T04:35:00Z','evidence':evidence,'review':decision()}}
    pub['monitoring'] = {'events':events, 'receipt':reader.put('rights/monitor-receipt.json',monitor)}
    disclosure = {'schema':'eav.disclosure/1','synthetic_voice':True,'synthetic_music_or_sound':False,
                  'synthetic_or_altered_picture':'Explicit synthetic fixture','platform_label':{'required':True,'page':'fixture-evidence.txt'},
                  'description_credits':[],'on_screen_credits':[]}
    narration={'schema':rg.NARRATION_SCHEMA,'script':dict(script_ref),
        'recognisers':['fixture-asr-one','fixture-asr-two'],'differences_heard_by_both':0,
        'generator':{'kind':'model','provider':'fixture-provider','model':'fixture-model'},
        'takes':[dict(id='fixture-take',path=package['audio']['path'],sha256=package['audio']['sha256'])],
        'hearing':decision(kind='listener')}
    state = dict(reader=reader, pub=pub, metadata=metadata, inventory=inventory, assets=assets, script=script, film=film, decision=decision, monitor=monitor, audio_provenance=audio_provenance, disclosure=disclosure,narration=narration, evidence=evidence, script_review=script_review, legacy_script=script_record_ref, legacy_region=region_ref)
    add_source_asset(state, script_ref, 'script-source', 'script')
    refresh(state)
    return state


def master_ref(s):
    """Plain fixture evidence for a block a test writes into a FILE; the registered record for the block is made by autobind."""
    return dict(s['evidence'])


def bind_reviews(s):
    """Rules 8: write the registered review records every file-level PASS of the synthetic contract rests on, from the FINAL
    state (hashes known), and cite them. The contract's own decisions (a label is their item) get theirs at evaluation time
    from `autobind`. Idempotent; call again after a test changes an asset's or the master's bytes."""
    from tests.test_releasegate import review_record
    reader, film, ev = s['reader'], s['film'], s['evidence']
    def rv(item, kind, sha, **over):
        over = {'evidence': [dict(ev)], 'reviewer': 'fixture-independent-reviewer', 'producer': 'fixture-producer', **over}
        doc = review_record(item, kind, sha, title_id=reader.root.name, **over)
        return reader.put('compliance/rv-%s-%s.json' % (item, sha[:10]), doc)
    script_sha = s['script']['script']['sha256']
    for name in ('factual_verification', 'ownership', 'editorial_approval'):
        s['script'][name]['evidence'] = [rv(name, 'script', script_sha), dict(ev)]
    for row in s['assets']['assets']:
        sha = row['sha256']
        if not isinstance(sha, str):                                  # a test that nulls a row's hash keeps it unreviewable
            continue
        row['rights_review_evidence'] = [rv('asset_rights', 'asset', sha)]
        for name in ('commercial_authorization', 'third_party_risk', 'exclusive_claims'):
            if isinstance(row.get('rights_reviews'), dict) and isinstance(row['rights_reviews'].get(name), dict):
                row['rights_reviews'][name]['evidence'] = [rv(name, 'asset', sha), dict(ev)]
    if 'legacy_script' in s:                                          # CR8-02: a legacy record counts nested in a review record
        s['script']['originality']['evidence'] = [rv('originality', 'script', script_sha, evidence=[dict(s['legacy_script']), dict(ev)]), dict(ev)]
        s['script']['legal_release']['evidence'] = [rv('legal_release', 'script', script_sha, evidence=[dict(s['legacy_region']), dict(ev)]), dict(ev)]
    # CR8-05, CR9-05: a .media.json entry attests a hash only when the file it names, beside the manifest, hashes to it
    held = {r['sha256'] for r in s['assets']['assets'] if isinstance(r.get('sha256'), str)} | {film}
    by_dir = {}
    for found in sorted(Path(reader.root).rglob('*')):
        if found.is_file() and found.name != '.media.json' and not found.is_symlink():
            digest = hashlib.sha256(found.read_bytes()).hexdigest()
            if digest in held:
                folder = found.parent.relative_to(reader.root).as_posix()
                by_dir.setdefault('' if folder == '.' else folder, {}).setdefault(found.name, {'sha256': digest, 'bytes': found.stat().st_size})
    for folder, files in by_dir.items():
        reader.put((folder + '/' if folder else '') + '.media.json', {'files': files})
    s['assets']['title'] = reader.root.name
    s['assets']['producer'] = 'fixture-producer'
    s['assets']['none_used_review'] = [rv('none_used', 'master', film)]
    s['disclosure']['review_evidence'] = [rv('disclosure', 'master', film)]
    if 'narration' in s and isinstance(s['narration'].get('hearing'), dict):
        sha = rg._narration_sha(s['narration']['script']['sha256'], s['narration']['takes'])
        s['narration']['hearing']['evidence'] = [rv('narration_hearing', 'narration', sha), dict(ev)]


_ORIGINAL_BIND = bind_reviews
_ORIGINAL_DECISION = pc._Check.decision


def _autobound(reader, subject, evidence=None):
    """A registered release-review record for exactly this decision's item and subject, by the decision's own reviewer."""
    from tests.test_releasegate import review_record
    item = pc._item_of(subject)
    kind = pc.ITEM_KIND.get(item) or (subject.get('item_kind') if subject.get('labelled') else None)
    sha = pc._subject_sha(subject, kind) if kind else None
    if not isinstance(sha, str) or not isinstance(subject.get('by'), str) or not isinstance(item, str):
        return None
    over = {}
    if item.startswith('content_id_'):
        over['master_sha256'] = subject.get('master_sha256')
        if not item.startswith('content_id_not_applicable_'):
            over['upload_identity'] = subject.get('upload_identity')
    doc = review_record(item, kind, sha, title_id=reader.title_id, reviewer=subject['by'], producer='fixture-producer',
                        evidence=[], **over)
    note = hashlib.sha256(b'synthetic autobound note').hexdigest()
    def keep(path, raw):                     # never rewrite a file the reader has seen: its signature must stay stable
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
    keep(reader.root / 'compliance' / 'autobound-note.txt', b'synthetic autobound note')
    doc['evidence'] = [{'path': 'compliance/autobound-note.txt', 'sha256': note}] + [dict(r) for r in (evidence or [])]
    raw = json.dumps(doc, sort_keys=True).encode()
    rel = 'compliance/rv-auto-%s.json' % hashlib.sha256(raw).hexdigest()[:16]
    keep(reader.root / rel, raw)
    return {'path': rel, 'sha256': hashlib.sha256(raw).hexdigest()}


def _decision_with_autobind(self, gid, obj, label, na=False, current_expiry=True, subject=None, panel=False):
    """Fixture only: while bind_reviews is the real binder, a decision's PASS cites its own registered record (CR8-01)."""
    if bind_reviews is not _ORIGINAL_BIND or not isinstance(obj, dict) or obj.get('status') != 'PASS' \
            or not isinstance(obj.get('evidence'), list):
        return _ORIGINAL_DECISION(self, gid, obj, label, na, current_expiry, subject, panel)
    real = pc.evidence_refusals
    def bound(reader, refs, sub):
        if subject is None:
            sub = dict(sub)
        ref = _autobound(reader, sub)
        refs = list(refs) + ([ref] if ref else [])
        return real(reader, refs, sub)
    with mock.patch.object(pc, 'evidence_refusals', bound):
        return _ORIGINAL_DECISION(self, gid, obj, label, na, current_expiry, subject, panel)


pc._Check.decision = _decision_with_autobind


def refresh(s):
    """Rebind fixture refs after intentional test edits, exercising validators past stale-hash rejection."""
    bind_reviews(s)
    p, r = s['pub'], s['reader']
    p['metadata'] = r.put('rights/metadata.json', s['metadata'])
    s['inventory']['completeness_review']['assets_sha256'] = pc._hash({'assets':s['inventory']['assets'],'role_assets':s['inventory']['role_assets']})
    p['inventory'] = r.put('rights/inventory.json', s['inventory'])
    p['assets_record'] = r.put('rights/assets.json', s['assets'])
    p['script_clearance'] = r.put('rights/script-clearance.json', s['script'])
    if isinstance(p.get('independent_review'), dict):
        p['independent_review']['metadata_record_sha256'] = p['metadata']['sha256']
        p['independent_review']['reviewed_payload_sha256'] = {d['platform']+':'+d['account_id']:pc._hash(d['payload']) for d in s['metadata']['destinations']}
    p['monitoring']['receipt'] = r.put('rights/monitor-receipt.json', s['monitor'])
    p['audio_provenance'] = r.put('rights/audio-extraction.json', s['audio_provenance'])
    r.put('rights/disclosure.json', s['disclosure'])
    r.put('rights/publication-contract.json', p)
    if 'narration' in s:r.put('voice/narration-verification.json',s['narration'])


def result(s):
    refresh(s)
    s["reader"].reset()
    return pc.evaluate(s['reader'], s['film'], ['IN', 'US', 'GB', 'SG', 'PH', 'TH'], now=NOW)


def add_source_asset(s, ref, ident, kind):
    row = deepcopy(s['assets']['assets'][-1])
    row.update(id=ident, kind=kind, sha256=ref['sha256'], dependencies=[], ai_generated=False, origin='human_authored', used_in=['video: exact source input'])
    for review in row['rights_reviews'].values():
        review['asset_sha256'] = ref['sha256']
    s['assets']['assets'].append(row)
    s['inventory']['assets'].append({'id':ident,'file':dict(ref),'dependencies':row['dependencies']})
    bind_reviews(s)
    s['assets']['assets'][0]['dependencies'].append(ident)
    video=s['assets']['assets'][0]
    if isinstance(video.get('creation'),dict):
        video['creation']['upstream_dependencies']=video['dependencies'][:]
        video['creation']['verification']['upstream_sha256']={key:next(a['sha256'] for a in s['assets']['assets'] if a['id']==key) for key in video['dependencies']}


def adaptation(s, basis):
    r = s['reader']
    evidence = {'path':'fixture-evidence.txt','sha256':hashlib.sha256(r.files['fixture-evidence.txt']).hexdigest()}
    dec = lambda **k: s['decision'](**{'evidence': [dict(evidence), dict(s['script_review'])], **k})     # script-level decisions
    book = r.put('fixture/book-source', b'EXPLICIT SYNTHETIC SOURCE EDITION')
    add_source_asset(s, book, 'book-source', 'book')
    term = {'basis':'SYNTHETIC TERM BASIS','facts':evidence,'review':dec()}
    translation = dec(applies=False, reason='Pinned original edition; no translation used')
    translation['status'] = 'N/A'
    if basis == 'licensed_translation':
        translated = r.put('fixture/translation-source', b'EXPLICIT SYNTHETIC TRANSLATION EDITION')
        add_source_asset(s, translated, 'translation-source', 'translation')
        translation = dec(applies=True,translator='Fixture Translator',edition_id='fixture-translation-v1',language='en',source=translated,term=deepcopy(term))
    source = {'schema':'eav.adaptation-source/1','source':book,
        'edition':{'id':'fixture-edition-v1','title':'Fixture Book','author':'Fixture Author','language':'en','publisher':'Fixture Publisher','publication_date':'1900-01-01'},
        'first_publication':dec(date='1900-01-01',territory='GB'),'author_term':term,'translation':translation,
        'new_matter':{'illustrations':dec(reason='No protected illustrations in this fixture'),'other_new_matter':dec(reason='No added new matter in this fixture')},
        'territorial_scope_id':s['script']['rights_scope']['id'], 'av_rights_basis':'public_domain' if basis == 'public_domain_adaptation' else 'licensed_grant'}
    for review in source['new_matter'].values(): review['status']='N/A'
    source_ref = r.put('rights/source-edition.json',source)
    s['script'].update(copyright_basis=basis,source_record=source_ref)
    for key in ('factual_verification','originality','ownership','editorial_approval','legal_release'):
        s['script'][key].update(source_record_sha256=source_ref['sha256'])
    if basis == 'public_domain_adaptation':
        s['script']['public_domain_review']=dec(source_record_sha256=source_ref['sha256'])
    else:
        actions=['audiovisual_adaptation'] + (['translation'] if basis=='licensed_translation' else [])
        s['script']['adaptation_grant']=dec(source_record_sha256=source_ref['sha256'],actions=actions)
    return source


def exercise():
    s = build()
    positive = result(s)
    assert all(g['status'] == 'PASS' for g in positive['gates'].values())
    assert set(positive['publication']['artifacts']) == set(pc.ROLES)
    assert positive['publication']['artifacts']['captions']['language'] == 'en'
    assert positive['publication']['artifacts']['captions']['format'] == 'srt'
    assert positive['publication']['artifacts']['thumbnail']['mime'] == 'image/png'
    assert positive['publication']['platform'] == 'youtube' and positive['publication']['channel_id'] == 'fixture-account'
    checks = 1
    def negative(change, gate, status='HOLD'):
        nonlocal checks
        s = build(); change(s); got = result(s)
        assert got['gates'][gate]['status'] == status, got['gates'][gate]
        checks += 1
    negative(lambda s: s['pub']['independent_review']['coverage']['audio'].update(observed_s=.1), 'prove.verdict')
    negative(lambda s: s['pub']['independent_review']['coverage']['video'].update(method='sampled_frames'), 'prove.verdict')
    negative(lambda s: s['pub']['independent_review'].update(by='fixture-producer'), 'prove.verdict')
    negative(lambda s: s['pub']['independent_review']['reviewed_role_sha256'].pop('title'), 'prove.verdict')
    negative(lambda s: s['pub']['policies'][0].update(valid_until='2026-12-18T04:01:00Z'), 'disclosure.attribution')
    negative(lambda s: s['pub']['policies'][0].update(full_text_verified=False), 'disclosure.attribution')
    negative(lambda s: s['pub']['policies'][0].update(topics=['synthetic']), 'disclosure.attribution')
    negative(lambda s: s['pub']['package']['captions'].update(language='bn'), 'disclosure.attribution')
    negative(lambda s: s['script']['rights_scope'].update(platforms=['instagram'], basis='licence_limit'), 'regions.eligibility', 'FAIL')
    negative(lambda s: s['metadata']['destinations'][0].update(monetization_requested=True), 'prove.verdict')
    negative(lambda s: s['script']['rights_scope'].update(scope='UNKNOWN'), 'regions.eligibility')
    negative(lambda s: s['script']['rights_scope'].update(scope='LIMITED', basis='licence_limit', territories=['IN']), 'regions.eligibility', 'FAIL')
    negative(lambda s: s['metadata']['destinations'][0]['distribution'].update(scope='RESTRICTED', territories=['IN']), 'regions.eligibility')
    negative(lambda s: s['assets']['assets'][1]['generation']['entitlement'].update(plan='different-plan'), 'voice.licence')
    negative(lambda s: s['assets']['assets'][1]['generation'].update(version='latest'), 'voice.licence')
    negative(lambda s: s['reader'].files.update({'fixture/captions': b'changed actual bytes'}), 'prove.verdict')
    negative(lambda s: s['inventory']['assets'][0]['dependencies'].append('missing-dependency'), 'assets.rights')
    negative(lambda s: s['script']['factual_verification'].update(status=True), 'script.facts')
    negative(lambda s: s['assets']['assets'][1]['generation']['entitlement'].update(valid_until='2026-12-17T12:00:00Z'), 'voice.licence')
    negative(lambda s: s['assets']['assets'][0]['rights_reviews']['exclusive_claims'].update(result='unsupported'), 'assets.rights', 'FAIL')
    negative(lambda s: s['assets']['assets'][0].update(commercial_use='no'), 'assets.rights', 'FAIL')
    negative(lambda s: s['pub']['issues'].append({'kind':'claim','state':'open','review':s['decision']()}), 'assets.rights')
    negative(lambda s: s['pub'].update(automatic_disputes=True), 'assets.rights', 'FAIL')
    negative(lambda s: s['metadata']['destinations'][0]['checks']['ai_disclosure'].update(uses_ai=False), 'disclosure.attribution', 'FAIL')
    negative(lambda s: s['pub']['context']['privacy'].update(status='N/A', reason=''), 'prove.verdict')
    negative(lambda s: s['script'].update(copyright_basis='licensed_translation', adaptation_grant=s['decision']()), 'script.ownership')
    s = build(); adaptation(s, 'public_domain_adaptation')
    assert all(g['status'] == 'PASS' for g in result(s)['gates'].values()); checks += 1
    # A missing or malformed top-level record cannot raise or create a PASS.
    for shape in (None, [], True, {}, {'schema':pc.SCHEMA,'categories':[{}]}, {'schema':pc.SCHEMA,'package':[]}, {'schema':pc.SCHEMA,'metadata':{'path':[]}}):
        s = build(); s['reader'].put('rights/publication-contract.json', shape)
        got = pc.evaluate(s['reader'], s['film'], ['IN'], now=NOW)
        assert any(g['status'] != 'PASS' for g in got['gates'].values()); checks += 1
    # Preserve an already confirmed FAIL even if later malformed data throws.
    s = build(); s['pub']['automatic_disputes']=True; s['pub']['categories']=[{}]
    got=result(s); assert got['gates']['assets.rights']['status']=='FAIL'; checks += 1
    assert checks == 36



def revision_probes():
    count = 0
    def run(label, mutate=None, gate=None, expected='HOLD'):
        nonlocal count
        s=build()
        if mutate: mutate(s)
        got=result(s)
        if gate:
            assert got['gates'][gate]['status']==expected, (label,got['gates'][gate])
        else:
            assert all(g['status']=='PASS' for g in got['gates'].values()), (label,{k:v for k,v in got['gates'].items() if v['status']!='PASS'})
        count+=1
        return s,got
    s,got=run('exact-payload-not-wrapper')
    target=got['publication']['targets'][0]
    assert target['metadata_sha256']==pc._hash(s['metadata']['destinations'][0]['payload'])
    assert target['metadata_sha256']!=got['publication']['metadata_record_sha256']
    assert got['evidence_sha256']==dict(sorted(s['reader'].seen.items()))
    assert got['valid_until']=='2026-12-18T04:35:00Z'
    run('actual-title-tamper',lambda s:s['metadata']['destinations'][0]['payload'].update(title='unreviewed'), 'disclosure.attribution')
    run('actual-ai-flag',lambda s:s['metadata']['destinations'][0]['payload'].update(containsSyntheticMedia=False),'disclosure.attribution','FAIL')
    run('actual-kids-flag',lambda s:s['metadata']['destinations'][0]['payload'].update(selfDeclaredMadeForKids=True),'disclosure.attribution','FAIL')
    run('actual-privacy-flag',lambda s:s['metadata']['destinations'][0]['payload'].update(privacyStatus='private'),'disclosure.attribution','FAIL')
    run('payload-review-hash',lambda s:s['metadata']['destinations'][0]['payload'].update(tags=['changed']), 'disclosure.attribution')
    def restricted(s):
        d=s['metadata']['destinations'][0]; sha=pc._hash(d['payload']);dec=s['decision']
        d['distribution']={'scope':'RESTRICTED','territories':['IN'],
            'capability':dec(kind='youtube_content_manager',account_id='fixture-account',available=True),
            'applied':dec(account_id='fixture-account',film_sha256=s['film'],metadata_sha256=sha,territories=['IN'])}
        s['script']['rights_scope'].update(scope='LIMITED',territories=['IN'])
    run('noncircular-restricted-positive',restricted)
    run('six-country-assessment-not-global-prohibition',lambda s:s['script']['rights_scope'].update(scope='LIMITED',basis='assessment_coverage',territories=['IN','US','GB','SG','PH','TH']), 'regions.eligibility')
    run('plan-expired-now-valid-at-generation',lambda s:s['assets']['assets'][1]['generation']['entitlement'].update(valid_until='2026-12-18T04:00:00Z'))
    run('explicit-licence-prohibition',lambda s:s['script']['rights_scope'].update(scope='LIMITED',basis='licence_limit',territories=['IN']), 'regions.eligibility','FAIL')
    def model_review(s,human_only=False):
        dec=s['decision']; r=s['reader']; review=s['pub']['independent_review']
        cap={'schema':'eav.reviewer-capability/1','reviewer_id':'fixture-validated-model','provider':'fixture-provider','model':'fixture-model','version':'fixture-v1',
             'modalities':['video','audio','image','text'],'full_video_input':True,'full_audio_input':True,'validation':dec(evidence=[dict(s['evidence']), master_ref(s)])}
        review.update(kind='multimodal_model',by='fixture-validated-model',provider='fixture-provider',model='fixture-model',version='fixture-v1',capability=r.put('fixture/reviewer-capability.json',cap))
        review['coverage']['video']['method']='full_video_analysis';review['coverage']['audio']['method']='full_audio_analysis'
        controls = r.put('fixture/known-answer-controls.json', {'model':'fixture-model','explicit_synthetic_controls':True})
        capabilities = {mode:{'status':'validated','relied_on_for':['fixture-known-answer'],'record':controls['path'],'record_sha256':controls['sha256']} for mode in ['video','audio','image','text']}
        r.put('skills/earnalism-audiovisual/references/provider-spend-policy.json', {'schema':'eav.provider-spend-policy/1','providers':{'fixture-provider':{'review':{'capability_gate':{'enforced':True},'models':{'fixture-model':{'ledger_model_version':'fixture-v1','capability':capabilities}}}}}})
        if human_only:s['pub']['acceptance_contract']=r.put('prove/fixture-contract.json',{'schema':'eav.prove-contract/1','requirements':[],'human_only_review':True})
    run('validated-full-multimodal-review',model_review)
    run('human-only-existing-contract',lambda s:model_review(s,True),'prove.verdict')
    def no_cap(s):model_review(s);s['pub']['independent_review'].pop('capability')
    run('unvalidated-model-review',no_cap,'prove.verdict')
    run('unrelated-audio',lambda s:s['audio_provenance'].update(audio=s['reader'].put('fixture/unrelated-audio',b'unrelated')), 'narration.verification')
    run('declared-short-audio',lambda s:s['pub']['package']['audio'].update(duration_s=.001), 'narration.verification')
    def no_monitor(s):s['pub'].pop('monitoring')
    s=build();no_monitor(s);s['reader'].put('rights/publication-contract.json',s['pub']);got=pc.evaluate(s['reader'],s['film'],['IN'],now=NOW)
    assert got['gates']['prove.verdict']['status']=='HOLD';count+=1
    def events(s,resolve=False,illegal=False,broken=False,stale=False):
        dec=s['decision'];rows=[];prev='0'*64
        states=['open','resolved'] if resolve else ['open']
        for n,state in enumerate(states):
            review=dec(evidence=[dict(s['evidence']), master_ref(s)])
            row={'id':'event-'+str(n),'issue_id':'fixture-claim','at':AT,'kind':'claim','state':state,'review':review,'previous_sha256':prev}
            if state=='resolved':
                review.update(lawful_disposition=not illegal,reason='SYNTHETIC lawful rights disposition')
                row['resolution']='rights_verified'
            row['event_sha256']=pc._hash(row);prev=row['event_sha256'];rows.append(row)
        if broken:rows[0]['previous_sha256']='f'*64
        raw=b''.join((json.dumps(row,sort_keys=True)+'\n').encode() for row in rows)
        ref=s['reader'].put('rights/publication-events.jsonl',raw)
        if not stale:
            s['pub']['monitoring']['events']=ref;s['monitor']['events_sha256']=ref['sha256']
    run('event-append-invalidates-receipt',lambda s:events(s,stale=True),'prove.verdict')
    run('verified-open-event-holds',events,'assets.rights')
    run('lawful-resolution-supersedes-open',lambda s:events(s,resolve=True))
    run('invalid-resolution-cannot-clear',lambda s:events(s,resolve=True,illegal=True),'prove.verdict')
    run('broken-chain',lambda s:events(s,broken=True),'prove.verdict')
    def licence_swap(s):
        old=s['assets']['assets'][0]['licence_evidence'];new=dict(old,**s['reader'].put('fixture/replaced-licence',b'x'))
        s['assets']['assets'][0]['licence_evidence']=new
    run('licence-swap-reuses-old-review',licence_swap,'assets.rights')
    def only_audio(s):
        item=next(a for a in s['inventory']['assets'] if a['id']=='audio-asset')
        s['inventory']['assets']=[item];s['inventory']['role_assets']={role:['audio-asset'] for role in pc.ROLES}
    run('all-roles-point-only-to-audio',only_audio,'assets.rights')
    run('adaptation-source-missing',lambda s:s['script'].update(copyright_basis='public_domain_adaptation',public_domain_review=s['decision']()),'script.ownership')
    def no_av(s):adaptation(s,'licensed_translation');s['script']['adaptation_grant']['actions']=['translation']
    run('translation-grant-not-AV-grant',no_av,'script.ownership')
    def omit_source(s):
        s['inventory']['assets']=[a for a in s['inventory']['assets'] if a['id']!='script-source']
        s['assets']['assets'][0]['dependencies']=[];s['inventory']['assets'][0]['dependencies']=[]
    run('source-missing-from-graph',omit_source,'assets.rights')
    run('non-AI-derived-no-receipt',lambda s:s['assets']['assets'][0].update(origin='derived'),'assets.rights')
    run('unknown-asset-kind',lambda s:s['assets']['assets'][0].update(kind='other'),'assets.rights')
    run('issuer-not-recorded',lambda s:s['assets']['assets'][0]['licence_evidence'].update(issuer=''),'assets.rights')
    def tiny(s):
        ref=s['reader'].put('fixture/tiny-cc0',b'CC0')
        for row in s['assets']['assets']:
            row['licence_evidence']=dict(row['licence_evidence'],**ref)
            for review in row['rights_reviews'].values():review['licence_sha256']=ref['sha256']
    run('no-invented-licence-length-rule',tiny)
    assert count == 30
    return count




class InstalledContract(dict):
    """Mutable synthetic fixture state, not production authorization."""
    def __getattr__(self, name):
        if name in self:
            return self[name]
        raise AttributeError(name)
    def save(self):
        refresh(self)
        if 'disclosure' in self:
            self['reader'].put('rights/disclosure.json', self['disclosure'])
        if 'narration' in self:
            self['reader'].put('voice/narration-verification.json', self['narration'])
        return self


def install_contract(title, metadata, channel_id, *, film_path=None):
    """Install a COMPLETE synthetic contract around existing title/PROVE bytes.

    title.root and title.film (or film_path) are required; title.repo is optional.
    Use NOW in decide/build/verify/plan/transport to test the fixed monitor window.
    No existing PROVE/frozen contract bytes are changed. This is test data ONLY.
    """
    root = Path(title.root)
    repo = Path(getattr(title, 'repo', root))
    film = Path(film_path or title.film)
    rel = film.resolve().relative_to(root.resolve()).as_posix()
    actual_sha = hashlib.sha256(film.read_bytes()).hexdigest()
    state = InstalledContract(build(root=root, repo=repo))
    old_sha = state['film']
    def replace_hashes(value):
        if isinstance(value, dict):
            for key, item in value.items():
                if item == old_sha:
                    value[key] = actual_sha
                else:
                    replace_hashes(item)
        elif isinstance(value, list):
            for i, item in enumerate(value):
                if item == old_sha:
                    value[i] = actual_sha
                else:
                    replace_hashes(item)
    for key in ('pub','metadata','inventory','assets','audio_provenance','monitor'):
        replace_hashes(state[key])
    state['film'] = actual_sha
    video = state['pub']['package']['video']
    video['path'] = rel
    video['sha256'] = actual_sha
    role_hashes = {role:value['sha256'] for role,value in state['pub']['package'].items()}
    pkg = pc._hash(role_hashes)
    state['inventory']['package_sha256'] = pkg
    state['inventory']['completeness_review']['package_sha256'] = pkg
    state['pub']['independent_review'].update(package_sha256=pkg, reviewed_role_sha256=role_hashes)
    # The existing acceptance fixture registers a six-second synthetic master.
    duration = 6.0
    for role in ('video','audio'):
        state['pub']['package'][role]['duration_s'] = duration
        state['pub']['independent_review']['coverage'][role].update(duration_s=duration,observed_s=duration)
    state['audio_provenance'].update(video_duration_s=duration, master_audio_samples=288000,audio_samples=288000)
    state['audio_provenance']['verification']['film_sha256'] = actual_sha
    # Preserve and inspect the real frozen contract used by PROVE, when present.
    candidates = sorted((root/'prove').glob('contract-v*.json'))
    if candidates:
        state['pub']['acceptance_contract'] = {'path':candidates[-1].relative_to(root).as_posix(), 'sha256':hashlib.sha256(candidates[-1].read_bytes()).hexdigest()}
    payload = deepcopy(metadata)
    destination = state['metadata']['destinations'][0]
    destination.update(account_id=channel_id, visibility=payload['privacyStatus'], payload=payload)
    payload_sha = pc._hash(payload)
    destination['checks']['ai_disclosure'].update(selected=payload['containsSyntheticMedia'])
    destination['checks']['made_for_kids'].update(selected=payload['selfDeclaredMadeForKids'])
    destination['checks']['audience']['classification'] = 'child_directed' if payload['selfDeclaredMadeForKids'] else 'adult'
    for check in destination['checks'].values():
        check['payload_sha256'] = payload_sha
    reader = state['reader']
    for role in ('title','description'):
        updated = reader.put('fixture/'+role, payload[role].encode('utf-8'))
        state['pub']['package'][role].update(updated)
        state['metadata']['role_sha256'][role] = updated['sha256']
        state['pub']['independent_review']['reviewed_role_sha256'][role] = updated['sha256']
        row = next(a for a in state['assets']['assets'] if a['id']==role+'-asset')
        row['sha256'] = updated['sha256']
        for review in row['rights_reviews'].values():
            review['asset_sha256'] = updated['sha256']
    by_id = {a['id']:a for a in state['assets']['assets']}
    if by_id['title-asset']['sha256'] == by_id['description-asset']['sha256']:     # CR9-05: one file, declared as one asset
        by_id['description-asset']['same_asset_as'] = 'title-asset'
    pkg = pc._hash({role:ref['sha256'] for role,ref in state['pub']['package'].items()})
    state['inventory']['package_sha256'] = pkg
    state['inventory']['completeness_review']['package_sha256'] = pkg
    state['pub']['independent_review']['package_sha256'] = pkg
    for review in state['pub']['context'].values():
        review.update(film_sha256=actual_sha, package_sha256=pkg)
    state['monitor']['payload_sha256_by_target'] = {'youtube:'+channel_id:payload_sha}
    state['monitor']['sources'][0]['account_id'] = channel_id
    state['disclosure'] = {'schema':rg.DISCLOSURE_SCHEMA, 'synthetic_voice':True,
        'synthetic_or_altered_picture':'Explicit synthetic fixture, not real imagery',
        'synthetic_music_or_sound':False, 'platform_label':{'required':True,'page':'fixture-evidence.txt'},
        'description_credits':[], 'on_screen_credits':[]}
    take = state['pub']['package']['audio']
    state['narration'] = {'schema':rg.NARRATION_SCHEMA, 'script':deepcopy(state['script']['script']),
        'generator':{'kind':'model','provider':'fixture-provider','model':'fixture-model'},
        'recognisers':['fixture-asr-one','fixture-asr-two'], 'differences_heard_by_both':0,
        'takes':[dict(id='fixture-take',path=take['path'],sha256=take['sha256'])],
        'hearing':dict(state['decision'](),kind='listener')}
    state['publication'] = state['pub']
    state['clearance'] = state['script']
    state['film_path'] = film
    state['film_sha256'] = actual_sha
    title.clearance, title.assets = state['clearance'], state['assets']
    title.disclosure, title.narration = state['disclosure'], state['narration']
    title.film = film
    bind_reviews(state)
    state.save()
    return state


class PublicationContractTests(unittest.TestCase):
    def test_original_36_negative_and_positive_cases_use_real_reader_and_disk(self):
        exercise()
    def test_30_revision_cases_use_real_reader_and_disk(self):
        revision_probes()
    def test_full_fixture_exposes_actual_refs_and_baseline_fields(self):
        state = build()
        self.assertIsInstance(state['reader'].real, rg._Reader)
        for ref in state['pub']['package'].values():
            self.assertEqual(hashlib.sha256(state['reader'].path(ref['path']).read_bytes()).hexdigest(),ref['sha256'])
        voice = next(row for row in state['assets']['assets'] if row['kind']=='voice')
        self.assertEqual(voice['origin'],'ai_generated')
        self.assertEqual(voice['ownership_claim'],'licensed_use')
        generation = json.loads(state['reader'].path(voice['generation_record']['path']).read_text())
        self.assertEqual(generation['output_sha256'],voice['sha256'])
        for row in state['assets']['assets']:
            self.assertTrue(set(rg.ASSET_FIELDS).issubset(row))

    def test_rationale_credits_and_model_provenance_cannot_be_omitted_or_misrepresented(self):
        state = build()
        state['metadata']['destinations'][0]['checks']['audience'].pop('reason')
        self.assertEqual(result(state)['gates']['disclosure.attribution']['status'], 'HOLD')
        state = build()
        next(a for a in state['assets']['assets'] if a['id']=='video-asset')['attribution'] = 'Required real final credit'
        self.assertEqual(result(state)['gates']['disclosure.attribution']['status'], 'HOLD')
        state = build()
        voice = next(a for a in state['assets']['assets'] if a['kind']=='voice')
        voice.update(ai_generated=False, origin='human_authored')
        self.assertEqual(result(state)['gates']['voice.licence']['status'], 'FAIL')
        state = build()
        state['assets']['assets'][0]['source_url'] = 'https://visibleearth.nasa.gov/example'
        self.assertEqual(result(state)['gates']['disclosure.attribution']['status'], 'HOLD')
        state = build()
        state['pub']['content_id_registration'] = True
        self.assertEqual(result(state)['gates']['assets.rights']['status'], 'HOLD')

    def test_title_local_capability_declaration_cannot_replace_canonical_policy(self):
        state = build()
        dec=state['decision']; reader=state['reader']; review=state['pub']['independent_review']
        cap={'schema':'eav.reviewer-capability/1','reviewer_id':'unapproved-model','provider':'unapproved',
             'model':'unapproved-model','version':'fixed-v1','modalities':['video','audio','image','text'],
             'full_video_input':True,'full_audio_input':True,'validation':dec()}
        review.update(kind='multimodal_model',by='unapproved-model',provider='unapproved',model='unapproved-model',
                      version='fixed-v1',capability=reader.put('fixture/unapproved-capability.json',cap))
        review['coverage']['video']['method']='full_video_analysis'
        review['coverage']['audio']['method']='full_audio_analysis'
        got=result(state)['gates']['prove.verdict']
        self.assertEqual(got['status'],'HOLD')
        self.assertTrue(any('canonical capability policy' in x for x in got['open']))


class FixtureTitleTests(unittest.TestCase):
    """A title id is read as wording, so a fixture's must not come from a random folder name (a CI flake: tempfile's
    letters once spelt a hold word). The gate holding on such an id is intended and stays."""

    def test_the_fixed_title_id_passes_the_wording_check(self):
        self.assertEqual(pc.tripwire({"schema": pc.REVIEW_SCHEMA, "title_id": FIXTURE_TITLE}, hedge=True), [])
        self.assertEqual(build()["reader"].title_id, FIXTURE_TITLE)

    def test_a_title_id_that_reads_as_a_hold_word_is_refused(self):
        for suffix in ("ab_tbd_9", "x7wip_a2"):
            with self.subTest(suffix), TemporaryDirectory() as tmp:
                got = result(build(root=Path(tmp) / ("eav-publication-test-" + suffix)))
                opens = [o for gate in got["gates"].values() if gate["status"] != "PASS" for o in gate["open"]]
                self.assertTrue(any("/title_id" in o for o in opens), opens[:5])


class EndCardCreditTests(unittest.TestCase):
    """Synthetic final-package evidence only; no actual viewing or legal clearance."""
    def state(self, placement='end_card'):
        state = build()
        asset = next(a for a in state['assets']['assets'] if a['id'] == 'video-asset')
        required = {'text': 'Synthetic end card source credit', 'placement': placement}
        asset['required_credits'] = [required]
        observation = {'text': required['text'], 'asset_sha256': asset['sha256'],
                       'film_sha256': state['film'], 'used_in': deepcopy(asset['used_in']),
                       'all_required_frames': True, 'placement': placement}
        state['pub']['independent_review']['credit_observations'] = [observation]
        return state, asset, observation

    def test_end_card_needs_exact_placement_in_actual_final_package_review(self):
        state, _, _ = self.state()
        got = result(state)
        self.assertTrue(all(g['status'] == 'PASS' for g in got['gates'].values()), got['gates'])

    def test_missing_mismatched_or_partial_observation_holds_end_card(self):
        mutations = {
            'missing_placement': lambda o: o.pop('placement'),
            'caption_only': lambda o: o.update(placement='on_screen'),
            'description_only': lambda o: o.update(placement='description'),
            'null_placement': lambda o: o.update(placement=None),
            'different_text': lambda o: o.update(text='Different credit'),
            'different_asset': lambda o: o.update(asset_sha256='f' * 64),
            'different_master': lambda o: o.update(film_sha256='f' * 64),
            'different_use': lambda o: o.update(used_in=['Different use']),
            'partial_frames': lambda o: o.update(all_required_frames=False),
            'truthy_frames': lambda o: o.update(all_required_frames=1),
        }
        for label, mutate in mutations.items():
            with self.subTest(label=label):
                state, _, observation = self.state()
                mutate(observation)
                got = result(state)['gates']['disclosure.attribution']
                self.assertEqual(got['status'], 'HOLD')
                self.assertTrue(any('end-card' in message for message in got['open']))
        for observations in ([], None, {}, ['not an observation']):
            with self.subTest(observations=observations):
                state, _, _ = self.state()
                state['pub']['independent_review']['credit_observations'] = observations
                self.assertEqual(result(state)['gates']['disclosure.attribution']['status'], 'HOLD')

    def test_one_visual_placement_cannot_discharge_both_obligations(self):
        for placement in ('on_screen', 'end_card'):
            with self.subTest(placement=placement):
                state, asset, observation = self.state(placement)
                other = 'on_screen' if placement == 'end_card' else 'end_card'
                asset['required_credits'].append({'text': observation['text'], 'placement': other})
                self.assertEqual(result(state)['gates']['disclosure.attribution']['status'], 'HOLD')
                state['pub']['independent_review']['credit_observations'].append(
                    dict(observation, placement=other))
                self.assertEqual(result(state)['gates']['disclosure.attribution']['status'], 'PASS')

    def test_legacy_caption_observation_remains_scoped_to_on_screen(self):
        state, _, observation = self.state('on_screen')
        observation.pop('placement')
        self.assertEqual(result(state)['gates']['disclosure.attribution']['status'], 'PASS')
        observation['placement'] = 'end_card'
        self.assertEqual(result(state)['gates']['disclosure.attribution']['status'], 'HOLD')

    def test_end_card_is_not_a_substitute_for_final_independent_review(self):
        for mutate in (
                lambda s: s['pub']['independent_review'].update(by=s['pub']['producer']),
                lambda s: s['pub']['independent_review'].update(film_sha256='f' * 64),
                lambda s: s['pub']['independent_review']['coverage']['video'].update(observed_s=1.0)):
            state, _, _ = self.state()
            mutate(state)
            self.assertNotEqual(result(state)['gates']['prove.verdict']['status'], 'PASS')


class FullPublicationIntegrationTests(unittest.TestCase):
    """Real helper+eleven baseline gates+verifier+record+local fake transport."""
    def setUp(self):
        from tests import test_release_record as record_tests
        self.decision_doc = record_tests.RecordTests.decision_doc.__get__(self)
        record_tests.RecordTests.setUp(self)  # real synthetic frozen PROVE; no verifier patch on this class
        (self.root/'contracts').mkdir(exist_ok=True)
        (self.root/'contracts/publication-policy.json').write_text(json.dumps({'whitelist':['IN','US','GB','SG','PH','TH']}))
        trust = patch.object(rg,'_TRUSTED_REPO',self.root)
        trust.start(); self.addCleanup(trust.stop)
        from tests.test_releasegate import wording_read_done       # rules 14; test_releasegate.WordingReadTests
        read = wording_read_done(); read.start(); self.addCleanup(read.stop)
        self.title = SimpleNamespace(root=self.root,repo=self.root,film=self.film)
        self.contract = install_contract(self.title,self.meta,'channel_01')
    def canonical_decision(self):
        result = rg.decide(self.root,self.film,repo_root=self.root,now=NOW.isoformat())
        self.assertEqual(result['verdict'],'PASS',[g for g in result['gates'] if g['status']!='PASS'])
        return result
    def record(self):
        from eav import release_record
        decision = self.canonical_decision()
        path = rg.decision_path(self.root,self.sha).relative_to(self.root).as_posix()
        record = release_record.build(self.root,'v1','channel_01',self.meta,decision_path=path,repo_root=self.root,now=NOW)
        self.assertEqual(record['decision_sha256'],decision['decision_sha256'])
        return record
    def test_actual_helper_baseline_verifier_record_and_offline_transport_pass(self):
        from eav import release_record, youtube_release
        from tests.test_youtube_release import Fake, LIMITS
        record=self.record()
        plan=release_record.plan(record,now=NOW)
        verified=rg.verify_publication(rg.decision_path(self.root,self.sha),self.film,self.meta,channel_id='channel_01',platform='youtube',repo_root=self.root,now=NOW)
        self.assertTrue(verified['ok'],verified)
        transport=Fake(record['request'])
        # Freeze wall-clock guard only; every gate/verifier remains the real implementation.
        from datetime import datetime as RealDatetime
        class FrozenDatetime(RealDatetime):
            @classmethod
            def now(cls,tz=None):
                return cls.fromtimestamp(NOW.timestamp(),tz or timezone.utc)
        with patch.object(rg,'datetime',FrozenDatetime):
            outcome=youtube_release.execute(plan,self.root/'offline-ledger.jsonl',transport,
                lambda:{'Authorization':'Bearer synthetic-offline-only'},now=FrozenDatetime.fromtimestamp(NOW.timestamp(),timezone.utc),quota_limit=LIMITS)
        self.assertEqual(outcome['state'],'verified',outcome)
        self.assertEqual(transport.inserts,1)
        self.assertTrue(transport.calls)
    def test_mutated_actual_metadata_is_refused_by_real_verifier_and_record(self):
        from eav import release_record
        self.record()
        changed=deepcopy(self.meta);changed['description']='unreviewed metadata change'
        got=rg.verify_publication(rg.decision_path(self.root,self.sha),self.film,changed,channel_id='channel_01',platform='youtube',repo_root=self.root,now=NOW)
        self.assertFalse(got['ok'])
        with self.assertRaises(release_record.Refused):
            release_record.build(self.root,'v1','channel_01',changed,decision_path=rg.decision_path(self.root,self.sha).relative_to(self.root).as_posix(),repo_root=self.root,now=NOW)

    def test_two_reviewed_accounts_export_separately_and_idempotently(self):
        from types import SimpleNamespace
        from contextlib import redirect_stdout
        import io
        state = self.contract
        second = deepcopy(state['metadata']['destinations'][0]); second['account_id']='channel_02'
        state['metadata']['destinations'].append(second)
        state['monitor']['payload_sha256_by_target']['youtube:channel_02']=pc._hash(second['payload'])
        source=deepcopy(state['monitor']['sources'][0]); source['account_id']='channel_02'
        state['monitor']['sources'].append(source); state.save(); self.canonical_decision()
        payload=self.root/'payload.json'; payload.write_text(json.dumps(self.meta))
        args=SimpleNamespace(title_root=str(self.root),film=str(self.film),verify=True,metadata=str(payload),
            account_id='channel_01',platform='youtube',export_package=True,revalidate_sources=False,record_event=None)
        from datetime import datetime as RealDatetime
        class Frozen(RealDatetime):
            @classmethod
            def now(cls,tz=None): return cls.fromtimestamp(NOW.timestamp(),tz or timezone.utc)
        with patch.object(rg,'datetime',Frozen), redirect_stdout(io.StringIO()):
            self.assertEqual(rg.cmd(args),0)
            args.account_id='channel_02'
            self.assertEqual(rg.cmd(args),0); self.assertEqual(rg.cmd(args),0)
        self.assertEqual(len(list((self.root/'release').glob('package-*.json'))),2)


    def _set_original_script_route(self, route, **fields):
        state = self.contract
        ref = state['script']['original_provenance']
        source = json.loads(state['reader'].files[ref['path']])
        for key in ('ai_assisted', 'provider', 'model', 'version', 'actual_plan', 'generated_at', 'entitlement'):
            source.pop(key, None)
        source['creation_basis'] = route
        if route == 'generation':
            voice = next(row for row in state['assets']['assets'] if row['kind'] == 'voice')
            gen = voice['generation']
            source.update({key: deepcopy(gen[key]) for key in ('provider', 'model', 'version', 'actual_plan', 'entitlement')})
            source['generated_at'] = gen['at']
        source.update(fields)
        if isinstance(source.get('entitlement'), dict):          # a block copied from a voice row now sits in script context
            source['entitlement']['evidence'] = [dict(state['evidence']), dict(state['script_review'])]
        updated = state['reader'].put(ref['path'], source)
        state['script']['original_provenance'] = updated
        # Rebind all source approvals explicitly so these probes reach semantics,
        # rather than succeeding merely because an old wrapper hash is stale.
        for name in ('factual_verification', 'originality', 'ownership', 'editorial_approval', 'legal_release'):
            state['script'][name]['source_record_sha256'] = updated['sha256']
        state.save()

    def _script_asset(self):
        return next(row for row in self.contract['assets']['assets'] if row['id'] == 'script-source')

    def _install_script_ai_chain(self):
        state = self.contract
        row = self._script_asset()
        voice = next(asset for asset in state['assets']['assets'] if asset['kind'] == 'voice')
        row.update(ai_generated=True, origin='ai_assisted', ownership_claim='licensed_use',
                   generation=deepcopy(voice['generation']))
        receipt = json.loads(state['reader'].files[voice['generation_record']['path']])
        receipt['output_sha256'] = row['sha256']
        row['generation_record'] = state['reader'].put('rights/fixture-script-generation.json', receipt)
        row['rights_reviews']['commercial_authorization']['generation_at'] = row['generation']['at']
        return row

    def _assert_script_decision(self, status, gate=None, reason=None):
        self.contract.save()
        doc = rg.decide(self.root, self.film, repo_root=self.root, now=NOW.isoformat())
        self.assertEqual([g['id'] for g in doc['gates']], list(rg.GATES))
        self.assertEqual(doc['verdict'], status, [g for g in doc['gates'] if g['status'] != 'PASS'])
        if gate:
            got = next(g for g in doc['gates'] if g['id'] == gate)
            self.assertEqual(got['status'], status, got)
            if reason:
                self.assertTrue(any(reason in text for text in got['open']), got)
        verified = rg.verify_decision(rg.decision_path(self.root, self.sha), self.film,
                                      repo_root=self.root, now=NOW.isoformat())
        self.assertEqual(verified['ok'], status == 'PASS', verified)
        platform = self.contract['metadata']['destinations'][0]['platform']
        published = rg.verify_publication(rg.decision_path(self.root, self.sha), self.film, self.meta,
                                         channel_id='channel_01', platform=platform,
                                         repo_root=self.root, now=NOW.isoformat())
        self.assertEqual(published['ok'], status == 'PASS', published)
        from eav import social
        class Frozen(datetime):
            @classmethod
            def now(cls, tz=None): return cls.fromtimestamp(NOW.timestamp(), tz or timezone.utc)
        with patch.object(rg, 'datetime', Frozen):
            if status == 'PASS':
                exported = social.manual_export(self.root, self.film, decision_path=rg.decision_path(self.root, self.sha),
                    metadata=self.meta, account_id='channel_01', platform=platform)
                self.assertEqual(exported['status'], 'READY_FOR_OWNER_RELEASE')
            else:
                with self.assertRaises(rg.Refused):
                    social.manual_export(self.root, self.film, decision_path=rg.decision_path(self.root, self.sha),
                        metadata=self.meta, account_id='channel_01', platform=platform)

    def test_commission_requires_typed_ai_assistance_after_explicit_rebind(self):
        for fields in ({}, {'ai_assisted': None}, {'ai_assisted': 'true'}, {'ai_assisted': 0}):
            with self.subTest(fields=fields):
                self._set_original_script_route('commission', **fields)
                self._assert_script_decision('HOLD', 'script.ownership', 'AI assistance is not typed')

    def test_known_ai_script_cannot_use_a_human_or_public_domain_bom_row(self):
        row = self._script_asset()
        for route in ('commission', 'generation'):
            self._set_original_script_route(route, ai_assisted=True)
            for origin in ('human_authored', 'public_domain'):
                with self.subTest(route=route, origin=origin):
                    row.update(ai_generated=False, origin=origin)
                    self._assert_script_decision('FAIL', 'assets.rights', 'known AI script source is falsely labelled')
        # The generation route is intrinsically AI even without an assistance flag.
        self._set_original_script_route('generation')
        self._assert_script_decision('FAIL', 'assets.rights', 'known AI script source is falsely labelled')

    def test_known_ai_script_reuses_full_existing_generation_rights_checks(self):
        self._set_original_script_route('commission', ai_assisted=True)
        good = deepcopy(self._install_script_ai_chain())
        def missing_generation(row):
            row.pop('generation')
        def missing_model(row):
            row['generation'].pop('model')
        def missing_plan(row):
            row['generation'].pop('actual_plan')
        def missing_date(row):
            row['generation'].pop('at')
        def later_licence(row):
            row['licence_evidence']['effective_from'] = '2026-12-19T00:00:00Z'
        def no_entitlement(row):
            row['generation'].pop('entitlement')
        def uncovered_generation(row):
            row['generation']['entitlement']['valid_until'] = '2026-12-17T23:00:00Z'
        def no_receipt(row):
            row.pop('generation_record')
        def wrong_receipt(row):
            row['generation_record'] = self.contract['reader'].put('rights/wrong-script-receipt.json',
                {'model': row['generation']['model'], 'revision': row['generation']['version'], 'output_sha256': 'f' * 64})
        cases = ((missing_generation, 'generation provenance missing'),
                 (missing_model, 'generation model missing/unpinned'),
                 (missing_plan, 'generation actual_plan missing/unpinned'),
                 (missing_date, 'generation date'),
                 (later_licence, 'licence version/effective date not linked'),
                 (no_entitlement, 'actual-plan entitlement'),
                 (uncovered_generation, 'entitlement does not cover the generation date'),
                 (no_receipt, 'generation receipt'),
                 (wrong_receipt, 'actual generation receipt does not bind'))
        row = self._script_asset()
        for mutate, reason in cases:
            with self.subTest(mutation=mutate.__name__):
                row.clear(); row.update(deepcopy(good)); mutate(row)
                self._assert_script_decision('HOLD', 'assets.rights', reason)
        row.clear(); row.update(deepcopy(good))
        row['origin'] = 'third_party_licensed'
        self._assert_script_decision('HOLD', 'assets.rights', 'requires a matching AI origin')

    def test_human_commission_and_complete_ai_script_chains_remain_valid(self):
        self._set_original_script_route('commission', ai_assisted=False)
        self._assert_script_decision('PASS')
        self._install_script_ai_chain()
        for route in ('commission', 'generation'):
            with self.subTest(route=route):
                self._set_original_script_route(route, ai_assisted=True)
                self._assert_script_decision('PASS')


    def _category(self, category):
        state = self.contract
        review = deepcopy(state['pub']['editorial']['science'])
        review['representation'] = ('original_fiction' if category in ('literature', 'mythology')
            and state['script']['copyright_basis'] == 'original_fiction' else pc.REPRESENTATION[category])
        state['pub']['categories'] = [category]
        state['pub']['editorial'][category] = review

    def _rebind_actual_payload(self):
        state = self.contract
        dest = state['metadata']['destinations'][0]
        digest = pc._hash(dest['payload'])
        for review in dest['checks'].values():
            review['payload_sha256'] = digest
        state['monitor']['payload_sha256_by_target'] = {dest['platform'] + ':' + dest['account_id']: digest}
        self.meta = deepcopy(dest['payload'])
        state.save()

    def _instagram(self):
        state = self.contract
        dest = state['metadata']['destinations'][0]
        text = {role: state['reader'].files[state['pub']['package'][role]['path']].decode()
                for role in ('title', 'description')}
        dest.update(platform='instagram', payload={'caption':text['title']+'\n'+text['description']},
                    caption_text_spans={'title':[0,len(text['title'])],
                    'description':[len(text['title'])+1,len(text['title'])+1+len(text['description'])]})
        state['script']['rights_scope']['platforms'] = ['youtube','instagram']
        for row in state['assets']['assets']:
            row['rights_scope']['platforms'] = ['youtube','instagram']
            scope_sha = pc._hash({k:v for k,v in row['rights_scope'].items() if k != 'review'})
            for review in row['rights_reviews'].values():
                review['rights_scope_sha256'] = scope_sha
        state['pub']['policies'][0].update(platforms=['instagram'],url='https://www.facebook.com/legal/terms')
        state['monitor']['sources'][0]['platform'] = 'instagram'
        self._rebind_actual_payload()

    def test_literary_categories_and_used_books_cannot_skip_source_clearance(self):
        for category in ('literature','mythology'):
            with self.subTest(category=category):
                self._category(category)
                self._assert_script_decision('HOLD','script.ownership','requires adaptation evidence')
        self._category('science')
        ref = self.contract['reader'].put('fixture/background-book', b'SYNTHETIC book or translation input')
        add_source_asset(self.contract,ref,'background-source','book')
        for kind in ('book','translation'):
            with self.subTest(kind=kind):
                self.contract['assets']['assets'][-1]['kind'] = kind
                self._assert_script_decision('HOLD','script.ownership','requires adaptation evidence')

    def test_exact_literary_adaptation_remains_valid(self):
        adaptation(self.contract,'public_domain_adaptation')
        self._category('literature')
        self._assert_script_decision('PASS')

    def test_original_fiction_requires_independent_bound_no_prior_source_review(self):
        state = self.contract
        state['script']['copyright_basis'] = 'original_fiction'
        review = state['decision'](kind='person', no_preexisting_source_adapted=True,
            reason='SYNTHETIC independently created fiction; no pre-existing text, tale or translation adapted',
            script_sha256=state['script']['script']['sha256'],
            source_record_sha256=state['script']['original_provenance']['sha256'])
        state['script']['original_fiction_review'] = review
        self._category('literature')
        self._assert_script_decision('PASS')
        good = deepcopy(review)
        for change in ({'by':state['pub']['producer']},{'no_preexisting_source_adapted':False},
                       {'no_preexisting_source_adapted':'true'},{'script_sha256':'f'*64},
                       {'source_record_sha256':'f'*64},{'reason':''}):
            with self.subTest(change=change):
                review.clear();review.update(deepcopy(good));review.update(change)
                self._assert_script_decision('HOLD','script.ownership','original fiction lacks independent')
        state['script'].pop('original_fiction_review')
        self._assert_script_decision('HOLD','script.ownership','original fiction lacks independent')

    def test_context_mandatory_categories_and_child_triggers_cannot_be_waived(self):
        state = self.contract
        adaptation(state,'public_domain_adaptation')
        for category in ('literature','mythology','history','philosophy'):
            self._category(category)
            for topic in ('cultural','religion'):
                with self.subTest(category=category,topic=topic):
                    review = state['pub']['context'][topic];good=deepcopy(review)
                    review.update(status='N/A',disposition='not_applicable',
                        reason='SYNTHETIC independent candidate-specific waiver attempt for a mandatory topic')
                    self._assert_script_decision('HOLD','prove.verdict')
                    review.clear();review.update(good)
        child = state['pub']['context']['child_safety']
        child.update(status='N/A',disposition='not_applicable',depicts_children=True,
            reason='SYNTHETIC independent waiver attempt despite the depicted children or general audience')
        self._assert_script_decision('HOLD','prove.verdict')
        child['depicts_children'] = False
        state['metadata']['destinations'][0]['checks']['audience'].update(classification='general',reason='SYNTHETIC general audience')
        self._assert_script_decision('HOLD','prove.verdict')

    def test_context_pass_needs_independence_meaningful_fields_and_typed_children(self):
        state=self.contract;review=state['pub']['context']['ethics'];good=deepcopy(review)
        review['by']=state['pub']['producer']
        self._assert_script_decision('HOLD','prove.verdict','independent reviewer distinct')
        for field in ('communities_and_practices','reviewer_competence','findings','disposition','film_sha256','package_sha256'):
            with self.subTest(field=field):
                review.clear();review.update(deepcopy(good));review.pop(field)
                self._assert_script_decision('HOLD','prove.verdict','meaningful candidate-bound context')
        review.clear();review.update(good)
        child=state['pub']['context']['child_safety']
        for flag in (None,'false',0):
            with self.subTest(depicts_children=flag):
                child['depicts_children']=flag
                self._assert_script_decision('HOLD','prove.verdict','typed depicts_children')

    def test_context_producer_cannot_self_waive_ethics_even_for_science(self):
        review = self.contract['pub']['context']['ethics']
        review.update(status='N/A', disposition='not_applicable',
            reason='SYNTHETIC claim that this science candidate has no applicable ethics concerns',
            by=self.contract['pub']['producer'])
        self._assert_script_decision('HOLD','prove.verdict','independent reviewer distinct')
        review['by']='fixture-independent-reviewer'
        review['reason']='n/a'
        self._assert_script_decision('HOLD','prove.verdict','candidate-specific N/A applicability reason')
        review['reason']='SYNTHETIC independent candidate-specific applicability findings'
        review.pop('findings')
        self._assert_script_decision('HOLD','prove.verdict','meaningful candidate-bound context')

    def test_genuinely_inapplicable_context_still_accepts_evidenced_waivers(self):
        for topic in ('ethics','cultural','religion','child_safety'):
            self.contract['pub']['context'][topic].update(status='N/A',disposition='not_applicable',
                reason='SYNTHETIC independent applicability assessment of this adult science fixture; no topic-specific risk or children represented')
        self._assert_script_decision('PASS')

    def test_synthetic_voice_cannot_export_false_youtube_disclosure_after_rebind(self):
        state=self.contract;dest=state['metadata']['destinations'][0]
        dest['checks']['ai_disclosure'].update(required=False,selected=False)
        dest['payload']['containsSyntheticMedia']=False
        self._rebind_actual_payload()
        self._assert_script_decision('FAIL','disclosure.attribution','known AI or synthetic media disclosure omitted')

    def test_instagram_known_synthetic_disclosure_cannot_be_waived(self):
        self._instagram()
        self._assert_script_decision('PASS')
        state=self.contract;check=state['metadata']['destinations'][0]['checks']['ai_disclosure']
        check.update(required=False,selected=False)
        self._assert_script_decision('FAIL','disclosure.attribution','known AI or synthetic media disclosure omitted')
        # Even non-AI synthetic voice/music declared by the actual disclosure record
        # cannot disappear merely because the used-asset AI flags are false.
        for row in state['assets']['assets']:
            row.update(ai_generated=False,origin='human_authored')
            row.pop('generation',None);row.pop('generation_record',None)
        check['uses_ai']=False
        for field in ('synthetic_voice','synthetic_music_or_sound'):
            with self.subTest(field=field):
                state['disclosure'].update(synthetic_voice=False,synthetic_music_or_sound=False)
                state['disclosure'][field]=True
                self._assert_script_decision('FAIL','disclosure.attribution','known AI or synthetic media disclosure omitted')

    def test_youtube_standing_yes_remains_required_for_non_ai_upload(self):
        state=self.contract
        for row in state['assets']['assets']:
            row.update(ai_generated=False,origin='human_authored')
            row.pop('generation',None);row.pop('generation_record',None)
        state['narration']['generator']={'kind':'human','performer':'EXPLICIT SYNTHETIC human reader'}
        state['disclosure'].update(synthetic_voice=False,synthetic_music_or_sound=False)
        dest=state['metadata']['destinations'][0]
        dest['checks']['ai_disclosure'].update(uses_ai=False,required=False,selected=True)
        self._assert_script_decision('PASS')
        dest['checks']['ai_disclosure']['selected']=False
        dest['payload']['containsSyntheticMedia']=False
        self._rebind_actual_payload()
        self._assert_script_decision('FAIL','disclosure.attribution','standing house synthetic-content disclosure')


def install_narration_assembly(state):
    """Twelve tiny SYNTHETIC API outputs and a distinct deterministic joined WAV."""
    reader, dec = state['reader'], state['decision']
    master = next(row for row in state['assets']['assets'] if row['id']=='audio-asset')
    template = deepcopy(master)
    selected, heard, assembled, passages, input_pins, sources = {}, [], [], [], {}, []
    for i in range(1,13):
        passage, take = f'p{i:02}', f'p{i:02}-t01'
        ref = reader.put('voice/takes/'+take+'.mp3', ('EXPLICIT SYNTHETIC TAKE '+take).encode())
        row = deepcopy(template)
        row.update(id=take,sha256=ref['sha256'],dependencies=[],used_in=['narration passage '+passage])
        row['generation_record'] = reader.put('rights/generation/'+take+'.json',
            dict(model=row['generation']['model'],revision=row['generation']['version'],output_sha256=ref['sha256']))
        for review in row['rights_reviews'].values():review['asset_sha256']=ref['sha256']
        state['assets']['assets'].append(row)
        state['inventory']['assets'].append(dict(id=take,file=ref,dependencies=[]))
        sources.append(row);selected[passage]='t01'
        heard.append(dict(id=take,path=ref['path'],file=ref['path'],sha256=ref['sha256']))
        start,end=(i-1)*100,(i-1)*100+80
        passages.append(dict(id=passage,start_ms=start,end_ms=end))
        assembled.append(dict(id=passage,take=take,file=take+'.mp3',mp3_sha256=ref['sha256'],
            start_ms_timing=start,start_sample=start*48,end_sample=end*48,samples=(end-start)*48))
        input_pins[ref['path']]=ref['sha256']
    script=state['script']['script'];input_pins[script['path']]=script['sha256']
    selection={'schema':'earth-stops.takes-selection/2','script':Path(script['path']).name,
               'model_id':'fixture-model','selected':selected}
    timing={'schema':'earth-stops.timing/1','fps':24,'inputs_sha256':input_pins,'passages':passages}
    assembly={'schema':'earth-stops.narration-master/1','file':'synthetic-joined.wav (not an API output)',
              'sha256':master['sha256'],'bytes':len(reader.files[state['pub']['package']['audio']['path']]),
              'sample_rate_hz':48000,'method':'SYNTHETIC decode/place/room-tone fixture, not real audio processing',
              'takes':assembled}
    deps=[row['id'] for row in sources]
    master.update(origin='script_synthesised',ai_generated=False,dependencies=deps,ownership_claim='owner_authorised_use')
    master.pop('generation');master.pop('generation_record')
    next(item for item in state['inventory']['assets'] if item['id']=='audio-asset')['dependencies']=deps[:]
    tool=reader.put('fixture/synthetic-join.py',b'# SYNTHETIC deterministic join tool, never executed')
    master['creation']=dict(tool=tool['path'],tool_version=tool['sha256'],at=AT,upstream_dependencies=deps[:],
        verification=dec(asset_sha256=master['sha256'],tool_version=tool['sha256'],upstream_sha256={row['id']:row['sha256'] for row in sources}))
    state['narration']['takes']=heard
    bind_reviews(state)               # the hearing's review is bound to these takes; rebind before the narration file is pinned
    bundle=dict(selection=selection,timing=timing,assembly=assembly,master=master,sources=sources)
    repin_narration_assembly(state,bundle)
    return bundle


def repin_narration_assembly(state,bundle,*,review=True):
    """Explicit fixture reapproval only; retain semantic contradictions under test."""
    reader=state['reader'];creation=bundle['master']['creation']
    selection=reader.put('voice/takes/takes-v5.json',bundle['selection'])
    bundle['timing']['inputs_sha256'][selection['path']]=selection['sha256']
    timing=reader.put('timing/timing-v5.json',bundle['timing'])
    bundle['assembly'].update(takes_file=selection['path'],takes_sha256=selection['sha256'],
                              timing_file=timing['path'],timing_sha256=timing['sha256'])
    creation['receipt']=reader.put('sound/narration-master-v5.json',bundle['assembly'])
    state['narration']['master_assembly']=dict(creation['receipt'])
    creation['narration']=dict(selection=selection,timing=timing,
        verification=reader.put('voice/narration-verification.json',state['narration']))
    if review:creation['verification']['narration_sha256']=pc._hash(dict(creation['narration'],assembly=creation['receipt']))


class NarrationAssemblyTests(unittest.TestCase):
    setUp=FullPublicationIntegrationTests.setUp
    _assert_script_decision=FullPublicationIntegrationTests._assert_script_decision

    def install_assembly(self):
        self.contract=install_contract(self.title,self.meta,'channel_01')
        return install_narration_assembly(self.contract)

    def test_twelve_generation_outputs_and_distinct_assembly_pass_real_all11_and_exports(self):
        b=self.install_assembly()
        self.assertNotIn('generation',b['master'])
        self.assertNotIn('generation_record',b['master'])
        self.assertEqual(len(b['sources']),12)
        self._assert_script_decision('PASS')

    def test_changed_selection_assembly_timing_and_receipts_refuse_after_wrapper_rebind(self):
        def selection(b,s):b['selection']['selected']['p01']='t99'
        def duplicate(b,s):b['assembly']['takes'][1]=deepcopy(b['assembly']['takes'][0])
        def missing(b,s):b['assembly']['takes'].pop()
        def extra(b,s):b['assembly']['takes'].append(deepcopy(b['assembly']['takes'][-1]))
        def rejected(b,s):b['assembly']['takes'][0].update(take='p01-t99',file='p01-t99.mp3')
        def heard_order(b,s):s['narration']['takes'].reverse()
        def timing(b,s):b['timing']['passages'][0]['end_ms']+=1
        def placement(b,s):b['assembly']['takes'][1]['start_sample']+=1
        def unrelated_master(b,s):b['assembly']['sha256']='f'*64
        def output_list(b,s):
            b['assembly'].pop('sha256');b['assembly']['output_sha256']=[row['sha256'] for row in b['sources']]
        def source_hash(b,s):b['assembly']['takes'][0]['mp3_sha256']=b['sources'][1]['sha256']
        def missing_timing_input(b,s):b['timing']['inputs_sha256'].pop(s['script']['script']['path'])
        cases=[selection,duplicate,missing,extra,rejected,heard_order,timing,placement,unrelated_master,output_list,source_hash,missing_timing_input]
        for mutate in cases:
            with self.subTest(case=mutate.__name__):
                b=self.install_assembly();mutate(b,self.contract);repin_narration_assembly(self.contract,b)
                self._assert_script_decision('HOLD','voice.licence','narration assembly')

    def test_missing_changed_binding_files_and_generation_evidence_hold(self):
        for case in ('selection_file','assembly_file','timing_file','take_file','selection_pin','missing_chain','changed_approval','changed_assembly_approval','missing_receipt','take_entitlement','take_generation_receipt','null_asset','extra_dependency','fixed_master_missing','fixed_master_pin'):
            with self.subTest(case=case):
                b=self.install_assembly();s=self.contract;c=b['master']['creation']
                if case=='selection_file':s['reader'].files['voice/takes/takes-v5.json']=b'changed selection'
                elif case=='assembly_file':s['reader'].files['sound/narration-master-v5.json']=b'changed assembly'
                elif case=='timing_file':s['reader'].files['timing/timing-v5.json']=b'changed timing'
                elif case=='take_file':s['reader'].files[s['narration']['takes'][0]['path']]=b'changed actual take'
                elif case=='selection_pin':c['narration']['selection']['sha256']='f'*64
                elif case=='missing_chain':c.pop('narration')
                elif case=='changed_approval':
                    b['selection']['updated_at']=AT;repin_narration_assembly(s,b,review=False)
                elif case=='changed_assembly_approval':
                    b['assembly']['method']='changed unreviewed assembly';repin_narration_assembly(s,b,review=False)
                elif case=='missing_receipt':c.pop('receipt')
                elif case=='take_entitlement':b['sources'][0]['generation'].pop('entitlement')
                elif case=='take_generation_receipt':b['sources'][0].pop('generation_record')
                elif case=='fixed_master_missing':
                    s['narration'].pop('master_assembly')
                    c['narration']['verification']=s['reader'].put('voice/narration-verification.json',s['narration'])
                    c['verification']['narration_sha256']=pc._hash(dict(c['narration'],assembly=c['receipt']))
                elif case=='fixed_master_pin':s['narration']['master_assembly']['sha256']='f'*64
                elif case=='null_asset':b['sources'][0]['sha256']=None
                elif case=='extra_dependency':
                    b['master']['dependencies'].append('script-source')
                    next(i for i in s['inventory']['assets'] if i['id']=='audio-asset')['dependencies'].append('script-source')
                    c['upstream_dependencies'].append('script-source')
                    c['verification']['upstream_sha256']['script-source']=s['script']['script']['sha256']
                self._assert_script_decision('HOLD','voice.licence')

    def test_unrelated_provider_and_deterministic_voice_graphs_keep_existing_routes(self):
        for route in ('provider','deterministic'):
            with self.subTest(route=route):
                self.contract=install_contract(self.title,self.meta,'channel_01')
                s=self.contract;r=s['reader'];master=next(a for a in s['assets']['assets'] if a['id']=='audio-asset')
                source=deepcopy(master);ref=r.put('fixture/other-voice-input',b'UNRELATED SYNTHETIC VOICE INPUT')
                source.update(id='other-voice-input',sha256=ref['sha256'],used_in=['synthetic voice processor input'])
                for review in source['rights_reviews'].values():review['asset_sha256']=ref['sha256']
                source['generation_record']=r.put('rights/other-voice-generation.json',
                    dict(model=source['generation']['model'],revision=source['generation']['version'],output_sha256=ref['sha256']))
                s['assets']['assets'].append(source)
                s['inventory']['assets'].append(dict(id=source['id'],file=ref,dependencies=[]))
                master['dependencies']=[source['id']]
                next(a for a in s['inventory']['assets'] if a['id']=='audio-asset')['dependencies']=[source['id']]
                if route=='deterministic':
                    master.update(origin='script_synthesised',ai_generated=False)
                    master.pop('generation');master.pop('generation_record')
                    tool=r.put('fixture/unrelated-processor.py',b'# SYNTHETIC unrelated voice processing')
                    master['creation']=dict(tool=tool['path'],tool_version=tool['sha256'],at=AT,upstream_dependencies=[source['id']],
                        receipt=r.put('fixture/unrelated-creation.json',dict(schema='synthetic.unrelated-processing/1')),
                        verification=s['decision'](asset_sha256=master['sha256'],tool_version=tool['sha256'],upstream_sha256={source['id']:source['sha256']}))
                    s['narration']['generator']={'kind':'script_synthesised','tool':tool['path'],'tool_version':tool['sha256']}
                self._assert_script_decision('PASS')
                master.update(origin='human_authored',ai_generated=False)
                self._assert_script_decision('FAIL','voice.licence','known model narration' if route=='provider' else 'known AI voice upstream')

    def test_kind_relabel_and_transitive_bridge_cannot_drop_known_ai_voice_ancestry(self):
        for route in ('kind_relabel','bridge'):
            with self.subTest(route=route):
                b=self.install_assembly();s=self.contract;master=b['master'];r=s['reader']
                if route=='kind_relabel':master['kind']='data'
                else:
                    bridge=deepcopy(master);ref=r.put('fixture/joined-intermediate.wav',b'SYNTHETIC intermediate join')
                    bridge.update(id='joined-intermediate',sha256=ref['sha256'],used_in=['intermediate narration'])
                    for review in bridge['rights_reviews'].values():review['asset_sha256']=ref['sha256']
                    assembly=deepcopy(b['assembly']);assembly['sha256']=ref['sha256']
                    creation=bridge['creation'];creation['receipt']=r.put('sound/intermediate-assembly.json',assembly)
                    creation['verification']['asset_sha256']=ref['sha256']
                    creation['verification']['narration_sha256']=pc._hash(dict(creation['narration'],assembly=creation['receipt']))
                    s['assets']['assets'].append(bridge)
                    s['inventory']['assets'].append(dict(id=bridge['id'],file=ref,dependencies=bridge['dependencies'][:]))
                    master['dependencies']=[bridge['id']]
                    next(x for x in s['inventory']['assets'] if x['id']==master['id'])['dependencies']=[bridge['id']]
                master.update(origin='human_authored',ai_generated=False);master.pop('creation')
                self._assert_script_decision('FAIL','assets.rights' if route=='kind_relabel' else 'voice.licence','known AI voice upstream')

    def test_join_cannot_be_relabelled_human_or_an_api_output(self):
        for route in ('human','api'):
            with self.subTest(route=route):
                b=self.install_assembly();master=b['master']
                if route=='human':master.update(origin='human_authored',ai_generated=False)
                else:
                    master.update(origin='ai_generated',ai_generated=True,generation=deepcopy(b['sources'][0]['generation']))
                    master['generation_record']=self.contract['reader'].put('rights/fake-master-api-receipt.json',
                        dict(model='fixture-model',revision='fixture-v1',output_sha256=master['sha256']))
                    master['rights_reviews']['commercial_authorization']['generation_at']=master['generation']['at']
                self._assert_script_decision('FAIL','voice.licence','joined model narration')

    def test_deterministic_owner_authorised_sound_uses_creation_without_generation_plan(self):
        s=self.contract;r=s['reader'];ref=r.put('fixture/sound',b'EXPLICIT SYNTHETIC deterministic sound')
        row=deepcopy(next(a for a in s['assets']['assets'] if a['id']=='video-asset'))
        row.update(id='deterministic-sound',kind='sound',sha256=ref['sha256'],origin='script_synthesised',
                   ai_generated=False,ownership_claim='owner_authorised_use',dependencies=[],used_in=['synthetic final mix0.0s'])
        tool=r.put('fixture/synthetic-sound.py',b'# SYNTHETIC deterministic sound tool, never executed')
        words=r.put('fixture/owner-authority',b'SYNTHETIC owner permits production use; no CC0 dedication')
        row['generating_script']=tool;row['owner_words']=dict(quote='SYNTHETIC owner permits production use',at=AT,record=words['path'])
        row['creation']=dict(tool=tool['path'],tool_version=tool['sha256'],at=AT,upstream_dependencies=[],
            receipt=r.put('fixture/sound-creation-receipt',b'SYNTHETIC actual deterministic receipt'),
            verification=s['decision'](asset_sha256=ref['sha256'],tool_version=tool['sha256'],upstream_sha256={}))
        for review in row['rights_reviews'].values():review['asset_sha256']=ref['sha256']
        s['assets']['assets'].append(row);s['assets']['none_used'].pop('sound')
        s['inventory']['assets'].append(dict(id=row['id'],file=ref,dependencies=[]))
        parent=next(a for a in s['assets']['assets'] if a['id']=='video-asset');parent['dependencies']=parent['dependencies']+[row['id']]
        next(a for a in s['inventory']['assets'] if a['id']=='video-asset')['dependencies']=parent['dependencies'][:]
        parent['creation']['upstream_dependencies']=parent['dependencies'][:]
        parent['creation']['verification']['upstream_sha256'][row['id']]=row['sha256']
        self.assertNotIn('generation',row)
        self._assert_script_decision('PASS')
        independent_by=row['creation']['verification']['by']
        row['creation']['verification']['by']=s['pub']['producer']
        self._assert_script_decision('HOLD','sound.licence','independent reviewer distinct from producer')
        row['creation']['verification']['by']=independent_by
        row['creation'].pop('receipt')
        self._assert_script_decision('HOLD','sound.licence','actual creation receipt')


class CR4PublicationTests(unittest.TestCase):
    setUp=FullPublicationIntegrationTests.setUp
    _assert_script_decision=FullPublicationIntegrationTests._assert_script_decision

    def fresh_join(self):
        self.contract=install_contract(self.title,self.meta,'channel_01')
        return install_narration_assembly(self.contract)

    def generic_join(self,b):
        s=self.contract;c=b['master']['creation']
        s['narration'].pop('master_assembly',None);c.pop('narration',None)
        c['receipt']=s['reader'].put('fixture/generic-join.json',{'schema':'synthetic.generic-creation/1'})

    def remove_take_rows(self,b,removed):
        s=self.contract
        s['assets']['assets']=[row for row in s['assets']['assets'] if row['id'] not in removed]
        s['inventory']['assets']=[item for item in s['inventory']['assets'] if item['id'] not in removed]
        deps=[x for x in b['master']['dependencies'] if x not in removed]
        b['master']['dependencies']=deps
        next(x for x in s['inventory']['assets'] if x['id']==b['master']['id'])['dependencies']=deps[:]
        c=b['master']['creation'];c['upstream_dependencies']=deps[:]
        c['verification']['upstream_sha256']={key:next(row['sha256'] for row in s['assets']['assets'] if row['id']==key) for key in deps}

    def test_n01_n02_n03b_n05b_cannot_drop_the_heard_take_chain(self):
        for probe in ('N01','N02','N03b','N05b'):
            with self.subTest(probe=probe):
                b=self.fresh_join();s=self.contract;self.generic_join(b)
                if probe=='N02':self.remove_take_rows(b,{b['sources'][-1]['id']})
                elif probe=='N03b':
                    self.remove_take_rows(b,{row['id'] for row in b['sources']})
                    s['metadata']['destinations'][0]['checks']['ai_disclosure']['uses_ai']=False
                elif probe=='N05b':
                    for row in s['assets']['assets']:
                        row.update(origin='human_authored',ai_generated=False)
                        row.pop('generation',None);row.pop('generation_record',None)
                    s['disclosure']['synthetic_voice']=False
                    s['metadata']['destinations'][0]['checks']['ai_disclosure']['uses_ai']=False
                self._assert_script_decision('FAIL' if probe in ('N03b','N05b') else 'HOLD')

    def test_heard_take_must_be_voice_in_actual_audio_closure_with_typed_generator(self):
        for probe in ('missing_generator','wrong_kind','outside_audio','single_take_distinct_from_final'):
            with self.subTest(probe=probe):
                b=self.fresh_join();s=self.contract
                if probe=='missing_generator':s['narration'].pop('generator')
                elif probe=='wrong_kind':b['sources'][0]['kind']='data'
                elif probe=='outside_audio':
                    self.generic_join(b);self.remove_take_rows(b,{b['sources'][0]['id']})
                    # Restore a fully licensed used voice row, connected only to video.
                    row=b['sources'][0];s['assets']['assets'].append(row)
                    ref=dict(path=s['narration']['takes'][0]['path'],sha256=row['sha256'])
                    s['inventory']['assets'].append(dict(id=row['id'],file=ref,dependencies=[]))
                    video=next(x for x in s['assets']['assets'] if x['id']=='video-asset')
                    video['dependencies']=video['dependencies']+[row['id']]
                    next(x for x in s['inventory']['assets'] if x['id']=='video-asset')['dependencies']=video['dependencies'][:]
                    video['creation']['upstream_dependencies']=video['dependencies'][:]
                    video['creation']['verification']['upstream_sha256'][row['id']]=row['sha256']
                else:
                    self.generic_join(b);s['narration']['takes']=s['narration']['takes'][:1]
                if 'narration' in b['master']['creation']:
                    repin_narration_assembly(s,b)
                self._assert_script_decision('HOLD','voice.licence')

    def test_all_rights_reviews_and_all_creation_reviews_require_independence(self):
        for name in ('commercial_authorization','public_domain_status','third_party_risk','exclusive_claims'):
            with self.subTest(review=name):
                self.contract=install_contract(self.title,self.meta,'channel_01')
                row=next(x for x in self.contract['assets']['assets'] if x['id']=='audio-asset')
                row['rights_reviews'][name]['by']='  '+self.contract['pub']['producer'].upper()+'  '
                self._assert_script_decision('HOLD','voice.licence','independent reviewer distinct from producer')
        for ident,gate in (('video-asset','assets.rights'),('audio-asset','voice.licence')):
            with self.subTest(creation=ident):
                b=self.fresh_join()
                row=next(x for x in self.contract['assets']['assets'] if x['id']==ident)
                row['creation']['verification']['by']=self.contract['pub']['producer']
                self._assert_script_decision('HOLD',gate,'independent reviewer distinct from producer')

    def test_missing_producer_or_untyped_rights_reviewer_cannot_establish_independence(self):
        self.contract['pub'].pop('producer')
        self._assert_script_decision('HOLD','voice.licence','independent reviewer distinct from producer')
        self.contract=install_contract(self.title,self.meta,'channel_01')
        row=next(x for x in self.contract['assets']['assets'] if x['id']=='audio-asset')
        row['rights_reviews']['commercial_authorization'].pop('kind')
        self._assert_script_decision('HOLD','voice.licence','reviewer type unvalidated')

    def test_legacy_single_model_output_and_explicit_human_recording_still_pass(self):
        self._assert_script_decision('PASS')
        s=self.contract
        for row in s['assets']['assets']:
            row.update(ai_generated=False,origin='human_authored')
            row.pop('generation',None);row.pop('generation_record',None)
        s['narration']['generator']={'kind':'human','performer':'EXPLICIT SYNTHETIC human performer'}
        s['disclosure'].update(synthetic_voice=False,synthetic_music_or_sound=False)
        s['metadata']['destinations'][0]['checks']['ai_disclosure']['uses_ai']=False
        self._assert_script_decision('PASS')

    def test_m04_producer_signed_music_basis_refuses_both_verifiers_and_export(self):
        from tests.test_release_origin import ReviewedMusicRealGateTests
        from eav import social
        case=ReviewedMusicRealGateTests('test_reviewed_basis_and_legacy_explicit_clause_both_pass_real_eleven_gates')
        case.setUp()
        class Frozen(datetime):
            @classmethod
            def now(cls,tz=None):return cls.fromtimestamp(NOW.timestamp(),tz or timezone.utc)
        try:
            for status in ('PASS','HOLD'):
                if status=='HOLD':
                    for name in ('commercial_authorization','third_party_risk','exclusive_claims'):
                        case.music_row['rights_reviews'][name]['by']=case.fixture['pub']['producer']
                case.fixture.save()
                doc=case.decide();self.assertEqual([g['id'] for g in doc['gates']],list(rg.GATES))
                self.assertEqual(doc['verdict'],status,[g for g in doc['gates'] if g['status']!='PASS'])
                path=rg.decision_path(case.root,case.sha)
                self.assertEqual(rg.verify_decision(path,case.film,repo_root=case.root,now=NOW)['ok'],status=='PASS')
                self.assertEqual(rg.verify_publication(path,case.film,case.meta,channel_id=case.channel,platform='youtube',repo_root=case.root,now=NOW)['ok'],status=='PASS')
                with patch.object(rg,'datetime',Frozen):
                    if status=='PASS':
                        self.assertEqual(social.manual_export(case.root,case.film,decision_path=path,metadata=case.meta,account_id=case.channel,platform='youtube')['status'],'READY_FOR_OWNER_RELEASE')
                    else:
                        self.assertEqual(next(g for g in doc['gates'] if g['id']=='music.licence')['status'],'HOLD')
                        with self.assertRaises(rg.Refused):social.manual_export(case.root,case.film,decision_path=path,metadata=case.meta,account_id=case.channel,platform='youtube')
        finally:case.doCleanups()


class CR5EvidenceContentTests(unittest.TestCase):
    """CR5-01 in the contract layer: a PASS review is refused when the record it cites says HOLD, or says nothing, about it.
    Synthetic records only; nothing here is a clearance. (Rebuilt for rules 6: the old fixtures cited records that held
    negative words or no title binding, which the gate now refuses.)"""
    ACTIVE = ["IN", "US", "GB", "SG", "PH", "TH"]
    DISTRIBUTION = [{"platform": "youtube", "scope": "WORLDWIDE", "territories": []},
                    {"platform": "instagram", "scope": "WORLDWIDE", "territories": []}]

    def setUp(self):
        from tests.test_releasegate import Title, clean_music_record, music_record, region_record
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.title = Title(self.tmp.name)
        self.music_record, self.clean_music_record, self.region_record = music_record, clean_music_record, region_record
        self.film = hashlib.sha256(b"master bytes").hexdigest()

    def autobind_off(self):
        """This class builds its own records: the fixture autobinder stays off for the test (started once, on first use)."""
        if not getattr(self, "_off", None):
            import sys
            self._off = mock.patch.object(sys.modules[__name__], "bind_reviews", lambda state: None)
            self._off.start()
            self.addCleanup(self._off.stop)

    def captured(self, run):
        """The subject a decision hands to evidence_refusals (what a registered review record must be bound to)."""
        self.autobind_off()
        seen, real = [], pc.evidence_refusals
        def spy(reader, refs, subject):
            seen.append(dict(subject))
            return real(reader, refs, subject)
        with mock.patch.object(pc, "evidence_refusals", spy):
            run()
        return seen[-1] if seen else None

    def nested(self, subject, evidence):
        """CR8-02: legacy records and notes count only inside a release-review record bound to the decision's subject."""
        reader = rg._Reader(self.title.root, self.title.repo)
        reader.title_id = "demo"
        ref = _autobound(reader, subject, evidence)
        return [ref] if ref else evidence

    def put(self, rel, doc):
        body = json.dumps(doc)
        self.title.write(rel, body)
        return {"path": rel, "sha256": hashlib.sha256(body.encode()).hexdigest()}

    def checker(self):
        self.autobind_off()
        reader = rg._Reader(self.title.root, self.title.repo)
        reader.title_id = "demo"                     # what rights/assets.json of the synthetic title declares
        reader.producer = "fixture-producer"
        chk = pc._Check(reader, self.film, self.ACTIVE, NOW)
        chk.cleared_script_sha = hashlib.sha256(b"The script.\n").hexdigest()      # set by script() before the assets run
        return chk

    def review(self, evidence):
        return {"status": "PASS", "by": "role-reviewer", "at": "2026-12-18T01:00:00Z", "open": [], "evidence": evidence}

    def check(self, evidence, scope=None, platforms=("youtube", "instagram"), nest=True):
        def run(ev):
            chk = self.checker()
            chk.scope({"scope": "WORLDWIDE", "territories": [], "basis": "assessment_coverage",
                       "platforms": list(platforms), "review": self.review(ev), **(scope or {})}, self.DISTRIBUTION, "score")
            return chk
        if nest:
            subject = self.captured(lambda: run(evidence))
            evidence = self.nested(subject, evidence) if subject else evidence
        return run(evidence).gates["regions.eligibility"]

    def clean_region(self, **more):
        doc = self.region_record("CAPTURED", "PASS", title_id="demo", script_sha=hashlib.sha256(b"The script.\n").hexdigest())
        doc.update(more)
        return doc

    def test_probe_h_worldwide_scope_review_citing_the_music_record_is_refused(self):
        gate = self.check([self.put("compliance/music.json", self.music_record())])
        self.assertEqual(gate["status"], "HOLD")
        self.assertTrue(any("PASS refused" in o for o in gate["open"]), gate["open"])

    def test_scope_review_citing_a_regional_record_needs_every_active_region_and_worldwide_clearance_to_say_pass(self):
        held = self.check([self.put("compliance/regions.json", self.region_record())])
        self.assertEqual(held["status"], "HOLD")
        self.assertEqual(self.check([self.put("compliance/regions.json", self.clean_region())])["status"], "PASS")
        record = self.clean_region()
        record["records"][0]["worldwide_social_distribution_clearance"] = "NOT_ESTABLISHED"
        self.assertEqual(self.check([self.put("compliance/regions.json", record)])["status"], "HOLD")
        partial = self.region_record("CAPTURED", "PASS", regions=self.ACTIVE[:2], title_id="demo",
                                     script_sha=hashlib.sha256(b"The script.\n").hexdigest())
        gate = self.check([self.put("compliance/regions.json", partial)])
        self.assertEqual(gate["status"], "HOLD")
        self.assertTrue(any("every active region" in o for o in gate["open"]), gate["open"])

    def test_scope_review_needs_a_registered_record_prose_alone_is_refused_and_unparseable_json_refuses(self):
        note = {"path": "rights/review.md", "sha256": hashlib.sha256(b"review").hexdigest()}
        gate = self.check([note], nest=False)
        self.assertEqual(gate["status"], "HOLD")                            # CR6-01(b): prose can never be the only support
        self.assertTrue(any("registered, hash-bound review record" in o for o in gate["open"]), gate["open"])
        region = self.put("compliance/regions.json", self.clean_region())
        self.assertEqual(self.check([region, note])["status"], "PASS")      # in addition to a registered record it is allowed
        self.title.write("compliance/broken.json", "{")
        gate = self.check([region, {"path": "compliance/broken.json", "sha256": hashlib.sha256(b"{").hexdigest()}])
        self.assertEqual(gate["status"], "HOLD")
        self.assertTrue(any("cannot be parsed" in o for o in gate["open"]), gate["open"])

    def test_the_four_rights_reviews_of_an_inventory_asset_are_read_against_the_music_record(self):
        subject = {"decision": "commercial_authorization", "asset": "score", "asset_sha256": hashlib.sha256(b"synthetic bytes of score").hexdigest(), "registered": True}
        def decide(record):
            chk = self.checker()
            ref = self.put("compliance/music.json", record)
            got = self.captured(lambda: self.checker().decision("music.licence", self.review([ref]), "score commercial_authorization", subject=subject))
            ev = self.nested(got, [ref])
            return chk, chk.decision("music.licence", self.review(ev), "score commercial_authorization", subject=subject)
        for record in (self.music_record(), self.clean_music_record(commercial_authorization="PASS_WITH_HOLDS")):
            chk, good = decide(record)
            self.assertFalse(good)
            self.assertEqual(chk.gates["music.licence"]["status"], "HOLD")
        chk, good = decide(self.clean_music_record())
        self.assertTrue(good, chk.gates["music.licence"]["open"])
        self.assertEqual(chk.gates["music.licence"]["open"], [])


class CR6ContractTests(CR5EvidenceContentTests):
    """CR6 in the contract layer, on the same synthetic records. Inherited tests are not re-run (see load_tests)."""

    def test_cr6_05_a_regional_record_without_this_titles_binding_is_refused(self):
        script = hashlib.sha256(b"The script.\n").hexdigest()
        for label, record in (("no binding at all", self.region_record("CAPTURED", "PASS", title_id=None)),
                              ("title only", self.region_record("CAPTURED", "PASS", title_id="demo")),
                              ("another title", self.region_record("CAPTURED", "PASS", title_id="other", script_sha=script)),
                              ("another script", self.region_record("CAPTURED", "PASS", title_id="demo", script_sha="f" * 64))):
            gate = self.check([self.put("compliance/regions.json", record)])
            self.assertEqual(gate["status"], "HOLD", label)
            self.assertTrue(any("bound to this title" in o or "title_id" in o or "script_sha256" in o for o in gate["open"]),
                            (label, gate["open"]))
        bound = self.region_record("CAPTURED", "PASS", title_id="demo", script_sha=script)
        self.assertEqual(self.check([self.put("compliance/regions.json", bound)])["status"], "PASS")
        bound_to_master = self.region_record("CAPTURED", "PASS", title_id="demo")
        bound_to_master["master_sha256"] = self.film
        self.assertEqual(self.check([self.put("compliance/regions.json", bound_to_master)])["status"], "PASS")

    def test_cr6_09_evidence_that_was_not_machine_checked_is_listed_also_on_pass(self):
        note = {"path": "rights/review.md", "sha256": hashlib.sha256(b"review").hexdigest()}
        region = self.put("compliance/regions.json", self.clean_region())
        def run(ev):
            chk = self.checker()
            chk.scope({"scope": "WORLDWIDE", "territories": [], "basis": "assessment_coverage", "platforms": ["youtube", "instagram"],
                       "review": self.review(ev)}, self.DISTRIBUTION, "score")
            return chk
        chk = run(self.nested(self.captured(lambda: run([region, note])), [region, note]))
        self.assertEqual(chk.gates["regions.eligibility"]["status"], "PASS")
        self.assertEqual(chk.gates["regions.eligibility"]["open"], [])
        self.assertNotIn("compliance/regions.json", chk.reader.unchecked)

    def test_cr6_01_a_pass_citing_a_record_with_a_negative_value_anywhere_is_refused(self):
        record = self.clean_region()
        record["records"][2]["note"] = {"deep": ["NOT_CLEARANCE"]}
        gate = self.check([self.put("compliance/regions.json", record)])
        self.assertEqual(gate["status"], "HOLD")
        self.assertTrue(any("/records[2]/note/deep[0]" in o for o in gate["open"]), gate["open"])

    def test_cr6_08_a_destination_that_requests_monetisation_refuses_an_asset_that_says_not_requested_or_not_eligible(self):
        for value in ("not_requested", "not_eligible"):
            s = build()
            for row in s["assets"]["assets"]:
                row["monetisation"] = {"youtube": value, "instagram": value}
            dest = s["metadata"]["destinations"][0]
            dest["monetization_requested"] = True
            dest["checks"]["monetization"].update(status="PASS", admitted=True, account_id=dest["account_id"], program="fixture-program")
            got = result(s)
            self.assertEqual(got["gates"]["assets.rights"]["status"], "HOLD", value)
            self.assertTrue(any("requests monetisation on youtube" in o for g in got["gates"].values() for o in g["open"]), value)
        s = build()                                                              # control: nothing requested, rows unchanged
        for row in s["assets"]["assets"]:
            row["monetisation"] = {"youtube": "not_requested", "instagram": "not_requested"}
        self.assertFalse(any("requests monetisation" in o for g in result(s)["gates"].values() for o in g["open"]))


class CR7ContractTests(CR5EvidenceContentTests):
    """CR7 (rules 7) in the contract layer: every PASS rests on a registered, hash-bound review record."""

    def evaluate(self, s):
        refresh(s)
        s["reader"].reset()
        return pc.evaluate(s["reader"], s["film"], ["IN", "US", "GB", "SG", "PH", "TH"], now=NOW)

    def opens(self, got):
        return [o for g in got["gates"].values() for o in g["open"]]

    def test_cr7_r2_a_contract_decision_that_cites_only_prose_is_refused_and_the_all_pass_control_passes(self):
        s = build()
        self.assertTrue(all(g["status"] == "PASS" for g in result(s)["gates"].values()), "the control reaches PASS")
        import sys
        for block in (lambda x: x["pub"]["editorial"]["science"], lambda x: x["pub"]["independent_review"],
                      lambda x: x["pub"]["policies"][0]["review"], lambda x: x["inventory"]["completeness_review"]):
            s = build()
            with mock.patch.object(sys.modules[__name__], "bind_reviews", lambda state: None):
                block(s)["evidence"] = [dict(s["evidence"])]
                got = self.evaluate(s)
            self.assertTrue(any(g["status"] != "PASS" for g in got["gates"].values()))
            self.assertTrue(any("no registered, hash-bound review record" in o for o in self.opens(got)), self.opens(got)[:3])

    def test_cr7_r3_a_registered_record_for_another_title_or_without_a_declared_title_id_is_refused(self):
        s = build()
        refresh(s)
        s["reader"].reset()
        s["reader"].title_id = None                                 # the title declares no id
        got = pc.evaluate(s["reader"], s["film"], ["IN", "US", "GB", "SG", "PH", "TH"], now=NOW)
        self.assertTrue(any("declares no id" in o for o in self.opens(got)), self.opens(got)[:3])
        self.assertTrue(any(g["status"] != "PASS" for g in got["gates"].values()))

    def test_cr7_r9_a_not_a_destination_content_id_entry_for_a_destination_is_refused(self):
        s = build()
        refresh(s)
        s["reader"].reset()
        s["reader"].cid_not_destination = {("score", "instagram")}          # instagram is not a destination of this fixture
        got = pc.evaluate(s["reader"], s["film"], ["IN", "US", "GB", "SG", "PH", "TH"], now=NOW)
        self.assertFalse(any("not applicable on" in o for o in self.opens(got)))
        s["reader"].reset()
        s["reader"].cid_not_destination = {("score", "youtube")}            # youtube is
        got = pc.evaluate(s["reader"], s["film"], ["IN", "US", "GB", "SG", "PH", "TH"], now=NOW)
        self.assertEqual(got["gates"]["music.licence"]["status"], "HOLD")
        self.assertTrue(any("not applicable on youtube" in o for o in self.opens(got)))

    def test_cr7_r8_a_requested_monetisation_needs_a_note_on_every_used_row(self):
        s = build()
        dest = s["metadata"]["destinations"][0]
        dest["monetization_requested"] = True
        dest["checks"]["monetization"].update(status="PASS", admitted=True, account_id=dest["account_id"], program="fixture-program")
        for row in s["assets"]["assets"]:
            row.pop("monetisation", None)
        got = self.evaluate(s)
        self.assertEqual(got["gates"]["assets.rights"]["status"], "HOLD")
        self.assertTrue(any("monetisation" in o for o in self.opens(got)))

    def test_cr7_the_review_schema_validator_refuses_each_malformed_record(self):
        from tests.test_releasegate import review_record
        s = build()
        r = s["reader"]
        r.now, r.relied, r.parsed, r.unchecked = NOW, {}, set(), []
        good = review_record("disclosure", "master", "a" * 64, title_id=r.root.name, evidence=[dict(s["evidence"])],
                             reviewer="role-reviewer", producer="fixture-producer")
        subject = {"decision": "disclosure", "master_sha256": "a" * 64, "by": "role-reviewer"}
        r.producer = "fixture-producer"
        self.assertEqual(pc.review_refusals(r, dict(good), subject), [])
        for label, doc in (("extra key", dict(good, extra=1)), ("missing key", {k: v for k, v in good.items() if k != "basis"}),
                           ("verdict", dict(good, verdict="PASS ")), ("kind", dict(good, subject={"kind": "x", "sha256": "a" * 64})),
                           ("short hash", dict(good, subject={"kind": "master", "sha256": "abc"})),
                           ("same role", dict(good, reviewer="Role-Producer", producer="role-producer ")),
                           ("name-like", dict(good, reviewer="A. Person")), ("item", dict(good, item="made-up"))):
            self.assertTrue(pc.review_refusals(r, doc, subject), label)


class CR8ContractTests(CR5EvidenceContentTests):
    """CR8 (rules 8) in the contract layer: one registered item per decision label; the declared producer binds."""

    def note(self):
        self.title.write("rights/review.md", "review")
        return {"path": "rights/review.md", "sha256": hashlib.sha256(b"review").hexdigest()}

    def test_cr8_01_a_record_made_for_one_decision_label_supports_no_other_decision(self):
        self.assertNotIn("publication_review", pc.ITEM_KIND)
        self.assertNotIn("script_review", pc.ITEM_KIND)
        self.assertEqual(pc.label_item("Editorial: Science"), pc.label_item("editorial science"))
        self.assertNotEqual(pc.label_item("editorial science"), pc.label_item("editorial hypothetical"))
        note = self.note()
        subject = self.captured(lambda: self.checker().decision("prove.verdict", self.review([note]), "editorial science"))
        self.assertEqual(subject["decision"], pc.label_item("editorial science"))
        refs = self.nested(subject, [note])
        chk = self.checker()
        self.assertTrue(chk.decision("prove.verdict", self.review(refs), "editorial science"), chk.gates["prove.verdict"]["open"])
        other = self.checker()
        self.assertFalse(other.decision("prove.verdict", self.review(refs), "editorial hypothetical"))
        self.assertIn("is for item", " ".join(other.gates["prove.verdict"]["open"]))

    def test_cr8_01_a_master_record_cannot_stand_for_a_script_decision(self):
        note = self.note()
        subject = self.captured(lambda: self.checker().decision("prove.verdict", self.review([note]), "editorial science"))
        refs = self.nested(subject, [note])
        chk = self.checker()
        chk.default_kind = "script"
        chk.cleared_script_sha = hashlib.sha256(b"The script.\n").hexdigest()
        self.assertFalse(chk.decision("prove.verdict", self.review(refs), "editorial science"))

    def test_cr8_04_the_contracts_producer_must_be_the_one_rights_assets_declares(self):
        s = build()
        self.assertTrue(all(g["status"] == "PASS" for g in result(s)["gates"].values()), "the control reaches PASS")
        s = build()
        s["pub"]["producer"] = "fixture-other-producer"
        got = result(s)
        self.assertTrue(any("producer" in o for g in got["gates"].values() for o in g["open"]))
        self.assertTrue(any(g["status"] != "PASS" for g in got["gates"].values()))
        s = build()
        s["reader"].producer = None                                  # the title declares no producer: unchecked, so HOLD
        got = result(s)
        self.assertTrue(any(g["status"] != "PASS" for g in got["gates"].values()))


class CR9HedgeTests(unittest.TestCase):
    """Rules 9, CR9-01/02: the hedge list covers word stems and conditional openers, and runs on cited evidence too."""
    HEDGED = ("once counsel confirms", "until counsel signs off", "on condition that the licensor agrees", "expected to clear",
              "likely cleared", "tentatively cleared", "preliminary view", "interim view", "in progress", "outstanding: licence",
              "to follow", "if the licensor agrees", "unconfirmed", "not confirmed", "uncleared", "awaits counsel",
              "requested, no reply", "applied for", "presumed public domain", "believed cleared", "should be fine", "TBA", "WIP",
              "unless the owner objects", "awaiting", "Awaiting counsel sign-off; subject to licence confirmation")
    HONEST = ("Read the script against the sources; every claim traced.", "Listened to the whole narration in one sitting.",
              "The licence page was read in full and matches the recorded hash.")

    def test_cr9_02_every_ordinary_qualifier_and_its_inflections_is_a_hedge(self):
        for text in self.HEDGED:
            with self.subTest(text):
                self.assertTrue(pc._hedged(text), text)
        for text in self.HONEST:
            with self.subTest(text):
                self.assertFalse(pc._hedged(text), text)
        self.assertFalse(pc._hedged(None))

    def test_cr9_01_tripwire_with_hedge_scans_every_string_of_cited_json(self):
        self.assertEqual(pc.tripwire({"note": "once counsel confirms"}), [])           # the plain scan is unchanged
        self.assertTrue(pc.tripwire({"note": "once counsel confirms"}, hedge=True))
        self.assertTrue(pc.tripwire({"a": [{"b": "expected to clear"}]}, hedge=True))
        self.assertFalse(pc.tripwire({"note": "Read the script against the sources."}, hedge=True))


def result_raw(s):
    """CR10-07, a fixture mode WITHOUT rebinding: write the documents exactly as they are (references, evidence and hashes are not
    refreshed), so a mutated field reaches the contract layer as an attacker or a corrupt file would leave it."""
    r = s['reader']
    for rel, key in (('rights/metadata.json', 'metadata'), ('rights/inventory.json', 'inventory'), ('rights/assets.json', 'assets'),
                     ('rights/script-clearance.json', 'script'), ('rights/disclosure.json', 'disclosure'),
                     ('rights/monitor-receipt.json', 'monitor'), ('rights/audio-extraction.json', 'audio_provenance'),
                     ('rights/publication-contract.json', 'pub')):
        r.put(rel, s[key])
    r.reset()
    return pc.evaluate(r, s['film'], ['IN', 'US', 'GB', 'SG', 'PH', 'TH'], now=NOW)


class CR10ContractTests(unittest.TestCase):
    """Rules 10, CR10-07: `kind` and `metadata_sha256` on decision blocks, and a no-rebinding fuzz of the contract layer."""

    def test_cr10_07_a_decision_block_with_an_unknown_kind_holds(self):
        s = build()
        self.assertTrue(all(g["status"] == "PASS" for g in result(s)["gates"].values()), "the control reaches PASS")
        for kind in ("person", "multimodal_model"):
            s = build()
            s["script"]["ownership"]["kind"] = kind
            self.assertEqual(result(s)["gates"]["script.ownership"]["status"], "PASS", kind)
        for kind in ("robot", "", None, 5, ["person"], {"a": 1}, "Person", "listener"):
            with self.subTest(kind=kind):
                s = build()
                s["script"]["ownership"]["kind"] = kind
                got = result(s)["gates"]["script.ownership"]
                self.assertEqual(got["status"], "HOLD")
                self.assertTrue(any("kind is not one of" in o for o in got["open"]))

    def test_cr10_07_the_final_review_metadata_sha256_is_null_or_the_metadata_records_own(self):
        s = build()
        self.assertTrue(all(g["status"] == "PASS" for g in result(s)["gates"].values()))
        s = build()
        s["pub"]["independent_review"]["metadata_sha256"] = "f" * 64
        got = result(s)
        self.assertTrue(any("metadata_sha256" in o for g in got["gates"].values() for o in g["open"]))
        s = build()
        s["pub"]["independent_review"]["metadata_sha256"] = result(s)["publication"]["metadata_record_sha256"]
        self.assertTrue(all(g["status"] == "PASS" for g in result(s)["gates"].values()))

    def test_cr10_07_the_contract_layer_never_raises_on_mutated_references_and_evidence(self):
        import random
        rng = random.Random(10)
        pool = [None, "", 0, -1, 10 ** 30, True, [], {}, "HOLD", "x" * 5000, 1.5, float('nan'), [None], {"a": {}},
                "../../etc/passwd", "a" * 64, {"path": "rights/review.md", "sha256": "0" * 64}, [[[[]]]], "\u202eHOLD"]
        deep = []
        for _ in range(70):
            deep = [deep]
        pool.append(deep)
        keys = ('metadata', 'inventory', 'assets', 'script', 'disclosure', 'monitor', 'audio_provenance', 'pub')

        def paths(node, here=()):
            out = [here]
            if isinstance(node, dict):
                for k, v in node.items():
                    out += paths(v, here + (k,))
            elif isinstance(node, list):
                for i, v in enumerate(node):
                    out += paths(v, here + (i,))
            return out

        failures, runs = [], 0
        for n in range(200):
            s = build()
            top = keys[n % len(keys)]
            options = [p for p in paths(s[top]) if p]
            where = options[rng.randrange(len(options))]
            parent = s[top]
            for step in where[:-1]:
                parent = parent[step]
            if rng.random() < 0.15 and isinstance(parent, dict):
                del parent[where[-1]]
            else:
                parent[where[-1]] = rng.choice(pool)
            try:
                got = result_raw(s)
                runs += 1
                self.assertEqual(sorted(got["gates"]), sorted(rg.GATES))
            except Exception as exc:                                    # noqa: BLE001 - this is what the fuzz counts
                failures.append((top, where, type(exc).__name__, str(exc)[:80]))
        self.assertEqual(failures, [], failures[:5])
        self.assertEqual(runs, 200)


class RC10ContractTests(unittest.TestCase):
    """Rules 11: RC10-02 (a registered field name is exempt only as a key of a known schema) and RC10-03 (ISO territories)."""

    def test_rc10_02_a_field_name_in_a_value_is_read_as_words(self):
        for text in ("cleared valid_until counsel signs", "cleared, next_due: counsel sign-off", "cleared expected_by counsel",
                     "the entitlement carries valid_until", "cleared once_counsel_signs", "subject_to_counsel"):
            with self.subTest(text):
                self.assertTrue(pc._hedged(text), text)
                self.assertTrue(pc.tripwire({"known": text}, hedge=True), text)
        self.assertFalse(pc._hedged("The licence page was read in full and matches the recorded hash."))

    def test_rc10_02_keys_of_an_unknown_schema_or_unregistered_keys_are_read_as_words(self):
        for doc in ({"subject_to_counsel": True}, {"expected_by": "counsel", "note": "cleared expected_by counsel"},
                    {"valid_until": "2027-01-01T00:00Z"}, {"schema": "other/1", "next_due": "x"},
                    {"a": [{"pending_review": 1}]}):
            with self.subTest(doc):
                self.assertTrue(pc.tripwire(doc, hedge=True), doc)
        self.assertEqual(pc.tripwire({"subject_to_counsel": True}), [])            # the plain scan (no hedge) is unchanged

    def test_rc10_02_a_registered_field_name_as_a_key_of_a_known_schema_is_accepted(self):
        record = {"schema": pc.REVIEW_SCHEMA, "reviewed_at": "2026-12-19T00:00Z", "valid_until": "2027-01-01T00:00Z",
                  "source_url": "https://example.org/x", "basis": "Read the page."}
        self.assertEqual(pc.tripwire(record, hedge=True), [])
        self.assertTrue(pc.tripwire(dict(record, subject_to_counsel=True), hedge=True))      # not a registered name
        self.assertTrue(pc.tripwire(dict(record, basis="cleared valid_until counsel signs"), hedge=True))   # in a value

    def test_rc10_03_the_region_list_is_the_249_assigned_iso_codes(self):
        self.assertEqual(len(pc.ISO_3166_ALPHA2), 249)
        self.assertTrue(all(len(c) == 2 and c.isupper() for c in pc.ISO_3166_ALPHA2))
        for code in ("IN", "US", "GB", "SG", "PH", "TH", "BR", "MY", "ID", "AE", "CN"):
            with self.subTest(code):
                self.assertIn(code, pc.ISO_3166_ALPHA2)
                self.assertTrue(pc.REGION.fullmatch(code))
        for code in ("UK", "ZZ", "XK", "EU", "AA", "in", "I", "IND", "", "I1", " IN", "IN\n"):
            with self.subTest(code):
                self.assertFalse(pc.REGION.fullmatch(code), code)

    def test_rc10_03_scope_territories_and_destination_regions_refuse_an_unassigned_code(self):
        need = (["IN"], ["commercial"])
        self.assertEqual(pc.scope_refusals({"territories": ["IN", "US"], "uses": ["commercial"]}, need), [])
        for terr in (["UK"], ["IN", "ZZ"], ["XK"], ["EU", "IN"]):
            with self.subTest(terr):
                got = pc.scope_refusals({"territories": terr, "uses": ["commercial"]}, need)
                self.assertTrue(any("ISO 3166-1 alpha-2" in g for g in got), got)
        self.assertTrue(pc._Check.regions(["IN", "US"]))
        self.assertFalse(pc._Check.regions(["IN", "UK"]))

    # --- rules 12 -----------------------------------------------------------------------------------------------------------
    def test_rc11_02_case_changes_and_digit_joins_are_word_boundaries_in_values_and_keys(self):
        for text in ("cleared subjectToCounsel", "cleared ifApproved", "cleared clearedIfApproved", "cleared untilSignoff",
                     "cleared onceSigned", "cleared subject2counsel", "cleared nextDue counsel", "cleared SubjectToCounsel",
                     "cleared AwaitingReview"):
            with self.subTest(text):
                self.assertTrue(pc._hedged(text), text)
                self.assertTrue(pc.tripwire({"note": text}, hedge=True))
        for doc in ({"subjectToCounsel": True}, {"clearedIfApproved": True}, {"subject2counsel": 1}):
            with self.subTest(doc):
                self.assertTrue(pc.tripwire(doc, hedge=True), doc)
        for text in ("Read the HTTPResponse headers", "The sha256 of the page matches", "Checked 2026-12-18", "Take2 of the narration"):
            with self.subTest(text):
                self.assertFalse(pc._hedged(text), text)
        self.assertEqual(pc._tokens("subjectToCounsel"), ["subjecttocounsel"])          # the slug of a label is unchanged
        self.assertEqual(pc._tokens("HTTPResponse2x", words=True), ["http", "response", "to", "x"])

    def test_rc11_04_the_bare_word_due_is_not_a_hedge_but_a_due_date_is(self):
        self.assertEqual(len(pc.HEDGES), 24)
        self.assertNotIn("due", pc.HEDGES)
        for text in ("Cleared after due diligence of the licence page.", "No fee is due under the licence.",
                     "The page was read with due care.", "Royalties due: none.", "Cleared; the credit is due to NASA as the page requires."):
            with self.subTest(text):
                self.assertFalse(pc._hedged(text), text)
        for text in ("cleared, next_due: counsel sign-off", "next due Friday", "due by Friday", "due on 5 January", "the due date is open",
                     "falls due next month", "the review is due to be signed", "cleared NextDue", "cleared due_by_friday"):
            with self.subTest(text):
                self.assertTrue(pc._hedged(text), text)

    def test_rc11_05_a_destination_or_rights_territory_that_is_not_iso_is_a_named_hold(self):
        s = build()
        s["metadata"]["destinations"][0]["distribution"].update(scope="RESTRICTED", territories=["XK"])
        got = result(s)["gates"]["regions.eligibility"]
        self.assertEqual(got["status"], "HOLD")
        self.assertTrue(any("XK is not an assigned ISO 3166-1 alpha-2 code" in o for o in got["open"]), got["open"])
        s = build()
        s["script"]["rights_scope"].update(scope="LIMITED", basis="licence_limit", territories=["IN", "UK"])
        got = result(s)
        self.assertTrue(any("UK is not an assigned ISO 3166-1 alpha-2 code" in o for g in got["gates"].values() for o in g["open"]))

    def test_rc12_06_a_territory_of_the_wrong_type_is_a_named_hold_not_a_caught_exception(self):
        for bad in ([["IN"]], [{"a": 1}], ["IN", 7], "IN"):
            with self.subTest(bad=bad):
                s = build()
                s["metadata"]["destinations"][0]["distribution"].update(scope="RESTRICTED", territories=bad)
                got = result(s)
                gate = got["gates"]["regions.eligibility"]
                self.assertEqual(gate["status"], "HOLD")
                self.assertTrue(any("destination territory" in o for o in gate["open"]), gate["open"])
                text = json.dumps(got, default=str)
                self.assertNotIn("TypeError", text)
                self.assertNotIn("unhashable", text)


PANEL_MODEL = 'gemini-3.8-flash'
PANEL_ASKS = {'video': {'k2': 'SYNTHETIC: is it free of blanks?', 'n9': 'SYNTHETIC: is the culture shown with respect?'},
              'audio': {'w1': 'SYNTHETIC: are the words exact?', 'j1': 'SYNTHETIC: are there audible joins?'}}
PANEL_GOOD = {'k2': 'yes', 'n9': 'yes', 'w1': 'yes', 'j1': 'no'}
PANEL_RUBRIC = 'skills/earnalism-audiovisual/references/ai-review-rubric.json'


class PanelClock(datetime):
    """The panel's offline reviews run at NOW, the day the rest of this file decides on, so the shipped price read they
    reserve on is always one still in date. That an expired price is refused is pinned here
    (test_a_panel_review_after_the_price_read_expired_is_refused) and in test_provider_spend."""
    @classmethod
    def now(cls, tz=None):
        return cls.fromtimestamp(NOW.timestamp(), tz or timezone.utc)


def panel_review(s, role, name, *, asks=None, answers=None, findings=(), tone=440):
    """One offline gemini-review run (fake transport) of a 2 s synthetic file in gemini/<name>/."""
    import subprocess
    from eav import gemini_review as gr, provider_spend as ps
    r = s['reader']
    asks = PANEL_ASKS[role] if asks is None else asks
    answers = {q: PANEL_GOOD.get(q, 'yes') for q in asks} if answers is None else answers
    media, mime = ('clip.mp4', 'video/mp4') if role == 'video' else ('take.wav', 'audio/wav')
    folder = r.root / 'gemini' / name
    folder.mkdir(parents=True, exist_ok=True)
    source = ['-f', 'lavfi', '-i', 'color=c=0x%06x:s=64x64:d=2' % tone] if role == 'video' else ['-f', 'lavfi', '-i', 'sine=f=%d:d=2' % tone]
    subprocess.run(['ffmpeg', '-v', 'error', '-nostdin', '-y', *source, str(folder / media)], check=True)
    digest = hashlib.sha256((folder / media).read_bytes()).hexdigest()
    review_id = 'rv-panel-' + name
    (folder / 'packet.json').write_text(json.dumps({'schema': gr.PACKET_SCHEMA, 'review_id': review_id, 'kind': 'media',
        'title': 'SYNTHETIC', 'candidate': {'path': media, 'sha256': digest, 'role': role, 'mime_type': mime},
        'sources': [], 'checklist': [{'id': q, 'ask': a} for q, a in asks.items()]}), encoding='utf-8')
    answer = {'findings': [{'check_id': q, 'severity': sev, 'locator': '1 s', 'observation': 'SYNTHETIC'} for q, sev in findings],
              'answers': [{'id': q, 'answer': answers[q], 'note': ''} for q in asks], 'injection_suspected': False}
    reply = json.dumps({'candidates': [{'content': {'role': 'model', 'parts': [{'text': json.dumps(answer)}]},
                                        'finishReason': 'STOP'}], 'modelVersion': PANEL_MODEL,
                        'usageMetadata': {'promptTokenCount': 9, 'candidatesTokenCount': 9, 'totalTokenCount': 18,
                                          'promptTokensDetails': [{'modality': 'TEXT', 'tokenCount': 9}]}}).encode()
    ledger = r.root / 'docs/media-studio/spend/provider-ledger.jsonl'
    with patch.object(gr, 'TRANSPORT', lambda *a: (200, reply)), patch.object(gr, 'datetime', PanelClock), \
            patch.object(ps, 'datetime', PanelClock):
        code, doc, lines = gr.run(folder / 'packet.json', folder / 'result', model=PANEL_MODEL, ledger=ledger,
                                  policy_path=r.path('skills/earnalism-audiovisual/references/provider-spend-policy.json'),
                                  readiness=ledger.parent / 'gemini-readiness.json', capability_control=True)
    assert doc and doc['status'] == 'ok', (code, lines)
    path = 'gemini/%s/result/result.json' % name
    return ({'result': {'path': path, 'sha256': hashlib.sha256((r.root / path).read_bytes()).hexdigest()}},
            {'review_id': review_id, 'media': media, 'sha256': digest, 'span_s': [0.0, 2.0]})


def build_record(s, path, packets, film=None):
    return s['reader'].put(path, {'schema': 'fixture.gemini-review-build/1', 'master_sha256': film or s['film'],
                                  'master_duration_s': 2.0, 'packets': packets})


def install_panel(s, video=None, audio=None):
    """Synthetic AI review panel: offline reviews on a synthetic policy, rubric, ledger, controls and measurements."""
    from eav import provider_spend as ps
    r, film = s['reader'], s['film']
    skill = Path(__file__).resolve().parents[2]
    policy = json.loads((skill / 'references/provider-spend-policy.json').read_text(encoding='utf-8'))
    gemini = policy['providers']['gemini']
    gemini.pop('release_reserve_usd', None)
    rv = gemini['review']
    controls = r.put('docs/fixture-controls.json', {'model': PANEL_MODEL, 'note': 'SYNTHETIC controls'})
    rv['models'][PANEL_MODEL]['capability'] = {m: {'status': 'validated', 'relied_on_for': [q], 'record': controls['path'],
                                                   'record_sha256': controls['sha256']} for m, q in (('video', 'k2'), ('audio', 'w1'))}
    rv['capability_gate'] = {'enforced': True}
    policy_ref = r.put('skills/earnalism-audiovisual/references/provider-spend-policy.json', policy)
    r.put(PANEL_RUBRIC, {'schema': 'eav.ai-review-rubric/1', 'questions': [
        {'modality': m, 'id': q, 'favourable': PANEL_GOOD[q], 'ask_sha256': hashlib.sha256(a.encode()).hexdigest()}
        for m, asks in PANEL_ASKS.items() for q, a in asks.items()]})
    ledger = r.root / 'docs/media-studio/spend/provider-ledger.jsonl'
    ledger.parent.mkdir(parents=True, exist_ok=True)
    (ledger.parent / 'gemini-readiness.json').write_text(json.dumps({'provider': 'gemini', 'checks': [
        {'check': c, 'ok': True, 'http_status': 200, 'model': 'gemini-3.1-flash-lite', 'date': '2026-12-16T10:00Z'}
        for c in ('models.list', 'text_smoke')]}), encoding='utf-8')
    got = ps.record_month(ledger, ps.load_policy(r.path(policy_ref['path'])), provider='gemini', project='earnalism',
                          month=NOW.strftime('%Y-%m'), baseline_usd='0', read_at='2026-12-16T10:00Z', source='SYNTHETIC')
    assert got['ok'], got
    r.put('docs/media-studio/OWNER_AMENDMENTS_20261223.md', ('## CC. SYNTHETIC copy\n' + pc.PANEL_SENTENCE + '\n').encode())
    checks, packets = [], []
    for role, extra in (('video', video), ('audio', audio)):
        check, packet = panel_review(s, role, role, **(extra or {}))
        checks.append(check)
        packets.append(packet)
    build_ref = build_record(s, 'gemini/build-meta.json', packets)
    for check in checks:
        check['build'] = dict(build_ref)
    report = r.put('fixture/check-report.json', {'all_pass': True, 'sha256': film})
    measured = r.put('fixture/measurements.json', {'schema': 'eav.master-measurements/1', 'film_sha256': film, 'result': 'PASS',
        'checks': [{'id': 'fixture-loudness', 'result': 'PASS'}], 'sources': [report]})
    panel = dict(kind=pc.PANEL_KIND, by='fixture-ai-panel', owner_direction='CC+CT', model_checks=checks,
                 measurements=measured, not_judged=['SYNTHETIC: nobody judged hearing in this language'])
    p = s['pub']
    for block in [s['inventory']['completeness_review'], p['independent_review'], *p['context'].values()]:
        block.update(deepcopy(panel))
    p['independent_review']['coverage'] = {
        'video': {'method': 'sampled_analysis', 'duration_s': 2.0, 'sampling': 'SYNTHETIC about one frame a second',
                  'uninspected': ['SYNTHETIC frames between samples']},
        'audio': {'method': 'full_audio_analysis', 'duration_s': 2.0, 'observed_s': 2.0}}
    s['packets'] = packets
    return s


class AIReviewPanelTests(unittest.TestCase):
    def state(self, **extra):
        return install_panel(build(), **extra)

    def test_a_panel_review_after_the_price_read_expired_is_refused(self):
        s = self.state()
        path = s['reader'].path('skills/earnalism-audiovisual/references/provider-spend-policy.json')
        policy = json.loads(path.read_text(encoding='utf-8'))
        policy['providers']['gemini']['models'][PANEL_MODEL]['price_read']['valid_through'] = '2026-12-17'   # NOW is the 18th
        path.write_text(json.dumps(policy), encoding='utf-8')
        with self.assertRaisesRegex(AssertionError, 'the price read expired after 2026-12-17'):
            panel_review(s, 'video', 'expired')

    def held(self, state, words, gate='prove.verdict'):
        got = result(state)['gates'][gate]
        self.assertEqual(got['status'], 'HOLD', got)
        self.assertTrue(any(words in o for o in got['open']), got['open'])

    def blocks(self, state):
        p = state['pub']
        return [state['inventory']['completeness_review'], p['independent_review'], *p['context'].values()]

    def every(self, state, field, value):
        for block in self.blocks(state):
            block[field] = value

    def test_panel_accepted_for_context_inventory_and_final_review(self):
        s = self.state()
        got = result(s)
        self.assertEqual({k: v['open'] for k, v in got['gates'].items() if v['status'] != 'PASS'}, {})
        for name in ('gemini/video/result/response.json', 'gemini/video/packet.json', 'gemini/video/clip.mp4',
                     'gemini/audio/take.wav', PANEL_RUBRIC, '@repo/docs/media-studio/spend/provider-ledger.jsonl',
                     '@repo/docs/media-studio/spend/gemini-review-identities.jsonl'):
            name = name if name.startswith('@repo/') or name != PANEL_RUBRIC else '@repo/' + name
            self.assertIn(name, got['evidence_sha256'])

    def test_spend_ledgers_are_bound_but_are_no_gate_wording(self):
        s = self.state()
        got = result(s)
        gates = [{'id': g, 'status': v['status'], 'open': list(v['open'])} for g, v in got['gates'].items()]
        wording = rg._wording_list(s['reader'].real, gates)
        for name in ('provider-ledger.jsonl', 'gemini-review-identities.jsonl'):
            self.assertIn('@repo/docs/media-studio/spend/' + name, got['evidence_sha256'])
            self.assertNotIn('@repo/docs/media-studio/spend/' + name, wording['files'])
        self.assertFalse([o for g in gates for o in g['open'] if 'live log' in o or 'gemini' in o])

    def test_missing_model_check_is_refused(self):
        s = self.state()
        self.every(s, 'model_checks', s['pub']['independent_review']['model_checks'][:1])
        self.held(s, 'one video and one audio model check')

    def test_unbound_model_check_is_refused(self):
        s = self.state()
        for block in self.blocks(s):
            block['model_checks'][0].pop('build')
        self.held(s, 'model check 0 build record: no hash-bound file reference')
        s = self.state()
        other = build_record(s, 'gemini/other/build-meta.json', s['packets'], film='f' * 64)
        for block in self.blocks(s):
            block['model_checks'][1]['build'] = other
        self.held(s, 'cannot be bound to this film')

    def test_edited_result_and_unvalidated_model_are_refused(self):
        s = self.state()
        path = 'gemini/video/result/result.json'
        doc = json.loads(s['reader'].files[path]); doc['items']['answers'][0]['note'] = 'edited'
        ref = s['reader'].put(path, doc)
        for block in self.blocks(s):
            block['model_checks'][0]['result'] = ref
        self.held(s, 'result does not hold')
        s = self.state()
        path = 'skills/earnalism-audiovisual/references/provider-spend-policy.json'
        policy = json.loads(s['reader'].files[path])
        del policy['providers']['gemini']['review']['models'][PANEL_MODEL]['capability']['audio']
        s['reader'].put(path, policy)
        self.held(s, 'does not record this model as validated for audio')

    def test_unfavourable_answer_outside_the_relied_checks_is_refused(self):
        self.held(self.state(video={'answers': {'k2': 'yes', 'n9': 'no'}}), 'question n9 answered no')
        self.held(self.state(audio={'answers': {'w1': 'yes', 'j1': 'yes'}}), 'question j1 answered yes')
        self.held(self.state(video={'answers': {'k2': 'yes', 'n9': 'unclear'}}), 'question n9 answered unclear')
        self.held(self.state(video={'asks': dict(PANEL_ASKS['video'], q7='SYNTHETIC: new question?')}), 'q7 is not in the committed rubric')

    def test_medium_finding_is_refused(self):
        self.held(self.state(video={'findings': [('n9', 'medium')]}), 'medium or high finding')

    def test_reworded_question_is_refused(self):
        self.held(self.state(video={'asks': {'k2': 'Is the sky ever blue?'}}), 'k2 is not in the committed rubric with this wording')

    def test_measurements_need_a_known_schema_and_a_pass(self):
        s = self.state()
        good = json.loads(s['reader'].files['fixture/measurements.json'])
        failing = s['reader'].put('fixture/failing-report.json', {'all_pass': False})
        for n, bad in enumerate(({'film_sha256': s['film']}, dict(good, result='FAIL'), dict(good, ok=False),
                                 dict(good, schema='other/1'), dict(good, checks=[{'id': 'x', 'result': 'FAIL'}]),
                                 dict(good, sources=[]), dict(good, sources=[failing]), dict(good, film_sha256='f' * 64))):
            with self.subTest(bad=n):
                self.every(s, 'measurements', s['reader'].put('fixture/bad-%d.json' % n, bad))
                self.held(s, 'measurements are not a passing')

    def test_no_edited_to_yes_and_rehashed_is_refused(self):
        from eav import gemini_review as gr
        s = self.state(video={'answers': {'k2': 'no', 'n9': 'yes'}})
        r, base = s['reader'], 'gemini/video/result/'
        resp = json.loads(r.files[base + 'response.json'])
        text = json.loads(resp['text']); text['answers'][0]['answer'] = 'yes'
        resp['text'] = json.dumps(text)
        resp_ref = r.put(base + 'response.json', resp)
        doc = json.loads(r.files[base + 'result.json'])
        derived = gr.derive(gr.load_packet(r.path('gemini/video/packet.json'), gr.review_policy(gr.ps.load_policy(
            r.path('skills/earnalism-audiovisual/references/provider-spend-policy.json')))), resp['text'])
        doc.update(items=derived['items'], counts=derived['counts'], response_sha256=resp_ref['sha256'])
        doc['result_sha256'] = gr._sha(gr.canonical({k: v for k, v in doc.items() if k != 'result_sha256'}))
        ref = r.put(base + 'result.json', doc)
        for block in self.blocks(s):
            block['model_checks'][0]['result'] = ref
        self.held(s, 'differs from the one the provider ledger recorded')

    def test_clips_must_cover_the_whole_film(self):
        for span in ([0.0, 1.0], [1.0, 2.0], None):
            with self.subTest(span=span):
                s = self.state()
                packets = deepcopy(s['packets'])
                packets[0]['span_s'] = span
                ref = build_record(s, 'gemini/short/build-meta.json', packets)
                for block in self.blocks(s):
                    block['model_checks'][0]['build'] = ref
                    block['model_checks'][1]['build'] = ref
                self.held(s, 'span' if span is None else 'do not cover the whole film')
        s = self.state()                                 # a 2 s file cannot stand for a 900 s film
        s['pub']['package']['video']['duration_s'] = 900.0
        ref = s['reader'].put('gemini/long/build-meta.json', {'schema': 'fixture.gemini-review-build/1', 'master_sha256': s['film'],
            'master_duration_s': 900.0, 'packets': [dict(p, span_s=[0.0, 900.0]) for p in s['packets']]})
        for block in self.blocks(s):
            for check in block['model_checks']:
                check['build'] = ref
        self.held(s, 'long enough for')

    def test_unlisted_failed_review_of_the_same_film_is_refused(self):
        s = self.state()
        _, packet = panel_review(s, 'video', 'earlier', answers={'k2': 'no', 'n9': 'yes'}, tone=0x202020)
        build_record(s, 'gemini/earlier/build-meta.json', [packet])
        self.held(s, 'an unlisted review of this film')

    def test_any_human_only_mark_bars_the_panel(self):
        for contract in ({'requirements': [{'human_only': True}]}, {'requirements': [], 'human_only_review': 'true'},
                         {'requirements': [], 'review_requirements': {'human_only': 1}}):
            with self.subTest(contract=contract):
                s = self.state()
                s['pub']['acceptance_contract'] = s['reader'].put('prove/fixture-contract.json',
                    dict(contract, schema='eav.prove-contract/1'))
                self.held(s, 'existing contract requires a person')

    def test_asset_rights_decision_refuses_the_panel(self):
        s = self.state()
        row = s['assets']['assets'][0]
        panel = {k: s['pub']['independent_review'][k] for k in ('kind', 'by', 'owner_direction', 'model_checks', 'measurements', 'not_judged')}
        row['rights_reviews']['third_party_risk'].update(deepcopy(panel))
        self.held(s, 'reviewer type unvalidated', 'assets.rights')

    def test_creation_verification_refuses_the_panel(self):
        s = self.state()
        row = next(a for a in s['assets']['assets'] if a['id'] == 'video-asset')
        row['creation']['verification'].update(kind=pc.PANEL_KIND)
        got = result(s)['gates']
        self.assertTrue(any('creation verification' in o and 'reviewer type unvalidated' in o
                            for g in got.values() for o in g['open']), got)

    def test_empty_not_judged_is_refused(self):
        s = self.state()
        self.every(s, 'not_judged', [])
        self.held(s, 'not_judged')

    def test_producer_as_reviewer_is_refused(self):
        s = self.state()
        self.every(s, 'by', s['pub']['producer'])
        self.held(s, 'independent reviewer distinct from producer required')

    def test_missing_direction_and_playback_claim_are_refused(self):
        s = self.state()
        s['reader'].put('docs/media-studio/OWNER_AMENDMENTS_20261223.md', b'no such sentence')
        self.held(s, 'CC sentence')
        s = self.state()
        s['pub']['independent_review']['coverage']['video'] = {'method': 'full_video_analysis', 'duration_s': 2.0, 'observed_s': 2.0}
        self.held(s, 'no playback claim')


def load_tests(loader, tests, pattern):
    """CR6ContractTests inherits the helpers of CR5EvidenceContentTests; only its own tests are added to the run."""
    suite = unittest.TestSuite()
    for name, case in ((n, c) for n, c in globals().items() if isinstance(c, type) and issubclass(c, unittest.TestCase)):
        if name in ("CR6ContractTests", "CR7ContractTests", "CR8ContractTests"):
            prefix = {"CR6ContractTests": "test_cr6", "CR7ContractTests": "test_cr7", "CR8ContractTests": "test_cr8"}[name]
            suite.addTests(loader.loadTestsFromNames([t for t in loader.getTestCaseNames(case) if t.startswith(prefix)], case))
        else:
            suite.addTests(loader.loadTestsFromTestCase(case))
    return suite


if __name__ == '__main__':
    unittest.main()
