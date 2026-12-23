# The Selfish Giant: requests to Codex, version 1

22 December 2026, from root's creative direction (WS-A5) to the writer of WS-B1. Authority: the owner's message of
22 December 2026 (`docs/media-studio/OWNER_AMENDMENTS_20261222.md`, sections V, W, AA). This page is delivered when
root hands it over by commit hash through the exchange; a chat line is not a delivery. Please answer by request
number, binding every answer to a file's sha256 or a commit. Nothing here asks for a generation, a paid call or a
freeze; each request says what "done" is. Requests 1 to 5 unblock the proof, in that order; 6 to 8 unblock the film.

Read first: `shot-bible-f01s010-4.md` and `film-direction-v1.md` in this folder. Clocks, as used there: **P** =
seconds from sample 1,396,426 of take `f01s010.mp3` (your boundary candidate); **T** = the take (T = P + 31.665);
**H** = the historical 909.84 s presentation (H = P + 582.225); the alternate reading's clock is never mapped.

| # | Verify or supply | Why it blocks | Done when |
|---|---|---|---|
| **C-1** | **What the authorised proof route is.** Name it exactly: the compute and why it costs nothing (section W); which pipeline rule binds this title (the title's `record.json` has no `pipeline` key, which the skill reads as legacy; `selfish-giant-ref/record.json` says `reference-v1`, which refuses native Wan clips and caps hosted motion); the motion method; clip length in frames, frame rate, resolution; whether a clip can be bound to a first **and** a last still; how clips are chained; how many clips the two proof shots need; whether rule R12 needs the owner's override on this route; and the one-candidate throughput measurement root asked for on 18 December. | The shot is 420 frames on one locked camera with five held poses (K1 to K5). Whether it is makeable, and which fallback staging applies, depends on this. | A versioned route note on your branch, with its forecast in units and hours, and root's recorded disposition. |
| **C-2** | **A timing map for each clock, starting with the proof window.** (a) Word-level alignment (onset and end) of take `f01s010.mp3` (sha256 `9eeb4785ee7e95aa25c5048d5ff1a06de0881a6dd48179bdbea49fdc85458220`) for units 003 to 006, as sample positions with the decoder named; confirm or correct the window [1,396,426, 2,565,233) and the join at 1,859,582. (b) Then all 15 takes, as a new versioned unit map that replaces the 18 suspect historical boundaries. (c) One table that defines every clock in use (take, historical, proof window, alternate) with its origin, length and the hash it is bound to, and states that no conversion exists to or from the alternate. | Every frame number in the shot bible that sits on a word is provisional by about two frames until (a). The historical 004/005 boundary (H 591.050) falls inside "put him up into the tree". | (a) published with its hash; the shot bible's word table is then confirmed or corrected in a version 2. |
| **C-3** | **References, by hash.** (a) The sha256 and FV-1 review record of every frozen reference of the Giant, the boy and the garden; today I find none frozen: confirm. (b) For the proof, candidates or a plan for the five the title lacks: the Giant's open right hand, palm and back, five digits; a scale sheet of the kneeling Giant beside the standing boy; the corner tree in snow, in pink-and-pearl blossom, and in white blossom with golden branches and silver fruit, one branch structure with the low bough; the corner plate from the proof's camera; the linnet. (c) For the film: plates for the three fixed views G1, W1, C1. | "Do not bypass a frozen reference": the proof cannot be judged for identity or scale against nothing. | Freeze records under section AA, or a dated statement of what is not yet frozen and what its review found. |
| **C-4** | **The proof contract, next draft.** Fold into `prove/proof-f01s010-4-draft.json` (sha256 `019e6788a95f2cda7fa9d87b463d48f7bbf171a321f84cda054295598c014066`, held): the nine beats and their order as must-show rows; the shot bible's section 10 as must-not rows; the held poses as the only permitted clip joins; the silent-viewing test (shot bible, section 14) as a gate before any expansion; shots 4 and 5 both required for a pass. Say which of root's 18 December modifications are done. | A proof made against the held draft cannot be accepted. | A new draft hash, sent for independent review before freeze. |
| **C-5** | **The conform.** The window is 26.50356 s: 636 frames at 24 fps and 3.6 ms. State where the remainder goes with no stretch and no cut word; confirm picture frame 0 sits on sample 1,396,426, and the cut to shot 5 at frame 420 (P 17.500) lies inside the measured silence P 17.166 to 17.875. | Sync of every beat to its word. | A conform note with sample positions. |
| **C-6** | **The performance of unit f01s014-007** ("And when he came quite close his face grew red with anger, and he said, “Who hath dared to wound thee?”"; take `f01s014.mp3`, sha256 `124fb01b5104116c1c177f5eff1c1aae96414aa7477df49e70f4c6d31aea1772`, 47.335 to 57.605 s; H 827.975 to 838.245). Supply a context audition and the bare line, cut by samples, and the same for f01s015-001 and -002, for **one recorded listen by a person**; report word alignment for both, and whether the two readings differ in level, pace and pitch. Do the same check on the original takes for the other lines the alternate reading lost: the leading "How" in f01s009-003, "when" in the line the packet lists as SG08, and the notice. | Owner priorities 6 and 7. The scripts tag both questions "[angry] [deep voice]"; whether they sound different is unknown. Never fill the first with the second's audio. | The listen is recorded by role and date against the take's hash; the line is then cleared for the timeline, or a re-take is put to root. |
| **C-7** | **The fourteen 1.2 s gaps between takes.** Confirm they were inserted at assembly and are not recorded performance. Two sentences are split by one: the notice (scenes 3 to 4, H 116.875 to 123.770) and the Tree's line (scenes 8 to 9, H 495.690 to 510.690). Direction wants one unbroken picture across each. Say whether the gap may be shortened there, and that any such change makes a new, versioned clock. | Scene planning for 3, 4, 8, 9; the caption timing. | A ruling in the timing map of C-2(c). |
| **C-8** | **Two facts about the tools.** Can `plan-shots` hold two rows that continue one locked camera with no cut between them (the shot bible's rows 4a and 4b, 10.17 s and 7.33 s), or does root need to record an exception to R2? Can `cue` keep the score silent from H 570.8 to H 597.26 and stop it again on "and kissed him" (H 607.17) in one scene? | The paper edit of scene 10 cannot be approved otherwise. | A one-line answer each, with the command that shows it. |

**What I verified and you may rely on** (read on your branch head `4d616a35` with `git show`; nothing checked out):
the remediation matrix's 62 rows (14 conditional, none accepted); the proof draft and staged plan as held drafts; the
boundary candidate as a candidate; the word onsets in
`docs/media-studio/supervision/gemini-exchange/sg-source-units004-005-audio-20261218-v1/word-times.md` as recogniser
output; the three candidate sheets cited by hash in the shot bible, viewed at full size.

**What I did not verify:** any audio by ear; the alternate reading; `held-slot-native-review`, `scene13-native-review`
and `unheld-native-review` on your branch; the old-Giant alternatives; whether recordings of the four music cues exist.

**Ownership.** Your claimed paths are untouched. This folder is root's. If a request conflicts with a frozen
record of yours, the frozen record stands and the conflict comes back here as a finding.

## 23 December 2026: review of proof H handed to Codex

Owner: "Hand over the Selfish Giant to codex for review and get yourself unblocked." Codex now leads the Giant's review and next step; root makes the picture repairs Codex asks for.

- Sent: pull request 136 comment 7993446065. Sealed zip sha256 `9a899961b24da323646cf0bf59e4f97ceeb0380ad64000169b5379f3695b2656` (20931798 bytes, expires 2026-12-23 18:57:42 UTC): `proof-h.mp4` `f420a2d9…ee3af3` and `giant-H-sounded-HOLD.mov` `8ffb77db…693fc35`.
- Records: proof-h retest, stills viewing and sounded check, the shot bible and film direction v1, by path and commit in that comment.
- Asked: independent review of picture and sound in context, saying whether it can really hear and watch in real time; findings FIXED / OPEN / REGRESSED / UNTESTED; GO or HOLD for expanding beyond the proof.
- Receipt: not yet confirmed. A person has not listened. No release approval.

Receipt (23 December, PR 136 comment 7993543173): Codex confirmed receipt before expiry, reports that the archive and both media match the published checksums, and has preserved them locally. Codex has taken the review lead. Status: HOLD pending review.
