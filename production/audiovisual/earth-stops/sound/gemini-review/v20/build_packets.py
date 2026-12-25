"""The two Gemini review packets for the final master V20 (OWNER_AMENDMENTS_20261223.md, section CP): one request for the
whole picture with its sound, one for the whole sound.  It builds files only: nothing is sent and nothing is reserved.

    python3 -B build_packets.py [MASTER.mp4] [--out DIR] [--expect-mix SHA256]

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


def audio(master, out, muxed):
    d = out / "es-v20-audio-01"
    d.mkdir(parents=True, exist_ok=True)
    take = d / "take.mp3"
    ff("-i", master, "-map", "0:a", "-ac", "1", "-ar", "44100", "-b:a", "96k", take)
    captions = d / "captions.srt"
    captions.write_text(muxed, encoding="utf-8")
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
    return packet("es-v20-audio-01", "The full soundtrack (narration, music and effects) of an English science "
                  "documentary, with its captions", take, "audio", "audio/mpeg",
                  [("captions", captions), ("pronunciation", words)], checks)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("master", nargs="?", default=str(E / "master-v20/media/private-master-v20.mp4"))
    ap.add_argument("--out", default=str(HERE / "packets"))
    ap.add_argument("--expect-mix", default=MIX7)
    a = ap.parse_args()
    master, out = Path(a.master).resolve(), Path(a.out).resolve()
    side, muxed = check_master(master, a.expect_mix)
    made = [video(master, out), audio(master, out, muxed)]
    meta = {"schema": "earth-stops.gemini-review-build/1", "master_sha256": side["master"]["sha256"],
            "mix_sha256": side["mix"]["sha256"], "captions_file": side["captions"]["file"],
            "captions_sha256": side["captions"]["sha256"], "captions_cues": len(cues(muxed)),
            "builder_sha256": sha(Path(__file__)), "sent": False, "packets": made}
    (out.parent / "build-meta.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
