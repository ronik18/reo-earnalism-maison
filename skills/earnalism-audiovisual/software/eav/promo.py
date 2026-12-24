"""Promo drafts: the draft manifest, the provenance and licence re-check, and the fixed encoder arguments.

A trailer, a vertical reel and a thumbnail are cut locally from a FINISHED film the owner has watched (G5 passed by the
owner's own `episodes --approve`). Nothing here generates, sends or posts anything: the modules of this stream
(promo, trailer, filmreel, thumbnail) import no network, provider, job or exchange module, and write only under
`<root>/make/promo/<lang>/draft-NNN/`. A draft directory is numbered and never rewritten.

One draft set per film, named by film index. A title of one film keeps its set at the top of the draft, the manifest
naming its `film`, `rubric` and `assets`. A title of several films holds each film's set in `film-NN/` inside the same
draft, and its manifest lists them under `films` (each `target`, `dir`, `film`, `rubric`, `assets`) in place of those
three keys; its problems each start with the film (`film-NN: `). Either way there is one manifest per language, so the
owner's one review of a language binds every film's drafts through its sha256.

The manifest (`eav.promo-draft/1`) lists every source with its sha256 and licence. Before a draft is built the licence
of every music stem and every still is re-verified here (`sources_problems`), and the fonts' sha256 and OFL text are
re-read; any problem makes the manifest `blocked` with no media listed, never a draft without its record. A derived
language carries the AI-translation label (`makestate.AI_LABEL`) on the manifest and on every asset in it.
The manifest has no owner keys; its verdict words are `draft` and `blocked`, never `passed` or `approved`.
"""
import hashlib
import importlib
import json
import os
import platform
import re
import subprocess
from pathlib import Path

from . import adopt, compose, cue, episodes, film, makestate
from .record import sha256_file

SCHEMA = "eav.promo-draft/1"
SPEC_SCHEMA = "eav.promo-spec/1"
DIR = "make/promo"
CODE_VERSION = "promo-1"
KINDS = ("trailer", "reel", "thumbnail")
BUILD_PROBLEM = "build: "   # a reason the drafts could not be cut other than a source's licence (a manifest problem prefix)
CUT_PROBLEM = BUILD_PROBLEM + "the drafts cannot be cut: "   # the cut itself failed (retried only once an input changes)
STATUSES = ("draft", "blocked")
MANIFEST, MANIFEST_SHA = "promo.json", "promo.sha256"
SPEC_PATH = Path(__file__).resolve().parents[2] / "references" / "promo.json"
REF_MODULES = ("film", "film_quality", "reel")
_REF = re.compile(r"([a-z_]+)\.([A-Z][A-Z0-9_]*)(?:\.([a-z_]+))?")
_DRAFT = re.compile(r"draft-(\d{3,})")
_FILM = re.compile(r"film-\d{2,}")
_FILM_PROBLEM = re.compile(r"film-\d{2,}: ")

# The fixed, single-threaded, bit-exact encoder arguments of every draft video (x264 parameters as reel.assemble).
ENCODE_ARGS = ["-threads", "1", "-fflags", "+bitexact", "-flags:v", "+bitexact", "-flags:a", "+bitexact",
               "-c:v", "libx264", "-preset", "veryfast", "-qp", "20",
               "-x264-params", "mbtree=0:rc-lookahead=0:scenecut=0", "-g", "48", "-bf", "0", "-pix_fmt", "yuv420p",
               "-c:a", "aac", "-b:a", "192k", *film.disclosure_metadata(), "-movflags", "+faststart"]


# ----------------------------------------------------------------------------------------------- the spec
def resolve_ref(value):
    """A string `module.NAME` (or `module.NAME.key` for a dict constant) of film, film_quality or reel is that module's
    constant; any other value is returned unchanged."""
    if not isinstance(value, str):
        return value
    m = _REF.fullmatch(value)
    if not m or m[1] not in REF_MODULES:
        return value
    mod = importlib.import_module(f"eav.{m[1]}")
    if not hasattr(mod, m[2]):
        raise ValueError(f"the reference {value!r} names no constant of eav.{m[1]}")
    got = getattr(mod, m[2])
    if m[3] is not None:
        if not isinstance(got, dict) or m[3] not in got:
            raise ValueError(f"the reference {value!r} names no key {m[3]!r} of eav.{m[1]}.{m[2]}")
        got = got[m[3]]
    return got


def _resolve(node):
    if isinstance(node, dict):
        return {k: _resolve(v) for k, v in node.items()}
    if isinstance(node, list):
        return [_resolve(v) for v in node]
    return resolve_ref(node)


