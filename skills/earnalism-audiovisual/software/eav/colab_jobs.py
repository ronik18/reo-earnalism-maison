"""Inert, hash-bound Colab job bundles (narration, stills, music, retouch, edit, reel clips).

Building a bundle spends nothing: it reserves the forecast on the ledger,
writes a notebook (nbformat 4, plain JSON) and an input zip, and records both.
The owner runs the notebook by hand; every notebook starts with RUN = False.
"""
import contextlib
import functools
import hashlib
import importlib.util
import io
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
import uuid
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from . import cast as cast_mod
from . import lexlint
from . import periodcheck
from . import refpolicy
from .budget import SESSION_S, BudgetExceeded, cpu_rate, forecast, forecast_seconds, gpu_seconds, run_seconds
from .voice import audition_units, unit_boundaries, validate_directions, voice_units

NARRATION_REPO = "ai4bharat/indic-parler-tts"
NARRATION_REVISION = "7b527af5ee8ed1f9a28d80b19703ed9bb8ba10ca"
STILLS_REPO = "black-forest-labs/FLUX.1-schnell"
STILLS_STEPS = 4
# Resolved to an exact commit (plus weight hashes) by the notebook at run time.
MUSIC_REPO = "ACE-Music/ACE-Step-v1-3.5B"   # the Hub moved it from the ACE-Step/ namespace (read 18 Dec 2026)
MUSIC_STEPS = 60
# Retouch (owner 2026-11-25): redraw only small masked regions of an already-chosen still with an
# open inpainting model; the masks come from text-prompted segmentation. Both exact revisions are
# resolved and recorded by the notebook at run time, as for stills. Licences as the Hub card
# metadata states them (read 2026-11-25 through the Hugging Face connector, not the licence text
# itself): SDXL inpainting 0.1 "openrail++" (CreativeML OpenRAIL++-M: commercial use allowed under
# its use restrictions), CLIPSeg rd64-refined "apache-2.0". The notebook re-reads each card's
# `license` field before any download and refuses a value outside LICENCE_ALLOWLIST.
RETOUCH_REPO = "diffusers/stable-diffusion-xl-1.0-inpainting-0.1"
MASK_REPO = "CIDAS/clipseg-rd64-refined"
MODEL_LICENCES = {RETOUCH_REPO: "openrail++", MASK_REPO: "apache-2.0"}
LICENCE_ALLOWLIST = ("apache-2.0", "mit", "openrail++")
RETOUCH_STEPS = 30
RETOUCH_GUIDANCE = 7.5
# Soft CLIPSeg mask -> threshold -> dilate a few px -> union of the regions -> feather.
RETOUCH_MASK = {"threshold": 0.4, "dilate_px": 6, "feather_px": 4}
MAX_REGIONS = 6
STRENGTH_RANGE = (0.5, 1.0)
# Edit (owner 2026-11-25, free test on Colab Pro): an instruction-following image editor repairs
# held shots the open text-to-image models drew wrong (a child widow given a bindi or looking too
# young, a beard on a character who has none, a figure at the wrong scale, snow inside rooms;
# calibration: references/calibration/provenance.json "colab_jobs.EDIT_EXAMPLES"). Qwen-Image-Edit-2511
# (Hub card `license: apache-2.0`, ~20.4B params, diffusers QwenImageEditPlusPipeline) takes the
# still to edit first, then up to two reference images, and has a real negative prompt with
# true_cfg_scale. Its revision is resolved and recorded at run time; the notebook re-reads the card
# licence before any download and refuses anything but apache-2.0.
EDIT_REPO = "Qwen/Qwen-Image-Edit-2511"
EDIT_PIPELINE = "QwenImageEditPlusPipeline"
# 0.36.0 is the first release with QwenImageEditPlusPipeline, but 2511's transformer config sets
# zero_cond_t, which QwenImageTransformer2DModel accepts only from 0.37.0 (0.36.0 would drop it
# and run the model wrongly). Checked against both wheels from PyPI on 2026-11-25.
EDIT_DIFFUSERS = "diffusers==0.37.0"
EDIT_LICENCES = {EDIT_REPO: "apache-2.0"}
EDIT_LICENCE_ALLOWLIST = ("apache-2.0",)
EDIT_RATE_STEPS = 40      # rates.json "edit" is measured at 40 steps per image
EDIT_DEFAULT_STEPS = 40
EDIT_STEPS_RANGE = (8, 50)
EDIT_CFG_RANGE = (1.0, 10.0)
EDIT_DEFAULT_CFG = 4.0
# Transformer precision by VRAM (owner 2026-11-26): the first L4 run, 4-bit NF4 everywhere,
# followed the instructions but every image came out grainy with a rough, washed texture.
# >= 70 GiB (A100 80 GB): bf16; 30-70 GiB (A100 40 GB): 8-bit LLM.int8; below (L4): NF4. Both
# quantized loads keep the sensitive modules bf16: the image/text input projections, the
# timestep/text embedding, the final norm and the output projection. Names checked against
# QwenImageTransformer2DModel in the diffusers 0.37.0 wheel (img_in, txt_in, time_text_embed,
# norm_out, proj_out); bitsandbytes skips a Linear whose own name or dotted path prefix matches.
EDIT_BF16_FROM_GIB = 70
EDIT_INT8_FROM_GIB = 30
EDIT_SKIP_MODULES = ("img_in", "txt_in", "time_text_embed", "norm_out", "proj_out")
# Optional top-level spec "placement" of an edit job: "offload" (default: model CPU offload, one large part on the GPU at
# a time) or "gpu" (the whole pipeline on the GPU). "gpu" is a BENCHMARK-FIRST trial (references/speed-cost-benchmarks.md,
# candidate 2): it needs min_vram_gib EDIT_BF16_FROM_GIB or more and is used only when the transformer loads bf16.
EDIT_PLACEMENTS = ("offload", "gpu")
# Optional top-level spec "release_check" of an edit job: {"stop_after_steps": N}. The job then stops ITSELF after N denoising
# steps of its first candidate (its own per-step hook raises a private exception that only the job catches), runs the
# GPU cell's release step, and makes every candidate in a second pass, recording the memory readings in the manifest
# (templates/edit_release_check_cell.py.txt). It replaces an outside runner that interrupted a notebook, which a RunPod
# pod cannot be given. Default: 10 of the usual 40 steps.
EDIT_RELEASE_CHECK_STOP_STEPS = 10
# Sheets (reference-v1, spec 2026-12-14 3.2): character anchor sheets and empty location plates from Qwen-Image, the
# text-to-image sibling of the edit model (Apache-2.0), bf16 on an 80 GB GPU, 3 candidates each (<key>--c<N>.png).
# The owner picks once and the picks are frozen by sha256 (refsheets.freeze); an edit then reads them as its plate
# source and anchor refs. A plate's prompt always ends with SHEETS_PLATE_CLAUSE, added here, never by the template.
SHEETS_REPO = "Qwen/Qwen-Image"
SHEETS_PIPELINE = "QwenImagePipeline"
SHEETS_DIFFUSERS = EDIT_DIFFUSERS
SHEETS_LICENCES = {SHEETS_REPO: "apache-2.0"}
SHEETS_LICENCE_ALLOWLIST = ("apache-2.0",)
SHEETS_STEPS = 50
SHEETS_CFG = 4.0
SHEETS_CANDIDATES = 3
SHEETS_MIN_VRAM_GIB = 70          # bf16 only (no quantized path): an A100 80 GB or larger
SHEETS_TARGET = "refs"
SHEETS_SIZES = ((1328, 1328), (1664, 928), (928, 1664), (1472, 1136), (1136, 1472), (1584, 1056), (1056, 1584))
SHEETS_KEY = re.compile(r"(anchor|plate)-[a-z0-9]+(?:-[a-z0-9]+)+")   # anchor-<name>-<state>, plate-<location>-<tod>
SHEETS_PLATE_CLAUSE = "No people, no animals, no lettering."
# Optional top-level spec "min_vram_gib": the GPU cell stops before any download on a smaller GPU.
MIN_VRAM_RANGE = (0, 80)
MAX_EDIT_REFS = 2
MAX_INSTRUCTION = 900
# Appended to every edit instruction: the edit changes only what it names.
EDIT_KEEP = ("Keep everything else unchanged: the same 2D animated feature-film illustration style, "
             "line art, cel shading, colours, faces, composition and framing.")
# Appended instead of EDIT_KEEP to a reference-v1 composition (source: a frozen location plate): the shot reframes the
# plate and places the anchors, so composition and framing change by design; the look and the references must not.
EDIT_COMPOSE_KEEP = ("Keep the same 2D animated feature-film illustration style, line art, cel shading and colours as "
                     "the plate, and every character exactly as on their reference sheet.")
# Portrait outpaint (owner 2026-12-12, "Make the Shorts your way, with the portrait pictures."): an item with
# "canvas": {"width", "height", "mode": "outpaint"} turns a landscape picked still into a 9:16 picture. The cell
# trims baked letterbox rows/columns off the source, scales it to the canvas width and centres it, then runs a
# true masked outpaint (QwenImageEditInpaintPipeline built from the loaded 2511 components, strength 1.0): the
# repaint mask is the bands above and below plus EDIT_CANVAS_OVERLAP_PX into the band; the start picture's bands
# are a blurred edge-continuation of the band (no darkened edge the model could copy as a line). The source
# pixels are pasted back over the band with a feathered edge, so the middle stays exactly the picked still.
# Appended instead of EDIT_KEEP. The first run (22 outputs, 2026-12-12: an edit-model pass over a darkened pad,
# 24 px feather, no trim) gave black letterbox lines, soft dark strips and re-framed, duplicated objects.
EDIT_CANVAS_MODES = ("outpaint",)
EDIT_CANVAS_ASPECT = 9 / 16           # width / height
EDIT_CANVAS_ASPECT_TOL = 0.01         # within 1% of 9:16
EDIT_CANVAS_MULTIPLE = 16             # the pipeline works in multiples of 16 (VAE x2 packing)
EDIT_CANVAS_PIXELS = (512 * 896, 1024 * 1024)   # area range: the edit rate is measured near one megapixel
EDIT_CANVAS_FEATHER_PX = 64           # paste-back ramp inside the band at its top and bottom edges
EDIT_CANVAS_OVERLAP_PX = 48           # the repaint mask reaches this far into the band
EDIT_CANVAS_BLUR_PX = 48              # blur of the start picture's bands (the masked region; strength 1.0)
EDIT_CANVAS_STRENGTH = 1.0
# Letterbox trim: near-black, near-uniform rows/columns counted from each edge (mean luminance below 10 and
# standard deviation below 6), at most 15% of the side per edge. A baked near-white frame (mean above 245, the same
# std limit; a Bengali pilot's f01s023-10 and -14, 11-32 px with rounded corners and a dark rim) is trimmed too, plus 16 px
# past it so the corners and rim are not pasted back as a seam (measured on both stills, 12 Dec 2026).
EDIT_CANVAS_TRIM = {"mean_below": 10, "std_below": 6, "max_share": 0.15, "light_above": 245, "light_margin": 16}
EDIT_INPAINT_PIPELINE = "QwenImageEditInpaintPipeline"
# Masked edit (owner 15 Dec 2026, reference fixes; design note 2026-12-15): an item with "mask": {"boxes": [[x0, y0,
# x1, y1], ...], "grow": 16, "feather": 12} (source pixels, x1/y1 exclusive) repaints only those boxes, grown by
# `grow` px: the cell runs the same inpaint pipeline (strength 1.0, 2511 Edit Plus prompt embeds of the source and the
# refs) and composites the model inside the grown boxes over the source, with a linear ramp of `feather` px outside
# them (masked_paste); every pixel farther out is the source's own. Not with "canvas". The repaint (the grown boxes,
# clipped to the image) may cover at most EDIT_MASK_MAX_SHARE of the picture: past that it is a whole-image edit.
EDIT_MASK_MAX_BOXES = 12
EDIT_MASK_MAX_SHARE = 0.25
EDIT_MASK_GROW = (0, 64, 16)        # (lowest, highest, default) px
EDIT_MASK_FEATHER = (0, 48, 12)     # (lowest, highest, default) px
EDIT_MASK_STRENGTH = 1.0
# seam_score above this flags a canvas output for review (calibrated on the first run's 22 outputs at their 24 px
# feather: the clean f01s012-3 and -7 takes 5.7-7.2, letterbox lines and dark strips 8.8-289; 16 of 22 flag;
# references/visual-style.md, Edit).
EDIT_SEAM_FLAG = 8.0
EDIT_OUTPAINT_KEEP = ("The sharp picture in the middle band is the finished scene; the soft, blurred bands "
                      "above and below it are only placeholders: paint them as a natural continuation of that "
                      "scene. Keep the middle band unchanged: the same 2D animated feature-film illustration "
                      "style, line art, cel shading, colours, light and faces.")
REEL_PROFILE = "l4-balanced-v2"
# One reel_clips batch must fit one Wan job (batch.MAX_WALL_SECONDS = 2700 s) at the measured
# ~500 s per finished clip, and the owner's metered Wan authority approves at most 5 CU.
MAX_CLIPS_PER_BATCH = 5
MAX_APPROVED_UNITS = 5.0
DRIVE_ROOT = "/content/drive/MyDrive/earnalism-audiovisual"

# film_clips (cinematic film, Task 6): the shot plan's Wan beats (Wan 2.2 TI2V-5B, Apache-2.0) and the
# depth maps the camera glide needs (Depth Anything V2 Small, Apache-2.0; Base and Large are
# non-commercial and refused). The notebook re-reads both cards' `license` before any download.
FILM_REPO = "Wan-AI/Wan2.2-TI2V-5B-Diffusers"
FILM_DEPTH_REPO = "depth-anything/Depth-Anything-V2-Small-hf"
FILM_LICENCES = {FILM_REPO: "apache-2.0", FILM_DEPTH_REPO: "apache-2.0"}
FILM_LICENCE_ALLOWLIST = ("apache-2.0",)
FILM_STEPS = 24
FILM_GUIDANCE = 5.0
FILM_FRAMES = 121     # 121 frames at 24 fps = 5.041667 s per clip
FILM_FPS = 24
FILM_DIFFUSERS = "diffusers==0.37.0"
FILM_A100_FROM_GIB = 24  # a job needing more than this runs on an A100 (rates units_per_hour_a100)
# Every GPU job that prefers an A100 carries an L4 fallback (spec "gpu_fallback": "l4" | "none"). An L4 reports
# 22.5 GiB, so the fallback floor is 22 GiB: the same floor as the door-r3 / fix-r1/r2 jobs that ran on an L4
# (Wan2.2-TI2V-5B, 1280x704, 121 frames). A T4 (15 GiB) is below it and is always refused.
L4_MIN_VRAM_GIB = 22
FILM_MIN_VRAM_GIB = L4_MIN_VRAM_GIB  # one L4 floor: an L4 or larger; the GPU cell stops before any download on less
A100_CLASS_GIB = 30   # an A100 40 GB reports about 40 GiB; below this a GPU is an L4 class and takes the L4 stop
GPU_FALLBACKS = ("l4", "none")
GPU_FALLBACK_DEFAULT = {"film_clips": "l4", "stills": "l4", "retouch": "l4", "music": "l4",
                        "narration": "l4"}   # edit (NF4 came out grainy) and any other kind: "none" unless the spec says "l4"
FILM_RES = {(1280, 704): "hd", (896, 512): "sd"}  # the shot plan's wan_res values
# One film_clips job fits one Colab session: the notebook's own hard stop is its forecast, at most 70 minutes
# (spec builder-check "Film animation jobs"). A longer request is split into several jobs (split_film_spec).
FILM_SESSION_S = SESSION_S
# Depth Anything V2 Small in the same run (ESTIMATE until measured; rates.json film_clips may restate them as
# depth_setup_s and depth_s_per_image): model load once, then per image (every item image, every clip's last
# frame and every depth-only still).
DEPTH_SETUP_S = 90
DEPTH_S_PER_IMAGE = 4
_DEPTH_STILL = re.compile(r"[a-z0-9][a-z0-9-]*-[1-9][0-9]*\.png")
FILM_NEGATIVE = ("photorealistic, 3D render, CGI, text, logo, watermark, extra fingers, fused hands, "
                 "duplicate people, face morphing, detached hand, disembodied hand, floating hand, extra "
                 "hand, extra arm, missing arm, floating object, objects flying, blink, closed eyes, "
                 "morphing eyelids, transparent cloth, abrupt cuts, camera shake, camera movement, zoom, "
                 "pan, flicker")

# Owner 2026-11-24: one look for every book's stills, the 2D animated feature-film illustration
# the owner chose. Appended to every stills prompt by the job builder (prompts carry content, period,
# palette and light only); a prompt asking for another look is refused.
# calibration: references/calibration/provenance.json "colab_jobs.HOUSE_STYLE"
HOUSE_STYLE = ("Earnalism house style: 2D animated feature-film illustration, clean confident line art, "
               "soft cel shading with gentle painterly gradients, expressive faces with eyes proportioned "
               "to age, consistent character designs, cinematic composition, clean image edges and plain "
               "uncluttered corners, hand-drawn cel animation look.")
# FLUX.1-schnell runs at guidance 0 with no negative prompt: "no bindi" paints a bindi. A stills
# prompt (house style included) says only what is in the picture.
NEGATIVE_WORDS = re.compile(r"\b(no|not|without|never|none|nor)\b|n't", re.IGNORECASE)
MAX_CANDIDATES = 4
CANDIDATE_SUFFIX = re.compile(r"--c\d+$")
STYLE_CONFLICTS = ("photoreal", "photograph", "oil-on-canvas", "realism", "watercolour", "watercolor",
                   "gouache", "3d render", "not a cartoon", "not anime", "not a flat illustration")
# Stills gate (Task 11): every model's licence must be on this list at run time, read from its Hub card
# (a card that cannot be read, or a licence off the list, means the model is not loaded and its checks
# are needs_review). MediaPipe Face/Hand Landmarker are not on the Hub: Apache-2.0 as their model cards
# declare. OWLv2 google/owlv2-base-patch16-ensemble and DINOv2-small facebook/dinov2-small carry
# `license: apache-2.0` on the Hub (read 2026-11-27 through the Hub connector). CLIP was dropped: its card
# has no licence and puts any deployed use out of scope.
GATE_LICENCE_ALLOWLIST = ("apache-2.0", "mit")
# DINOv2-small cosine of a still's person-box crop against the character's anchor still. UNCALIBRATED
# (no measurement on these stills; DINOv2 cosines for the same character in a new pose are usually lower
# than CLIP's): a figure below it sets needs_review only, and needs_review is advisory at pick until the
# title has a gate-calibration.json. Re-tune it from approved stills.
GATE_ANCHOR_PASS = 0.55
# The gate's seconds are part of the stills forecast (gate_s): ESTIMATE, not measured. Set-up covers the
# pip install, the two MediaPipe files and the OWLv2 + DINOv2 downloads; the rest is per still.
GATE_SETUP_S = 300
GATE_PER_STILL_S = 6
GATE_MARKER = "# === gate cell ===\n"
# film_clips sound fetch (optional spec "sfx"): its own wall-clock budget, reserved inside the job forecast.
SFX_BUDGET_S = 480
SFX_EXTENSIONS = ("ogg", "oga", "opus", "wav", "flac", "mp3")
_SFX_NAME = re.compile(r"[a-z0-9][a-z0-9-]*")
# sfx job (CPU-only Colab runtime, no model): the same Commons fetch as film_clips' sound stage, run alone, then each kept
# sound converted to WAV. Seconds ESTIMATED, not measured: Drive mount and input check, then ffmpeg on <= 120 s a sound.
# The CU rate is the top-level units_per_hour_cpu of rates.json; a job is never forecast without it.
SFX_SOURCE = "commons.wikimedia.org (no model)"
SFX_SETUP_S = 120
SFX_WAV_S = 120
SFX_WAV_MAX_S = 120
KINDS = ("narration", "stills", "music", "retouch", "edit", "reel_clips", "film_clips", "sfx", "sheets")
# Long narration/stills jobs are cut into consecutive chunks of at most this many forecast seconds
# (margin included), so each chunk fits one GPU session and resumes cleanly. This is for session
# length only: the caps are checked once against the sum of every chunk (chunk_forecasts).
MAX_CHUNK_SECONDS = 3600
CHUNKED_KINDS = ("narration", "stills")
JOB_SCHEMA = "earnalism.audiovisual-job.v1"
EXCHANGE_SCHEMA = "earnalism.colab-exchange.v1"
_TEMPLATES = Path(__file__).with_name("templates")
# The segment join the narration cell runs (multi-voice units), embedded verbatim at build time.
_JOIN_SOURCE = Path(__file__).with_name("narration_join.py")
_JOIN_MARK = "# @@eav.narration_join@@\n"
_WAN_DIR = Path(__file__).resolve().parents[3] / "earnalism-video" / "software" / "wan22"
_SAFE = re.compile(r"[a-z0-9][a-z0-9-]*")
_FORBIDDEN = ("musicgen", "flux.1-dev")


def _load_file(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _load_wan_batch():
    return _load_file("earnalism_wan22_batch_for_eav", _WAN_DIR / "batch.py")


def _load_wan_builder():
    return _load_file("earnalism_wan22_build_batch_colab_for_eav", _WAN_DIR / "build_batch_colab.py")


def _check_model(kind: str, spec: dict, expected: str) -> None:
    for key in ("model", "repo", "model_repo"):
        value = spec.get(key)
        if value is None:
            continue
        low = str(value).lower()
        if any(bad in low for bad in _FORBIDDEN):
            raise ValueError(f"forbidden model: {value!r}")
        if value != expected:
            raise ValueError(f"{kind} job must use {expected!r}, not {value!r}")


def _check_mask_model(spec: dict) -> None:
    for key in ("mask_model", "mask_repo"):
        value = spec.get(key)
        if value is not None and value != MASK_REPO:
            raise ValueError(f"retouch masks must use {MASK_REPO!r}, not {value!r}")


def _zip_bytes(files: dict) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_STORED) as z:
        for name in sorted(files):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            z.writestr(info, files[name])
    return buf.getvalue()


def _cell(kind: str, text: str, index: int) -> dict:
    cell = {"id": f"eav-{index:02}", "cell_type": kind, "metadata": {},
            "source": text.splitlines(keepends=True)}
    if kind == "code":
        cell.update(execution_count=None, outputs=[])
    return cell


_GUARD = ('if RUN is not True:\n'
          '    raise RuntimeError("RUN is False; set RUN = True in the first cell to run this job")\n')

_VERIFY = _GUARD + '''import hashlib, json, pathlib, zipfile
from google.colab import drive
drive.mount("/content/drive")
OUT_DIR = pathlib.Path(DRIVE_JOB_DIR)
INPUT_ZIP = OUT_DIR / "inputs.zip"
# R2 exchange (references/colab-exchange.md): exchange.json in this Drive folder carries two
# short-lived single-object URLs (GET inputs.zip, PUT outputs.tar). They are capabilities: never
# print them, never copy them elsewhere.
EXCHANGE = None
if (OUT_DIR / "exchange.json").is_file():
    import time, urllib.request
    from datetime import datetime
    EXCHANGE = json.loads((OUT_DIR / "exchange.json").read_text())
    if EXCHANGE.get("schema") != EXCHANGE_SCHEMA or EXCHANGE.get("job_id") != JOB_ID:
        raise RuntimeError("exchange.json belongs to a different job; ask Claude for this job's exchange.json")
    _left = datetime.fromisoformat(EXCHANGE["expires_at"].replace("Z", "+00:00")).timestamp() - time.time()
    if _left < DEADLINE_SECONDS + MANIFEST_RESERVE_S + 300:
        raise RuntimeError("the exchange URLs expire before this job's hard stop (%.0f s left); "
                           "ask Claude to re-sign them before running" % _left)
    if not INPUT_ZIP.is_file():
        with urllib.request.urlopen(EXCHANGE["inputs"]["url"], timeout=600) as _r:
            if not 200 <= _r.status < 300:
                raise RuntimeError("inputs.zip download failed: HTTP %d" % _r.status)
            _data = _r.read()
        _sha = hashlib.sha256(_data).hexdigest()
        if _sha != INPUT_ZIP_SHA256 or _sha != EXCHANGE["inputs"]["sha256"]:
            raise RuntimeError("downloaded inputs.zip sha256 mismatch: " + _sha + " (not kept)")
        INPUT_ZIP.write_bytes(_data)
        print("inputs.zip downloaded from the exchange:", len(_data), "bytes")
if not INPUT_ZIP.is_file():
    raise RuntimeError("Copy inputs.zip into " + str(OUT_DIR) + " first")
actual = hashlib.sha256(INPUT_ZIP.read_bytes()).hexdigest()
if actual != INPUT_ZIP_SHA256:
    raise RuntimeError("inputs.zip sha256 mismatch: " + actual)
with zipfile.ZipFile(INPUT_ZIP) as z:
    JOB = json.loads(z.read("job.json"))
if JOB["job_id"] != JOB_ID:
    raise RuntimeError("job.json belongs to a different job")
print("inputs verified for", JOB_ID)
attach_session()
'''

# R25: the hard stop counts from this cell (run right after the config) and equals the forecast
# seconds the ledger reserved, minus what earlier sessions of the same job already used. Items start only while they can still finish before it; a Timer
# unassigns the runtime at the stop itself, as the Wan notebook does.
# Model access, checked before the clock starts and before any install (Colab 2026-11-23: a gated
# model failed only after the install). Gated repos need their terms accepted on Hugging Face and a
# token in the Colab secret HF_TOKEN; the token is exported so every later download uses it.
# Re-run guard (fix-r2 settled 3.43 CU against 2.13 after the notebook ran twice): before any GPU work, install or
# download, a Drive job folder that already holds a COMPLETE manifest of this job id stops the run. (The R2
# exchange offers only a PUT for the outputs, so the Drive folder is the record this notebook can read. Our own
# records, the ledger and record.json, are checked by `job <kind>` and `exchange-stage` before a job is built or
# staged: cli._refuse_done.)
_RERUN = _GUARD + '''import json, pathlib
from google.colab import drive
drive.mount("/content/drive")
_done = pathlib.Path(DRIVE_JOB_DIR) / "manifest.json"
try:
    _prev = json.loads(_done.read_text()) if _done.is_file() else {}
except (OSError, ValueError):
    _prev = {}
if _prev.get("job_id") == JOB_ID and _prev.get("status") == "COMPLETE":
    raise RuntimeError("this job already finished: its Drive folder holds a COMPLETE manifest; collect it "
                       "(exchange-collect, or import from the Drive folder), or build a new job to re-run (a second "
                       "run is billed again; nothing was started)")
'''

# A run that was stopped (the Stop button, a dropped cell, an error) leaves its model on the card. A second Run all in
# the same session then loads a second copy beside it (measured on Colab, 16 Dec 2026: 77.67 GiB at the peak where an
# uninterrupted run takes 39.16, and a whole-pipeline job after it ran out of memory on a 95 GiB card). _RELEASE runs
# in the GPU cell, before anything loads, in two steps.
# 1. It empties the frames of every saved traceback and collects. That frees a model only frames' locals hold.
# 2. If the card still holds 1 GiB or more, it empties every tensor that is on the card. The second GPU check of
#    16 Dec showed step 1 is not enough on a real session (38.33 GiB still held, second pass at 77.46 GiB): a cell's
#    frame keeps its globals, where the pipeline is a plain name, and the kernel keeps the traceback in places that are
#    not ours to clear. Step 2 does not need to know the holder: nothing of THIS run is loaded yet, so a tensor on the
#    card belongs to a run that was stopped. The emptied objects stay with whoever holds them; using one afterwards
#    fails loudly (wrong shape), it cannot give a wrong picture.
_RELEASE = '''import gc as _gc, sys as _sys, traceback as _traceback, types as _types
for _saved in [_o for _o in _gc.get_objects() if type(_o) is _types.TracebackType]:   # type(), not isinstance: isinstance wakes lazy objects
    _traceback.clear_frames(_saved)   # frames still running are left alone
for _saved in ("last_traceback", "last_value", "last_type", "last_exc"):
    if getattr(_sys, _saved, None) is not None:
        setattr(_sys, _saved, None)
_saved = None
_gc.collect()
_torch = _sys.modules.get("torch")   # loaded only if something ran in this session before
try:   # letting go is a courtesy to the job that follows: it must never stop that job
    if _torch is not None and _torch.cuda.is_available():
        _torch.cuda.empty_cache()
        _held = _torch.cuda.memory_allocated() / 2 ** 30
        if _held >= 1:
            _emptied = 0
            for _o in _gc.get_objects():
                if issubclass(type(_o), _torch.Tensor):   # type(), as above
                    try:
                        if _o.is_cuda:
                            _o.data = _torch.empty(0, dtype=_o.dtype)
                            _emptied += 1
                    except Exception:   # a tensor that cannot be emptied keeps its memory; the line below says so
                        pass
            _o = None
            _gc.collect()
            _torch.cuda.empty_cache()
            print("An earlier run in this session was stopped with %.2f GiB on the card; emptied %d of its tensors"
                  % (_held, _emptied))
            _held = _torch.cuda.memory_allocated() / 2 ** 30
        print("GPU memory this session still holds from an earlier run: %.2f GiB" % _held)
        if _held >= 1:
            print("An earlier run in this session did not let go of its model. If this job runs out of memory: "
                  "Runtime -> Restart session, then Run all (the finished pictures are kept)")
except Exception as _e:
    print("GPU memory held from an earlier run could not be read (%s); the job goes on" % type(_e).__name__)
'''

