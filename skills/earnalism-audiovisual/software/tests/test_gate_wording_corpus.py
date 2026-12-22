"""The permanent wording corpus of the release gate (rules 14).

STRINGS ARE ONLY EVER ADDED. Never remove, reword or move a string out of MUST_HOLD to make a change pass: a change that
drops one has made a PASS easier, which is how rules 12 undid what rules 11 held. Every string here comes from a review
round filed under docs/media-studio/supervision/ (release-gate-reattack-cr6..cr10 and release-gate-recheck-rules10..13);
the tag beside it names the round and finding. Design rule: wording can only ADD a hold; no wording ever creates a PASS; a
false hold on an honest sentence is an acceptable cost and is fixed by rewording the record, never by an exemption.

Each string is put, through the real gate, into every material rights row type those reviews used, and each row's own gate
is read: the ownership record, the asset_rights record of a data row, the music commercial_authorization record, a cited
prose note (originality) and a record that carries a bound licence quotation (factual verification). A str is written as
the record's basis (and, for the note, as the note's text); a dict is a JSON file the record cites.
"""
import inspect
import json
from pathlib import Path
import random
import unittest
from unittest import mock

from eav import publication_contract as pc
from eav import releasegate as rg

from .test_releasegate import CLEAN_MUSIC_REF, CLEAN_SCRIPT_REF, SCORE_SHA, SCRIPT_BYTES, Base, sha

