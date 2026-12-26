"""Origin and ownership claims of music and sound rows; the commissioned basis; the scene-less stems job; the score model id.

Rules: references/release-compliance.md, "Origin and ownership". Fixtures come from test_releasegate."""
from copy import deepcopy
import json
import os
import tempfile
import unittest
from pathlib import Path

from eav import adopt, cli, colab_jobs, releasegate as rg, sourcerights
from tests.test_releasegate import (NOTE_REF, SCRIPT_BYTES, CLEAN_MUSIC_REF, CLEAN_REGION_REF, CLEAN_SCRIPT_REF, GENERATION, MODEL_MUSIC, SCORE_LICENCE, SCORE_SHA, Base, clean_music_record, music_record, sha)

SOFTWARE = Path(__file__).resolve().parents[1]
LEGACY_CLAUSE = "Subject to the terms and conditions of this License, each Contributor " + rg.GRANT_PASSAGES["Apache-2.0"] + " in Source or Object form."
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
        g = self.gate(self.decide(write=False), "music.licence")
        import os
        if os.environ.get("EAV_DBG") and g["status"] != "PASS":
            print("DBG", [o[:230] for o in g["open"][:2]])
        return g

    def nest(self, item, legacy, sha_value=SCORE_SHA, **over):
        """CR8-02: a legacy record counts only nested inside a release-review record for the same item."""
        return self.t.review(item, "asset", sha_value, evidence=[legacy, dict(NOTE_REF)], **over)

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
        row["rights_reviews"] = {name:dict(status="PASS", by="role-reviewer",
            at="2026-12-17T12:00Z", evidence=[self.nest(name, dict(CLEAN_MUSIC_REF), row["sha256"]), evidence], open=[], asset_sha256=row["sha256"],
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
        self.assertIn("known grant passage", text)                       # CR7-07: the clause must hold the licence's grant passage
        row = self.row(commercial_use_clause=MODEL_MUSIC["commercial_use_clause"])   # a good clause but still no reviews
        row.pop("rights_reviews", None)
        self.t.save()
        gate = self.music()
        self.assertEqual(gate["status"], "HOLD")
        for name in ("commercial_authorization", "third_party_risk", "exclusive_claims"):
            self.assertIn(name, " ".join(gate["open"]))

    def clause(self, text):
        row = self.row(commercial_use_clause=text)
        row["rights_reviews"]["commercial_authorization"]["clause_sha256"] = rg.clause_sha256(text)
        self.t.save()

    def test_the_clause_must_be_in_the_licence_text_whitespace_runs_aside(self):
        grant = rg.GRANT_PASSAGES["Apache-2.0"]
        self.assertEqual(self.music()["status"], "PASS")                  # the fixture clause is in the licence page
        self.clause((grant + " in Source or Object form.").replace(", ", ",   ").replace("copyright ", "copyright\n"))
        self.assertEqual(self.music()["status"], "PASS")                  # only runs of whitespace are normalised
        self.clause("Subject to the terms and conditions of this License, each Contributor " + grant + " in Source or Object form.")
        self.assertEqual(self.music()["status"], "PASS")                  # a verbatim part of the licence is a quotation
        for bad in (grant.upper(),                                        # case differs from the licence page
                    grant.replace("perpetual", "temporary"),              # not in the licence text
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
                row["rights_reviews"][name]["evidence"] = [self.nest(name, ref)]
            self.t.save()
            self.assertEqual(self.music()["status"], "PASS", route)
        # the same record for different asset bytes or another asset id refuses
        for other in (clean_music_record(asset_sha="a" * 64), clean_music_record(asset="other"),
                      clean_music_record(third_party_risk="PASS_WITH_HOLDS"), clean_music_record(commercial_authorization="pass")):
            ref = self.put("compliance/music.json", other)
            row = self.row()
            for name in ("commercial_authorization", "third_party_risk", "exclusive_claims"):
                row["rights_reviews"][name]["evidence"] = [self.nest(name, ref)]
            self.t.save()
            self.assertEqual(self.music()["status"], "HOLD")

    # ---------------------------------------------------------------- CR6 (rules 6): the re-attack of the CR5 fixes
    def set_review_evidence(self, evidence):
        row = self.row()
        for name in ("commercial_authorization", "third_party_risk", "exclusive_claims"):      # CR8-01/02: nested, per item
            row["rights_reviews"][name]["evidence"] = [self.nest(name, e) for e in evidence]
        self.t.save()

    def test_cr6_01_unregistered_records_that_say_pending_or_not_clearance_cannot_support_a_pass(self):
        # CR7 (R2, R5): the allowlist.  A record of no registered schema is context: it can never be the support of a PASS,
        # alone or beside a clean registered record (which alone supports it), and it is named in unchecked_evidence.
        for body in ({"schema": "eav.some-self-check/1", "verdict": "SELF_CHECK_PENDING_INDEPENDENT_REVIEW"},
                     {"schema": "eav.some-policy/1", "note": {"status": "NO_PUBLICATION_CLEARANCE"}, "x": "NOT_CLEARANCE"},
                     {"schema": "eav.some-provenance/1", "acceptance": "commercial_and_media_acceptance_pending",
                      "state": "PENDING_REVIEW"},
                     {"schema": "eav.some-conditions/1", "assessment": "INSUFFICIENT evidence for worldwide use"}):
            ref = self.put("compliance/unregistered.json", body)
            self.set_review_evidence([ref])                                       # alone: not a registered record
            gate = self.music()
            self.assertEqual(gate["status"], "HOLD", body)
            self.assertIn("registered", " ".join(gate["open"]), body)
            self.set_review_evidence([dict(CLEAN_MUSIC_REF), ref])                # beside a clean registered record
            self.assertEqual(self.music()["status"], "HOLD", body)                # CR8-03: cited evidence that hedges holds, nested or not
        note = self.put("compliance/note.json", {"schema": "eav.some-note/1", "status": "noted"})
        self.set_review_evidence([note])
        self.assertEqual(self.music()["status"], "HOLD")                          # never alone
        self.set_review_evidence([dict(CLEAN_MUSIC_REF), note])
        self.assertEqual(self.music()["status"], "HOLD")                          # CR8-03: a status that is not PASS in cited evidence

    def test_cr6_01_every_listed_negative_word_is_refused_in_any_evidence_shape(self):
        # CR7-01/R5: the tripwire walks REGISTERED records only; a registered record holding a negative token anywhere is refused.
        for word in rg_negative_words():
            for shape in ({"x": word}, {"a": {"b": [word]}}, [word], [{"deep": {"k": " " + word.lower() + "_suffix"}}]):
                doc = clean_music_record()
                doc["history"] = shape
                ref = self.put("compliance/shape.json", doc)
                self.set_review_evidence([ref])
                self.assertEqual(self.music()["status"], "HOLD", (word, shape))

    def test_cr6_02_a_hold_record_in_any_disguise_cannot_support_a_pass(self):
        base = music_record()                                                     # says HOLD for every item
        variants = {"schema removed": ("compliance/a.json", json.dumps({k: v for k, v in base.items() if k != "schema"}), False),
                    "schema /2": ("compliance/b.json", json.dumps(dict(base, schema="eav.ws-f-music-evidence/2")), False),
                    "wrapped": ("compliance/c.json", json.dumps({"schema": "x/1", "record": base}), False),
                    "top-level list": ("compliance/d.json", json.dumps([base]), False),
                    "markdown copy": ("compliance/e.md", json.dumps(base), True),
                    "text copy": ("compliance/f.txt", json.dumps(base, indent=1), True),
                    "upper-case extension": ("compliance/h.JSON", json.dumps(base), True),
                    "linking note": ("compliance/i.json", json.dumps({"schema": "eav.review-note/1", "status": "PASS",
                                                                      "see": "compliance/music.json"}), False)}
        for name, (rel, body, registered_copy) in variants.items():
            self.t.write(rel, body)
            ref = {"path": rel, "sha256": sha(body.encode())}
            self.set_review_evidence([ref])                                       # alone: never support
            self.assertEqual(self.music()["status"], "PASS" if name == "linking note" else "HOLD", name)
            self.set_review_evidence([dict(CLEAN_MUSIC_REF), ref])                # beside a clean registered record
            gate = self.music()
            if name != "linking note":     # CR8-03: cited evidence that says HOLD refuses the PASS it sits under, in any disguise
                self.assertEqual(gate["status"], "HOLD", name)
            else:                          # a note whose own status says PASS is harmless context
                self.assertEqual(gate["status"], "PASS", name)
        # a duplicate key refuses the file (R5: a JSON-looking file that does not parse refuses) wherever it is cited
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
        grant = rg.GRANT_PASSAGES["Apache-2.0"]
        for name, clause in (("one word", "apache-2.0"), ("one letter", "e"), ("nbsp", "license:\u00a0apache-2.0"),
                             ("seven words", "Apache-2.0 section 2 grants the right to"),
                             ("digits are not words", "1 2 3 4 5 6 7 8 9 10 11 12"),
                             ("starts mid-word", grant[2:]), ("ends mid-word", grant[:-2])):
            self.clause(clause)
            gate = self.music()
            self.assertEqual(gate["status"], "HOLD", name)
        self.clause(grant)                         # CR10-04: the grant stops inside the licence's sentence, which goes on
        gate = self.music()
        self.assertEqual(gate["status"], "HOLD")
        self.assertIn("stops inside a sentence", " ".join(gate["open"]))
        self.clause(grant + " in Source or Object form.")                          # the whole sentence, verbatim, hash matches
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
                                         "sha256": sha(SCORE_LICENCE.replace(" ", "\u00a0").encode()), "spdx_id": "Apache-2.0"})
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
        # CR7-09: a not-applicable entry carries a reason code; one that names a platform fact needs a registered record
        na = {"method": "not_applicable", "platform": "instagram", "reason": "platform_has_no_matching_system",
              "at": "2026-12-18T04:00Z", "evidence": [self.nest("content_id_not_applicable_instagram", dict(CLEAN_MUSIC_REF))]}
        self.row(content_id=[both[0], na])
        self.assertEqual(self.music()["status"], "PASS")
        for bad in (dict(na, evidence=[{"path": "rights/review.md", "sha256": sha(b"review")}]),      # prose alone
                    dict(na, reason="not distributed there"),                                          # free text, not a code
                    dict(na, reason=" "), dict(na, evidence=[]), dict(na, platform="vimeo")):
            self.row(content_id=[both[0], bad])
            self.assertEqual(self.music()["status"], "HOLD", bad)
        record = self.put("compliance/music.json", clean_music_record(content_id={
            "checked": True, "platform_checks": {"youtube": "PASS", "instagram": "PASS"}}))   # no not_applicable field
        self.row(content_id=[both[0], dict(na, evidence=[record])])
        self.assertEqual(self.music()["status"], "HOLD")
        # not_a_destination needs no record here; the contract layer checks it against the destinations (CR7-09)
        nd = dict(na, reason="not_a_destination", evidence=[])
        self.row(content_id=[both[0], nd])
        self.assertEqual(self.music()["status"], "PASS")

    def test_cr6_01_monetisation_eligible_assessed_needs_a_registered_record_that_says_pass(self):
        note = self.put("compliance/note.json", {"schema": "eav.some-note/1", "status": "noted"})
        self.row(monetisation={"youtube": "eligible_assessed", "instagram": "not_requested", "evidence": [note]})
        self.assertEqual(self.music()["status"], "HOLD")
        record = self.nest("monetisation_youtube", self.put("compliance/music.json", clean_music_record()))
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
        clean = writer.put("rights/music-record.json", clean_music_record("music-source", ref["sha256"],
            title_id=writer.root.name, content_id={
                "checked": True, "platform_checks": {"youtube": "PASS", "instagram": "PASS"},
                "not_applicable": {"youtube": "PASS", "instagram": "PASS"}, "master_sha256": state["film"],
                "upload_identity": {p: "synthetic-private-upload-" + p for p in ("youtube", "instagram")}}))
        from tests.test_releasegate import review_record
        note = writer.put("rights/music-note.txt", b"synthetic fixture note")

        def rr(item, **over):                      # CR8-02: the legacy record is nested inside a release-review record per item
            doc = review_record(item, "asset", ref["sha256"], title_id=writer.root.name, reviewer="fixture-independent-reviewer",
                                producer="fixture-producer", evidence=[dict(clean), dict(note)], **over)
            return writer.put("compliance/rv-%s-%s.json" % (item, ref["sha256"][:10]), doc)
        music["content_id"] = [{"checked":True,"method":"platform_checks","platform":p,"upload_identity":"synthetic-private-upload-"+p,
                                "master_sha256":state["film"],"evidence":[rr("content_id_"+p, master_sha256=state["film"],
                                                                              upload_identity="synthetic-private-upload-"+p)],"result":"no_match",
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
        for name, review in music["rights_reviews"].items():
            review["asset_sha256"] = music["sha256"]
            review["licence_sha256"] = licence_ref["sha256"]
            review["evidence"] = [rr(name)] + [e for e in review["evidence"] if not str(e.get("path", "")).startswith("compliance/rv-")]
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


# ------------------------------------------------------------------------------------------------ CR7 (rules 7): the allowlist
from tests.test_releasegate import MASTER_SHA, NOTE_REF, SCRIPT_BYTES, review_record, script_record  # noqa: E402


class CR7Tests(Base):
    """Rules 7.  A PASS exists only where a typed, registered, hash-bound review record says exactly PASS for the same item,
    subject and title; the negative-word scan is only a tripwire on registered records.  Each test is one reviewer probe."""

    def put(self, rel, doc, raw=None):
        body = raw if raw is not None else json.dumps(doc)
        data = body if isinstance(body, bytes) else body.encode()
        target = Path(self.t.root, rel)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        return {"path": rel, "sha256": sha(data)}

    GATE_OF = {"ownership": "script.ownership", "factual_verification": "script.facts",
               "editorial_approval": "regions.eligibility", "originality": "script.originality"}

    def gid(self, gid, **gate):
        return self.gate(self.decide(write=False), self.GATE_OF.get(gid.split(".", 1)[-1], gid) if gid.startswith("script.") else gid)

    def row(self, **more):
        r = self.t.assets["assets"][2]
        r.update(more)
        self.t.save()
        return r

    def music(self):
        return self.gate(self.decide(write=False), "music.licence")

    def script_sha(self):
        return sha(SCRIPT_BYTES)

    def cite(self, name, evidence):
        self.t.clearance[name]["evidence"] = evidence
        self.t.save()

    # --- R5: the tripwire on registered records ------------------------------------------------------------------------
    def registered_script(self, **extra):
        rec = script_record(self.script_sha(), verdict="PASS", nested="PASS")
        rec.update(extra)
        legacy = self.put("compliance/script-x.json", rec)       # CR8-02: a legacy record counts only nested in a review record
        return self.t.review("originality", "script", self.script_sha(), evidence=[legacy, dict(NOTE_REF)])

    def test_cr7_01_negative_variants_inside_a_registered_record_are_refused(self):
        variants = {"zero-width": "\u200bHOLD", "quoted": "'HOLD'", "fullwidth": "\uff28\uff2f\uff2c\uff24",
                    "cyrillic": "\u041d\u041eLD", "mid string": "status: hold", "not clearance": "NOT CLEARANCE",
                    "hyphen": "not-cleared", "pending": "commercial_and_media_acceptance_pending",
                    "blocked": "BLOCKED", "rejected": "REJECTED", "denied": "DENIED", "tbd": "TBD", "draft": "DRAFT",
                    "withheld": "WITHHELD", "conditional": "CONDITIONAL", "partial": "PARTIAL", "unresolved": "UNRESOLVED",
                    "open issue": "OPEN_ISSUE", "unknown": "UNKNOWN", "not scanned": "NOT_SCANNED"}
        for label, word in variants.items():
            with self.subTest(label):
                self.cite("originality", [self.registered_script(history={"state": word})])
                self.assertEqual(self.gid("script.originality")["status"], "HOLD", label)
        for label, extra in (("key as the word", {"HOLD": "x"}), ("split characters", {"status": ["H", "O", "L", "D"]}),
                             ("cleared false", {"cleared": False}), ("passed zero", {"passed": 0}),
                             ("status null", {"status": None}), ("approved false", {"approved": False}),
                             ("eligible null", {"eligible": None}), ("checked false", {"checked": False}),
                             ("verdict false", {"verdict": False}), ("clearance 0", {"clearance": 0})):
            with self.subTest(label):
                self.cite("originality", [self.registered_script(**extra)])
                self.assertEqual(self.gid("script.originality")["status"], "HOLD", label)
        self.cite("originality", [self.registered_script()])                                  # the clean control passes
        self.assertEqual(self.gid("script.originality")["status"], "PASS")

    def test_cr7_02_deep_oversize_duplicate_and_unparseable_files_refuse_and_decide_never_raises(self):
        cases = {"100000 deep": "[" * 100000 + "]" * 100000,
                 "5000 deep with HOLD at the bottom": '{"a":' * 5000 + '"HOLD"' + "}" * 5000,
                 "over 8 MiB": '{"status": "HOLD", "pad": "' + "x" * (8 * 1024 * 1024) + '"}',
                 "txt that starts with a brace but does not parse": '{"status": "HOLD",}',
                 "json with NaN": '{"score": NaN}', "json with a comment": '{"a": 1} // HOLD'}
        for label, body in cases.items():
            for ext in ("json", "txt"):
                with self.subTest(label, ext=ext):
                    ref = self.put("compliance/odd." + ext, None, raw=body)
                    self.cite("originality", [dict(self.registered_script()), ref])
                    doc = self.decide(write=False)                                         # never raises
                    self.assertEqual(self.gate(doc, "script.originality")["status"], "HOLD", label)
                    self.assertIn("compliance/odd." + ext, " ".join(self.gate(doc, "script.originality")["open"]))
        for label, raw in (("utf-16", '{"status": "HOLD"}'.encode("utf-16")), ("latin-1", '{"s": "caf\xe9"}'.encode("latin-1"))):
            with self.subTest(label):
                ref = self.put("compliance/odd.txt", None, raw=raw)
                self.cite("originality", [self.registered_script(), ref])
                self.assertEqual(self.gid("script.originality")["status"], "HOLD", label)
        self.t.write("compliance/dup.json", json.dumps(script_record(self.script_sha(), "PASS", "PASS"))[:-1]
                     + ', "whole_originality_or_legal_clearance": "HOLD"}')
        self.cite("originality", [self.registered_script(), {"path": "compliance/dup.json", "sha256": sha(
            Path(self.t.root, "compliance/dup.json").read_bytes())}])
        self.assertEqual(self.gid("script.originality")["status"], "HOLD")

    # --- R2: every PASS cites a registered record -----------------------------------------------------------------------
    def test_cr7_03_ownership_factual_verification_and_editorial_approval_need_a_registered_record(self):
        for name in ("ownership", "factual_verification", "editorial_approval"):
            for label, evidence in (("prose", [{"path": "rights/review.md", "sha256": sha(b"review")}]),
                                    ("note json", [self.put("rights/x.json", {"schema": "eav.some-note/1", "status": "noted"})]),
                                    ("the originality record (wrong item)", [dict(self.registered_script())]),
                                    ("a bare path", ["rights/review.md"]), ("nothing", [])):
                with self.subTest(name=name, label=label):
                    self.cite(name, evidence)
                    gate = self.gid("script." + name)
                    self.assertEqual(gate["status"], "HOLD", (name, label))
                    if evidence:
                        self.assertIn("registered", " ".join(gate["open"]))
            self.t.clearance[name]["evidence"] = [self.t.review(name, "script", self.script_sha())]   # a registered PASS record
            self.t.save()
            self.assertEqual(self.gid("script." + name)["status"], "PASS", name)

    def test_cr7_04_a_registered_record_must_be_bound_located_and_for_this_title(self):
        good = review_record("ownership", "script", self.script_sha())
        for label, ref in (("a repository folder that is not the compliance folder", {"path": "@repo/production/audiovisual/other/forged.json", "sha256": "0" * 64}),
                           ("another title id", self.put("compliance/other.json", dict(good, title_id="another-title"))),
                           ("no title id", self.put("compliance/none.json", {k: v for k, v in good.items() if k != "title_id"})),
                           ("another subject hash", self.put("compliance/subj.json", dict(good, subject={"kind": "script", "sha256": "1" * 64}))),
                           ("another item", self.put("compliance/item.json", dict(good, item="originality"))),
                           ("reviewer equals producer", self.put("compliance/same.json", dict(good, reviewer="Role-Producer ", producer="role-producer"))),
                           ("a person-shaped identifier", self.put("compliance/who.json", dict(good, reviewer="A B"))),
                           ("an unknown key", self.put("compliance/extra.json", dict(good, extra=1))),
                           ("verdict PASS with a suffix", self.put("compliance/v.json", dict(good, verdict="PASS_WITH_HOLDS"))),
                           ("future review", self.put("compliance/future.json", dict(good, reviewed_at="2099-01-01T00:00:00Z"))),
                           ("no zone", self.put("compliance/nozone.json", dict(good, reviewed_at="2026-12-17T11:00:00"))),
                           ("empty basis", self.put("compliance/basis.json", dict(good, basis=" "))),
                           ("an evidence entry with a wrong hash", self.put("compliance/ev.json", dict(good, evidence=[{"path": "rights/review.md", "sha256": "0" * 64}]))),
                           ("no evidence", self.put("compliance/noev.json", dict(good, evidence=[])))):
            with self.subTest(label):
                self.cite("ownership", [ref])
                self.assertEqual(self.gid("script.ownership")["status"], "HOLD", label)
        unhashed = self.put("compliance/unhashed.json", good)
        self.cite("ownership", [unhashed["path"]])
        self.assertEqual(self.gid("script.ownership")["status"], "HOLD")
        self.cite("ownership", [{"path": unhashed["path"]}])
        self.assertEqual(self.gid("script.ownership")["status"], "HOLD")
        self.cite("ownership", [unhashed])
        self.assertEqual(self.gid("script.ownership")["status"], "PASS")                 # the control
        self.assertTrue(Path(self.t.root, "compliance").is_dir())

    def test_cr7_05_a_title_that_declares_no_id_refuses_every_registered_record(self):
        self.t.assets.pop("title")
        self.t.save()
        gate = self.gid("script.ownership")
        self.assertEqual(gate["status"], "HOLD")
        self.assertIn("declares no id", " ".join(gate["open"]))
        self.assertIn("rights/assets.json", " ".join(gate["open"]))

    def test_cr7_06_a_symlink_or_traversal_never_locates_a_record(self):
        ref = self.put("compliance/ok.json", review_record("ownership", "script", self.script_sha()))
        other = tempfile.TemporaryDirectory()
        self.addCleanup(other.cleanup)
        elsewhere = Path(other.name)
        (elsewhere / "ok.json").write_bytes(Path(self.t.root, ref["path"]).read_bytes())
        link = Path(self.t.root, "compliance", "link")
        link.symlink_to(elsewhere, target_is_directory=True)
        for rel in ("compliance/link/ok.json", "compliance/../compliance/ok.json", "../" + elsewhere.name + "/ok.json", "compliance/ok.json/../ok.json"):
            self.cite("ownership", [{"path": rel, "sha256": ref["sha256"]}])
            self.assertEqual(self.gid("script.ownership")["status"], "HOLD", rel)

    def test_cr7_07_nested_registered_evidence_must_itself_say_pass(self):
        held = self.put("compliance/held.json", music_record())                          # a registered record that says HOLD
        rec = review_record("ownership", "script", self.script_sha(), evidence=[held])
        self.cite("ownership", [self.put("compliance/outer.json", rec)])
        gate = self.gid("script.ownership")
        self.assertEqual(gate["status"], "HOLD")
        self.assertIn("compliance/held.json", " ".join(gate["open"]))
        rec = review_record("ownership", "script", self.script_sha(), evidence=[self.put("compliance/clean.json", clean_music_record())])
        self.cite("ownership", [self.put("compliance/outer.json", rec)])
        self.assertEqual(self.gid("script.ownership")["status"], "HOLD")                 # a PASS for another item is not PASS for this

    # --- R6: Content ID and monetisation --------------------------------------------------------------------------------
    def test_cr7_08_content_id_records_for_another_master_or_upload_and_monetisation_pass_are_refused(self):
        def cid(mutate):
            rec = clean_music_record()
            mutate(rec["per_stem"][0]["content_id"])
            ref = self.put("compliance/m.json", rec)
            row = self.row()
            for e in row["content_id"]:
                e["evidence"] = [self.t.review("content_id_" + e["platform"], "asset", SCORE_SHA, evidence=[ref, dict(NOTE_REF)])]
            self.t.save()
            return self.music()
        self.assertEqual(cid(lambda c: None)["status"], "PASS")
        self.assertEqual(cid(lambda c: c.update(master_sha256="1" * 64))["status"], "HOLD")
        self.assertEqual(cid(lambda c: c.update(upload_identity={"youtube": "other", "instagram": "other"}))["status"], "HOLD")
        self.assertEqual(cid(lambda c: c.pop("master_sha256"))["status"], "HOLD")
        self.assertEqual(cid(lambda c: c.pop("upload_identity"))["status"], "HOLD")
        rec = clean_music_record(monetisation={"youtube": "PASS", "instagram": "PASS"})
        legacy = self.put("compliance/m.json", rec)
        self.row(monetisation={"youtube": "eligible_assessed", "instagram": "eligible_assessed", "evidence": {
            p: [self.t.review("monetisation_" + p, "asset", SCORE_SHA, evidence=[legacy, dict(NOTE_REF)])] for p in ("youtube", "instagram")}})
        self.assertEqual(self.music()["status"], "HOLD")

    # --- R7: the clause route --------------------------------------------------------------------------------------------
    def clause_from_licence(self, clause, spdx="Apache-2.0"):
        row = self.row()
        page = SCORE_LICENCE + "\n" + clause + "\n"
        row["licence_evidence"] = {**self.put("rights/pages/score-licence.txt", None, raw=page), "spdx_id": spdx}
        row["licence"] = spdx
        row["commercial_use_clause"] = clause
        for r in row["rights_reviews"].values():
            r["licence_sha256"] = row["licence_evidence"]["sha256"]
        row["rights_reviews"]["commercial_authorization"]["clause_sha256"] = rg.clause_sha256(clause)
        self.t.save()
        return self.music()

    def test_cr7_09_a_clause_must_hold_the_known_grant_passage_of_the_rows_own_licence(self):
        self.assertEqual(self.clause_from_licence(rg.GRANT_PASSAGES["Apache-2.0"])["status"], "PASS")
        for label, clause in (("a boilerplate restriction", "you may not use this file except in compliance with the License."),
                              ("a non-commercial term", "Licensee may not use the Software for any commercial purpose whatsoever."),
                              ("a ruler line", "- - - - - - - -"), ("digits", "1 2 3 4 5 6 7 8 9 10 11"),
                              ("the grant passage of another licence", rg.GRANT_PASSAGES["MIT"])):
            with self.subTest(label):
                gate = self.clause_from_licence(clause)
                self.assertEqual(gate["status"], "HOLD", label)
        gate = self.clause_from_licence(rg.GRANT_PASSAGES["Apache-2.0"], spdx="LicenseRef-Unlisted")     # no table entry
        self.assertEqual(gate["status"], "HOLD")
        self.assertIn("known grant passage", " ".join(gate["open"]))

    # --- R8: every row of every kind -------------------------------------------------------------------------------------
    def test_cr7_10_an_ai_voice_row_with_a_hold_note_and_no_reviews_or_monetisation_note_is_refused(self):
        row = self.t.assets["assets"][1]
        row["notes"] = "HOLD: voice licence not checked"
        for k in ("rights_reviews", "monetisation", "rights_review_evidence"):
            row.pop(k, None)
        self.t.save()
        doc = self.decide(write=False)
        self.assertNotEqual(doc["verdict"], "PASS")
        text = " ".join(" ".join(g["open"]) for g in doc["gates"])
        self.assertIn("narrator", text)
        row.pop("notes")
        self.t.save()
        self.assertNotEqual(self.decide(write=False)["verdict"], "PASS")                 # still: no reviews, no rights record

    def test_cr7_11_a_row_note_restriction_or_attribution_reason_that_says_hold_is_refused(self):
        for field in ("notes", "restrictions", "attribution_reason"):
            for text in ("HOLD: not checked", "\u200bPENDING review", "Not-Cleared", "unresolved"):
                with self.subTest(field=field, text=text):
                    saved = self.t.assets["assets"][2].get(field)
                    self.row(**{field: text})
                    self.assertEqual(self.music()["status"], "HOLD")
                    self.row(**{field: saved})
        self.row(notes="Synthetic fixture note.")
        self.assertEqual(self.music()["status"], "PASS")

    def test_cr7_12_every_asset_row_needs_its_own_rights_record(self):
        for i in (0, 1, 2):
            row = self.t.assets["assets"][i]
            saved = row.pop("rights_review_evidence")
            self.t.save()
            doc = self.decide(write=False)
            self.assertNotEqual(doc["verdict"], "PASS", i)
            self.assertIn(row["id"], " ".join(" ".join(g["open"]) for g in doc["gates"] if g["status"] != "PASS"))
            row["rights_review_evidence"] = saved
        self.t.save()
        self.assertEqual(self.decide(write=False)["verdict"], "PASS")

    # --- R5/R3: nothing is hidden --------------------------------------------------------------------------------------
    def test_cr7_13_the_decision_names_the_records_relied_on_and_the_files_seen_only_by_hash(self):
        doc = self.decide(write=False)
        self.assertEqual(doc["verdict"], "PASS", [g for g in doc["gates"] if g["status"] != "PASS"])
        relied = doc["records_relied_on"]
        self.assertTrue(relied)
        for r in relied:
            self.assertEqual(sorted(r), ["item", "path", "producer", "reviewer", "schema", "sha256"])
        self.assertIn("eav.release-review/1", {r["schema"] for r in relied})
        self.assertIn("rights/review.md", doc["unchecked_evidence"] + doc["hash_only_evidence"])
        self.assertIsInstance(doc["hash_only_evidence"], list)

    def test_cr7_14_a_narration_hearing_pass_without_evidence_is_refused(self):
        self.t.narration["hearing"].pop("evidence", None)
        self.t.save()
        doc = self.decide(write=False)
        self.assertNotEqual(doc["verdict"], "PASS")
        self.assertIn("narration", " ".join(" ".join(g["open"]) for g in doc["gates"]).lower())

    def test_cr7_15_disclosure_and_none_used_passes_need_a_review_record(self):
        saved = self.t.disclosure.pop("review_evidence")
        self.t.save()
        self.assertNotEqual(self.decide(write=False)["verdict"], "PASS")
        self.t.disclosure["review_evidence"] = saved
        self.t.save()
        saved = self.t.assets.pop("none_used_review")
        self.t.save()
        self.assertNotEqual(self.decide(write=False)["verdict"], "PASS")
        self.t.assets["none_used_review"] = saved
        self.t.save()
        self.assertEqual(self.decide(write=False)["verdict"], "PASS")

    def test_cr7_16_the_rules_number_is_now_nine(self):
        self.assertEqual(rg.RULES, 14)


# ------------------------------------------------------------------------------------------------ CR8 (rules 8)
class CR8Tests(Base):
    """Rules 8, one known-answer test per finding of adversarial review 8: each fails at rules 7 and passes here."""

    def script_sha(self):
        return sha(SCRIPT_BYTES)

    def put(self, rel, body):
        data = body if isinstance(body, bytes) else (body if isinstance(body, str) else json.dumps(body)).encode()
        target = Path(self.t.root, rel)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        return {"path": rel, "sha256": sha(data)}

    def gid(self, gid):
        return self.gate(self.decide(write=False), gid)

    def cite(self, name, evidence):
        self.t.clearance[name]["evidence"] = evidence
        self.t.save()

    def row(self, **more):
        r = self.t.assets["assets"][2]
        r.update(more)
        self.t.save()
        return r

    def test_cr8_00_the_rules_number_is_nine_and_the_controls_pass(self):
        self.assertEqual(rg.RULES, 14)
        doc = self.decide(write=False)
        self.assertEqual(doc["verdict"], "PASS", [g for g in doc["gates"] if g["status"] != "PASS"])
        self.assertEqual(doc["tool"]["rules"], 14)

    def test_cr8_01_every_registered_item_is_one_decision_and_no_generic_item_exists(self):
        from eav import publication_contract as pc
        self.assertNotIn("publication_review", pc.ITEM_KIND)
        self.assertNotIn("script_review", pc.ITEM_KIND)
        self.assertEqual(pc.label_item("YouTube advertiser_suitability"), "decision-youtube-advertiser-suitability")
        self.assertNotEqual(pc.label_item("alpha review"), pc.label_item("beta review"))
        # a record for one item never supports another
        self.cite("ownership", [self.t.review("factual_verification", "script", self.script_sha()), dict(NOTE_REF)])
        self.assertEqual(self.gid("script.ownership")["status"], "HOLD")
        self.cite("ownership", [self.t.review("ownership", "script", self.script_sha()), dict(NOTE_REF)])
        self.assertEqual(self.gid("script.ownership")["status"], "PASS")

    def test_cr8_02_a_legacy_record_never_supports_a_pass_alone_only_nested(self):
        self.cite("originality", [dict(CLEAN_SCRIPT_REF), dict(NOTE_REF)])
        gate = self.gid("script.originality")
        self.assertEqual(gate["status"], "HOLD")
        self.assertIn("no registered, hash-bound review record", " ".join(gate["open"]))
        self.cite("originality", [self.t.review("originality", "script", self.script_sha(), evidence=[dict(CLEAN_SCRIPT_REF), dict(NOTE_REF)])])
        self.assertEqual(self.gid("script.originality")["status"], "PASS")
        self.cite("legal_release", [dict(CLEAN_REGION_REF)])
        self.assertEqual(self.gid("regions.eligibility")["status"], "HOLD")

    def test_cr8_03_cited_evidence_and_the_basis_that_hedge_hold_even_when_unregistered(self):
        for body in ({"status": "HOLD"}, {"verdict": "PENDING"}, {"note": "NOT_CLEARANCE"}, {"state": {"approved": "no"}}):
            ref = self.put("compliance/ev.json", dict(body, schema="eav.some-note/1"))
            self.cite("ownership", [self.t.review("ownership", "script", self.script_sha(), evidence=[ref])])
            self.assertEqual(self.gid("script.ownership")["status"], "HOLD", body)
        prose = self.put("compliance/ev.txt", "Review of the script. Status: HOLD until the owner answers.")
        self.cite("ownership", [self.t.review("ownership", "script", self.script_sha(), evidence=[prose])])
        self.assertEqual(self.gid("script.ownership")["status"], "HOLD")
        for basis in ("awaiting the owner", "not yet confirmed", "subject to a later check", "provisional", "pending review",
                      "to be confirmed", "TBC", "unverified claims", "assumed to be fine", "a draft"):
            self.cite("ownership", [self.t.review("ownership", "script", self.script_sha(), basis=basis)])
            self.assertEqual(self.gid("script.ownership")["status"], "HOLD", basis)
        clean = self.put("compliance/ev.json", {"schema": "eav.some-note/1", "status": "PASS"})
        self.cite("ownership", [self.t.review("ownership", "script", self.script_sha(), evidence=[clean],
                                              basis="Read the script against the sources; every claim traced.")])
        self.assertEqual(self.gid("script.ownership")["status"], "PASS")

    def test_cr8_04_the_records_reviewer_and_producer_must_be_the_decisions_and_the_titles(self):
        self.cite("ownership", [self.t.review("ownership", "script", self.script_sha(), reviewer="role-someone-else")])
        gate = self.gid("script.ownership")
        self.assertEqual(gate["status"], "HOLD")
        self.assertIn("decision's own reviewer", " ".join(gate["open"]))
        self.cite("ownership", [self.t.review("ownership", "script", self.script_sha(), producer="role-other-producer")])
        self.assertEqual(self.gid("script.ownership")["status"], "HOLD")
        self.cite("ownership", [self.t.review("ownership", "script", self.script_sha())])
        self.assertEqual(self.gid("script.ownership")["status"], "PASS")
        self.t.assets.pop("producer")                          # the title declares no producer: the binding is unchecked, so HOLD
        self.t.save()
        gate = self.gid("script.ownership")
        self.assertEqual(gate["status"], "HOLD")
        self.assertIn("producer", " ".join(gate["open"]))
        self.t.assets["producer"] = "role-producer"
        self.t.save()
        doc = self.decide(write=False)
        self.assertTrue(any("does not prove who wrote" in x for x in doc["limits"]), doc["limits"])

    def test_cr8_05_a_used_row_hash_must_be_attested_and_bytes_not_held_is_hash_only_and_holds(self):
        self.assertEqual(self.gid("assets.rights")["status"], "PASS")
        manifest = Path(self.t.root, "assets/.media.json").read_text()      # CR9-05: the entries name files that hash to them
        self.t.write("assets/.media.json", json.dumps({"files": {"other.bin": {"sha256": "c" * 64, "bytes": 1}}}))
        gate = self.gid("assets.rights")
        self.assertEqual(gate["status"], "HOLD")
        self.assertIn("not attested", " ".join(gate["open"]))
        self.t.write("assets/.media.json", manifest)                                                         # attested again
        self.assertEqual(self.gid("assets.rights")["status"], "PASS")
        self.t.assets["assets"][0]["bytes_held"] = False
        self.t.save()
        doc = self.decide(write=False)
        self.assertEqual(self.gate(doc, "assets.rights")["status"], "HOLD")
        self.assertTrue(any("day-map" in str(x) for x in doc["hash_only_evidence"]), doc["hash_only_evidence"])
        del self.t.assets["assets"][0]["bytes_held"]
        Path(self.t.root, "rights/own.bin").write_bytes(b"held bytes")                        # a file the row names, hashing to the row's sha256
        self.t.assets["assets"][0].update(sha256=sha(b"held bytes"), file={"path": "rights/own.bin", "sha256": sha(b"held bytes")})
        self.t.save()
        self.assertNotIn("not attested", " ".join(self.gid("assets.rights")["open"]).split("day-map")[-1][:120])

    def test_cr8_06_an_empty_or_blank_script_holds_every_script_gate(self):
        for body in (b"", b" \n\t\n"):
            self.t.write("script.md", body.decode())
            self.t.clearance["script"]["sha256"] = sha(body)
            self.t.save()
            doc = self.decide(write=False)
            for gid in ("script.facts", "script.originality", "script.ownership"):
                gate = self.gate(doc, gid)
                self.assertEqual(gate["status"], "HOLD", (body, gid))
                self.assertIn("empty", " ".join(gate["open"]))

    def test_cr8_07_malformed_input_never_raises_and_never_passes(self):
        def mutate(doc, path, value):
            node = getattr(self.t, doc)
            for key in path[:-1]:
                node = node[key]
            node[path[-1]] = value
            self.t.save()
        cases = [("clearance", ("ownership", "by"), [1]), ("clearance", ("ownership", "at"), True), ("clearance", ("originality", "by"), {}),
                 ("clearance", ("factual_verification", "at"), 5), ("disclosure", ("platform_label",), "x"),
                 ("disclosure", ("platform_label",), True), ("disclosure", ("platform_label", "required"), "x"),
                 ("disclosure", ("platform_label", "required"), 0), ("disclosure", ("synthetic_or_altered_picture",), ["x"]),
                 ("narration", ("recognisers",), "x"), ("narration", ("recognisers",), 5), ("narration", ("script",), "x"),
                 ("narration", ("script", "path"), ["x"]), ("narration", ("takes",), [{"id": [], "path": "voice/test-take.wav"}]),
                 ("narration", ("hearing", "by"), ["x"]), ("narration", ("hearing", "at"), True),
                 ("clearance", ("script", "path"), 7)]
        originals = {}
        for doc, path, value in cases:
            with self.subTest((doc, path, str(value))):
                node = getattr(self.t, doc)
                for key in path[:-1]:
                    node = node[key]
                saved = deepcopy(node[path[-1]])
                mutate(doc, path, value)
                got = self.decide(write=False)                                  # must not raise
                self.assertNotEqual(got["verdict"], "PASS")
                mutate(doc, path, saved)
        self.assertEqual(self.decide(write=False)["verdict"], "PASS")           # the control after every restore
        for bad in ("x", None, 5, [], [1], {"a": 1}):
            self.t.assets["assets"] = bad
            self.t.save()
            self.assertNotEqual(self.decide(write=False)["verdict"], "PASS")

    def test_cr8_08_a_licence_page_that_takes_the_grant_back_does_not_support_the_clause_route(self):
        clean = self.gid("music.licence")
        self.assertEqual(clean["status"], "PASS")
        for tail in ("For non-commercial use only.", "Research purposes only.", "Evaluation use only.", "No commercial use is allowed.",
                     "Personal use only."):
            page = SCORE_LICENCE + "\n" + tail
            self.t.write("rights/pages/score-licence.txt", page)
            row = self.t.assets["assets"][2]
            row["licence_evidence"]["sha256"] = sha(page.encode())
            for review in row["rights_reviews"].values():
                review["licence_sha256"] = sha(page.encode())
            self.t.save()
            gate = self.gid("music.licence")
            self.assertEqual(gate["status"], "HOLD", tail)
            self.assertIn("restricting words", " ".join(gate["open"]), tail)
        self.t.write("rights/pages/score-licence.txt", SCORE_LICENCE)
        row["licence_evidence"]["sha256"] = sha(SCORE_LICENCE.encode())
        for review in row["rights_reviews"].values():
            review["licence_sha256"] = sha(SCORE_LICENCE.encode())
        self.t.save()
        self.assertEqual(self.gid("music.licence")["status"], "PASS")
        self.row(commercial_use_clause=rg.GRANT_PASSAGES["Apache-2.0"][:40])           # a prefix of the grant is not the grant
        self.assertEqual(self.gid("music.licence")["status"], "HOLD")

    def test_cr8_09_the_free_text_scan_covers_every_string_in_a_used_row_and_a_script_decision(self):
        row = self.t.assets["assets"][2]
        for field, value in (("notes", ["not cleared"]), ("licence", "licence still pending"), ("extra_key", "NOT_CLEARANCE"),
                             ("restrictions", {"x": ["HOLD"]})):
            saved = row.get(field)
            self.row(**{field: value})
            self.assertEqual(self.music_status(), "HOLD", field)
            if saved is None:
                row.pop(field)
            else:
                row[field] = saved
            self.t.save()
        self.assertEqual(self.music_status(), "PASS")
        self.t.save()
        self.t.clearance["ownership"]["comment"] = ["status is HOLD"]
        self.t.save()
        self.assertEqual(self.gid("script.ownership")["status"], "HOLD")
        del self.t.clearance["ownership"]["comment"]
        self.t.clearance["ownership"]["note"] = "all good"
        self.t.save()
        self.assertEqual(self.gid("script.ownership")["status"], "PASS")

    def test_cr8_10_a_jsonl_file_is_never_a_registered_record(self):
        record = review_record("ownership", "script", self.script_sha())
        ref = self.put("compliance/log.jsonl", json.dumps(record) + "\n")
        self.cite("ownership", [ref])
        self.assertEqual(self.gid("script.ownership")["status"], "HOLD")
        ref = self.put("compliance/log.json", record)
        self.cite("ownership", [ref])
        self.assertEqual(self.gid("script.ownership")["status"], "PASS")

    def test_cr8_11_the_scan_folds_combining_marks_small_capitals_and_cherokee(self):
        from eav import publication_contract as pc
        for word in ("HO\u0301LD", "H\u0301OLD", "\u029c\u1d0f\u029f\u1d05", "\u13bb\u13be\u13de\u13a0", "P\u0301ENDING", "N\u0307OT_CLEARANCE"):
            self.assertTrue(pc.tripwire({"x": word}), word.encode("unicode_escape"))
        self.assertFalse(pc.tripwire({"x": "pass cleared approved"}))

    def test_cr8_12_reviewed_at_is_inside_the_calendar_and_not_in_the_future(self):
        for when in ("0001-01-01T00:00:00Z", "2025-12-31T23:59:59Z", "2026-12-18T12:00:00Z"):         # the clock is 2026-12-17T12:00
            self.cite("ownership", [self.t.review("ownership", "script", self.script_sha(), reviewed_at=when)])
            self.assertEqual(self.gid("script.ownership")["status"], "HOLD", when)
        for when in ("2026-01-01T00:00:00Z", "2026-12-17T12:04:00Z"):
            self.cite("ownership", [self.t.review("ownership", "script", self.script_sha(), reviewed_at=when)])
            self.assertEqual(self.gid("script.ownership")["status"], "PASS", when)

    def test_cr8_13_two_platforms_cannot_share_one_upload_identity(self):
        row = self.row()
        self.assertEqual(self.music_status(), "PASS")
        for e in row["content_id"]:
            e["upload_identity"] = "private-upload-youtube"
            e["evidence"] = [self.t.review("content_id_" + e["platform"], "asset", SCORE_SHA, upload_identity="private-upload-youtube",
                                           evidence=[dict(CLEAN_MUSIC_REF), dict(NOTE_REF)])]
        self.t.save()
        gate = self.gid("music.licence")
        self.assertEqual(gate["status"], "HOLD")
        self.assertIn("the same upload identity", " ".join(gate["open"]))

    def music_status(self):
        return self.gid("music.licence")["status"]

    def test_cr8_14_evidence_may_not_sit_under_media_or_be_a_hard_link(self):
        record = review_record("ownership", "script", self.script_sha())
        ref = self.put("media/rv.json", record)
        self.cite("ownership", [ref])
        self.assertEqual(self.gid("script.ownership")["status"], "HOLD")
        ref = self.put("compliance/own.json", record)
        link = Path(self.t.root, "compliance", "linked.json")
        os.link(Path(self.t.root, ref["path"]), link)
        self.cite("ownership", [{"path": "compliance/linked.json", "sha256": ref["sha256"]}])
        self.assertEqual(self.gid("script.ownership")["status"], "HOLD")
        link.unlink()
        self.cite("ownership", [ref])
        self.assertEqual(self.gid("script.ownership")["status"], "PASS")

    def test_cr8_15_wrong_types_in_the_gate_layer_fields_hold(self):
        for field, value in (("by", ["x"]), ("by", 5), ("at", None), ("at", 12), ("evidence", "x"), ("open", "x")):
            saved = self.t.clearance["factual_verification"][field]
            self.t.clearance["factual_verification"][field] = value
            self.t.save()
            self.assertNotEqual(self.gid("script.facts")["status"], "PASS", (field, value))
            self.t.clearance["factual_verification"][field] = saved
        self.t.save()
        self.assertEqual(self.gid("script.facts")["status"], "PASS")


# ------------------------------------------------------------------------------------------------ CR9 (rules 9)
class CR9Tests(Base):
    """Rules 9, one known-answer test per finding of adversarial review 9: each fails at rules 8 and passes here."""

    def script_sha(self):
        return sha(SCRIPT_BYTES)

    def put(self, rel, body):
        data = body if isinstance(body, bytes) else (body if isinstance(body, str) else json.dumps(body)).encode()
        target = Path(self.t.root, rel)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        return {"path": rel, "sha256": sha(data)}

    def gid(self, gid):
        return self.gate(self.decide(write=False), gid)

    def cite(self, name, evidence):
        self.t.clearance[name]["evidence"] = evidence
        self.t.save()

    def row(self, index=2, **more):
        r = self.t.assets["assets"][index]
        r.update(more)
        self.t.save()
        return r

    def own(self, text):
        return self.t.review("ownership", "script", self.script_sha(), evidence=[text])

    # --- CR9-01 and CR9-02: the hedge scan -------------------------------------------------------------------------------
    def test_cr9_01_hedged_cited_prose_and_cited_json_hold_under_a_registered_pass(self):
        for body in ("Awaiting counsel sign-off; subject to licence confirmation.", "Expected to clear once the licensor replies."):
            self.cite("ownership", [self.own(self.put("compliance/ev.txt", body))])
            self.assertEqual(self.gid("script.ownership")["status"], "HOLD", body)
        for doc in ({"note": "Awaiting counsel sign-off"}, {"a": {"b": ["likely cleared"]}}, {"summary": "TBA"}):
            self.cite("ownership", [self.own(self.put("compliance/ev.json", dict(doc, schema="eav.some-note/1")))])
            self.assertEqual(self.gid("script.ownership")["status"], "HOLD", doc)
        self.cite("ownership", [self.own(self.put("compliance/ev.txt", "Read the script against the sources; every claim traced."))])
        self.assertEqual(self.gid("script.ownership")["status"], "PASS")                  # the control
        self.cite("ownership", [self.own(self.put("compliance/ev.json", {"schema": "eav.some-note/1", "summary": "Every claim traced."}))])
        self.assertEqual(self.gid("script.ownership")["status"], "PASS")

    def test_cr9_02_each_ordinary_qualifier_in_a_basis_holds(self):
        from tests.test_publication_contract import CR9HedgeTests
        for basis in CR9HedgeTests.HEDGED:
            with self.subTest(basis):
                self.cite("ownership", [self.t.review("ownership", "script", self.script_sha(), basis=basis)])
                self.assertEqual(self.gid("script.ownership")["status"], "HOLD", basis)
        for basis in CR9HedgeTests.HONEST:
            with self.subTest(basis):
                self.cite("ownership", [self.t.review("ownership", "script", self.script_sha(), basis=basis)])
                self.assertEqual(self.gid("script.ownership")["status"], "PASS", basis)

    # --- CR9-03: text under path-like keys --------------------------------------------------------------------------------
    def test_cr9_03_text_under_a_path_like_key_is_scanned_unless_it_really_is_a_path_url_or_hash(self):
        for key in ("key", "file", "url", "path", "source_url", "sha256"):
            for text in ("HOLD: rights not cleared", "FAIL", "NOT_ESTABLISHED", "HOLD - licensor has not replied"):
                with self.subTest(key=key, text=text):
                    self.row(notes={key: text})
                    self.assertEqual(self.music_status(), "HOLD", (key, text))
        self.row(restrictions={"sha256": "NOT CLEARED"})
        self.assertEqual(self.music_status(), "HOLD")
        self.row(restrictions="none stated in the licence as read", notes={"path": "rights/review.md", "file": "rights/review.md",
                 "url": "https://example.org/x", "source_url": "https://example.org/x", "sha256": "a" * 64, "key": "media/sha256/ab/x.bin"})
        self.assertEqual(self.music_status(), "PASS")                                      # real paths, URLs and hashes are skipped
        self.t.clearance["ownership"]["key"] = "HOLD: not decided"
        self.t.save()
        self.assertEqual(self.gid("script.ownership")["status"], "HOLD")
        view = rg._scan_view({"file": "FAIL: x", "path": "a/b.json", "sha256": "f" * 64, "url": "https://x.org/a", "key": "k y"})
        self.assertEqual(sorted(view), ["file", "key"])

    def music_status(self):
        return self.gid("music.licence")["status"]

    # --- CR9-04: disclosure, narration top level, the platform label ------------------------------------------------------
    def test_cr9_04_the_disclosure_record_and_the_narration_top_level_are_scanned(self):
        for field, value in (("notes", "HOLD: the label is not checked"), ("synthetic_or_altered_picture", "NOT_ESTABLISHED"),
                             ("extra", ["PENDING"]), ("platform_label", {"required": False, "note": "FAIL"})):
            saved = self.t.disclosure.get(field)
            self.t.disclosure[field] = value
            self.t.save()
            self.assertEqual(self.gid("disclosure.attribution")["status"], "HOLD", field)
            if saved is None:
                del self.t.disclosure[field]
            else:
                self.t.disclosure[field] = saved
        self.t.save()
        self.assertEqual(self.gid("disclosure.attribution")["status"], "PASS")
        for field, value in (("notes", "HOLD: not heard"), ("generator", {"model": "unknown"}), ("script_note", "NOT_ESTABLISHED")):
            self.t.narration[field] = value
            self.t.save()
            self.assertEqual(self.gid("narration.verification")["status"], "HOLD", field)
            del self.t.narration[field]
        self.t.save()
        self.assertEqual(self.gid("narration.verification")["status"], "PASS")

    def test_cr9_04_a_required_platform_label_needs_a_page_that_is_a_file_on_record(self):
        label = self.t.disclosure["platform_label"]
        for page in (None, "", "  ", 0, True, 5, ["rights/pages/nasa.html"], {"path": "x"}, "rights/pages/absent.html",
                     "../outside.html", "@repo/contracts/publication-policy.json"):
            with self.subTest(page=page):
                label["page"] = page
                self.t.save()
                gate = self.gid("disclosure.attribution")
                self.assertEqual(gate["status"], "HOLD", page)
                self.assertIn("platform_label.page", " ".join(gate["open"]))
        label.pop("page")
        self.t.save()
        self.assertEqual(self.gid("disclosure.attribution")["status"], "HOLD")
        self.put("media/label.html", "page under media")
        label["page"] = "media/label.html"
        self.t.save()
        self.assertEqual(self.gid("disclosure.attribution")["status"], "HOLD")
        other = Path(self.t.root, "rights/pages/label-link.html")
        os.link(Path(self.t.root, "rights/pages/nasa.html"), other)
        label["page"] = "rights/pages/label-link.html"
        self.t.save()
        self.assertEqual(self.gid("disclosure.attribution")["status"], "HOLD")           # a hard link
        other.unlink()
        Path(self.t.root, "rights/pages/label-sym.html").symlink_to(Path(self.t.root, "rights/pages/nasa.html"))
        label["page"] = "rights/pages/label-sym.html"
        self.t.save()
        self.assertEqual(self.gid("disclosure.attribution")["status"], "HOLD")           # a symbolic link
        label.update(page="rights/pages/nasa.html")
        self.t.save()
        self.assertEqual(self.gid("disclosure.attribution")["status"], "PASS")
        label.pop("page")
        label["required"] = False
        self.t.save()
        self.assertEqual(self.gid("disclosure.attribution")["status"], "PASS")           # no label required, no page needed

    # --- CR9-05: attestation ----------------------------------------------------------------------------------------------
    def rebind(self, index, data):
        """Give a row other bytes (held in rights/own.bin) with the rights record bound to them; return the row."""
        self.put("rights/own.bin", data)
        row = self.t.assets["assets"][index]
        row["sha256"] = sha(data)
        row["rights_review_evidence"] = [self.t.review("asset_rights", "asset", row["sha256"])]
        return row

    def test_cr9_05_a_manifest_entry_attests_only_a_file_that_exists_and_hashes_to_it(self):
        row = self.rebind(0, b"held bytes")
        self.t.save()
        gate = self.gid("assets.rights")
        self.assertEqual(gate["status"], "HOLD")
        self.assertIn("not attested", " ".join(gate["open"]))
        self.put("rights/.media.json", {"files": {"own.bin": {"sha256": row["sha256"], "bytes": 10}}})
        self.assertEqual(self.gid("assets.rights")["status"], "PASS")                      # the file exists and hashes to it
        self.put("rights/.media.json", {"files": {"absent.bin": {"sha256": row["sha256"], "bytes": 10}}})
        self.assertEqual(self.gid("assets.rights")["status"], "HOLD")                      # the named file is not there
        self.put("rights/.media.json", {"files": {"own.bin": {"sha256": "c" * 64, "bytes": 10}}})
        self.assertEqual(self.gid("assets.rights")["status"], "HOLD")                      # the entry names other bytes
        self.put("rights/.media.json", {"files": {"own.bin": {"sha256": row["sha256"], "bytes": 10}}})
        row["file"] = "rights/absent.bin"                                                  # the row's own file attests only if it hashes
        self.t.save()
        self.assertEqual(self.gid("assets.rights")["status"], "PASS")                      # the manifest still attests
        Path(self.t.root, "rights/.media.json").unlink()
        self.t.save()
        self.assertEqual(self.gid("assets.rights")["status"], "HOLD")
        row["file"] = "rights/own.bin"
        self.t.save()
        self.assertEqual(self.gid("assets.rights")["status"], "PASS")
        row["file"] = {"path": "rights/own.bin", "sha256": row["sha256"]}
        self.t.save()
        self.assertEqual(self.gid("assets.rights")["status"], "PASS")

    def test_cr9_05_a_store_manifest_entry_for_bytes_not_held_is_hash_only_and_holds(self):
        row = self.rebind(0, b"bytes only the store holds")
        Path(self.t.root, "rights/own.bin").unlink()
        entry = {"sha256": row["sha256"], "bytes": 26, "key": "media/sha256/" + row["sha256"][:2] + "/" + row["sha256"] + ".bin"}
        self.put("rights/.media.json", {"schema": "eav.media-manifest/1", "files": {"own.bin": entry}})
        self.t.save()
        doc = self.decide(write=False)
        gate = self.gate(doc, "assets.rights")
        self.assertEqual(gate["status"], "HOLD")
        self.assertIn("hash-only", " ".join(gate["open"]))
        self.assertTrue(any(row["sha256"] in str(x) for x in doc["hash_only_evidence"]), doc["hash_only_evidence"])
        self.put("rights/.media.json", {"files": {"own.bin": {"sha256": row["sha256"], "bytes": 26}}})     # not the store's schema
        doc = self.decide(write=False)
        self.assertIn("not attested", " ".join(self.gate(doc, "assets.rights")["open"]))
        self.assertFalse(any(row["sha256"] in str(x) for x in doc["hash_only_evidence"]))

    def test_cr9_05_a_manifest_under_media_is_read_only_as_the_store_manifest(self):
        row = self.rebind(0, b"held bytes")
        self.put("media/own.bin", b"held bytes")
        self.t.save()
        self.put("media/.media.json", {"files": {"own.bin": {"sha256": row["sha256"], "bytes": 10}}})        # free evidence: ignored
        self.assertEqual(self.gid("assets.rights")["status"], "HOLD")
        entry = {"sha256": row["sha256"], "bytes": 10, "key": "media/sha256/" + row["sha256"][:2] + "/" + row["sha256"] + ".bin"}
        self.put("media/.media.json", {"schema": "eav.media-manifest/1", "files": {"own.bin": entry}})       # the store's own
        self.assertEqual(self.gid("assets.rights")["status"], "PASS")

    def test_cr9_05_one_sha256_claimed_by_different_assets_holds(self):
        shared = self.t.assets["assets"][1]["sha256"]
        self.row(0, sha256=shared, rights_review_evidence=[self.t.review("asset_rights", "asset", shared)])
        gate = self.gid("assets.rights")
        self.assertEqual(gate["status"], "HOLD")
        self.assertIn("claimed by different assets", " ".join(gate["open"]))
        self.assertIn("claimed by different assets", " ".join(self.gid("voice.licence")["open"]))
        self.t.assets["assets"][0]["same_asset_as"] = "narrator"        # CR10-01: rows of different kinds are not one asset
        self.t.save()
        self.assertIn("same_asset_as is not accepted", " ".join(self.gid("assets.rights")["open"]))

    # --- CR9-06: other sentences of the licence page ----------------------------------------------------------------------
    def test_cr9_06_a_page_with_another_restricting_sentence_does_not_support_the_clause_route(self):
        for tail in ("Commercial use of the model outputs is prohibited.", "The outputs may not be used commercially.",
                     "CC BY-NC 4.0 applies to the model weights.", "Editorial use only.", "Outputs must not be resold.",
                     "Resale of outputs is forbidden."):
            with self.subTest(tail):
                self.assertIsNone(rg.RESTRICTING.search(tail), tail)           # the older word list does not see it
                page = SCORE_LICENCE + "\n" + tail
                self.t.write("rights/pages/score-licence.txt", page)
                row = self.t.assets["assets"][2]
                row["licence_evidence"]["sha256"] = sha(page.encode())
                for review in row["rights_reviews"].values():
                    review["licence_sha256"] = sha(page.encode())
                self.t.save()
                gate = self.gid("music.licence")
                self.assertEqual(gate["status"], "HOLD", tail)
                self.assertIn("another sentence of the licence page", " ".join(gate["open"]), tail)
        page = SCORE_LICENCE + "\nThis page is a copy of the licence as published.\n"          # the control: a clean grant
        self.t.write("rights/pages/score-licence.txt", page)
        row["licence_evidence"]["sha256"] = sha(page.encode())
        for review in row["rights_reviews"].values():
            review["licence_sha256"] = sha(page.encode())
        self.t.save()
        self.assertEqual(self.gid("music.licence")["status"], "PASS")

    # --- CR9-07: the Content ID master binding --------------------------------------------------------------------------
    def test_cr9_07_a_content_id_record_for_another_master_holds_even_when_the_entry_names_the_right_one(self):
        row = self.row()
        self.assertEqual(self.music_status(), "PASS")
        for e in row["content_id"]:
            e["evidence"] = [self.t.review("content_id_" + e["platform"], "asset", SCORE_SHA, master_sha256="f" * 64,
                                           evidence=[dict(CLEAN_MUSIC_REF), dict(NOTE_REF)])]
        self.t.save()
        gate = self.gid("music.licence")
        self.assertEqual(gate["status"], "HOLD")
        self.assertIn("names another master_sha256", " ".join(gate["open"]))

    # --- CR9-08: types -----------------------------------------------------------------------------------------------------
    def test_cr9_08_an_empty_container_or_any_wrong_type_is_a_type_error_not_no_credit(self):
        for field, bad in (("attribution", {}), ("attribution", []), ("attribution", 0), ("attribution", 5), ("attribution", ["x"]),
                           ("attribution", False), ("used_in", 5), ("used_in", []), ("used_in", [1]), ("used_in", {}), ("used_in", None),
                           ("source_url", 5), ("source_url", ""), ("source_url", "not a url"), ("source_url", ["https://example.org"]),
                           ("source_url", None), ("source_url", "ftp://example.org/x")):
            with self.subTest(field=field, value=bad):
                row = self.row(0)
                saved = row[field]
                row[field] = bad
                self.t.save()
                gate = self.gid("assets.rights")
                self.assertEqual(gate["status"], "HOLD", (field, bad))
                self.assertIn("type error", " ".join(gate["open"]), (field, bad))
                row[field] = saved
        self.t.save()
        self.assertEqual(self.gid("assets.rights")["status"], "PASS")
        for bad in ("x", [1], {}, {"a": ["b"]}, 0, None and 1):
            with self.subTest(on_screen_credits=bad):
                self.t.disclosure["on_screen_credits"] = bad
                self.t.save()
                gate = self.gid("disclosure.attribution")
                self.assertEqual(gate["status"], "HOLD", bad)
        self.t.disclosure["on_screen_credits"] = ["a credit line"]
        self.t.save()
        self.assertEqual(self.gid("disclosure.attribution")["status"], "PASS")

    def test_cr9_09_malformed_values_in_the_new_fields_never_raise_and_never_pass(self):
        cases = [("disclosure", ("on_screen_credits",), {"a": 1}), ("disclosure", ("on_screen_credits",), [[]]),
                 ("disclosure", ("platform_label", "page"), {"x": 1}), ("disclosure", ("platform_label", "page"), "\x00"),
                 ("disclosure", ("notes",), {"key": {"file": ["HOLD"]}}), ("assets", ("assets", 0, "attribution"), {"a": 1}),
                 ("assets", ("assets", 0, "used_in"), {"a": 1}), ("assets", ("assets", 0, "source_url"), 1e999),
                 ("assets", ("assets", 0, "file"), {"path": ["x"]}), ("assets", ("assets", 0, "file"), 7),
                 ("assets", ("assets", 0, "same_asset_as"), {"a": 1}), ("narration", ("notes",), {"path": [1]})]
        harmless = (("assets", "file"), ("assets", "same_asset_as"), ("narration", "notes"))          # unread extra keys: they must not raise, and need not hold
        for doc, path, value in cases:
            with self.subTest((doc, path, str(value))):
                node = getattr(self.t, doc)
                for key in path[:-1]:
                    node = node[key]
                saved = deepcopy(node.get(path[-1])) if isinstance(node, dict) else node[path[-1]]
                node[path[-1]] = value
                self.t.save()
                got = self.decide(write=False)                                             # must not raise
                if (doc, path[-1]) not in harmless:
                    self.assertNotEqual(got["verdict"], "PASS")
                if saved is None:
                    del node[path[-1]]
                else:
                    node[path[-1]] = saved
                self.t.save()
        self.assertEqual(self.decide(write=False)["verdict"], "PASS")

    def test_cr9_10_the_rules_number_is_nine(self):
        self.assertEqual(rg.RULES, 14)
        self.assertEqual(self.decide(write=False)["tool"]["rules"], 14)


# ----------------------------------------------------------------------------------------------- CR10 (rules 10)
def canonical_apache_text():
    """The canonical Apache-2.0 text, found in an installed distribution's licence file whose normalised hash is the one the
    gate binds (the repository holds no copy of it). None when no installed file matches."""
    import hashlib
    import sys
    from eav import publication_contract as pc
    want = {digest for _, digest in rg.APACHE_2_0}
    for base in sys.path:
        folder = Path(base)
        if not folder.is_dir():
            continue
        for found in list(folder.glob("*.dist-info/licenses/LICENSE*"))[:400] + list(folder.glob("*.dist-info/LICENSE*"))[:400]:
            try:
                text = found.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            if hashlib.sha256(pc.flat(text).encode("utf-8")).hexdigest() in want:
                return text
    return None


class CR10Tests(Base):
    """Rules 10, one known-answer test per finding of adversarial review 10 and an adversarial twin for each exemption."""

    def script_sha(self):
        return sha(SCRIPT_BYTES)

    def put(self, rel, body):
        data = body if isinstance(body, bytes) else (body if isinstance(body, str) else json.dumps(body)).encode()
        target = Path(self.t.root, rel)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        return {"path": rel, "sha256": sha(data)}

    def gid(self, gid):
        return self.gate(self.decide(write=False), gid)

    def cite(self, name, evidence):
        self.t.clearance[name]["evidence"] = evidence
        self.t.save()

    def own(self, **over):
        self.cite("ownership", [self.t.review("ownership", "script", self.script_sha(), **over)])
        return self.gid("script.ownership")

    def row(self, index=2, **more):
        r = self.t.assets["assets"][index]
        r.update(more)
        self.t.save()
        return r

    def music(self):
        return self.gid("music.licence")

    def text(self, gate):
        return " ".join(gate["open"])

    # --- CR10-02: structure instead of words -------------------------------------------------------------------------------
    def test_cr10_02_a_record_with_conditions_holds_and_names_each(self):
        self.assertEqual(self.own()["status"], "PASS")
        for conditions in (["Counsel must confirm the chain of title"], ["a", "b"], "none", None, {"a": 1}, [""], ["resolved"]):
            with self.subTest(conditions=conditions):
                gate = self.own(conditions=conditions)
                self.assertEqual(gate["status"], "HOLD", conditions)
        gate = self.own(conditions=["Counsel must confirm the chain of title", "Second condition"])
        self.assertIn("Counsel must confirm the chain of title", self.text(gate))
        self.assertIn("Second condition", self.text(gate))

    def test_cr10_02_a_record_without_the_new_fields_or_with_another_key_holds(self):
        for key in ("conditions", "scope", "quotations"):
            with self.subTest(missing=key):
                body = json.loads(json.dumps(__import__("tests.test_releasegate", fromlist=["x"]).review_record(
                    "ownership", "script", self.script_sha())))
                del body[key]
                self.cite("ownership", [self.put("compliance/rv-own-x.json", body)])
                gate = self.gid("script.ownership")
                self.assertEqual(gate["status"], "HOLD", key)
                self.assertIn("lacks " + key, self.text(gate))
        for extra in ({"restrictions": "none"}, {"cleared_for": ["IN"]}, {"note": "fine"}):
            with self.subTest(extra=extra):
                self.assertEqual(self.own(**extra)["status"], "HOLD")
        self.assertIn("unknown key", self.text(self.own(restrictions="none")))

    def test_cr10_02_scope_must_be_well_formed_and_cover_what_the_decision_needs(self):
        every = sorted(__import__("eav.publication_contract", fromlist=["x"]).USES)
        for scope in ({"territories": ["IN"], "uses": every},                          # narrower than worldwide
                      {"territories": ["IN", "US", "GB", "SG", "PH", "TH"], "uses": every},   # the website whitelist is not worldwide
                      {"territories": "worldwide", "uses": ["monetised"]},                    # misses commercial
                      {"territories": "worldwide", "uses": []}, {"territories": [], "uses": every},
                      {"territories": "worldwide", "uses": ["commercial", "commercial"]},    # not distinct
                      {"territories": "worldwide", "uses": ["monetised", "commercial"]},     # not sorted
                      {"territories": "worldwide", "uses": ["commercial", "teaching"]},      # not in the closed set
                      {"territories": ["US", "IN"], "uses": every}, {"territories": ["in"], "uses": every},
                      {"territories": "World", "uses": every}, {"territories": "worldwide"},
                      {"territories": "worldwide", "uses": every, "extra": 1}, "worldwide", None, [], 5):
            with self.subTest(scope=scope):
                gate = self.own(scope=scope)
                self.assertEqual(gate["status"], "HOLD", scope)
                self.assertIn("scope", self.text(gate))
        for scope in ({"territories": "worldwide", "uses": ["commercial"]},                  # exactly what a script item needs
                      {"territories": "worldwide", "uses": every}):                          # a wider scope passes
            self.assertEqual(self.own(scope=scope)["status"], "PASS", scope)

    def test_cr10_02_an_asset_rights_record_must_cover_redistribution_and_synchronisation_for_music(self):
        sha_score = self.t.assets["assets"][2]["sha256"]

        def with_scope(scope):
            self.row(rights_review_evidence=[self.t.review("asset_rights", "asset", sha_score, scope=scope)])
            return self.music()
        gate = with_scope({"territories": "worldwide", "uses": ["commercial"]})
        self.assertEqual(gate["status"], "HOLD")
        self.assertIn("missing redistribution, synchronisation", self.text(gate))
        gate = with_scope({"territories": "worldwide", "uses": ["commercial", "redistribution"]})
        self.assertIn("missing synchronisation", self.text(gate))
        self.assertEqual(with_scope({"territories": "worldwide", "uses": ["commercial", "redistribution", "synchronisation"]})["status"], "PASS")

    def test_cr10_02_needed_scope_follows_the_destinations_and_the_item(self):
        from eav import publication_contract as pc
        reader = rg._Reader(self.t.root, self.t.repo)
        self.assertEqual(pc.needed_scope(reader, {"decision": "ownership"}), ("worldwide", ["commercial"]))
        pc.note_distribution(reader, [{"scope": "RESTRICTED", "territories": ["IN", "US"]}])
        self.assertEqual(pc.needed_scope(reader, {"decision": "ownership"}), (["IN", "US"], ["commercial"]))
        pc.note_distribution(reader, [{"scope": "RESTRICTED", "territories": ["IN"]}, {"scope": "WORLDWIDE", "territories": []}])
        self.assertEqual(pc.needed_scope(reader, {"decision": "ownership"})[0], "worldwide")
        pc.note_distribution(reader, [])
        self.assertEqual(pc.needed_scope(reader, {"decision": "ownership"})[0], "worldwide")
        self.assertEqual(pc.needed_scope(reader, {"decision": "monetisation"})[1], ["commercial", "monetised"])
        pc.note_asset_kinds(reader, [{"id": "a", "kind": "book", "sha256": "1" * 64}, {"id": "b", "kind": "sound"}])
        self.assertEqual(pc.needed_scope(reader, {"decision": "asset_rights", "asset": "a"})[1],
                         ["commercial", "derivative", "redistribution"])
        self.assertEqual(pc.needed_scope(reader, {"decision": "third_party_risk", "asset": "b"})[1],
                         ["commercial", "redistribution", "synchronisation"])
        pc.note_distribution(reader, [{"scope": "RESTRICTED", "territories": ["IN", "US"]}])
        self.assertEqual(pc.scope_refusals({"territories": ["IN", "US"], "uses": ["commercial"]}, (["IN", "US"], ["commercial"])), [])
        self.assertEqual(pc.scope_refusals({"territories": ["GB", "IN", "US"], "uses": ["commercial"]}, (["IN", "US"], ["commercial"])), [])
        self.assertTrue(pc.scope_refusals({"territories": ["IN"], "uses": ["commercial"]}, (["IN", "US"], ["commercial"])))
        self.assertTrue(pc.scope_refusals({"territories": ["IN", "US"], "uses": ["commercial"]}, ("worldwide", ["commercial"])))

    def test_cr10_02_the_word_lists_are_unchanged(self):
        from eav import publication_contract as pc
        self.assertEqual(len(pc.NEGATIVE_PREFIXES), 20)
        self.assertEqual(len(pc.HEDGES), 24)          # RC11-04: the bare word "due" is not on the list; its phrases are HEDGE_DUE_PHRASES
        self.assertEqual(len(pc.HEDGE_STEMS), 16)

    # --- CR10-01: same_asset_as and duplicate ids --------------------------------------------------------------------------
    def twin_row(self, ident="day-map-copy", **more):
        base = self.t.assets["assets"][0]
        row = self.t.asset(ident, "data", sha256=base["sha256"], same_asset_as=base["id"], source_url=base["source_url"],
                           licence_evidence=dict(base["licence_evidence"]), attribution=base["attribution"])
        row.update(more)
        self.t.assets["assets"].append(row)
        self.t.save()
        return row

    def test_cr10_01_a_twin_of_the_same_kind_source_and_licence_passes(self):
        self.twin_row()
        self.assertEqual(self.gid("assets.rights")["status"], "PASS", self.gid("assets.rights")["open"])

    def test_cr10_01_a_twin_of_another_kind_source_licence_or_a_twin_of_a_twin_holds(self):
        base = self.t.assets["assets"][0]
        for name, over in (("kind", {"kind": "image"}), ("source", {"source_url": "https://example.org/other"}),
                           ("licence", {"licence_evidence": {"path": "rights/pages/nasa.html", "sha256": sha(b"licence page"), "x": 1}})):
            with self.subTest(name):
                self.t.assets["assets"] = [r for r in self.t.assets["assets"] if r["id"] != "day-map-copy"]
                self.twin_row(**over)
                gate = self.gid("assets.rights")
                self.assertEqual(gate["status"], "HOLD", name)
                self.assertIn("same_asset_as is not accepted", self.text(gate))
        self.t.assets["assets"] = [r for r in self.t.assets["assets"] if r["id"] != "day-map-copy"]
        self.twin_row("copy-1")
        self.twin_row("copy-2", same_asset_as="copy-1")
        gate = self.gid("assets.rights")
        self.assertEqual(gate["status"], "HOLD")
        self.assertIn("is itself a twin", self.text(gate))
        self.t.assets["assets"] = [r for r in self.t.assets["assets"] if r["id"] not in ("copy-1", "copy-2")]
        self.twin_row("copy-3", same_asset_as="no-such-row")
        self.assertIn("does not exist exactly once", self.text(self.gid("assets.rights")))
        self.t.assets["assets"] = [r for r in self.t.assets["assets"] if r["id"] != "copy-3"]
        self.twin_row("copy-4", same_asset_as="copy-4")
        self.assertIn("names no other row", self.text(self.gid("assets.rights")))

    def test_cr10_01_a_duplicated_row_id_holds_both_rows(self):
        copy = deepcopy(self.t.assets["assets"][0])
        copy["same_asset_as"] = "day-map"
        self.t.assets["assets"].append(copy)
        self.t.save()
        gate = self.gid("assets.rights")
        self.assertEqual(gate["status"], "HOLD")
        self.assertIn("day-map: the id is used by more than one asset row", self.text(gate))
        self.assertIn("names no other row", self.text(gate))

    # --- CR10-03: path-like values -----------------------------------------------------------------------------------------
    def test_cr10_03_a_negative_word_shaped_as_a_path_or_url_holds_except_draft(self):
        for key, value in (("path", "rights/NOT_CLEARED/do-not-publish"), ("file", "HOLD.txt"),
                           ("url", "https://licensor.example/terms?status=FAIL-non-commercial"),
                           ("source_url", "https://hold.example/not-cleared"), ("key", "rights-pending/counsel"),
                           ("path", "rights/unresolved/x.md"),
                           ("path", "REJECTED-licence.pdf")):
            with self.subTest(key=key, value=value):
                self.row(notes={key: value})
                self.assertEqual(self.music()["status"], "HOLD", (key, value))
        for key, value in (("path", "rights/draft/notes.md"), ("file", "script-draft.md"), ("url", "https://example.org/draft/a")):
            with self.subTest(draft=value):
                self.row(notes={key: value})
                self.assertEqual(self.music()["status"], "PASS", value)
        view = rg._scan_view({"path": "a/b-FAIL.json", "file": "a/draft.json", "sha256": "f" * 64})
        self.assertEqual(sorted(view), ["path"])

    # --- CR10-04: the clause route -----------------------------------------------------------------------------------------
    def licence(self, tail="", clause=None, middle=""):
        """Rewrite the licence page of the music row (clause, then `tail`), rebinding its hash everywhere; return the row."""
        page = "Licence as read.\n" + (middle or "") + __import__("tests.test_releasegate", fromlist=["x"]).CLAUSE + "\nEnd." + tail
        self.t.write("rights/pages/score-licence.txt", page)
        row = self.t.assets["assets"][2]
        row["licence_evidence"]["sha256"] = sha(page.encode())
        for review in row["rights_reviews"].values():
            review["licence_sha256"] = sha(page.encode())
        self.t.save()
        return row

    def test_cr10_04_markup_entities_and_soft_hyphens_do_not_hide_a_restriction(self):
        self.assertEqual(self.licence("\nThe weights are not for commercial use.").get("id"), "score")
        self.assertEqual(self.music()["status"], "HOLD")                 # r0: the plain control already holds
        for name, tail in (("r2 markup", " Use is com<b></b>mercial only with a fee; resale is pro<b></b>hibited."),
                           ("r2b markup", " The weights are non<i>-</i>commercial."),
                           ("r3 entities", " The weights are non&#45;commercial."),
                           ("r3b entities", " Outputs may&nbsp;not be used commercially."),
                           ("r4 soft hyphen", " Outputs are pro\u00adhibited from sale and non\u00adcommercial."),
                           ("r4b zero width", " The weights are non\u200bcommercial.")):
            with self.subTest(name):
                self.licence(tail)
                self.assertEqual(self.music()["status"], "HOLD", name)
        self.licence("\nThis page is a copy of the licence as published.")
        self.assertEqual(self.music()["status"], "PASS")                  # the control

    def test_cr10_04_a_restriction_in_a_second_cited_file_holds(self):
        row = self.licence()
        self.assertEqual(self.music()["status"], "PASS")
        card = self.put("rights/pages/model-card.txt",
                        "Model card. The weights are CC BY-NC and outputs may not be used commercially.")
        row["rights_reviews"]["third_party_risk"]["evidence"].append(card)          # cited directly by a review
        self.t.save()
        gate = self.music()
        self.assertEqual(gate["status"], "HOLD")
        self.assertIn("model-card.txt", self.text(gate))
        row["rights_reviews"]["third_party_risk"]["evidence"].pop()
        inner = self.t.review("third_party_risk", "asset", row["sha256"], evidence=[dict(NOTE_REF), card])   # or inside its record
        row["rights_reviews"]["third_party_risk"]["evidence"] = [inner, "rights/review.md"]
        self.t.save()
        self.assertIn("model-card.txt", self.text(self.music()))
        calm = self.put("rights/pages/model-card.txt", "Model card. Trained on licensed audio; weights as published.")
        inner = self.t.review("third_party_risk", "asset", row["sha256"], evidence=[dict(NOTE_REF), calm])
        row["rights_reviews"]["third_party_risk"]["evidence"] = [inner, "rights/review.md"]
        self.t.save()
        self.assertEqual(self.music()["status"], "PASS")                  # a cited file that restricts nothing is fine

    def test_cr10_04_a_restriction_that_continues_the_grants_own_sentence_holds(self):
        grant = rg.GRANT_PASSAGES["Apache-2.0"]
        page = "Licence as read.\n" + grant + " except that monetised use is barred.\nEnd."
        self.t.write("rights/pages/score-licence.txt", page)
        row = self.t.assets["assets"][2]
        row["licence_evidence"]["sha256"] = sha(page.encode())
        for review in row["rights_reviews"].values():
            review["licence_sha256"] = sha(page.encode())
        row["commercial_use_clause"] = grant
        row["rights_reviews"]["commercial_authorization"]["clause_sha256"] = rg.clause_sha256(grant)
        self.t.save()
        gate = self.music()
        self.assertEqual(gate["status"], "HOLD")
        self.assertIn("stops inside a sentence", self.text(gate))
        full = grant + " except that monetised use is barred."
        row["commercial_use_clause"] = full                                # quoting the whole sentence shows the limit
        row["rights_reviews"]["commercial_authorization"]["clause_sha256"] = rg.clause_sha256(full)
        self.t.save()
        self.assertNotIn("stops inside a sentence", self.text(self.music()))

    def test_cr10_04_wording_outside_the_lists_is_a_declared_limit_that_a_person_must_read(self):
        self.licence("\nOnly for study and teaching; any sale of outputs is barred.")                 # r5
        self.assertEqual(self.music()["status"], "PASS")               # no word list sees this; the page is in person_must_read
        doc = self.decide(write=False)
        rows = [e for e in doc["person_must_read"] if e["kind"] == "clause_route_row"]
        self.assertEqual([e["id"] for e in rows], ["score"])
        self.assertIn("rights/pages/score-licence.txt", rows[0]["files"])

    # --- CR10-05: the platform-label page ----------------------------------------------------------------------------------
    def test_cr10_05_the_label_page_is_a_non_empty_text_that_is_not_the_master_or_media(self):
        label = self.t.disclosure["platform_label"]
        for name, page, body in (("l3 empty", "rights/pages/label-empty.html", ""), ("blank", "rights/pages/label-blank.html", " \n\t "),
                                 ("l4 master", "film/master.mp4", None), ("media", "media/label.txt", "label applied"),
                                 ("binary", "rights/pages/label-bin.html", b"\xff\xfe\x00\x01"),
                                 ("l2 negative", "rights/pages/label-neg.html", "HOLD: the label was NOT applied")):
            with self.subTest(name):
                if body is not None:
                    self.put(page, body)
                label["page"] = page
                self.t.save()
                gate = self.gid("disclosure.attribution")
                self.assertEqual(gate["status"], "HOLD", name)
        self.put("rights/pages/label-ok.html", "Altered or synthetic content is switched on for this upload.")
        label["page"] = "rights/pages/label-ok.html"
        self.t.save()
        self.assertEqual(self.gid("disclosure.attribution")["status"], "PASS")
        # l1: "NOT applied" in plain words is beyond any word list: it passes and is listed for a person to read
        self.put("rights/pages/label-ok.html", "The label was NOT applied.")
        self.assertEqual(self.gid("disclosure.attribution")["status"], "PASS")
        self.assertIn("platform_label_page", [e["kind"] for e in self.decide(write=False)["person_must_read"]])

    # --- CR10-06: the canonical Apache-2.0 text ----------------------------------------------------------------------------
    def test_cr10_06_the_canonical_apache_text_is_exempt_and_a_lookalike_is_not(self):
        canonical = canonical_apache_text()
        if canonical is None:
            self.skipTest("no installed distribution carries the canonical Apache-2.0 text")
        self.assertEqual(len(rg.APACHE_2_0), 2)
        clause = "Subject to the terms and conditions of this License, each Contributor " + rg.GRANT_PASSAGES["Apache-2.0"] + " in Source or Object form."
        for name, page, want in (("canonical, then the grant quoted", canonical + "\n\n" + clause + "\nEnd.", "PASS"),
                                 ("canonical with extra text outside it", "Preface.\n" + canonical + "\nThanks.\n" + clause + "\nEnd.", "PASS"),
                                 ("canonical, then a restriction outside it", canonical + "\n" + clause + "\nOutputs are non-commercial.", "HOLD"),
                                 ("a word changed in the canonical text", canonical.replace("Licensor", "Licensors", 3) + "\n" + clause + "\nEnd.", "HOLD"),
                                 ("one sentence dropped", canonical.replace("Unless required by applicable law", "Unless", 1) + "\n" + clause + "\nEnd.", "HOLD"),
                                 ("the grant alone (no canonical text)", clause + "\nEnd.", "PASS")):
            with self.subTest(name):
                self.t.write("rights/pages/score-licence.txt", page)
                row = self.t.assets["assets"][2]
                row["licence_evidence"]["sha256"] = sha(page.encode())
                for review in row["rights_reviews"].values():
                    review["licence_sha256"] = sha(page.encode())
                row["commercial_use_clause"] = clause
                row["rights_reviews"]["commercial_authorization"]["clause_sha256"] = rg.clause_sha256(clause)
                self.t.save()
                self.assertEqual(self.music()["status"], want, name)

    # --- CR10-08: honest text ----------------------------------------------------------------------------------------------
    def capture(self, rel, text, **ledger):
        """RC11-06: a properly bound capture: the file under the title plus an asset row whose source_url and
        licence_evidence {path, sha256, fetched_at} name it."""
        ref = self.put(rel, text)
        evidence = {**ref, "fetched_at": "2026-12-16T07:02:33Z"}
        evidence.update(ledger.pop("evidence", {}))
        row = self.t.asset("cap-" + ref["sha256"][:8], "data", licence_evidence=evidence, **ledger)
        self.t.assets["assets"].append(row)
        self.t.save()
        return ref

    def quoted(self, text, source="Published terms. Subject to the final mix being approved. Read today."):
        return self.capture("rights/licences/licensor-terms.txt", source), text

    def test_cr10_08a_a_verbatim_quotation_is_exempt_from_the_hedge_list_only(self):
        src, quote = self.quoted("Subject to the final mix being approved")
        basis = 'The licensor says "Subject to the final mix being approved".'
        gate = self.own(basis=basis, evidence=[src], quotations=[{"sha256": src["sha256"], "text": quote}])
        self.assertEqual(gate["status"], "PASS", gate["open"])
        for name, over in (("no quotation marked", {"basis": basis, "evidence": [src]}),
                           ("text not in the source file", {"basis": basis, "evidence": [src], "quotations": [
                               {"sha256": src["sha256"], "text": "subject to nothing at all here"}]}),
                           ("sha256 of a file not cited", {"basis": basis, "evidence": [src], "quotations": [
                               {"sha256": "a" * 64, "text": quote}]}),
                           ("sha256 wrong", {"basis": basis, "evidence": [src], "quotations": [
                               {"sha256": sha(b"x"), "text": quote}]}),
                           ("too short", {"basis": "subject to", "evidence": [src], "quotations": [
                               {"sha256": src["sha256"], "text": "subject"}]}),
                           ("extra key", {"basis": basis, "evidence": [src], "quotations": [
                               {"sha256": src["sha256"], "text": quote, "note": "x"}]}),
                           ("not a list", {"basis": basis, "evidence": [src], "quotations": quote}),
                           ("hedging outside the quotation", {"basis": basis + " Awaiting counsel.", "evidence": [src],
                                                              "quotations": [{"sha256": src["sha256"], "text": quote}]})):
            with self.subTest(name):
                self.assertEqual(self.own(**over)["status"], "HOLD", name)

    def test_cr10_08a_a_quotation_of_a_negative_statement_still_holds(self):
        source = "The licensor wrote: the licence is not cleared for commercial use."
        src = self.capture("rights/licences/licensor.txt", source)
        quote = "the licence is not cleared for commercial use"
        gate = self.own(basis="The licensor says \"" + quote + "\".", evidence=[src],
                        quotations=[{"sha256": src["sha256"], "text": quote}])
        self.assertEqual(gate["status"], "HOLD")

    def test_cr10_08b_a_field_name_is_exempt_as_a_key_of_a_known_schema_only_and_never_in_prose(self):
        from eav import publication_contract as pc
        # RC10-02: no field name is exempt in a value; the identifier is split on "_" and read as words
        self.assertTrue(pc._hedged("the entitlement carries valid_until and revalidated_at"))
        self.assertTrue(pc.tripwire({"valid_until": "2027-01-01T00:00Z", "note": "see valid_until"}, hedge=True))
        self.assertEqual(self.own(basis="Checked the entitlement record, which carries a licence page.")["status"], "PASS")
        # RC11-06: the other half, a registered field name as a key of the record itself (known schema) is accepted
        self.assertEqual(pc.tripwire({"schema": pc.REVIEW_SCHEMA, "valid_until": "2027-01-01T00:00Z", "next_due": "2027-06-01T00:00Z"},
                                     hedge=True), [])
        for text in ("cleared until_further_notice", "cleared if_approved", "awaiting_review", "see valid_until, once confirmed"):
            with self.subTest(text):
                self.assertTrue(pc._hedged(text), text)
        self.assertEqual(self.own(basis="cleared until_further_notice")["status"], "HOLD")
        self.assertTrue(pc._hedged("hold_everything valid_until"))        # the negative words always apply

    def test_cr10_08c_once_is_not_special_cased(self):
        from eav import publication_contract as pc
        self.assertTrue(pc._hedged("The take was heard once."))
        gate = self.own(basis="The take was heard once.")
        self.assertEqual(gate["status"], "HOLD")
        self.assertIn("quotations", self.text(gate))                      # the hold says how to proceed

    def test_cr10_08d_a_null_source_url_needs_a_model_or_pipeline_made_origin_with_its_generator(self):
        row = self.row(source_url=None)                                    # the score: ai_generated with a generation record
        self.assertEqual(self.music()["status"], "PASS", self.music()["open"])
        row["origin"] = "third_party_licensed"
        self.t.save()
        gate = self.music()
        self.assertEqual(gate["status"], "HOLD")
        self.assertIn("source_url is not", self.text(gate))
        row["origin"] = "ai_generated"
        row["generation_record"] = None
        self.t.save()
        self.assertIn("source_url is not", self.text(self.music()))
        row["generation_record"] = {"path": "rights/gen.json", "sha256": sha(json.dumps(GENERATION).encode())}
        for bad in ("", "not a url", 5, [], {}):
            row["source_url"] = bad
            self.t.save()
            self.assertEqual(self.music()["status"], "HOLD", bad)
        day = self.t.assets["assets"][0]                                   # a third-party picture: null is never accepted
        day["source_url"] = None
        self.t.save()
        self.assertEqual(self.gid("assets.rights")["status"], "HOLD")
        day["origin"] = "ai_generated"
        self.t.save()
        self.assertNotEqual(self.gid("assets.rights")["status"], "PASS")

    # --- CR10-07 and D -----------------------------------------------------------------------------------------------------
    def test_cr10_d_a_pass_lists_what_a_person_must_read(self):
        self.twin_row()
        doc = self.decide(write=False)
        self.assertEqual(doc["verdict"], "PASS", [(g["id"], g["open"]) for g in doc["gates"] if g["status"] != "PASS"])
        kinds = {e["kind"] for e in doc["person_must_read"]}
        self.assertEqual(kinds, {"review_record", "attested_row", "same_asset_as", "clause_route_row", "platform_label_page"})
        for e in doc["person_must_read"]:
            self.assertEqual(set(e), {"kind", "id", "files"})
            self.assertEqual(e["files"], sorted(e["files"]))
        records = [e for e in doc["person_must_read"] if e["kind"] == "review_record"]
        self.assertEqual(len(records), len(doc["records_relied_on"]))
        self.assertTrue(all(len(e["files"]) >= 2 for e in records))       # the record and every file it cites
        self.assertTrue(any(e["id"] == "day-map-copy = day-map" for e in doc["person_must_read"]))
        self.decide()
        self.assertTrue(self.verify()["ok"])

    def test_cr10_d_the_cli_prints_the_count_and_the_first_lines_on_a_pass(self):
        import argparse
        import contextlib
        import io
        args = argparse.Namespace(title_root=str(self.t.root), film=str(self.t.film), verify=False)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = rg.cmd(args)
        text = out.getvalue()
        self.assertEqual(code, 0, text)
        self.assertRegex(text, r"A person must read \d+ item\(s\) before relying on this PASS; a PASS is necessary and never sufficient")
        self.assertIn("review_record:", text)
        self.t.clearance["ownership"]["status"] = "HOLD"
        self.t.save()
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(rg.cmd(args), 1)
        self.assertNotIn("A person must read", out.getvalue())

    def test_cr10_00_the_rules_number_is_ten_and_an_old_decision_is_stale(self):
        self.assertEqual(rg.RULES, 14)
        self.decide()
        path = rg.decision_path(self.t.root, sha(b"master bytes"))
        doc = json.loads(path.read_text())
        doc["tool"]["rules"] = 9
        doc["decision_sha256"] = rg.decision_sha256(doc)
        path.write_text(json.dumps(doc))
        got = self.verify()
        self.assertFalse(got["ok"])
        self.assertIn("other rules", " ".join(got["reasons"]))

    HEDGE = "Cleared, subject to the counsel's confirmation."
    QUOTE = "Cleared, subject to the counsel's confirmation"             # RC12-03, RC14-07: a whole sentence

    def test_rc10_01_a_quotation_from_the_reviewers_own_note_exempts_nothing(self):
        control = self.put("compliance/memo.txt", self.HEDGE)
        self.assertEqual(self.own(basis=self.HEDGE, evidence=[control])["status"], "HOLD")            # no quotation: held
        q = self.QUOTE
        for name, memo, quotes in (
                ("Q1 one quotation", self.HEDGE, [q]),
                ("Q4 two overlapping fragments", self.HEDGE, ["Cleared, subject to the coun", "subject to the counsel's confirmation."]),
                ("Q6 the memo is JSON", json.dumps({"note": self.HEDGE}), [self.HEDGE])):
            with self.subTest(name):
                src = self.put("compliance/memo-%s.%s" % (name[:2], "json" if name.startswith("Q6") else "txt"), memo)
                gate = self.own(basis=self.HEDGE, evidence=[src], quotations=[{"sha256": src["sha256"], "text": t} for t in quotes])
                self.assertEqual(gate["status"], "HOLD", name)
                self.assertIn("not a captured source", self.text(gate))

    def test_rc10_01_a_captured_licence_or_page_still_exempts_adopted_wording(self):
        for rel in ("rights/licences/terms.txt", "rights/pages/terms.html"):
            with self.subTest(rel):
                src = self.capture(rel, "The licensor's terms. " + self.HEDGE + " End.")
                gate = self.own(basis="The licensor says \"" + self.QUOTE + "\".", evidence=[src],
                                quotations=[{"sha256": src["sha256"], "text": self.QUOTE}])
                self.assertEqual(gate["status"], "PASS", gate["open"])

    def test_rc14_07_a_fragment_of_a_source_sentence_exempts_nothing(self):
        for n, (source, fragment, after) in enumerate((
                ("It is false that the work may be used once credited as described here.",
                 "the work may be used once credited as described here", ""),
                ("Use is barred until written permission is granted by the licensor.",
                 "until written permission is granted by the licensor", ""),
                ("Use is barred until written permission is granted by the licensor.",
                 "until written permission is granted by the licensor", " That has not happened yet."),
                ("No. It is false, e.g. the work may be used once credited as described here.",
                 "the work may be used once credited as described here", ""))):
            with self.subTest(source=source, after=after):
                src = self.capture(f"rights/licences/frag-{n}.txt", source)
                gate = self.own(basis=f'Cleared; the licence says "{fragment}".' + after, evidence=[src],
                                quotations=[{"sha256": src["sha256"], "text": fragment}])
                self.assertEqual(gate["status"], "HOLD", gate["open"])
                gate = self.own(basis=f'The licence says "{fragment}".', evidence=[src],
                                quotations=[{"sha256": src["sha256"], "text": fragment}])
                self.assertEqual(gate["status"], "HOLD", gate["open"])

    def test_rc14_07_whole_sentences_of_a_source(self):
        from eav import publication_contract as pc
        source = ("Title\n\nThe work may be used once credited. Credit the estate, e.g. by name.\n"
                  "<p>Attribution is due. Nothing <b>else</b> is.</p>")
        for text, want in (("The work may be used once credited", "The work may be used once credited."),
                           ("Credit the estate, e.g. by name.", "Credit the estate, e.g. by name."),
                           ("The work may be used once credited. Credit the estate, e.g. by name",
                            "The work may be used once credited. Credit the estate, e.g. by name."),
                           ("Attribution is due", "Attribution is due."),
                           ("may be used once credited", None), ("The work may be used", None), ("by name", None),
                           ("else is", None)):
            with self.subTest(text):
                self.assertEqual(pc.whole_sentences(source, text), want)

    def test_rc11_01_c1_c2_a_reviewers_note_under_a_source_folder_with_no_ledger_row_exempts_nothing(self):
        for name, rel in (("C1", "rights/pages/memo-rc.md"), ("C2", "rights/licences/notes/memo.md")):
            with self.subTest(name):
                src = self.put(rel, self.HEDGE)
                gate = self.own(basis=self.HEDGE, evidence=[src], quotations=[{"sha256": src["sha256"], "text": self.QUOTE}])
                self.assertEqual(gate["status"], "HOLD", name)
                self.assertIn("not a captured source", self.text(gate))

    def test_rc11_01_a_row_must_carry_a_source_address_a_fetch_time_and_the_exact_path_and_hash(self):
        rel, text = "rights/pages/page.html", "The page. " + self.HEDGE
        for name, ledger in (("bound", {"source_url": "https://example.org/terms"}),
                             ("no source_url", {"source_url": None}), ("empty source_url", {"source_url": ""}),
                             ("not a web address", {"source_url": "file:///etc/passwd"}),
                             ("no fetch time", {"source_url": "https://example.org/t", "evidence": {"fetched_at": None}}),
                             ("bad fetch time", {"source_url": "https://example.org/t", "evidence": {"fetched_at": "yesterday"}}),
                             ("another path", {"source_url": "https://example.org/t", "evidence": {"path": "rights/pages/other.html"}})):
            with self.subTest(name):
                self.t.assets["assets"] = [r for r in self.t.assets["assets"] if not str(r["id"]).startswith("cap-")]
                src = self.capture(rel, text, **ledger)
                gate = self.own(basis="The page says \"" + self.QUOTE + "\".", evidence=[src],
                                quotations=[{"sha256": src["sha256"], "text": self.QUOTE}])
                self.assertEqual(gate["status"], "PASS" if name == "bound" else "HOLD", (name, gate["open"]))
        row = self.t.assets["assets"][-1]                                    # a read time on the row serves for a fetch time
        row["licence_read_at"] = "2026-12-16T07:02:33Z"
        row["licence_evidence"]["fetched_at"] = None
        row["licence_evidence"]["path"] = rel
        row["source_url"] = "https://example.org/t"
        self.t.save()
        src = {"path": rel, "sha256": sha(text.encode())}
        gate = self.own(basis="The page says \"" + self.QUOTE + "\".", evidence=[src],
                        quotations=[{"sha256": src["sha256"], "text": self.QUOTE}])
        self.assertEqual(gate["status"], "PASS", gate["open"])

    def test_rc11_03_no_owner_or_repository_file_is_a_captured_source(self):
        from eav import publication_contract as pc
        reader = rg._Reader(self.t.root, Path(self.t.repo))
        reader.captures = {"a" * 64: {"@repo/docs/media-studio/OWNER_AMENDMENTS_1.md", "@repo/docs/media-studio/MANDATE_1.md"}}
        for rel in ("@repo/docs/media-studio/OWNER_AMENDMENTS_1.md", "@repo/docs/media-studio/MANDATE_1.md"):
            self.assertFalse(pc.captured_source(reader, rel, "a" * 64), rel)
        self.assertFalse(hasattr(pc, "OWNER_SOURCE_NAME"))

    def test_rc11_01_the_path_must_be_plain_and_inside_a_source_folder(self):
        from eav import publication_contract as pc
        self.put("rights/licences/a.txt", "x"), self.put("rights/pages/a.html", "x"), self.put("compliance/a.txt", "x")
        self.put("rights/licences/sub/a.txt", "x")
        reader = rg._Reader(self.t.root, Path(self.t.repo))
        for rel, want in (("rights/licences/a.txt", True), ("rights/pages/a.html", True), ("rights/licences", False),
                          ("rights/licences/sub/a.txt", True),                    # a nested folder under a source folder
                          ("rights/other/a.txt", False), ("compliance/a.txt", False), ("rights/licences/../../compliance/a.txt", False),
                          ("/rights/licences/a.txt", False), ("rights\\licences\\a.txt", False), ("Rights/licences/a.txt", False),
                          ("", False), (None, False)):
            with self.subTest(rel):
                reader.captures = {"a" * 64: {rel}} if isinstance(rel, str) else {}
                self.assertEqual(pc.captured_source(reader, rel, "a" * 64), want)

    def test_rc10_01_a_symlink_out_of_a_source_folder_is_not_a_captured_source(self):
        from eav import publication_contract as pc
        self.put("compliance/memo.txt", self.HEDGE)
        link = Path(self.t.root, "rights/licences/linked.txt")
        link.parent.mkdir(parents=True, exist_ok=True)
        link.symlink_to(Path(self.t.root, "compliance/memo.txt"))
        reader = rg._Reader(self.t.root, Path(self.t.repo))
        reader.captures = {sha(self.HEDGE.encode()): {"rights/licences/linked.txt"}}
        self.assertFalse(pc.captured_source(reader, "rights/licences/linked.txt", sha(self.HEDGE.encode())))

    def test_rc10_01_overlapping_or_repeated_quotations_from_one_file_hold(self):
        src = self.capture("rights/licences/terms.txt",
                           "The licensor's terms. " + self.HEDGE + " End. The page was read in full today.")
        for name, quotes in (("overlap", ["Cleared, subject to the counsel's", "subject to the counsel's confirmation"]),
                             ("repeat", [self.QUOTE, self.QUOTE]), ("contained", [self.QUOTE, "subject to the counsel's confirmation"])):
            with self.subTest(name):
                gate = self.own(basis="The licensor says \"" + self.QUOTE + "\".", evidence=[src],
                                quotations=[{"sha256": src["sha256"], "text": t} for t in quotes])
                self.assertEqual(gate["status"], "HOLD", name)
                self.assertIn("overlap", self.text(gate))
        gate = self.own(basis='The page says "' + self.QUOTE + '". The page says "The page was read in full today".', evidence=[src],
                        quotations=[{"sha256": src["sha256"], "text": t} for t in (self.QUOTE, "The page was read in full today")])
        self.assertEqual(gate["status"], "PASS", gate["open"])

    def test_rc10_02_a_field_name_in_a_value_or_in_an_unknown_file_is_read_as_words(self):
        for name, over in (("F1", {"basis": "cleared valid_until counsel signs"}),
                           ("F2", {"basis": "cleared, next_due: counsel sign-off"}),
                           ("F3", {"evidence": [self.put("compliance/flags.json", {"subject_to_counsel": True})]}),
                           ("F4", {"evidence": [self.put("compliance/flags2.json", {"expected_by": "counsel", "note": "cleared expected_by counsel"})]}),
                           ("F5", {"basis": "cleared once_counsel_signs"})):
            with self.subTest(name):
                self.assertEqual(self.own(**over)["status"], "HOLD", name)

    def test_rc10_02_a_registered_field_name_as_a_key_of_the_record_itself_is_accepted(self):
        from eav import publication_contract as pc
        self.assertEqual(self.own()["status"], "PASS")                      # the record's own keys (reviewed_at, ...) are exempt
        record = {"schema": pc.REVIEW_SCHEMA, "reviewed_at": "2026-12-19T00:00Z", "valid_until": "2027-01-01T00:00Z", "basis": "plain"}
        self.assertEqual(pc.tripwire(record, hedge=True), [])
        self.assertTrue(pc.tripwire({"valid_until": "2027-01-01T00:00Z"}, hedge=True))      # no known schema: the key is a word
        self.assertTrue(pc.tripwire(dict(record, next_due_once="x"), hedge=True))           # an unregistered key is read as words

    # --- RC11-02: camelCase and digit joins are words -----------------------------------------------------------------------
    def test_rc11_02_a_hedge_joined_by_case_or_digits_is_read_in_a_basis_and_in_keys(self):
        for text in ("cleared subjectToCounsel", "cleared ifApproved", "cleared untilSignoff", "cleared onceSigned",
                     "cleared subject2counsel", "cleared SubjectToCounsel", "cleared SUBJECT_ToCounsel"):
            with self.subTest(text):
                self.assertEqual(self.own(basis=text)["status"], "HOLD", text)
        for name, doc in (("F3 camel", {"subjectToCounsel": True}), ("clearedIfApproved", {"clearedIfApproved": True}),
                          ("digit key", {"subject2counsel": 1})):
            with self.subTest(name):
                src = self.put("compliance/flags-%s.json" % name.split()[0], doc)
                self.assertEqual(self.own(evidence=[src])["status"], "HOLD", name)

    def test_rc11_02_honest_camel_case_and_hash_like_text_does_not_hold(self):
        for text in ("Read the HTTPResponse headers and the sha256 of the licence page.", "Checked the NASA page, 2026-12-18.",
                     "The take is in Take2 of ChapterFour."):
            with self.subTest(text):
                self.assertEqual(self.own(basis=text)["status"], "PASS", text)

    # --- rules 13 (rules 12 re-check) ---------------------------------------------------------------------------------------
    def test_rc12_03_a_quotation_is_exempt_only_inside_quotation_marks_and_in_its_source(self):
        src = self.capture("rights/licences/terms.txt", "The licensor's terms. " + self.HEDGE + " End.")
        rows = [{"sha256": src["sha256"], "text": self.QUOTE}]
        marked = 'The licence says "' + self.QUOTE + '".'
        self.assertEqual(self.own(basis=marked, evidence=[src], quotations=rows)["status"], "PASS")
        self.assertEqual(self.own(basis="The licence says \u201c" + self.QUOTE + ".\u201d", evidence=[src],
                                  quotations=rows)["status"], "PASS")
        memo = self.put("compliance/memo.txt", "Our own note: " + self.HEDGE)
        for name, over in (("the reviewer's own words beside the quote", {"basis": marked + " We too are " + self.QUOTE + "."}),
                           ("no marks", {"basis": "Cleared, " + self.QUOTE + "."}),
                           ("only part is inside the marks", {"basis": 'Cleared, subject to "the counsel\'s confirmation".'}),
                           ("the same words in the reviewer's memo", {"basis": marked, "evidence": [src, memo]})):
            with self.subTest(name):
                self.assertEqual(self.own(**{"evidence": [src], "quotations": rows, **over})["status"], "HOLD", name)
        gate = self.own(basis='Cleared, "subject to".', evidence=[src],
                        quotations=[{"sha256": src["sha256"], "text": "subject to"}])
        self.assertEqual(gate["status"], "HOLD")
        self.assertIn("at least 5 words", self.text(gate))

    def test_rc12_05_a_source_address_is_a_public_host_and_nothing_was_read_tomorrow(self):
        from eav import publication_contract as pc
        for url, want in (("https://example.org/terms", True), ("http://sub.example.co.uk:8443/a?b=1", True),
                          ("https://localhost/x", False), ("https://intranet/x", False), ("https://127.0.0.1/x", False),
                          ("https://[::1]/x", False), ("https://box.local/x", False), ("file:///etc/passwd", False),
                          ("https:///x", False), ("https://[bad/x", False), (None, False)):
            with self.subTest(url):
                self.assertEqual(pc.public_url(url), want)
        src = self.capture("rights/pages/page.html", "The page wrote: " + self.HEDGE,
                           evidence={"fetched_at": "2099-01-01T00:00:00Z"})
        gate = self.own(basis='The page says "' + self.QUOTE + '".', evidence=[src],
                        quotations=[{"sha256": src["sha256"], "text": self.QUOTE}])
        self.assertEqual(gate["status"], "HOLD")
        rows = self.gid("assets.rights")
        self.assertEqual(rows["status"], "HOLD")
        self.assertIn("later than the decision clock", self.text(rows))

