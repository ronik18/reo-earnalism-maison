"""Mechanical comparison of contract v4 (frozen) and the v5 draft of earth-stops: every scorecard figure, gate, budget figure,
rejection criterion and requirement row, printed as `equal` or `NOT EQUAL`. Reads only; writes nothing. Run from the repository root.
   python3 -B production/audiovisual/earth-stops/prove/compare_contract_v4_v5.py [--old PATH] [--new PATH]
Exit 0 when (a) scorecard, gates, budget and rejection criteria are equal, (b) no requirement row is added, removed, moved or
changed in id, area, kind or mandatory, and (c) every `threshold`, `procedure` and `text` is either character-for-character
equal or differs only in the script binding named in BINDING below (the script's version, its checker, the date, word count and
class counts of its recorded count, and the ledger rows R-A5 lists), and (d) scene items differ only at the places named in SCENES
below. Anything else is printed as NOT EQUAL and the exit code is 1.
This file does not import the maker: the binding it allows is written out here so a reader can check it against the output."""
import difflib, json, sys
P = 'production/audiovisual/earth-stops/prove/'
old_path = sys.argv[sys.argv.index('--old') + 1] if '--old' in sys.argv else P + 'contract-v4.json'
new_path = sys.argv[sys.argv.index('--new') + 1] if '--new' in sys.argv else P + 'contract-v5.json'
old, new = json.load(open(old_path, encoding='utf-8')), json.load(open(new_path, encoding='utf-8'))
# The only differences allowed inside a requirement field: new wording -> old wording, applied to the new text before comparing.
BINDING = [('check-script-v7.7.py', 'check-script-v7.5.py'), ('script-v7.7.md', 'script-v7.5.md'), ('script v7.7', 'script v7.5'),
           ('for v7.7 on 22 December 2026', 'for v7.5 on 18 December 2026'), ('1,362 spoken words', '1,359 spoken words'),
           ('(S 16, D 23, P 12, M 2)', '(S 17, D 22, P 12, M 2)'),   # the day-length sentence is derived (D)
           ('F-17.4, F-17.5, F-17.6, P-04, F-18.3, F-18.4, F-43, F-19.2, F-19.3, F-34, F-20.2, F-20.5',
            'F-17.4, F-17.5, F-17.6, P-04, F-18.3, F-18.4, F-18.5, F-19.2, F-19.3, F-34, F-20.2, F-20.5')]
# The only scene items allowed to differ: (scene, list) -> (items changed in place, items added at the end).
SCENES = {('es01', 'must_show'): ([6], 0), ('es02', 'must_show'): ([0, 4], 0), ('es09', 'must_show'): ([1], 0),
          ('es09', 'must_not_show'): ([3], 0), ('es14', 'must_show'): ([1, 5], 0), ('es14', 'must_not_show'): ([], 1),
          ('es15', 'must_show'): ([3], 0), ('es15', 'must_not_show'): ([5], 0)}
# Of those, the ones whose authority is owner section AN (22 December 2026), not sections X or AI.
APPROVED_AN = [('es01', 'must_show', 6), ('es02', 'must_show', 0), ('es02', 'must_show', 4), ('es14', 'must_show', 5),
            ('es15', 'must_show', 3), ('es15', 'must_not_show', 5)]
bad = []


def say(what, same, extra=''):
    print(('equal      ' if same else 'NOT EQUAL  ') + what + extra)
    if not same:
        bad.append(what)


def unbind(s):
    for a, b in BINDING:
        s = s.replace(a, b)
    return s


def words(a, b):
    """The words taken out of `a` and put into `b`, by a word-level diff."""
    out, into = [], []
    for line in difflib.ndiff(a.split(), b.split()):
        if line.startswith('- '):
            out.append(line[2:])
        elif line.startswith('+ '):
            into.append(line[2:])
    return out, into