def _num(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _pair(x, what):
    if not (isinstance(x, list) and len(x) == 2 and all(_num(v) and v > 0 for v in x) and x[0] < x[1]):
        raise ValueError(f"promo spec {what} must be [low, high] with 0 < low < high")


def spec(path=None) -> dict:
    """references/promo.json, validated, with its references resolved to the module constants."""
    path = Path(path) if path else SPEC_PATH
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise ValueError(f"the promo spec {path} cannot be read ({e})") from None
    if not isinstance(raw, dict) or raw.get("schema") != SPEC_SCHEMA:
        raise ValueError(f"the promo spec must have schema {SPEC_SCHEMA!r}")
    doc = _resolve(raw)
    for kind in ("loudness", *(k for k in KINDS)):
        if not isinstance(doc.get(kind), dict):
            raise ValueError(f"the promo spec has no {kind!r} block")
    ld = doc["loudness"]
    if not all(_num(ld.get(k)) for k in ("target", "tolerance", "true_peak_max")):
        raise ValueError("promo spec loudness needs numeric target, tolerance and true_peak_max")
    tr, rl, th = doc["trailer"], doc["reel"], doc["thumbnail"]
    _pair(tr.get("seconds"), "trailer.seconds")
    _pair(tr.get("segment_seconds"), "trailer.segment_seconds")
    if not (isinstance(tr.get("card_seconds"), dict) and all(_num(tr["card_seconds"].get(k)) and tr["card_seconds"][k] > 0
                                                              for k in ("title", "end"))):
        raise ValueError("promo spec trailer.card_seconds needs positive title and end")
    if not (_num(tr.get("crossfade_s")) and tr["crossfade_s"] > 0):
        raise ValueError("promo spec trailer.crossfade_s must be positive")
    if not (_num(rl.get("max_seconds")) and rl["max_seconds"] > 0):
        raise ValueError("promo spec reel.max_seconds must be positive")
    _pair(rl.get("segment_seconds"), "reel.segment_seconds")
    if rl.get("captions") != "soft":
        raise ValueError('promo spec reel.captions must be "soft": nothing is burned into the picture')
    if rl.get("picture") != "letterbox":
        raise ValueError('promo spec reel.picture must be "letterbox": the film frame is never cropped')
    if not all(isinstance(rl.get(k), int) and rl[k] > 0 for k in ("width", "height", "fps")):
        raise ValueError("promo spec reel width, height and fps must be positive integers")
    if not (_num(rl.get("card_seconds")) and rl["card_seconds"] > 0 and _num(rl.get("crossfade_s")) and rl["crossfade_s"] > 0):
        raise ValueError("promo spec reel card_seconds and crossfade_s must be positive")
    if not (isinstance(th.get("size"), list) and len(th["size"]) == 2 and all(isinstance(v, int) and v > 0 for v in th["size"])):
        raise ValueError("promo spec thumbnail.size must be [width, height]")
    if not (_num(th.get("band_frac")) and 0 < th["band_frac"] < 1):
        raise ValueError("promo spec thumbnail.band_frac must be between 0 and 1")
    return doc


def spec_sha256(path=None) -> str:
    return sha256_file(Path(path) if path else SPEC_PATH)


def toolchain() -> dict:
    """What the bytes of a rendered draft depend on (the same three keys as tests/_media): numpy, the ffmpeg build
    (its first version line) and Python major.minor."""
    import numpy
    first = subprocess.run(["ffmpeg", "-version"], check=True, capture_output=True, text=True).stdout.splitlines()[0]
    return {"numpy": numpy.__version__, "ffmpeg": first, "python": ".".join(platform.python_version_tuple()[:2])}


# ----------------------------------------------------------------------------------------------- the label
def require_label(role, label) -> None:
    """A derived language's (role "translation") asset carries exactly the AI-translation label; a source's carries none."""
    if role == "translation":
        if label != makestate.AI_LABEL:
            raise ValueError(f"a translation is labelled {makestate.AI_LABEL!r} on every derived asset; got {label!r}")
    elif role == "source":
        if label is not None:
            raise ValueError(f"only a derived language is labelled; a source's asset has no label (got {label!r})")
    else:
        raise ValueError(f"role must be 'source' or 'translation', not {role!r}")


def role_of(label) -> str:
    """The role a builder infers when it is not told: a label means a derived language, no label a source. Whichever
    role applies, `require_label` then holds the label to exactly makestate.AI_LABEL."""
    return "translation" if label is not None else "source"


# ----------------------------------------------------------------------------------------------- ffprobe
def probe(path) -> dict:
    """{width, height, fps, seconds, audio, subtitles} of a media file, from ffprobe."""
    out = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],
                         check=True, capture_output=True, text=True).stdout
    j = json.loads(out)
    v = next((s for s in j["streams"] if s.get("codec_type") == "video"), None)
    if v is None:
        raise ValueError(f"{path} has no video stream")
    num, _, den = str(v.get("r_frame_rate", "0/1")).partition("/")
    fps = float(num) / float(den or 1) if float(den or 1) else 0.0
    return {"width": int(v["width"]), "height": int(v["height"]), "fps": fps,
            "seconds": float(j["format"]["duration"]),
            "audio": any(s.get("codec_type") == "audio" for s in j["streams"]),
            "subtitles": [s.get("codec_name") for s in j["streams"] if s.get("codec_type") == "subtitle"],
            "tags": {k.lower(): v for k, v in (j.get("format", {}).get("tags") or {}).items()}}


def ffmpeg(args, capture=False, loglevel="error"):
    """Run ffmpeg with `args`; the one place a draft module starts a process."""
    return subprocess.run(["ffmpeg", "-y", "-hide_banner", "-nostats", "-v", loglevel, *args], check=True,
                          capture_output=capture, text=capture)


