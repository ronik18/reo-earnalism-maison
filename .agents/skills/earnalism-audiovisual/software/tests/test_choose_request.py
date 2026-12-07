import json
import shutil
import subprocess
from pathlib import Path

import pytest
from PIL import Image

from eav import choose_evidence as ce
from eav import choose_policy
from eav import choose_request as cr

POLICY = choose_policy.load_policy()


def _still(d, name, size=(40, 30), colour=(10, 20, 30)):
    p = d / f"{name}.png"
    Image.new("RGB", size, colour).save(p)
    return p


def _stills(d, n=3):
    files = {"k1": {i: _still(d, f"zz-q{i}", colour=(i * 40, 5, 5)) for i in range(1, n + 1)}}
    return ce.stills_candidates(files)["k1"]


def _clip_files(d, takes):
    """takes: {stem: n_segments} -> chains of fake mp4 (bytes only: the fake runner never decodes them)."""
    chains = []
    for stem, n in takes.items():
        chain = []
        for i in range(n):
            p = d / (f"{stem}.mp4" if i == 0 else f"{stem}-c{i}.mp4")
            p.write_bytes(b"mp4-" + p.name.encode())
            chain.append(p)
        chains.append(chain)
    return chains


class FakeFfmpeg:
    """Records every command and writes a tiny PNG at the command's last argument (the output file)."""
    def __init__(self):
        self.cmds = []

    def __call__(self, cmd):
        self.cmds.append(list(cmd))
        Image.new("RGB", (16, 9), (len(self.cmds) % 255, 0, 0)).save(cmd[-1], format="PNG")

    def for_input(self, path):
        return [c for c in self.cmds if str(path) in c]


def _write(scope, cands, **kw):
    kind = cands[0].kind
    return cr.write_request(scope, "job-x/k1", kind, cands, {"intent": "a quiet doorway", "neighbours": []},
                            POLICY, **kw)


def test_request_has_no_machine_scores(tmp_path):
    (tmp_path / "src").mkdir()
    cands = _stills(tmp_path / "src", 3)
    cands[1].level, cands[1].why = "review", "gate needs review: soft hands"
    scope = tmp_path / "scope"
    p = _write(scope, cands)
    text = p.read_text("utf-8")
    assert "needs_review" not in text
    assert "soft hands" not in text and "gate" not in text
    for c in cands:
        assert c.label_hint not in text and str(c.files[0]) not in text and c.sha256[str(c.files[0])] not in text
    for name in ("labels.private.json", "hashes.private.json"):
        assert name not in text
    doc = json.loads(text)
    assert doc["schema"] == "eav.choose-request/1" and doc["scope"] == "job-x/k1" and doc["kind"] == "still"
    assert sorted(doc["labels"]) == ["A", "B", "C"]
    assert set(doc["rubric"]) == {"composition", "anatomy", "period", "identity", "story"}
    assert doc["context"]["intent"] == "a quiet doorway"
    for label, sheets in doc["sheets"].items():
        for rel in sheets:
            assert (scope / rel).is_file() and ".." not in rel and str(tmp_path) not in rel


