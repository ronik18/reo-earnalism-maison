"""Offline: a two-second synthetic film, a fake review transport and a temporary ledger; nothing is sent.
The records the builder writes are read by the release gate's own reader (publication_contract.model_check)."""
import importlib.util
import json
import shutil
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("build_packets_v23", HERE / "build_packets.py")
B = importlib.util.module_from_spec(spec)
spec.loader.exec_module(B)
from eav import gemini_review as gr, provider_spend as ps, publication_contract as pc, releasegate as rg  # noqa: E402

SECONDS, FRAMES = 2.0, 48
SRT = "1\n00:00:00,100 --> 00:00:01,500\nSynthetic words.\n\n"
E_REL = "production/audiovisual/earth-stops"


def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-y", *map(str, args)], check=True)


def film(path, srt, tone=440, colour="0x202040"):
    path.parent.mkdir(parents=True, exist_ok=True)
    ffmpeg("-f", "lavfi", "-i", f"color=c={colour}:s=320x180:r=24:d={SECONDS}", "-f", "lavfi", "-i",
           f"sine=f={tone}:r=48000:d={SECONDS}", "-i", srt, "-map", "0:v", "-map", "1:a", "-map", "2:s", "-c:v", "libx264",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-c:s", "mov_text", path)


def side(master, captions, release=True):
    master.with_name(master.name + ".sidecar.json").write_text(json.dumps({
        "master": {"sha256": B.sha(master)}, "release_master": release, "mix": {"file": "mix", "sha256": B.MIX7},
        "captions": {"file": captions.name, "sha256": B.sha(captions)}}))


def put(path, doc):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, indent=1) + "\n")
    return path


class Fixture:
    def __init__(self, tmp):
        self.repo, self.E = tmp, tmp / E_REL
        self.ledger = tmp / "docs/media-studio/spend/provider-ledger.jsonl"
        self.policy = tmp / "skills/earnalism-audiovisual/references/provider-spend-policy.json"
        self.rubric = tmp / "skills/earnalism-audiovisual/references/ai-review-rubric.json"
        self.ledger.parent.mkdir(parents=True)
        policy = json.loads(B.POLICY.read_text())
        rv = policy["providers"]["gemini"]["review"]["models"][B.MODEL]
        policy["providers"]["gemini"]["models"][B.MODEL]["price_read"].pop("valid_through", None)
        put(self.policy, policy)
        for c in rv["capability"].values():
            (tmp / c["record"]).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(B.REPO / c["record"], tmp / c["record"])
        shutil.copy(B.RUBRIC, self.rubric)
        put(self.ledger.parent / "gemini-readiness.json", {"provider": "gemini", "checks": [
            {"check": c, "ok": True, "http_status": 200, "model": "gemini-3.1-flash-lite", "date": "2026-12-16T10:00Z"}
            for c in ("models.list", "text_smoke")]})
        today = datetime.now(timezone.utc)
        for month in {today.strftime("%Y-%m"), (today + timedelta(days=2)).strftime("%Y-%m")}:
            got = ps.record_month(self.ledger, ps.load_policy(self.policy), provider="gemini", project="earnalism",
                                  month=month, baseline_usd="0", read_at="2026-12-16T10:00Z", source="SYNTHETIC")
            assert got["ok"], got
        self.captions = self.E / "captions/c.srt"
        self.captions.parent.mkdir(parents=True)
        self.captions.write_text(SRT)
        self.v7 = self.E / "master-v22/media/private-master-v22.mp4"
        self.v8 = self.E / "master-v23/media/private-master-v23.mp4"
        film(self.v7, self.captions)
        film(self.v8, self.captions, colour="0x402020")          # another picture, the same sound
        side(self.v8, self.captions)
        self.v22 = self.E / "sound/gemini-review/v22"
        self.out = self.E / "sound/gemini-review/v23/packets"
        self.sound_review()

    def sound_review(self):
        """Version 7's sound packet, result and build record, made the way the real ones were (fake transport)."""
        d = self.v22 / "packets" / B.AUDIO_ID
        d.mkdir(parents=True)
        ffmpeg("-i", self.v7, "-map", "0:a", "-ac", "1", "-ar", "44100", "-b:a", "96k", d / "take.mp3")
        rows = [q for q in json.loads(B.RUBRIC.read_text())["questions"] if q["modality"] == "audio" and q["id"] != "p3"]
        real = json.loads((B.V22 / "packets" / B.AUDIO_ID / "packet.json").read_text())
        asks = {q["id"]: q["ask"] for q in real["checklist"]}
        assert set(asks) == {q["id"] for q in rows}
        put(d / "packet.json", {"schema": gr.PACKET_SCHEMA, "review_id": B.AUDIO_ID, "kind": "media", "title": "SYNTHETIC",
                                "candidate": {"path": "take.mp3", "sha256": B.sha(d / "take.mp3"), "role": "audio",
                                              "mime_type": "audio/mpeg"},
                                "sources": [], "checklist": [{"id": i, "ask": a} for i, a in asks.items()]})
        favourable = {q["id"]: q["favourable"] for q in rows}
        self.run_review(d / "packet.json", self.v22 / "results" / B.AUDIO_ID, favourable)
        put(self.v22 / "build-meta.json", {
            "schema": "earth-stops.gemini-review-build/1", "master_sha256": B.sha(self.v7), "mix_sha256": B.MIX7,
            "captions_sha256": B.sha(self.captions),
            "packets": [{"review_id": B.AUDIO_ID, "media": "take.mp3", "sha256": B.sha(d / "take.mp3")}]})

    def run_review(self, packet, out, answers):
        reply = {"findings": [], "injection_suspected": False, "answers": [
            {"id": i, "answer": a, "note": "mark: 9" if i == "s1" else ""} for i, a in answers.items()]}
        body = json.dumps({"candidates": [{"content": {"role": "model", "parts": [{"text": json.dumps(reply)}]},
                                           "finishReason": "STOP"}], "modelVersion": B.MODEL,
                           "usageMetadata": {"promptTokenCount": 9, "candidatesTokenCount": 9, "totalTokenCount": 18,
                                             "promptTokensDetails": [{"modality": "TEXT", "tokenCount": 9}]}}).encode()
        old, gr.TRANSPORT = gr.TRANSPORT, lambda *a: (200, body)
        try:
            code, doc, lines = gr.run(packet, out, ledger=self.ledger, policy_path=self.policy, purpose="release",
                                      retry=False, readiness=self.ledger.parent / "gemini-readiness.json")
        finally:
            gr.TRANSPORT = old
        assert code == 0, lines


