"""The batched film estimate (owner decision C, 30 Nov 2026): what a whole film's stills and film_clips cost before any
GPU job runs, priced with the forecast functions the real jobs use (colab_jobs.derive_compute, budget.gpu_seconds,
budget.forecast, modal_run.usd_estimate).

Stills of every scene are batched into chunks of at most colab_jobs.MAX_CHUNK_SECONDS; film_clips (every clip of every
Wan shot, continuations included, plus the depth map of every glide still) into sessions of at most
colab_jobs.FILM_SESSION_S. A chain of clips stays in one session. `split` puts the jobs on Modal in order while they fit
the title's remaining Modal cap and the rest on Colab (the owner's 30 Nov "Keep the caps; rest on Colab"). Pure: reads
nothing and writes nothing.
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


def _price(job: dict, rates: dict) -> dict:
    seconds = budget.gpu_seconds(job, rates)
    gpus = [GPU_NAMES[job.get("gpu", "l4")]]
    return {"kind": job["kind"], "seconds": round(seconds, 1), "usd": modal_run.usd_estimate(seconds, gpus, rates),
            "cu": budget.forecast(job, rates)}


def _stills_jobs(images: int, rates: dict) -> list:
    """The stills jobs of `images` images: as many as the chunk limit allows per job, the rest in further chunks."""
    def job(k):
        return colab_jobs.derive_compute("stills", {}, rates, k)
    per = 1
    while per < images and budget.gpu_seconds(job(per + 1), rates) <= colab_jobs.MAX_CHUNK_SECONDS:
        per += 1
    out, left = [], images
    while left > 0:
        k = min(per, left)
        out.append(_price(job(k), rates))
        left -= k
    return out


def _clips_job(chains: list, depth: int, rates: dict) -> dict:
    """One film_clips session: chains [(key, clips, wan_res)] and `depth` glide stills' depth maps, as cli._scene_usd
    prices a scene's film_clips job."""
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
    return film


def _clips_jobs(chains: list, depth: int, rates: dict) -> list:
    """film_clips sessions of at most FILM_SESSION_S: whole chains first, then the depth maps, in order."""
    sessions, cur, cur_depth = [], [], 0

    def fits(ch, d):
        return budget.gpu_seconds(_clips_job(ch, d, rates), rates) <= colab_jobs.FILM_SESSION_S
    for ch in chains:
        if cur and not fits(cur + [ch], 0):
            sessions.append((cur, 0))
            cur = []
        cur.append(ch)
    for _ in range(depth):
        if (cur or cur_depth) and not fits(cur, cur_depth + 1):
            sessions.append((cur, cur_depth))
            cur, cur_depth = [], 0
        cur_depth += 1
    if cur or cur_depth:
        sessions.append((cur, cur_depth))
    return [_price(_clips_job(ch, d, rates), rates) for ch, d in sessions]


def estimate(plans: dict, rates: dict, candidates: int = 3, wan_res: str = "896x512") -> dict:
    """{stills_usd, clips_usd, usd, cu, stills_jobs, clips_jobs, shots, wan_shots, wan_clips, glides, candidates, jobs}
    of a film: `plans` {scene_id: shot plan or R1-minimum plan}; every shot has one still of `candidates` images; a Wan
    shot of an R1-minimum plan is priced at `wan_res`. ValueError when rates.json lacks a measured rate."""
    if isinstance(candidates, bool) or not isinstance(candidates, int) or not 1 <= candidates <= colab_jobs.MAX_CANDIDATES:
        raise ValueError(f"candidates must be 1 to {colab_jobs.MAX_CANDIDATES}, not {candidates!r}")
    shots, chains, glides = 0, [], 0
    for sid in sorted(plans):
        for n, (s, e, motion, clips, res) in enumerate(_shots(plans[sid], wan_res), 1):
            shots += 1
            if motion == "wan":
                chains.append((f"{sid}-{n}".lower(), clips, res))
            elif motion == "glide":
                glides += 1
    stills = _stills_jobs(candidates * shots, rates) if shots else []
    clips = _clips_jobs(chains, glides, rates) if chains or glides else []
    out = {"stills_usd": round(sum(j["usd"] for j in stills), 4), "clips_usd": round(sum(j["usd"] for j in clips), 4),
           "stills_jobs": len(stills), "clips_jobs": len(clips), "shots": shots, "wan_shots": len(chains),
           "wan_clips": sum(c for _, c, _ in chains), "glides": glides, "candidates": candidates, "wan_res": wan_res,
           "jobs": stills + clips}
    out["usd"] = round(out["stills_usd"] + out["clips_usd"], 4)
    out["cu"] = round(sum(j["cu"] for j in out["jobs"]), 3)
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
