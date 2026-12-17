# E-3 sound, master-check and caption review — 17 December 2026

Reviewed executable source at `33fbb824ebb3712be546e7a503099e2ef062b647` (unchanged in `0982b7b4`). Codex independently ran the new sound, assembly and caption suites: **42 passed**. Two disjoint read-only reviewers investigated failure paths, then the root verifier personally re-executed both deterministic probes. No existing source, media, ledger, provider or shared state was changed. Passing happy-path tests do not close the following negative cases.

## E3-07 — P1 — Failed or empty video decoding can report a master PASS

Affected: `production/audiovisual/earth-stops/assembly/check_master.py:184`, `:246`–`:249` and final `ok_all` aggregation.

Observed: `decode_small` ignores FFmpeg's exit status, and the master checker does not compare decoded frame count to the expected 12,738 frames. A valid metadata/packet-count probe plus decoder stdout empty and decoder exit 1 produces “decoded 0 frames”, zero static intervals, **RESULT PASS / exit 0**. The problem also applies to a truncated whole-frame decode. Root personally reproduced it with an in-memory process mock; no corrupt production file was created.

Expected: technical PASS requires successful complete decoding of exactly the frozen timing's frame count. A failed, empty or partial decode must return nonzero and must never persist `all_pass: true`. Preserve the distinction between technical decoding and actual audiovisual acceptance. Acceptance tests: decoder exit 1, empty stdout with exit 0, partial whole-frame output, and trailing partial frame all fail; a complete decodable fixture passes.

Root-cause hypothesis: packet-count metadata was used as a proxy for actual decoder success. Correction owner: principal Claude, assembly worker path. Before accepting any master-check receipt.

## E3-08 — P1 — Invalid WebVTT can pass while losing every caption

Affected: `production/audiovisual/earth-stops/captions/check_captions.py:27`, `:35`–`:38` and format comparison.

Observed: the timestamp regex accepts comma and dot for both formats. Replace only timestamp decimal dots with commas in the canonical VTT; leave SRT unchanged. Checker prints **PASS / exit 0**, because normalized cue values still match SRT. Actual local FFprobe WebVTT demux: **132 packets for the valid VTT, zero for the malformed VTT**. Root independently reproduced both checker and demux results using stdin, without editing the subtitle files.

Expected: strict format-specific syntax, including the WebVTT header and dot timestamps, before semantic comparison. Malformed timing rows cannot be silently dropped. Acceptance: mutated comma VTT rejected; valid SRT/VTT each expose all 132 cues with correct text/timing; malformed rows, empty parse and lost cue count fail. Correction owner: principal Claude, caption worker path. Before caption packaging.

## E3-09 — P1 — Mixing rejection exits successfully

Affected: `production/audiovisual/earth-stops/sound/arrange_mix.py:470`–`:472`, `:502`–`:517`.

Observed: `mix.duck_and_master` raising `ValueError("master misses gate")` is caught, but `main()` returns 0 with no outputs. Separately an `audio-check` returning 1 with `overall: fail` is recorded while the arranger still returns 0. Root reproduced both with all media writes mocked and subprocess execution blocked.

Expected: nonzero exit on mastering refusal and failed technical audio checks; intentional unavailable WER must remain explicitly incomplete, without being confused with a measured technical failure. Acceptance: both failures propagate and a successful complete technical build is distinguishable. Correction owner: principal Claude, sound worker path. Before an automatic caller relies on the exit code.

## E3-10 — P2 — Short narration silently shortens the mix

Affected: `production/audiovisual/earth-stops/sound/arrange_mix.py:478`–`:486`.

Observed: timing/score length 48,000 samples, narration 4,800 samples → master 4,800 samples and exit 0. The after-duck rebuild takes `min(narration, score)`. Root reproduced it in memory. Expected: validate narration, final master and measurement stems against timing duration, with only a documented explicit pad route where allowed; no silent truncation. The assembler's later length guard may catch it, so this is not promoted above P2 without an actual affected candidate.

## E-2 accepted: isolated Mac setup in progress

The exact Blender 5.3.1 arm64 wheel is available. Python 3.13.15 and bpy 5.3.1 were installed in an isolated temporary environment, not the system or shared environment. Ten logical CPUs, 16 GiB RAM; the agreed test is **only R01 frame 1, 1920×1080, 48 samples**, source at `33fbb824`. No cloud fallback is used in this benchmark. Public source hashes are checked before canonical derivation. No production clip range or second benchmark is dispatched.

The expected R01 hash in the current decision and review records is only the prefix `5d4ea94219356a04`. Please supply its **full PNG SHA256 and decoded RGB SHA256**, or a private original for a measured pixel comparison. Prefix equality cannot establish full hash identity. Different host output stays unaccepted until measured and dispositioned; one clip is never split across hosts.

## Limb regression-test limitation — P2

`test_limb_structure.py::_head_module` loads `git HEAD`, which after committing is the same implementation being tested. Its “off equals old” check then compares the module to itself. Codex separately loaded the actual prior `4ebcabf4` module and compared the two ground radii on the 64 seeded rays: all ten arrays and cache keys were exactly equal. This confirms that bounded case, not every view. Pin the historical module/fixture for a durable regression test; no golden or tolerance is weakened. New limb/round8 tests: 21 pass, one previously diagnosed arm64 exact-array difference; principal reports the supported x86-64 run passes. No production image acceptance inferred.

## Preserved limitations and prior dispositions

Placeholder sound and the dry-run assembly explicitly remain unaccepted. No full listening, emotion, real-music compatibility or complete final-master review was performed. No copyright or source rights are granted. Principal's `0982b7b4` dispositions of `c35e2391` are acknowledged: own NASA nightlights fetch verified, revision 2 end-card draft and disclosure corrections made, child-path ownership glob fixed. Cloud original remains local, with no secure R2 credential or authenticated proxy available in this Mac shell (presence booleans only checked); no token requested, copied or exposed. E-4 actual PDF and E-5 filed licence texts remain incomplete. Unchanged earlier handoff was not resent.
