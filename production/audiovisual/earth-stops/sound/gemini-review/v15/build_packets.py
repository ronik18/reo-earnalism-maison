"""The two Gemini review packets for master V15: the whole film (picture and sound) and its whole soundtrack.

    python3 -B build_packets.py MASTER.mp4

The video questions are the validated ones of v1 (k2, k3, k4) word for word, with its two unvalidated notes. The
audio questions keep the wording of the validated word, pronunciation, join, glitch and cut-off checks; the sources
are the captions muxed in the master and the pronunciation list of voice/audition-plan.md section 4.
"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
E = HERE.parents[2]
MASTER = Path(sys.argv[1]).resolve()
TIMES = " Give times in seconds from the start of this recording."


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def ff(*args):
    subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-y", *map(str, args)], check=True)


def packet(pid, title, media, role, mime, sources, checks):
    d = media.parent
    doc = {"schema": "eav.gemini-review-packet/1", "review_id": pid, "kind": "media", "title": title,
           "candidate": {"path": media.name, "sha256": sha(media), "role": role, "mime_type": mime},
           "sources": [{"id": i, "tier": "primary", "path": p.name, "sha256": sha(p)} for i, p in sources],
           "economy_allowed": False, "checklist": [{"id": i, "ask": a} for i, a in checks]}
    (d / "packet.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(pid, media.name, media.stat().st_size, sha(media))


def video():
    d = HERE / "packets" / "es-v15-video-01"
    d.mkdir(parents=True, exist_ok=True)
    clip, log = d / "clip.mp4", d / "x264"
    common = ["-i", MASTER, "-map", "0:v", "-vf", "scale=854:480:flags=lanczos,fps=12", "-c:v", "libx264",
              "-preset", "slow", "-b:v", "96k", "-pix_fmt", "yuv420p", "-passlogfile", log]
    ff(*common, "-pass", "1", "-an", "-f", "null", "-")
    ff(*common, "-pass", "2", "-map", "0:a", "-c:a", "aac", "-b:a", "32k", "-ac", "1", "-ar", "24000", clip)
    for f in d.glob("x264*"):
        f.unlink()
    old = json.loads((HERE.parent / "v1" / "packets" / "es-vc-film" / "packet.json").read_text(encoding="utf-8"))
    checks = [(c["id"], c["ask"]) for c in old["checklist"]]
    packet("es-v15-video-01", "A complete English science documentary, picture and sound", clip, "video",
           "video/mp4", [], checks)


def audio():
    d = HERE / "packets" / "es-v15-audio-01"
    d.mkdir(parents=True, exist_ok=True)
    take = d / "take.mp3"
    ff("-i", MASTER, "-map", "0:a", "-ac", "1", "-ar", "44100", "-b:a", "96k", take)
    captions = d / "captions.srt"
    captions.write_bytes((E / "captions" / "earth-stops-v7.5.en.srt").read_bytes())
    plan = (E / "voice" / "audition-plan.md").read_text(encoding="utf-8")
    words = d / "pronunciation.md"
    words.write_text(re.search(r"^## 4\..*?(?=^## 5\.)", plan, re.M | re.S).group(0), encoding="utf-8")
    checks = [
        ("w1", "Compare the speech with the captions in SOURCE id=captions, word by word over the whole recording "
               "(cue numbers and times are not spoken; numerals may be read as words). Does the narrator say exactly "
               "those words in that order, with no word added, left out or replaced? Answer no if even one word "
               "differs, and give a finding for each difference with its time and the words heard."),
        ("w2", "Is every word pronounced correctly and clearly, including names, numbers and technical terms, so "
               "that no word could be mistaken for a different word? SOURCE id=pronunciation lists how some items "
               "should be heard. Give a finding with the time for each word that is not."),
        ("w3", "Is the voice free of synthetic artefacts: metallic or robotic timbre, glitches, clicks, warbling, "
               "doubled or swallowed syllables, abrupt changes of voice or loudness?"),
        ("w5", "Are the pauses natural: placed at sentence and clause boundaries, and with no silence longer than "
               "about one and a half seconds inside a sentence?" + TIMES),
        ("w7", "Is the recording clean: no noise, hiss, hum, distortion, clipping or echo?" + TIMES),
        ("w8", "Is the recording complete: nothing in the narration cut off at its start or end, and the music at "
               "the close not stopping abruptly?" + TIMES),
        ("j1", "Are the joins clean: no audible change of voice, tone, level or room sound between one stretch of "
               "narration and the next, and no audible splice? Give a finding for each audible join." + TIMES),
        ("m2", "Is every spoken word easily intelligible over the music and sound effects? Answer no if at any "
               "moment the music or an effect masks a word, with a finding for each." + TIMES),
        ("m4", "UNVALIDATED NOTE. Does the music rise and fall naturally at each pause in the speech, with a "
               "comfortable balance to the narration throughout? Give a finding for each fault." + TIMES),
    ]
    packet("es-v15-audio-01", "The full soundtrack (narration, music and effects) of an English science "
           "documentary, with its captions", take, "audio", "audio/mpeg",
           [("captions", captions), ("pronunciation", words)], checks)


video()
audio()
