"""The score arc: one motif seed and one prompt anchor for the whole film, the recap bed and cliffhanger sting at
the episode edges and an end sting (design 4.5). It is a PROPOSAL document the owner confirms later; nothing here
decides, composes, calls a provider or writes more than a proposal.

Everything is derived: the seed from content hashes (edition, pack id, pack version), the scene moods from the cast
document's narration_moods, the palette, anchor and edge lengths from the confirmed style pack. No clock, no
randomness, no network. A scene that already has a score (an imported music job, or specs/<sid>.cue.json) is never
touched: it is listed in skip_scenes, gets no music spec and no edge cue. A title with no confirmed arc is not
affected at all: no other module imports this one, and the proposal changes nothing until it is confirmed and built.
The local VCSL route composes nothing priced; the ACE-Step route is priced from rates.json by `music_jobs`, the one
function the quote and the build both call."""
import hashlib
import json
from pathlib import Path

from . import colab_jobs, cue, episodes, expressive, filmestimate, makestate, record
from .record import Record

SCHEMA = "eav.score-arc/1"
VERSION = "1"
ROUTE_LOCAL = "vcsl"
ROUTE_PAID = "ace-step"
ROUTE_EXISTING = "existing"
SLOT = "score_arc"
INPUT_FILE = Path("make") / "inputs" / "score-arc.json"
MOTIF_LEN = 6
DEGREES = 7
_MOODS = (expressive.CALM,) + tuple(expressive.NARRATION_MOODS)


def motif_seed(edition_id, pack_id, pack_version) -> int:
    """int(sha256("<edition>:<pack>:<version>")[:8], 16): the same inputs always give the same seed."""
    digest = hashlib.sha256(f"{edition_id}:{pack_id}:{pack_version}".encode("utf-8")).hexdigest()
    return int(digest[:8], 16)


def sha256_doc(doc) -> str:
    """The sha256 of a document exactly as it is written under make/inputs (sorted keys, indent 2, final newline)."""
    return hashlib.sha256(_dump(doc).encode("utf-8")).hexdigest()