_GPU = _GUARD + '''import shutil, subprocess
# A GPU first: a CPU-only runtime would install, download and then fail with a confusing CUDA error.
_smi = shutil.which("nvidia-smi")
if not _smi or subprocess.run([_smi, "-L"], capture_output=True).returncode != 0:
    raise RuntimeError("No GPU attached: Runtime -> Disconnect and delete runtime, then Runtime -> "
                       "Change runtime type -> A100 GPU (or L4), Save, Connect, and Run all again")
print(subprocess.run([_smi, "-L"], capture_output=True, text=True).stdout.strip())
''' + _RELEASE + '''_min_gib = globals().get("MIN_VRAM_GIB", 0)
_fb_gib = globals().get("FALLBACK_MIN_VRAM_GIB", 0)   # the L4 fallback's floor (0: the job has no fallback)
GPU_SETTINGS = "preferred"
if _min_gib:  # the job's spec min_vram_gib: refuse a smaller GPU before any install or download
    _q = subprocess.run([_smi, "--query-gpu=memory.total", "--format=csv,noheader,nounits"],
                        capture_output=True, text=True)
    try:
        _gib = int(_q.stdout.split()[0]) / 1024  # MiB of the first GPU
    except (IndexError, ValueError):
        raise RuntimeError("could not read the GPU memory from nvidia-smi (" + repr(_q.stdout)
                           + "); this job needs at least %d GiB" % _min_gib) from None
    print("GPU memory %.1f GiB (this job needs at least %d GiB)" % (_gib, _min_gib))
    if _gib < _min_gib and _fb_gib and _gib >= _fb_gib:
        # the L4 fallback: the same model and settings at the L4's own measured pace, and its own hard stop
        GPU_SETTINGS = "fallback"
        if _gib < globals().get("A100_CLASS_GIB", 30):   # an A100 40 GB keeps its own (A100) pace and stop
            DEADLINE_SECONDS = globals().get("FALLBACK_DEADLINE_SECONDS") or DEADLINE_SECONDS
            if globals().get("FALLBACK_CLIP_S"):
                CLIP_S = FALLBACK_CLIP_S
    elif _gib < _min_gib:
        _need = ("at least %d GiB of GPU memory (an L4 fallback needs %d GiB)" % (_min_gib, _fb_gib)
                 if _fb_gib else "at least %d GiB of GPU memory" % _min_gib)
        raise RuntimeError("This job needs " + _need + " and this GPU has %.1f GiB: it "
                           "needs an A100 or larger: Runtime -> Change runtime type -> A100, Save, "
                           "Connect, and Run all again (nothing was downloaded)" % _gib)
import re as _re
_m = _re.search(r"GPU \\d+: ([^(\\n]+)", subprocess.run([_smi, "-L"], capture_output=True, text=True).stdout)
GPU_NAME = _m.group(1).strip() if _m else "unknown"
GPU_GIB = round(_gib, 1) if _min_gib else None   # memory is read only when the job sets a minimum
print("gpu chosen: %s (%s) settings: %s" % (GPU_NAME, "%.1f GiB" % _gib if _min_gib else "memory not read",
                                           GPU_SETTINGS))
'''


_ACCESS = _GUARD + '''import os
_token, _secret_problem = None, None
try:
    from google.colab import userdata
    _token = userdata.get("HF_TOKEN") or None
except Exception as _e:  # no secret, notebook access not granted, or the prompt timed out
    _secret_problem = type(_e).__name__
    _token = os.environ.get("HF_TOKEN") or None
if _token:
    os.environ["HF_TOKEN"] = _token
from huggingface_hub import HfApi
try:
    HfApi().auth_check(MODEL_REPO, token=_token)
except Exception as _e:
    _fix = ("accept the model's terms at https://huggingface.co/" + MODEL_REPO + " with your Hugging "
            "Face account, put a Read token from https://huggingface.co/settings/tokens in the Colab "
            "secret HF_TOKEN (key icon in the left sidebar, Notebook access on), then Runtime > "
            "Restart session and Run all")
    if _secret_problem:
        _fix += " (the HF_TOKEN secret could not be read: %s; grant access if Colab asks)" % _secret_problem
    raise RuntimeError("No access to " + MODEL_REPO + " (" + type(_e).__name__ + "): " + _fix) from None
print("model access OK:", MODEL_REPO, "(token from HF_TOKEN)" if _token else "(public)")
'''

# Retouch and edit: every repo of the job reachable and each model card's licence on the
# allowlist, printed, before the clock starts and before any install or download.
_LICENCE = _GUARD + '''import os
from huggingface_hub import HfApi
LICENCES = {}
for _repo in LICENCE_REPOS:
    try:
        HfApi().auth_check(_repo, token=os.environ.get("HF_TOKEN"))
        _info = HfApi().model_info(_repo, token=os.environ.get("HF_TOKEN"))
    except Exception as _e:
        raise RuntimeError("No access to " + _repo + " (" + type(_e).__name__ + "); nothing ran") from None
    _card = getattr(_info, "card_data", None) or getattr(_info, "cardData", None) or {}
    _lic = _card.get("license") if hasattr(_card, "get") else getattr(_card, "license", None)
    if not _lic:
        _lic = next((t.split(":", 1)[1] for t in (getattr(_info, "tags", None) or [])
                     if t.startswith("license:")), None)
    _lic = str(_lic).strip().lower() if _lic else None
    print("model card licence:", _repo, "->", _lic, "(allowlist: %s)" % ", ".join(LICENCE_ALLOWLIST))
    if _lic not in LICENCE_ALLOWLIST:
        raise RuntimeError("model card licence of " + _repo + " is " + repr(_lic) + ", not one of "
                           + ", ".join(LICENCE_ALLOWLIST) + ": this job never runs it; tell Claude")
    LICENCES[_repo] = _lic
'''

# Edit only: install the pinned diffusers before the clock and refuse a build without the pipeline
# class (or without the zero_cond_t transformer option 2511 needs) before any weights download.
_EDIT_PREFLIGHT = _GUARD + '''import importlib, inspect, subprocess, sys
subprocess.run([sys.executable, "-m", "pip", "install", "-q", DIFFUSERS_PIN, "transformers",
                "accelerate", "safetensors", "bitsandbytes"], check=True)
importlib.invalidate_caches()
import diffusers
print("diffusers", diffusers.__version__, "(pin: " + DIFFUSERS_PIN + ")")
if not hasattr(diffusers, EDIT_PIPELINE):
    raise RuntimeError("diffusers " + diffusers.__version__ + " has no " + EDIT_PIPELINE + "; install "
                       + DIFFUSERS_PIN + " (Runtime > Restart session, Run all); nothing downloaded")
if "zero_cond_t" not in inspect.signature(diffusers.QwenImageTransformer2DModel.__init__).parameters:
    raise RuntimeError("diffusers " + diffusers.__version__ + " QwenImageTransformer2DModel lacks "
                       "zero_cond_t (needed by " + MODEL_REPO + "); install " + DIFFUSERS_PIN)
if not hasattr(diffusers, INPAINT_PIPELINE):   # canvas items (portrait outpaint) run the masked inpaint pipeline
    raise RuntimeError("diffusers " + diffusers.__version__ + " has no " + INPAINT_PIPELINE + "; install "
                       + DIFFUSERS_PIN + " (Runtime > Restart session, Run all); nothing downloaded")
print("pipeline OK:", EDIT_PIPELINE, "and", INPAINT_PIPELINE)
'''

# Sheets only: install the pinned diffusers before the clock and refuse a build without QwenImagePipeline before any
# weights download.
_SHEETS_PREFLIGHT = _GUARD + '''import importlib, subprocess, sys
subprocess.run([sys.executable, "-m", "pip", "install", "-q", DIFFUSERS_PIN, "transformers", "accelerate",
                "safetensors"], check=True)
importlib.invalidate_caches()
import diffusers
print("diffusers", diffusers.__version__, "(pin: " + DIFFUSERS_PIN + ")")
if not hasattr(diffusers, SHEETS_PIPELINE):
    raise RuntimeError("diffusers " + diffusers.__version__ + " has no " + SHEETS_PIPELINE + "; install "
                       + DIFFUSERS_PIN + " (Runtime > Restart session, Run all); nothing downloaded")
print("pipeline OK:", SHEETS_PIPELINE)
'''

# film_clips only: install the pinned diffusers before the clock and refuse a build without the Wan
# image-to-video pipeline before any weights download.
_FILM_PREFLIGHT = _GUARD + '''import importlib, subprocess, sys
subprocess.run([sys.executable, "-m", "pip", "install", "-q", DIFFUSERS_PIN, "transformers", "accelerate",
                "safetensors", "ftfy", "sentencepiece", "imageio", "imageio-ffmpeg"], check=True)
importlib.invalidate_caches()
import diffusers
print("diffusers", diffusers.__version__, "(pin: " + DIFFUSERS_PIN + ")")
if not hasattr(diffusers, "WanImageToVideoPipeline"):
    raise RuntimeError("diffusers " + diffusers.__version__ + " has no WanImageToVideoPipeline; "
                       "Runtime > Restart session, Run all")
'''

_CLOCK = _GUARD + '''import hashlib, json, os, threading, time
BOOKKEEPING = ("progress.jsonl", "sessions.jsonl")  # resume records: never outputs


def _rows(name):
    rows = []
    path = OUT_DIR / name
    if path.is_file():
        for line in path.read_text().splitlines():
            try:
                row = json.loads(line)
            except ValueError:
                continue  # a line torn by a disconnect
            if isinstance(row, dict):
                rows.append(row)
    return rows


_APPEND_LOCK = globals().get("_APPEND_LOCK") or threading.Lock()


def _append(name, row):
    # the heartbeat thread and the main thread both append: one writer at a time
    with _APPEND_LOCK:
        path = OUT_DIR / name
        torn = path.is_file() and path.stat().st_size > 0 and path.read_bytes()[-1:] != b"\\n"
        with open(path, "a") as f:
            f.write(("\\n" if torn else "") + json.dumps(row, sort_keys=True) + "\\n")
            f.flush()
            os.fsync(f.fileno())


def session_seconds():
    # started -> seconds, the latest line per session (this one once it has started)
    latest = {}
    for row in _rows("sessions.jsonl"):
        if "started" in row and isinstance(row.get("seconds"), (int, float)):
            latest[row["started"]] = row["seconds"]
    return latest


def note_session():
    _append("sessions.jsonl", {"started": JOB_STARTED, "seconds": round(time.time() - JOB_STARTED, 1)})


def resume_done(names):
    # Finished = present AND matching its progress.jsonl line written for THIS inputs.zip (a line
    # of other inputs proves nothing); a file without one is deleted (redone).
    logged = {}
    for row in _rows("progress.jsonl"):
        if isinstance(row.get("file"), str) and isinstance(row.get("sha256"), str) \\
                and row.get("zip") == INPUT_ZIP_SHA256:
            logged[row["file"]] = row["sha256"]
    done = set()
    for name in names:
        path = OUT_DIR / name
        if not path.is_file():
            continue
        if logged.get(name) == hashlib.sha256(path.read_bytes()).hexdigest():
            done.add(name)
        else:
            path.unlink()
            print("redo", name, "(no matching progress line)")
    return done


def record_item(key, name, item_s=None, segments_s=None, facts=None):
    # item_s: the seconds this item (or its batch) took; a resumed session starts from it.
    # segments_s: a joined multi-voice unit's seconds per segment (the manifest reports them)
    # facts: what the manifest says of this item (how it was made, its measurements); a resumed session reads
    # them back with journal_facts, in the same line as the file's sha256
    digest = hashlib.sha256((OUT_DIR / name).read_bytes()).hexdigest()
    row = {"key": key, "file": name, "sha256": digest, "zip": INPUT_ZIP_SHA256}
    if isinstance(item_s, (int, float)) and not isinstance(item_s, bool) and item_s >= 0:
        row["item_s"] = round(item_s, 1)
    if segments_s is not None:
        row["segments_s"] = [round(float(x), 3) for x in segments_s]
    if isinstance(facts, dict) and facts:
        row["facts"] = facts
    _append("progress.jsonl", row)
    note_session()


def journal_facts(names):
    # file -> the facts of its latest progress line written for THIS inputs.zip ({} for a line without any)
    found = {}
    for row in _rows("progress.jsonl"):
        if row.get("zip") == INPUT_ZIP_SHA256 and row.get("file") in names:
            found[row["file"]] = row["facts"] if isinstance(row.get("facts"), dict) else {}
    return found


def last_item_seconds():
    # The latest recorded item (or batch) time, so a resumed session's first item starts only if
    # it can finish before the stop; 0.0 before any item of this job finished.
    times = [r["item_s"] for r in _rows("progress.jsonl") if r.get("zip") == INPUT_ZIP_SHA256
             and isinstance(r.get("item_s"), (int, float))]
    return float(times[-1]) if times else 0.0


def _hard_stop():
    try:
        note_session()
    except Exception as e:  # Drive may have dropped; the runtime must still be released
        print("could not record the session seconds:", e)
    finally:
        runtime.unassign()


def _heartbeat():
    while not HEARTBEAT_STOP.wait(HEARTBEAT_S):
        try:
            note_session()  # a session killed mid-batch (OOM, disconnect) is still charged
        except Exception:
            pass


def attach_session():
    # Run once OUT_DIR is known (after the Drive mount): shorten the stop by what earlier sessions
    # used, charge this session from JOB_STARTED, and start the heartbeat.
    global PRIOR_SECONDS, EFFECTIVE_DEADLINE, STOP_GUARD, SESSION_ATTACHED
    if SESSION_ATTACHED:
        return
    PRIOR_SECONDS = sum(v for k, v in session_seconds().items() if k != JOB_STARTED)
    EFFECTIVE_DEADLINE = DEADLINE_SECONDS - PRIOR_SECONDS
    remaining = EFFECTIVE_DEADLINE - (time.time() - JOB_STARTED)
    if remaining <= 0:
        note_session()
        raise RuntimeError("reserved time used up: close the job with the CU Colab shows")
    STOP_GUARD.cancel()
    STOP_GUARD = threading.Timer(remaining, _hard_stop)
    STOP_GUARD.daemon = True
    STOP_GUARD.start()
    note_session()
    SESSION_ATTACHED = True
    threading.Thread(target=_heartbeat, daemon=True).start()
    print("reserved %d s, %d s used by earlier sessions" % (DEADLINE_SECONDS, PRIOR_SECONDS))


# R25: the hard stop is armed here, right after the config, for the full reserved seconds; the
# verify cell then calls attach_session() to take off what earlier sessions used.
HEARTBEAT_S = globals().get("HEARTBEAT_S", 20)
HEARTBEAT_STOP = globals().get("HEARTBEAT_STOP") or threading.Event()
if "JOB_STARTED" not in globals():
    JOB_STARTED = time.time()
    PRIOR_SECONDS = 0
    EFFECTIVE_DEADLINE = DEADLINE_SECONDS
    SESSION_ATTACHED = False
    from google.colab import runtime
    STOP_GUARD = threading.Timer(DEADLINE_SECONDS, _hard_stop)
    STOP_GUARD.daemon = True
    STOP_GUARD.start()
INCOMPLETE = False


def may_start(last_item_s):
    # Between items: start the next one only if it (and the manifest) fits before the hard stop.
    global INCOMPLETE
    left = EFFECTIVE_DEADLINE - (time.time() - JOB_STARTED)
    if left < last_item_s + MANIFEST_RESERVE_S:
        INCOMPLETE = True
        print("HARD STOP: %.0f s left of the %d s still reserved; no further item starts" % (left, EFFECTIVE_DEADLINE))
        return False
    return True


print("hard stop armed:", DEADLINE_SECONDS, "s from now")
'''

_MANIFEST = _GUARD + '''import hashlib, json, time
import importlib.metadata as _md
outputs = {}
for p in sorted(OUT_DIR.iterdir()):
    if (p.is_file() and p.name not in ("manifest.json", "inputs.zip", "exchange.json", "done.json", "done.json.tmp")
            + tuple(globals().get("BOOKKEEPING", ())) and p.suffix != ".ipynb"):  # Colab keeps the job notebook in this folder
        outputs[p.name] = hashlib.sha256(p.read_bytes()).hexdigest()
if not outputs:
    raise RuntimeError("no outputs were produced")
packages = {}  # R26: the resolved versions (and VCS commits) that actually ran
for _name in PACKAGES:
    try:
        _dist = _md.distribution(_name)
        _url = json.loads(_dist.read_text("direct_url.json") or "{}")
        _commit = _url.get("vcs_info", {}).get("commit_id")
        packages[_name] = _dist.version + (" @ " + _commit if _commit else "")
    except _md.PackageNotFoundError:
        packages[_name] = None
note_session()
_sessions = session_seconds()
complete = not INCOMPLETE and all(name in outputs for name in EXPECTED)
manifest = {"schema": "earnalism.audiovisual-outputs.v1", "job_id": JOB_ID, "title": TITLE,
            "kind": KIND, "input_zip_sha256": INPUT_ZIP_SHA256, "model": MODEL_INFO,
            "status": "COMPLETE" if complete else "INCOMPLETE",
            **({"reason": INCOMPLETE_REASON} if not complete and globals().get("INCOMPLETE_REASON") else {}),
            "deadline_seconds": DEADLINE_SECONDS,
            "gpu": {"name": globals().get("GPU_NAME"), "vram_gib": globals().get("GPU_GIB"),
                    "settings": globals().get("GPU_SETTINGS", "preferred")},
            "elapsed_seconds": round(sum(_sessions.values()), 1), "sessions": len(_sessions),
            "packages": packages, "outputs": outputs}
# a joined multi-voice narration unit: its seconds per segment, from the latest progress line of
# each output of these inputs (per-segment truncation QC); absent for single-voice jobs
_segments = {}
for _row in _rows("progress.jsonl"):
    if _row.get("zip") == INPUT_ZIP_SHA256 and _row.get("file") in outputs \\
            and isinstance(_row.get("segments_s"), list):
        _segments[_row["key"]] = _row["segments_s"]
if _segments:
    manifest["segment_seconds"] = _segments
(OUT_DIR / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\\n")
print("manifest.json written:", manifest["status"], len(outputs), "files")
if not complete:
    print("INCOMPLETE: import refuses this folder; close the job with the CU Colab shows")
if globals().get("EXCHANGE") is not None:  # R2 exchange: one uncompressed tar, PUT once
    import os, tarfile, tempfile, urllib.error, urllib.request
    _fd, _tar = tempfile.mkstemp(suffix=".tar")  # local disk, never the Drive job folder
    os.close(_fd)
    with tarfile.open(_tar, "w", format=tarfile.PAX_FORMAT) as _t:
        for _name in ["manifest.json"] + sorted(outputs):
            _t.add(str(OUT_DIR / _name), arcname=_name, recursive=False)
    _size = os.path.getsize(_tar)
    _headers = dict(EXCHANGE["outputs"]["headers"], **{"Content-Length": str(_size)})
    with open(_tar, "rb") as _body:
        _req = urllib.request.Request(EXCHANGE["outputs"]["url"], data=_body, method="PUT",
                                      headers=_headers)
        try:
            with urllib.request.urlopen(_req, timeout=1800) as _r:
                _status = _r.status
        except urllib.error.HTTPError as _e:
            _status = _e.code
    os.unlink(_tar)
    print("outputs.tar upload: HTTP", _status, "(%d bytes)" % _size)
    if not 200 <= _status < 300:
        raise RuntimeError("outputs.tar upload failed: HTTP %d; the outputs stay in Drive, tell Claude"
                           % _status)
    print("outputs uploaded to the exchange; tell Claude the CU Colab shows")
'''

# Distributions whose resolved versions each manifest records (R26).
PACKAGES = {"film_clips": ("diffusers", "transformers", "accelerate", "safetensors", "torch",
                           "huggingface_hub", "imageio", "ftfy"),
            "narration": ("parler_tts", "transformers", "torch", "soundfile", "protobuf"),
            "stills": ("diffusers", "transformers", "accelerate", "sentencepiece", "protobuf",
                       "bitsandbytes", "torch", "mediapipe"),
            "retouch": ("diffusers", "transformers", "accelerate", "safetensors", "torch",
                        "huggingface_hub"),
            "edit": ("diffusers", "transformers", "accelerate", "safetensors", "bitsandbytes",
                     "torch", "huggingface_hub"),
            "sfx": (),
            "sheets": ("diffusers", "transformers", "accelerate", "safetensors", "torch", "huggingface_hub"),
            "music": ("ace-step", "acestep", "torch", "transformers", "diffusers", "huggingface_hub", "torchcodec", "torchaudio")}
MANIFEST_RESERVE_S = 60


# Only the named opt-in job gets these cell changes. The checked-in default template stays byte-identical.
# Refuse drift rather than silently patching a different upstream cell.
_SECTION_S_CELL_EDITS = (
    (r'''def edit_size(width, height, area=1024 * 1024, multiple=32):
''', r'''def section_s_size(item):
    size = item.get("native_size")
    if (not isinstance(size, dict) or set(size) != {"width", "height"}
            or any(type(size[k]) is not int or size[k] != 1328 for k in size)):
        raise RuntimeError("section_s requires exact native1328, never rounded")
    return size["width"], size["height"]


def section_s_items(items):
    if (not isinstance(items, list) or len(items) != 2 or not all(isinstance(i, dict) for i in items)
            or {i.get("variant") for i in items if isinstance(i.get("variant"), str)} != {"neighbour", "kailas"}
            or any(i.get("base") != "f01s008-4" or type(i.get("candidate")) is not int
                   or i["candidate"] != 1 or i.get("canvas") or i.get("mask") for i in items)):
        raise RuntimeError("section_s runtime cardinality/variant mismatch")
    expected = []
    for item in items:
        section_s_size(item)
        key = "f01s008-4--v-" + item["variant"] + "--c1"
        if item.get("key") != key:
            raise RuntimeError("section_s unexpected variant output key")
        instruction = item.get("instruction")
        if (not isinstance(instruction, str) or item.get("keep_clause") != ""
                or hashlib.sha256(instruction.encode("utf-8")).hexdigest() != item.get("instruction_sha256")):
            raise RuntimeError("section_s final instruction differs from its reviewed packet hash")
        expected.append(key + ".png")
    return expected


def section_s_output(image, size):
    if image.size != tuple(size):
        raise RuntimeError("section_s decoded size mismatch; no resizing allowed")
    return image.convert("RGB")


def verify_section_s_files(root, expected, declared_revision, resolved_revision, repository_files):
    """Read back EVERY pinned repository file, not just selected shards/configs."""
    from pathlib import Path
    import json
    if declared_revision != resolved_revision:
        raise RuntimeError("section_s resolved model revision mismatch")
    if not isinstance(expected, dict) or not expected or set(expected) != set(repository_files):
        raise RuntimeError("section_s model file manifest must cover the entire pinned repository")
    root = Path(root).resolve()
    actual = {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}
    if actual != set(expected):
        raise RuntimeError("section_s downloaded model file set mismatch")
    verified = {}
    for name, want in sorted(expected.items()):
        if (not isinstance(name, str) or name.startswith("/") or "\\" in name
                or any(p in ("", ".", "..") for p in name.split("/"))):
            raise RuntimeError("section_s invalid model file path")
        path = root / name
        if path.is_symlink():
            blobs = root.parent.parent / "blobs"
            if (root.name != declared_revision or root.parent.name != "snapshots" or blobs.is_symlink()
                    or not blobs.is_dir() or not path.resolve().is_relative_to(blobs.resolve())):
                raise RuntimeError("section_s snapshot symlink escapes pinned repository blobs")
        elif not path.resolve().is_relative_to(root):
            raise RuntimeError("section_s model file escapes pinned snapshot")
        h = hashlib.sha256()
        with path.open("rb") as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b""):
                h.update(chunk)
        if h.hexdigest() != want:
            raise RuntimeError("section_s model file sha256 mismatch: " + name)
        verified[name] = {"sha256": h.hexdigest(), "bytes": path.stat().st_size}
        if name.endswith(".safetensors.index.json"):
            index = json.loads(path.read_text())
            weights = index.get("weight_map")
            if not isinstance(weights, dict) or not weights:
                raise RuntimeError("section_s model shard index missing weight_map")
            parent = path.relative_to(root).parent
            if any((parent / shard).as_posix() not in expected for shard in weights.values()):
                raise RuntimeError("section_s model shard index contains unverified file")
    return {"resolved_revision": resolved_revision, "files": verified}


def claim_section_s_attempt(path, input_sha256, keys):
    """An existing/unknown attempt never becomes an automatic retry."""
    import json
    with path.open("x") as f:
        f.write(json.dumps({"input_zip_sha256": input_sha256, "outputs": keys,
                            "state": "STARTED_OUTCOME_REQUIRES_RECONCILIATION"}, sort_keys=True) + "\n")
        f.flush()
        os.fsync(f.fileno())


def write_section_s_pin_receipt(path, text):
    with path.open("x") as f:
        f.write(text)
        f.flush()
        os.fsync(f.fileno())
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def close_section_s_attempt(path, input_sha256, keys):
    import json
    from PIL import Image
    prior = json.loads(path.read_text())
    if (prior.get("state") != "STARTED_OUTCOME_REQUIRES_RECONCILIATION"
            or prior.get("input_zip_sha256") != input_sha256 or prior.get("outputs") != keys
            or len(keys) != 2 or len(set(keys)) != 2):
        raise RuntimeError("section_s cannot close an unknown or mismatching attempt")
    file_hashes, rgb_hashes = {}, {}
    for name in keys:
        file = path.parent / name
        raw = file.read_bytes()
        with Image.open(file) as image:
            if image.format != "PNG" or image.mode != "RGB" or image.size != (1328, 1328):
                raise RuntimeError("section_s cannot close a non-native PNG")
            rgb_hashes[name] = hashlib.sha256(image.tobytes()).hexdigest()
        file_hashes[name] = hashlib.sha256(raw).hexdigest()
    final = {**prior, "state": "COMPLETE", "output_sha256": file_hashes, "output_rgb_sha256": rgb_hashes}
    tmp = path.with_name(path.name + ".tmp")
    try:
        with tmp.open("x") as f:
            f.write(json.dumps(final, sort_keys=True) + "\n")
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)
    return final


def edit_size(width, height, area=1024 * 1024, multiple=32):
'''),
    (r'''revision = HfApi().model_info(MODEL_REPO).sha
''', r'''from huggingface_hub import snapshot_download
import json
contract = JOB["section_s"]
section_s_items(JOB["items"])
if ((OUT_DIR / "section-s-attempt.json").exists() or (OUT_DIR / "model-pin-receipt.json").exists()
        or any(OUT_DIR.glob("*.png"))):
    raise RuntimeError("section_s existing/unknown outcome; reconcile, never automatically retry")
if contract["revision"] != MODEL_REVISION:
    raise RuntimeError("section_s job/notebook revision mismatch")
_info = HfApi().model_info(MODEL_REPO, revision=MODEL_REVISION, files_metadata=True)
revision = _info.sha
if revision != MODEL_REVISION:
    raise RuntimeError("section_s resolved model revision mismatch")
_expected_files = contract["model_files_sha256"]
_repo_files = [f.rfilename for f in _info.siblings]
if set(_expected_files) != set(_repo_files):
    raise RuntimeError("section_s expected hashes do not cover every pinned repository file")
MODEL_SOURCE = snapshot_download(MODEL_REPO, revision=revision, allow_patterns=list(_expected_files))
PIN_RECEIPT = verify_section_s_files(MODEL_SOURCE, _expected_files, MODEL_REVISION, revision, _repo_files)
PIN_RECEIPT.update(repo=MODEL_REPO, input_zip_sha256=INPUT_ZIP_SHA256)
_receipt = json.dumps(PIN_RECEIPT, sort_keys=True, indent=2) + "\n"
PIN_RECEIPT_SHA256 = hashlib.sha256(_receipt.encode()).hexdigest()
'''),
    (r'''MADE_WITH = {"revision": revision, "transformer_precision": PRECISION}
''', r'''MADE_WITH = {"revision": revision, "transformer_precision": PRECISION,
             "pin_receipt_sha256": PIN_RECEIPT_SHA256}
if PRECISION != "bf16":
    raise RuntimeError("section_s only runs bf16")
'''),
    (r'''EXPECTED = [i["key"] + ".png" for i in JOB["items"]]
''', r'''EXPECTED = section_s_items(JOB["items"])
'''),
    (r'''    kw = {"revision": revision, "torch_dtype": torch.bfloat16}
''', r'''    SECTION_S_MODEL_LOAD_BEGAN = True
    kw = {"revision": revision, "torch_dtype": torch.bfloat16, "local_files_only": True}
'''),
    (r'''    transformer = QwenImageTransformer2DModel.from_pretrained(MODEL_REPO, subfolder="transformer", **kw)
''', r'''    transformer = QwenImageTransformer2DModel.from_pretrained(MODEL_SOURCE, subfolder="transformer", **kw)
'''),
    (r'''    pipe = QwenImageEditPlusPipeline.from_pretrained(MODEL_REPO, revision=revision, transformer=transformer,
                                                     torch_dtype=torch.bfloat16)
''', r'''    pipe = QwenImageEditPlusPipeline.from_pretrained(MODEL_SOURCE, revision=revision, transformer=transformer,
                                                     torch_dtype=torch.bfloat16, local_files_only=True)
'''),
    (r'''MODEL_INFO = {"repo": MODEL_REPO, "revision": revision, "pipeline": EDIT_PIPELINE,
''', r'''MODEL_INFO = {"repo": MODEL_REPO, "revision": revision, "pipeline": EDIT_PIPELINE,
              "pin_receipt_sha256": PIN_RECEIPT_SHA256, "native_size": {"width": 1328, "height": 1328},
'''),
    (r'''              "output_size": "source size (LANCZOS)",
''', r'''              "output_size": "native1328; no resizing",
'''),
    (r'''        width, height = edit_size(*src.size)
    gen = torch.Generator("cpu").manual_seed(item["seed"])
''', r'''        width, height = section_s_size(item)
    gen = torch.Generator("cpu").manual_seed(item["seed"])
'''),
    (r'''        final = fit_back(out, src.size)
''', r'''        final = section_s_output(out, (width, height))
'''),
    (r'''if SECONDS:
''', r'''_actual_png = {p.name for p in OUT_DIR.glob("*.png")}
if not _actual_png.issubset(set(EXPECTED)) or (not INCOMPLETE and _actual_png != set(EXPECTED)):
    raise RuntimeError("section_s output cardinality mismatch")
if not INCOMPLETE:
    close_section_s_attempt(OUT_DIR / "section-s-attempt.json", INPUT_ZIP_SHA256, EXPECTED)
if SECONDS:
'''),
    (r'''            latents = pipe(image=[first] + [IMAGES[r["member"]] for r in item["refs"]],
                           prompt=item["instruction"], negative_prompt=item["negative"],
                           true_cfg_scale=item["true_cfg_scale"], guidance_scale=1.0,
                           num_inference_steps=item["steps"], width=width, height=height,
                           num_images_per_prompt=1, generator=gen, output_type="latent", **STEP_HOOK).images
''', r'''            call_args = dict(image=[first] + [IMAGES[r["member"]] for r in item["refs"]],
                             prompt=item["instruction"], negative_prompt=item["negative"],
                             true_cfg_scale=item["true_cfg_scale"], guidance_scale=1.0,
                             num_inference_steps=item["steps"], width=width, height=height,
                             num_images_per_prompt=1, generator=gen, output_type="latent", **STEP_HOOK)
            if item is todo[0]:
                write_section_s_pin_receipt(OUT_DIR / "model-pin-receipt.json", _receipt)
                claim_section_s_attempt(OUT_DIR / "section-s-attempt.json", INPUT_ZIP_SHA256, EXPECTED)
                SECTION_S_GENERATION_BEGAN = True
            latents = pipe(**call_args).images
'''),
)