@pytest.fixture
def fx(tmp_path, monkeypatch):
    f = Fixture(tmp_path)
    for name, value in (("E", f.E), ("MASTER", f.v8), ("V7_MASTER", f.v7), ("V22", f.v22), ("FRAMES", FRAMES)):
        monkeypatch.setattr(B, name, value)
    return f


def build(fx):
    B.main([str(fx.v8), "--out", str(fx.out)])
    return json.loads((fx.out.parent / "build-meta.json").read_text())


def test_one_picture_packet_and_the_sound_entry_pass_the_release_gate(fx):
    meta = build(fx)
    assert [p.name for p in fx.out.iterdir()] == [B.VIDEO_ID]
    assert meta["sent"] is False and meta["master_sha256"] == B.sha(fx.v8)
    assert abs(meta["master_duration_s"] - SECONDS) <= 0.05
    assert [p["review_id"] for p in meta["packets"]] == [B.VIDEO_ID, B.AUDIO_ID]
    assert all(p["span_s"] == [0.0, meta["master_duration_s"]] for p in meta["packets"])
    packet = json.loads((fx.out / B.VIDEO_ID / "packet.json").read_text())
    asks = {c["id"]: c["ask"] for c in packet["checklist"]}
    assert set(asks) == {"k2", "k3", "k4", "n1", "n2"}
    words = " ".join([packet["title"], *asks.values()]).lower()
    assert not any(w in words for w in ("score", "pass mark", "mark:", "target", "88", "90"))
    result = fx.E / "sound/gemini-review/v23/results" / B.VIDEO_ID
    fx.run_review(fx.out / B.VIDEO_ID / "packet.json", result, {i: "yes" for i in asks})

    check = pc._Check(rg._Reader(fx.E, fx.repo), B.sha(fx.v8), [], datetime.now(timezone.utc))
    check.film_duration = meta["master_duration_s"]
    rubric = json.loads(fx.rubric.read_text())

    def ref(p):
        return {"path": "@repo/" + p.relative_to(fx.repo).as_posix(), "sha256": B.sha(p)}

    record = ref(fx.out.parent / "build-meta.json")
    for mode, res in (("video", result), ("audio", fx.v22 / "results" / B.AUDIO_ID)):
        got = check.model_check({"result": ref(res / "result.json"), "build": record}, mode, "prove.verdict", rubric)
        assert got and got[0] == mode and got[1] == (0.0, meta["master_duration_s"]), check.gates["prove.verdict"]["open"]


def test_a_changed_sound_refuses_the_reuse(fx):
    film(fx.v8, fx.captions, tone=880)
    side(fx.v8, fx.captions)
    with pytest.raises(SystemExit, match="sound differs"):
        build(fx)
    assert not (fx.out.parent / "build-meta.json").exists() and not fx.out.exists()


@pytest.mark.parametrize("break_it, words", [
    (lambda fx: side(fx.v8, fx.captions, release=False), "release master"),
    (lambda fx: fx.captions.write_text(SRT.replace("words", "other words")), "not the caption file"),
    (lambda fx: fx.v8.write_bytes(fx.v8.read_bytes() + b"\0"), "does not name these master bytes"),
    (lambda fx: fx.v7.write_bytes(fx.v7.read_bytes() + b"\0"), "version 7 master"),
    (lambda fx: (fx.v22 / "packets" / B.AUDIO_ID / "take.mp3").write_bytes(b"x"), "do not name the same bytes"),
    (lambda fx: (fx.out.parent / "results" / B.VIDEO_ID).mkdir(parents=True), "one request only"),
])
def test_refusals(fx, break_it, words):
    break_it(fx)
    with pytest.raises(SystemExit, match=words):
        build(fx)


def test_an_unfavourable_sound_review_is_not_reused(fx):
    path = fx.v22 / "results" / B.AUDIO_ID / "result.json"
    doc = json.loads(path.read_text())
    next(a for a in doc["items"]["answers"] if a["id"] == "w1")["answer"] = "no"
    put(path, doc)
    with pytest.raises(SystemExit, match="not a favourable"):
        build(fx)


def test_a_question_in_other_words_is_refused(tmp_path, monkeypatch):
    doc = json.loads(B.CONTROLS_PACKET.read_text())
    assert B.questions()                                             # the committed wording is accepted
    doc["checklist"][0]["ask"] += " Aim for a high score."
    monkeypatch.setattr(B, "CONTROLS_PACKET", put(tmp_path / "packet.json", doc))
    with pytest.raises(SystemExit, match="not the rubric's"):
        B.questions()


def test_the_real_version_7_sound_review_reads_as_favourable():
    result = json.loads((B.V22 / "results" / B.AUDIO_ID / "result.json").read_text())
    packet = json.loads((B.V22 / "packets" / B.AUDIO_ID / "packet.json").read_text())
    assert not B.rubric_refusals("audio", {q["id"]: q["ask"] for q in packet["checklist"]}, result)