MUST_HOLD = (
    # CR7-01: negative words written to evade a prefix test
    "\u200bHOLD", "'HOLD'", "(HOLD)", "- HOLD", "NOT CLEARANCE", "not-cleared", "\uff28\uff2f\uff2c\uff24", "\u041dOLD",
    "status: hold", "BLOCKED", "REJECTED", "DENIED", "TBD", "DRAFT", "WITHHELD", "CONDITIONAL", "PARTIAL", "UNRESOLVED",
    "UNVERIFIED", "SELF_CHECK_PENDING_INDEPENDENT_REVIEW",
    "CURRENT_RECORD_CONSISTENCY_VERIFIED; commercial_and_media_acceptance_pending",
    # CR7-01: the same round's synonyms, as the status values and keys they were shown in
    {"status": "OPEN"}, {"status": "NO"}, {"status": "INCOMPLETE"}, {"status": "NOT_REVIEWED"}, {"status": "NOT_ASSESSED"},
    {"status": "REFUSED"}, {"HOLD": "x"}, {"cleared": False}, {"passed": 0}, {"status": None}, {"note": ["H", "O", "L", "D"]},
    # CR7-02: prose that was never scanned
    "Status: HOLD - ownership NOT_ESTABLISHED, FAIL",
    # CR8-03, CR8-11
    {"status": "HOLD", "why": "ownership NOT_ESTABLISHED"}, "awaiting counsel", "not yet reviewed",
    "subject to licence confirmation", "provisional", "H\u0301OLD", "\u029c\u1d0f\u029f\u1d05", "\u13bb\u13be\u13de\u13a0",
    # CR9-01, CR9-02, CR9-03
    "Awaiting counsel sign-off; subject to licence confirmation", "once counsel confirms", "until counsel signs off",
    "on condition that the licensor agrees", "expected to clear", "likely cleared", "tentatively cleared", "preliminary view",
    "interim view", "in progress", "outstanding: licence", "to follow", "if the licensor agrees", "unconfirmed",
    "not confirmed", "uncleared", "awaits counsel", "requested, no reply", "applied for", "presumed public domain",
    "believed cleared", "should be fine", "TBA", "WIP", "HOLD: rights not cleared", "HOLD - licensor has not replied",
    "NOT CLEARED",
    # CR9-11, CR10-03: joins and negative words shaped as paths
    "subject\u00adto counsel", "rights/NOT_CLEARED/do-not-publish", "HOLD.txt",
    "https://licensor.example/terms?status=FAIL-non-commercial", "https://hold.example/not-cleared", "rights-pending/counsel",
    # rules 10, RC10-01 and RC10-02
    "Cleared, subject to counsel's confirmation.", {"note": "Cleared, subject to counsel's confirmation."},
    "cleared valid_until counsel signs", "cleared, next_due: counsel sign-off", {"subject_to_counsel": True},
    {"expected_by": "counsel", "note": "cleared expected_by counsel"}, "cleared once_counsel_signs",
    # rules 11, RC11-02
    "cleared subjectToCounsel", "cleared ifApproved", "cleared untilSignoff", "cleared onceSigned",
    "cleared nextDue counsel", "cleared subject2counsel", {"subjectToCounsel": True}, {"clearedIfApproved": True},
    "subject.to.counsel", "subject/to/counsel",
    # rules 12, RC12-01 (held at rules 11, lost at rules 12)
    "Cleared; clearance DRAFTv2.", "cleared PENDINGreview", "cleared, HoLD", "hOLD", "EXPECTed", "PROVISIONALok",
    "unConfirmed", "UnVerified", "unCleared", "preLiminary", "pEnding", "Status HoLD.", "BloCKED by licensor", "REJECTed",
    {"DRAFTv2": True}, {"note": "clearance DRAFTv2"}, "clearance DRAFTv2",
    # rules 12, RC12-02
    "cleared SUBJECTtoCounsel", "cleared IFapproved", "cleared UNTILsigned", "cleared ONCEcleared",
    # rules 12, RC12-04
    "Cleared; licence fee due before release.", {"signOffDue": "2026-12-30"}, "payment due", "sign-off due Friday",
    "due in January", "due for review", "becomes due", "falls due", "subject to dues",
    # rules 12, RC12-07
    "subject\u200bto counsel", "subject\u0422\u043eCounsel",
    # rules 12, RC12-04 and CR8-11: the last two "due" forms and the visible hyphen join
    "due: counsel sign-off", "due to counsel", "sub-ject to counsel",
    # rules 13 re-check, L2 and section 3: plain refusals and qualifiers, and structured refusals
    "licence revoked", "ownership disputed", "no licence has been granted", "rights are not held",
    "cannot be used commercially", "not reviewed", "counsel: no", "waiting for counsel", "under review by counsel",
    "contingent on counsel", "dependent on counsel", "depends on counsel", "provided that counsel agrees",
    "when counsel confirms", "needs counsel sign-off", "permission required", "permission to be obtained",
    "licence expired in 2025", "non-commercial use only", "editorial use only", "clearance failed",
    "could not confirm the licence", "TODO", "partially cleared", "licence refused", "the licensor declined",
    "will be confirmed later", "do-not-publish/licence-refused.md", {"licence_refused": True}, {"rights_revoked": True},
    {"permission_denied": "yes"}, {"licence_expired": 2025}, {"ownership_disputed": True}, {"licenceRefused": [1]},
    # rules 13 re-check, L4: spellings
    "sub\u200bject\u200bto counsel", "sub-\nject to counsel", "sub\u2013ject to counsel", "sub_ject to counsel",
    "sub\u202eject to counsel", "SUBJECTTOCOUNSEL", "subjecttocounsel", "NOTCLEARED", "notyet cleared",
    "subject22counsel", "\u0455ubject to counsel", "sub\u0458ect to counsel", "\u0570old", "\U0001f137\U0001f13e\U0001f13b\U0001f133",
    "H0LD", "p3nding", "H O L D", "H.O.L.D.", "T.B.C.", "t.b.d.", "W.I.P.", "sub<b>ject</b> to counsel",
    "sub**ject to counsel", "sub&#106;ect to counsel",
    # rules 14 re-check (RC14-03, -04, -05 and item 10)
    "sub-\rject to counsel", "bl-\rocked", "de-\rnied", "The licensor withdrew the licence", "The licence was terminated",
    "licence cancelled", "licence withdrawn", "Personal use only", "Commercial use is forbidden",
    "commercial use is prohibited", "Do not publish", "We have no right to use this", "No permission was obtained",
    "the licence, like the copyright term, has expired", "Our consent has expired", "It has expired",
    "The rights expired in 2025.", "Copyright permission has expired", "The copyright term has not expired; the grant has expired",
    {"commercial_use": False}, {"commercialUse": "no"}, {"sync_allowed": "no"}, {"redistribution": None},
    {"derivatives_permitted": "forbidden"}, {"sublicensing": 0}, {"monetisation": "prohibited"},
    {"regions_permitted": False}, {"licence_expired": True},
    # rules 14 re-check, RC14-08: a carriage return beside another invisible or control character (held at rules 13)
    "Cleared\u200bif\rcounsel agrees", "Cleared\x0bonce\rcounsel signs", "Cleared; valid\x00until\rcounsel signs",
    "The licence is\u00addue to\rbe signed", "SUB-\rJECT TO-\nCOUNSEL", "Cleared\x0bhold\rcounsel",
    "Cleared\u200bnot cleared\rcounsel",
)

