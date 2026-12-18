"""Origin and ownership claims of music and sound rows; the commissioned basis; the scene-less stems job; the score model id.

Rules: references/release-compliance.md, "Origin and ownership". Fixtures come from test_releasegate."""
from copy import deepcopy
import json
import tempfile
import unittest
from pathlib import Path

from eav import adopt, cli, colab_jobs, releasegate as rg, sourcerights
from tests.test_releasegate import (CLEAN_MUSIC_REF, GENERATION, MODEL_MUSIC, SCORE_LICENCE, Base, clean_music_record, music_record, sha)

SOFTWARE = Path(__file__).resolve().parents[1]
LEGACY_CLAUSE = "Explicit synthetic fixture commercial-use grant for every output of this model"
EARTH_RECORDS = ("rights/assets.json", "rights/disclosure.json", "rights/script-clearance.json",
                 "voice/narration-verification.json")


def rg_negative_words():
    from eav import publication_contract
    return tuple(publication_contract.NEGATIVE_PREFIXES)


class OriginTests(Base):
    def row(self, **more):
        r = self.t.assets["assets"][2]
        r.update(more)
        self.t.save()
        return r

    def music(self):
        return self.gate(self.decide(write=False), "music.licence")

    def test_a_complete_model_made_row_passes(self):
        self.assertEqual(self.music()["status"], "PASS")

    def test_model_output_recorded_as_human_or_exclusively_owned_fails(self):
        self.row(origin="human_authored")
        self.assertEqual(self.music()["status"], "FAIL")
        self.row(origin="ai_generated", ownership_claim="exclusive_owned")
        g = self.music()
        self.assertEqual(g["status"], "FAIL")
        self.assertTrue(any("exclusively owned" in o for o in g["open"]))
        self.assertEqual(self.decide(write=False)["verdict"], "FAIL")

    def test_origin_ai_with_ai_generated_false_fails_and_script_or_public_domain_origin_for_a_model_is_refused(self):
        for origin in ("ai_generated", "ai_assisted"):
            self.row(origin=origin, ai_generated=False)
            self.assertEqual(self.music()["status"], "FAIL", origin)
        self.row(origin="script_synthesised", ai_generated=True)
        self.assertEqual(self.music()["status"], "FAIL")
        self.row(origin="public_domain", ai_generated=True)
        self.assertEqual(self.music()["status"], "HOLD")

    def test_missing_or_unknown_fields_hold(self):
        for field in ("origin", "ownership_claim"):
            r = self.row()
            saved = r.pop(field)
            self.t.save()
            self.assertEqual(self.music()["status"], "HOLD", field)
            r[field] = saved
        self.row(origin="made-up")
        self.assertEqual(self.music()["status"], "HOLD")
        self.row(origin="ai_generated", ownership_claim="mine")
        self.assertEqual(self.music()["status"], "HOLD")

    def test_each_part_of_the_model_output_evidence_is_needed(self):
        for field, bad in (("commercial_use_clause", ""), ("content_id", None), ("monetisation", {"youtube": "x"}),
                           ("restrictions", " "), ("attribution_reason", None), ("generation_record", None)):
            r = self.row()
            saved = r.get(field)
            r[field] = bad
            self.t.save()
            self.assertEqual(self.music()["status"], "HOLD", field)
            r[field] = saved
        self.row()
        self.assertEqual(self.music()["status"], "PASS")

    def test_the_generation_record_must_carry_its_parts(self):
        for key in GENERATION:
            doc = {k: v for k, v in GENERATION.items() if k != key}
            body = json.dumps(doc)
            self.t.write("rights/gen.json", body)
            self.row(generation_record={"path": "rights/gen.json", "sha256": sha(body.encode())})
            g = self.music()
            self.assertEqual(g["status"], "HOLD", key)
            self.assertTrue(any(key in o for o in g["open"]), key)

    def test_content_id_unchecked_holds_inconclusive_holds_and_a_match_fails(self):
        base = deepcopy(MODEL_MUSIC["content_id"])                  # one platform_checks entry per platform
        for patch, want in (({"checked": False}, "HOLD"), ({"result": "inconclusive"}, "HOLD"),
                            ({"result": "match"}, "FAIL"), ({"result": "no_match"}, "PASS"), ({"method": ""}, "HOLD")):
            self.row(content_id=[{**e, **patch} for e in base])
            self.assertEqual(self.music()["status"], want, patch)

    def test_attribution_may_be_text_instead_of_a_reason(self):
        self.row(attribution="Music by a model", attribution_reason=None)
        self.t.disclosure["description_credits"].append("Music by a model")
        self.t.save()
        self.assertEqual(self.music()["status"], "PASS")

    def test_commercial_use_keeps_its_one_passing_word(self):
        self.row(commercial_use="verified")
        self.assertEqual(self.music()["status"], "HOLD")
        self.row(commercial_use="yes")
        self.assertEqual(self.music()["status"], "PASS")

    def test_exclusive_owned_needs_evidence_on_file_by_hash(self):
        self.t.assets["assets"][0]["ownership_claim"] = "exclusive_owned"   # a non-model row
        self.t.save()
        self.assertEqual(self.gate(self.decide(write=False), "assets.rights")["status"], "HOLD")
        self.t.assets["assets"][0]["ownership_evidence"] = {"path": "rights/review.md", "sha256": sha(b"review")}
        self.t.save()
        self.assertEqual(self.gate(self.decide(write=False), "assets.rights")["status"], "PASS")

    def test_script_synthesised_sound_needs_script_claim_and_owner_words(self):
        self.t.write("rights/tick.py", "print(1)")
        self.t.write("rights/owner.md", "owner")
        row = self.t.asset("tick", "sound", origin="script_synthesised", ownership_claim="dedicated_cc0",
                           generating_script={"path": "rights/tick.py", "sha256": sha(b"print(1)")},
                           owner_words={"quote": "I dedicate it", "at": "2026-12-18", "record": "rights/owner.md"})
        self.t.assets["assets"].append(row)
        self.t.assets["none_used"] = {}
        self.t.save()

        def sound():
            return self.gate(self.decide(write=False), "sound.licence")["status"]
        self.assertEqual(sound(), "PASS")
        row["ownership_claim"] = "owner_authorised_use"
        self.t.save()
        self.assertEqual(sound(), "PASS")
        row["ownership_claim"] = "licensed_use"
        self.t.save()
        self.assertEqual(sound(), "HOLD")
        row["ownership_claim"] = "dedicated_cc0"
        for bad in ({"quote": "x"}, {"quote": "x", "at": "d", "record": "rights/none.md"}, None):
            row["owner_words"] = bad
            self.t.save()
            self.assertEqual(sound(), "HOLD", bad)
        row["owner_words"] = {"quote": "I dedicate it", "at": "2026-12-18", "record": "rights/owner.md"}
        row["generating_script"] = {"path": "rights/tick.py", "sha256": "0" * 64}
        self.t.save()
        self.assertEqual(sound(), "HOLD")

    def test_a_cc0_dedication_by_earnalism_needs_the_owners_words_a_third_partys_does_not(self):
        self.t.assets["assets"][0]["ownership_claim"] = "dedicated_cc0"
        self.t.assets["assets"][0]["origin"] = "human_authored"
        self.t.save()
        self.assertEqual(self.gate(self.decide(write=False), "assets.rights")["status"], "HOLD")
        self.t.assets["assets"][0]["owner_words"] = {"quote": "mine to dedicate", "at": "2026-12-18"}
        self.t.save()
        self.assertEqual(self.gate(self.decide(write=False), "assets.rights")["status"], "PASS")
        self.t.assets["assets"][0].pop("owner_words")
        self.t.assets["assets"][0]["origin"] = "third_party_licensed"
        self.t.save()
        self.assertEqual(self.gate(self.decide(write=False), "assets.rights")["status"], "PASS")

    def test_disclosure_must_not_deny_model_made_music_or_sound(self):
        self.t.disclosure["synthetic_music_or_sound"] = False
        self.t.save()
        self.assertEqual(self.gate(self.decide(write=False), "disclosure.attribution")["status"], "FAIL")
        del self.t.disclosure["synthetic_music_or_sound"]
        self.t.save()
        self.assertEqual(self.gate(self.decide(write=False), "disclosure.attribution")["status"], "HOLD")

    def test_other_rows_judge_as_before_and_rules_moved_on(self):
        doc = self.decide()
        self.assertEqual(doc["tool"]["rules"], rg.RULES)
        self.assertEqual(self.gate(doc, "assets.rights")["status"], "PASS")   # a visual row with neither new field
        self.t.assets["assets"][0].update(ai_generated=True)                  # a model's picture needs them too
        self.t.save()
        self.assertEqual(self.gate(self.decide(write=False), "assets.rights")["status"], "HOLD")

    def test_stable_fixture_rows_preserve_legacy_visual_handling_and_require_ai_origin(self):
        # Deliberately independent of the live Earth's evolving rights records.
        from tests.test_releasegate import Title
        with tempfile.TemporaryDirectory() as tmp:
            t = Title(tmp)
            reader = rg._Reader(t.root, t.repo)
            for row in (t.asset("licensed-data", "data"), t.asset("generated-picture", "visual", ai_generated=True)):
                status, opens = rg._asset_problems(reader, row)
                if row["ai_generated"] is False:
                    self.assertNotIn("origin", " ".join(opens), row["id"])
                else:
                    self.assertIn("origin is not stated", " ".join(opens), row["id"])


    def reviewed_basis(self):
        """Legacy unit fixture only; coupled real-gate controls are below."""
        from eav.publication_contract import _hash
        row = self.row(commercial_use_clause=None, commercial_use_basis=rg.OPEN_WEIGHT_BASIS,
                       exclusive_claim=False, ownership_claim="none_asserted",licence="Apache-2.0")
        generation=dict(GENERATION,revision="a"*40,resolved_repository="fixture-org/fixture-model",
            operator="synthetic-generation-operator",execution_mode="self_hosted_open_weights",output_file="music.wav")
        manifest={"schema":"earnalism.audiovisual-outputs.v1","status":"COMPLETE",
            "model":{"repo":generation["resolved_repository"],"revision":generation["revision"],"weight_sha256":generation["weight_sha256"]},
            "outputs":{"music.wav":generation["output_sha256"]}}
        raw=json.dumps(manifest);self.t.write("rights/music-run.json",raw)
        generation["run_manifest"]={"path":"rights/music-run.json","sha256":sha(raw.encode())}
        raw=json.dumps(generation);self.t.write("rights/gen.json",raw)
        row["generation_record"]={"path":"rights/gen.json","sha256":sha(raw.encode())}
        licence = row["licence_evidence"]
        licence.update(url="https://huggingface.co/fixture-org/fixture-model/resolve/"+"a"*40+"/LICENSE",spdx_id="Apache-2.0", issuer="Synthetic issuer",
                       fetched_at="2026-12-17T11:00Z", version="synthetic-card-v1", full_text_verified=True)
        row["licence_read_at"] = "2026-12-17T11:00Z"
        row["rights_scope"] = {"scope":"WORLDWIDE", "platforms":["youtube", "instagram"]}
        evidence = {"path":"rights/review.md", "sha256":sha(b"review")}
        row["rights_reviews"] = {name:dict(status="PASS", by="synthetic independent reviewer",
            at="2026-12-17T12:00Z", evidence=[dict(CLEAN_MUSIC_REF), evidence], open=[], asset_sha256=row["sha256"],
            licence_sha256=licence["sha256"], rights_scope_sha256=_hash(row["rights_scope"]))
            for name in ("commercial_authorization", "third_party_risk", "exclusive_claims")}
        row["rights_reviews"]["commercial_authorization"].update(basis=rg.OPEN_WEIGHT_BASIS,execution_mode="self_hosted_open_weights",
            generation_record_sha256=row["generation_record"]["sha256"],
            **{"licence_"+k:licence[k] for k in ("url","issuer","fetched_at","version")})
        row["rights_reviews"]["exclusive_claims"]["result"] = "not_claimed"
        self.t.save()
        return row

    def test_reviewed_absence_basis_passes_without_claiming_an_output_grant(self):
        row = self.reviewed_basis()
        self.assertIsNone(row["commercial_use_clause"])
        self.assertEqual(self.music()["status"], "PASS")
        self.assertEqual(row["ownership_claim"], "none_asserted")

    def test_a_basis_label_or_apache_text_cannot_replace_reviewed_evidence(self):
        self.row(commercial_use_clause=None, commercial_use_basis=rg.OPEN_WEIGHT_BASIS)
        self.assertEqual(self.music()["status"], "HOLD")
        self.reviewed_basis()
        self.row(commercial_use_basis="Apache-2.0 permits all outputs", commercial_use_clause="a grant")
        self.assertEqual(self.music()["status"], "HOLD")

    def test_reviewed_basis_requires_all_three_current_bound_decisions(self):
        for name in ("commercial_authorization", "third_party_risk", "exclusive_claims"):
            for key, bad in (("status","HOLD"), ("by",None), ("evidence",[]), ("open",["unresolved"]),
                             ("asset_sha256","0"*64), ("licence_sha256","0"*64), ("rights_scope_sha256","0"*64)):
                with self.subTest(name=name,key=key):
                    row = self.reviewed_basis()
                    row["rights_reviews"][name][key] = bad
                    self.t.save()
                    self.assertEqual(self.music()["status"], "HOLD")
            row = self.reviewed_basis()
            row["rights_reviews"][name]["status"] = "FAIL"
            self.t.save()
            self.assertEqual(self.music()["status"], "FAIL", name)

    def put(self, rel, doc):
        body = json.dumps(doc)
        self.t.write(rel, body)
        return {"path": rel, "sha256": sha(body.encode())}

    def test_probe_e_a_pasted_clause_and_no_reviews_cannot_pass_the_clause_route(self):
        found = "The code licence grants permissions over the licensed Work; silence neither prohibits nor grants output use."
        row = self.row(commercial_use_clause=found)
        row.pop("rights_reviews")
        self.t.save()
        gate = self.music()
        self.assertEqual(gate["status"], "HOLD")
        text = " ".join(gate["open"])
        self.assertIn("not a verbatim passage", text)
        for name in ("commercial_authorization", "third_party_risk", "exclusive_claims"):
            self.assertIn(name, text)

    def clause(self, text):
        row = self.row(commercial_use_clause=text)
        row["rights_reviews"]["commercial_authorization"]["clause_sha256"] = rg.clause_sha256(text)
        self.t.save()

    def test_the_clause_must_be_in_the_licence_text_whitespace_runs_aside(self):
        self.assertEqual(self.music()["status"], "PASS")                  # the fixture clause is in the licence page
        self.clause("Apache-2.0   section 2 grants\nthe right to use the model without a field limit.")
        self.assertEqual(self.music()["status"], "PASS")                  # only runs of whitespace are normalised
        self.clause("Apache-2.0 section 2 grants the right to use the model")
        self.assertEqual(self.music()["status"], "PASS")                  # a verbatim part of the licence is a quotation
        for bad in ("apache-2.0 section 2 grants the right to use the model without a field limit.",   # case differs
                    "section 2 grants every right to use the model", "a grant", " "):
            self.clause(bad)
            self.assertEqual(self.music()["status"], "HOLD", bad)
        self.clause(MODEL_MUSIC["commercial_use_clause"])
        self.t.write("rights/pages/score-licence.txt", SCORE_LICENCE + " edited")      # the page changed after the hash
        self.assertEqual(self.music()["status"], "HOLD")

    def test_each_of_the_three_reviews_is_needed_on_the_clause_route_too(self):
        for name in ("commercial_authorization", "third_party_risk", "exclusive_claims"):
            for key, bad in (("status", "HOLD"), ("by", None), ("evidence", []), ("open", ["unresolved"]),
                             ("asset_sha256", "0" * 64), ("licence_sha256", "0" * 64)):
                with self.subTest(name=name, key=key):
                    row = self.row()
                    saved = row["rights_reviews"][name][key]
                    row["rights_reviews"][name][key] = bad
                    self.t.save()
                    self.assertEqual(self.music()["status"], "HOLD")
                    row["rights_reviews"][name][key] = saved
            row = self.row()
            row["rights_reviews"][name]["status"] = "FAIL"
            self.t.save()
            self.assertEqual(self.music()["status"], "FAIL", name)
            row["rights_reviews"][name]["status"] = "PASS"
        self.row()
        self.assertEqual(self.music()["status"], "PASS")
        row = self.row()
        saved = row.pop("rights_reviews")
        self.t.save()
        self.assertEqual(self.music()["status"], "HOLD")
        row["rights_reviews"] = saved

    def test_probe_f2_three_pass_reviews_citing_a_record_that_says_hold_are_refused_on_both_routes(self):
        ref = self.put("compliance/music.json", music_record())
        for route in ("clause", "basis"):
            row = self.reviewed_basis() if route == "basis" else self.row()
            for name in ("commercial_authorization", "third_party_risk", "exclusive_claims"):
                row["rights_reviews"][name]["evidence"] = [ref]
            self.t.save()
            gate = self.music()
            self.assertEqual(gate["status"], "HOLD", route)
            text = " ".join(gate["open"])
            self.assertIn("PASS refused", text, route)
            self.assertIn("says 'HOLD' for commercial_authorization of score", text, route)
            self.assertIn("says 'HOLD' for third_party_risk of score", text, route)
            self.assertNotIn("exclusive_claims of score", text)            # the record says not_claimed for that one

    def test_reviews_citing_a_record_that_itself_says_pass_for_the_asset_still_pass(self):
        ref = self.put("compliance/music.json", clean_music_record())
        for route in ("clause", "basis"):
            row = self.reviewed_basis() if route == "basis" else self.row()
            for name in ("commercial_authorization", "third_party_risk", "exclusive_claims"):
                row["rights_reviews"][name]["evidence"] = [ref]
            self.t.save()
            self.assertEqual(self.music()["status"], "PASS", route)
        # the same record for different asset bytes or another asset id refuses
        for other in (clean_music_record(asset_sha="a" * 64), clean_music_record(asset="other"),
                      clean_music_record(third_party_risk="PASS_WITH_HOLDS"), clean_music_record(commercial_authorization="pass")):
            ref = self.put("compliance/music.json", other)
            row = self.row()
            for name in ("commercial_authorization", "third_party_risk", "exclusive_claims"):
                row["rights_reviews"][name]["evidence"] = [ref]
            self.t.save()
            self.assertEqual(self.music()["status"], "HOLD")

    # ---------------------------------------------------------------- CR6 (rules 6): the re-attack of the CR5 fixes
    def set_review_evidence(self, evidence):
        row = self.row()
        for name in ("commercial_authorization", "third_party_risk", "exclusive_claims"):
            row["rights_reviews"][name]["evidence"] = evidence
        self.t.save()

    def test_cr6_01_unregistered_records_that_say_pending_or_not_clearance_cannot_support_a_pass(self):
        for body in ({"schema": "eav.some-self-check/1", "verdict": "SELF_CHECK_PENDING_INDEPENDENT_REVIEW"},
                     {"schema": "eav.some-policy/1", "note": {"status": "NO_PUBLICATION_CLEARANCE"}, "x": "NOT_CLEARANCE"},
                     {"schema": "eav.some-provenance/1", "acceptance": "commercial_and_media_acceptance_pending",
                      "state": "PENDING_REVIEW"},
                     {"schema": "eav.some-conditions/1", "assessment": "INSUFFICIENT evidence for worldwide use"}):
            ref = self.put("compliance/unregistered.json", body)
            self.set_review_evidence([ref])                                       # alone: not a registered record
            gate = self.music()
            self.assertEqual(gate["status"], "HOLD", body)
            self.set_review_evidence([dict(CLEAN_MUSIC_REF), ref])                # beside a clean registered record
            gate = self.music()
            starts = [v for v in body.values() if isinstance(v, str) and v.upper().startswith(rg_negative_words())]
            if starts:                                                            # a value that starts with a negative word
                self.assertEqual(gate["status"], "HOLD", body)
                self.assertIn("cannot support a PASS", " ".join(gate["open"]), body)
        # a note without any negative word is allowed beside a registered record, never alone
        note = self.put("compliance/note.json", {"schema": "eav.some-note/1", "status": "noted"})
        self.set_review_evidence([note])
        self.assertEqual(self.music()["status"], "HOLD")
        self.set_review_evidence([dict(CLEAN_MUSIC_REF), note])
        self.assertEqual(self.music()["status"], "PASS")

    def test_cr6_01_every_listed_negative_word_is_refused_in_any_evidence_shape(self):
        for word in rg_negative_words():
            for shape in ({"x": word}, {"a": {"b": [word]}}, [word], [{"deep": {"k": " " + word.lower() + "_suffix"}}]):
                ref = self.put("compliance/shape.json", shape)
                self.set_review_evidence([dict(CLEAN_MUSIC_REF), ref])
                self.assertEqual(self.music()["status"], "HOLD", (word, shape))

    def test_cr6_02_a_hold_record_in_any_disguise_cannot_support_a_pass(self):
        base = music_record()                                                     # says HOLD for every item
        variants = {"schema removed": ("compliance/a.json", json.dumps({k: v for k, v in base.items() if k != "schema"})),
                    "schema /2": ("compliance/b.json", json.dumps(dict(base, schema="eav.ws-f-music-evidence/2"))),
                    "wrapped": ("compliance/c.json", json.dumps({"schema": "x/1", "record": base})),
                    "top-level list": ("compliance/d.json", json.dumps([base])),
                    "markdown copy": ("compliance/e.md", json.dumps(base)),
                    "text copy": ("compliance/f.txt", json.dumps(base, indent=1)),
                    "json lines": ("compliance/g.jsonl", json.dumps(base) + "\n"),
                    "upper-case extension": ("compliance/h.JSON", json.dumps(base)),
                    "linking note": ("compliance/i.json", json.dumps({"schema": "eav.review-note/1", "status": "PASS",
                                                                      "see": "compliance/music.json"}))}
        for name, (rel, body) in variants.items():
            self.t.write(rel, body)
            ref = {"path": rel, "sha256": sha(body.encode())}
            self.set_review_evidence([ref])                                       # alone
            self.assertEqual(self.music()["status"], "HOLD", name)
            self.set_review_evidence([dict(CLEAN_MUSIC_REF), ref])                # beside a clean registered record
            gate = self.music()
            if name != "linking note":                                            # the note holds no negative word itself
                self.assertEqual(gate["status"], "HOLD", name)
        # a duplicate key and a BOM-prefixed copy
        self.t.write("compliance/dup.json", json.dumps(clean_music_record())[:-1] + ', "schema": "eav.other/1"}')
        dup = {"path": "compliance/dup.json", "sha256": sha(Path(self.t.root, "compliance/dup.json").read_bytes())}
        self.set_review_evidence([dict(CLEAN_MUSIC_REF), dup])
        gate = self.music()
        self.assertEqual(gate["status"], "HOLD")
        self.assertIn("duplicate key", " ".join(gate["open"]))

    def test_cr6_03_only_exactly_pass_is_a_pass_in_a_registered_record(self):
        for word in ("PASS_WITH_HOLDS", "PASS (pending)", "pass_pending_review", "PASS_NOT_CLEARANCE", "PASS; HOLDING", "pass",
                     "PASSED", ""):
            for field in ("commercial_authorization", "third_party_risk"):
                ref = self.put("compliance/music.json", clean_music_record(**{field: word}))
                self.set_review_evidence([ref])
                self.assertEqual(self.music()["status"], "HOLD", (field, word))
        ref = self.put("compliance/music.json", clean_music_record())
        self.set_review_evidence([ref])
        self.assertEqual(self.music()["status"], "PASS")

    def test_cr6_06_the_clause_is_at_least_eight_words_matched_at_word_boundaries_and_attested_by_hash(self):
        for name, clause in (("one word", "apache-2.0"), ("one letter", "e"), ("nbsp", "license:\u00a0apache-2.0"),
                             ("seven words", "Apache-2.0 section 2 grants the right to"),
                             ("starts mid-word", "pache-2.0 section 2 grants the right to use the model"),
                             ("ends mid-word", "Apache-2.0 section 2 grants the right to use the mod")):
            self.clause(clause)
            gate = self.music()
            self.assertEqual(gate["status"], "HOLD", name)
        self.clause("Apache-2.0 section 2 grants the right to use the model")      # ten words, verbatim, hash matches
        self.assertEqual(self.music()["status"], "PASS")
        row = self.row()
        row["rights_reviews"]["commercial_authorization"]["clause_sha256"] = "0" * 64
        self.t.save()
        gate = self.music()
        self.assertEqual(gate["status"], "HOLD")
        self.assertIn("sha256 of the commercial_use_clause", " ".join(gate["open"]))
        row["rights_reviews"]["commercial_authorization"].pop("clause_sha256")
        self.t.save()
        self.assertEqual(self.music()["status"], "HOLD")
        # non-breaking spaces in the licence text equal one space (root's ruling); a quotation across them still matches
        self.t.write("rights/pages/score-licence.txt", SCORE_LICENCE.replace(" ", "\u00a0"))
        row = self.row(licence_evidence={"path": "rights/pages/score-licence.txt",
                                         "sha256": sha(SCORE_LICENCE.replace(" ", "\u00a0").encode())})
        for r in row["rights_reviews"].values():
            r["licence_sha256"] = row["licence_evidence"]["sha256"]
        self.clause(MODEL_MUSIC["commercial_use_clause"])
        self.assertEqual(self.music()["status"], "PASS")

    def test_cr6_07_one_platforms_content_id_check_never_covers_another(self):
        both = deepcopy(MODEL_MUSIC["content_id"])
        for label, value in (("youtube only (list)", both[:1]), ("instagram only (list)", both[1:]), ("youtube only (dict)", both[0])):
            self.row(content_id=value)
            gate = self.music()
            self.assertEqual(gate["status"], "HOLD", label)
            self.assertIn("for " + ("instagram" if "youtube" in label else "youtube"), " ".join(gate["open"]), label)
        self.row(content_id=both)
        self.assertEqual(self.music()["status"], "PASS")
        # an evidenced not-applicable entry citing a registered record that says so covers the other platform
        na = {"method": "not_applicable", "platform": "instagram", "reason": "not distributed there", "at": "2026-12-18T04:00Z",
              "evidence": [dict(CLEAN_MUSIC_REF)]}
        self.row(content_id=[both[0], na])
        self.assertEqual(self.music()["status"], "PASS")
        for bad in (dict(na, evidence=[{"path": "rights/review.md", "sha256": sha(b"review")}]),      # prose alone
                    dict(na, reason=" "), dict(na, evidence=[]), dict(na, platform="vimeo")):
            self.row(content_id=[both[0], bad])
            self.assertEqual(self.music()["status"], "HOLD", bad)
        record = self.put("compliance/music.json", clean_music_record(content_id={
            "checked": True, "platform_checks": {"youtube": "PASS", "instagram": "PASS"}}))   # no not_applicable field
        self.row(content_id=[both[0], dict(na, evidence=[record])])
        self.assertEqual(self.music()["status"], "HOLD")

    def test_cr6_01_monetisation_eligible_assessed_needs_a_registered_record_that_says_pass(self):
        note = self.put("compliance/note.json", {"schema": "eav.some-note/1", "status": "noted"})
        self.row(monetisation={"youtube": "eligible_assessed", "instagram": "not_requested", "evidence": [note]})
        self.assertEqual(self.music()["status"], "HOLD")
        record = self.put("compliance/music.json", clean_music_record())
        self.row(monetisation={"youtube": "eligible_assessed", "instagram": "not_requested", "evidence": [note, record]})
        self.assertEqual(self.music()["status"], "PASS")

    def test_basis_assessment_cannot_be_reused_for_another_receipt_or_licence_version(self):
        for key in ("basis","generation_record_sha256","licence_url","licence_issuer","licence_fetched_at","licence_version"):
            row = self.reviewed_basis()
            row["rights_reviews"]["commercial_authorization"][key] = "different"
            self.t.save()
            self.assertEqual(self.music()["status"], "HOLD", key)
        for key, bad in (("full_text_verified",False), ("issuer",None), ("version",None)):
            row = self.reviewed_basis()
            row["licence_evidence"][key] = bad
            self.t.save()
            self.assertEqual(self.music()["status"], "HOLD", key)

    def test_reviewed_basis_does_not_override_prohibition_exclusivity_or_content_match(self):
        self.reviewed_basis()
        self.row(commercial_use="no")
        self.assertEqual(self.music()["status"], "FAIL")
        self.row(commercial_use="yes",ownership_claim="exclusive_owned")
        self.assertEqual(self.music()["status"], "FAIL")
        self.row(ownership_claim="none_asserted",exclusive_claim=True)
        self.assertEqual(self.music()["status"], "HOLD")
        self.row(exclusive_claim=False,content_id=[{**e,"result":"match"} for e in MODEL_MUSIC["content_id"]])
        self.assertEqual(self.music()["status"], "FAIL")

    def generation(self, **changes):
        doc = deepcopy(GENERATION)
        doc.update(changes)
        body = json.dumps(doc)
        self.t.write("rights/gen.json", body)
        self.row(generation_record={"path":"rights/gen.json", "sha256":sha(body.encode())})
        return self.music()

    def test_weight_hashes_are_a_nonempty_map_of_exact_sha256_values(self):
        for bad in (None, {}, "e"*64, True, [], {"w": True}, {"w": 1}, {"w":"e"*64+"\n"},
                    {"w":"E"*64}, {"w":"e"*63}, {" ":"e"*64}):
            with self.subTest(value=bad):
                gate = self.generation(weight_sha256=bad)
                self.assertEqual(gate["status"], "HOLD")
                self.assertIn("weight_sha256", " ".join(gate["open"]))
        self.assertEqual(self.generation(weight_sha256={"w.safetensors":"e"*64})["status"], "PASS")

    def test_zero_weight_sentinels_and_malformed_generation_parts_hold(self):
        for bad in ({"weight_sha256":{"model.safetensors":"0"*64}}, {"weight_sha256":{" file ":"e"*64}},
                    {"weight_sha256":{"file\n":"e"*64}}, {"seed":True}, {"seed":-1},
                    {"steps":True}, {"steps":0}, {"steps":"60"}, {"prompt":" "}, {"model":"n/a"}):
            with self.subTest(fields=bad):
                self.assertEqual(self.generation(**bad)["status"],"HOLD")
        self.assertEqual(self.generation()["status"],"PASS")

    def test_retained_repository_revision_requires_actual_commit_shape_not_a_release_alias(self):
        for revision in ("fixture-v1","r"*40,"refs/tags/v1","v1.0","0"*40):
            with self.subTest(revision=revision):
                self.assertEqual(self.generation(resolved_repository="fixture-org/fixture-model",revision=revision)["status"],"HOLD")
        # Syntax alone does not verify these synthetic weights or their licence.
        self.assertEqual(self.generation(resolved_repository="fixture-org/fixture-model",revision="a"*40)["status"],"PASS")

    def test_output_digest_is_exact_and_binds_the_asset(self):
        for bad in (None, True, "b"*64+"\n", "B"*64, "a"*64):
            gate = self.generation(output_sha256=bad)
            self.assertEqual(gate["status"], "HOLD", bad)
            self.assertIn("output_sha256", " ".join(gate["open"]))
        self.assertEqual(self.generation()["status"], "PASS")

    def test_missing_actual_revision_and_weights_remain_hold_not_a_candidate_substitution(self):
        for revision in (None, " ", "resolved-at-run-time", "resolved_at_runtime", "latest", "main", "unknown", True,
                         "HEAD", "refs/heads/main", "refs/remotes/origin/main", "origin/main", "HEAD~1", "HEAD@{0}",
                         "n/a", "N/A", "none", "null", "n.a.", "not-applicable", " v1.0 ", "0"*40,
                         "TBD", "unknown-at-run-time", "latest-2026-12", "HEAD:2026", "stable"):
            gate = self.generation(revision=revision)
            self.assertEqual(gate["status"], "HOLD", revision)
            self.assertIn("revision", " ".join(gate["open"]))
        self.assertEqual(self.generation(revision=None,weight_sha256=None)["status"], "HOLD")


