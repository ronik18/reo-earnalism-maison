"""The pilot report's tables: who authors each file, how each act is made, how each wait is classified, and what the
dry walk leaves unproven. Pure data and small functions; nothing here runs a walk, reads a golden or touches a provider.

A transcript row is a dict: stage, gate, waiting_on, next, optional lang, optional setup (the category of a
Harness.setup step, a string starting with "setup:"), and acts: [{actor, what, via, wrote}]."""
import hashlib
import re
from pathlib import Path


# ---------------------------------------------------------------- snapshots
def snapshot(d) -> dict:
    """rel path -> sha256 of every file under `d`, ignoring __pycache__."""
    d = Path(d)
    out = {}
    for p in sorted(d.rglob("*")):
        if p.is_file() and "__pycache__" not in p.relative_to(d).parts:
            out[p.relative_to(d).as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


def diff(a: dict, b: dict) -> list:
    """The rel paths added or changed from snapshot `a` to `b`, sorted (a removal is not a write)."""
    return sorted(p for p, h in b.items() if a.get(p) != h)


# ---------------------------------------------------------------- who authors a file
# First match wins; a path no pattern matches was written by `make` itself.
ROLE_OF = [
    (r"(^|/)owner/rights\.json$", "owner"),
    (r"(^|/)maison/narration-only-approval\.json$", "owner"),
    (r"(^|/)docs/OWNER_TASKS\.md$", "owner"),
    (r"(^|/)choices-[^/]*\.json$", "owner"),
    (r"(^|/)shots/[^/]*\.approved\.json$", "reviewer"),
    (r"(^|/)quality/shots/review-(?!requests?-|sheet-)", "root"),   # root's review; make writes the request and sheets
    (r"(^|/)quality/episode-review-\d+\.json$", "root"),            # root's turn review; make writes the request
    (r"(^|/)episode-names\.json$", "root"),
    (r"(^|/)elevenlabs-ledger\.json$", "root"),
    (r"(^|/)eleven-audio-", "root"),
    (r"(^|/)scripts-", "root"),
    (r"(^|/)specs/", "operator"),
    (r"(^|/)shots/[^/]*\.input\.json$", "operator"),
    (r"(^|/)orchestrate\.json$", "operator"),
    (r"(^|/)maison/[^/]*\.draft\.json$", "operator"),
    # make's own files beside the compute media (reconciled with the real walk, P6 Task 4): the Modal request make
    # writes (the provider only marks it done), a derived language's adopted copies of the source's media, and what
    # make derives from imported media (a clip's contact sheet and motion verdict, the cue's pick)
    (r"(^|/)modal-requests/", "make"),
    (r"(^|/)(stills|film_clips|music)/adopt-[^/]+/", "make"),
    (r"\.contact\.png$|\.motion\.json$|(^|/)cue-pick\.json$", "make"),
    (r"(^|/)(stills|film_clips|music)/", "compute"),
]
_ROLE_RX = [(re.compile(rx), role) for rx, role in ROLE_OF]


def role_of(path: str) -> str:
    for rx, role in _ROLE_RX:
        if rx.search(path):
            return role
    return "make"


# ---------------------------------------------------------------- how an act is made
# Regexes over the actor log's `what`; first match wins. Operator waits log the first 60 characters of the wait text,
# so via_of is given the whole wait text too and matches that when `what` is its prefix.
VIA = [
    (r"^The operator writes the spoken closing words", "file"),   # "closing" written into orchestrate.json by hand
    (r"^closing$", "file"),
    (r"^as_imported$", "stub"),                         # the harness's stand-in for the real import (STANDINS)
    (r"^G1$", "file"),                                  # the rights evidence or script sign-off, copied in
    (r"^factcheck$", "file"),
    (r"^G3( \w+)?$", "file"),                           # the narration approval line and file
    (r"^(G2|G5|ESTIMATE)( \w+)?$", "cli"),
    (r"^(confirm|pick|promo|waive) ", "cli"),
    (r"^fix [\w.]+$", "cli"),
    (r"^film$", "cli"),
    (r"^approve ", "cli"),
    (r"^review \S+$", "file"),                          # root's adherence review, written as root's session writes it
    (r"^order \w+ \d+$", "stub"),
    (r"^narration$", "stub"),
    (r"^Write the paper edit of scene", "file"),
    (r"^Write specs/\S+\.music\.json.*The owner confirmed a score arc", "cli"),   # score-arc --write-specs
    (r"^Write specs/", "file"),
    (r"^The owner confirmed a score arc", "cli"),
    (r"was composed locally|^Local music", "cli"),      # the zero-spend import
    (r"film's episodes", "cli"),
    (r"bundles the audio", "stub"),                     # record-only stand-in for `bundle-audio`
    (r"^[\w.:-]*\d[\w.:-]*$", "stub"),                  # a compute job id: the provider's stand-in fulfils it
]
_VIA_RX = [(re.compile(rx), via) for rx, via in VIA]


def via_of(what: str, text: str = None):
    """How the act `what` is made; `text` the whole wait text the act answers (an operator's `what` is its first 60
    characters), matched instead of `what` when `what` is its prefix."""
    hay = text if text and text.startswith(what) else what
    for rx, via in _VIA_RX:
        if rx.search(hay):
            return via
    return None


# ---------------------------------------------------------------- classification
DESIGNED_GATES = ("G1", "G2", "G3", "G5", "G6")
RERUN_TEXTS = ("nobody waits on it", "This run stopped after", "run the same make command again")
CLASSES = ("designed-gate", "handoff-root", "handoff-compute", "hitm", "rerun", "setup")


def _is_pick(row) -> bool:
    return "eav.cli pick --root" in row.get("next", "") or any(
        a.get("what", "").startswith("pick ") for a in row.get("acts", ()))


def classify(row) -> str:
    if row.get("setup"):
        return "setup"
    on, gate = row["waiting_on"], row.get("gate")
    if on == "owner":
        return "hitm" if _is_pick(row) else "designed-gate"
    if on == "reviewer":
        return "designed-gate"
    if on == "root":
        return "handoff-root"
    if on == "compute":
        return "handoff-compute"
    if on == "operator":
        operator_acts = [a for a in row.get("acts", ()) if a.get("actor") == "operator"]
        if not operator_acts and any(t in row.get("next", "") for t in RERUN_TEXTS):
            return "rerun"
        return "hitm"
    raise ValueError(f"no class for a row waiting on {on!r} (gate {gate!r})")


# The pinned human-in-the-middle categories (the test module's KNOWN_HITM counts occurrences of these).
HITM_CATEGORIES = ["setup:orchestrate", "setup:title-caps", "setup:rates", "setup:roster", "frames:closing", "paper-edit", "specs:stills",
                   "specs:film_clips", "specs:music", "import:local-music", "episodes:plan", "bundle-audio",
                   "owner:pick", "rerun", "words"]

# (regex over the act's `what` plus the row's `next`, category); first match wins.
CATEGORY_RX = [
    (r"Write the paper edit of scene", "paper-edit"),
    (r"Write specs/<scene>\.stills\.json|\.stills\.json", "specs:stills"),
    (r"Write specs/<scene>\.film_clips\.json|\.film_clips\.json", "specs:film_clips"),
    (r"Write specs/\S+?\.music\.json|\.music\.json|score arc", "specs:music"),
    (r"was composed locally|operator imports it", "import:local-music"),
    (r"plans the \w+ film's episodes|episodes --root \S+ --film \d+ --plan", "episodes:plan"),
    (r"bundles the audio|bundle-audio", "bundle-audio"),
    (r"spoken closing|\bclosing\b", "frames:closing"),
    (r"\bwords\b.*\btranscripts?\b|\btranscripts?\b.*\bwords\b", "words"),
]
_CAT_RX = [(re.compile(rx), cat) for rx, cat in CATEGORY_RX]


def category(row):
    """The HITM_CATEGORIES key of a hitm/rerun/setup row, else None (a designed or hand-off row has none)."""
    kind = classify(row)
    if kind == "setup":
        return row["setup"]
    if kind == "rerun":
        return "rerun"
    if kind != "hitm":
        return None
    if _is_pick(row):
        return "owner:pick"
    hay = " ".join([*(a.get("what", "") for a in row.get("acts", ())), row.get("next", "")])
    for rx, cat in _CAT_RX:
        if rx.search(hay):
            return cat
    return None


# ---------------------------------------------------------------- what the tooling lacks, per category
GAPS = {
    "setup:orchestrate": "`orchestrate.json` (title, author, logo, end card, Modal route, parallel) is hand-written per "
                         "title; no `make` step proposes it from the source and the house defaults",
    "setup:title-caps": "the Colab per-title cap entry is root's config; the default applies when absent (no action "
                        "needed if root accepts the default)",
    # reconciled with the real walk (P6 Task 5): the harness places these two as root's config before run 1
    "setup:rates": "the measured rates and caps file is root's config, shared by every title (production's Modal caps "
                   "and redo share are read from it, never typed); no `make` step writes it and a title needing its own "
                   "cap needs root's override entry",
    "setup:roster": "the ElevenLabs voice roster (voices and their rights notes) is root's config, shared by every "
                    "title; `make` proposes the cast only from voices already in it and cannot add one",
    "frames:closing": "no source field carries the spoken closing (exports have none); a `closing` in the export (book "
                      "production) or the adapter would remove the wait",
    "paper-edit": "no paper-edit proposer from the measured timing and the style pack (design §4.4 \"plan-shots "
                  "proposals come from the pack\" is not built)",
    "specs:stills": "no spec writer from the approved shot plan and the pack's prompt prefix",
    "specs:film_clips": "no spec writer from the approved shot plan and the pack's prompt prefix",
    "specs:music": "`score-arc --write-specs` is the operator's command, not in `MAKE_ALLOWED`",
    "import:local-music": "a zero-spend local import `make` could run (not in `MAKE_ALLOWED`)",
    "episodes:plan": "`episodes --plan` is not in `MAKE_ALLOWED`; the episode names are root's authored phrases",
    "bundle-audio": "the operator's command (simulated record-only in the harness)",
    "owner:pick": "an owner act outside G1–G6 (the episodic flow's pick); automating it needs an owner decision (a "
                  "standing pick), not code",
    "rerun": "`make` stops after one orchestrate hand-over (\"nobody waits on it\"); someone must invoke it again",
    "words": "the words cell's transcripts are an operator Colab step; no `asr` rate exists (R9)",
}

# ---------------------------------------------------------------- setup rows
# (regex over a Harness.setup path, category) for the files the harness places as a person's (operator or root); the
# harness's own placements (empty ledgers, the export or the owner's text, the dry-run marker, the policy copy) are
# fixture plumbing, not anyone's step. First match wins; an operator or root file no pattern matches fails loudly.
SETUP_CATEGORY = [
    (r"(^|/)orchestrate\.json$|(^|/)logo\.png$|(^|/)end\.png$", "setup:orchestrate"),   # the frames file and the two
    (r"(^|/)title-caps\.json$", "setup:title-caps"),                                    # images it names
    (r"(^|/)rates\.json$", "setup:rates"),
    (r"(^|/)voices-elevenlabs\.json$", "setup:roster"),
]
_SETUP_RX = [(re.compile(rx), cat) for rx, cat in SETUP_CATEGORY]
SETUP_ROLES = ("operator", "root")


def setup_rows(setup, leg) -> list:
    """One transcript row (run 0, class `setup`) per file a Harness placed as the operator's or root's
    (Harness.setup entries {path, role, why}), in placement order; `next` is the harness's why."""
    out = []
    for s in setup:
        if s["role"] not in SETUP_ROLES:
            continue
        cat = next((c for rx, c in _SETUP_RX if rx.search(s["path"])), None)
        if cat is None:
            raise ValueError(f"no setup category for {s['role']}'s {s['path']!r}")
        out.append({"leg": leg, "run": 0, "stage": "setup", "gate": None, "waiting_on": s["role"], "lang": None,
                    "next": s["why"], "setup": cat, "acts": []})
    return out


# ---------------------------------------------------------------- human touches
TOUCH_BUCKETS = ("owner designed", "owner hitm", "reviewer", "root", "compute", "operator", "rerun", "setup", "hidden")
PERSONS = ("owner", "reviewer", "root", "operator")


def _bucket(r) -> str:
    kind = classify(r)
    if kind == "designed-gate":
        return "owner designed" if r["waiting_on"] == "owner" else "reviewer"
    if kind == "hitm":
        return "owner hitm" if r["waiting_on"] == "owner" else r["waiting_on"]
    return {"handoff-root": "root", "handoff-compute": "compute"}.get(kind, kind)


def human_touches(rows) -> dict:
    """How many times each actor must act for the rows of one title (one leg): one touch per wait, the same wait
    printed again by the next run (a re-check, identical stage, gate, waiting_on, lang and next) being the same touch.
    `hidden` counts, once per act, a person other than the actor whose file the act wrote (hidden_acts: e.g. root's
    episode names inside the operator's act); compute's media and make's own files are no person's."""
    out = dict.fromkeys(TOUCH_BUCKETS, 0)
    prev = None
    for r in rows:
        key = (r.get("leg"), r["stage"], r.get("gate"), r["waiting_on"], r.get("lang"), r["next"], r.get("setup"))
        if key != prev or r.get("setup"):
            out[_bucket(r)] += 1
        prev = key
        for a in r.get("acts", ()):
            out["hidden"] += len({role_of(p) for p in a.get("wrote", ())} & set(PERSONS) - {a["actor"]})
    return out


# stand-in -> what the real provider or command does that the dry run cannot show
STANDINS = {
    "runner:cue": "the real `cue` command derives the score's cue sheet from the narration and runs the music tooling; "
                  "the stand-in writes only the cue file and its record event",
    "runner:film": "the real `film` command renders, muxes and checks the film with ffmpeg; the stand-in writes a tiny "
                   "deterministic video and the evidence the later gates read",
    "runner:qc": "the real `qc` command measures the rendered film (loudness, black frames, captions, sync); the "
                 "stand-in records scripted passing figures",
    "runner:film-score": "the real `film-score` command measures the finished film against the quality bar; the "
                         "stand-in records scripted scores",
    "runner:scene-voice": "the real `scene-voice` command slices the approved narration into scene voices from real "
                          "audio; the stand-in cuts synthetic samples of the right length",
    "runner:score": "the real `score` command runs the measurement of a take; the dry run keeps the command and "
                    "replaces only the measurement, with a scripted fault",
    "providers:eleven_order": "root's real ElevenLabs step reserves credits, voices each take through the provider, "
                              "settles the ledger and imports the audio; the stand-in writes synthetic takes and "
                              "ledger rows with no credit used",
    "providers:compute": "the real Modal or Colab workflow generates stills, clips and music on a GPU and charges "
                         "for it; the stand-in marks the request done with tiny deterministic media",
    "harness:as_imported": "the real import of the source language's media records it as the owner's G5 leaves it; the "
                           "stand-in writes the same record events directly so a derived language can adopt them",
    "actors:operator_bundles": "the real `bundle-audio` packs the narration for Maison and drafts the clearance "
                               "evidence; the stand-in writes only the draft evidence file and its artifact, and "
                               "nothing is staged or published",
}

# verbatim from the plan's "What the pilot cannot prove offline"
CANNOT_PROVE = [
    "Real ElevenLabs output: voice quality, pronunciation (Bengali especially), moderation blocks, real credit use per "
    "character, and whether the scripted truncation resembles a real fault.",
    "Real Modal/Colab output: FLUX stills, Wan clips, ACE-Step music, their gate scores, wall time, GPU availability "
    "and US$/CU actually charged; the stub marks a request done without running the workflow.",
    "Real ASR/words-check behaviour (no `asr` rate exists; the variant only shows who would act).",
    "Real device and player acceptance of the film, captions, label card and bundle (Maison player, R2 delivery, "
    "phones).",
    "Rights and clearance of a real title in the six active regions: the fixture is synthetic and its evidence is a "
    "test note; a real title's G1 and G6 clearance remain the owner's.",
    "Cost accuracy against a real invoice (ElevenLabs, Modal, Colab), and the real US$6 title cap overflowing to an "
    "owner Colab batch.",
    "The quality bar (design §4.8): the stub film scores are scripted; an \"unforgettable\" film is judged only by the "
    "owner's real G3/G5.",
    "The derived-language film bundle (R10 pending): the bn film is not film-bundled.",
]


def hidden_acts(rows, slug=None) -> list:
    """(run, actor, path, authoring role) for every file an act wrote whose authoring role (role_of) is another
    person's or compute's, sorted; `make` (the tools' own files) is no person's. A harness stand-in act ("harness")
    is listed as well: it writes what a real provider or command would. `slug` is replaced by <SLUG> in the path."""
    out = []
    for r in rows:
        for a in r.get("acts", ()):
            for p in a.get("wrote", ()):
                role = role_of(p)
                if role != "make" and role != a["actor"]:
                    out.append((r["run"], a["actor"], p.replace(slug, "<SLUG>") if slug else p, role))
    return sorted(out)