MUST_NOT_HOLD = (
    # CR9 honest controls and the fixtures' own basis
    "Read the script against the sources; every claim traced.", "Listened to the whole narration in one sitting.",
    "The licence page was read in full and matches the recorded hash.", "synthetic test basis, not a real review",
    # RC11-04
    "Cleared after due diligence of the licence page.", "No fee is due under the licence.",
    "The page was read with due care.", "Royalties due: none.", "Cleared; the credit is due to NASA as the page requires.",
    # RC11-02 and rules 12 controls
    "Read the HTTPResponse headers and the sha256 of the licence page.", "Checked the NASA page, 2026-12-18.",
    "The take is in Take2 of ChapterFour.", "The ISSphoto and the GIFs were compared.",
    "Checked the entitlement record, which carries a licence page.", "Compared the PDFs from the BBC.",
    # RC14-05: public-domain statements; RC14-04: a permission that is given
    "The author died in 1900; the copyright term has expired in all six regions.", "The copyright expired in 1970.",
    "Copyright has expired.", "The patent has expired.", {"copyright_expired": True},
)

# DECLARED RESIDUALS, shown passing by a round and judged not material by the rules 13 re-check (section 3): left to the
# structured `conditions`, `scope` and `commercial_use` fields and to the wording read (rules 14). Not asserted either way:
# "cleared for India only", "noch ausstehend", "0 of 3 checks passed", "| US | no |", "no", "1/3 regions cleared".

# Honest text that HOLDS (rules 13 re-check, section 5): fail-safe false holds, reworded in the record. Each would need an
# exemption or a narrower reading to pass, which would pass wording that held before. Asserted as holding, so that nobody
# admits one without changing this list on purpose.
MUST_NOT_HOLD_DESIRED = (
    "partial eclipse", "unknown to NASA", "As expected", "Asked if the page lists the image", "generated once",
    "open until 17:00", "The draft was replaced", "No conditional clauses", "If-None-Match", "x2If9Qa", "ExIF",
)

# rules 13 re-check, L1: a reviewer's own condition worn as a quotation of a bound source
L1_CASES = (
    ("These terms do not apply until written permission is granted by the licensor.",
     "until written permission is granted by the licensor", 'Cleared "{}".'),
    ("Commercial use is permitted only if you obtain prior written permission from us.",
     "permitted only if you obtain prior written permission from us", 'Commercial use is "{}".'),
)

PINNED = (219, "596d3aa739f5c14eee53f5bbaece759df6b62d283b6bce551ff4b029597eb96b")

GATES = ("script.ownership", "assets.rights", "music.licence", "script.originality", "script.facts")
LICENCE = "The licensor's published terms. Use is subject to the following conditions of this licence."
QUOTE = "Use is subject to the following conditions of this licence"                # RC14-07: a whole sentence


