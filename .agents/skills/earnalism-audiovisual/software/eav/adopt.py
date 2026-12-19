"""Adoption (G1): bind media that already exists, from imported jobs, to one scene's approved shots.

Nothing is generated and nothing is spent. Every file is verified by sha256 against what its job recorded:

  record  a job imported into an eav production record (this title root, or another root named in the spec):
          the sha256 of each output artifact recorded at import, the job's built job.json (inputs.zip) and the
          motion gate verdicts recorded beside its clips;
  folder  a pilot job folder that eav never imported (inputs.zip plus the notebook's own outputs manifest.json,
          schema earnalism.audiovisual-outputs.v1, status COMPLETE, input_zip_sha256 equal to the inputs.zip).

A hand-copied file (no job) needs the operator's reason; its sha256 is recorded, and its provenance is traced
where it can be: byte-identical to a source job's output or input image, or a derivation the operator declares
from a named job file (recorded as declared, never as identical). No job manifest is ever written or edited.
"""
import hashlib
import json
import re
import zipfile
from pathlib import Path

from . import compose, cue
from .colab_jobs import (EDIT_REPO, FILM_DEPTH_REPO, FILM_REPO, MUSIC_REPO, RETOUCH_REPO, STILLS_REPO)
from .importer import OUTPUTS_SCHEMA
from .record import Record, sha256_file

SCHEMA = "earnalism.audiovisual-adoption.v1"
# the licence of each model whose outputs may be adopted (global constraints: Apache-2.0, MIT, CC0, OpenRAIL++)
MODEL_LICENCES = {STILLS_REPO: "Apache-2.0", FILM_REPO: "Apache-2.0", FILM_DEPTH_REPO: "Apache-2.0",
                  MUSIC_REPO: "Apache-2.0", EDIT_REPO: "Apache-2.0", RETOUCH_REPO: "OpenRAIL++"}
# Jobs built before the Hub moved the score model recorded its old id in their manifests; an adoption reads that record.
FORMER_MODEL_IDS = {"ACE-Step/ACE-Step-v1-3.5B": MUSIC_REPO}
KINDS = {"stills": "stills", "retouch": "retouch", "edit": "edit", "touchup": "touchup", "music": "music",
         "film_clips": "film_clips", "motion": "film_clips"}   # a pilot "motion" notebook made Wan clips and depth
_DEPTH_REPO = re.compile(r"depth-anything/[A-Za-z0-9._-]+")
IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".webp")


class Refused(ValueError):
    """The adoption does not verify; nothing was written."""


def _zip_contents(path: Path) -> tuple:
    """({image base name: sha256}, job.json dict) of a job's inputs.zip ({} and {} when it cannot be read)."""
    images, job = {}, {}
    try:
        with zipfile.ZipFile(path) as z:
            for name in z.namelist():
                if name.lower().endswith(IMAGE_EXTS):
                    images[Path(name).name] = hashlib.sha256(z.read(name)).hexdigest()
            if "job.json" in z.namelist():
                job = json.loads(z.read("job.json"))
    except (OSError, KeyError, ValueError, zipfile.BadZipFile):
        pass
    return images, job if isinstance(job, dict) else {}


class Source:
    """One job whose outputs may be adopted: {flat file name: (path, recorded sha256)}, its job.json, the sha256 of
    its input images and how it is known (provenance)."""

    def __init__(self, job_id, kind, files, job, images, prov, depth_model=None, motion=None):
        self.job_id, self.kind, self.files, self.job = job_id, kind, files, job or {}
        self.images, self.prov, self.depth_model = images, prov, depth_model
        self.motion = motion or {}   # {clip stem: (path, sha256)} of recorded motion gate verdicts

    def file(self, name: str) -> tuple:
        """(path, sha256) of one output, verified now against the sha256 its job recorded."""
        if name not in self.files:
            raise Refused(f"{self.job_id} has no output {name!r} on record")
        path, sha = self.files[name]
        if not Path(path).is_file():
            raise Refused(f"{self.job_id} output {name} is missing at {path}")
        got = sha256_file(path)
        if got != sha:
            raise Refused(f"{self.job_id} output {name}: sha256 {got[:12]}... differs from the {sha[:12]}... its job "
                          "recorded; it is not the file the job made")
        return Path(path), sha

    def item(self, key: str):
        return next((i for i in self.job.get("items") or [] if isinstance(i, dict) and i.get("key") == key), None)

    def model_repo(self):
        repo = (self.prov.get("model") or {}).get("repo")
        return FORMER_MODEL_IDS.get(repo, repo)

    def licence(self, what: str) -> dict:
        """{"model", "licence"} of an output of this job: "depth" (Depth Anything V2 Small only) or its main model."""
        repo = self.depth_model if what == "depth" else self.model_repo()
        model = self.prov.get("model") or {}
        if what == "music" and repo is None and model.get("model") == compose.COMPOSER and model.get("route") == "local" \
                and (model.get("kit") or {}).get("licence") == compose.CC0:   # stems composed here from the CC0 kit
            why = composed_licence_problems(self)   # R6: only with its owned-composition records, re-verified now
            if why:
                raise Refused(f"{self.job_id}: its locally composed stems are adopted only with a matching "
                              f"owned-composition licences.json re-verified against the CC0 kit: {'; '.join(why)}")
            return {"model": compose.COMPOSER, "licence": compose.CC0}
        if what == "depth" and repo != FILM_DEPTH_REPO:
            raise Refused(f"{self.job_id}: the depth model of its depth maps is {repo or 'not recorded'}, not "
                          f"{FILM_DEPTH_REPO} (Base and Large are non-commercial); its depth maps are not adopted")
        if repo not in MODEL_LICENCES:
            raise Refused(f"{self.job_id}: model {repo or 'not recorded'} is not one whose outputs may be adopted "
                          f"({', '.join(sorted(MODEL_LICENCES))})")
        return {"model": repo, "licence": MODEL_LICENCES[repo]}

    def depth_image_sha(self, depth_name: str):
        """sha256 of the still a depth map <stem>.depth.png was made from: the job's depth_stills entry, else its
        input image <stem>.png."""
        stem = depth_name[:-len(".depth.png")]
        listed = self.job.get("depth_stills") or {}
        for name, sha in listed.items():
            if name.rsplit(".", 1)[0] == stem:
                return sha
        return next((sha for name, sha in self.images.items() if name.rsplit(".", 1)[0] == stem), None)


