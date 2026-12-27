"""Offline recognition of decoded master using the production passage boundaries and form table."""
import difflib, hashlib, json, os, subprocess, sys
from pathlib import Path
import numpy as np
os.environ['HF_HUB_OFFLINE']='1'
os.environ['TOKENIZERS_PARALLELISM']='false'
base=Path(__file__).resolve().parent
master,dev=map(Path,sys.argv[1:3])
engine=sys.argv[3]
sys.path[:0]=[str(dev),str(base.parents[4]/'skills/earnalism-audiovisual/software')]
from verify_narration import normalise,is_form
from eav.audiocheck import word_error_rate
with master.open('rb') as f: sha=hashlib.file_digest(f,'sha256').hexdigest()
assert sha==json.loads((master.parent/'master-report.json').read_text())['sha256']
target=base/'sessions'/sha[:16]
target.mkdir(exist_ok=True)
ref=(dev/'script-v1.txt').read_text()
assert hashlib.sha256(ref.encode()).hexdigest()==json.loads((dev/'script-freeze-v1.json').read_text())['script']
audio=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',str(master),'-map','0:a:0','-ac','1','-ar','16000','-f','f32le','-']),dtype='<f4')
edl=json.loads((dev/'voice-v1.json').read_text())
cuts=[0]+[round(g['offset']/44100*16000)-4300 for g in edl[1:]]+[490*16000,510*16000,len(audio)]
if engine=='whisper':
    from faster_whisper import WhisperModel
    model=WhisperModel('small.en',device='cpu',compute_type='int8',cpu_threads=2,local_files_only=True)
    digits=[i for i in range(50257) if any(c.isdigit() for c in model.hf_tokenizer.decode([i]))]
elif engine=='robust':
    import torch
    torch.set_num_threads(2)
    torch.backends.mkldnn.enabled=False
    from transformers import Wav2Vec2ForCTC,Wav2Vec2Processor
    name=str(Path.home()/'.cache/huggingface/hub/models--facebook--wav2vec2-large-robust-ft-libri-960h/snapshots/5d28473cc25ef7b338c9f731fe55626c4b082f58')
    proc=Wav2Vec2Processor.from_pretrained(name,local_files_only=True)
    model=Wav2Vec2ForCTC.from_pretrained(name,local_files_only=True,use_safetensors=True).eval()
else: raise ValueError(engine)
ws=[]
for a,b in zip(cuts,cuts[1:]):
    if engine=='whisper':
        seg,_=model.transcribe(audio[a:b],suppress_tokens=[-1]+digits,language='en',beam_size=3,word_timestamps=True,condition_on_previous_text=False)
        ws.extend([[w.start+a/16000,w.end+a/16000,w.word.strip()] for s in seg for w in s.words])
    else:
        with torch.inference_mode():
            logits=model(proc(audio[a:b],sampling_rate=16000,return_tensors='pt').input_values).logits
        out=proc.decode(logits.argmax(-1)[0],output_word_offsets=True)
        ws.extend([[a/16000+w['start_offset']*.02,a/16000+w['end_offset']*.02,w['word']] for w in out.word_offsets])
r=normalise(ref)
hyp=' '.join(w[-1] for w in ws)
y=normalise(hyp)
ed=[]
out=[]
for op,i,j,k,l in difflib.SequenceMatcher(None,r,y,autojunk=False).get_opcodes():
    u,v=' '.join(r[i:j]),' '.join(y[k:l])
    match=op=='replace' and is_form(u,v)
    if op!='equal': ed.append([i,u,v,match])
    out.extend(r[i:j] if match else y[k:l])
raw=word_error_rate(ref,hyp)
m=word_error_rate(ref,' '.join(out))
result=dict(master=sha,engine=engine,strict=raw['rate'],forms=m['rate'],errors=m['errors'],edits=ed)
print(engine,result['strict'],result['forms'],flush=True)
(target/f'{engine}-timings.json').write_text(json.dumps(ws))
(target/f'{engine}.json').write_text(json.dumps(result,indent=2)+'\n')