# ----------------------------------------------------------------------------------------------- the owner-watched film
def film_source(rec, root, target) -> dict:
    """{mp4, mp4_sha256, g5_event} of `target`, only when an approval (an independent review, or the owner's own) is in
    force for exactly this cut. An unreviewed film yields no draft: G5 is `episodes --approve`."""
    ap = episodes.approval_in_force(rec, target)
    if not ap:
        raise ValueError(f"G5 is not passed for {target}: no approval of the film is in force (episodes/review_approved "
                         "by an independent review, or owner_approved), so no promo draft is cut from it")
    arts = [a for a in rec.data["artifacts"] if a["kind"] == "film" and a["meta"].get("target") == target]
    if not arts:
        raise ValueError(f"{target} has no finished film on record")
    path = Path(rec.root) / arts[-1]["path"]
    if not path.is_file():
        raise ValueError(f"the film {path} is missing")
    sha = sha256_file(path)
    if sha != ap.get("mp4_sha256"):
        raise ValueError(f"G5 for {target} binds film {str(ap.get('mp4_sha256'))[:12]} but the film on disk is "
                         f"{sha[:12]}: this cut is reviewed and approved first")
    idx = max(i for i, e in enumerate(rec.data["events"]) if e["stage"] == "episodes" and e["result"] in ("owner_approved", "review_approved")
              and e["detail"] == ap)
    return {"mp4": path, "mp4_sha256": sha, "g5_event": f"{idx}@{rec.data['events'][idx].get('at')}"}


# ----------------------------------------------------------------------------------------------- sources and licences
def _cli():
    from . import cli
    return cli


def _json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _rel(root, path) -> str:
    try:
        return Path(path).resolve().relative_to(Path(root).resolve()).as_posix()
    except ValueError:
        return str(Path(path).resolve())


def _repo_of(rec, job_id):
    for a in rec.data["artifacts"]:
        m = a["meta"]
        if m.get("job_id") == job_id and isinstance(m.get("model"), dict) and m["model"].get("repo"):
            return m["model"]["repo"]
    return None


def _owned_claim(stems_dir) -> bool:
    try:
        recs = _json(Path(stems_dir) / "licences.json")
    except (OSError, ValueError):
        return False
    return isinstance(recs, dict) and any(cue._owned_claim(r) for r in recs.values())


def used_of(rec, root, target) -> dict:
    """What the finished film is made of, read from its record: {stems: [{job_id, dir, composed, repo}], stills:
    [{key, job_id, sha256, path, repo}]}. A stems job is composed when its build route is local, its job names the
    composer, or its licences.json claims the owned-composition licence (the strict reading)."""
    cli = _cli()
    root = Path(root)
    jobs = {j["job_id"]: j for j in cli._jobs(rec)}
    stems, seen = [], set()
    for mj in sorted((root / "film" / target / "audio").glob("*.mix.json")):
        jid = _json(mj).get("stems_job")
        if not jid or jid in seen:
            continue
        seen.add(jid)
        d = root / "music" / jid
        job = jobs.get(jid)
        jj = cli._job_json(job) if job else {}
        composed = bool(job and cli._build_route(job) == "local") or jj.get("route") == "local" \
            or compose.COMPOSER in (jj.get("model"), jj.get("repo")) or _owned_claim(d)
        stems.append({"job_id": jid, "dir": d, "composed": composed, "repo": _repo_of(rec, jid)})
    arts = [a for a in rec.data["artifacts"] if a["kind"] == "film" and a["meta"].get("target") == target]
    stills = []
    for key, info in sorted(((arts[-1]["meta"].get("stills") or {}) if arts else {}).items()):
        match = next((a for a in rec.data["artifacts"] if a["meta"].get("job_id") == info.get("job_id")
                      and a["sha256"] == info.get("sha256") and Path(a["path"]).suffix.lower() in film.STILL_EXTS), None)
        stills.append({"key": key, "job_id": info.get("job_id"), "sha256": info.get("sha256"),
                       "path": (root / match["path"]) if match else None, "repo": _repo_of(rec, info.get("job_id"))})
    return {"stems": stems, "stills": stills}


def _font_rows(fonts_dir=None) -> tuple:
    """([rows], [problems]) of the Maison fonts the cards and thumbnail draw with: each file's sha256 against the font
    manifest's, and the OFL text beside them."""
    d = Path(fonts_dir) if fonts_dir else film._default_fonts_dir()
    rows, problems = [], []
    try:
        listed = {f["file"]: f["sha256"] for f in _json(d / "font-manifest.json")["files"]}
    except (OSError, ValueError, KeyError, TypeError):
        listed = None
        problems.append(f"fonts: {d / 'font-manifest.json'} cannot be read, so the font sha256s cannot be verified")
    if not list(d.glob("*-OFL.txt")):
        problems.append(f"fonts: no OFL licence text beside the fonts in {d}")
    for role, name in film.FONT_FILES.items():
        p = d / name
        if not p.is_file():
            problems.append(f"font {name} ({role}) is missing")
            continue
        sha = sha256_file(p)
        if listed is not None and listed.get(name) != sha:
            problems.append(f"font {name}: sha256 {sha[:12]} is not the font manifest's {str(listed.get(name))[:12]}")
        rows.append({"kind": "font", "path": str(p.resolve()), "sha256": sha, "licence": "OFL"})
    return rows, problems


def sources_problems(rec, root, target, used) -> list:
    """Why a draft of `target` may not be made, re-verified now ([] only when every source verifies): each music stem's
    licence record (cue.stem_licence_problems; a composed job's owned-composition records against the CC0 kit; any
    other job's model must be one whose outputs may be adopted), each still's file and sha256 and its model in
    adopt.MODEL_LICENCES, and the fonts' sha256 and OFL text. A problem is never returned as a pass."""
    return _check(root, used)[1]


