"""The two Gemini review packets for the final master V20 (OWNER_AMENDMENTS_20261223.md, section CP): one request for the
whole picture with its sound, one for the whole sound.  It builds files only: nothing is sent and nothing is reserved.

    python3 -B build_packets.py [MASTER.mp4] [--out DIR] [--expect-mix SHA256] [--short S1.mp4 --short S2.mp4]

With --short (given twice, the Shorts of release/cut_shorts_v20.py, each with its .json record and .srt beside it, cut
from this master), the one audio request carries the film's whole sound, then each Short's sound, and the captions source
goes on with each Short's cues moved to where it starts.  Together: under 600 s and at most 10,000,000 bytes.

The master is taken only when its sidecar names these bytes, states release_master and names mix 7 (--expect-mix: for a
test on an older master, with --out somewhere else).  The captions are the subtitle track muxed into the master, cue
times and all, and must equal cue for cue the caption file the sidecar names, at the sha256 it names.

Questions: the checks the policy records as validated for gemini-3.8-flash (video k2 k3 k4, audio w1 w2 w3 w5 w8), and a
few marked UNVALIDATED NOTE, whose answers are notes only.  The builder reads the policy and refuses when a question
without that mark is not on its modality's list.
"""
import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
E = HERE.parents[2]
REPO = E.parents[2]
POLICY = REPO / "skills/earnalism-audiovisual/references/provider-spend-policy.json"
MODEL = "gemini-3.8-flash"
MIX7 = "c4c668f2892c76661e479a391dbe24d8ab41fb9a19489f89ca6e39ec4dd91e2d"
NOTE = "UNVALIDATED NOTE."
TIMES = " Give times in seconds from the start of this recording."


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def ff(*args):
    subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-y", *map(str, args)], check=True)


def cues(text):
    out = []
    for block in re.split(r"\n\s*\n", text.replace("\r", "").strip()):
        lines = block.split("\n")
        out.append((lines[1].strip(), "\n".join(x.rstrip() for x in lines[2:])))
    return out


def check_master(master, expect_mix):
    """The sidecar's record of this master and the muxed caption text; SystemExit on any mismatch."""
    side = master.with_name(master.name + ".sidecar.json")
    if not side.is_file():
        side = master.with_suffix(".sidecar.json")
    d = json.loads(side.read_text(encoding="utf-8"))
    if d["master"]["sha256"] != sha(master):
        sys.exit("REFUSED: the sidecar does not name these master bytes")
    if d.get("release_master") is not True:
        sys.exit("REFUSED: the sidecar does not state a release master; the two requests are for the final file")
    if d["mix"]["sha256"] != expect_mix:
        sys.exit(f"REFUSED: the master's mix is {d['mix']['file']}, not the expected one")
    named = E / "captions" / Path(d["captions"]["file"]).name
    if sha(named) != d["captions"]["sha256"]:
        sys.exit(f"REFUSED: {named.name} is not the caption file the master was built with")
    muxed = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-i", str(master), "-map", "0:s:0", "-f", "srt", "-"],
                           capture_output=True, check=True).stdout.decode("utf-8")
    if not muxed.strip() or cues(muxed) != cues(named.read_text(encoding="utf-8")):
        sys.exit("REFUSED: the captions muxed in the master differ from the caption file (text or cue times)")
    return d, muxed