def _section_s_cell(text):
    if hashlib.sha256(text.encode("utf-8")).hexdigest() != "c3769cbc4aa7d960e28be037e128c8c83827ccf21d6e2a2be4c28f003227a375":
        raise ValueError("section_s edit template sha256 changed; re-qualify the exact source")
    for old, new in _SECTION_S_CELL_EDITS:
        if text.count(old) != 1:
            raise ValueError("section_s edit template changed; re-review its exact replacement")
        text = text.replace(old, new, 1)
    import ast
    import textwrap
    marker = "# --- end helpers"
    head, body = text.split(marker, 1)
    prefix = (
        "\nSECTION_S_GENERATION_BEGAN = False\nSECTION_S_MODEL_LOAD_BEGAN = False\n"
        "SECTION_S_PREEXISTING = ((OUT_DIR / 'section-s-attempt.json').exists() or "
        "(OUT_DIR / 'model-pin-receipt.json').exists() or any(OUT_DIR.glob('*.png')))\ntry:\n")
    refusal = (
        "except BaseException as _section_s_error:\n"
        "    if not SECTION_S_PREEXISTING and not SECTION_S_GENERATION_BEGAN and not (OUT_DIR / 'section-s-attempt.json').exists():\n"
        "        _append('progress.jsonl', {'event': 'section_s_no_generation', 'state': 'NO_GENERATION_STARTED', "
        "'zip': INPUT_ZIP_SHA256, 'generation_started': False, "
        "'model_loaded': None if SECTION_S_MODEL_LOAD_BEGAN else False, "
        "'reason_type': type(_section_s_error).__name__})\n"
        "    raise\n")
    text = head + marker + prefix + textwrap.indent(body, "    ") + refusal
    ast.parse(text)  # inspect the complete generated control flow before any reservation
    return text


def _cell_source(template: Path, section_s: bool = False) -> str:
    text = template.read_text(encoding="utf-8")
    if section_s:
        if template.name != "edit_cell.py.txt":
            raise ValueError("section_s only changes the edit cell")
        text = _section_s_cell(text)
    if _JOIN_MARK in text:
        text = text.replace(_JOIN_MARK, _JOIN_SOURCE.read_text(encoding="utf-8") + "\n")
    return text


def min_vram_gib(spec: dict) -> int:
    """The job's optional top-level min_vram_gib (default 0: any GPU)."""
    v = spec.get("min_vram_gib", 0)
    lo, hi = MIN_VRAM_RANGE
    if isinstance(v, bool) or not isinstance(v, int) or not lo <= v <= hi:
        raise ValueError(f"min_vram_gib must be an integer from {lo} to {hi} (GiB of GPU memory; "
                         f"30 needs an A100 40 GB, 70 an A100 80 GB), not {v!r}")
    return v


def edit_placement(spec: dict) -> str:
    """An edit job's optional top-level placement (EDIT_PLACEMENTS; default "offload"). "gpu" keeps the whole pipeline
    on the GPU, so it is built only for a GPU that loads the transformer bf16 (min_vram_gib EDIT_BF16_FROM_GIB or more)."""
    v = spec.get("placement", EDIT_PLACEMENTS[0])
    if v not in EDIT_PLACEMENTS:
        raise ValueError(f"edit placement must be one of {', '.join(EDIT_PLACEMENTS)}, not {v!r}")
    if v == "gpu" and min_vram_gib(spec) < EDIT_BF16_FROM_GIB:
        raise ValueError(f"edit placement \"gpu\" keeps the whole bf16 pipeline on the GPU: set \"min_vram_gib\": "
                         f"{EDIT_BF16_FROM_GIB} or more in the spec, not {min_vram_gib(spec)}")
    return v


def edit_release_check(spec: dict):
    """An edit job's optional top-level release_check ({"stop_after_steps": N}; None when the spec has none).
    The check measures memory after a stopped run, so it is built only for a card that loads the transformer bf16
    (min_vram_gib EDIT_BF16_FROM_GIB or more), with no L4 fallback, and N must be below every item's steps (a stop the
    pipeline never reaches would test nothing)."""
    if "release_check" not in spec:
        return None
    raw = spec["release_check"]
    if not isinstance(raw, dict) or set(raw) - {"stop_after_steps"}:
        raise ValueError("edit release_check must be an object with the one optional key stop_after_steps, "
                         f"not {raw!r}")
    n = raw.get("stop_after_steps", EDIT_RELEASE_CHECK_STOP_STEPS)
    lowest = min((_edit_steps(i) for i in spec.get("items") or []), default=EDIT_DEFAULT_STEPS)
    if isinstance(n, bool) or not isinstance(n, int) or not 1 <= n < lowest:
        raise ValueError(f"edit release_check stop_after_steps must be an integer from 1 to {lowest - 1} (below the "
                         f"fewest steps of any item), not {n!r}")
    if min_vram_gib(spec) < EDIT_BF16_FROM_GIB:
        raise ValueError(f"an edit release_check measures a bf16 run: set \"min_vram_gib\": {EDIT_BF16_FROM_GIB} or "
                         f"more in the spec, not {min_vram_gib(spec)}")
    if gpu_fallback("edit", spec) != "none":
        raise ValueError("an edit release_check has no L4 fallback: its memory result would not be comparable")
    return {"stop_after_steps": n}


def gpu_fallback(kind: str, spec: dict) -> str:
    """The job's optional top-level gpu_fallback: "l4" runs a job that prefers an A100 on an L4 (22 GiB) with the
    L4's own settings and pace when no A100 is attached; "none" keeps the hard stop. Default "l4" for film_clips
    stills, retouch, music and narration (the model runs in 22 GiB: Wan 2.2 TI2V-5B offloaded, FLUX int8, SDXL fp16,
    ACE-Step, Parler) and "none" for edit (its L4 path is NF4, which came out grainy)."""
    v = spec.get("gpu_fallback", GPU_FALLBACK_DEFAULT.get(kind, "none"))
    if v not in GPU_FALLBACKS:
        raise ValueError(f"gpu_fallback must be one of {', '.join(GPU_FALLBACKS)}, not {v!r}")
    if kind == "reel_clips" and "gpu_fallback" in spec:
        raise ValueError("gpu_fallback applies to the Colab notebook jobs; reel_clips runs on the Wan "
                         "worker's own GPU profile")
    return v


def gpu_plan(kind: str, spec: dict, min_vram: int, compute: dict, rates: dict) -> dict:
    """The GPU the job prefers, its L4 fallback and the settings that fallback uses. Only a job that prefers an
    A100 (min_vram_gib above 24) has a fallback; the forecast reserves the slower of the two runs."""
    if kind == "sfx":   # a CPU runtime: no GPU, no fallback
        return {"preferred": "cpu", "fallback": None, "l4_settings": None,
                "deadline_seconds": int(gpu_seconds(compute, rates, "cpu"))}
    preferred = "a100" if min_vram > FILM_A100_FROM_GIB else "l4"
    fallback = "l4" if preferred == "a100" and gpu_fallback(kind, spec) == "l4" else None
    out = {"preferred": preferred, "fallback": fallback, "l4_settings": None,
           "deadline_seconds": int(gpu_seconds(compute, rates, preferred))}
    if fallback:
        settings = {"min_vram_gib": L4_MIN_VRAM_GIB,
                    "deadline_seconds": int(run_seconds(compute, rates, "l4"))}
        if kind == "film_clips":    # the pilots' L4 settings: the same model, size and frames as the A100 run
            settings.update(model=FILM_REPO, width=1280, height=704, frames=FILM_FRAMES,
                            clip_s={"hd": rates[kind]["clip_s_hd"], "sd": rates[kind]["clip_s_sd"]})
        elif kind == "stills":
            settings.update(transformer="int8")
        elif kind == "edit":
            settings.update(transformer="nf4")
        out["l4_settings"] = settings
    return out


ROUTE_LEG_KINDS = ("edit", "sheets")   # the Qwen kinds run on the RunPod/Modal route (lesson 3, 14 Dec 2026)


def modal_run_setup_s() -> int:
    from . import modal_run
    return modal_run.SETUP_S


def route_legs(kind: str, spec: dict, min_vram: int, compute: dict, rates: dict):
    """None when the job's worst case fits the RunPod/Modal route, else {"watchdog_s", "limit_s", "legs",
    "per_leg"}: the route's time limit is modal_run.watchdog_seconds (the longer of the preferred and the L4 fallback
    hard stops, plus SETUP_S), refused past FUNCTION_TIMEOUT_S - 60. The builder refuses such a job before anything is
    reserved and names the leg count (the 14 Dec batch reserved 18 candidates the route then refused at 11043 s)."""
    from . import modal_run

    def watchdog(c):
        g = gpu_plan(kind, spec, min_vram, c, rates)
        return modal_run.watchdog_seconds({"deadline_seconds": g["deadline_seconds"], "gpu": g})

    limit = modal_run.FUNCTION_TIMEOUT_S - 60
    worst = watchdog(compute)
    if worst <= limit:
        return None
    items = int(compute["items"])
    per = next((k for k in range(items - 1, 0, -1) if watchdog({**compute, "items": k}) <= limit), 0)
    return {"watchdog_s": worst, "limit_s": limit, "legs": math.ceil(items / per) if per else None, "per_leg": per,
            "items": items}


_EDIT_HELPERS = {}


def edit_cell_helpers() -> dict:
    """The edit cell's pure PIL/numpy helper block, executed once: the importer trims and scores canvas outputs
    with the very functions the notebook ran (letterbox_trim, trim_image, canvas_box, seam_score)."""
    if not _EDIT_HELPERS:
        text = (_TEMPLATES / "edit_cell.py.txt").read_text(encoding="utf-8")
        ns = {}
        exec(text[text.index("# --- helpers"):text.index("# --- end helpers")], ns)
        _EDIT_HELPERS.update(ns)
    return _EDIT_HELPERS


def edit_cell_helper_sha256() -> str:
    """The sha256 of the edit cell's helper block as it stands in this checkout: what rebuilt a mask for the import
    check (a mask_outside row keeps it, so a later change of the helpers is visible beside an old verdict)."""
    text = (_TEMPLATES / "edit_cell.py.txt").read_text(encoding="utf-8")
    return hashlib.sha256(text[text.index("# --- helpers"):text.index("# --- end helpers")].encode("utf-8")).hexdigest()


def _template_cells(kind, template: Path) -> list:
    """The job's own cells: a stills template carries its gate cell after the stills, split at the marker
    (the gate's licence allowlist and anchor threshold are baked in from this module)."""
    text = _cell_source(template)
    if kind == "sfx":   # the Commons fetch, then every kept sound as a WAV
        return [text,
                (_TEMPLATES / "sfx_wav_cell.py.txt").read_text(encoding="utf-8").replace(
                    "SFX_WAV_MAX_S_HERE", str(SFX_WAV_MAX_S))]
    if kind != "stills" or GATE_MARKER not in text:
        return [text]
    stills, gate = text.split(GATE_MARKER, 1)
    config = (f"GATE_LICENCE_ALLOWLIST = {GATE_LICENCE_ALLOWLIST!r}\n"
              f"GATE_ANCHOR_PASS = {GATE_ANCHOR_PASS!r}\n"
              f"GATE_SETUP_S = {GATE_SETUP_S!r}\nGATE_PER_STILL_S = {GATE_PER_STILL_S!r}")
    return [stills.rstrip("\n") + "\n", gate.replace("GATE_CONFIG_HERE", config, 1)]


def _release_check_cells(template: Path) -> list:
    """The edit job's generation cell for a release-check job: the wrapper cell that runs the ordinary edit cell
    twice (templates/edit_release_check_cell.py.txt), with the edit cell's text and the GPU cell's release step
    carried in as string literals, so both are the very text an ordinary edit job runs."""
    wrapper = (_TEMPLATES / "edit_release_check_cell.py.txt").read_text(encoding="utf-8")
    edit = _cell_source(template)
    return [wrapper.replace("EDIT_SOURCE_HERE", repr(edit), 1).replace("RELEASE_SOURCE_HERE", repr(_RELEASE), 1)]


def _notebook(kind, job_id, title, zip_sha, repo, revision, steps, template, deadline_s,
              min_vram=0, clip_s=None, sfx=False, fallback=None, release_check=None, section_s=None) -> bytes:
    retouch, edit, film, sheets = kind == "retouch", kind == "edit", kind == "film_clips", kind == "sheets"
    cpu = kind == "sfx"   # a CPU-only runtime: no GPU cell, no model access, no accelerator
    config = (_GUARD +
              f"import pathlib\nJOB_ID = {job_id!r}\nTITLE = {title!r}\nKIND = {kind!r}\n"
              f"INPUT_ZIP_SHA256 = {zip_sha!r}\nMODEL_REPO = {repo!r}\n"
              f"MODEL_REVISION = {revision!r}\nSTEPS = {steps!r}\n"
              f"DRIVE_JOB_DIR = {DRIVE_ROOT + '/' + title + '/' + job_id!r}\n"
              + ("# Hard wall-clock stop = this run's seconds inside the reservation (R25); CPU runtime, no GPU\n" if cpu else
                 "# Hard wall-clock stop on the preferred GPU = its run's seconds inside the reservation (R25); the L4\n"
                 "# fallback has its own below, and the reservation covers whichever costs more CU\n") +
              f"DEADLINE_SECONDS = {int(deadline_s)}\nMANIFEST_RESERVE_S = {MANIFEST_RESERVE_S}\n"
              f"PACKAGES = {PACKAGES[kind]!r}\nEXCHANGE_SCHEMA = {EXCHANGE_SCHEMA!r}\n")
    if cpu:
        config += "GPU_SETTINGS = 'none (CPU runtime)'\n"
    else:
        config += (f"# The GPU cell stops before any download below this much GPU memory (0: any GPU)\n"
                  f"MIN_VRAM_GIB = {int(min_vram)}\n"
                  f"# L4 fallback (0: none): on a GPU between this and MIN_VRAM_GIB the GPU cell switches to the\n"
                  f"# L4 settings below and their own hard stop, and prints which settings it chose\n"
                  f"A100_CLASS_GIB = {A100_CLASS_GIB}\n"
                  f"FALLBACK_MIN_VRAM_GIB = {int((fallback or {}).get('min_vram_gib', 0))}\n"
                  f"FALLBACK_DEADLINE_SECONDS = {int((fallback or {}).get('deadline_seconds', deadline_s))}\n"
                  f"FALLBACK_CLIP_S = {(fallback or {}).get('clip_s')!r}\n")
    if retouch:
        config += (f"MASK_REPO = {MASK_REPO!r}\nLICENCE_ALLOWLIST = {LICENCE_ALLOWLIST!r}\n"
                   f"LICENCE_REPOS = (MODEL_REPO, MASK_REPO)\n"
                   f"GUIDANCE = {RETOUCH_GUIDANCE!r}\nMASK = {RETOUCH_MASK!r}\n")
    if edit:
        config += (f"LICENCE_ALLOWLIST = {EDIT_LICENCE_ALLOWLIST!r}\nLICENCE_REPOS = (MODEL_REPO,)\n"
                   f"EDIT_PIPELINE = {EDIT_PIPELINE!r}\nINPAINT_PIPELINE = {EDIT_INPAINT_PIPELINE!r}\n"
                   f"DIFFUSERS_PIN = {EDIT_DIFFUSERS!r}\n"
                   f"# transformer bf16 from BF16_FROM_GIB of VRAM, 8-bit from INT8_FROM_GIB, else NF4;\n"
                   f"# quantized loads keep SKIP_MODULES bf16\n"
                   f"BF16_FROM_GIB = {EDIT_BF16_FROM_GIB}\nINT8_FROM_GIB = {EDIT_INT8_FROM_GIB}\n"
                   f"SKIP_MODULES = {list(EDIT_SKIP_MODULES)!r}\n")
    if sheets:
        config += (f"LICENCE_ALLOWLIST = {SHEETS_LICENCE_ALLOWLIST!r}\nLICENCE_REPOS = (MODEL_REPO,)\n"
                   f"SHEETS_REPO = MODEL_REPO\nSHEETS_PIPELINE = {SHEETS_PIPELINE!r}\n"
                   f"DIFFUSERS_PIN = {SHEETS_DIFFUSERS!r}\n")
    if film:
        config += (f"GUIDANCE = {FILM_GUIDANCE!r}\nFRAMES = {FILM_FRAMES}\nFPS = {FILM_FPS}\n"
                   f"LICENCE_ALLOWLIST = {FILM_LICENCE_ALLOWLIST!r}\nDEPTH_REPO = {FILM_DEPTH_REPO!r}\n"
                   f"LICENCE_REPOS = (MODEL_REPO, DEPTH_REPO)\nDIFFUSERS_PIN = {FILM_DIFFUSERS!r}\n"
                   f"# measured seconds per finished clip by resolution (this job's GPU class), for may_start\n"
                   f"CLIP_S = {clip_s!r}\n")
    intro = (f"# Earnalism {kind} job `{job_id}`\n\n**Prepared, not run.** Input zip SHA256 "
             f"`{zip_sha}`. Set `RUN = True` in the first cell, then run all. With the R2 exchange "
             f"(`exchange.json` in `{DRIVE_ROOT}/{title}/{job_id}/`) the notebook downloads "
             f"`inputs.zip` itself and uploads the outputs when it finishes; without it, copy "
             f"`inputs.zip` into that Drive folder first. Outputs and `manifest.json` "
             f"(sha256 of every output) land in the same folder.\n\n**Hard stop:** "
             f"{int(deadline_s)} s (the preferred GPU's forecast, inside the reservation) from the clock cell. No item starts after "
             f"it and the runtime is unassigned at it; a stopped run's manifest says INCOMPLETE and "
             f"cannot be imported.\n\n**Disconnected?** Run all again: finished items are kept "
             f"(`progress.jsonl`, checked by sha256) and the run continues where it stopped, "
             f"within the same reserved time (`sessions.jsonl` counts what earlier runs used).\n")
    if section_s:
        intro = intro.split("**Disconnected?**", 1)[0] + (
            "**Section S, one attempt only:** exactly two named images; no automatic resume or retry. "
            "An existing receipt, image or attempt marker requires reconciliation by the job owner. "
            "First image or an unknown outcome cannot authorize another run, seed or resend.\n")
    if cpu:
        intro = (f"# Earnalism {kind} job `{job_id}`\n\n**Prepared, not run. CPU runtime only (no GPU).** Input zip "
                 f"SHA256 `{zip_sha}`. Before running: Runtime -> Change runtime type -> CPU (the standard runtime), "
                 f"Save. Set `RUN = True` in the first cell, then run all. Copy `inputs.zip` into the Drive folder "
                 f"`{DRIVE_ROOT}/{title}/{job_id}/` first. Outputs and `manifest.json` (sha256 of every output) land in that folder.\n\nIt searches Wikimedia Commons "
                 f"for each sound name and keeps only CC0 files or public domain released by the author, each with "
                 f"its licence record (`sfx-licences.json`), converted to WAV. **Hard stop:** {int(deadline_s)} s "
                 f"from the clock cell; the runtime is unassigned at it and the manifest says INCOMPLETE.\n")
    if fallback:
        intro += (f"\n**L4 fallback:** this job prefers an A100 (at least {int(min_vram)} GiB). On an L4 "
                  f"(at least {fallback['min_vram_gib']} GiB) the GPU cell runs the L4 settings instead and the hard "
                  f"stop becomes {int(fallback['deadline_seconds'])} s; the reservation covers the dearer of the two "
                  f"runs in CU. A job longer than that stop finishes the clips that fit, writes an INCOMPLETE manifest "
                  f"and is continued with `job film_clips --resume`. A smaller GPU is refused before any "
                  f"download.\n")
    if release_check:
        intro += (f"\n**Release check inside the job:** this job stops ITSELF after {release_check['stop_after_steps']} "
                  f"denoising steps of its first candidate (its own per-step hook raises a private exception), runs the "
                  f"GPU cell's release step, reads the GPU memory, then makes every candidate in a second pass and "
                  f"reads the peak. Nobody interrupts it. The readings are in `manifest.json` under "
                  f"`model.release_check_in_job` and in `progress.jsonl`.\n")
    # The generation cell may call setup that sets OUT_DIR; the verify cell sets JOB/OUT_DIR.
    parts = [("markdown", intro), ("code", "RUN = False"), ("code", config), ("code", _RERUN),
             *([] if cpu else [("code", _GPU), ("code", _ACCESS)]),
             *([("code", _LICENCE.replace("model_info(_repo, token=", "model_info(_repo, revision=MODEL_REVISION, token=")
                        if section_s else _LICENCE)] if retouch or edit or film or sheets else []),
             *([("code", _EDIT_PREFLIGHT)] if edit else []),
             *([("code", _SHEETS_PREFLIGHT)] if sheets else []),
             *([("code", _FILM_PREFLIGHT)] if film else []), ("code", _CLOCK),
             ("code", _VERIFY),
             *([("code", (_TEMPLATES / "sfx_cell.py.txt").read_text(encoding="utf-8"))] if film and sfx else []),
             *[("code", t) for t in (_release_check_cells(template) if release_check and edit
                                     else [_cell_source(template, section_s=True)] if section_s else _template_cells(kind, template))],
             ("code", _MANIFEST)]
    nb = {"nbformat": 4, "nbformat_minor": 5,
          "metadata": {"kernelspec": {"name": "python3", "display_name": "Python 3"},
                       "language_info": {"name": "python"},
                       "colab": {"name": f"earnalism_{kind}_{job_id}.ipynb",
                                 **({} if cpu else {"gpuType": "A100" if min_vram > 24 else "L4"})},
                       **({"accelerator": "NONE"} if cpu else {})},
          "cells": [_cell(k, t, i) for i, (k, t) in enumerate(parts)]}
    return (json.dumps(nb, indent=1, ensure_ascii=False) + "\n").encode("utf-8")


# Pinned Parler generation settings a roster preset may carry (R9). Anything else in the
# preset (keys, hashes, status) is metadata and never reaches generate().
GENERATION_KEYS = ("temperature", "top_p", "top_k", "do_sample", "repetition_penalty",
                   "max_new_tokens", "min_new_tokens")


def _generation(preset: dict) -> dict:
    out = {}
    for k in GENERATION_KEYS:
        if k not in preset:
            continue
        v = preset[k]
        if k == "do_sample":
            ok = isinstance(v, bool)
        elif k in ("top_k", "max_new_tokens", "min_new_tokens"):
            ok = isinstance(v, int) and not isinstance(v, bool) and v > 0
        else:
            ok = (isinstance(v, (int, float)) and not isinstance(v, bool) and v == v
                  and 0 < v <= (1 if k == "top_p" else 5))
        if not ok:
            raise ValueError(f"preset generation setting {k!r} invalid: {v!r}")
        out[k] = v
    return out


DEFAULT_BATCH = 8


def _batch(spec: dict) -> int:
    """Units per generate() call; pinned in job.json, so it is part of the job identity."""
    v = spec.get("batch", DEFAULT_BATCH)
    if isinstance(v, bool) or not isinstance(v, int) or not 1 <= v <= 32:
        raise ValueError(f"narration batch must be an integer from 1 to 32, not {v!r}")
    return v


def pinned_steps(kind: str) -> int:
    """The step count each job kind is pinned to; a forecast never uses another one."""
    if kind == "narration":
        return 1  # one "step" is one voice unit
    if kind == "stills":
        return STILLS_STEPS
    if kind == "music":
        return MUSIC_STEPS
    if kind == "retouch":
        return RETOUCH_STEPS
    if kind == "edit":
        return EDIT_RATE_STEPS  # the steps the edit rate is measured at; items carry their own
    if kind == "sheets":
        return SHEETS_STEPS
    if kind == "reel_clips":
        return _load_wan_batch().w.PROFILES[REEL_PROFILE]["steps"]
    if kind == "film_clips":
        return FILM_STEPS
    if kind == "sfx":
        return 1   # no model: one "step" per sound name
    raise ValueError(f"unknown job kind: {kind!r}")


def reel_clip_seconds() -> float:
    """Length of one pinned Wan clip: frames / fps (121 / 24 = 5.041667 s)."""
    shape = _load_wan_batch().w.PROFILES[REEL_PROFILE]
    return shape["frames"] / shape["fps"]


def _measured(value, positive=False) -> bool:
    return (isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)
            and (value > 0 if positive else value >= 0))


def rate_basis(rates: dict, kind: str):
    """{"basis": "forecast", "source", "note"} when rates.json's row for `kind` is a forecast, not a measurement (its
    source starts with FORECAST or its basis with "unmeasured"), else None. A forecast rate still reserves and
    cap-checks like a measured one; this only keeps it from being shown as measured (job.json, build manifest,
    notebook print and the build result)."""
    row = rates.get(kind) if isinstance(rates, dict) else None
    if not isinstance(row, dict):
        return None
    source, note = str(row.get("source") or ""), str(row.get("basis") or "")
    if source.upper().startswith("FORECAST") or note.lower().startswith("unmeasured"):
        return {"basis": "forecast", "source": source, "note": note}
    return None


def derive_compute(kind: str, spec: dict, rates: dict, items: int) -> dict:
    """Forecast inputs, derived from the job's real item count, the pinned steps and the measured
    rates (R21). A spec `compute` block can only restate them: any disagreement is refused, so
    it can never lower the forecast."""
    if kind == "sfx":
        return _derive_sfx(spec, rates, items)
    rate = rates.get(kind) if isinstance(rates, dict) else None
    needed = ("clip_s", "units_per_hour") if kind == "reel_clips" else (
        "s_per_step", "units_per_hour", "decode_s", "export_s")
    positive = ("clip_s", "units_per_hour", "s_per_step")
    if kind == "film_clips":
        positive = ("clip_s_hd", "clip_s_hd_a100", "clip_s_sd", "units_per_hour_l4", "units_per_hour_a100")
        needed = positive + ("decode_s", "export_s")
    missing = [k for k in needed if not isinstance(rate, dict) or not _measured(
        rate.get(k), positive=k in positive)]
    if missing:
        raise ValueError(f"rates.json has no measured {', '.join(missing)} for {kind}; forecasts "
                         "are never defaulted (references/compute-budget.md)")
    steps = pinned_steps(kind)
    if "steps" in rate and rate["steps"] != steps:
        raise ValueError(f"rates.json {kind} steps {rate['steps']!r} differ from the pinned {steps}; "
                         "measure the pinned settings")
    if "takes" in rate and rate["takes"] != 1:
        raise ValueError(f"rates.json {kind} takes must be 1 (one start per item; Wan allows one "
                         "start per shot)")
    if isinstance(items, bool) or not isinstance(items, int) or items <= 0:
        raise ValueError(f"a {kind} job needs at least one item")
    if kind == "edit":  # steps x images is never below the job's real step total
        total = sum(_edit_steps(s) * _candidates(s, kind) for s in spec.get("items") or [])
        if edit_release_check(spec):   # pass one runs part of one more image; reserve a whole one (never lower)
            total += _edit_steps((spec.get("items") or [{}])[0])
        steps = math.ceil(total / items)
    compute = {"kind": kind, "steps": steps, "items": items, "takes": 1}
    if kind != "reel_clips":
        compute.update(decode_s=rate["decode_s"], export_s=rate["export_s"])
    if kind == "stills":  # the gate's set-up and per-still seconds (ESTIMATE, rates.json may restate them)
        compute["gate_s"] = (rate.get("gate_setup_s", GATE_SETUP_S) + rate.get("gate_s_per_still", GATE_PER_STILL_S)
                             * items)
    if kind == "film_clips":  # clips by resolution and the GPU the job needs: both set the forecast
        items_ = _film_items(spec)
        shapes = [FILM_RES[(c["width"], c["height"])] for c in items_]
        compute.update(hd=shapes.count("hd"), sd=shapes.count("sd"),
                       gpu="a100" if film_min_vram(spec) > FILM_A100_FROM_GIB else "l4")
        if compute["gpu"] == "a100" and gpu_fallback(kind, spec) == "l4":
            compute["fallback_gpu"] = "l4"   # the forecast reserves the slower of the two runs
        images = len({i["image"] for i in items_ if i["image"]} | set(film_depth_stills(spec))) + len(items_)
        compute["depth_s"] = (rate.get("depth_setup_s", DEPTH_SETUP_S)    # C1: the depth maps are work too
                              + rate.get("depth_s_per_image", DEPTH_S_PER_IMAGE) * images)
        if _film_sfx(spec):  # the sound stage runs before the clips, inside the forecast the clock enforces
            compute["sfx_s"] = SFX_BUDGET_S
    if kind not in ("film_clips", "reel_clips") and min_vram_gib(spec) > FILM_A100_FROM_GIB:
        compute["gpu"] = "a100"          # priced at the A100 rate; the L4 fallback run is priced at the L4's
        if gpu_fallback(kind, spec) == "l4":
            compute["fallback_gpu"] = "l4"
    _check_declared(compute, spec.get("compute"), f"the job ({items} items, {steps} pinned steps, 1 take) and the "
                    "measured rates.json")
    return compute


