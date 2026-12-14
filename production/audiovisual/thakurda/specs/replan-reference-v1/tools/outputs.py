import sys,pickle,json,copy
sys.path.insert(0,'.')
from check import *
o,res=pickle.load(open('state.pkl','rb'))
REC=set(BIBLE['characters'])
FIELDS=('subject','framing','motion','camera','wan_res','actions','motion_tool','motion_role','plants','beats','cut_at','bible_refs','sound','transition_in','layer')
final={'schema':'thakurda.film-01.final-replan/1','made':'2026-12-14','sources':['replan.json','review.json (wins where they differ)','owner decisions 14 Dec 2026'],
       'scope':'changes to film/film-01/shots/<scene>.input.json; derived shots via shotplan.plan on a scratch copy','scenes':{}}
stills=[]; cuts=[]; md=['# Thakurda film-01: final replan (merged with the independent review)','','| Scene | Old shot | New shot(s) | Verdict | Change | New still |','|---|---|---|---|---|---|']
applied=0
for sid,v in o.items():
    r=res[sid]; sp=r['sp']; nmap=v.get('nmap') or {i:[i] for i in range(1,len(v['inp0']['shots'])+1)}
    sc={'old_shot_count':len(v['inp0']['shots']),'new_shot_count':len(sp['shots']),'entries':[],'input_top_level':{}}
    for k in ('timing','breath_min','peak','length_s'):
        if v['inp'].get(k)!=v['inp0'].get(k): sc['input_top_level'][k]={'before':v['inp0'].get(k),'after':v['inp'].get(k)} if k!='timing' else {'rows_before':len(v['inp0'].get('timing') or []),'rows_after':len(v['inp']['timing']),'embedded_before':bool(v['inp0'].get('timing')),'added_rows':[x for x in v['inp']['timing'] if x not in (v['inp0'].get('timing') or load(shots_dir(ORIG)/f'{sid}.timing.json')['timing'])]}
    for ch in v['changes']:
        applied+=1; n=ch['n']; news=nmap[n]; b=ch['before']; a=ch['after']
        diff={f:{'before':b.get(f),'after':a.get(f)} for f in FIELDS if b.get(f)!=a.get(f) and f!='beats'}
        e={'old_shot':n,'new_shots':news,'verdict':ch['verdict'],'input_changes':diff}
        if len(news)==2:
            ci=v['cutinfo'][n]; A=v['inp']['shots'][news[0]-1]; B=v['inp']['shots'][news[1]-1]
            e['split']={'cut_s':ci['c']['cut'],'cut_at':ci['c']['cut_at'],'peak_in_part':ci['peak_in'],
                        'part_A':{'new_shot':news[0],'input':A},'part_B':{'new_shot':news[1],'input':B}}
        e['resulting_shots']=[sp['shots'][x-1] for x in news]
        sc['entries'].append(e)
        # stills
        for j,x in enumerate(news):
            s=sp['shots'][x-1]
            newpart = len(news)==2 and j==1
            if ch['picture'] or newpart:
                stills.append({'scene':sid,'new_shot':x,'old_shot':n,'reason':'new split part (B)' if newpart else ('split part A: subject wording changed' if len(news)==2 else 'subject/framing changed'),
                               'subject':s['subject'],'framing':s['framing'],'bible_refs':s['bible_refs'],'recurring_character':bool(set(s['bible_refs'])&REC)})
        # md
        desc=[]
        if 'motion_tool' in diff: desc.append(f"motion_tool minimax-h3, motion_role {a['motion_role']}")
        if b.get('motion')=='wan': desc.append(f"Wan -> glide ({a['camera']['move']} {a['camera']['zoom']}/{a['camera']['pan_x']})")
        if 'framing' in diff: desc.append(f"framing {b['framing']} -> {a['framing']}")
        if 'subject' in diff: desc.append('subject: '+a['subject'][:160].replace('|','/')+('...' if len(a['subject'])>160 else ''))
        if 'camera' in diff and b.get('motion')!='wan': desc.append(f"camera -> {a['camera']['move']}")
        if len(news)==2:
            ci=v['cutinfo'][n]; Bs=sp['shots'][news[1]-1]; As=sp['shots'][news[0]-1]
            desc.append(f"SPLIT at {ci['c']['cut']:.3f} s: #{news[0]} {As['start']:.2f}-{As['end']:.2f} ({As['end']-As['start']:.2f} s) | #{news[1]} {Bs['start']:.2f}-{Bs['end']:.2f} ({Bs['end']-Bs['start']:.2f} s), peak in {ci['peak_in'] or '-'}; B: {Bs['subject'][:120]}")
        newst='; '.join(f"#{x}" for x in news if any(s_['scene']==sid and s_['new_shot']==x for s_ in stills)) or '-'
        md.append(f"| {sid} | {n} | {', '.join(map(str,news))} | {ch['verdict']} | {'; '.join(desc)} | {newst} |")
    # cuts
    for n,ci in (v.get('cutinfo') or {}).items():
        c=ci['c']; key=f'{sid}#{n}'; PA=json.load(open('pauses.json'))[key]
        p=c['pause']; o38=[q for q in PA['p38'] if min(p[1],q[1])-max(p[0],q[0])>0]
        As=sp['shots'][nmap[n][0]-1]; Bs=sp['shots'][nmap[n][1]-1]
        cuts.append({'scene':sid,'old_shot':n,'new_shots':nmap[n],'outer':[ci['shot']['start'],ci['shot']['end']],
            'cut_s':round(Bs['start'],3),'cut_at_field':c['cut_at'],'parts_s':[round(As['end']-As['start'],3),round(Bs['end']-Bs['start'],3)],
            'peak':ci['peak'] if ci['peak'] and ci['peak']['shot']==n else None,'peak_in_part':ci['peak_in'],
            'reviewer_window':RV[(sid,n)]['change']['instead'].split('cut_at inside ')[1].split(';')[0],
            'words_before':c['before'],'words_after':c['after'],
            'word_boundary':('existing clause row boundary of the scene timing (measured)' if c['kind']=='row_boundary' else
                             'estimated: voiced-time position inside the clause row (scripts/retime_rows.py legal()); scenevoice._split_by_position gives '
                             + (f"{c['pos_words'][0]} | {c['pos_words'][1]}" if c.get('pos_words') else 'none') + (' (agrees)' if c.get('agree') else ' (disagrees)')),
            'punctuation_at_cut':c['punct'],
            'silence':{'minus30dB':{'start':round(p[0],3),'end':round(p[1],3),'length_s':round(p[1]-p[0],3)},
                       'minus38dB_overlapping':[{'start':round(a,3),'end':round(b,3),'length_s':round(b-a,3)} for a,b in o38]},
            'row_gap_s':round(ci['pause_rows'][1]-ci['pause_rows'][0],3),
            'unheard_split':(c['kind']!='row_boundary' and not c['punct'] and ci['pause_rows'][1]-ci['pause_rows'][0]<shotplan.BREATH_MIN_S-1e-9),
            'method':('ffmpeg silencedetect on film/film-01/voice/'+sid+'.wav (noise -30 dB, d 0.05 s; cross-checked at -38 dB), the take whose sha256 equals '+sid+
                      '.timing.json voice_sha256; ranking: punctuated clause row boundary, other row boundary, then inner pause by -30 dB length plus -38 dB overlap; each part 1.0-6.0 s, the peak part >= 4.0 s holding peak.at'),
            'alternatives':ci['alts'],'heard':None})
    final['scenes'][sid]=sc