print('old:', old_path, '(version %s, frozen %s)' % (old.get('version'), bool(old.get('frozen'))))
print('new:', new_path, '(version %s, frozen %s)' % (new.get('version'), bool(new.get('frozen'))))
print('\n-- scorecard')
say('scorecard.threshold (%s)' % old['scorecard']['threshold'], old['scorecard']['threshold'] == new['scorecard']['threshold'])
say('scorecard.dimension_floor_pct (%s)' % old['scorecard'].get('dimension_floor_pct'),
    old['scorecard'].get('dimension_floor_pct') == new['scorecard'].get('dimension_floor_pct'))
od, nd = old['scorecard']['dimensions'], new['scorecard']['dimensions']
say('scorecard.dimensions: ids and order', [d['id'] for d in od] == [d['id'] for d in nd])
for d in od:
    m = [x for x in nd if x['id'] == d['id']]
    say('scorecard.dimension %s (weight %s)' % (d['id'], d['weight']), bool(m) and m[0] == d)
say('scorecard: whole object', old['scorecard'] == new['scorecard'])

print('\n-- gates')
say('gates: ids and order (%d)' % len(old['gates']), [g['id'] for g in old['gates']] == [g['id'] for g in new['gates']])
for g in old['gates']:
    m = [x for x in new['gates'] if x['id'] == g['id']]
    say('gate %s (owner_only %s)' % (g['id'], g['owner_only']), bool(m) and m[0] == g)

print('\n-- budget')
for k in sorted(set(old['budget']) | set(new['budget'])):
    say('budget.%s (%s)' % (k, old['budget'].get(k)), old['budget'].get(k) == new['budget'].get(k))

print('\n-- rejection criteria')
say('rejection criteria: ids and order (%d)' % len(old['rejection_criteria']),
    [x['id'] for x in old['rejection_criteria']] == [x['id'] for x in new['rejection_criteria']])
for x in old['rejection_criteria']:
    m = [y for y in new['rejection_criteria'] if y['id'] == x['id']]
    say('rejection criterion %s' % x['id'], bool(m) and m[0] == x)

print('\n-- other top-level keys')
for k in sorted(set(old) | set(new)):
    if k in ('scorecard', 'gates', 'budget', 'rejection_criteria', 'requirements', 'scenes', 'notes', 'supersedes', 'frozen',
             'version', 'audience'):
        continue
    say(k, old.get(k) == new.get(k))
print('note       version %s -> %s; supersedes names version %s, sha256 %s (v4 frozen sha256 %s: %s)' % (
    old['version'], new['version'], new['supersedes']['version'], new['supersedes']['sha256'][:12], old['frozen']['sha256'][:12],
    'equal' if new['supersedes']['sha256'] == old['frozen']['sha256'] else 'NOT EQUAL'))
if new['supersedes']['sha256'] != old['frozen']['sha256']:
    bad.append('supersedes.sha256')
for k in sorted(set(old['audience']) | set(new['audience'])):
    a, b = old['audience'].get(k), new['audience'].get(k)
    if a == b:
        say('audience.' + k, True)
    else:
        say('audience.%s' % k, isinstance(b, str) and unbind(b) == a, '  [differs only in the script binding]' if isinstance(b, str) and unbind(b) == a else '')
print('note       notes: v4 has %d, v5 has %d; the first %d equal v4: %s' % (
    len(old['notes']), len(new['notes']), len(old['notes']), 'equal' if new['notes'][:len(old['notes'])] == old['notes'] else 'NOT EQUAL'))
if new['notes'][:len(old['notes'])] != old['notes']:
    bad.append('notes')

print('\n-- requirements')
oi, ni = [r['id'] for r in old['requirements']], [r['id'] for r in new['requirements']]
say('requirement ids and order (%d rows)' % len(oi), oi == ni, '' if oi == ni else '  added %s removed %s' % (sorted(set(ni) - set(oi)), sorted(set(oi) - set(ni))))
nr = {r['id']: r for r in new['requirements']}
identical, bound = 0, []
for r in old['requirements']:
    m = nr.get(r['id'])
    if m is None:
        say('requirement %s' % r['id'], False, '  removed')
        continue
    if m == r:
        identical += 1
        continue
    for key in sorted(set(r) | set(m)):
        a, b = r.get(key), m.get(key)
        if a == b:
            continue
        if key in ('threshold', 'procedure', 'text') and isinstance(a, str) and isinstance(b, str) and unbind(b) == a:
            gone, came = words(a, b)
            print('binding    requirement %s.%s differs only in the script binding; words out %s, words in %s' % (r['id'], key, gone, came))
            bound.append('%s.%s' % (r['id'], key))
        else:
            say('requirement %s.%s' % (r['id'], key), False)
    for key in ('id', 'area', 'kind', 'mandatory'):
        if r.get(key) != m.get(key):
            say('requirement %s.%s' % (r['id'], key), False)
