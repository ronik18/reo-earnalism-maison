"""The film estimate (owner decision C, 30 Nov 2026; film-wide shape and reserve, episodic films plan Task 1, D1 and D3):
what a whole film's stills and film_clips cost before any GPU job runs, priced as the film-wide build makes and
reserves them.

The film is built as ONE stills job and ONE film_clips job (ids <slug>-stills-fNN and <slug>-film-clips-fNN): every
scene's shots are stills of one job, cut into chunks of at most colab_jobs.MAX_CHUNK_SECONDS as `job` cuts it
(colab_jobs.chunk_sizes, ids <id>-c<i>of<n>, each chunk derived as colab_jobs._chunk_plan derives it); every Wan shot is
`takes` full chains of clips (continuations included; take 2 starts from the same still, key <shot>-t2) and every glide
still has a depth map, all in film_clips sessions of at most colab_jobs.FILM_SESSION_S as colab_jobs.split_film_spec
packs them (whole chains in order, the depth stills in the first session, ids <id>-<k>). One set-up (decode, export, the
stills gate, the depth model) per job, not one per scene. CU is budget.forecast of each job's compute block, US$
modal_run.usd_estimate of its budget.gpu_seconds. The owner's figure is that first pass plus a RESERVE of RESERVE_SHARE
of it, in the same dict, so the sha256 the owner records covers it. `split` puts the first pass's jobs on Modal in order
while they fit the title's remaining Modal cap and the rest on Colab (the owner's 30 Nov "Keep the caps; rest on
Colab"). Pure: reads nothing and writes nothing.
"""
import hashlib
import json

from . import budget, colab_jobs, modal_run, shotplan

GPU_NAMES = {"l4": "L4", "a100": "A100-40GB"}
RESERVE_SHARE = 0.25   # owner answer 3 (2 Dec 2026): automatic remakes inside 25 % of the first pass
WAN_TAKES = 2          # a Wan shot's first pass: two full chains (the recipe's lower bound of 2-3 seeds)
MAX_TAKES = 3


# A hosted shot (shotplan motion "hosted", references/hosted-clips.md) is priced here as a still shot only: its clip costs
# vidIQ credits (hosted.py caps them per film and month), never Colab/Modal CU, so it adds no Wan clip and no chain.
# A sketch shot (motion "sketch", film-recipe.md "Sketch shots") is drawn locally from a photograph: no still, no clip, 0 CU.
def _shots(plan: dict, wan_res: str) -> list:
    """[(start, end, motion, clips, wan_res)] of a shot plan (shotplan.plan) or an R1-minimum plan (scenevoice.r1_min)."""
    shots = plan.get("shots") or []
    if shots and isinstance(shots[0], dict):
        clips = shotplan.wan_clips_needed(plan)
        return [(s["start"], s["end"], s["motion"], clips.get(s["n"], 0), s.get("wan_res") or wan_res) for s in shots]
    return [(s, e, m, c, wan_res) for s, e, m, c in shots]


def router_worst_usd(job: dict, rates: dict) -> float:
    """The worst case the router admits and modal-request reserves for a job of this compute (`job`, as
    colab_jobs.derive_compute gives it), exactly as the build writes the job: colab_jobs.gpu_plan's hard stops (the spec
    the estimate prices: no min_vram_gib of its own, so a film_clips job takes the L4 floor), then modal_run.plan's
    worst_usd: modal_run.usd_forecast of the build manifest for a BUILD_GPU_KINDS job, else modal_run.modal_cost of the
    hard stop plus TIMEOUT_MARGIN_S on the kind's GPU. ValueError when rates.json lacks a Modal rate."""
    kind = job["kind"]
    min_vram = colab_jobs.film_min_vram({}) if kind == "film_clips" else colab_jobs.min_vram_gib({})
    gpu = colab_jobs.gpu_plan(kind, {}, min_vram, job, rates)
    if kind in modal_run.BUILD_GPU_KINDS:
        return modal_run.usd_forecast({"deadline_seconds": gpu["deadline_seconds"], "min_vram_gib": min_vram,
                                       "gpu": {k: gpu[k] for k in ("preferred", "fallback", "l4_settings")}}, rates)
    return modal_run.modal_cost(gpu["deadline_seconds"] + modal_run.TIMEOUT_MARGIN_S, modal_run.gpu_for_kind(kind))


