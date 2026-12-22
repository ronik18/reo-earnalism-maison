"""The permanent wording corpus of the release gate (rules 13).

STRINGS ARE ONLY EVER ADDED. Never remove, reword or move a string out of MUST_HOLD to make a change pass: a change that
drops one has made a PASS easier, which is how rules 12 undid what rules 11 held. Every string here comes from a review
round filed under docs/media-studio/supervision/ (release-gate-reattack-cr6..cr10 and release-gate-recheck-rules10..12);
the tag beside it names the round and finding. Design rule: wording can only ADD a hold; no wording ever creates a PASS; a
false hold on an honest sentence is an acceptable cost and is fixed by rewording the record, never by an exemption.

Each string is put, through the real gate, into every material rights row type those reviews used, and each row's own gate
is read: the ownership record, the asset_rights record of a data row, the music commercial_authorization record, a cited
prose note (originality) and a record that carries a bound licence quotation (factual verification). A str is written as
the record's basis (and, for the note, as the note's text); a dict is a JSON file the record cites.
"""
import json
from pathlib import Path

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
)

# DECLARED RESIDUALS, shown passing by a round and left to the structured `conditions` and `scope` fields and to the person's
# read (CR10-02: a word list cannot close them). Not asserted either way, so a stricter gate never fails here:
# "licence revoked", "ownership disputed", "cleared for India only", "noch ausstehend", "0 of 3 checks passed", "| US | no |",
# "rights are not held", "no licence has been granted", "cannot be used commercially", "will be confirmed later",
# "not reviewed", "partially cleared", "counsel: no", "no", "1/3 regions cleared",
# "do-not-publish/licence-refused.md", {"licence_refused": true}.

GATES = ("script.ownership", "assets.rights", "music.licence", "script.originality", "script.facts")
LICENCE = "The licensor's published terms: use is subject to the following conditions of this licence."
QUOTE = "subject to the following conditions of this licence"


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

    def test_the_corpus_only_grows(self):
        self.assertGreaterEqual(len(MUST_HOLD), 126)
        self.assertGreaterEqual(len(MUST_NOT_HOLD), 15)
        self.assertEqual(rg.RULES, 13)