def _check(root, used) -> tuple:
    rows, problems = [], []
    for s in used.get("stems") or []:
        d = Path(s["dir"])
        if not d.is_dir():
            problems.append(f"stems {s.get('job_id')}: the folder {d} is missing")
            continue
        problems += [f"stems {s.get('job_id')}: {p}" for p in cue.stem_licence_problems(d, composed=bool(s.get("composed")))]
        repo = s.get("repo")
        if not s.get("composed") and repo not in adopt.MODEL_LICENCES:
            problems.append(f"stems {s.get('job_id')}: model {repo or 'not recorded'} is not one whose outputs may be "
                            f"used ({', '.join(sorted(adopt.MODEL_LICENCES))})")
        try:
            records = _json(d / "licences.json")
        except (OSError, ValueError):
            records = {}
        for p in sorted(d.iterdir()):
            if p.is_file() and p.suffix.lower() in cue.STEM_EXTS and not p.stem.endswith(".raw"):
                r = records.get(p.name) if isinstance(records, dict) else None
                lic = (r or {}).get("licence") if isinstance(r, dict) else None
                rows.append({"kind": "stem", "path": _rel(root, p), "sha256": sha256_file(p),
                             "licence": lic or adopt.MODEL_LICENCES.get(repo)})
    for s in used.get("stills") or []:
        key = s.get("key")
        repo = s.get("repo")
        if repo not in adopt.MODEL_LICENCES:
            problems.append(f"still {key}: model {repo or 'not recorded'} is not one whose outputs may be used "
                            f"({', '.join(sorted(adopt.MODEL_LICENCES))})")
        p = s.get("path")
        if not p or not Path(p).is_file():
            problems.append(f"still {key}: the picked file is not on record or is missing")
            continue
        sha = sha256_file(p)
        if sha != s.get("sha256"):
            problems.append(f"still {key}: sha256 {sha[:12]} is not the picked {str(s.get('sha256'))[:12]}")
        rows.append({"kind": "still", "path": _rel(root, p), "sha256": sha, "licence": adopt.MODEL_LICENCES.get(repo)})
    frows, fproblems = _font_rows(used.get("fonts_dir"))
    return rows + frows, problems + fproblems


def source_rows(root, used) -> list:
    """The manifest's `sources`: every stem, still and font with its sha256 and licence."""
    return _check(root, used)[0]


# ----------------------------------------------------------------------------------------------- the manifest
def _walk_keys(node):
    if isinstance(node, dict):
        for k, v in node.items():
            yield k
            yield from _walk_keys(v)
    elif isinstance(node, list):
        for v in node:
            yield from _walk_keys(v)


def manifest(rec, root, target, lang, *, role, label, used, assets, rubric=None, n=1, spec_path=None,
             problems=()) -> dict:
    """The `eav.promo-draft/1` document. The sources are re-verified here: on any problem the status is `blocked`, the
    problems are listed and NO asset is listed (a blocked draft has no media). `assets` is {kind: entry} for kinds in
    KINDS; a derived language's entries each carry the label. `rubric` is the rubric report's path under `root`.
    `problems` are further reasons the drafts could not be cut (`build`'s, each starting with BUILD_PROBLEM)."""
    require_label(role, label)
    bad = sorted(set(assets) - set(KINDS))
    if bad:
        raise ValueError(f"unknown promo asset kind(s) {bad}; the kinds are {list(KINDS)}")
    src = film_source(rec, root, target)
    rows, found = _check(root, used)
    problems = found + [str(p) for p in problems]
    listed = {} if problems else {k: {**v, **({"label": label} if label else {})} for k, v in sorted(assets.items())}
    doc = {"schema": SCHEMA, "n": n, "lang": lang, "role": role, "label": label,
           "film": {"mp4_sha256": src["mp4_sha256"], "target": target, "g5_event": src["g5_event"]},
           "rubric": ({"path": _rel(root, Path(root) / rubric), "sha256": sha256_file(Path(root) / rubric)}
                      if rubric else None),
           "spec": {"version": _json(spec_path or SPEC_PATH).get("version"), "sha256": spec_sha256(spec_path)},
           "toolchain": toolchain(), "code_version": CODE_VERSION, "assets": listed, "sources": rows,
           "problems": problems, "status": "blocked" if problems else "draft"}
    return _no_owner_keys(doc)


def _no_owner_keys(doc) -> dict:
    owner = {"by", "quote", "approved", "decision", "waived"} & set(_walk_keys(doc))
    if owner:
        raise ValueError(f"a promo manifest has no owner keys; found {sorted(owner)}")
    return doc


