"""The series release pack (schema eav.release-pack/1): one film's claims, faceless stills, sensitivity items, legal
clearance and script binding read together into a hold. The script binding (`script_ok`) requires the film's production
record (`<root>/record.json`) to have been built from the scripts now on disk: its `source.adapter.input_sha256` must equal
`series.scripts_sha256(<root>/outline.md)` as the files are now.

The status is exactly `held` or `ready_for_owner_review` and nothing else: the pack never says, and never records, that
anything is approved, published or scheduled. Every gate fails closed: a missing or unreadable file, a still with no
usable face verdict, a malformed clearance or sensitivity file and an open sensitivity item each hold the pack. The
face gate's verdicts are a screening, not a certificate: a verdict made by another gate version or code than the current
`facegate` (its `version` and `code_sha256`) or with other thresholds holds (judge it again), and while the thresholds are
not calibrated the pack says so; the pack recomputes that from the calibration record (`calibrate.status`) and never
trusts the verdict file's own `thresholds_calibrated` flag. Read-only apart from `<film_dir>/release-pack.json`: no spending, no
provider call, no network, and the owner's files (clearance, sensitivity, claims) are never edited. The claims gate also
requires the series manifest (`<root>/manifest.json`): the ledger's source must be the film's chapter text in it."""
import hashlib
import json
import re
from pathlib import Path

from . import calibrate, claims, facegate, sourcerights

SCHEMA = "eav.release-pack/1"
SENSITIVITY_SCHEMA = "eav.series-sensitivity/1"
STATUS_HELD = "held"
STATUS_READY = "ready_for_owner_review"
SENSITIVITY = Path(__file__).resolve().parents[2] / "references" / "series-sensitivity.json"