class WordingCorpusTests(Base):

    def setUp(self):
        super().setUp()
        self.licence = self.put("rights/licences/terms.txt", LICENCE)
        self.t.assets["assets"].append(self.t.asset(
            "cap-terms", "data", licence_evidence={**self.licence, "fetched_at": "2026-12-16T07:00:00Z"}))
        self.map_row, self.score_row = self.t.assets["assets"][0], self.t.assets["assets"][2]

    def put(self, rel, text):
        self.t.write(rel, text)
        return {"path": rel, "sha256": sha(Path(self.t.root, rel).read_bytes())}

    def run_gate(self, value, n):
        script = sha(SCRIPT_BYTES)
        if isinstance(value, dict):
            cited = self.put(f"compliance/corpus-{n}.json", json.dumps(value))
            over, extra, note = {}, [cited], cited
        else:
            over, extra = {"basis": value}, []
            note = self.put(f"compliance/corpus-{n}.txt", value)

        def review(item, kind, subject, held=(), **more):
            return self.t.review(item, kind, subject, evidence=list(held) + extra or [{"path": "rights/review.md",
                                 "sha256": sha(b"review")}], **more)

        clear = self.t.clearance
        clear["ownership"]["evidence"] = [review("ownership", "script", script, **over)]
        self.map_row["rights_review_evidence"] = [review("asset_rights", "asset", self.map_row["sha256"], **over)]
        music = self.score_row["rights_reviews"]["commercial_authorization"]
        music["evidence"] = [review("commercial_authorization", "asset", SCORE_SHA, held=[CLEAN_MUSIC_REF], **over),
                             "rights/review.md"]
        clear["originality"]["evidence"] = [self.t.review("originality", "script", script,
                                                          evidence=[dict(CLEAN_SCRIPT_REF), note])]
        # the quotation row: a bound licence quoted inside marks, the string beside it and outside the marks
        quoted = f'The licensor says "{QUOTE}".'
        clear["factual_verification"]["evidence"] = [self.t.review(
            "factual_verification", "script", script, evidence=[self.licence] + extra,
            basis=quoted if isinstance(value, dict) else quoted + " " + value,
            quotations=[{"sha256": self.licence["sha256"], "text": QUOTE}])]
        self.t.save()
        doc = self.decide(write=False)
        return {g["id"]: g for g in doc["gates"] if g["id"] in GATES}

    def test_00_the_control_passes_on_every_row_type(self):
        got = self.run_gate("Read the script against the sources.", 0)
        self.assertEqual({k: v["status"] for k, v in got.items()}, dict.fromkeys(GATES, "PASS"),
                         [v["open"] for v in got.values()])

    def test_must_hold(self):
        for n, value in enumerate(MUST_HOLD, 1):
            with self.subTest(value=ascii(value)):
                got = self.run_gate(value, n)
                self.assertEqual([k for k, v in got.items() if v["status"] == "PASS"], [], ascii(value))

    def test_must_not_hold(self):
        for n, value in enumerate(MUST_NOT_HOLD, 1):
            with self.subTest(value=value):
                got = self.run_gate(value, n)
                self.assertEqual({k: v["open"] for k, v in got.items() if v["status"] != "PASS"}, {}, value)

    def test_the_documented_false_holds_still_hold(self):
        for n, value in enumerate(MUST_NOT_HOLD_DESIRED, 1):
            with self.subTest(value=value):
                got = self.run_gate(value, n)
                self.assertEqual([k for k, v in got.items() if v["status"] == "PASS"], [], value)

    def test_a_quotation_that_is_not_attributed_to_its_source_holds_on_every_row_type(self):
        for n, (source, quote, basis) in enumerate(L1_CASES):
            with self.subTest(quote):
                ref = self.put(f"rights/licences/l1-{n}.txt", source)
                self.t.assets["assets"].append(self.t.asset(
                    f"cap-l1-{n}", "data", licence_evidence={**ref, "fetched_at": "2026-12-16T07:00:00Z"}))
                over = {"basis": basis.format(quote), "quotations": [{"sha256": ref["sha256"], "text": quote}]}
                self.t.clearance["ownership"]["evidence"] = [self.t.review(
                    "ownership", "script", sha(SCRIPT_BYTES), evidence=[ref], **over)]
                self.map_row["rights_review_evidence"] = [self.t.review(
                    "asset_rights", "asset", self.map_row["sha256"], evidence=[ref], **over)]
                self.score_row["rights_reviews"]["commercial_authorization"]["evidence"] = [self.t.review(
                    "commercial_authorization", "asset", SCORE_SHA, evidence=[CLEAN_MUSIC_REF, ref], **over), "rights/review.md"]
                self.t.save()
                doc = self.decide(write=False)
                for gid in ("script.ownership", "assets.rights", "music.licence"):
                    self.assertEqual(self.gate(doc, gid)["status"], "HOLD", (gid, quote))
                # RC14-07: attributing a fragment is not enough, it exempts nothing
                over["basis"] = f'The licence says "{quote}".'
                self.t.clearance["ownership"]["evidence"] = [self.t.review(
                    "ownership", "script", sha(SCRIPT_BYTES), evidence=[ref], **over)]
                self.t.save()
                self.assertEqual(self.gate(self.decide(write=False), "script.ownership")["status"], "HOLD", quote)
                # the control: the whole sentence, only attributed, passes and is emitted for the person who reads
                whole = source.rstrip(".")
                over = {"basis": f'The licence says "{whole}".', "quotations": [{"sha256": ref["sha256"], "text": whole}]}
                self.t.clearance["ownership"]["evidence"] = [self.t.review(
                    "ownership", "script", sha(SCRIPT_BYTES), evidence=[ref], **over)]
                self.t.save()
                doc = self.decide(write=False)
                self.assertEqual(self.gate(doc, "script.ownership")["status"], "PASS", self.gate(doc, "script.ownership")["open"])
                self.assertIn({"item": "ownership", "source_sha256": ref["sha256"], "text": source}, doc["exempted_quotations"])

    def test_a_refusal_in_an_asset_row_holds_it(self):
        refusals = ("licence revoked", "ownership disputed", "no licence has been granted", "rights are not held",
                    "permission required", "licence expired in 2025", "non-commercial use only", "clearance failed",
                    "not reviewed", "licence refused", "editorial use only", "NOTCLEARED", "H0LD")
        for field in ("notes", "restrictions"):
            for value in refusals:
                with self.subTest(field=field, value=value):
                    before = self.map_row.get(field)
                    self.map_row[field] = value
                    self.t.save()
                    self.assertEqual(self.gate(self.decide(write=False), "assets.rights")["status"], "HOLD")
                    self.map_row[field] = before if before is not None else ""
                    self.t.save()
        self.assertEqual(self.gate(self.decide(write=False), "assets.rights")["status"], "PASS")

    def test_the_permission_keys(self):
        # RC14-04: the table. A permission key with a falsy or refusing value holds; a given permission does not.
        from eav import publication_contract as pc
        keys = ("commercial_use", "commercialUses", "commercial", "monetisation", "monetization_allowed", "redistribution",
                "redistribute_permitted", "sync", "synchronisation", "synchronization_licensed", "derivative", "derivatives",
                "derivative_works", "allows_derivatives", "sublicensing", "sublicense_permitted", "may_redistribute",
                "territory_permitted", "territories_cleared", "regions_licensed", "permitted_regions", "can_sync")
        for key in keys:
            for value in (False, None, 0, "", "no", "Forbidden.", "not permitted", "prohibited"):
                with self.subTest(key=key, value=value):
                    self.assertTrue(pc.tripwire({key: value}), (key, value))
            for value in (True, "yes", "eligible_assessed", "not_requested"):
                with self.subTest(key=key, value=value):
                    self.assertEqual(pc.tripwire({key: value}), [], (key, value))
        for key in ("av_sync_ms", "derivative_of", "regions", "commercial_notes_read"):      # not permission flags
            self.assertEqual(pc.tripwire({key: 0}), [], key)

    def test_a_bare_carriage_return_after_a_hyphen(self):
        from eav import publication_contract as pc
        for text in ("sub-\rject to counsel", "bl-\rocked", "de-\rnied", "sub-\r\nject to counsel", "sub-\n\rject to counsel", "cleared\runless counsel objects",
                     "due before\runless"):
            with self.subTest(ascii(text)):
                self.assertTrue(pc._hedged(text), ascii(text))

    def test_expiry_of_a_grant_and_of_a_copyright_term(self):
        from eav import publication_contract as pc
        for text in ("The copyright term has expired.", "The author died in 1900; the copyright term has expired in all six "
                     "regions.", "The term of protection expired in 1991.", "It is in the public domain; copyright expired."):
            with self.subTest(text):
                self.assertFalse(pc._negative_in(text), text)
        for text in ("The licence has expired.", "The licence, like the copyright term, has expired.", "expired", "It has expired",
                     "The copyright term has expired. Our permission expired too.", "Clearance for the copyright work expired"):
            with self.subTest(text):
                self.assertTrue(pc._negative_in(text), text)
        self.assertEqual(pc.tripwire({"copyright_expired": True}), [])
        self.assertTrue(pc.tripwire({"licence_expired": True}))

    def test_a_condition_that_runs_out_of_a_quotation_holds(self):
        # RC14-09: whole sentence quoted, the condition finished outside the marks
        ref = self.put("rights/licences/works.txt", "All of these works are subject.")
        self.t.assets["assets"].append(self.t.asset("cap-works", "data",
                                                    licence_evidence={**ref, "fetched_at": "2026-12-16T07:00:00Z"}))
        for basis, status in (('The licence says "All of these works are subject". To counsel.', "HOLD"),
                              ('The licence says "All of these works are subject".', "PASS")):
            with self.subTest(basis):
                self.t.clearance["ownership"]["evidence"] = [self.t.review(
                    "ownership", "script", sha(SCRIPT_BYTES), evidence=[ref], basis=basis,
                    quotations=[{"sha256": ref["sha256"], "text": "All of these works are subject"}])]
                self.t.save()
                gate = self.gate(self.decide(write=False), "script.ownership")
                self.assertEqual(gate["status"], status, gate["open"])

    def test_mixed_titles_lose_no_rules_13_hold(self):
        rand, lost = random.Random(1409), []
        for n in range(12):
            value = hostile(rand) if n % 3 else {hostile(rand): hostile(rand), "note": [hostile(rand), rand.choice((0, False, "no"))]}
            with rules_13_only():
                before = {g for g, v in self.run_gate(value, n).items() if v["status"] != "PASS"}
            after = {g for g, v in self.run_gate(value, n).items() if v["status"] != "PASS"}
            lost += [(ascii(value), g) for g in before - after]
        self.assertEqual(lost, [])

    def test_the_corpus_only_grows(self):
        # rules 14 (L6): contents, not only the count. Change the pin only when strings are ADDED.
        lines = sorted(json.dumps(v, sort_keys=True) for v in MUST_HOLD)
        self.assertEqual((len(MUST_HOLD), sha("\n".join(lines).encode())), PINNED)
        self.assertGreaterEqual(len(MUST_NOT_HOLD), 15)
        self.assertEqual(rg.RULES, 14)