def packet(pid, title, media, role, mime, sources, checks):
    relied = json.loads(POLICY.read_text())["providers"]["gemini"]["review"]["models"][MODEL]["capability"][role]
    if relied["status"] != "validated":
        sys.exit(f"REFUSED: {MODEL} is not validated for {role}")
    extra = [i for i, a in checks if i not in relied["relied_on_for"] and not a.startswith(NOTE)]
    lost = [i for i in relied["relied_on_for"] if i not in [c[0] for c in checks]]
    if extra or lost:
        sys.exit(f"REFUSED: {role}: unmarked questions not validated {extra}; validated checks not asked {lost}")
    d = media.parent
    doc = {"schema": "eav.gemini-review-packet/1", "review_id": pid, "kind": "media", "title": title,
           "candidate": {"path": media.name, "sha256": sha(media), "role": role, "mime_type": mime},
           "sources": [{"id": i, "tier": "primary", "path": p.name, "sha256": sha(p)} for i, p in sources],
           "economy_allowed": False, "checklist": [{"id": i, "ask": a} for i, a in checks]}
    (d / "packet.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    size = media.stat().st_size
    if size > 10_000_000:
        sys.exit(f"REFUSED: {media.name} is {size} bytes, over the policy's 10,000,000")
    print(pid, media.name, size, sha(media))
    return {"review_id": pid, "media": media.name, "bytes": size, "sha256": sha(media)}


def video(master, out):
    d = out / "es-v20-video-01"
    d.mkdir(parents=True, exist_ok=True)
    clip, log = d / "clip.mp4", d / "x264"
    common = ["-i", master, "-map", "0:v", "-vf", "scale=854:480:flags=lanczos,fps=12", "-c:v", "libx264",
              "-preset", "slow", "-b:v", "96k", "-pix_fmt", "yuv420p", "-passlogfile", log]
    ff(*common, "-pass", "1", "-an", "-f", "null", "-")
    ff(*common, "-pass", "2", "-map", "0:a", "-c:a", "aac", "-b:a", "32k", "-ac", "1", "-ar", "24000", "-sn", clip)
    for f in d.glob("x264*"):
        f.unlink()
    # k2 to k4 and the two notes word for word as in the controls' packet (v1)
    old = json.loads((HERE.parent / "v1" / "packets" / "es-vc-film" / "packet.json").read_text(encoding="utf-8"))
    checks = [(c["id"], c["ask"]) for c in old["checklist"]]
    return packet("es-v20-video-01", "A complete English science documentary, picture and sound", clip, "video",
                  "video/mp4", [], checks)


RATE = 44100          # the take's sample rate; offsets are counted in decoded samples, mono 16-bit


def seconds(stamp):
    h, m, s = stamp.strip().replace(",", ".").split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def srt_time(t):
    ms = round(t * 1000)
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def check_shorts(files, side):
    """[(mp4, srt)] of the two Shorts; SystemExit unless each is the file its record names, cut from this master."""
    if len(files) != 2:
        sys.exit("REFUSED: --short is given twice (the two Shorts) or not at all")
    out = []
    for f in files:
        mp4 = Path(f).resolve()
        rec = json.loads(mp4.with_suffix(".json").read_text(encoding="utf-8"))
        srt = mp4.with_suffix(".srt")
        if rec["sha256"] != sha(mp4) or rec["srt_sha256"] != sha(srt):
            sys.exit(f"REFUSED: {mp4.name} or its captions are not the files its record names")
        if rec["master"]["sha256"] != side["master"]["sha256"]:
            sys.exit(f"REFUSED: {mp4.name} was not cut from this master")
        out.append((mp4, srt))
    if out[0][0] == out[1][0]:
        sys.exit("REFUSED: the same Short was given twice")
    return out


def pcm(path):
    return subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-i", str(path), "-map", "0:a:0", "-ac", "1", "-ar",
                           str(RATE), "-f", "s16le", "-"], capture_output=True, check=True).stdout


def joined(master, muxed, shorts, take):
    """Writes `take` as the film's sound then each Short's; returns (captions text, start of each part in s, total s)."""
    blocks = [f"{t}\n{body}" for t, body in cues(muxed)]
    sound, starts = bytearray(pcm(master)), [0.0]
    for mp4, srt in shorts:
        at = len(sound) / 2 / RATE
        starts.append(at)
        sound += pcm(mp4)
        for stamps, body in cues(srt.read_text(encoding="utf-8")):
            a, b = (seconds(x) + at for x in stamps.split(" --> "))
            blocks.append(f"{srt_time(a)} --> {srt_time(b)}\n{body}")
    total = len(sound) / 2 / RATE
    if total >= 600:
        sys.exit(f"REFUSED: the joined recording runs {total:.1f} s; it must be under 600 s")
    subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-y", "-f", "s16le", "-ar", str(RATE), "-ac", "1", "-i",
                    "pipe:0", "-b:a", "96k", str(take)], input=bytes(sound), check=True)
    return "".join(f"{n}\n{b}\n\n" for n, b in enumerate(blocks, 1)), starts, total