class ReviewedMusicRealGateTests(unittest.TestCase):
    """Synthetic evidence only: real PROVE plus all eleven gates, no validator doubles."""
    from tests import test_release_integration as integration
    decision_doc = integration.RealGateTests.decision_doc
    decide = integration.RealGateTests.decide

    def setUp(self):
        self.integration.RealGateTests.setUp(self)
        state = self.fixture
        writer = state.reader
        voice = next(row for row in state.assets["assets"] if row["kind"] == "voice")
        music = deepcopy(voice)
        ref = writer.put("fixture/music.wav", b"EXPLICIT SYNTHETIC MUSIC FIXTURE; NOT LISTENABLE MEDIA")
        music.update(id="music-source",kind="music",sha256=ref["sha256"],dependencies=[],used_in=["video"],
            ownership_claim="none_asserted",exclusive_claim=False,commercial_use_clause=None,
            commercial_use_basis=rg.OPEN_WEIGHT_BASIS,attribution_reason="Synthetic test card asks for no credit",
            restrictions="Synthetic card conduct requirements retained; no exclusive rights asserted",
            monetisation={"youtube":"not_requested", "instagram":"not_requested"},
            content_id=[])
        # CR6-01: rights reviews and platform checks cite a registered record that says PASS for this stem
        clean = writer.put("rights/music-record.json", clean_music_record("music-source", ref["sha256"]))
        music["content_id"] = [{"checked":True,"method":"platform_checks","platform":p,"upload_identity":"synthetic-private-upload-"+p,
                                "master_sha256":state["film"],"evidence":[dict(clean)],"result":"no_match",
                                "at":"2026-12-18T04:00:00Z"} for p in ("youtube","instagram")]
        licence_ref = writer.put("rights/music-licence.txt",
            b"Synthetic licence text.\n" + LEGACY_CLAUSE.replace(" ", "  ").encode() + b"\nEnd of the synthetic text.")
        music["licence_evidence"] = dict(music["licence_evidence"], **licence_ref)
        music["generation"]["version"]="a"*40
        music["generation"]["entitlement"]["version"]="a"*40
        generation = dict(GENERATION,model=music["generation"]["model"],revision=music["generation"]["version"],
            resolved_repository="fixture-org/fixture-model",operator="fixture-generation-operator",
            execution_mode="self_hosted_open_weights",output_file="music.wav",output_sha256=music["sha256"])
        self.run_manifest={"schema":"earnalism.audiovisual-outputs.v1","status":"COMPLETE",
            "model":{"repo":generation["resolved_repository"],"revision":generation["revision"],"weight_sha256":generation["weight_sha256"]},
            "outputs":{"music.wav":generation["output_sha256"]}}
        generation["run_manifest"]=writer.put("rights/music-run-manifest.json",self.run_manifest)
        music["licence"]="Apache-2.0"
        music["licence_evidence"].update(spdx_id="Apache-2.0",
            url="https://huggingface.co/fixture-org/fixture-model/resolve/"+"a"*40+"/LICENSE")
        music["generation_record"] = writer.put("rights/music-generation.json",generation)
        for review in music["rights_reviews"].values():
            review["asset_sha256"] = music["sha256"]
            review["licence_sha256"] = licence_ref["sha256"]
            review["evidence"] = [dict(clean)] + list(review["evidence"])
        music["rights_reviews"]["commercial_authorization"].update(basis=rg.OPEN_WEIGHT_BASIS,execution_mode="self_hosted_open_weights",
            generation_record_sha256=music["generation_record"]["sha256"],
            **{"licence_"+k:music["licence_evidence"][k] for k in ("url","issuer","fetched_at","version")})
        self.music_row, self.music_generation = music, generation
        state.assets["assets"].append(music)
        state.assets["none_used"].pop("music",None)
        next(row for row in state.assets["assets"] if row["id"]=="video-asset")["dependencies"].append(music["id"])
        next(row for row in state.inventory["assets"] if row["id"]=="video-asset")["dependencies"] = list(
            next(row for row in state.assets["assets"] if row["id"]=="video-asset")["dependencies"])
        state.inventory["assets"].append({"id":music["id"],"file":ref,"dependencies":[]})
        # This synthetic assembly now includes music; its existing creation review
        # must bind the same current dependency graph as the authoritative ledger.
        video = next(row for row in state.assets["assets"] if row["id"]=="video-asset")
        video["creation"]["upstream_dependencies"] = list(video["dependencies"])
        video["creation"]["verification"]["upstream_sha256"] = {
            ident:next(row["sha256"] for row in state.assets["assets"] if row["id"]==ident)
            for ident in video["dependencies"]}
        state.disclosure["synthetic_music_or_sound"] = True
        state.save()

    def music_gate(self):
        return next(g for g in self.decide()["gates"] if g["id"]=="music.licence")

    def assert_pass(self):
        doc = self.decide()
        self.assertEqual([g["id"] for g in doc["gates"]],list(rg.GATES))
        self.assertEqual(doc["verdict"],"PASS",[(g["id"],g["open"]) for g in doc["gates"] if g["status"]!="PASS"])

    def repin_generation(self):
        self.music_row["generation_record"] = self.fixture.reader.put("rights/music-generation.json",self.music_generation)
        self.fixture.save()

    def test_reviewed_basis_and_legacy_explicit_clause_both_pass_real_eleven_gates(self):
        self.assert_pass()
        self.music_row.pop("commercial_use_basis")
        self.music_row["commercial_use_clause"] = LEGACY_CLAUSE
        self.music_row["rights_reviews"]["commercial_authorization"]["clause_sha256"] = rg.clause_sha256(LEGACY_CLAUSE)
        self.fixture.save()
        self.assert_pass()

    def test_changed_model_receipt_cannot_reuse_the_previous_commercial_review(self):
        self.assert_pass()
        self.music_generation["weight_sha256"] = {"different-weights":"d"*64}
        self.repin_generation()
        gate = self.music_gate()
        self.assertEqual(gate["status"],"HOLD",gate)
        self.assertIn("actual generation receipt"," ".join(gate["open"]))

    def test_unknown_actual_model_revision_and_weights_still_hold(self):
        self.music_generation.update(revision=None,weight_sha256=None)
        self.repin_generation()
        self.music_row["rights_reviews"]["commercial_authorization"]["generation_record_sha256"] = self.music_row["generation_record"]["sha256"]
        self.fixture.save()
        gate = self.music_gate()
        self.assertEqual(gate["status"],"HOLD",gate)
        self.assertIn("weight_sha256"," ".join(gate["open"]))
        self.assertIn("revision"," ".join(gate["open"]))

    def test_floating_revisions_and_zero_weight_sentinel_fail_real_eleven_gate_controls(self):
        self.assert_pass()
        original_generation = deepcopy(self.music_row["generation"])
        original_receipt = deepcopy(self.music_generation)
        for changes in ({"revision":"HEAD"}, {"revision":"refs/heads/main"}, {"revision":"n/a"},
                        {"revision":"TBD"}, {"revision":"unknown-at-run-time"}, {"revision":"latest-2026-12"},
                        {"weight_sha256":{"model.safetensors":"0"*64}}):
            with self.subTest(changes=changes):
                self.music_row["generation"] = deepcopy(original_generation)
                self.music_generation = dict(deepcopy(original_receipt),**changes)
                # Rebind the synthetic review/entitlement deliberately, so HOLD
                # cannot be attributed merely to an old receipt or version pin.
                if "revision" in changes:
                    self.music_row["generation"]["version"] = changes["revision"]
                    self.music_row["generation"]["entitlement"]["version"] = changes["revision"]
                self.repin_generation()
                self.music_row["rights_reviews"]["commercial_authorization"]["generation_record_sha256"] = self.music_row["generation_record"]["sha256"]
                self.fixture.save()
                gate=self.music_gate()
                self.assertEqual(gate["status"],"HOLD",gate)
                self.assertIn(next(iter(changes))," ".join(gate["open"]))
        self.music_row["generation"] = original_generation
        self.music_generation = original_receipt
        self.repin_generation()
        self.music_row["rights_reviews"]["commercial_authorization"]["generation_record_sha256"] = self.music_row["generation_record"]["sha256"]
        self.fixture.save()
        self.assert_pass()

    def test_hash_bound_empty_deterministic_script_cannot_pass_real_sound_gate(self):
        state=self.fixture;writer=state.reader
        sound_ref=writer.put("fixture/deterministic-sound.wav",b"SYNTHETIC deterministic sound")
        script=writer.put("fixture/deterministic-sound.py",b"print('SYNTHETIC TOOL, NEVER EXECUTED')\n")
        words=writer.put("fixture/sound-owner-authority",b"SYNTHETIC use authority; no CC0 dedication")
        video=next(row for row in state.assets["assets"] if row["id"]=="video-asset")
        sound=deepcopy(video)
        sound.update(id="deterministic-sound",kind="sound",sha256=sound_ref["sha256"],dependencies=[],used_in=["video"],
            origin="script_synthesised",ai_generated=False,ownership_claim="owner_authorised_use",generating_script=script,
            owner_words={"quote":"SYNTHETIC owner permits use","at":"2026-12-18T04:00:00Z","record":words["path"]})
        sound["creation"].update(tool=script["path"],tool_version=script["sha256"],upstream_dependencies=[])
        sound["creation"]["verification"].update(asset_sha256=sound_ref["sha256"],tool_version=script["sha256"],upstream_sha256={})
        for review in sound["rights_reviews"].values():review["asset_sha256"]=sound_ref["sha256"]
        state.assets["assets"].append(sound);state.assets["none_used"].pop("sound",None)
        state.inventory["assets"].append({"id":sound["id"],"file":sound_ref,"dependencies":[]})
        video["dependencies"]=video["dependencies"]+[sound["id"]]
        next(row for row in state.inventory["assets"] if row["id"]=="video-asset")["dependencies"]=video["dependencies"][:]
        video["creation"]["upstream_dependencies"]=video["dependencies"][:]
        video["creation"]["verification"]["upstream_sha256"][sound["id"]]=sound_ref["sha256"]
        state.save();self.assert_pass()
        for empty in (b"",b" \n\t"):
            with self.subTest(script=empty):
                changed=writer.put(script["path"],empty)
                sound["generating_script"]=changed
                sound["creation"]["tool_version"]=changed["sha256"]
                sound["creation"]["verification"]["tool_version"]=changed["sha256"]
                state.save()
                gate=next(g for g in self.decide()["gates"] if g["id"]=="sound.licence")
                self.assertEqual(gate["status"],"HOLD",gate)
                self.assertIn("generating script is empty"," ".join(gate["open"]))

    def rebind_reviewed_generation(self):
        self.repin_generation()
        self.music_row["rights_reviews"]["commercial_authorization"]["generation_record_sha256"] = self.music_row["generation_record"]["sha256"]
        self.fixture.save()

    def test_generation_operator_cannot_review_itself_and_unknown_actor_holds(self):
        for operator in (None,"unknown"," FIXTURE-INDEPENDENT-REVIEWER "):
            with self.subTest(operator=operator):
                self.music_generation["operator"]=operator
                self.rebind_reviewed_generation()
                self.assertEqual(self.music_gate()["status"],"HOLD")
        self.music_generation["operator"]="fixture-generation-operator"
        self.rebind_reviewed_generation();self.assert_pass()

    def test_proprietary_or_hosted_execution_cannot_use_open_weight_basis(self):
        self.music_generation["execution_mode"]="hosted_proprietary_api"
        self.rebind_reviewed_generation()
        self.assertEqual(self.music_gate()["status"],"HOLD")
        self.music_generation["execution_mode"]="self_hosted_open_weights"
        self.rebind_reviewed_generation()
        self.music_row["licence"]="Proprietary API terms of service"
        self.fixture.save()
        self.assertEqual(self.music_gate()["status"],"HOLD")
        self.music_row["licence"]="Apache-2.0"
        self.music_row["licence_evidence"]["spdx_id"]="MIT"
        self.fixture.save()
        self.assertEqual(self.music_gate()["status"],"HOLD")

    def test_retyped_run_provenance_must_match_complete_bound_manifest(self):
        original=deepcopy(self.run_manifest)
        cases=("missing","incomplete","repo","revision","weights","output","name")
        for changed in cases:
            with self.subTest(changed=changed):
                manifest=deepcopy(original)
                if changed=="incomplete":manifest["status"]="RUNNING"
                elif changed=="repo":manifest["model"]["repo"]="other/model"
                elif changed=="revision":manifest["model"]["revision"]="b"*40
                elif changed=="weights":manifest["model"]["weight_sha256"]={"other":"d"*64}
                elif changed=="output":manifest["outputs"]["music.wav"]="e"*64
                elif changed=="name":manifest["outputs"]={"unrelated.wav":self.music_row["sha256"]}
                self.music_generation["run_manifest"]=self.fixture.reader.put("rights/music-run-manifest.json",manifest)
                if changed=="missing":self.music_generation.pop("run_manifest")
                self.rebind_reviewed_generation()
                self.assertEqual(self.music_gate()["status"],"HOLD")
        self.music_generation["run_manifest"]=self.fixture.reader.put("rights/music-run-manifest.json",original)
        self.rebind_reviewed_generation();self.assert_pass()

    def test_later_research_can_use_same_immutable_version_but_not_a_later_or_unpinned_card(self):
        # This positive was generated03:00 and researched04:00. Immutable same-repo
        # commit evidence plus the existing as-of licence review is valid; fetch
        # time alone is deliberately not treated as the grant's effective date.
        self.assertGreater(self.music_row["licence_evidence"]["fetched_at"],self.music_row["generation"]["at"])
        self.assert_pass()
        base="https://huggingface.co/fixture-org/fixture-model/"
        for url in (base+"resolve/main/LICENSE",base+"resolve/"+"b"*40+"/LICENSE",
                    "https://huggingface.co/other/model/resolve/"+"a"*40+"/LICENSE",
                    "https://example.org/later-card",base+"resolve/"+"a"*40+"/LICENSE?download=1",
                    base+"resolve/"+"a"*40+"/../../main/LICENSE",base+"resolve/"+"a"*40+"/%2e%2e/main/LICENSE",
                    "https://[bad", None, {"url":"malformed"}):
            with self.subTest(url=url):
                self.music_row["licence_evidence"]["url"]=url
                self.music_row["rights_reviews"]["commercial_authorization"]["licence_url"]=url
                self.fixture.save()
                self.assertEqual(self.music_gate()["status"],"HOLD")

    def test_unresolved_independent_review_and_false_ai_disclosure_cannot_publish(self):
        self.music_row["rights_reviews"]["third_party_risk"]["status"] = "HOLD"
        self.fixture.save()
        self.assertEqual(self.music_gate()["status"],"HOLD")
        self.music_row["rights_reviews"]["third_party_risk"]["status"] = "PASS"
        self.fixture.disclosure["synthetic_music_or_sound"] = False
        self.fixture.save()
        doc = self.decide()
        self.assertEqual(next(g for g in doc["gates"] if g["id"]=="disclosure.attribution")["status"],"FAIL")
        self.assertEqual(doc["verdict"],"FAIL")


