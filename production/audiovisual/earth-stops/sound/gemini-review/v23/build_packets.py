"""The one Gemini request for version 8 (master V23): the whole picture with its sound (OWNER_AMENDMENTS_20261223.md,
section DH: at most one Gemini picture request, no retry).  Narration, mix 7 and captions are version 7's, so no sound
request is made: the version 7 sound review (es-v22-audio-01) is tied to the new master by hash, after its decoded sound
is shown to be version 7's sample for sample.  It builds files only: nothing is sent and nothing is reserved.

    python3 -B build_packets.py [MASTER.mp4] [--out DIR]

Refused: a master whose sidecar does not name these bytes, does not state release_master or names another mix; captions
muxed in it that are not the caption file it names, or not version 7's; a frame count or duration other than 13323 at
24 fps; a sound that differs from version 7's; a version 7 sound review that is not the favourable review of its take;
a question that is not the committed rubric's wording; a packet that already has a review folder (one request only).

build-meta.json (beside the packets folder) gives master_duration_s and, for each entry, span_s: the part of this film
it covers.  The release gate reads both (eav/publication_contract.py, model_check).
"""
import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
E = HERE.parents[2]
REPO = E.parents[2]
sys.path.insert(0, str(REPO / "skills/earnalism-audiovisual/software"))
from eav import publication_contract as pc  # noqa: E402

POLICY = REPO / "skills/earnalism-audiovisual/references/provider-spend-policy.json"
RUBRIC = REPO / pc.PANEL_RUBRIC.removeprefix("@repo/")
MODEL = "gemini-3.8-flash"
MIX7 = "c4c668f2892c76661e479a391dbe24d8ab41fb9a19489f89ca6e39ec4dd91e2d"
NOTE = "UNVALIDATED NOTE."
MASTER = E / "master-v23/media/private-master-v23.mp4"
V7_MASTER = E / "master-v22/media/private-master-v22.mp4"
V22 = HERE.parent / "v22"                              # version 7's build record, sound packet and sound result
CONTROLS_PACKET = HERE.parent / "v1/packets/es-vc-film/packet.json"      # the questions, word for word
FRAMES, FPS = 13323, 24
VIDEO_ID, AUDIO_ID = "es-v23-video-01", "es-v22-audio-01"
TITLE = "A complete English science documentary, picture and sound"


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def read(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def ff(*args):
    subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-y", *map(str, args)], check=True)


def probe(path, *args):
    return subprocess.run(["ffprobe", "-v", "error", *args, "-of", "csv=p=0", str(path)], capture_output=True, text=True,
                          check=True).stdout.strip().strip(",")


def cues(text):
    out = []
    for block in re.split(r"\n\s*\n", text.replace("\r", "").strip()):
        lines = block.split("\n")
        out.append((lines[1].strip(), "\n".join(x.rstrip() for x in lines[2:])))
    return out


def check_master(master):
    """(sidecar, muxed caption text, duration in s); SystemExit on any mismatch."""
    if not master.is_file():
        sys.exit(f"REFUSED: there is no master {master.name}")
    side = master.with_name(master.name + ".sidecar.json")
    if not side.is_file():
        side = master.with_suffix(".sidecar.json")
    d = read(side)
    if d["master"]["sha256"] != sha(master):
        sys.exit("REFUSED: the sidecar does not name these master bytes")
    if d.get("release_master") is not True:
        sys.exit("REFUSED: the sidecar does not state a release master; the request is for the final file")
    if d["mix"]["sha256"] != MIX7:
        sys.exit(f"REFUSED: the master's mix is {d['mix']['file']}, not mix 7")
    named = E / "captions" / Path(d["captions"]["file"]).name
    if sha(named) != d["captions"]["sha256"]:
        sys.exit(f"REFUSED: {named.name} is not the caption file the master was built with")
    muxed = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-i", str(master), "-map", "0:s:0", "-f", "srt", "-"],
                           capture_output=True, check=True).stdout.decode("utf-8")
    if not muxed.strip() or cues(muxed) != cues(named.read_text(encoding="utf-8")):
        sys.exit("REFUSED: the captions muxed in the master differ from the caption file (text or cue times)")
    frames = int(probe(master, "-select_streams", "v", "-count_packets", "-show_entries", "stream=nb_read_packets"))
    duration = float(probe(master, "-show_entries", "format=duration"))
    if frames != FRAMES or abs(duration - FRAMES / FPS) > 0.05:
        sys.exit(f"REFUSED: the master has {frames} frames and lasts {duration} s, not {FRAMES} frames at {FPS} fps")
    return d, muxed, duration


def sound_digest(path):
    """sha256 of the first sound stream as decoded, with its rate and channel count."""
    h = hashlib.sha256(probe(path, "-select_streams", "a:0", "-show_entries", "stream=sample_rate,channels").encode())
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-nostdin", "-i", str(path), "-map", "0:a:0", "-f", "s16le", "-"],
                         stdout=subprocess.PIPE)
    size = 0
    for block in iter(lambda: p.stdout.read(1 << 20), b""):
        h.update(block)
        size += len(block)
    if p.wait() or not size:
        sys.exit(f"REFUSED: the sound of {Path(path).name} could not be decoded")
    return h.hexdigest()


def rubric_refusals(mode, asks, result=None):
    """What the release gate's own reader says of these questions; without a result, of favourable answers to them."""
    rubric = read(RUBRIC)
    if rubric.get("schema") != pc.PANEL_RUBRIC_SCHEMA:
        sys.exit("REFUSED: the committed review rubric has another schema")
    if result is None:
        rows = {q["id"]: q for q in rubric["questions"] if q["modality"] == mode}
        answers = [{"id": i, "answer": rows.get(i, {}).get("favourable", "yes"), "note": ""} for i in asks]
        result = {"items": {"answers": answers}, "counts": {"finding_high": 0, "finding_medium": 0}}
    return pc._ai_answer_refusals(rubric, mode, asks, result)