LICENCES = "licences.json"   # the owned-composition records beside a composed job's stems (compose.render, R6)


def stems(src) -> list:
    """The stem file names of a music job's recorded outputs."""
    return sorted(n for n in src.files if Path(n).suffix.lower() in cue.STEM_EXTS)


def composed_licence_problems(src) -> list:
    """Why the locally composed stems of `src` may not be adopted ([] when they may): its licences.json must be the
    file its import recorded (sha256), hold an owned-composition record for every stem, and every record's samples must
    be the verified kit's (compose.check_kit() and the kit manifest's sha256s, read now, as `cue` re-verifies them)."""
    if LICENCES not in src.files:
        return [f"{LICENCES} is not among its recorded outputs (one owned-composition record per stem)"]
    try:
        path, _ = src.file(LICENCES)
        records = json.loads(Path(path).read_text(encoding="utf-8"))
    except Refused as e:
        return [str(e)]
    except (OSError, ValueError) as e:
        return [f"{LICENCES} is unreadable ({e})"]
    records = records if isinstance(records, dict) else {}
    kit, kit_err = cue._kit_hashes()
    out = [] if stems(src) else ["it has no stems on record"]
    for name in stems(src):
        rec = records.get(name)
        if not isinstance(rec, dict):
            out.append(f"{name}: no licence record in {LICENCES}")
        elif cue.licence_ok(rec, local_music=True) != cue.OWNED_RULE:
            out.append(f"{name}: the record lacks " + ", ".join(cue.owned_composition_missing(rec)))
        else:
            why = cue._composition_sample_problems(rec, kit_err, kit)
            if why:
                out.append(f"{name}: {why}")
    return out


def _section_s_marked(job):
    return "section_s" in job or any(isinstance(item, dict) and (
        any(k in item for k in ("variant", "native_size", "source_derivative"))
        or "--v-" in str(item.get("key", ""))) for item in job.get("items", []))


