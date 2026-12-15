"""A derived language's shot inputs and the source media it reuses (P4, shared visuals).

A derived language keeps the source language's pictures. Its shot plan is the source's, laid again on the derived
language's own measured narration timing:

  parent_media  the media the source language picked for a scene: per shot, its still, its imported Wan chain and its
                depth map, each by job and sha256 (read only; nothing is written to the source root);
  derive_input  the derived scene's planner input: the source's shots with the same subjects, framing, motion and
                camera, and their beats re-mapped by sentence onto the derived timing. It is a proposal. Nothing here
                approves it and it never adds or removes a shot;
  write_input   writes that proposal only where no input exists (the reviewer then reads, edits and approves it);
  adopt_spec    the `eav adopt` spec that binds each derived shot to the source's exact picked sha256, at 0 CU.

R13 (`shotplan.check(..., shared=parent_media)`) proves the source media cover the derived timing.
"""
import copy
import json
from pathlib import Path

from . import shotplan
from .record import sha256_file

TERMINAL = (".", "!", "?", "।", "॥", "…")   # . ! ? । ॥ …: a beat ending in one ends a sentence
DROPPED = ("timing", "length_s", "approved")   # the derived scene is measured on its own timing


class MissingMedia(ValueError):
    """A shot of the source language has no picked media yet, so nothing can be shared."""


def _sentences(bt: list) -> list:
    """[[beat index, ...]] of each sentence: a sentence ends at a beat whose text ends in sentence punctuation."""
    out, cur = [], []
    for i, b in enumerate(bt):
        cur.append(i)
        if i == len(bt) - 1 or b["text"].rstrip().rstrip(shotplan._CLOSERS).endswith(TERMINAL):
            out.append(cur)
            cur = []
    return out


def _end_beat(j: int, sent_of: dict, ps: list, cs: list):
    """The derived beat that ends where the source beat j ends; None when a cut inside a sentence cannot be made."""
    si, o = sent_of[j]
    m, k = len(ps[si]), len(cs[si])
    if o == m - 1:
        return cs[si][-1]
    if k < 2:
        return None
    q = min(k - 1, max(1, int((o + 1) * k / m + 0.5)))
    return cs[si][q - 1]


def derive_input(parent_input: dict, parent_text: str, parent_timing: list, child_text: str, child_timing: list,
                 scene_id: str = None) -> tuple:
    """(derived planner input, []) or (None, [reasons]). The shots keep every field but `beats`; a shot's beat range
    covering sentences i..j of the scene maps to the derived beats of sentences i..j (a cut inside a sentence keeps its
    relative place). `peak.at` moves to the same place of the same beat. The derived text must have the source's
    sentence count and every shot must keep at least one beat; otherwise nothing is derived and the reasons say why."""
    sid = scene_id or parent_input.get("scene_id") or "?"
    try:
        pb = shotplan.beats(parent_text, parent_timing)
        cb = shotplan.beats(child_text, child_timing)
    except ValueError as e:
        return None, [f"scene {sid}: {e}"]
    ps, cs = _sentences(pb), _sentences(cb)
    if len(ps) != len(cs):
        return None, [f"scene {sid}: the source text has {len(ps)} sentence(s) and the derived text {len(cs)}; shots are "
                      "mapped sentence by sentence, so the derived text must be aligned sentence for sentence"]
    sent_of = {b: (si, o) for si, bs in enumerate(ps) for o, b in enumerate(bs)}
    shots_in = parent_input.get("shots")
    if not isinstance(shots_in, list) or not shots_in:
        return None, [f"scene {sid}: the source planner input has no shots"]
    reasons, shots, mapped, nxt, prev_end = [], [], {}, 0, -1
    for i, si in enumerate(shots_in, 1):
        shot = copy.deepcopy(si)
        b = si.get("beats")
        if b == "tail":
            shots.append(shot)
            continue
        if not isinstance(b, list) or len(b) != 2 or b[0] != nxt or b[1] < b[0] or b[1] >= len(pb):
            return None, [f"scene {sid}: source shot {i} beats {b!r} do not tile the source beats"]
        nxt = b[1] + 1
        end = _end_beat(b[1], sent_of, ps, cs)
        if end is None:
            reasons.append(f"scene {sid}: shot {i} ends inside sentence {sent_of[b[1]][0] + 1}, which has one beat in the "
                           "derived timing, so the shot would get no beat")
            continue
        if end <= prev_end:
            reasons.append(f"scene {sid}: shot {i} would get no beat on the derived timing (its range collapses into "
                           "the previous shot's)")
            continue
        shot["beats"] = [prev_end + 1, end]
        mapped[i] = (b, shot["beats"])
        prev_end = end
        shots.append(shot)
    if reasons:
        return None, reasons
    if prev_end != len(cb) - 1:
        return None, [f"scene {sid}: the derived shots end at beat {prev_end}, not at the derived text's last beat {len(cb) - 1}"]
    out = {k: copy.deepcopy(v) for k, v in parent_input.items() if k not in DROPPED + ("shots", "peak")}
    out["shots"] = shots
    if "peak" in parent_input:
        out["peak"] = _peak(parent_input.get("peak"), pb, cb, sent_of, ps, cs, mapped)
    return out, []


