"""Builds the packets of the mix 3 audio review (advisory). Audio stays in the scratch folder; only packet.json,
the question text and this script are kept in the repository. Deterministic: ffmpeg with -bitexact."""
import hashlib, json, subprocess, sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[6]
SCR = Path("/tmp/claude-0/s/225564268549/scratchpad/sound")
OUT = SCR / "mix3" / "gemini" / "packets"
KEEP = Path(__file__).resolve().parent / "packets"
TIMING = json.loads((REPO / "production/audiovisual/earth-stops/timing/timing-v5.json").read_text())
W = TIMING["words"]
RUBRIC = "mix-listen/1"
ENC = ["-ac", "2", "-ar", "48000", "-c:a", "libmp3lame", "-b:a", "192k", "-map_metadata", "-1", "-bitexact", "-write_xing", "0"]
MASTER3 = SCR / "mix3/mix3-master-24bit.wav"
NARR3 = SCR / "mix3/mix3-narration-at-master-level.wav"
MASTER2 = SCR / "mix2/mix2-master-24bit.wav"

A_START, A_END = 168.21, 187.69
T1 = ("Write in the note of this answer, word for word, every word the narrator says in this recording, in order, exactly "
      "as you hear it, without correcting, completing or guessing from what would make sense; write [unclear] for a word "
      "you cannot make out. Answer yes if all speech was fully intelligible, unclear if any word was not, no if there is "
      "no speech. Give a finding only for a word you could not make out, with its time in seconds from the start of this recording.")
T2 = ("Between about 8.5 s and 11.5 s from the start of this recording the narrator speaks a short interrupting clause. "
      "Is every word of it clearly intelligible over the music and effects? Answer yes if every word is clear, unclear if "
      "some words are only partly intelligible, no if it is not intelligible or not there. In the note list the words you "
      "could hear and any you could not.")
TITLE_A = "A short passage of narration from an English science documentary soundtrack"
TITLE_B = "A passage of an English science documentary soundtrack (narration, music and effects), with the text the narrator was given"

SEGS = [("s1", 0.0, 32.64), ("s2", 32.64, 115.5), ("s3", 115.5, 172.82), ("s4", 172.82, 337.87),
        ("s5", 337.87, 440.4), ("s6", 440.4, 535.583333)]
LISTED = [181.1, 258.9, 283.8, 389.5, 414.3]


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def cut(src, a, b, out, extra=None):
    cmd = ["nice", "-n", "15", "ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{a}", "-t", f"{b - a:.3f}", "-i", str(src)]
    if extra:
        cmd += ["-af", extra]
    subprocess.run(cmd + ENC + [str(out)], check=True)


def words_between(a, b):
    idx = [i for i in range(len(W["text"])) if W["start_s"][i] >= a - 0.001 and W["end_s"][i] <= b + 0.001]
    return idx