def test_request_sha256_is_canonical_hash_without_the_field(tmp_path):
    import hashlib
    (tmp_path / "src").mkdir()
    p = _write(tmp_path / "scope", _stills(tmp_path / "src"))
    doc = json.loads(p.read_text("utf-8"))
    claimed = doc.pop("request_sha256")
    canon = json.dumps(doc, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    assert claimed == hashlib.sha256(canon.encode("utf-8")).hexdigest()


def test_labels_deterministic_for_same_candidates(tmp_path):
    (tmp_path / "src").mkdir()
    cands = _stills(tmp_path / "src", 5)
    a = json.loads(_write(tmp_path / "s1", cands).read_text("utf-8"))
    b = json.loads(_write(tmp_path / "s2", list(reversed(cands))).read_text("utf-8"))
    assert a["labels"] == b["labels"] == ["A", "B", "C", "D", "E"]
    pa = json.loads((tmp_path / "s1" / "labels.private.json").read_text("utf-8"))["labels"]
    pb = json.loads((tmp_path / "s2" / "labels.private.json").read_text("utf-8"))["labels"]
    assert pa == pb
    # a different set shuffles differently for at least one of several sets (the order is seeded, not fixed)
    orders = set()
    for shade in range(6):
        d = tmp_path / f"o{shade}"
        d.mkdir()
        files = {"k": {i: _still(d, f"q{i}", colour=(shade, i, 1)) for i in range(1, 6)}}
        _write(tmp_path / f"so{shade}", ce.stills_candidates(files)["k"])
        m = json.loads((tmp_path / f"so{shade}" / "labels.private.json").read_text("utf-8"))["labels"]
        orders.add(tuple(m[k] for k in sorted(m)))
    assert len(orders) > 1


def test_labels_private_file_maps_back(tmp_path):
    (tmp_path / "src").mkdir()
    cands = _stills(tmp_path / "src", 3)
    cands[2].eligible, cands[2].level, cands[2].why = False, "fail", "gate failed: two heads"
    scope = tmp_path / "scope"
    doc = json.loads(_write(scope, cands).read_text("utf-8"))
    priv = json.loads((scope / "labels.private.json").read_text("utf-8"))
    assert sorted(doc["labels"]) == ["A", "B"] and sorted(priv["labels"]) == ["A", "B"]
    assert sorted(priv["labels"].values()) == [cands[0].key, cands[1].key]
    assert [i["key"] for i in priv["ineligible"]] == [cands[2].key]
    assert "two heads" in priv["ineligible"][0]["why"]
    assert sorted(doc["sheets"]) == ["A", "B"]
    assert not any((scope / "sheets").glob(f"*{cands[2].key}*"))
    hashes = json.loads((scope / "hashes.private.json").read_text("utf-8"))["labels"]
    by_key = {c.key: c for c in cands}
    for label, key in priv["labels"].items():
        assert hashes[label] == by_key[key].sha256


def test_no_eligible_candidate_is_refused(tmp_path):
    (tmp_path / "src").mkdir()
    cands = _stills(tmp_path / "src", 2)
    for c in cands:
        c.eligible = False
    with pytest.raises(ValueError):
        _write(tmp_path / "scope", cands)


def test_apply_refuses_changed_candidate_file(tmp_path):
    (tmp_path / "src").mkdir()
    cands = _stills(tmp_path / "src", 3)
    scope = tmp_path / "scope"
    _write(scope, cands)
    cr.verify_request(scope, cands)                                   # untouched: fine
    victim = cands[1].files[0]
    victim.write_bytes(victim.read_bytes() + b"\0")                   # one byte changes
    with pytest.raises(cr.StaleRequest):
        cr.verify_request(scope, cands)


def test_verify_refuses_tampered_request_and_missing_candidate(tmp_path):
    (tmp_path / "src").mkdir()
    cands = _stills(tmp_path / "src", 3)
    scope = tmp_path / "scope"
    p = _write(scope, cands)
    with pytest.raises(cr.StaleRequest):
        cr.verify_request(scope, cands[:2])                            # a labelled candidate is gone
    doc = json.loads(p.read_text("utf-8"))
    doc["context"]["intent"] = "changed"
    p.write_text(json.dumps(doc), "utf-8")
    with pytest.raises(cr.StaleRequest):
        cr.verify_request(scope, cands)
    with pytest.raises(cr.StaleRequest):
        cr.verify_request(tmp_path / "nowhere", cands)


def test_still_sheet_is_resized_to_1600(tmp_path):
    (tmp_path / "src").mkdir()
    big = _still(tmp_path / "src", "big", size=(3200, 1800))
    small = _still(tmp_path / "src", "small", size=(100, 50))
    cands = ce.stills_candidates({"k": {1: big, 2: small}})["k"]
    scope = tmp_path / "scope"
    doc = json.loads(_write(scope, cands).read_text("utf-8"))
    sizes = sorted(Image.open(scope / v[0]).size for v in doc["sheets"].values())
    assert sizes == [(100, 50), (1600, 900)]


def test_clip_sheet_has_strip_per_segment_and_join_strip(tmp_path):
    (tmp_path / "src").mkdir()
    chains = _clip_files(tmp_path / "src", {"takeone": 2, "taketwo": 1})
    cands = ce.clip_candidates(chains)
    runner = FakeFfmpeg()
    scope = tmp_path / "scope"
    doc = json.loads(_write(scope, cands, runner=runner, probe=lambda p: 4.0).read_text("utf-8"))
    two = next(c for c in cands if len(c.files) == 2)
    one = next(c for c in cands if len(c.files) == 1)
    seg_a, seg_b = two.files
    # about 12 frames per segment, plus 3 frames at each side of the one join
    assert len(runner.for_input(seg_a)) == 12 + 3
    assert len(runner.for_input(seg_b)) == 12 + 3
    assert len(runner.for_input(one.files[0])) == 12            # a one-segment take has no join
    assert all(c[0] == "ffmpeg" and "-y" in c for c in runner.cmds)
    # one tiled PNG per label; the two-segment take's sheet is taller (extra join strip) than the single's
    labels = {v: k for k, v in json.loads((scope / "labels.private.json").read_text("utf-8"))["labels"].items()}
    img_two = Image.open(scope / doc["sheets"][labels[two.key]][0])
    img_one = Image.open(scope / doc["sheets"][labels[one.key]][0])
    assert img_two.size[0] <= 1600 and img_one.size[0] <= 1600
    assert img_two.size[1] > img_one.size[1]
    assert all(len(v) == 1 for v in doc["sheets"].values())
    assert not list((scope / "sheets").glob(".*")) and not list((scope / "sheets").glob("*frames*"))
    assert "takeone" not in json.dumps(doc) and "taketwo" not in json.dumps(doc)


def test_clip_hash_covers_every_segment(tmp_path):
    (tmp_path / "src").mkdir()
    cands = ce.clip_candidates(_clip_files(tmp_path / "src", {"takeone": 2}))
    scope = tmp_path / "scope"
    _write(scope, cands, runner=FakeFfmpeg(), probe=lambda p: 2.0)
    cr.verify_request(scope, cands)
    seg = cands[0].files[1]
    seg.write_bytes(b"other")
    with pytest.raises(cr.StaleRequest):
        cr.verify_request(scope, cands)


@pytest.mark.skipif(shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None, reason="no ffmpeg")
def test_real_ffmpeg_default_runner(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    p = src / "real.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=size=64x36:rate=10:duration=1.5",
                    "-pix_fmt", "yuv420p", str(p)], check=True)
    cands = ce.clip_candidates([[p]])
    scope = tmp_path / "scope"
    doc = json.loads(_write(scope, cands).read_text("utf-8"))
    img = Image.open(scope / doc["sheets"]["A"][0])
    assert img.size[0] > 64


