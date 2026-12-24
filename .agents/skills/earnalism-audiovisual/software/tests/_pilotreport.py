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
    (r"(^|/)review/(independent|listening)/|(^|/)reviewer-choices-[^/]*\.json$", "reviewer"),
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
    # make derives from imported media (a clip's contact sheet, motion verdict and edge verdict with its review
    # sheet, the cue's pick). The edge verdict (edgegate, 9 Dec 2026, fccdfc7) is written by shot-score beside each
    # clip as <key>.edges.json (and <key>.edges.png when the verdict is not a pass), like <key>.motion.json
    (r"(^|/)modal-requests/", "make"),
    (r"(^|/)(stills|film_clips|music)/adopt-[^/]+/", "make"),
    (r"\.contact\.png$|\.motion\.json$|\.edges\.(json|png)$|(^|/)cue-pick\.json$", "make"),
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
    "owner:pick": "a pick the owner chose to make (the episodic flow's pick); since 24 December 2026 it waits on a "
                  "reviewer",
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


# ---------------------------------------------------------------- which touches could be automated (P6 Task 7)
# The reasoning of the P6 Task 5 classification, per category of a human-in-the-middle, setup or re-run row and per
# designed touch: (verdict, why). The report prints a row for each category the walk met (or pins at zero).
SAFE, PROPOSAL, CHECKED, HUMAN = "safe", "safe only as a proposal", "safe only if checked", "keep human"
VERDICTS = (SAFE, PROPOSAL, CHECKED, HUMAN)
AUTOMATION = {
    "specs:music": (SAFE, "zero spend and deterministic: `score-arc --write-specs` from the owner-confirmed arc; "
                          "adding it to `MAKE_ALLOWED` leaves the owner's G5 downstream"),
    "import:local-music": (SAFE, "a zero-spend import of make's own local CC0 composition"),
    "episodes:plan": (SAFE, "`episodes --plan` is deterministic from the measured timing and the owner sees it at G5; "
                            "the episode names stay root's authored phrases (or a proposal root reviews)"),
    "rerun": (SAFE, "make carrying on past a hand-over nobody waits on spends nothing and skips no gate"),
    "setup:orchestrate": (PROPOSAL, "a proposal from the source's title and author and the house defaults (logo, end "
                                    "card, Modal route, parallelism) that the operator edits; no spend"),
    "paper-edit": (PROPOSAL, "a proposal from the measured timing and the style pack; the reviewer's G4 follows"),
    "specs:stills": (PROPOSAL, "spend follows, bounded by the owner's G2 quote and the Modal title and month caps; "
                               "root's adherence review and the owner's pick follow"),
    "specs:film_clips": (PROPOSAL, "spend follows, bounded by the owner's G2 quote and the Modal title and month caps; "
                                   "root's adherence review and the owner's G5 follow"),
    "bundle-audio": (CHECKED, "only if it writes locally and uploads or stages nothing (to confirm before it joins "
                              "`MAKE_ALLOWED`); the owner's G6 still follows"),
    "frames:closing": (CHECKED, "only when read from a `closing` field of the source (book production); never when "
                                "make would invent the spoken words (author text and rights)"),
    "owner:pick": (HUMAN, "a pick the owner chose to make; since 24 December 2026 the pick waits on a reviewer"),
    "setup:title-caps": (HUMAN, "shared budget config; the default applies with no per-title action, and changing it "
                                "is root's or the owner's authority"),
    "setup:rates": (HUMAN, "shared rates and caps; no per-title action, and changing them is root's or the owner's "
                           "authority"),
    "setup:roster": (HUMAN, "the voice roster carries each voice's rights notes; adding a voice is root's decision"),
    "words": (HUMAN, "the words cell is an operator Colab step with no `asr` rate (R9); a paid run needs its rate "
                     "and the operator's dispatch"),
}
DESIGNED_TOUCHES = {
    "owner designed": (HUMAN, "the owner's gates (G1 rights, G2 spend, G6 release): money, rights and publishing stay "
                              "the owner's"),
    "reviewer": (CHECKED, "the independent reviewer's creative gates (G3, G4, G5, the input confirmations, picks and "
                          "promo drafts): a model or agent that did not make the work; no person is asked (24 December "
                          "2026)"),
    "root": (HUMAN, "root's ElevenLabs orders (spend, credentials, a root-only provider mutation) and root's adherence "
                    "reviews (a quality gate; could be an agent step, not make's)"),
    "compute": (HUMAN, "compute dispatch is Modal spend through the integration line's modal-jobs workflow only"),
}