final['summary']={'entries_applied':applied,'splits':len(cuts),'old_total':405,'new_total':sum(len(r['sp']['shots']) for r in res.values()),
                  'hosted':6,'hosted_cap':int(0.1*sum(len(r['sp']['shots']) for r in res.values()))}
json.dump(final,open(REPLAN/'final-replan.json','w'),ensure_ascii=False,indent=1)
json.dump({'schema':'thakurda.film-01.new-stills/1','count':len(stills),'with_recurring_character':sum(s['recurring_character'] for s in stills),
           'without_recurring_character':sum(not s['recurring_character'] for s in stills),'stills':stills},open(REPLAN/'new-stills.json','w'),ensure_ascii=False,indent=1)
json.dump({'schema':'thakurda.film-01.cuts/1','note':'heard is left null on purpose: root decides how listening is recorded','cuts':cuts},open(REPLAN/'cuts.json','w'),ensure_ascii=False,indent=1)
md[1:1]=['',f"Entries applied: {applied} (94 replan + 1 review-only hazard). Splits: {len(cuts)}. Shots: 405 -> {final['summary']['new_total']}. Hosted: 6 (cap {final['summary']['hosted_cap']}). New stills: {len(stills)} ({sum(s['recurring_character'] for s in stills)} with a recurring character).",'',
  'Checks on the scratch copy (scratchpad/replan-check/thakurda): shotplan.check/validate (no R1/R2/R3), shotlint.reference and shotlint.lint(reference-v1, learned rules): no hard code in any scene; motionplan.check over all 423 shots: clean (M1-M4).','']
md+=['','## Cuts','','| Scene | Old shot | Cut (s) | Parts (s) | Peak part | Words either side | Silence -30 dB (s) | Unheard split |','|---|---|---|---|---|---|---|---|']
for c in cuts: md.append(f"| {c['scene']} | {c['old_shot']} -> {c['new_shots']} | {c['cut_s']} | {c['parts_s']} | {c['peak_in_part'] or '-'} | {c['words_before']} / {c['words_after']} ({'row boundary' if c['word_boundary'].startswith('existing') else 'estimated'}) | {c['silence']['minus30dB']['length_s']} | {c['unheard_split']} |")
open(REPLAN/'final-replan.md','w').write('\n'.join(md)+'\n')
print(final['summary'], len(stills), sum(s['recurring_character'] for s in stills), [ (c['scene'],c['cut_s'],c['unheard_split']) for c in cuts])
