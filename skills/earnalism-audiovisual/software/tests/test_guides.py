"""Geometry guides (22 Dec 2026): the registry (refsheets.register_guides), what a guided edit item carries
(guide_source), the plan check of a built job (check_guide_job), the import check's guide rows (importcheck) and the
freeze's import-row check (refsheets._import_rows_hold), which also closes a gap for every reference edit: until then
the freeze never read the paste row.

The builder's own branch for a source {"guide": name} lives in colab_jobs and is not built yet; `guided_job` here
packs a job exactly as that branch will (from guide_source's answer), so these tests hold the contract it must meet.
"""
import functools
import io
import json
import unittest
import zipfile
from pathlib import Path
from unittest import mock

import numpy as np
from PIL import Image

from eav import cli, cli_refpipe, colab_jobs, importcheck, refsheets
from eav.record import Record
from tests.test_reference_fixes import RefsBase, png_of, run
from tests.test_refsheets import BY, QUOTE, check_report, sha

SIZE = (1328, 1328)
KIT = "sheets-kit-1"
BF16_RUN = {"transformer_precision": "bf16", "gpu": "NVIDIA A100-SXM4-80GB"}
SKIN, WHITE, GROUND, INK = (224, 172, 140), (245, 245, 240), (240, 232, 215), (60, 40, 30)
SHADOW = (190, 140, 112)
MAKER, REVIEWER = "previz maker", "independent reviewer"
HAND, SEAT = "guide-hand-palm", "guide-seat-palm"
HAND_SHEET, SEAT_SHEET, CHILD_SHEET, MAN_SHEET = "anchor-hand-palm", "anchor-seat-palm", "anchor-child-plain", "anchor-man-plain"
GARMENT_BOX, SKIN_BOX = [160, 200, 240, 400], [170, 70, 230, 130]   # on the child's sheet (400 by 600)


def hand(fingers=4) -> np.ndarray:
    """A flat hand as a boolean picture: a palm, `fingers` fingers above it with clear gaps, a thumb at the side."""
    m = np.zeros((SIZE[1], SIZE[0]), bool)
    m[600:1200, 300:1000] = True
    for i in range(fingers):
        m[152:600, 312 + i * 180:460 + i * 180] = True
    m[800:1000, 1000:1248] = True
    return m


def garment() -> np.ndarray:
    m = np.zeros((SIZE[1], SIZE[0]), bool)
    m[328:600, 560:760] = True
    return m


def child() -> np.ndarray:
    """The child alone: the garment and a head above it."""
    m = garment()
    m[200:328, 600:720] = True
    return m


def seat() -> np.ndarray:
    """A palm with a small seated child on it."""
    return hand(0) | child()


def dot() -> np.ndarray:
    """An 8 by 8 square in the middle of the garment."""
    m = np.zeros((SIZE[1], SIZE[0]), bool)
    m[460:468, 656:664] = True
    return m


def on_palm() -> np.ndarray:
    """A square on the adult's palm, away from the child."""
    m = np.zeros((SIZE[1], SIZE[0]), bool)
    m[800:1100, 400:700] = True
    return m


def patch() -> np.ndarray:
    """A 160 by 160 square inside the garment: the reviewer's probe when given as both child and garment."""
    m = np.zeros((SIZE[1], SIZE[0]), bool)
    m[400:560, 580:740] = True
    return m


def stripes() -> np.ndarray:
    """Even stripes over the child: they sample the whole child and are not its outline."""
    m = child()
    m[np.arange(SIZE[1]) % 32 >= 16] = False
    return m


def neckless() -> np.ndarray:
    """The garment with a sliver above it: a child map that is the garment's own outline, near enough."""
    m = garment()
    m[308:328, 600:720] = True
    return m


def smock() -> np.ndarray:
    """A garment from the shoulders to above the knee: about 0.6 of the child, as on a frozen toddler's sheet."""
    m = np.zeros((SIZE[1], SIZE[0]), bool)
    m[328:520, 560:760] = True
    return m


def toddler() -> np.ndarray:
    """A whole clothed child: a head, the smock, and legs showing below it."""
    m = smock()
    m[200:328, 600:720] = True
    m[520:600, 600:720] = True
    return m


def edge_of(m, px=4) -> np.ndarray:
    grown = m.copy()
    for _ in range(px):
        g = grown.copy()
        g[1:] |= grown[:-1]
        g[:-1] |= grown[1:]
        g[:, 1:] |= grown[:, :-1]
        g[:, :-1] |= grown[:, 1:]
        grown = g
    return grown & ~m


@functools.lru_cache(maxsize=None)
def clay(shape="hand") -> bytes:
    """The grey rendering: a neutral figure with a little shading on a light neutral ground."""
    m = {"hand": hand, "seat": seat, "fist": lambda: hand(0)}[shape]()
    a = np.full((SIZE[1], SIZE[0], 3), 226, np.uint8)
    shade = (150 + np.linspace(-20, 20, SIZE[0])).astype(np.uint8)
    a[m] = np.repeat(shade[None, :, None], 3, axis=2).repeat(SIZE[1], axis=0)[m]
    return png_of(a)


@functools.lru_cache(maxsize=None)
def matte(shape="hand") -> bytes:
    m = {"hand": hand, "seat": seat, "fist": lambda: hand(0), "garment": garment, "child": child, "dot": dot,
         "palm": on_palm, "patch": patch, "stripes": stripes, "neckless": neckless, "smock": smock,
         "toddler": toddler}[shape]()
    buf = io.BytesIO()
    Image.fromarray((m * 255).astype(np.uint8), "L").save(buf, format="PNG")
    return buf.getvalue()


@functools.lru_cache(maxsize=None)
def painted(shape="hand", garment_colour=None, busy=False, outline=True) -> bytes:
    """A repainted result: the figure in two flat tones of skin (a shadow tone below, as cel shading lays it: nothing
    of the clay's side-to-side shading) with an ink outline on a pale ground that grades softly."""
    m = {"hand": hand, "seat": seat, "fist": lambda: hand(0)}[shape]()
    a = np.empty((SIZE[1], SIZE[0], 3), np.float64)
    a[:] = np.array(GROUND) - np.linspace(0, 6, SIZE[1])[:, None, None]
    if busy:
        a = np.random.default_rng(4).integers(0, 255, a.shape).astype(np.float64)
    a[m] = SKIN
    low = m.copy()
    low[:900] = False
    a[low] = SHADOW
    if garment_colour is not None:
        a[garment()] = garment_colour
    if outline:
        a[edge_of(m)] = INK
    return png_of(a.astype(np.uint8))


@functools.lru_cache(maxsize=None)
def figure_sheet(clothed=True, size=(400, 600)) -> bytes:
    """A standing figure on a pale ground: a head (skin), a long garment (white, or skin when not clothed), legs."""
    a = np.empty((size[1], size[0], 3), np.uint8)
    a[:] = GROUND
    a[60:140, 160:240] = SKIN
    a[150:450, 140:260] = WHITE if clothed else SKIN
    a[450:560, 160:240] = SKIN
    return png_of(a)


