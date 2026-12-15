"""The local VCSL composition route: a score arc rendered on the CPU from the CC0 Versilian piano and harp samples,
at 0 CU and 0 US$ (design 4.5). It runs as a `music` job with route "local", so `import` and `cue` take its stems
exactly as they take an ACE-Step job's.

What it does and does not do:
- The samples are read IN PLACE from the video skill's kit (KIT). Nothing is copied or downloaded; `check_kit`
  verifies every sample's sha256 against the kit's manifest and the CC0-1.0 licence, and fails closed.
- It is deterministic float arithmetic: the same arc, the same samples and the same lengths give byte-identical
  WAVs. No clock, no randomness, no network, no provider.
- It writes three stems (drone, solo, phrase) and the scene's edge stings, a licence record per file (R6,
  rule "owned-composition": the sample set, its CC0 source and every sample's sha256) and the outputs manifest the
  importer verifies. It decides nothing: the arc it renders is whatever the caller passes, and the arc's owner
  confirmation belongs to the make flow, never here.
ACE-Step stays a separate, owner-chosen, priced route and is not touched by this module."""
import hashlib
import json
import math
import re
import wave
from pathlib import Path

import numpy as np

from . import cue

COMPOSER = "eav-compose-vcsl/1"
ROUTE = "vcsl"                    # the arc's route this module renders (the arc names it; see scorearc.ROUTE_LOCAL)
SR = cue.SR
CC0 = "CC0-1.0"
OWNED = cue.OWNED_LICENCE
OUTPUTS_SCHEMA = "earnalism.audiovisual-outputs.v1"


def _repo() -> Path:
    here = Path(__file__).resolve()
    return next((p for p in here.parents if (p / "AGENTS.md").is_file()), here.parents[4])


REPO = _repo()
KIT = REPO / "skills" / "earnalism-video" / "software" / "assets" / "music" / "vcsl-piano-harp-v1"
MODES = {"ionian": (0, 2, 4, 5, 7, 9, 11), "major": (0, 2, 4, 5, 7, 9, 11), "dorian": (0, 2, 3, 5, 7, 9, 10),
         "phrygian": (0, 1, 3, 5, 7, 8, 10), "lydian": (0, 2, 4, 6, 7, 9, 11),
         "mixolydian": (0, 2, 4, 5, 7, 9, 10), "aeolian": (0, 2, 3, 5, 7, 8, 10), "minor": (0, 2, 3, 5, 7, 8, 10),
         "locrian": (0, 1, 3, 5, 6, 8, 10)}
EDGE_KINDS = ("recap_bed", "cliffhanger_sting", "end_sting")
LEVEL = 0.1                       # each sample is scaled to this RMS, so a note's gain alone sets its weight
PEAK = 0.7                        # each stem is scaled so its peak is this (cue.scene_mix sets the real levels)
_SHA = re.compile(r"[0-9a-f]{64}")