# ---------------------------------------------------------------- the named findings of the dry run (P6 Task 7)
# (id, what, observed key, expected value or None, status). The report prints what the walk shows for the key (from
# pilot_doc's `observed`); a boolean that differs from its expectation prints as not as expected (re-open it).
FIXED_EAV, FIXED_FIXTURE, OPEN = "fixed in eav", "fixed in the fixture", "open for root"
RULED = "ruled by root"
FINDINGS = [
    ("F2", "The spoken closing is asked before the first quote, so G2 is decided once before the first order (no "
           "extra G2 round for the closing's characters)", "closing_before_first_g2", True, FIXED_EAV),
    ("F6", "The decided quote bounds the router's worst case for the planned jobs (the minimum plan is printed for "
           "information)", "measured_quote_bounds_worst_case", True, FIXED_EAV),
    ("F7", "A derived language's episode score reads the adopted shots' source scores; the harness now leaves each "
           "Wan take in its imported form before the source's shot-score, so the derived lane adopts the picture the "
           "source scored", "derived_episode_score_equals_source", True, FIXED_EAV + " (and in the harness)"),
    ("F6b", "The re-price at the shot-plan approval point reopens G2 once in the pilot: the approved shot plans' worst "
            "case exceeds the figure the owner decided at the measured quote", "shotplan_reprice_reopens", None, OPEN),
    ("F6b-cap", "Whether \"exceeds the title cap\" means the Modal share or the total: root ruled the Modal share "
                "against the title cap; at the current title cap the re-priced total also fits, so the two readings "
                "agree on this pilot", "shotplan_total_over_cap_modal_share_within", False, RULED),
    ("Q1", "A text-only source cannot reach a derived bn language: the text adapter carries no translations[bn] (the "
           "walk shows whether leg A's source carries one), so bn would be held for want of text when the derived lane "
           "starts; leg A stops before that (Open question 1)", "text_source_carries_bn", False, OPEN),
    ("A4-2", "Hidden acts: a person's file written inside another person's act (listed above)", "hidden_acts", None,
     OPEN),
    ("A4-3", "The derived lane's paper edits, world bible and cue and fx specs are written by make in its own run "
             "(derived from the source's), with no operator act in bn", "make_writes_for_a_person", None, OPEN),
    ("F1", "The redo of the faulted take fits the owner's redo reserve at production's share",
     "redo_within_reserve", True, FIXED_FIXTURE),
    ("F3", "No film job goes to an owner Colab batch over the title cap", "no_owner_colab_batch", True,
     FIXED_FIXTURE),
    ("F5", "The bn text has each en sentence's beats, so the reviewer approves bn's derived shot plans",
     "bn_shot_plans_approved", True, FIXED_FIXTURE),
]


def _shows(value, expected) -> str:
    if isinstance(value, bool):
        txt = "yes" if value else "no"
        return txt if expected is None or value == expected else f"{txt} (NOT as expected: re-open this finding)"
    return str(value)


# ---------------------------------------------------------------- render
LEG_NAMES = {"mx": "B: the Maison export with translations[bn], en and bn to the owner's G6",
             "text": "A: the text front door, to the first confirm",
             "asr": "words variant: leg B's title with an asr rate, to the words cell's wait"}
CLASS_NAMES = {"designed-gate": "designed gate", "handoff-root": "hand-off to root",
               "handoff-compute": "hand-off to compute", "hitm": "human in the middle", "rerun": "re-run",
               "setup": "setup"}


def _cell(t) -> str:
    return str(t).replace("|", "\\|").replace("\n", " ")