def _check_declared(compute: dict, declared, basis: str) -> None:
    """A spec's optional "compute" block must agree with the derived forecast inputs on every key it names."""
    if declared is None:
        return
    if not isinstance(declared, dict):
        raise ValueError("spec compute must be an object; it is derived from the job, so omit it")
    bad = sorted(k for k, v in declared.items() if k not in compute or isinstance(v, bool) or v != compute[k])
    if bad:
        raise ValueError(f"spec compute disagrees with the job on {', '.join(bad)}: the forecast is derived from "
                         f"{basis}; remove the compute block")


def _derive_sfx(spec: dict, rates: dict, items: int) -> dict:
    """The sound job's forecast inputs. It runs on a CPU runtime, so it needs the CPU rate and nothing else."""
    cpu_rate(rates)
    if "min_vram_gib" in spec or "gpu_fallback" in spec:
        raise ValueError("a sfx job runs on a CPU runtime: min_vram_gib and gpu_fallback do not apply")
    if not _film_sfx(spec):
        raise ValueError("a sfx job needs \"sfx\": {\"<name>\": \"<search words>\"}")
    compute = {"kind": "sfx", "steps": 1, "items": items, "takes": 1, "gpu": "cpu",
               "sfx_s": SFX_BUDGET_S, "setup_s": SFX_SETUP_S, "wav_s": SFX_WAV_S}
    _check_declared(compute, spec.get("compute"), "the job and rates.json")
    return compute


def narration_units(spec: dict) -> list:
    """Every voice unit of a narration spec: film/reel scenes, or an audition's variants. With
    spec["cast"] (eav.cast.job_cast) every unit carries the narrator's voice and a cast unit its
    segments (each synthesized on its own, then joined)."""
    if "variants" in (spec.get("audition") or {}):   # the storyteller preset audition
        a = spec["audition"]
        return audition_units(a["passages"], [(v["name"], v["preset"], v.get("style"))
                                              for v in a["variants"]],
                              a.get("language", "en"), a.get("directions"))
    lang, style, directions = spec.get("language", "en"), spec.get("style"), spec.get("directions")
    units, bounds = [], []
    for scene in spec["scenes"]:
        units += voice_units(scene, spec["preset"], spec.get("clause"), lang, style,
                             {} if directions is not None else None)
        kinds = unit_boundaries(scene, lang, style)
        bounds += [(k, i == len(kinds) - 1) for i, k in enumerate(kinds)]  # (boundary, scene end)
    if directions is not None:
        validate_directions(directions, units)
        units = []
        for scene in spec["scenes"]:
            units += voice_units(scene, spec["preset"], spec.get("clause"), lang, style, directions)
    if spec.get("cast"):  # with the expressive layer also each unit's pause rule and room tone
        units = cast_mod.apply(units, spec["cast"], spec.get("clause"), bounds)
    return units


T5_MAX = 256  # FLUX.1-schnell's T5 limit: tokens past it are cut (the stills template says the same)
# Refuse above this estimate, well under T5_MAX: calibrated on recorded truncated and clean stills jobs.
# calibration: references/calibration/provenance.json "colab_jobs.T5_ESTIMATE_LIMIT"
T5_ESTIMATE_LIMIT = 180


def estimate_t5_tokens(text: str) -> int:
    """A calibrated estimate of the T5 token count (no tokenizer is installed here): every word is one
    piece, a word over 6 letters (names, Bengali words, compounds that SentencePiece splits into 2-3) is
    1.8, a punctuation mark 0.5, rounded up. Judged only by the recorded truncations (T5_ESTIMATE_LIMIT),
    not as an exact count."""
    total = 0.0
    for piece in re.findall(r"\w+|[^\w\s]", text):
        total += (1.8 if len(piece) > 6 else 1.0) if (piece[0].isalnum() or piece[0] == "_") else 0.5
    return math.ceil(total)


def negative_words(prompt: str) -> list:
    """The negative words a prompt uses (lowercase, in order); FLUX draws what they name."""
    return [m.group(0).lower() for m in NEGATIVE_WORDS.finditer(prompt)]


def _candidates(item: dict, kind: str = "stills") -> int:
    n = item.get("candidates", 1)
    if isinstance(n, bool) or not isinstance(n, int) or not 1 <= n <= MAX_CANDIDATES:
        raise ValueError(f"{kind} item {item.get('key')!r} candidates must be an integer from 1 to "
                         f"{MAX_CANDIDATES}, not {n!r}")
    return n


def job_items(kind: str, spec: dict) -> int:
    """How many items the job really generates (Parler generations: one per voice unit, or one per
    segment of a multi-voice unit; stills images, cues or shots); a stills item with candidates
    counts once per candidate image."""
    if kind == "narration":
        if spec.get("units") is not None:  # prepared rows (the casting audition)
            return cast_mod.pieces(spec["units"])
        return cast_mod.pieces(narration_units(spec))
    if kind == "stills":
        return sum(_candidates(s) for s in spec.get("items") or [])
    if kind == "sheets":   # three candidates per sheet or plate unless an item says otherwise (then refused)
        return sum(_candidates({"candidates": SHEETS_CANDIDATES, **s} if isinstance(s, dict) else s, kind)
                   for s in spec.get("items") or [])
    if kind in ("retouch", "edit"):
        return sum(_candidates(s, kind) for s in spec.get("items") or [])
    if kind == "film_clips":   # every clip and every depth-only still is generated work
        return len(spec.get("items") or []) + len(spec.get("depth_stills") or [])
    if kind == "sfx":          # one search per sound name
        return len(_film_sfx(spec))
    return len(spec.get("shots" if kind == "reel_clips" else "items") or [])


def _confirmed_pack(record):
    """{id, version, sha256, prefix} of the style pack the owner confirmed for this title, None when the title has
    no style pack proposal. ValueError (naming the owner's make-confirm command) when a pack is proposed and not
    confirmed: a proposal is never used. The makeinputs import is local (it imports the cli, which imports this)."""
    root = getattr(record, "root", None)
    if root is None:
        return None
    from . import makeinputs
    try:
        doc = makeinputs.require(record, root, "style_pack")
    except makeinputs.Unconfirmed as e:
        raise ValueError(f"{e}; owner runs: {e.command}") from None
    if doc is None:
        return None
    d = doc["definition"]
    pack = {"id": doc["pack"], "version": d["version"], "sha256": doc["sha256"],
            "prefix": d["visual"]["prompt_prefix"]}
    return _apply_style_override(pack, Path(root))


STYLE_OVERRIDE_FILE = "style-override.json"
STYLE_OVERRIDE_SCHEMA = "eav.style-override/1"


def _apply_style_override(pack: dict, root: Path) -> dict:
    """The confirmed pack with the title's owner-approved light override applied, or the pack as it is when the title
    has no <root>/style-override.json. A shared pack's light (e.g. classic-literature's "candle-warm amber light")
    can be wrong for one title's world (a daylight city lane, 15 Dec 2026), and changing the pack
    would change every other title that uses it. The file names the pack id and the pack sha256 it was approved for,
    and exact phrases of the prefix to replace: a changed pack, a phrase the prefix no longer holds, or an override
    without the owner's approval is refused, never silently skipped. The override's own sha256 goes with the pack."""
    path = root / STYLE_OVERRIDE_FILE
    if not path.is_file():
        return pack
    raw = path.read_bytes()
    try:
        o = json.loads(raw)
    except ValueError as e:
        raise ValueError(f"{path} is not JSON: {e}") from None
    if not isinstance(o, dict) or o.get("schema") != STYLE_OVERRIDE_SCHEMA:
        raise ValueError(f"{path} must be a {STYLE_OVERRIDE_SCHEMA} object")
    if o.get("pack") != pack["id"] or o.get("pack_sha256") != pack["sha256"]:
        raise ValueError(f"{path} was approved for style pack {o.get('pack')!r} sha256 {o.get('pack_sha256')!r}, "
                         f"but the title's confirmed pack is {pack['id']!r} sha256 {pack['sha256']!r}: the owner "
                         "reviews the override again against the pack as it is now")
    if o.get("approved_by") != "owner" or not isinstance(o.get("approved_on"), str) or not o["approved_on"]:
        raise ValueError(f"{path} needs approved_by \"owner\" and approved_on (a style override is the owner's call)")
    replace = o.get("replace")
    if not isinstance(replace, dict) or not replace:
        raise ValueError(f"{path} needs replace: {{phrase in the pack prefix: new phrase}}")
    prefix = pack["prefix"]
    for old, new in replace.items():
        if not isinstance(old, str) or not old or not isinstance(new, str) or not new.strip():
            raise ValueError(f"{path} replace entries are non-empty phrases, not {old!r}: {new!r}")
        if prefix.count(old) != 1:
            raise ValueError(f"{path} replaces {old!r}, which the pack prefix holds {prefix.count(old)} times "
                             f"(it must hold it once): {prefix!r}")
        prefix = prefix.replace(old, new.strip())
    return {**pack, "prefix": prefix, "override_sha256": hashlib.sha256(raw).hexdigest()}


def _check_prompt(kind: str, key, prompt) -> None:
    """Positive-only wording and the house style, as for stills (references/visual-style.md)."""
    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError(f"{kind} item {key!r} needs a non-empty prompt")
    clash = [w for w in STYLE_CONFLICTS if w in prompt.lower()]
    if clash:
        raise ValueError(f"{kind} prompt {key!r} asks for {clash[0]!r}, which conflicts with "
                         f"the house style (references/visual-style.md); describe the content only")
    negative = negative_words(prompt)
    if negative:
        raise ValueError(f"{kind} prompt {key!r} uses the negative word {negative[0]!r}: "
                         "the generator has no negative prompt and draws what it names; "
                         "describe what is there instead (e.g. 'bare forehead', 'clean-shaven')"
                         " (references/visual-style.md, Prompt wording)")


def _imported_stills(record) -> dict:
    """{job_id: target} of the record's imported, un-ended stills jobs."""
    events = record.data["events"]
    targets = {e["detail"]["job_id"]: e["detail"].get("target") for e in events
               if e["stage"] == "cli" and e["result"] == "job_target"
               and e["detail"].get("kind", "stills") == "stills"}
    done = {e["detail"].get("job_id") for e in events if e["stage"] == "import" and e["result"] == "accepted"}
    ended = {e["detail"].get("job_id") for e in events if e["stage"] == "job"
             and e["result"] in ("superseded", "closed", "superseding", "closing")}
    built = {a["meta"].get("job_id") for a in record.data["artifacts"]
             if a["kind"] == "colab_job" and a["meta"].get("job_kind") == "stills"}
    stills = {a["meta"].get("job_id") for a in record.data["artifacts"] if a["kind"] == "stills"}
    return {j: t for j, t in targets.items()
            if j in done and j not in ended and (j in built or j in stills)}


def _retouch_items(record, spec: dict) -> tuple:
    """Validate a retouch spec against the record; returns (job items, masks, sources zip map)."""
    target = spec.get("target")
    jobs = _imported_stills(record)
    files = {}  # (job, file) -> recorded sha256
    film_keys = set()
    for a in record.data["artifacts"]:
        jid = a["meta"].get("job_id")
        if a["kind"] != "stills" or jid not in jobs:
            continue
        name = Path(a["path"]).name
        files[(jid, name)] = a["sha256"]
        if jobs[jid] == target:
            film_keys.add(CANDIDATE_SUFFIX.sub("", Path(name).stem))
    if not film_keys:
        raise ValueError(f"{target!r} has no imported stills to retouch")
    items, masks, sources, seen = [], [], {}, set()
    for s in spec.get("items") or []:
        key = s.get("key")
        if not isinstance(key, str) or CANDIDATE_SUFFIX.search(key) or key.endswith("--mask"):
            raise ValueError(f"retouch key {key!r} must be a still key (no --cN or --mask)")
        if key in seen:
            raise ValueError(f"retouch key {key!r} appears twice; one item per still")
        seen.add(key)
        if key not in film_keys:
            raise ValueError(f"retouch key {key!r} is not a still of {target}")
        src = s.get("source") or {}
        job, name = src.get("job"), src.get("file")
        if job not in jobs or jobs[job] != target:
            raise ValueError(f"retouch {key!r}: source job {job!r} is not an imported stills job of {target}")
        if (job, name) not in files or Path(str(name)).name != name:
            raise ValueError(f"retouch {key!r}: {name!r} is not an imported file of stills job {job}")
        if CANDIDATE_SUFFIX.sub("", Path(name).stem) != key:
            raise ValueError(f"retouch {key!r}: source {name!r} is another still's file")
        path = record.root / "stills" / job / name
        data = path.read_bytes() if path.is_file() else b""
        digest = hashlib.sha256(data).hexdigest()
        if digest != files[(job, name)]:
            raise ValueError(f"retouch {key!r}: {job}/{name} sha256 {digest[:12]} differs from the "
                             f"record's {files[(job, name)][:12]}; the still changed since import")
        regions = s.get("regions")
        if not isinstance(regions, list) or not 1 <= len(regions) <= MAX_REGIONS:
            raise ValueError(f"retouch {key!r} needs 1 to {MAX_REGIONS} regions")
        clean = []
        for g in regions:
            if not isinstance(g, dict) or not isinstance(g.get("find"), str) or not g["find"].strip():
                raise ValueError(f"retouch {key!r}: every region needs a find text (the mask query)")
            # find describes what to locate, so it may name the unwanted thing; prompt is drawn
            _check_prompt("retouch", key, g.get("prompt"))
            clean.append({"find": g["find"].strip(), "prompt": g["prompt"].strip()})
        _check_prompt("retouch", key, s.get("prompt"))
        prompt = s["prompt"].rstrip() + " " + HOUSE_STYLE
        _check_prompt("retouch", key, prompt)
        strength = s.get("strength")
        lo, hi = STRENGTH_RANGE
        if isinstance(strength, bool) or not isinstance(strength, (int, float)) or not lo <= strength <= hi:
            raise ValueError(f"retouch {key!r} strength must be a number from {lo} to {hi}, not {strength!r}")
        n, seed = _candidates(s, "retouch"), int(s["seed"])
        member = f"sources/{job}--{name}"
        sources[member] = data
        items += [{"key": f"{key}--c{c}", "base": key, "candidate": c, "seed": seed + c - 1,
                   "source": member, "source_job": job, "source_file": name, "source_sha256": digest,
                   "regions": clean, "prompt": prompt, "strength": float(strength)}
                  for c in range(1, n + 1)]
        masks.append(f"{key}--mask")
    if not items:
        raise ValueError("no stills to retouch")
    return items, masks, sources


def _edit_steps(item: dict) -> int:
    n = item.get("steps", EDIT_DEFAULT_STEPS) if isinstance(item, dict) else None
    lo, hi = EDIT_STEPS_RANGE
    if isinstance(n, bool) or not isinstance(n, int) or not lo <= n <= hi:
        key = item.get("key") if isinstance(item, dict) else None
        raise ValueError(f"edit item {key!r} steps must be an integer from {lo} to {hi}, not {n!r}")
    return n


IMAGE_KINDS = ("stills", "retouch", "touchup", "edit", "sheets")  # imported jobs whose images an edit may read;
# an edit output may start another edit (a Bengali pilot's Short B: the identity-fixed f01s023-3 and -11 then outpainted)


def _imported_images(record) -> tuple:
    """({job_id: (kind, target)}, {(job_id, file name): (path, recorded sha256)}) of the record's
    imported, un-ended stills, retouch, touchup and edit jobs (review masks excluded)."""
    events = record.data["events"]
    targets = {e["detail"]["job_id"]: (e["detail"].get("kind", "stills"), e["detail"].get("target"))
               for e in events if e["stage"] == "cli" and e["result"] == "job_target"
               and e["detail"].get("kind", "stills") in IMAGE_KINDS}
    done = {e["detail"].get("job_id") for e in events if e["stage"] == "import" and e["result"] == "accepted"}
    ended = {e["detail"].get("job_id") for e in events if e["stage"] == "job"
             and e["result"] in ("superseded", "closed", "superseding", "closing")}
    jobs = {j: kt for j, kt in targets.items() if j in done and j not in ended}
    files = {}
    for a in record.data["artifacts"]:
        jid = a["meta"].get("job_id")
        if jid in jobs and a["kind"] == jobs[jid][0] and not a["path"].endswith("--mask.png"):
            files[(jid, Path(a["path"]).name)] = (record.root / a["path"], a["sha256"])
    return {j: kt for j, kt in jobs.items() if any(k[0] == j for k in files)}, files


REFS_FIX_KINDS = ("sheets", "edit", "touchup")   # refs jobs whose candidates a reference fix may start from


class _RefNames:
    """`key in` for a reference fix (edit --refs): a sheet or plate name of refsheets.section, else ValueError."""

    def __contains__(self, key) -> bool:
        from . import refsheets
        try:
            refsheets.section(key)
        except refsheets.RefStop as e:
            raise ValueError(f"edit --refs key {key!r}: {e}") from None
        return True


def _edit_text(key, field, value, allow_empty=False) -> str:
    if not isinstance(value, str) or (not allow_empty and not value.strip()):
        raise ValueError(f"edit {key!r} needs a {'' if allow_empty else 'non-empty '}{field} text")
    if len(value) > MAX_INSTRUCTION:
        raise ValueError(f"edit {key!r} {field} is {len(value)} characters; at most {MAX_INSTRUCTION}")
    return value.strip()


def _edit_canvas(key, raw) -> dict:
    """An edit item's optional portrait canvas, normalised: {"width", "height", "mode": "outpaint"}, both sides
    multiples of 16, portrait 9:16 within 1%, about one megapixel or less."""
    if not isinstance(raw, dict) or set(raw) != {"width", "height", "mode"}:
        raise ValueError(f"edit {key!r} canvas must be {{\"width\", \"height\", \"mode\": \"outpaint\"}}, not {raw!r}")
    w, h, mode = raw["width"], raw["height"], raw["mode"]
    if mode not in EDIT_CANVAS_MODES:
        raise ValueError(f"edit {key!r} canvas mode must be one of {EDIT_CANVAS_MODES}, not {mode!r}")
    m = EDIT_CANVAS_MULTIPLE
    for side, v in (("width", w), ("height", h)):
        if isinstance(v, bool) or not isinstance(v, int) or v <= 0 or v % m:
            raise ValueError(f"edit {key!r} canvas {side} must be a positive multiple of {m}, not {v!r}")
    if abs((w / h) / EDIT_CANVAS_ASPECT - 1) > EDIT_CANVAS_ASPECT_TOL:
        raise ValueError(f"edit {key!r} canvas {w}x{h} is not a portrait 9:16 frame (within "
                         f"{EDIT_CANVAS_ASPECT_TOL:.0%}); e.g. 720x1280")
    lo, hi = EDIT_CANVAS_PIXELS
    if not lo <= w * h <= hi:
        raise ValueError(f"edit {key!r} canvas {w}x{h} has {w * h} pixels; it must have {lo} to {hi} "
                         "(the edit rate is measured near one megapixel)")
    return {"width": w, "height": h, "mode": mode}


def _live_still_retouches(record, jobs) -> dict:
    """{(source job, file name): (path, recorded sha256, still key)} of the record's live local retouches
    (artifact still_retouch, `retouch`; not retired by retouch-undo) of an image of an imported job: the film
    uses such a retouch in place of its pick, so an edit may start from it. Named {job: the picked image's job,
    file: the retouch's own file name}."""
    undone = {e["detail"].get("path") for e in record.data["events"]
              if e["stage"] == "retouch" and e["result"] == "undone"}
    out = {}
    for a in record.data["artifacts"]:
        m = a["meta"]
        if a["kind"] != "still_retouch" or a["path"] in undone or m.get("source_job_id") not in jobs \
                or m.get("target") != jobs[m["source_job_id"]][1] or not isinstance(m.get("key"), str):
            continue
        out[(m["source_job_id"], Path(a["path"]).name)] = (record.root / a["path"], a["sha256"],
                                                           CANDIDATE_SUFFIX.sub("", m["key"]))
    return out


def _int_px(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _edit_mask(key, raw, size) -> dict:
    """An edit item's optional repaint mask, normalised: {"boxes": [[x0, y0, x1, y1], ...], "grow", "feather"} in the
    source's own pixels (x1/y1 exclusive), 1 to EDIT_MASK_MAX_BOXES boxes inside the w x h source, the grown boxes'
    union at most EDIT_MASK_MAX_SHARE of it. A wider fix is a whole-image edit, said as such."""
    w, h = size
    if not isinstance(raw, dict) or "boxes" not in raw or set(raw) - {"boxes", "grow", "feather", "note"}:
        raise ValueError(f"edit {key!r} mask must be {{\"boxes\": [[x0, y0, x1, y1], ...], \"grow\", \"feather\"}}, "
                         f"not {raw!r}")
    boxes = raw["boxes"]
    if not isinstance(boxes, list) or not 1 <= len(boxes) <= EDIT_MASK_MAX_BOXES:
        raise ValueError(f"edit {key!r} mask boxes must be a list of 1 to {EDIT_MASK_MAX_BOXES} boxes")
    for b in boxes:
        if not (isinstance(b, list) and len(b) == 4 and all(_int_px(v) for v in b)):
            raise ValueError(f"edit {key!r} mask box {b!r} must be [x0, y0, x1, y1] integers")
        if not (0 <= b[0] < b[2] <= w and 0 <= b[1] < b[3] <= h):
            raise ValueError(f"edit {key!r} mask box {b} is not inside the {w}x{h} source")
    out = {"boxes": [list(b) for b in boxes]}
    for name, (lo, hi, default) in (("grow", EDIT_MASK_GROW), ("feather", EDIT_MASK_FEATHER)):
        v = raw.get(name, default)
        if not _int_px(v) or not lo <= v <= hi:
            raise ValueError(f"edit {key!r} mask {name} must be {lo}-{hi} px, not {v!r}")
        out[name] = v
    share = _boxes_share(out["boxes"], out["grow"], size)
    if share > EDIT_MASK_MAX_SHARE:
        raise ValueError(f"edit {key!r} mask repaints {100 * share:.1f}% of the source (its boxes grown by "
                         f"{out['grow']} px); a masked edit is at most {100 * EDIT_MASK_MAX_SHARE:g}%: drop \"mask\" "
                         "for a whole-image edit")
    return out


def _boxes_share(boxes, grow, size) -> float:
    """The share of a w x h picture the union of the boxes covers, each grown by `grow` px and clipped to it (exact,
    by the coordinate grid of the box edges)."""
    w, h = size
    rects = [(max(0, x0 - grow), max(0, y0 - grow), min(w, x1 + grow), min(h, y1 + grow)) for x0, y0, x1, y1 in boxes]
    xs, ys = sorted({v for r in rects for v in (r[0], r[2])}), sorted({v for r in rects for v in (r[1], r[3])})
    area = 0
    for xa, xb in zip(xs, xs[1:]):
        for ya, yb in zip(ys, ys[1:]):
            if any(r[0] <= xa and xb <= r[2] and r[1] <= ya and yb <= r[3] for r in rects):
                area += (xb - xa) * (yb - ya)
    return area / float(w * h)


class _PlannedShots:
    """The shot keys of a reference-v1 title's approved paper edits (`key in` reads film/<target>/shots/<scene>.json
    through shotplan.require_approved, once per scene): a composed edit's key is a planned still shot (not sketch)."""

    def __init__(self, record, target):
        self.film_dir = Path(record.root) / "film" / str(target)
        self.target, self.scenes = target, {}

    def __contains__(self, key) -> bool:
        from . import shotplan
        sid, _, n = str(key).rpartition("-")
        if not sid or not n.isdigit():
            return False
        if sid not in self.scenes:
            try:
                sp = shotplan.require_approved(self.film_dir, sid)
            except shotplan.NotApproved as e:
                raise ValueError(f"edit key {key!r}: {e}") from None
            self.scenes[sid] = {s["n"] for s in sp.get("shots") or [] if s.get("motion") != "sketch"}
        if int(n) not in self.scenes[sid]:
            raise ValueError(f"edit key {key!r} is not a still shot of the approved shot plan of scene {sid} "
                             f"({self.target})")
        return True


def _section_s_contract(record, spec: dict):
    """Opt-in plumbing for the named two-image exception, never spending or media approval."""
    contract = spec.get("section_s")
    rows = spec.get("items") or []
    if contract is None:
        if any(isinstance(i, dict) and ("variant" in i or "native_size" in i) for i in rows):
            raise ValueError("variant/native_size requires the section_s contract")
        return None
    if (not isinstance(contract, dict) or set(contract) != {"revision", "model_files_sha256", "plan_approvals"}
            or not isinstance(contract.get("revision"), str)
            or not re.fullmatch(r"[0-9a-f]{40}", contract["revision"])):
        raise ValueError("section_s needs an exact revision and complete model_files_sha256")
    files = contract["model_files_sha256"]
    if not isinstance(files, dict) or not files:
        raise ValueError("section_s needs complete model_files_sha256")
    for name, digest in files.items():
        if (not isinstance(name, str) or not name or "\\" in name or name.startswith("/")
                or any(p in ("", ".", "..") for p in name.split("/"))
                or not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest)):
            raise ValueError("section_s model file paths/hashes invalid")
    if (record.data.get("title_slug") != "thakurda" or spec.get("target") != "film-01"
            or min_vram_gib(spec) < EDIT_BF16_FROM_GIB or spec.get("gpu_fallback") != "none"
            or spec.get("release_check") is not None or spec.get("pilot") is not None
            or spec.get("placement", "offload") != "offload"):
        raise ValueError("section_s is thakurda film-01, bf16 without fallback/pilot/release_check")
    if not isinstance(rows, list) or len(rows) != 2 or not all(isinstance(i, dict) for i in rows):
        raise ValueError("section_s requires exactly two named items")
    if {i.get("variant") for i in rows if isinstance(i.get("variant"), str)} != {"neighbour", "kailas"}:
        raise ValueError("section_s requires neighbour and kailas variants")
    for item in rows:
        size = item.get("native_size")
        if (item.get("key") != "f01s008-4" or not {"steps", "true_cfg_scale", "seed"}.issubset(item)
                or type(item.get("candidates")) is not int
                or item["candidates"] != 1 or item.get("mask") is not None or item.get("canvas") is not None
                or not isinstance(size, dict) or set(size) != {"width", "height"}
                or any(type(size[k]) is not int or size[k] != 1328 for k in size)):
            raise ValueError("section_s each variant needs one image, native1328, no mask/canvas")
        if item["variant"] == "neighbour":
            if (not isinstance(item.get("source"), dict) or set(item["source"]) != {"derivative"}
                    or item.get("refs") != []):
                raise ValueError("section_s neighbour conditions only on the verified derivative")
        elif item.get("source") != {"ref": "plate-kailas-room-day"} or item.get("refs") != [{"ref": "anchor-kailas-everyday"}]:
            raise ValueError("section_s kailas conditions only on the frozen room and Kailas anchor")
    try:
        _section_s_plans(record, rows, contract["plan_approvals"])
    except (OSError, KeyError, TypeError) as exc:
        raise ValueError("section_s plan evidence missing or malformed") from exc
    return {"revision": contract["revision"], "model_files_sha256": dict(files),
            "plan_approvals": dict(contract["plan_approvals"])}


def section_s_item_sha256(item: dict) -> str:
    """Exact prompt, refs/lineage, native size, seed and settings reviewed for this variant."""
    return hashlib.sha256(json.dumps(item, sort_keys=True, ensure_ascii=False,
                                     separators=(",", ":")).encode("utf-8")).hexdigest()


def _section_s_film_dir(root: Path, rel):
    if not isinstance(rel, str) or Path(rel).is_absolute() or ".." in Path(rel).parts:
        raise ValueError("section_s plan directory must be within the title")
    directory = root / rel
    for path in (directory, directory / "shots/f01s008.json", directory / "shots/f01s008.input.json",
                 directory / "shots/f01s008.timing.json"):
        if not path.resolve().is_relative_to(root):
            raise ValueError("section_s plan path escapes title root")
        if any(p.is_symlink() for p in [path, *path.parents] if p != root and p.is_relative_to(root)):
            raise ValueError("section_s plan paths must not contain symlinks")
    return directory


# Exact delegated paper-edit ruling, PR142 comment7852639719 (18 Dec2026); not a generic drift waiver.
_SECTION_S_RULING = "https://github.com/ronik18/reo-earnalism-maison/pull/142#issuecomment-7852639719"
_SECTION_S_FIDELITY_APPEND = {
    "neighbour": 'Section S paper edit: shot 4 shows one neighbour naming him as a plan choice that stands for "পাড়ার লোকে"; the source names no individual.',
    "kailas": 'Section S paper edit: shot 4 shows the person named, receiving the neighbourhood\'s address, as a plan choice; this alternative supersedes the 16 December "neighbour close-up on the quoted line".',
}


def _section_s_fidelity(before, after, variant, ruling):
    if before == after:
        return True
    if ruling != _SECTION_S_RULING or not isinstance(before, str):
        return False
    prefix = before
    if variant == "kailas":
        prefix = prefix.replace("neighbours in shots 3, 4, 7 and 9", "neighbours in shots 3, 7 and 9", 1)
    return after == prefix + " " + _SECTION_S_FIDELITY_APPEND[variant]