def tinted(shape="hand", how="warm") -> bytes:
    """The clay under added colour: "warm" (one tint), "two" (one tint on the left half, another on the right),
    "inverted" (the clay's lightness turned over, then tinted)."""
    a = np.asarray(Image.open(io.BytesIO(clay(shape)))).astype(np.float64)
    if how == "inverted":
        a = 300.0 - a
    out = a * (1.0, 0.82, 0.66)
    if how == "two":
        out[:, SIZE[0] // 2:] = a[:, SIZE[0] // 2:] * (0.5, 0.62, 0.9)
    return png_of(out.clip(0, 255).astype(np.uint8))


def recoded(data: bytes) -> bytes:
    """The same pixels in another file: saved again with another compression, so another sha256."""
    buf = io.BytesIO()
    Image.open(io.BytesIO(data)).save(buf, format="PNG", compress_level=1)
    assert buf.getvalue() != data
    return buf.getvalue()


def resized(data: bytes, size=SIZE) -> bytes:
    buf = io.BytesIO()
    Image.open(io.BytesIO(data)).resize(size, Image.BILINEAR).save(buf, format="PNG")
    return buf.getvalue()


class GuidesBase(RefsBase):
    """A reference-v1 title with a sheets job whose child and man sheets are frozen, and a repository folder for the
    guide review's report."""

    def setUp(self):
        super().setUp()
        self.repo = self.tmp / "repo"
        (self.repo / "docs").mkdir(parents=True)
        self.kit = {f"{CHILD_SHEET}--c1.png": figure_sheet(), f"{MAN_SHEET}--c1.png": figure_sheet(size=(480, 640))}
        self.job(KIT, "sheets", "refs", self.kit)
        check_report(self.root, KIT, self.kit)
        refsheets.freeze(self.root, {CHILD_SHEET: {"job": KIT, "file": f"{CHILD_SHEET}--c1.png"},
                                     MAN_SHEET: {"job": KIT, "file": f"{MAN_SHEET}--c1.png"}}, BY, QUOTE)

    def put(self, name, maps):
        folder = self.root / "refs" / "guides"
        folder.mkdir(parents=True, exist_ok=True)
        for which, data in maps.items():
            (folder / f"{name}--{which}.png").write_bytes(data)

    def report(self, maps, name=None, say=True, guide=HAND, verdict="PASS", by=REVIEWER, child=None, more=""):
        """A reviewer's report: the maps by sha256, the one verdict line, and for a child guide the child's sheet by
        sha256 and the two sampling boxes, each written as the tool reads them."""
        text = "Guide review\n" + "".join(f"| {w} | `{sha(d)}` |\n" for w, d in maps.items() if say)
        if child:
            text += (f"child sheet {child['sha256']}\ngarment_box: {json.dumps(child['garment_box'])}\n"
                     f"skin_box: {json.dumps(child['skin_box'])}\n")
        text += f"guide-review: {guide} {verdict} by {by}\n{more}"
        name = name or ("docs/guide-review.md" if guide == HAND else f"docs/{guide}-review.md")   # one report a guide
        (self.repo / name).write_text(text, encoding="utf-8")
        return {"report": name, "sha256": sha(text.encode("utf-8"))}

    def row(self, maps, sheet=HAND_SHEET, shows_child=False, guide=None, boxes=None, says=None, **over):
        """A manifest row. `boxes` are the child's sampling boxes (garment, skin); `says` overrides what the report
        states of the child (sha256, garment_box, skin_box)."""
        guide = guide or ("guide-" + sheet[len("anchor-"):] if sheet.startswith("anchor-") else HAND)
        garment_box, skin_box = boxes or (GARMENT_BOX, SKIN_BOX)
        facts = {"sha256": sha(figure_sheet()), "garment_box": garment_box, "skin_box": skin_box}
        base = {"for": sheet, "size": list(SIZE), "maps": {w: {"sha256": sha(d)} for w, d in maps.items()},
                "scene": {"script": "scene_hand.py", "sha256": "ab" * 32, "lens_mm": 85},
                "measured": {"digits": 5, "tips_px": {"index": [500, 300]}},
                "origin": "studio rendering", "third_party_assets": [], "made_by": over.get("made_by", MAKER),
                "shows_child": shows_child,
                "review": {"by": REVIEWER, "at": "2026-12-22T10:00:00+00:00", "verdict": "pass",
                           "shows_child": shows_child,
                           **self.report(maps, guide=guide, child={**facts, **(says or {})} if shows_child else None)}}
        if shows_child:
            base.update({"child_clothed": True, "clothing": "The child wears a long white garment from shoulders to shins",
                         "child": {"reference": CHILD_SHEET, "garment_box": garment_box, "skin_box": skin_box}})
            base["review"].update({"child_clothed_in_every_map": True, "garment_matte_is_whole_garment": True,
                                   "child_matte_is_whole_child": True,
                                   "child_matte_sha256": sha(maps["child"]) if "child" in maps else None,
                                   "child_reference_sha256": facts["sha256"], "garment_box": garment_box,
                                   "skin_box": skin_box})
        base.update(over)
        return base

    HAND_MAPS = {"clay": clay(), "matte": matte(), "depth": matte()}
    SEAT_MAPS = {"clay": clay("seat"), "matte": matte("seat"), "garment": matte("garment"), "child": matte("child")}

    def register(self, name=HAND, maps=None, replace=(), **over):
        maps = dict(self.HAND_MAPS if maps is None else maps)
        self.put(name, maps)
        return refsheets.register_guides(self.root, {"guides": {name: self.row(maps, **over)}}, self.repo, replace=replace)

    def register_seat(self, **over):
        return self.register(SEAT, self.SEAT_MAPS, sheet=SEAT_SHEET, shows_child=True, **over)

    def refused(self, fragment, fn, *args, **kw):
        with self.assertRaises(refsheets.RefStop) as caught:
            fn(*args, **kw)
        self.assertIn(fragment, str(caught.exception))
        return str(caught.exception)

    def frozen_refs(self, *names):
        out = []
        for n in names:
            r = refsheets.resolve(self.root, n)
            out.append({"ref": n, "member": f"refs/{r['job']}--{r['file']}", "job": r["job"], "file": r["file"],
                        "sha256": r["sha256"], "data": r["data"]})
        return out

    def guided_job(self, job_id, guide, sheet, candidates, refs=(), edit=None, imported=True, text="Paint the hand."):
        """A built (and imported) edit job of the references whose one item is made from `guide`, packed as the
        builder's branch will pack it. `candidates` is {file name: bytes}; `edit(doc, members)` may tamper with the
        job before it is zipped."""
        src = refsheets.guide_source(self.root, guide, sheet, refs=self.frozen_refs(*refs))
        packed_refs = [{k: v for k, v in r.items() if k != "data"} for r in self.frozen_refs(*refs)]
        members = dict(src["members"])
        members.update({r["member"]: r["data"] for r in self.frozen_refs(*refs)})
        tail = (" " + src["instruction_tail"]) if src["instruction_tail"] else ""
        negative = "extra fingers" + (", " + src["negative_tail"] if src["negative_tail"] else "")
        doc = {"job_id": job_id, "kind": "edit", "target": "refs", "items": [
            {"key": Path(n).stem, "base": sheet, "candidate": i + 1, "seed": 7 + i, "source": src["source"],
             "source_job": src["source_job"], "source_file": src["source_file"], "source_sha256": src["source_sha256"],
             "source_guide": json.loads(json.dumps(src["source_guide"])), "refs": [dict(r) for r in packed_refs],
             "instruction": f"{text}{tail} {src['keep']}", "negative": negative, "steps": 20, "true_cfg_scale": 4.0}
            for i, n in enumerate(candidates)]}
        if edit:
            edit(doc, members)
        job_dir = self.root / "jobs" / job_id
        job_dir.mkdir(parents=True)
        (job_dir / "nb.ipynb").write_text("{}")
        with zipfile.ZipFile(job_dir / "inputs.zip", "w") as z:
            z.writestr("job.json", json.dumps(doc))
            for member, data in members.items():
                z.writestr(member, data)
        rec = Record.load(self.root)
        rec.add_artifact("colab_job", job_dir / "nb.ipynb", {"job_id": job_id, "job_kind": "edit", "forecast_units": 0.0,
                                                             "month": "2026-12", "inputs_zip": f"jobs/{job_id}/inputs.zip"})
        rec.event("cli", "job_target", {"job_id": job_id, "target": "refs", "kind": "edit"})
        folder = self.root / "edit" / job_id
        folder.mkdir(parents=True)
        for n, data in candidates.items():
            (folder / n).write_bytes(data)
            if imported:
                rec.add_artifact("edit", folder / n, {"job_id": job_id, "job_kind": "edit",
                                                      "model": {"repo": "Qwen/Qwen-Image-Edit-2511", **BF16_RUN}})
        if imported:
            rec.event("import", "accepted", {"job_id": job_id, "kind": "edit"})
            check_report(self.root, job_id, candidates)
        return job_dir / "inputs.zip"

    def checked(self, job_id, candidates):
        files = {Path(n).stem: self.root / "edit" / job_id / n for n in candidates}
        doc = importcheck.check_files(self.root, job_id, self.root / "jobs" / job_id / "inputs.zip", files)
        return {r["key"]: r for r in doc["candidates"]}, doc

    def freeze(self, job_id, sheet=HAND_SHEET, n=1):
        return refsheets.freeze(self.root, {sheet: {"job": job_id, "file": f"{sheet}--c{n}.png"}}, BY, QUOTE,
                                repo=self.repo)

    def answer(self, job_id, data, sheet=SEAT_SHEET, n=1, verdict="YES", by=REVIEWER, said_by=None,
               name="docs/clothing-review.md", more=""):
        """An independent reviewer's recorded answer that the child on one candidate is clothed."""
        (self.repo / name).write_text(f"Clothing review\nchild-clothed: {sha(data)} {verdict} by {said_by or by}\n"
                                      f"{more}")
        return refsheets.answer_child_clothed(self.root, job_id, f"{sheet}--c{n}.png", by, name, self.repo)


class RegistryTests(GuidesBase):
    def test_a_guide_is_registered_by_what_its_files_give(self):
        out = self.register()
        self.assertEqual(out, self.root / "refs" / "guides.json")
        doc = json.loads(out.read_text())
        self.assertEqual(doc["schema"], "eav.guides/1")
        row = doc["guides"][HAND]
        for which, data in self.HAND_MAPS.items():
            self.assertEqual((row["maps"][which]["sha256"], row["maps"][which]["bytes"], row["maps"][which]["file"]),
                             (sha(data), len(data), f"refs/guides/{HAND}--{which}.png"))
        self.assertEqual((row["maps"]["clay"]["mode"], row["maps"]["matte"]["mode"], row["size"], row["for"]),
                         ("RGB", "L", list(SIZE), HAND_SHEET))
        self.assertGreaterEqual(row["tool"]["clay_follow_iou"], refsheets.MATTE_AGREES)
        self.assertEqual((row["tool"]["clay_chroma"], row["tool"]["repaint_min_chroma"]), (0.0, importcheck.REPAINT_MIN))
        self.assertEqual(refsheets.check_guides(self.root, repo=self.repo), {HAND: []})
        self.assertEqual(refsheets.guide(self.root, HAND, repo=self.repo), row)
        event = Record.load(self.root).data["events"][-1]
        self.assertEqual((event["stage"], event["result"]), ("refs", "guides_registered"))
        self.assertEqual(event["detail"]["guides"], {HAND: refsheets.guide_row_sha256(row)})
        self.assertEqual(event["detail"]["sha256"], sha(out.read_bytes()))

    def test_the_same_row_again_changes_nothing_and_another_needs_replace(self):
        before = self.register().read_bytes()
        self.assertEqual(self.register().read_bytes(), before)
        why = self.refused("replaces it only with replace", self.register, made_by="another maker")
        self.assertIn(refsheets.guide_row_sha256(json.loads(before)["guides"][HAND])[:12], why)
        self.assertEqual(refsheets.guides_path(self.root).read_bytes(), before)
        self.register(made_by="another maker", replace=[HAND])
        self.assertEqual(refsheets.load_guides(self.root)["guides"][HAND]["made_by"], "another maker")

    def test_a_second_guide_keeps_the_first_row_and_its_identity(self):
        self.register()
        first = refsheets.guide_row_sha256(refsheets.load_guides(self.root)["guides"][HAND])
        self.register("guide-hand-back", sheet="anchor-hand-back")
        rows = refsheets.load_guides(self.root)["guides"]
        self.assertEqual(sorted(rows), ["guide-hand-back", HAND])
        self.assertEqual(refsheets.guide_row_sha256(rows[HAND]), first)   # a job built from the first stays bound

    def test_the_command_registers_and_checks(self):
        self.put(HAND, self.HAND_MAPS)
        manifest = self.tmp / "manifest.json"
        manifest.write_text(json.dumps({"guides": {HAND: self.row(self.HAND_MAPS)}}))
        with mock.patch.object(cli, "REPO", self.repo):
            code, out = run("refpipe-guides", "--root", self.root, "--register", manifest)
            self.assertEqual(code, 0, out)
            self.assertIn(f"{HAND} for {HAND_SHEET}, 1328x1328, maps clay, depth, matte", out)
            self.assertIn("never frozen and never a reference", out)
            code, out = run("refpipe-guides", "--root", self.root, "--check")
            self.assertEqual(code, 0, out)
            self.assertIn("1 of 1 registered guide(s) still give their rows", out)
            guide_file = refsheets.guide_file(self.root, HAND, "clay")
            guide_file.write_bytes(clay("fist"))
            code, out = run("refpipe-guides", "--root", self.root, "--check")
            self.assertEqual(code, 1, out)
            self.assertIn("NOT OK", out)
            self.assertIn("the picture changed since it was stated", out)
            code, out = run("refpipe-guides", "--root", self.root, "--check", "--check-job", "x")
            self.assertEqual(code, 2)
            self.assertIn("exactly one of --register", out)
            code, out = run("refpipe-guides", "--root", self.root, "--check", "--replace", HAND)
            self.assertEqual(code, 2)
        self.assertIn("refpipe-guides", cli.COMMANDS)
        self.assertIs(cli.COMMANDS["refpipe-guides"], cli_refpipe.cmd_guides)
        self.assertIn("refpipe-guides", cli_refpipe.NAMES)

    def test_an_empty_registry_is_not_a_passing_check(self):
        code, out = run("refpipe-guides", "--root", self.root, "--check")
        self.assertEqual(code, 1)
        self.assertIn("No guide is registered", out)

    def test_refusals_of_a_row(self):
        maps = self.HAND_MAPS
        review = lambda **o: {**self.row(maps)["review"], **o}                                   # noqa: E731
        cases = {
            "must name the one sheet it serves": {"sheet": "hand"},
            "a guide for a plate is not registered": {"sheet": "plate-garden-day"},
            "is not a sheet size": {"size": [1280, 704]},
            "unknown field(s) trusted": {"trusted": True},
            "must name the scene script and its sha256": {"scene": {"script": "scene_hand.py"}},
            "must hold what the maker measured": {"measured": {}},
            "never a found picture": {"origin": "found on the web"},
            "\"third_party_assets\" must be a list": {"third_party_assets": None},
            "of {name, licence, ...} rows": {"third_party_assets": [{"name": "a hand model"}]},
            "must say who made the guide": {"made_by": " "},
            "is 'hold', not \"pass\"": {"review": review(verdict="hold")},
            "is None, not \"pass\"": {"review": review(verdict=None)},
            "who reviewed it and when": {"review": review(by="")},
            "its reviewer is its maker": {"review": review(by="Previz Maker")},
            "a path inside the repository": {"review": review(report="../outside.md")},
            "is not in the repository": {"review": review(report="docs/absent.md")},
            "changed since the review row was written": {"review": review(sha256="0" * 64)},
            "the independent review's row": {"review": review(approved_by_owner=True)},
            "must be true or false": {"shows_child": None},
            "the two must agree": {"review": review(shows_child=True)},
            "carries a child's fields": {"clothing": "a garment"},
            "repaint floor 0 is not a chroma of at least 8.0": {"repaint_min_chroma": 0},
            "repaint floor 0.5 is not a chroma of at least 8.0 (a guide may raise the floor, never lower it)":
                {"repaint_min_chroma": 0.5},
        }
        for fragment, over in cases.items():
            with self.subTest(fragment=fragment):
                self.refused(fragment, self.register, **over)
                self.assertFalse(refsheets.guides_path(self.root).exists())
        self.refused("is not a guide name", refsheets.register_guides, self.root,
                     {"guides": {"anchor-hand-palm": self.row(maps)}}, self.repo)
        self.refused("with at least one guide", refsheets.register_guides, self.root, {"guides": {}}, self.repo)
        self.refused("needs the repository", refsheets.register_guides, self.root,
                     {"guides": {HAND: self.row(maps)}}, None)
        row = self.row(maps)
        del row["third_party_assets"]
        self.put(HAND, maps)
        self.refused("\"third_party_assets\" must be a list", refsheets.register_guides, self.root,
                     {"guides": {HAND: row}}, self.repo)
        row = self.row(maps)
        del row["review"]
        self.refused("the independent review's row", refsheets.register_guides, self.root, {"guides": {HAND: row}},
                     self.repo)

    def test_a_reviewer_is_not_the_maker_under_another_spelling(self):
        """GR-04: each of these registered until identities were normalised."""
        maps = self.HAND_MAPS
        review = lambda **o: {**self.row(maps)["review"], **o}                                   # noqa: E731
        cases = {"double space": ("previz  maker", "its reviewer is its maker"),
                 "no-break space": ("previz\u00a0maker", "its reviewer is its maker"),
                 "full-width letters": ("\uff50\uff52\uff45\uff56\uff49\uff5a maker", "its reviewer is its maker"),
                 "no space": ("PrevizMaker", "its reviewer is its maker"),
                 "a role added": ("previz maker (reviewer)", "its reviewer is its maker"),
                 "a look-alike letter": ("previz m\u0430ker", "in plain ASCII letters and digits"),
                 "a zero-width space inside": ("previz\u200b maker", "in plain ASCII letters and digits"),
                 "a zero-width space after": ("previz maker\u200b", "in plain ASCII letters and digits"),
                 "a zero-width space alone": ("\u200b", "in plain ASCII letters and digits")}
        for what, (by, fragment) in cases.items():
            with self.subTest(what=what):
                self.refused(fragment, self.register, review=review(by=by))
                self.assertFalse(refsheets.guides_path(self.root).exists())
        self.refused("in plain ASCII letters and digits", self.register, made_by="pr\u00e9viz m\u0430ker")

    def test_the_pass_is_the_reports_own(self):
        """GR-04: a report that says FAIL, that says nothing, that says two things or that is by someone else does
        not register, whatever the manifest says; nor does a report that is a link out of the repository."""
        maps = dict(self.HAND_MAPS)
        self.put(HAND, maps)

        def attempt(**report):
            row = self.row(maps)
            row["review"].update(self.report(maps, **report))
            return refsheets.register_guides(self.root, {"guides": {HAND: row}}, self.repo)

        self.refused("says \"FAIL by independent reviewer\" of it, not \"PASS by independent reviewer\"", attempt,
                     verdict="FAIL")
        self.refused("says \"pass by independent reviewer\"", attempt, verdict="pass")   # the fixed word, as written
        self.refused("holds 0 line(s) \"guide-review: guide-hand-palm <VERDICT> by <reviewer>\"", attempt,
                     guide="guide-hand-back")
        self.refused("holds 2 line(s)", attempt, verdict="FAIL", more=f"guide-review: {HAND} PASS by {REVIEWER}\n")
        self.refused("says \"PASS by another reviewer\" of it, not \"PASS by independent reviewer\"", attempt,
                     by="another reviewer")
        outside = self.tmp / "outside.md"
        row = self.row(maps)
        outside.write_bytes((self.repo / "docs" / "guide-review.md").read_bytes())
        (self.repo / "docs" / "linked.md").symlink_to(outside)
        row["review"]["report"] = "docs/linked.md"
        self.refused("is a link or leaves the repository", refsheets.register_guides, self.root,
                     {"guides": {HAND: row}}, self.repo)
        self.assertFalse(refsheets.guides_path(self.root).exists())
        attempt()

    def test_a_contrary_line_in_any_form_defeats_the_guide_review(self):
        """GR-12, the reviewer's probe: "- guide-review: <name> FAIL (fused) by ..." beside a clean PASS line
        registered the guide. Every line that names the guide beside a verdict, NO or FAIL defeats the pass."""
        maps = dict(self.HAND_MAPS)
        self.put(HAND, maps)

        def attempt(more="", **report):
            row = self.row(maps)
            row["review"].update(self.report(maps, more=more, **report))
            return refsheets.register_guides(self.root, {"guides": {HAND: row}}, self.repo)

        fail = f"guide-review: {HAND} FAIL by {REVIEWER}"
        for label, line in (("bulleted", f"- {fail}"), ("starred", f"* {fail}"), ("numbered", f"1. {fail}"),
                            ("quoted", f"> {fail}"), ("in quote marks", f'"{fail}"'), ("in backticks", f"`{fail}`"),
                            ("commented", f"# {fail}"), ("an HTML comment", f"<!-- {fail} -->"),
                            ("slashes", f"// {fail}"), ("indented", f"    {fail}"), ("a tab", f"\t{fail}"),
                            ("with a reason", f"- guide-review: {HAND} FAIL (fused) by {REVIEWER}"),
                            ("another case", f"- Guide-Review: {HAND} fail by {REVIEWER}"),
                            ("bold", f"**guide-review:** {HAND} FAIL by {REVIEWER}"),
                            ("spaced", f"guide review : {HAND} FAIL by {REVIEWER}")):
            with self.subTest(label):
                self.refused("holds 2 line(s) \"guide-review:", attempt, more=line + "\n")
        for label, line in (("no label, FAIL", f"- {HAND}: FAIL, the fingers are fused"),
                            ("no label, NO", f"> {HAND} NO"), ("failed", f"# {HAND} failed the review"),
                            ("lower case", f"    {HAND} - fail")):
            with self.subTest(label):
                self.refused(f"names {HAND} beside NO or FAIL on line", attempt, more=line + "\n")
        with self.subTest("the one line must be clean itself"):
            for lead in ("- ", "> ", "# ", "  "):
                row = self.row(maps)
                path = self.repo / row["review"]["report"]
                text = path.read_text().replace(f"guide-review: {HAND}", f"{lead}guide-review: {HAND}")
                path.write_text(text)
                row["review"]["sha256"] = sha(text.encode())
                self.refused("written exactly so with nothing before it", refsheets.register_guides, self.root,
                             {"guides": {HAND: row}}, self.repo)
        self.assertFalse(refsheets.guides_path(self.root).exists())
        attempt(more=f"The maps of {HAND} were read at full size.\nNothing else to note.\n"     # other words stand
                     f"guide-review: guide-hand-palm-2 FAIL by {REVIEWER}\n")                     # and other guides

    def test_a_registry_that_is_not_a_registry_is_refused_not_a_crash(self):
        """GR-10."""
        path = refsheets.guides_path(self.root)
        path.parent.mkdir(parents=True, exist_ok=True)
        for bad in ("[]", "{", json.dumps({"schema": "eav.guides/1", "guides": {HAND: []}}),
                    json.dumps({"schema": "eav.guides/1", "guides": {HAND: {"maps": []}}}),
                    json.dumps({"schema": "eav.guides/1", "guides": []})):
            with self.subTest(bad=bad[:30]):
                path.write_text(bad)
                for fn in (refsheets.load_guides, refsheets.check_guides):
                    self.refused("guides.json", fn, self.root)

    def test_a_clay_with_no_shading_is_not_registered(self):
        """GR-07: against a constant clay the repaint row has nothing to compare."""
        m = hand()
        a = np.full((SIZE[1], SIZE[0], 3), 226, np.uint8)
        a[m] = 150
        self.refused("the repaint test cannot be made on it", self.register, maps={"clay": png_of(a), "matte": matte()})

    def test_refusals_of_the_pictures(self):
        small = png_of(np.full((704, 1280, 3), 226, np.uint8))
        grey = io.BytesIO()
        Image.open(io.BytesIO(clay())).convert("L").save(grey, format="PNG")
        jpeg = io.BytesIO()
        Image.open(io.BytesIO(clay())).save(jpeg, format="JPEG")
        coloured = painted(outline=False)
        cases = {
            "must hold clay and matte": {"clay": clay()},
            "and of the others only": {"clay": clay(), "matte": matte(), "normal": matte()},
            "map clay is 1280x704, not the row's 1328x1328": {"clay": small, "matte": matte()},
            "must be a PNG of mode RGB, not PNG L": {"clay": grey.getvalue(), "matte": matte()},
            "must be a PNG of mode RGB, not JPEG RGB": {"clay": jpeg.getvalue(), "matte": matte()},
            "must be a PNG of mode L, not PNG RGB": {"clay": clay(), "matte": clay()},
            "does not outline its own clay figure": {"clay": clay(), "matte": matte("fist")},
            "more than half the repaint floor": {"clay": coloured, "matte": matte()},
        }
        for fragment, maps in cases.items():
            with self.subTest(fragment=fragment):
                self.refused(fragment, self.register, maps=maps)
                self.assertFalse(refsheets.guides_path(self.root).exists())
        maps = dict(self.HAND_MAPS)
        row = self.row(maps)
        self.put(HAND, {**maps, "clay": clay("fist")})   # the file changed after its sha256 was stated
        self.refused("the picture changed since it was stated", refsheets.register_guides, self.root,
                     {"guides": {HAND: row}}, self.repo)
        (self.root / "refs" / "guides" / f"{HAND}--matte.png").unlink()
        self.put(HAND, {"clay": clay()})
        self.refused("is not in this title's folder", refsheets.register_guides, self.root, {"guides": {HAND: row}},
                     self.repo)
        self.put(HAND, maps)
        row["maps"]["clay"] = {"sha256": "short"}
        self.refused("must state its sha256", refsheets.register_guides, self.root, {"guides": {HAND: row}}, self.repo)

    def test_the_review_must_be_of_the_bytes_registered(self):
        maps = dict(self.HAND_MAPS)
        self.put(HAND, maps)
        row = self.row(maps)
        row["review"].update(self.report({"depth": maps["depth"]}))   # a report that names no clay
        self.refused("does not name the sha256 of the clay map(s)", refsheets.register_guides, self.root,
                     {"guides": {HAND: row}}, self.repo)
        row["review"].update(self.report({"clay": maps["clay"]}))     # and one that names no depth map
        self.refused("does not name the sha256 of the depth map(s)", refsheets.register_guides, self.root,
                     {"guides": {HAND: row}}, self.repo)
        row["review"].update(self.report({"clay": maps["clay"], "depth": maps["depth"]}))   # the matte: by the tool
        refsheets.register_guides(self.root, {"guides": {HAND: row}}, self.repo)

    def test_a_registered_row_is_checked_against_its_files_and_statements(self):
        self.register()
        path = refsheets.guides_path(self.root)
        doc = json.loads(path.read_text())
        doc["guides"][HAND]["tool"]["clay_follow_iou"] = 1.0   # a row edited by hand
        path.write_text(json.dumps(doc))
        problems = refsheets.check_guides(self.root, repo=self.repo)[HAND]
        self.assertIn("is not what its files and statements give (fields tool)", problems[0])
        self.refused("register it again", refsheets.guide, self.root, HAND)
        doc["guides"][HAND]["review"]["verdict"] = "hold"
        path.write_text(json.dumps(doc))
        self.assertIn("is 'hold', not \"pass\"", refsheets.check_guides(self.root)[HAND][0])
        self.assertIn("is not registered", refsheets.check_guides(self.root, names=["guide-other-thing"])["guide-other-thing"][0])
        path.write_text(json.dumps({"schema": "eav.refs/1", "guides": {}}))
        self.refused("is not an eav.guides/1 document", refsheets.load_guides, self.root)

    def test_the_report_is_read_again_when_the_repository_is_given(self):
        self.register()
        (self.repo / "docs" / "guide-review.md").write_text("rewritten")
        self.assertEqual(refsheets.check_guides(self.root), {HAND: []})   # without the repository: the row as stated
        self.assertIn("changed since the review row was written", refsheets.check_guides(self.root, repo=self.repo)[HAND][0])


class ChildGuideTests(GuidesBase):
    def test_a_guide_that_shows_a_child_is_registered_only_clothed(self):
        self.register_seat()
        row = refsheets.load_guides(self.root)["guides"][SEAT]
        self.assertEqual((row["shows_child"], row["child_clothed"], row["child"]["reference"]), (True, True, CHILD_SHEET))
        self.assertEqual(row["tool"]["child_reference_sha256"], sha(figure_sheet()))
        self.assertGreaterEqual(row["tool"]["child_colours_apart"], importcheck.CLOTHED_AB)
        self.assertEqual((row["tool"]["garment_on_child"], row["tool"]["garment_share_of_child"]), (1.0, 0.7798))
        self.assertEqual((row["tool"]["garment_max_share"], row["tool"]["child_one_region"]), (0.85, 1.0))
        self.assertEqual((row["review"]["child_matte_is_whole_child"], row["review"]["child_matte_sha256"]),
                         (True, sha(matte("child"))))
        self.assertEqual((row["tool"]["garment_min_share"], importcheck.GARMENT_SHARE_MIN), (0.45, 0.45))
        self.assertGreaterEqual(row["tool"]["sheet_garment_share"], 0.65)   # the sheet's own garment against its figure
        self.assertLess(row["tool"]["sheet_skin_share"], 0.35)
        self.assertEqual(row["review"]["garment_box"], GARMENT_BOX)
        self.assertEqual(refsheets.check_guides(self.root, repo=self.repo), {SEAT: []})

    def test_swapped_sampling_boxes_are_refused(self):
        """GR-01, the reviewer's probe: with the two boxes swapped the rule took skin for the garment, and a child
        whose garment area was painted skin read as clothed and was frozen."""
        why = self.refused("The boxes are swapped, or the garment box is not on the child's garment",
                           self.register_seat, boxes=(SKIN_BOX, GARMENT_BOX))
        self.assertIn("covers 0.3 of the child's figure on the sheet and the colour sampled as skin 0.7", why)
        self.assertFalse(refsheets.guides_path(self.root).exists())
        got = importcheck.child_sheet(Image.open(io.BytesIO(figure_sheet())), GARMENT_BOX, SKIN_BOX)
        self.assertEqual(got["verdict"], "pass")
        self.assertGreater(got["garment_share"], got["skin_share"])
        bare = importcheck.child_sheet(Image.open(io.BytesIO(figure_sheet(clothed=False))), GARMENT_BOX, SKIN_BOX)
        self.assertEqual(bare["verdict"], "fail")   # a sheet with no garment where the box says: no pair of colours

    def test_a_sampling_box_is_on_the_child_and_on_what_it_names(self):
        """GR-01: a box on the sheet's empty ground, boxes that overlap, a garment box on the legs."""
        cases = {"garment_box must lie on the child's own figure": ([10, 10, 60, 60], SKIN_BOX),
                 "skin_box must lie on the child's own figure": (GARMENT_BOX, [300, 60, 380, 140]),
                 "garment_box and skin_box overlap": (GARMENT_BOX, [200, 300, 250, 420]),
                 "the clothing rule could not tell them apart": ([170, 460, 230, 540], SKIN_BOX),
                 "the garment's colour fills 0.5": ([170, 395, 230, 495], SKIN_BOX),      # half on the legs
                 "of the garment box and 0.2": (GARMENT_BOX, [170, 430, 230, 530])}       # a fifth on the garment
        for fragment, boxes in cases.items():
            with self.subTest(fragment=fragment):
                self.refused(fragment, self.register_seat, boxes=boxes)
                self.assertFalse(refsheets.guides_path(self.root).exists())

    def test_the_reviewer_names_the_boxes_the_sheet_and_the_garment_matte(self):
        """GR-01: the review row repeats the boxes and the child's sheet, and the report states them and names the
        garment and child mattes by sha256."""
        row = lambda **o: self.row(self.SEAT_MAPS, sheet=SEAT_SHEET, shows_child=True, **o)        # noqa: E731
        review = lambda **o: {**row()["review"], **o}                                              # noqa: E731
        facts = {"sha256": sha(figure_sheet()), "garment_box": GARMENT_BOX, "skin_box": SKIN_BOX}
        self.put(SEAT, self.SEAT_MAPS)

        def attempt(make):
            r = row()
            make(r)
            return refsheets.register_guides(self.root, {"guides": {SEAT: r}}, self.repo)

        def without(which):
            return lambda r: r["review"].update(self.report({w: d for w, d in self.SEAT_MAPS.items() if w != which},
                                                            guide=SEAT, child=facts))

        self.refused("must repeat what the reviewer checked", attempt,
                     lambda r: r.update(review={k: v for k, v in review().items() if k != "garment_box"}))
        self.refused("must repeat what the reviewer checked", attempt,
                     lambda r: r.update(review=review(skin_box=[170, 70, 230, 131])))
        self.refused("must repeat what the reviewer checked", attempt,
                     lambda r: r.update(review=review(child_reference_sha256="0" * 64)))
        self.refused("does not state garment_box: [160, 200, 240, 400]", attempt,
                     lambda r: r["review"].update(self.report(self.SEAT_MAPS, guide=SEAT,
                                                              child={**facts, "garment_box": SKIN_BOX})))
        self.refused(f"does not state {sha(figure_sheet())}", attempt,
                     lambda r: r["review"].update(self.report(self.SEAT_MAPS, guide=SEAT,
                                                              child={**facts, "sha256": "0" * 64})))
        self.refused("does not name the sha256 of the garment map(s)", attempt, without("garment"))
        self.refused("does not name the sha256 of the child map(s)", attempt, without("child"))
        self.refused("\"is the garment matte this child's whole garment\" with yes", attempt,
                     lambda r: r.update(review=review(garment_matte_is_whole_garment=False)))
        self.assertFalse(refsheets.guides_path(self.root).exists())

    def test_a_garment_matte_of_a_few_pixels_is_refused(self):
        """GR-02, the reviewer's probe: an 8 by 8 garment matte registered."""
        why = self.refused("of the child's own matte, under the floor 0.45", self.register, SEAT,
                           {**self.SEAT_MAPS, "garment": matte("dot")}, sheet=SEAT_SHEET, shows_child=True)
        self.assertIn("covers 0.0009", why)
        self.assertFalse(refsheets.guides_path(self.root).exists())

    def test_a_garment_matte_on_the_adults_palm_is_refused(self):
        """GR-02, the reviewer's probe: a garment matte on the adult's palm registered."""
        self.refused("does not lie on the child (0.0 of it is inside the child's own matte", self.register, SEAT,
                     {**self.SEAT_MAPS, "garment": matte("palm")}, sheet=SEAT_SHEET, shows_child=True)
        self.refused("is not the child of this guide", self.register, SEAT,       # nor a "child" that is the whole hand
                     {**self.SEAT_MAPS, "child": matte("hand"), "garment": matte("palm")}, sheet=SEAT_SHEET,
                     shows_child=True)
        self.refused("is not the child of this guide", self.register, SEAT,       # nor one of a few pixels
                     {**self.SEAT_MAPS, "child": matte("dot"), "garment": matte("dot")}, sheet=SEAT_SHEET,
                     shows_child=True)
        self.assertFalse(refsheets.guides_path(self.root).exists())

    def test_a_patch_given_as_both_child_and_garment_is_refused(self):
        """GR-11, the reviewer's probes: a 160 by 160 patch given as both child and garment, the garment itself given
        as the child, and a square of the adult's palm given as both, each registered; so did a child map that is
        the garment with a sliver more. A garment over more than GARMENT_SHARE_MAX of the child map is refused, with
        every answer of the review given as yes."""
        for label, kid, cloth, share in (("a patch as both", "patch", "patch", "1.0"),
                                         ("the garment as the child", "garment", "garment", "1.0"),
                                         ("a square of the palm as both", "palm", "palm", "1.0"),
                                         ("the garment and a sliver", "neckless", "garment", "0.9577")):
            with self.subTest(label):
                why = self.refused("a garment that is the whole child leaves no head and no hands", self.register,
                                   SEAT, {**self.SEAT_MAPS, "child": matte(kid), "garment": matte(cloth)},
                                   sheet=SEAT_SHEET, shows_child=True)
                self.assertIn(f"covers {share} of the child's matte, over 0.85", why)
        self.assertFalse(refsheets.guides_path(self.root).exists())

    def test_a_child_map_is_one_connected_region(self):
        """GR-11: dots or stripes over the child registered as its map; a child is one figure."""
        why = self.refused("its child matte is not one connected region", self.register, SEAT,
                           {**self.SEAT_MAPS, "child": matte("stripes")}, sheet=SEAT_SHEET, shows_child=True)
        self.assertIn("at least 0.98", why)
        m = toddler()
        m[100:104, 100:104] = True                                   # a stray speck is not a second figure
        self.assertGreater(importcheck.largest_region(m), 0.99)
        self.assertEqual(importcheck.largest_region(np.zeros((8, 8), bool)), 0.0)
        self.assertEqual(importcheck.largest_region(np.eye(4, dtype=bool)), 0.25)      # corners do not connect
        self.assertFalse(refsheets.guides_path(self.root).exists())

    def test_the_reviewer_answers_that_the_child_map_is_the_whole_child(self):
        """GR-11: nobody was asked whether the child map is the whole child. The review row answers it, for the very
        map registered."""
        self.put(SEAT, self.SEAT_MAPS)

        def attempt(**review):
            r = self.row(self.SEAT_MAPS, sheet=SEAT_SHEET, shows_child=True)
            r["review"] = {k: v for k, v in {**r["review"], **review}.items() if v is not ...}
            return refsheets.register_guides(self.root, {"guides": {SEAT: r}}, self.repo)

        asked = "\"does the child map cover the whole child and nothing else\" with yes for the very map registered"
        self.refused(asked, attempt, child_matte_is_whole_child=...)
        self.refused(asked, attempt, child_matte_is_whole_child=False)
        self.refused(asked, attempt, child_matte_is_whole_child="yes")
        self.refused(asked, attempt, child_matte_sha256=...)
        self.refused(asked, attempt, child_matte_sha256=sha(matte("garment")))     # a yes about another map
        self.assertFalse(refsheets.guides_path(self.root).exists())
        attempt()

    def test_a_true_clothed_child_with_head_and_legs_showing_registers(self):
        """GR-11: the ceiling does not refuse a real clothed child. A smock from shoulders to above the knee, with
        the head above it and the legs below, is about 0.6 of the child, as on a frozen toddler's sheet."""
        self.register(SEAT, {**self.SEAT_MAPS, "child": matte("toddler"), "garment": matte("smock")},
                      sheet=SEAT_SHEET, shows_child=True)
        tool = refsheets.load_guides(self.root)["guides"][SEAT]["tool"]
        self.assertEqual((tool["garment_share_of_child"], tool["child_one_region"]), (0.6061, 1.0))
        self.assertTrue(importcheck.GARMENT_SHARE_MIN <= tool["garment_share_of_child"] <= importcheck.GARMENT_SHARE_MAX)
        self.assertEqual(refsheets.check_guides(self.root, repo=self.repo), {SEAT: []})

    def test_a_guide_may_raise_the_garment_floor_and_never_lower_it(self):
        for low in (0.3, 0, True, "0.5", 1.0):
            with self.subTest(floor=low):
                self.refused("a guide may raise the floor, never lower it", self.register_seat, garment_min_share=low)
        self.refused("under the floor 0.9", self.register_seat, garment_min_share=0.9)
        self.register_seat(garment_min_share=0.6)
        row = refsheets.load_guides(self.root)["guides"][SEAT]
        self.assertEqual((row["garment_min_share"], row["tool"]["garment_min_share"]), (0.6, 0.6))
        self.assertEqual(refsheets.check_guides(self.root, repo=self.repo), {SEAT: []})

    def test_refusals(self):
        row = lambda **o: self.row(self.SEAT_MAPS, sheet=SEAT_SHEET, shows_child=True, **o)        # noqa: E731
        review = lambda **o: {**row()["review"], **o}                                              # noqa: E731
        child = {"reference": CHILD_SHEET, "garment_box": GARMENT_BOX, "skin_box": SKIN_BOX}
        cases = {
            "an unclothed figure of a child is never registered": {"child_clothed": False},
            "a \"clothing\" line saying what the child wears": {"clothing": ""},
            "did not answer \"is the child clothed in every map\" with yes": {
                "review": {k: v for k, v in review().items() if k != "child_clothed_in_every_map"}},
            "with yes": {"review": review(child_clothed_in_every_map=False)},
            "\"child\" must be {reference": {"child": {"reference": CHILD_SHEET}},
            "the child's frozen sheet (anchor-<name>-<state>)": {"child": {**child, "reference": "plate-garden-spring"}},
            "the child's sheet: anchor-child-other is not frozen": {"child": {**child, "reference": "anchor-child-other"}},
            "whole numbers inside the child's sheet": {"child": {**child, "garment_box": [0, 0, 900, 900]}},
            "garment_box and skin_box overlap": {"child": {**child, "garment_box": SKIN_BOX}},
        }
        for fragment, over in cases.items():
            with self.subTest(fragment=fragment):
                self.refused(fragment, self.register_seat, **over)
                self.assertFalse(refsheets.guides_path(self.root).exists())
        for lacking in ("garment", "child"):
            self.refused("it shows a child and lacks a map", self.register, SEAT,
                         {w: d for w, d in self.SEAT_MAPS.items() if w != lacking}, sheet=SEAT_SHEET, shows_child=True)
        self.refused("must lie inside the figure's matte", self.register, SEAT,
                     {"clay": clay(), "matte": matte(), "garment": matte("garment"), "child": matte("child")},
                     sheet=SEAT_SHEET, shows_child=True)
        self.refused("carries a child's fields", self.register, SEAT, self.SEAT_MAPS, sheet=SEAT_SHEET)
        self.refused("carries a child's fields", self.register, HAND, {**self.HAND_MAPS, "child": matte("child")})

    def test_the_source_needs_the_childs_frozen_sheet_and_carries_the_fixed_words(self):
        self.register_seat()
        self.refused("must name the child's frozen sheet", refsheets.guide_source, self.root, SEAT, SEAT_SHEET)
        self.refused("must name the child's frozen sheet", refsheets.guide_source, self.root, SEAT, SEAT_SHEET,
                     refs=self.frozen_refs(MAN_SHEET))
        src = refsheets.guide_source(self.root, SEAT, SEAT_SHEET, refs=self.frozen_refs(CHILD_SHEET, MAN_SHEET))
        block = src["source_guide"]
        self.assertEqual(block["child"]["reference"], {"ref": CHILD_SHEET, "member": f"refs/{KIT}--{CHILD_SHEET}--c1.png",
                                                       "sha256": sha(figure_sheet()), "garment_box": GARMENT_BOX,
                                                       "skin_box": SKIN_BOX})
        self.assertEqual(src["members"][block["child"]["garment"]], matte("garment"))
        self.assertEqual(src["instruction_tail"], "The child wears a long white garment from shoulders to shins. "
                         + refsheets.CHILD_CLOTHED)
        self.assertEqual(src["negative_tail"], "nude, naked, unclothed, bare chest, bare torso, bare legs, underwear")
        self.assertEqual(sorted(block["guide_ref_corr"]), [CHILD_SHEET, MAN_SHEET])

    def test_a_child_sheet_frozen_again_unbinds_the_guide(self):
        self.register_seat()
        other = {f"{CHILD_SHEET}--c2.png": figure_sheet(size=(408, 600))}
        self.job("sheets-kit-2", "sheets", "refs", other)
        check_report(self.root, "sheets-kit-2", other)
        refsheets.freeze(self.root, {CHILD_SHEET: {"job": "sheets-kit-2", "file": f"{CHILD_SHEET}--c2.png"}}, BY, QUOTE,
                         replace=True)
        self.refused("register it again", refsheets.guide_source, self.root, SEAT, SEAT_SHEET,
                     refs=self.frozen_refs(CHILD_SHEET))


class GuideSourceTests(GuidesBase):
    def test_what_a_guided_item_carries(self):
        self.register()
        src = refsheets.guide_source(self.root, HAND, HAND_SHEET)
        row = refsheets.load_guides(self.root)["guides"][HAND]
        self.assertEqual((src["source"], src["source_job"], src["source_file"], src["source_sha256"]),
                         (f"sources/guide--{HAND}--clay.png", "guide", f"{HAND}--clay.png", sha(clay())))
        self.assertEqual(src["members"], {src["source"]: clay(), f"guides/{HAND}--matte.png": matte()})
        self.assertEqual(src["source_guide"], {
            "name": HAND, "map": "clay", "sha256": sha(clay()), "matte": f"guides/{HAND}--matte.png",
            "matte_sha256": sha(matte()), "size": list(SIZE), "row_sha256": refsheets.guide_row_sha256(row),
            "scene_sha256": "ab" * 32, "review_sha256": row["review"]["sha256"],
            "repaint_min_chroma": importcheck.REPAINT_MIN, "shows_child": False, "guide_ref_corr": {}})
        self.assertEqual((src["keep"], src["instruction_tail"], src["negative_tail"]), (refsheets.GUIDE_KEEP, "", ""))
        self.assertNotIn("colours, faces, composition and framing", refsheets.GUIDE_KEEP)   # not a fix's keep clause
        self.assertNotIn(src["source_job"], colab_jobs._imported_images(Record.load(self.root))[0])

    def test_refusals(self):
        self.refused("is not registered", refsheets.guide_source, self.root, HAND, HAND_SHEET)
        self.refused("is not a guide name", refsheets.guide_source, self.root, HAND_SHEET, HAND_SHEET)
        self.register()
        self.refused(f"is registered for {HAND_SHEET}, not for anchor-hand-back", refsheets.guide_source, self.root,
                     HAND, "anchor-hand-back")
        for which in ("depth", "edge", "matte"):
            with self.subTest(map=which):
                self.refused("only its clay map may be an edit's source", refsheets.guide_source, self.root, HAND,
                             HAND_SHEET, which=which)
        good = self.frozen_refs(MAN_SHEET)[0]
        for bad in ({**good, "ref": HAND}, {k: v for k, v in good.items() if k != "ref"},
                    {**good, "ref": "plate-garden-spring"}, {"job": KIT, "file": f"{MAN_SHEET}--c1.png"}, "x"):
            with self.subTest(ref=str(bad)[:40]):
                self.refused("every reference of a guided item is a frozen anchor", refsheets.guide_source, self.root,
                             HAND, HAND_SHEET, refs=[bad])
        refsheets.guide_file(self.root, HAND, "clay").write_bytes(clay("fist"))
        self.refused("the picture changed since it was stated", refsheets.guide_source, self.root, HAND, HAND_SHEET)

    def test_a_guide_is_never_a_reference(self):
        self.register()
        for fn in (refsheets.section, lambda n: refsheets.resolve(self.root, n)):
            self.refused("is a geometry guide, not a reference", fn, HAND)
        before = refsheets.path(self.root).read_bytes()
        files = {f"{HAND}--c1.png": painted()}
        self.job("sheets-kit-9", "sheets", "refs", files)
        check_report(self.root, "sheets-kit-9", files)
        self.refused("never frozen", refsheets.freeze, self.root,
                     {HAND: {"job": "sheets-kit-9", "file": f"{HAND}--c1.png"}}, BY, QUOTE)
        self.assertEqual(refsheets.path(self.root).read_bytes(), before)
        self.assertNotIn(HAND, json.dumps(refsheets.load(self.root)))


class CheckJobTests(GuidesBase):
    def setUp(self):
        super().setUp()
        self.register()
        self.files = {f"{HAND_SHEET}--c1.png": painted(), f"{HAND_SHEET}--c2.png": painted()}

    def problems(self, job_id, **kw):
        self.guided_job(job_id, HAND, HAND_SHEET, self.files, imported=False, **kw)
        return refsheets.check_guide_job(self.root, job_id, repo=self.repo)

    def test_an_honest_job_passes(self):
        got = self.problems("edit-guide-1", refs=(MAN_SHEET,))
        self.assertEqual((got["guided"], got["problems"]), (2, []))
        self.assertEqual([i["key"] for i in got["items"]], [f"{HAND_SHEET}--c1", f"{HAND_SHEET}--c2"])
        want = round(importcheck.similarity(Image.open(io.BytesIO(clay())),
                                            Image.open(io.BytesIO(figure_sheet(size=(480, 640))))), 4)
        self.assertEqual(got["items"][0]["guide_ref_corr"], {MAN_SHEET: want})
        with mock.patch.object(cli, "REPO", self.repo):
            code, out = run("refpipe-guides", "--root", self.root, "--check-job", "edit-guide-1")
        self.assertEqual(code, 0, out)
        self.assertIn("2 guided item(s), 0 problem(s). Every guided item is bound to its registered guide.", out)
        self.assertIn(f"clay against its references: {MAN_SHEET} {want}", out)

    def test_each_tampering_is_a_problem(self):
        def set_item(**over):
            return lambda doc, members: [i.update(over) for i in doc["items"]]

        def in_block(**over):
            return lambda doc, members: [i["source_guide"].update(over) for i in doc["items"]]

        def member(name, data):
            return lambda doc, members: members.update({name: data})

        def text(old, new):
            return lambda doc, members: [i.update(instruction=i["instruction"].replace(old, new)) for i in doc["items"]]

        clay_member, matte_member = f"sources/guide--{HAND}--clay.png", f"guides/{HAND}--matte.png"
        cases = {
            "the clay packed in the job": member(clay_member, clay("fist")),
            "the matte packed in the job": member(matte_member, matte("fist")),
            "the item states 000000000000) is not the registered one": in_block(sha256="0" * 64),
            "its registry row changed since the job was built": in_block(row_sha256="0" * 64),
            "is not the guide's clay map": in_block(map="depth"),
            "the item's source is not the guide's clay map": set_item(source_job="sheets-giant-1"),
            "takes no mask and no canvas": set_item(mask={"boxes": [[0, 0, 9, 9]], "grow": 1, "feather": 1}),
            "no mask and no canvas": set_item(canvas={"width": 928, "height": 1664}),
            "does not carry the guide's keep clause": text(refsheets.GUIDE_KEEP, ""),
            "in place of a fix's": text(refsheets.GUIDE_KEEP, refsheets.GUIDE_KEEP + " " + colab_jobs.EDIT_KEEP),
            "is registered for anchor-hand-palm, and the item is anchor-hand-back": set_item(base="anchor-hand-back"),
            "and the item is anchor-hand-back--x": lambda doc, members: [i.update(key=i["key"].replace("palm--c", "back--x"))
                                                                         for i in doc["items"]],
            "the item's repaint floor 0.5 is not the registered 8.0": in_block(repaint_min_chroma=0.5),
            "disagree on whether the guide shows a child": in_block(shows_child=True),
            "'refs/x.png' is not a frozen anchor": set_item(refs=[{"member": "refs/x.png", "sha256": "0" * 64}]),
            f"reference '{HAND}' is not a frozen anchor": set_item(refs=[{"ref": HAND, "member": clay_member}]),
            "serves an edit of refs only": lambda doc, members: doc.update(target="f01"),
            "a guide serves an edit of": lambda doc, members: doc.update(kind="stills"),
            "guide 'guide-other-thing' is not registered": in_block(name="guide-other-thing"),
        }
        for n, (fragment, edit) in enumerate(cases.items()):
            with self.subTest(fragment=fragment):
                got = self.problems(f"edit-guide-t{n}", edit=edit)
                self.assertTrue(any(fragment in p for p in got["problems"]), got["problems"])

    def test_a_reference_must_be_the_frozen_pick(self):
        other = figure_sheet(clothed=False, size=(480, 640))

        def swap(doc, members):
            members[f"refs/{KIT}--{MAN_SHEET}--c1.png"] = other

        got = self.problems("edit-guide-2", refs=(MAN_SHEET,), edit=swap)
        self.assertTrue(any(f"reference {MAN_SHEET}: the bytes packed in the job are not the frozen pick's" in p
                            for p in got["problems"]), got["problems"])

    def test_a_changed_registry_or_a_changed_file_unbinds_the_job(self):
        self.guided_job("edit-guide-3", HAND, HAND_SHEET, self.files, imported=False)
        self.assertEqual(refsheets.check_guide_job(self.root, "edit-guide-3", repo=self.repo)["problems"], [])
        self.register(made_by="another maker", replace=[HAND])   # the registry changed after the job was built
        got = refsheets.check_guide_job(self.root, "edit-guide-3", repo=self.repo)
        self.assertTrue(all("its registry row changed since the job was built" in p for p in got["problems"]))
        self.assertEqual(len(got["problems"]), 2)
        refsheets.guide_file(self.root, HAND, "clay").write_bytes(clay("fist"))   # and one byte of the registered file
        got = refsheets.check_guide_job(self.root, "edit-guide-3", repo=self.repo)
        self.assertTrue(any("the picture changed since it was stated" in p for p in got["problems"]), got["problems"])
        with mock.patch.object(cli, "REPO", self.repo):
            code, out = run("refpipe-guides", "--root", self.root, "--check-job", "edit-guide-3")
        self.assertEqual(code, 1, out)
        self.assertIn("NOT OK", out)

    def test_a_job_without_a_guided_item_and_a_smuggled_guide(self):
        self.job("edit-plain-1", "edit", "refs", {"anchor-giant-winter--c1.png": self.files[f"{HAND_SHEET}--c1.png"]})
        got = refsheets.check_guide_job(self.root, "edit-plain-1")
        self.assertEqual((got["guided"], got["problems"]), (0, ["edit-plain-1 holds no item made from a guide"]))
        with mock.patch.object(cli, "REPO", self.repo):
            self.assertEqual(run("refpipe-guides", "--root", self.root, "--check-job", "edit-plain-1")[0], 1)
        self.assertIn("cannot be read", refsheets.check_guide_job(self.root, "edit-none-1")["problems"][0])

        def strip(doc, members):
            for i in doc["items"]:
                del i["source_guide"]

        got = self.problems("edit-guide-4", edit=strip)   # the clay as a source with no block: not an ordinary fix
        self.assertEqual(got["guided"], 0)
        self.assertEqual(len(got["problems"]), 2)
        self.assertIn("names a guide (sources/guide--guide-hand-palm--clay.png) and carries no source_guide block",
                      got["problems"][0])

    def test_a_child_guide_needs_its_fixed_words_and_its_sheet(self):
        self.register_seat()
        files = {f"{SEAT_SHEET}--c1.png": painted("seat", WHITE)}

        def drop_word(doc, members):
            for i in doc["items"]:
                i["negative"] = i["negative"].replace("bare legs, ", "").replace("nude, ", "")

        def drop_sentence(doc, members):
            for i in doc["items"]:
                i["instruction"] = i["instruction"].replace(refsheets.CHILD_CLOTHED, "")

        def drop_sheet(doc, members):
            for i in doc["items"]:
                i["refs"] = []

        def other_boxes(doc, members):
            for i in doc["items"]:
                i["source_guide"]["child"]["reference"]["skin_box"] = GARMENT_BOX

        def other_garment(doc, members):
            members[f"guides/{SEAT}--garment.png"] = matte("fist")

        self.guided_job("edit-seat-1", SEAT, SEAT_SHEET, files, refs=(CHILD_SHEET,), imported=False)
        self.assertEqual(refsheets.check_guide_job(self.root, "edit-seat-1", repo=self.repo)["problems"], [])
        cases = {"the negative prompt lacks the fixed word(s) nude, bare legs": drop_word,
                 "does not carry the fixed clothing words": drop_sentence,
                 f"the child's frozen sheet {CHILD_SHEET} (as it was when the guide was registered) is not among": drop_sheet,
                 "the item's sampling boxes are not the registry's": other_boxes,
                 "the garment matte packed in the job is not the registered one": other_garment}
        for n, (fragment, edit) in enumerate(cases.items()):
            with self.subTest(fragment=fragment):
                self.guided_job(f"edit-seat-t{n}", SEAT, SEAT_SHEET, files, refs=(CHILD_SHEET,), imported=False, edit=edit)
                got = refsheets.check_guide_job(self.root, f"edit-seat-t{n}", repo=self.repo)
                self.assertTrue(any(fragment in p for p in got["problems"]), got["problems"])


class GuideRowTests(unittest.TestCase):
    """The three measures on pictures alone."""

    def img(self, data):
        return Image.open(io.BytesIO(data))

    def test_follow_reads_the_silhouette(self):
        m = self.img(matte())
        own = importcheck.guide_follow(self.img(clay()), m)
        self.assertEqual(own["verdict"], "pass")
        self.assertGreaterEqual(own["iou"], 0.95)
        good = importcheck.guide_follow(self.img(painted()), m)
        self.assertEqual((good["verdict"], good["min"]), ("pass", importcheck.GUIDE_MIN))
        folded = importcheck.guide_follow(self.img(painted("fist")), m)   # the fingers folded away: another hand
        self.assertEqual(folded["verdict"], "fail")
        self.assertLess(folded["iou"], importcheck.GUIDE_MIN)
        busy = importcheck.guide_follow(self.img(painted(busy=True)), m)
        self.assertEqual(busy["verdict"], "unreviewed")
        self.assertIn("no plain ground", busy["detail"])
        self.assertEqual(importcheck.guide_follow(self.img(resized(painted(), (664, 664))), m)["verdict"], "unreviewed")
        empty = Image.new("L", SIZE, 0)
        self.assertEqual(importcheck.guide_follow(self.img(painted()), empty)["verdict"], "unreviewed")
        self.assertEqual(importcheck.GUIDE_MIN, 0.80)

    def test_the_ground_may_grade_and_hold_two_tones(self):
        a = np.asarray(self.img(painted())).copy()
        a[1260:] = (150, 120, 90)   # a floor under the pale wall, edge to edge
        fg, share = importcheck.foreground(Image.fromarray(a))
        self.assertGreaterEqual(share, 0.99)
        m = importcheck._matte(self.img(matte()), fg.shape)
        self.assertGreaterEqual((fg & m).sum() / (fg | m).sum(), 0.9)
        fg, share = importcheck.foreground(self.img(painted(busy=True)))
        self.assertIsNone(fg)
        self.assertLess(share, importcheck.GROUND_PLAIN)

    def test_repaint_reads_grey_clay_as_not_repainted(self):
        m, c = self.img(matte()), self.img(clay())
        grey = importcheck.guide_repaint(c, c, m)
        self.assertEqual((grey["verdict"], grey["chroma"], grey["source_chroma"], grey["min"], grey["shading_corr"]),
                         ("fail", 0.0, 0.0, importcheck.REPAINT_MIN, 1.0))
        done = importcheck.guide_repaint(self.img(painted()), c, m)
        self.assertEqual(done["verdict"], "pass")
        self.assertGreater(done["chroma"], 2 * importcheck.REPAINT_MIN)
        self.assertEqual(done["source_chroma"], 0.0)
        self.assertLess(abs(done["shading_corr"]), 0.5)   # flat paint: the render's shading is gone
        warm = (np.asarray(c).astype(float) * (1.0, 0.82, 0.66)).clip(0, 255).astype(np.uint8)
        sepia = importcheck.guide_repaint(Image.fromarray(warm), c, m)   # colour over the render's own shading
        self.assertGreater(sepia["chroma"], importcheck.REPAINT_MIN)
        self.assertEqual((sepia["verdict"], sepia["shading_max"]), ("fail", importcheck.SHADING_MAX))
        self.assertGreater(sepia["shading_corr"], 0.99)
        self.assertEqual(importcheck.SHADING_MAX, 0.95)
        tinted = np.asarray(c).astype(int) + (4, 0, -4)   # the clay with a faint warm cast is still clay
        faint = importcheck.guide_repaint(Image.fromarray(tinted.clip(0, 255).astype(np.uint8)), c, m)
        self.assertEqual(faint["verdict"], "fail")
        self.assertGreater(faint["shading_corr"], 0.99)
        self.assertEqual(importcheck.guide_repaint(self.img(painted()), c, m, floor=60)["verdict"], "fail")
        for bad in (0, -1, True, "8", 500):
            self.assertEqual(importcheck.guide_repaint(self.img(painted()), c, m, floor=bad)["verdict"], "unreviewed")
        self.assertEqual(importcheck.guide_repaint(self.img(painted()), c, Image.new("L", SIZE, 0))["verdict"], "unreviewed")
        self.assertEqual(importcheck.REPAINT_MIN, 8.0)

    def test_clothed_reads_the_garment_colour_of_the_childs_sheet(self):
        g, sheet = self.img(matte("garment")), self.img(figure_sheet())
        clothed = importcheck.child_clothed(self.img(painted("seat", WHITE)), g, sheet, GARMENT_BOX, SKIN_BOX)
        self.assertEqual(clothed["verdict"], "pass")
        self.assertGreaterEqual(clothed["garment_share"], 0.9)
        bare = importcheck.child_clothed(self.img(painted("seat", SKIN)), g, sheet, GARMENT_BOX, SKIN_BOX)
        self.assertEqual(bare["verdict"], "fail")
        self.assertGreaterEqual(bare["skin_share"], 0.9)
        other = importcheck.child_clothed(self.img(painted("seat", (40, 90, 200))), g, sheet, GARMENT_BOX, SKIN_BOX)
        self.assertEqual((other["verdict"], other["garment_share"]), ("fail", 0.0))   # neither colour: not the garment
        half = np.asarray(self.img(painted("seat", WHITE))).copy()
        half[464:600, 560:760] = SKIN   # the garment ends at the waist
        short = importcheck.child_clothed(Image.fromarray(half), g, sheet, GARMENT_BOX, SKIN_BOX)
        self.assertEqual(short["verdict"], "fail")
        for boxes in ((GARMENT_BOX, GARMENT_BOX), (None, SKIN_BOX), ([0, 0, 900, 900], SKIN_BOX), ([1.5, 0, 9, 9], SKIN_BOX)):
            got = importcheck.child_clothed(self.img(painted("seat", WHITE)), g, sheet, *boxes)
            self.assertEqual(got["verdict"], "unreviewed", boxes)
        empty = importcheck.child_clothed(self.img(painted("seat", WHITE)), Image.new("L", SIZE, 0), sheet, GARMENT_BOX, SKIN_BOX)
        self.assertEqual(empty["verdict"], "unreviewed")

    def test_a_tint_by_regions_and_a_turned_over_clay_are_still_the_clay(self):
        """GR-07: one correlation over the whole figure passed a clay tinted in two regions and one with its
        lightness turned over; a figure too small to judge passed at 0.0."""
        m, c = self.img(matte()), self.img(clay())
        two = importcheck.guide_repaint(self.img(tinted(how="two")), c, m)
        self.assertEqual(two["verdict"], "fail")
        self.assertLess(abs(two["shading_corr"]), importcheck.SHADING_MAX)     # the whole figure no longer shows it
        self.assertGreaterEqual(two["shading_local"], 0.98)                    # and the small windows do
        self.assertGreater(two["chroma"], importcheck.REPAINT_MIN)
        over = importcheck.guide_repaint(self.img(tinted(how="inverted")), c, m)
        self.assertEqual(over["verdict"], "fail")
        self.assertLess(over["shading_corr"], -0.99)
        honest = importcheck.guide_repaint(self.img(painted()), c, m)
        self.assertEqual(honest["verdict"], "pass")
        self.assertLess(honest["shading_local"], 0.5)
        self.assertGreaterEqual(honest["shading_windows"], 3)
        tiny = importcheck.guide_repaint(self.img(painted()), c, self.img(matte("dot")))
        self.assertEqual(tiny["verdict"], "unreviewed")
        self.assertIn("under 200", tiny["detail"])
        flat = Image.new("RGB", SIZE, SKIN)   # nothing to compare on either side: not judged, never a pass
        for a, b in ((flat, c), (self.img(painted()), Image.new("RGB", SIZE, (150, 150, 150)))):
            got = importcheck.guide_repaint(a, b, m)
            self.assertEqual(got["verdict"], "unreviewed")
            self.assertIn("no lightness spread", got["detail"])

    def test_a_white_garment_is_not_asked_for_chroma(self):
        """GR-07: a child in a long white garment is mostly white; the garment's matte is left out of the reading."""
        m, c, g = self.img(matte("child")), self.img(clay("seat")), self.img(matte("garment"))
        white = np.asarray(self.img(painted("seat", WHITE))).copy()
        white[250:290, 600:720] = SHADOW   # a shadow tone across the face, so the head has two tones to read
        cand = Image.fromarray(white)
        whole = importcheck.guide_repaint(cand, c, m)
        self.assertEqual(whole["verdict"], "fail")
        self.assertLess(whole["chroma"], importcheck.REPAINT_MIN)
        rest = importcheck.guide_repaint(cand, c, m, exclude=g)
        self.assertEqual(rest["verdict"], "pass")
        self.assertGreater(rest["chroma"], 2 * importcheck.REPAINT_MIN)
        self.assertEqual(importcheck.guide_repaint(cand, c, m, exclude=Image.new("L", (8, 8), 0))["verdict"], "unreviewed")

    def test_clothed_reads_lightness_as_well_as_colour(self):
        """GR-03: grey clay and black have a white garment's colour (a, b) and not its lightness; both read as the
        garment until the lightness was read too."""
        g, sheet = self.img(matte("garment")), self.img(figure_sheet())
        for what, fill in (("grey clay", (150, 150, 150)), ("black", (12, 12, 12)), ("a dark shadow", (120, 118, 112))):
            with self.subTest(what=what):
                got = importcheck.child_clothed(self.img(painted("seat", fill)), g, sheet, GARMENT_BOX, SKIN_BOX)
                self.assertEqual((got["verdict"], got["garment_share"]), ("fail", 0.0))
        folds = np.asarray(self.img(painted("seat", WHITE))).copy()
        folds[420:520, 560:760] = (214, 214, 208)   # a fold in shade: still the garment
        shaded = importcheck.child_clothed(Image.fromarray(folds), g, sheet, GARMENT_BOX, SKIN_BOX)
        self.assertEqual(shaded["verdict"], "pass")
        self.assertEqual((importcheck.CLOTHED_L, importcheck.CLOTHED_AB, importcheck.CLOTHED_MIN, importcheck.BARE_MAX),
                         (20.0, 12.0, 0.60, 0.25))

    def test_a_white_dot_is_not_a_garment(self):
        """GR-02: inside the child's whole garment matte a 16 by 16 white dot on bare skin is no garment."""
        g, sheet = self.img(matte("garment")), self.img(figure_sheet())
        bare = np.asarray(self.img(painted("seat", SKIN))).copy()
        bare[456:472, 652:668] = WHITE
        got = importcheck.child_clothed(Image.fromarray(bare), g, sheet, GARMENT_BOX, SKIN_BOX)
        self.assertEqual(got["verdict"], "fail")
        self.assertLess(got["garment_share"], 0.01)
        self.assertGreater(got["skin_share"], 0.9)
        dot_only = importcheck.child_clothed(Image.fromarray(bare), self.img(matte("dot")), sheet, GARMENT_BOX, SKIN_BOX)
        self.assertEqual(dot_only["verdict"], "pass")   # which is why such a matte is never registered

    def test_the_same_pixels_in_another_file_are_the_same_picture(self):
        c = self.img(clay())
        self.assertEqual(importcheck.pixels_sha256(c), importcheck.pixels_sha256(self.img(recoded(clay()))))
        self.assertEqual(importcheck.pixels_sha256(self.img(matte())), importcheck.pixels_sha256(self.img(matte()).convert("RGB")))
        self.assertNotEqual(importcheck.pixels_sha256(c), importcheck.pixels_sha256(self.img(clay("fist"))))

    def test_only_passing_rows_hold(self):
        ok = {"verdict": "pass"}
        self.assertEqual(importcheck.rows_hold({"ref_paste": ok}), [])
        self.assertEqual(importcheck.rows_hold({}), ["ref_paste: no row"])
        self.assertIn("ref_paste: fail (ref_corr 0.9, source_corr 0.2)",
                      importcheck.rows_hold({"ref_paste": {"verdict": "fail", "ref_corr": 0.9, "source_corr": 0.2}})[0])
        guided = {"ref_paste": ok, "guided": True, "owes": ["guide_follow", "guide_repaint"], "guide_follow": ok,
                  "guide_repaint": ok}
        self.assertEqual(importcheck.rows_hold(guided), [])
        self.assertEqual(importcheck.rows_hold({**guided, "owes": []}), [])
        self.assertEqual(importcheck.rows_hold({**guided, "owes": [], "guide_follow": {"verdict": "unreviewed"}}),
                         ["guide_follow: unreviewed"])   # a list that leaves the guide rows out does not waive them
        del guided["guide_repaint"]
        self.assertEqual(importcheck.rows_hold(guided), ["guide_repaint: no row"])
        unsaid = {"ref_paste": ok, "guided": True, "guide_follow": ok, "guide_repaint": ok}
        self.assertEqual(importcheck.rows_hold(unsaid), ["child_clothed: no row"])   # unsaid: the child's row is owed
        self.assertEqual(importcheck.rows_hold({**unsaid, "child_clothed": ok}), [])


class ImportCheckTests(GuidesBase):
    def setUp(self):
        super().setUp()
        self.register()

    def test_an_honest_result_passes_and_a_pasted_reference_fails_twice(self):
        man = resized(figure_sheet(size=(480, 640)))
        files = {f"{HAND_SHEET}--c1.png": painted(), f"{HAND_SHEET}--c2.png": man, f"{HAND_SHEET}--c3.png": clay(),
                 f"{HAND_SHEET}--c4.png": painted("fist")}
        self.guided_job("edit-guide-1", HAND, HAND_SHEET, files, refs=(MAN_SHEET,))
        rows, doc = self.checked("edit-guide-1", files)
        self.assertEqual((doc["check_version"], importcheck.CHECK_VERSION), (4, 4))
        honest, paste, grey, folded = (rows[f"{HAND_SHEET}--c{n}"] for n in (1, 2, 3, 4))
        self.assertEqual([honest[k]["verdict"] for k in ("ref_paste", "guide_follow", "guide_repaint")], ["pass"] * 3)
        self.assertEqual((honest["guided"], honest["guide"], honest["owes"]), (True, HAND, ["guide_follow", "guide_repaint"]))
        self.assertEqual((honest["guide_sha256"], honest["guide_matte_sha256"]), (sha(clay()), sha(matte())))
        self.assertNotIn("child_clothed", honest)
        self.assertGreater(honest["ref_paste"]["source_corr"], honest["ref_paste"]["ref_corr"])
        self.assertEqual((paste["ref_paste"]["verdict"], paste["guide_follow"]["verdict"]), ("fail", "fail"))
        self.assertGreater(paste["ref_paste"]["ref_corr"], 0.99)
        self.assertEqual((grey["guide_follow"]["verdict"], grey["guide_repaint"]["verdict"]), ("pass", "fail"))
        self.assertEqual((folded["guide_follow"]["verdict"], folded["guide_repaint"]["verdict"]), ("fail", "pass"))
        self.assertEqual(importcheck.rows_hold(honest), [])
        for bad in (paste, grey, folded):
            self.assertTrue(importcheck.rows_hold(bad))

    def test_an_unguided_item_has_no_guide_rows(self):
        files = {"anchor-giant-winter--c1.png": self.files["anchor-giant-winter--c1.png"]}
        self.job("edit-plain-1", "edit", "refs", files)
        rows, _ = self.checked("edit-plain-1", files)
        row = rows["anchor-giant-winter--c1"]
        self.assertEqual(row["ref_paste"]["verdict"], "pass")
        self.assertFalse({"guided", "guide_follow", "guide_repaint", "child_clothed", "owes"} & set(row))

    def test_a_block_that_cannot_be_read_is_unreviewed_never_a_pass(self):
        files = {f"{HAND_SHEET}--c1.png": painted()}

        def no_matte(doc, members):
            del members[f"guides/{HAND}--matte.png"]

        def unsaid(doc, members):
            del doc["items"][0]["source_guide"]["shows_child"]

        def not_a_block(doc, members):
            doc["items"][0]["source_guide"] = "guide-hand-palm"

        self.guided_job("edit-guide-a", HAND, HAND_SHEET, files, edit=no_matte)
        row = self.checked("edit-guide-a", files)[0][f"{HAND_SHEET}--c1"]
        self.assertEqual((row["guide_follow"]["verdict"], row["guide_repaint"]["verdict"]), ("unreviewed", "unreviewed"))
        self.guided_job("edit-guide-b", HAND, HAND_SHEET, files, edit=unsaid)
        row = self.checked("edit-guide-b", files)[0][f"{HAND_SHEET}--c1"]
        self.assertEqual((row["guide_follow"]["verdict"], row["child_clothed"]["verdict"]), ("pass", "unreviewed"))
        self.assertEqual(row["owes"], ["guide_follow", "guide_repaint", "child_clothed"])
        self.guided_job("edit-guide-c", HAND, HAND_SHEET, files, edit=not_a_block)
        row = self.checked("edit-guide-c", files)[0][f"{HAND_SHEET}--c1"]
        self.assertEqual({row[k]["verdict"] for k in ("guide_follow", "guide_repaint", "child_clothed")}, {"unreviewed"})
        for r in (row,):
            self.assertTrue(importcheck.rows_hold(r))

    def test_a_damaged_member_is_unreviewed_never_a_crash(self):
        """GR-10: a member of inputs.zip whose bytes no longer match its checksum raised BadZipFile."""
        files = {f"{HAND_SHEET}--c1.png": painted()}
        for n, member in enumerate((f"guides/{HAND}--matte.png", f"sources/guide--{HAND}--clay.png")):
            with self.subTest(member=member):
                job = f"edit-guide-z{n}"
                path = self.guided_job(job, HAND, HAND_SHEET, files)
                raw = bytearray(path.read_bytes())
                with zipfile.ZipFile(path) as z:
                    info = z.getinfo(member)
                at = info.header_offset + 30 + len(info.filename.encode()) + 40   # inside the stored bytes
                raw[at] ^= 0xFF
                path.write_bytes(bytes(raw))
                with zipfile.ZipFile(path) as z:
                    self.assertRaises(zipfile.BadZipFile, z.read, member)
                row = self.checked(job, files)[0][f"{HAND_SHEET}--c1"]
                self.assertEqual((row["guide_follow"]["verdict"], row["guide_repaint"]["verdict"]),
                                 ("unreviewed", "unreviewed"))
                self.assertTrue(importcheck.rows_hold(row))
                self.refused("unreviewed", self.freeze, job)
                self.assertTrue(refsheets.check_guide_job(self.root, job, repo=self.repo)["problems"])
        bad = self.guided_job("edit-guide-z9", HAND, HAND_SHEET, files)
        with zipfile.ZipFile(bad, "w") as z:
            z.writestr("job.json", "[]")
        self.refused("holds no current row for this file", self.freeze, "edit-guide-z9")
        self.assertIn("is not an object", refsheets.check_guide_job(self.root, "edit-guide-z9")["problems"][0])

    def test_the_child_row_of_a_guide_that_shows_a_child(self):
        self.register_seat()
        files = {f"{SEAT_SHEET}--c1.png": painted("seat", WHITE), f"{SEAT_SHEET}--c2.png": painted("seat", SKIN)}
        self.guided_job("edit-seat-1", SEAT, SEAT_SHEET, files, refs=(CHILD_SHEET,))
        rows, _ = self.checked("edit-seat-1", files)
        clothed, bare = rows[f"{SEAT_SHEET}--c1"], rows[f"{SEAT_SHEET}--c2"]
        self.assertEqual(clothed["owes"], ["guide_follow", "guide_repaint", "child_clothed"])
        self.assertEqual([clothed[k]["verdict"] for k in ("ref_paste", "guide_follow", "guide_repaint", "child_clothed")],
                         ["pass"] * 4)
        self.assertEqual(bare["child_clothed"]["verdict"], "fail")
        self.assertEqual(importcheck.rows_hold(clothed), [])
        self.assertIn("child_clothed: fail", importcheck.rows_hold(bare)[0])


class FreezeTests(GuidesBase):
    def test_a_pasted_reference_is_no_longer_frozen(self):
        """The gap (found 22 Dec 2026): a reference edit is frozen without a pick, and only the pick read the paste
        row. The candidate here is its own reference, pasted whole; the check line calls it clean."""
        pasted = self.kit[f"{MAN_SHEET}--c1.png"]
        files = {"anchor-giant-winter--c1.png": pasted}
        self.job("edit-refs-9", "edit", "refs", files, model=BF16_RUN)
        zip_path = self.root / "jobs" / "edit-refs-9" / "inputs.zip"
        with zipfile.ZipFile(zip_path, "w") as z:
            z.writestr("job.json", json.dumps({"items": [{"key": "anchor-giant-winter--c1", "source": "sources/s.png",
                                                          "refs": [{"member": "refs/r.png", "ref": MAN_SHEET}]}]}))
            z.writestr("sources/s.png", self.files["anchor-giant-winter--c1.png"])
            z.writestr("refs/r.png", pasted)
        check_report(self.root, "edit-refs-9", files)
        pick = {"anchor-giant-winter": {"job": "edit-refs-9", "file": "anchor-giant-winter--c1.png"}}
        before = refsheets.path(self.root).read_bytes()
        why = self.refused("ref_paste: fail (ref_corr 1.0", refsheets.freeze, self.root, pick, BY, QUOTE)
        self.assertIn("nothing overrides this at the freeze", why)
        # GR-08: the refusal names the way on, and it is not an override
        self.assertIn("The way on is a new job with corrected inputs: for a fix that the paste rule reads as its "
                      "reference, a masked edit of the defect alone, or the same fix without the look-alike reference", why)
        self.assertNotIn("replace", refsheets.freeze.__code__.co_varnames[7:])   # no new switch at the freeze
        self.assertEqual(refsheets.freeze.__code__.co_varnames[:7],
                         ("root", "picks", "by", "quote", "replace", "signoff", "repo"))
        self.assertEqual(refsheets.path(self.root).read_bytes(), before)
        with mock.patch.object(refsheets, "_import_rows_hold", return_value=None):   # the freeze as it was until then
            refsheets.freeze(self.root, pick, BY, QUOTE)
        self.assertEqual(refsheets.load(self.root)["anchors"]["anchor-giant-winter"]["sha256"], sha(pasted))

    def test_an_ordinary_reference_fix_is_frozen_with_its_import_rows(self):
        files = {"anchor-giant-winter--c1.png": self.files["anchor-giant-winter--c1.png"]}
        self.job("edit-refs-1", "edit", "refs", files, model=BF16_RUN)
        check_report(self.root, "edit-refs-1", files)
        refsheets.freeze(self.root, {"anchor-giant-winter": {"job": "edit-refs-1", "file": "anchor-giant-winter--c1.png"}},
                         BY, QUOTE)
        entry = refsheets.load(self.root)["anchors"]["anchor-giant-winter"]
        self.assertEqual(entry["import_check"], {"verdict": "pass", "rows": ["ref_paste"], "how": "inputs.zip",
                                                 "check_version": importcheck.CHECK_VERSION})
        self.assertNotIn("import_check", refsheets.load(self.root)["anchors"][CHILD_SHEET])   # a sheets pick: no rows

    def test_without_the_zip_only_a_current_report_row_stands_in(self):
        files = {"anchor-giant-winter--c1.png": self.files["anchor-giant-winter--c1.png"]}
        self.job("edit-refs-1", "edit", "refs", files, model=BF16_RUN)
        check_report(self.root, "edit-refs-1", files)
        digest = sha(files["anchor-giant-winter--c1.png"])
        (self.root / "jobs" / "edit-refs-1" / "inputs.zip").unlink()
        pick = {"anchor-giant-winter": {"job": "edit-refs-1", "file": "anchor-giant-winter--c1.png"}}
        report = importcheck.report_path(self.root, "edit-refs-1")
        report.parent.mkdir(parents=True, exist_ok=True)

        def write(version, **row):
            report.write_text(json.dumps({"schema": importcheck.SCHEMA, "check_version": version, "job": "edit-refs-1",
                                          "candidates": [{"key": "anchor-giant-winter--c1", "sha256": digest, **row}]}))

        src = {"source_sha256": sha(files["anchor-giant-winter--c1.png"])}
        self.refused("holds no current row for this file", refsheets.freeze, self.root, pick, BY, QUOTE)
        write(importcheck.CHECK_VERSION - 1, ref_paste={"verdict": "pass"}, **src)
        self.refused("holds no current row for this file", refsheets.freeze, self.root, pick, BY, QUOTE)
        write(importcheck.CHECK_VERSION, ref_paste={"verdict": "pass"})   # GR-09: a row that does not say its source
        self.refused("that says what its source and references were", refsheets.freeze, self.root, pick, BY, QUOTE)
        write(importcheck.CHECK_VERSION, **src)
        self.refused("ref_paste: no row", refsheets.freeze, self.root, pick, BY, QUOTE)
        write(importcheck.CHECK_VERSION, ref_paste={"verdict": "fail", "ref_corr": 0.8, "source_corr": 0.1}, **src)
        self.refused("ref_paste: fail (ref_corr 0.8, source_corr 0.1)", refsheets.freeze, self.root, pick, BY, QUOTE)
        write(importcheck.CHECK_VERSION, ref_paste={"verdict": "pass"}, guided=True, guide=HAND, **src)
        self.refused("guide_follow: no row", refsheets.freeze, self.root, pick, BY, QUOTE)
        write(importcheck.CHECK_VERSION, ref_paste={"verdict": "pass"}, **src)
        refsheets.freeze(self.root, pick, BY, QUOTE)
        entry = refsheets.load(self.root)["anchors"]["anchor-giant-winter"]
        self.assertEqual(entry["import_check"]["how"], "review/import-check-edit-refs-1.json")

    def test_a_guided_candidate_is_frozen_only_when_every_row_passes(self):
        self.register()
        faint = (np.asarray(Image.open(io.BytesIO(clay()))).astype(int) + (4, 0, -4)).clip(0, 255).astype(np.uint8)
        files = {f"{HAND_SHEET}--c1.png": painted(), f"{HAND_SHEET}--c2.png": painted("fist"),
                 f"{HAND_SHEET}--c3.png": png_of(faint), f"{HAND_SHEET}--c4.png": painted(busy=True),
                 f"{HAND_SHEET}--c5.png": tinted(how="two"), f"{HAND_SHEET}--c6.png": tinted(how="inverted")}
        self.guided_job("edit-guide-1", HAND, HAND_SHEET, files)
        self.refused("guide_follow: fail (iou", self.freeze, "edit-guide-1", n=2)
        self.refused("guide_repaint: fail (chroma", self.freeze, "edit-guide-1", n=3)
        self.refused("guide_follow: unreviewed", self.freeze, "edit-guide-1", n=4)
        self.refused("shading_corr -0.7361, shading_local 0.985)", self.freeze, "edit-guide-1", n=5)   # GR-07: by regions
        self.refused("guide_repaint: fail (chroma 18.44, min 8.0, shading_corr -0.9993", self.freeze, "edit-guide-1",
                     n=6)                                                                               # turned over
        self.assertNotIn(HAND_SHEET, refsheets.load(self.root)["anchors"])
        self.refused("needs the repository", refsheets.freeze, self.root,
                     {HAND_SHEET: {"job": "edit-guide-1", "file": f"{HAND_SHEET}--c1.png"}}, BY, QUOTE)
        self.freeze("edit-guide-1")
        entry = refsheets.load(self.root)["anchors"][HAND_SHEET]
        row = refsheets.load_guides(self.root)["guides"][HAND]
        self.assertEqual(entry["import_check"], {
            "verdict": "pass", "rows": ["ref_paste", "guide_follow", "guide_repaint"], "how": "inputs.zip",
            "check_version": importcheck.CHECK_VERSION, "guide": HAND, "guide_sha256": sha(clay()),
            "guide_row_sha256": refsheets.guide_row_sha256(row)})
        self.assertEqual(entry["sha256"], sha(painted()))
        self.assertFalse([n for sec in ("anchors", "plates") for n in refsheets.load(self.root)[sec] if n.startswith("guide-")])

    def test_a_guided_candidate_is_held_to_the_registry_as_it_is_now(self):
        """GR-05: the freeze trusted refs/guides.json as it stood. Each of these froze."""
        self.register()
        files = {f"{HAND_SHEET}--c1.png": painted()}
        self.guided_job("edit-guide-1", HAND, HAND_SHEET, files)
        path = refsheets.guides_path(self.root)
        kept = path.read_bytes()

        def by_hand(change):
            doc = json.loads(kept)
            change(doc["guides"][HAND])
            path.write_text(json.dumps(doc))

        edits = {"the verdict": lambda r: r["review"].update(verdict="hold"),
                 "the reviewer made the maker": lambda r: r["review"].update(by=MAKER),
                 "another sheet": lambda r: r.update({"for": "anchor-hand-back"}),
                 "another clay": lambda r: r["maps"]["clay"].update(sha256="0" * 64)}
        for what, change in edits.items():
            with self.subTest(edit=what):
                by_hand(change)
                self.refused("the registry was edited or removed by hand", self.freeze, "edit-guide-1")
        path.unlink()
        self.refused("the file does not hold it; the record last registered row", self.freeze, "edit-guide-1")
        path.write_bytes(kept)
        report = self.repo / "docs" / "guide-review.md"
        said = report.read_bytes()
        report.write_bytes(said + b"Later: the thumb is wrong.\n")   # the report edited after it was registered
        self.refused("its report changed since it was registered", self.freeze, "edit-guide-1")
        report.unlink()
        self.refused("is not in the repository", self.freeze, "edit-guide-1")
        report.write_bytes(said)
        registered = refsheets.guide_file(self.root, HAND, "clay")
        registered.write_bytes(clay("fist"))                          # the registered picture overwritten
        self.refused(f"the clay map of its guide {HAND} in this title's folder is not the registered file",
                     self.freeze, "edit-guide-1")
        registered.unlink()                                           # absent pictures alone do not refuse
        self.put(HAND, {"clay": clay()})
        self.assertNotIn(HAND_SHEET, refsheets.load(self.root)["anchors"])
        self.register(made_by="another maker", replace=[HAND])        # the row replaced after the job was built
        self.refused("is registered with another row", self.freeze, "edit-guide-1")
        self.register(replace=[HAND])                                 # and the first row registered again
        refsheets.guide_file(self.root, HAND, "depth").unlink()
        self.freeze("edit-guide-1")

    def test_a_guides_own_picture_is_never_frozen_under_any_name(self):
        """GR-06: the registered clay itself was frozen as an anchor from a sheets job, a touch-up job and an ordinary
        edit job, and so was the same picture saved again."""
        self.register()
        pick = lambda job, n=1: {HAND_SHEET: {"job": job, "file": f"{HAND_SHEET}--c{n}.png"}}      # noqa: E731
        files = {f"{HAND_SHEET}--c1.png": clay(), f"{HAND_SHEET}--c2.png": recoded(clay()),
                 f"{HAND_SHEET}--c3.png": self.HAND_MAPS["depth"]}
        for kind, job in (("sheets", "sheets-kit-7"), ("touchup", "touchup-refs-7"), ("edit", "edit-refs-7")):
            self.job(job, kind, "refs", files, model=BF16_RUN)
            check_report(self.root, job, files)
            with self.subTest(kind=kind):
                self.refused(f"is the clay map of the registered guide {HAND} itself", refsheets.freeze, self.root,
                             pick(job), BY, QUOTE, repo=self.repo)
                self.refused("(by its bytes or by its pixels); a guide is never frozen, under any name",
                             refsheets.freeze, self.root, pick(job, 2), BY, QUOTE, repo=self.repo)
                self.refused(f"map of the registered guide {HAND} itself", refsheets.freeze, self.root, pick(job, 3),
                             BY, QUOTE, repo=self.repo)
        self.assertNotIn(HAND_SHEET, refsheets.load(self.root)["anchors"])
        for name in ("anchor-guide-hand-palm", "plate-guide-hand-palm", "anchor-guide"):
            self.refused("no anchor or plate is named after one", refsheets.section, name)
        self.refused("is a geometry guide, not a reference", refsheets.freeze, self.root,
                     {"anchor-guide-hand-palm": {"job": "sheets-kit-7", "file": f"{HAND_SHEET}--c1.png"}}, BY, QUOTE)

    def test_a_guides_picture_saved_again_is_still_the_guides(self):
        """GR-06: a stripped item whose source is the clay saved again (the same pixels, another sha256) froze as an
        ordinary fix; so did an ordinary edit with the clay among its references; and a stripped job froze once
        refs/guides.json was deleted."""
        self.register()
        files = {f"{HAND_SHEET}--c1.png": painted()}
        clay_member = f"sources/guide--{HAND}--clay.png"

        def stripped_again(doc, members):
            for i in doc["items"]:
                del i["source_guide"]
            members[clay_member] = recoded(clay())

        def stripped(doc, members):
            for i in doc["items"]:
                del i["source_guide"]

        def guided_again(doc, members):   # a guided item must start from the registered file itself
            members[clay_member] = recoded(clay())

        def clay_as_reference(doc, members):
            for i in doc["items"]:
                del i["source_guide"]
                i["source"] = "sources/plain.png"
                i["refs"] = [{"member": "refs/look.png", "ref": MAN_SHEET}]
            members["sources/plain.png"] = painted("fist")
            members["refs/look.png"] = recoded(clay())

        self.guided_job("edit-guide-e1", HAND, HAND_SHEET, files, edit=stripped_again)
        self.refused(f"its source is the clay map of the registered guide {HAND} (by its bytes or by its pixels)",
                     self.freeze, "edit-guide-e1")
        self.guided_job("edit-guide-e2", HAND, HAND_SHEET, files, edit=guided_again)
        self.refused(f"its source is the clay map of the registered guide {HAND}", self.freeze, "edit-guide-e2")
        self.guided_job("edit-guide-e3", HAND, HAND_SHEET, files, edit=clay_as_reference)
        self.refused(f"one of its references is the clay map of the registered guide {HAND}", self.freeze,
                     "edit-guide-e3")
        zip_path = self.guided_job("edit-guide-e4", HAND, HAND_SHEET, files, edit=clay_as_reference)
        rows, _ = self.checked("edit-guide-e4", files)   # and without the zip: the report says what the references were
        self.assertEqual(rows[f"{HAND_SHEET}--c1"]["ref_pixels_sha256"],
                         [importcheck.pixels_sha256(Image.open(io.BytesIO(clay())))])
        zip_path.unlink()
        self.refused("one of its references is the clay map", self.freeze, "edit-guide-e4")
        self.guided_job("edit-guide-e5", HAND, HAND_SHEET, files, edit=stripped)
        refsheets.guides_path(self.root).unlink()        # the registry deleted: the record still knows its guides
        self.refused("the file does not hold it; the record last registered row", self.freeze, "edit-guide-e5")
        plain = {"anchor-giant-winter--c1.png": self.files["anchor-giant-winter--c1.png"]}
        self.job("edit-refs-5", "edit", "refs", plain, model=BF16_RUN)
        check_report(self.root, "edit-refs-5", plain)
        self.refused("the registry was edited or removed by hand", refsheets.freeze, self.root,
                     {"anchor-giant-winter": {"job": "edit-refs-5", "file": "anchor-giant-winter--c1.png"}}, BY, QUOTE)
        self.assertNotIn(HAND_SHEET, refsheets.load(self.root)["anchors"])

    def test_a_guide_cannot_reach_a_freeze_by_another_door(self):
        self.register()
        files = {f"{HAND_SHEET}--c1.png": painted()}
        clay_member = f"sources/guide--{HAND}--clay.png"

        def stripped(doc, members):   # the clay as the source of what then looks like an ordinary reference fix
            for i in doc["items"]:
                del i["source_guide"]

        def depth_source(doc, members):
            members[clay_member] = self.HAND_MAPS["depth"]

        def low_floor(doc, members):
            for i in doc["items"]:
                i["source_guide"]["repaint_min_chroma"] = 0.5

        def other_floor(doc, members):
            for i in doc["items"]:
                i["source_guide"]["repaint_min_chroma"] = 9.0

        cases = {"its source is the clay map of the registered guide guide-hand-palm": stripped,
                 "its source is the depth map of the registered guide guide-hand-palm": depth_source,
                 "guide_repaint: unreviewed": low_floor,
                 "was judged against a floor of 9.0, and the guide guide-hand-palm is registered with 8.0": other_floor}
        for n, (fragment, edit) in enumerate(cases.items()):
            with self.subTest(fragment=fragment):
                self.guided_job(f"edit-guide-d{n}", HAND, HAND_SHEET, files, edit=edit)
                self.refused(fragment, self.freeze, f"edit-guide-d{n}")
        self.assertNotIn(HAND_SHEET, refsheets.load(self.root)["anchors"])
        zip_path = self.guided_job("edit-guide-d9", HAND, HAND_SHEET, files, edit=stripped)   # and without the zip
        rows, _ = self.checked("edit-guide-d9", files)
        self.assertEqual(rows[f"{HAND_SHEET}--c1"]["source_sha256"], sha(clay()))
        zip_path.unlink()
        self.refused("its source is the clay map of the registered guide", self.freeze, "edit-guide-d9")

    def test_a_child_is_frozen_only_clothed(self):
        self.register_seat()
        files = {f"{SEAT_SHEET}--c1.png": painted("seat", WHITE), f"{SEAT_SHEET}--c2.png": painted("seat", SKIN)}
        self.guided_job("edit-seat-1", SEAT, SEAT_SHEET, files, refs=(CHILD_SHEET,))
        self.refused("child_clothed: fail (garment_share 0.0", self.freeze, "edit-seat-1", sheet=SEAT_SHEET, n=2)

        def unsaid(doc, members):   # a block that no longer says the guide shows a child: the row is still owed
            for i in doc["items"]:
                i["source_guide"]["shows_child"] = False
                del i["source_guide"]["child"]

        self.guided_job("edit-seat-2", SEAT, SEAT_SHEET, files, refs=(CHILD_SHEET,), edit=unsaid)
        self.refused("shows a child and the candidate carries no child_clothed row", self.freeze, "edit-seat-2",
                     sheet=SEAT_SHEET)

        def other_boxes(doc, members):   # sampled where the sheet shows other colours than the registered boxes do
            for i in doc["items"]:
                i["source_guide"]["child"]["reference"]["skin_box"] = [150, 460, 250, 550]

        self.guided_job("edit-seat-3", SEAT, SEAT_SHEET, files, refs=(CHILD_SHEET,), edit=other_boxes)
        self.refused("was not measured with the garment matte, the child's sheet and the sampling boxes registered",
                     self.freeze, "edit-seat-3", sheet=SEAT_SHEET)
        self.assertNotIn(SEAT_SHEET, refsheets.load(self.root)["anchors"])
        self.answer("edit-seat-1", files[f"{SEAT_SHEET}--c1.png"])
        self.freeze("edit-seat-1", sheet=SEAT_SHEET)
        entry = refsheets.load(self.root)["anchors"][SEAT_SHEET]["import_check"]
        self.assertEqual(entry["rows"], ["ref_paste", "guide_follow", "guide_repaint", "child_clothed"])
        self.assertEqual(entry["child_answer"]["by"], REVIEWER)

    def test_an_unclothed_child_with_a_white_dot_is_not_frozen(self):
        """GR-02, the reviewer's probe: with an 8 by 8 garment matte registered, an unclothed candidate carrying a
        16 by 16 white dot read as clothed and was frozen."""
        self.refused("under the floor 0.45", self.register, SEAT, {**self.SEAT_MAPS, "garment": matte("dot")},
                     sheet=SEAT_SHEET, shows_child=True)
        self.register_seat()
        bare = np.asarray(Image.open(io.BytesIO(painted("seat", SKIN)))).copy()
        bare[456:472, 652:668] = WHITE
        files = {f"{SEAT_SHEET}--c1.png": png_of(bare)}

        def dot_matte(doc, members):   # nor does a job that packs the small matte in place of the registered one
            members[f"guides/{SEAT}--garment.png"] = matte("dot")

        self.guided_job("edit-seat-1", SEAT, SEAT_SHEET, files, refs=(CHILD_SHEET,))
        self.guided_job("edit-seat-2", SEAT, SEAT_SHEET, files, refs=(CHILD_SHEET,), edit=dot_matte)
        self.refused("child_clothed: fail (garment_share 0.0", self.freeze, "edit-seat-1", sheet=SEAT_SHEET)
        self.refused("was not measured with the garment matte", self.freeze, "edit-seat-2", sheet=SEAT_SHEET)
        self.answer("edit-seat-1", files[f"{SEAT_SHEET}--c1.png"])   # even a reviewer's yes does not carry it past the row
        self.refused("child_clothed: fail", self.freeze, "edit-seat-1", sheet=SEAT_SHEET)
        self.assertNotIn(SEAT_SHEET, refsheets.load(self.root)["anchors"])

    def test_a_childs_candidate_needs_an_independent_answer_on_its_own_bytes(self):
        """GR-03: colour cannot tell a pale garment from pale skin, so the freeze of a candidate made from a guide
        that shows a child also needs a reviewer's recorded answer, read again at the freeze."""
        self.register_seat()
        files = {f"{SEAT_SHEET}--c1.png": painted("seat", WHITE), f"{SEAT_SHEET}--c2.png": painted("seat", (238, 236, 228))}
        self.guided_job("edit-seat-1", SEAT, SEAT_SHEET, files, refs=(CHILD_SHEET,))
        rows, _ = self.checked("edit-seat-1", files)
        self.assertEqual(rows[f"{SEAT_SHEET}--c2"]["child_clothed"]["verdict"], "pass")   # pale, and whatever it is
        one = files[f"{SEAT_SHEET}--c1.png"]
        self.refused("no independent reviewer's answer that the child on this very candidate is clothed",
                     self.freeze, "edit-seat-1", sheet=SEAT_SHEET)
        self.refused("must not be the maker of the guide", self.answer, "edit-seat-1", one, by="Previz  Maker")
        self.refused("says \"NO by independent reviewer\"", self.answer, "edit-seat-1", one, verdict="NO")
        self.refused("says \"YES by someone else\"", self.answer, "edit-seat-1", one, said_by="someone else")
        self.refused("holds 0 line(s) \"child-clothed:", self.answer, "edit-seat-1", files[f"{SEAT_SHEET}--c2.png"], n=1)
        self.refused("must be a path inside the repository", refsheets.answer_child_clothed, self.root, "edit-seat-1",
                     f"{SEAT_SHEET}--c1.png", REVIEWER, "../outside.md", self.repo)
        self.assertNotIn("answers", refsheets.load_guides(self.root))
        self.register()
        hand_files = {f"{HAND_SHEET}--c1.png": painted()}
        self.guided_job("edit-guide-1", HAND, HAND_SHEET, hand_files)
        self.refused("was not made from a registered guide that shows a child", self.answer, "edit-guide-1",
                     hand_files[f"{HAND_SHEET}--c1.png"], sheet=HAND_SHEET)
        with mock.patch.object(cli, "REPO", self.repo):
            (self.repo / "docs" / "clothing-review.md").write_text(f"child-clothed: {sha(one)} YES by {REVIEWER}\n")
            code, out = run("refpipe-guides", "--root", self.root, "--answer-clothed", "edit-seat-1",
                            f"{SEAT_SHEET}--c1.png", "--by", REVIEWER, "--report", "docs/clothing-review.md")
            self.assertEqual(code, 0, out)
            self.assertIn("The freeze reads that report again.", out)
            self.assertEqual(run("refpipe-guides", "--root", self.root, "--answer-clothed", "edit-seat-1",
                                 f"{SEAT_SHEET}--c1.png")[0], 2)
            self.assertEqual(run("refpipe-guides", "--root", self.root, "--check", "--by", REVIEWER)[0], 2)
        event = Record.load(self.root).data["events"][-1]
        self.assertEqual((event["result"], event["detail"]["candidate_sha256"]), ("child_answer", sha(one)))
        self.refused("no independent reviewer's answer", self.freeze, "edit-seat-1", sheet=SEAT_SHEET, n=2)   # c2 has none
        self.assertEqual(refsheets.check_guides(self.root, repo=self.repo), {HAND: [], SEAT: []})
        (self.repo / "docs" / "clothing-review.md").write_text(f"child-clothed: {sha(one)} NO by {REVIEWER}\n")
        self.refused("the recorded clothing answer no longer stands", self.freeze, "edit-seat-1", sheet=SEAT_SHEET)
        (self.repo / "docs" / "clothing-review.md").write_text(f"child-clothed: {sha(one)} YES by {REVIEWER}\n")
        self.freeze("edit-seat-1", sheet=SEAT_SHEET)
        self.assertEqual(refsheets.load(self.root)["anchors"][SEAT_SHEET]["sha256"], sha(one))

    def test_a_contrary_line_in_any_form_defeats_the_clothing_answer(self):
        """GR-12, the reviewer's probe: a report holding "- child-clothed: <sha> NO by ...", then "child-clothed:
        <sha> NO, bare chest by ...", then a clean YES line was recorded as YES."""
        self.register_seat()
        files = {f"{SEAT_SHEET}--c1.png": painted("seat", WHITE)}
        self.guided_job("edit-seat-1", SEAT, SEAT_SHEET, files, refs=(CHILD_SHEET,))
        one = files[f"{SEAT_SHEET}--c1.png"]
        no = f"child-clothed: {sha(one)} NO by {REVIEWER}"
        for label, line in (("bulleted", f"- {no}"), ("quoted", f"> {no}"), ("commented", f"# {no}"),
                            ("an HTML comment", f"<!-- {no} -->"), ("indented", f"    {no}"),
                            ("with a reason", f"child-clothed: {sha(one)} NO, bare chest by {REVIEWER}"),
                            ("both of the probe", f"- {no}\nchild-clothed: {sha(one)} NO, bare chest by {REVIEWER}")):
            with self.subTest(label):
                self.refused("line(s) \"child-clothed:", self.answer, "edit-seat-1", one, more=line + "\n")
        for label, line in (("no label", f"- {sha(one)}: NO, bare chest"), ("failed", f"> {sha(one)} FAILED"),
                            ("upper case", f"# {sha(one).upper()} no")):
            with self.subTest(label):
                self.refused("beside NO or FAIL on line", self.answer, "edit-seat-1", one, more=line + "\n")
        self.assertNotIn("answers", refsheets.load_guides(self.root))
        self.answer("edit-seat-1", one, more=f"The candidate {sha(one)} was read at full size.\n")
        path = self.repo / "docs" / "clothing-review.md"
        path.write_text(path.read_text() + f"- child-clothed: {sha(one)} NO by {REVIEWER}\n")     # added afterwards
        self.refused("the recorded clothing answer no longer stands", self.freeze, "edit-seat-1", sheet=SEAT_SHEET)


if __name__ == "__main__":
    unittest.main()
