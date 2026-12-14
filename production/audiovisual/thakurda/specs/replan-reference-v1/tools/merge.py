import sys,json,copy,re
sys.path.insert(0,'.')
from common import *
from choose import choose
from fixes import F
REV=json.load(open(REPLAN/'review.json')); RP=json.load(open(REPLAN/'replan.json'))
RV={(x['scene'],x['shot']):x for x in REV}
RPK={(x['scene'],x['shot']):x for x in RP}
CAM={'push_in':{'move':'push_in','zoom':0.04,'pan_x':0.0,'ease':'both'},
     'drift':{'move':'drift','zoom':0.03,'pan_x':0.04,'ease':'both'},
     'pull_out':{'move':'pull_out','zoom':-0.05,'pan_x':0.0,'ease':'both','zoom0':1.17}}
# Part B of each split: (framing, subject, bible_refs) written from the reviewer's suggestion (review.json change.suggestion)
PB={
('f01s001',12):('wide',"the mansion's balconies and roof-edges glowing gold with clay lamps row on row against the night sky",[]),
('f01s005',11):('medium shot',"Kailas babu in white dhoti and chadar at the arched lane doorway, smiling to the old man with the bamboo stick, his hands folded at his chest, in warm midday light",['kailas','neighbours']),
('f01s007',1):('close-up',"the long white dhoti lying in crisp neat pleats across Kailas babu's knees, his hands out of frame, on the red-oxide floor, in soft warm window light",['kailas']),
('f01s008',7):('medium shot',"Kailas babu seated on the white-sheeted chouki, drawing himself up, eyebrows lifted, breaking into a pleased smile, in warm daylight",['kailas']),
('f01s010',13):('close-up',"Kailas babu on his low divan, his smile softening, his gaze lowered, in soft grey rain light",['kailas']),
('f01s011',16):('medium shot',"Kailas babu on his low divan, head tilted, smile widening in delight, his hands resting on his knees, warm afternoon daylight",['kailas']),
('f01s012',11):('medium shot',"the steep rocky hillside with its lip now bare, a trail of dust and loose pebbles down the slope to the grey boulder resting at its foot, in grey daylight",[]),
('f01s014',9):('close-up',"the narrator's calm unsmiling face above the small brass balance on his teak desk, in clear morning light",['narrator']),
('f01s015',5):('medium shot',"the two suppliants in white dhotis and chadars seen from behind, bowing low from the waist toward the narrator on his gold-brocade cushioned dais, who tilts his head back with a pleased smile, in warm late-morning light",['narrator','suppliants']),
('f01s017',8):('medium shot',"the narrator leaning back from his teak desk in lamplight with a sly satisfied smile, the pen laid down beside the inkwell",['narrator']),
('f01s018',15):('close-up',"the deputy babu's round steel-rimmed spectacles and eyes in tight close-up, his eyes sliding sideways, in soft morning light",['deputy']),
('f01s020',12):('medium shot',"Kailas babu in his white silk jamajora coat and white folded pagri hurrying across the red-oxide floor toward the bright arched doorway, seen from the side, arms at his sides, in noon light",['kailas']),
('f01s022',11):('wide',"the two liveried peons in red turbans and long white tunics seen from behind at the step of a glossy black carriage in side view drawn by two bay horses, the folded shawl, the gold plate, the rose-water sprinkler and the small silver perfume box laid on the carriage seat, in the sunlit lane",['chaprasi']),
('f01s024',5):('close-up',"the narrator in his cream panjabi at the inner-room doorway, head bowed, eyes lowered to the red-oxide floor, in bars of midday light",['narrator']),
('f01s025',8):('close-up',"Kusum kneeling by the low wooden chouki, her eyes lifted to the small brass lamp glowing beside her, warm lamplight",['kusum']),
('f01s026',10):('close-up',"Kusum in her faded blue sari seated on the edge of the chouki, her face turned up to her grandfather, eyes shining, her hands resting in her lap, soft pale-gold early-morning light",['kusum']),
('f01s027',14):('medium shot',"Kailas babu seated on the low chouki divan of his whitewashed room, throwing back his head laughing, the narrator seated beside him smiling, in soft morning light",['kailas','narrator']),
('f01s028',5):('close-up',"Kailas babu holding the narrator to his chest in an embrace, his chin over the narrator's shoulder, his eyes shining, in soft morning light",['kailas','narrator']),
}
HOSTED={2:'insert_object',7:'insert_object',10:'insert_object',13:'environment_wide',14:'insert_object',15:'environment_wide'}
PIC_FALSE_AWC={('f01s009',1),('f01s028',6)}  # reviewer fix is wording only
def to_glide(si,cam):
    si['motion']='glide'; si.pop('wan_res',None); si.pop('actions',None); si['camera']=dict(cam)