def _rewrite_request(p, mutate):
    doc = json.loads(p.read_text("utf-8"))
    doc.pop("request_sha256")
    mutate(doc)
    doc["request_sha256"] = cr._request_sha256(doc)
    p.write_text(json.dumps(doc), "utf-8")


def test_verify_uses_private_labels_not_the_request_label_list(tmp_path):
    (tmp_path / "src").mkdir()
    cands = _stills(tmp_path / "src", 3)
    scope = tmp_path / "scope"
    p = _write(scope, cands)
    victim = cands[0].files[0]
    victim.write_bytes(victim.read_bytes() + b"\0")
    _rewrite_request(p, lambda d: d.update(labels=[]))               # hash recomputed: request looks untouched
    with pytest.raises(cr.StaleRequest):
        cr.verify_request(scope, cands)


def test_verify_refuses_a_dropped_label_even_with_recomputed_hash(tmp_path):
    (tmp_path / "src").mkdir()
    cands = _stills(tmp_path / "src", 3)
    scope = tmp_path / "scope"
    p = _write(scope, cands)
    _rewrite_request(p, lambda d: d.update(labels=d["labels"][:-1]))
    with pytest.raises(cr.StaleRequest):
        cr.verify_request(scope, cands)


def test_rewrite_into_existing_scope_leaves_no_old_sheets(tmp_path):
    (tmp_path / "src").mkdir()
    scope = tmp_path / "scope"
    cands = _stills(tmp_path / "src", 5)
    _write(scope, cands)
    assert sorted(x.name for x in (scope / "sheets").iterdir()) == [f"{c}.png" for c in "ABCDE"]
    _write(scope, cands[:3])
    assert sorted(x.name for x in (scope / "sheets").iterdir()) == ["A.png", "B.png", "C.png"]
    assert sorted(x.name for x in scope.iterdir()) == ["hashes.private.json", "labels.private.json",
                                                       "request.json", "sheets"]
    cr.verify_request(scope, cands[:3])


def test_failed_render_leaves_the_previous_request_intact(tmp_path):
    (tmp_path / "src").mkdir()
    scope = tmp_path / "scope"
    old = ce.clip_candidates(_clip_files(tmp_path / "src", {"takeone": 2}))
    _write(scope, old, runner=FakeFfmpeg(), probe=lambda p: 2.0)
    before = {x.relative_to(scope).as_posix(): x.read_bytes() for x in scope.rglob("*") if x.is_file()}

    class Boom(FakeFfmpeg):
        def __call__(self, cmd):
            if len(self.cmds) >= 15:
                raise RuntimeError("ffmpeg died")
            super().__call__(cmd)

    new = ce.clip_candidates(_clip_files(tmp_path / "src", {"takethree": 1, "takefour": 1}))
    with pytest.raises(RuntimeError):
        _write(scope, new, runner=Boom(), probe=lambda p: 2.0)
    after = {x.relative_to(scope).as_posix(): x.read_bytes() for x in scope.rglob("*") if x.is_file()}
    assert after == before
    cr.verify_request(scope, old)