def _read(path) -> object:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _is_int(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


# ------------------------------------------------------------------------------------------------ claims
def _manifest_problems(root: Path, doc, film_no: int, manifest_path) -> tuple:
    """(problems, record): the manifest binding (claims.manifest_problems), plus the pack's own re-hash of the film's
    chapter file `<root>/<row file>` against the row's sha256. The pack requires the manifest: a missing or unreadable
    one is a hold, never a pass. `record` is {"path", "sha256", "manuscript_sha256"} of the manifest read, or None."""
    path = Path(manifest_path) if manifest_path else root / "manifest.json"
    try:
        raw = path.read_bytes()
        manifest = json.loads(raw.decode("utf-8"))
    except (OSError, ValueError) as e:
        return [f"manifest: no usable series manifest at {path} ({type(e).__name__}); the ledger's source is not bound "
                "to the manuscript chapter (series-scaffold writes manifest.json; copy it and chapters/ into the title "
                "root)"], None
    try:
        shown = path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        shown = path.resolve().as_posix()
    record = {"path": shown, "sha256": hashlib.sha256(raw).hexdigest(),
              "manuscript_sha256": manifest.get("manuscript_sha256") if isinstance(manifest, dict) else None}
    problems = claims.manifest_problems(doc, manifest, film_no)
    rows = [r for r in (manifest.get("chapters") if isinstance(manifest, dict) else None) or []
            if isinstance(r, dict) and _is_int(r.get("n")) and r["n"] == film_no and isinstance(r.get("file"), str)]
    if len(rows) == 1 and claims._CHAPTER_FILE.fullmatch(rows[0]["file"]):
        f = root / rows[0]["file"]
        try:
            have = hashlib.sha256(f.read_bytes()).hexdigest()
        except OSError as e:
            problems.append(f"manifest: the chapter file {rows[0]['file']} is missing from the title root "
                            f"({type(e).__name__}); copy chapters/ from the scaffold")
        else:
            if have != rows[0].get("sha256"):
                problems.append(f"manifest: {rows[0]['file']} has sha256 {have[:12]}..., not the manifest's "
                                f"{str(rows[0].get('sha256'))[:12]}...; the chapter text changed since the scaffold")
    return problems, record


def _claims_problems(root: Path, film_dir: Path, film_no: int, scenes: list, manifest_path=None) -> tuple:
    """(problems, plans, manifest record): what `eav.cli claims` would print for this film, a missing ledger included,
    plus the manifest binding of the ledger's source, which the pack requires."""
    ledger = film_dir / "claims.json"
    plans, problems = claims.load_plans(film_dir, scenes)
    try:
        doc = _read(ledger)
    except (OSError, ValueError) as e:
        doc = None
        problems.append(f"claims: no usable ledger at {ledger} ({type(e).__name__}: {e})")
    else:
        if not isinstance(doc, dict):
            problems.append(f"claims: {ledger} is not a JSON object")
    found, record = _manifest_problems(root, doc if isinstance(doc, dict) else {}, film_no, manifest_path)
    if not isinstance(doc, dict):
        return problems, plans, record
    problems += found
    src = doc.get("source") if isinstance(doc.get("source"), dict) else {}
    chapter = Path(str(src.get("path") or ""))
    chapter = chapter if chapter.is_absolute() else root / chapter
    if not src.get("path") or not chapter.is_file():
        return problems + [f"claims: the ledger's source {src.get('path')!r} is not a readable chapter text"], plans, record
    if doc.get("film") != film_no:
        problems.append(f"claims: the ledger is for film {doc.get('film')!r}, not {film_no}")
    try:
        text = chapter.read_bytes().decode("utf-8")   # bytes: a CRLF file hashes as it is on disk
    except (OSError, ValueError) as e:
        return problems + [f"claims: the chapter text {chapter} is unreadable ({type(e).__name__}: {e})"], plans, record
    return problems + claims.check(doc, text, plans), plans, record


# ------------------------------------------------------------------------------------------------ faceless stills
def _verdict_problem(doc) -> str | None:
    """Why one `.face.json` is not a clean faceless pass (None: it is). An unreadable still, a verdict made without
    `expect_no_face`, a face found, a review finding and a verdict that judged no frame all fail. So does a verdict made by
    another gate than the current one (its `version`, `code_sha256` or `thresholds` differ from `facegate`'s own): it is
    not trusted, judge it again."""
    if not isinstance(doc, dict):
        return "its verdict is not a JSON object"
    if doc.get("unreadable"):
        return "the image could not be read, so it was not judged (an unreadable image is not faceless)"
    if doc.get("expect_no_face") is not True:
        return "it was not judged as a faceless shot (expect_no_face is not true)"
    if doc.get("pass") is not True:
        return "the face gate did not pass it"
    if doc.get("needs_review"):
        return "the face gate left it needing review"
    if not _is_int(doc.get("faces_found")) or doc["faces_found"] != 0:
        return f"faces_found is {doc.get('faces_found')!r}, not 0"
    if not _is_int(doc.get("sampled")) or doc["sampled"] < 1:
        return "no frame was judged"
    return _gate_problem(doc)


def _gate_problem(doc: dict) -> str | None:
    """Why a verdict was not made by the current face gate (None: it was): its `version`, `code_sha256` and `thresholds`
    must equal facegate's now. A verdict with none of them (hand-written, or from before they were recorded) fails closed."""
    if doc.get("version") != facegate.VERSION or doc.get("code_sha256") != facegate.CODE_SHA256:
        return (f"the verdict was made by face gate version {doc.get('version')!r}, code {str(doc.get('code_sha256'))[:12]}; "
                f"the current gate is version {facegate.VERSION}, code {facegate.CODE_SHA256[:12]}; judge it again "
                "(facegate --expect-no-face)")
    if doc.get("thresholds") != json.loads(json.dumps(facegate.THRESHOLDS)):
        return "the verdict was judged with thresholds other than the current gate's; judge it again (facegate --expect-no-face)"
    return None


def _picks(root: Path, film_no: int, sid) -> tuple:
    """(current media, why some could not be found): `cli._scene_face_media`, the reader qc uses for the picks the film
    would be assembled from now (the Wan chain of each Wan shot, the picked still of every other shot), each with its
    current sha256. Imported here only: cli imports this module lazily too. A failure to read the picks is a reason."""
    from . import cli
    try:
        rec = cli._record(root)
        return cli._scene_face_media(rec, f"film-{film_no:02d}", sid)
    except Exception as e:   # fail closed: Stop, a broken archive, a missing record, anything: the picks were not read
        return [], [f"the current picks could not be read ({type(e).__name__}: {e})"]


def _faceless(root: Path, film_no: int, plans: list) -> tuple:
    """(problems, the number of clean verdicts). Every CURRENT picked medium of every shot (the still, or each clip of a Wan chain)
    needs `qc/faces/<scene>/<key>.face.json` that is clean AND records the sha256 of that very medium: a verdict of
    another file (a replaced still) is stale, a medium with no verdict is missing, a chain with some clips judged is partly judged."""
    problems, clean = [], 0
    if not plans:
        problems.append("faceless: the film has no shot plan, so no still was checked")
    for sp in plans:
        sid = sp.get("scene_id")
        d = root / "qc" / "faces" / str(sid)
        shots = sp.get("shots") or []
        if not shots:
            problems.append(f"faceless: scene {sid} has no shots")
        media, unfound = _picks(root, film_no, sid)
        problems += [f"faceless: scene {sid}: {why} (missing media)" for why in unfound]
        by_shot = {}
        for m in media:
            by_shot.setdefault(m.get("shot"), []).append(m)
        wanted = {f"{m['key']}.face.json" for m in media}
        stray = sorted(p.name for p in d.glob("*.face.json") if p.name not in wanted) if d.is_dir() else []
        hint = (f"; found other verdicts there ({', '.join(stray[:6])}{', ...' if len(stray) > 6 else ''}): facegate names a "
                "verdict after the gated file's stem and the pack reads <scene>-<n>, so gate "
                f"film/film-{film_no:02d}/stills/<scene>-<n>.png, not a pick named <key>--cN") if stray else ""
        for s in shots:
            n = s.get("n")
            mine = by_shot.get(n, [])
            if not mine and not unfound:
                problems.append(f"faceless: shot {n} ({sid}-{n}) has no current picked medium (missing media), so nothing was judged")
            absent, found_one = [], False
            for m in mine:
                key = m["key"]
                p = d / f"{key}.face.json"
                try:
                    doc = _read(p)
                except FileNotFoundError:
                    absent.append(key)
                    continue
                except (OSError, ValueError) as e:
                    found_one = True
                    problems.append(f"faceless: shot {n} {key}: the verdict {p.name} is unreadable ({type(e).__name__}); "
                                    "an unjudged still is not faceless")
                    continue
                found_one = True
                if isinstance(doc, dict) and doc.get("sha256") != m.get("sha256"):
                    problems.append(f"faceless: shot {n} {key}: the verdict is stale (it judged sha256 "
                                    f"{str(doc.get('sha256'))[:12]}, the current file is {str(m.get('sha256'))[:12]}); judge it again")
                    continue
                why = _verdict_problem(doc)
                if why:
                    problems.append(f"faceless: shot {n} {key} ({p.name}): {why}")
                    continue
                clean += 1
            if absent and found_one:
                problems.append(f"faceless: shot {n} is partly judged: no verdict for {', '.join(absent)} "
                                f"({len(mine) - len(absent)} of {len(mine)} judged){hint}")
            elif absent:
                problems.append(f"faceless: shot {n} {', '.join(absent)} has no face verdict in {d} (missing; "
                                f"an unjudged still is not faceless){hint}")
    return problems, clean


# ------------------------------------------------------------------------------------------------ sensitivity
def _reference_ids() -> list:
    """The ids of references/series-sensitivity.json. ValueError when the skill's own list is unusable (wrong schema, no
    items, an item without a non-empty text, an empty or repeated id): it is not a hold the owner can clear."""
    try:
        ref = _read(SENSITIVITY)
    except (OSError, ValueError) as e:
        raise ValueError(f"sensitivity: the item list {SENSITIVITY} is unreadable ({type(e).__name__}: {e})") from e
    items = ref.get("items") if isinstance(ref, dict) else None
    if not isinstance(ref, dict) or ref.get("schema") != SENSITIVITY_SCHEMA or not isinstance(items, list) or not items:
        raise ValueError(f"sensitivity: {SENSITIVITY} must be {{\"schema\": \"{SENSITIVITY_SCHEMA}\", \"items\": [...]}} with items")
    ids = []
    for i, it in enumerate(items):
        if (not isinstance(it, dict) or not isinstance(it.get("id"), str) or not it["id"].strip()
                or not isinstance(it.get("text"), str) or not it["text"].strip()):
            raise ValueError(f"sensitivity: item #{i + 1} of {SENSITIVITY} needs a non-empty id and text")
        ids.append(it["id"])
    if len(set(ids)) != len(ids):
        raise ValueError(f"sensitivity: {SENSITIVITY} repeats an id")
    return ids


def _sensitivity(film_dir: Path, sensitivity_path) -> tuple:
    """({item id: "open" | "cleared"}, problems). Cleared only by the owner's file {"cleared": [ids], "by", "quote"};
    a missing or malformed file clears nothing."""
    ids = _reference_ids()
    path = Path(sensitivity_path) if sensitivity_path else film_dir / "sensitivity.json"
    out, problems = {i: "open" for i in ids}, []
    try:
        doc = _read(path)
    except (OSError, ValueError) as e:
        problems.append(f"sensitivity: the owner's file {path} is missing or unreadable ({type(e).__name__}); nothing is cleared")
        doc = None
    else:
        ok = (isinstance(doc, dict) and isinstance(doc.get("cleared"), list)
              and all(isinstance(c, str) for c in doc["cleared"])
              and all(isinstance(doc.get(k), str) and doc[k].strip() for k in ("by", "quote")))
        if not ok:
            problems.append(f"sensitivity: {path} is not {{\"cleared\": [ids], \"by\", \"quote\"}}; nothing is cleared")
            doc = None
    if doc:
        for c in doc["cleared"]:
            if c in out:
                out[c] = "cleared"
    problems += [f"sensitivity: item {i} is open (the owner has not cleared it)" for i, v in out.items() if v == "open"]
    return out, problems


# ------------------------------------------------------------------------------------------------ clearance
def _script_name(root: Path, film_no: int, manifest_path=None) -> str:
    """`episodes/NN.md` for the film: NN is the stem of the film's manifest row file (`chapters/NN.txt`), the scaffold's own
    padding. Without a readable row it is the two-digit default."""
    try:
        rows = _read(Path(manifest_path) if manifest_path else root / "manifest.json")["chapters"]
        for r in rows:
            m = claims._CHAPTER_FILE.fullmatch(r["file"]) if _is_int(r.get("n")) and r["n"] == film_no else None
            if m:
                return f"episodes/{m.group(1)}.md"
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        pass
    return f"episodes/{film_no:02d}.md"


def _clearance(root: Path, clearance_path, film_no: int, manifest_path=None) -> tuple:
    """(reasons, binding): why the legal clearance does not hold (empty: it does), and `{"script", "sha256"}`, the film's own
    script `<root>/episodes/NN.md` and the sha256 of its raw bytes (None when unreadable). The owner's clearance block is
    re-verified against its evidence, the policy and the exact input as they are now, must cover every active region, and
    its `input_sha256` must be the sha256 of that script, so the clearance covers the script as written."""
    script = _script_name(root, film_no, manifest_path)
    try:
        have = sourcerights.sha256_file(root / script)
    except OSError as e:
        have = None
        script_problem = (f"clearance: the film's script {script} is missing or unreadable in the title root ({type(e).__name__}); "
                          "the clearance is bound to its bytes, so copy episodes/ from the scaffold")
    else:
        script_problem = None
    extra = [script_problem] if script_problem else []
    binding = {"script": script, "sha256": have}
    path = Path(clearance_path) if clearance_path else root / "clearance.json"
    try:
        doc = _read(path)
    except (OSError, ValueError) as e:
        return [f"clearance: no usable clearance file at {path} ({type(e).__name__}); held until the owner's legal clearance is recorded"] + extra, binding
    block = doc.get("clearance") if isinstance(doc, dict) and isinstance(doc.get("clearance"), dict) else doc
    if not isinstance(block, dict):
        return [f"clearance: {path} is not a clearance object"] + extra, binding
    try:
        reasons = list(sourcerights.verify_clearance(block, policy_path=sourcerights.POLICY, base=path))
        want = sourcerights.active_regions(sourcerights.POLICY)[0]
    except (ValueError, OSError, KeyError, TypeError) as e:
        return [f"clearance: could not be verified ({type(e).__name__}: {e})"] + extra, binding
    regions = block.get("regions")
    if not isinstance(regions, list) or not set(want) <= set(regions):
        missing = sorted(set(want) - set(regions if isinstance(regions, list) else []))
        reasons.append(f"region coverage: the clearance does not cover every active region (missing {missing})")
    bound = block.get("input_sha256")
    if script_problem:
        reasons += extra
    elif bound not in (None, "") and bound != have:   # an absent hash already holds in verify_clearance; any other value, whatever its type, must equal the script's sha256
        reasons.append(f"the clearance is bound to input {str(bound)[:12]}..., not this film's script {script} ({have[:12]}...); "
                       "the owner must re-clear after any script edit")
    return [r if r.startswith("clearance") else f"clearance: {r}" for r in reasons], binding


# ------------------------------------------------------------------------------------------------ script binding
_HEX64 = re.compile(r"[0-9a-f]{64}")


def _script_binding(root: Path, film_no: int, manifest_path=None) -> tuple:
    """(reasons, binding): why the film's production record was not built from the scripts now on disk (empty: it was), and
    `{"recorded", "now"}`. `recorded` is `source.adapter.input_sha256` of `<root>/record.json`, as `make --series` stored it
    (None unless it is a 64-hex string); `now` is `series.scripts_sha256(<root>/outline.md)`, the outline and every episode
    script it names as they are now (None when it cannot be computed). A missing or malformed record (a JSON null included),
    a missing hash, a hash that is not 64 lowercase hex digits of a string, a missing or unreadable outline and a hash that
    differs each hold. So does an outline that does not list the film's own script: exactly one outline episode must have
    `n == film_no` and its `script` must be the file the clearance binds (`episodes/NN.md`, see `_script_name`). The clearance
    binds the script's bytes; this binds the film that was made to them. No reason echoes text from an outline (a path
    may hold any character), so the pack always writes as UTF-8, and no hostile input raises."""
    from . import series   # lazily: series imports cli, which imports this module lazily
    root = Path(root)
    reasons, recorded, now = [], None, None
    record_ok = True
    try:
        data = json.loads((root / "record.json").read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError) as e:
        record_ok = False
        reasons.append(f"script: no usable production record at {root / 'record.json'} ({type(e).__name__}); the film is not "
                       "bound to its scripts (make --series records adapter.input_sha256 there)")
    if record_ok:
        src = data.get("source") if isinstance(data, dict) else None
        ad = src.get("adapter") if isinstance(src, dict) else None
        value = ad.get("input_sha256") if isinstance(ad, dict) else None
        if isinstance(value, str) and _HEX64.fullmatch(value):
            recorded = value
        else:
            reasons.append("script: the production record has no source.adapter.input_sha256 that is 64 lowercase hex "
                           f"digits (found {type(value).__name__}); the film was not built from scripts by `make --series`")
    outline = root / "outline.md"
    want = _script_name(root, film_no, manifest_path)
    try:
        now = series.scripts_sha256(outline)
        mine = [ep for ep in series.parse_outline(outline)["episodes"] if ep["n"] == film_no]
    except (ValueError, OSError, KeyError, RecursionError) as e:
        now = None
        reasons.append(f"script: the scripts cannot be hashed from {outline} ({type(e).__name__}); copy outline.md and "
                       "episodes/ from the scaffold into the title root")
    else:
        if len(mine) != 1:
            reasons.append(f"script: the outline lists {len(mine)} episodes numbered {film_no}, not exactly 1; it must list "
                           f"the film's own script {want}")
        elif Path(mine[0]["script"]).as_posix() != want:
            reasons.append(f"script: the outline's episode {film_no} is {ascii(Path(mine[0]['script']).as_posix())}, not the "
                           f"film's script {want} that the clearance binds; the film was not built from that script")
    if recorded is not None and now is not None and recorded != now:
        reasons.append(f"script: the production record was built from scripts {recorded[:12]}..., the scripts on disk are now "
                       f"{now[:12]}...; the film must be rebuilt from, and re-signed against, the edited scripts, and the "
                       "owner's clearance must be re-bound to them")
    return reasons, {"recorded": recorded, "now": now}


# ------------------------------------------------------------------------------------------------ the pack
def _scenes(root: Path, film_no: int) -> list:
    try:
        plan = _read(root / "plan.json")
        return [sc["scene_id"] for sc in plan["plan"]["films"][film_no - 1]["scenes"]]
    except (OSError, ValueError, IndexError, KeyError, TypeError) as e:
        raise ValueError(f"film {film_no} is not in {root / 'plan.json'} ({type(e).__name__})") from e


def _l12_lines(film_dir: Path, plans: list) -> list:
    """The shot lint's `L12?` advice for the film's shot plans (`claims.l12_advice`, given the ledger's `people`), shown
    beside the faceless verdicts. Advice only: it never holds. An unreadable ledger names no people; a lint that fails is
    reported as one line, never raised."""
    try:
        people = _read(film_dir / "claims.json").get("people")
    except (OSError, ValueError, AttributeError):
        people = None
    try:
        return claims.l12_advice(plans, people if isinstance(people, list) and all(isinstance(x, str) for x in people) else [])
    except Exception as e:   # advice must not turn into a crash, or hide the hold behind a traceback
        return [f"L12? advice could not be computed ({type(e).__name__})"]


def build(root, film_no: int, *, clearance_path: str | None = None, sensitivity_path: str | None = None,
          manifest_path: str | None = None) -> dict:
    """Read the film's gates and write `<film_dir>/release-pack.json`. ValueError when the film is not in plan.json.
    `manifest_path`: the series manifest (default `<root>/manifest.json`)."""
    root = Path(root)
    if not _is_int(film_no) or film_no < 1:
        raise ValueError("film must be a whole number from 1")
    scenes = _scenes(root, film_no)
    film_dir = root / "film" / f"film-{film_no:02d}"
    claim_problems, plans, manifest = _claims_problems(root, film_dir, film_no, scenes, manifest_path)
    face_problems, clean = _faceless(root, film_no, plans)
    sens, sens_problems = _sensitivity(film_dir, sensitivity_path)
    clear_problems, binding = _clearance(root, clearance_path, film_no, manifest_path)
    script_problems, script_bind = _script_binding(root, film_no, manifest_path)
    # recomputed from the calibration record for the current gate, never read from a verdict file's own flag
    calibrated = bool(clean) and not face_problems and calibrate.status("face", dict(facegate.THRESHOLDS))["thresholds_calibrated"]
    notes = []
    if not calibrated:
        notes.append("The face gate's thresholds are not calibrated (the calibration record does not match the current gate, "
                     "or no verdict was clean): a faceless pass is a screening result, not certification. The owner's look "
                     "at the stills stands in for it.")
    l12 = _l12_lines(film_dir, plans)
    if l12:
        notes.append("L12? advice (a face or a real person's likeness may be asked for; not a hold, read each line "
                     "beside the faceless verdicts): " + " | ".join(l12))
    reasons = claim_problems + face_problems + sens_problems + clear_problems + script_problems
    pack = {"schema": SCHEMA, "film": film_no,
            "status": STATUS_HELD if reasons else STATUS_READY,
            "reasons": reasons,
            "claims_ok": not claim_problems,
            "faceless_ok": not face_problems,
            "sensitivity": sens,
            "clearance_ok": not clear_problems,
            "clearance_binding": binding,
            "script_ok": not script_problems,
            "script_binding": script_bind,
            "face_gate": {"thresholds_calibrated": calibrated, "version": facegate.VERSION,
                          "code_sha256": facegate.CODE_SHA256},
            "l12_advice": l12,
            "manifest": manifest,
            "notes": notes}
    film_dir.mkdir(parents=True, exist_ok=True)
    (film_dir / "release-pack.json").write_text(json.dumps(pack, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return pack