print('equal      %d of %d requirement rows are identical in every field (text, threshold, procedure, area, kind, mandatory and the rest)'
      % (identical, len(oi)))
print('equal      every row keeps its id, area, kind and mandatory flag' if not [b for b in bad if b.startswith('requirement')]
      else 'NOT EQUAL  see the rows above')
print('rows whose fields differ only in the script binding: %s' % (', '.join(bound) or 'none'))

print('\n-- scenes (required and forbidden on-screen content; no numeric pass mark lives here)')
os_, ns = {s['scene']: s for s in old['scenes']}, {s['scene']: s for s in new['scenes']}
print(('equal      ' if list(os_) == list(ns) else 'NOT EQUAL  ') + 'scene ids and order (%d)' % len(os_))
if list(os_) != list(ns):
    bad.append('scene ids')
same_scenes = [sid for sid in os_ if os_[sid] == ns.get(sid)]
print('equal      %d of %d scenes are identical: %s' % (len(same_scenes), len(os_), ', '.join(same_scenes)))
for sid in os_:
    if sid in ns and os_[sid] != ns[sid]:
        for key in ('expectation', 'must_show', 'must_not_show'):
            a, b = os_[sid].get(key), ns[sid].get(key)
            if a == b:
                print('equal      scene %s.%s' % (sid, key))
            elif isinstance(a, list):
                changed = [i for i, (x, y) in enumerate(zip(a, b)) if x != y]
                print('changed    scene %s.%s: %d -> %d items; items changed in place %s; items added %s; items removed %d' % (
                    sid, key, len(a), len(b), changed, list(range(len(a), len(b))), max(0, len(a) - len(b))))
                if SCENES.get((sid, key)) != (changed, len(b) - len(a)):
                    say('scene %s.%s: only the named items differ' % (sid, key), False)
            else:
                say('scene %s.%s' % (sid, key), False)
for sid, key, i in APPROVED_AN:
    if sid in ns and os_[sid][key][i] != ns[sid][key][i]:
        print('authority  scene %s.%s item %d: owner section AN, 22 December 2026' % (sid, key, i))
        print('             old: ' + os_[sid][key][i])
        print('             new: ' + ns[sid][key][i])

print('\n-- the checker\'s own list (eav.prove.validate_supersession names every change to a frozen standard, stricter or not)')
try:
    sys.path.insert(0, 'skills/earnalism-audiovisual/software')
    from eav import prove
    for line in prove.validate_supersession(old, new):
        print('  ' + (line if len(line) < 150 else line[:149] + '…'))
    print('  method_problems:', prove.method_problems(old, new) or 'none')
    print('  validate_contract(new):', prove.validate_contract(new) or 'no problem')
except Exception as e:  # the comparison above does not depend on the package
    print('  (eav.prove not importable here: %s)' % type(e).__name__)

print('\nRESULT: scorecard, gates, budget and rejection criteria: %s' % (
    'ALL EQUAL' if not [b for b in bad if not b.startswith(('requirement', 'scene '))] else 'NOT EQUAL'))
print('RESULT: requirement pass marks: %d rows identical, %d fields differ only in the script binding, %d fields differ otherwise' % (
    identical, len(bound), len([b for b in bad if b.startswith('requirement')])))
print('RESULT: ' + ('no scorecard figure, gate, weight, budget figure or rejection criterion changed, and no requirement pass mark changed '
                    '(the fields listed as binding differ only in the script they name, its recorded count and class split, and the ledger rows cited)'
                    if not bad else 'DIFFERENCES: ' + '; '.join(bad)))
sys.exit(1 if bad else 0)