def render(doc) -> str:
    """The pilot report (Markdown) from a pilot_doc: deterministic, with no media-derived number, date, path, sha,
    title or slug (the slug and title appear only as the <SLUG> and <TITLE> tokens)."""
    legs = [lg["leg"] for lg in doc["legs"]]
    c, obs = doc["counts"], doc["observed"]
    out = ["# The eav make pilot: who acts, and where", "",
           "Generated by `tests/test_make_pilot.py` from one dry, offline walk (no provider call, no spend, nothing "
           "staged or published); regenerate it as the last section says, never edit it by hand. It certifies the "
           "order of the waits and who acts on each, not providers, quality, rights or cost.", "",
           "## What ran", "",
           f"One command, `eav make <source>`, for one synthetic title in {' and '.join(doc['langs'])} (en the "
           f"source, bn the derived language labelled AI translation). Leg B ran `make` {c['make_runs']} times: "
           f"{c['rows']} runs the walk acted on, and {c['rechecks']} re-checks at the owner's and reviewer's "
           "waits, each of which printed the identical wait and wrote nothing of theirs.", "",
           "| Leg | What it walks | Rows |", "|---|---|---|"]
    out += [f"| `{lg['leg']}` | {_cell(LEG_NAMES[lg['leg']])} | {lg['rows']} |" for lg in doc["legs"]]
    out += ["", "## Owner gates met", "", "In walk order (leg B); a derived language's wait carries its code.", "",
            "| # | Wait | Stage | Class |", "|---|---|---|---|"]
    out += [f"| {n} | {_cell(w['name'])} | {w['stage']} | {CLASS_NAMES[w['class']]} |"
            for n, w in enumerate(doc["owner_waits"], 1)]
    out += ["", "## Human-in-the-middle steps", "",
            "Every row where someone other than the designed owner and reviewer gates must act, with the setup the "
            "harness places as a person's before the first run. Counts are rows of the walk per leg (and language); "
            "a zero is a category the plan expected that this walk did not meet.", "",
            "| Category | Who | " + " | ".join(f"`{lg}`" + (" en | `mx` bn" if lg == "mx" else "") for lg in legs)
            + " | What the tooling lacks |",
            "|---|---|" + "---|" * (len(legs) + 1) + "---|"]
    for h in doc["hitm"]:
        cells = [str(h["n"].get(f"{lg}:en", 0)) + " | " + str(h["n"].get(f"{lg}:bn", 0)) if lg == "mx"
                 else str(h["n"].get(f"{lg}:en", 0) + h["n"].get(f"{lg}:bn", 0)) for lg in legs]
        out.append(f"| `{h['category']}` | {h['who'] or '—'} | " + " | ".join(cells) + f" | {_cell(GAPS[h['category']])} |")
    out += ["", "### Hidden acts", "",
            "A file one person authors, written inside another person's act (leg B). Each is a human step the "
            "wait text does not name.", "", "| Act by | File authored by | File | Language | Acts |",
            "|---|---|---|---|---|"]
    out += [f"| {x['actor']} | {x['role']} | `{x['file']}` | {x['lang']} | {x['n']} |" for x in doc["hidden"]]
    out += ["", "## Human touches per leg", "",
            "How many times each actor must act (`human_touches`): one touch per wait, the same wait printed again "
            "being the same touch; `hidden` counts the hidden acts once per act.", "",
            "| Touch | " + " | ".join(f"`{lg}`" for lg in legs) + " |", "|---|" + "---|" * len(legs)]
    for b in TOUCH_BUCKETS:
        out.append(f"| {b} | " + " | ".join(str(doc["touches"][lg][b]) for lg in legs) + " |")
    out += ["", "## Which touches could be automated", "",
            f"Verdicts: {', '.join(VERDICTS)}. A row per category the walk met (or pins at zero) and per designed "
            "touch.", "", "| Touch | Leg B rows | Verdict | Why |", "|---|---|---|---|"]
    for a in doc["automation"]:
        out.append(f"| `{a['touch']}` | {a['rows']} | {a['verdict']} | {_cell(a['why'])} |")
    rerun = [h for h in doc["hitm"] if h["category"] == "rerun"]
    n_rerun = sum(rerun[0]["n"].values()) if rerun else 0
    out += ["", "## Re-run rows", "",
            (f"{n_rerun} row(s) where make stopped after a hand-over nobody waits on." if n_rerun else
             "None in this walk: no row stopped after a hand-over nobody waits on.") +
            f" Every row still needs someone to run `make` again after acting ({_cell(GAPS['rerun'])}).", "",
            "## Designed hand-offs", "", "Root's steps and compute, in leg B order.", "",
            "| Stage | Language | Hand-off to | Act |", "|---|---|---|---|"]
    out += [f"| {x['stage']} | {x['lang']} | {x['to']} | {_cell(x['act'])} |" for x in doc["handoffs"]]
    out += ["", "## Stub stand-ins", "", "| Stand-in | What the real provider or command does instead |",
            "|---|---|"]
    out += [f"| `{k}` | {_cell(v)} |" for k, v in STANDINS.items()]
    out += ["", "## Findings from the pilot", "",
            "What the dry run surfaced; the middle column is read from the walk.", "",
            "| Finding | What | The walk shows | Status |", "|---|---|---|---|"]
    for fid, what, key, expected, status in FINDINGS:
        out.append(f"| {fid} | {_cell(what)} | {_cell(_shows(obs[key], expected))} | {status} |")
    out += ["", "## What this pilot cannot prove offline", ""]
    out += [f"- {line}" for line in CANNOT_PROVE]
    out += ["", "## How to regenerate", "",
            "From the skill's `software` folder: `python -m pytest -q tests/test_make_pilot.py` compares this report "
            "and the pilot golden byte for byte. `EAV_UPDATE_GOLDENS=1 python -m pytest -q tests/test_make_pilot.py` "
            "rewrites only these two (refused under CI); read the new report against the plan's expected "
            "human-in-the-middle set before keeping it, and report any surprising row as a finding.", ""]
    return "\n".join(out)