def _section_s_destination_evidence(root, job_id, hashes):
    if root is None:
        return False
    from .colab_jobs import _SECTION_S_AUTHORITY, _section_s_register, _section_s_authority_file
    try:
        record = Record.load(root)
        data = record.data
    except (OSError, ValueError) as error:
        raise Refused("section_s destination record cannot be classified") from error
    # Reconciliation of S authority must not hold unrelated ordinary jobs.
    # Classify from persisted evidence, even when the independent copies disagree.
    if not isinstance(data, dict):
        raise Refused("section_s destination record is malformed")
    for field, nested in (("events", "detail"), ("artifacts", "meta")):
        values = data.get(field, [])
        if not isinstance(values, list) or any(not isinstance(v, dict) or
                (nested in v and not isinstance(v[nested], dict)) for v in values):
            raise Refused("section_s destination record evidence is malformed")
    register = data.get("section_s_run")
    def raw_runs(value):
        if value is None:
            return []
        if (not isinstance(value, dict) or value.get("schema") != "eav.section-s-run/1"
                or value.get("authority_sha256") != _SECTION_S_AUTHORITY
                or value.get("title") != data.get("title_slug")
                or not isinstance(value.get("runs"), list) or not 1 <= len(value["runs"]) <= 2
                or any(not isinstance(v, dict) or not isinstance(v.get("job_id"), str)
                       or not v["job_id"].strip() for v in value["runs"])):
            raise Refused("section_s destination raw register is malformed")
        if len({v["job_id"] for v in value["runs"]}) != len(value["runs"]):
            raise Refused("section_s destination raw register has ambiguous job IDs")
        return value["runs"]
    runs = raw_runs(register)
    try:
        _section_s_register(record)
    except (OSError, ValueError):
        # Recover known IDs/pins from a readable independent marker after a clean
        # Record reset. An unreadable marker is not evidence against an ordinary job.
        try:
            authority = _section_s_authority_file(record)
            marker = json.loads(authority.read_text()) if authority.is_file() and not authority.is_symlink() else None
            marker_runs = raw_runs(marker)
        except (OSError, ValueError, Refused):
            marker, marker_runs = None, []
        runs = runs + marker_runs
    else:
        marker = None
    register = register or {}
    events = [e.get("detail") or {} for e in data.get("events", [])
              if (e.get("detail") or {}).get("authority_sha256",
                  (e.get("detail") or {}).get("section_s_authority")) == _SECTION_S_AUTHORITY]
    artifacts = [a for a in data.get("artifacts", [])
                 if (a.get("meta") or {}).get("section_s_authority") == _SECTION_S_AUTHORITY]
    if any(not isinstance(v.get("job_id"), str) or not v["job_id"].strip() for v in events) or any(
            not isinstance((a.get("meta") or {}).get("job_id"), str) or not a["meta"]["job_id"].strip() for a in artifacts):
        raise Refused("section_s destination authority evidence has ambiguous job IDs")
    ids = {v.get("job_id") for v in runs + events if isinstance(v, dict)}
    ids.update((a.get("meta") or {}).get("job_id") for a in artifacts)
    ids.discard(None)
    if job_id in ids:
        return True
    # Detect a renamed raw return by its recorded packet/return hashes too.
    evidence = [register, marker, events, [a for a in data.get("artifacts", [])
                                 if (a.get("meta") or {}).get("job_id") in ids]]
    def digests(value):
        if isinstance(value, dict):
            return set().union(*(digests(v) for v in value.values())) if value else set()
        if isinstance(value, list):
            return set().union(*(digests(v) for v in value)) if value else set()
        return {value} if isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) else set()
    return bool(set(hashes) & digests(evidence))


def record_source(src_root: Path, job_row: dict, artifacts: list, job_json: dict, label: str,
                  *, destination_root=None) -> Source:
    """A job imported into an eav record. job_row is that record's `_jobs` row (imported, not ended)."""
    jid, kind = job_row["job_id"], job_row["kind"]
    if not job_row["imported"] or job_row["superseded"] or job_row["closed"]:
        raise Refused(f"{jid} is not an imported job of {label} (superseded, closed or not imported)")
    files, motion, model, packages = {}, {}, None, None
    prefix = f"{kind}/{jid}/"
    for a in artifacts:
        m = a["meta"]
        if m.get("job_id") != jid or not a["path"].startswith(prefix):
            continue
        p = Path(src_root) / a["path"]
        if a["kind"] == "motion_gate":
            motion[p.name[:-len(".motion.json")]] = (p, a["sha256"])
            continue
        files[p.name] = (p, a["sha256"])
        model, packages = model or m.get("model"), packages or m.get("packages")
    if not files:
        raise Refused(f"{jid} has no imported output artifacts in {label}")
    images, zjob = _zip_contents(job_row["inputs_zip"]) if job_row.get("inputs_zip") else ({}, {})
    job = job_json or zjob
    depth = job.get("depth_model") or (model or {}).get("depth_repo")
    zip_sha = sha256_file(job_row["inputs_zip"]) if job_row.get("inputs_zip") and Path(job_row["inputs_zip"]).is_file() else None
    if (_section_s_marked(job) or _section_s_marked(zjob)
            or _section_s_destination_evidence(src_root, jid, [v[1] for v in files.values()])):
        # Labels are display text, and a different record can be named "this record".
        try:
            same_record = destination_root is not None and Path(src_root).resolve() == Path(destination_root).resolve()
        except (OSError, TypeError, ValueError):
            same_record = False
        if not same_record:
            raise Refused(f"{jid}: section_s needs an explicit matching destination root after import_job; "
                          "cross-record adoption is refused")
        try:
            imported = Record.load(src_root)
            from .colab_jobs import _section_s_register
            _section_s_register(imported)
        except (OSError, ValueError) as error:
            raise Refused(f"{jid}: section_s authority requires reconciliation before accepted import_job adoption") from error
        receipts = {"model-pin-receipt.json": "model_pin_receipt",
                    "section-s-attempt.json": "generation_attempt_receipt"}
        accepted = [e.get("detail") or {} for e in imported.data["events"]
                    if e.get("stage") == "import" and e.get("result") == "accepted"
                    and (e.get("detail") or {}).get("job_id") == jid]
        matching = [d for d in accepted if d.get("kind") == kind and d.get("input_zip_sha256") == zip_sha
                    and isinstance(d.get("section_s_receipts"), dict)
                    and set(d["section_s_receipts"]) == set(receipts)]
        if not any(all(any(a.get("kind") == receipt_kind and a.get("path") == prefix + name
                              and a.get("sha256") == detail["section_s_receipts"][name]
                              and (a.get("meta") or {}).get("input_zip_sha256") == zip_sha
                              for a in imported.data["artifacts"])
                       for name, receipt_kind in receipts.items()) for detail in matching):
            raise Refused(f"{jid}: section_s needs accepted import_job and both bound receipt artifacts in this record")
    prov = {"origin": "record", "record": label, "job_id": jid, "kind": kind, "model": model, "packages": packages,
            "input_zip_sha256": zip_sha, "verified_against": "the output sha256 recorded when eav imported the job"}
    return Source(jid, kind, files, job, images, prov, depth, motion)