def _price(job: dict, rates: dict, scenes: list, name: str, worst: bool = False) -> dict:
    seconds = budget.gpu_seconds(job, rates)
    gpus = [GPU_NAMES[job.get("gpu", "l4")]]
    out = {"scenes": scenes, "job": name, "kind": job["kind"], "seconds": round(seconds, 1),
           "usd": modal_run.usd_estimate(seconds, gpus, rates), "cu": budget.forecast(job, rates)}
    if worst:   # only on request: the estimate the owner's film-estimate decision binds never carries it
        out["worst_usd"] = round(router_worst_usd(job, rates), 6)
    return out


def _stills_jobs(scenes: list, images: int, rates: dict, name: str, worst: bool = False) -> list:
    """The film's stills job of `images` images, as `job stills` builds it: one job, or chunks of at most
    MAX_CHUNK_SECONDS (chunk_sizes), each chunk's compute derived for its own item count (its own set-up)."""
    full = colab_jobs.derive_compute("stills", {}, rates, images)
    sizes = colab_jobs.chunk_sizes(full, rates)
    return [_price(colab_jobs.derive_compute("stills", {}, rates, k), rates, scenes,
                   name if len(sizes) == 1 else colab_jobs.chunk_job_id(name, i, len(sizes)), worst)
            for i, k in enumerate(sizes, 1)]


