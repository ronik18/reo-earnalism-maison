"""Generate a private, self-contained FV-1 player for a SHA-256 pinned constant-rate MP4.

Requires Python 3.9+, FFmpeg and FFprobe. Only the HTML player is written.
An optional SRT must match the MP4's embedded captions. Only the selected
file is used for viewing. No server or copies of the media are needed.
"""
import argparse
import hashlib
from fractions import Fraction
import html
import json
import math
import os
import re
import subprocess
from pathlib import Path


def seconds(raw):
    h, m, s, ms = map(int, re.split('[:,]', raw))
    return h * 3600 + m * 60 + s + ms / 1000


def parse_srt(text):
    cues = []
    for part in re.split(r'\n\s*\n', text.strip()):
        _, timing, *lines = part.splitlines()
        lo, hi = map(seconds, timing.split(' --> '))
        if not lines or hi <= lo or (cues and lo < cues[-1][1]):
            raise ValueError('Expected non-overlapping, nonempty caption cues')
        cues.append([lo, hi, ' '.join(lines)])
    return cues


def build(media, expected, title, language, lang, audience, output, captions=None, expected_cues=None, full_export=False):
    media = Path(media).resolve(strict=True)
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "skills/earnalism-audiovisual/software"))
    try:
        from eav.packaging import fv1_private_output
    finally:
        sys.path.pop(0)
    path = Path(output)
    fv1_private_output(path)
    if path.suffix.lower() != '.html' or path.is_symlink() or path.resolve() == media:
        raise ValueError('Use a separate HTML output')
    if media.suffix.lower() != '.mp4':
        raise ValueError('Expected a local MP4')
    digest = hashlib.sha256()
    with media.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    if digest.hexdigest() != expected:
        raise ValueError('MP4 SHA-256 mismatch')
    streams = json.loads(subprocess.check_output([
        'ffprobe', '-v', 'error', '-protocol_whitelist', 'file', '-show_streams', '-of', 'json', str(media)
    ]))['streams']
    video, = [s for s in streams if s['codec_type'] == 'video']
    audio, = [s for s in streams if s['codec_type'] == 'audio']
    rate = Fraction(video['avg_frame_rate'])
    if rate != Fraction(video['r_frame_rate']) or rate <= 0:
        raise ValueError('Use a qualified playback method for variable-rate exports')
    frames = int(video['nb_frames'])
    if frames <= 0 or abs(float(video['duration']) - frames / float(rate)) > .01:
        raise ValueError('Frame count and duration disagree')
    w, h = int(video['width']), int(video['height'])
    g = math.gcd(w, h)
    sound = audio['codec_name'].upper()
    subtitles = subprocess.check_output([
        'ffmpeg', '-v', 'error', '-xerror', '-protocol_whitelist', 'file', '-i', str(media),
        '-map', '0:s:0', '-f', 'srt', '-'], text=True, encoding='utf8')
    cues = parse_srt(subtitles)
    if captions is not None:
        expected_cues = parse_srt(Path(captions).read_text(encoding='utf-8-sig'))
    if expected_cues is not None and expected_cues != cues:
        raise ValueError('Caption text or timing differs from the embedded track')
    scope = 'full_export' if full_export else 'excerpt'
    label = scope.replace('_', ' ')
    meta = dict(schema='FV-1', scope=scope, title=title, language=language, audience=audience,
                format=f'Private MP4 {label} · {w}×{h} · {w//g}:{h//g} · {rate} fps · {sound}', sha256=expected)
    data = dict(meta=meta, frames=frames, bytes=media.stat().st_size, cues=cues)
    values = {'RATE': str(rate) if rate.denominator == 1 else f'({rate})', 'ASPECT': f'{w//g}/{h//g}', 'VHEIGHT': f'{100*h/w:g}vw,{1280*h/w:g}px',
              'SCOPE': label, 'TITLE': html.escape(title), 'LANG': html.escape(lang),
              'DATA': json.dumps(data, ensure_ascii=False).replace('<', r'\u003c')}
    player = re.sub(r'@@(TITLE|LANG|SCOPE|DATA|RATE|ASPECT|VHEIGHT)@@', lambda m: values[m[1]], PAGE)
    if path.exists() and path.read_text(encoding='utf8') != player:
        raise FileExistsError("Use a fresh versioned output. The existing player differs.")
    if not path.exists():
        with open(path, "x", encoding="utf8", opener=lambda file, flags: os.open(file, flags, 0o600)) as out:
            out.write(player)
    return frames, len(cues)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--media', type=Path, required=True)
    parser.add_argument('--sha256', required=True, help='Expected lowercase SHA-256 of the exact MP4')
    parser.add_argument('--title', required=True, help='Neutral viewer-facing title')
    parser.add_argument('--language', required=True, help='Spoken language')
    parser.add_argument('--lang', required=True, help='BCP 47 tag for the captions')
    parser.add_argument('--audience', required=True)
    parser.add_argument('--captions', type=Path, help='Optional SRT for comparison to embedded text and times')
    parser.add_argument('--full-export', action='store_true', help='Identify the pinned MP4 as a complete export')
    parser.add_argument('--output', type=Path, required=True)
    a = parser.parse_args()
    frames, count = build(a.media, a.sha256, a.title, a.language, a.lang, a.audience, a.output, a.captions, full_export=a.full_export)
    print(f'Wrote private FV-1 player for {frames} frames and {count} caption cues')


