"""The review model must have a validated capability record for the modality asked for (references/gemini-review.md).

Offline: the fake transport of test_gemini_review; the policy fixture there switches the gate off, these tests switch it
back on. No provider is contacted."""
import json
from pathlib import Path

from eav import gemini_review as gr

from tests.test_gemini_review import (HYDROGEN, LITE, POLICY, body, env, fake, media_answer, media_packet,  # noqa: F401
                                      run_cli)

VALIDATED = "gemini-3.8-flash"


def shipped():
    return json.loads(POLICY.read_text(encoding="utf-8"))["providers"]["gemini"]["review"]


def test_the_shipped_default_is_the_validated_model_and_the_gate_is_on():
    rv = shipped()
    assert rv["default_model"] == VALIDATED and rv["capability_gate"]["enforced"] is True
    assert gr.capability_problem(rv, VALIDATED, "audio") is None
    assert gr.capability_problem(rv, HYDROGEN, "audio") is None


def test_a_model_without_a_record_for_the_modality_is_refused():
    rv = shipped()
    for model in (LITE, "gemini-3.5-flash-lite", "gemini-4-neon"):
        assert "no passing capability record for audio" in gr.capability_problem(rv, model, "audio"), model
    for role in ("image", "script"):                   # no control has been run for these yet, on any model
        assert gr.capability_problem(rv, VALIDATED, role), role
    # video: controls run 22 Dec 2026 on the default model only; the missed freeze check (k1) is not relied on
    assert gr.capability_problem(rv, VALIDATED, "video") is None
    assert rv["models"][VALIDATED]["capability"]["video"]["relied_on_for"] == ["k2", "k3", "k4"]
    assert gr.capability_problem(rv, HYDROGEN, "video")


def test_a_changed_or_missing_record_no_longer_counts():
    rv = shipped()
    rv["models"][VALIDATED]["capability"]["audio"]["record_sha256"] = "0" * 64
    assert "changed since it was cited" in gr.capability_problem(rv, VALIDATED, "audio")
    rv["models"][VALIDATED]["capability"]["audio"]["record"] = "no/such/file.json"
    assert "not readable" in gr.capability_problem(rv, VALIDATED, "audio")


def test_run_refuses_before_any_reservation_or_request(env, fake, capsys, tmp_path):   # noqa: F811
    f = fake((200, body(media_answer())))
    env.review["capability_gate"] = shipped()["capability_gate"]
    env.save()
    packet = media_packet(tmp_path / "pk")
    for extra in (("--model", LITE), ()):                # an unvalidated model, and the default on a modality with no record
        code, text = run_cli(capsys, env.args("run", "--packet", packet, "--out", tmp_path / "out", *extra))
        assert code == 1 and "capability record" in text and "refused before any reservation" in text, text
        assert not env.work_rows() and not f.calls
    code, text = run_cli(capsys, env.args("plan", "--packet", packet, "--model", LITE))
    assert code == 1 and "capability record" in text


def test_a_capability_control_still_runs(env, fake, capsys, tmp_path):   # noqa: F811
    f = fake((200, body(media_answer())))
    env.review["capability_gate"] = shipped()["capability_gate"]
    env.save()
    packet = media_packet(tmp_path / "pk")
    code, text = run_cli(capsys, env.args("run", "--packet", packet, "--out", tmp_path / "out", "--model", LITE,
                                          "--capability-control"))
    assert code == 0 and len(f.calls) == 1 and env.work_rows(), text
