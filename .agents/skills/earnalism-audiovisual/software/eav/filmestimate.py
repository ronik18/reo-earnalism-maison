"""The film estimate (owner decision C, 30 Nov 2026): what a whole film's stills and film_clips cost before any GPU
job runs, priced as the build makes and reserves them.

orchestrate builds ONE job per scene and kind, <slug>-<kind>-<scene> (`job` binds a spec to one scene), so the estimate
prices exactly those jobs, each with its own set-up (decode, export, the stills gate, the depth model): a scene's stills
job (candidates x shots images), cut into chunks of at most colab_jobs.MAX_CHUNK_SECONDS as `job` cuts it
(colab_jobs.chunk_sizes, each chunk derived as colab_jobs._chunk_plan derives it); and its film_clips job (every clip
of every Wan shot, continuations included, and the depth map of every glide still), split into sessions of at most
colab_jobs.FILM_SESSION_S as colab_jobs.split_film_spec splits it (whole chains in order, the depth stills in the first
session). Nothing is batched across scenes. CU is budget.forecast of each job's compute block, US$ modal_run.usd_estimate
of its budget.gpu_seconds. `split` puts the jobs on Modal in order while they fit the title's remaining Modal cap and
the rest on Colab (the owner's 30 Nov "Keep the caps; rest on Colab"). Pure: reads nothing and writes nothing.
"""
import hashlib
import json

from . import budget, colab_jobs, modal_run, shotplan

GPU_NAMES = {"l4": "L4", "a100": "A100-40GB"}


def _shots(plan: dict, wan_res: str) -> list:
    """[(start, end, motion, clips, wan_res)] of a shot plan (shotplan.plan) or an R1-minimum plan (scenevoice.r1_min)."""
    shots = plan.get("shots") or []
    if shots and isinstance(shots[0], dict):
        clips = shotplan.wan_clips_needed(plan)
        return [(s["start"], s["end"], s["motion"], clips.get(s["n"], 0), s.get("wan_res") or wan_res) for s in shots]
    return [(s, e, m, c, wan_res) for s, e, m, c in shots]


def _price(job: dict, rates: dict, scene: str, name: str) -> dict:
    seconds = budget.gpu_seconds(job, rates)
    gpus = [GPU_NAMES[job.get("gpu", "l4")]]
    return {"scene": scene, "job": name, "kind": job["kind"], "seconds": round(seconds, 1),
            "usd": modal_run.usd_estimate(seconds, gpus, rates), "cu": budget.forecast(job, rates)}


def _stills_jobs(scene: str, images: int, rates: dict) -> list:
    """One scene's stills job of `images` images, as `job stills` builds it: one job, or chunks of at most
    MAX_CHUNK_SECONDS (chunk_sizes), each chunk's compute derived for its own item count (its own set-up)."""
    full = colab_jobs.derive_compute("stills", {}, rates, images)
    sizes = colab_jobs.chunk_sizes(full, rates)
    name = f"stills-{scene}"
    return [_price(colab_jobs.derive_compute("stills", {}, rates, k), rates, scene,
                   name if len(sizes) == 1 else colab_jobs.chunk_job_id(name, i, len(sizes)))
            for i, k in enumerate(sizes, 1)]


def _clips_job(chains: list, depth: int, rates: dict) -> dict:
    """One film_clips session: chains [(key, clips, wan_res)] and `depth` glide stills' depth maps, derived as
    colab_jobs.derive_compute derives the session's spec (a depth-only session: its set-up and the maps, no clip)."""
    items = []
    for key, clips, res in chains:
        w, h = (int(x) for x in res.split("x"))
        for k in range(clips):
            items.append({"key": key if k == 0 else f"{key}-c{k}", "image": f"{key}.png" if k == 0 else None,
                          "continue_from": None if k == 0 else (key if k == 1 else f"{key}-c{k - 1}"),
                          "seed": 0, "prompt": "x", "width": w, "height": h})
    film = colab_jobs.derive_compute("film_clips", {"items": items or [
        {"key": "depth", "image": "d.png", "seed": 0, "prompt": "x", "width": 1280, "height": 704}]}, rates,
        max(len(items), 1))
    rate = rates["film_clips"]
    if not items:   # depth maps only: the set-up and the maps, no clip
        film["hd"] = film["sd"] = 0
        film["depth_s"] = rate.get("depth_setup_s", colab_jobs.DEPTH_SETUP_S)
    film["depth_s"] += rate.get("depth_s_per_image", colab_jobs.DEPTH_S_PER_IMAGE) * depth
    film["items"] = len(items) + depth   # colab_jobs.job_items: every clip and every depth-only still
    return film


