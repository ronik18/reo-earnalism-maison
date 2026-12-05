"""shotlint: soft L? advice from the faults reviewers kept finding in paper edits; never a refusal."""
from eav import shotlint


def shot(n, start, end, subject, layer="present", tr="cut", move="push_in", refs=(), sfx=(), motion="glide"):
    return {"n": n, "start": start, "end": end, "subject": subject, "layer": layer, "transition_in": tr, "motion": motion,
            "camera": {"move": move}, "bible_refs": list(refs), "sound": {"sfx": list(sfx)}}


def codes(shots, seconds=None):
    return [c for c, _ in shotlint.lint({"shots": shots, "seconds": seconds or shots[-1]["end"]})]


def test_a_clean_plan_has_no_advice():
    s = [shot(1, 0, 5, "a brass balance on a teak desk", move="push_in"),
         shot(2, 5, 10, "a short white dhoti on a wooden peg", move="drift"),
         shot(3, 10, 15, "a stool beside a plain closed door", move="pull_out")]
    assert codes(s) == []


def test_l1_dissolve_only_between_layers():
    assert codes([shot(1, 0, 5, "a stool"), shot(2, 5, 10, "a window sill", layer="memory")]) == ["L1?"]
    assert codes([shot(1, 0, 5, "a stool"), shot(2, 5, 10, "a window sill", tr="dissolve")]) == ["L1?"]
    assert codes([shot(1, 0, 5, "a stool"), shot(2, 5, 10, "a window sill", layer="memory", tr="dissolve")]) == []


def test_l2_too_many_layer_flips():
    s = [shot(i + 1, i * 5, i * 5 + 5, f"object {i}", layer=("present", "memory")[i % 2], tr="dissolve" if i else "cut",
              move=("push_in", "drift", "pull_out")[i % 3]) for i in range(8)]
    assert "L2?" in codes(s)       # 7 flips in 40 s
    assert "L2?" not in codes(s[:3])


def test_l3_lettered_things_must_be_plain():
    assert codes([shot(1, 0, 5, "an open ledger with columns of figures")]) == ["L3?"]
    assert codes([shot(1, 0, 5, "an open ledger of plain unlettered pages")]) == []


def test_l5_flame_needs_its_sound():
    assert codes([shot(1, 0, 5, "a brass lamp burning on a desk")]) == ["L5?"]
    assert codes([shot(1, 0, 5, "a brass lamp burning on a desk", sfx=["lamp flame"])]) == []
    assert codes([shot(1, 0, 5, "a snuffed clay lamp on a step")]) == []


def test_l6_a_person_needs_bible_refs():
    assert codes([shot(1, 0, 5, "a dancer whirling in lamplight", sfx=["lamp flame"])]) == ["L6?"]
    assert codes([shot(1, 0, 5, "a gentleman at a window", refs=["kailas"])]) == []
    assert codes([shot(1, 0, 5, "brass anklets on a sill")]) == []


def test_l7_neighbouring_pictures_must_differ():
    a = shot(1, 0, 5, "a brass balance on a teak desk in clear light")
    b = shot(2, 5, 10, "a brass balance on a teak desk in lamp light", move="drift")
    assert "L7?" in codes([a, b])


def test_l4_camera_monotony():
    run = [shot(i + 1, i * 5, i * 5 + 5, f"object {i}", move="push_in") for i in range(3)]
    assert "L4?" in codes(run)
    alt = [shot(i + 1, i * 5, i * 5 + 5, f"thing number {i}x", move=("push_in", "drift")[i % 2]) for i in range(8)]
    assert "L4?" in codes(alt)      # alternating but only two moves in eight glides


def test_l8_negative_words_in_a_picture():
    assert codes([shot(1, 0, 5, "a street with no stalls")]) == ["L8?"]
    assert codes([shot(1, 0, 5, "an empty street at noon")]) == []


def test_l9_a_sound_bed_must_not_flicker():
    a = shot(1, 0, 5, "a lane", sfx=["lane ambience"])
    b = shot(2, 5, 10, "a stool", move="drift")
    c = shot(3, 10, 15, "a door", move="pull_out", sfx=["lane ambience"])
    assert codes([a, b, c]) == ["L9?"]
    b["sound"] = {"sfx": ["lane ambience"]}
    assert codes([a, b, c]) == []


def test_l10_reflections_and_hands_to_faces():
    assert codes([shot(1, 0, 5, "a brass pot with a bright reflection")]) == ["L10?"]
    assert codes([shot(1, 0, 5, "a man with one hand to his face", refs=["x"])]) == ["L10?"]
    assert codes([shot(1, 0, 5, "a man with both hands on his knees", refs=["x"])]) == []


def test_l11_light_must_not_flip_back_inside_a_layer():
    s = [shot(1, 0, 5, "a stool in morning light"), shot(2, 5, 10, "a window at dusk", move="drift"),
         shot(3, 10, 15, "a door in morning light", move="pull_out")]
    assert codes(s) == ["L11?"]
    s[1]["layer"] = "memory"; s[1]["transition_in"] = "dissolve"; s[2]["layer"] = "memory"
    assert "L11?" not in codes(s)