def audio(master, out, muxed, shorts=()):
    d = out / "es-v20-audio-01"
    d.mkdir(parents=True, exist_ok=True)
    take = d / "take.mp3"
    text, starts, total = muxed, [0.0], None
    if shorts:
        text, starts, total = joined(master, muxed, shorts, take)
    else:
        ff("-i", master, "-map", "0:a", "-ac", "1", "-ar", str(RATE), "-b:a", "96k", take)
    captions = d / "captions.srt"
    captions.write_text(text, encoding="utf-8")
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
        ("w8", "Is the recording complete: it starts at the first word of the text and ends after the last word, with "
               "no word cut off at the start or the end? Music before, between or after the words is expected."),
        ("j1", NOTE + " Are there audible joins: a change of voice, tone, level or room sound between one stretch of "
               "narration and the next, or a splice?" + TIMES),
        ("m2", NOTE + " Is every spoken word easily intelligible over the music and sound effects? If not, give the "
               "time of each masked word." + TIMES),
    ]
    title = "The full soundtrack (narration, music and effects) of an English science documentary, with its captions"
    if shorts:
        title = ("The soundtrack of an English science documentary, then of two short cuts of it (narration, music "
                 "and effects), with captions")
        checks.append(("p3", NOTE + " This recording has three parts, played one after another with no gap added: "
                       f"part 1, the whole film, starts at {starts[0]:.1f} s; part 2, a short cut of the film, starts "
                       f"at {starts[1]:.1f} s; part 3, a second short cut, starts at {starts[2]:.1f} s. Parts 2 and 3 "
                       "repeat passages of the film, and SOURCE id=captions gives their cues again at these times, so "
                       "that repetition is intended. Does each part start and end cleanly, with no word cut off and no "
                       "sudden unwanted jump?" + TIMES))
    checks.append(("s1", NOTE + " Give one mark from 0 to 10 for the quality of the voice, the music and the captions "
                   "of this recording, taken together. Anchors: 0 = unusable: the voice is broken or hard to follow, "
                   "the music is harsh or buries the words, the captions are wrong or missing. 5 = usable with plain "
                   "faults in the voice, music or captions that an ordinary listener would notice and mind. 10 = "
                   "excellent: a natural, clear, engaging voice; music that fits and never covers a word; captions "
                   "that match the speech exactly and keep time with it. Answer yes and write the note as \"mark: N\" "
                   "followed by your reasons, under 500 characters in all."))
    made = packet("es-v20-audio-01", title, take, "audio", "audio/mpeg",
                  [("captions", captions), ("pronunciation", words)], checks)
    if shorts:
        made.update(seconds=round(total, 3), part_starts_s=[round(x, 3) for x in starts],
                    shorts=[{"file": m.name, "sha256": sha(m), "srt_sha256": sha(s)} for m, s in shorts])
    return made


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("master", nargs="?", default=str(E / "master-v20/media/private-master-v20.mp4"))
    ap.add_argument("--out", default=str(HERE / "packets"))
    ap.add_argument("--expect-mix", default=MIX7)
    ap.add_argument("--short", action="append", default=[], metavar="FILE")
    a = ap.parse_args()
    master, out = Path(a.master).resolve(), Path(a.out).resolve()
    side, muxed = check_master(master, a.expect_mix)
    shorts = check_shorts(a.short, side) if a.short else []
    made = [video(master, out), audio(master, out, muxed, shorts)]
    meta = {"schema": "earth-stops.gemini-review-build/1", "master_sha256": side["master"]["sha256"],
            "mix_sha256": side["mix"]["sha256"], "captions_file": side["captions"]["file"],
            "captions_sha256": side["captions"]["sha256"], "captions_cues": len(cues(muxed)),
            "builder_sha256": sha(Path(__file__)), "sent": False, "packets": made}
    (out.parent / "build-meta.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