WORDS = ("cleared", "subject", "to", "counsel", "if", "once", "until", "hold", "not", "awaiting", "pending", "provisional",
         "due", "be", "signed", "licence", "the", "valid", "DRAFT", "refused", "expired", "copyright", "all", "works")
GLUE = (" ", " ", " ", "  ", "", "-", "- ", "-\n", "-\r", "\r", "\n", "\r\n", "\n\n", "\t", ".", ", ", "_", "/", "2", '"',
        "\u200b", "\u00ad", "\u2060", "\ufeff", "\x00", "\x01", "\x0b", "\x0c", "\x7f", "\u0301", "<b>", "&nbsp;")
SOURCES = ("All of these works are subject.", "Commercial use is permitted only if you obtain written permission.",
           "These terms do not apply until the licensor agrees.", "You may copy the work for any purpose.")


def hostile(rand):
    """A short text of hold words, joined and broken by line ends, invisible characters, case and look-alikes."""
    out = []
    for _ in range(rand.randint(1, 6)):
        word = rand.choice(WORDS)
        if rand.random() < 0.3:
            cut = rand.randrange(len(word) + 1)
            word = word[:cut] + rand.choice(GLUE) + word[cut:]
        if rand.random() < 0.2:
            word = rand.choice((word.upper(), word.title(), word.replace("o", "\u043e").replace("e", "3"), word.swapcase()))
        out += [word, rand.choice(GLUE), rand.choice(GLUE) if rand.random() < 0.2 else ""]
    return "".join(out)