def _section_s_plans(record, rows, approvals):
    from . import shotplan
    if not isinstance(approvals, dict) or set(approvals) != {"neighbour", "kailas"}:
        raise ValueError("section_s needs both fresh plan_approvals")
    root = record.root.resolve()
    baseline_dir = _section_s_film_dir(root, "film/film-01")
    baseline = shotplan.require_approved(baseline_dir, "f01s008")
    baseline_input = json.loads((baseline_dir / "shots/f01s008.input.json").read_text())
    if (len(baseline_input.get("shots", [])) != 10 or len(baseline.get("shots", [])) != 10
            or [shot.get("n") for shot in baseline["shots"]] != list(range(1, 11))):
        raise ValueError("section_s requires the actual ten-shot baseline/input/plan")
    timing_sha = hashlib.sha256((baseline_dir / "shots/f01s008.timing.json").read_bytes()).hexdigest()
    for item in rows:
        variant = item["variant"]
        ref = approvals[variant]
        if not isinstance(ref, dict) or set(ref) != {"film_dir", "plan_file_sha256"}:
            raise ValueError("section_s invalid plan approval ref")
        directory = _section_s_film_dir(root, ref["film_dir"])
        plan_path = directory / "shots/f01s008.json"
        plan_bytes = plan_path.read_bytes()
        if hashlib.sha256(plan_bytes).hexdigest() != ref["plan_file_sha256"]:
            raise ValueError("section_s approved plan file sha256 mismatch")
        plan = shotplan.require_approved(directory, "f01s008")
        if plan != json.loads(plan_bytes) or plan_path.read_bytes() != plan_bytes:
            raise ValueError("section_s approved plan changed during compilation")
        binding = plan["approved"].get("section_s")
        expected_binding = {"variant": variant, "item_sha256": section_s_item_sha256(item),
                            "baseline_timing_sha256": timing_sha}
        if binding not in (expected_binding, {**expected_binding, "principal_ruling": _SECTION_S_RULING}):
            raise ValueError("section_s plan approval does not bind this variant/prompt/refs/timing")
        if plan["approved"].get("timing_sha256") != timing_sha:
            raise ValueError("section_s candidate timing differs from the baseline")
        candidate_input = json.loads((directory / "shots/f01s008.input.json").read_text())
        if len(candidate_input.get("shots", [])) != len(baseline_input.get("shots", [])):
            raise ValueError("section_s candidate shot count changed")
        if candidate_input.get("fidelity") != plan.get("fidelity"):
            raise ValueError("section_s input/plan fidelity differs")
        # Shot4 treatment plus exact A3/B4/G1 ruling only; no baseline rewrite or generic editorial waiver.
        permitted = {"subject", "framing", "bible_refs"}
        for source in ("input", "plan"):
            before = baseline_input if source == "input" else baseline
            after = candidate_input if source == "input" else plan
            if not _section_s_fidelity(before.get("fidelity"), after.get("fidelity"), variant,
                                       binding.get("principal_ruling")):
                raise ValueError("section_s fidelity changed outside principal ruling7852639719")
            a = {k: v for k, v in before.items() if k not in ("shots", "approved", "fidelity")}
            b = {k: v for k, v in after.items() if k not in ("shots", "approved", "fidelity")}
            if a != b or len(before["shots"]) != len(after["shots"]):
                raise ValueError("section_s non-shot plan/input fields changed")
            for index, (old, new) in enumerate(zip(before["shots"], after["shots"])):
                if index == 3:
                    old = {k: v for k, v in old.items() if k not in permitted}
                    new = {k: v for k, v in new.items() if k not in permitted}
                if index == 7 and old != new and binding.get("principal_ruling") == _SECTION_S_RULING:
                    subject = old.get("subject")
                    if isinstance(subject, str) and subject.count("eyebrows lifted") == 1:
                        old = {**old, "subject": subject.replace("eyebrows lifted", "eyebrows raised", 1)}
                if old != new:
                    raise ValueError("section_s baseline timing/shot preservation failed")


def _edit_items(record, spec: dict) -> tuple:
    """Validate an edit spec against the record; returns (job items, zip members).

    The positive-only wording rule of stills and retouch does not apply: Qwen-Image-Edit has a real
    negative prompt (true CFG) and an edit instruction says what to change, "remove ..." included
    (references/visual-style.md, Edit). Another look is still refused in the instruction.

    A reference-v1 title (record.json "pipeline": "reference-v1") composes its shot stills: an item's source may be
    {"ref": "<plate name>"} and a ref {"ref": "<anchor name>"}, each resolved through refs/refs.json and refused when
    its picture's sha256 differs from the frozen one; its keys are checked against the title's approved shot plans
    (film/<target>/shots/<scene>.json), not against imported stills, since a composed shot has no earlier still.
    Every other ref of such a title must be the item's own source picture: a {job, file} anchor that is not frozen
    (a sheet candidate the owner did not pick, a retouch output) is refused. Legacy titles build exactly as before.

    Reference fixes (job edit --refs, target "refs", reference-v1 only; owner 15 Dec 2026): an item's key is a sheet or
    plate name (anchor-<name>-<state>, plate-<location>-<tod>) and its source a recorded <key>--cN.png of an imported refs
    job (sheets, or an earlier refs edit or touchup), never a frozen reference: a frozen anchor is replaced by a new pick
    (refpipe-freeze --replace), not edited. Its refs are frozen anchors or its own source, as above.

    Any item may carry "mask" (_edit_mask): the cell repaints only those boxes and keeps the source elsewhere."""
    section_s = _section_s_contract(record, spec)
    target = spec.get("target")
    jobs, files = _imported_images(record)
    reference = refpolicy.pipeline_of(getattr(record, "root", None)) == refpolicy.PIPELINE
    refs_fix = reference and target == SHEETS_TARGET
    if refs_fix and min_vram_gib(spec) < EDIT_BF16_FROM_GIB:
        # measured 15 Dec 2026: a reference-fix batch run with the transformer 4-bit (an L4) kept every pixel outside
        # its masks and came out grainy inside them on 18 of 18 candidates; a reference is frozen canon, so it is never
        # built for a GPU that would quantize the model (owner, 14 Dec 2026: editing runs bf16, never 8-bit or NF4)
        raise ValueError(f"a reference fix (target {SHEETS_TARGET!r}) runs the edit model in bf16 only: set "
                         f"\"min_vram_gib\": {EDIT_BF16_FROM_GIB} in the spec (a smaller GPU loads it 8-bit or 4-bit, "
                         "which came out grainy inside the mask; the notebook then stops on such a GPU before any "
                         "download)")
    if refs_fix:
        film_keys = _RefNames()
    elif reference:
        film_keys = _PlannedShots(record, target)
    else:
        film_keys = {CANDIDATE_SUFFIX.sub("", Path(name).stem) for (jid, name) in files
                     if jobs[jid] == ("stills", target)}
        if not film_keys:
            raise ValueError(f"{target!r} has no imported stills to edit")
    retouched = _live_still_retouches(record, jobs)

    def recorded(key, what, ref, film=None):
        if not isinstance(ref, dict):
            raise ValueError(f"edit {key!r}: {what} must be {{job, file}}, not {ref!r}")
        job, name = ref.get("job"), ref.get("file")
        if job not in jobs or (film is not None and jobs[job][1] != film):
            raise ValueError(f"edit {key!r}: {what} job {job!r} is not an imported stills, retouch, "
                             f"touchup or edit job{' of ' + film if film else ''}")
        if not isinstance(name, str) or Path(name).name != name or ((job, name) not in files
                                                                     and (job, name) not in retouched):
            raise ValueError(f"edit {key!r}: {what} {name!r} is not a recorded image of {job} "
                             "(review --mask files never count)")
        path, digest_rec = files[(job, name)] if (job, name) in files else retouched[(job, name)][:2]
        data = path.read_bytes() if path.is_file() else b""
        digest = hashlib.sha256(data).hexdigest()
        if digest != digest_rec:
            raise ValueError(f"edit {key!r}: {what} {job}/{name} sha256 {digest[:12]} differs from the "
                             f"record's {digest_rec[:12]}; the image changed since import")
        return job, name, data, digest

    def frozen(key, what, ref, section):
        """A reference-v1 {"ref": name}: the frozen pick, recorded and unchanged since it was frozen."""
        from . import refsheets
        name = ref.get("ref")
        try:
            if refsheets.section(name) != section:
                raise refsheets.RefStop(f"{name!r} is not one of the {section}")
            entry = refsheets.load(record.root)[section].get(name)
        except refsheets.RefStop as e:
            raise ValueError(f"edit {key!r}: {what} {e}") from None
        if not isinstance(entry, dict):
            raise ValueError(f"edit {key!r}: {what} {name} is not frozen in refs/refs.json (refpipe-freeze)")
        job, fname, data, digest = recorded(key, what, {"job": entry.get("job"), "file": entry.get("file")})
        if digest != entry.get("sha256"):
            raise ValueError(f"edit {key!r}: {what} {name} ({job}/{fname}) sha256 {digest[:12]} differs from the "
                             f"frozen {str(entry.get('sha256'))[:12]}; it changed since it was frozen")
        return name, job, fname, data, digest

    def is_ref(raw):
        return reference and isinstance(raw, dict) and set(raw) == {"ref"}

    items, members, seen = [], {}, set()
    for s in spec.get("items") or []:
        key = s.get("key") if isinstance(s, dict) else None
        if not isinstance(key, str) or CANDIDATE_SUFFIX.search(key) or key.endswith("--mask"):
            raise ValueError(f"edit key {key!r} must be a still key (no --cN or --mask)")
        identity = (key, s["variant"]) if section_s else key
        if identity in seen:
            raise ValueError(f"edit key {key!r} appears twice; one item per still/variant")
        seen.add(identity)
        if key not in film_keys:
            raise ValueError(f"edit key {key!r} is not a still of {target}")
        source_ref = {}
        if refs_fix and (not isinstance(s.get("source"), dict) or "ref" in s["source"]
                         or jobs.get(s["source"].get("job"), ("",))[0] not in REFS_FIX_KINDS):
            raise ValueError(f"edit {key!r}: a reference fix starts from a recorded candidate {{job, file}} of an "
                             f"imported {', '.join(REFS_FIX_KINDS)} job of {target} (a frozen reference is replaced "
                             "by a new pick, never edited)")
        if section_s and s["variant"] == "neighbour":
            from PIL import Image
            d = s["source"]["derivative"]
            required = {"parent_ref", "parent_sha256", "box", "rgb_sha256", "path", "sha256"}
            if not isinstance(d, dict) or set(d) != required or d.get("parent_ref") != "anchor-neighbours-default":
                raise ValueError("section_s derivative needs verified frozen-parent lineage")
            _, job, name, parent, parent_sha = frozen(key, "derivative parent", {"ref": d["parent_ref"]}, "anchors")
            if parent_sha != d["parent_sha256"]:
                raise ValueError("section_s derivative parent sha256 mismatch")
            box = d["box"]
            if not isinstance(box, list) or len(box) != 4 or any(type(v) is not int for v in box):
                raise ValueError("section_s derivative box must contain four integers")
            with Image.open(io.BytesIO(parent)) as im:
                if not (0 <= box[0] < box[2] <= im.width and 0 <= box[1] < box[3] <= im.height):
                    raise ValueError("section_s derivative box outside frozen parent")
                crop = im.convert("RGB").crop(tuple(box))
            if hashlib.sha256(crop.tobytes()).hexdigest() != d["rgb_sha256"]:
                raise ValueError("section_s derivative decoded-pixel hash mismatch")
            rel = d["path"]
            if not isinstance(rel, str) or Path(rel).is_absolute() or ".." in Path(rel).parts:
                raise ValueError("section_s derivative path must be inside the title root")
            path = (record.root / rel).resolve()
            if not path.is_relative_to(record.root.resolve()) or not path.is_file():
                raise ValueError("section_s derivative path is not a file inside the title root")
            data = path.read_bytes()
            digest = hashlib.sha256(data).hexdigest()
            if digest != d["sha256"]:
                raise ValueError("section_s derivative file sha256 mismatch")
            with Image.open(io.BytesIO(data)) as child:
                if child.format != "PNG" or child.mode != "RGB" or child.size != crop.size or child.tobytes() != crop.tobytes():
                    raise ValueError("section_s derivative is not the exact RGB frozen-parent crop")
            name = "section-s-neighbour.png"
            source_ref = {"source_derivative": dict(d)}
        elif is_ref(s.get("source")):   # reference-v1: the frozen location plate is the picture to compose on
            plate, job, name, data, digest = frozen(key, "source", s["source"], "plates")
            source_ref = {"source_ref": plate}
        else:
            job, name, data, digest = recorded(key, "source", s.get("source"), film=target)
            own = retouched[(job, name)][2] if (job, name) in retouched and (job, name) not in files \
                else CANDIDATE_SUFFIX.sub("", Path(name).stem)
            if own != key:
                raise ValueError(f"edit {key!r}: source {name!r} is another still's file")
        canvas = _edit_canvas(key, s["canvas"]) if s.get("canvas") is not None else None
        mask = None
        if s.get("mask") is not None:
            if canvas:
                raise ValueError(f"edit {key!r}: \"mask\" and \"canvas\" do not go together (an outpaint repaints "
                                 "the bands; a masked edit repaints boxes of the source)")
            from PIL import Image
            with Image.open(io.BytesIO(data)) as im:
                if im.format != "PNG" or im.mode != "RGB":   # refuse before the GPU runs what the import check would
                    raise ValueError(f"edit {key!r}: a masked edit needs an 8-bit RGB PNG source (this one is "
                                     f"{im.format} {im.mode}); the cell writes RGB PNG and the import check compares "
                                     "the two files as decoded, so any other source could never pass")
                mask = _edit_mask(key, s["mask"], im.size)
        source = f"sources/{job}--{name}"
        members[source] = data
        raw_refs = s.get("refs") if s.get("refs") is not None else []
        if not isinstance(raw_refs, list) or len(raw_refs) > MAX_EDIT_REFS:
            raise ValueError(f"edit {key!r} refs must be a list of 0 to {MAX_EDIT_REFS} {{job, file}}")
        refs = []
        for r in raw_refs:
            anchor = {}
            if is_ref(r):   # reference-v1: a frozen character anchor sheet
                aname, rjob, rname, rdata, rdigest = frozen(key, "ref", r, "anchors")
                anchor = {"ref": aname}
            else:
                rjob, rname, rdata, rdigest = recorded(key, "ref", r)
                if reference and (rjob, rname) != (job, name):   # I3: no unfrozen picture as an anchor
                    raise ValueError(f"edit {key!r}: ref {rjob}/{rname} is neither a frozen reference "
                                     "({\"ref\": \"anchor-<name>-<state>\"}, refs/refs.json) nor this item's own "
                                     "source; a reference-v1 title takes its anchors only from the owner's frozen "
                                     "picks (refpipe-freeze)")
            member = f"refs/{rjob}--{rname}"
            members[member] = rdata
            refs.append({"member": member, "job": rjob, "file": rname, "sha256": rdigest, **anchor})
        instruction = _edit_text(key, "instruction", s.get("instruction"))
        clash = [w for w in STYLE_CONFLICTS if w in instruction.lower()]
        if clash:
            raise ValueError(f"edit instruction {key!r} asks for {clash[0]!r}, which conflicts with the "
                             "house style (references/visual-style.md); name the content to change")
        negative = _edit_text(key, "negative", s.get("negative", " "), allow_empty=True) or " "
        cfg = s.get("true_cfg_scale", EDIT_DEFAULT_CFG)
        lo, hi = EDIT_CFG_RANGE
        if isinstance(cfg, bool) or not isinstance(cfg, (int, float)) or not lo <= cfg <= hi:
            raise ValueError(f"edit {key!r} true_cfg_scale must be a number from {lo} to {hi}, not {cfg!r}")
        seed = s.get("seed")
        if isinstance(seed, bool) or not isinstance(seed, int) or seed < 0:
            raise ValueError(f"edit {key!r} seed must be a non-negative integer, not {seed!r}")
        n, steps = _candidates(s, "edit"), _edit_steps(s)
        keep = "" if section_s else EDIT_OUTPAINT_KEEP if canvas else EDIT_COMPOSE_KEEP if source_ref else EDIT_KEEP
        extra = {"canvas": {**canvas, "feather_px": EDIT_CANVAS_FEATHER_PX, "overlap_px": EDIT_CANVAS_OVERLAP_PX,
                            "blur_px": EDIT_CANVAS_BLUR_PX, "strength": EDIT_CANVAS_STRENGTH,
                            "trim": dict(EDIT_CANVAS_TRIM)}} if canvas else {}
        if mask:
            extra = {"mask": {**mask, "strength": EDIT_MASK_STRENGTH}}
        variant = {"variant": s["variant"], "native_size": dict(s["native_size"]),
                   "instruction_sha256": hashlib.sha256(instruction.encode("utf-8")).hexdigest(),
                   "keep_clause": ""} if section_s else {}
        output_key = f"{key}--v-{s['variant']}" if section_s else key
        items += [{"key": f"{output_key}--c{c}", "base": key, "candidate": c, "seed": seed + c - 1, **variant,
                   "source": source, "source_job": job, "source_file": name, "source_sha256": digest, **source_ref,
                   "refs": refs, "instruction": instruction if section_s else instruction + " " + keep, "negative": negative,
                   "steps": steps, "true_cfg_scale": float(cfg), **extra} for c in range(1, n + 1)]
    if not items:
        raise ValueError("no stills to edit")
    return items, members


def _sheets_items(record, spec: dict) -> list:
    """Validate a sheets spec; returns the job items, one per candidate image (<key>--c<N>).

    {"target": "refs", "min_vram_gib": 70, "items": [{"key": "anchor-<name>-<state>" | "plate-<location>-<tod>",
    "prompt", "negative", "seed", "candidates": 3, "width": 1328, "height": 1328}]}. Qwen-Image has a real negative
    prompt (true CFG), so the positive-only wording rule of FLUX stills does not apply; another look is refused. The
    house style is added as for stills; the confirmed style pack's prefix goes on plates only (a character sheet is
    a figure on a plain ground), and a plate's prompt ends with SHEETS_PLATE_CLAUSE."""
    if spec.get("target") != SHEETS_TARGET:
        raise ValueError(f"a sheets job's target is {SHEETS_TARGET!r} (the title's reference sheets and plates), "
                         f"not {spec.get('target')!r}")
    if min_vram_gib(spec) < SHEETS_MIN_VRAM_GIB:
        raise ValueError(f"a sheets job needs min_vram_gib {SHEETS_MIN_VRAM_GIB} or more (Qwen-Image runs bf16 on an "
                         f"80 GB GPU; there is no quantized path), not {min_vram_gib(spec)}")
    if gpu_fallback("sheets", spec) != "none":
        raise ValueError("a sheets job has no L4 fallback (bf16 only): gpu_fallback must be \"none\"")
    pack = _confirmed_pack(record)
    items, seen = [], set()
    for s in spec.get("items") or []:
        key = s.get("key") if isinstance(s, dict) else None
        if not isinstance(key, str) or not SHEETS_KEY.fullmatch(key):
            raise ValueError(f"sheets key {key!r} must be anchor-<name>-<state> or plate-<location>-<tod> "
                             "(lowercase letters, digits and hyphens; no --cN)")
        if key in seen:
            raise ValueError(f"sheets key {key!r} appears twice; one item per sheet or plate")
        seen.add(key)
        prompt = s.get("prompt")
        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError(f"sheets item {key!r} needs a non-empty prompt")
        clash = [w for w in STYLE_CONFLICTS if w in prompt.lower()]
        if clash:
            raise ValueError(f"sheets prompt {key!r} asks for {clash[0]!r}, which conflicts with the house style "
                             "(references/visual-style.md); describe the content only")
        negative = s.get("negative", " ")
        if not isinstance(negative, str) or len(negative) > MAX_INSTRUCTION:
            raise ValueError(f"sheets item {key!r} negative must be a text of at most {MAX_INSTRUCTION} characters")
        seed = s.get("seed")
        if isinstance(seed, bool) or not isinstance(seed, int) or seed < 0:
            raise ValueError(f"sheets item {key!r} seed must be a non-negative integer, not {seed!r}")
        n = _candidates({"candidates": SHEETS_CANDIDATES, **s}, "sheets")
        if n != SHEETS_CANDIDATES:
            raise ValueError(f"sheets item {key!r} candidates must be {SHEETS_CANDIDATES} (reference-v1: three "
                             f"candidates per sheet and plate), not {n}")
        size = (s.get("width", SHEETS_SIZES[0][0]), s.get("height", SHEETS_SIZES[0][1]))
        if size not in SHEETS_SIZES:
            raise ValueError(f"sheets item {key!r} size {size[0]}x{size[1]} is not a Qwen-Image size: "
                             + ", ".join(f"{w}x{h}" for w, h in SHEETS_SIZES))
        text = prompt.strip() + " " + HOUSE_STYLE
        # A character sheet is a figure on a plain ground: the pack prefix names scene content ("archival maps ...
        # ledgers, flags") that Qwen-Image paints around the figure as a lettered collage (Bharat, 15 Dec 2026), so
        # only a plate, which is a scene, carries it.
        if pack and key.startswith("plate-"):
            text = pack["prefix"] + " " + text
        if key.startswith("plate-"):
            text += " " + SHEETS_PLATE_CLAUSE
        items += [{"key": f"{key}--c{c}", "base": key, "candidate": c, "prompt": text,
                   "negative": negative.strip() or " ", "seed": seed + c - 1, "width": size[0], "height": size[1]}
                  for c in range(1, n + 1)]
    if not items:
        raise ValueError("no sheets or plates requested")
    return items


def film_min_vram(spec: dict) -> int:
    """The GPU memory a film_clips job needs: the spec's min_vram_gib, never below the Wan floor."""
    return max(min_vram_gib(spec), FILM_MIN_VRAM_GIB)


def film_depth_stills(spec: dict) -> dict:
    """The job's depth-only stills, {name: {"path", "sha256"?}}: the picked stills of a scene's glide shots, named
    <scene>-<n>.png, whose depth maps the glide needs (C1). The spec lists them as names inside art_dir, or (as
    `job film_clips` fills them in from the scene's picks) as {name: {"path", "sha256"}}."""
    raw = spec.get("depth_stills")
    if raw is None:
        return {}
    if isinstance(raw, list):
        art = spec.get("art_dir")
        if raw and not art:
            raise ValueError("film_clips depth_stills named by file need art_dir (the folder holding them)")
        raw = {n: {"path": str(Path(art) / n)} if isinstance(n, str) else n for n in raw}
    if not isinstance(raw, dict):
        raise ValueError("film_clips depth_stills must be a list of <scene>-<n>.png names inside art_dir")
    out = {}
    for name, row in raw.items():
        if not isinstance(name, str) or not _DEPTH_STILL.fullmatch(name) or not isinstance(row, dict):
            raise ValueError(f"film_clips depth still {name!r} must be named <scene>-<n>.png (the glide shot's key)")
        path = Path(row.get("path", ""))
        if not path.is_file():
            raise ValueError(f"film_clips depth still {name!r} is not a file: {path}")
        sha = row.get("sha256")
        if sha is not None and hashlib.sha256(path.read_bytes()).hexdigest() != sha:
            raise ValueError(f"film_clips depth still {name!r} ({path}) changed since it was picked")
        out[name] = {"path": str(path), **({"sha256": sha} if sha else {})}
    return out


def _film_items(spec: dict) -> list:
    """Validate and normalise a film_clips spec's items (the shot plan's Wan beats)."""
    items = spec.get("items")
    if items is None and spec.get("depth_stills"):
        items = []   # a depth-only job: the glide stills of a scene with no Wan shot left to make
    if not isinstance(items, list) or (not items and not spec.get("depth_stills")):
        raise ValueError("a film_clips job needs at least one item (or depth_stills only)")
    out, seen = [], set()
    for n, s in enumerate(items):
        if not isinstance(s, dict):
            raise ValueError(f"film_clips item {n} must be an object")
        key = s.get("key")
        if not isinstance(key, str) or not _SAFE.fullmatch(key):
            raise ValueError(f"film_clips item {n} key must be lowercase letters, digits and hyphens, "
                             f"not {key!r}")
        if key.startswith("sfx-"):
            raise ValueError(f"film_clips key {key!r} must not start with \"sfx-\" (that prefix names the "
                             "fetched sound files)")
        if key in seen:
            raise ValueError(f"film_clips key {key!r} is used twice")
        res = (s.get("width"), s.get("height"))
        if res not in FILM_RES:
            raise ValueError(f"film_clips item {key!r} must be 1280x704 or 896x512 (the shot plan's "
                             f"wan_res), not {res[0]!r}x{res[1]!r}")
        seed = s.get("seed")
        if isinstance(seed, bool) or not isinstance(seed, int):
            raise ValueError(f"film_clips item {key!r} needs an integer seed")
        shot = s.get("shot")
        if shot is not None and (isinstance(shot, bool) or not isinstance(shot, int) or shot < 1):
            raise ValueError(f"film_clips item {key!r} shot must be a shot number of the plan (1, 2, ...)")
        cont, image = s.get("continue_from"), s.get("image")
        if cont is not None and cont not in seen:
            raise ValueError(f"film_clips item {key!r} continue_from {cont!r} must name an earlier item "
                             "of this job")
        if image is None and cont is None:
            raise ValueError(f"film_clips item {key!r} needs an image (or continue_from)")
        if image is not None and (not isinstance(image, str) or image != Path(image).name
                                  or not image.lower().endswith(".png")):
            raise ValueError(f"film_clips item {key!r} image must be a .png file name inside art_dir, "
                             f"not {image!r}")
        prompt = s.get("prompt")
        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError(f"film_clips item {key!r} needs a non-empty prompt")
        seen.add(key)
        out.append({"key": key, "image": image, "width": res[0], "height": res[1], "seed": seed,
                    "prompt": prompt.strip(), "continue_from": cont,
                    **({"shot": shot} if shot is not None else {})})
    return out


def _film_sfx(spec: dict) -> dict:
    """The optional sound fetch: {"sfx": {"<name>": "<search words>"}} (lowercase name; a Commons search)."""
    sfx = spec.get("sfx")
    if sfx is None:
        return {}
    if not isinstance(sfx, dict) or not sfx:
        raise ValueError("film_clips sfx must be an object {\"<name>\": \"<search words>\"} "
                         "(omit it for no sound fetch)")
    out = {}
    for name, query in sfx.items():
        if not isinstance(name, str) or not _SFX_NAME.fullmatch(name):
            raise ValueError(f"film_clips sfx name {name!r} must be lowercase letters, digits and hyphens")
        if not isinstance(query, str) or not query.strip() or len(query) > 120:
            raise ValueError(f"film_clips sfx {name!r} needs search words (1-120 characters)")
        out[name] = query.strip()
    return out


def _chains(items: list) -> list:
    """The items grouped into continue_from chains, each in order (the take first)."""
    by_key = {i["key"]: i for i in items}
    kids = {}
    for i in items:
        if i.get("continue_from"):
            kids.setdefault(i["continue_from"], []).append(i["key"])
    out = []

    def walk(key, chain):
        chain = chain + [by_key[key]]
        if key not in kids:
            out.append(chain)
        for k in kids.get(key, []):
            walk(k, chain)
    for i in items:
        if not i.get("continue_from"):
            walk(i["key"], [])
    return out


def _scenes_payload(spec: dict) -> dict:
    """A film-wide stills or film_clips job lists every scene it binds, {"scenes": [...]} (and no "scene")."""
    scenes = spec.get("scenes")
    if scenes is None:
        return {}
    if spec.get("scene") or not isinstance(scenes, list) or not scenes or len(set(scenes)) != len(scenes) \
            or not all(isinstance(x, str) and _SAFE.fullmatch(x) for x in scenes):
        raise ValueError("a film-wide job's \"scenes\" is a list of distinct scene ids (and the spec has no \"scene\")")
    return {"scenes": list(scenes)}


def check_film_plan(spec: dict, plan: dict, covered=()) -> None:
    """A spec that declares "scene" is bound to that scene's approved shot plan: every item names (shot)
    a motion == "wan" shot at that shot's wan_res, every take's continue_from chain covers the shot's render
    length (its span plus its transition halves, shotplan.render_frames; I3: never a frozen last frame), and every
    wan shot has at least one item here or in another active film_clips job of the scene (`covered`: their shot
    numbers; several takes of a shot are allowed). Raises ValueError otherwise."""
    from . import shotplan
    wan = {s["n"]: s for s in plan["shots"] if s["motion"] == "wan"}   # never a `hosted` or `sketch` shot: imported, not generated
    need = shotplan.render_frames(plan["shots"])
    taken = set()
    items = _film_items(spec)
    for item in items:
        n = item.get("shot")
        if n is None:
            raise ValueError(f"film_clips item {item['key']!r} needs \"shot\": the number of a wan shot of "
                             f"scene {plan['scene_id']} (wan shots: {', '.join(map(str, sorted(wan))) or 'none'})")
        if n not in wan:
            raise ValueError(f"film_clips item {item['key']!r} names shot {n}, which is not a motion == "
                             f"\"wan\" shot of the approved plan of scene {plan['scene_id']} (wan shots: "
                             f"{', '.join(map(str, sorted(wan))) or 'none'})")
        want = wan[n]["wan_res"]
        if f"{item['width']}x{item['height']}" != want:
            raise ValueError(f"film_clips item {item['key']!r} is {item['width']}x{item['height']} but "
                             f"shot {n} of the approved plan is {want}")
        taken.add(n)
    for chain in _chains(items):
        n = chain[0].get("shot")
        if any(c.get("shot") != n for c in chain):
            raise ValueError(f"film_clips chain of {chain[0]['key']!r} mixes shots: a continuation continues its shot")
        have = shotplan.chain_frames(len(chain))
        if not shotplan.chain_covers(len(chain), need[n]):
            raise ValueError(f"shot {n} of scene {plan['scene_id']} renders {need[n]} frames ({need[n] / FILM_FPS:.2f} s "
                             f"with its transition halves) plus a {shotplan.CHAIN_MARGIN}-frame margin, but the take "
                             f"ending {chain[-1]['key']!r} chains {len(chain)} clip(s) = {have} frames: add "
                             f"continuation item(s) (continue_from) up to "
                             f"{shotplan.clips_for(need[n])} clips, each with its own action")
    missing = sorted(set(wan) - taken - set(covered))
    if missing:
        raise ValueError(f"the approved plan of scene {plan['scene_id']} has wan shot(s) with no "
                         f"film_clips item: shot {', '.join(map(str, missing))}")


def _check_depth_model(spec: dict) -> None:
    for field in ("depth_repo", "depth_model"):
        value = spec.get(field)
        if value is not None and value != FILM_DEPTH_REPO:
            raise ValueError(f"film_clips depth must use {FILM_DEPTH_REPO!r} (Apache-2.0); the Base and "
                             f"Large depth models are non-commercial, not {value!r}")