# ------------------------------------------------------------------------------------------------ the kit
def _sha256(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _kit_manifest(kit):
    try:
        doc = json.loads((Path(kit) / "manifest.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        return None, [f"kit manifest {Path(kit) / 'manifest.json'} is unreadable: {e}"]
    if not isinstance(doc, dict) or not isinstance(doc.get("samples"), list) or not doc["samples"]:
        return None, [f"kit manifest {Path(kit) / 'manifest.json'} lists no samples"]
    return doc, []


def _read_bytes(path) -> bytes:
    """The one reader of a sample's bytes: the bytes hashed are the bytes decoded."""
    return Path(path).read_bytes()


def check_kit(kit=KIT) -> list:
    """Every problem with the sample kit, [] when it is sound: each sample's file exists and its sha256 matches the
    manifest, and the kit and every sample are CC0-1.0. Offline, read only, fails closed (a missing or unreadable
    manifest is an error, never a pass)."""
    return _verify_kit(kit)[0]


def _verify_kit(kit=KIT) -> tuple[list, dict]:
    """(problems, {file name: the verified bytes}). Each sample is read ONCE: its sha256 is taken over exactly the
    bytes returned here, and a render decodes those same bytes from memory, so a swap after the hash cannot pass."""
    kit = Path(kit)
    blobs: dict = {}
    doc, errs = _kit_manifest(kit)
    if doc is None:
        return errs, blobs
    if doc.get("license") != CC0:
        errs.append(f"the kit licence is {doc.get('license')!r}, not {CC0}")
    for s in doc["samples"]:
        name = s.get("file") if isinstance(s, dict) else None
        if not isinstance(name, str) or Path(name).name != name or not name:
            errs.append(f"a sample entry has no usable file name: {s!r}")
            continue
        lic = s.get("license", doc.get("license"))
        if lic != CC0:
            errs.append(f"{name}: licence is {lic!r}, not {CC0}")
        if not isinstance(s.get("root_midi"), int) or isinstance(s.get("root_midi"), bool):
            errs.append(f"{name}: the manifest gives no integer root_midi")
        want = s.get("sha256")
        if not isinstance(want, str) or not _SHA.fullmatch(want):
            errs.append(f"{name}: the manifest gives no sha256")
            continue
        path = kit / name
        if not path.is_file():
            errs.append(f"{name}: sample file is missing from {kit}")
            continue
        try:
            data = _read_bytes(path)
        except OSError as e:
            errs.append(f"{name}: sample file is unreadable: {e}")
            continue
        if hashlib.sha256(data).hexdigest() != want:
            errs.append(f"{name}: sha256 differs from the manifest")
        else:
            blobs[name] = data
    return errs, blobs


_CACHE = {}


def _decode(data: bytes):
    """Decode a sample from memory (ffmpeg reads stdin); the file is never opened again."""
    return cue.read_bytes(data)


def _load(data: bytes, sha: str):
    """The loudness-matched samples of `data`, whose sha256 is `sha` (decoded once per distinct content)."""
    if sha not in _CACHE:
        x = _decode(data).astype(np.float64)
        _CACHE[sha] = x * (LEVEL / max(float(np.sqrt((x ** 2).mean())), 1e-6))   # one loudness for every sample
    return _CACHE[sha]


class _Kit:
    """The verified samples of one render, and which of them were used."""

    def __init__(self, kit, blobs):
        kit = Path(kit)
        doc, errs = _kit_manifest(kit)
        self.dir, self.doc, self.blobs = kit, doc, blobs
        self.samples = sorted(({"file": s["file"], "root": s["root_midi"], "sha256": s["sha256"],
                                "licence": s.get("license", doc.get("license"))} for s in doc["samples"]),
                              key=lambda s: (s["root"], s["file"]))
        self.used = set()

    def nearest(self, midi):
        s = min(self.samples, key=lambda s: (abs(s["root"] - midi), s["root"], s["file"]))
        self.used.add(s["file"])
        return s

    def source(self):
        return {"collection": self.doc.get("collection"), "licence": self.doc.get("license"),
                "revision": self.doc.get("revision")}

    def record(self, files):
        by = {s["file"]: s for s in self.samples}
        return [{"file": f, "sha256": by[f]["sha256"], "licence": by[f]["licence"]} for f in sorted(files)]


# ------------------------------------------------------------------------------------------------ the notes
def _sustain(x, n):
    """`n` source frames of sample `x`: the sample itself when it is long enough, else its body looped with
    half-second equal-power crossfades (the attack is played once)."""
    if n <= len(x):
        return x[:n]
    a, b, xf = int(0.6 * SR), len(x) - int(0.8 * SR), int(0.5 * SR)
    body = x[a:b]
    y = x[:b]
    t = np.linspace(0.0, np.pi / 2, xf)[:, None]
    while len(y) < n:
        y = np.concatenate([y[:-xf], y[-xf:] * np.cos(t) + body[:xf] * np.sin(t), body[xf:]])
    return y[:n]


def _note(kit, midi, seconds, rel=0.4, gain=1.0, fade_in=0.005):
    """One pitched note of `seconds`: the nearest sample resampled by linear interpolation (so the pitch is
    midi), sustained as long as asked, faded in and out."""
    s = kit.nearest(midi)
    x = _load(kit.blobs[s["file"]], s["sha256"])
    ratio = 2.0 ** ((midi - s["root"]) / 12.0)
    n = max(1, int(round(seconds * SR)))
    src = _sustain(x, int(math.ceil(n * ratio)) + 2)
    pos = np.arange(n) * ratio
    i0 = np.minimum(pos.astype(np.int64), len(src) - 2)
    frac = (pos - i0)[:, None]
    y = src[i0] * (1.0 - frac) + src[i0 + 1] * frac
    env = np.ones(n)
    fi, fo = min(int(fade_in * SR), n), min(int(rel * SR), n)
    if fi:
        env[:fi] *= np.linspace(0.0, 1.0, fi)
    if fo:
        env[n - fo:] *= 0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, fo)))
    return y * env[:, None] * gain