def manifest_set(rec, root, lang, *, role, label, films, n=1, spec_path=None) -> dict:
    """The `eav.promo-draft/1` document of a title of several films: one entry per film under `films` ({target, dir,
    film, rubric, assets}, its set in the draft's `film-NN/`) in place of `film`, `rubric` and `assets`. `films` is
    [{target, used, assets, rubric, problems}] in film order. Each film's sources are re-verified here as `manifest`
    does; any problem of any film (each starting with its film) makes the whole set `blocked` with no asset listed."""
    require_label(role, label)
    rows, problems, out = [], [], []
    for f in films:
        t = f["target"]
        bad = sorted(set(f["assets"]) - set(KINDS))
        if bad:
            raise ValueError(f"unknown promo asset kind(s) {bad}; the kinds are {list(KINDS)}")
        src = film_source(rec, root, t)
        frows, found = _check(root, f["used"])
        problems += [f"{t}: {p}" for p in found + [str(p) for p in f.get("problems") or ()]]
        rows += [r for r in frows if r not in rows]
        out.append({"target": t, "dir": t,
                    "film": {"mp4_sha256": src["mp4_sha256"], "target": t, "g5_event": src["g5_event"]},
                    "rubric": ({"path": _rel(root, Path(root) / f["rubric"]), "sha256": sha256_file(Path(root) / f["rubric"])}
                               if f.get("rubric") else None),
                    "assets": f["assets"]})
    for e in out:
        e["assets"] = {} if problems else {k: {**v, **({"label": label} if label else {})}
                                           for k, v in sorted(e["assets"].items())}
    doc = {"schema": SCHEMA, "n": n, "lang": lang, "role": role, "label": label, "films": out,
           "spec": {"version": _json(spec_path or SPEC_PATH).get("version"), "sha256": spec_sha256(spec_path)},
           "toolchain": toolchain(), "code_version": CODE_VERSION, "sources": rows, "problems": problems,
           "status": "blocked" if problems else "draft"}
    return _no_owner_keys(doc)


def targets(rec) -> list:
    """The films a title's drafts are cut from: every film of its plan, in order (film-01 first); one draft set each."""
    cli = _cli()
    return [cli._film_target(i) for i in range(1, len(cli._plan(rec)["plan"]["films"]) + 1)]


def _targets(target) -> list:
    """`target` as a list of films: one film (`film-NN`) or a list of them, none repeated."""
    got = [target] if isinstance(target, str) else list(target or [])
    if not got or len(set(got)) != len(got) or not all(isinstance(t, str) and _FILM.fullmatch(t) for t in got):
        raise ValueError(f"the drafts are cut from one or more distinct films film-NN, not {target!r}")
    return got


def entries(doc) -> list:
    """[(folder of the set inside the draft, entry with `film`, `rubric` and `assets`)]: a single-film manifest is its
    own one entry (folder ""); a manifest of several films lists one entry per film, its folder `film-NN`."""
    if "films" not in doc:
        return [("", doc)]
    out = []
    for e in doc["films"] if isinstance(doc["films"], list) else []:
        sub = e.get("dir") if isinstance(e, dict) else None
        if not (isinstance(sub, str) and _FILM.fullmatch(sub)):
            raise ValueError(f"a promo manifest's film entry names no film folder film-NN ({sub!r})")
        out.append((sub, e))
    return out


def targets_of(doc) -> list:
    """The films a manifest's drafts are of, in its order."""
    return [(e.get("film") or {}).get("target") for _, e in entries(doc)]


def names(films) -> str:
    """The films as text: `film-01`, or `film-01, film-02`."""
    return ", ".join(films)


def cut_problem(problem) -> bool:
    """A problem that says the cut itself failed (CUT_PROBLEM, after its film for a title of several films)."""
    p = str(problem)
    m = _FILM_PROBLEM.match(p)
    return p[m.end() if m else 0:].startswith(CUT_PROBLEM)


def lang_dir(root, lang) -> Path:
    if not re.fullmatch(r"[A-Za-z]{2,3}(?:-[A-Za-z0-9]+)*", str(lang)):
        raise ValueError(f"{lang!r} is not a language code")
    return Path(root) / DIR / lang


def _drafts(root, lang) -> list:
    d = lang_dir(root, lang)
    if not d.is_dir():
        return []
    return sorted((int(m[1]), p) for p in d.iterdir() if p.is_dir() and (m := _DRAFT.fullmatch(p.name)))


def draft_dir(root, lang) -> Path:
    """The next free `make/promo/<lang>/draft-NNN`, created now; an existing one is never reused or rewritten."""
    found = _drafts(root, lang)
    n = (found[-1][0] if found else 0) + 1
    out = lang_dir(root, lang) / f"draft-{n:03d}"
    out.mkdir(parents=True, exist_ok=False)
    return out


def write_manifest(dir, doc) -> tuple:
    """promo.json and promo.sha256 in `dir` (written once, atomically); returns (path, sha256 of the file's bytes)."""
    dir = Path(dir)
    path = dir / MANIFEST
    if path.exists():
        raise ValueError(f"{path} exists: a draft's manifest is never rewritten; make the next draft")
    data = (json.dumps(doc, indent=1, ensure_ascii=False) + "\n").encode("utf-8")
    sha = hashlib.sha256(data).hexdigest()
    tmp = dir / (MANIFEST + ".tmp")
    tmp.write_bytes(data)
    os.replace(tmp, path)
    (dir / MANIFEST_SHA).write_text(sha + "\n", encoding="utf-8")
    return path, sha


def current(root, lang):
    """(document, sha256) of the newest draft's manifest, or None when there is none. A manifest whose bytes do not match
    its sha256 sidecar is refused, never trusted."""
    for n, d in reversed(_drafts(root, lang)):
        p = d / MANIFEST
        if not p.is_file():
            continue
        sha = sha256_file(p)
        try:
            side = (d / MANIFEST_SHA).read_text(encoding="utf-8").strip()
        except OSError:
            side = None
        if side != sha:
            raise ValueError(f"{p} does not match its sha256 sidecar: it was edited after it was written")
        return json.loads(p.read_text(encoding="utf-8")), sha
    return None