PAGE = r"""<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; media-src blob:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'none'; base-uri 'none'; form-action 'none'">
<title>@@TITLE@@ · First viewing</title>
<style>
*{box-sizing:border-box}body{background:#0a1019;color:#f5f6fb;margin:auto;font:16px system-ui;max-width:1280px}video{display:block;width:100%;aspect-ratio:@@ASPECT@@;background:black}output{display:block;padding:.4em .65em;min-height:5.6em;font-size:clamp(18px,2.2vw,30px);text-align:center;line-height:1.3;background:black;text-wrap:balance}output.big{font-size:clamp(24px,3vw,42px);min-height:6.3em}nav,header{padding:12px;display:flex;align-items:center;flex-wrap:wrap;gap:10px}header{justify-content:space-between;color:#b2c8df}button{background:#1c3348;color:white;border:1px solid #43647a;font:inherit;padding:10px;border-radius:8px}button[aria-pressed=true]{color:#16202d;background:#a2ddfc}
[hidden]{display:none!important}
body{line-height:1.5;color-scheme:dark}
main{max-width:44rem;padding:clamp(16px,5vw,48px) 18px;margin:auto}
h1{font-size:clamp(32px,5vw,50px);line-height:1.1;margin:12px 0}
p,summary,small{color:#bfd1e5}
small{letter-spacing:.11em}code{overflow-wrap:anywhere}
section,form{border-top:1px solid #385069;margin:24px 0;padding-top:12px}
button,summary{cursor:pointer}
button:focus-visible,select:focus-visible,input:focus-visible,textarea:focus-visible{outline:3px solid #a2ddfc}
.primary{background:#a2ddfc;border-color:#a2ddfc;color:#0a1019;font-weight:650;padding:12px 18px}
button:disabled{opacity:.5;cursor:wait}
label{display:block;margin:18px 0}
textarea,input,select{font:inherit;width:100%;border:1px solid #4c647c;border-radius:6px;padding:9px;background:#111f2f;color:white;margin-top:6px}
textarea{resize:vertical}
#stage{margin:0 auto;background:#000;min-height:100svh}
video{height:min(@@VHEIGHT@@,calc(100svh - 6rem - clamp(101px,12.32vw,168px)));object-fit:contain}
#stage:has(.big) video{height:min(@@VHEIGHT@@,calc(100svh - 6rem - clamp(152px,18.9vw,265px)))}
#stage:has(output[hidden]) video{height:min(@@VHEIGHT@@,calc(100svh - 6rem))}
/* Keep the picture and large captions in separate, stable regions on short landscape screens. */
@media (min-width:600px) and (max-height:480px) and (min-aspect-ratio:16/9){
  #stage:has(output:not([hidden])){
    display:grid;grid-template-columns:minmax(0,1fr) clamp(300px,38vw,420px);
    grid-template-rows:1fr auto;align-items:center;height:100svh
  }
  #stage:has(output:not([hidden])) video{grid-area:1/1/3/2;min-width:0;height:100svh}
  #stage output{min-height:0;min-width:0;overflow-wrap:anywhere}
}
nav{justify-content:center}
#summary{white-space:pre-line}
</style>
<main id="page">
<small>PRIVATE SCREENING &nbsp; / &nbsp; FV-1</small>
<h1>@@TITLE@@</h1>
<p id="format"></p>
<details><summary>Export SHA-256</summary><code id="digest"></code></details>
<section id="setup">
<h2>Set up the screening</h2>
<p>Before handing over the screen, select or drop the local MP4 here. The file stays on this device. Playback starts only when the viewer is ready.</p>
<input type="file" id="file" accept="video/mp4" hidden>
<button class="primary" id="choose">Choose local MP4</button>
<p role="status" id="status"></p>
</section>
<section id="ready" hidden>
<h2>Watch once with sound</h2>
<p>Continue only if you have permission to view this @@SCOPE@@ privately and have had no part in making or reviewing it. If you know the script or previous feedback, leave this viewing for someone new.</p>
<p>Turn up your device’s sound. Keep the picture in view and let it play through at 1×. You can write down your impressions afterwards. This page records playback events locally.</p>
<nav><button class="primary" id="start">Play once at 1×</button>
<button id="cc" aria-pressed="true">Captions on</button>
<button id="large" aria-pressed="true">Large captions</button></nav>
<p role="status" id="problem"></p>
</section>
<form id="notes" autocomplete="off" spellcheck="false" hidden>
<h2>What stayed with you?</h2>
<p>Use your own words, from memory. If nothing comes to mind, say so. Give any times relative to the start of this @@SCOPE@@. If you noticed no issue, enter “none” for the issue, time and effect. If you recall an issue but cannot place it, enter “unknown” for the time.</p>
<label>Retell what you saw in one sentence.<textarea name="retelling" required></textarea></label>
<label>What did the opening lead you to expect?<textarea name="opening_promise" required></textarea></label>
<label>When did that pay off, if at all?<textarea name="payoff" required></textarea></label>
<label>What was the strongest moment? Why?<textarea name="strongest_beat" required></textarea></label>
<label>Where did you first feel confused, bored or disconnected?<textarea name="first_issue" required></textarea></label>
<label>Approximate time in the @@SCOPE@@ (mm:ss, unknown or none)<input name="first_issue_timecode" required></label>
<label>What effect did that have on your understanding or attention?<textarea name="consequence" required></textarea></label>
<h2>About this viewing</h2>
<label>Viewer ID or private alias<input name="viewer_id" required maxlength="80"></label>
<label>Was this your first independent viewing, without prior knowledge of the cut, script or feedback?
<select name="fresh" required><option value="">Choose one</option><option value="yes">Yes</option><option value="no">No or unsure</option></select></label>
<label>Could you hear the soundtrack throughout?
<select name="heard" required><option value="">Choose one</option><option value="yes">Yes</option><option value="partly">Only partly</option><option value="no">No</option><option value="unsure">Unsure</option></select></label>
<label>Describe your listening setup, language familiarity and anything that limited your viewing.<textarea name="limitations" required></textarea></label>
<h2>Playback record</h2>
<p id="summary"></p>
<p>Browser events cannot establish what you heard or noticed. Your notes stay on this device. Saving a private copy makes no decision about the film.</p>
<button class="primary">Save notes as JSON</button>
<p id="saved" role="status"></p>
</form>
</main>
<div id="stage" hidden>
<video playsinline preload="auto" disablepictureinpicture disableremoteplayback></video>
<output class="big" lang="@@LANG@@" aria-live="off"></output>
<nav><button id="pause">Pause</button><button id="stop">End early</button></nav>
</div>
<script>
'use strict';
const {meta,frames:expectedFrames,bytes,cues}=@@DATA@@;
const el=id=>document.getElementById(id), v=document.querySelector('video'), o=document.querySelector('output');
const now=()=>new Date().toISOString(), round=x=>Math.round(x*1000)/1000;
el('format').textContent=[meta.language,meta.audience,meta.format,round(expectedFrames/@@RATE@@)+' s'].join(' · ');
el('digest').textContent=meta.sha256;
let phase='setup', started, started_at, ended_at, coverage, frameId, verifiedFile, previousCallback;
const active=()=>phase==='playing';
el('choose').onclick=()=>el('file').click();
el('file').onchange=e=>loadFile(e.target.files[0]);
document.ondragover=e=>e.preventDefault();
document.ondrop=e=>{e.preventDefault();if(phase==='setup')loadFile(e.dataTransfer.files[0])};
async function loadFile(file){
  if(!file||phase!=='setup')return;
  phase='checking';
  el('file').value='';
  el('choose').disabled=true;
  el('status').textContent='Verifying the local file…';
  try{
    if(file.size!==bytes)throw Error();
    const hash=await crypto.subtle.digest('SHA-256',await file.arrayBuffer());
    if(Array.from(new Uint8Array(hash),n=>n.toString(16).padStart(2,'0')).join('')!==meta.sha256)throw Error();
    verifiedFile=file;
    el('setup').hidden=true;el('ready').hidden=false;
    phase='ready';el('start').focus();
  }catch{
    verifiedFile=null;
    el('status').textContent='This file does not match or could not be read. Choose the exact private MP4 using a current browser.';
    phase='setup';el('choose').disabled=false;
  }
}
el('cc').onclick=e=>{
  o.hidden=!o.hidden;
  e.target.setAttribute('aria-pressed',!o.hidden);
  e.target.textContent=o.hidden?'Captions off':'Captions on';
  el('large').disabled=o.hidden;
};
el('large').onclick=e=>e.target.setAttribute('aria-pressed',o.classList.toggle('big'));
function mark(t){
  const text=cues.find(c=>c[0]<=t&&t<c[1])?.[2]||'';
  if(!o.hidden&&o.textContent!==text)o.textContent=text;
}
function tick(ts,m){
  if(!active())return;
  const n=Math.round(m.mediaTime*@@RATE@@);
  if(n!==(coverage.last_frame??-1)+1)coverage.sequence_errors++;
  if(previousCallback!==undefined)coverage.max_callback_interval_ms=Math.max(coverage.max_callback_interval_ms,round(ts-previousCallback));
  previousCallback=ts;
  coverage.max_callback_lag_ms=Math.max(coverage.max_callback_lag_ms,round(ts-m.expectedDisplayTime));
  coverage.frame_callbacks++;
  coverage.first_frame??=n;coverage.last_frame=n;
  mark(m.mediaTime);
  frameId=v.requestVideoFrameCallback(tick);
}
function event(type,value=null){
  if(!active())return;
  coverage.events.push({type,at_s:round(v.currentTime),elapsed_s:round((performance.now()-started)/1000),value});
}
for(const [name,key] of Object.entries({seeking:'seeks',ratechange:'rate_changes',waiting:'waiting_events',pause:'pauses'})){
  v.addEventListener(name,()=>{
    if(!active()||(name==='pause'&&v.ended))return;
    coverage[key]++;
    event(name,name==='ratechange'?v.playbackRate:null);
    if(name==='pause')el('pause').textContent='Resume';
  });
}
v.onvolumechange=()=>{
  if(!active())return;
  if(v.muted||v.volume===0)coverage.mute_events++;
  event('volume',{muted:v.muted,volume:v.volume});
};
document.onvisibilitychange=()=>{
  if(!active())return;
  if(document.hidden)coverage.hidden_events++;
  event('visibility',document.visibilityState);
};
v.onplaying=()=>{
  if(!active())return;
  coverage.startup_s??=round((performance.now()-started)/1000);
  event('playing');el('pause').textContent='Pause';
};
v.onloadedmetadata=()=>{
  if(!active())return;
  if(!Number.isFinite(v.duration)||Math.abs(v.duration-expectedFrames/@@RATE@@)>.01)return finish('duration_mismatch');
  coverage.duration_s=round(v.duration);
  for(const track of v.textTracks)track.mode='disabled';
};
v.onerror=()=>{if(active())finish('media_error')};
v.ontimeupdate=()=>{if(active()&&!v.requestVideoFrameCallback)mark(v.currentTime)};
v.onended=()=>finish('ended');
el('pause').onclick=()=>v.paused?v.play().catch(()=>finish('resume_error')):v.pause();
el('stop').onclick=()=>finish('stopped');
el('start').onclick=async()=>{
  if(phase!=='ready')return;
  if(document.hidden||v.muted||v.volume===0||v.playbackRate!==1||v.currentTime!==0||v.error){
    el('problem').textContent='Check the player. Begin with sound on, at 1×, from the first frame in a visible tab.';
    return;
  }
  phase='playing';
  el('page').hidden=true;el('stage').hidden=false;window.scrollTo(0,0);
  started_at=now();started=performance.now();
  coverage={duration_s:round(expectedFrames/@@RATE@@),frames_expected:expectedFrames,initial_rate:v.playbackRate,
    initial_muted:v.muted,initial_volume:v.volume,initial_hidden:document.hidden,
    captions:o.hidden?'off':o.className==='big'?'large':'standard',
    seeks:0,rate_changes:0,mute_events:0,hidden_events:0,pauses:0,waiting_events:0,
    frame_callbacks:v.requestVideoFrameCallback?0:null,first_frame:null,last_frame:null,events:[],
    sequence_errors:0,startup_s:null,max_callback_interval_ms:0,max_callback_lag_ms:0};
  // Make frame zero visible, and register the callback before Chrome can decode it.
  el('pause').disabled=true;
  v.oncanplaythrough=async()=>{
    v.oncanplaythrough=null;
    if(!active())return;
    event('canplaythrough',v.buffered.length?round(v.buffered.end(0)):0);
    el('pause').disabled=false;
    try{await v.play()}catch{finish('play_error')}
  };
  v.src=URL.createObjectURL(verifiedFile);verifiedFile=null;
  if(v.requestVideoFrameCallback)frameId=v.requestVideoFrameCallback(tick);
  else mark(0);
};
function finish(reason){
  if(!active())return;
  phase='finished';ended_at=now();
  if(frameId!==undefined)v.cancelVideoFrameCallback(frameId);
  v.pause();
  const c=coverage,q=v.getVideoPlaybackQuality?.(),ranges=v.played;
  c.ended=reason==='ended'&&v.ended;c.reason=reason;
  c.elapsed_s=round((performance.now()-started)/1000);
  c.playing_elapsed_s=c.startup_s===null?null:round(c.elapsed_s-c.startup_s);
  c.played_s=Array.from({length:ranges.length},(_,i)=>[round(ranges.start(i)),round(ranges.end(i))]);
  c.full_range=c.ended&&ranges.length===1&&ranges.start(0)<.001&&ranges.end(0)>=v.duration-.001;
  c.frames_total=q?.totalVideoFrames??null;c.frames_dropped=q?.droppedVideoFrames??null;
  c.issues=['seeks','rate_changes','mute_events','hidden_events','pauses','waiting_events'].filter(k=>c[k]>0);
  if(!c.full_range)c.issues.push('incomplete_range');
  if(c.frames_total!==expectedFrames)c.issues.push('frame_count_unconfirmed');
  if(c.frames_dropped!==0)c.issues.push(c.frames_dropped==null?'drops_unknown':'frames_dropped');
  if(c.sequence_errors||c.frame_callbacks!==expectedFrames||c.first_frame!==0||c.last_frame!==expectedFrames-1)c.issues.push('callbacks_incomplete');
  URL.revokeObjectURL(v.src);v.removeAttribute('src');v.load();o.textContent='';
  el('stage').hidden=true;el('ready').hidden=true;el('page').hidden=false;el('notes').hidden=false;
  el('summary').textContent=[
    'Full time range '+(c.full_range?'reported':'unconfirmed')+' · '+c.elapsed_s+' s elapsed',
    'Started at '+c.initial_rate+'× with player sound on · '+c.seeks+' seeks · '+c.rate_changes+' rate changes',
    c.mute_events+' mute or zero-volume events · '+c.hidden_events+' hidden-tab events · '+c.pauses+' pauses · '+c.waiting_events+' waits',
    (c.frames_total??'Unknown')+' of '+expectedFrames+' browser frames · '+(c.frames_dropped??'unknown')+' dropped · '+(c.frame_callbacks??'unknown')+' frame callbacks',
    'Startup '+(c.startup_s??'unknown')+' s · Maximum observed callback lag '+(c.frame_callbacks?c.max_callback_lag_ms+' ms':'unknown'),
    'Captions '+c.captions+' · Frame callbacks can miss displayed frames.'
  ].join('\n');
  el('notes').scrollIntoView();
}
function record(){
  const form=new FormData(el('notes'));
  const get=k=>form.get(k).trim();
  const keys=['retelling','opening_promise','payoff','strongest_beat','first_issue_timecode','first_issue','consequence','limitations'];
  return {...meta,viewer_id:get('viewer_id'),fresh_independent:get('fresh')==='yes',heard_sound:get('heard'),
    started_at,ended_at,recorded_at:now(),coverage,response:Object.fromEntries(keys.map(k=>[k,get(k)])),
    limitations:['Times and frame numbers start at zero for this @@SCOPE@@.',
      'Browser events cannot verify device output, attention, actual hearing or independence. Viewer statements are self-reported.',
      'Frame callbacks can skip displayed frames. Playback statistics are browser reports.'],
    approval:false};
}
el('notes').onsubmit=e=>{
  e.preventDefault();
  if(phase!=='finished')return;
  for(const field of e.target.elements){
    if(field.required&&!field.value.trim()){field.focus();el('saved').textContent='Please complete each response.';return}
  }
  const data=record(),a=document.createElement('a');
  a.href=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));
  a.download='FV1-'+meta.title+'-'+meta.sha256.slice(0,12)+'-'+Date.now()+'.json';
  a.click();setTimeout(()=>URL.revokeObjectURL(a.href),30000);
  el('saved').textContent='Download requested. Keep your private notes on this device.';
};
</script>
</html>"""


if __name__ == '__main__':
    os.umask(0o077)
    main()
