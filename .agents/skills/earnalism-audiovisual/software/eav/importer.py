"""Verified import of Colab outputs into the production record.

Notebook kinds (narration, stills, music, retouch, edit) come back as a Drive folder whose
manifest.json lists the sha256 of every output. Reel clips come back as the
wan22 export archive and are verified by that tool's own import_export.
Any mismatch raises ImportHeld and leaves files, record and ledger unchanged.
"""
import hashlib
import io
import json
import re
import shutil
import tempfile
import zipfile
import zlib
from pathlib import Path

from . import compose, cue, motiongate
from .budget import _check_units
from .colab_jobs import EDIT_SEAM_FLAG, _load_wan_batch, edit_cell_helpers
from .record import sha256_file

OUTPUTS_SCHEMA = "earnalism.audiovisual-outputs.v1"
BOOKKEEPING = ("progress.jsonl", "sessions.jsonl", "done.json", "done.json.tmp")
_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
_SHA = re.compile(r"[0-9a-f]{64}")


class ImportHeld(Exception):
    """The downloaded outputs do not match the job; nothing was imported."""


def _read_json(path: Path, what: str) -> dict:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise ImportHeld(f"cannot read {what}: {e}") from None
    if not isinstance(data, dict):
        raise ImportHeld(f"{what} is not a JSON object")
    return data


def _kind(job: dict, build: dict) -> str:
    kind = job.get("kind") or build.get("kind")
    if kind:
        return kind
    if str(build.get("schema", "")).startswith("earnalism.wan22-batch-build"):
        return "reel_clips"
    raise ImportHeld("cannot determine job kind")


def _preflight_ledger(ledger, job_id: str, units) -> None:
    try:
        _check_units(units)
    except ValueError as e:
        raise ImportHeld(str(e)) from None
    entry = next((e for e in ledger._load() if e["job_id"] == job_id), None)
    if entry is None:
        raise ImportHeld(f"job not reserved on the ledger: {job_id!r} has no reservation on {ledger.path} (the "
                         "ledger this root pins; a reservation written into another checkout's copy is not seen)")
    if entry["state"] == "settled":
        raise ImportHeld(f"job already settled: {job_id!r}")


def import_job(record, job: dict, downloaded_dir, ledger, actual_units: float,
               *, archive=None, archive_sha256=None, modal=None) -> list:
    """`modal`: for a job run on Modal, its dollar estimate ({"usd_estimate", "usd_basis", "usage", ...}), settled on the ledger
    entry beside the CU figure."""
    job_id = job["job_id"]
    from .colab_jobs import mark_section_s_return
    try:
        section_s_expected = mark_section_s_return(record, job_id)
    except (ValueError, OSError, KeyError, TypeError) as error:
        raise ImportHeld("section_s return register refused: " + str(error)) from None
    build = _read_json(job["manifest"], "build manifest")
    kind = _kind(job, build)
    if build.get("job_id", job_id) != job_id:
        raise ImportHeld("build manifest belongs to a different job")
    local = build.get("route") == "local"      # composed on this machine: no reservation, nothing to settle
    if local:
        if actual_units not in (0, 0.0):
            raise ImportHeld(f"a local job used no CU; {actual_units!r} was given")
    else:
        _preflight_ledger(ledger, job_id, actual_units)
        if section_s_expected:   # owner section AK: nothing of the Colab run settles while its runtime is uncertain,
            from .colab_jobs import section_s_settle_check   # or above its reservation
            try:
                section_s_settle_check(record, ledger, job_id, actual_units)
            except ValueError as error:
                raise ImportHeld(str(error)) from None
    if kind not in ("narration", "stills", "music", "retouch", "edit", "reel_clips", "film_clips", "sfx", "sheets"):
        raise ImportHeld(f"unknown job kind: {kind!r}")
    dest = record.root / kind / job_id
    if dest.exists():
        raise ImportHeld(f"already imported: {dest}")
    parent_existed = dest.parent.exists()
    snapshot = (list(record.data["artifacts"]), list(record.data["events"]))
    try:  # all or nothing: files, record rows and ledger
        if kind == "reel_clips":
            artifacts, detail = _import_reel(record, job, job_id, dest, archive, archive_sha256)
        else:
            artifacts, detail = _import_notebook(record, job, job_id, kind, build,
                                                 Path(downloaded_dir), dest, section_s_expected=section_s_expected)
        record.event("import", "accepted", {"job_id": job_id, "kind": kind,
                                            "actual_units": actual_units,
                                            "files": [a["path"] for a in artifacts], **detail})
        if not local:
            ledger.settle(job_id, actual_units, **({"modal": modal} if modal is not None else {}))
    except BaseException:
        try:
            record.rollback(snapshot)
        finally:
            shutil.rmtree(dest, ignore_errors=True)
            if not parent_existed:
                try:
                    dest.parent.rmdir()
                except OSError:
                    pass
        raise
    return artifacts


def _job_keys(inputs_zip, kind) -> list:
    """The item keys the job asked for: every one needs an output."""
    try:
        with zipfile.ZipFile(inputs_zip) as z:
            data = json.loads(z.read("job.json"))
    except (OSError, KeyError, ValueError, zipfile.BadZipFile) as e:
        raise ImportHeld(f"cannot read the built job.json: {e}") from None
    rows = data.get("units") if kind == "narration" else data.get("items")
    keys = [r["unit_key" if kind == "narration" else "key"] for r in rows or []]
    if kind == "retouch":  # every retouched still also returns its <key>--mask for review
        keys += list(data.get("masks") or [])
    return keys


