# Reference comparison: matched view or attributes

A reference requirement of a PROVE contract (`R-ref-<id>`, seeded from `references/section-profiles.json`) says "meets
or exceeds reference X". How that is judged is the requirement's own field `comparison`, fixed before the work is judged.
The threshold is the same for both: COMPARABLE or EXCEEDS passes; BELOW and INSUFFICIENT EVIDENCE do not.

## The two methods

- **`matched_view`** (the default; a requirement without the field means this). The film's shot and the reference show
  the same view. They are read side by side at matched view and resolution by an independent reviewer. Use it when the
  film's shot shares the reference's view.
- **`attributes`**. The reference is a benchmark for named qualities (texture, light, depth, colour, scale), and the
  film's own shot is framed differently for a scientific or story reason. The film's own shot is judged at its own
  framing. Each named attribute is judged on its own, by an independent reviewer, against what the reference shows for
  that attribute. The reference is a minimum standard for those attributes, not a picture to copy.

Choose before the freeze. After the freeze the change is allowed only with the owner's words: the new requirement
carries `authority` (the owner's words) and `prove-freeze --owner-quote` records them. The threshold stays word for
word and each attribute name stays in the requirement's text, so nothing is dropped unseen.

## An attribute-mode requirement

`sections.attribute_requirement(reference, attributes, framing)` builds it. In a contract:

    {"id": "R-ref-R02", "area": "reference", "kind": "subjective", "mandatory": true, "comparison": "attributes",
     "framing": "the film's own full-disc shot of Earth", "attributes": [{"name": "cloud texture", "mandatory": true,
     "needs_motion": false}], "text": "... names every attribute ...", "threshold": <unchanged>, "procedure": <attribute procedure>}

A profile's reference entry may list `attributes` and `framing`; the seed then writes attribute mode for it. Existing
entries are unchanged. An attribute is `{name, mandatory (default true), needs_motion (default false)}`; at least one
is mandatory.

## The verdict rule

Each attribute gets BELOW, COMPARABLE, EXCEEDS or INSUFFICIENT EVIDENCE, with evidence. The overall verdict is derived,
never asserted: BELOW if any attribute is BELOW; else INSUFFICIENT EVIDENCE if any mandatory attribute is; else EXCEEDS
only if every mandatory attribute EXCEEDS; else COMPARABLE. A record whose stated verdict differs is refused.

An attribute that cannot be assessed keeps INSUFFICIENT EVIDENCE, with the reason. It is not rounded up. An attribute
marked `needs_motion` (drift, flicker, parallax) cannot be COMPARABLE or EXCEEDS when every subject file is a still;
stills support still attributes only.

## The reviewer and the record

The reviewer is independent and is not the maker, and the record says so. The record names the reference by id and
sha256 and the attributes by name; it never describes the reference, because reference packs may be private. The subject
files are hashed, and the check re-reads them under `--root`: a changed or missing file is refused.

    {"requirement", "reference": {"id", "sha256"}, "comparison": "attributes", "subject": [{"file", "sha256", "shots"}],
     "framing", "reviewer": {"name" or "role", "independent": true, "maker": false},
     "attributes": [{"name", "verdict", "evidence", "cannot_assess_reason"}], "verdict", "at"}

    python3 -m eav.cli ref-compare check <record.json> --contract <contract.json> --root <dir holding the subject files>

It exits 0 with the verdict, 1 with every problem. `--no-files` skips the hash re-read. The command judges nothing: the
reviewer does, and Gemini's judgment is never legal clearance.

## When the subject is a photograph

- The row's subject may be a real photograph if the contract's framing names it.
- It is held to the same measurements as the render it replaces. The threshold does not move.
- The record's framing must equal the contract row's framing. So the contract row is re-framed first (a draft change,
  frozen with the owner's words) before the verdict can count.
- The finished shot is judged again, not only the photograph on its own.
- Hypothetical labels sit in a marked schematic inset, never on the photograph.

## What it is not

- Not a way to pass a weaker picture. The quality requirement is the same; only the comparison method is refined.
- A BELOW is not argued away. Find its root cause, preserve the views that pass, and prove the fix cheaply (a reduced
  size, measured by the reviewer's own rule) before a full render.
- A mandatory attribute that cannot be assessed holds the verdict at INSUFFICIENT EVIDENCE.

## The owner's words, 18 December 2026

"Approved. Evaluate R02 and R03 against their named visual attributes at the film's own scientifically appropriate
cinematic framing. ... The resulting visual experience must meet or exceed the respective reference standards. This is
a refinement of the comparison methodology, not a relaxation of the quality requirements. Obtain independent
verification and record the decision in contract v3. Where mandatory attributes cannot be assessed, retain the
insufficient-evidence verdict. ... Permanently incorporate attribute-based reference comparison into the EAV skill for
future productions."