def _add(bus, clip, at_s):
    i = int(round(at_s * SR))
    if i >= len(bus):
        return
    m = min(len(clip), len(bus) - i)
    bus[i:i + m] += clip[:m]


def _pan(clip, pos):
    """pos in [-1, 1]: an equal-power pan of the clip's two channels."""
    a = (pos + 1.0) * np.pi / 4
    return clip * np.array([np.cos(a), np.sin(a)]) * np.sqrt(2.0)


def _fade(x, fin, fout):
    n = len(x)
    fi, fo = min(int(fin * SR), n), min(int(fout * SR), n)
    if fi:
        x[:fi] *= np.linspace(0.0, 1.0, fi)[:, None]
    if fo:
        x[n - fo:] *= (0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, fo))))[:, None]
    return x


def _scale(motif):
    mode = str(motif["mode"]).lower()
    if mode not in MODES:
        raise ValueError(f"the arc's mode {motif['mode']!r} is not one of {', '.join(sorted(MODES))}")
    return MODES[mode], cue._tonic_pc(motif["tonic"])


def _midi(scale, pc, degree, octave_base):
    """The note of scale degree `degree` (1-based, wrapping upward) above the tonic at `octave_base` + pc."""
    d = degree - 1
    return octave_base + pc + scale[d % 7] + 12 * (d // 7)


def _bus(n):
    return np.zeros((n, 2))


def _drone(kit, motif, n_s, scale, pc):
    low = 45 + (pc - 9) % 12                       # the tonic between A1 and G#2, where the kit has its low notes
    bus = _bus(int(round(n_s * SR)))
    fin, fout = min(2.0, n_s / 3), min(2.5, n_s / 3)
    for midi, g in ((low, 1.0), (low + 7, 0.7), (low + 12, 0.45)):
        _add(bus, _note(kit, midi, n_s, rel=fout, gain=g, fade_in=fin), 0.0)
    return bus


def _line(kit, degrees, motif, n_s, scale, pc, *, base, step_beats, length_beats, period_beats, cadence_beats, gain,
          pos, landing=1.0):
    """The motif's degrees one after another, then the tonic held, repeated every `period_beats` until the end."""
    beat = 60.0 / float(motif["tempo_bpm"])
    bus = _bus(int(round(n_s * SR)))
    top = base + (pc if pc <= 6 else pc - 12)
    t = 0.0
    while t < n_s:
        for k, d in enumerate(degrees):
            at = t + k * step_beats * beat
            if at < n_s:
                midi = top + scale[(d - 1) % 7] + 12 * ((d - 1) // 7)
                _add(bus, _pan(_note(kit, midi, min(length_beats * beat, n_s - at), rel=0.25, gain=gain), pos), at)
        at = t + len(degrees) * step_beats * beat
        if at < n_s:       # the cadence: the tonic and its octave, held, so the line always lands on its tonic
            for m, g in ((top, 1.6 * landing), (top + 12, 1.2 * landing)):
                _add(bus, _pan(_note(kit, m, min(cadence_beats * beat, n_s - at), rel=0.8, gain=gain * g), pos), at)
        t += period_beats * beat
    return bus


def _solo(kit, motif, n_s, scale, pc):
    return _line(kit, list(motif["degrees"]), motif, n_s, scale, pc, base=60, step_beats=1.0, length_beats=1.8,
                 period_beats=len(motif["degrees"]) + 3.0, cadence_beats=2.5, gain=1.0, pos=0.35)


def _phrase(kit, motif, n_s, scale, pc):
    """The motif's last bar (half of its degrees), an octave lower and twice as slow, then the tonic held."""
    degrees = list(motif["degrees"])
    bar = degrees[len(degrees) // 2:]
    return _line(kit, bar, motif, n_s, scale, pc, base=48, step_beats=2.0, length_beats=2.0,
                 period_beats=len(bar) * 2.0 + 5.0, cadence_beats=4.5, gain=0.9, pos=-0.35, landing=2.0)


# -------------------------------------------------------------------------------------- a quoted tune (optional)
TUNE_MAX_NOTES = 400
_TUNE_TEXT = ("id", "title", "source", "pd_basis")


def check_tune(tune):
    """Why a scene's `tune` may not be rendered (ValueError). A tune is a melody the arc QUOTES, so it fails closed: it
    must name its id, title, the notation sources it was transcribed from (`source`) and why the composition is free to
    use (`pd_basis`), carry a tonic, a tempo and [semitones above the tonic or null for a rest, beats] notes. Nothing is
    ever invented here: a tune with no recorded source and basis is refused, not guessed."""
    if not isinstance(tune, dict):
        raise ValueError("a scene's tune must be an object")
    for key in _TUNE_TEXT:
        if not isinstance(tune.get(key), str) or not tune[key].strip():
            raise ValueError(f"the tune names no {key}: a quoted tune records its title, notation sources and public-domain basis")
    cue._tonic_pc(tune.get("tonic"))
    tempo = tune.get("tempo_bpm")
    if isinstance(tempo, bool) or not isinstance(tempo, (int, float)) or not 20 <= tempo <= 240:
        raise ValueError(f"tune {tune['id']}: tempo_bpm must be 20..240, not {tempo!r}")
    if tune.get("mode") is not None and str(tune["mode"]).lower() not in MODES:
        raise ValueError(f"tune {tune['id']}: mode {tune['mode']!r} is not one of {', '.join(sorted(MODES))}")
    notes = tune.get("notes")
    if not isinstance(notes, list) or not 4 <= len(notes) <= TUNE_MAX_NOTES:
        raise ValueError(f"tune {tune['id']}: notes must be a list of 4..{TUNE_MAX_NOTES} [semitones, beats] pairs")
    for n in notes:
        if (not isinstance(n, (list, tuple)) or len(n) != 2 or isinstance(n[1], bool)
                or not isinstance(n[1], (int, float)) or not 0 < n[1] <= 16
                or not (n[0] is None or (isinstance(n[0], int) and not isinstance(n[0], bool) and -24 <= n[0] <= 24))):
            raise ValueError(f"tune {tune['id']}: note {n!r} is not [semitones (int -24..24, or null for a rest), beats (0..16)]")
    if all(n[0] is None for n in notes):
        raise ValueError(f"tune {tune['id']}: every note is a rest")


def _tune_line(kit, notes, beat_s, n_s, top, *, gain, pos, rel, gap_beats):
    """The tune's notes in order (a rest advances time), then `gap_beats` of silence, repeated until the end. A note
    sounds for its beats, slightly overlapped (legato) so the line sings; the sample is the nearest of the kit's."""
    bus = _bus(int(round(n_s * SR)))
    total = sum(float(b) for _, b in notes) + gap_beats
    t = 0.0
    while t < n_s:
        at = t
        for semis, beats in notes:
            dur = float(beats) * beat_s
            if semis is not None and at < n_s:
                _add(bus, _pan(_note(kit, top + int(semis), min(dur * 1.08, n_s - at), rel=rel, gain=gain), pos), at)
            at += dur
        t += total * beat_s
    return bus


def _tune_solo(kit, tune, motif, n_s, scale, pc):
    top = 60 + (pc if pc <= 6 else pc - 12)
    return _tune_line(kit, tune["notes"], 60.0 / float(motif["tempo_bpm"]), n_s, top, gain=1.0, pos=0.35, rel=0.25,
                      gap_beats=4.0)


def _tune_phrase(kit, tune, motif, n_s, scale, pc):
    """The tune's closing phrase (its last quarter, at least 4 notes), an octave lower and twice as slow."""
    notes = tune["notes"]
    close = notes[-max(4, len(notes) // 4):]
    top = 48 + (pc if pc <= 6 else pc - 12)
    return _tune_line(kit, close, 2.0 * 60.0 / float(motif["tempo_bpm"]), n_s, top, gain=0.9, pos=-0.35, rel=0.5,
                      gap_beats=6.0)


def _edge(kit, kind, motif, n_s, scale, pc):
    """A short cue for an episode edge: a quiet recap bed on the tonic and fifth, a cliffhanger chord left on the
    dominant, an end chord resolved on the tonic."""
    n = int(round(n_s * SR))
    bus = _bus(n)
    low = 48 + (pc if pc <= 6 else pc - 12)
    if kind == "recap_bed":
        for midi, g in ((low, 0.8), (low + 7, 0.6), (low + 12, 0.4)):
            _add(bus, _note(kit, midi, n_s, rel=min(1.5, n_s / 3), gain=g, fade_in=min(1.5, n_s / 3)), 0.0)
        return bus
    degrees = (5, 7, 9) if kind == "cliffhanger_sting" else (1, 5, 8)    # sus-dominant, or the tonic chord
    for k, d in enumerate(degrees):
        midi = low + scale[(d - 1) % 7] + 12 * ((d - 1) // 7)
        _add(bus, _pan(_note(kit, midi, n_s, rel=n_s * 0.6, gain=1.0 - 0.15 * k), (k - 1) * 0.3), 0.0)
    return bus


# ------------------------------------------------------------------------------------------------ writing
def _finish(bus):
    peak = float(np.abs(bus).max())
    return bus * (PEAK / peak) if peak > 0 else bus


def _write_wav(x, path: Path) -> str:
    pcm = np.round(np.clip(x, -1.0, 1.0) * 32767.0).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    return _sha256(path)


def stem_keys(arc, sid) -> dict:
    """{role: key} of the scene's three stems: the keys scorearc.music_spec gives the ACE-Step route, so a scene's
    stems are named the same whichever route made them."""
    base = int(arc["motif"]["seed"])
    return {role: f"{sid}-{role}-{base + k}" for k, role in enumerate(cue.ROLES)}


def edge_key(sid, kind) -> str:
    return f"{sid}-{kind}"


def check_arc(arc, sid, seconds):
    if not isinstance(arc, dict) or arc.get("route") != ROUTE:
        raise ValueError(f"the arc's route is {(arc or {}).get('route')!r}; only the {ROUTE!r} route is composed here "
                         "(ACE-Step is a separate, owner-chosen, priced route)")
    if sid not in (arc.get("scenes") or {}):
        raise ValueError(f"scene {sid} is not in the arc")
    if sid in (arc.get("skip_scenes") or []):
        raise ValueError(f"scene {sid} is already scored; the arc never touches a scored scene")
    if isinstance(seconds, bool) or not isinstance(seconds, (int, float)) or not math.isfinite(seconds) or seconds <= 0:
        raise ValueError(f"seconds must be a positive number, not {seconds!r}")
    motif = arc.get("motif") or {}
    if not motif.get("degrees") or not isinstance(motif.get("seed"), int):
        raise ValueError("the arc has no motif (seed and degrees)")
    tune = ((arc.get("scenes") or {}).get(sid) or {}).get("tune")
    if tune is not None:
        check_tune(tune)
        pal = ((arc.get("scenes") or {}).get(sid) or {}).get("palette") or {}
        if pal.get("tonic") is not None and pal["tonic"] != tune["tonic"]:
            raise ValueError(f"scene {sid}: the palette's tonic {pal['tonic']!r} is not the tune's ({tune['tonic']!r}); the cue "
                             "tonic is read from the palette (score_variety), so set the palette to the tune's key")


PALETTE_KEYS = ("tonic", "mode", "tempo_bpm")


def scene_motif(arc, sid) -> dict:
    """The motif scene `sid` is rendered in: the arc's leitmotif (its seed and degrees: the same notes in every scene,
    so the film keeps one theme) in the scene's own palette (tonic, mode, tempo_bpm from arc["scenes"][sid]["palette"],
    which scorearc.propose set from the scene's narration mood). An arc whose scene names no palette keeps the home
    palette. The old render read only arc["motif"], so every scene of a film sounded in the home key and mode
    (a Bengali pilot: 28 scenes in E phrygian although 19 were calm D dorian, 4 happy C ionian, 2 sad A aeolian)."""
    motif = dict(arc["motif"])
    pal = ((arc.get("scenes") or {}).get(sid) or {}).get("palette") or {}
    for key in PALETTE_KEYS:
        if pal.get(key) is not None:
            motif[key] = pal[key]
    return motif


def scene_tune(arc, sid):
    """The tune scene `sid` quotes ({"id", "title", "tonic", "tempo_bpm", "notes", "source", "pd_basis"}), or None."""
    return ((arc.get("scenes") or {}).get(sid) or {}).get("tune")


def render(arc, sid, seconds, out_dir, kit=KIT, *, edges=None, job_id=None, input_zip_sha256=None) -> dict:
    """Render scene `sid`'s three stems (drone: tonic and fifth sustained; solo: the motif at tempo_bpm; phrase: the
    motif's last bar) of `seconds`, plus any of `edges` (scorearc.edge_cues rows) that belong to the scene, into
    `out_dir`, with licences.json (R6) and manifest.json (earnalism.audiovisual-outputs.v1, MODEL_INFO.model =
    COMPOSER). Returns {"files": {key: sha256 of <key>.wav}, "seconds": seconds}. The same inputs give the same
    bytes. Raises ValueError (writing nothing) for a kit that does not verify, a route that is not the local one or
    a scene that is scored already."""
    check_arc(arc, sid, seconds)
    errs, blobs = _verify_kit(kit)
    if errs:
        raise ValueError("the sample kit does not verify, nothing is composed: " + "; ".join(errs))
    mine = [e for e in (edges or []) if e.get("scene") == sid]
    for e in mine:
        if e.get("kind") not in EDGE_KINDS or not (isinstance(e.get("dur_s"), (int, float)) and e["dur_s"] > 0):
            raise ValueError(f"edge cue {e!r} is not one of {', '.join(EDGE_KINDS)} with a positive dur_s")
    out = Path(out_dir)
    if (out / "manifest.json").exists():
        raise FileExistsError(f"{out} already holds a render")
    motif = scene_motif(arc, sid)
    tune = scene_tune(arc, sid)
    if tune is not None:       # the quoted tune sets the scene's key and tempo, so the drone sits under it
        motif = dict(motif, tonic=tune["tonic"], tempo_bpm=tune["tempo_bpm"])
        if tune.get("mode") is not None:
            motif["mode"] = tune["mode"]
    scale, pc = _scale(motif)
    k = _Kit(kit, blobs)
    out.mkdir(parents=True, exist_ok=True)
    made = {}                                   # key -> (sha256, sample files used)
    work = [(key, role, seconds) for role, key in stem_keys(arc, sid).items()]
    work += [(edge_key(sid, e["kind"]), e["kind"], float(e["dur_s"])) for e in mine]
    fns = {"drone": _drone, "solo": _solo, "phrase": _phrase}
    if tune is not None:
        fns["solo"] = lambda kit_, m, n, sc, p: _tune_solo(kit_, tune, m, n, sc, p)
        fns["phrase"] = lambda kit_, m, n, sc, p: _tune_phrase(kit_, tune, m, n, sc, p)
    for key, what, n_s in work:
        k.used = set()
        bus = fns[what](k, motif, n_s, scale, pc) if what in fns else _edge(k, what, motif, n_s, scale, pc)
        made[key] = (_write_wav(_finish(bus), out / f"{key}.wav"), set(k.used))
    source = k.source()
    licences = {f"{key}.wav": {"title": f"{key}.wav", "licence": OWNED, "author": "Earnalism",
                               "basis": {"rule": "owned-composition", "samples": k.record(used), "source": source,
                                         "composer": COMPOSER, "seed": int(motif["seed"]),
                                         "palette": {key: motif[key] for key in PALETTE_KEYS},
                                         **({"tune": {"id": tune["id"], "title": tune["title"],
                                                      "source": tune["source"], "pd_basis": tune["pd_basis"]}}
                                            if tune is not None else {})}}
                for key, (_, used) in made.items()}
    (out / "licences.json").write_text(json.dumps(licences, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    outputs = {f"{key}.wav": sha for key, (sha, _) in made.items()}
    outputs["licences.json"] = _sha256(out / "licences.json")
    manifest = {"schema": OUTPUTS_SCHEMA, "job_id": job_id, "kind": "music", "status": "COMPLETE",
                "input_zip_sha256": input_zip_sha256,
                "model": {"model": COMPOSER, "kit": source, "route": "local", "seed": int(motif["seed"])},
                "packages": {"numpy": np.__version__},
                "samples": k.record({f for _, used in made.values() for f in used}),
                "outputs": outputs}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return {"files": {key: sha for key, (sha, _) in made.items()}, "seconds": seconds}