def _section_s_native(rows):
    """(width, height) the built job recorded for its two section S rows. The importer's picture checks follow this
    recorded size; _section_s_items has already refused a job whose rows do not both declare the one authorised size
    (colab_jobs.SECTION_S_NATIVE_SIZE, the single definition), so no size is written in this file."""
    sizes = {(row["native_size"]["width"], row["native_size"]["height"]) for row in rows}
    if len(sizes) != 1:
        raise ImportHeld("section_s variants declare different native sizes")
    return next(iter(sizes))


def _section_s_items(data):
    """Declared native sizes only for the hash-bound named exception; never infer a fallback."""
    from .colab_jobs import _section_s_size_ok
    if not isinstance(data, dict):
        raise ImportHeld("built edit job is not an object")
    rows = data.get("items") or []
    if "section_s" not in data:
        if any(isinstance(row, dict) and "native_size" in row for row in rows):
            raise ImportHeld("native edit size declaration is not bound to section_s")
        return None
    contract = data["section_s"]
    if not isinstance(contract, dict) or not isinstance(rows, list) or len(rows) != 2:
        raise ImportHeld("section_s requires exactly two declared native variants")
    if not all(isinstance(row, dict) for row in rows):
        raise ImportHeld("section_s variant is not an object")
    variants = {row.get("variant") for row in rows if isinstance(row.get("variant"), str)}
    if variants != {"neighbour", "kailas"}:
        raise ImportHeld("section_s requires neighbour and kailas variants")
    for row in rows:
        size = row.get("native_size")
        if (not isinstance(size, dict) or set(size) != {"width", "height"}
                or not _section_s_size_ok(size)
                or row.get("base") != "f01s008-4" or type(row.get("candidate")) is not int
                or row["candidate"] != 1 or row.get("canvas") is not None or row.get("mask") is not None
                or row.get("key") != "f01s008-4--v-" + row["variant"] + "--c1"):
            raise ImportHeld("section_s invalid native size declaration (not the one authorised size) or variant "
                             "identity")
    return rows


def _section_s_input_lineage(record, job_id, data, bound_inputs, expected):
    """Recheck frozen conditioning and the immutable recorded notebook, not a mutable local manifest."""
    rows = _section_s_items(data)
    if rows is None and not expected:
        return
    if rows is None or not expected:
        raise ImportHeld("section_s declaration/register identity is missing or unbound")
    artifacts = [a for a in record.data.get("artifacts", []) if a.get("kind") == "colab_job"
                 and (a.get("meta") or {}).get("job_id") == job_id]
    if len(artifacts) != 1:
        raise ImportHeld("section_s requires one recorded notebook artifact")
    root = record.root.resolve()

    def file_bytes(rel, digest):
        if not isinstance(rel, str) or Path(rel).is_absolute() or ".." in Path(rel).parts:
            raise ImportHeld("section_s recorded file is not title-relative")
        path = root / rel
        if (not path.resolve().is_relative_to(root) or not path.is_file()
                or any(p.is_symlink() for p in [path, *path.parents] if p.is_relative_to(root))):
            raise ImportHeld("section_s recorded file is missing or aliased")
        raw = path.read_bytes()
        if not isinstance(digest, str) or hashlib.sha256(raw).hexdigest() != digest:
            raise ImportHeld("section_s recorded file hash mismatch")
        return raw

    notebook = artifacts[0]
    try:
        import ast
        nb = json.loads(file_bytes(notebook["path"], notebook["sha256"]))
        if not isinstance(nb, dict) or not isinstance(nb.get("cells"), list):
            raise ImportHeld("section_s recorded notebook is malformed")
        hashes = []
        for cell in nb["cells"]:
            if not isinstance(cell, dict):
                raise ImportHeld("section_s recorded notebook cell is malformed")
            source = cell.get("source", [])
            text = source if isinstance(source, str) else "".join(source)
            if not re.search(r"(?m)^INPUT_ZIP_SHA256\s*=", text):
                continue
            for node in ast.parse(text).body:
                if (isinstance(node, ast.Assign) and len(node.targets) == 1
                        and isinstance(node.targets[0], ast.Name) and node.targets[0].id == "INPUT_ZIP_SHA256"):
                    hashes.append(ast.literal_eval(node.value))
        if hashes != [hashlib.sha256(bound_inputs).hexdigest()]:
            raise ImportHeld("section_s input archive differs from the recorded notebook binding")
    except (OSError, ValueError, KeyError, TypeError, SyntaxError) as error:
        raise ImportHeld("section_s recorded notebook binding is unreadable") from None

    from . import refsheets
    from PIL import Image
    try:
        frozen = refsheets.load(record.root)
        with zipfile.ZipFile(io.BytesIO(bound_inputs)) as archive:
            if len(archive.namelist()) != len(set(archive.namelist())):
                raise ImportHeld("section_s duplicate input archive member")

            def frozen_bytes(section, name):
                entry = frozen[section][name]
                matches = [a for a in record.data.get("artifacts", [])
                           if (a.get("meta") or {}).get("job_id") == entry["job"]
                           and Path(a.get("path", "")).name == entry["file"]
                           and a.get("sha256") == entry["sha256"]]
                if len(matches) != 1:
                    raise ImportHeld("section_s frozen conditioning artifact is missing or ambiguous")
                return entry, file_bytes(matches[0]["path"], entry["sha256"])

            def member(name, digest):
                if not isinstance(name, str) or name.startswith("/") or ".." in Path(name).parts:
                    raise ImportHeld("section_s invalid conditioning member")
                raw = archive.read(name)
                if hashlib.sha256(raw).hexdigest() != digest:
                    raise ImportHeld("section_s conditioning member hash mismatch")
                return raw

            neighbour = next(row for row in rows if row["variant"] == "neighbour")
            d = neighbour.get("source_derivative")
            required = {"parent_ref", "parent_sha256", "box", "rgb_sha256", "path", "sha256"}
            if (not isinstance(d, dict) or set(d) != required or d.get("parent_ref") != "anchor-neighbours-default"
                    or neighbour.get("refs") != [] or neighbour.get("source_ref") is not None):
                raise ImportHeld("section_s neighbour requires its exact six-key conditioning lineage")
            parent, raw = frozen_bytes("anchors", d["parent_ref"])
            if parent["sha256"] != d["parent_sha256"]:
                raise ImportHeld("section_s conditioning frozen parent hash mismatch")
            box = d["box"]
            if not isinstance(box, list) or len(box) != 4 or any(type(n) is not int for n in box):
                raise ImportHeld("section_s invalid conditioning crop box")
            with Image.open(io.BytesIO(raw)) as image:
                image.load()
                if not (0 <= box[0] < box[2] <= image.width and 0 <= box[1] < box[3] <= image.height):
                    raise ImportHeld("section_s conditioning crop outside parent")
                crop = image.convert("RGB").crop(tuple(box))
            raw_child = member(neighbour["source"], neighbour["source_sha256"])
            if hashlib.sha256(raw_child).hexdigest() != d["sha256"]:
                raise ImportHeld("section_s derivative member differs from its lineage")
            with Image.open(io.BytesIO(raw_child)) as image:
                image.load()
                if (image.format != "PNG" or image.mode != "RGB" or image.size != crop.size
                        or image.tobytes() != crop.tobytes()
                        or hashlib.sha256(image.tobytes()).hexdigest() != d["rgb_sha256"]):
                    raise ImportHeld("section_s derivative is not the exact frozen-parent RGB crop")
            kailas = next(row for row in rows if row["variant"] == "kailas")
            refs = kailas.get("refs")
            if (kailas.get("source_ref") != "plate-kailas-room-day" or "source_derivative" in kailas
                    or not isinstance(refs, list) or len(refs) != 1 or not isinstance(refs[0], dict)
                    or refs[0].get("ref") != "anchor-kailas-everyday"):
                raise ImportHeld("section_s Kailas requires its exact frozen room and anchor")
            plate, plate_raw = frozen_bytes("plates", "plate-kailas-room-day")
            anchor, anchor_raw = frozen_bytes("anchors", "anchor-kailas-everyday")
            for row, entry, raw, source_key, sha_key in [(kailas, plate, plate_raw, "source", "source_sha256"),
                                                        (refs[0], anchor, anchor_raw, "member", "sha256")]:
                job_key, file_key = ("source_job", "source_file") if source_key == "source" else ("job", "file")
                if (row.get(job_key) != entry["job"] or row.get(file_key) != entry["file"]
                        or row.get(sha_key) != entry["sha256"] or member(row[source_key], row[sha_key]) != raw):
                    raise ImportHeld("section_s room/anchor member differs from its frozen reference")
    except (OSError, ValueError, KeyError, TypeError, StopIteration, zipfile.BadZipFile, refsheets.RefStop) as error:
        raise ImportHeld("section_s conditioning provenance is unreadable or incomplete") from None