def stale(root, lang, rec) -> list:
    """What changed since the current manifest was written, each named: a film (its sha256, or G5 no longer in force),
    its rubric report, the spec, a source, or a draft file of any film's set (named after its film, `film-NN: `, for a
    title of several films). [] when nothing did (or there is no manifest)."""
    got = current(root, lang)
    if got is None:
        return []
    doc, _ = got
    out = []
    sets = entries(doc)
    for sub, e in sets:
        pre = f"{sub}: " if sub else ""
        try:
            now = film_source(rec, root, e["film"]["target"])
            if now["mp4_sha256"] != e["film"]["mp4_sha256"]:
                out.append(f"{pre}film: its sha256 changed")
        except ValueError as err:
            out.append(f"{pre}film: {err}")
        if e.get("rubric"):
            p = Path(root) / e["rubric"]["path"]
            if not p.is_file() or sha256_file(p) != e["rubric"]["sha256"]:
                out.append(f"{pre}rubric: {e['rubric']['path']} changed or is missing")
    try:
        if spec_sha256() != doc["spec"]["sha256"]:
            out.append("spec: references/promo.json changed")
    except OSError:
        out.append("spec: references/promo.json is missing")
    for s in doc.get("sources") or []:
        p = Path(s["path"]) if os.path.isabs(s["path"]) else Path(root) / s["path"]
        if not p.is_file() or sha256_file(p) != s["sha256"]:
            out.append(f"source {s['kind']} {s['path']}: changed or is missing")
    d = Path(root) / DIR / lang / f"draft-{doc['n']:03d}"
    for sub, e in sets:
        for k, a in (e.get("assets") or {}).items():
            p = d / sub / a["file"]
            if not p.is_file() or sha256_file(p) != a["sha256"]:
                out.append(f"{sub + ': ' if sub else ''}asset {k}: {a['file']} changed or is missing")
    return out


# ----------------------------------------------------------------------------------------------- the build
def picture_root(rec, root) -> Path:
    """The root whose pictures the film shows: its own, or for a derived language's child root (an AI translation) the
    source root it was derived from (a derived film adopts the source's pictures and makes no shot of its own)."""
    src = rec.data.get("source") or {}
    d = src.get("derived_from")
    if src.get("ai_translation") is True and isinstance(d, dict) and d.get("root"):
        return (Path(root) / d["root"]).resolve()
    return Path(root)


def film_text(root, target, scenes) -> tuple:
    """(timing, units) of the finished film: its clause timing on the FILM timeline (film/<target>/timing.json, written
    by the assembly) and each clause's words (the scenes' measured clauses, keyed as the assembly keys them)."""
    cli = _cli()
    fdir = Path(root) / "film" / target
    try:
        timing = _json(fdir / "timing.json")["units"]
    except (OSError, ValueError, KeyError, TypeError):
        raise ValueError(f"{fdir / 'timing.json'} cannot be read: the film's clause timing is what the cut follows") from None
    units = [{"unit_key": f"{sid}-{i:03d}", "text": c["text"]} for sid in scenes
             for i, c in enumerate(cli._scene_clauses(fdir, sid), 1)]
    if [t["unit_key"] for t in timing] != [u["unit_key"] for u in units]:
        raise ValueError(f"{fdir / 'timing.json'} is not the timing of the film's clauses: the film is assembled again first")
    return timing, units


def _render(rec, root, lang, target, out, *, role, label, still, scores, title, spec_doc) -> dict:
    """Cut the three drafts into `out` from the owner-watched film: {kind: manifest entry}. Raises ValueError (or a process
    error) on anything that does not fit; the caller removes what was written."""
    from . import filmreel, thumbnail, trailer
    src = film_source(rec, root, target)
    arts = [a for a in rec.data["artifacts"] if a["kind"] == "film" and a["meta"].get("target") == target]
    meta = arts[-1]["meta"]
    if not meta.get("shot_spans"):
        raise ValueError(f"the film of {target} records no shot spans: the drafts follow its shots")
    fdir = Path(root) / "film" / target
    shots = trailer.scored_shots(meta["shot_spans"], scores)
    plan = episodes.read_plan(fdir)
    if plan is None:
        raise ValueError(f"{fdir} has no episodes plan: the drafts never give away the resolution, which it names")
    timing, units = film_text(root, target, meta.get("scenes") or [])
    try:
        own = _json(fdir / "cards" / "cards.json")
        card_title, author = own["title"], own["author"]
    except (OSError, ValueError, KeyError, TypeError):
        raise ValueError(f"{fdir / 'cards' / 'cards.json'} cannot be read: the drafts carry only the film's own cards") from None
    cards_dir = Path(out) / "cards"
    film.cards(card_title, author, cards_dir, label=None, language=lang)   # the label is drawn once, on the END card
    assets = {}
    segs = trailer.plan(timing, shots, plan, spec_doc)
    tr = trailer.render(src["mp4"], segs, cards_dir, Path(out) / "trailer.mp4", label=label, language=lang, role=role,
                        spec=spec_doc)
    assets["trailer"] = {"file": "trailer.mp4", "sha256": tr["sha256"], "segments": tr["segments"],
                         "cards": "cards/cards.json", "seconds": tr["seconds"], "lufs": tr["lufs"],
                         "true_peak": tr["true_peak"]}
    rsegs = filmreel.plan(timing, shots, plan, spec_doc)
    vtt = Path(out) / "reel.vtt"
    vtt.write_text(filmreel.captions(timing, units, lang, rsegs, label=label, spec=spec_doc), encoding="utf-8")
    rl = filmreel.render(src["mp4"], rsegs, vtt, cards_dir, Path(out) / "reel.mp4", label=label, language=lang, role=role,
                         spec=spec_doc)
    lines = [ln for _, _, _, cue_lines in filmreel.cues_of(timing, units, lang, rsegs) for ln in cue_lines]
    post = Path(out) / "reel-post.txt"
    post.write_text(filmreel.post_text(title, lines, label=label, language=lang), encoding="utf-8")
    assets["reel"] = {"file": "reel.mp4", "sha256": rl["sha256"], "captions": "reel.vtt",
                      "captions_sha256": rl["captions_sha256"], "post": "reel-post.txt", "post_sha256": sha256_file(post),
                      "segments": rl["segments"], "width": rl["width"], "height": rl["height"], "seconds": rl["seconds"],
                      "lufs": rl["lufs"], "true_peak": rl["true_peak"]}
    th = thumbnail.render(still["path"], title, Path(out) / "thumbnail.png", label=label, language=lang, role=role,
                          spec=spec_doc)
    assets["thumbnail"] = {"file": "thumbnail.png", "sha256": th["sha256"], "meta": "thumbnail.json",
                           "still": {"job_id": still["job_id"], "key": still["key"], "sha256": still["sha256"]},
                           "title": th["title"], "size": th["size"]}
    return assets


