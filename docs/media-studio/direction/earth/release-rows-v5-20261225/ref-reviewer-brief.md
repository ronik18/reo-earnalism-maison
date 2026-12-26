# Brief: reference rows R-ref-R01 to R06 on the revision 5 master (contract v14)

You are an independent reviewer: you made none of this film and do not read the maker's notes first.

1. Run (from the repository root; `<pack>` is the private reference folder, `<out>` any folder outside the repository):

       python -B docs/media-studio/direction/earth/release-rows-v5-20261225/ref_prepare.py --master <final file> --pack <pack>/01_Earth_Flagship/references --out <out>

2. Never copy a reference picture, a side-by-side or a description of a reference into the repository. A record names
   the reference by id and sha256 only.
3. R-ref-R02, R03, R04 (attribute rows): open the side-by-sides and, for the `needs motion` attribute of each row,
   consecutive decoded frames of the named shots (R02: 23, 56. R03: 24. R04: 37, 59, 61, 64, and name the MV-3 files).
   For each attribute of `<out>/<id>.record.json` give BELOW, COMPARABLE, EXCEEDS or INSUFFICIENT EVIDENCE with
   evidence; set `reviewer` (your role, independent true, maker false), `at` and the derived overall verdict. Run the
   printed `eav ref-compare ... check` command. R02 limb thickness and limb scale are judged physically through the
   plan's lens, not by pixel width; say how you measured, and check the clipped white limb band of v4 (W07, 3:25-3:28).
4. R-ref-R01, R05, R06 (matched view): side by side at matched view and resolution. The plain sheets are only a first
   look: R01, R05 and R06 hold only if the view may be matched by reprojection (see
   `../reference-check-0db88f85-20261224.md`, which gives the method); if you allow crop and resize only, the verdict
   is INSUFFICIENT EVIDENCE. State which you did.
5. Record each row, pass or not:

       eav prove-test --root production/audiovisual/earth-stops --test-id T-ref-<id>-v5 --requirement R-ref-<id> --version v5 --expected "COMPARABLE or EXCEEDS" --actual "<verdict and why>" --evidence <file under the root, or words:...> --result PASS|FAIL|"NOT TESTED" --by "<you>"

   (`eav` is `PYTHONPATH=skills/earnalism-audiovisual/software python -B -m eav.cli`; register v5 first with `prove-version`.)
   Save the filled attribute records under `production/audiovisual/earth-stops/prove/ref-compare/`.
6. Say what you did not see: no picture watched at normal speed unless you did it; nothing was heard.