def _section_s_png_complete(raw, size):
    """Bounded RGB8 scanline proof: Pillow may zero-pad a valid but short IDAT stream. `size` is the (width, height)
    the built job recorded; a header of any other size is refused."""
    native_w, native_h = size
    if type(native_w) is not int or type(native_h) is not int or native_w < 1 or native_h < 1:
        raise ValueError("recorded native size")
    if raw[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("PNG signature")
    offset, chunks, header, ended = 8, [], None, False
    while offset < len(raw):
        length = int.from_bytes(raw[offset:offset + 4], "big")
        tag = raw[offset + 4:offset + 8]
        end = offset + 12 + length
        if end > len(raw) or len(tag) != 4:
            raise ValueError("incomplete PNG chunk")
        body = raw[offset + 8:offset + 8 + length]
        if zlib.crc32(tag + body) & 0xffffffff != int.from_bytes(raw[end - 4:end], "big"):
            raise ValueError("PNG chunk CRC")
        if offset == 8:
            if tag != b"IHDR" or length != 13:
                raise ValueError("PNG header")
            header = body
        elif tag == b"IHDR":
            raise ValueError("duplicate PNG header")
        if tag == b"IDAT":
            chunks.append(body)
        if tag == b"IEND":
            if length or end != len(raw):
                raise ValueError("PNG ending")
            ended = True
        offset = end
    if not ended or header is None or header[:8] != native_w.to_bytes(4, "big") + native_h.to_bytes(4, "big") or header[8:12] != bytes((8, 2, 0, 0)) or header[12] not in (0, 1):
        raise ValueError("native RGB8 PNG header")
    passes = [(0, 0, 1, 1)] if header[12] == 0 else [(0,0,8,8),(4,0,8,8),(0,4,4,8),(2,0,4,4),(0,2,2,4),(1,0,2,2),(0,1,1,2)]
    rows = []
    for x, y, dx, dy in passes:
        width, height = max(0, (native_w - x + dx - 1) // dx), max(0, (native_h - y + dy - 1) // dy)
        if width:
            rows.extend([1 + width * 3] * height)
    expected = sum(rows)
    decoder = zlib.decompressobj()
    pixels = decoder.decompress(b"".join(chunks), expected + 1)
    if len(pixels) != expected or not decoder.eof or decoder.unused_data or decoder.unconsumed_tail:
        raise ValueError("PNG scanline data is incomplete or excessive")
    cursor = 0
    for length in rows:
        if pixels[cursor] > 4:
            raise ValueError("PNG scanline filter")
        cursor += length


def _section_s_receipts(data, model, build, outputs, present, zip_sha, job_id):
    """Check returned evidence against the built inputs; this is not visual or rights acceptance."""
    rows = _section_s_items(data)
    if rows is None:
        return None
    from .colab_jobs import EDIT_REPO, EDIT_PIPELINE, JOB_SCHEMA
    contract = data["section_s"]
    revision, files = contract.get("revision"), contract.get("model_files_sha256")
    if (not isinstance(revision, str) or not re.fullmatch(r"[0-9a-f]{40}", revision)
            or not isinstance(files, dict) or not files):
        raise ImportHeld("section_s missing pinned revision or model file hashes")
    for name, want in files.items():
        if (not isinstance(name, str) or not name or name.startswith("/") or "\\" in name
                or any(p in ("", ".", "..") for p in name.split("/"))
                or not isinstance(want, str) or not _SHA.fullmatch(want)):
            raise ImportHeld("section_s invalid model file hash declaration")
    if (data.get("schema") != JOB_SCHEMA or data.get("kind") != "edit" or data.get("job_id") != job_id or data.get("title") != "thakurda"
            or data.get("target") != "film-01" or data.get("model") != EDIT_REPO
            or data.get("pipeline") != EDIT_PIPELINE or model.get("pipeline") != EDIT_PIPELINE
            or build.get("kind") != "edit" or build.get("job_id") != job_id or build.get("inputs_sha256") != zip_sha
            or build.get("model") != {"repo": EDIT_REPO, "revision": revision}
            or model.get("repo") != EDIT_REPO or model.get("revision") != revision):
        raise ImportHeld("section_s model/revision/job identity differs from the bound build")
    if model.get("transformer_precision") != "bf16" or model.get("text_encoder_precision") != "bf16":
        raise ImportHeld("section_s returned quantized or mismatching model precision; bf16 required")
    recorded = _section_s_native(rows)   # the size the built job recorded for both rows
    native = model.get("native_size")
    if (not isinstance(native, dict) or set(native) != {"width", "height"}
            or any(type(native[k]) is not int for k in native)
            or (native["width"], native["height"]) != recorded):
        raise ImportHeld("section_s returned native size differs from its bound inputs")
    pngs = [row["key"] + ".png" for row in rows]
    receipt_kinds = {"model-pin-receipt.json": "model_pin_receipt",
                     "section-s-attempt.json": "generation_attempt_receipt"}
    if set(outputs) != set(pngs) | set(receipt_kinds):
        raise ImportHeld("section_s needs exactly two variant PNGs and both receipts")
    receipts = {}
    for name in receipt_kinds:
        raw = present[name].read_bytes()
        if hashlib.sha256(raw).hexdigest() != outputs[name]:
            raise ImportHeld("section_s receipt sha256 changed during import")
        try:
            body = json.loads(raw)
        except (ValueError, UnicodeError):
            raise ImportHeld("section_s receipt is not valid JSON: " + name) from None
        if not isinstance(body, dict) or body.get("input_zip_sha256") != zip_sha:
            raise ImportHeld("section_s receipt is missing or belongs to another input zip")
        receipts[name] = body
    pin = receipts["model-pin-receipt.json"]
    if set(pin) != {"files", "resolved_revision", "repo", "input_zip_sha256"}:
        raise ImportHeld("section_s pin receipt has an unsupported schema")
    if (model.get("pin_receipt_sha256") != outputs["model-pin-receipt.json"]
            or pin.get("repo") != EDIT_REPO or pin.get("resolved_revision") != revision):
        raise ImportHeld("section_s model-pin receipt hash/repo/revision mismatch")
    verified = pin.get("files")
    if not isinstance(verified, dict) or set(verified) != set(files):
        raise ImportHeld("section_s receipt does not cover every declared model file")
    for name, want in files.items():
        row = verified[name]
        if (not isinstance(row, dict) or set(row) != {"sha256", "bytes"} or row.get("sha256") != want
                or type(row.get("bytes")) is not int or row["bytes"] < 0):
            raise ImportHeld("section_s model file receipt mismatch: " + name)
    attempt = receipts["section-s-attempt.json"]
    if set(attempt) != {"input_zip_sha256", "outputs", "state", "output_sha256", "output_rgb_sha256"}:
        raise ImportHeld("section_s attempt receipt has an unsupported schema")
    if attempt.get("outputs") != pngs or attempt.get("state") != "COMPLETE":
        raise ImportHeld("section_s attempt receipt must close the two expected outputs")
    raw_hashes, rgb_hashes = attempt.get("output_sha256"), attempt.get("output_rgb_sha256")
    if (not isinstance(raw_hashes, dict) or set(raw_hashes) != set(pngs)
            or not isinstance(rgb_hashes, dict) or set(rgb_hashes) != set(pngs)):
        raise ImportHeld("section_s completed attempt needs both exact output hash maps")
    from PIL import Image
    for name in pngs:
        raw = present[name].read_bytes()
        if raw_hashes[name] != outputs[name] or hashlib.sha256(raw).hexdigest() != raw_hashes[name]:
            raise ImportHeld("section_s completed attempt raw output hash mismatch: " + name)
        try:
            _section_s_png_complete(raw, recorded)
            with Image.open(io.BytesIO(raw)) as image:
                image.load()
                if image.format != "PNG" or image.mode != "RGB" or image.size != recorded:
                    raise ImportHeld("section_s completed output must be native RGB PNG: " + name)
                digest = hashlib.sha256(image.tobytes()).hexdigest()
        except (OSError, ValueError, zlib.error) as error:
            raise ImportHeld("section_s completed output cannot be decoded: " + name) from None
        if digest != rgb_hashes[name]:
            raise ImportHeld("section_s completed attempt decoded output hash mismatch: " + name)
    return {"receipt_kinds": receipt_kinds, "pngs": pngs,
            "receipt_hashes": {name: outputs[name] for name in receipt_kinds}}


def _edit_sizes(inputs_zip) -> dict:
    """{item key: ((width, height), canvas or None)} of an edit job: a canvas item's output is the canvas size it
    declared; every other item's output is its source still's size (the cell resizes it back with fit_back)."""
    from PIL import Image
    try:
        with zipfile.ZipFile(inputs_zip) as z:
            data = json.loads(z.read("job.json"))
            native = _section_s_items(data)
            items = data.get("items") or []
            if native is not None:
                return {it["key"]: ((it["native_size"]["width"], it["native_size"]["height"]), None)
                        for it in native}
            sizes, out = {}, {}
            for it in items:
                canvas = it.get("canvas")
                if canvas:
                    out[it["key"]] = ((int(canvas["width"]), int(canvas["height"])), canvas)
                    continue
                if it["source"] not in sizes:
                    with Image.open(io.BytesIO(z.read(it["source"]))) as im:
                        sizes[it["source"]] = im.size
                out[it["key"]] = (tuple(sizes[it["source"]]), None)
            return out
    except (OSError, KeyError, ValueError, TypeError, zipfile.BadZipFile) as e:
        raise ImportHeld(f"cannot read the built job.json or its source stills: {e}") from None


def _edit_check_sizes(present: dict, outputs: dict, inputs_zip) -> dict:
    """Every edit output of a job item must be exactly its expected size; returns {output name: canvas} of the
    canvas items' outputs (recorded with each file)."""
    from PIL import Image
    expected, canvases = _edit_sizes(inputs_zip), {}
    for name in sorted(outputs):
        key = Path(name).stem
        if key not in expected:
            continue
        size, canvas = expected[key]
        try:
            with Image.open(present[name]) as im:
                got = im.size
        except OSError as e:
            raise ImportHeld(f"cannot read edit output {name}: {e}") from None
        if tuple(got) != size:
            what = "the canvas it declared" if canvas else "its source still's size"
            raise ImportHeld(f"edit output {name} is {got[0]}x{got[1]}, not {size[0]}x{size[1]} ({what})")
        if canvas:
            canvases[name] = canvas
    return canvases


def _edit_canvas_quality(present: dict, canvases: dict, inputs_zip) -> dict:
    """{output name: {"trim", "seam_score", "seam_flag"}} of the canvas outputs, measured here with the notebook's own
    helpers: the source's letterbox trim (when the job's canvas asked for one) fixes the centre band, and the seam
    score of the output across that band's blended edges flags it for review above EDIT_SEAM_FLAG."""
    from PIL import Image
    if not canvases:
        return {}
    ns = edit_cell_helpers()
    none = {"top": 0, "bottom": 0, "left": 0, "right": 0}
    try:
        with zipfile.ZipFile(inputs_zip) as z:
            sources = {it["key"]: it["source"] for it in json.loads(z.read("job.json")).get("items") or []}
            out = {}
            for name, canvas in sorted(canvases.items()):
                with Image.open(io.BytesIO(z.read(sources[Path(name).stem]))) as src:
                    trim = ns["letterbox_trim"](src, **canvas["trim"]) if canvas.get("trim") else dict(none)
                    size = ns["trim_image"](src, trim).size
                box = ns["canvas_box"](size, (int(canvas["width"]), int(canvas["height"])))
                with Image.open(present[name]) as im:
                    score = round(ns["seam_score"](im, box, int(canvas.get("feather_px", 0))), 2)
                out[name] = {"trim": trim, "seam_score": score, "seam_flag": score > EDIT_SEAM_FLAG}
            return out
    except (OSError, KeyError, ValueError, TypeError, zipfile.BadZipFile) as e:
        raise ImportHeld(f"cannot score the canvas outputs against their sources: {e}") from None


def _depth_names(inputs_zip) -> list:
    try:
        with zipfile.ZipFile(inputs_zip) as z:
            return sorted((json.loads(z.read("job.json")).get("depth_stills") or {}))
    except (OSError, KeyError, ValueError, zipfile.BadZipFile) as e:
        raise ImportHeld(f"cannot read the built job.json: {e}") from None


_SFX = re.compile(r"sfx-([a-z0-9][a-z0-9-]*-[0-9]+\.(?:ogg|oga|opus|wav|flac|mp3)|licences\.json)")


def _film_place(name: str) -> tuple:
    """film_clips layout: (subfolder, file name) of one output. Each clip's files go under clips/, a still's
    depth map under depth/, and the fetched sounds (flat Drive names sfx-<name>-<n>.<ext> and
    sfx-licences.json) under sfx/ without the prefix."""
    if name.endswith((".mp4", ".last.png", ".last-depth.png")):
        return "clips", name
    if name.endswith(".depth.png"):
        return "depth", name
    m = _SFX.fullmatch(name)
    if m:
        return "sfx", m.group(1)
    raise ImportHeld(f"unexpected film_clips output: {name!r}")


_SFX_JOB = re.compile(r"sfx-([a-z0-9][a-z0-9-]*)-([0-9]+)\.wav|sfx-licences\.json")


def _sfx_requested(inputs_zip) -> dict:
    try:
        with zipfile.ZipFile(inputs_zip) as z:
            sfx = json.loads(z.read("job.json")).get("sfx")
    except (OSError, KeyError, ValueError, zipfile.BadZipFile) as e:
        raise ImportHeld(f"cannot read the built job.json: {e}") from None
    if not isinstance(sfx, dict) or not sfx:
        raise ImportHeld("the built job.json asks for no sounds")
    return sfx


def _sfx_check(present: dict, requested: dict) -> dict:
    """Fail-closed licence gate of an sfx job: every sound has a record that eav.cue.licence_ok accepts (CC0, or
    public domain by the author's own release), every record has its sound, and every sound is one the job asked for.
    Returns {"review": [wav names whose title/description miss the query], "missing": [names with no sound]}."""
    sounds = sorted(n for n in present if n != "sfx-licences.json")
    for n in present:
        if not _SFX_JOB.fullmatch(n):
            raise ImportHeld(f"unexpected sfx output: {n!r} (only sfx-<name>-<n>.wav and sfx-licences.json)")
    if "sfx-licences.json" not in present:
        raise ImportHeld("sfx-licences.json is missing: no sound is imported without its licence record")
    if not sounds:
        raise ImportHeld("no sound was kept (nothing CC0 or author-released public domain matched); nothing imported")
    try:
        records = json.loads(present["sfx-licences.json"].read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise ImportHeld(f"cannot read sfx-licences.json: {e}") from None
    if not isinstance(records, dict) or set(records) != set(sounds):
        raise ImportHeld("sfx-licences.json must hold exactly one record per sound: sounds "
                         f"{sounds}, records {sorted(records) if isinstance(records, dict) else records!r}")
    review, found = [], set()
    for n in sounds:
        name = _SFX_JOB.fullmatch(n).group(1)
        if name not in requested:
            raise ImportHeld(f"{n} is a sound nobody asked for (the job's sounds: {', '.join(sorted(requested))})")
        if cue._owned_claim(records[n]):
            raise ImportHeld(f"{n} claims the owned-composition licence, which is accepted only for a locally composed "
                             "music job (job music --local), never for an sfx sound: refused")
        if cue.licence_ok(records[n]) is None:
            lic = records[n].get("licence") if isinstance(records[n], dict) else records[n]
            raise ImportHeld(f"{n} has no CC0 or author-released public-domain licence record (its record says "
                             f"{lic!r}; \"Public domain\" alone is not enough without the author's release): refused")
        found.add(name)
        if not cue.sfx_matches_query(records[n], requested[name]):
            review.append(n)
    return {"review": review, "missing": sorted(set(requested) - found), "records": records}


def _flat_name(kind: str, name: str) -> str:
    """Where a flat kind's output lands in its folder: an sfx job's sfx-<name>-<n>.wav as <name>-<n>.wav and
    sfx-licences.json as licences.json (the layout `cue --fx` reads: the licences.json beside the sounds)."""
    return name[4:] if kind == "sfx" else name


def _film_sub(name: str) -> str:
    return _film_place(name)[0]


def _check_composer(kind, build, model):
    """compose.COMPOSER's outputs are accepted only for a music job built with route "local", and such a job's only
    for COMPOSER; the samples its manifest and licence records name must be the verified kit's, byte for byte."""
    local = build.get("route") == "local"
    composer = model.get("model") == compose.COMPOSER
    if composer and not (kind == "music" and local):
        raise ImportHeld(f"outputs from {compose.COMPOSER} are accepted only for a music job built with route "
                         "\"local\" (job music --local); this job was not")
    if not local:
        return None
    if kind != "music" or not composer:
        raise ImportHeld(f"a local job's outputs must come from {compose.COMPOSER}, not {model.get('model')!r}")
    errs = compose.check_kit()
    if errs:
        raise ImportHeld("the VCSL sample kit does not verify: " + "; ".join(errs))
    kit = {s["file"]: s["sha256"] for s in json.loads((compose.KIT / "manifest.json").read_text(encoding="utf-8"))["samples"]}
    return kit


def _check_composition(manifest, present, kit) -> None:
    samples = manifest.get("samples")
    if not isinstance(samples, list) or not samples:
        raise ImportHeld("manifest.json names no samples (a composition lists the kit samples it used)")
    for s in samples:
        if not isinstance(s, dict) or kit.get(s.get("file")) != s.get("sha256"):
            raise ImportHeld(f"sample {s.get('file') if isinstance(s, dict) else s!r} is not the verified kit's "
                             "(its sha256 differs or it is not in the kit)")
    lic = present.get("licences.json")
    records = _read_json(lic, "licences.json") if lic is not None else {}
    for name in sorted(n for n in present if n.endswith(".wav")):
        rec = records.get(name)
        missing = cue.owned_composition_missing(rec)
        if cue.licence_ok(rec, local_music=True) != cue.OWNED_RULE:
            raise ImportHeld(f"{name} has no owned-composition licence record cue accepts: lacks " + ", ".join(missing))
        for s in rec["basis"]["samples"]:
            if kit.get(s["file"]) != s["sha256"]:
                raise ImportHeld(f"{name}: sample {s['file']} is not the verified kit's (sha256 differs)")


def _import_notebook(record, job, job_id, kind, build, folder: Path, dest: Path, *, section_s_expected=False):
    if not folder.is_dir():
        raise ImportHeld(f"downloaded folder not found: {folder}")
    manifest = _read_json(folder / "manifest.json", "manifest.json")
    if (manifest.get("schema") != OUTPUTS_SCHEMA or manifest.get("job_id") != job_id
            or manifest.get("kind") != kind):
        raise ImportHeld("manifest.json does not belong to this job")
    if manifest.get("status") != "COMPLETE":
        raise ImportHeld(f"manifest.json status is {manifest.get('status')!r}, not COMPLETE (a hard stop "
                         "or failed run): nothing is imported; close the job with its actual units")
    zip_sha = sha256_file(job["inputs_zip"])
    if manifest.get("input_zip_sha256") != zip_sha or build.get("inputs_sha256", zip_sha) != zip_sha:
        raise ImportHeld("input zip sha256 mismatch")
    outputs = manifest.get("outputs")
    if not isinstance(outputs, dict) or not outputs:
        raise ImportHeld("manifest lists no outputs")
    for name, digest in outputs.items():
        if not _NAME.fullmatch(name) or name in ("manifest.json", "inputs.zip", "exchange.json") + BOOKKEEPING \
                or not isinstance(digest, str) or not _SHA.fullmatch(digest):
            raise ImportHeld(f"invalid manifest entry: {name!r}")
    present = {}
    for p in folder.iterdir():
        if p.is_symlink() or not p.is_file():
            raise ImportHeld(f"unexpected non-file entry: {p.name}")
        if p.name not in BOOKKEEPING:  # resume records, never outputs
            present[p.name] = p
    copy_zip = present.pop("inputs.zip", None)
    present.pop("manifest.json")
    present.pop("exchange.json", None)  # R2 exchange capabilities in a Drive download: never imported
    if copy_zip is not None and sha256_file(copy_zip) != zip_sha:
        raise ImportHeld("inputs.zip in the download differs from the built inputs")
    if set(present) != set(outputs):
        missing, extra = set(outputs) - set(present), set(present) - set(outputs)
        raise ImportHeld(f"files differ from manifest: missing {sorted(missing)}, "
                         f"extra {sorted(extra)}")
    for name, digest in outputs.items():
        if sha256_file(present[name]) != digest:
            raise ImportHeld(f"sha256 mismatch: {name}")
    model = manifest.get("model")
    if not isinstance(model, dict) or not model:
        raise ImportHeld("manifest.json has no MODEL_INFO (model)")
    kit = _check_composer(kind, build, model)
    if kit is not None:
        _check_composition(manifest, present, kit)
    packages = manifest.get("packages")
    if kind == "sfx":   # no Python package runs in the sound job (the WAV conversion is ffmpeg, in MODEL_INFO)
        packages = packages if isinstance(packages, dict) else {}
    elif not isinstance(packages, dict) or not any(packages.values()):
        raise ImportHeld("manifest.json records no resolved package versions (packages)")
    film = kind == "film_clips"
    if film:
        for name in outputs:
            _film_sub(name)
    sfx_info = None
    if kind == "sfx":
        sfx_info = _sfx_check(present, _sfx_requested(job["inputs_zip"]))
    section_s, input_source = None, job["inputs_zip"]
    if kind == "edit":
        try:
            bound_inputs = Path(job["inputs_zip"]).read_bytes()
            if hashlib.sha256(bound_inputs).hexdigest() != zip_sha:
                raise ImportHeld("edit input zip changed during import")
            with zipfile.ZipFile(io.BytesIO(bound_inputs)) as z:
                data = json.loads(z.read("job.json"))
            _section_s_input_lineage(record, job_id, data, bound_inputs, section_s_expected)
            section_s = _section_s_receipts(data, model, build, outputs, present, zip_sha, job_id)
            if section_s is not None:
                input_source = io.BytesIO(bound_inputs)
        except (OSError, ValueError, TypeError, KeyError, zipfile.BadZipFile) as e:
            raise ImportHeld(f"cannot validate bound edit inputs/receipts: {e}") from None
    missing = [k for k in _job_keys(input_source, kind)
               if not any(Path(name).stem == k for name in outputs)]
    if film:   # every depth-only still of the job needs its depth map (C1)
        missing += [n for n in _depth_names(job["inputs_zip"])
                    if n.rsplit(".", 1)[0] + ".depth.png" not in outputs]
    if missing:
        raise ImportHeld(f"outputs miss job item(s): {', '.join(missing)}")
    canvases = _edit_check_sizes(present, outputs, input_source) if kind == "edit" else {}
    quality = _edit_canvas_quality(present, canvases, job["inputs_zip"])
    segments = _segment_seconds(job["inputs_zip"], manifest) if kind == "narration" else None
    staging = Path(tempfile.mkdtemp(dir=record.root, prefix=".import-"))
    try:
        for name in outputs:
            sub_name, dest_name = _film_place(name) if film else (None, _flat_name(kind, name))
            sub = staging / sub_name if film else staging
            sub.mkdir(exist_ok=True)
            shutil.copy2(present[name], sub / dest_name)
        for name, digest in outputs.items():  # re-verify the copies
            sub_name, dest_name = _film_place(name) if film else (None, _flat_name(kind, name))
            if sha256_file((staging / sub_name if film else staging) / dest_name) != digest:
                raise ImportHeld(f"copy sha256 mismatch: {name}")
        if film:  # motion gate: <key>.motion.json and a contact sheet beside each take (a clear fail blocks film)
            for clip in sorted((staging / "clips").glob("*.mp4")):
                motiongate.gate_clip(clip)
        dest.parent.mkdir(parents=True, exist_ok=True)
        staging.rename(dest)
    except BaseException:
        shutil.rmtree(staging, ignore_errors=True)
        raise
    meta = {"job_id": job_id, "job_kind": kind, "model": model, "packages": packages,
            "input_zip_sha256": zip_sha}
    def placed(name):
        if not film:
            return dest / _flat_name(kind, name)
        sub, final = _film_place(name)
        return dest / sub / final

    def meta_of(name):
        if name in canvases:   # a portrait outpaint: its canvas, letterbox trim and seam score travel with the file
            return {**meta, "canvas": canvases[name], **quality[name]}
        if sfx_info is None or name == "sfx-licences.json":
            return meta
        rec = sfx_records[name]   # the sound's own licence basis and review flag travel with the file
        return {**meta, "licence": rec.get("licence"), "licence_basis": cue.licence_ok(rec),
                "needs_review": name in sfx_info["review"]}

    sfx_records = sfx_info["records"] if sfx_info is not None else {}
    receipt_kinds = section_s["receipt_kinds"] if section_s else {}
    artifacts = [record.add_artifact(receipt_kinds.get(name, "retouch_mask" if kind == "retouch" and name.endswith("--mask.png")
                                                     else kind), placed(name), meta_of(name))
                 for name in sorted(outputs)]
    if film:   # the motion gate's verdicts are recorded (hashed), so a deleted or edited one is noticed (I12)
        for mj in sorted((dest / "clips").glob("*.motion.json")):
            record.add_artifact("motion_gate", mj, {"job_id": job_id, "job_kind": kind, "clip": mj.name[:-12] + ".mp4"})
    detail = {"model": model, "packages": packages, "input_zip_sha256": zip_sha}
    if section_s:
        detail["section_s_receipts"] = section_s["receipt_hashes"]
    if sfx_info is not None:   # sounds whose title/description miss the query are imported but flagged for the owner
        detail.update(sfx_review=sfx_info["review"], sfx_missing=sfx_info["missing"])
    if canvases:  # edit outputs made on a portrait canvas, by output file; seam-flagged ones need a full-size look
        detail["canvas"] = canvases
        detail["seam_scores"] = {n: q["seam_score"] for n, q in quality.items()}
        detail["seam_flagged"] = sorted(n for n, q in quality.items() if q["seam_flag"])
    if segments:  # multi-voice units: per-segment seconds for the truncation check (eav.qc)
        detail["segment_seconds"] = segments
    return artifacts, detail


def segment_seconds_of(units: list, manifest: dict):
    """The manifest's segment_seconds checked against the job's units: unit_key -> [seconds], one
    per segment of every multi-voice unit; None when the runner reported none (the truncation check
    then measures those units whole). Raises ValueError for a malformed or partial report."""
    given = manifest.get("segment_seconds")
    segmented = {u["unit_key"]: len(u["segments"]) for u in units if u.get("segments")}
    if given is None:
        return None
    if not isinstance(given, dict):
        raise ValueError("manifest.json segment_seconds is not an object")
    if set(given) != set(segmented):
        raise ValueError("manifest.json segment_seconds does not cover exactly the job's multi-voice "
                         f"units (missing {sorted(set(segmented) - set(given))}, extra "
                         f"{sorted(set(given) - set(segmented))})")
    for k, v in given.items():
        if not isinstance(v, list) or len(v) != segmented[k] or not all(
                isinstance(x, (int, float)) and not isinstance(x, bool) and x >= 0 for x in v):
            raise ValueError(f"manifest.json segment_seconds of {k} is not one number >= 0 per segment")
    return {k: [float(x) for x in v] for k, v in given.items()}


def _segment_seconds(inputs_zip, manifest):
    try:
        with zipfile.ZipFile(inputs_zip) as z:
            units = json.loads(z.read("job.json")).get("units") or []
        return segment_seconds_of(units, manifest)
    except ValueError as e:
        raise ImportHeld(str(e)) from None
    except (OSError, KeyError, zipfile.BadZipFile) as e:
        raise ImportHeld(f"cannot read the built job.json: {e}") from None


def _import_reel(record, job, job_id, dest: Path, archive, archive_sha256):
    if archive is None or not archive_sha256:
        raise ImportHeld("reel_clips import needs archive and archive_sha256")
    job_path = Path(job["inputs_zip"]).parent / "job.json"
    if not job_path.is_file():
        raise ImportHeld("built job.json not found next to the inputs zip")
    expected = [s["id"] for s in _read_json(job_path, "job.json").get("scenes", [])]
    batch = _load_wan_batch()
    try:  # import_export creates dest; the caller removes it on any failure
        clips = batch.import_export(Path(archive), dest, archive_sha256, job_path)
        rows = [dict(c) for c in clips]
        receipt = _read_json(dest / "import-receipt.json", "import-receipt.json")
    except (ValueError, OSError, KeyError, RuntimeError, zipfile.BadZipFile) as e:
        raise ImportHeld(f"reel export rejected: {e}") from None
    if receipt.get("rejected") != []:
        raise ImportHeld(f"export rejected clips: {receipt.get('rejected')!r}")
    if sorted(c["scene"] for c in rows) != sorted(expected) or not expected:
        raise ImportHeld("accepted clips do not cover exactly the job's scenes")
    meta_base = {"job_id": job_id, "job_kind": "reel_clips", "archive_sha256": archive_sha256}
    artifacts = [record.add_artifact("reel_clip", Path(c["file"]), {
        **meta_base, "scene": c["scene"],
        "source_image_sha256": c.get("source_image_sha256"),
        "technical_verified": bool(c.get("technical_verified")),
        "motion_accepted": False}) for c in rows]
    artifacts.append(record.add_artifact("import_receipt", dest / "import-receipt.json",
                                         meta_base))
    return artifacts, {"archive_sha256": archive_sha256}