def _film_files(spec: dict, items: list) -> dict:
    art = spec.get("art_dir")
    names = sorted({i["image"] for i in items if i["image"]})
    if names and not art:
        raise ValueError("a film_clips spec needs art_dir (the folder holding the item images)")
    files = {}
    for name in names:
        path = Path(art) / name
        if not path.is_file():
            raise ValueError(f"film_clips image {name!r} is not in art_dir {art}")
        files[name] = path.read_bytes()
    for name, row in film_depth_stills(spec).items():
        data = Path(row["path"]).read_bytes()
        if name in files and files[name] != data:
            raise ValueError(f"film_clips depth still {name!r} has the name of a different item image")
        files[name] = data
    return files


def _film_seconds(compute: dict, rates: dict) -> float:
    return gpu_seconds(compute, rates)   # the PREFERRED GPU's run: an A100 job is packed for the A100


def split_film_spec(spec: dict, rates: dict) -> list:
    """The spec as one or more film_clips specs, each forecast within one Colab session (FILM_SESSION_S): items
    stay with their continue_from chain, packed in order; the depth stills and the sound fetch ride in the first
    job. Raises ValueError when one chain alone does not fit a session."""
    items = _film_items(spec)
    chains = _chains(items)
    depth = film_depth_stills(spec)

    def part(chs, first):
        sub = {k: v for k, v in spec.items() if k not in ("items", "depth_stills", "sfx", "job_id", "compute")}
        sub["items"] = [dict(i, **({} if i.get("continue_from") else {"continue_from": None})) for c in chs for i in c]
        seen, uniq = set(), []
        for i in sub["items"]:      # a chain shared by two takes lists its head once
            if i["key"] not in seen:
                seen.add(i["key"])
                uniq.append(i)
        sub["items"] = uniq
        if first:
            if depth:
                sub["depth_stills"] = depth
            if spec.get("sfx"):
                sub["sfx"] = spec["sfx"]
        return sub

    def secs(sub):
        return _film_seconds(derive_compute("film_clips", sub, rates, job_items("film_clips", sub)), rates)
    if not chains:
        return [part([], True)]
    families = {}
    for ch in chains:    # takes that share a head stay in one job (a continuation needs its head's last frame)
        families.setdefault(ch[0]["key"], []).append(ch)
    out, cur = [], []
    for fam in families.values():
        ch = [i for c in fam for i in c]
        if secs(part([ch], not out and not cur)) > FILM_SESSION_S:
            raise ValueError(f"the take(s) from {ch[0]['key']!r} ({len(ch)} clip(s)) alone need more than one "
                             f"Colab session ({FILM_SESSION_S} s): use the A100 (min_vram_gib 30, \"gpu_fallback\": \"none\") or 896x512")
        if cur and secs(part(cur + [ch], not out)) > FILM_SESSION_S:
            out.append(part(cur, not out))
            cur = []
        cur.append(ch)
    out.append(part(cur, not out))
    return out


def _stills_anchor(spec: dict, item: dict, files: dict):
    """A stills item's optional "anchor": the character's anchor still, a .png inside the spec's art_dir.
    It rides in inputs.zip as anchors/<name> and the gate compares the item's still (CLIP similarity) to it."""
    name = item.get("anchor")
    if name is None:
        return None
    if not isinstance(name, str) or name != Path(name).name or not name.lower().endswith(".png"):
        raise ValueError(f"stills item {item.get('key')!r} anchor must be a .png file name inside art_dir, "
                         f"not {name!r}")
    art = spec.get("art_dir")
    if not art:
        raise ValueError(f"stills item {item.get('key')!r} has an anchor, so the spec needs art_dir "
                         "(the folder holding the anchor stills)")
    path = Path(art) / name
    if not path.is_file():
        raise ValueError(f"stills item {item.get('key')!r} anchor {name!r} is not in art_dir {art}")
    files["anchors/" + name] = path.read_bytes()
    return "anchors/" + name


def _period_check(record, spec: dict) -> dict:
    """Refuse a stills job whose world bible or prompts hold a period-wrong term (periodcheck) unless
    picks/gate-overrides.json has "period:<term>": "<reason>". Returns what the manifest records."""
    lexicon = periodcheck.load_lexicon()
    bible_path = record.root / "specs" / "world-bible.json"
    bible = json.loads(bible_path.read_text(encoding="utf-8")) if bible_path.is_file() else {}
    period = periodcheck.period_of(bible, lexicon)
    texts = periodcheck.bible_texts(bible, lexicon)
    texts.update({f"prompt:{s['key']}": s["prompt"] for s in spec["items"]})
    findings = periodcheck.check(texts, lexicon, period)
    open_ = periodcheck.refuse_unless_overridden(findings, record.root)
    if open_:
        raise ValueError(f"period check ({period}) found {len(open_)} period-wrong term(s); fix the world bible "
                         f"or the prompt, or record why one stands as \"period:<term>\": \"<reason>\" in "
                         f"picks/gate-overrides.json:\n{periodcheck.describe(open_)}")
    return {"period": period, "sha256": periodcheck.lexicon_sha256(lexicon, period),
            "bible": "specs/world-bible.json" if bible_path.is_file() else None,   # None: prompts only
            "overridden": sorted({f["term"] for f in findings} - {f["term"] for f in open_})}


def _at_items(compute: dict, k: int, rates: dict) -> dict:
    """The compute block of a k-item chunk of the job: a stills chunk's gate seconds follow its own item count."""
    out = {**compute, "items": k}
    if "gate_s" in compute:
        rate = rates.get(compute["kind"]) or {}
        out["gate_s"] = rate.get("gate_setup_s", GATE_SETUP_S) + rate.get("gate_s_per_still", GATE_PER_STILL_S) * k
    return out


def narration_chunks(units: list, compute: dict, rates: dict) -> list:
    """(units, items) of each chunk of a narration job. Chunks always end on a unit boundary: with
    one item per unit this is chunk_sizes exactly; a multi-voice job (several generations in some
    units) packs whole units, in order, up to the most items one chunk can hold."""
    counts = [len(u.get("segments") or [None]) for u in units]
    if all(c == 1 for c in counts):
        return [(k, k) for k in chunk_sizes(compute, rates)]
    if forecast_seconds(compute, rates) <= MAX_CHUNK_SECONDS:
        return [(len(units), sum(counts))]

    def fits(k):
        return forecast_seconds(_at_items(compute, k, rates), rates) <= MAX_CHUNK_SECONDS

    per = 0
    while per < compute["items"] and fits(per + 1):
        per += 1
    out, n, items = [], 0, 0
    for c in counts:
        if c > per:
            raise ValueError(f"one narration unit of {c} segments alone is forecast over "
                             f"{MAX_CHUNK_SECONDS} s; it cannot be cut into session-length chunks")
        if items + c > per:
            out.append((n, items))
            n, items = 0, 0
        n, items = n + 1, items + c
    out.append((n, items))
    return out