def _clips_job(chains: list, depth: int, rates: dict) -> dict:
    """One film_clips session: chains [(key, clips, wan_res, image)] and `depth` glide stills' depth maps, derived as
    colab_jobs.derive_compute derives the session's spec (a depth-only session: its set-up and the maps, no clip).
    A second take names the first take's still as its image, so the still and its depth map count once."""
    items = []
    for key, clips, res, image in chains:
        w, h = (int(x) for x in res.split("x"))
        for k in range(clips):
            items.append({"key": key if k == 0 else f"{key}-c{k}", "image": image if k == 0 else None,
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


def _clips_jobs(scenes: list, chains: list, depth: int, rates: dict, name: str, worst: bool = False) -> list:
    """The film's film_clips job as `job film_clips` builds it (colab_jobs.split_film_spec): whole chains packed in
    order into sessions of at most FILM_SESSION_S, the film's depth stills in the first session; one session is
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
    return [_price(_clips_job(chs, depth if k == 1 else 0, rates), rates, scenes,
                   name if len(sessions) == 1 else f"{name}-{k}", worst) for k, chs in enumerate(sessions, 1)]


def estimate(plans: dict, rates: dict, candidates: int = 1, wan_res: str = "896x512", takes: int = WAN_TAKES,
             film: int = 1, slug: str = "", worst: bool = False) -> dict:
    """{stills_usd, clips_usd, usd, cu, stills_jobs, clips_jobs, shots, wan_shots, wan_clips, glides, candidates, takes,
    shape, reserve, figure_usd, figure_cu, wan_res, jobs} of film number `film`: `plans` {scene_id: shot plan or
    R1-minimum plan}; every shot has one still of `candidates` images; a Wan shot is `takes` full chains of its clips
    (`wan_clips` counts them all), a glide shot one depth map; a Wan shot of an R1-minimum plan is priced at `wan_res`.
    `jobs` are the film-wide jobs the build makes (the stills job's chunks, then the film_clips sessions), each
    {scenes, job, kind, seconds, usd, cu}, ids <slug>-stills-f<NN> and <slug>-film-clips-f<NN>; usd and cu are their
    sums (the first pass). `reserve` {share, cu, usd} is RESERVE_SHARE of the first pass; figure_usd and figure_cu are
    the first pass plus the reserve: the figure the owner decides on. With `worst`, each job also carries `worst_usd`
    (router_worst_usd: what the router may reserve for it) and the estimate their sum `worst_usd`; without_worst gives
    back the estimate without them (the same dict and sha256). ValueError when rates.json lacks a measured rate or a
    Wan chain alone overruns a session."""
    if isinstance(candidates, bool) or not isinstance(candidates, int) or not 1 <= candidates <= colab_jobs.MAX_CANDIDATES:
        raise ValueError(f"candidates must be 1 to {colab_jobs.MAX_CANDIDATES}, not {candidates!r}")
    if isinstance(takes, bool) or not isinstance(takes, int) or not 1 <= takes <= MAX_TAKES:
        raise ValueError(f"takes must be 1 to {MAX_TAKES}, not {takes!r}")
    shots = wan_shots = wan_clips = glides = 0
    chains, scenes = [], sorted(plans)
    for sid in scenes:
        rows = _shots(plans[sid], wan_res)
        for n, (_, _, motion, clips, res) in enumerate(rows, 1):
            key = f"{sid}-{n}".lower()
            if motion == "wan":
                wan_shots += 1
                chains += [(key if t == 1 else f"{key}-t2", clips, res, f"{key}.png") for t in range(1, takes + 1)]
                wan_clips += takes * clips
        glides += sum(1 for r in rows if r[2] == "glide")
        shots += sum(1 for r in rows if r[2] != "sketch")   # a stills candidate per shot that has a still
    prefix = f"{slug}-" if slug else ""
    jobs = []
    if shots:
        jobs += _stills_jobs(scenes, candidates * shots, rates, f"{prefix}stills-f{film:02d}", worst)
    if chains or glides:   # a film of glides only still runs a depth-only film_clips job
        jobs += _clips_jobs(scenes, chains, glides, rates, f"{prefix}film-clips-f{film:02d}", worst)
    stills = [j for j in jobs if j["kind"] == "stills"]
    clips = [j for j in jobs if j["kind"] == "film_clips"]
    out = {"stills_usd": round(sum(j["usd"] for j in stills), 4), "clips_usd": round(sum(j["usd"] for j in clips), 4),
           "stills_jobs": len(stills), "clips_jobs": len(clips), "shots": shots, "wan_shots": wan_shots,
           "wan_clips": wan_clips, "glides": glides, "candidates": candidates, "takes": takes, "shape": "film",
           "wan_res": wan_res, "jobs": jobs}
    out["usd"] = round(out["stills_usd"] + out["clips_usd"], 4)
    out["cu"] = round(sum(j["cu"] for j in jobs), 3)
    out["reserve"] = {"share": RESERVE_SHARE, "cu": round(RESERVE_SHARE * out["cu"], 3),
                      "usd": round(RESERVE_SHARE * out["usd"], 4)}
    out["figure_usd"] = round(out["usd"] + out["reserve"]["usd"], 4)
    out["figure_cu"] = round(out["cu"] + out["reserve"]["cu"], 3)
    if worst:
        out["worst_usd"] = round(sum(j["worst_usd"] for j in jobs), 4)
    return out


def without_worst(est: dict) -> dict:
    """The estimate without the router's worst case (estimate(worst=True)): exactly estimate(worst=False), so its sha256
    is the one film-estimate and its owner decision bind."""
    out = {k: v for k, v in est.items() if k != "worst_usd"}
    out["jobs"] = [{k: v for k, v in j.items() if k != "worst_usd"} for j in est["jobs"]]
    return out


def at_worst(est: dict) -> dict:
    """The estimate (worst=True) with each job priced at its worst_usd, the shape `split` reads: split then routes the
    jobs as the router admits them (a job on Modal while its worst case fits what the title has left)."""
    return {"jobs": [{**j, "usd": j["worst_usd"]} for j in est["jobs"]], "reserve": est["reserve"]}


def split(est: dict, modal_left_usd: float) -> dict:
    """The owner's route for the figure: the first pass's jobs on Modal in order while they fit the title's remaining
    Modal cap, the rest on Colab; then the reserve. A fix job is whole, so what Modal has left after the first pass
    is usable only if all of the reserve fits it (reserve_on_modal_usd); otherwise the reserve's CU is Colab's
    (the month check counts it). {modal_usd, modal_jobs, colab_cu, colab_jobs, reserve_on_modal_usd}."""
    modal, colab, spent = [], [], 0.0
    for j in est["jobs"]:
        if not colab and spent + j["usd"] <= modal_left_usd + 1e-9:
            modal.append(j)
            spent += j["usd"]
        else:
            colab.append(j)
    reserve = est["reserve"]
    on_modal = not colab and spent + reserve["usd"] <= modal_left_usd + 1e-9
    return {"modal_usd": round(spent, 4), "modal_jobs": len(modal),
            "colab_cu": round(sum(j["cu"] for j in colab) + (0.0 if on_modal else reserve["cu"]), 3),
            "colab_jobs": len(colab), "reserve_on_modal_usd": reserve["usd"] if on_modal else 0.0}


def sha256(est: dict) -> str:
    return hashlib.sha256(json.dumps(est, sort_keys=True).encode()).hexdigest()