def apply_ed(si,eds,log):
    for old,new in eds:
        assert old in si['subject'],(old,si['subject']); si['subject']=si['subject'].replace(old,new)
def build(scene_ids=None, bpick=None):
    """Returns {sid: dict(inp=new input, changes=[...], splits=[...])}."""
    bpick=bpick or {}
    scenes=sorted({k[0] for k in RV}|{k[0] for k in RPK})
    out={}
    for sid in scenes:
        D=shots_dir(ORIG); inp0=load(D/f'{sid}.input.json'); inp=copy.deepcopy(inp0)
        changes=[]; splits=[]
        for (sc,n),rv in sorted(RV.items()):
            if sc!=sid: continue
            si=inp['shots'][n-1]; before=copy.deepcopy(si); v=rv['verdict']; rp=RPK.get((sc,n)); fx=F.get((sc,n),{})
            pic=None; why=v
            if sid=='f01s001' and n in HOSTED:
                si['motion_tool']='minimax-h3'; si['motion_role']=HOSTED[n]; pic=False
            elif v=='missed_hazard':
                si['subject']=rv['change']['subject']; pic=False
            elif v=='approve':
                if 'cam' in fx: m,z,p=fx['cam']; to_glide(si,{'move':m,'zoom':z,'pan_x':p,'ease':'both'})
                if fx.get('fr'): si['framing']=fx['fr']
                apply_ed(si,fx.get('ed',[]),changes)
                pic=bool(rp and rp.get('changes_picture'))
            elif v=='approve_with_changes':
                ch=rv['change']
                if before.get('motion')=='wan':
                    m,z,p=fx['cam']; to_glide(si,{'move':m,'zoom':z,'pan_x':p,'ease':'both'})
                if 'camera' in ch: si['camera']=dict(ch['camera'])
                if 'subject' in ch: si['subject']=ch['subject']
                if 'framing' in ch:
                    fr=ch['framing']
                    if '(unchanged' in fr: assert fr.startswith(before['framing']),(fr,before['framing'])
                    else: si['framing']=fr
                pic=(sc,n) not in PIC_FALSE_AWC
            elif v=='reject':
                m,z,p=fx['cam']; to_glide(si,{'move':m,'zoom':z,'pan_x':p,'ease':'both'})
                apply_ed(si,fx.get('ed',[]),changes)
                splits.append(n); pic=bool(fx.get('ed'))
            changes.append(dict(n=n,verdict=v,before=before,after=copy.deepcopy(si),picture=pic))
        out[sid]=dict(inp=inp,changes=changes,splits=splits,inp0=inp0)
    # splits: rows, breath_min, beats, numbering
    for sid,o in out.items():
        if not o['splits']: continue
        inp=o['inp']; D=shots_dir(ORIG); tf=load(D/f'{sid}.timing.json')
        rows=copy.deepcopy(inp.get('timing') or tf['timing']); embedded=bool(inp.get('timing'))
        bm0=inp.get('breath_min'); bmv=bm0['seconds'] if bm0 else shotplan.BREATH_MIN_S
        text=scene_text(sid); bt0=shotplan.beats(text,rows,bmv)
        span=[]
        for si in inp['shots']:
            b=si['beats']; span.append(None if b=='tail' else (bt0[b[0]]['start'],bt0[b[1]]['end']))
        cutinfo={}; newpauses=[]; bmnew=bmv
        for n in o['splits']:
            s,sp,W,C=choose(f'{sid}#{n}')
            C=[c for c in C if min(c['cut']-s['start'],s['end']-c['cut'])>=1.0]
            C.sort(key=lambda c:(c['tier'],-(c['gap']+(c.get('o38') or 0)) if c['tier']>=3 else -c['gap']))
            k=bpick.get((sid,n),0); c=C[k]; alts=[{kk:x[kk] for kk in ('kind','gap','cut','before','after')} for x in C[1:4]]
            if c['kind']=='row_split':
                r=rows[c['row']]; i=c['idx']; t=r['text']
                pos=scenevoice_split(r,c['pause'])
                left=dict(r,end=round(c['pause'][0],6),text=t[:i].strip())
                right={'start':round(c['pause'][1],6),'end':r['end'],'text':t[i:].strip(),'split':'position'}
                if 'unit_key' in r: right['unit_key']=r['unit_key']
                rows[c['row']:c['row']+1]=[left,right]
                pa=(left['end'],right['start'])
                if not shotplan._ends_punct(left['text']):
                    newpauses.append(pa); bmnew=min(bmnew,round(right['start']-left['end'],3))
                c['pos_words']=pos
            else:
                pa=(rows[c['row']]['end'],rows[c['row']+1]['start'])
            cutinfo[n]=dict(c=c,pause_rows=pa,alts=alts,shot=s,peak=sp['peak'])
        assert bmnew>=shotplan.BREATH_FLOOR_S-1e-9,(sid,bmnew)
        if newpauses or bm0:
            if bmnew<shotplan.BREATH_MIN_S-1e-9 or bm0:
                extra=('; replan 14 Dec 2026 (root, standing delegation, references/autonomy.md): also cut on the measured pauses '
                       + ', '.join(f'{a:g}-{b:g} s' for a,b in newpauses)
                       + ' (ffmpeg silencedetect -30 dB, 0.05 s, on voice/'+sid+'.wav; word boundary by voiced-time position, scripts/retime_rows.py method) to split long glides under R1') if newpauses else ''
                if bm0: inp['breath_min']={'seconds':min(bm0['seconds'],bmnew),'reason':bm0['reason']+extra}
                elif bmnew<shotplan.BREATH_MIN_S-1e-9:
                    inp['breath_min']={'seconds':bmnew,'reason':'Standing delegation (owner, 5 Dec 2026, references/autonomy.md)'+extra}
        bmv2=inp['breath_min']['seconds'] if inp.get('breath_min') else shotplan.BREATH_MIN_S
        if rows!=(inp.get('timing') or tf['timing']):
            inp['timing']=rows
            if 'length_s' not in inp: inp['length_s']=tf['length_s']
        bt1=shotplan.beats(text,rows,bmv2)
        def bstart(t): return next(i for i,b in enumerate(bt1) if abs(b['start']-t)<1e-6)
        def bend(t): return next(i for i,b in enumerate(bt1) if abs(b['end']-t)<1e-6)
        newshots=[]; nmap={}; peak=copy.deepcopy(inp['peak'])
        for i,si in enumerate(inp['shots'],1):
            sp_=span[i-1]
            if sp_ is None: newshots.append(si); nmap[i]=[len(newshots)]; continue
            si['beats']=[bstart(sp_[0]),bend(sp_[1])]
            if i not in cutinfo: newshots.append(si); nmap[i]=[len(newshots)]; continue
            ci=cutinfo[i]; a,b=ci['pause_rows']; k=bend(a)
            A=copy.deepcopy(si); A['beats']=[si['beats'][0],k]
            fr,subj,refs=PB[(sid,i)]
            B={'beats':[k+1,si['beats'][1]],'subject':subj,'framing':fr,'motion':'glide','camera':None,'layer':si['layer'],
               'transition_in':'cut','bible_refs':refs,'sound':copy.deepcopy(si.get('sound') or {})}
            if (sid,i)==('f01s017',8): B['sound']['sfx']=[]
            if ci['c']['cut_at'] is not None: B['cut_at']=ci['c']['cut_at']
            pl=A.pop('plants',None)
            holds_peak=peak and peak['shot']==i
            cut=ci['c']['cut']
            if holds_peak:
                if peak['at']<cut: 
                    if pl: A['plants']=pl
                else:
                    if pl: B['plants']=pl
            elif pl: A['plants']=pl
            newshots.append(A); nmap[i]=[len(newshots)]; newshots.append(B); nmap[i].append(len(newshots))
            ci['partA']=len(newshots)-1; ci['partB']=len(newshots); ci['peak_in']=('A' if holds_peak and peak['at']<cut else 'B' if holds_peak else None)
        # renumber plants & peak
        for si in newshots:
            if si.get('plants'): si['plants']=[nmap[p][0] for p in si['plants']]
        if peak:
            p=peak['shot']; ci=cutinfo.get(p)
            peak['shot']=nmap[p][0] if not ci else (nmap[p][0] if ci['peak_in']=='A' else nmap[p][1])
            inp['peak']=peak
        inp['shots']=newshots; o['nmap']=nmap; o['cutinfo']=cutinfo; o['embedded_before']=embedded
    return out
from eav import scenevoice
def scenevoice_split(r,p):
    res=scenevoice._split_by_position(r,p)
    return None if res is None else (res[0]['text'].split()[-1],res[1]['text'].split()[0])