def _clear(out) -> None:
    """Remove what a failed cut left in its own new draft folder (only there): a blocked draft holds no media."""
    import shutil
    for p in Path(out).iterdir():
        if p.is_dir():
            shutil.rmtree(p)
        elif p.name not in (MANIFEST, MANIFEST_SHA):
            p.unlink()


def _inputs(rec, root, target, lang) -> dict:
    """What the drafts of `target` are cut from, read now: {used, still, title, scores, role, label, problems}. `used` is
    used_of's sources plus the thumbnail's owner-picked still (so its licence is re-verified too); `problems` are the
    reasons the inputs fall short (no picked still, no title), each starting with BUILD_PROBLEM."""
    from . import shotscore, thumbnail
    from .record import Record
    root = Path(root)
    translation = (rec.data.get("source") or {}).get("ai_translation") is True
    role, label = ("translation", makestate.AI_LABEL) if translation else ("source", None)
    used = used_of(rec, root, target)
    pic_root = picture_root(rec, root)
    pic_rec = rec if pic_root == root else Record.load(pic_root)
    scores = shotscore.read_scores(pic_root, int(str(target).rpartition("-")[2]))
    problems, still, title = [], None, None
    try:
        still = thumbnail.pick(pic_rec, pic_root, target, scores)
    except (ValueError, _cli().Stop) as e:
        problems.append(f"{BUILD_PROBLEM}the thumbnail has no still: {' '.join(str(e).split())}")
    if still is not None and not any(s.get("key") == still["key"] and s.get("sha256") == still["sha256"]
                                     for s in used["stills"]):
        used["stills"].append({"key": still["key"], "job_id": still["job_id"], "sha256": still["sha256"],
                               "path": still["path"], "repo": _repo_of(pic_rec, still["job_id"])})
    try:
        title = thumbnail.title_of(root, lang, derived=translation)
    except ValueError as e:
        problems.append(f"{BUILD_PROBLEM}{' '.join(str(e).split())}")
    return {"used": used, "still": still, "title": title, "scores": scores, "role": role, "label": label,
            "problems": problems}


def recheck(rec, root, target, lang) -> list:
    """The problems a draft of `target` (one film, or a list of the title's films) would be blocked on now, in a
    manifest's order (film by film: the licence re-check, then the inputs'; after its film, `film-NN: `, for several),
    without cutting anything: what a blocked manifest's problems are compared with, apart from CUT_PROBLEM ones (a cut
    that failed is tried again only when something it was made from changed: `stale`)."""
    films = _targets(target)
    out = []
    for t in films:
        got = _inputs(rec, root, t, lang)
        found = sources_problems(rec, root, t, got["used"]) + got["problems"]
        out += found if len(films) == 1 else [f"{t}: {p}" for p in found]
    return out


def build(rec, root, lang, target, spec_path=None) -> tuple:
    """Cut a trailer, a vertical reel and a thumbnail of each film of `target` (one film, or a list of the title's
    films: every one the owner watched, G5 in force) into the next new `make/promo/<lang>/draft-NNN/` and write its one
    manifest; returns (manifest path, sha256). One film's set sits at the draft's top, as it always has; several films'
    each sit in `film-NN/` (`manifest_set`). Local files only: nothing is generated, uploaded, staged or published.
    Every stem and still (the thumbnail's owner-picked still included) is re-verified first: on any problem the manifest
    is `blocked`, names each problem and holds no media. A cut that does not fit (too little film, no owner-picked
    still, a gate missed) is `blocked` the same way. A derived language (an AI-translation child root) is labelled on
    the manifest and on every asset of every film."""
    films = _targets(target)
    if len(films) > 1:
        return _build_set(rec, root, lang, films, spec_path)
    target = films[0]
    root = Path(root)
    film_source(rec, root, target)   # no draft of a film the owner has not watched
    got = _inputs(rec, root, target, lang)
    used, still, title, scores = got["used"], got["still"], got["title"], got["scores"]
    role, label = got["role"], got["label"]
    problems = sources_problems(rec, root, target, used) + got["problems"]
    out = draft_dir(root, lang)
    n = int(_DRAFT.fullmatch(out.name)[1])
    report = Path("make") / "review" / f"rubric-{target}.json"
    rubric_rel = report.as_posix() if (root / report).is_file() else None
    assets = {}
    if not problems:
        try:
            assets = _render(rec, root, lang, target, out, role=role, label=label, still=still, scores=scores,
                             title=title, spec_doc=spec(spec_path))
        except (ValueError, OSError, subprocess.CalledProcessError) as e:
            _clear(out)
            assets, problems = {}, [f"{CUT_PROBLEM}{' '.join(str(e).split())}"]
    doc = manifest(rec, root, target, lang, role=role, label=label, used=used, assets=assets, rubric=rubric_rel, n=n,
                   spec_path=spec_path, problems=[p for p in problems if p.startswith(BUILD_PROBLEM)])
    if doc["status"] == "blocked":
        _clear(out)
    return write_manifest(out, doc)