def _clips_jobs(scene: str, chains: list, depth: int, rates: dict) -> list:
    """One scene's film_clips job as `job film_clips` builds it (colab_jobs.split_film_spec): whole chains packed in
    order into sessions of at most FILM_SESSION_S, the scene's depth stills in the first session; one session is
    one job (<id>-<k> when split). ValueError when one chain alone does not fit a session, as the build refuses."""
    def secs(chs, first):
        return budget.gpu_seconds(_clips_job(chs, depth if first else 0, rates), rates)
    sessions, cur = [], []
    for ch in chains:
        if secs([ch], not sessions and not cur) > colab_jobs.FILM_SESSION_S:
            raise ValueError(f"the take from {ch[0]!r} ({ch[1]} clip(s)) alone needs more than one Colab session "
                             f"({colab_jobs.FILM_SESSION_S} s)")
        if cur and secs(cur + [ch], not sessions) > colab_jobs.FILM_SESSION_S:
            sessions.append(cur)
            cur = []
        cur.append(ch)
    sessions.append(cur)
    name = f"film-clips-{scene}"
    return [_price(_clips_job(chs, depth if k == 1 else 0, rates), rates, scene,
                   name if len(sessions) == 1 else f"{name}-{k}") for k, chs in enumerate(sessions, 1)]


def estimate(plans: dict, rates: dict, candidates: int = 3, wan_res: str = "896x512") -> dict:
    """{stills_usd, clips_usd, usd, cu, stills_jobs, clips_jobs, shots, wan_shots, wan_clips, glides, candidates, jobs}
    of a film: `plans` {scene_id: shot plan or R1-minimum plan}; every shot has one still of `candidates` images; a Wan
    shot of an R1-minimum plan is priced at `wan_res`. `jobs` are the per-scene jobs the build makes, in scene order
    (each scene's stills, then its film_clips), each {scene, job, kind, seconds, usd, cu}; the totals are their sums.
    ValueError when rates.json lacks a measured rate or a Wan chain alone overruns a session."""
    if isinstance(candidates, bool) or not isinstance(candidates, int) or not 1 <= candidates <= colab_jobs.MAX_CANDIDATES:
        raise ValueError(f"candidates must be 1 to {colab_jobs.MAX_CANDIDATES}, not {candidates!r}")
    shots = wan_shots = wan_clips = glides = 0
    jobs = []
    for sid in sorted(plans):
        rows = _shots(plans[sid], wan_res)
        chains = [(f"{sid}-{n}".lower(), clips, res) for n, (_, _, motion, clips, res) in enumerate(rows, 1)
                  if motion == "wan"]
        depth = sum(1 for r in rows if r[2] == "glide")
        shots, wan_shots, glides = shots + len(rows), wan_shots + len(chains), glides + depth
        wan_clips += sum(c for _, c, _ in chains)
        if rows:
            jobs += _stills_jobs(sid, candidates * len(rows), rates)
        if chains or depth:   # a scene of glides only still runs one depth-only job
            jobs += _clips_jobs(sid, chains, depth, rates)
    stills = [j for j in jobs if j["kind"] == "stills"]
    clips = [j for j in jobs if j["kind"] == "film_clips"]
    out = {"stills_usd": round(sum(j["usd"] for j in stills), 4), "clips_usd": round(sum(j["usd"] for j in clips), 4),
           "stills_jobs": len(stills), "clips_jobs": len(clips), "shots": shots, "wan_shots": wan_shots,
           "wan_clips": wan_clips, "glides": glides, "candidates": candidates, "wan_res": wan_res, "jobs": jobs}
    out["usd"] = round(out["stills_usd"] + out["clips_usd"], 4)
    out["cu"] = round(sum(j["cu"] for j in jobs), 3)
    return out


def split(est: dict, modal_left_usd: float) -> dict:
    """The owner's route: jobs on Modal in order while they fit the title's remaining Modal cap, the rest on Colab.
    {modal_usd, modal_jobs, colab_cu, colab_jobs}."""
    modal, colab, spent = [], [], 0.0
    for j in est["jobs"]:
        if not colab and spent + j["usd"] <= modal_left_usd + 1e-9:
            modal.append(j)
            spent += j["usd"]
        else:
            colab.append(j)
    return {"modal_usd": round(spent, 4), "modal_jobs": len(modal), "colab_cu": round(sum(j["cu"] for j in colab), 3),
            "colab_jobs": len(colab)}


def sha256(est: dict) -> str:
    return hashlib.sha256(json.dumps(est, sort_keys=True).encode()).hexdigest()