def packet(pid, title, mp3, checks, script=None):
    d = OUT / pid
    d.mkdir(parents=True, exist_ok=True)
    (d / "take.mp3").write_bytes(Path(mp3).read_bytes())
    p = {"schema": "eav.gemini-review-packet/1", "review_id": pid, "kind": "media", "title": title,
         "candidate": {"path": "take.mp3", "sha256": sha(d / "take.mp3"), "role": "audio", "mime_type": "audio/mpeg"},
         "sources": [], "checklist": [{"id": i, "ask": a} for i, a in checks]}
    if script:
        (d / "script.md").write_text(script, encoding="utf-8")
        p["sources"] = [{"id": "script", "tier": "primary", "path": "script.md", "sha256": sha(d / "script.md")}]
    (d / "packet.json").write_text(json.dumps(p, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    k = KEEP / pid
    k.mkdir(parents=True, exist_ok=True)
    (k / "packet.json").write_text((d / "packet.json").read_text(), encoding="utf-8")
    if script:
        (k / "script.md").write_text(script, encoding="utf-8")
    return p


def main():
    tmp = OUT.parent / "clips"
    tmp.mkdir(parents=True, exist_ok=True)
    meta = {"rubric_version": RUBRIC, "part_a": {}, "part_b": {}}
    # ---- part A: one clip each, ids neutral and shuffled by hash
    c3, cn, c2, cc = tmp / "a-mix3.mp3", tmp / "a-narr.mp3", tmp / "a-mix2.mp3", tmp / "a-ctrl.mp3"
    cut(MASTER3, A_START, A_END, c3)
    cut(NARR3, A_START, A_END, cn)
    cut(MASTER2, A_START, A_END, c2)
    # control: mix 3 with the words 176.85 to 179.45 s (the parenthetical) silenced (hard gate, 5 ms ramps)
    s, e = 176.80 - A_START, 179.47 - A_START
    cut(MASTER3, A_START, A_END, cc, extra=f"volume='if(between(t,{s:.3f},{e:.3f}),0,1)':eval=frame")
    idx = words_between(A_START, A_END)
    script_clip = " ".join(W["text"][i] for i in idx)
    meta["part_a"]["clip"] = {"start_s": A_START, "end_s": A_END, "words": [idx[0], idx[-1]], "script_text": script_clip}
    for pid, role, mp3, checks in (("es-mix3-a01", "mix3_master", c3, [("t1", T1), ("t2", T2)]),
                                   ("es-mix3-a02", "narration_only", cn, [("t1", T1)]),
                                   ("es-mix3-a03", "mix2_master", c2, [("t1", T1)]),
                                   ("es-mix3-a04", "control_phrase_silenced", cc, [("t1", T1), ("t2", T2)])):
        p = packet(pid, TITLE_A, mp3, checks)
        meta["part_a"][pid] = {"role": role, "candidate_sha256": p["candidate"]["sha256"], "seconds": A_END - A_START}
    # ---- part B
    for sid, a, b in SEGS:
        mp3 = tmp / f"b-{sid}.mp3"
        cut(MASTER3, a, b, mp3)
        idx = words_between(a, b)
        # paragraphs: break after sentence-final words that precede a gap > 0.9 s
        paras, cur = [], []
        for n, i in enumerate(idx):
            cur.append(W["text"][i])
            if n + 1 < len(idx) and W["start_s"][idx[n + 1]] - W["end_s"][i] > 0.9:
                paras.append(" ".join(cur)); cur = []
        paras.append(" ".join(cur))
        script = "\n\n".join(paras) + "\n"
        gaps = [round(g - a, 1) for g in LISTED if a < g < b]
        gtxt = ("At about " + ", ".join(f"{g} s" for g in gaps) + " from the start of this recording the narration pauses between "
                "passages; listen closely to those pauses, and to any other pause longer than half a second."
                if gaps else "Listen to every pause longer than half a second, within and between passages.")
        checks = [
            ("m1", "Compare the speech with the text in SOURCE id=script, word by word. Does the narrator say exactly those words in that "
                   "order, with no word added, left out, repeated or replaced, with the music and effects present? Answer no if even one "
                   "word differs, and give a finding for each difference with its time in seconds from the start of this recording and "
                   "the words heard against the words of the text."),
            ("m2", "Is every spoken word easily intelligible over the music and sound effects? Answer no if at any moment a word is hard "
                   "to understand because of the music or an effect, and give a finding for each such moment with its time in seconds "
                   "from the start of this recording."),
            ("m3", "Is the recording free of audible defects: a click or pop, a dropout, clipping or distortion, pumping (the music "
                   "surging or dipping in step with the speech), an abrupt start or end of a musical or sound element, hum or rumble? "
                   "Give a finding with its time in seconds from the start of this recording for each fault."),
            ("m4", "Does the music under and around the narration rise and fall naturally at each pause in the speech, with no sudden "
                   "jump, dip, cut or surge? " + gtxt + " Give a finding with its time in seconds from the start of this recording "
                   "for each pause that sounds unnatural."),
        ]
        p = packet(f"es-mix3-b-{sid}", TITLE_B, mp3, checks, script)
        meta["part_b"][sid] = {"start_s": a, "end_s": b, "seconds": round(b - a, 3), "words": [idx[0], idx[-1]],
                               "listed_gaps_in_recording_s": gaps, "candidate_sha256": p["candidate"]["sha256"]}
    (KEEP.parent / "build-meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in meta["part_b"].items()}, indent=0)[:1500])


main()