def chunk_sizes(compute: dict, rates: dict) -> list:
    """Item counts of the consecutive chunks a job is cut into: [items] when its forecast is at most
    MAX_CHUNK_SECONDS (or the kind is not chunked), else the fewest chunks, as even as possible, each
    forecast (same formula, its own decode_s/export_s overhead) at most MAX_CHUNK_SECONDS."""
    items = compute["items"]
    if compute["kind"] not in CHUNKED_KINDS or forecast_seconds(compute, rates) <= MAX_CHUNK_SECONDS:
        return [items]

    def fits(k):
        return forecast_seconds(_at_items(compute, k, rates), rates) <= MAX_CHUNK_SECONDS

    per = 0
    while per < items and fits(per + 1):
        per += 1
    if per == 0:
        raise ValueError(f"one {compute['kind']} item alone is forecast over {MAX_CHUNK_SECONDS} s; "
                         "it cannot be cut into session-length chunks")
    n = -(-items // per)
    base, extra = divmod(items, n)
    return [base + 1] * extra + [base] * (n - extra)


def chunk_forecasts(compute: dict, rates: dict) -> list:
    """(items, forecast units) of each chunk; the caps are checked once against their sum."""
    return [(k, forecast({**compute, "items": k}, rates)) for k in chunk_sizes(compute, rates)]


def _plan(kind: str, record, spec: dict, rates: dict) -> dict:
    """Validate the spec; return everything needed to write, without touching disk."""
    # reference-v1 (references/model-policy.json): refused kinds and models stop before anything else is checked
    if kind == "edit" and isinstance(spec, dict) and spec.get("section_s") is not None:
        rows = spec.get("items")
        if not isinstance(rows, list) or len(rows) != 2 or not all(isinstance(row, dict) for row in rows):
            raise ValueError("section_s items must be exactly two objects")
    refpolicy.check_job(getattr(record, "root", None), kind, spec)
    compute = derive_compute(kind, spec, rates, job_items(kind, spec))
    if kind == "narration":
        _check_model(kind, spec, NARRATION_REPO)
        # prepared rows (the audition), else the scenes' voice units (with the cast, if any)
        units = [dict(u) for u in spec["units"]] if spec.get("units") is not None \
            else narration_units(spec)
        if not units:
            raise ValueError("no voice units")
        payload = {"units": units, "batch": _batch(spec)}
        if "variants" in (spec.get("audition") or {}):   # the storyteller preset audition
            variants = spec["audition"]["variants"]
            gens = [_generation(v["preset"]) for v in variants]
            if any(g != gens[0] for g in gens):
                raise ValueError("audition variants must share the control's pinned generation "
                                 "settings, so only the description differs")
            payload.update(generation=gens[0], audition={
                "variants": {v["name"]: v["preset_key"] for v in variants},
                "passages": sorted(spec["audition"]["passages"]),
                "film_narration": False})
        else:
            payload["generation"] = _generation(spec["preset"])
            if spec.get("style"):
                payload["voice_style"] = spec["style"]
            if spec.get("directions"):
                payload["directions"] = spec["directions"]
            if spec.get("cast"):  # multi-voice: who voices the story (single-voice jobs are unchanged)
                payload["cast"] = cast_mod.summary(spec["cast"])
            if spec.get("audition"):   # the Bengali casting audition (prepared rows)
                payload["audition"] = spec["audition"]
        return {"payload": payload,
                "repo": NARRATION_REPO,
                "revision": NARRATION_REVISION, "steps": 1, "compute": compute}
    if kind == "stills":
        _check_model(kind, spec, STILLS_REPO)
        items, files = [], {}
        pack = _confirmed_pack(record)      # None for a title with no style pack proposal: the prompts are as before
        for s in spec["items"]:
            clash = [w for w in STYLE_CONFLICTS if w in s["prompt"].lower()]
            if clash:
                raise ValueError(f"stills prompt {s['key']!r} asks for {clash[0]!r}, which conflicts with "
                                 f"the house style (references/visual-style.md); describe the content only")
            if CANDIDATE_SUFFIX.search(str(s["key"])):
                raise ValueError(f"stills key {s['key']!r} ends like a candidate file (--cN); "
                                 "use candidates instead")
            prompt = s["prompt"].rstrip() + " " + HOUSE_STYLE
            if pack:     # the owner's confirmed pack: prefix, then the content, then the house style
                prompt = pack["prefix"] + " " + prompt
            tokens = estimate_t5_tokens(prompt)  # look_first reorders the same tokens
            if tokens > T5_ESTIMATE_LIMIT:
                raise ValueError(f"stills prompt {s['key']!r} (with the house style) is about {tokens} tokens "
                                 f"by the calibrated estimate, over its limit of {T5_ESTIMATE_LIMIT} "
                                 f"(FLUX.1-schnell's T5 cuts at {T5_MAX}): the tail, usually the character "
                                 "lines, would be cut. Shorten the prompt (the house style alone is about "
                                 f"{estimate_t5_tokens(HOUSE_STYLE)} tokens)")
            negative = negative_words(prompt)
            if negative:
                raise ValueError(f"stills prompt {s['key']!r} uses the negative word {negative[0]!r}: "
                                 "FLUX.1-schnell has no negative prompt and draws what it names; "
                                 "describe what is there instead (e.g. 'bare forehead', 'clean-shaven')"
                                 " (references/visual-style.md, Prompt wording)")
            n, seed = _candidates(s), int(s["seed"])
            size = {"width": int(s.get("width", 1024)), "height": int(s.get("height", 1024))}
            anchor = _stills_anchor(spec, s, files)
            extra = {"anchor": anchor} if anchor else {}
            if n == 1 and not s.get("candidate_files"):   # candidate_files: a 1-candidate job still names <key>--c1,
                items.append({"key": s["key"], "prompt": prompt, "seed": seed, **size, **extra})   # so it is picked
                continue
            # one entry per candidate image, so EXPECTED, the deadline and the manifest see each file
            items += [{"key": f"{s['key']}--c{c}", "base": s["key"], "candidate": c,
                       "prompt": prompt, "seed": seed + c - 1, **size, **extra} for c in range(1, n + 1)]
        if not items:
            raise ValueError("no stills requested")
        period_check = _period_check(record, spec)
        return {"payload": {"items": items, **_scenes_payload(spec),
                            **({"style_pack": {k: pack[k] for k in ("id", "version", "sha256", "override_sha256") if k in pack}}
                               if pack else {})},
                "files": files, "repo": STILLS_REPO,
                "revision": "resolved-at-run-time", "steps": STILLS_STEPS, "compute": compute,
                "period_check": period_check}
    if kind == "music":
        _check_model(kind, spec, MUSIC_REPO)
        for t in spec["items"]:
            if t.get("role") not in (None, "drone", "solo", "phrase"):
                raise ValueError(f"music item {t.get('key')!r} role must be drone, solo or phrase (the cue's stem "
                                 f"families), not {t.get('role')!r}")
        items = [{"key": t["key"], "prompt": t["prompt"], "seed": int(t["seed"]),
                  "duration_s": float(t["duration_s"]),
                  "lyrics": t.get("lyrics", "[instrumental]"), **({"role": t["role"]} if t.get("role") else {})}
                 for t in spec["items"]]
        if not items:
            raise ValueError("no tracks requested")
        return {"payload": {"items": items, **({"scene": spec["scene"]} if spec.get("scene") else {})},
                "repo": MUSIC_REPO,
                "revision": "resolved-at-run-time", "steps": MUSIC_STEPS, "compute": compute}
    if kind == "retouch":
        _check_model(kind, spec, RETOUCH_REPO)
        _check_mask_model(spec)
        items, masks, sources = _retouch_items(record, spec)
        return {"payload": {"items": items, "masks": masks, "mask": dict(RETOUCH_MASK),
                            "mask_model": MASK_REPO, "target": spec["target"]},
                "files": sources, "repo": RETOUCH_REPO, "mask_repo": MASK_REPO,
                "revision": "resolved-at-run-time", "steps": RETOUCH_STEPS, "compute": compute,
                "licences": {"recorded": dict(MODEL_LICENCES), "allowlist": list(LICENCE_ALLOWLIST)}}
    if kind == "film_clips":
        _check_model(kind, spec, FILM_REPO)
        _check_depth_model(spec)
        items = _film_items(spec)
        sfx = _film_sfx(spec)
        files = _film_files(spec, items)
        depth = {n: hashlib.sha256(files[n]).hexdigest() for n in film_depth_stills(spec)}
        return {"payload": {"items": items, "negative_prompt": FILM_NEGATIVE, "steps": FILM_STEPS,
                            "guidance": FILM_GUIDANCE, "frames": FILM_FRAMES, "fps": FILM_FPS,
                            "depth_model": FILM_DEPTH_REPO, **({"sfx": sfx} if sfx else {}),
                            **({"depth_stills": depth} if depth else {}),
                            **({"scene": spec["scene"]} if spec.get("scene") else {}), **_scenes_payload(spec)},
                "files": files, "repo": FILM_REPO, "revision": "resolved-at-run-time",
                "steps": FILM_STEPS, "compute": compute, "diffusers": FILM_DIFFUSERS,
                "clip_s": {"hd": rates[kind]["clip_s_hd_a100" if compute["gpu"] == "a100" else "clip_s_hd"],
                           "sd": rates[kind]["clip_s_sd"]},
                "licences": {"recorded": dict(FILM_LICENCES), "allowlist": list(FILM_LICENCE_ALLOWLIST)}}
    if kind == "sfx":
        return {"payload": {"sfx": _film_sfx(spec), **({"scene": spec["scene"]} if spec.get("scene") else {})},
                "repo": SFX_SOURCE, "revision": "none", "steps": 1, "compute": compute,
                "licences": {"recorded": {}, "allowlist": ["CC0", "public domain by the author's own release"]}}
    if kind == "sheets":
        _check_model(kind, spec, SHEETS_REPO)
        items = _sheets_items(record, spec)
        basis = rate_basis(rates, kind)
        extra = {"rate_basis": basis} if basis else {}
        pack = _confirmed_pack(record)   # the plates' prefix; recorded only when the title overrides it
        over = ({"style_pack": {k: pack[k] for k in ("id", "version", "sha256", "override_sha256")}}
                if pack and "override_sha256" in pack else {})
        return {"payload": {"items": items, "target": SHEETS_TARGET, "pipeline": SHEETS_PIPELINE,
                            "steps": SHEETS_STEPS, "true_cfg_scale": SHEETS_CFG, **extra, **over}, **extra,
                "repo": SHEETS_REPO, "revision": "resolved-at-run-time", "steps": SHEETS_STEPS,
                "compute": compute, "diffusers": SHEETS_DIFFUSERS,
                "licences": {"recorded": dict(SHEETS_LICENCES), "allowlist": list(SHEETS_LICENCE_ALLOWLIST)}}
    if kind == "edit":
        _check_model(kind, spec, EDIT_REPO)
        section_s = _section_s_contract(record, spec)
        if section_s:
            _cell_source(_TEMPLATES / "edit_cell.py.txt", section_s=True)  # validate source/AST before reserving
        if section_s and (rates.get("edit", {}).get("native_size") != {"width": 1328, "height": 1328}
                          or rates.get("edit", {}).get("model_revision") != section_s["revision"]):
            raise ValueError("section_s forecast rate must explicitly bind native1328 and model revision")
        items, members = _edit_items(record, spec)
        pilot = spec.get("pilot") if isinstance(spec.get("pilot"), dict) else {}
        placement = edit_placement(spec)   # in job.json only when it is not the default: older jobs build unchanged
        release_check = edit_release_check(spec)   # likewise: only a job that asks for the in-job release check
        return {"payload": {"items": items, "target": spec["target"], "pipeline": EDIT_PIPELINE,
                            **({"section_s": section_s} if section_s else {}),
                            **({"placement": placement} if placement != EDIT_PLACEMENTS[0] else {}),
                            **({"release_check": release_check} if release_check else {}),
                            **({"pilot": pilot["job"]} if pilot.get("job") else {})},   # lesson 2: the batch's pilot
                "files": members, "repo": EDIT_REPO, "revision": section_s["revision"] if section_s else "resolved-at-run-time",
                "steps": compute["steps"], "compute": compute, "diffusers": EDIT_DIFFUSERS,
                "licences": {"recorded": dict(EDIT_LICENCES), "allowlist": list(EDIT_LICENCE_ALLOWLIST)}}
    raise ValueError(f"unknown job kind: {kind!r}")


def art_images(spec: dict) -> dict:
    """image basename -> its file. art_dir is one folder, a list of folders (the chunk folders
    of a chunked stills job: each shot's image is taken from the one folder that holds it), or a
    map image name -> file (the stills the per-key rule uses when a newer stills job replaced some
    keys, so one name can be in two folders)."""
    dirs = spec.get("art_dir")
    if isinstance(dirs, dict):
        out = {}
        for shot in spec.get("shots") or []:
            name = shot.get("image")
            if not isinstance(name, str) or not name or Path(name).name != name:
                raise ValueError(f"shot {shot.get('id')!r}: image must be a file name in art_dir")
            f = dirs.get(name)
            if not isinstance(f, (str, Path)) or Path(f).name != name or not Path(f).is_file():
                raise ValueError(f"shot {shot.get('id')!r}: art_dir maps no existing file named {name}")
            out[name] = Path(f)
        return out
    dirs = [dirs] if isinstance(dirs, (str, Path)) else dirs
    if not isinstance(dirs, list) or not dirs or not all(isinstance(d, (str, Path)) for d in dirs):
        raise ValueError("reel_clips spec art_dir must be a folder or a list of folders")
    out = {}
    for shot in spec.get("shots") or []:
        name = shot.get("image")
        if not isinstance(name, str) or not name or Path(name).name != name:
            raise ValueError(f"shot {shot.get('id')!r}: image must be a file name inside art_dir")
        hits = [Path(d) / name for d in dirs if (Path(d) / name).is_file()]
        if len(hits) != 1:
            raise ValueError(f"shot {shot.get('id')!r}: {name} is in {len(hits)} of the art_dir "
                             "folders; it must be in exactly one")
        out[name] = hits[0]
    return out


def _reel_job(spec: dict, job_id: str, seconds: float, rate: dict) -> dict:
    """One Wan batch: its wall is bound to the forecast and it must be one the owner can
    authorize under batch.py (wall <= 2700 s; 2 x rate x wall / 3600 <= approved CU <= 5)."""
    batch = _load_wan_batch()
    shape = batch.w.PROFILES[REEL_PROFILE]
    if "wall_seconds" in spec:
        raise ValueError("wall_seconds is derived from the forecast; remove it from the clips spec")
    n, clip_s, uph = len(spec["shots"]), rate["clip_s"], rate["units_per_hour"]
    fit = max(1, min(MAX_CLIPS_PER_BATCH, int(batch.MAX_WALL_SECONDS // clip_s)))
    if n > fit or n * clip_s > batch.MAX_WALL_SECONDS:
        raise ValueError(f"{n} clips need about {n * clip_s:.0f} s at the measured {clip_s:g} s per "
                         f"clip, but one Wan job's wall is {batch.MAX_WALL_SECONDS} s: put at most "
                         f"{fit} shots in each reel_clips batch")
    wall = int(min(batch.MAX_WALL_SECONDS, math.ceil(seconds)))
    need = 2 * uph * wall / 3600
    if need > MAX_APPROVED_UNITS or seconds / 3600 * uph > MAX_APPROVED_UNITS:
        raise ValueError(f"the owner's Wan authority would have to approve {need:.2f} CU "
                         f"(2 x {uph:g} CU/h x {wall} s), over the Wan worker's "
                         f"{MAX_APPROVED_UNITS:g} CU per-batch limit; use fewer shots per batch")
    images = art_images(spec)
    evidence = spec.get("prior_attempt_evidence")
    if not isinstance(evidence, dict) or not evidence:
        raise ValueError("reel_clips spec needs prior_attempt_evidence (a non-empty dict)")
    scenes = []
    for shot in spec["shots"]:
        digest = hashlib.sha256(images[shot["image"]].read_bytes()).hexdigest()
        scenes.append({
            "id": shot["id"], "image": shot["image"], "image_sha256": digest,
            "profile": REEL_PROFILE,
            **{k: shape[k] for k in ("width", "height", "frames", "fps")},
            "inference_steps": shape["steps"], "guidance_scale": shape["guidance"],
            "seed": int(shot["seed"]), "prompt": shot["prompt"]})
    job = {"schema": batch.SCHEMA, "run_id": job_id, "model": batch.w.MODEL,
           "model_revision": batch.w.REVISION, "private": True,
           "publication_approved": False,
           "wall_seconds": wall,
           "max_attempts": len(scenes),
           "max_output_seconds": sum(s["frames"] / s["fps"] for s in scenes),
           "prior_attempt_evidence": evidence, "scenes": scenes}
    batch.validate(job)  # raises ValueError for anything the contract rejects
    return job


def _items(kind: str, rows: list) -> int:
    """Forecast items of a slice of a job's rows (narration: its Parler generations)."""
    return cast_mod.pieces(rows) if kind == "narration" else len(rows)


def _chunk_plan(kind: str, plan: dict, spec: dict, rates: dict, chunk: dict) -> dict:
    """The validated full job's plan cut to items [start, stop); compute derived for that slice."""
    key = "units" if kind == "narration" else "items"
    rows = plan["payload"][key][chunk["start"]:chunk["stop"]]
    if not rows or chunk["stop"] - chunk["start"] != len(rows):
        raise ValueError(f"chunk {chunk['index']} of {chunk['of']} is outside the job's items")
    bare = {k: v for k, v in spec.items() if k != "compute"}  # the full job's block was checked
    return {**plan, "payload": {**plan["payload"], key: rows},
            "compute": derive_compute(kind, bare, rates, _items(kind, rows)),
            "chunk": {"index": chunk["index"], "of": chunk["of"], "group": chunk["group"]}}


def new_job_id(kind: str) -> str:
    return f"{kind.replace('_', '-')}-{uuid.uuid4().hex[:8]}"


def chunk_job_id(group: str, index: int, of: int) -> str:
    """Chunk ids keep the job id scheme with a suffix: <kind>-<hex8>-c<index>of<of> (1-based)."""
    return f"{group}-c{index}of{of}"


def replacement_job_id(group: str, index: int, of: int, k: int) -> str:
    """The k-th rebuild (1, 2, ...) of one chunk: <group>-c<index>of<of>-r<k>."""
    return f"{chunk_job_id(group, index, of)}-r{k}"


def _replacement_plan(kind: str, old: dict, build: dict, rates: dict) -> dict:
    """A closed/superseded chunk's exact work again: the same payload (items in the same order,
    generation, batch), model and revision, read from its own job.json and build manifest; only the
    forecast is derived afresh from the measured rates."""
    if kind not in CHUNKED_KINDS or old.get("kind") != kind or not isinstance(old.get("chunk"), dict):
        raise ValueError(f"only a {'/'.join(CHUNKED_KINDS)} chunk can be replaced")
    repo = NARRATION_REPO if kind == "narration" else STILLS_REPO
    model = build.get("model") or {}
    if old.get("model") != repo or model.get("repo") != repo or not model.get("revision"):
        raise ValueError(f"the chunk was built with {old.get('model')!r}, not {repo!r}")
    key = "units" if kind == "narration" else "items"
    payload = {k: v for k, v in old.items()
               if k not in ("schema", "kind", "job_id", "title", "model", "chunk")}
    if not payload.get(key):
        raise ValueError("the chunk's job.json holds no items")
    return {"payload": payload, "repo": repo, "revision": model["revision"],
            "steps": pinned_steps(kind),
            "compute": derive_compute(kind, {}, rates, _items(kind, payload[key])),
            "chunk": {k: old["chunk"][k] for k in ("index", "of", "group")}}


def redo_job_id(source_job_id: str, k: int) -> str:
    """The k-th per-unit narration redo (1, 2, ...) of one job or chunk: <source job id>-u<k>."""
    return f"{source_job_id}-u{k}"


def _redo_plan(old: dict, build: dict, unit_keys: list, rates: dict) -> dict:
    """Only the named units of a narration job (or chunk) again, in the source job's order, with
    its exact unit rows (text, voice description, pause), generation settings, batch, model and
    revision, read from its own job.json and build manifest; the forecast is derived afresh for
    those units from the measured rates. The job carries redo = {source_job_id, unit_keys} and no
    chunk block: it is a plain job."""
    if old.get("kind") != "narration":
        raise ValueError("only narration units are redone")
    model = build.get("model") or {}
    if old.get("model") != NARRATION_REPO or model.get("repo") != NARRATION_REPO \
            or not model.get("revision"):
        raise ValueError(f"the source job was built with {old.get('model')!r}, not {NARRATION_REPO!r}")
    if build.get("generation", old.get("generation")) != old.get("generation"):
        raise ValueError("the source job's build manifest and job.json disagree on generation")
    wanted = list(dict.fromkeys(unit_keys))
    if not wanted or len(wanted) != len(unit_keys):
        raise ValueError("name each unit to redo once")
    rows = [u for u in old.get("units") or [] if u.get("unit_key") in wanted]
    missing = [k for k in wanted if k not in {u["unit_key"] for u in rows}]
    if missing:
        raise ValueError(f"unit(s) {', '.join(missing)} are not in job {old.get('job_id')}")
    payload = {k: v for k, v in old.items()
               if k not in ("schema", "kind", "job_id", "title", "model", "chunk", "redo", "units")}
    payload["units"] = [dict(u) for u in rows]
    return {"payload": payload, "repo": NARRATION_REPO, "revision": model["revision"],
            "steps": pinned_steps("narration"),
            "compute": derive_compute("narration", {}, rates, cast_mod.pieces(rows)),
            "redo": {"source_job_id": old["job_id"], "unit_keys": [u["unit_key"] for u in rows]}}


_SECTION_S_AUTHORITY = "0344361dfc7feaf4b5022276bbc14753d73baac3e93465686308fc17fa169c31"

# SR5-01: the allocation client keeps the eight account-wide listing readings (the one before the start, the six after
# the requests, the closing one) verbatim beside the outcome file, and the void recomputes every evidence hash from them
# with THIS one serialisation (the client and the void both call section_s_reading_hash; nothing else hashes a reading).
SECTION_S_READINGS_NAME = "section-s-allocation-readings.json"
SECTION_S_READINGS_SCHEMA = "eav.section-s-allocation-readings/1"
SECTION_S_LISTING_SCHEMA = "eav.colab-assignment-list/1"


def section_s_reading_hash(reading):
    """sha256 of one listing reading in the canonical serialisation (sorted keys, compact separators, no ASCII
    escaping, no NaN). The evidence_sha256 of an allocation event is this hash of the reading it names."""
    return hashlib.sha256(json.dumps(reading, sort_keys=True, separators=(",", ":"),
                                     ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def _section_s_strict_json(raw):
    """The evidence files' parse: a duplicate key (a reader sees both values, the parser would keep the last) and a
    document nested too deeply to parse are ValueError."""
    def unique(pairs):
        found = dict(pairs)
        if len(found) != len(pairs):
            raise ValueError("duplicate key in the document")
        return found
    try:
        return json.loads(raw, object_pairs_hook=unique)
    except RecursionError:
        raise ValueError("the document is nested too deeply to parse") from None


def section_s_readings_rel(outcome_rel):
    """The readings file's title-relative path: beside the outcome file, in the same directory."""
    if not isinstance(outcome_rel, str) or not outcome_rel:
        raise ValueError("section_s readings path needs the outcome file's path")
    return (Path(outcome_rel).parent / SECTION_S_READINGS_NAME).as_posix()


def _section_s_root_file(record, rel):
    root = record.root.resolve()
    if not isinstance(rel, str) or not rel or Path(rel).is_absolute() or ".." in Path(rel).parts:
        raise ValueError("section_s evidence path must be title-relative")
    path = root / rel
    if not path.resolve().is_relative_to(root) or any(p.is_symlink() for p in [path, *path.parents] if p.is_relative_to(root)):
        raise ValueError("section_s evidence path escapes or aliases the title")
    return path


def _section_s_lock(record):
    from contextlib import contextmanager
    import fcntl
    @contextmanager
    def lock():
        path = record.root.resolve() / ".section-s-build.lock"
        fd = os.open(path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "a") as stream:
            fcntl.flock(stream, fcntl.LOCK_EX)
            try:
                record._save()  # merge current appends and refresh the existing authoritative Record
                yield
            finally:
                fcntl.flock(stream, fcntl.LOCK_UN)
    return lock()


def _section_s_prior_jobs(record):
    """Successful built evidence survives folder deletion, settle, import and a new process/job id."""
    found = {}
    register = record.data.get("section_s_run") or {}
    marked_ids = {r.get("job_id") for r in register.get("runs", []) if isinstance(r, dict)}
    marked_ids.update((e.get("detail") or {}).get("job_id") for e in record.data.get("events", [])
                      if (e.get("detail") or {}).get("section_s_authority",
                         (e.get("detail") or {}).get("authority_sha256")) == _SECTION_S_AUTHORITY)
    for artifact in record.data.get("artifacts", []):
        meta = artifact.get("meta") or {}
        if artifact.get("kind") != "colab_job" or meta.get("job_kind") != "edit":
            continue
        marked = meta.get("section_s_authority") == _SECTION_S_AUTHORITY or meta.get("job_id") in marked_ids
        if not marked:
            continue  # Ordinary cloud archives are not required to identify this named exception.
        path = _section_s_root_file(record, meta.get("inputs_zip"))
        if not path.is_file():
            raise ValueError("section_s ambiguous prior edit inputs missing; cannot forget a possible built run")
        raw = path.read_bytes()
        try:
            with zipfile.ZipFile(io.BytesIO(raw)) as archive:
                job = json.loads(archive.read("job.json"))
        except (OSError, KeyError, ValueError, zipfile.BadZipFile) as exc:
            raise ValueError("section_s prior edit inputs are unreadable") from exc
        if marked or job.get("section_s") is not None:
            digest = hashlib.sha256(raw).hexdigest()
            if meta.get("section_s_inputs_sha256", digest) != digest:
                raise ValueError("section_s prior built inputs hash changed")
            manifest_path = _section_s_root_file(record, meta.get("manifest"))
            if not manifest_path.is_file():
                raise ValueError("section_s prior built manifest missing")
            manifest_hash = hashlib.sha256(manifest_path.read_bytes()).hexdigest()
            if meta.get("section_s_manifest_sha256", manifest_hash) != manifest_hash:
                raise ValueError("section_s prior built manifest changed")
            found[meta["job_id"]] = {"job_id": meta["job_id"], "inputs_sha256": digest,
                                    "manifest_sha256": manifest_hash, "inputs_zip": meta["inputs_zip"],
                                    "manifest": meta["manifest"], "route": meta.get("section_s_route", "colab")}
    for event in record.data.get("events", []):
        d = event.get("detail") or {}
        if event.get("stage") == "job" and event.get("result") == "built" and d.get("section_s_authority") == _SECTION_S_AUTHORITY:
            if d.get("job_id") not in found:
                raise ValueError("section_s durable built event has missing/ambiguous packet evidence")
    return list(found.values())


def _section_s_authority_file(record):
    return _section_s_root_file(record, ".section-s-authority.json")


def _section_s_write_authority(record, register):
    # Under the existing title flock. Persist before Record: interrupted transitions HOLD.
    path = _section_s_authority_file(record)
    fd, name = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
    tmp = Path(name)
    try:
        with os.fdopen(fd, "w") as stream:
            stream.write(json.dumps(register, sort_keys=True) + "\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, path)
        directory = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    finally:
        tmp.unlink(missing_ok=True)  # only this invocation's unique temporary file


def _section_s_register(record):
    """The tracked Record register is corroborated by the independent title authority marker."""
    register = record.data.get("section_s_run")
    authority = _section_s_authority_file(record)
    if authority.exists():
        if json.loads(authority.read_text()) != register:
            raise ValueError("section_s independent authority differs from Record; reconciliation required")
    elif register is not None:
        raise ValueError("section_s independent authority is missing; reconciliation required")
    audit = [e.get("detail") for e in record.data.get("events", [])
             if e.get("stage") == "job" and e.get("result") == "section_s_run"]
    if register is None:
        if audit:
            raise ValueError("section_s run register is missing despite its durable audit trail")
        return None
    if (not isinstance(register, dict) or set(register) != {"schema", "authority_sha256", "title", "runs"}
            or register.get("schema") != "eav.section-s-run/1"
            or register.get("authority_sha256") != _SECTION_S_AUTHORITY
            or register.get("title") != "thakurda" or record.data.get("title_slug") != "thakurda"
            or not isinstance(register.get("runs"), list) or not 1 <= len(register["runs"]) <= 2):
        raise ValueError("section_s run register is malformed or belongs to another authority/title")
    seen = set()
    for index, run in enumerate(register["runs"]):
        if (not isinstance(run, dict)
                or set(run) != {"job_id", "route", "state", "contract_sha256", "packet", "dispatcher", "void_evidence"}
                or not isinstance(run.get("job_id"), str) or not _SAFE.fullmatch(run["job_id"])
                or run["job_id"] in seen or run.get("route") != ("colab" if index == 0 else "runpod")
                or run.get("state") not in ("built", "attempt_started", "void", "spent")
                or not isinstance(run.get("contract_sha256"), str)
                or not re.fullmatch(r"[0-9a-f]{64}", run["contract_sha256"])
                or (run["dispatcher"] is not None and (not isinstance(run["dispatcher"], str) or not run["dispatcher"].strip()))):
            raise ValueError("section_s run register entry is malformed")
        seen.add(run["job_id"])
        packet = run["packet"]
        if packet is not None:
            if not isinstance(packet, dict) or set(packet) != {"inputs_zip", "notebook", "manifest"}:
                raise ValueError("section_s run register packet is malformed")
            for ref in packet.values():
                if (not isinstance(ref, dict) or set(ref) != {"path", "sha256"}
                        or not isinstance(ref["sha256"], str) or not re.fullmatch(r"[0-9a-f]{64}", ref["sha256"])):
                    raise ValueError("section_s run register packet hash is malformed")
                _section_s_root_file(record, ref["path"])
        if ((run["state"] in ("attempt_started", "void") and (packet is None or run["dispatcher"] is None))
                or (run["state"] == "void" and (index != 0 or not isinstance(run["void_evidence"], dict)))
                or (run["state"] != "void" and run["void_evidence"] is not None)):
            raise ValueError("section_s run register state has missing or incompatible evidence")
        if index and (not (register["runs"][0]["state"] == "void"
                           or register["runs"][0]["state"] == run["state"] == "spent")
                      or run["contract_sha256"] != register["runs"][0]["contract_sha256"]):
            raise ValueError("section_s fallback register is not the same explicitly voided contract")
    digest = section_s_item_sha256(register)
    if not audit or not isinstance(audit[-1], dict) or audit[-1].get("register_sha256") != digest:
        raise ValueError("section_s run register differs from its recorded transition")
    return register


def _section_s_save_register(record, register, action):
    _section_s_write_authority(record, register)
    record.data["section_s_run"] = register
    current = register["runs"][-1]
    record.event("job", "section_s_run", {"authority_sha256": _SECTION_S_AUTHORITY,
                 "job_id": current["job_id"], "state": current["state"], "action": action,
                 "register_sha256": section_s_item_sha256(register)})


def _section_s_registered_job(record, job_id):
    register = _section_s_register(record)
    run = next((r for r in register["runs"] if r["job_id"] == job_id), None) if register else None
    marked = any((a.get("meta") or {}).get("job_id") == job_id
                 and (a.get("meta") or {}).get("section_s_authority") == _SECTION_S_AUTHORITY
                 for a in record.data.get("artifacts", []))
    marked = marked or any((e.get("detail") or {}).get("job_id") == job_id
                          and (e.get("detail") or {}).get("authority_sha256",
                              (e.get("detail") or {}).get("section_s_authority")) == _SECTION_S_AUTHORITY
                          for e in record.data.get("events", []))
    if marked and run is None:
        raise ValueError("section_s job has durable evidence but no canonical run register entry")
    return register, run


def _section_s_packet(record, run):
    if run["packet"] is None:
        raise ValueError("section_s build intent has no verified completed packet; outcome requires reconciliation")
    for ref in run["packet"].values():
        path = _section_s_root_file(record, ref["path"])
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != ref["sha256"]:
            raise ValueError("section_s registered packet is missing or changed")
    prior = next((p for p in _section_s_prior_jobs(record) if p["job_id"] == run["job_id"]), None)
    if (prior is None or prior["inputs_sha256"] != run["packet"]["inputs_zip"]["sha256"]
            or prior["manifest_sha256"] != run["packet"]["manifest"]["sha256"]
            or not any(a.get("kind") == "colab_job" and a.get("path") == run["packet"]["notebook"]["path"]
                       and a.get("sha256") == run["packet"]["notebook"]["sha256"]
                       for a in record.data.get("artifacts", []))):
        raise ValueError("section_s run register differs from the recorded built packet")
    return prior


def _section_s_ledger_check(record, ledger):
    """Read only under the actual ledger lock; tags survive deletion of both local authority copies."""
    from .budget import Ledger
    if not isinstance(ledger, Ledger):
        raise ValueError("section_s requires its actual canonical ledger")
    pinned = record.data.get("ledger")
    if pinned is not None and (not isinstance(pinned, str) or Path(pinned).is_absolute()
                               or ledger.path.resolve() != (record.root / pinned).resolve()):
        raise ValueError("section_s ledger differs from the pinned ledger")
    register = _section_s_register(record)
    rows = [row for row in ledger.authority_entries("section_s") if row.get("title") == record.data["title_slug"]]
    runs = {run["job_id"]: run for run in register["runs"]} if register else {}
    if rows and register is None:
        raise ValueError("section_s ledger reservation has no matching Record/authority; reconciliation required")
    known_ids = {(a.get("meta") or {}).get("job_id") for a in record.data.get("artifacts", [])
                 if (a.get("meta") or {}).get("section_s_authority") == _SECTION_S_AUTHORITY}
    known_ids.update((e.get("detail") or {}).get("job_id") for e in record.data.get("events", [])
                     if (e.get("detail") or {}).get("authority_sha256",
                        (e.get("detail") or {}).get("section_s_authority")) == _SECTION_S_AUTHORITY)
    if known_ids - set(runs):
        raise ValueError("section_s known job lacks its canonical register and tagged reservation")
    if len(rows) != len(runs) or {row["job_id"] for row in rows} != set(runs):
        raise ValueError("section_s known run has missing, extra or untagged ledger reservations")
    edition = (record.data.get("source") or {}).get("edition_id")
    expected_root = Path(os.path.relpath(record.root.resolve(), ledger.path.parent.resolve())).as_posix() if edition else None
    for row in rows:
        if (type(row.get("edition_id")) is not type(edition) or row.get("edition_id") != edition
                or row.get("root") != expected_root):
            raise ValueError("section_s ledger edition/root differs from the actual title Record")
        tag = {"kind": "section_s", "authority_sha256": _SECTION_S_AUTHORITY,
               "contract_sha256": runs[row["job_id"]]["contract_sha256"]}
        if row["authority"] != tag:
            raise ValueError("section_s ledger authority/contract differs from the canonical run")
        if (row.get("state") not in ("reserved", "settled") or type(row.get("units")) not in (int, float)
                or not math.isfinite(row["units"]) or row["units"] < 0):
            raise ValueError("section_s ledger reservation outcome is unknown")
    return rows


def section_s_reservation(record, ledger, job_id):
    """Read the matching open reservation before allocation; never reserves, starts or repairs a run."""
    ledger = _section_s_void_ledger(record, ledger)
    with ledger.locked():
        rows = _section_s_ledger_check(record, ledger)
        row = next((row for row in rows if row["job_id"] == job_id), None)
        if row is None or row["state"] != "reserved":
            raise ValueError("section_s start requires its open authority-tagged reservation")
        return json.loads(json.dumps(row))


def mark_section_s_attempt_started(record, job_id, dispatcher):
    """Dispatcher calls BEFORE runtime/model execution. Unknown outcomes never become a void."""
    with _section_s_lock(record):
        register, run = _section_s_registered_job(record, job_id)
        if run is None:
            raise ValueError("section_s attempt needs its registered built job")
        if run["state"] != "built" or not isinstance(dispatcher, str) or not dispatcher.strip():
            raise ValueError("section_s attempt is already started, void or spent, or dispatcher is missing")
        _section_s_packet(record, run)
        from .budget import Ledger
        pinned = record.data.get("ledger")
        if not isinstance(pinned, str) or not pinned:
            raise ValueError("section_s start requires the pinned ledger")
        ledger = Ledger((record.root / pinned).resolve())
        with ledger.locked():   # held across the checks and the transition: no settlement can interleave
            section_s_reservation(record, ledger, job_id)
            if run["route"] == "runpod":   # SR5E-01: the last step before the request decides, on the whole evidence
                _section_s_void_recheck(record, register, ledger)
            register = json.loads(json.dumps(register))
            register["runs"][-1].update(state="attempt_started", dispatcher=dispatcher)
            _section_s_save_register(record, register, "attempt_started")
        return True


def _section_s_has_job(record, job_id):
    """Read durable hints before taking a lock; ordinary jobs remain a no-write no-op."""
    # Read the actual canonical file, not a possibly stale Record or mutable input
    # ZIP. Ordinary imports must not acquire/create the Section S lock or save.
    disk = json.loads(record.path.read_text(encoding="utf-8"))
    register = disk.get("section_s_run")
    runs = register.get("runs", []) if isinstance(register, dict) else []
    hinted = isinstance(runs, list) and any(isinstance(r, dict) and r.get("job_id") == job_id for r in runs)
    hinted = hinted or any((a.get("meta") or {}).get("job_id") == job_id
                           and (a.get("meta") or {}).get("section_s_authority") == _SECTION_S_AUTHORITY
                           for a in disk.get("artifacts", []))
    hinted = hinted or any((e.get("detail") or {}).get("job_id") == job_id
                          and (e.get("detail") or {}).get("authority_sha256",
                              (e.get("detail") or {}).get("section_s_authority")) == _SECTION_S_AUTHORITY
                          for e in disk.get("events", []))
    authority = _section_s_authority_file(record)
    if authority.exists():
        independent = json.loads(authority.read_text())
        if not isinstance(independent, dict):
            raise ValueError("section_s independent authority is malformed")
        hinted = hinted or any(r.get("job_id") == job_id for r in independent.get("runs", []) if isinstance(r, dict))
    return hinted


def mark_section_s_return(record, job_id):
    """Importer calls at entry, BEFORE any return/manifest validation, even on a held/partial return.

    Ordinary jobs are a no-op. A Section S return permanently spends the exception;
    idempotence permits reconciliation of the same return, never a new generation.
    """
    if not _section_s_has_job(record, job_id):
        return False
    with _section_s_lock(record):
        register, run = _section_s_registered_job(record, job_id)
        if run is None:
            return False
        if run["state"] == "spent":
            return True
        if run["state"] == "void" and len(register["runs"]) > 1:
            # A delayed return contradicts the void. Spend the replacement too;
            # otherwise an already-dispatched fallback could still be started.
            register = json.loads(json.dumps(register))
            register["runs"][-1].update(state="spent", void_evidence=None)
        else:
            register = json.loads(json.dumps(register))
        target = next(r for r in register["runs"] if r["job_id"] == job_id)
        target.update(state="spent", void_evidence=None)
        _section_s_save_register(record, register, "return_spent")
        return True


def mark_section_s_closed(record, job_id):
    """Close caller spends a non-void run before settlement; supersede is never permitted."""
    if not _section_s_has_job(record, job_id):
        return False
    with _section_s_lock(record):
        register, run = _section_s_registered_job(record, job_id)
        if run is None:
            return False
        if run["state"] == "void":
            raise ValueError("section_s close marker refuses a void run; use the return marker for contradictory evidence")
        if run["state"] == "spent":
            return True
        register = json.loads(json.dumps(register))
        next(r for r in register["runs"] if r["job_id"] == job_id).update(state="spent", void_evidence=None)
        _section_s_save_register(record, register, "closed_spent")
        return True


def _section_s_allocation_hold(record, register):
    """SR5-03: one line saying why an unfinished or uncertain Colab allocation holds the run, or None. Read only; looks
    only at the Colab run while it is still "built" (a started, spent or void run is the register's own state)."""
    run = register["runs"][0]
    if run.get("route") != "colab" or run.get("state") != "built":
        return None
    def events(result):
        return [e.get("detail") or {} for e in record.data.get("events", [])
                if e.get("stage") == "job" and e.get("result") == result
                and isinstance(e.get("detail"), dict) and e["detail"].get("job_id") == run["job_id"]]
    starts, attempts, closes = (events(r) for r in ("section_s_colab_start", "section_s_allocation_attempt",
                                                    "section_s_allocation_close"))
    if not starts and not attempts and not closes:
        return None
    for a in attempts:
        if a.get("outcome") != "NO_GPU_CONFIRMED" or a.get("gpu_allocated") is not False:
            return (f"allocation attempt {a.get('attempt')} is {a.get('outcome')}: a Colab runtime may exist; "
                    "reconcile on Colab, never void or fall back")
    if not closes:
        return (f"the allocation started ({len(attempts)} of 6 attempts recorded) with no close event: reconcile "
                "on Colab before anything else")
    if any(c.get("assignments_empty") is not True for c in closes):
        return "the closing listing was not empty: a Colab runtime may exist; reconcile on Colab, never void"
    return None


def section_s_status(record, *, ledger=None):
    """Read-only status for the existing CLI; never repairs, resets or dispatches anything."""
    from .record import Record
    paths = ["record.json"]
    marker = record.root / ".section-s-authority.json"
    if marker.is_file() and not marker.is_symlink():
        paths.append(marker.name)
    try:
        fresh = Record.load(record.root)
        register = _section_s_register(fresh)
        pinned = fresh.data.get("ledger")
        if ledger is None and isinstance(pinned, str) and pinned:
            from .budget import Ledger
            ledger = Ledger((fresh.root / pinned).resolve())
        if ledger is not None:
            # SR5-03: a status read creates no file. Ledger writes replace the file atomically, so a read without the
            # lock sees a whole ledger; the lock is taken only where its file already exists (writers' locking is
            # unchanged).
            lock = Path(str(ledger.path.resolve()) + ".lock")
            with (ledger.locked() if lock.exists() else contextlib.nullcontext()):
                _section_s_ledger_check(fresh, ledger)
        elif register is not None:
            raise ValueError("section_s status requires its canonical ledger")
        if register is None:
            return {"state": "unused", "message": "Section S: no registered run", "commit_paths": paths}
        for run in register["runs"]:
            _section_s_packet(fresh, run)
        states = [run["state"] for run in register["runs"]]
        held = _section_s_allocation_hold(fresh, register)
        if held:
            return {"state": "HOLD", "message": "Section S HOLD: " + held, "commit_paths": paths}
        return {"state": states[-1], "message": "Section S: " + ", ".join(states), "commit_paths": paths}
    except (OSError, ValueError, KeyError, TypeError) as error:
        return {"state": "HOLD", "message": "Section S HOLD: " + str(error), "commit_paths": paths}


def _section_s_void_ledger(record, ledger):
    from .budget import Ledger
    pinned = record.data.get("ledger")
    if not isinstance(ledger, Ledger):
        raise ValueError("section_s void requires the actual pinned ledger")
    if (not isinstance(pinned, str) or not pinned or Path(pinned).is_absolute()
            or ledger.path.resolve() != (record.root / pinned).resolve()):
        raise ValueError("section_s void ledger differs from the pinned ledger")
    return ledger


def _section_s_void_sdk_and_readings(record, job_id, outcome_rel, start, recorded, close, outcome):
    """SR5-01/SR5-02/SR5D-01, in the one function that serves the recorded void, the RunPod build guard and the request
    gate. (1) The SDK identity: the start event and the outcome file both carry sdk_version (non-empty) and sdk_sha256 (64
    lowercase hex), equal. (2) The eight readings the client kept beside the outcome file: each hash is recomputed with
    section_s_reading_hash and must equal the event's and the outcome file's evidence_sha256; each reading is a readable
    listing with zero assignments; each observed_at equals its event's time and the outcome file's entry. Anything missing,
    extra, unreadable or unequal raises ValueError."""
    def utc(value):
        try:
            at = datetime.fromisoformat(value.replace("Z", "+00:00"))
            if at.utcoffset() is None or at.utcoffset().total_seconds() != 0:
                raise ValueError()
            return at
        except (ValueError, TypeError, AttributeError):
            raise ValueError("section_s allocation evidence needs UTC timestamps") from None
    def sha(value):
        return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None
    for key in ("sdk_version", "sdk_sha256"):
        a, b = start.get(key), outcome.get(key)
        if not isinstance(a, str) or not a.strip():
            raise ValueError(f"section_s void: the start event has no {key}")
        if not isinstance(b, str) or not b.strip():
            raise ValueError(f"section_s void: the outcome file has no {key}")
        if a != b:
            raise ValueError(f"section_s void: the outcome file's {key} differs from the start event's")
    if not sha(start["sdk_sha256"]):
        raise ValueError("section_s void: the SDK file hash is not 64 lowercase hex characters")
    keys = {"schema", "job_id", "start_id", "precondition", "attempts", "closing"}
    try:
        kept = _section_s_strict_json(_section_s_root_file(record, section_s_readings_rel(outcome_rel)).read_bytes())
    except (ValueError, OSError) as e:
        raise ValueError(f"section_s void: the allocation readings file beside {outcome_rel} cannot be read ({e})") from None
    if (not isinstance(kept, dict) or set(kept) != keys or kept["schema"] != SECTION_S_READINGS_SCHEMA
            or kept["job_id"] != job_id or kept["start_id"] != start.get("start_id")):
        raise ValueError("section_s void: the allocation readings file is malformed or names another job or start")
    if not isinstance(kept["attempts"], list) or len(kept["attempts"]) != 6:
        raise ValueError("section_s void: the allocation readings file does not hold exactly six attempt readings")
    pre, rows, closing = outcome.get("precondition_observation"), outcome["attempts"], outcome["closing_observation"]
    if not isinstance(pre, dict) or set(pre) != {"at", "evidence_sha256"}:
        raise ValueError("section_s void: the outcome file has no precondition_observation")
    wanted = [("the preliminary reading", kept["precondition"], start.get("precondition_at"),
               start.get("precondition_evidence_sha256"), pre["evidence_sha256"], pre["at"])]
    for n, (reading, event, row) in enumerate(zip(kept["attempts"], recorded, rows), 1):
        wanted.append((f"attempt {n}'s reading", reading, event.get("at"), event.get("evidence_sha256"),
                       row.get("evidence_sha256"), row.get("at")))
    wanted.append(("the closing reading", kept["closing"], close.get("at"), close.get("evidence_sha256"),
                   closing.get("evidence_sha256"), closing.get("at")))
    for what, reading, at, event_hash, file_hash, file_at in wanted:
        if (not isinstance(reading, dict) or set(reading) != {"schema", "observed_at", "readable", "assignment_count"}
                or reading["schema"] != SECTION_S_LISTING_SCHEMA or reading["readable"] is not True
                or type(reading["assignment_count"]) is not int or reading["assignment_count"] != 0):
            raise ValueError(f"section_s void: {what} is not a readable account-wide listing with zero assignments")
        try:
            digest = section_s_reading_hash(reading)
        except (TypeError, ValueError):
            raise ValueError(f"section_s void: {what} cannot be serialised") from None
        if not (digest == event_hash == file_hash):
            raise ValueError(f"section_s void: the hash of {what} does not equal the recorded evidence_sha256 of the "
                             "event and of the outcome file")
        if utc(reading["observed_at"]) != utc(at) or utc(reading["observed_at"]) != utc(file_at):
            raise ValueError(f"section_s void: the observed time of {what} differs from its event's time")


def _section_s_void_evidence(record, prior, dispatcher, ref, ledger=None, *, allow_zero_close=False):
    ledger = _section_s_void_ledger(record, ledger)
    _section_s_ledger_check(record, ledger)
    try:
        rows = ledger._load()
    except (OSError, ValueError, TypeError) as error:
        raise ValueError("section_s void ledger evidence is unreadable") from error
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise ValueError("section_s void ledger evidence is malformed")
    entries = [e for e in rows if e.get("job_id") == prior["job_id"]]
    if (len(entries) != 1 or entries[0].get("state") not in ("reserved", "settled")
            or type(entries[0].get("units")) not in (int, float) or not math.isfinite(entries[0]["units"])
            or entries[0]["units"] < 0
            or (entries[0]["state"] == "settled" and entries[0]["units"] > 0)):
        raise ValueError("section_s void has missing ledger evidence or positive settlement")
    ended = [e for e in record.data.get("events", []) if e.get("stage") == "job"
             and e.get("result") in ("closing", "closed", "superseding", "superseded")
             and (e.get("detail") or {}).get("job_id") == prior["job_id"]]
    # SR5E-01: only the re-check of an already recorded void may see the voided job closed, and only at exactly 0 units
    # (the ledger entry above is already not settled above 0); a void is never recorded for an ended job.
    if ended and not (allow_zero_close and all(e["result"] in ("closing", "closed")
                                               and type(e["detail"].get("units")) in (int, float)
                                               and e["detail"]["units"] == 0 for e in ended)):
        raise ValueError("section_s closed/superseded job cannot be voided (a positive or unknown settlement, or a "
                         "close above 0 units)")
    if not isinstance(dispatcher, str) or not dispatcher.strip() or not isinstance(ref, dict) or set(ref) != {"path", "sha256"}:
        raise ValueError("section_s void requires dispatcher and hash-bound outcome evidence")
    dispatches = [e["detail"] for e in record.data.get("events", [])
                  if e.get("stage") == "job" and e.get("result") == "section_s_dispatch"
                  and (e.get("detail") or {}).get("job_id") == prior["job_id"]]
    if len(dispatches) != 1:
        raise ValueError("section_s void requires one recorded actual dispatcher")
    dispatch = dispatches[0]
    if (dispatch.get("dispatcher") != dispatcher or dispatch.get("route") != "colab"
            or dispatch.get("allocation_only") is not True or dispatch.get("authority_sha256") != _SECTION_S_AUTHORITY
            or dispatch.get("input_zip_sha256") != prior["inputs_sha256"] or prior["route"] != "colab"):
        raise ValueError("section_s void dispatcher/route/input binding mismatch")
    path = _section_s_root_file(record, ref["path"])
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != ref["sha256"]:
        raise ValueError("section_s void outcome evidence hash mismatch")
    outcome = _section_s_strict_json(raw)
    fixed = {"schema": "eav.section-s-allocation-outcome/1", "authority_sha256": _SECTION_S_AUTHORITY,
             "job_id": prior["job_id"], "input_zip_sha256": prior["inputs_sha256"], "dispatcher": dispatcher,
             "outcome": "NO_GPU_NO_MODEL", "gpu_allocated": False, "model_loaded": False,
             "generation_started": False, "attempt_marker_possible": False}
    if not isinstance(outcome, dict) or set(outcome) != set(fixed) | {"start_id", "client_sha256", "sdk_version", "sdk_sha256", "precondition_observation", "attempts", "closing_observation"} or any(type(outcome.get(k)) is not type(v) or outcome[k] != v for k, v in fixed.items()):
        raise ValueError("section_s void outcome is unknown or generation/model/GPU may exist")
    def events(result):
        return [e.get("detail") or {} for e in record.data.get("events", [])
                if e.get("stage") == "job" and e.get("result") == result
                and isinstance(e.get("detail"), dict) and e["detail"].get("job_id") == prior["job_id"]]
    def utc(value):
        try:
            at = datetime.fromisoformat(value.replace("Z", "+00:00"))
            if at.utcoffset() is None or at.utcoffset().total_seconds() != 0:
                raise ValueError()
            return at
        except (ValueError, TypeError, AttributeError):
            raise ValueError("section_s allocation evidence needs UTC timestamps") from None
    def sha(value):
        return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None
    starts = events("section_s_colab_start")
    if len(starts) != 1:
        raise ValueError("section_s void needs exactly one allocation start")
    start = starts[0]
    client_sha = hashlib.sha256((Path(__file__).resolve().parent.parent / "scripts/colab_cli_job.py").read_bytes()).hexdigest()
    if (not isinstance(outcome["start_id"], str) or not outcome["start_id"]
            or outcome["client_sha256"] != client_sha):
        raise ValueError("section_s outcome start/client binding is missing or stale")
    identity = {"job_id": prior["job_id"], "authority_sha256": _SECTION_S_AUTHORITY,
                "input_zip_sha256": prior["inputs_sha256"], "dispatcher": dispatcher, "route": "colab",
                "allocation_only": True, "start_id": outcome["start_id"], "client_sha256": client_sha}
    if any(type(start.get(k)) is not type(v) or start.get(k) != v for k, v in identity.items()):
        raise ValueError("section_s outcome does not bind its unique allocation start")
    started = utc(start.get("started_at"))
    attempts, recorded = outcome["attempts"], events("section_s_allocation_attempt")
    if not isinstance(attempts, list) or len(attempts) != 6 or len(recorded) != 6:
        raise ValueError("section_s void needs exactly six allocation attempts")
    flags = ("gpu_allocated", "model_loaded", "generation_started", "attempt_marker_possible")
    attempt_keys = {"attempt", "started_at", "request_ended_at", "at", "evidence_sha256", *flags}
    last = None
    for index, (attempt, event) in enumerate(zip(attempts, recorded), 1):
        if (not isinstance(attempt, dict) or set(attempt) != attempt_keys
                or type(attempt.get("attempt")) is not int or attempt["attempt"] != index
                or any(attempt.get(k) is not False for k in flags)
                or not sha(attempt.get("evidence_sha256"))):
            raise ValueError("section_s void allocation attempt is not a known no-GPU/no-model outcome")
        if (any(type(event.get(k)) is not type(v) or event.get(k) != v for k, v in identity.items())
                or any(type(event.get(k)) is not type(v) or event.get(k) != v for k, v in attempt.items())
                or event.get("outcome") != "NO_GPU_CONFIRMED" or event.get("evidence_status") != "CONFIRMED"
                or event.get("confirmation") != "POST_REQUEST_ASSIGNMENT_LIST_EMPTY"
                or event.get("units_accruing_from") != attempt["started_at"]):
            raise ValueError("section_s outcome attempt/start/evidence differs from recorded observations")
        began, ended, at = (utc(attempt[k]) for k in ("started_at", "request_ended_at", "at"))
        if (began < started or ended < began or (at - ended).total_seconds() < 30
                or (last is not None and (began - last).total_seconds() < 210)):
            raise ValueError("section_s allocation needs ordered request ends, post-end30s and confirmation gap210s")
        last = at
    closing, closes = outcome["closing_observation"], events("section_s_allocation_close")
    if (not isinstance(closing, dict) or set(closing) != {"at", "evidence_sha256"}
            or not sha(closing.get("evidence_sha256")) or len(closes) != 1):
        raise ValueError("section_s void needs one hash-bound closing observation")
    close = closes[0]
    if (any(type(close.get(k)) is not type(v) or close.get(k) != v for k, v in identity.items())
            or any(type(close.get(k)) is not type(v) or close.get(k) != v for k, v in closing.items())
            or close.get("assignments_empty") is not True
            or close.get("confirmation") != "POST_REQUEST_ASSIGNMENT_LIST_EMPTY"
            or (utc(closing.get("at")) - last).total_seconds() < 60):
        raise ValueError("section_s closing observation differs or is less than60s after final confirmation")
    _section_s_void_sdk_and_readings(record, prior["job_id"], ref["path"], start, recorded, close, outcome)
    if any(a.get("kind") in ("edit", "model_pin_receipt", "generation_attempt_receipt")
           and (a.get("meta") or {}).get("job_id") == prior["job_id"] for a in record.data.get("artifacts", [])):
        raise ValueError("section_s output/receipt already recorded; never void")
    if any(e.get("stage") == "import" and (e.get("detail") or {}).get("job_id") == prior["job_id"]
           for e in record.data.get("events", [])):
        raise ValueError("section_s prior import is runtime evidence; never void")
    folder = _section_s_root_file(record, prior["inputs_zip"]).parent
    if any((folder / name).exists() for name in ("section-s-attempt.json", "model-pin-receipt.json", "manifest.json")) or any(folder.glob("*.png")):
        raise ValueError("section_s prior attempt/model/output may exist; never void")
    progress = folder / "progress.jsonl"
    if progress.exists():
        for line in progress.read_text().splitlines():
            row = json.loads(line)
            if row.get("facts") or row.get("file") or row.get("model_loaded") is not False or row.get("generation_started") is not False:
                raise ValueError("section_s prior progress is ambiguous or may include model/generation")
    if any(e.get("stage") == "job" and e.get("result") in ("section_s_runtime_started", "section_s_generation_started")
           and (e.get("detail") or {}).get("job_id") == prior["job_id"] for e in record.data.get("events", [])):
        raise ValueError("section_s runtime/attempt may exist; never void")
    return {"dispatcher": dispatcher, "evidence": dict(ref)}


def _section_s_void_recheck(record, register, ledger):
    """SR5E-01: the recorded void under a RunPod replacement, checked whole (the one full validator, the void event and
    the register agreeing), with the voided job possibly closed at exactly 0 units. Used by the request gate and, under
    the title lock, by the start mark. The caller holds the ledger lock. Read only; ValueError refuses."""
    void = register["runs"][0]
    if len(register["runs"]) < 2 or void["state"] != "void":
        raise ValueError("section_s RunPod run has no void run before it")
    prior = next((p for p in _section_s_prior_jobs(record) if p["job_id"] == void["job_id"]), None)
    if prior is None:
        raise ValueError("the voided job's built packet is not found")
    voids = [e["detail"] for e in record.data.get("events", []) if e.get("stage") == "job"
             and e.get("result") == "section_s_void" and (e.get("detail") or {}).get("job_id") == void["job_id"]]
    if (len(voids) != 1 or voids[0].get("authority_sha256") != _SECTION_S_AUTHORITY
            or voids[0].get("input_zip_sha256") != prior["inputs_sha256"]):
        raise ValueError("section_s prior run is not explicitly void")
    if void.get("void_evidence") != voids[0].get("evidence") or void.get("dispatcher") != voids[0].get("dispatcher"):
        raise ValueError("section_s void register and audit evidence differ")
    try:
        _section_s_void_evidence(record, prior, void.get("dispatcher"), void.get("void_evidence"), ledger,
                                 allow_zero_close=True)
    except (OSError, KeyError, TypeError, AttributeError) as error:   # a gone or unreadable file is a refusal too
        raise ValueError(f"section_s void evidence cannot be read: {error}") from None


def record_section_s_void(record, job_id, dispatcher, evidence, *, ledger=None):
    """Explicit dispatcher action, never automatic. Records only a qualified six-no-GPU outcome."""
    with _section_s_lock(record):
        register, run = _section_s_registered_job(record, job_id)
        if register is None or len(register["runs"]) != 1 or run is None or run["state"] != "built":
            raise ValueError("section_s void requires the single built, never started/spent, registered Colab run")
        _section_s_packet(record, run)
        prior = _section_s_prior_jobs(record)
        if len(prior) != 1 or prior[0]["job_id"] != job_id:
            raise ValueError("section_s void is only for the single original Colab packet")
        with _section_s_void_ledger(record, ledger).locked():
            checked = _section_s_void_evidence(record, prior[0], dispatcher, evidence, ledger)
            if any(e.get("result") == "section_s_void" for e in record.data.get("events", [])):
                raise ValueError("section_s void already recorded")
            record.event("job", "section_s_void", {"job_id": job_id, "authority_sha256": _SECTION_S_AUTHORITY,
                                                    "input_zip_sha256": prior[0]["inputs_sha256"], **checked})
            register = json.loads(json.dumps(register))
            register["runs"][0].update(state="void", dispatcher=dispatcher, void_evidence=dict(evidence))
            _section_s_save_register(record, register, "void")


def _section_s_build_guard(record, route, ledger=None):
    if route not in ("colab", "runpod"):
        raise ValueError("section_s is Colab first; Modal/unknown routes are refused")
    register = _section_s_register(record)
    from .budget import Ledger
    if not isinstance(ledger, Ledger):
        raise ValueError("section_s build requires its actual canonical ledger")
    with ledger.locked():
        _section_s_ledger_check(record, ledger)
    prior = _section_s_prior_jobs(record)
    if register is None:
        if prior:
            raise ValueError("section_s prior job has no canonical run register; reconciliation required")
        if route != "colab":
            raise ValueError("section_s RunPod requires the explicit six-no-GPU/no-model void")
        return
    if len(register["runs"]) != 1 or route != "runpod" or register["runs"][0]["state"] != "void":
        raise ValueError("section_s already has a built run; a new id/settle/import cannot release it")
    run = register["runs"][0]
    _section_s_packet(record, run)
    if len(prior) != 1 or prior[0]["job_id"] != run["job_id"]:
        raise ValueError("section_s void register lacks exactly one matching built packet")
    voids = [e["detail"] for e in record.data.get("events", []) if e.get("stage") == "job"
             and e.get("result") == "section_s_void" and (e.get("detail") or {}).get("job_id") == prior[0]["job_id"]]
    if len(voids) != 1 or voids[0].get("authority_sha256") != _SECTION_S_AUTHORITY or voids[0].get("input_zip_sha256") != prior[0]["inputs_sha256"]:
        raise ValueError("section_s prior run is not explicitly void")
    with _section_s_void_ledger(record, ledger).locked():
        _section_s_void_evidence(record, prior[0], voids[0].get("dispatcher"), voids[0].get("evidence"), ledger)
    if run["void_evidence"] != voids[0].get("evidence") or run["dispatcher"] != voids[0].get("dispatcher"):
        raise ValueError("section_s void register and audit evidence differ")


def _section_s_build_intent(record, job_id, route, plan):
    """Pure pre-reservation validation/preparation; caller persists only after reserve succeeds."""
    register = _section_s_register(record)
    contract_hash = section_s_item_sha256({"authority_sha256": _SECTION_S_AUTHORITY, "payload": plan["payload"]})
    if register is not None:
        if contract_hash != register["runs"][0]["contract_sha256"]:
            raise ValueError("section_s fallback cannot change the voided run's exact contract")
        register = json.loads(json.dumps(register))
    else:
        register = {"schema": "eav.section-s-run/1", "authority_sha256": _SECTION_S_AUTHORITY,
                    "title": "thakurda", "runs": []}
    register["runs"].append({"job_id": job_id, "route": route, "state": "built", "contract_sha256": contract_hash,
                             "packet": None, "dispatcher": None, "void_evidence": None})
    return register


def _section_s_finish_build(record, job_id, result):
    register = json.loads(json.dumps(_section_s_register(record)))
    run = register["runs"][-1]
    if run["job_id"] != job_id or run["state"] != "built" or run["packet"] is not None:
        raise ValueError("section_s build no longer matches its exclusive run intent")
    run["packet"] = {name: {"path": Path(result[name]).resolve().relative_to(record.root.resolve()).as_posix(),
                            "sha256": hashlib.sha256(Path(result[name]).read_bytes()).hexdigest()}
                     for name in ("inputs_zip", "notebook", "manifest")}
    _section_s_save_register(record, register, "built")


def build_job(kind: str, record, spec: dict, ledger, rates: dict, out: Path,
              month: str = None, route: str = None, chunk: dict = None, replace: dict = None,
              redo: dict = None) -> dict:
    section_s = kind == "edit" and isinstance(spec, dict) and spec.get("section_s") is not None
    if not section_s:
        return _build_job(kind, record, spec, ledger, rates, out, month, route, chunk, replace, redo)
    rows = spec.get("items")
    if not isinstance(rows, list) or len(rows) != 2 or not all(isinstance(row, dict) for row in rows):
        raise ValueError("section_s items must be exactly two objects")
    declared_route = spec.get("route")
    effective_route = route or declared_route or "colab"
    if declared_route is not None and declared_route != effective_route:
        raise ValueError("section_s route arguments disagree")
    with _section_s_lock(record):
        _section_s_build_guard(record, effective_route, ledger)
        return _build_job(kind, record, {**spec, "route": effective_route}, ledger, rates, out,
                          month, effective_route, chunk, replace, redo)


def _build_job(kind: str, record, spec: dict, ledger, rates: dict, out: Path,
              month: str = None, route: str = None, chunk: dict = None, replace: dict = None,
              redo: dict = None) -> dict:
    """Build an inert bundle under out/<job_id>/.

    The forecast is reserved on the ledger before anything is written. If the
    write fails, the partial directory is removed and the reservation settled
    at 0 units; the settled entry stays in the ledger, so a retry needs a new
    job_id. spec['compute'] (measured steps, items, decode_s, export_s) is required.

    chunk = {"index", "of", "group", "start", "stop"} builds items [start, stop) of the
    validated full job as its own job chunk_job_id(group, index, of) (narration, stills only);
    its job.json and build manifest carry chunk = {"index", "of", "group"}.
    replace = {"job_json", "build", "k"} rebuilds a closed/superseded chunk's exact slice as
    replacement_job_id(group, index, of, k), with the same chunk block.
    redo = {"job_json", "build", "unit_keys", "k"} builds only those units of a narration job (or
    chunk) as redo_job_id(source, k) (_redo_plan); its job.json and manifest carry redo.
    """
    if kind not in KINDS:
        raise ValueError(f"unknown job kind: {kind!r}")
    # the policy binds every route of the builder, the chunk replacement that skips _plan included
    refpolicy.check_job(getattr(record, "root", None), kind, spec)
    if kind == "music" and spec.get("route") == "local":     # composed on this machine: no reservation, no notebook
        if chunk is not None or replace is not None or redo is not None:
            raise ValueError("a local music job is never chunked, replaced or redone")
        return _build_local_music(record, spec, Path(out))
    if (chunk is not None or replace is not None) and kind not in CHUNKED_KINDS:
        raise ValueError(f"{kind} jobs are never chunked")
    title = record.data["title_slug"]
    if redo is not None and (kind != "narration" or chunk is not None or replace is not None):
        raise ValueError("a redo is a plain narration job")
    if redo is not None:
        job_id = redo_job_id(redo["job_json"]["job_id"], redo["k"])
    elif replace is not None:
        chunk = replace["job_json"]["chunk"]
        job_id = replacement_job_id(chunk["group"], chunk["index"], chunk["of"], replace["k"])
    elif chunk is not None:
        job_id = chunk_job_id(chunk["group"], chunk["index"], chunk["of"])
    else:
        job_id = spec.get("job_id") or new_job_id(kind)
    if not _SAFE.fullmatch(job_id) or not _SAFE.fullmatch(title):
        raise ValueError("job_id and title slug must be lowercase letters, digits and hyphens")
    month = month or datetime.now(timezone.utc).strftime("%Y-%m")
    out = Path(out)
    job_dir = out / job_id
    try:
        out.resolve().relative_to(record.root.resolve())
    except ValueError:
        raise ValueError("out must be inside the record root") from None
    if job_dir.exists():
        raise FileExistsError(f"bundle already exists: {job_dir}")

    # Validate and forecast everything before any ledger or disk change.
    min_vram = min_vram_gib(spec)
    if kind == "film_clips":
        min_vram = film_min_vram(spec)
    gpu_fallback(kind, spec)     # validate the field before anything is reserved
    if kind == "reel_clips" and min_vram:
        raise ValueError("min_vram_gib applies to the Colab notebook jobs; reel_clips runs on the Wan "
                         "worker's own GPU profile")
    if kind == "reel_clips":
        _check_model(kind, spec, _load_wan_batch().w.MODEL)
        plan = {"compute": derive_compute(kind, spec, rates, job_items(kind, spec))}
        job = _reel_job(spec, job_id, forecast_seconds(plan["compute"], rates), rates[kind])
    elif replace is not None:
        plan = _replacement_plan(kind, replace["job_json"], replace["build"], rates)
    elif redo is not None:
        plan = _redo_plan(redo["job_json"], redo["build"], redo["unit_keys"], rates)
    else:
        plan = _plan(kind, record, spec, rates)
        if chunk is not None:
            plan = _chunk_plan(kind, plan, spec, rates, chunk)
    if kind == "film_clips" and gpu_seconds(plan["compute"], rates) > FILM_SESSION_S:
        raise ValueError(f"this film_clips job needs about {gpu_seconds(plan['compute'], rates):.0f} s, over one "
                         f"Colab session ({FILM_SESSION_S} s, the notebook's hard stop): split it "
                         "(split_film_spec; `job film_clips` splits a scene's spec itself)")
    units = forecast(plan["compute"], rates)    # the slower of the preferred and the fallback run
    gpu = None if kind == "reel_clips" else gpu_plan(kind, spec, min_vram, plan["compute"], rates)
    if kind in ROUTE_LEG_KINDS:   # lesson 3: refused here, before the reservation, never at request time
        legs = route_legs(kind, spec, min_vram, plan["compute"], rates)
        if legs:
            split = (f"split it into {legs['legs']} legs of at most {legs['per_leg']} candidates each and build each "
                     "leg as its own job" if legs["legs"] else "even one candidate does not fit: check rates.json")
            raise ValueError(f"this {kind} job's worst case is {legs['watchdog_s']} s ({legs['items']} candidates; the "
                             "longer of its preferred and fallback hard stops plus "
                             f"{modal_run_setup_s()} s set-up), past the RunPod/Modal route's limit of "
                             f"{legs['limit_s']} s: {split}. Nothing was reserved.")

    lexical = lexlint.spec_problems(kind, spec)   # lesson 15: "a bald crown" drew a king's crown
    if lexical:
        raise ValueError("the spec names a word the model can draw as an object (references/lexical-hazards.json): "
                         + " | ".join(lexical) + ". Nothing was reserved.")

    edition_id = (record.data.get("source") or {}).get("edition_id")
    root = Path(os.path.relpath(record.root.resolve(), ledger.path.parent.resolve())).as_posix()
    # BudgetExceeded: nothing written; the title cap is keyed by edition_id (R26)
    section_s = plan.get("payload", {}).get("section_s")
    intent = _section_s_build_intent(record, job_id, spec.get("route", "colab"), plan) if section_s else None
    if section_s:
        with ledger.locked():
            _section_s_ledger_check(record, ledger)
            ledger.reserve(title, month, units, job_id, edition_id=edition_id,
                           root=root if edition_id else None, route=route,
                           authority={"kind": "section_s", "authority_sha256": _SECTION_S_AUTHORITY,
                                      "contract_sha256": intent["runs"][-1]["contract_sha256"]})
    else:
        ledger.reserve(title, month, units, job_id, edition_id=edition_id,
                       root=root if edition_id else None, route=route)   # ordinary bytes/call unchanged
    if section_s:
        _section_s_save_register(record, intent, "build_intent")
    extra = {k: plan[k] for k in ("chunk", "redo") if k in plan}
    section_s = plan.get("payload", {}).get("section_s")
    if section_s:
        extra.update(section_s_authority=_SECTION_S_AUTHORITY, section_s_route=spec.get("route", "colab"))
    artifacts = list(record.data["artifacts"])
    try:  # the bundle and its record artifact are written together, or neither stays
        if kind == "reel_clips":
            result = _write_reel(job, spec, job_dir)
        else:
            result = _write_notebook_bundle(kind, plan, job_id, title, job_dir,
                                            gpu["deadline_seconds"], min_vram, gpu)
        result.update(job_id=job_id, forecast_units=units)
        if section_s:
            extra.update(section_s_inputs_sha256=hashlib.sha256(Path(result["inputs_zip"]).read_bytes()).hexdigest(),
                         section_s_manifest_sha256=hashlib.sha256(Path(result["manifest"]).read_bytes()).hexdigest())
        record.add_artifact("colab_job", Path(result["notebook"]), {
            **extra, "job_id": job_id, "job_kind": kind, "forecast_units": units, "month": month,
            "inputs_zip": Path(result["inputs_zip"]).resolve().relative_to(
                record.root.resolve()).as_posix(),
            "manifest": Path(result["manifest"]).resolve().relative_to(
                record.root.resolve()).as_posix()})
    except BaseException:
        shutil.rmtree(job_dir, ignore_errors=True)
        if len(record.data["artifacts"]) != len(artifacts):
            record.data["artifacts"] = artifacts  # the save failed: drop the in-memory artifact
            try:
                record._save()
            except Exception:
                pass
        try:
            ledger.settle(job_id, 0)  # release the reservation; nothing ran
        except Exception:
            pass  # never mask the original error
        raise
    basis = {"rate_basis": plan["rate_basis"]} if "rate_basis" in plan else {}
    record.event("job", "built", {"job_id": job_id, "kind": kind, "forecast_units": units, **extra, **basis})
    if section_s:
        _section_s_finish_build(record, job_id, result)
    return {"job_id": job_id, "notebook": result["notebook"],
            "inputs_zip": result["inputs_zip"], "manifest": result["manifest"],
            "forecast_units": units, **basis}


def _build_local_music(record, spec: dict, out: Path) -> dict:
    """The inert bundle of a locally composed music job (compose.COMPOSER, route "local"): inputs.zip with job.json
    (the arc and the scene, so the inputs hash binds them) and build-manifest.json, no notebook and no ledger entry
    (0 CU, 0 gpu seconds). The record's colab_job artifact is the build manifest. compose.render writes the outputs."""
    from . import compose
    title = record.data["title_slug"]
    job_id = spec.get("job_id") or new_job_id("music")
    if not _SAFE.fullmatch(job_id) or not _SAFE.fullmatch(title):
        raise ValueError("job_id and title slug must be lowercase letters, digits and hyphens")
    try:
        out.resolve().relative_to(record.root.resolve())
    except ValueError:
        raise ValueError("out must be inside the record root") from None
    sid, seconds, arc = spec.get("scene"), spec.get("seconds"), spec.get("arc")
    compose.check_arc(arc, sid, seconds)
    job_dir = out / job_id
    if job_dir.exists():
        raise FileExistsError(f"bundle already exists: {job_dir}")
    items = [{"key": key, "role": role, "seed": int(arc["motif"]["seed"]) + k, "duration_s": float(seconds)}
             for k, (role, key) in enumerate(compose.stem_keys(arc, sid).items())]
    compute = {"cu": 0, "gpu_seconds": 0}
    kit_sha = hashlib.sha256((compose.KIT / "manifest.json").read_bytes()).hexdigest()
    job_json = {"schema": JOB_SCHEMA, "kind": "music", "job_id": job_id, "title": title, "model": compose.COMPOSER,
                "repo": compose.COMPOSER, "route": "local", "runner": "local", "compute": compute, "scene": sid,
                "seconds": float(seconds), "items": items, "arc": arc, "edges": list(spec.get("edges") or []),
                "kit": {"manifest_sha256": kit_sha}}
    archive = _zip_bytes({"job.json": (json.dumps(job_json, indent=2, sort_keys=True) + "\n").encode("utf-8")})
    zip_sha = hashlib.sha256(archive).hexdigest()
    manifest = {"schema": "earnalism.audiovisual-build.v1", "job_id": job_id, "kind": "music", "title": title,
                "inputs_sha256": zip_sha, "model": {"repo": compose.COMPOSER, "revision": f"kit:{kit_sha}"},
                "route": "local", "runner": "local", "compute": compute, "authority_created": False}
    if built_from():
        manifest["built_from"] = dict(built_from())
    job_dir.mkdir(parents=True)
    paths = {"inputs_zip": job_dir / "inputs.zip", "manifest": job_dir / "build-manifest.json"}
    paths["inputs_zip"].write_bytes(archive)
    paths["manifest"].write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    artifacts = list(record.data["artifacts"])
    try:
        record.add_artifact("colab_job", paths["manifest"], {
            "job_id": job_id, "job_kind": "music", "forecast_units": 0.0, "route": "local",
            "month": datetime.now(timezone.utc).strftime("%Y-%m"),
            "inputs_zip": paths["inputs_zip"].resolve().relative_to(record.root.resolve()).as_posix(),
            "manifest": paths["manifest"].resolve().relative_to(record.root.resolve()).as_posix()})
    except BaseException:
        shutil.rmtree(job_dir, ignore_errors=True)
        record.data["artifacts"] = artifacts
        raise
    record.event("job", "built", {"job_id": job_id, "kind": "music", "forecast_units": 0.0, "route": "local"})
    return {"job_id": job_id, "notebook": str(paths["manifest"]), "inputs_zip": str(paths["inputs_zip"]),
            "manifest": str(paths["manifest"]), "forecast_units": 0.0}


@functools.lru_cache(maxsize=1)
def built_from():
    """The toolkit code a job was built with: {"commit": the git commit of this checkout, "dirty": whether any file
    under the toolkit's software folder differs from that commit}. None outside a git checkout or without git, so a
    build never fails for it. It names the builder's code only: a title's own files change with every build."""
    here = Path(__file__).resolve().parents[1]
    try:
        commit = subprocess.run(["git", "-C", str(here), "rev-parse", "HEAD"], capture_output=True, text=True, timeout=10)
        status = subprocess.run(["git", "-C", str(here), "status", "--porcelain", "--", "."], capture_output=True,
                                text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    sha = commit.stdout.strip()
    if commit.returncode != 0 or status.returncode != 0 or not re.fullmatch(r"[0-9a-f]{40,64}", sha):
        return None
    return {"commit": sha, "dirty": bool(status.stdout.strip())}


def resume_notebook(notebook: Path, out: Path, deadline_s: float, resume_id: str, keys: list,
                    fallback_deadline_s: float = None) -> Path:
    """A copy of a film_clips notebook for a resumed session of the SAME job (same job id, inputs.zip and Drive
    folder, so done.json skips the finished clips): only its hard stops are re-armed, at `deadline_s` (and, for a
    notebook with an L4 fallback, `fallback_deadline_s`), the seconds the resume ledger entry `resume_id` reserved
    for the remaining `keys`."""
    nb = json.loads(Path(notebook).read_text(encoding="utf-8"))
    hit = 0
    for cell in nb["cells"]:
        src = "".join(cell["source"]) if isinstance(cell["source"], list) else cell["source"]
        new = re.sub(r"^DEADLINE_SECONDS = \d+$", f"DEADLINE_SECONDS = {int(deadline_s)}", src, flags=re.M)
        new = re.sub(r"^FALLBACK_DEADLINE_SECONDS = \d+$", "FALLBACK_DEADLINE_SECONDS = "
                     f"{int(deadline_s if fallback_deadline_s is None else fallback_deadline_s)}", new, flags=re.M)
        if cell["cell_type"] == "markdown" and "**Hard stop:**" in new:
            new = re.sub(r"\*\*Hard stop:\*\* \d+ s", f"**Hard stop:** {int(deadline_s)} s", new)
            new = re.sub(r"the hard stop becomes \d+ s", "the hard stop becomes " + str(int(
                deadline_s if fallback_deadline_s is None else fallback_deadline_s)) + " s", new)
            new += (f"\n**Resumed session `{resume_id}`:** run this notebook only after the first session stopped; the "
                    f"Drive folder's done.json skips every finished clip. It may make: {', '.join(keys)}.\n")
        hit += new != src
        cell["source"] = new.splitlines(keepends=True)
    if not hit:
        raise ValueError(f"{notebook} has no DEADLINE_SECONDS to re-arm")
    Path(out).write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return Path(out)


def _write_notebook_bundle(kind, plan, job_id, title, job_dir: Path, deadline_s: float,
                           min_vram: int = 0, gpu: dict = None) -> dict:
    job_json = {"schema": JOB_SCHEMA, "kind": kind, "job_id": job_id, "title": title,
                "model": plan["repo"], **plan["payload"]}
    for k in ("chunk", "redo"):
        if k in plan:
            job_json[k] = plan[k]
    archive = _zip_bytes({"job.json": (json.dumps(job_json, indent=2, sort_keys=True)
                                       + "\n").encode("utf-8"), **plan.get("files", {})})
    zip_sha = hashlib.sha256(archive).hexdigest()
    nb = _notebook(kind, job_id, title, zip_sha, plan["repo"], plan["revision"],
                   plan["steps"], _TEMPLATES / f"{kind}_cell.py.txt", deadline_s, min_vram, plan.get("clip_s"),
                   sfx=bool(plan["payload"].get("sfx")), fallback=(gpu or {}).get("l4_settings"),
                   release_check=plan["payload"].get("release_check"), section_s=plan["payload"].get("section_s"))
    manifest = {"schema": "earnalism.audiovisual-build.v1", "job_id": job_id, "kind": kind,
                "title": title, "inputs_sha256": zip_sha,
                "notebook_sha256": hashlib.sha256(nb).hexdigest(),
                "model": {"repo": plan["repo"], "revision": plan["revision"]},
                "drive_dir": f"{DRIVE_ROOT}/{title}/{job_id}",
                "deadline_seconds": int(deadline_s), "min_vram_gib": min_vram,
                "authority_created": False}
    if plan["payload"].get("section_s"):
        manifest["section_s"] = {"authority_sha256": _SECTION_S_AUTHORITY,
                                 "instructions": {item["variant"]: {"instruction": item["instruction"],
                                     "sha256": item["instruction_sha256"], "keep_clause": item["keep_clause"]}
                                                  for item in plan["payload"]["items"]}}
    if gpu:
        manifest["gpu"] = {"preferred": gpu["preferred"], "fallback": gpu["fallback"],
                           "l4_settings": gpu["l4_settings"]}
    if "generation" in plan["payload"]:
        manifest["generation"] = plan["payload"]["generation"]
    if "mask_repo" in plan:
        manifest["mask_model"] = {"repo": plan["mask_repo"], "revision": "resolved-at-run-time"}
    if "period_check" in plan:
        manifest["checked_lexicon"] = {"period": plan["period_check"]["period"],
                                       "sha256": plan["period_check"]["sha256"],
                                       "bible": plan["period_check"]["bible"]}   # None: prompts only
        if plan["period_check"]["overridden"]:
            manifest["checked_lexicon"]["overridden"] = plan["period_check"]["overridden"]
    if "licences" in plan:
        manifest["licences"] = plan["licences"]
    if "diffusers" in plan:
        manifest["diffusers"] = plan["diffusers"]
    if "rate_basis" in plan:   # a forecast rate (rates.json row unmeasured) is never shown as measured
        manifest["rate_basis"] = plan["rate_basis"]
    for k in ("chunk", "redo"):
        if k in plan:
            manifest[k] = plan[k]
    if built_from():   # the commit of the toolkit code that built this notebook, and whether that code was changed
        manifest["built_from"] = dict(built_from())
    job_dir.mkdir(parents=True)
    paths = {"notebook": job_dir / f"{kind}.ipynb", "inputs_zip": job_dir / "inputs.zip",
             "manifest": job_dir / "build-manifest.json"}
    paths["notebook"].write_bytes(nb)
    paths["inputs_zip"].write_bytes(archive)
    paths["manifest"].write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n",
                                 encoding="utf-8")
    return paths


def _write_reel(job: dict, spec: dict, job_dir: Path) -> dict:
    builder = _load_wan_builder()
    with tempfile.TemporaryDirectory() as tmp:
        job_path = Path(tmp) / "job.json"
        job_path.write_text(json.dumps(job, indent=2), encoding="utf-8")
        art = Path(tmp) / "art"  # the batch's images, from one or several art_dir folders
        art.mkdir()
        for name, path in art_images(spec).items():
            shutil.copyfile(path, art / name)
        notebook = builder.build(job_dir, job_path, art)
    return {"notebook": Path(notebook), "inputs_zip": job_dir / "wan22-batch-inputs.zip",
            "manifest": job_dir / "build-manifest.json"}
