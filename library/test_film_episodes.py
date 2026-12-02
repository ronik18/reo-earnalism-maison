"""Film episode cue list validator and episodes_for (no database for the validator; PostgreSQL for episodes_for)."""
import copy
import json
import uuid
from pathlib import Path

from django.test import SimpleTestCase, TestCase

from .film_episodes import FilmEpisodesError, episodes_for, read_film_episodes
from .models import Asset, Edition, Revision, Unit, Work

CASES = json.loads((Path(__file__).resolve().parent.parent / "contracts" / "film-episodes.cases.json").read_text("utf-8"))
EXAMPLE = json.loads((Path(__file__).resolve().parent.parent / "contracts" / "film-episodes.example.json").read_text("utf-8"))


def raw_of(doc):
    return json.dumps(doc, ensure_ascii=False).encode("utf-8")


def read(doc, **over):
    bind = {"unit_id": doc.get("unit_id") if isinstance(doc, dict) else None,
            "mp4_sha256": doc.get("mp4_sha256") if isinstance(doc, dict) else None,
            "duration_ms": doc.get("duration_ms") if isinstance(doc, dict) else None}
    bind.update(over)
    return read_film_episodes(raw_of(doc), **bind)


class FilmEpisodesValidatorTests(SimpleTestCase):
    def test_every_contract_case(self):
        self.assertGreaterEqual(len(CASES), 40)
        for case in CASES:
            with self.subTest(case=case["case"]):
                if case["rule"] is None:
                    out = read(case["doc"])
                    self.assertEqual(out["episodes"], case["doc"]["episodes"])
                    self.assertEqual(out["acts"], case["doc"]["acts"])
                else:
                    with self.assertRaises(FilmEpisodesError) as caught:
                        read(case["doc"])
                    self.assertEqual(caught.exception.rule, case["rule"])

    def test_golden_example_is_accepted(self):
        self.assertEqual(read(EXAMPLE)["episodes"], EXAMPLE["episodes"])

    def test_wrong_mp4_sha_or_duration_or_unit_refused(self):
        for over in ({"mp4_sha256": "0" * 64}, {"duration_ms": EXAMPLE["duration_ms"] + 1},
                     {"unit_id": str(uuid.uuid4())}):
            with self.subTest(over=over):
                with self.assertRaises(FilmEpisodesError) as caught:
                    read(EXAMPLE, **over)
                self.assertEqual(caught.exception.rule, "E-SHAPE")

    def test_not_json_empty_or_oversize_is_shape(self):
        for raw in (b"", b"\xff\xfe", b"[1]", b"{", b" " * 1_048_577):
            with self.subTest(raw=raw[:10]):
                with self.assertRaises(FilmEpisodesError) as caught:
                    read_film_episodes(raw, unit_id=EXAMPLE["unit_id"], mp4_sha256=EXAMPLE["mp4_sha256"],
                                       duration_ms=EXAMPLE["duration_ms"])
                self.assertEqual(caught.exception.rule, "E-SHAPE")

    def test_booleans_are_not_integers(self):
        doc = copy.deepcopy(EXAMPLE)
        doc["episodes"][0]["n"] = True
        with self.assertRaises(FilmEpisodesError) as caught:
            read(doc)
        self.assertEqual(caught.exception.rule, "E-SHAPE")


class EpisodesForTests(TestCase):
    def setUp(self):
        key = uuid.uuid4().hex
        work = Work.objects.create(slug="ep-" + key, title="Episodes")
        edition = Edition.objects.create(work=work, slug=work.slug, locale="en")
        self.revision = Revision.objects.create(edition=edition, title="Episodes")
        self.unit = Unit.objects.create(revision=self.revision, ordinal=1, title="Episodes", duration_ms=EXAMPLE["duration_ms"])
        self.asset = Asset.objects.create(
            revision=self.revision, unit=self.unit, kind="video", provider="r2", state="ready",
            storage_key=f"revisions/{self.revision.pk}/film/{uuid.uuid4().hex}.mp4", sha256=EXAMPLE["mp4_sha256"],
            bytes=1000, content_type="video/mp4", duration_ms=EXAMPLE["duration_ms"])

    def store(self, **changes):
        entry = {"sha256": self.asset.sha256, "unit_id": str(self.unit.id), "duration_ms": EXAMPLE["duration_ms"],
                 "acts": copy.deepcopy(EXAMPLE["acts"]), "episodes": copy.deepcopy(EXAMPLE["episodes"]),
                 "episodes_sha256": "c" * 64}
        entry.update(changes)
        self.revision.validation_evidence = {"media_assets": {str(self.asset.id): entry}}
        self.revision.save()
        self.asset.refresh_from_db()

    def test_returns_acts_and_episodes(self):
        self.store()
        self.assertEqual(episodes_for(self.asset), {"acts": EXAMPLE["acts"], "episodes": EXAMPLE["episodes"]})

    def test_none_without_evidence(self):
        self.assertIsNone(episodes_for(self.asset))
        self.revision.validation_evidence = {"media_assets": {str(self.asset.id): {"sha256": self.asset.sha256}}}
        self.revision.save()
        self.assertIsNone(episodes_for(self.asset))

    def test_none_on_sha_mismatch(self):
        self.store(sha256="d" * 64)
        self.assertIsNone(episodes_for(self.asset))

    def test_none_on_duration_mismatch(self):
        self.store(duration_ms=EXAMPLE["duration_ms"] + 1)
        self.assertIsNone(episodes_for(self.asset))

    def test_none_when_stored_list_no_longer_validates(self):
        broken = copy.deepcopy(EXAMPLE["episodes"])
        broken[1]["start_ms"] += 1
        self.store(episodes=broken)
        self.assertIsNone(episodes_for(self.asset))

    def test_none_on_garbage_evidence_and_never_raises(self):
        for entry in ("x", None, {"sha256": self.asset.sha256, "episodes": "no", "acts": 3, "duration_ms": "9"}):
            self.revision.validation_evidence = {"media_assets": {str(self.asset.id): entry}}
            self.revision.save()
            self.assertIsNone(episodes_for(self.asset))
        self.revision.validation_evidence = {"media_assets": []}
        self.revision.save()
        self.assertIsNone(episodes_for(self.asset))

    def test_none_for_non_video_asset(self):
        self.store()
        Asset.objects.filter(pk=self.asset.pk).update(kind="video_captions", content_type="text/vtt")
        self.asset.refresh_from_db()
        self.assertIsNone(episodes_for(self.asset))