class RealEarthRecordSmokeTests(unittest.TestCase):
    def test_real_earth_records_load_read_only_and_unregistered_master_holds(self):
        # Unlike the stable origin fixture, this smoke loads the actual checkout's records.
        # The deliberate missing acceptance is the synthetic master, not incomplete live rights.
        repo = rg.find_repo_root(SOFTWARE)
        self.assertIsNotNone(repo, "canonical repository policy is required for the real-record smoke")
        actual = repo / "production/audiovisual/earth-stops"
        originals = {rel: (actual / rel).read_bytes() for rel in EARTH_RECORDS}
        assets = json.loads(originals["rights/assets.json"])
        self.assertEqual(assets["schema"], rg.ASSETS_SCHEMA)
        self.assertIsInstance(assets["assets"], list)
        self.assertTrue(assets["assets"], "real Earth asset ledger must be populated")
        reader = rg._Reader(actual, repo)
        for row in assets["assets"]:
            status, opens = rg._asset_problems(reader, row)
            self.assertIn(status, rg.STATUSES, row.get("id"))
            self.assertIsInstance(opens, list)
        with tempfile.TemporaryDirectory() as tmp:
            title = Path(tmp)
            for rel, data in originals.items():
                target = title / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
            master = title / "unregistered-smoke-master.mp4"
            master.write_bytes(b"UNREGISTERED SYNTHETIC MASTER; NOT EARTH PRODUCTION MEDIA")
            doc = rg.decide(title, master, write=False)
            self.assertEqual([g["id"] for g in doc["gates"]], list(rg.GATES))
            self.assertEqual(next(g for g in doc["gates"] if g["id"] == "prove.verdict")["status"], "HOLD")
            # A newly recorded real rights violation may correctly FAIL; neither outcome can publish.
            self.assertIn(doc["verdict"], ("HOLD", "FAIL"))
            self.assertEqual(doc["evidence_sha256"]["rights/assets.json"], sha(originals["rights/assets.json"]))
            self.assertFalse((title / "release").exists())
        self.assertEqual(originals, {rel: (actual / rel).read_bytes() for rel in EARTH_RECORDS})


class CommissionedBasisTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.d = Path(self.tmp.name)
        (self.d / "script.md").write_text("a script\n")
        (self.d / "words.md").write_text("owner words\n")
        self.sha = sha(b"a script\n")
        self.doc = {"schema": sourcerights.SCHEMA, "basis": "commissioned_ai_assisted", "by": "owner", "at": "2026-12-18",
                    "quote": "authorised to proceed", "input_sha256": self.sha, "ownership_claim": "none_asserted",
                    "exclusive": False, "third_party_source_text": False,
                    "record": {"path": "words.md", "sha256": sha(b"owner words\n")}}

    def check(self, **more):
        self.doc.update(more)
        (self.d / "rights.json").write_text(json.dumps(self.doc))
        return sourcerights.check_commissioned(self.d / "rights.json", self.sha)

    def test_holds_and_asserts_nothing(self):
        r = self.check()
        self.assertTrue(r["ok"], r["reasons"])
        c = r["commissioned"]
        self.assertEqual((c["ownership_claim"], c["exclusive"], c["regions_cleared"]), ("none_asserted", False, []))
        self.assertEqual(sourcerights.verify_commissioned(c, base=self.d), [])

    def test_every_refusal(self):
        for bad in ({"ownership_claim": "exclusive_owned"}, {"exclusive": True}, {"third_party_source_text": True},
                    {"regions": {"US": {"status": "owned"}}}, {"quote": ""}, {"at": ""}, {"by": ""},
                    {"basis": "owned_original"}, {"input_sha256": "0" * 64}, {"record": None},
                    {"record": {"path": "words.md", "sha256": "0" * 64}}, {"schema": "x"}):
            self.assertFalse(self.check(**bad)["ok"], bad)
            self.doc.update({"basis": "commissioned_ai_assisted", "ownership_claim": "none_asserted", "exclusive": False,
                             "third_party_source_text": False, "regions": {}, "quote": "q", "at": "d", "by": "o",
                             "input_sha256": self.sha, "schema": sourcerights.SCHEMA,
                             "record": {"path": "words.md", "sha256": sha(b"owner words\n")}})

    def test_it_is_not_a_clearance_basis_and_owned_original_is_unchanged(self):
        self.assertNotIn("commissioned_ai_assisted", sourcerights.BASES)
        self.assertEqual(sourcerights.BASES, ("public_domain", "owner_licence", "owned_original"))
        self.assertEqual(sourcerights.REGION_STATUS["owned_original"], "owned")

    def test_a_changed_evidence_file_no_longer_holds(self):
        c = self.check()["commissioned"]
        (self.d / "rights.json").write_text(json.dumps({**self.doc, "by": "someone else"}))
        self.assertTrue(sourcerights.verify_commissioned(c, base=self.d))


class SceneLessStemsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.d = Path(self.tmp.name)
        t = CommissionedBasisTests("check")
        t.setUp()
        self.addCleanup(t.tmp.cleanup)
        self.c = t
        (t.d / "rights.json").write_text(json.dumps(t.doc))
        self.rates = SOFTWARE.parents[2] / "production" / "audiovisual" / "rates.json"
        (self.d / "stems.json").write_text(json.dumps({"items": [
            {"key": "still-drone-1", "prompt": "a low drone", "seed": 1, "duration_s": 30, "role": "drone"}]}))

    def run_cli(self, *argv):
        import contextlib
        import io
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = cli.main(list(argv))
        return rc, out.getvalue()

    def init(self, root="titles/earth"):
        return self.run_cli("init-original", "--root", str(self.d / root), "--slug", "earth", "--script",
                            str(self.c.d / "script.md"), "--rights", str(self.c.d / "rights.json"))

    def job(self, root="titles/earth", spec="stems.json"):
        return self.run_cli("job", "music", "--root", str(self.d / root), "--film", "1", "--rates", str(self.rates),
                            "--spec", str(self.d / spec))

    def test_builds_a_job_folder_without_a_book_source_or_a_scene_plan(self):
        rc, out = self.init()
        self.assertEqual(rc, 0, out)
        self.assertFalse((self.d / "titles/earth/plan.json").exists())
        rc, out = self.job()
        self.assertEqual(rc, 0, out)
        jobs = list((self.d / "titles/earth/jobs").iterdir())
        self.assertEqual(len(jobs), 1)
        job = json.loads(__import__("zipfile").ZipFile(jobs[0] / "inputs.zip").read("job.json"))
        self.assertEqual(job["model"], colab_jobs.MUSIC_REPO)

    def test_a_spec_with_a_scene_and_every_other_kind_still_need_the_plan(self):
        self.init()
        (self.d / "scene.json").write_text(json.dumps({"scene": "s1", "items": []}))
        rc, out = self.job(spec="scene.json")
        self.assertNotEqual(rc, 0)
        self.assertIn("plan", out)
        rc, out = self.run_cli("plan", "--root", str(self.d / "titles/earth"))
        self.assertNotEqual(rc, 0)

    def test_a_changed_script_or_a_forbidden_model_stops_the_job(self):
        self.init()
        (self.c.d / "script.md").write_text("another script\n")
        rc, out = self.job()
        self.assertNotEqual(rc, 0)
        self.assertIn("authorisation", out)
        (self.c.d / "script.md").write_text("a script\n")
        (self.d / "bad.json").write_text(json.dumps({"model": "facebook/musicgen-large", "items": [
            {"key": "a", "prompt": "p", "seed": 1, "duration_s": 30}]}))
        rc, out = self.job(spec="bad.json")
        self.assertNotEqual(rc, 0)
        self.assertEqual(list((self.d / "titles/earth/jobs").glob("*")), [])

    def test_init_refuses_without_the_authorisation(self):
        (self.c.d / "rights.json").write_text(json.dumps({**self.c.doc, "ownership_claim": "exclusive_owned"}))
        rc, out = self.init()
        self.assertNotEqual(rc, 0)
        self.assertFalse((self.d / "titles/earth/record.json").exists())


class ScoreModelIdTests(unittest.TestCase):
    OLD = "ACE-Step/" + "ACE-Step-v1-3.5B"

    def test_the_builder_and_templates_name_the_moved_id_only(self):
        self.assertEqual(colab_jobs.MUSIC_REPO, "ACE-Music/ACE-Step-v1-3.5B")
        for path in list((SOFTWARE / "eav").glob("*.py")) + list((SOFTWARE / "eav" / "templates").glob("*")):
            if path.name == "adopt.py" or not path.is_file():
                continue
            self.assertNotIn(self.OLD, path.read_text(encoding="utf-8"), path.name)

    def test_only_adoption_reads_the_former_id_so_old_records_still_adopt(self):
        self.assertEqual(adopt.FORMER_MODEL_IDS, {self.OLD: colab_jobs.MUSIC_REPO})
        self.assertEqual(adopt.MODEL_LICENCES[colab_jobs.MUSIC_REPO], "Apache-2.0")

    def test_a_spec_naming_the_old_id_is_refused(self):
        with self.assertRaises(ValueError):
            colab_jobs._check_model("music", {"model": self.OLD}, colab_jobs.MUSIC_REPO)


if __name__ == "__main__":
    unittest.main()