def _peak(peak, pb, cb, sent_of, ps, cs, mapped):
    """`peak` with `at` moved to the same relative place of the corresponding derived beat."""
    if not isinstance(peak, dict) or not isinstance(peak.get("at"), (int, float)) or peak.get("shot") not in mapped:
        if isinstance(peak, dict) and isinstance(peak.get("at"), (int, float)) and pb:   # the tail shot: after the last word
            return {**peak, "at": round(peak["at"] - pb[-1]["end"] + cb[-1]["end"], 3)}
        return copy.deepcopy(peak)
    at = peak["at"]
    (lo, hi), (dlo, dhi) = mapped[peak["shot"]]
    b = min(range(lo, hi + 1), key=lambda x: 0 if pb[x]["start"] <= at <= pb[x]["end"]
            else min(abs(at - pb[x]["start"]), abs(at - pb[x]["end"])))
    width = pb[b]["end"] - pb[b]["start"]
    frac = min(1.0, max(0.0, (at - pb[b]["start"]) / width)) if width > 0 else 0.0
    si, o = sent_of[b]
    d = min(dhi, max(dlo, cs[si][min(len(cs[si]) - 1, int(o * len(cs[si]) / len(ps[si])))]))
    return {**peak, "at": round(cb[d]["start"] + frac * (cb[d]["end"] - cb[d]["start"]), 3)}


def write_input(child_film_dir, sid: str, doc: dict):
    """Write the derived planner input where none exists: its path, or None when the reviewer's file is already
    there (it is never overwritten). It carries no approval, and approval of the derived plan stays the reviewer's."""
    p = shotplan.paths(child_film_dir, sid)["input"]
    if p.exists():
        return None
    doc = {k: v for k, v in doc.items() if k != "approved"}
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return p