def questions():
    """The picture questions of the controls' packet, checked against the rubric and the policy's validated checks."""
    asks = {c["id"]: c["ask"] for c in read(CONTROLS_PACKET)["checklist"]}
    wanted = {q["id"] for q in read(RUBRIC)["questions"] if q["modality"] == "video"}
    refused = rubric_refusals("video", asks)
    if refused or set(asks) != wanted:
        sys.exit(f"REFUSED: the questions are not the rubric's picture questions: {refused or sorted(wanted ^ set(asks))}")
    relied = read(POLICY)["providers"]["gemini"]["review"]["models"][MODEL]["capability"]["video"]
    if relied["status"] != "validated":
        sys.exit(f"REFUSED: {MODEL} is not validated for video")
    extra = [i for i, a in asks.items() if i not in relied["relied_on_for"] and not a.startswith(NOTE)]
    lost = [i for i in relied["relied_on_for"] if i not in asks]
    if extra or lost:
        sys.exit(f"REFUSED: unmarked questions not validated {extra}; validated checks not asked {lost}")
    return asks


def reused_sound(master, side):
    """The build entry that ties version 7's sound review to this master; SystemExit unless it may be tied."""
    meta = read(V22 / "build-meta.json")
    rows = [p for p in meta["packets"] if p["review_id"] == AUDIO_ID]
    if len(rows) != 1 or meta["mix_sha256"] != side["mix"]["sha256"] or meta["captions_sha256"] != side["captions"]["sha256"]:
        sys.exit("REFUSED: version 7's sound packet was made from another mix or other captions")
    if not V7_MASTER.is_file() or sha(V7_MASTER) != meta["master_sha256"]:
        sys.exit("REFUSED: the version 7 master its sound packet was made from is not on this machine")
    digest = sound_digest(master)
    if digest != sound_digest(V7_MASTER):
        sys.exit("REFUSED: the sound differs from version 7's; its sound review cannot stand for this master")
    packet_dir = V22 / "packets" / AUDIO_ID
    packet = read(packet_dir / "packet.json")
    take = packet_dir / rows[0]["media"]
    result_file = V22 / "results" / AUDIO_ID / "result.json"
    result = read(result_file)
    if not (sha(take) == rows[0]["sha256"] == packet["candidate"]["sha256"] == result["candidate"]["sha256"]):
        sys.exit("REFUSED: the version 7 sound take, packet and result do not name the same bytes")
    asks = {q["id"]: q["ask"] for q in packet["checklist"]}
    refused = rubric_refusals("audio", asks, result)
    if result["status"] != "ok" or result.get("injection_suspected") is not False or refused:
        sys.exit(f"REFUSED: the version 7 sound review is not a favourable finished review: {refused}")
    return dict(rows[0], reused_from="sound/gemini-review/v22", result_sha256_file=sha(result_file),
                sound_pcm_sha256=digest)


def video(master, out, asks):
    d = out / VIDEO_ID
    d.mkdir(parents=True, exist_ok=True)
    clip, log = d / "clip.mp4", d / "x264"
    common = ["-i", master, "-map", "0:v", "-vf", "scale=854:480:flags=lanczos,fps=12", "-c:v", "libx264",
              "-preset", "slow", "-b:v", "96k", "-pix_fmt", "yuv420p", "-passlogfile", log]
    ff(*common, "-pass", "1", "-an", "-f", "null", "-")
    ff(*common, "-pass", "2", "-map", "0:a", "-c:a", "aac", "-b:a", "32k", "-ac", "1", "-ar", "24000", "-sn", clip)
    for f in d.glob("x264*"):
        f.unlink()
    size = clip.stat().st_size
    if size > read(POLICY)["providers"]["gemini"]["review"]["max_media_bytes"]:
        sys.exit(f"REFUSED: clip.mp4 is {size} bytes, over the policy's limit")
    doc = {"schema": "eav.gemini-review-packet/1", "review_id": VIDEO_ID, "kind": "media", "title": TITLE,
           "candidate": {"path": clip.name, "sha256": sha(clip), "role": "video", "mime_type": "video/mp4"},
           "sources": [], "economy_allowed": False, "checklist": [{"id": i, "ask": a} for i, a in asks.items()]}
    (d / "packet.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(VIDEO_ID, clip.name, size, sha(clip))
    return {"review_id": VIDEO_ID, "media": clip.name, "bytes": size, "sha256": sha(clip)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("master", nargs="?", default=str(MASTER))
    ap.add_argument("--out", default=str(HERE / "packets"))
    a = ap.parse_args(argv)
    master, out = Path(a.master).resolve(), Path(a.out).resolve()
    if (out.parent / "results" / VIDEO_ID).exists():
        sys.exit(f"REFUSED: {VIDEO_ID} already has a review folder; one request only, its packet is not rebuilt")
    side, muxed, duration = check_master(master)
    asks = questions()
    sound = reused_sound(master, side)          # before the long encode
    made = [video(master, out, asks), sound]
    span = [0.0, duration]
    meta = {"schema": "earth-stops.gemini-review-build/1", "master_sha256": side["master"]["sha256"],
            "master_duration_s": duration, "mix_sha256": side["mix"]["sha256"], "captions_file": side["captions"]["file"],
            "captions_sha256": side["captions"]["sha256"], "captions_cues": len(cues(muxed)),
            "builder_sha256": sha(Path(__file__)), "sent": False, "packets": [dict(row, span_s=span) for row in made]}
    (out.parent / "build-meta.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