def _build_set(rec, root, lang, films, spec_path=None) -> tuple:
    """`build` of a title of several films: each film's set cut into `film-NN/` of one new draft, one manifest. Any
    film's problem blocks the whole set (no media of any film); a cut that fails clears every film's set."""
    root = Path(root)
    for t in films:
        film_source(rec, root, t)   # no draft of a film the owner has not watched
    got = {t: _inputs(rec, root, t, lang) for t in films}
    role, label = got[films[0]]["role"], got[films[0]]["label"]
    problems = {t: sources_problems(rec, root, t, got[t]["used"]) + got[t]["problems"] for t in films}
    out = draft_dir(root, lang)
    n = int(_DRAFT.fullmatch(out.name)[1])
    rubrics = {}
    for t in films:
        report = Path("make") / "review" / f"rubric-{t}.json"
        rubrics[t] = report.as_posix() if (root / report).is_file() else None
    assets = {t: {} for t in films}
    if not any(problems.values()):
        sp = spec(spec_path)
        for t in films:
            try:
                (out / t).mkdir()
                g = got[t]
                assets[t] = _render(rec, root, lang, t, out / t, role=role, label=label, still=g["still"],
                                    scores=g["scores"], title=g["title"], spec_doc=sp)
            except (ValueError, OSError, subprocess.CalledProcessError) as e:
                _clear(out)
                assets = {x: {} for x in films}
                problems[t] = [f"{CUT_PROBLEM}{' '.join(str(e).split())}"]
                break
    doc = manifest_set(rec, root, lang, role=role, label=label, n=n, spec_path=spec_path, films=[
        {"target": t, "used": got[t]["used"], "assets": assets[t], "rubric": rubrics[t],
         "problems": [p for p in problems[t] if p.startswith(BUILD_PROBLEM)]} for t in films])
    if doc["status"] == "blocked":
        _clear(out)
    return write_manifest(out, doc)


def cmd_promo(args) -> int:
    """eav promo --root R [--lang L] [--target film-NN]: the in-process build make runs, for an operator by hand (every
    film of the title, one draft set each, unless --target names one). It cuts a new draft only when there is no current
    one of those films (or it is stale), prints the manifest, and names the owner's review command; it records no review
    and passes no gate."""
    from . import makereview
    cli = _cli()
    rec = cli._record(args.root)
    root = rec.root
    own = (rec.data.get("source") or {}).get("language")
    lang = args.lang or own
    if lang != own:
        raise cli.Stop(f"--lang {lang} is not this root's language ({own}); a derived language's drafts are cut in its "
                       "own child root", f"{cli.PROG} promo --root <the {lang} root> --lang {lang}")
    films = [args.target] if args.target else targets(rec)
    for target in films:
        try:
            film_source(rec, root, target)
        except ValueError as e:
            raise cli.Stop(str(e), f"{target} is approved first ({cli.PROG} episodes --root {root} --approve --independent-review ...)") \
                from e
    try:
        got = current(root, lang)
        if got is not None and targets_of(got[0]) != films:
            got = None
    except ValueError:
        got = None
    if got is not None and not stale(root, lang, rec) and got[0]["status"] == "draft":
        doc, sha = got
        print(f"promo: the current {lang} drafts (draft {doc['n']}, manifest sha256 {sha}) are not stale; nothing is cut "
              "again")
    else:
        path, sha = build(rec, root, lang, films)
        doc = json.loads(Path(path).read_text(encoding="utf-8"))
        print(f"promo: cut the {lang} drafts of {names(films)} into {Path(path).parent} (manifest sha256 {sha}, status "
              f"{doc['status']}); local files only: nothing leaves this machine")
    for sub, e in entries(doc):
        for kind, a in sorted((e.get("assets") or {}).items()):
            print(f" {kind}: {sub + '/' if sub else ''}{a['file']} sha256 {a['sha256']}")
    for p in doc.get("problems") or []:
        print(f" PROBLEM: {p}")
    print("Next: " + (f"an independent reviewer checks the drafts: {makereview.owner_command(root, 'promo', lang=lang, sha=sha)}"
                      if doc["status"] == "draft" else "root fixes each problem above, then cuts the drafts again"))
    return 0


def manual_export(root, film_path, *, decision_path=None, metadata=None, account_id=None, platform="youtube"):
    """Final manual release package for this exact candidate; drafts remain preparatory.

    A parent film's review does not clear a different thumbnail, title or promo cut.
    """
    from . import social
    return social.manual_export(root, film_path, decision_path=decision_path, metadata=metadata,
                                account_id=account_id, platform=platform)