def parent_media(parent_rec, film_no: int, sid: str) -> dict:
    """{shot n: {"motion", "still", "clip", "depth"}} of the source language's approved scene, from its recorded picks
    and imported clips. still {job_id, key, file, sha256}; clip {job_id, key, sha256, frames, takes: [{key, job_id,
    sha256, frames}]} (the whole chain: `frames` is what it plays); depth {job_id, key, file, sha256, still_sha256}.
    MissingMedia when a glide or static shot has no picked still or a Wan shot no clip chain yet."""
    from . import cli, film
    root, t = Path(parent_rec.root), cli._film_target(film_no)
    sp = shotplan.require_approved(root / "film" / t, sid)
    picks = cli._scene_picks(parent_rec, t, sid)
    items = cli._film_clip_items(parent_rec, t)
    maps = cli._depth_maps(parent_rec, t)
    shas = {a["path"]: a["sha256"] for a in parent_rec.data["artifacts"]}
    out = {}
    for s in sp["shots"]:
        n, key = s["n"], f"{sid}-{s['n']}"
        m = {"motion": s["motion"], "still": None, "clip": None, "depth": None}
        if s["motion"] == "hosted":   # a hosted clip is imported by hash per language (terms, credit caps, gates), never copied
            raise MissingMedia(f"shot {n} of scene {sid} is a hosted shot: hosted clips are not carried to a derived "
                               "language in v1; plan the derived language's shot as glide or static, or import its own "
                               "hosted clip with import-hosted (references/hosted-clips.md)")
        if s["motion"] == "sketch":   # its label is drawn into the clip: a derived language imports its own sketch clip
            raise MissingMedia(f"shot {n} of scene {sid} is a sketch shot: sketch clips are not carried to a derived "
                               "language in v1 (the label is drawn into the clip); import the derived language's own "
                               "sketch clip with import-sketch (references/film-recipe.md \"Sketch shots\")")
        if s["motion"] == "wan":
            try:
                chain = film.pick_wan_clips([c["item"] for c in items.values()], sid, n)
            except ValueError as e:
                raise MissingMedia(f"shot {n} of scene {sid} has no imported Wan clip chain: {e}") from None
            takes = []
            for k, ck in enumerate(chain):
                jid = items[ck]["job_id"]
                rel = f"film_clips/{jid}/clips/{ck}.mp4"
                if rel not in shas or not (root / rel).is_file():
                    raise MissingMedia(f"shot {n} of scene {sid}: clip {rel} is not on record")
                takes.append({"key": ck, "job_id": jid, "sha256": shas[rel],
                              "frames": film._probe_video(root / rel)["frames"] - (1 if k else 0)})
            m["clip"] = {"job_id": takes[0]["job_id"], "key": takes[0]["key"], "sha256": takes[0]["sha256"],
                         "frames": sum(x["frames"] for x in takes), "takes": takes}
        else:
            pick = picks.get(key)
            if pick is None:
                raise MissingMedia(f"shot {n} of scene {sid} has no picked still ({key}) in the source language yet")
            m["still"] = {"job_id": pick["job_id"], "key": key, "file": Path(pick["path"]).name, "sha256": pick["sha256"]}
            dm = maps.get((f"{key}.png", pick["sha256"]))
            if dm is not None:
                dm = Path(dm)
                rel = dm.relative_to(root).as_posix()
                m["depth"] = {"job_id": dm.parent.parent.name, "key": key, "file": dm.name,
                              "sha256": shas.get(rel) or sha256_file(dm), "still_sha256": pick["sha256"]}
        out[n] = m
    return out


def adopt_spec(parent_root, child_sp: dict, media: dict) -> dict:
    """An `eav adopt` spec of the `record` kind: each shot of the derived plan bound to the exact picked sha256 of
    the source's media. Jobs are named in "sources" by the source root's absolute path (verified against that record
    when adopted); there is no "reason" and no hand-copied file. ValueError when a shot has no media to bind."""
    sid, spec = child_sp["scene_id"], {"scene": child_sp["scene_id"], "sources": {}, "stills": {}, "clips": {}, "depth": {}}
    def src(jid):
        spec["sources"].setdefault(jid, {"root": str(Path(parent_root).resolve())})
        return jid
    for s in child_sp["shots"]:
        n, key = s["n"], f"{sid}-{s['n']}"
        m = media.get(n)
        if m is None or m.get("motion") != s["motion"]:
            raise ValueError(f"shot {n} of scene {sid} has no source media of motion {s['motion']}")
        if s["motion"] == "wan":
            clip = m.get("clip")
            jobs = {t["job_id"] for t in (clip or {}).get("takes") or []}
            if not clip or len(jobs) != 1:
                raise ValueError(f"wan shot {n} of scene {sid}: its source chain is missing or spans several jobs")
            spec["clips"][str(n)] = {"job": src(clip["job_id"]), "takes": [t["key"] for t in clip["takes"]],
                                     "sha256": [t["sha256"] for t in clip["takes"]]}
            continue
        st = m.get("still")
        if not st:
            raise ValueError(f"shot {n} of scene {sid} has no picked still to bind")
        spec["stills"][key] = {"job": src(st["job_id"]), "file": st["file"], "sha256": st["sha256"]}
        dp = m.get("depth")
        if s["motion"] == "glide" and not (s.get("camera") or {}).get("flat"):
            if not dp:
                raise ValueError(f"glide shot {n} of scene {sid} has no depth map to bind")
            spec["depth"][key] = {"job": src(dp["job_id"]), "file": dp["file"], "sha256": dp["sha256"],
                                  "still_sha256": dp["still_sha256"]}
    return {k: v for k, v in spec.items() if v or k in ("scene", "sources")}