def test_context_naming_a_candidate_is_refused(tmp_path):
    (tmp_path / "src").mkdir()
    chains = _clip_files(tmp_path / "src", {"takeone": 2})
    cands = ce.clip_candidates(chains)
    c = cands[0]
    bad = [{"note": "see takeone-c1 here"},                       # the candidate key
           {"neighbour": str(c.files[0])},                        # a file path
           {"neighbour": c.files[0].name},                        # a file name
           {"deep": [{"x": next(iter(c.sha256.values()))}]}]      # a sha256, nested
    for ctx in bad:
        with pytest.raises(ValueError):
            cr.write_request(tmp_path / "scope", "s", "clip", cands, ctx, POLICY, runner=FakeFfmpeg(),
                             probe=lambda p: 2.0)
    assert not (tmp_path / "scope").exists()
    cr.write_request(tmp_path / "scope", "s", "clip", cands, {"note": "the night market, warm light"}, POLICY,
                     runner=FakeFfmpeg(), probe=lambda p: 2.0)


# --- the request is bound to the candidate content and the private key (final fix wave, C1) -----------------------
def test_request_carries_an_opaque_binding_digest(tmp_path):
    (tmp_path / "src").mkdir()
    cands = _stills(tmp_path / "src", 3)
    p = _write(tmp_path / "scope", cands)
    text = p.read_text("utf-8")
    doc = json.loads(text)
    assert isinstance(doc.get("bindings_sha256"), str) and len(doc["bindings_sha256"]) == 64
    for c in cands:      # still no key, path or file hash a reviewer could read the mapping from
        assert c.sha256[str(c.files[0])] not in text and str(c.files[0]) not in text


def test_changed_candidate_content_under_the_same_name_changes_the_request_hash(tmp_path):
    (tmp_path / "src").mkdir()
    cands = _stills(tmp_path / "src", 3)
    before = json.loads(_write(tmp_path / "scope", cands).read_text("utf-8"))["request_sha256"]
    again = json.loads(_write(tmp_path / "scope", _stills(tmp_path / "src", 3)).read_text("utf-8"))["request_sha256"]
    assert again == before                                             # the same files: the same request
    Image.new("RGB", (40, 30), (200, 1, 1)).save(cands[0].files[0])    # same name, other pixels
    changed = ce.stills_candidates({"k1": {i + 1: c.files[0] for i, c in enumerate(cands)}})["k1"]
    after = json.loads(_write(tmp_path / "scope", changed).read_text("utf-8"))["request_sha256"]
    assert after != before


def test_a_request_written_before_the_digest_existed_fails_closed_with_a_clear_message(tmp_path):
    (tmp_path / "src").mkdir()
    cands = _stills(tmp_path / "src", 3)
    scope = tmp_path / "scope"
    p = _write(scope, cands)
    cr.verify_request(scope, cands)                                       # the current request verifies
    _rewrite_request(p, lambda d: d.pop("bindings_sha256"))               # an old request file: its own hash is valid
    with pytest.raises(cr.StaleRequest, match="no bindings_sha256 .*older version.*write the request again"):
        cr.verify_request(scope, cands)


def _swap_private(scope, both=True):
    lp, hp = scope / "labels.private.json", scope / "hashes.private.json"
    ldoc, hdoc = json.loads(lp.read_text("utf-8")), json.loads(hp.read_text("utf-8"))
    a, b = sorted(ldoc["labels"])[:2]
    ldoc["labels"][a], ldoc["labels"][b] = ldoc["labels"][b], ldoc["labels"][a]
    lp.write_text(json.dumps(ldoc), "utf-8")
    if both:      # a consistent hand edit of both private files: the old per-file checks cannot see it
        hdoc["labels"][a], hdoc["labels"][b] = hdoc["labels"][b], hdoc["labels"][a]
        hp.write_text(json.dumps(hdoc), "utf-8")


@pytest.mark.parametrize("both", [True, False])
def test_a_hand_edited_label_swap_fails_verify(tmp_path, both):
    (tmp_path / "src").mkdir()
    cands = _stills(tmp_path / "src", 3)
    scope = tmp_path / "scope"
    _write(scope, cands)
    cr.verify_request(scope, cands)
    _swap_private(scope, both)
    with pytest.raises(cr.StaleRequest):
        cr.verify_request(scope, cands)


def test_an_edited_private_file_without_a_label_change_fails_verify(tmp_path):
    (tmp_path / "src").mkdir()
    cands = _stills(tmp_path / "src", 3)
    cands[2].eligible, cands[2].level, cands[2].why = False, "fail", "gate failed: two heads"
    scope = tmp_path / "scope"
    _write(scope, cands)
    lp = scope / "labels.private.json"
    doc = json.loads(lp.read_text("utf-8"))
    doc["ineligible"][0]["why"] = "edited"
    lp.write_text(json.dumps(doc), "utf-8")
    with pytest.raises(cr.StaleRequest):
        cr.verify_request(scope, cands)