def folder_source(folder: Path, job_id: str, label: str, *, destination_root=None) -> Source:
    """A pilot job folder eav never imported: its outputs manifest (COMPLETE) and inputs.zip, verified together."""
    folder = Path(folder)
    man_path = next((p for p in (folder / "out" / "manifest.json", folder / "manifest.json") if p.is_file()), None)
    if man_path is None:
        raise Refused(f"{label}: no outputs manifest.json in {folder} or {folder / 'out'}")
    try:
        man = json.loads(man_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise Refused(f"{label}: cannot read {man_path}: {e}") from None
    if not isinstance(man, dict) or man.get("schema") != OUTPUTS_SCHEMA or man.get("job_id") != job_id:
        raise Refused(f"{label}: {man_path} is not the outputs manifest of job {job_id}")
    if man.get("status") != "COMPLETE":
        raise Refused(f"{label}: {man_path} status is {man.get('status')!r}, not COMPLETE; nothing of it is adopted")
    zpath = folder / "inputs.zip"
    if not zpath.is_file() or sha256_file(zpath) != man.get("input_zip_sha256"):
        raise Refused(f"{label}: {zpath} is missing or its sha256 differs from the manifest's input_zip_sha256")
    kind = KINDS.get(man.get("kind"))
    if kind is None:
        raise Refused(f"{label}: job kind {man.get('kind')!r} cannot be adopted")
    outputs = man.get("outputs")
    if not isinstance(outputs, dict) or not outputs:
        raise Refused(f"{label}: {man_path} lists no outputs")
    files = {name: (man_path.parent / name, sha) for name, sha in outputs.items()}
    images, job = _zip_contents(zpath)
    if (_section_s_marked(job) or _section_s_destination_evidence(destination_root, job_id, outputs.values())):
        raise Refused(f"{job_id}: section_s folder outputs must pass import_job into this record before adoption")
    # the depth model of a pilot notebook is not in its manifest: read from the job's own notebook(s), recorded
    found = {}
    for nb in sorted(folder.glob("*.ipynb")):
        for repo in set(_DEPTH_REPO.findall(nb.read_text(encoding="utf-8", errors="replace"))):
            found.setdefault(repo, []).append({"notebook": nb.name, "sha256": sha256_file(nb)})
    depth = next(iter(found)) if len(found) == 1 else None
    prov = {"origin": "folder", "folder": label, "job_id": job_id, "kind": kind, "model": man.get("model"),
            "packages": man.get("packages"), "input_zip_sha256": man.get("input_zip_sha256"),
            "manifest_sha256": sha256_file(man_path),
            "verified_against": "the job's own outputs manifest.json (COMPLETE) and its inputs.zip sha256; "
                                "a pilot job eav never imported",
            **({"depth_model_evidence": found} if found else {})}
    return Source(job_id, kind, files, job, images, prov, depth)


def trace(sha: str, sources: list) -> list:
    """Where a hand-copied file's exact bytes come from: [{"job_id", "file", "relation"}] (outputs first)."""
    out = []
    for src in sources:
        for name, (_, s) in sorted(src.files.items()):
            if s == sha:
                out.append({"job_id": src.job_id, "file": name, "relation": "identical to the job's output"})
    for src in sources:
        for name, s in sorted(src.images.items()):
            if s == sha:
                out.append({"job_id": src.job_id, "file": name, "relation": "identical to the job's input image"})
    return out


def binding_id(scene: str, tag: str, binding: dict) -> str:
    """The adopted job's id: its content's hash, so the same adoption is the same job (idempotent)."""
    h = hashlib.sha256(json.dumps(binding, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:10]
    return f"adopt-{scene}-{tag}-{h}"