def _dump(doc) -> str:
    return json.dumps(doc, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def _canon(doc) -> str:
    return hashlib.sha256(json.dumps(doc, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def _scenes(plan) -> list:
    """The plan's scenes in film order: plan.json ({"plan": {"films": [...]}}) or its inner {"films": [...]}."""
    films = ((plan or {}).get("plan") or plan or {}).get("films")
    if not isinstance(films, list):
        raise ValueError("the plan has no films; run plan first")
    return [sc for f in films for sc in f.get("scenes") or []]


def _degrees(seed: int) -> list:
    """MOTIF_LEN scale degrees of the mode (1..7) from the seed: the motif starts on the tonic and never repeats a
    degree twice in a row."""
    out, state = [1], seed
    while len(out) < MOTIF_LEN:
        state = (state * 1103515245 + 12345) % (1 << 31)
        d = 1 + (state >> 8) % DEGREES
        if d != out[-1]:
            out.append(d)
    return out


def _motif(seed: int, palette: dict) -> dict:
    moods = [m for m in _MOODS if m in palette]
    home = palette[moods[seed % len(moods)]]
    return {"seed": seed, "tonic": home["tonic"], "mode": home["mode"], "tempo_bpm": home["tempo_bpm"],
            "degrees": _degrees(seed)}


def scene_moods(cast_doc, sids) -> dict:
    """{scene id: the most frequent narration mood of its units}, calm when a scene has no unit or no cast. Units
    are keyed <scene id>-<n>; a unit without a narration mood reads as calm. A tie goes to the calmer mood."""
    moods = (cast_doc or {}).get("narration_moods") or {}
    keys = set((cast_doc or {}).get("units") or {}) | set(moods)
    out = {}
    for sid in sids:
        count = {}
        for k in keys:
            if k.split("-")[0] == sid:
                m = moods.get(k, expressive.CALM)
                count[m] = count.get(m, 0) + 1
        out[sid] = max(count, key=lambda m: (count[m], -_MOODS.index(m) if m in _MOODS else -len(_MOODS))) \
            if count else expressive.CALM
    return out


def scored_scenes(root, sids) -> set:
    """The scenes of `sids` that already have a score: an imported (or adopted) music job bound to the scene in the
    record, or specs/<sid>.cue.json. A superseded, closed or retired job scores nothing."""
    root = Path(root)
    done = {s for s in sids if (root / "specs" / f"{s}.cue.json").is_file()}
    if not (root / record.FILENAME).is_file():
        return done
    data = Record.load(root).data     # an unreadable record raises: a scored scene is never silently missed
    events = data.get("events") or []
    detail = {}
    for e in events:
        if e.get("stage") == "cli" and e.get("result") == "job_target":
            detail[e["detail"]["job_id"]] = e["detail"]
    ended = {e["detail"].get("job_id") for e in events if e.get("stage") == "job"
             and e.get("result") in ("superseded", "closed")}
    for e in events:
        if e.get("stage") == "job" and e.get("result") == "retired":
            ended |= set(e["detail"].get("jobs") or [])
    accepted = {e["detail"].get("job_id") for e in events if e.get("stage") == "import" and e.get("result") == "accepted"}
    for a in data.get("artifacts") or []:
        m = a.get("meta") or {}
        if m.get("job_kind") != "music" or m.get("job_id") in ended:
            continue
        if a.get("kind") == "colab_job" and m.get("job_id") not in accepted:
            continue
        d = detail.get(m.get("job_id")) or {}
        done |= {s for s in ([d["scene"]] if d.get("scene") else d.get("scenes") or []) if s in sids}
    return done


def propose(root, pack, plan, cast_doc, edition_id) -> dict:
    """The arc proposal for the title at `root` from the (confirmed) style pack document `pack`, the plan, the cast
    document (or None) and the source's edition id. Deterministic; writes nothing."""
    sc = pack["score"]
    order = [s["scene_id"] for s in _scenes(plan)]
    seed = motif_seed(edition_id, pack["id"], pack["version"])
    moods = scene_moods(cast_doc, order)
    skip = sorted(scored_scenes(root, order))
    route = ROUTE_EXISTING if order and len(skip) == len(order) else sc["route"]
    return {"schema": SCHEMA, "version": VERSION, "status": "proposal", "decision": None,
            "route": route,
            "motif": _motif(seed, sc["palette"]),
            "prompt_anchor": sc["anchor"],
            "scenes": {sid: {"mood": moods[sid], "palette": dict(sc["palette"][moods[sid]])} for sid in order},
            "edges": dict(sc["edges"]),
            "skip_scenes": skip,
            "bound": {"style_pack": _canon(pack), "plan": _canon(plan),
                      "cast": _canon(cast_doc) if cast_doc is not None else None}}


def write(root, arc) -> dict:
    """Write the proposal to make/inputs/score-arc.json and record it in the score_arc slot, status 'proposed'. It
    can never record more than a proposal: confirmation is the owner's, through make-confirm."""
    root = Path(root)
    path = root / INPUT_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(_dump(arc), encoding="utf-8")
    return makestate.set_input(root, SLOT, path, SCHEMA, VERSION, status="proposed")


def _words(entry) -> str:
    return f"{entry['instrumentation']}, {entry['tonic']} {entry['mode']}, {entry['tempo_bpm']:g} bpm"


def music_spec(arc, sid, seconds):
    """The scene's music.json for the ACE-Step route: three items (drone, solo, phrase), each prompt the arc's
    anchor then the palette words, seed motif.seed + k, duration `seconds`. None for a scene already scored or a
    route that is not ace-step."""
    if arc.get("route") != ROUTE_PAID or sid in (arc.get("skip_scenes") or []):
        return None
    entry = arc["scenes"][sid]["palette"]
    base = arc["motif"]["seed"]
    return {"scene": sid, "items": [
        {"key": f"{sid}-{role}-{base + k}", "role": role,
         "prompt": f"{arc['prompt_anchor']}; {_words(entry)}, {role}",
         "seed": base + k, "duration_s": seconds} for k, role in enumerate(cue.ROLES)]}


def _ends(starts_s, length_s) -> list:
    if isinstance(length_s, (list, tuple)):
        return [a + b for a, b in zip(starts_s, length_s)]
    return list(starts_s[1:]) + [length_s]


def edge_cues(arc, episodes_plan, starts_s, length_s) -> list:
    """The cues at the episode edges, in seconds on the scene timeline `starts_s` is on (film order, scene starts
    without the title card). `length_s` is each scene's length (a list) or the film's last scene end (a number).
    recap_bed: the first recap_bed_s of episode k+1's first scene; cliffhanger_sting: ending at the last scene's end
    of every episode but the last; end_sting: ending at the film's last scene end. A scored scene gets none."""
    eps = episodes_plan["episodes"]
    order = [sid for e in eps for sid in e["scenes"]]
    if len(starts_s) != len(order):
        raise ValueError(f"{len(starts_s)} scene start(s) for the plan's {len(order)} scene(s)")
    start = dict(zip(order, starts_s))
    end = dict(zip(order, _ends(list(starts_s), length_s)))
    skip, edges = set(arc.get("skip_scenes") or []), arc["edges"]
    out = []

    def add(kind, sid, want_s, tail):
        if sid in skip:
            return
        dur = min(want_s, end[sid] - start[sid])
        out.append({"kind": kind, "scene": sid, "at_s": round(end[sid] - dur if tail else start[sid], 6),
                    "dur_s": round(dur, 6)})

    for k, e in enumerate(eps):
        if k:
            add("recap_bed", e["scenes"][0], edges["recap_bed_s"], False)
        if k < len(eps) - 1:
            add("cliffhanger_sting", e["scenes"][-1], edges["cliffhanger_sting_s"], True)
    add("end_sting", order[-1], edges["end_sting_s"], True)
    return sorted(out, key=lambda c: (c["at_s"], c["kind"]))


def music_jobs(arc, plan, rates, worst=False) -> list:
    """One priced job per scene music_spec that is not None, priced as the build prices them (derive_compute, then
    budget.gpu_seconds, modal_run.usd_estimate and budget.forecast through filmestimate._price). [] for the vcsl and
    existing routes, which price nothing. ValueError naming rates.json when it has no measured music rate. `worst` adds
    each job's worst_usd (filmestimate.router_worst_usd: what the router may reserve for it)."""
    if arc.get("route") != ROUTE_PAID:
        return []
    jobs = []
    for s in _scenes(plan):
        sid = s["scene_id"]
        spec = music_spec(arc, sid, s["seconds"])
        if spec is None:
            continue
        compute = colab_jobs.derive_compute("music", spec, rates, len(spec["items"]))
        jobs.append(filmestimate._price(compute, rates, [sid], f"{sid}-music", worst))
    return jobs