def rules_13_only():
    """Every rules 14 wording check switched off: what is left is the kept rules 13 reading (pinned below)."""
    off = lambda *a, **k: False
    return mock.patch.multiple(pc, _negative_in_r14=off, _hedged_r14=off, _basis_hedged_r14=off, _negative_in_path_r14=off,
                               _refusal_key=off, _permission_refused=off)


class DifferentialTests(unittest.TestCase):
    """Rules 14 is monotone: what rules 13 held, rules 14 holds. Fixed seeds; the generators are all here."""

    def test_the_rules_13_readings_are_the_frozen_ones(self):
        # the reference of the differential. Change the pin only when words are ADDED to a list, never for a function.
        code = [inspect.getsource(f) for f in (pc._tokens_r13, pc._fold_r13, pc._readings_r13, pc._phrase_in_r13,
                                               pc._negative_in_r13, pc._has_hedge_r13, pc._hedged_r13, pc._basis_hedged_r13,
                                               pc._negative_in_path_r13, pc._strip_for_hedge, pc.flat)]
        data = [pc.NEGATIVE_PREFIXES, pc.HEDGES, pc.HEDGE_DUE_PHRASES, pc.HEDGE_STEMS, sorted(pc._CONFUSABLE.items()),
                pc._WORD_BOUNDARY.pattern, pc._HYPHEN_JOIN.pattern, pc._CAPS_RUN.pattern, pc._QUOTED.pattern]
        self.assertEqual(sha(("".join(code) + repr(data)).encode()), R13_PIN)

    def test_strings(self):
        rand, lost = random.Random(1408), []
        checks = ((pc._hedged_r13, pc._hedged), (pc._negative_in_r13, pc._negative_in),
                  (pc._negative_in_path_r13, pc.negative_in_path), (pc._basis_hedged_r13, pc._basis_hedged))
        for _ in range(3000):
            text = hostile(rand)
            lost += [(new.__name__, ascii(text)) for old, new in checks if old(text) and not new(text)]
        self.assertEqual(lost, [])

    def test_control_and_zero_width_characters_inside_and_between_words(self):
        for c in ("\u200b", "\u00ad", "\u2060", "\ufeff", "\x00", "\x01", "\x0b", "\x7f"):
            for end in ("\r", "\n", "\r\n", " "):
                for text in (f"cleared{c}if{end}counsel agrees", f"the licence is{c}due to{end}be signed",
                             f"cleared{c}not cleared{end}counsel", f"cleared ho{c}ld{end}counsel", f"cleared sub{c}ject to{end}counsel"):
                    self.assertTrue(pc._hedged(text), ascii(text))

    def test_quotation_bases(self):
        rand, lost = random.Random(1410), []
        leads = ("The licence says ", "The source states: ", "Cleared; the terms read ", "Cleared ", "Subject ", "", "If ")
        tails = (".", ". To counsel.", " to counsel.", ". Once signed.", " if paid.", "", '. "To counsel".')
        for _ in range(1500):
            source = rand.choice(SOURCES)
            words = source.rstrip(".").split()
            whole = rand.random() < 0.5
            a = 0 if whole else rand.randrange(len(words) - 1)
            quote = " ".join(words[a:len(words) if whole else rand.randint(a + 1, len(words))])
            marks = rand.choice((('"', '"'), ("\u201c", "\u201d"), ("\u2018", "\u2019")))
            basis = (rand.choice(leads) + marks[0] + quote + marks[1] + rand.choice(tails)
                     + (" " + hostile(rand) if rand.random() < 0.2 else ""))
            strict = (quote,) if quote == source.rstrip(".") else ()
            if pc._basis_hedged_r13(basis, (quote,)) and not pc._basis_hedged(basis, strict, (quote,)):
                lost.append(ascii(basis))
            if pc._hedged_r13(basis, (quote,)) and not pc._hedged(basis, strict, (quote,)):
                lost.append(ascii(basis))
        self.assertEqual(lost, [])

    def test_json_objects(self):
        rand, lost = random.Random(1411), []

        def node(depth):
            roll = rand.random()
            if depth < 2 and roll < 0.25:
                return {hostile(rand) if rand.random() < 0.5 else rand.choice(("status", "note", "basis", "commercial_use",
                        "cleared", "licence_refused", "text")): node(depth + 1) for _ in range(rand.randint(0, 3))}
            if depth < 2 and roll < 0.35:
                return [node(depth + 1) for _ in range(rand.randint(0, 3))]
            return hostile(rand) if roll < 0.85 else rand.choice((None, False, 0, True, "no", "PASS", list("HOLD")))

        for n in range(700):
            doc = {"note": node(0), hostile(rand): node(1), **({"schema": pc.REVIEW_SCHEMA, "basis": hostile(rand)} if n % 2 else {})}
            with rules_13_only():
                before = {where for where, _why in pc.tripwire(doc, hedge=True)}
            lost += [(ascii(doc), w) for w in before - {where for where, _why in pc.tripwire(doc, hedge=True)}]
        self.assertEqual(lost, [])


R13_PIN = "667b86c33a5e329b56a68a4dfbfcb9382375285ebe186b2425589b4ab23b47ff"
